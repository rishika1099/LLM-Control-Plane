# Context-Window Stress Tester

Benchmarks what actually degrades as context grows: retrieval by position
(lost-in-the-middle), instruction retention, multi-hop dependency resolution,
distractor sensitivity, and the latency and memory bill.

## Method

Controlled synthetic documents: a "needle" fact is planted at a chosen depth
(0%, 25%, 50%, 75%, 100% into the prompt) inside filler text, optionally alongside
near-miss distractors (same entity, wrong value). Variants:

- single-needle retrieval at each depth x context length (1k to 128k tokens)
- multi-hop: the answer requires joining 2 to 4 facts planted in distant sections
- instruction retention: a formatting instruction given at the start must still be
  obeyed after N tokens of context
- distractors: 0, 3, or 8 near-miss facts

The retrieval model is a seeded simulation reproducing the empirically observed
U-shape (strong at the edges, weak in the middle) that deepens with length, plus
attention-dilution penalties for distractors and hops. Swap `probe()` with a real
model call to run this against an actual endpoint; the harness, scoring, and
dashboard stay unchanged.

## Outputs

- Depth x context-length accuracy heatmap (the classic lost-in-the-middle picture)
- Accuracy vs length for multi-hop at 2/3/4 hops
- Instruction retention curve
- Distractor sensitivity
- TTFT and KV memory vs context length

## Run

```bash
python3 run_experiments.py
open dashboard/index.html
```

Pairs with `01-llm-inference-profiler` for a long-context inference specialization.
