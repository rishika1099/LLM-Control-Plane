#!/usr/bin/env python3
"""Where does attention actually sit on this machine's roofline?

    python3 run_roofline.py

The roofline is measured, not read off a spec sheet: peak throughput comes from large matrix
multiplies and peak bandwidth from large copies, both on the device the kernels then run on.
Three implementations of identical mathematics are placed on it across sequence lengths.

The point is the slope. Attention costs about 4*N^2*D flops however you compute it, but the
traffic depends entirely on whether the N x N score matrix is ever written down. Materializing
it pins arithmetic intensity at a constant, so the kernel stays memory-bound no matter how long
the sequence gets. Streaming it makes intensity grow with N, which is what lets a kernel cross
the ridge point and start using the machine's compute.
"""
from __future__ import annotations

import json
import os
import time

import torch

from roof.config import (BATCH, DASHBOARD, HEADS, HEAD_DIM, ITERS, RESULTS, SEQ_LENS, WARMUP)
from roof.kernels import KERNELS

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
BYTES = 4   # float32


def sync():
    if DEVICE == "mps":
        torch.mps.synchronize()


def bench(fn, warmup=WARMUP, iters=ITERS):
    for _ in range(warmup):
        fn()
    sync()
    began = time.perf_counter()
    for _ in range(iters):
        fn()
    sync()
    return (time.perf_counter() - began) / iters


def measure_peaks():
    """Empirical ceilings for this device: compute from matmul, bandwidth from copy."""
    flops = []
    for n in (1024, 2048, 4096):
        a = torch.randn(n, n, device=DEVICE)
        b = torch.randn(n, n, device=DEVICE)
        t = bench(lambda: a @ b)
        flops.append(2 * n ** 3 / t)
    band = []
    for mb in (64, 256, 512):
        n = mb * 1024 * 1024 // BYTES
        a = torch.randn(n, device=DEVICE)
        out = torch.empty_like(a)
        t = bench(lambda: out.copy_(a))
        band.append(2 * n * BYTES / t)     # read plus write
    return max(flops), max(band)


def attention_cost(n, d, materializes):
    """Flops the maths requires, and bytes the implementation must move.

    Both are algorithmic counts. Hardware performance counters for DRAM traffic are not
    reachable from here, so intensity is the intensity the algorithm implies, which is the
    quantity a roofline is meant to compare against in the first place.
    """
    per_head_flops = 4 * n * n * d          # QK^T and PV, each 2*N*N*D
    if materializes:
        # Q, K, V in and O out, plus writing the scores, reading them for softmax, writing
        # the probabilities and reading them again for the PV product.
        per_head_bytes = (4 * n * d + 4 * n * n) * BYTES
    else:
        # only the inputs and the output ever reach memory
        per_head_bytes = (4 * n * d) * BYTES
    return per_head_flops, per_head_bytes


def main() -> None:
    began = time.time()
    print(f"device {DEVICE}, measuring the roofline before placing anything on it\n", flush=True)

    peak_flops, peak_band = measure_peaks()
    ridge = peak_flops / peak_band
    print(f"  peak compute   {peak_flops / 1e9:8.1f} GFLOP/s   (largest observed matmul)",
          flush=True)
    print(f"  peak bandwidth {peak_band / 1e9:8.1f} GB/s      (largest observed copy)",
          flush=True)
    print(f"  ridge point    {ridge:8.1f} FLOP/byte  (below this a kernel cannot be "
          f"compute-bound)\n", flush=True)

    rows = []
    for name, fn in KERNELS.items():
        materializes = name == "naive"
        print(f"  {name}:", flush=True)
        for n in SEQ_LENS:
            q, k, v = (torch.randn(BATCH, HEADS, n, HEAD_DIM, device=DEVICE) for _ in range(3))
            try:
                t = bench(lambda: fn(q, k, v))
            except RuntimeError as exc:
                print(f"    N={n:<6} failed: {str(exc)[:70]}", flush=True)
                continue
            heads = BATCH * HEADS
            # Peak extra memory the implementation needs beyond Q, K, V and the output. This is
            # the practical reason streaming exists: it is not only about speed.
            scratch = (heads * n * n * BYTES) if materializes else 0
            f, b = attention_cost(n, HEAD_DIM, materializes)
            total_flops, total_bytes = f * heads, b * heads
            achieved = total_flops / t
            intensity = total_flops / total_bytes
            ceiling = min(peak_flops, peak_band * intensity)
            rows.append({
                "kernel": name, "seq_len": n, "seconds": t,
                "gflops": round(achieved / 1e9, 2),
                "intensity": round(intensity, 2),
                "ceiling_gflops": round(ceiling / 1e9, 2),
                "fraction_of_ceiling": round(achieved / ceiling, 4),
                "regime": "memory-bound" if intensity < ridge else "compute-bound",
                "materializes": materializes,
                "scratch_gb": round(scratch / 1e9, 3),
            })
            r = rows[-1]
            print(f"    N={n:<6} {t * 1e3:8.2f} ms  {r['gflops']:8.1f} GFLOP/s  "
                  f"intensity {r['intensity']:7.1f}  {r['fraction_of_ceiling'] * 100:5.1f}% of "
                  f"its ceiling  [{r['regime']}]  scratch {r['scratch_gb']:6.2f} GB", flush=True)
        print("", flush=True)

    by_kernel = {}
    for r in rows:
        by_kernel.setdefault(r["kernel"], []).append(r)
    longest = max(SEQ_LENS)
    at_longest = {r["kernel"]: r for r in rows if r["seq_len"] == longest}
    fastest = min(at_longest.values(), key=lambda r: r["seconds"])
    slowest = max(at_longest.values(), key=lambda r: r["seconds"])

    print(f"  at N={longest}: {fastest['kernel']} is {slowest['seconds'] / fastest['seconds']:.1f}x "
          f"faster than {slowest['kernel']}", flush=True)
    crossers = [k for k, rs in by_kernel.items() if any(r["regime"] == "compute-bound" for r in rs)]
    print(f"  kernels that reach the compute-bound side of the ridge: "
          f"{crossers if crossers else 'none'}", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "device": DEVICE,
        "hardware": "Apple M4",
        "dtype": "float32",
        "torch_version": torch.__version__,
        "shape": {"batch": BATCH, "heads": HEADS, "head_dim": HEAD_DIM},
        "seq_lens": SEQ_LENS,
        "peak_gflops": round(peak_flops / 1e9, 1),
        "peak_bandwidth_gbs": round(peak_band / 1e9, 1),
        "ridge_point": round(ridge, 2),
        "rows": rows,
        "headline": {
            "longest": longest,
            "fastest_at_longest": fastest["kernel"],
            "speedup_at_longest": round(slowest["seconds"] / fastest["seconds"], 2),
            "slowest_at_longest": slowest["kernel"],
            "compute_bound_kernels": crossers,
            "naive_scratch_gb_at_longest": at_longest["naive"]["scratch_gb"],
            "naive_intensity_ceiling": max(r["intensity"] for r in by_kernel["naive"]),
        },
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "roofline.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.ROOF = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.1f}s -> results/roofline.json", flush=True)


if __name__ == "__main__":
    main()
