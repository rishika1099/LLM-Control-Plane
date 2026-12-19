import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import ci
from pipeline.evals import (ddmin, repair, run_all, suite_intent_routing,
                            suite_replay_diff, suite_structured_repair)


class EvalSuiteTests(unittest.TestCase):
    def test_all_suites_pass_their_gates(self):
        for result in run_all():
            self.assertTrue(result.passed,
                            f"{result.name}: {[c.name for c in result.checks if not c.passed]}")

    def test_structured_repair_and_rejection(self):
        r = suite_structured_repair()
        self.assertEqual(r.metrics["repair_rate_pct"], 100.0)
        self.assertEqual(r.metrics["correct_rejection_pct"], 100.0)
        obj, stages = repair('```json\n{"a": 1,}\n```')
        self.assertEqual(obj, {"a": 1})
        self.assertIn("strip_fence", stages)

    def test_ddmin_finds_one_minimal_trigger(self):
        segs = ["a", "TRIGGER_A", "b", "c", "TRIGGER_B", "d"]
        fails = lambda s: "TRIGGER_A" in s and "TRIGGER_B" in s
        self.assertEqual(ddmin(list(segs), fails), ["TRIGGER_A", "TRIGGER_B"])

    def test_intent_router_declines_out_of_scope(self):
        r = suite_intent_routing()
        self.assertEqual(r.metrics["false_accept_pct"], 0.0)
        self.assertGreaterEqual(r.metrics["in_scope_accuracy_pct"], 80)

    def test_replay_diff_detects_price_perturbation(self):
        r = suite_replay_diff()
        self.assertGreaterEqual(len(r.metrics["outcome_changes"]), 1)

    def test_ci_gate_passes_and_writes_reports(self):
        self.assertEqual(ci.run(), 0)
        for name in ("ci_report.json", "ci_report.md", "junit.xml", "baseline.json"):
            self.assertTrue((ci.REPORTS / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
