"""A stdlib-only LLM gateway: auth, cache, routing, rate limits, retries,
fallbacks, circuit breaker, cost tracking, traces, and a /metrics endpoint."""

import argparse
import hashlib
import json
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

API_KEYS = {"demo-key": {"rate_per_s": 200, "burst": 400}}

BACKENDS = {
    "small-fast": {"p50_ms": 0.012, "cost_per_mtok": 0.06, "fail_p": 0.01},
    "large-smart": {"p50_ms": 0.045, "cost_per_mtok": 2.40, "fail_p": 0.02},
}
FALLBACK = {"large-smart": "small-fast", "small-fast": None}
CACHE_TTL_S = 120
MAX_PROMPT_CHARS = 60000
BREAKER_THRESHOLD = 5


class TokenBucket:
    def __init__(self, rate, burst):
        self.rate, self.burst = rate, burst
        self.tokens = burst
        self.ts = time.monotonic()
        self.lock = threading.Lock()

    def allow(self):
        with self.lock:
            now = time.monotonic()
            self.tokens = min(self.burst, self.tokens + (now - self.ts) * self.rate)
            self.ts = now
            if self.tokens >= 1:
                self.tokens -= 1
                return True
            return False


class CircuitBreaker:
    def __init__(self):
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0
        self.lock = threading.Lock()

    def allow(self):
        with self.lock:
            if self.state == "open":
                if time.monotonic() - self.opened_at > 2.0:
                    self.state = "half-open"
                    return True
                return False
            return True

    def record(self, ok):
        with self.lock:
            if ok:
                self.failures = 0
                self.state = "closed"
            else:
                self.failures += 1
                if self.failures >= BREAKER_THRESHOLD:
                    self.state = "open"
                    self.opened_at = time.monotonic()


class Metrics:
    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.requests = 0
        self.cache_hits = 0
        self.rate_limited = 0
        self.auth_failures = 0
        self.validation_rejects = 0
        self.retries = 0
        self.fallbacks = 0
        self.breaker_rejects = 0
        self.errors = 0
        self.latencies_ms = []
        self.cost_usd = 0.0
        self.tokens_in = 0
        self.tokens_out = 0
        self.per_model = {m: {"calls": 0, "failures": 0, "cost": 0.0} for m in BACKENDS}
        self.traces = []

    def snapshot(self):
        with self.lock:
            lat = sorted(self.latencies_ms)
            def pct(p):
                return round(lat[min(len(lat) - 1, int(p / 100 * len(lat)))], 2) if lat else 0
            return {
                "requests": self.requests, "cache_hits": self.cache_hits,
                "cache_hit_pct": round(self.cache_hits / max(1, self.requests) * 100, 1),
                "rate_limited": self.rate_limited, "auth_failures": self.auth_failures,
                "validation_rejects": self.validation_rejects,
                "retries": self.retries, "fallbacks": self.fallbacks,
                "breaker_rejects": self.breaker_rejects, "errors": self.errors,
                "p50_ms": pct(50), "p95_ms": pct(95), "p99_ms": pct(99),
                "cost_usd": round(self.cost_usd, 4),
                "tokens_in": self.tokens_in, "tokens_out": self.tokens_out,
                "per_model": self.per_model,
                "recent_traces": self.traces[-25:],
            }


METRICS = Metrics()
CACHE = {}
CACHE_LOCK = threading.Lock()
BUCKETS = {k: TokenBucket(v["rate_per_s"], v["burst"]) for k, v in API_KEYS.items()}
BREAKERS = {m: CircuitBreaker() for m in BACKENDS}
RNG = random.Random(77)
BROWNOUT = {"active": False}  # load test flips this to stress retries/fallbacks


# When REAL["on"] is set, the gateway proxies to live models instead of the
# simulated backend. Everything else (auth, cache, rate limit, retries,
# fallback, breaker, cost accounting) is the same code path either way.
REAL = {"on": False, "map": {}, "prices": {}}


def enable_real_backends(mapping, prices):
    """mapping: gateway model name -> (provider, real model id)."""
    REAL["on"] = True
    REAL["map"] = mapping
    REAL["prices"] = prices


def _call_real(model, prompt):
    import providers
    provider, real_model = REAL["map"][model]
    r = providers.chat(provider, real_model, prompt, max_tokens=120, temperature=0)
    tin = r.get("tokens_in") or max(1, len(prompt) // 4)
    tout = r.get("tokens_out") or max(1, len(r["text"]) // 4)
    pin, pout = REAL["prices"].get(model, (0.0, 0.0))
    return {"text": r["text"], "tokens_in": tin, "tokens_out": tout,
            "cost": tin / 1e6 * pin + tout / 1e6 * pout}


def call_backend(model, prompt):
    if REAL["on"]:
        # Brownout is still injectable so the resilience path can be exercised
        # against real backends without waiting for a real outage.
        if BROWNOUT["active"] and model == "large-smart" and RNG.random() < 0.45:
            raise RuntimeError("backend_unavailable")
        return _call_real(model, prompt)
    spec = BACKENDS[model]
    fail_p = spec["fail_p"] + (0.45 if BROWNOUT["active"] and model == "large-smart" else 0)
    time.sleep(spec["p50_ms"] * RNG.uniform(0.7, 1.6))
    if RNG.random() < fail_p:
        raise RuntimeError("backend_unavailable")
    tokens_in = max(1, len(prompt) // 4)
    tokens_out = RNG.randint(30, 220)
    cost = (tokens_in + tokens_out) / 1e6 * spec["cost_per_mtok"]
    return {"text": f"[{model}] response ({tokens_out} tokens)",
            "tokens_in": tokens_in, "tokens_out": tokens_out, "cost": cost}


def route(body):
    if body.get("model") in BACKENDS:
        return body["model"]
    return "large-smart" if len(body.get("prompt", "")) > 400 else "small-fast"


def handle_chat(body, api_key):
    t0 = time.monotonic()
    trace = {"stages": {}}

    if api_key not in API_KEYS:
        METRICS.auth_failures += 1
        return 401, {"error": "invalid api key"}, trace
    prompt = body.get("prompt", "")
    if not prompt or len(prompt) > MAX_PROMPT_CHARS:
        METRICS.validation_rejects += 1
        return 400, {"error": "prompt missing or too large"}, trace
    if not BUCKETS[api_key].allow():
        METRICS.rate_limited += 1
        return 429, {"error": "rate limited"}, trace
    trace["stages"]["auth_ms"] = round((time.monotonic() - t0) * 1000, 3)

    key = hashlib.sha256(" ".join(prompt.lower().split()).encode()).hexdigest()
    with CACHE_LOCK:
        hit = CACHE.get(key)
        if hit and time.monotonic() - hit["ts"] < CACHE_TTL_S:
            METRICS.cache_hits += 1
            trace["cache"] = "hit"
            return 200, {**hit["resp"], "cached": True}, trace
    trace["cache"] = "miss"

    model = route(body)
    trace["model"] = model
    attempts, backoff = 0, 0.005
    while True:
        target = model
        if not BREAKERS[target].allow():
            fb = FALLBACK.get(target)
            if fb:
                METRICS.fallbacks += 1
                target = fb
                trace["fallback"] = fb
            else:
                METRICS.breaker_rejects += 1
                return 503, {"error": "circuit open"}, trace
        try:
            tb = time.monotonic()
            res = call_backend(target, prompt)
            trace["stages"]["backend_ms"] = round((time.monotonic() - tb) * 1000, 2)
            BREAKERS[target].record(True)
            METRICS.per_model[target]["calls"] += 1
            METRICS.per_model[target]["cost"] += res["cost"]
            METRICS.cost_usd += res["cost"]
            METRICS.tokens_in += res["tokens_in"]
            METRICS.tokens_out += res["tokens_out"]
            resp = {"text": res["text"], "model": target,
                    "usage": {"in": res["tokens_in"], "out": res["tokens_out"]}}
            with CACHE_LOCK:
                CACHE[key] = {"resp": resp, "ts": time.monotonic()}
            return 200, resp, trace
        except RuntimeError:
            BREAKERS[target].record(False)
            METRICS.per_model[target]["failures"] += 1
            attempts += 1
            if attempts <= 2:
                METRICS.retries += 1
                time.sleep(backoff)
                backoff *= 2
                continue
            fb = FALLBACK.get(target)
            if fb and trace.get("fallback") != fb:
                METRICS.fallbacks += 1
                model = fb
                trace["fallback"] = fb
                attempts = 0
                continue
            METRICS.errors += 1
            return 502, {"error": "all backends failed"}, trace


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/metrics":
            self._send(200, METRICS.snapshot())
        elif self.path.startswith("/admin/brownout"):
            BROWNOUT["active"] = self.path.endswith("on")
            self._send(200, {"brownout": BROWNOUT["active"]})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/v1/chat":
            return self._send(404, {"error": "not found"})
        t0 = time.monotonic()
        n = int(self.headers.get("content-length", 0))
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except json.JSONDecodeError:
            return self._send(400, {"error": "bad json"})
        api_key = self.headers.get("x-api-key", "")
        with METRICS.lock:
            METRICS.requests += 1
        code, resp, trace = handle_chat(body, api_key)
        total = round((time.monotonic() - t0) * 1000, 2)
        trace["total_ms"] = total
        trace["status"] = code
        with METRICS.lock:
            METRICS.latencies_ms.append(total)
            METRICS.traces.append(trace)
        self._send(code, resp)


def serve(port):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    httpd.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8811)
    args = ap.parse_args()
    print(f"gateway listening on http://127.0.0.1:{args.port}")
    serve(args.port)
