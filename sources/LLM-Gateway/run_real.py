"""LLM Gateway load test against REAL model backends.

The gateway itself was always real code (HTTP server, semantic cache, token-bucket
rate limiter, retries, fallback, circuit breaker, cost accounting). This runner
points its backends at live models instead of the simulated stub, then drives it
over real localhost sockets:

  small-fast   -> gpt-4o-mini      (cheap tier)
  large-smart  -> claude-haiku-4-5 (expensive tier, falls back to small-fast)

A brownout is injected mid-run so the retry / fallback / breaker paths are
exercised against real backends without waiting for a real outage.

    set -a; source ../real-benchmark/keys.env; set +a
    python3 run_real.py
"""

import argparse
import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from collections import Counter

import gateway

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8813

# gateway model name -> (provider, real model id)
REAL_MAP = {
    "small-fast": ("openai", "gpt-4o-mini"),
    "large-smart": ("anthropic", "claude-haiku-4-5"),
}
# USD per 1M tokens (input, output)
REAL_PRICES = {
    "small-fast": (0.15, 0.60),
    "large-smart": (1.00, 5.00),
}


def http(method, path, body=None, key="demo-key"):
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"x-api-key": key, "content-type": "application/json"},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def worker(pool, statuses, lock):
    while True:
        with lock:
            if not pool:
                return
            p = pool.pop()
        code, _ = http("POST", "/v1/chat", {"prompt": p})
        with lock:
            statuses.append(code)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--requests", type=int, default=60)
    ap.add_argument("--concurrency", type=int, default=6)
    args = ap.parse_args()

    gateway.enable_real_backends(REAL_MAP, REAL_PRICES)
    threading.Thread(target=gateway.serve, args=(PORT,), daemon=True).start()
    time.sleep(0.4)
    print(f"gateway up on :{PORT} with REAL backends {REAL_MAP}\n")

    rng = random.Random(5)
    # A realistic repeat distribution so the semantic cache has real work to do.
    hot = [f"In one short sentence, what is {t}?" for t in
           ["a hash table", "a load balancer", "a circuit breaker", "an LRU cache",
            "a message queue", "a rate limiter"]]
    # Long prompts must be UNIQUE, otherwise they cache after the first hit and
    # the expensive backend never gets traffic for the brownout to act on.
    def long_prompt(i):
        return ("Consider a production web stack. " * 10 +
                f"In one short sentence, describe responsibility number {i} "
                "of a reverse proxy.")
    prompts = []
    for i in range(args.requests):
        r = rng.random()
        if r < 0.45:
            prompts.append(rng.choice(hot))          # repeats -> cache hits
        elif r < 0.75:
            prompts.append(long_prompt(i))           # long + unique -> large-smart, no cache
        else:
            prompts.append(f"In one short sentence, define concept number {i}.")
    rng.shuffle(prompts)

    statuses, lock = [], threading.Lock()

    def run_phase(batch):
        pool = list(batch)
        ths = [threading.Thread(target=worker, args=(pool, statuses, lock))
               for _ in range(args.concurrency)]
        t0 = time.monotonic()
        for t in ths:
            t.start()
        for t in ths:
            t.join()
        return time.monotonic() - t0

    half = len(prompts) // 2
    print("phase 1: healthy")
    d1 = run_phase(prompts[:half])
    mid = http("GET", "/metrics")[1]
    print(f"  {half} requests in {d1:.1f}s  cache {mid['cache_hit_pct']}%  "
          f"p95 {mid['p95_ms']}ms  errors {mid['errors']}")

    print("phase 2: brownout injected on large-smart")
    http("GET", "/admin/brownout/on")
    d2 = run_phase(prompts[half:])
    http("GET", "/admin/brownout/off")

    snap = http("GET", "/metrics")[1]
    timeline = [
        {"phase": "healthy", "secs": round(d1, 2), "p50_ms": mid["p50_ms"],
         "p95_ms": mid["p95_ms"], "cache_hit_pct": mid["cache_hit_pct"],
         "fallbacks": mid["fallbacks"], "errors": mid["errors"]},
        {"phase": "brownout", "secs": round(d2, 2), "p50_ms": snap["p50_ms"],
         "p95_ms": snap["p95_ms"], "cache_hit_pct": snap["cache_hit_pct"],
         "fallbacks": snap["fallbacks"], "errors": snap["errors"]},
    ]

    total_s = d1 + d2
    data = {
        "data_source": "real API calls",
        "generated_at": time.strftime("%Y-%m-%d %H:%M"),
        "backends": {k: f"{v[0]}:{v[1]}" for k, v in REAL_MAP.items()},
        "n_requests": len(prompts), "concurrency": args.concurrency,
        "rps": round(len(prompts) / total_s, 2),
        "metrics": snap, "status_hist": dict(Counter(statuses)),
        "timeline": timeline,
    }
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "results.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    print(f"\n{len(prompts)} real requests at concurrency {args.concurrency}: "
          f"{data['rps']} req/s")
    print(f"status codes: {data['status_hist']}")
    print(f"cache {snap['cache_hit_pct']}%  p50 {snap['p50_ms']}ms  p95 {snap['p95_ms']}ms  "
          f"cost ${snap['cost_usd']}")
    print(f"retries {snap['retries']}  fallbacks {snap['fallbacks']}  "
          f"breaker_rejects {snap['breaker_rejects']}  errors {snap['errors']}")
    print("wrote results/results.json and dashboard/data.js")


if __name__ == "__main__":
    main()
