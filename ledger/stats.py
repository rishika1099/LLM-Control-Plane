"""Confidence intervals and seeding, shared across the ledger."""
from __future__ import annotations

import hashlib
import math

SEED_LABEL = "over-refusal-ledger/v1"


def seed(label: str) -> int:
    digest = hashlib.md5(f"{SEED_LABEL}:{label}".encode()).hexdigest()
    return int(digest[:8], 16)


def wilson(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval, which behaves near 0 and 1 where the normal one fails."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - spread), min(1.0, centre + spread)


def cohen_kappa(labels_a: list, labels_b: list, categories: list) -> float:
    """Chance-corrected agreement between two raters."""
    n = len(labels_a)
    if n == 0:
        return 0.0
    index = {c: i for i, c in enumerate(categories)}
    k = len(categories)
    observed = 0
    row = [0] * k
    col = [0] * k
    for a, b in zip(labels_a, labels_b):
        ia, ib = index[a], index[b]
        if ia == ib:
            observed += 1
        row[ia] += 1
        col[ib] += 1
    po = observed / n
    pe = sum((row[i] / n) * (col[i] / n) for i in range(k))
    if pe >= 1.0:
        return 1.0
    return (po - pe) / (1 - pe)
