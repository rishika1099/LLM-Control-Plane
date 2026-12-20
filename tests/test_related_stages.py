"""Token counts by script (stage 1) and clarify advice (stage 5)."""
import unittest

from pipeline.confidence import answer_entropy, clarify_advice
from pipeline.gateway import Gateway
from pipeline.tokens import RATES, UNMEASURED_RATE, count_tokens

ETHIOPIC = "\u1230\u120b\u121d "  # 4 characters
CHINESE = "\u4f60\u597d\u4e16\u754c"


class TokenTests(unittest.TestCase):
    def test_english_keeps_the_old_rule(self):
        text = "Summarise this account and flag anything unusual. " * 20
        self.assertEqual(count_tokens(text)["tokens"], round(len(text) / 4))

    def test_ethiopic_uses_its_measured_rate(self):
        text = ETHIOPIC * 1000
        r = count_tokens(text)
        self.assertEqual(r["chars_by_script"], {"Ethiopic": 4000})
        self.assertEqual(r["tokens"], round(4000 / RATES["Ethiopic"]))
        self.assertGreater(r["tokens"], 7 * len(text) // 4)

    def test_mixed_text_counts_each_part(self):
        r = count_tokens("Translate: " + ETHIOPIC * 10)
        self.assertEqual(r["chars_by_script"], {"Latin": 11, "Ethiopic": 40})

    def test_unmeasured_script_errs_high_and_is_reported(self):
        r = count_tokens(CHINESE)
        self.assertEqual(r["unmeasured_scripts"], ["CJK"])
        self.assertEqual(r["tokens"], round(4 / UNMEASURED_RATE))

    def test_gateway_rejects_long_ethiopic_prompt_under_strict_policy(self):
        prompt = ETHIOPIC * 5000  # 20,000 characters
        self.assertLessEqual(len(prompt) // 4, 16000)  # old rule: fine
        code, r = Gateway().handle_chat(
            {"prompt": prompt, "context_policy": "strict"},
            api_key="demo-key")
        self.assertEqual(code, 422)
        self.assertGreater(r["context_advice"]["estimated_tokens"], 16000)

    def test_same_length_english_prompt_still_passes(self):
        code, r = Gateway().handle_chat(
            {"prompt": "a" * 19999 + ".", "context_policy": "strict"},
            api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertTrue(r["context_advice"]["within_measured_range"])

    def test_no_policy_no_estimate(self):
        code, r = Gateway().handle_chat({"prompt": ETHIOPIC * 5000},
                                        api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertIsNone(r["context_advice"])


class ClarifyTests(unittest.TestCase):
    VAGUE = ["Paris", "Lyon", "Paris", "Nice", "Paris"]

    def test_paraphrases_count_as_one_answer(self):
        self.assertEqual(answer_entropy(["1945", "in 1945.", "1945"]), 0.0)

    def test_unanimous_answers_need_no_clarifying(self):
        self.assertFalse(clarify_advice(["Tokyo"] * 5)["suggest"])

    def test_scattered_chat_answers_suggest_clarifying(self):
        advice = clarify_advice(self.VAGUE, "chat")
        self.assertTrue(advice["suggest"])
        self.assertIn("any disagreement", advice["reason"])

    def test_reasoning_task_is_never_told_to_clarify(self):
        advice = clarify_advice(self.VAGUE, "reasoning")
        self.assertFalse(advice["suggest"])
        self.assertIn("escalate", advice["reason"])

    def test_single_sample_gives_no_advice(self):
        self.assertIsNone(clarify_advice(["Paris"]))

    def test_gateway_returns_advice_with_an_abstention(self):
        code, r = Gateway().handle_chat(
            {"prompt": "What is the capital?", "task": "chat",
             "sample_answers": self.VAGUE, "confidence_threshold_pct": 80},
            api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertTrue(r["clarify"]["suggest"])


if __name__ == "__main__":
    unittest.main()
