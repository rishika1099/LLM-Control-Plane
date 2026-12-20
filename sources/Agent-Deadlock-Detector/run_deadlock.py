#!/usr/bin/env python3
"""Analyse multi-agent traces for distributed-systems pathologies.

    python3 run_deadlock.py

Runs every scenario, builds its happens-before graph, and runs the detectors. Each
detected pathology comes with the evidence and a suggested topology fix. The healthy
scenario is included as a control: a good detector must stay silent on it.
"""
from __future__ import annotations

import json
import os
import time

from deadlock.config import DASHBOARD, RESULTS
from deadlock.detect import DETECTORS, analyse, happens_before
from deadlock.scenarios import SCENARIOS


def main() -> None:
    began = time.time()
    results = {}
    correct = 0
    for name, fn in SCENARIOS.items():
        from deadlock.scenarios import Event

        objs = fn()
        events = [e.as_dict() for e in objs]
        findings = analyse(objs)
        hb = happens_before(objs)
        expected = None if name == "healthy" else name.replace("_", " ")
        detected = findings[0]["pathology"] if findings else None
        ok = (expected is None and not findings) or (
            expected is not None and any(expected.split()[0] in f["pathology"] for f in findings))
        correct += int(ok)
        results[name] = {
            "events": events,
            "happens_before": hb,
            "findings": findings,
            "expected": expected,
            "detected_correctly": ok,
        }
        status = "clean" if not findings else findings[0]["pathology"]
        print(f"  {name:<12} -> {status}  {'OK' if ok else 'MISS'}", flush=True)

    accuracy = correct / len(SCENARIOS)
    print(f"  detector accuracy: {accuracy:.2f} ({correct}/{len(SCENARIOS)})", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 2),
        "n_scenarios": len(SCENARIOS),
        "detector_accuracy": round(accuracy, 3),
        "n_detectors": len(DETECTORS),
        "scenarios": results,
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "deadlock.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.DEADLOCK = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    print(f"\ndone in {time.time() - began:.2f}s -> results/deadlock.json", flush=True)


if __name__ == "__main__":
    main()
