import json
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.app import MISSIONS, app, Play, run


class ApiContract(unittest.TestCase):
    def test_live_contract(self):
        examples = json.loads((Path(__file__).resolve().parents[1] / "docs/prototype-api-examples.json").read_text())
        with TestClient(app) as client:
            for scenario in ("mission-01", "mission-02", "mission-03", "unknown-ids", "invalid-json"):
                ids = {}
                for step in examples[scenario]:
                    req, expected = step["request"], step["response"]
                    path = req["path"]
                    for key, value in ids.items():
                        path = path.replace(key, value)
                    with self.subTest(scenario=scenario, path=path, body=req.get("body")):
                        options = ({"content": req["rawBody"], "headers": {"content-type": "application/json"}}
                                   if "rawBody" in req else {"json": req.get("body")})
                        response = client.request(req["method"], path, **options)
                        self.assertEqual(response.status_code, expected["status"])
                        body = dict(expected["body"])
                        key = body.get("playId")
                        if response.status_code == 201:
                            actual = response.json()["playId"]
                            self.assertNotIn(actual, ids.values())
                            ids[key] = actual
                        if key:
                            body["playId"] = ids[key]
                        self.assertEqual(response.json(), body)

    def test_isolated_commands(self):
        play = Play()
        with patch("subprocess.Popen", side_effect=AssertionError), patch("os.system", side_effect=AssertionError):
            for bad in ["cd /; pwd", "$(whoami)", "`id`", "cd / && pwd", "pwd > x"]:
                self.assertEqual(run(play, bad)[2], 2)
                self.assertEqual(play.cwd, "/home/trainee")
            self.assertEqual(run(play, "whoami")[0], "trainee")
            self.assertEqual(run(play, "cd ..")[2], 0)
            self.assertEqual(run(play, "pwd")[0], "/home")

    def test_beginner_inputs(self):
        play = Play()
        for line in ("ｐｗｄ", "pwd　"):
            self.assertIn("半角", run(play, line)[1])
        self.assertEqual(run(play, "pwd extra"), (play.cwd, "", 0))
        self.assertEqual(run(play, "whoami extra"), ("", "whoami: extra operand 'extra'", 1))
        self.assertIn("/tmp", run(play, "cd /tmp")[1])
        self.assertEqual(run(play, "cd //")[2], 0)
        self.assertEqual(play.cwd, "/")

    def test_invalid_payloads(self):
        with TestClient(app) as client:
            pid = client.post("/plays", json={"missionId": "01"}).json()["playId"]
            for path in ("/plays", f"/plays/{pid}/commands", f"/plays/{pid}/reports"):
                for raw in ("[1]", "{", "{}"):
                    r = client.post(path, content=raw, headers={"content-type": "application/json"})
                    self.assertEqual((r.status_code, r.json()), (400, {"error": "invalid_fields"}))

    def test_mission_files_are_isolated(self):
        play = Play("02")
        self.assertEqual(run(play, "cat /home/trainee/handover/README.txt"), ("当日の担当は shift.txt を参照", "", 0))
        for path in ("/etc/passwd", "handover/missing/../shift.txt", "handover/shift.txt/"):
            self.assertNotEqual(run(play, "cat " + path)[2], 0)
            self.assertEqual(play.cwd, "/home/trainee")
        self.assertEqual(run(Play("01"), "ls"), ("", "", 0))
        self.assertNotEqual(run(Play("01"), "cat handover/shift.txt")[2], 0)

    def test_public_catalog_matches_playable_missions(self):
        catalog = Path(__file__).resolve().parents[1] / "missions/catalog.json"
        self.assertEqual(json.loads(catalog.read_text()).keys(), MISSIONS.keys())

    def test_filesystem_diagnostics(self):
        play = Play("02")
        self.assertEqual(run(play, "ls nothing"), ("", "ls: cannot access 'nothing': No such file or directory", 2))
        listing = "handover:\nREADME.txt\nshift.txt"
        self.assertEqual(run(play, "ls handover handover"), (listing + "\n\n" + listing, "", 0))
        self.assertEqual(run(play, "cd ~/nope"), ("", "bash: cd: /home/trainee/nope: No such file or directory", 1))
        self.assertEqual(play.cwd, "/home/trainee")
