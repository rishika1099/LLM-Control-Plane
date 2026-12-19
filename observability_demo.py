"""Stage 7 demo: traces -> summary, deadlock detection, minimization, replay.

    python3 observability_demo.py
"""
import copy
import json

from pipeline.catalog import build_catalog
from pipeline.gateway import Gateway, MockBackend
from pipeline.observability import (analyse, minimize_trace, replay_traces,
                                    scenario_trace, summarize)
from pipeline.tracing import events_from_dicts, render_trace


def main():
    gw = Gateway(backend=MockBackend(fail_models={"openai:gpt-4o"}))
    for body in ({"prompt": "Classify this ticket: password reset loop",
                  "task": "classification"},
                 {"prompt": "A train travels...", "task": "reasoning",
                  "min_reasoning_accuracy_pct": 95},
                 {"prompt": "Prove it fast", "task": "reasoning",
                  "min_reasoning_accuracy_pct": 99, "latency_budget_ms": 500},
                 {"prompt": "Classify this ticket: password reset loop",
                  "task": "classification"}):
        gw.handle_chat(body, api_key="demo-key")

    print("=== One trace, as spans (the fallback request) ===")
    print(render_trace(gw.traces[1]))
    print("\n=== Trace summary ===")
    print(json.dumps(summarize(gw.traces), indent=2))

    print("\n=== Multi-agent pathology detection (same trace format) ===")
    for name in ("healthy", "deadlock", "livelock", "duplicate", "lost_update"):
        events = events_from_dicts(scenario_trace(name)["events"])
        findings = analyse(events)
        print(f"  {name:12s} -> "
              + ("; ".join(f"{f['pathology']}: {f['evidence']}" for f in findings)
                 or "clean"))

    deadlock_events = events_from_dicts(scenario_trace("deadlock")["events"])
    minimal = minimize_trace(deadlock_events, "cyclic_wait")
    print(f"\n=== Trace minimization (ddmin) ===\n"
          f"  deadlock trace: {len(deadlock_events)} events -> "
          f"{len(minimal)} minimal events")
    for e in minimal:
        print(f"    {e.actor} {e.kind} {e.attributes.get('payload')}")

    perturbed = copy.deepcopy(build_catalog())
    for e in perturbed:
        if e.id == "openai:gpt-4o":
            e.price_in_per_mtok *= 4
            e.price_out_per_mtok *= 4
    replay = replay_traces(
        gw.traces, lambda: Gateway(catalog=perturbed, backend=MockBackend()))
    print("\n=== Replay recorded traces under gpt-4o price x4 (and no outage) ===")
    print("Path changed, outcome didn't — not a regression:")
    print(json.dumps(replay, indent=2, default=str))

    healthy = Gateway()
    healthy.handle_chat({"prompt": "A train travels...", "task": "reasoning",
                         "min_reasoning_accuracy_pct": 95}, api_key="demo-key")
    replay2 = replay_traces(
        healthy.traces, lambda: Gateway(catalog=perturbed, backend=MockBackend()))
    print("\n=== Replay a healthy trace under the same price change ===")
    print("Outcome flips gpt-4o -> grok — this one is a real change:")
    print(json.dumps(replay2, indent=2, default=str))


if __name__ == "__main__":
    main()
