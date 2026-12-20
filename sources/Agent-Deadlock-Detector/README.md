# Multi-Agent Deadlock Detector

Treat a multi-agent system as a distributed system and debug it like one. When agents
coordinate, they fail in the ways distributed systems have long had names for, deadlock,
livelock, duplicated work, lost updates, but multi-agent frameworks rarely surface them.
This reads a message trace, builds a happens-before graph, and names the pathology with
evidence and a suggested topology fix.

## The detectors

Textbook distributed-systems analyses, applied to agent traces instead of threads:

- **cyclic wait**: build a wait-for graph (agent -> agent it is blocked on) and find a
  cycle, which is a deadlock
- **livelock**: agents are active (many events) but no work advances
- **duplicated work**: two agents complete the same task id with no coordinating claim
- **lost update**: two agents read the same state version and both write, so one write is
  silently lost

## Result

Five scenarios, four faults plus a healthy control the detectors must stay silent on:

| Scenario | Detected | Verdict |
|---|---|---|
| healthy | clean (control) | correct |
| deadlock | deadlock (cyclic wait) | correct |
| livelock | livelock | correct |
| duplicate | duplicated work | correct |
| lost_update | lost update | correct |

**Detector accuracy 100%** (5/5), with zero false alarms on the healthy control.
Every finding comes with the evidence (for the deadlock, the actual wait cycle) and a
concrete topology fix, for example a global lock-acquisition order for the cyclic wait, a
claim/lease step for duplicated work, or a compare-and-swap for the lost update.

The dashboard is an interactive trace viewer: pick a scenario to see its happens-before
graph (per-agent lanes, cross-agent handoffs highlighted) and the detector's findings.

## Running it

```bash
python3 run_deadlock.py
python3 -m http.server 8953 --directory dashboard
```

No dependencies; the analysis is pure standard library. The scenarios are scripted for
reproducibility, and the detectors consume only the message trace, so they apply to any
system that can emit one.

## Layout

```
run_deadlock.py           analyse every scenario, build the happens-before graphs
deadlock/
  scenarios.py            scripted multi-agent runs, one per pathology + a healthy control
  detect.py               wait-for-graph cycle detection and the other detectors
  config.py               seeding
dashboard/                interactive trace viewer, self-contained, no CDN
```
