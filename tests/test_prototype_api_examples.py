"""Validate the ordered documentation fixtures without starting a server."""
import json
import unittest
from copy import deepcopy
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[1] / "docs/prototype-api-examples.json"


class ContractExamples(unittest.TestCase):
    def test_scenarios(self):
        for scenario, steps in json.loads(EXAMPLES.read_text()).items():
            states = {}
            for index, step in enumerate(steps):
                with self.subTest(scenario=scenario, step=index):
                    request = step["request"]
                    status = step["response"]["status"]
                    body = step["response"]["body"]
                    path = request["path"].split("/")
                    if status == 404:
                        self.assertEqual(body["error"], "mission_not_found" if len(path) == 2 else "play_not_found")
                        continue
                    if status == 201:
                        key = body["playId"]
                        self.assertNotIn(key, states)
                        if len(path) > 2:
                            self.assertEqual(states[path[2]]["status"], "COMPLETED")
                            self.assertEqual(body["missionId"], states[path[2]]["missionId"])
                        self.assertEqual(body["status"], "IN_PROGRESS")
                        self.assertEqual(body["cwd"], "/home/trainee")
                        states[key] = deepcopy(body)
                        continue
                    state = states[path[2]]
                    if request["method"] == "GET":
                        self.assertEqual(body, state)
                    elif path[-1] == "reports":
                        keys = {f["key"] for f in state["fields"]}
                        if keys != set(request["body"]):
                            self.assertEqual((status, body), (400, {"error": "invalid_fields"}))
                        elif state["status"] == "COMPLETED":
                            self.assertEqual(body, {k: state[k] for k in ("status", "explanation")})
                        elif body["status"] == "COMPLETED":
                            state.update(body)
                        else:
                            self.assertTrue(set(body["fieldErrors"]) <= keys)
                    elif path[-1] == "commands":
                        if state["status"] == "COMPLETED":
                            self.assertEqual((status, body), (409, {"error": "play_completed"}))
                        elif body["exitCode"]:
                            self.assertEqual(body["cwd"], state["cwd"])
                            self.assertTrue(body["stderr"])
                        else:
                            state.update({k: body[k] for k in ("cwd", "prompt")})
                    else:
                        self.assertEqual(path[-1], "reset")
                        self.assertEqual(body["playId"], state["playId"])
                        self.assertEqual(body["status"], "IN_PROGRESS")
                        states[path[2]] = deepcopy(body)
