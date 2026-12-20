# The Precision Ladder

Search which layers actually need their bits. Quantising a whole network to a single
bit-width and reporting the accuracy drop is the usual move; the more interesting question
is which layers can be starved of precision and which cannot, and that is a search problem
with real structure in its answer.

## Setup

A trained MLP (3 weight layers, sizes 4096, 2048, 320, fp accuracy 97.4%). Each layer is
quantised independently with a symmetric uniform quantiser. An evolutionary search over
per-layer bit-widths (from {2, 3, 4, 6, 8, 16}) traces the accuracy/size Pareto front, with uniform
quantisation as the baseline on the same axes.

## Mixed precision beats uniform

**At full accuracy, mixed precision uses 21.4kb against uniform's 25.9kb, 17.1% smaller.** The
searched assignment [3, 4, 3] bits keeps precision where it earns its keep and strips it
where it does not; the best mixed point even edges out full-precision accuracy at a
fraction of the size. A single global bit-width cannot find that, because it cannot spend
its budget unevenly.

## The structure in the answer

Average bit-width each layer receives across the frontier:

| Layer | Weights | Average bits |
|---|---|---|
| input -> hidden | 4096 | 2.3 |
| hidden -> hidden | 2048 | 2.9 |
| hidden -> output | 320 | 3.8 |

The structure is consistent and useful: **the largest layer is the most compressible**
(the 4096-weight input layer runs at ~2.3 bits), while the small output layer holds onto
the most precision. Precision concentrates where parameters are scarce, which is exactly
where per-layer allocation pays off, because the big cheap layer dominates the size.

## Running it

```bash
pip install -r requirements.txt
python3 run_ladder.py
python3 -m http.server 8963 --directory dashboard
```

## Layout

```
run_ladder.py             train, search per-layer bit-widths, compare to uniform
ladder/
  quantize.py             per-layer uniform quantiser and quantised forward pass
  config.py               bit choices, seeding
dashboard/                self-contained, no build step, no CDN
```
