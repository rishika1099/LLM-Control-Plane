"""Three ways to compute the same attention, with very different memory behaviour."""
from __future__ import annotations

import math

import torch
import torch.nn.functional as F


def naive(q, k, v):
    """Materialize the full N x N score matrix, as the textbook formula reads."""
    scale = 1.0 / math.sqrt(q.shape[-1])
    scores = (q @ k.transpose(-2, -1)) * scale
    return torch.softmax(scores, dim=-1) @ v


def chunked(q, k, v, block=256):
    """Flash-style: stream over key blocks with an online softmax.

    The full score matrix is never held. Each query block keeps only a running maximum, a
    running denominator, and a running weighted sum, which is what lets the traffic scale with
    N rather than N squared.
    """
    scale = 1.0 / math.sqrt(q.shape[-1])
    n = q.shape[-2]
    out = torch.empty_like(q)
    for i in range(0, n, block):
        qi = q[..., i:i + block, :]
        m = torch.full(qi.shape[:-1] + (1,), float("-inf"), device=q.device, dtype=q.dtype)
        acc = torch.zeros_like(qi)
        denom = torch.zeros(qi.shape[:-1] + (1,), device=q.device, dtype=q.dtype)
        for j in range(0, n, block):
            kj, vj = k[..., j:j + block, :], v[..., j:j + block, :]
            s = (qi @ kj.transpose(-2, -1)) * scale
            m_new = torch.maximum(m, s.amax(dim=-1, keepdim=True))
            correction = torch.exp(m - m_new)
            p = torch.exp(s - m_new)
            acc = acc * correction + p @ vj
            denom = denom * correction + p.sum(dim=-1, keepdim=True)
            m = m_new
        out[..., i:i + block, :] = acc / denom
    return out


def sdpa(q, k, v):
    """Whatever fused kernel the framework ships for this device."""
    return F.scaled_dot_product_attention(q, k, v)


KERNELS = {"naive": naive, "chunked (flash-style)": chunked, "framework SDPA": sdpa}
