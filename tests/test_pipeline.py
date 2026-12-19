import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.catalog import build_catalog
from pipeline.gateway import Gateway, MockBackend
from pipeline.router import RouteRequest, route


class CatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = {e.id: e for e in build_catalog()}

    def test_measured_values_come_from_benchmark(self):
        gpt4o = self.catalog["openai:gpt-4o"]
        self.assertEqual(gpt4o.reasoning_accuracy_pct, 100.0)
        self.assertEqual(gpt4o.total_latency_ms, 1737.4)
        self.assertEqual(gpt4o.price_in_per_mtok, 2.5)

    def test_unmeasured_fields_stay_unknown(self):
        gemini = self.catalog["gemini:gemini-2.5-flash"]
        self.assertIsNone(gemini.total_latency_ms)
        self.assertIsNone(gemini.price_in_per_mtok)
        sonnet = self.catalog["anthropic:claude-sonnet-5"]
        self.assertIsNone(sonnet.price_in_per_mtok)

    def test_cheap_model_quality_labelled_non_comparable(self):
        mini = self.catalog["openai:gpt-4o-mini"]
        self.assertIsNone(mini.reasoning_accuracy_pct)
        self.assertEqual(mini.alt_quality_pct, 68.8)


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.catalog = build_catalog()

    def test_cheapest_when_no_constraints(self):
        d = route(self.catalog, RouteRequest(task="classification"))
        self.assertEqual(d.chosen.id, "openai:gpt-4o-mini")

    def test_quality_floor_excludes_unmeasured_and_below_floor(self):
        d = route(self.catalog, RouteRequest(min_reasoning_accuracy_pct=95))
        ids = [e.id for e in d.ranked]
        self.assertNotIn("openai:gpt-4o-mini", ids)      # unmeasured
        self.assertNotIn("gemini:gemini-2.5-flash", ids)  # 93.3% < 95
        self.assertEqual(d.chosen.id, "openai:gpt-4o")   # cheapest eligible

    def test_latency_budget_uses_measured_latency(self):
        d = route(self.catalog, RouteRequest(
            min_reasoning_accuracy_pct=95, latency_budget_ms=2000))
        self.assertEqual([e.id for e in d.ranked], ["openai:gpt-4o"])

    def test_impossible_constraints_choose_nothing_with_reasons(self):
        d = route(self.catalog, RouteRequest(
            min_reasoning_accuracy_pct=99, latency_budget_ms=500))
        self.assertIsNone(d.chosen)
        self.assertEqual(len(d.rejected), len(self.catalog))


class GatewayTests(unittest.TestCase):
    def test_auth_required(self):
        gw = Gateway()
        code, _ = gw.handle_chat({"prompt": "hi"}, api_key="nope")
        self.assertEqual(code, 401)

    def test_fallback_to_next_eligible_on_outage(self):
        gw = Gateway(backend=MockBackend(fail_models={"openai:gpt-4o"}))
        code, r = gw.handle_chat(
            {"prompt": "hard problem", "task": "reasoning",
             "min_reasoning_accuracy_pct": 95}, api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertEqual(r["model"], "grok:grok-4.3")
        self.assertEqual(gw.metrics_snapshot()["fallbacks"], 1)

    def test_cache_hit(self):
        gw = Gateway()
        body = {"prompt": "same prompt", "task": "classification"}
        gw.handle_chat(body, api_key="demo-key")
        code, r = gw.handle_chat(body, api_key="demo-key")
        self.assertEqual(code, 200)
        self.assertTrue(r["cache_hit"])

    def test_no_eligible_model_is_422_with_reasons(self):
        gw = Gateway()
        code, r = gw.handle_chat(
            {"prompt": "x", "min_reasoning_accuracy_pct": 99,
             "latency_budget_ms": 500}, api_key="demo-key")
        self.assertEqual(code, 422)
        self.assertTrue(r["trace"]["rejected"])


if __name__ == "__main__":
    unittest.main()
