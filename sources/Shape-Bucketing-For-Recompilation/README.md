# Recompilation Storms

Shape bucketing as an optimisation problem for compiled inference serving. A compiled
engine specialises code per input shape, so with dynamic shapes every distinct
sequence length triggers a fresh compilation, a "recompilation storm" that can dominate
latency. The standard fix, bucketing, trades recompilation against padding waste, and
that trade-off has a clean optimisable form that most deployments solve by eyeballing.

## The real distribution

The request stream here is a **real** token-length distribution: 4,000 requests tokenised
from actual text, with 282 distinct lengths spanning 12&ndash;325 tokens. Those 282 distinct
values are the raw material of the storm: compiled naively, they are 282 separate
specialisations.

## The two costs, and the optimisation

- **recompilation**: one compile per bucket (800 ms each, the order-of-magnitude cost of a
  torch.compile specialisation)
- **padding waste**: tokens spent padding each request up to its bucket ceiling

Choosing K bucket boundaries to minimise total padding for a given K is a 1-D problem
solved exactly here by **dynamic programming** (the same structure as 1-D k-means with a
ceiling cost). Sweeping K traces the recompilation/padding frontier.

## Result

| Policy | Buckets (compiles) | Padding tokens | Total |
|---|---|---|---|
| no bucketing | 282 | 0 | 225.6s |
| pad to max | 1 | 0.47M | 10.15s |
| **optimal (3 buckets)** | 3 | 0.16M | **5.60s** |

The DP-optimal policy uses **3 buckets** (boundaries at 181, 275, 325 tokens) for a total of
5.60s, **44.8% below the better of the two naive extremes**, the 282-compile storm
and pad-everything-to-max. Optimal placement also beats uniform bucketing at the same
bucket count, because it puts boundaries where the request mass actually is rather than
at evenly spaced lengths.

The token-length distribution is derived once from real tokenised text and cached; the
recompile constant is the one modelled quantity, and the optimisation and distribution
are real.

## Running it

```bash
pip install -r requirements.txt
python3 run_storms.py
python3 -m http.server 8946 --directory dashboard
```

## Layout

```
run_storms.py             sweep bucket counts, compare policies, find the optimum
storms/
  bucketize.py            DP-optimal bucketing, uniform buckets, the cost model
  config.py               seeding
dashboard/                self-contained, no build step, no CDN
```
