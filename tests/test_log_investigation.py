import unittest
from unittest.mock import patch

from backend.app import HOME, Play, run


class LogInvestigation(unittest.TestCase):
    def test_time_window(self):
        play = Play("03")
        full = run(play, "cat service.log")[0].splitlines()
        self.assertEqual(len(full), 24)
        for option in ("-n 20", "-n20", "-20"):
            self.assertEqual(run(play, f"tail {option} service.log"), ("\n".join(full[4:]), "", 0))
        self.assertEqual(run(play, "grep ERROR service.log")[0].splitlines(), [full[3], full[11]])
        self.assertEqual(run(play, "cat service.log|tail -20|grep ERROR"), (full[11], "", 0))

    def test_pipeline_boundaries(self):
        play = Play("03")
        with patch("subprocess.Popen", side_effect=AssertionError), patch("os.system", side_effect=AssertionError):
            for line in ["cd / |", "| pwd", "cd / || pwd", "cd / | cat > file"]:
                self.assertEqual(run(play, line)[2], 2)
                self.assertEqual(play.cwd, HOME)
            self.assertEqual(run(play, "grep 'a|b' service.log"), ("", "", 1))
            self.assertEqual(run(play, "tail -0 service.log | grep ERROR"), ("", "", 1))
            self.assertEqual(run(play, "tail missing | cat"), ("", "tail: cannot open 'missing' for reading: No such file or directory", 0))
            self.assertEqual(run(play, "cd / | pwd"), (HOME, "", 0))
            self.assertEqual(play.cwd, HOME)

    def test_filter_diagnostics(self):
        play = Play("03")
        for option in ("-i", "-n"):
            self.assertEqual(run(play, f"grep {option} error service.log"), ("", "このオプションはまだ使えません", 2))
        self.assertEqual(run(play, "grep"), ("", "検索する文字列を指定してください", 2))
        self.assertEqual(run(play, "grep error service.log"), ("", "", 1))
        self.assertEqual(run(play, "grep ERROR missing"), ("", "grep: missing: No such file or directory", 2))
        self.assertEqual(run(play, "tail missing"), ("", "tail: cannot open 'missing' for reading: No such file or directory", 1))
        for line in ("tail -n", "tail -n service.log", "tail -nabc service.log"):
            self.assertEqual(run(play, line), ("", "行数を数字で指定してください", 2))
        self.assertEqual(run(play, "tail -f service.log"), ("", "このオプションはまだ使えません", 2))

    def test_reserved_commands(self):
        play = Play("03")
        for cmd in ("head", "less", "more", "wc", "sort", "uniq", "echo", "vi", "nano"):
            self.assertEqual(run(play, cmd), ("", "このコマンドはまだ使えません", 1))
        self.assertEqual(run(play, "foo"), ("", "foo: command not found", 127))
