# Attention Kernels vs Roofline

**Naive attention is not slow because it is badly written. It is slow because its arithmetic
intensity converges to a constant that sits on the wrong side of this machine's ridge point.**

The roofline here is measured, not quoted from a spec sheet: peak throughput from the largest
matrix multiply the device sustains, peak bandwidth from the largest copy, both on the same
device the kernels then run on. Three implementations of identical mathematics are placed on it
across sequence lengths from 256 to 8192.

```bash
pip install torch
python3 run_roofline.py
open dashboard/index.html
```

About 40 seconds.

## The machine

Measured on an Apple M4, float32, MPS backend:

| | |
|---|---|
| peak compute | 2576 to 2933 GFLOP/s |
| peak bandwidth | 95 to 102 GB/s |
| ridge point | 28.6 to 28.8 FLOP/byte |

Below about 29 FLOP per byte, no kernel on this machine can be compute-bound, however it is written.

## The three kernels

All three agree numerically to 6e-7.

- `naive` materializes the full N by N score matrix, as the textbook formula reads
- `chunked (flash-style)` streams over key blocks with an online softmax, never holding the
  full matrix. A readable Python loop, not a fused kernel.
- `framework SDPA` is whatever fused kernel PyTorch ships for this device

## What it found

**Materializing scores pins you below the ridge, permanently.** Naive attention's intensity
asymptotes at **15.9 FLOP/byte** against a ridge of about 29. Writing the score matrix down makes
traffic grow as N squared alongside the flops, so their ratio converges to a constant. No amount
of tuning moves it. The streaming kernels never write it, so traffic stays linear while flops
stay quadratic, and intensity climbs from 64 to 2048 across the sequence lengths tested. That
climb is the entire reason the technique exists.

**Crossing the ridge raises the ceiling and does nothing on its own to reach it.** At N=8192:

| kernel | time | throughput | intensity | % of its ceiling | scratch |
|---|---|---|---|---|---|
| framework SDPA | 150 ms | ~1800 GFLOP/s | 2048 | 59-76% | none |
| naive | 390 ms | ~700 GFLOP/s | 16 | 45-48% | 4.29 GB |
| chunked (flash-style) | 660 ms | ~410 GFLOP/s | 2048 | 14-16% | none |

Throughput figures are ranges across four idle runs, not single measurements: see
Repeatability below.

The hand-written streaming kernel is compute-bound and **slower than the memory-bound kernel it
was meant to beat**, in every run. It reaches about 15% of its own high ceiling while naive
reaches about 47% of a much lower one. The gap is dispatch overhead: a Python loop over blocks
pays a separate kernel launch per tile and fuses nothing. The framework kernel has identical
arithmetic intensity and is 4.4 to 4.8x faster than the loop. That difference is entirely
implementation, not algorithm.

**Naive degrades as it scales even though its intensity is flat**, from roughly 70% of its
ceiling at N=256 to under 50% at N=8192, because a constant intensity still means a quadratically
growing working set.

**The memory argument is the one that survives regardless.** At N=8192 the naive kernel needs
4.29 GB of scratch purely to hold scores it immediately discards. Doubling the sequence again
would ask for 17.2 GB. On a 16 GB unified-memory machine that binds long before throughput does.

## Repeatability

Four runs on an idle machine gave peak throughput between 2576 and 2933 GFLOP/s and bandwidth
between 95 and 102 GB/s, so every percentage-of-ceiling figure moves with whatever the peak
measurement happens to catch that run. SDPA landed between 59% and 76% of its ceiling across
those four.

A fifth run taken while two other jobs were competing for the machine measured bandwidth at
48.6 GB/s, half the idle figure, which moved the ridge point from 28.8 to 45.3 and every derived
fraction with it. Do not compare these numbers against a run taken under different load.

What did not move: the analytic intensities (exactly 15.88 and 2048 every time), the ordering of
the three kernels, naive sitting below the ridge in every run, and the 4.29 GB of scratch. The
structural claims are stable; the percentages are not.

## Method notes

Arithmetic intensity is computed from the traffic each algorithm implies (inputs, output, and
for the naive kernel the score matrix written and read back), not from hardware DRAM counters,
which are not reachable from here. That is the quantity a roofline is meant to compare against,
but it means the intensity axis is analytic while the throughput axis is measured. A kernel that
gets more reuse out of cache than the model assumes would appear to beat its ceiling.

The numbers are float32 and specific to this chip. The structural claim, that materializing an
N by N intermediate caps intensity at a constant, is hardware-independent; whether that constant
lands below the ridge depends on the machine.

## Layout

```
run_roofline.py      measures the roofline, then places the kernels on it
roof/kernels.py      the three implementations
results/roofline.json
dashboard/           self-contained dashboard, no CDN
```
