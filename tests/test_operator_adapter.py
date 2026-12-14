import json
import unittest

from examples.operator_adapter import audit, classify


def ack(status, verified, completed):
    result = dict(status=status, verified=verified, action_completed=completed,
                  response_preview="private", exit_code=0)
    return json.dumps(dict(receipt=dict(protocol="hg-operator-ack-v2", schema=1, result=result)))


class OperatorAdapterTests(unittest.TestCase):
    def test_only_fixed_counts(self):
        lines = [ack("ok", True, True), ack("failed", False, False),
                 ack("blocked", False, False), ack("ok", False, True),
                 ack("failed", True, True), ack("ok", None, None), ""]
        self.assertEqual(audit(lines), dict(reported_success=1, reported_failure_or_block=2,
                                            review=2, unscorable=1))

    def test_invalid_inputs(self):
        valid = ack("ok", True, True)
        for line in [b"\xff", "{", "[]", "null", ack("ok", 1, True),
                     ack("ok", "false", True), ack("unknown", True, True),
                     valid.replace("v2", "v1"), valid.replace('"schema": 1', '"schema": true'),
                     valid.replace('"status":', '"status":"failed","status":')]:
            with self.subTest(line=line):
                self.assertEqual(classify(line), "unscorable")
