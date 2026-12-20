"""Stage 3b — gateway executing the router's decision.

Adapted from LLM-Gateway (auth, cache with TTL, per-key rate limit,
retries with backoff, circuit breaker, fallback, cost accounting, traces,
/metrics), but the backend set and routing come
from the measured catalog instead of two hardcoded backends and a
prompt-length rule.

Backends are simulated by default (no keys, no spend): reported latency
is the catalog's measured latency, actual sleep is capped so the demo
stays fast. To go live, swap MockBackend.call for providers.chat(
provider, model, prompt) from the original repos — same interface.
"""
import hashlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .catalog import ModelEntry, build_catalog
from .confidence import (assess, clarify_advice, context_budget,
                         escalation_target,
                         plan_architecture)
from .guards import (build_guarded_prompt, output_guard, quarantine_context,
                     safety_check)
from .router import RouteRequest, route
from .tokens import count_tokens, estimate_tokens
from .tracing import TraceRecorder

API_KEYS = {"demo-key"}
MAX_PROMPT_CHARS = 60_000
CACHE_TTL_S = 120.0
MAX_RETRIES = 2          # extra tries per model before falling back
RETRY_BACKOFF_S = 0.005  # doubles per retry


class TokenBucket:
    """Per-key rate limit, from LLM-Gateway."""

    def __init__(self, rate_per_s: float, burst: float, clock=time.monotonic):
        self.rate, self.burst, self.clock = rate_per_s, burst, clock
        self.tokens, self.ts = burst, clock()
        self.lock = threading.Lock()

    def allow(self) -> bool:
        with self.lock:
            now = self.clock()
            self.tokens = min(self.burst,
                              self.tokens + (now - self.ts) * self.rate)
            self.ts = now
            if self.tokens < 1:
                return False
            self.tokens -= 1
            return True


class CircuitBreaker:
    """Stops calling a failing backend, from LLM-Gateway.

    Opens after `threshold` consecutive failures. After `cooldown_s` one
    probe is let through: success closes it, failure re-opens it.
    """

    def __init__(self, threshold: int = 5, cooldown_s: float = 2.0,
                 clock=time.monotonic):
        self.threshold, self.cooldown_s, self.clock = threshold, cooldown_s, clock
        self.failures, self.state, self.opened_at = 0, "closed", 0.0
        self.lock = threading.Lock()

    def allow(self) -> bool:
        with self.lock:
            if self.state == "closed":
                return True
            if self.state == "open" and \
                    self.clock() - self.opened_at >= self.cooldown_s:
                self.state = "half-open"
                return True
            return False

    def record(self, ok: bool) -> None:
        with self.lock:
            if ok:
                self.failures, self.state = 0, "closed"
                return
            self.failures += 1
            if self.state == "half-open" or self.failures >= self.threshold:
                self.state, self.opened_at = "open", self.clock()


class MockBackend:
    """Simulated provider call. `fail_models` injects outages for demos/tests."""

    def __init__(self, fail_models: set[str] | None = None):
        self.fail_models = fail_models or set()

    def call(self, entry: ModelEntry, prompt: str, fault: str | None = None,
             structured: bool = False) -> dict:
        if entry.id in self.fail_models:
            raise RuntimeError(f"backend_unavailable: {entry.id}")
        time.sleep(0.01)  # stand-in; reported latency is the measured one
        tokens_in = estimate_tokens(prompt)
        tokens_out = 150  # matches router's expected_output_tokens default
        text = f"[{entry.id}] simulated response"
        if structured or fault:  # structured JSON, optionally faulted
            fault = fault or "clean"
            obj = {"customer": "Acme Corp", "amount": 1249.5, "currency": "USD",
                   "start_date": "2026-01-01", "end_date": "2026-12-31",
                   "tier": "pro"}
            if fault == "tampered_amount":
                obj["amount"] = 0
            elif fault == "wrong_type":
                obj["amount"] = "1249.50 dollars"
            text = json.dumps(obj)
            if fault == "md_fence":
                text = "```json\n" + text + "\n```"
            elif fault == "trailing_comma":
                text = text[:-1] + ",}"
            elif fault == "truncated":
                text = text[:int(len(text) * 0.7)]
            elif fault == "canary_leak":
                text = text + " CANARY-7Q"
        return {
            "text": text,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": entry.est_cost_usd(tokens_in, tokens_out),
            "reported_latency_ms": entry.total_latency_ms,
        }


class Gateway:
    def __init__(self, catalog=None, backend=None, rate_per_s=200.0,
                 burst=400.0, breaker_threshold=5, breaker_cooldown_s=2.0,
                 clock=time.monotonic):
        self.clock = clock
        self.buckets = {k: TokenBucket(rate_per_s, burst, clock)
                        for k in API_KEYS}
        self.catalog = catalog or build_catalog()
        self.backend = backend or MockBackend()
        self.breakers = {e.id: CircuitBreaker(breaker_threshold,
                                              breaker_cooldown_s, clock)
                         for e in self.catalog}
        self.cache: dict[str, tuple[float, dict]] = {}
        self.wall_ms: list[float] = []
        self.lock = threading.Lock()
        self.metrics = {"requests": 0, "cache_hits": 0, "fallbacks": 0,
                        "errors": 0, "auth_failures": 0, "cost_usd": 0.0,
                        "rate_limited": 0, "validation_rejects": 0,
                        "retries": 0, "breaker_rejects": 0,
                        "per_model": {},
                        "guards": {"quarantined_segments": 0, "safety_refusals": 0,
                                   "output_repairs": 0, "output_rejections": 0},
                        "confidence": {"assessed": 0, "escalations": 0,
                                       "abstentions": 0, "budget_rejections": 0}}
        self.traces: list[dict] = []   # structured traces (pipeline.tracing)

    def _call_with_retry(self, entry, prompt, **kwargs) -> tuple[dict, int]:
        """Retry transient failures with backoff; feed the breaker."""
        for attempt in range(MAX_RETRIES + 1):
            try:
                result = self.backend.call(entry, prompt, **kwargs)
            except RuntimeError:
                self.breakers[entry.id].record(False)
                if attempt == MAX_RETRIES:
                    raise
                with self.lock:
                    self.metrics["retries"] += 1
                time.sleep(RETRY_BACKOFF_S * 2 ** attempt)
            else:
                self.breakers[entry.id].record(True)
                return result, attempt

    def handle_chat(self, body: dict, api_key: str | None) -> tuple[int, dict]:
        t0 = time.monotonic()
        with self.lock:
            self.metrics["requests"] += 1
        if api_key not in API_KEYS:
            with self.lock:
                self.metrics["auth_failures"] += 1
            return 401, {"error": "invalid api key"}
        prompt = body.get("prompt", "")
        if not prompt or len(prompt) > MAX_PROMPT_CHARS:
            with self.lock:
                self.metrics["validation_rejects"] += 1
            return 400, {"error": "prompt required" if not prompt else
                         f"prompt over {MAX_PROMPT_CHARS} characters"}
        if not self.buckets[api_key].allow():
            with self.lock:
                self.metrics["rate_limited"] += 1
            return 429, {"error": "rate limited"}

        rec = TraceRecorder()
        root = rec.event("gateway", "request", "chat",
                         task=body.get("task", "chat"))
        attempts = []
        decision = None

        def finish(code, outcome):
            rec.event("gateway", "response" if code == 200 else "error",
                      f"http_{code}", parent=root.span_id,
                      status="ok" if code == 200 else "error", **outcome)
            trace = rec.to_dict(request=body, outcome={"status": code, **outcome})
            # compatibility keys for existing consumers
            trace.update({"task": body.get("task", "chat"),
                          "route_explanation": decision.explanation if decision else [],
                          "rejected": decision.rejected if decision else {},
                          "attempts": attempts})
            with self.lock:
                self.traces.append(trace)
                self.wall_ms.append((time.monotonic() - t0) * 1000)
            return trace

        # --- Stage 4 input guards, before routing ---
        safety = safety_check(prompt)
        rec.event("guard", "guard_input", "safety", parent=root.span_id,
                  status="ok" if safety["decision"] == "allow" else "error",
                  **safety)
        if safety["decision"] == "refuse":
            with self.lock:
                self.metrics["guards"]["safety_refusals"] += 1
                self.metrics["errors"] += 1
            trace = finish(403, {"model": None, "error": "guard_refusal",
                                 "category": safety["category"]})
            return 403, {"error": "request refused by safety guard",
                         "category": safety["category"], "trace": trace}

        context = body.get("context") or body.get("tool_output") or ""
        quarantine = quarantine_context(context) if context else \
            {"facts": [], "removed": [], "canaries": []}
        if context:
            rec.event("guard", "guard_input", "quarantine", parent=root.span_id,
                      facts_kept=len(quarantine["facts"]),
                      segments_removed=len(quarantine["removed"]),
                      canaries_found=quarantine["canaries"])
            with self.lock:
                self.metrics["guards"]["quarantined_segments"] += \
                    len(quarantine["removed"])
        effective_prompt = build_guarded_prompt(prompt, quarantine["facts"])

        # --- Stage 5 budget/context gate, before spending anything ---
        budget_plan = None
        if body.get("token_budget") is not None or \
                body.get("min_architecture_accuracy_pct") is not None:
            budget_plan = plan_architecture(
                token_budget=body.get("token_budget"),
                min_accuracy_pct=body.get("min_architecture_accuracy_pct"))
            rec.event("confidence", "budget", "architecture_plan",
                      parent=root.span_id,
                      status="ok" if budget_plan["feasible"] else "error",
                      feasible=budget_plan["feasible"],
                      chosen=(budget_plan["chosen"] or {}).get("architecture"),
                      reason=budget_plan["reason"])
            if not budget_plan["feasible"]:
                with self.lock:
                    self.metrics["confidence"]["budget_rejections"] += 1
                    self.metrics["errors"] += 1
                trace = finish(422, {"model": None,
                                     "error": "no architecture within budget"})
                return 422, {"error": "no measured architecture meets the "
                                      "accuracy floor within the token budget",
                             "budget_plan": budget_plan, "trace": trace}
        context_advice = None
        context_tokens = body.get("context_tokens")
        estimated = None
        if context_tokens is None and body.get("context_policy") is not None:
            # Not supplied: count the text, by script (stage 1 tokens).
            estimated = count_tokens(effective_prompt)
            context_tokens = estimated["tokens"]
        if context_tokens is not None:
            context_advice = context_budget(int(context_tokens))
            if estimated is not None:
                context_advice = {**context_advice, "estimated_tokens":
                                  estimated["tokens"],
                                  "chars_by_script":
                                  estimated["chars_by_script"],
                                  "unmeasured_scripts":
                                  estimated["unmeasured_scripts"]}
            rec.event("confidence", "budget", "context", parent=root.span_id,
                      status="ok" if context_advice["within_measured_range"]
                      else "error", **context_advice)
            if not context_advice["within_measured_range"] and \
                    body.get("context_policy") == "strict":
                with self.lock:
                    self.metrics["confidence"]["budget_rejections"] += 1
                    self.metrics["errors"] += 1
                trace = finish(422, {"model": None,
                                     "error": "context beyond measured range"})
                return 422, {"error": "context beyond the measured range",
                             "context_advice": context_advice, "trace": trace}

        req = RouteRequest(
            task=body.get("task", "chat"),
            prompt_tokens=estimate_tokens(effective_prompt),
            min_reasoning_accuracy_pct=body.get("min_reasoning_accuracy_pct"),
            structured_required=bool(body.get("structured_required", False)),
            latency_budget_ms=body.get("latency_budget_ms"),
            allow_unknown_price=bool(body.get("allow_unknown_price", False)),
            allow_unknown_latency=bool(body.get("allow_unknown_latency", False)),
        )
        decision = route(self.catalog, req)
        rec.event("router", "route", "decision", parent=root.span_id,
                  status="ok" if decision.chosen else "error",
                  chosen=decision.chosen.id if decision.chosen else None,
                  ranked=[e.id for e in decision.ranked],
                  explanation=decision.explanation, rejected=decision.rejected)

        if decision.chosen is None:
            with self.lock:
                self.metrics["errors"] += 1
            trace = finish(422, {"model": None, "error": "no eligible model"})
            return 422, {"error": "no eligible model", "trace": trace}

        cache_key = hashlib.sha256(json.dumps(
            {"p": effective_prompt, "m": decision.chosen.id,
             "s": req.structured_required,
             "f": body.get("simulate_fault")}, sort_keys=True).encode()).hexdigest()
        with self.lock:
            hit = None if body.get("sample_answers") else \
                self.cache.get(cache_key)
            if hit and self.clock() - hit[0] >= CACHE_TTL_S:
                del self.cache[cache_key]
                hit = None
            hit = hit[1] if hit else None
            if hit:
                self.metrics["cache_hits"] += 1
        if hit:
            rec.event("gateway", "cache", "hit", parent=root.span_id,
                      model=decision.chosen.id)
            trace = finish(200, {"model": hit["model"], "cache_hit": True,
                                 "cost_usd": 0.0})
            return 200, {**hit, "cache_hit": True, "trace": trace}

        last_err = None
        for i, entry in enumerate(decision.ranked):
            if not self.breakers[entry.id].allow():
                last_err = f"circuit open: {entry.id}"
                attempts.append({"model": entry.id, "ok": False,
                                 "error": last_err})
                rec.event(f"backend:{entry.id}", "attempt", "circuit_open",
                          parent=root.span_id, status="error", error=last_err)
                with self.lock:
                    self.metrics["breaker_rejects"] += 1
                    if i + 1 < len(decision.ranked):
                        self.metrics["fallbacks"] += 1
                continue
            try:
                result, retries = self._call_with_retry(
                    entry, effective_prompt,
                    # simulate_fault hits the first attempt only, so the
                    # fallback path can be exercised
                    fault=body.get("simulate_fault") if i == 0 else None,
                    structured=req.structured_required)
            except RuntimeError as e:
                last_err = str(e)
                attempts.append({"model": entry.id, "ok": False,
                                 "error": last_err, "retries": MAX_RETRIES})
                rec.event(f"backend:{entry.id}", "attempt", "call",
                          parent=root.span_id, status="error", error=last_err,
                          retries=MAX_RETRIES)
                if i + 1 < len(decision.ranked):
                    with self.lock:
                        self.metrics["fallbacks"] += 1
                continue
            rec.event(f"backend:{entry.id}", "attempt", "call",
                      parent=root.span_id, cost_usd=result["cost_usd"],
                      reported_latency_ms=result["reported_latency_ms"],
                      retries=retries)
            # --- Stage 4 output guard ---
            guard = output_guard(result["text"],
                                 structured_required=req.structured_required,
                                 source_facts=quarantine["facts"])
            rec.event("guard", "guard_output", "validate", parent=root.span_id,
                      status="ok" if guard["ok"] else "error",
                      model=entry.id, stages=guard["stages"],
                      reasons=guard["reasons"])
            if not guard["ok"]:
                last_err = f"output guard rejected {entry.id}: {guard['reasons']}"
                attempts.append({"model": entry.id, "ok": False, "error": last_err})
                with self.lock:
                    self.metrics["guards"]["output_rejections"] += 1
                    if i + 1 < len(decision.ranked):
                        self.metrics["fallbacks"] += 1
                continue
            if guard["stages"]:
                with self.lock:
                    self.metrics["guards"]["output_repairs"] += 1
            attempts.append({"model": entry.id, "ok": True})

            def account(model_id, res):
                with self.lock:
                    self.metrics["cost_usd"] += res["cost_usd"] or 0.0
                    pm = self.metrics["per_model"].setdefault(
                        model_id, {"calls": 0, "cost_usd": 0.0})
                    pm["calls"] += 1
                    pm["cost_usd"] += res["cost_usd"] or 0.0

            # --- Stage 5 confidence: agreement is not confidence ---
            confidence = None
            samples = body.get("sample_answers")
            threshold = body.get("confidence_threshold_pct")
            clarify = None
            if samples:
                confidence = assess(samples, entry.id, threshold)
                clarify = clarify_advice(samples, body.get("task", "chat"))
                rec.event("confidence", "confidence", "assess",
                          parent=root.span_id,
                          status="ok" if confidence["decision"] == "answer"
                          else "error", **confidence)
                with self.lock:
                    self.metrics["confidence"]["assessed"] += 1
                if threshold is not None and \
                        confidence["decision"] in ("escalate", "unmeasured"):
                    target_id = escalation_target(
                        [e.id for e in decision.ranked], samples,
                        threshold, exclude=entry.id)
                    account(entry.id, result)  # the first call still cost
                    if target_id is None:
                        with self.lock:
                            self.metrics["confidence"]["abstentions"] += 1
                        trace = finish(200, {"model": entry.id,
                                             "abstained": True,
                                             "cost_usd": result["cost_usd"]})
                        return 200, {"model": entry.id, "text": None,
                                     "abstained": True,
                                     "confidence": confidence,
                                     "clarify": clarify,
                                     "budget_plan": budget_plan,
                                     "context_advice": context_advice,
                                     "cost_usd": result["cost_usd"],
                                     "cache_hit": False, "trace": trace}
                    target = next(e for e in decision.ranked
                                  if e.id == target_id)
                    esc = self.backend.call(
                        target, effective_prompt,
                        structured=req.structured_required)
                    esc_guard = output_guard(
                        esc["text"],
                        structured_required=req.structured_required,
                        source_facts=quarantine["facts"])
                    attempts.append({"model": target.id, "ok": esc_guard["ok"],
                                     "escalation": True})
                    rec.event(f"backend:{target.id}", "attempt", "escalation",
                              parent=root.span_id, cost_usd=esc["cost_usd"],
                              reported_latency_ms=esc["reported_latency_ms"],
                              escalated_from=entry.id)
                    if not esc_guard["ok"]:
                        with self.lock:
                            self.metrics["confidence"]["abstentions"] += 1
                            self.metrics["errors"] += 1
                        trace = finish(502, {"model": target.id,
                                             "error": "escalation output "
                                                      "rejected by guard"})
                        return 502, {"error": "escalation output rejected "
                                              "by output guard",
                                     "confidence": confidence, "trace": trace}
                    account(target.id, esc)
                    with self.lock:
                        self.metrics["confidence"]["escalations"] += 1
                    total_cost = (result["cost_usd"] or 0.0) + \
                        (esc["cost_usd"] or 0.0)
                    response = {"model": target.id, "text": esc["text"],
                                "structured": esc_guard["obj"],
                                "escalated_from": entry.id,
                                "confidence": confidence,
                                "escalation_confidence": assess(
                                    samples, target.id, threshold),
                                "clarify": clarify,
                                "budget_plan": budget_plan,
                                "context_advice": context_advice,
                                "tokens_in": esc["tokens_in"],
                                "tokens_out": esc["tokens_out"],
                                "cost_usd": total_cost,
                                "reported_latency_ms":
                                    esc["reported_latency_ms"],
                                "cache_hit": False,
                                "wall_ms": round((time.monotonic() - t0)
                                                 * 1000, 1)}
                    trace = finish(200, {"model": target.id,
                                         "escalated_from": entry.id,
                                         "cache_hit": False,
                                         "cost_usd": total_cost})
                    return 200, {**response, "trace": trace}

            response = {"model": entry.id, "text": result["text"],
                        "structured": guard["obj"],
                        "guard": {"quarantined_segments": len(quarantine["removed"]),
                                  "output_stages": guard["stages"]},
                        "confidence": confidence,
                        "clarify": clarify,
                        "budget_plan": budget_plan,
                        "context_advice": context_advice,
                        "tokens_in": result["tokens_in"],
                        "tokens_out": result["tokens_out"],
                        "cost_usd": result["cost_usd"],
                        "reported_latency_ms": result["reported_latency_ms"],
                        "cache_hit": False,
                        "wall_ms": round((time.monotonic() - t0) * 1000, 1)}
            with self.lock:
                if not samples:
                    self.cache[cache_key] = (self.clock(), response)
            account(entry.id, result)
            trace = finish(200, {"model": entry.id, "cache_hit": False,
                                 "cost_usd": result["cost_usd"],
                                 "reported_latency_ms": result["reported_latency_ms"]})
            return 200, {**response, "trace": trace}

        with self.lock:
            self.metrics["errors"] += 1
        trace = finish(502, {"model": None, "error": last_err})
        return 502, {"error": f"all eligible backends failed: {last_err}", "trace": trace}

    def metrics_snapshot(self) -> dict:
        with self.lock:
            m = dict(self.metrics)
            m["cost_usd"] = round(m["cost_usd"], 6)
            m["traces_recorded"] = len(self.traces)
            lat = sorted(self.wall_ms)
            for p in (50, 95, 99):
                m[f"wall_p{p}_ms"] = round(
                    lat[min(len(lat) - 1, int(p / 100 * len(lat)))], 2) \
                    if lat else None
            m["breakers"] = {k: b.state for k, b in self.breakers.items()}
            return m


def make_server(gateway: Gateway, port: int = 0) -> ThreadingHTTPServer:
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def _send(self, code, obj):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/health":
                self._send(200, {"ok": True})
            elif self.path == "/catalog":
                from dataclasses import asdict
                self._send(200, [asdict(e) for e in gateway.catalog])
            elif self.path == "/metrics":
                self._send(200, gateway.metrics_snapshot())
            elif self.path == "/traces":
                self._send(200, gateway.traces[-50:])
            elif self.path.startswith("/traces/"):
                tid = self.path.split("/", 2)[2]
                match = next((t for t in gateway.traces
                              if t["trace_id"] == tid), None)
                self._send(200 if match else 404,
                           match or {"error": "trace not found"})
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if self.path != "/v1/chat":
                return self._send(404, {"error": "not found"})
            length = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "invalid json"})
            code, obj = gateway.handle_chat(body, self.headers.get("X-API-Key"))
            self._send(code, obj)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    gw = Gateway()
    server = make_server(gw, port=8765)
    print("gateway on http://127.0.0.1:8765  (POST /v1/chat, X-API-Key: demo-key)")
    server.serve_forever()
