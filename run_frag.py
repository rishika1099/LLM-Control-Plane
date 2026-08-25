#!/usr/bin/env python3
"""Reproduce a fragmentation-driven OOM, detect it, and show a fix removes it.

    python3 run_frag.py

Replays an allocation workload with a mix of tensor sizes and lifetimes that fragments the
pool, and shows the allocator OOMs even though plenty of memory is free. Then applies a
concrete fix, size bucketing so tensors of similar size reuse the same blocks, and shows the
same workload now fits. This is the fragmentation-vs-capacity distinction and its remedy.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np

from frag.allocator import CachingAllocator
from frag.config import DASHBOARD, POOL_MB, RESULTS, seed

MB = 1


def workload(bucketed: bool):
    """A stream of (op, size_mb, tensor_id) that alternates large and small allocations.

    Large activations are allocated and freed, leaving holes; small persistent tensors are
    interleaved so the freed large holes get split into unusable fragments. The bucketed
    variant rounds sizes up to a small set of buckets, so freed blocks are reusable.
    """
    rng = np.random.default_rng(seed("wl"))
    buckets = [12, 96]

    def q(s):
        if not bucketed:
            return s
        return next((b for b in buckets if b >= s), buckets[-1])

    ops = []
    tid = 0
    live_small = []
    for step in range(120):
        # a large transient activation
        big = q(int(rng.integers(48, 96)))
        ops.append(("malloc", big, tid)); big_id = tid; tid += 1
        # a small persistent tensor that pins a hole
        small = q(int(rng.integers(4, 12)))
        ops.append(("malloc", small, tid)); live_small.append(tid); tid += 1
        # free the big one, leaving a hole around the pinned small tensor
        ops.append(("free", big, big_id))
        # retire the oldest small tensor once a fixed working set is exceeded (FIFO),
        # so the live footprint is bounded and identical for both variants (only the
        # sizes differ). Any OOM is then about layout, not how much is live.
        if len(live_small) > 18:
            old = live_small.pop(0)
            ops.append(("free", 0, old))
    return ops


def run(bucketed):
    # The fix is two-part: bucket sizes AND stop splitting blocks, so a freed bucket block is
    # reused whole by a same-bucket request (segregated reuse) instead of being carved into
    # unusable fragments. split_min huge => never split.
    alloc = CachingAllocator(POOL_MB, split_min=(10 ** 9 if bucketed else 1), exact_fit=bucketed)
    sizes = {}
    snapshots = []
    for t, (op, size, tid) in enumerate(workload(bucketed)):
        if op == "malloc":
            sizes[tid] = size
            ok = alloc.malloc(size, tid, t)
            if not ok:
                return {"oom": alloc.oom, "oom_step": t, "snapshots": snapshots, "completed": False}
        else:
            alloc.free(tid, t)
        if t % 20 == 0:
            snapshots.append({"step": t, **alloc.snapshot()})
    snapshots.append({"step": len(alloc.events), **alloc.snapshot()})
    return {"oom": None, "snapshots": snapshots, "completed": True, "peak_reserved": alloc.reserved}


def main() -> None:
    began = time.time()
    naive = run(bucketed=False)
    fixed = run(bucketed=True)

    if naive["oom"]:
        o = naive["oom"]
        kind = "FRAGMENTATION" if o["fragmentation"] else "capacity"
        print(f"naive workload OOMed at step {naive['oom_step']}: requested {o['requested']}MB, "
              f"{o['free_total']}MB free total but largest block {o['largest_free_block']}MB -> {kind} OOM", flush=True)
    else:
        print("naive workload completed (no OOM)", flush=True)
    print(f"bucketed workload: {'completed' if fixed['completed'] else 'OOMed'}", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 2),
        "pool_mb": POOL_MB,
        "naive": naive,
        "fixed": fixed,
        "diagnosis": {
            "oom_is_fragmentation": bool(naive["oom"] and naive["oom"]["fragmentation"]),
            "free_at_oom": naive["oom"]["free_total"] if naive["oom"] else None,
            "largest_block_at_oom": naive["oom"]["largest_free_block"] if naive["oom"] else None,
            "requested_at_oom": naive["oom"]["requested"] if naive["oom"] else None,
            "fix": "segregated size classes: bucket sizes and reuse a freed block only for a same-size request, so small allocations never carve large blocks into fragments",
            "fix_works": bool(fixed["completed"]),
        },
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "frag.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.FRAG = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.2f}s -> results/frag.json", flush=True)


if __name__ == "__main__":
    main()
