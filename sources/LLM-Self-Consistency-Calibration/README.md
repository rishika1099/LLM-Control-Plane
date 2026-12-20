# Self-Consistency and Reasoning Calibration Lab

> **These results are REAL.** Measured 2026-08-05 20:38 via live API calls against
> **gpt-4o-mini, claude-haiku-4-5, grok-4.3** (12 multi-step problems x 5 sampled chains). Reproduce with:
> `set -a; source ../real-benchmark/keys.env; set +a && python3 run_real.py`
> The original simulated runner is kept alongside for the zero-cost/no-key path.


When five reasoning chains agree, how often are they actually right? This lab generates
multiple reasoning paths per problem, measures agreement, and tests whether agreement
is a calibrated confidence signal.

## Pipeline

For each of **12 multi-step problems with verifiable answers** (real run; the
simulated runner uses 1,000 synthetic problems):

1. Sample n reasoning chains (each lands on an answer with difficulty-dependent
   correctness; wrong answers are drawn from a skewed distractor distribution so
   wrong chains can also agree with each other, which is the interesting failure).
2. Extract final answers and compute the agreement ratio (top vote share).
3. Select an answer per strategy.
4. Score correctness and bin by agreement to build a calibration curve.
5. Compute expected calibration error (ECE).

## Selection strategies

- majority: plain vote
- weighted: votes weighted by a noisy per-chain confidence score
- best-of-n: pick the single chain a noisy verifier scores highest
- verifier-rerank: majority vote among the verifier's top half
- single-chain baseline

## Key findings (simulated run)

- Agreement is informative but overconfident: chains that agree 100% at n=5 are right
  far less than 100% of the time on hard problems, because wrong chains correlate
  (they share the same tempting distractor).
- Accuracy grows with n but saturates around n=9 while cost grows linearly.
- Verifier-rerank beats plain majority only when the verifier's noise is below a
  threshold; otherwise it just burns tokens.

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
