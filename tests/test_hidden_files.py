import unittest

from fastapi.testclient import TestClient

from backend.app import HOME, Play, app, run


class HiddenFiles(unittest.TestCase):
    def test_directory_listings(self):
        play = Play("05")
        run(play, "cd handover")
        names = [".", "..", ".current-shift", "README.txt"]
        self.assertEqual(run(play, "ls"), ("README.txt", "", 0))
        self.assertEqual(run(play, "ls -a"), ("\n".join(names), "", 0))
        self.assertEqual(run(play, "ls -l")[0].count("\n"), 0)
        for option in ("-la", "-al", "-a -l", "-l -a"):
            lines = run(play, "ls " + option)[0].splitlines()
            self.assertEqual([line.split()[-1] for line in lines], names)
            self.assertEqual(lines[:2], ["drwxr-xr-x 2 trainee ops 4096 Dec 18 09:00 " + n for n in names[:2]])
        self.assertEqual(run(play, "ls .current-shift"), (".current-shift", "", 0))

    def test_find_and_quoting(self):
        play = Play("05")
        for command, output in [
            ("find handover", "handover\nhandover/.current-shift\nhandover/README.txt"),
            ("find . -name '.*'", ".\n./handover/.current-shift"),
            ('find handover -name ".current-shif?"', "handover/.current-shift"),
            ("find handover -name missing", ""),
        ]:
            self.assertEqual(run(play, command), (output, "", 0))
        for command in ("ls .*", "cat *.txt", "find handover -name .*", "cat a?"):
            self.assertIn("引用符の外", run(play, command)[1])
        for command in ("find", "find handover -type f", "find missing"):
            self.assertNotEqual(run(play, command)[2], 0)
        self.assertEqual(play.cwd, HOME)

    def test_reset_and_report_without_command_history(self):
        with TestClient(app) as client:
            path = "/plays/" + client.post("/plays", json={"missionId": "05"}).json()["playId"]
            client.post(path + "/commands", json={"input": "cd handover"})
            self.assertEqual(client.post(path + "/reset").json()["cwd"], HOME)
            for answer in ("", "day-ops"):
                self.assertIn("team", client.post(path + "/reports", json={"team": answer}).json()["fieldErrors"])
            result = client.post(path + "/reports", json={"team": " ops-b2 "}).json()
            self.assertEqual(result["status"], "COMPLETED")
