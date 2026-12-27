"""NOTE: SIMULATED-backend load test. Writes results/simulated.json and
dashboard/data_simulated.js so it cannot overwrite the real-backend
measurements produced by run_real.py.
"""
"""Boot the gateway on a local port and load-test it over real HTTP."""

import json
import os
import random
import threading
import time
import urllib.request

import gateway

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8811
N_REQUESTS = 1200
CONCURRENCY = 16


def http(method, path, body=None, key="demo-key"):
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"x-api-key": key, "content-type": "application/json"},
        method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def worker(prompts, statuses, lock):
    while True:
        with lock:
            if not prompts:
                return
            p = prompts.pop()
        code, _ = http("POST", "/v1/chat", {"prompt": p})
        with lock:
            statuses.append(code)


def main():
    # Exercise provider failures independently of the quota experiment.
    gateway.API_KEYS["demo-key"]["burst"] = N_REQUESTS
    t = threading.Thread(target=gateway.serve, args=(PORT,), daemon=True)
    t.start()
    time.sleep(0.3)

    rng = random.Random(55)
    # realistic repeat distribution: 30% of traffic re-asks one of 40 hot prompts
    hot = [f"hot question number {i} " + "x" * rng.randint(10, 600) for i in range(40)]
    prompts = []
    for i in range(N_REQUESTS):
        if rng.random() < 0.30:
            prompts.append(rng.choice(hot))
        else:
            prompts.append(f"unique question {i} " + "y" * rng.randint(10, 900))
    rng.shuffle(prompts)

    # warm phase, then flip a brownout on the large backend mid-run
    phase1, phase2 = prompts[: N_REQUESTS // 2], prompts[N_REQUESTS // 2:]
    statuses, lock = [], threading.Lock()
    timeline = []

    def run_phase(batch):
        pool = list(batch)
        threads = [threading.Thread(target=worker, args=(pool, statuses, lock))
                   for _ in range(CONCURRENCY)]
        t0 = time.monotonic()
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        return time.monotonic() - t0

    d1 = run_phase(phase1)
    snap_mid = http("GET", "/metrics")[1]
    timeline.append({"phase": "healthy", "secs": round(d1, 2), **{
        k: snap_mid[k] for k in ["p50_ms", "p95_ms", "cache_hit_pct", "fallbacks", "errors"]}})

    http("GET", "/admin/brownout/on")
    d2 = run_phase(phase2)
    http("GET", "/admin/brownout/off")

    snap = http("GET", "/metrics")[1]
    timeline.append({"phase": "brownout", "secs": round(d2, 2), **{
        k: snap[k] for k in ["p50_ms", "p95_ms", "cache_hit_pct", "fallbacks", "errors"]}})

    from collections import Counter
    if len(statuses) != N_REQUESTS:
        raise RuntimeError("incomplete load test")
    status_hist = dict(Counter(statuses))
    rps = round(N_REQUESTS / (d1 + d2), 1)

    data = {
        "n_requests": N_REQUESTS, "concurrency": CONCURRENCY, "rps": rps,
        "metrics": snap, "status_hist": status_hist, "timeline": timeline,
    }

    with open(os.path.join(HERE, "results", "simulated.json"), "w") as f:
        json.dump(data, f, indent=2)
    with open(os.path.join(HERE, "dashboard", "data_simulated.js"), "w") as f:
        f.write("window.DATA = " + json.dumps(data) + ";\n")

    print(f"{N_REQUESTS} requests at concurrency {CONCURRENCY}: {rps} req/s")
    print(f"status codes: {status_hist}")
    print(f"cache hit rate: {snap['cache_hit_pct']}%  p50={snap['p50_ms']}ms  "
          f"p95={snap['p95_ms']}ms  cost=${snap['cost_usd']}")
    print(f"retries={snap['retries']} fallbacks={snap['fallbacks']} "
          f"breaker_rejects={snap['breaker_rejects']} errors={snap['errors']}")


if __name__ == "__main__":
    main()
