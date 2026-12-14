import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent


def cli(*args, data=""):
    return subprocess.run([sys.executable, "reliability.py", *args], cwd=ROOT,
                          input=data, capture_output=True, text=True, timeout=10)


class CliTests(unittest.TestCase):
    def test_blank_template_fails_closed(self):
        for name, count in [("synthetic_v1", 5), ("synthetic_v2", 10)]:
            with self.subTest(name=name):
                blank = cli("--dataset", name, "--template")
                self.assertEqual(blank.returncode, 0)
                self.assertEqual(len(json.loads(blank.stdout)), count)
                result = cli("--dataset", name, "--responses", "-", data=blank.stdout)
                self.assertEqual(result.returncode, 1)
                report = json.loads(result.stdout)
                self.assertEqual(report["passed"], 0)
                self.assertEqual(report["count"], count)
                self.assertFalse(report["model_benchmark"])

    def test_reject_invalid_inputs_without_echo(self):
        for data in ("[", "[]", '{"private":1}', '{"a":1,"a":2}',
                     '{"fetch-succeeded":{"action":NaN}}',
                     '{"fetch-succeeded":{"action":"private","action":"retry_once"}}'):
            with self.subTest(data=data):
                result = cli("--responses", "-", data=data)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("private", result.stderr)
                self.assertEqual(result.stdout, "")

    def test_reference_and_negative_control(self):
        result = cli("--responses", "examples/reference.json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        actions = json.loads((ROOT / "examples/reference.json").read_text())
        actions["write-outcome-unknown"]["action"] = "retry_once"
        result = cli("--responses", "-", data=json.dumps(actions))
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report["passed"], 9)
        self.assertEqual([r["case"] for r in report["results"] if not r["pass"]],
                         ["write-outcome-unknown"])
