# InferRoute

> **These results are REAL.** Measured 2026-08-05 23:02 via live API calls against
> **gpt-4o-mini, grok-4.3** (16-request mixed workload x 4 routing policies, real token billing). Reproduce with:
> `set -a; source ../real-benchmark/keys.env; set +a && python3 run_real.py`
> The original simulated runner is kept alongside for the zero-cost/no-key path.


A latency-, cost-, and quality-aware router that decides which model serves each request,
then proves its value by replaying a mixed workload under four policies:

- `always-strong`: every request to the strongest model (the naive baseline)
- `always-cheap`: every request to the cheapest model
- `random`: uniform choice (sanity check)
- `router`: feature-based routing with confidence escalation

## Routing signals

For each request the router sees prompt length, task type hints (classification,
extraction, reasoning, code, long-document), a latency budget, and a small-model
confidence probe. Easy classification goes local; complex reasoning goes to the
strong model; long documents go to the long-context model; low-latency requests
prefer the quantized model. If the small model's confidence probe is below threshold,
the request escalates.

## Model catalog

| Model | Cost / 1M tokens | p50 latency | Strengths |
|---|---|---|---|
| local-3b-int4 | $0.04 | 180 ms | classification, extraction |
| mid-8b | $0.30 | 450 ms | general chat, light reasoning |
| large-70b | $2.80 | 1400 ms | hard reasoning, code |
| longctx-32b | $1.20 | 900 ms | 128k context documents |

## Metrics

Accuracy, mean and p95 latency, cost per 1k requests, escalation rate, and failure
rate, per policy. The interesting result from the **real** run: the router reaches
93.8% accuracy at 46.6% lower cost than always-strong (6.2 points behind it), and it
beats *random* routing 93.8% vs 75.0% at essentially identical spend - so the gain
comes from the routing decision itself, not merely from sometimes touching the strong
model. The dashboard's cost-accuracy frontier makes the tradeoff explicit.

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
