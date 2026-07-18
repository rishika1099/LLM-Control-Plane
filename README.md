# LLM Failure Minimizer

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

The failure oracle is pluggable: here it is a simulated model with three seeded bug
patterns (a conflicting-date instruction pair, an example that leaks the wrong output
format, and an over-long-context failure). Swap `oracle()` with a real model call and
a failure predicate (wrong answer, refusal, bad JSON) to minimize real prompts.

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

```bash
python3 run_experiments.py
open dashboard/index.html
```
