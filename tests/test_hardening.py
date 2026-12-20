"""Regression tests for the benchmark, gateway, CI and provenance fixes."""
import json
import re
import sys
import tempfile
import unittest
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline import ci, dashboard, provenance
from pipeline.common_bench import (COMMON_MODELS, VertexProvider, build_tasks,
                                   estimate_cost, run, score, vote_key)
from pipeline.evals import suite_catalog_integrity
from pipeline.gateway import CircuitBreaker, Gateway, MockBackend, TokenBucket

HARD = dict(n_reasoning=0, n_structured=0, n_injection=0, n_needle=0)


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class BenchmarkTests(unittest.TestCase):
    def test_sequential_percent_keys_are_exact(self):
        seen = 0
        for task in build_tasks(n_hard=120, **HARD):
            m = re.match(r"A price of (\d+) rises (\d+)%, then falls (\d+)%",
                         task.prompt)
            if not m:
                continue
            seen += 1
            start, up, down = map(int, m.groups())
            exact = (Fraction(start) * (100 + up) * (100 - down) * (100 + up)
                     / 10 ** 6)
            self.assertEqual(Fraction(task.answer), exact, task.id)
            self.assertTrue(score(task, f"{float(exact):.2f}"))
        self.assertEqual(seen, 12)

    def test_votes_ignore_formatting(self):
        task = build_tasks(n_hard=1, **HARD)[0]
        for text in ("1234", "**1,234**", "1234.", "Answer: 1,234",
                     "First 17 x 3 = 51, so the total is 1234"):
            self.assertEqual(vote_key(task, text), "1234.00", text)
        self.assertNotEqual(vote_key(task, "1235"), vote_key(task, "1234"))

    def test_same_answer_in_five_formats_is_unanimous(self):
        formats = ["{}", "**{}**", "{}.", "Answer: {}", "The answer is {}"]

        class Provider:
            calls = 0

            def call(self, model, task, sample_idx=0, temperature=0.0):
                self.calls += 1
                return {"text": formats[sample_idx].format(task.answer),
                        "tokens_in": 1, "tokens_out": 1, "latency_ms": 1}

        tasks, provider = build_tasks(n_hard=120, **HARD), Provider()
        models = COMMON_MODELS[:1]
        report = run(models, tasks, provider, n_calibration=60)
        self.assertEqual(
            report["results"][models[0]["id"]]["calibration_buckets"],
            {"100": {"accuracy_pct": 100.0, "n": 60}})
        # The estimate guards spending, so it must match what is really sent.
        estimate = estimate_cost(models, tasks, n_calibration=60)
        self.assertEqual(estimate["total_calls"], provider.calls)
        self.assertEqual(len(report["records"]), provider.calls)

    def test_gemini_thinking_tokens_are_costed(self):
        provider = VertexProvider(project="p", transport=lambda url, body: {
            "candidates": [{"content": {"parts": [{"text": "1"}]}}],
            "usageMetadata": {"promptTokenCount": 10,
                              "candidatesTokenCount": 2,
                              "thoughtsTokenCount": 500}})
        r = provider.call(COMMON_MODELS[0], build_tasks(n_hard=1, **HARD)[0])
        self.assertEqual(r["tokens_out"], 502)


class FlakyBackend(MockBackend):
    """Fails the first `n` calls, then works."""

    def __init__(self, n):
        super().__init__()
        self.n, self.calls = n, 0

    def call(self, *args, **kwargs):
        self.calls += 1
        if self.calls <= self.n:
            raise RuntimeError("blip")
        return super().call(*args, **kwargs)


class GatewayResilienceTests(unittest.TestCase):
    BODY = {"prompt": "hard problem", "task": "reasoning",
            "min_reasoning_accuracy_pct": 95}

    def test_transient_failure_is_retried_on_the_same_model(self):
        gw = Gateway(backend=FlakyBackend(2))
        code, r = gw.handle_chat(self.BODY, "demo-key")
        self.assertEqual((code, r["model"]), (200, "openai:gpt-4o"))
        m = gw.metrics_snapshot()
        self.assertEqual((m["retries"], m["fallbacks"]), (2, 0))

    def test_breaker_opens_then_recovers(self):
        clock = Clock()
        backend = MockBackend(fail_models={"openai:gpt-4o"})
        gw = Gateway(backend=backend, breaker_threshold=3,
                     breaker_cooldown_s=2.0, clock=clock)
        gw.handle_chat({**self.BODY, "prompt": "a"}, "demo-key")
        self.assertEqual(gw.breakers["openai:gpt-4o"].state, "open")
        _, r = gw.handle_chat({**self.BODY, "prompt": "b"}, "demo-key")
        self.assertEqual(r["model"], "grok:grok-4.3")
        self.assertIn("circuit open", r["trace"]["attempts"][0]["error"])
        self.assertEqual(gw.metrics_snapshot()["breaker_rejects"], 1)
        backend.fail_models, clock.now = set(), 2.5
        _, r = gw.handle_chat({**self.BODY, "prompt": "c"}, "demo-key")
        self.assertEqual(r["model"], "openai:gpt-4o")
        self.assertEqual(gw.breakers["openai:gpt-4o"].state, "closed")

    def test_half_open_allows_one_probe_and_failure_reopens(self):
        clock = Clock()
        b = CircuitBreaker(threshold=1, cooldown_s=1.0, clock=clock)
        b.record(False)
        self.assertFalse(b.allow())
        clock.now = 1.5
        self.assertTrue(b.allow())
        self.assertFalse(b.allow())
        b.record(False)
        self.assertEqual(b.state, "open")

    def test_rate_limit_refills(self):
        clock = Clock()
        bucket = TokenBucket(rate_per_s=1, burst=2, clock=clock)
        self.assertEqual([bucket.allow() for _ in range(3)],
                         [True, True, False])
        clock.now = 1.0
        self.assertTrue(bucket.allow())
        gw = Gateway(rate_per_s=1, burst=1, clock=Clock())
        codes = [gw.handle_chat({"prompt": p}, "demo-key")[0] for p in "ab"]
        self.assertEqual(codes, [200, 429])

    def test_cache_entries_expire(self):
        clock = Clock()
        gw = Gateway(clock=clock)
        hits = []
        for now in (0, 60, 200):
            clock.now = now
            hits.append(gw.handle_chat({"prompt": "x"}, "demo-key")[1]["cache_hit"])
        self.assertEqual(hits, [False, True, False])

    def test_oversized_prompt_rejected(self):
        code, _ = Gateway().handle_chat({"prompt": "x" * 60_001}, "demo-key")
        self.assertEqual(code, 400)


class CiTests(unittest.TestCase):
    def test_benchmark_age_is_not_a_regression_but_still_goes_stale(self):
        baseline = json.loads((ci.REPORTS / "baseline.json").read_text())
        bench = json.loads((ci.ROOT / "data/benchmark_results.json").read_text())
        made = date.fromisoformat(bench["generated_at"][:10])
        fine = suite_catalog_integrity(today=made + timedelta(days=170))
        self.assertTrue(fine.passed)
        self.assertEqual(ci._regressions([fine], baseline), [])
        self.assertFalse(
            suite_catalog_integrity(today=made + timedelta(days=181)).passed)


class ProvenanceTests(unittest.TestCase):
    def test_every_copied_value_matches(self):
        self.assertEqual([c for c in provenance.verify() if not c["ok"]], [])

    def test_drift_is_detected(self):
        self.assertFalse(provenance._check("x", "r", 33.3, 80.0)["ok"])
        self.assertFalse(provenance._check("x", "r", [1, 2], [2, 1])["ok"])


class DashboardTests(unittest.TestCase):
    def test_builds_one_self_contained_file(self):
        with tempfile.TemporaryDirectory() as d:
            html = dashboard.build(Path(d) / "index.html").read_text()
        self.assertNotIn("__DATA__", html)
        self.assertIsNone(re.search(r'<(script|link|img)[^>]+(src|href)=', html))
        raw = re.search(r'type="application/json">(.*?)</script>', html, re.S)
        data = json.loads(raw.group(1).replace("<\\/", "</"))
        self.assertEqual(len(data["repos"]), 22)
        self.assertEqual(len(data["routes"]), 96)
        # the README's headline case: one eligible model, and it is down
        case = data["routes"][dashboard.route_key(95, 2000, False,
                                                  "openai:gpt-4o")]
        self.assertEqual((case["code"], case["model"]), (502, None))


if __name__ == "__main__":
    unittest.main()
