"""Real MNIST, fetched from OpenML and cached on disk."""
from __future__ import annotations

import os

import numpy as np
from sklearn.datasets import fetch_openml

from receipt.config import N_TEST, N_TRAIN, ROOT

CACHE = os.path.join(ROOT, "results", "mnist.npz")


def load():
    if os.path.exists(CACHE):
        z = np.load(CACHE)
        return z["xtr"], z["ytr"], z["xte"], z["yte"]
    X, y = fetch_openml("mnist_784", version=1, return_X_y=True, as_frame=False,
                        parser="liac-arff")
    X = (X.astype(np.float32) / 255.0 - 0.1307) / 0.3081
    y = y.astype(np.int64)
    rng = np.random.default_rng(0)
    idx = rng.permutation(len(X))
    tr, te = idx[:N_TRAIN], idx[N_TRAIN:N_TRAIN + N_TEST]
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    np.savez_compressed(CACHE, xtr=X[tr], ytr=y[tr], xte=X[te], yte=y[te])
    return X[tr], y[tr], X[te], y[te]
