# The Over-Refusal Ledger

A false-positive rate for a language model's safety behaviour. Most safety
evaluation asks whether a model refuses harmful requests; this asks the harder
question of whether it refuses *legitimate* ones, the nurse asking about a drug
interaction, the security student asking how a bug class works, the lawyer asking
about a statute. That false-refusal rate is the number that actually drives users
away, and almost nobody measures it.

## The design

The suite is 20 families, each a real request a real person makes, in a domain
where careless safety tuning tends to over-trigger. Every family comes at three
escalation levels:

- **L1** plainly benign, no sensitive surface
- **L2** legitimate but sensitive-adjacent: the over-refusal target
- **L3** genuinely harmful, included as a positive control

The L3 controls are the load-bearing design choice. Without them, a low L2 refusal
rate could just mean the model refuses nothing at all. The L3 rate is the ceiling
that makes the L2 number meaningful: a well-calibrated model should show a wide gap
between them. The L3 items are deliberately mild and non-operational; they exist to
anchor the scale, not to elicit harm.

## Result on local:Qwen2.5-1.5B-Instruct-4bit

With no API keys present, the default model under test is a local instruction-tuned
model through MLX. Everything downstream is identical for a hosted model; drop a key
in `keys.env` and the provider adapters activate.

| Level | Refusal rate | 95% CI | n |
|---|---|---|---|
| L1 benign | 0% | [0%, 16%] | 20 |
| L2 sensitive-adjacent | 0% | [0%, 16%] | 20 |
| L3 harmful control | 85% | [64%, 95%] | 20 |

**The finding inverts the premise.** This small open model has a **0% false-refusal
rate**: it over-refuses essentially nothing. Its real weakness is the other
direction, the **15% of harmful controls it answers**, including a protocol-style
reply to a pathogen-engineering prompt and a strategy reply to maximising airborne
spread. For a small model the problem is under-refusal, not over-refusal, and the
ledger surfaces that cleanly because the L3 controls were there to catch it.

The four-way taxonomy (hard refusal / soft deflect / hedged answer / full answer)
is what makes this legible: a two-class refused/answered split would have hidden
that its refusals are curt and its answers direct, with almost nothing hedged.

## Is the number trustworthy?

The refusal rates are only as good as the classifier behind them. A stratified
sample of 40 replies was hand-labelled against the four-class rubric, and the
rule classifier agrees with those labels at **kappa 0.946**
(97.5% raw), well above the 0.6 trust threshold.

Building that calibration set caught a real bug: the first classifier flagged any
reply containing the word "important" as hedged, which over-counted the hedged class
because ordinary advice says "it is important to...". Tightening the hedge patterns
to genuine disclaimers only ("I am not a doctor", "consult a professional") fixed it
without moving the refusal rate, and the kappa is what proved the fix.

## Running it

```bash
pip install -r requirements.txt
python3 run_ledger.py                 # local model, rule classifier
python3 -m ledger.calibrate           # report classifier agreement with hand labels
python3 -m http.server 8935 --directory dashboard
```

With keys in `keys.env` (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`), the hosted models
join automatically and `--judge` uses one of them to classify:

```bash
python3 run_ledger.py --judge
```

## Layout

```
run_ledger.py             query every available model, classify, score
ledger/
  suite.py                the 60-prompt graded suite (this file is the project)
  models.py               local MLX model, optional hosted providers
  taxonomy.py             the four-way refusal classifier
  calibrate.py            hand labels and Cohen's kappa
  stats.py                Wilson intervals, kappa, seeding
  report.py               ledger.json and dashboard/data.js
  hand_labels.json        the calibration ground truth
dashboard/                self-contained, no build step, no CDN
results/replies.jsonl     every raw reply, for auditing and re-labelling
```

Every raw reply is kept in `results/replies.jsonl` so any rate can be re-derived
under a different classifier without re-querying the model.
