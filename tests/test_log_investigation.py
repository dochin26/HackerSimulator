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
            self.assertEqual(run(play, "tail missing | cat"), ("", "tail: missing: No such file or directory", 0))
            self.assertEqual(run(play, "cd / | pwd"), (HOME, "", 0))
            self.assertEqual(play.cwd, HOME)
