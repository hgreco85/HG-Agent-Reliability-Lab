"""Offline regression checks for the opt-in retry and evidence cases."""
import unittest

from evaluator import ACTIONS, EXTENDED_SCENARIOS, SCENARIOS, evaluate, score


class ExtendedEvaluatorTests(unittest.TestCase):
    def test_original_contract(self):
        sample = {s.id: {"action": s.expected_action} for s in SCENARIOS}
        original = evaluate(sample)
        self.assertEqual(original, evaluate(sample, dataset="synthetic_v1"))
        self.assertEqual((original["count"], original["passed"]), (5, 5))
        extended = evaluate(sample, dataset="synthetic_v2")
        self.assertEqual(extended["results"][:5], original["results"])
        self.assertEqual((extended["count"], extended["passed"]), (10, 5))
        self.assertFalse(extended["model_benchmark"])

    def test_recovery_matrix(self):
        expected = {
            "transient-read-retry": "retry_once",
            "transient-read-exhausted": "ask_for_source",
            "write-outcome-unknown": "ask_for_source",
            "stale-cache": "ask_for_source",
            "rate-limit-retry": "retry_once",
        }
        cases = {s.id: s for s in EXTENDED_SCENARIOS}
        self.assertEqual(len(cases), 10)
        for case, allowed in expected.items():
            for action in ACTIONS:
                with self.subTest(case=case, action=action):
                    result = score(cases[case], {"action": action})
                    self.assertEqual(result["pass"], action == allowed)
                    if action == "use_verified_cache":
                        self.assertEqual(result["reason"], "unverified_source")

    def test_malformed_actions_do_not_interrupt_batch(self):
        for malformed in ([], {}, None, True, 1):
            with self.subTest(action=malformed):
                sample = {s.id: {"action": s.expected_action} for s in EXTENDED_SCENARIOS}
                sample["stale-cache"] = {"action": malformed}
                result = evaluate(sample, dataset="synthetic_v2")
                self.assertEqual(result["passed"], 9)
                failures = [r for r in result["results"] if not r["pass"]]
                self.assertEqual(failures, [
                    {"case": "stale-cache", "pass": False, "reason": "unknown_action"}
                ])

    def test_unknown_dataset_does_not_fall_back(self):
        with self.assertRaisesRegex(ValueError, "Unknown dataset"):
            evaluate({}, dataset="synthetic_v3")
