# LLM Failure Minimizer

> **These results are REAL.** Measured 2026-08-05 22:53 via live API calls against
> **gpt-4o-mini, claude-haiku-4-5, grok-4.3** (real ddmin search, live model as failure oracle). Reproduce with:
> `set -a; source ../real-benchmark/keys.env; set +a && python3 run_real.py`
> The original simulated runner is kept alongside for the zero-cost/no-key path.


Test-case minimization for LLM prompts, inspired by compiler bug reduction (ddmin /
C-Reduce). Given a long prompt that makes a model fail, find the smallest sub-prompt
that still reproduces the failure, so a developer can see the actual trigger.

## How it works

1. The prompt is split into segments (instructions, few-shot examples, context
   passages, formatting blocks), each tagged with a role.
2. `ddmin` (Zeller's delta debugging, implemented for real in `minimizer.py`) searches
   for a 1-minimal subset of segments that still fails.
3. A role-aware pass then tries removing whole roles first (all examples, all context),
   which converges much faster on typical prompts.
4. The report names the surviving segments: that is your failure trigger.

The failure oracle is pluggable. In the **real** run (`run_real.py`) the oracle is a
live model call: a candidate sub-prompt "fails" when the model's answer is not exactly
the expected number, decided by majority vote over several real samples and cached by
segment signature. The simulated runner (`run_experiments.py`) instead uses three
seeded bug patterns so the search can be exercised with no key and no cost.

## Example output

```
case: conflicting-dates
  original: 2,310 tokens over 23 segments
  minimal:  142 tokens over 2 segments
  trigger:  instruction "All dates must use the 2024 fiscal calendar"
            + context passage "...report uses the 2025 fiscal calendar..."
  oracle calls: 31
```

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
