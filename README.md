# Self-Consistency and Reasoning Calibration Lab

When five reasoning chains agree, how often are they actually right? This lab generates
multiple reasoning paths per problem, measures agreement, and tests whether agreement
is a calibrated confidence signal.

## Pipeline

For each of 1,000 problems (difficulty drawn uniformly):

1. Sample n reasoning chains (each lands on an answer with difficulty-dependent
   correctness; wrong answers are drawn from a skewed distractor distribution so
   wrong chains can also agree with each other, which is the interesting failure).
2. Extract final answers and compute the agreement ratio (top vote share).
3. Select an answer per strategy.
4. Score correctness and bin by agreement to build a calibration curve.
5. Compute expected calibration error (ECE).

## Selection strategies

- majority: plain vote
- weighted: votes weighted by a noisy per-chain confidence score
- best-of-n: pick the single chain a noisy verifier scores highest
- verifier-rerank: majority vote among the verifier's top half
- single-chain baseline

## Key findings (simulated run)

- Agreement is informative but overconfident: chains that agree 100% at n=5 are right
  far less than 100% of the time on hard problems, because wrong chains correlate
  (they share the same tempting distractor).
- Accuracy grows with n but saturates around n=9 while cost grows linearly.
- Verifier-rerank beats plain majority only when the verifier's noise is below a
  threshold; otherwise it just burns tokens.

## Run

```bash
python3 run_experiments.py
open dashboard/index.html
```
