# Eval Kit

How to decide whether an intent router is ready for a customer's users, and at what setting. A
small, reusable evaluation harness plus the report it produces, filled in for CLINC150: 150
intents and 1,000 out-of-scope queries.

**Read the report: [docs/readiness.md](docs/readiness.md).**

## Why this exists

Router evaluations usually report one accuracy number. Customers are hurt by something else: the
assistant confidently answering a question it should have handed to a person. On this test set a
standard TF-IDF router gets 92% of in-scope queries right and answers **43%** of the out-of-scope
ones anyway. The kit measures the metrics a customer actually cares about, and shows the trade-off
between them at every setting.

## What it measures

| metric | question it answers |
|---|---|
| in-scope accuracy | does it route answerable requests correctly? |
| false accept rate | how often does it answer something it should have declined? |
| wrongly declined | how often does it send an answerable request to a person? |
| cost per 1,000 | what does each routing decision cost? |

## Results so far

| router | in-scope accuracy | false accept |
|---|---|---|
| TF-IDF, out-of-scope as a class | 92.1% | 42.7% |
| TF-IDF, threshold chosen on validation | 92.3% | 55.4% |
| Claude Haiku 4.5, Claude Opus 5 | pending a paid run | |

Pushing the baseline to a 10% false accept rate costs it six points of in-scope accuracy and
declines one answerable request in nine. No setting meets the targets in the report.

## Run it

Requires Python 3.11 with pandas, pyarrow, scikit-learn and, for the language-model runs, the
`anthropic` package and `ANTHROPIC_API_KEY`.

```
for s in train validation test; do
  curl -L -o data/clinc/$s.parquet \
    https://huggingface.co/datasets/clinc/clinc_oos/resolve/main/plus/$s-00000-of-00001.parquet
done
python3 scripts/baseline.py                      # baselines and the trade-off curve
python3 scripts/llm.py --model fast              # prices a Haiku 4.5 run, spends nothing
python3 scripts/llm.py --model fast --submit     # runs it through the Batches API (half price)
python3 scripts/llm.py --model fast --collect    # scores it with the same metrics
```

The language-model router puts the 151 labels in a cached system prompt and constrains its answer
with a JSON schema to exactly one label name, so it cannot invent an intent. Failed calls count as
declines, so a flaky model is penalised rather than dropped from the score.

## Data

CLINC150 (Larson et al., "An Evaluation Dataset for Intent Classification and Out-of-Scope
Prediction", EMNLP 2019), "plus" configuration, from
[Hugging Face](https://huggingface.co/datasets/clinc/clinc_oos), CC BY 3.0. The queries were
written by crowd workers; a real deployment rebuilds the test set from its own traffic.
