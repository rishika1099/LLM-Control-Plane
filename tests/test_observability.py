import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pipeline.catalog import build_catalog
from pipeline.gateway import Gateway, MockBackend
from pipeline.observability import (analyse, minimize_trace, replay_traces,
                                    scenario_trace, summarize)
from pipeline.tracing import events_from_dicts, render_trace, to_jsonl


def run_gateway():
    gw = Gateway(backend=MockBackend(fail_models={"openai:gpt-4o"}))
    gw.handle_chat({"prompt": "Classify this", "task": "classification"},
                   api_key="demo-key")
    gw.handle_chat({"prompt": "hard", "task": "reasoning",
                    "min_reasoning_accuracy_pct": 95}, api_key="demo-key")
    gw.handle_chat({"prompt": "impossible", "task": "reasoning",
                    "min_reasoning_accuracy_pct": 99,
                    "latency_budget_ms": 500}, api_key="demo-key")
    return gw


class TraceTests(unittest.TestCase):
    def test_every_request_records_structured_trace(self):
        gw = run_gateway()
        self.assertEqual(len(gw.traces), 3)
        for t in gw.traces:
            kinds = {e["kind"] for e in t["events"]}
            self.assertTrue({"request", "route"} <= kinds)
            self.assertTrue({"response", "error"} & kinds)
            self.assertIn("outcome", t)
            self.assertIn("request", t)

    def test_fallback_attempts_are_spans(self):
        gw = run_gateway()
        attempts = [e for e in gw.traces[1]["events"] if e["kind"] == "attempt"]
        self.assertEqual([a["status"] for a in attempts], ["error", "ok"])

    def test_summary_and_render_and_jsonl(self):
        gw = run_gateway()
        s = summarize(gw.traces)
        self.assertEqual(s["traces"], 3)
        self.assertEqual(s["fallback_traces"], 1)
        self.assertIn("route:decision", render_trace(gw.traces[1]))
        self.assertEqual(len(to_jsonl(gw.traces).splitlines()),
                         sum(len(t["events"]) for t in gw.traces))


class DeadlockTests(unittest.TestCase):
    def test_scenarios(self):
        expected = {"healthy": 0, "deadlock": 1, "livelock": 1,
                    "duplicate": 1, "lost_update": 1}
        for name, count in expected.items():
            events = events_from_dicts(scenario_trace(name)["events"])
            self.assertEqual(len(analyse(events)), count, name)

    def test_minimize_deadlock_trace(self):
        events = events_from_dicts(scenario_trace("deadlock")["events"])
        minimal = minimize_trace(events, "cyclic_wait")
        self.assertEqual(len(minimal), 2)
        self.assertTrue(analyse(minimal))


class ReplayTests(unittest.TestCase):
    def test_replay_detects_outcome_change_under_price_change(self):
        gw = Gateway()  # healthy recording: price change flips the outcome
        gw.handle_chat({"prompt": "hard", "task": "reasoning",
                        "min_reasoning_accuracy_pct": 95}, api_key="demo-key")
        perturbed = copy.deepcopy(build_catalog())
        for e in perturbed:
            if e.id == "openai:gpt-4o":
                e.price_in_per_mtok *= 4
                e.price_out_per_mtok *= 4
        replay = replay_traces(
            gw.traces, lambda: Gateway(catalog=perturbed, backend=MockBackend()))
        self.assertGreaterEqual(replay["outcome_changes"], 1)


if __name__ == "__main__":
    unittest.main()
