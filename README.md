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
| peak compute | 2727 GFLOP/s |
| peak bandwidth | 95.4 GB/s |
| ridge point | 28.6 FLOP/byte |

Below 28.6 FLOP per byte, no kernel on this machine can be compute-bound, however it is written.

## The three kernels

All three agree numerically to 6e-7.

- `naive` materializes the full N by N score matrix, as the textbook formula reads
- `chunked (flash-style)` streams over key blocks with an online softmax, never holding the
  full matrix. A readable Python loop, not a fused kernel.
- `framework SDPA` is whatever fused kernel PyTorch ships for this device

## What it found

**Materializing scores pins you below the ridge, permanently.** Naive attention's intensity
asymptotes at **15.9 FLOP/byte** against a ridge of 28.6. Writing the score matrix down makes
traffic grow as N squared alongside the flops, so their ratio converges to a constant. No amount
of tuning moves it. The streaming kernels never write it, so traffic stays linear while flops
stay quadratic, and intensity climbs from 64 to 2048 across the sequence lengths tested. That
climb is the entire reason the technique exists.

**Crossing the ridge raises the ceiling and does nothing on its own to reach it.** At N=8192:

| kernel | time | throughput | intensity | % of its ceiling | scratch |
|---|---|---|---|---|---|
| framework SDPA | 133.5 ms | 2059 GFLOP/s | 2048 | 75% | none |
| naive | 378.8 ms | 726 GFLOP/s | 16 | 48% | 4.29 GB |
| chunked (flash-style) | 644.3 ms | 427 GFLOP/s | 2048 | 16% | none |

The hand-written streaming kernel is compute-bound and **slower than the memory-bound kernel it
was meant to beat**. It reaches 16% of its own high ceiling while naive reaches 48% of a much
lower one. The gap is dispatch overhead: a Python loop over blocks pays a separate kernel launch
per tile and fuses nothing. The framework kernel has identical arithmetic intensity and reaches
75% of the ceiling, 4.8x faster than the loop. That difference is entirely implementation, not
algorithm.

**Naive degrades as it scales even though its intensity is flat**, from 73% of its ceiling at
N=256 to 48% at N=8192, because a constant intensity still means a quadratically growing working
set.

**The memory argument is the one that survives regardless.** At N=8192 the naive kernel needs
4.29 GB of scratch purely to hold scores it immediately discards. Doubling the sequence again
would ask for 17.2 GB. On a 16 GB unified-memory machine that binds long before throughput does.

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
