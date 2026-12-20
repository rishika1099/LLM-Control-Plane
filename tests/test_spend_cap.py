"""The spend cap and resume cache, tested without any real call."""
import contextlib
import io
import json
import os
import tempfile
import threading
import unittest

from pipeline.common_bench import (COMMON_MODELS, BudgetExceeded, CallStore,
                                   LocalProvider, NotBilled, ReplayProvider,
                                   VertexProvider, build_tasks, run)

HARD = dict(n_reasoning=0, n_structured=0, n_injection=0, n_needle=0)
PRICED = {"id": "t:m", "track": "hosted", "provider": "vertex", "model": "m",
          "price_in": 0.0, "price_out": 1.0, "max_tokens": 100_000,
          "est_out": 10}  # worst case: $0.10 a call


class Fake:
    def __init__(self, tokens_out=100_000, error=None):
        self.calls, self.tokens_out, self.error = 0, tokens_out, error
        self.lock = threading.Lock()

    def call(self, model, task, sample_idx=0, temperature=0.0):
        with self.lock:
            self.calls += 1
        if self.error:
            raise self.error
        return {"text": task.answer, "tokens_in": 0,
                "tokens_out": self.tokens_out, "latency_ms": 1.0}


class SpendCapTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = os.path.join(d.name, "calls.jsonl")
        self.tasks = build_tasks(n_hard=40, **HARD)

    def test_parallel_calls_never_pass_the_cap(self):
        fake = Fake()
        store = CallStore(fake, self.path, cap_usd=1.0)
        report = run([PRICED], self.tasks, store, n_calibration=0,
                     concurrency=8)
        self.assertLessEqual(store.spent, 1.0 + 1e-9)
        self.assertLessEqual(fake.calls, 10)
        self.assertEqual(report["results"], {})
        self.assertIn("cap", report["incomplete"]["t:m"])

    def test_cap_counts_earlier_runs(self):
        CallStore(Fake(), self.path, 1.0).call(PRICED, self.tasks[0])
        store = CallStore(Fake(), self.path, cap_usd=0.15)
        self.assertAlmostEqual(store.spent, 0.10)
        with self.assertRaises(BudgetExceeded):
            store.call(PRICED, self.tasks[1])

    def test_resume_reuses_paid_replies(self):
        first = CallStore(Fake(10), self.path, 1.0).call(PRICED, self.tasks[0])
        fake = Fake(10)
        store = CallStore(fake, self.path, 1.0)
        self.assertEqual(store.call(PRICED, self.tasks[0]), first)
        self.assertEqual(fake.calls, 0)
        # Any changed setting is a different call, not a cache hit.
        store.call({**PRICED, "max_tokens": 50}, self.tasks[0])
        store.call(PRICED, self.tasks[0], temperature=0.7)
        self.assertEqual(fake.calls, 2)

    def test_refused_calls_are_free_and_lost_calls_are_not(self):
        store = CallStore(Fake(error=NotBilled("404")), self.path, 1.0)
        with self.assertRaises(NotBilled):
            store.call(PRICED, self.tasks[0])
        self.assertEqual((store.spent, round(store.reserved, 9)), (0.0, 0.0))
        store = CallStore(Fake(error=TimeoutError()), self.path, 1.0)
        with self.assertRaises(TimeoutError):
            store.call(PRICED, self.tasks[0])
        self.assertAlmostEqual(store.spent, 0.30)
        with open(self.path) as f:
            self.assertEqual(len([json.loads(x) for x in f]), 3)

    def test_marketplace_models_are_on_hold(self):
        for m in COMMON_MODELS:
            if "claude" in m["id"] or "grok" in m["id"]:
                self.assertIn("Marketplace", m["hold"], m["id"])

    def test_truncated_gemini_reply_is_wrong_not_a_crash(self):
        provider = VertexProvider(project="p", transport=lambda u, b: {
            "candidates": [{"finishReason": "MAX_TOKENS", "content": {}}],
            "usageMetadata": {"thoughtsTokenCount": 8192}})
        r = provider.call(COMMON_MODELS[0], self.tasks[0])
        self.assertEqual((r["text"], r["truncated"]), ("", True))

    def test_local_provider_stays_on_this_machine(self):
        seen = []

        def transport(url, body):
            seen.append(url)
            return {"choices": [{"message": {"content": "42"}}], "usage": {}}

        model = next(m for m in COMMON_MODELS if m["provider"] == "local")
        LocalProvider(transport=transport).call(model, self.tasks[0])
        self.assertTrue(seen[0].startswith("http://127.0.0.1:"))


class ReplayTests(unittest.TestCase):
    """The published reports must follow from the saved replies."""
    STORES = [f"data/common_bench_calls{s}.jsonl"
              for s in ("", "_gemma", "_local")]

    def check(self, suite, tasks, n_calibration):
        with open(f"data/common_bench_v2_{suite}_2026-12-20.json") as f:
            published = json.load(f)
        models = [m for m in COMMON_MODELS if m["id"] in published["models"]]
        with contextlib.redirect_stdout(io.StringIO()):
            report = run(models, tasks, ReplayProvider(self.STORES),
                         n_calibration=n_calibration)
        self.assertEqual(len(published["results"]), 9)
        self.assertEqual(report["results"], published["results"])
        self.assertEqual(set(report["incomplete"]),
                         set(published["incomplete"]))

    def test_hard_report_matches_saved_replies(self):
        self.check("hard", build_tasks(n_hard=120, **HARD), 60)

    def test_easy_report_matches_saved_replies(self):
        self.check("easy", build_tasks(), 0)


if __name__ == "__main__":
    unittest.main()
