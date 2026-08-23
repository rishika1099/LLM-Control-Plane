"""Shape bucketing as an optimisation over a real request-length distribution.

A compiled inference engine specialises code per input shape. With dynamic shapes,
every distinct sequence length triggers a fresh compilation, a "recompilation storm"
that can dominate latency. The usual fix is to bucket: pad each request up to the next
bucket boundary so only a handful of shapes are ever compiled. That trades two costs
against each other:

  recompilation  proportional to the number of buckets (each bucket is one compile)
  padding waste  the tokens spent padding each request up to its bucket ceiling,
                 summed over the whole request stream

Choosing K bucket boundaries to minimise total padding for a given K is a clean 1-D
optimisation, solved exactly here by dynamic programming (the same structure as 1-D
k-means with a ceiling cost). Sweeping K traces the recompilation/padding frontier, and
the optimal bucketing is compared against the naive policies deployers actually use:
pad-everything-to-max (one bucket, zero recompiles, maximum waste) and no bucketing at
all (one compile per distinct length, zero waste).
"""
from __future__ import annotations

import numpy as np


def padding_for_buckets(lengths: np.ndarray, boundaries: list) -> float:
    """Total tokens wasted padding each request up to its bucket ceiling."""
    boundaries = sorted(boundaries)
    ceils = np.array(boundaries)
    idx = np.searchsorted(ceils, lengths, side="left")
    idx = np.clip(idx, 0, len(ceils) - 1)
    return float(np.sum(ceils[idx] - lengths))


def optimal_buckets(lengths: np.ndarray, k: int) -> tuple:
    """K bucket ceilings minimising total padding, by DP over the sorted unique lengths.

    Buckets must be chosen from observed lengths (a ceiling only helps if some request
    actually reaches it), and the largest bucket must be the maximum length so nothing
    is left uncoverable. The DP splits the sorted distinct lengths into k contiguous
    groups, each padded up to its group maximum.
    """
    uniq, counts = np.unique(lengths, return_counts=True)
    m = len(uniq)
    k = min(k, m)
    # prefix sums for O(1) group padding cost.
    cnt = counts.astype(float)
    csum = np.concatenate([[0], np.cumsum(cnt)])
    wsum = np.concatenate([[0], np.cumsum(cnt * uniq)])

    def group_cost(i, j):  # requests in [i, j], padded to uniq[j]
        n = csum[j + 1] - csum[i]
        s = wsum[j + 1] - wsum[i]
        return uniq[j] * n - s

    INF = float("inf")
    dp = np.full((k + 1, m), INF)
    back = np.full((k + 1, m), -1, dtype=int)
    for j in range(m):
        dp[1, j] = group_cost(0, j)
    for b in range(2, k + 1):
        for j in range(b - 1, m):
            for i in range(b - 2, j):
                c = dp[b - 1, i] + group_cost(i + 1, j)
                if c < dp[b, j]:
                    dp[b, j] = c
                    back[b, j] = i
    # Recover boundaries ending at the last length.
    boundaries = []
    j = m - 1
    b = k
    while b > 0:
        i = back[b, j]
        boundaries.append(int(uniq[j]))
        j = i
        b -= 1
    return sorted(boundaries), float(dp[k, m - 1])


def uniform_buckets(lengths: np.ndarray, k: int) -> list:
    lo, hi = int(lengths.min()), int(lengths.max())
    return sorted({int(round(lo + (hi - lo) * (i + 1) / k)) for i in range(k)})


def total_cost(lengths, boundaries, recompile_ms: float, per_pad_token_ms: float) -> dict:
    """Wall-clock cost model: recompiles (once per bucket) plus per-token padding overhead."""
    pad = padding_for_buckets(lengths, boundaries)
    k = len(set(boundaries))
    recompile = k * recompile_ms
    padding = pad * per_pad_token_ms
    return {
        "buckets": k,
        "padding_tokens": pad,
        "recompile_ms": round(recompile, 1),
        "padding_ms": round(padding, 1),
        "total_ms": round(recompile + padding, 1),
    }
