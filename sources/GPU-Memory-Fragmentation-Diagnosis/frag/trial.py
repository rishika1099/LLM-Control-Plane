#!/usr/bin/env python3
"""One measurement, run in its own process.

Every trial must start from a clean GPU heap, because the caching allocator keeps the memory
it has already taken from the driver. Running trials back to back in one process lets an
earlier arm's heap growth leak into a later arm's reading, so each trial is a fresh process
and prints a single JSON line on stdout.

    python3 -m frag.trial --spread 32 --bucket none --seed 0 --mode reserved
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import torch

from frag.config import CAP_FRACTION, MEAN_BIG_MB, SMALL_MB, STEPS, WORKING_SET

MB = 1024 * 1024


def alloc(mb: float):
    """Allocate a real tensor of the given size on the GPU."""
    return torch.empty(int(round(mb * MB)) // 4, dtype=torch.float32, device="mps")


def reserved_mb() -> float:
    """Memory this process holds from the driver, whether or not tensors are using it."""
    return torch.mps.driver_allocated_memory() / MB


def live_mb() -> float:
    """Memory actually occupied by live tensors."""
    return torch.mps.current_allocated_memory() / MB


def sizes(spread: float, bucket: float | None, seed: int, n: int):
    """The stream of transient allocation sizes: same mean, varying spread, optional bucketing."""
    rng = np.random.default_rng(seed)
    requested, actual = [], []
    for _ in range(n):
        s = MEAN_BIG_MB if spread == 0 else float(np.clip(rng.normal(MEAN_BIG_MB, spread), 16, 160))
        requested.append(s)
        actual.append(s if bucket is None else float(int(np.ceil(s / bucket)) * bucket))
    return requested, actual


def run_reserved(spread, bucket, seed):
    """Fixed live payload; measure how much memory the allocator ends up holding.

    The persistent tensors are the same size in every arm, so the live payload is identical
    and any difference in reserved memory is the allocator's response to the size stream.
    """
    requested, actual = sizes(spread, bucket, seed, STEPS)
    live = []
    for a in actual:
        transient = alloc(a)   # a large activation, immediately freed, leaving a hole
        del transient
        live.append(alloc(SMALL_MB))
        if len(live) > WORKING_SET:
            live.pop(0)
    torch.mps.synchronize()
    return {
        "reserved_mb": round(reserved_mb(), 2),
        "live_payload_mb": round(WORKING_SET * SMALL_MB, 2),
        "roundup_pct": round(100 * (float(np.mean(actual)) / float(np.mean(requested)) - 1), 2),
        "distinct_sizes": len({round(a, 1) for a in actual}),
    }


def run_ceiling(spread, bucket, seed):
    """Grow the persistent working set under a tight cap until a real OOM.

    Persistent tensors are the same size in both arms, so "how many fit" is a like-for-like
    capacity number: it says how much useful data the allocator could actually hold.
    """
    rng = np.random.default_rng(seed)
    live = []
    step = 0
    try:
        for step in range(4000):
            s = float(np.clip(rng.normal(MEAN_BIG_MB, spread), 16, 160))
            a = s if bucket is None else float(int(np.ceil(s / bucket)) * bucket)
            transient = alloc(a)
            del transient
            live.append(alloc(SMALL_MB))   # never freed: the working set grows until it cannot
    except RuntimeError as exc:
        return {
            "oomed": True, "step": step,
            "tensors_fit": len(live),
            "useful_mb": round(len(live) * SMALL_MB, 2),
            "reserved_at_oom_mb": round(reserved_mb(), 2),
            "live_at_oom_mb": round(live_mb(), 2),
            "error": str(exc)[:200],
        }
    return {"oomed": False, "tensors_fit": len(live), "useful_mb": round(len(live) * SMALL_MB, 2)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spread", type=float, required=True)
    ap.add_argument("--bucket", default="none")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--mode", choices=["reserved", "ceiling"], default="reserved")
    ap.add_argument("--cap", type=float, default=CAP_FRACTION)
    args = ap.parse_args()
    bucket = None if args.bucket == "none" else float(args.bucket)

    torch.mps.set_per_process_memory_fraction(args.cap)
    fn = run_reserved if args.mode == "reserved" else run_ceiling
    out = fn(args.spread, bucket, args.seed)
    out.update({"spread": args.spread, "bucket": bucket, "seed": args.seed,
                "mode": args.mode, "cap_fraction": args.cap,
                "cap_mb": round(torch.mps.recommended_max_memory() / MB * args.cap, 1)})
    print(json.dumps(out), flush=True)


if __name__ == "__main__":
    main()
