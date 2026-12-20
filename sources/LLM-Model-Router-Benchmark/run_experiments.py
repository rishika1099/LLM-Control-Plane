"""NOTE: this is the SIMULATED runner. It writes to results/simulated.json
and dashboard/data_simulated.js so it can never overwrite the real
measurements produced by run_real.py (results/results.json, dashboard/data.js).
"""
"""Replay one workload under all routing policies and compare."""

import json
import os
import statistics as st

from router import CATALOG, POLICIES, gen_workload, run_policy

HERE = os.path.dirname(os.path.abspath(__file__))
N_REQUESTS = 4000


def pct(xs, p):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(p / 100 * len(xs)))]


def main():
    workload = gen_workload(N_REQUESTS)
    summary = {}
    for name, fn in POLICIES.items():
        r = run_policy(fn, workload)
        summary[name] = {
            "accuracy_pct": round(r["correct"] / N_REQUESTS * 100, 1),
            "failure_pct": round(r["failed"] / N_REQUESTS * 100, 2),
            "escalation_pct": round(r["escalations"] / N_REQUESTS * 100, 1),
            "cost_per_1k": round(r["cost"] / N_REQUESTS * 1000, 2),
            "mean_latency_ms": round(st.mean(r["latencies"]), 0),
            "p95_latency_ms": round(pct(r["latencies"], 95), 0),
            "model_counts": r["model_counts"],
        }

    router, large = summary["router"], summary["always-large"]
    headline = {
        "cost_saving_pct": round((1 - router["cost_per_1k"] / large["cost_per_1k"]) * 100, 1),
        "latency_saving_pct": round((1 - router["mean_latency_ms"] / large["mean_latency_ms"]) * 100, 1),
        "accuracy_gap_pts": round(large["accuracy_pct"] - router["accuracy_pct"], 1),
        "escalation_pct": router["escalation_pct"],
    }

    task_mix = {}
    for req in workload:
        task_mix[req.task] = task_mix.get(req.task, 0) + 1

    data = {
        "n_requests": N_REQUESTS,
        "policies": list(POLICIES.keys()),
        "summary": summary,
        "headline": headline,
        "task_mix": task_mix,
        "models": [m.name for m in CATALOG],
    }

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    for k, v in summary.items():
        print(f"{k:14s} acc={v['accuracy_pct']}%  cost/1k=${v['cost_per_1k']}  "
              f"p95={v['p95_latency_ms']}ms  esc={v['escalation_pct']}%")
    print(f"headline: {headline}")


if __name__ == "__main__":
    main()
