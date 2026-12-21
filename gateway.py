"""A stdlib-only LLM gateway: auth, cache, routing, rate limits, retries,
fallbacks, circuit breaker, cost tracking, traces, and a /metrics endpoint."""

import argparse
import hashlib
import json
import random
import sqlite3
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from coordination import Coordinator

API_KEYS = {"demo-key": {"rate_per_s": 200, "burst": 400}}

BACKENDS = {
    "small-fast": {"p50_ms": 0.012, "cost_per_mtok": 0.06, "fail_p": 0.01},
    "large-smart": {"p50_ms": 0.045, "cost_per_mtok": 2.40, "fail_p": 0.02},
}
FALLBACK = {"large-smart": "small-fast", "small-fast": None}
CACHE_TTL_S = 120
MAX_PROMPT_CHARS = 60000
BREAKER_THRESHOLD = 5


class CircuitBreaker:
    def __init__(self):
        self.generation = 0
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0
        self.lock = threading.Lock()

    def admit(self):
        with self.lock:
            if self.state == "open" and time.monotonic() - self.opened_at >= 2:
                self.state = "half-open"
                return self.generation
            return self.generation if self.state == "closed" else None

    def record(self, ticket, ok):
        with self.lock:
            if ticket != self.generation:
                return  # An older attempt completed after the circuit opened.
            if ok:
                self.failures = 0
                self.state = "closed"
            else:
                self.failures += 1
                if self.failures >= BREAKER_THRESHOLD:
                    self.generation += 1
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
        self.latencies_ms = deque(maxlen=4096)
        self.state_errors = self.waiters = self.wait_timeouts = self.overloaded = 0
        self.cost_usd = 0.0
        self.tokens_in = 0
        self.tokens_out = 0
        self.per_model = {m: {"calls": 0, "failures": 0, "cost": 0.0} for m in BACKENDS}
        self.traces = deque(maxlen=25)

    def inc(self, name):
        with self.lock:
            setattr(self, name, getattr(self, name) + 1)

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
                "per_model": {k: v.copy() for k, v in self.per_model.items()},
                "waiters": self.waiters, "wait_timeouts": self.wait_timeouts,
                "state_errors": self.state_errors, "overloaded": self.overloaded,
                "recent_traces": list(self.traces),
            }


METRICS = Metrics()
STATE = Coordinator(ttl=CACHE_TTL_S)
SLOTS = {m: threading.BoundedSemaphore(16) for m in BACKENDS}
BREAKERS = {m: CircuitBreaker() for m in BACKENDS}
RNG = random.Random(77)
BROWNOUT = {"active": False}  # load test flips this to stress retries/fallbacks


# When REAL["on"] is set, the gateway proxies to live models instead of the
# simulated backend. Everything else (auth, cache, rate limit, retries,
# fallback, breaker, cost accounting) is the same code path either way.
REAL = {"on": False, "map": {}, "prices": {}}


def enable_real_backends(mapping, prices):
    """mapping: gateway model name -> (provider, real model id)."""
    # Allow for three socket timeouts on each of two targets.
    STATE.lease = 90
    REAL["on"] = True
    REAL["map"] = mapping
    REAL["prices"] = prices


def _call_real(model, prompt):
    import providers
    provider, real_model = REAL["map"][model]
    r = providers.chat(provider, real_model, prompt, max_tokens=120, temperature=0,
                       timeout=10, max_retries=0)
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
    trace = {"stages": {}}
    try:
        return dispatch(body, api_key, trace)
    except sqlite3.Error:
        METRICS.inc("state_errors")
        return 503, {"error": "coordination unavailable"}, trace


def dispatch(body, api_key, trace):
    t0 = time.monotonic()
    if api_key not in API_KEYS:
        METRICS.inc("auth_failures")
        return 401, {"error": "invalid api key"}, trace
    prompt = body.get("prompt") if isinstance(body, dict) else None
    if (not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT_CHARS
            or any(0xD800 <= ord(c) <= 0xDFFF for c in prompt)):
        METRICS.inc("validation_rejects")
        return 400, {"error": "invalid prompt"}, trace
    if body.get("model", "auto") not in (*BACKENDS, "auto"):
        METRICS.inc("validation_rejects")
        return 400, {"error": "unknown model"}, trace

    policy = API_KEYS[api_key]
    tenant = hashlib.sha256(api_key.encode()).hexdigest()
    if not STATE.allow(tenant, policy["rate_per_s"], policy["burst"]):
        METRICS.inc("rate_limited")
        return 429, {"error": "rate limited"}, trace
    trace["stages"]["auth_ms"] = round((time.monotonic() - t0) * 1000, 3)

    model = route(body)
    trace["model"] = model
    backend = REAL["map"][model] if REAL["on"] else "simulation"
    identity = json.dumps([tenant, model, backend, prompt])
    key = hashlib.sha256(identity.encode()).hexdigest()
    start = time.monotonic()
    delay = 0.005
    while True:
        hit, owner = STATE.claim(key)
        if hit or owner:
            break
        if time.monotonic() - start >= 2:
            METRICS.inc("wait_timeouts")
            return 503, {"error": "inference pending"}, trace
        if delay == 0.005:
            METRICS.inc("waiters")
        time.sleep(delay)
        delay = min(delay * 2, 0.1)
    trace["stages"]["cache_ms"] = round((time.monotonic() - start) * 1000, 3)
    if hit:
        METRICS.inc("cache_hits")
        trace["cache"] = "hit"
        return 200, {**hit, "cached": True}, trace

    trace["cache"] = "miss"
    publish = None
    try:
        code, response = infer(model, prompt, trace)
        if code == 200 and response["model"] == model:
            publish = response
        return code, response, trace
    finally:
        STATE.finish(key, owner, publish)


def infer(model, prompt, trace):
    for target in (model, FALLBACK[model]):
        if target is None:
            break
        if target != model:
            METRICS.inc("fallbacks")
            trace["fallback"] = target
        for attempt in range(3):
            if not SLOTS[target].acquire(blocking=False):
                METRICS.inc("overloaded")
                error = (503, {"error": "backend busy"})
                break
            try:
                breaker = BREAKERS[target]
                ticket = breaker.admit()
                if ticket is None:
                    METRICS.inc("breaker_rejects")
                    error = (503, {"error": "circuit open"})
                    break
                if attempt:
                    METRICS.inc("retries")
                start = time.monotonic()
                try:
                    res = call_backend(target, prompt)
                except (RuntimeError, OSError, ValueError, KeyError, IndexError):
                    breaker.record(ticket, False)
                    with METRICS.lock:
                        METRICS.per_model[target]["failures"] += 1
                    error = (502, {"error": "backend failed"})
                else:
                    breaker.record(ticket, True)
                    trace["stages"]["backend_ms"] = round((time.monotonic() - start) * 1000, 2)
                    with METRICS.lock:
                        METRICS.per_model[target]["calls"] += 1
                        METRICS.per_model[target]["cost"] += res["cost"]
                        METRICS.cost_usd += res["cost"]
                        METRICS.tokens_in += res["tokens_in"]
                        METRICS.tokens_out += res["tokens_out"]
                    return 200, {"text": res["text"], "model": target,
                                 "usage": {"in": res["tokens_in"], "out": res["tokens_out"]}}
            finally:
                SLOTS[target].release()
            if attempt < 2:
                time.sleep(0.005 * 2 ** attempt)
    METRICS.inc("errors")
    return error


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
        try:
            n = int(self.headers.get("content-length", 0))
            if n < 0 or n > 1024 * 1024:
                return self._send(413, {"error": "invalid body size"})
            body = json.loads(self.rfile.read(n) or b"{}")
        except (ValueError, RecursionError):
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


class GatewayServer(ThreadingHTTPServer):
    request_queue_size = 128


def serve(port):
    httpd = GatewayServer(("127.0.0.1", port), Handler)
    httpd.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8811)
    ap.add_argument("--state", help="SQLite file shared by local replicas")
    args = ap.parse_args()
    if args.state:
        STATE.db.close()
        STATE = Coordinator(args.state, ttl=CACHE_TTL_S)
    print(f"gateway listening on http://127.0.0.1:{args.port}")
    serve(args.port)
