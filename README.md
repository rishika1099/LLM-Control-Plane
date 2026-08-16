# LLM Output Reliability Harness

> **These results are REAL.** Measured 2026-08-05 20:41 via live API calls against
> **gpt-4o-mini, claude-haiku-4-5, grok-4.3** (10 extraction tasks x 3 prompting strategies). Reproduce with:
> `set -a; source ../real-benchmark/keys.env; set +a && python3 run_real.py`
> The original simulated runner is kept alongside for the zero-cost/no-key path.


Tests whether structured LLM outputs are actually production-safe, and measures which
mitigation stack earns its keep.

## Fault taxonomy

The harness injects the failures that real structured-output pipelines see:

- Malformed JSON (trailing commas, single quotes, unquoted keys, markdown fences)
- Missing required fields
- Wrong field types (string where number expected)
- Hallucinated enum values
- Invalid dates
- Contradictory fields (end date before start date)
- Prompt injection carried through user-provided text
- Truncated output (hit max tokens mid-object)

## Approaches compared

| Approach | First-try valid rate driver |
|---|---|
| plain-prompting | "Respond in JSON" and hope |
| json-mode | Syntactically valid JSON guaranteed, semantics not |
| function-calling | Schema-shaped, occasional type and enum drift |
| grammar-constrained | Syntax + types guaranteed, semantic faults remain |
| plain + repair | Plain prompting, then the repair pipeline |

## Repair pipeline

`harness.py` implements a real repair chain that runs on every invalid output:
strip markdown fences, fix trailing commas and single quotes, coerce types against
the schema, drop unknown enum values to a default, and finally one retry. Each stage
logs what it fixed, so the report shows which repairs actually fire.

Validation is a small dependency-free JSON Schema subset validator (types, required,
enums, date format, cross-field rules).

## Metrics

First-try validity, validity after repair, retry rate, semantic-fault escape rate
(output validates but is wrong, the dangerous case), and injection pass-through.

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
