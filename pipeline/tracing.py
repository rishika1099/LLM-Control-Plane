"""One trace format for the whole pipeline.

Generalises Agent-Deadlock-Detector's (t, agent, kind, payload) events
and Agent-Behavior-Replay-Diff's recorded runs into a single span/event
schema that the gateway emits and the observability tools consume:
deadlock detection, replay diff, and trace minimization all read this
format and nothing else.
"""
import json
import time
import uuid
from dataclasses import dataclass, field, asdict


@dataclass
class TraceEvent:
    seq: int
    trace_id: str
    span_id: str
    parent_span_id: str | None
    actor: str            # gateway | router | backend:<model> | agent:<name>
    kind: str             # request|route|attempt|cache|response|error|
                          # work|done|wait|grant|request_lock|read|write
    name: str
    status: str = "ok"    # ok | error
    offset_ms: float = 0.0
    attributes: dict = field(default_factory=dict)


class TraceRecorder:
    """Collects events for one trace; spans nest via parent ids."""

    def __init__(self, trace_id: str | None = None):
        self.trace_id = trace_id or uuid.uuid4().hex[:12]
        self.events: list[TraceEvent] = []
        self._t0 = time.monotonic()
        self._seq = 0

    def event(self, actor, kind, name, status="ok", parent=None, **attributes):
        self._seq += 1
        ev = TraceEvent(
            seq=self._seq, trace_id=self.trace_id,
            span_id=f"s{self._seq}", parent_span_id=parent,
            actor=actor, kind=kind, name=name, status=status,
            offset_ms=round((time.monotonic() - self._t0) * 1000, 2),
            attributes=attributes)
        self.events.append(ev)
        return ev

    def to_dict(self, request=None, outcome=None):
        return {"trace_id": self.trace_id, "request": request,
                "outcome": outcome,
                "events": [asdict(e) for e in self.events]}


def events_from_dicts(dicts) -> list[TraceEvent]:
    return [TraceEvent(**d) for d in dicts]


def to_jsonl(traces) -> str:
    lines = []
    for t in traces:
        for e in t["events"]:
            lines.append(json.dumps({"trace_id": t["trace_id"], **e}))
    return "\n".join(lines)


def render_trace(trace) -> str:
    """Indented span tree, for eyeballing one request."""
    lines = [f"trace {trace['trace_id']}  outcome={trace.get('outcome')}"]
    depth = {}
    for e in trace["events"]:
        d = depth.get(e["parent_span_id"], -1) + 1 if e["parent_span_id"] else 0
        depth[e["span_id"]] = d
        attrs = " ".join(f"{k}={v}" for k, v in e["attributes"].items()
                         if k not in ("rejected", "explanation"))
        lines.append(f"{'  ' * (d + 1)}{e['actor']} {e['kind']}:{e['name']} "
                     f"[{e['status']}] +{e['offset_ms']}ms {attrs}".rstrip())
    return "\n".join(lines)
