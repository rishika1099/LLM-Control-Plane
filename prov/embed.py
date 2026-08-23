"""Sentence embeddings for span attribution, via mean-pooled local-LM hidden states.

Attribution needs a semantic similarity between a summary sentence and the source
sentences, and doing it with the same local model that writes the summary keeps the
project dependency-light. Each sentence is embedded as the mean of the final hidden
states over its tokens, L2-normalised, and similarity is cosine. This is enough to
retrieve the source span a summary sentence is most likely drawn from; the entailment
check in verify.py then decides whether that span actually supports it.
"""
from __future__ import annotations

import numpy as np

from .config import LOCAL_MODEL


class Embedder:
    def __init__(self, model_id: str = LOCAL_MODEL):
        from mlx_lm import load

        self.model, tok = load(model_id)
        self.tokenizer = tok._tokenizer
        self.tokenizer.padding_side = "right"
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token

    def encode(self, sentences: list) -> np.ndarray:
        import mlx.core as mx

        if not sentences:
            return np.zeros((0, self.model.args.hidden_size), dtype=np.float32)
        enc = self.tokenizer(sentences, return_tensors="np", padding=True, truncation=True, max_length=64)
        ids = mx.array(enc["input_ids"])
        mask = mx.array(enc["attention_mask"].astype(np.float32))[:, :, None]
        hidden = self.model.model(ids)
        pooled = (hidden * mask).sum(axis=1) / mx.maximum(mask.sum(axis=1), 1.0)
        mx.eval(pooled)
        vecs = np.array(pooled, dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return vecs / norms


def best_source(summary_vec: np.ndarray, source_vecs: np.ndarray) -> tuple:
    """Return (index, cosine) of the most similar source sentence."""
    sims = source_vecs @ summary_vec
    idx = int(np.argmax(sims))
    return idx, float(sims[idx])
