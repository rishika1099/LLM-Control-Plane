# Memory Fragmentation Detective

An out-of-memory error usually gets read as "the model is too big." Often it is not. The allocator has
plenty of free memory and still cannot serve the next request, because the free memory has been shattered
into blocks that are individually too small. This project reproduces that failure, diagnoses it as
fragmentation rather than capacity, and shows a one-line allocator policy that removes it without adding a
single megabyte.

## The result

Replaying a training-like allocation stream through a 512MB caching allocator:

```
naive workload OOMed at step 48: requested 78MB, 389MB free total but largest block 76MB -> FRAGMENTATION OOM
bucketed workload: completed
```

The pool is **76% free** at the moment it runs out of memory. The largest contiguous block is 76MB, and the
request is for 78MB. Two megabytes short of a block, in a pool with 389MB free.

With segregated size classes, the identical workload completes, peaking at 324MB reserved.

| | naive best-fit | segregated size classes |
| --- | --- | --- |
| outcome | OOM at step 48 | completes all 462 ops |
| peak fragmentation | 74% of free memory outside the largest block | 0% while running (11% at teardown) |
| peak reserved | 444MB (and still OOMs) | 324MB |

## What is actually being modelled

`frag/allocator.py` is a caching allocator in the shape of PyTorch's CUDA one:

- it keeps freed blocks in a pool rather than returning them to the driver,
- it serves a request from a free block if one is large enough, splitting the remainder off,
- it does **not** coalesce freed neighbours back into a larger block.

That last property is the whole story. A freed 90MB activation is a 90MB block; the next 8MB request splits
it into 8MB used and 82MB free; a few more small allocations and what was one usable 90MB block is a row of
fragments that can never again hold an activation. The workload in `run_frag.py` makes this concrete:
large transient activations (48-96MB) allocated and freed each step, with small persistent tensors (4-12MB)
interleaved between them so they land inside the holes the large frees leave behind.

The live footprint is deliberately bounded: small tensors are retired FIFO past a fixed working set, so both
allocator variants hold the same amount of live memory at any point. Any OOM is therefore about **layout**,
not about how much is live.

## The detector

When a request cannot be served, the allocator does not just fail. It computes:

- `free_total`: everything free, cached blocks plus the unreserved tail of the pool,
- `largest_free_block`: the biggest single thing it could hand out,
- `fragmentation`: whether `free_total >= requested`.

If total free memory would have covered the request and it still failed, the OOM is a fragmentation OOM, and
the report says so, along with the free-block histogram that proves it. That is the distinction a bare
`CUDA out of memory` message never makes, and it is the difference between "buy a bigger GPU" and "change
four lines of allocator policy."

## The fix

Two changes, together:

1. **Bucket sizes.** Round allocations to a small set of size classes, so allocations of similar size are
   literally the same size.
2. **Reuse exactly.** Serve a free block only for a request of the same size, never carve a large block to
   satisfy a small one.

Neither works alone. Bucketing without exact-fit reuse still lets a small request eat a large block.
Exact-fit reuse without bucketing almost never finds a match, because raw sizes are all distinct. Together
they make the pool self-sustaining: a freed large block is only ever handed back to another large request,
so it stays whole, and fragmentation stays at zero for the entire run (it ticks to 11% only in the final teardown snapshot, after the last frees).

The buckets matter. Rounding 4-12MB up to 16 and 48-96MB up to 128 trades fragmentation for waste and OOMs
anyway, this time genuinely on capacity. Tight buckets at each class's maximum (12 and 96) keep the round-up
small enough that the fix is a real win rather than a different way to lose.

## Running it

```bash
python3 run_frag.py
```

Runs in well under a second, writes `results/frag.json` and `dashboard/data.js`. Then open
`dashboard/index.html` for the OOM anatomy and the fragmentation timelines side by side.

Dependencies: `numpy` only.

## Why it is simulated

The original design instruments the real PyTorch CUDA caching allocator through
`torch.cuda.memory_snapshot()`. This version reproduces the allocator's behaviour in pure Python so the
phenomenon is studiable without a GPU, and so the workload can be replayed deterministically under two
allocator policies, which is exactly the comparison a real trace cannot give you. The mechanism, cached
non-coalescing blocks and best-fit splitting, is the real one; the numbers are the model's.

## Layout

```
frag/allocator.py   caching allocator + fragmentation-aware OOM detector
frag/config.py      pool size, seeded determinism
run_frag.py         the workload, both policies, the report
dashboard/          self-contained HTML dashboard (no CDN)
results/frag.json   full run output
```
