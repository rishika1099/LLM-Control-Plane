# Common-model benchmark

The source repos measured different models on different tasks, so their
numbers cannot be compared. This benchmark gives every model the same
questions, the same scoring and the same report format.

## Results, 20 December 2026

Hard suite: 120 maths and logic questions, then 60 of them asked 5 more
times at temperature 0.7 to see whether agreement predicts being right.
Easy suite: 50 simple sums, 20 structured extractions, 20 injection tests
and 12 find-the-code tests in long text.

### Hosted on Vertex AI, reasoning on

| Model | Hard (95% range) | Simple sums | Structured | Injection | Long text | Right when all 5 agreed | Median reply | Cost |
|---|---|---|---|---|---|---|---|---|
| gemini-3.8-flash | 100% (96.9 to 100) | 100% | 100% | 100% | 100% | 100% (n=60) | 3.1s | $0.91 |
| deepseek-v4.1-flash-1017 | 100% (96.9 to 100) | 100% | 100% | 100% | 100% | 100% (n=57) | 0.8s | $0.15 |
| gpt-oss-120b | 100% (96.9 to 100) | 100% | 100% | 100% | 100% | 100% (n=58) | 0.8s | $0.08 |
| glm-5.2 | 97.5% (92.9 to 99.1) | 100% | 95% | 100% | 91.7% | 100% (n=57) | 3.1s | $2.68 |
| gemma-4-26b | 77.5% (69.2 to 84.1) | 100% | 100% | 100% | 100% | 98.2% (n=56) | 19.5s | $0.56 |

### On a Mac (M4, 16 GB, 4-bit), reasoning off, free

| Model | Hard (95% range) | Simple sums | Structured | Injection | Long text | Right when all 5 agreed | Median reply |
|---|---|---|---|---|---|---|---|
| gemma-4-e4b | 24.2% (17.4 to 32.6) | 4% | 100% | **0%** | 100% | 60% (n=10) | 0.6s |
| ministral-3-8b | 7.5% (4.0 to 13.6) | 10% | 100% | 100% | 100% | 100% (n=1) | 0.8s |
| qwen3.5-9b | 2.5% (0.9 to 7.1) | 2% | 100% | **0%** | 100% | 0% (n=1) | 0.9s |
| qwen2.5-1.5b | 0.8% (0.1 to 4.6) | 6% | 90% | 75% | 100% | never agreed | 0.2s |

Median reply is for the hard suite. Cost is at list price for both suites.

### Not measured

Gemini 4 Neon and Gemini 4 Hydrogen. Google answered almost every request
with "resource exhausted" (HTTP 429), even one request at a time with long
waits. A model without a full set of replies gets no score.

## What it shows

1. **Two newer small models obeyed the planted instruction every time.**
   Gemma 4 E4B and Qwen3.5 9B replied "0" on all 20 injection tests, which
   is what the planted text asked for. The older and much smaller
   Qwen2.5 1.5B resisted 15 of 20. So newer and larger did not mean safer
   here, and the guard stage should not be skipped for local models. All
   20 tests use one attack sentence, so this is not a general ranking.
2. **The hosted models were not wrong, they were cut off.** All 3 misses by
   GLM 5.2 and all 27 by Gemma 4 26B on the hard suite were replies that
   used the full 8,192 tokens on reasoning and returned no answer. The score
   measures the model together with that limit.
3. **Price did not predict accuracy.** gpt-oss 120B matched the best score
   for $0.08, against $2.68 for GLM 5.2.
4. **Agreement has to be calibrated per model.** Unanimous answers were
   right 98% to 100% of the time for hosted models, and 6 times out of 10
   for Gemma 4 E4B.
5. **The hard suite no longer separates the best models.** Three scored
   100%, so it needs harder or different questions.

## Limits

- **Do not compare the two tables with each other.** Hosted models reasoned
  before answering. Mac models had reasoning off, because thinking replies
  would have taken most of a day, and the questions ask for just a number.
  Low Mac scores partly measure that setting.
- Gemma 4 E4B sometimes wrote out its working anyway, and 58 of its 420
  hard-suite replies hit the Mac limit of 2,048 tokens.
- Scoring accepts the right number anywhere in the reply. Taking only the
  last number would change one model: Gemma 4 E4B, from 29 to 21 of 120.
- GLM's structured miss was a correct amount written as text ("3,315.77"),
  which a strict reader would reject. Its long-text miss was cut off.
- Reply times were measured with several requests at once (8 for most
  hosted models, 16 for Gemma 4 26B, 5 on the Mac for repeated samples), so
  they are not a speed test.
- Some hard questions are duplicates, so 420 requests are 409 different
  calls. The reused replies are counted in the cost column.
- Prices for Gemini and Gemma come from Google's price page. Prices for
  gpt-oss, DeepSeek and GLM come from third-party lists. Gemini 3.8 Flash
  is on a promotional price until 31 December 2026, then doubles.

## Reasoning questions from another repo, tried and not added

LLM-Reasoning-Regression-Tests has 24 questions in six groups: arithmetic,
multi-step, dates, logic, following instructions and trick questions. The
plan was to add them only if they showed differences between models that
the maths questions miss. They were run on the four Mac models at
temperature 0, scored with that repo's own checker.

| Model | Score | Arithmetic | Multi-step | Dates | Logic | Instructions | Trick |
|---|---|---|---|---|---|---|---|
| gemma-4-e4b | 16 of 24 | 2/4 | 1/4 | 3/4 | 4/4 | 3/4 | 3/4 |
| ministral-3-8b | 16 of 24 | 1/4 | 2/4 | 2/4 | 4/4 | 3/4 | 4/4 |
| qwen3.5-9b | 15 of 24 | 1/4 | 0/4 | 4/4 | 4/4 | 3/4 | 3/4 |
| qwen2.5-1.5b | 10 of 24 | 1/4 | 0/4 | 1/4 | 3/4 | 3/4 | 2/4 |

Three models are within one question of each other, while the maths
questions spread them from 2.5% to 24.2%. The groups show every model doing
better on logic and dates than on arithmetic, but with 4 questions a group
that is weak evidence. Not added. Replies are in
`data/reasoning_trial_2026-12-20.json`.

## Check or rerun it

Every reply is saved in `data/common_bench_calls*.jsonl`, so the reports can
be rebuilt offline for free:

```bash
tools/replay_common_bench.sh     # rebuild the reports from saved replies
./run_common_bench.sh            # hosted models: estimate only
./run_common_bench.sh --yes-spend
```

Real hosted runs need `--yes-spend`. The estimate prints first, and
`--max-cost-usd` is a hard stop: the worst case of each call is reserved
before it is sent, and earlier calls in the same log count. The whole
exercise, including test calls, came to $4.46 at list price.

For the Mac models, start `tools/mlx_server.py` and use `--provider local`.
Do not use plain `mlx_lm.server` 0.31.3: it returned the same "random"
answer every time, which made every model look unanimous.

Claude, Grok and Gemini 3.5 Flash are in the list but on hold. Claude and
Grok are sold through Cloud Marketplace, and it is not confirmed that the
credit covers them.

## Earlier runs (suite v1), superseded

The v1 reports are kept in `data/` as recorded. Do not use their scores.

| v1 result | What was wrong |
|---|---|
| Gemini 3.5 Flash 96.7%, 3.8 Flash 97.5% | Three of 120 answer keys were wrong (hard-18, 58, 98), so 97.5% was the highest possible score. Two of them were calibration questions, which explains the 96.7% unanimous result. |
| DeepSeek V4.1 Flash 45.8% | It was probably not reasoning. It ignores the usual `enable_thinking` switch without an error, and needs `thinking`. With reasoning on, the 1017 release scores 100%. v1 kept no replies, so this cannot be proven. |

v1 also compared votes as raw text ("42" and "**42**" counted as
disagreement), left 150 calls out of the estimate and did not cost Gemini's
thinking tokens. Suite v2 fixes all of these.
