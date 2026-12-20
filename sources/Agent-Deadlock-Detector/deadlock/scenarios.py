"""Multi-agent runs that exhibit the classic distributed-systems pathologies.

A multi-agent system is a distributed system, so it fails in the ways distributed
systems have long had names for. Each scenario is a scripted run that produces a
message trace, and the trace is the only thing the detectors see, exactly as it would
be when debugging a real system after the fact. Events are (timestamp, agent, kind,
payload); kinds are request, grant, wait, release, work, write, done.

Scenarios:
  healthy        a clean pipeline that completes
  deadlock       two agents each hold one resource and wait for the other's (cyclic wait)
  livelock       two agents repeatedly yield to each other and never progress
  duplicate      two agents both claim and complete the same task (no coordination)
  lost_update    two agents write to shared state; one write silently overwrites the other
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Event:
    t: int
    agent: str
    kind: str
    payload: str

    def as_dict(self):
        return {"t": self.t, "agent": self.agent, "kind": self.kind, "payload": self.payload}


def healthy() -> list:
    e, t = [], 0
    for stage, agent in [("fetch", "A"), ("parse", "B"), ("write", "C")]:
        e.append(Event(t, agent, "work", f"task1:{stage}")); t += 1
        e.append(Event(t, agent, "done", f"task1:{stage}")); t += 1
    e.append(Event(t, "C", "write", "state:result=42"))
    return e


def deadlock() -> list:
    return [
        Event(0, "A", "request", "lock:X"), Event(1, "A", "grant", "lock:X"),
        Event(2, "B", "request", "lock:Y"), Event(3, "B", "grant", "lock:Y"),
        Event(4, "A", "request", "lock:Y"), Event(5, "A", "wait", "lock:Y held by B"),
        Event(6, "B", "request", "lock:X"), Event(7, "B", "wait", "lock:X held by A"),
        # neither releases: cyclic wait A->Y(B), B->X(A)
    ]


def livelock() -> list:
    e = []
    t = 0
    for i in range(6):
        e.append(Event(t, "A", "wait", "yield to B (retry)")); t += 1
        e.append(Event(t, "B", "wait", "yield to A (retry)")); t += 1
    # lots of activity, no work/done events: progressing nowhere
    return e


def duplicate() -> list:
    return [
        Event(0, "A", "work", "task7:process"),
        Event(1, "B", "work", "task7:process"),  # same task, no coordination
        Event(2, "A", "done", "task7:process"),
        Event(3, "B", "done", "task7:process"),  # duplicated completion
        Event(4, "A", "work", "task8:process"),
        Event(5, "A", "done", "task8:process"),
    ]


def lost_update() -> list:
    return [
        Event(0, "A", "read", "state:count=0"),
        Event(1, "B", "read", "state:count=0"),
        Event(2, "A", "write", "state:count=1"),   # A writes based on 0
        Event(3, "B", "write", "state:count=1"),   # B also writes based on 0, overwriting A's increment
        Event(4, "C", "read", "state:count=1"),     # should be 2 if both increments counted
    ]


SCENARIOS = {
    "healthy": healthy,
    "deadlock": deadlock,
    "livelock": livelock,
    "duplicate": duplicate,
    "lost_update": lost_update,
}
