"""Per-layer weight quantisation and a forward pass over the quantised network.

A trained MLP is quantised layer by layer: each weight matrix is mapped to a fixed number
of levels (2**bits) spanning its own min-max range, the standard symmetric uniform
quantiser. Different layers can be given different bit-widths, which is the whole point:
the question is which layers actually need their bits, and a per-layer assignment can be
much cheaper than a uniform one at the same accuracy.
"""
from __future__ import annotations

import numpy as np


def quantise(W: np.ndarray, bits: int) -> np.ndarray:
    if bits >= 16:
        return W
    lo, hi = W.min(), W.max()
    if hi <= lo:
        return W
    levels = 2 ** bits - 1
    q = np.round((W - lo) / (hi - lo) * levels)
    return q / levels * (hi - lo) + lo


class MLP:
    """A forward pass over sklearn-style (coefs, intercepts) with ReLU hidden and softmax out."""

    def __init__(self, coefs, intercepts):
        self.coefs = coefs
        self.intercepts = intercepts

    def predict(self, X, bit_assignment) -> np.ndarray:
        a = X
        n_layers = len(self.coefs)
        for i, (W, b) in enumerate(zip(self.coefs, self.intercepts)):
            Wq = quantise(W, bit_assignment[i])
            z = a @ Wq + b
            a = np.maximum(z, 0) if i < n_layers - 1 else z
        return a.argmax(1)

    def sizes(self) -> list:
        return [W.size for W in self.coefs]


def total_bits(assignment, sizes) -> int:
    return int(sum(b * s for b, s in zip(assignment, sizes)))


def accuracy(mlp, X, y, assignment) -> float:
    return float((mlp.predict(X, assignment) == y).mean())
