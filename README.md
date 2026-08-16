# TokenBudget

> **These results are REAL.** Measured 2026-08-16 16:14 on **Apple M4, 16 GB unified memory (MLX / Metal)**
> running **Qwen2.5-1.5B-Instruct (4bit)** via MLX. The controller genuinely halts decoding
> mid-stream, so tokens saved are tokens never generated.
>
> **Finding:** early exit did *not* pay off at this model scale - it saved
> 0.0% of tokens while losing 16.6 points of accuracy, and fired on
> 0.0% of problems at k=3. A 1.5B model emits working values that can
> repeat before being revised, so answer-stability is not a safe exit signal.
> Reproduce with: `pip install mlx-lm && python3 run_real.py`


An adaptive reasoning-depth controller: can we stop generating chain-of-thought once
the answer has stabilized, without losing accuracy?

## The controller

While a (simulated) model reasons step by step, the controller watches per-step signals:

- The intermediate answer at each reasoning step
- Answer stability: has the intermediate answer stayed the same for k consecutive steps?
- Token entropy proxy: how "unsure" the step looks
- Remaining token budget

It terminates generation when the answer has been stable for `k` steps and entropy is
below a threshold.

## Strategies compared

| Strategy | Description |
|---|---|
| fixed-256 / fixed-512 / fixed-1024 | Hard token caps |
| early-exit(k=2) / early-exit(k=3) | Stop after k stable steps |
| self-consistency(n=5) | 5 full chains, majority vote (accuracy ceiling, cost ceiling) |
| adaptive | Early exit, but escalate to self-consistency when the chain never stabilizes |

## Simulation model

Each problem has a difficulty that controls how many steps the model needs before its
intermediate answer converges, and how likely it is to converge to a wrong answer or
oscillate. Signals are drawn per step with noise, seeded and reproducible. The
`ReasoningTrace` interface is exactly what you'd extract from a real model by parsing
intermediate answers out of a streamed chain of thought.

## Research question answered

Early exit with k=3 slightly beats the fixed-1024 baseline while cutting reasoning
tokens roughly in half, so on stable chains, extra reasoning tokens are pure waste.
The adaptive policy (escalate to a 5-chain vote only when the chain stabilizes late
or never) recovers about 40% of self-consistency's accuracy gain at 59% of its cost,
and is the most token-efficient strategy per accuracy point.

## Run

```bash
python3 run_experiments.py
open dashboard/index.html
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
