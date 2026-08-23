#!/usr/bin/env python3
"""Optimise shape bucketing over a real request-length distribution.

    python3 run_storms.py

Uses a real length distribution (token counts of 4000 requests). Sweeps the number of
buckets, comparing optimal DP bucketing against uniform bucketing and the two naive
extremes, and finds the bucket count that minimises the combined recompilation +
padding cost under a calibrated cost model.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np

from storms.bucketize import optimal_buckets, padding_for_buckets, total_cost, uniform_buckets
from storms.config import CACHE, DASHBOARD, RESULTS

# Cost-model constants. The recompile cost is the dominant, order-of-magnitude-known
# quantity for a compiled kernel (torch.compile specialisation is ~hundreds of ms to
# seconds per new shape); the per-pad-token cost is a small per-token compute overhead.
RECOMPILE_MS = 800.0
PER_PAD_TOKEN_MS = 0.02
K_SWEEP = list(range(1, 17))


def main() -> None:
    began = time.time()
    lengths = np.load(os.path.join(CACHE, "lengths.npy"))
    n = len(lengths)
    distinct = len(np.unique(lengths))
    print(f"{n} requests, {distinct} distinct lengths "
          f"(range {lengths.min()}-{lengths.max()}, mean {lengths.mean():.0f})", flush=True)

    # The two naive extremes.
    pad_to_max = total_cost(lengths, [int(lengths.max())], RECOMPILE_MS, PER_PAD_TOKEN_MS)
    no_bucketing = {
        "buckets": distinct,
        "padding_tokens": 0.0,
        "recompile_ms": round(distinct * RECOMPILE_MS, 1),
        "padding_ms": 0.0,
        "total_ms": round(distinct * RECOMPILE_MS, 1),
    }
    print(f"  no bucketing: {distinct} compiles, {no_bucketing['total_ms']/1000:.1f}s of recompilation", flush=True)
    print(f"  pad-to-max:   1 compile, {pad_to_max['padding_tokens']/1e6:.2f}M padding tokens", flush=True)

    sweep = {"optimal": [], "uniform": []}
    for k in K_SWEEP:
        opt_bounds, _ = optimal_buckets(lengths, k)
        sweep["optimal"].append({"k": k, **total_cost(lengths, opt_bounds, RECOMPILE_MS, PER_PAD_TOKEN_MS),
                                 "boundaries": opt_bounds})
        uni_bounds = uniform_buckets(lengths, k)
        sweep["uniform"].append({"k": k, **total_cost(lengths, uni_bounds, RECOMPILE_MS, PER_PAD_TOKEN_MS)})

    best = min(sweep["optimal"], key=lambda r: r["total_ms"])
    naive_best = min([no_bucketing, pad_to_max], key=lambda r: r["total_ms"])
    saving = round((1 - best["total_ms"] / naive_best["total_ms"]) * 100, 1)
    uni_at_best = next(r for r in sweep["uniform"] if r["k"] == best["k"])
    print(f"  optimal: {best['buckets']} buckets, total {best['total_ms']/1000:.2f}s "
          f"({saving}% below the better naive policy)", flush=True)
    print(f"  optimal vs uniform at k={best['k']}: {best['total_ms']:.0f} vs {uni_at_best['total_ms']:.0f} ms", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 2),
        "n_requests": n, "distinct_lengths": distinct,
        "length_min": int(lengths.min()), "length_max": int(lengths.max()), "length_mean": round(float(lengths.mean()), 1),
        "histogram": _histogram(lengths),
        "cost_model": {"recompile_ms": RECOMPILE_MS, "per_pad_token_ms": PER_PAD_TOKEN_MS},
        "no_bucketing": no_bucketing,
        "pad_to_max": pad_to_max,
        "sweep": sweep,
        "best": best,
        "saving_vs_naive_pct": saving,
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "storms.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.STORMS = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.2f}s -> results/storms.json", flush=True)


def _histogram(lengths, bins=40):
    counts, edges = np.histogram(lengths, bins=bins)
    return {"counts": counts.tolist(), "edges": [round(float(e), 1) for e in edges]}


if __name__ == "__main__":
    main()
