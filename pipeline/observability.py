"""Stage 7 — observability over the shared trace format.

- summarize(): operational view of gateway traces
- deadlock detectors: adapted from Agent-Deadlock-Detector, reading
  TraceEvents instead of its private Event type
- replay_traces(): Agent-Behavior-Replay-Diff's outcome-vs-path diff,
  applied to recorded gateway requests under a changed catalog/backend
- minimize_trace(): LLM-Failure-Minimizer's ddmin over trace events —
  shrink a pathological trace to the events that actually cause it
"""
from .evals import ddmin
from .tracing import TraceEvent, TraceRecorder, events_from_dicts


# ------------------------------------------------------------------ summary
def summarize(traces) -> dict:
    outcomes = [t.get("outcome") or {} for t in traces]
    attempts = [e for t in traces for e in t["events"] if e["kind"] == "attempt"]
    per_model = {}
    for e in attempts:
        model = e["actor"].split("backend:", 1)[-1]
        pm = per_model.setdefault(model, {"attempts": 0, "failures": 0, "cost_usd": 0.0})
        pm["attempts"] += 1
        pm["failures"] += e["status"] == "error"
        pm["cost_usd"] += e["attributes"].get("cost_usd") or 0.0
    lat = sorted(o["reported_latency_ms"] for o in outcomes
                 if o.get("reported_latency_ms"))
    def pct(p):
        return lat[min(len(lat) - 1, int(p / 100 * len(lat)))] if lat else None
    return {
        "traces": len(traces),
        "success_pct": round(100 * sum(o.get("status") == 200 for o in outcomes)
                             / max(1, len(traces)), 1),
        "cache_hits": sum(1 for o in outcomes if o.get("cache_hit")),
        "fallback_traces": sum(1 for t in traces
                               if sum(e["kind"] == "attempt" for e in t["events"]) > 1),
        "errors_by_status": {str(s): sum(o.get("status") == s for o in outcomes)
                             for s in sorted({o.get("status") for o in outcomes})},
        "total_cost_usd": round(sum(o.get("cost_usd") or 0 for o in outcomes), 6),
        "reported_latency_p50_ms": pct(50),
        "reported_latency_p95_ms": pct(95),
        "per_model": per_model,
    }


# ------------------------------------------------------- deadlock detection
def _payload(e: TraceEvent) -> str:
    return e.attributes.get("payload", "")


def cyclic_wait(events):
    waits = {}
    for e in events:
        if e.kind == "wait" and "held by" in _payload(e):
            waits[e.actor] = "agent:" + _payload(e).split("held by")[1].strip()
    for start in waits:
        seen, node = [], start
        while node in waits:
            if node in seen:
                cycle = seen[seen.index(node):] + [node]
                return {"pathology": "deadlock (cyclic wait)",
                        "evidence": " -> ".join(cycle),
                        "fix": "global lock-acquisition order, or abort-and-retry one agent"}
            seen.append(node)
            node = waits[node]
    return None


def livelock(events):
    progress = sum(e.kind in ("work", "done") for e in events)
    yields = sum(e.kind == "wait" and "yield" in _payload(e).lower() for e in events)
    if len(events) >= 6 and progress == 0 and yields >= 4:
        return {"pathology": "livelock",
                "evidence": f"{yields} mutual yields, 0 work/done events",
                "fix": "randomised backoff or a single elected leader"}
    return None


def duplicated_work(events):
    done = {}
    for e in events:
        if e.kind == "done":
            done.setdefault(_payload(e), []).append(e.actor)
    for task, agents in done.items():
        if len(set(agents)) > 1:
            return {"pathology": "duplicated work",
                    "evidence": f"{task} completed by {', '.join(sorted(set(agents)))}",
                    "fix": "claim/lease before work, or a single dispatcher"}
    return None


def lost_update(events):
    reads, writes = {}, []
    for e in events:
        if e.kind == "read" and _payload(e).startswith("state:"):
            reads[e.actor] = _payload(e)
        if e.kind == "write" and _payload(e).startswith("state:"):
            writes.append(e.actor)
    by_version = {}
    for agent, version in reads.items():
        by_version.setdefault(version, []).append(agent)
    for version, agents in by_version.items():
        writers = {a for a in writes if a in agents}
        if len(writers) > 1:
            return {"pathology": "lost update",
                    "evidence": f"{', '.join(sorted(writers))} both wrote after reading '{version}'",
                    "fix": "compare-and-swap version check, or single state owner"}
    return None


DETECTORS = {"cyclic_wait": cyclic_wait, "livelock": livelock,
             "duplicated_work": duplicated_work, "lost_update": lost_update}


def analyse(events) -> list[dict]:
    return [f for det in DETECTORS.values() if (f := det(events))]


def scenario_trace(name: str) -> dict:
    """The original repo's five scenarios, emitted in the shared format."""
    scripts = {
        "healthy": [("A", "work", "task1:fetch"), ("A", "done", "task1:fetch"),
                    ("B", "work", "task1:parse"), ("B", "done", "task1:parse"),
                    ("C", "work", "task1:write"), ("C", "done", "task1:write"),
                    ("C", "write", "state:result=42")],
        "deadlock": [("A", "request_lock", "lock:X"), ("A", "grant", "lock:X"),
                     ("B", "request_lock", "lock:Y"), ("B", "grant", "lock:Y"),
                     ("A", "request_lock", "lock:Y"), ("A", "wait", "lock:Y held by B"),
                     ("B", "request_lock", "lock:X"), ("B", "wait", "lock:X held by A")],
        "livelock": [(a, "wait", f"yield to {b} (retry)")
                     for a, b in [("A", "B"), ("B", "A")] * 3],
        "duplicate": [("A", "work", "task7:process"), ("B", "work", "task7:process"),
                      ("A", "done", "task7:process"), ("B", "done", "task7:process"),
                      ("A", "work", "task8:process"), ("A", "done", "task8:process")],
        "lost_update": [("A", "read", "state:count=0"), ("B", "read", "state:count=0"),
                        ("A", "write", "state:count=1"), ("B", "write", "state:count=1"),
                        ("C", "read", "state:count=1")],
    }
    rec = TraceRecorder(trace_id=f"scenario-{name}")
    for agent, kind, payload in scripts[name]:
        rec.event(f"agent:{agent}", kind, payload.split(":")[0], payload=payload)
    return rec.to_dict(request={"scenario": name},
                       outcome={"status": 200})


def minimize_trace(events, detector="cyclic_wait") -> list[TraceEvent]:
    """ddmin over events: smallest subset still triggering the detector."""
    det = DETECTORS[detector]
    assert det(events), f"trace does not trigger {detector}"
    return ddmin(list(events), lambda evs: det(evs) is not None)


# -------------------------------------------------------------------- replay
def replay_traces(traces, gateway_factory) -> dict:
    """Re-run recorded requests on a fresh gateway; diff outcome vs path.

    Outcome = (status, model). Path = sequence of attempted models.
    A path change with the same outcome is not a regression — the
    original replay repo's central distinction.
    """
    gw = gateway_factory()
    diffs = []
    for t in traces:
        if not t.get("request") or "prompt" not in t["request"]:
            continue
        code, r = gw.handle_chat(dict(t["request"]), api_key="demo-key")
        before_outcome = ((t.get("outcome") or {}).get("status"),
                          (t.get("outcome") or {}).get("model"))
        after_outcome = (code, r.get("model") or (r.get("trace", {}).get("outcome") or {}).get("model"))
        before_path = [e["actor"] for e in t["events"] if e["kind"] == "attempt"]
        after_path = [e["actor"] for e in r.get("trace", {}).get("events", [])
                      if e["kind"] == "attempt"]
        if before_outcome != after_outcome or before_path != after_path:
            diffs.append({"trace_id": t["trace_id"],
                          "outcome_before": before_outcome,
                          "outcome_after": after_outcome,
                          "outcome_changed": before_outcome != after_outcome,
                          "path_before": before_path, "path_after": after_path})
    return {"replayed": len(traces), "diffs": diffs,
            "outcome_changes": sum(d["outcome_changed"] for d in diffs),
            "path_only_changes": sum(not d["outcome_changed"] for d in diffs)}
