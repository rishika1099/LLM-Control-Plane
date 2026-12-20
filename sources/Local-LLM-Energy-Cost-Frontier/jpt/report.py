"""Write the sweep results and the dashboard payload, and mark the Pareto front."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(HERE, "results")
DASHBOARD = os.path.join(HERE, "dashboard")


def _pareto(rows, cost_key: str, quality_key: str = "accuracy") -> set:
    """Indices on the accuracy-vs-cost frontier: no other point is better on both.

    A point is dominated if another has accuracy at least as high and cost at least
    as low, with at least one strictly better. The survivors are the only configs
    worth considering; everything else is beaten outright on both axes.
    """
    frontier = set()
    usable = [(i, r) for i, r in enumerate(rows) if r.get(cost_key) is not None]
    for i, r in usable:
        dominated = False
        for j, s in usable:
            if i == j:
                continue
            if (
                s[quality_key] >= r[quality_key]
                and s[cost_key] <= r[cost_key]
                and (s[quality_key] > r[quality_key] or s[cost_key] < r[cost_key])
            ):
                dominated = True
                break
        if not dominated:
            frontier.add(i)
    return frontier


def build_payload(rows, sampler, status, elapsed) -> dict:
    energy_available = any(r.get("joules_per_token") is not None for r in rows)
    cost_key = "joules_per_token" if energy_available else "seconds_per_token"
    for r in rows:
        # A time-based cost axis is always available even when energy is not.
        r["seconds_per_token"] = round(1.0 / r["tokens_per_second"], 5) if r["tokens_per_second"] else None

    energy_front = _pareto(rows, "joules_per_token") if energy_available else set()
    speed_front = _pareto(rows, "seconds_per_token")
    for i, r in enumerate(rows):
        r["on_energy_frontier"] = i in energy_front
        r["on_speed_frontier"] = i in speed_front

    fastest = max(rows, key=lambda r: r["tokens_per_second"])
    most_accurate = max(rows, key=lambda r: r["accuracy"])
    note = None
    if energy_available:
        greenest = min((r for r in rows if r.get("joules_per_token")), key=lambda r: r["joules_per_token"])
        note = {
            "fastest": fastest["config"],
            "greenest": greenest["config"],
            "fastest_is_greenest": fastest["config"] == greenest["config"],
        }

    return {
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runtime_seconds": round(elapsed, 1),
        "power_sampler": sampler,
        "sampler_status": status,
        "energy_available": energy_available,
        "cost_axis": cost_key,
        "rows": rows,
        "fastest": fastest["config"],
        "most_accurate": most_accurate["config"],
        "energy_note": note,
    }


def write_report(rows, sampler, status, elapsed) -> dict:
    payload = build_payload(rows, sampler, status, elapsed)
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    with open(os.path.join(RESULTS, "sweep.json"), "w") as handle:
        json.dump(payload, handle, indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.SWEEP = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    return payload
