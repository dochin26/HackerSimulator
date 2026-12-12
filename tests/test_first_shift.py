import json
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from backend.app import app, Play, run


class FirstShift(unittest.TestCase):
    def test_live_contract(self):
        examples = json.loads((Path(__file__).resolve().parents[1] / "docs/prototype-api-examples.json").read_text())
        with TestClient(app) as client:
            for scenario in ("mission-01", "unknown-ids"):
                ids = {}
                for step in examples[scenario]:
                    req, expected = step["request"], step["response"]
                    path = req["path"]
                    for key, value in ids.items():
                        path = path.replace(key, value)
                    with self.subTest(scenario=scenario, path=path, body=req.get("body")):
                        response = client.request(req["method"], path, json=req.get("body"))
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
