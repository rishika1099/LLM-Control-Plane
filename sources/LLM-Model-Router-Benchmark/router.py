"""InferRoute: workload generator, model catalog, routing policies."""

import random
from dataclasses import dataclass

TASKS = ["classification", "extraction", "chat", "reasoning", "code", "long_doc"]


@dataclass
class Request:
    task: str
    prompt_tokens: int
    difficulty: float          # 0..1
    latency_budget_ms: float   # 0 = no budget


@dataclass
class ModelSpec:
    name: str
    cost_per_mtok: float
    p50_ms: float
    ctx_limit: int
    # base accuracy per task, degraded by difficulty
    skill: dict


CATALOG = [
    ModelSpec("local-3b-int4", 0.04, 180, 8192,
              {"classification": 0.93, "extraction": 0.90, "chat": 0.78,
               "reasoning": 0.42, "code": 0.38, "long_doc": 0.30}),
    ModelSpec("mid-8b", 0.30, 450, 16384,
              {"classification": 0.95, "extraction": 0.93, "chat": 0.88,
               "reasoning": 0.63, "code": 0.58, "long_doc": 0.52}),
    ModelSpec("large-70b", 2.80, 1400, 32768,
              {"classification": 0.97, "extraction": 0.96, "chat": 0.94,
               "reasoning": 0.86, "code": 0.83, "long_doc": 0.74}),
    ModelSpec("longctx-32b", 1.20, 900, 131072,
              {"classification": 0.95, "extraction": 0.94, "chat": 0.90,
               "reasoning": 0.72, "code": 0.66, "long_doc": 0.91}),
]
BY_NAME = {m.name: m for m in CATALOG}


def gen_workload(n: int, seed: int = 3):
    rng = random.Random(seed)
    mix = [("classification", 0.28), ("extraction", 0.18), ("chat", 0.24),
           ("reasoning", 0.15), ("code", 0.09), ("long_doc", 0.06)]
    reqs = []
    for _ in range(n):
        r = rng.random()
        acc = 0.0
        task = mix[-1][0]
        for t, p in mix:
            acc += p
            if r <= acc:
                task = t
                break
        if task == "long_doc":
            toks = rng.randint(5000, 30000)
        elif task in ("reasoning", "code"):
            toks = rng.randint(300, 4000)
        else:
            toks = rng.randint(40, 1200)
        budget = rng.choice([0, 0, 0, 400, 800])  # 40% of traffic has an SLO
        reqs.append(Request(task, toks, rng.random(), budget))
    return reqs


def simulate_call(model: ModelSpec, req: Request, rng) -> dict:
    """Returns outcome of serving req on model: correct?, latency, cost."""
    if req.prompt_tokens > model.ctx_limit:
        return {"correct": False, "latency_ms": model.p50_ms, "cost": 0.0,
                "failed": True}
    p = model.skill[req.task] * (1 - 0.35 * req.difficulty)
    correct = rng.random() < p
    latency = rng.gauss(model.p50_ms, model.p50_ms * 0.18)
    latency += req.prompt_tokens * 0.012  # prefill share
    out_toks = 150 if req.task in ("chat", "reasoning", "code") else 40
    cost = (req.prompt_tokens + out_toks) / 1e6 * model.cost_per_mtok
    return {"correct": correct, "latency_ms": max(40, latency), "cost": cost,
            "failed": False}


def small_confidence(req: Request, rng) -> float:
    """Confidence probe from the 3B model (cheap, noisy signal)."""
    base = BY_NAME["local-3b-int4"].skill[req.task] * (1 - 0.35 * req.difficulty)
    return min(1.0, max(0.0, rng.gauss(base, 0.12)))


# ---------------------------------------------------------------- policies

def route_always(name):
    def f(req, rng):
        return name, False
    f.__name__ = name
    return f


def route_random(req, rng):
    return rng.choice(CATALOG).name, False


def route_smart(req, rng, conf_threshold=0.62):
    # hard constraints first
    if req.task == "long_doc" or req.prompt_tokens > 16384:
        return "longctx-32b", False
    if req.latency_budget_ms and req.latency_budget_ms < 500:
        return "local-3b-int4", False
    if req.task in ("classification", "extraction"):
        conf = small_confidence(req, rng)
        if conf >= conf_threshold:
            return "local-3b-int4", False
        return "mid-8b", True  # escalated
    if req.task == "chat":
        return ("mid-8b", False) if req.difficulty < 0.7 else ("large-70b", True)
    if req.task in ("reasoning", "code"):
        conf = small_confidence(req, rng)
        if req.difficulty < 0.35 and conf >= conf_threshold:
            return "mid-8b", False
        return "large-70b", req.difficulty < 0.35
    return "longctx-32b", False


POLICIES = {
    "always-large": route_always("large-70b"),
    "always-small": route_always("local-3b-int4"),
    "random": route_random,
    "router": route_smart,
}


def run_policy(policy_fn, workload, seed=5):
    rng = random.Random(seed)
    out = {"correct": 0, "failed": 0, "escalations": 0, "cost": 0.0,
           "latencies": [], "model_counts": {m.name: 0 for m in CATALOG}}
    for req in workload:
        name, escalated = policy_fn(req, rng)
        res = simulate_call(BY_NAME[name], req, rng)
        out["model_counts"][name] += 1
        out["correct"] += 1 if res["correct"] else 0
        out["failed"] += 1 if res["failed"] else 0
        out["escalations"] += 1 if escalated else 0
        out["cost"] += res["cost"]
        out["latencies"].append(res["latency_ms"])
    return out
