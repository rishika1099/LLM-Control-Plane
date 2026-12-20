"""Teacher, students, and distillation. All real training on real MNIST."""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from receipt.config import ALPHA, BATCH, STEPS, TEMPERATURE

DEVICE = "cpu"


class MLP(nn.Module):
    def __init__(self, width, depth=2, n_in=784, n_out=10):
        super().__init__()
        layers, d = [], n_in
        for _ in range(depth):
            layers += [nn.Linear(d, width), nn.ReLU()]
            d = width
        layers += [nn.Linear(d, n_out)]
        self.net = nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x)


def _loader(x, y, rng, n):
    i = rng.choice(len(x), n, replace=False)
    return x[i], y[i]


def train(x, y, width, depth, seed, steps=STEPS, teacher_logits=None, lr=1.5e-3):
    """Train a model. If teacher logits are given, distil against them."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = MLP(width, depth).to(DEVICE)
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=steps)
    X = torch.tensor(x, device=DEVICE)
    Y = torch.tensor(y, device=DEVICE)
    T = None if teacher_logits is None else torch.tensor(teacher_logits, device=DEVICE)

    for _ in range(steps):
        idx = rng.choice(len(X), BATCH, replace=False)
        out = net(X[idx])
        hard = F.cross_entropy(out, Y[idx])
        if T is None:
            loss = hard
        else:
            # match the teacher's full distribution, softened, plus the true labels
            soft = F.kl_div(F.log_softmax(out / TEMPERATURE, dim=1),
                            F.softmax(T[idx] / TEMPERATURE, dim=1),
                            reduction="batchmean") * (TEMPERATURE ** 2)
            loss = ALPHA * soft + (1 - ALPHA) * hard
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
    return net


@torch.no_grad()
def logits(net, x, chunk=4000):
    net.eval()
    out = []
    for i in range(0, len(x), chunk):
        out.append(net(torch.tensor(x[i:i + chunk], device=DEVICE)).cpu().numpy())
    return np.concatenate(out)


def n_params(width, depth, n_in=784, n_out=10):
    total, d = 0, n_in
    for _ in range(depth):
        total += d * width + width
        d = width
    return total + d * n_out + n_out
