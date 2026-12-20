"""Detectors that read a message trace and name the distributed-systems pathology.

Each detector reports whether it fired, the evidence, and a suggested topology fix. The
detectors are deliberately the textbook ones, applied to agent traces rather than to
threads:

  cyclic_wait     build a wait-for graph (agent -> agent it is blocked on) and look for
                  a cycle: that is a deadlock
  livelock        agents are active (many events) but no work/done events advance, so the
                  system is busy making no progress
  duplicated_work two agents do work/done on the same task id with no coordinating claim
  lost_update     two agents read the same state version and both write, so one write is
                  silently lost
"""
from __future__ import annotations


def _pairs_waiting(events):
    """Map each waiting agent to the agent that holds what it waits for."""
    holder = {}  # resource -> agent
    waits = {}   # agent -> agent it waits on
    for e in events:
        if e.kind == "grant":
            holder[e.payload] = e.agent
        if e.kind == "request":
            pass
        if e.kind == "wait":
            # payload like "lock:Y held by B"
            parts = e.payload.split("held by")
            if len(parts) == 2:
                waits[e.agent] = parts[1].strip()
    return waits


def _find_cycle(edges: dict):
    """Return a cycle in a directed graph given as {node: node}, or None."""
    for start in edges:
        seen, node = [], start
        while node in edges:
            if node in seen:
                return seen[seen.index(node):] + [node]
            seen.append(node)
            node = edges[node]
    return None


def cyclic_wait(events):
    waits = _pairs_waiting(events)
    cycle = _find_cycle(waits)
    if cycle:
        return {"fired": True, "pathology": "deadlock (cyclic wait)",
                "evidence": " -> ".join(cycle),
                "fix": "impose a global lock-acquisition order, or add a wait-for-graph "
                       "deadlock check that aborts and retries one agent"}
    return {"fired": False}


def livelock(events):
    active = len(events)
    progress = sum(1 for e in events if e.kind in ("work", "done"))
    yields = sum(1 for e in events if e.kind == "wait" and "yield" in e.payload.lower())
    if active >= 6 and progress == 0 and yields >= 4:
        return {"fired": True, "pathology": "livelock",
                "evidence": f"{yields} mutual yields, 0 work/done events",
                "fix": "add randomised backoff so the agents do not keep deferring in lockstep, "
                       "or elect a single leader to break the symmetry"}
    return {"fired": False}


def duplicated_work(events):
    done = {}
    for e in events:
        if e.kind == "done":
            done.setdefault(e.payload, []).append(e.agent)
    dupes = {task: agents for task, agents in done.items() if len(set(agents)) > 1}
    if dupes:
        task, agents = next(iter(dupes.items()))
        return {"fired": True, "pathology": "duplicated work",
                "evidence": f"{task} completed by {', '.join(sorted(set(agents)))}",
                "fix": "add a claim/lease step before work so a task is assigned to exactly one "
                       "agent, or route tasks through a single dispatcher"}
    return {"fired": False}


def lost_update(events):
    reads = {}   # agent -> version read
    writes = []  # (agent, key, version)
    for e in events:
        if e.kind == "read" and e.payload.startswith("state:"):
            reads[e.agent] = e.payload
        if e.kind == "write" and e.payload.startswith("state:"):
            writes.append((e.agent, e.payload))
    # Two agents that read the same version and both wrote: a lost update.
    read_versions = {}
    for a, v in reads.items():
        read_versions.setdefault(v, []).append(a)
    for v, agents in read_versions.items():
        writers = [a for a, _ in writes if a in agents]
        if len(set(writers)) > 1:
            return {"fired": True, "pathology": "lost update",
                    "evidence": f"{', '.join(sorted(set(writers)))} both wrote after reading '{v}'",
                    "fix": "use a compare-and-swap / version check on writes, or serialise writes "
                           "through a single owner of the shared state"}
    return {"fired": False}


DETECTORS = [cyclic_wait, livelock, duplicated_work, lost_update]


def analyse(events):
    findings = []
    for det in DETECTORS:
        r = det(events)
        if r["fired"]:
            findings.append(r)
    return findings


def happens_before(events):
    """A simple happens-before edge list: per-agent order plus resource handoffs."""
    edges = []
    last_by_agent = {}
    holder = {}
    for i, e in enumerate(events):
        if e.agent in last_by_agent:
            edges.append([last_by_agent[e.agent], i])
        last_by_agent[e.agent] = i
        # resource handoff: a grant after another agent's release/wait on same resource
        if e.kind in ("grant", "work") and e.payload in holder and holder[e.payload] != i:
            edges.append([holder[e.payload], i])
        holder[e.payload] = i
    return edges
