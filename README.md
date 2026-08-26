# Memory Fragmentation Detective

**What does allocation-size diversity actually cost a GPU caching allocator?**

Everything here is measured on real hardware against the real PyTorch MPS caching allocator.
Nothing is simulated.

The usual advice is that varied tensor sizes fragment GPU memory and cause out-of-memory errors.
This measures that claim, and finds it is half right in a specific and useful way.

```bash
pip install torch numpy
python3 run_frag.py
open dashboard/index.html
```

Runs in about 30 seconds on an Apple M4.

## The experiment

One workload, held completely fixed: 300 steps, each allocating a large transient tensor
(mean 64 MB, freed immediately) and a small persistent one (8 MB, working set of 16, so the
live payload is always exactly 128 MB).

The only variable is the **standard deviation of the transient allocation sizes**. Mean size,
step count, live payload, and persistent tensor size never change, so nothing about the amount
of real work changes. Only how well freed blocks match the next request.

Each trial runs in its own process, because a caching allocator keeps memory it has already
taken from the driver, and running arms back to back lets one arm's heap growth leak into the
next arm's reading. Three seeds per point.

## What it found

**1. A cliff, not a slope.** Past σ ≈ 14 MB, the allocator takes 2x as much memory from the
driver (1024 → 2048 MB) to hold the same 128 MB of live data. Below the threshold every seed
is bit-identical; right at the edge (σ = 14, 16, 20) different seeds land on different sides,
which is what a threshold looks like when the input is random.

**2. Bucketing buys the gigabyte back.** Rounding every transient allocation up to a multiple
of 32 MB collapses 249 distinct sizes into 5 and returns reserved memory to 1024 MB, saving
1024 MB while deliberately wasting 25% of every allocation. Asking for more memory per tensor
is what makes the total go down.

**3. It does not cost you capacity.** This is the part that matters, and it cuts against the
usual advice. Under a tight memory cap, both arms were pushed until the GPU threw a genuine
out-of-memory error. They tie: 1128 MB versus 1152 MB of useful data held before failing, a
difference of 2.1%. Squeezed against a hard limit, the allocator reuses aggressively and
recovers nearly everything the varied size stream cost it.

## The conclusion

On this allocator, allocation-size diversity is a **footprint** problem, not a **capacity**
problem.

It shows up as a process quietly sitting on an extra gigabyte, which matters when you are
packing jobs onto one device or sharing it with anything else. It disappears when memory gets
tight.

So: if you are debugging a hard OOM, bucketing your tensor sizes is not the fix. If you are
wondering why one process holds 2048 MB to do 128 MB of work, it is.

## Layout

```
run_frag.py        orchestrates the three experiments, one subprocess per trial
frag/trial.py      a single measurement, run in a fresh process
frag/config.py     workload shape, held fixed across every arm
results/frag.json  measurements
dashboard/         self-contained dashboard, no CDN
```

## Measured on

Apple M4, 16 GB unified memory, PyTorch 2.13.0, MPS backend.

Numbers are hardware and allocator specific. The method transfers; the thresholds will not.
On CUDA the same script would need `torch.cuda.memory_stats()`, which exposes real block-level
segment data that MPS does not report.
