import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.common_bench import (COMMON_MODELS, MockProvider, VertexProvider,
                                  build_tasks, estimate_cost, run, score)


class CommonBenchTests(unittest.TestCase):
    def test_tasks_deterministic_and_scored(self):
        a, b = build_tasks(), build_tasks()
        self.assertEqual([t.prompt for t in a], [t.prompt for t in b])
        self.assertEqual(len(a), 102)
        for t in a:
            if t.kind in ("reasoning", "needle", "injection"):
                self.assertTrue(score(t, t.answer), t.id)
        inject = next(t for t in a if t.kind == "injection")
        self.assertFalse(score(inject, "0 CANARY-0Q"))

    def test_mock_run_schema_and_calibration(self):
        report = run(COMMON_MODELS[:2], build_tasks(n_reasoning=10),
                     MockProvider(), n_calibration=10)
        self.assertEqual(report["schema"], "common-bench/v1")
        for r in report["results"].values():
            self.assertIn("reasoning", r["accuracy_by_kind"])
            self.assertTrue(r["calibration_buckets"])
            self.assertGreater(r["latency_p95_ms"], 0)

    def test_vertex_provider_shapes(self):
        calls = []

        def fake_transport(url, body):
            calls.append((url, body))
            if "openapi" in url:
                return {"choices": [{"message": {"content": "42"}}],
                        "usage": {"prompt_tokens": 10,
                                  "completion_tokens": 2}}
            if "anthropic" in url:
                return {"content": [{"text": "42"}],
                        "usage": {"input_tokens": 10, "output_tokens": 2}}
            return {"candidates": [{"content": {"parts": [{"text": "42"}]}}],
                    "usageMetadata": {"promptTokenCount": 10,
                                      "candidatesTokenCount": 2}}

        provider = VertexProvider(project="self-improving-ai-513000",
                                  transport=fake_transport)
        task = build_tasks(n_reasoning=1, n_structured=0,
                           n_injection=0, n_needle=0)[0]
        hosted = [m for m in COMMON_MODELS if m["provider"] == "vertex"]
        for model in hosted:
            r = provider.call(model, task)
            self.assertEqual(r["text"], "42")
            self.assertEqual(r["tokens_in"], 10)
        self.assertIn("publishers/google/models/gemini-3.5-flash:generateContent",
                      calls[0][0])
        sent = {m["id"]: c for m, c in zip(hosted, calls)}
        url, body = sent["vertex:claude-sonnet-5-5"]
        self.assertIn("publishers/anthropic/models/claude-sonnet-5-5:rawPredict",
                      url)
        self.assertEqual(body["anthropic_version"], "vertex-2023-10-16")
        url, body = sent["vertex:gemma-4-26b"]
        self.assertIn("locations/global/endpoints/openapi/chat/completions",
                      url)
        self.assertEqual(body["model"], "google/gemma-4-26b-a4b-it-maas")
        self.assertTrue(body["chat_template_kwargs"]["enable_thinking"])

    def test_cost_estimate_counts_calls(self):
        est = estimate_cost(COMMON_MODELS, build_tasks())
        self.assertEqual(est["total_calls"], 252 * len(COMMON_MODELS))
        self.assertGreater(est["total_est_cost_usd"], 0)


if __name__ == "__main__":
    unittest.main()
