"""Single-process, in-memory Ubuntu training environment for the first shift."""
import posixpath
import re
import secrets
import shlex
from dataclasses import dataclass, field

from fastapi import Body, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

app = FastAPI()
ACCOUNT = "trainee"
HOME = "/home/trainee"
FIELDS = {"account": "アカウント名", "startPath": "開始時の絶対パス"}
EXPLANATION = "whoami は現在のユーザー名、pwd は現在位置を表示します。"
# Only complete, quoted strings may contain shell punctuation.
TOKEN = re.compile(r"""(?:[^\s'"\\$;&|`<>()]+|'[^']*'|"[^"]*")+|[ \t]+""")


@dataclass
class Play:
    id: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    cwd: str = HOME
    completed: bool = False

    @property
    def prompt(self):
        directory = "~" if self.cwd == HOME else self.cwd
        return f"{ACCOUNT}@ops-lab:{directory}$"

    def snapshot(self):
        result = dict(playId=self.id, missionId="01", cwd=self.cwd, prompt=self.prompt,
                      fields=[dict(key=k, label=v) for k, v in FIELDS.items()],
                      status="COMPLETED" if self.completed else "IN_PROGRESS")
        if self.completed:
            result["explanation"] = EXPLANATION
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


def create():
    play = Play()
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
    if body.get("missionId") != "01":
        raise ApiError(404, "mission_not_found")
    return create()


@app.get("/plays/{play_id}")
async def restore(play_id: str):
    return lookup(play_id).snapshot()


@app.post("/plays/{play_id}/reset")
async def reset(play_id: str, response: Response):
    play = lookup(play_id)
    if play.completed:
        response.status_code = 201
        return create()
    play.cwd = HOME
    return play.snapshot()


def run(play, line):
    if not line.isascii():
        return "", "半角で入力してください（日本語入力がオンになっていませんか？）", 2
    if not line.strip():
        return "", "", 0
    if len(line) > 2048 or not re.fullmatch(r"[\x20-\x7e\t]+", line):
        return "", "未対応の構文です", 2
    # Scan from the current position. Never skip over unsupported syntax.
    pos = 0
    while pos < len(line):
        match = TOKEN.match(line, pos)
        if not match:
            return "", "未対応の構文です", 2
        pos = match.end()
    cmd, *args = shlex.split(line)
    if cmd in ("pwd", "whoami") and not args:
        return (play.cwd if cmd == "pwd" else ACCOUNT), "", 0
    if cmd in ("cd", "ls", "pwd", "whoami") and any(a.startswith("-") for a in args):
        return "", "このオプションはまだ使えません", 2
    if cmd == "pwd":
        return play.cwd, "", 0
    if cmd == "whoami":
        return "", f"whoami: extra operand '{args[0]}'", 1
    if cmd == "cd":
        if len(args) > 1:
            return "", "cd: too many arguments", 1
        target = args[0] if args else "~"
        if target == "~" or target.startswith("~/"):
            target = HOME + target[1:]
        path = posixpath.normpath(posixpath.join(play.cwd, target))
        path = "/" + path.lstrip("/")
        if path not in ("/", "/home", HOME):
            return "", f"bash: cd: {target}: No such file or directory", 1
        play.cwd = path
        return "", "", 0
    if (cmd == "cat" and not args) or (cmd == "grep" and len(args) == 1):
        return "", "ファイルまたはパイプ入力を指定してください", 1
    if cmd in ("clear", "help", "ls", "cat", "tail", "grep", "pwd", "whoami"):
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
    if not isinstance(body, dict) or body.keys() != FIELDS.keys() or not all(isinstance(v, str) for v in body.values()):
        raise ApiError(400, "invalid_fields")
    if not play.completed:
        errors = {}
        for key, expected in (("account", ACCOUNT), ("startPath", HOME)):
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
    return dict(status="COMPLETED", explanation=EXPLANATION)
