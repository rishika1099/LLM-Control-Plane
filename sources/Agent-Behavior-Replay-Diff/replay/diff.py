"""Replay a recorded trace under a new model or prompt, and diff the behaviour.

The hard problem is that once two runs diverge, replay becomes undefined: the new
run asks for a tool result the recording never captured. So replay re-anchors. A new
tool call whose (tool, arguments) matches a recorded one is served the recorded
result for free; a call that does not match is a divergence, and from there the run
must go live. The diff reports where the divergence happened, how far it propagated,
and, crucially, whether the final outcome survived it, because two runs can reach the
same answer by different paths and that is not a regression.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from .agent import TOOLS
from .trace import Recorder, Trace


def _canonical(tool: str, arguments: dict) -> str:
    return tool + "|" + json.dumps(arguments, sort_keys=True).lower().strip()


def _fuzzy_key(tool: str, arguments: dict) -> str:
    """A looser key: same tool and same argument values, ignoring key names and case."""
    values = sorted(str(v).lower().strip() for v in arguments.values())
    return tool + "|" + "|".join(values)


class ReplayHarness:
    """Serves recorded tool results when a call matches, else runs the tool live."""

    def __init__(self, recorded: Trace, tolerance: str = "fuzzy"):
        self.exact = {}
        self.fuzzy = {}
        for step in recorded.steps:
            if step.kind != "tool_call":
                continue
            self.exact[_canonical(step.tool, step.arguments)] = step.result
            self.fuzzy[_fuzzy_key(step.tool, step.arguments)] = step.result
        self.tolerance = tolerance
        self.diverged_at = None
        self.served_from_recording = 0
        self.served_live = 0

    def tool(self, name: str):
        def wrapped(**arguments):
            exact = self.exact.get(_canonical(name, arguments))
            if exact is not None:
                self.served_from_recording += 1
                return exact
            if self.tolerance == "fuzzy":
                fuzzy = self.fuzzy.get(_fuzzy_key(name, arguments))
                if fuzzy is not None:
                    self.served_from_recording += 1
                    return fuzzy
            # No match: this is where behaviour diverged from the recording.
            if self.diverged_at is None:
                self.diverged_at = "unmatched tool call"
            self.served_live += 1
            return TOOLS[name](**arguments)

        return wrapped


@dataclass
class StepDiff:
    index: int
    status: str  # "same", "changed", "added", "removed"
    recorded: dict | None
    replayed: dict | None


def align_steps(recorded: Trace, replayed: Trace) -> list:
    """Align two step sequences on (tool, fuzzy-args), reporting the first divergence."""
    diffs = []
    r_steps = [s for s in recorded.steps if s.kind == "tool_call"]
    p_steps = [s for s in replayed.steps if s.kind == "tool_call"]
    i = j = 0
    while i < len(r_steps) or j < len(p_steps):
        rs = r_steps[i] if i < len(r_steps) else None
        ps = p_steps[j] if j < len(p_steps) else None
        if rs and ps and _fuzzy_key(rs.tool, rs.arguments) == _fuzzy_key(ps.tool, ps.arguments):
            same = rs.result_hash == ps.result_hash
            diffs.append(StepDiff(len(diffs), "same" if same else "changed", _brief(rs), _brief(ps)))
            i += 1
            j += 1
        elif ps and (not rs or _matches_later(ps, r_steps[i + 1:])):
            diffs.append(StepDiff(len(diffs), "added", None, _brief(ps)))
            j += 1
        else:
            diffs.append(StepDiff(len(diffs), "removed", _brief(rs) if rs else None, None))
            i += 1
    return diffs


def _matches_later(step, remaining) -> bool:
    key = _fuzzy_key(step.tool, step.arguments)
    return any(_fuzzy_key(s.tool, s.arguments) == key for s in remaining)


def _brief(step) -> dict:
    return {"tool": step.tool, "arguments": step.arguments, "result_hash": step.result_hash}


def behavioural_diff(recorded: Trace, replayed: Trace, harness: ReplayHarness) -> dict:
    step_diffs = align_steps(recorded, replayed)
    first_divergence = next((d.index for d in step_diffs if d.status != "same"), None)
    changed = sum(1 for d in step_diffs if d.status != "same")

    # Outcome equivalence is judged separately from path equivalence, on purpose,
    # and it is about what the answer says, not how it is worded. When both answers
    # carry numbers (as task answers usually do) the numbers are the outcome; a
    # paraphrase with the same numbers is the same outcome. Otherwise fall back to a
    # normalised string compare.
    outcome_same = _outcome_equal(recorded.final_answer, replayed.final_answer)

    return {
        "recorded_model": recorded.model,
        "replayed_model": replayed.model,
        "recorded_steps": len([s for s in recorded.steps if s.kind == "tool_call"]),
        "replayed_steps": len([s for s in replayed.steps if s.kind == "tool_call"]),
        "first_divergence_index": first_divergence,
        "divergent_steps": changed,
        "total_aligned_steps": len(step_diffs),
        "propagation_depth": (len(step_diffs) - first_divergence) if first_divergence is not None else 0,
        "served_from_recording": harness.served_from_recording,
        "served_live": harness.served_live,
        "path_identical": changed == 0,
        "outcome_identical": outcome_same,
        "verdict": _verdict(changed, outcome_same),
        "recorded_answer": recorded.final_answer,
        "replayed_answer": replayed.final_answer,
        "steps": [d.__dict__ for d in step_diffs],
    }


def _verdict(changed: int, outcome_same: bool) -> str:
    if changed == 0 and outcome_same:
        return "identical"
    if outcome_same:
        return "same outcome, different path"
    if changed == 0:
        return "same path, different outcome"
    return "diverged"


def _normalise(answer) -> str:
    return "".join(c for c in (answer or "").lower() if c.isalnum())


def _numbers(answer) -> set:
    import re

    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*", answer or "")}


def _outcome_equal(a, b) -> bool:
    na, nb = _numbers(a), _numbers(b)
    if na and nb:
        return na == nb
    return _normalise(a) == _normalise(b)
