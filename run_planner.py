#!/usr/bin/env python3
"""Compare agent architectures at matched cost, not matched accuracy.

    python3 run_planner.py

Runs every architecture on the same problems, recording both success and tokens spent.
The headline is success rate per token, and the cost/accuracy frontier: at a fixed
token budget, which architecture wins? A comparison at matched accuracy would hide that
the expensive architectures paid many times more for their extra points.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np

from planner.architectures import ARCHITECTURES, Backend
from planner.config import DASHBOARD, RESULTS
from planner.tasks import problems


def main() -> None:
    began = time.time()
    backend = Backend()
    tasks = problems()
    print(f"{len(tasks)} problems, {len(ARCHITECTURES)} architectures", flush=True)

    results = {}
    records = []
    for aname, fn in ARCHITECTURES.items():
        correct = 0
        tokens_total = 0
        for q, gold in tasks:
            pred, tokens = fn(backend, q)
            ok = pred == gold
            correct += int(ok)
            tokens_total += tokens
            records.append({"architecture": aname, "question": q[:60], "correct": ok, "tokens": tokens})
        acc = correct / len(tasks)
        avg_tokens = tokens_total / len(tasks)
        results[aname] = {
            "accuracy": round(acc, 4),
            "avg_tokens": round(avg_tokens, 1),
            "total_tokens": tokens_total,
            "success_per_1k_tokens": round(acc / (avg_tokens / 1000), 4),
            "accuracy_per_dollar": round(acc / (avg_tokens / 1e6 * 0.6), 2),  # at $0.60 / M tokens
        }
        print(f"  {aname:<16} acc {acc:.2f}  {avg_tokens:.0f} tok/problem  "
              f"success/1k-tok {results[aname]['success_per_1k_tokens']:.3f}", flush=True)

    # The cost-matched frontier: sort by cost and mark who is Pareto-optimal.
    ordered = sorted(results.items(), key=lambda kv: kv[1]["avg_tokens"])
    frontier = []
    best_acc = -1
    for name, r in ordered:
        on = r["accuracy"] > best_acc
        if on:
            best_acc = r["accuracy"]
            frontier.append(name)
        r["on_frontier"] = on

    cheapest_good = max(results.items(), key=lambda kv: kv[1]["success_per_1k_tokens"])
    print(f"  best success-per-token: {cheapest_good[0]}", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "n_problems": len(tasks),
        "architectures": results,
        "frontier": frontier,
        "best_efficiency": cheapest_good[0],
        "records": records,
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "planner.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.PLANNER = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.1f}s -> results/planner.json", flush=True)


if __name__ == "__main__":
    main()
