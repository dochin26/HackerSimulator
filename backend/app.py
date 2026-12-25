"""Single-process, in-memory Ubuntu training environment for training missions."""
from fnmatch import fnmatchcase
import posixpath
import re
import secrets
import shlex
import stat
from dataclasses import dataclass, field, replace

from fastapi import Body, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

app = FastAPI()
ACCOUNT = "trainee"
HOME = "/home/trainee"
BASE_TREE = {"/": None, "/home": None, HOME: None}
HANDOVER = HOME + "/handover"


SHIFT = HANDOVER + "/shift.txt"
HANDOVER_TREE = {**BASE_TREE, HANDOVER: None,
                   HANDOVER + "/README.txt": "当日の担当は shift.txt を参照",
                   HANDOVER + "/shift.txt": "本日の監視対象サービス: atlas-sync"}


@dataclass(frozen=True)
class PermissionGoal:
    path: str
    mode: int


@dataclass
class Mission:
    # Each reporting key maps to its public label and server-side expected value.
    fields: dict[str, tuple[str, str]]
    explanation: str
    tree: dict[str, str | None]
    permission_goal: PermissionGoal | None = None


def service_log():
    records = []
    for second in range(1, 25):
        operation = {4: "rotate", 12: "import"}.get(second, "heartbeat")
        level = "INFO" if operation == "heartbeat" else "ERROR"
        records.append(f"09:00:{second:02} {level} atlas-sync operation={operation}")
    return "\n".join(records)


MISSIONS = {
    "01": Mission({"account": ("アカウント名", ACCOUNT), "startPath": ("開始時の絶対パス", HOME)},
                  "whoami は現在のユーザー名、pwd は現在位置を表示します。", BASE_TREE),
    "02": Mission({"service": ("サービス名", "atlas-sync")},
                  "shift.txt に当日の監視対象サービスが記載されています。",
                  HANDOVER_TREE),
    "03": Mission({"operation": ("operation の値", "import")},
                  "引き継ぎ後の ERROR は09:00:12の1行で、operation の値は import です。",
                  {**BASE_TREE, HOME + "/service.log": service_log()}),
    "04": Mission({}, "shift.txt は所有者が読み書き、グループは読み取り、その他はアクセス不可になりました。", HANDOVER_TREE, PermissionGoal(SHIFT, 0o640)),
    "05": Mission({"team": ("今夜の担当班", "ops-b2")},
                  "先頭のドットは通常の一覧で省略されます。ファイル名が分かれば cat で直接読めます。",
                  {**BASE_TREE, HANDOVER: None,
                   HANDOVER + "/README.txt": "昼の担当班は day-ops。夜勤の当番表は、名前がドットで始まるファイルに保存しています。",
                   HANDOVER + "/.current-shift": "今夜の担当班: ops-b2"}),
}

# Only complete, quoted strings may contain shell punctuation.
TOKEN = re.compile(r"""(?:[^\s'"\\$;&|`<>()*?]+|'[^']*'|"[^"]*")+|[ \t]+""")


@dataclass
class Play:
    mission_id: str = "01"
    id: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    cwd: str = HOME
    completed: bool = False
    modes: dict[str, int] = field(default_factory=dict)

    def mode(self, path):
        return self.modes.get(path, 0o755 if self.mission.tree[path] is None else 0o644)

    @property
    def mission(self):
        return MISSIONS[self.mission_id]

    @property
    def prompt(self):
        directory = "~" + self.cwd[len(HOME):] if self.cwd == HOME or self.cwd.startswith(HOME + "/") else self.cwd
        return f"{ACCOUNT}@ops-lab:{directory}$"

    def snapshot(self):
        result = dict(playId=self.id, missionId=self.mission_id, cwd=self.cwd, prompt=self.prompt,
                      fields=[dict(key=k, label=v) for k, (v, _) in self.mission.fields.items()],
                      status="COMPLETED" if self.completed else "IN_PROGRESS")
        if self.completed:
            result["explanation"] = self.mission.explanation
        return result


plays: dict[str, Play] = {}


class ApiError(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


@app.exception_handler(ApiError)
async def api_error(request: Request, error: ApiError):
    return JSONResponse({"error": error.code}, status_code=error.status)


@app.exception_handler(RequestValidationError)
async def invalid_body(request: Request, error: RequestValidationError):
    return JSONResponse({"error": "invalid_fields"}, status_code=400)


def create(mission_id):
    play = Play(mission_id)
    plays[play.id] = play
    return play.snapshot()


def lookup(play_id):
    if play_id not in plays:
        raise ApiError(404, "play_not_found")
    return plays[play_id]


@app.post("/plays", status_code=201)
async def start(body: dict):
    if set(body) != {"missionId"} or not isinstance(body["missionId"], str):
        raise ApiError(400, "invalid_fields")
    if body["missionId"] not in MISSIONS:
        raise ApiError(404, "mission_not_found")
    return create(body["missionId"])


@app.get("/plays/{play_id}")
async def restore(play_id: str):
    return lookup(play_id).snapshot()


@app.post("/plays/{play_id}/reset")
async def reset(play_id: str, response: Response):
    play = lookup(play_id)
    if play.completed:
        response.status_code = 201
        return create(play.mission_id)
    play.cwd = HOME
    play.modes.clear()
    return play.snapshot()


def resolve(play, target):
    if not target:
        raise ValueError("No such file or directory")
    path = "/" if target.startswith("/") else play.cwd
    for part in target.split("/"):
        if play.mission.tree[path] is not None:
            raise ValueError("Not a directory")
        if part == "..":
            path = posixpath.dirname(path)
        elif part not in ("", "."):
            path = posixpath.join(path, part)
            if path not in play.mission.tree:
                raise ValueError("No such file or directory")
    return path


def expand_home(target):
    return HOME + target[1:] if target == "~" or target.startswith("~/") else target


def read_file(play, path):
    content = play.mission.tree[path]
    if content is None:
        raise ValueError("Is a directory")
    if not play.mode(path) & 0o400:
        raise ValueError("Permission denied")
    return content


def listing(play, path, name, detailed):
    if not detailed:
        return name
    content = play.mission.tree[path]
    if content is None:
        kind, links, size = stat.S_IFDIR, 2, 4096
    else:
        kind, links, size = stat.S_IFREG, 1, len((content + "\n").encode())
    permissions = stat.filemode(kind | play.mode(path))
    return f"{permissions} {links} {ACCOUNT} ops {size} Dec 18 09:00 {name}"


def chmod(play, args):
    goal = play.mission.permission_goal
    if goal is None:
        return "", "このコマンドはまだ使えません", 1
    if any(arg.startswith("-") for arg in args):
        return "", "このオプションはまだ使えません", 2
    if len(args) != 2:
        return "", "モードとファイルを1件指定してください", 2
    mode, target = args
    try:
        path = resolve(play, expand_home(target))
    except ValueError as error:
        return "", f"chmod: cannot access '{target}': {error}", 1
    if path != goal.path:
        return "", f"この教材では {posixpath.basename(goal.path)} だけを変更できます", 1
    if "," in mode:
        return "", "この教材ではカンマで区切った指定はまだ使えません。1つずつ指定してください", 2
    if re.fullmatch(r"0?[0-7]{3}", mode):
        new_mode = int(mode, 8)
    else:
        match = re.fullmatch(r"([ugoa])([+=-])([rwx]*)", mode)
        if not match:
            return "", "モードを確認してください", 2
        who, op, rights = match.groups()
        if not rights and op != "=":
            return "", "モードを確認してください", 2
        bits = sum(bit for letter, bit in zip("rwx", (4, 2, 1)) if letter in rights)
        new_mode = play.mode(path)
        for group, shift in zip("ugo", (6, 3, 0)):
            if who in (group, "a"):
                if op == "=":
                    new_mode = (new_mode & ~(7 << shift)) | (bits << shift)
                elif op == "-":
                    new_mode &= ~(bits << shift)
                else:
                    new_mode |= bits << shift
    play.modes[path] = new_mode
    return "", "", 0


def children(tree, directory):
    return sorted(path for path in tree if path != directory and posixpath.dirname(path) == directory)


def find_command(play, args):
    if len(args) not in (1, 3) or args[0].startswith("-") or (len(args) == 3 and args[1] != "-name"):
        return "", "find 開始ディレクトリ または find 開始ディレクトリ -name パターン を指定してください", 2
    target = expand_home(args[0])
    try:
        start = resolve(play, target)
    except ValueError as error:
        return "", f"find: {target}: {error}", 1
    tree = play.mission.tree
    if tree[start] is not None:
        return "", f"find: {target}: Not a directory", 1
    pattern = args[2].replace("[", "[[]") if len(args) == 3 else "*"
    output = []

    def visit(path, display):
        name = posixpath.basename(display.rstrip("/")) or "/"
        if fnmatchcase(name, pattern):
            output.append(display)
        if tree[path] is None:
            for child in children(tree, path):
                visit(child, posixpath.join(display, posixpath.basename(child)))

    visit(start, target)
    return "\n".join(output), "", 0


def filesystem_command(play, cmd, args, detailed=False, show_all=False):
    if cmd == "cd" and len(args) > 1:
        return "", "cd: too many arguments", 1
    output, errors = [], []
    tree = play.mission.tree
    for target in args or (["~"] if cmd == "cd" else ["."]):
        target = expand_home(target)
        try:
            path = resolve(play, target)
            content = tree[path]
            if cmd == "cd":
                if content is not None:
                    raise ValueError("Not a directory")
                play.cwd = path
            elif cmd == "cat":
                output.append(read_file(play, path))
            elif content is None:
                if len(args) > 1:
                    if output:
                        output.append("")
                    output.append(f"{target}:")
                if show_all:
                    output.append(listing(play, path, ".", detailed))
                    output.append(listing(play, posixpath.dirname(path), "..", detailed))
                for child in children(tree, path):
                    name = posixpath.basename(child)
                    if show_all or not name.startswith("."):
                        output.append(listing(play, child, name, detailed))
            else:
                output.append(listing(play, path, target, detailed))
        except ValueError as error:
            if cmd == "ls":
                errors.append(f"ls: cannot access '{target}': {error}")
            else:
                prefix = "bash: cd" if cmd == "cd" else cmd
                errors.append(f"{prefix}: {target}: {error}")
    return "\n".join(output), "\n".join(errors), (2 if cmd == "ls" else 1) if errors else 0


def run(play, line):
    if not line.isascii():
        return "", "半角で入力してください（日本語入力がオンになっていませんか？）", 2
    if not line.strip():
        return "", "", 0
    if len(line) > 2048 or not re.fullmatch(r"[\x20-\x7e\t]+", line):
        return "", "未対応の構文です", 2
    segments = []
    start = pos = 0
    while pos < len(line):
        if line[pos] == "|":
            segments.append(line[start:pos])
            pos += 1
            start = pos
            continue
        if line[pos] in "*?":
            return "", "引用符の外の * や ? はこの教材ではまだ使えません", 2
        match = TOKEN.match(line, pos)
        if not match:
            return "", "未対応の構文です", 2
        pos = match.end()
    segments.append(line[start:])
    try:
        stages = [shlex.split(segment) for segment in segments]
    except ValueError:
        return "", "未対応の構文です", 2
    if not all(stages):
        return "", "未対応の構文です", 2

    stdout = None
    errors = []
    for words in stages:
        environment = play if len(stages) == 1 else replace(play)
        stdout, stderr, code = execute(environment, words, stdout)
        if stderr:
            errors.append(stderr)
    return stdout, "\n".join(errors), code


def filter_lines(play, cmd, args, stdin):
    count = 10
    if cmd == "tail" and args and args[0].startswith("-"):
        option = args.pop(0)
        if option == "-n":
            number = args.pop(0) if args else ""
        elif option.startswith("-n"):
            number = option[2:]
        elif option[1:].isdecimal():
            number = option[1:]
        else:
            return "", "このオプションはまだ使えません", 2
        if not number.isdecimal():
            return "", "行数を数字で指定してください", 2
        count = int(number)
    if cmd == "grep":
        if not args:
            return "", "検索する文字列を指定してください", 2
        if args[0].startswith("-"):
            return "", "このオプションはまだ使えません", 2
        pattern = args.pop(0)
    if len(args) > 1:
        return "", "ファイルは1件指定してください", 2
    if args:
        target = expand_home(args[0])
        try:
            stdin = read_file(play, resolve(play, target))
        except ValueError as error:
            if cmd == "tail":
                return "", f"tail: cannot open '{target}' for reading: {error}", 1
            return "", f"grep: {target}: {error}", 2
    if stdin is None:
        return "", "ファイルまたはパイプ入力を指定してください", 1
    lines = stdin.splitlines()
    if cmd == "tail":
        return "\n".join(lines[-count:] if count else []), "", 0
    matches = [line for line in lines if pattern in line]
    return "\n".join(matches), "", 0 if matches else 1


def execute(play, words, stdin):
    cmd, *args = words
    if cmd == "chmod":
        return chmod(play, args)
    if cmd == "find":
        return find_command(play, args)
    if cmd == "ls":
        options = set()
        targets = []
        for arg in args:
            if arg.startswith("-"):
                if not re.fullmatch(r"-[al]+", arg):
                    return "", "このオプションはまだ使えません", 2
                options.update(arg[1:])
            else:
                targets.append(arg)
        return filesystem_command(play, cmd, targets, detailed="l" in options, show_all="a" in options)
    if cmd in ("tail", "grep"):
        return filter_lines(play, cmd, args, stdin)
    if cmd == "cat" and not args and stdin is not None:
        return stdin, "", 0
    if cmd in ("pwd", "whoami") and not args:
        return (play.cwd if cmd == "pwd" else ACCOUNT), "", 0
    if cmd in ("cd", "cat", "pwd", "whoami") and any(a.startswith("-") for a in args):
        return "", "このオプションはまだ使えません", 2
    if cmd == "pwd":
        return play.cwd, "", 0
    if cmd == "whoami":
        return "", f"whoami: extra operand '{args[0]}'", 1
    if cmd in ("cd", "cat") and (cmd != "cat" or args):
        return filesystem_command(play, cmd, args)
    if cmd == "cat" and not args:
        return "", "ファイルまたはパイプ入力を指定してください", 1
    if cmd in ("clear", "help", "head", "less", "more", "wc", "sort", "uniq", "echo", "vi", "nano"):
        return "", "このコマンドはまだ使えません", 1
    return "", f"{cmd}: command not found", 127


@app.post("/plays/{play_id}/commands")
async def command(play_id: str, body: dict):
    play = lookup(play_id)
    if play.completed:
        raise ApiError(409, "play_completed")
    if set(body) != {"input"} or not isinstance(body["input"], str):
        raise ApiError(400, "invalid_fields")
    out, err, code = run(play, body["input"])
    return dict(stdout=out + "\n" if out else "", stderr=err + "\n" if err else "",
                exitCode=code, cwd=play.cwd, prompt=play.prompt)


@app.post("/plays/{play_id}/reports")
async def report(play_id: str, body: object = Body(...)):
    play = lookup(play_id)
    if not isinstance(body, dict) or body.keys() != play.mission.fields.keys() or not all(isinstance(v, str) for v in body.values()):
        raise ApiError(400, "invalid_fields")
    if not play.completed:
        goal = play.mission.permission_goal
        if goal is not None:
            difference = play.mode(goal.path) ^ goal.mode
            feedback = [f"{name}の権限を確認してください" for name, shift in
                        (("所有者", 6), ("グループ", 3), ("その他", 0)) if difference & (7 << shift)]
            if feedback:
                return dict(status="IN_PROGRESS", feedback=feedback)
        errors = {}
        for key, (_, expected) in play.mission.fields.items():
            value = body[key].strip()
            if not value:
                errors[key] = "入力してください"
            elif key == "startPath" and not value.startswith("/"):
                errors[key] = "絶対パス（/ から始まる形）で入力してください"
            elif (value.rstrip("/") if key == "startPath" else value) != expected:
                errors[key] = "調査結果をもう一度確認してください"
        if errors:
            return dict(status="IN_PROGRESS", fieldErrors=errors)
        play.completed = True
    return dict(status="COMPLETED", explanation=play.mission.explanation)
