# Provenance-Preserving Summariser

A summariser where every sentence carries the span it came from, and the sentences the
source does not support get named. Summarisers are usually scored with ROUGE, which says
nothing about whether the summary is faithful. This attributes each generated sentence to
its source span, checks entailment, and reports an unsupported-sentence rate, turning
hallucination from an anecdote into a number.

## How it works

For each summary sentence:

1. **Attribute** it to the source sentence it is most similar to, using embeddings from
   the same local model (mean-pooled hidden states, cosine similarity).
2. **Verify** that the attributed span actually entails the sentence, using the local
   model as a natural-language-inference judge.

A sentence whose best span does not entail it is flagged unsupported.

## The verifier is validated before it is trusted

Attribution has no gold labels at scale, so the NLI verifier is first scored against 20
claims whose supported/hallucinated status is known by construction:

| | Value |
|---|---|
| verifier accuracy | 100% |
| hallucination recall | 100% |
| hallucination precision | 100% |
| confusion (tp/tn/fp/fn) | 12 / 8 / 0 / 0 |

The verifier labels every validation claim correctly. Twenty claims is a small set, so the
perfect score has wide intervals; the point is that the pipeline produces a checkable
number rather than a ROUGE score that hides faithfulness entirely.

## On real summaries

Run on the model's own summaries, the unsupported-sentence rate is **9%** (1 of 11
sentences). The one flagged sentence is a borderline paraphrase (the source says "cacao",
the summary says "chocolate"), which is an honest reminder that a strict entailment check
occasionally over-flags loose but faithful rewording. The dashboard shows every sentence
with its cited span and support status.

## Running it

```bash
pip install -r requirements.txt
python3 run_prov.py
python3 -m http.server 8952 --directory dashboard
```

## Layout

```
run_prov.py               validate the verifier, summarise with provenance
prov/
  verify.py               summariser, sentence splitting, NLI entailment judge
  embed.py                local-LM sentence embeddings and span retrieval
  data.py                 source passages and the labelled validation claims
  config.py               model ids, seeding
dashboard/                self-contained, no build step, no CDN
```
