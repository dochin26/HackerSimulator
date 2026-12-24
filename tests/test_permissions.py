import unittest
from fastapi.testclient import TestClient

from backend.app import app, run, Play, SHIFT


class Permissions(unittest.TestCase):
    def test_chmod_availability_and_diagnostics(self):
        for mission in ("01", "02", "03"):
            self.assertEqual(run(Play(mission), "chmod 600 missing"), ("", "このコマンドはまだ使えません", 1))
        self.assertEqual(run(Play("04"), "chmod 600 missing"),
                         ("", "chmod: cannot access 'missing': No such file or directory", 1))

    def test_symbolic_edits_preserve_other_groups(self):
        play = Play("04")
        for mode, expected in (("a+x", 0o755), ("u=rw", 0o655), ("g-x", 0o645), ("o=", 0o640)):
            self.assertEqual(run(play, f"chmod {mode} {SHIFT}"), ("", "", 0))
            self.assertEqual(play.mode(SHIFT), expected)

    def test_listing_and_read_access(self):
        play = Play("04")
        lines = "-rw-r--r-- 1 trainee ops 39 Dec 18 09:00 README.txt\n-rw-r--r-- 1 trainee ops 46 Dec 18 09:00 shift.txt"
        self.assertEqual(run(play, "ls -l handover"), (lines, "", 0))
        run(play, "cd handover")
        self.assertEqual(run(play, "ls -l"), (lines, "", 0))
        run(play, "chmod 040 shift.txt")
        for command, error in [("cat", "cat: shift.txt"), ("tail", "tail: cannot open 'shift.txt' for reading"), ("grep atlas", "grep: shift.txt")]:
            out, err, rc = run(play, command + " shift.txt")
            self.assertEqual((out, err), ("", error + ": Permission denied"))
            self.assertNotEqual(rc, 0)
        self.assertEqual(run(play, "chmod u+r shift.txt")[2], 0)
        self.assertIn("atlas-sync", run(play, "cat shift.txt")[0])

    def test_modes_and_invalid_targets(self):
        for mode in ("o-r", "o=", "0640", "640"):
            play = Play("04")
            self.assertEqual(run(play, f"chmod {mode} {SHIFT}")[2], 0)
            self.assertEqual(play.mode(SHIFT), 0o640)
            for args in ("600 handover", "600 handover/README.txt", "600 missing",
                         "4640 " + SHIFT, "o+ " + SHIFT, "-R 600 " + SHIFT, "g-w,o-r " + SHIFT):
                self.assertNotEqual(run(play, "chmod " + args)[2], 0)
                self.assertEqual(play.mode(SHIFT), 0o640)

    def test_feedback_reset_and_isolation(self):
        with TestClient(app) as client:
            def start():
                return "/plays/" + client.post("/plays", json={"missionId":"04"}).json()["playId"]
            first, second = start(), start()
            def check(path):
                return client.post(path + "/reports", json={}).json()
            initial = check(second)
            for mode, groups in [("0600", ["グループ"]), ("0660", ["グループ"]), ("0444", ["所有者", "その他"]), ("0777", ["所有者", "グループ", "その他"])]:
                client.post(first + "/commands", json={"input": f"chmod {mode} {SHIFT}"})
                self.assertEqual(check(first)["feedback"], [g + "の権限を確認してください" for g in groups])
                self.assertEqual(check(second), initial)
            client.post(first + "/reset", json={})
            self.assertEqual(check(first), initial)
