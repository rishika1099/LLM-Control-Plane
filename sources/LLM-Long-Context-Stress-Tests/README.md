# Context-Window Stress Tester

> **These results are REAL.** Measured 2026-08-05 20:52 via live API calls against
> **gpt-4o-mini, claude-haiku-4-5, grok-4.3** (5 depths x 4 context lengths x 2 trials). Reproduce with:
> `set -a; source ../real-benchmark/keys.env; set +a && python3 run_real.py`
> The original simulated runner is kept alongside for the zero-cost/no-key path.


Benchmarks what actually degrades as context grows: retrieval by position
(lost-in-the-middle), instruction retention, multi-hop dependency resolution,
distractor sensitivity, and the latency and memory bill.

## Method

Controlled synthetic documents: a "needle" fact is planted at a chosen depth
(0%, 25%, 50%, 75%, 100% into the prompt) inside filler text, optionally alongside
near-miss distractors (same entity, wrong value). Variants:

- single-needle retrieval at each depth x context length (**1k to 16k tokens** in the
  real run; the simulated runner sweeps to 128k)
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

Real measurement (what the dashboard shows):

```bash
set -a; source ../real-benchmark/keys.env; set +a
python3 run_real.py
open dashboard/index.html
```

Simulated path (no key, no cost). It writes to `results/simulated.json` and
`dashboard/data_simulated.js`, so it cannot overwrite the real results:

```bash
python3 run_experiments.py
```

## Evaluate against a real model

`providers.py` (vendored, standard-library only) is a unified adapter for
**OpenAI, Anthropic (Claude), Google Gemini, and xAI (Grok)**. Set the relevant
key and the simulated backend can be swapped for a live model:

```bash
export ANTHROPIC_API_KEY=sk-ant-...   # or OPENAI_API_KEY / GEMINI_API_KEY / XAI_API_KEY
python3 -c "from providers import chat; print(chat('anthropic','claude-sonnet-5','Say hi'))"
```

The simulated path remains the default so the repo runs with zero cost and no keys.
Real calls hit paid third-party APIs; nothing contacts a network unless you pass a
provider explicitly.

## Real GPU numbers (Google Colab)

`context_stress_colab.ipynb` reproduces these results on an actual open model using a free Colab **T4
GPU** (Runtime > Change runtime type > T4). Upload it to
[colab.research.google.com](https://colab.research.google.com) and run top to
bottom; it produces the same metrics the simulated dashboard shows, measured on
real hardware.
