"""CI gate: run every eval suite, compare against baseline, emit reports.

    python3 -m pipeline.ci                 # gate (exit 1 on failure)
    python3 -m pipeline.ci --update-baseline

Writes reports/ci_report.json, reports/ci_report.md, reports/junit.xml.
A suite fails the gate if any check fails OR a numeric metric regresses
past the tolerance in ci_config.json versus reports/baseline.json.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape

from .evals import run_all

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
CONFIG = json.loads((ROOT / "ci_config.json").read_text())


def _flatten(metrics, prefix=""):
    out = {}
    for k, v in metrics.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten(v, key + "."))
        elif isinstance(v, (int, float)):
            out[key] = float(v)
    return out


def _regressions(results, baseline):
    """Numeric metrics that moved the wrong way past tolerance."""
    regs = []
    tol = CONFIG["regression_tolerance"]
    for r in results:
        base = baseline.get(r.name, {})
        for key, value in _flatten(r.metrics).items():
            # Benchmark age grows every day by definition. It has its own
            # 180-day hard gate in evals.py; treating it as a regression
            # would fail CI two days after every baseline update.
            if key not in base or key == "benchmark_age_days":
                continue
            delta = value - base[key]
            # *_pct quality metrics: down is bad. false_accept/over_refusal: up is bad.
            bad_up = any(s in key for s in ("false_accept", "over_refusal"))
            if (bad_up and delta > tol) or (not bad_up and delta < -tol):
                regs.append(f"{r.name}.{key}: {base[key]} -> {value} (delta {delta:+.1f})")
    return regs


def run(update_baseline=False) -> int:
    results = run_all()
    REPORTS.mkdir(exist_ok=True)
    baseline_path = REPORTS / "baseline.json"
    baseline = json.loads(baseline_path.read_text()) if baseline_path.exists() else {}
    regressions = [] if update_baseline else _regressions(results, baseline)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "passed": all(r.passed for r in results) and not regressions,
        "regressions_vs_baseline": regressions,
        "suites": [{
            "name": r.name, "subject": r.subject, "passed": r.passed,
            "metrics": r.metrics,
            "checks": [{"name": c.name, "passed": c.passed, "detail": c.detail}
                       for c in r.checks],
        } for r in results],
    }
    (REPORTS / "ci_report.json").write_text(json.dumps(report, indent=2))
    (REPORTS / "ci_report.md").write_text(_markdown(report))
    (REPORTS / "junit.xml").write_text(_junit(report))
    if update_baseline:
        baseline_path.write_text(json.dumps(
            {r.name: _flatten(r.metrics) for r in results}, indent=2))
        print("baseline updated:", baseline_path)

    for s in report["suites"]:
        mark = "PASS" if s["passed"] else "FAIL"
        print(f"[{mark}] {s['name']} ({s['subject']})  {s['metrics']}")
        for c in s["checks"]:
            if not c["passed"]:
                print(f"       x {c['name']}: {c['detail']}")
    for reg in regressions:
        print(f"[REGRESSION] {reg}")
    print("CI gate:", "PASS" if report["passed"] else "FAIL")
    return 0 if report["passed"] else 1


def _markdown(report) -> str:
    lines = [f"# CI eval report — {'PASS' if report['passed'] else 'FAIL'}",
             f"\nGenerated {report['generated_at']}\n"]
    if report["regressions_vs_baseline"]:
        lines.append("## Regressions vs baseline\n")
        lines += [f"- {r}" for r in report["regressions_vs_baseline"]] + [""]
    for s in report["suites"]:
        lines.append(f"## {s['name']} ({s['subject']}) — "
                     f"{'PASS' if s['passed'] else 'FAIL'}\n")
        lines.append(f"Metrics: `{json.dumps(s['metrics'])}`\n")
        for c in s["checks"]:
            lines.append(f"- {'✓' if c['passed'] else '✗'} {c['name']}"
                         + (f" — {c['detail']}" if c["detail"] else ""))
        lines.append("")
    return "\n".join(lines)


def _junit(report) -> str:
    total = sum(len(s["checks"]) for s in report["suites"])
    failures = sum(1 for s in report["suites"] for c in s["checks"] if not c["passed"])
    out = [f'<testsuites tests="{total}" failures="{failures}">']
    for s in report["suites"]:
        out.append(f'  <testsuite name="{escape(s["name"])}" '
                   f'tests="{len(s["checks"])}">')
        for c in s["checks"]:
            out.append(f'    <testcase classname="{escape(s["name"])}" '
                       f'name="{escape(c["name"])}">')
            if not c["passed"]:
                out.append(f'      <failure message="{escape(c["detail"])}"/>')
            out.append("    </testcase>")
        out.append("  </testsuite>")
    out.append("</testsuites>")
    return "\n".join(out)


if __name__ == "__main__":
    sys.exit(run(update_baseline="--update-baseline" in sys.argv))
