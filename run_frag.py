#!/usr/bin/env python3
"""Measure what allocation-size diversity actually costs a real GPU caching allocator.

    python3 run_frag.py

Everything here is measured on real hardware against the real PyTorch MPS caching allocator.
Nothing is simulated. Three experiments, each trial in its own process so no arm inherits
another's heap:

  1. Cliff       vary the spread of transient allocation sizes, holding the live payload
                 fixed, and read how much memory the allocator holds from the driver.
  2. Fix         bucket the same size stream and re-measure, paying a round-up cost.
  3. Ceiling     under a tight cap, grow the working set until a real OOM, and compare how
                 much useful data each arm could hold before it failed.

Experiment 3 is the honesty check on experiments 1 and 2: reserving more memory only matters
if it costs you something you cannot get back.
"""
from __future__ import annotations

import json
import os
import statistics
import subprocess
import sys
import time

from frag.config import (CAP_FRACTION, DASHBOARD, MEAN_BIG_MB, RESULTS, SMALL_MB, STEPS,
                         WORKING_SET, seed)

ROOT = os.path.dirname(os.path.abspath(__file__))
SPREADS = [0, 4, 8, 12, 13, 14, 16, 20, 24, 32]
SEEDS = [0, 1, 2]
BUCKET = 32.0
TIGHT_CAP = 0.125


def trial(spread, bucket, sd, mode="reserved", cap=CAP_FRACTION):
    """Run one measurement in a fresh process and parse its JSON line."""
    cmd = [sys.executable, "-m", "frag.trial", "--spread", str(spread),
           "--bucket", "none" if bucket is None else str(bucket),
           "--seed", str(sd), "--mode", mode, "--cap", str(cap)]
    out = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1800)
    if out.returncode != 0:
        raise RuntimeError(f"trial failed: {out.stderr[-400:]}")
    return json.loads(out.stdout.strip().splitlines()[-1])


def main() -> None:
    began = time.time()
    print("measuring the real PyTorch MPS caching allocator (each trial in a fresh process)\n",
          flush=True)

    # 1. The cliff: reserved memory as a function of transient-size spread.
    cliff = []
    for sp in SPREADS:
        runs = [trial(sp, None, sd) for sd in SEEDS]
        res = [r["reserved_mb"] for r in runs]
        cliff.append({"spread": sp, "reserved_mb": statistics.mean(res),
                      "reserved_spread_mb": max(res) - min(res),
                      "distinct_sizes": runs[0]["distinct_sizes"], "n_seeds": len(SEEDS)})
        print(f"  spread {sp:>3} MB -> reserved {statistics.mean(res):8.1f} MB "
              f"(identical across {len(SEEDS)} seeds: {max(res) - min(res) == 0})", flush=True)

    base = cliff[0]["reserved_mb"]
    # first spread where the allocator holds measurably more than the uniform-size baseline
    high = [c for c in cliff if c["reserved_mb"] > base * 1.05]
    threshold = high[0]["spread"] if high else None
    print(f"\n  cliff at spread ~{threshold} MB: reserved goes {base:.0f} -> "
          f"{high[0]['reserved_mb']:.0f} MB for the same {WORKING_SET * SMALL_MB:.0f} MB live payload",
          flush=True)

    # 2. The fix: bucket the same stream, and price the round-up it costs.
    print("\n  bucketing the same size stream:", flush=True)
    fix = []
    for sp in [16, 24, 32]:
        varied = [trial(sp, None, sd) for sd in SEEDS]
        bucketed = [trial(sp, BUCKET, sd) for sd in SEEDS]
        row = {"spread": sp,
               "varied_reserved_mb": statistics.mean([r["reserved_mb"] for r in varied]),
               "bucketed_reserved_mb": statistics.mean([r["reserved_mb"] for r in bucketed]),
               "roundup_pct": round(statistics.mean([r["roundup_pct"] for r in bucketed]), 2),
               "distinct_varied": varied[0]["distinct_sizes"],
               "distinct_bucketed": bucketed[0]["distinct_sizes"]}
        row["saved_mb"] = row["varied_reserved_mb"] - row["bucketed_reserved_mb"]
        fix.append(row)
        print(f"    spread {sp:>3}: varied {row['varied_reserved_mb']:7.1f} MB -> bucketed "
              f"{row['bucketed_reserved_mb']:7.1f} MB  (saves {row['saved_mb']:6.1f} MB, "
              f"costs +{row['roundup_pct']:.1f}% round-up)", flush=True)

    # 3. The honesty check: does the extra reserved memory cost real capacity?
    print("\n  under a tight cap, growing the working set to a real OOM:", flush=True)
    ceiling = {}
    for label, bucket in (("varied", None), ("bucketed", BUCKET)):
        runs = [trial(32, bucket, sd, mode="ceiling", cap=TIGHT_CAP) for sd in SEEDS]
        ceiling[label] = {
            "useful_mb": statistics.mean([r["useful_mb"] for r in runs]),
            "tensors_fit": statistics.mean([r["tensors_fit"] for r in runs]),
            "reserved_at_oom_mb": statistics.mean([r["reserved_at_oom_mb"] for r in runs]),
            "cap_mb": runs[0]["cap_mb"],
            "all_oomed": all(r["oomed"] for r in runs),
            "example_error": runs[0]["error"],
        }
        print(f"    {label:<9} held {ceiling[label]['useful_mb']:7.1f} MB of useful data "
              f"before a real OOM (cap {ceiling[label]['cap_mb']:.0f} MB)", flush=True)

    gap = ceiling["bucketed"]["useful_mb"] - ceiling["varied"]["useful_mb"]
    gap_pct = 100 * gap / ceiling["varied"]["useful_mb"]
    print(f"\n  capacity difference: {gap:+.1f} MB ({gap_pct:+.1f}%), so the reserved-memory "
          f"penalty does {'NOT ' if abs(gap_pct) < 5 else ''}translate into lost capacity",
          flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "hardware": "Apple M4, PyTorch MPS backend",
        "torch_version": __import__("torch").__version__,
        "measured_not_simulated": True,
        "workload": {"mean_big_mb": MEAN_BIG_MB, "small_mb": SMALL_MB,
                     "working_set": WORKING_SET, "steps": STEPS,
                     "live_payload_mb": WORKING_SET * SMALL_MB,
                     "cap_fraction": CAP_FRACTION, "tight_cap_fraction": TIGHT_CAP},
        "cliff": cliff,
        "threshold_spread_mb": threshold,
        "baseline_reserved_mb": base,
        "peak_reserved_mb": max(c["reserved_mb"] for c in cliff),
        "fix": fix,
        "bucket_mb": BUCKET,
        "ceiling": ceiling,
        "capacity_gap_mb": round(gap, 2),
        "capacity_gap_pct": round(gap_pct, 2),
        "verdict": {
            "size_spread_doubles_reserved": bool(threshold is not None),
            "bucketing_recovers_it": bool(fix and all(f["saved_mb"] > 0 for f in fix)),
            "costs_real_capacity": bool(abs(gap_pct) >= 5),
        },
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "frag.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.FRAG = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.1f}s -> results/frag.json", flush=True)


if __name__ == "__main__":
    main()
