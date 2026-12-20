"""Build the visual explorer: one self-contained HTML file, no server.

    python3 -m pipeline.dashboard        # writes dashboard/index.html

Nothing on the page is typed in by hand. Measurements are read from
data/ and sources/, routing outcomes come from running the real Gateway
over every combination the controls offer, and the CI table is a live
run of the eval suites.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

from .catalog import build_catalog
from .evals import run_all
from .gateway import Gateway, MockBackend
from .observability import DETECTORS, analyse, scenario_trace
from .optimise import evaluate_workload
from .provenance import index, verify
from .tracing import events_from_dicts

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = Path(__file__).with_name("dashboard_template.html")

ACCURACY = [None, 90, 95]
LATENCY = [None, 1000, 2000, 4000]
STRUCTURED = [False, True]
OUTAGE = [None, "openai:gpt-4o-mini", "openai:gpt-4o", "grok:grok-4.3"]


def _json(path):
    return json.loads((ROOT / path).read_text())


def route_key(accuracy, latency, structured, outage) -> str:
    return "|".join(str(v) for v in (accuracy, latency, structured, outage))


def _route_case(combo):
    accuracy, latency, structured, outage = combo
    gw = Gateway(backend=MockBackend({outage} if outage else set()))
    code, r = gw.handle_chat({
        "prompt": "Summarise this account and flag anything unusual.",
        "task": "chat", "min_reasoning_accuracy_pct": accuracy,
        "latency_budget_ms": latency, "structured_required": structured,
    }, api_key="demo-key")
    return route_key(*combo), {
        "code": code, "model": r.get("model"), "error": r.get("error"),
        "cost_usd": r.get("cost_usd"),
        "latency_ms": r.get("reported_latency_ms"),
        "rejected": r["trace"]["rejected"], "attempts": r["trace"]["attempts"],
    }


def collect() -> dict:
    combos = list(product(ACCURACY, LATENCY, STRUCTURED, OUTAGE))
    with ThreadPoolExecutor(max_workers=4) as ex:
        routes = dict(ex.map(_route_case, combos))

    conf = _json("data/confidence_results.json")
    injection = _json("sources/Prompt-Injection-Defense-Benchmark/"
                      "results/sandbox.json")["architectures"]
    intent = _json("sources/AI-Intent-Router-Eval-Kit/evals/baseline.json")
    spec = _json("data/optimise_results.json")["speculative_decoding"]
    profiles = {
        "Hosted API": {"hosted_api": True},
        "Self-hosted 1.5B": {"model_params_b": 1.5, "alloc_sigma_mb": 20,
                             "size_reduction_needed": True},
        "Self-hosted, cheap draft": {"model_params_b": 70, "spec_alpha": 0.8,
                                     "spec_c": 0.1, "alloc_sigma_mb": 20},
    }
    traces = {}
    for name in ("healthy", "deadlock", "livelock", "duplicate", "lost_update"):
        events = scenario_trace(name)["events"]
        traces[name] = {
            "events": [{"actor": e["actor"].removeprefix("agent:"),
                        "kind": e["kind"],
                        "payload": e["attributes"].get("payload", "")}
                       for e in events],
            "findings": analyse(events_from_dicts(events))}

    hard = _json("data/common_bench_v2_hard_2026-12-20.json")
    easy = _json("data/common_bench_v2_easy_2026-12-20.json")["results"]
    bench = [{"model": m, "track": r["track"],
              "hard": r["accuracy_by_kind"]["reasoning_hard"],
              "ci": r["accuracy_ci95"]["reasoning_hard"],
              "injection": easy[m]["accuracy_by_kind"]["injection"],
              "structured": easy[m]["accuracy_by_kind"]["structured"],
              "unanimous": r["calibration_buckets"].get("100"),
              "samples": sum(b["n"] for b in r["calibration_buckets"].values()),
              "p50": r["latency_p50_ms"],
              "cut_off": r["truncated"], "calls": r["calls"],
              "cost": round(r["cost_usd"] + easy[m]["cost_usd"], 2)}
             for m, r in hard["results"].items()]

    return {
        "repos": index(),
        "provenance": verify(),
        "catalog": [{"id": e.id, "accuracy": e.reasoning_accuracy_pct,
                     "structured": e.structured_valid_pct,
                     "latency": e.total_latency_ms,
                     "price_in": e.price_in_per_mtok,
                     "price_out": e.price_out_per_mtok}
                    for e in build_catalog()],
        "controls": {"accuracy": ACCURACY, "latency": LATENCY,
                     "outage": OUTAGE},
        "routes": routes,
        "calibration": [{"model": m, **c["buckets"]["100"], "ece": c["ece_pct"]}
                        for m, c in conf["calibration"].items()],
        "architectures": [{"name": k, "accuracy": v["accuracy_pct"],
                           "tokens": v["avg_tokens"]}
                          for k, v in conf["architectures"].items()],
        "injection": [{"name": k, "leaks": v["injected_leaks"],
                       "total": v["injected_total"],
                       "pct": 100 * v["susceptibility"]}
                      for k, v in injection.items()],
        "intent": [{"t": p["threshold"],
                    "in_scope": 100 * p["in_scope_accuracy"],
                    "false_accept": 100 * p["false_accept_rate"]}
                   for p in intent["threshold_curve"]],
        "spec": {"alpha": spec["acceptance_alpha"],
                 "c": spec["draft_cost_ratio_c"]},
        "gates": {name: [{k: d[k] for k in ("gate", "decision", "reason")}
                         for d in evaluate_workload(p)["decisions"]]
                  for name, p in profiles.items()},
        "detectors": list(DETECTORS),
        "traces": traces,
        "bench": bench,
        "bench_missing": sorted(hard["incomplete"]),
        "suites": [{"name": s.name, "subject": s.subject, "passed": s.passed,
                    "checks": len(s.checks),
                    "ok": sum(c.passed for c in s.checks)} for s in run_all()],
    }


def build(out: Path = ROOT / "dashboard" / "index.html") -> Path:
    payload = json.dumps(collect(), separators=(",", ":"))
    html = TEMPLATE.read_text().replace(
        "__DATA__", payload.replace("</", "<\\/"))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html)
    return out


if __name__ == "__main__":
    print("wrote", build())
