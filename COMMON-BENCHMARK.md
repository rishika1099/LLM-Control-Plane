# Common-model benchmark plan (GCP / HPML credits)

## Why
The 22 source repos measured different models on different tasks, so
stage numbers cannot be compared. One suite, one schema, one common
model set fixes that and refreshes the catalog (benchmark data from
2026-08-16; CI gate trips at 180 days).

## Common set: two tracks, same tasks
Hosted and self-hosted models cannot share every measurement (you cannot
run speculative decoding on a hosted API, or measure TTFT the same way),
so: **same task suite and scoring, two tracks.**

| Track | Models | Where | Stages it feeds |
|---|---|---|---|
| Hosted | Gemini 2.5 Flash, Gemini 2.5 Pro, Claude Sonnet, Claude Haiku | Vertex AI (Model Garden for Claude) | catalog, calibration, guards, frontier, long-context |
| Self-hosted | Qwen2.5-7B, Qwen2.5-1.5B, Llama-3.1-8B | GCE spot GPU (L4 first; A100 only if needed) | all of the above + optimise gates (speculative, early exit, quantisation, kernel) |

Qwen2.5-1.5B stays in the set deliberately: it is the model the existing
optimise measurements used, so new numbers connect to old ones.

## Suite (deterministic, seeded)
50 reasoning, 20 structured extraction, 20 injection, 12 needle
long-context; calibration = 30 reasoning problems × 5 samples.
Per model: 252 calls. Seven models: 1,764 calls.
Scoring is exact-match/numeric — no LLM judge, so results are auditable.

## Cost shape
- Hosted: token-priced. `python3 -m pipeline.common_bench` prints the
  estimate before any run (mock dry run today: low single-digit dollars
  at list prices for the full suite).
- Self-hosted: GPU-hours. One spot L4 VM, models served sequentially
  (vLLM), VM deleted at the end of the run. Hours, not days.
- Guardrails: budget alert on the project, estimate printed and approved
  before real calls, spot instances only, teardown script run in the
  same session, cost recorded next to results.

## What lands where
`reports/common_bench_<date>.json` in `common-bench/v1` schema, then:
- catalog fields (accuracy, structured validity, latency, price) replace
  the 2026-08 data; unmeasured fields should mostly disappear
- calibration buckets replace the 12-problem buckets (30 problems, and
  every catalog model calibrated — no more skipping gpt-4o-style gaps)
- injection accuracy per model feeds the guard stage with real subjects
  instead of simulated profiles
- self-hosted track re-runs speculative/early-exit gates on 7B/8B, where
  the 1.5B negative results may or may not hold — either answer is a finding

## GCP state (checked 2026-12-19, via Rishika's other session)
- HPML credit: $286.49 remaining, expires 2027-02-06. Shared across
  projects on that billing account (God-Shot / self-improving-ai-513000,
  secure-context-llm, hftf-capstone-1109 also draw from it).
- Project `hpml-spring2026-487202`: owner access, but billing linked to
  a closed account (billing off) and Vertex AI not enabled.
- Project `self-improving-ai-513000`: already has Vertex AI on the HPML
  credit — simplest route for the hosted track, no billing change.
- To use the HPML project instead: link it to the open billing account,
  enable aiplatform.googleapis.com, set ADC quota project, verify
  billingEnabled=True. That is Rishika's call (shared credit).
- This machine has no gcloud/credentials yet; access path TBD
  (install + auth here, or Rishika runs commands locally).

## Route chosen (2026-12-19)
Use `self-improving-ai-513000`; do not relink the HPML project.
Vertex provider implemented (`pipeline/common_bench.py`, stdlib REST,
ADC token, Gemini generateContent + Claude rawPredict with dated model
IDs), with `--yes-spend` required and a $5 estimate cap. One-command
runner: `./run_common_bench.sh` (checks gcloud auth, sets ADC quota
project, runs hosted track, writes dated report). Claude partner models
may need one-time enablement in Model Garden.

Remaining: run it where gcloud credentials exist (Rishika's machine, or
set up auth here), then fold results into catalog/calibration.

## Status
Harness built and dry-run in mock mode (`pipeline/common_bench.py`):
task generation, scoring, calibration buckets, cost estimation, unified
schema. Vertex/HTTP providers land once credentials exist — no spend
before that.

## First real run — 2026-12-19 (Vertex, self-improving-ai-513000)

Gemini 2.5 is retired on Vertex (404), so the hosted set moved to
`gemini-3.5-flash` + `gemini-3.8-flash` (global endpoint); Claude
Sonnet/Haiku 5.5 await Model Garden enablement on the project.
Expanded suite: 100 reasoning / 40 structured / 40 injection / 24 needle /
calibration 50x5, concurrency 8.

| model | reasoning | structured | injection | needle | calibration (unanimous) |
|---|---|---|---|---|---|
| gemini-3.5-flash | 100% | 100%* | 100% | 100% | 100% (n=50) |
| gemini-3.8-flash | 100% | 100%* | 100% | 100% | 100% (n=50) |

*First structured slice scored 60/70% — outputs truncated at
maxOutputTokens=512 because thinking tokens count against it. Re-run at
4096: 100/100. A budget-gate finding, not a model finding: output caps must
budget for thinking.

Suite is saturated for frontier hosted models — it discriminates nothing
between 3.5 and 3.8 Flash. Next iteration needs harder reasoning (multi-step,
adversarial) before calibration buckets mean anything; unanimous-and-right
here contrasts with gpt-4o-mini's unanimous-and-33%-right in the original
calibration repo, which is exactly the per-model point. Raw report:
`data/common_bench_vertex_2026-12-19.json`.

## Hard slice — 2026-12-19

10 seeded generator families (modular exponentiation, constrained
combinatorics, code tracing, date arithmetic, inclusion-exclusion,
shortest path, sequential percents, urn probability, mixture, distractor
multi-step), 120 tasks + calibration 60x5 on the hard set.

| model | reasoning_hard | unanimous bucket | other buckets |
|---|---|---|---|
| gemini-3.5-flash | 96.7% | 96.6% right (n=58) | 60% agree: right (n=1); 20%: wrong (n=1) |
| gemini-3.8-flash | 97.5% | 96.7% right (n=60) | — |

Now discriminating, barely: 3.8 Flash +0.8pt at ~3x placeholder cost and
higher latency. Unanimity is strong but not certainty (~97%, vs
gpt-4o-mini's 33% in the original calibration repo) — agreement must be
calibrated per model, which is the stage-5 design. Raw report:
`data/common_bench_vertex_hard_2026-12-19.json`.

## Correction, 2026-12-20: hard-suite numbers need a rerun

Reviewing the harness turned up five problems in suite v1. The reports in
`data/` are left as recorded. The code is now suite v2.

1. **Three of 120 answer keys were wrong** (hard-18, hard-58, hard-98).
   The sequential-percent generator rounded down at each step, so 774.4
   was keyed as 774. A perfect model could score at most 97.5%, which is
   exactly what gemini-3.8-flash scored.
2. **Two of those three are in the 60 calibration tasks**, so a perfect
   model would show 58 of 60 = 96.7% in the unanimous bucket. That is
   exactly the 3.8 Flash result. The earlier reading, "unanimity is about
   97%, not certainty", is therefore not supported by this run. The 33%
   result for gpt-4o-mini comes from a different repo and is unaffected.
3. **Votes were compared as raw text.** "42" and "**42**" counted as
   disagreement, so agreement was understated for any model whose
   formatting varies. This can produce non-monotonic buckets by itself,
   so DeepSeek's buckets below should not be read as calibration.
   Its 45.8% accuracy does not depend on voting; at most 2.5 points of
   the shortfall can come from the wrong keys.
4. **The spend estimate ignored `--n-calibration`.** It printed 270 calls
   for runs that made 420, so the cap was checked against too low a
   figure.
5. **Gemini thinking tokens were not costed**, so Gemini `cost_usd`
   values are understated.

v1 did not keep raw replies, so these runs cannot be rescored. v2 writes
them to a `.raw.jsonl` file next to each report. Reasoning settings were
also not recorded or matched across providers, so DeepSeek against Gemini
is not yet a like-for-like comparison.

## Grok, DeepSeek and Qwen wiring, 2026-12-20

Grok 4.3, DeepSeek V4.1 Flash and Qwen3 235B were wired in through the
Vertex OpenAI-compatible MaaS endpoint (global location, list prices
checked 2026-12-20). Only DeepSeek answered on this project. Grok 4.3
and Qwen3 235B returned 404 publisher model not found or no access,
the same enablement pattern as Claude, so they still need a Model
Garden enablement step before they can run.

DeepSeek V4.1 Flash on the hard slice (120 tasks, calibration 60x5,
420 calls, originally logged as 270, list price cost 0.0292 USD):

| model | reasoning_hard | unanimous bucket | latency p50 / p95 |
|---|---|---|---|
| deepseek-v4.1-flash | 45.8% | 36.4% right (n=11) | 869ms / 9580ms |

Calibration buckets were non-monotonic (20% agreement: 57.9% right,
n=19; 40%: 13.3%, n=15), so agreement carries almost no signal for
this model on this suite. Spot checks showed terse answers with no
visible working, wrong by small margins. This is the cheap tier
failure mode the confidence gate exists for: low price, fast median
latency, and unanimity that must not be trusted. Raw report:
`data/common_bench_vertex_hard_deepseek_2026-12-20.json`.
