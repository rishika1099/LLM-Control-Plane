# LLM Output Reliability Harness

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

```bash
python3 run_experiments.py
open dashboard/index.html
```
