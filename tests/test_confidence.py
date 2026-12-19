import unittest

from pipeline.confidence import (assess, context_budget, escalation_target,
                                 plan_architecture)
from pipeline.gateway import Gateway


class CalibrationTests(unittest.TestCase):
    def test_unanimous_cheap_model_is_not_confident(self):
        v = assess([42] * 5, "openai:gpt-4o-mini", 80)
        self.assertEqual(v["decision"], "escalate")
        self.assertEqual(v["calibrated_accuracy_pct"], 33.3)

    def test_unanimous_grok_answers(self):
        v = assess([42] * 5, "grok:grok-4.3", 80)
        self.assertEqual(v["decision"], "answer")
        self.assertEqual(v["calibrated_accuracy_pct"], 100.0)

    def test_unmeasured_model_and_thin_bucket(self):
        self.assertEqual(assess([42] * 5, "openai:gpt-4o", 80)["decision"],
                         "unmeasured")
        self.assertEqual(
            assess([42, 42, 1, 2, 3], "openai:gpt-4o-mini", 80)["decision"],
            "unmeasured")

    def test_escalation_skips_unmeasured_models(self):
        target = escalation_target(
            ["openai:gpt-4o-mini", "openai:gpt-4o", "grok:grok-4.3"],
            [42] * 5, 80, exclude="openai:gpt-4o-mini")
        self.assertEqual(target, "grok:grok-4.3")


class BudgetTests(unittest.TestCase):
    def test_cheapest_feasible_architecture(self):
        plan = plan_architecture(token_budget=400, min_accuracy_pct=65)
        self.assertTrue(plan["feasible"])
        self.assertEqual(plan["chosen"]["architecture"], "plan-execute")

    def test_infeasible_budget(self):
        self.assertFalse(
            plan_architecture(token_budget=400, min_accuracy_pct=80)["feasible"])

    def test_context_range(self):
        self.assertTrue(context_budget(16000)["within_measured_range"])
        self.assertFalse(context_budget(64000)["within_measured_range"])


class GatewayConfidenceTests(unittest.TestCase):
    def test_gateway_escalates_and_accounts_both_calls(self):
        gw = Gateway()
        code, r = gw.handle_chat(
            {"prompt": "hard arithmetic", "task": "reasoning",
             "sample_answers": [42] * 5, "confidence_threshold_pct": 80},
            api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertEqual(r["model"], "grok:grok-4.3")
        self.assertEqual(r["escalated_from"], "openai:gpt-4o-mini")
        self.assertEqual(gw.metrics["confidence"]["escalations"], 1)
        self.assertEqual(
            gw.metrics["per_model"]["openai:gpt-4o-mini"]["calls"], 1)

    def test_gateway_abstains_without_calibrated_target(self):
        gw = Gateway()
        code, r = gw.handle_chat(
            {"prompt": "hard", "sample_answers": [42, 42, 42, 7, 9],
             "confidence_threshold_pct": 80}, api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertTrue(r["abstained"])
        self.assertIsNone(r["text"])

    def test_gateway_budget_and_context_gates(self):
        gw = Gateway()
        code, _ = gw.handle_chat(
            {"prompt": "plan", "token_budget": 400,
             "min_architecture_accuracy_pct": 80}, api_key="demo-key")
        self.assertEqual(code, 422)
        code, _ = gw.handle_chat(
            {"prompt": "long", "context_tokens": 64000,
             "context_policy": "strict"}, api_key="demo-key")
        self.assertEqual(code, 422)


if __name__ == "__main__":
    unittest.main()
