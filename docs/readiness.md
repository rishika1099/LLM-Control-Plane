# Readiness report: an intent router for a virtual assistant

The document a forward-deployed engineer hands a customer before an intent router goes live. It
answers one question: **is this router safe to put in front of your users, and at what setting?**
Filled in here for CLINC150; the template is the product.

**Status: baseline measured; language-model columns pending a paid run** (about $2.15 for Claude
Haiku 4.5 and $10.74 for Claude Opus 5 on the full test set, at batch prices, before any caching).

## 1. What the customer needs, in their words

Before any model: what happens when the router is wrong?

- **Routed to the wrong intent:** the user gets the wrong answer or the wrong form.
- **Declined an in-scope request:** the user is sent to a person who did not need to be involved.
- **Answered an out-of-scope request (a false accept):** the assistant confidently does something
  unrelated to what was asked. Usually the most damaging, because the user is not told it failed.

The customer sets the targets. For this report, assumed targets:

| metric | target |
|---|---|
| in-scope accuracy | at least 90% |
| false accept rate | at most 10% |
| in-scope requests wrongly declined | at most 5% |

## 2. The test set

5,500 held-out queries: 30 for each of 150 intents, plus 1,000 that fit none of them (18.2%). The
queries were written by crowd workers for the CLINC150 benchmark, not taken from a live product.
**Before any real launch, rebuild this set from the customer's own traffic**; the kit's scripts
take any labelled table.

## 3. Results

| router | in-scope accuracy | false accept | wrongly declined | overall | cost per 1,000 |
|---|---|---|---|---|---|
| TF-IDF, out-of-scope as a class | 92.1% | **42.7%** | | 85.8% | ~$0 |
| TF-IDF, threshold chosen on validation | 92.3% | **55.4%** | | 83.7% | ~$0 |
| Claude Haiku 4.5 | pending | pending | pending | pending | ~$0.39 est. |
| Claude Opus 5 | pending | pending | pending | pending | ~$1.95 est. |

The baseline routes in-scope queries well and fails the one metric that matters most: it answers
four in ten questions it should have declined. Choosing its threshold for overall accuracy made
that worse, because overall accuracy barely rewards declining: out-of-scope is under a fifth of the
set.

## 4. The trade-off, at every setting

Read off the test set for the thresholded baseline, to show the shape of the choice rather than
to pick a setting:

| false accept at most | in-scope accuracy | in-scope wrongly declined |
|---|---|---|
| 30% | 91.1% | 3.7% |
| 20% | 90.1% | 5.4% |
| 10% | 86.0% | 11.2% |
| 5% | 78.8% | 19.9% |

No setting of the baseline meets all three targets. At a 10% false accept rate it declines one
in-scope request in nine. That is the bar a language-model router has to clear: not higher
accuracy, but a better point on this curve.

## 5. Go / no-go

| | baseline | Haiku 4.5 | Opus 5 |
|---|---|---|---|
| meets all three targets at some setting | **no** | pending | pending |

## 6. Before launch, whatever the result

- Rebuild the test set from real traffic, including the customer's own out-of-scope queries.
- Agree the targets in section 1 with the customer in writing; they decide the setting.
- Pick the threshold on validation data for the agreed false-accept target, then confirm it once
  on test.
- Monitor in production: sample declined and accepted queries weekly and relabel them. The
  out-of-scope mix changes as users learn what the assistant can do.
