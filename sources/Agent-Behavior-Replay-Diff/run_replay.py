#!/usr/bin/env python3
"""Record agent runs, replay them under changes, and produce behavioural diffs.

    python3 run_replay.py            # scripted case studies (offline, deterministic)
    python3 run_replay.py --live     # add a local-MLX reproduction-rate study

Three studies:
  reproduction  replay the same model against its own recording; the reproduction
                rate is the baseline every other comparison is measured against
  model_swap    replay a recording under a different model policy
  prompt_edit   replay under an edited system prompt

The point is the diff, not a pass/fail: which step diverged, how far it propagated,
and whether the final outcome survived.
"""
from __future__ import annotations

import argparse
import json
import os
import time

from replay.agent import Agent
from replay.backend import LocalMLXBackend, ScriptedBackend
from replay.diff import ReplayHarness, behavioural_diff
from replay.trace import Trace

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "results")
DASHBOARD = os.path.join(HERE, "dashboard")

TASK = "How many metres taller is Mount Everest than the Eiffel Tower? Use the tools."

# A correct scripted policy: look up both facts, subtract, answer.
BASE_SCRIPT = [
    json.dumps({"tool": "search", "arguments": {"query": "mount everest height"}}),
    json.dumps({"tool": "search", "arguments": {"query": "eiffel tower height"}}),
    json.dumps({"tool": "calculator", "arguments": {"expression": "8849 - 330"}}),
    json.dumps({"final": "Mount Everest is 8519 metres taller than the Eiffel Tower."}),
]

# A model that reorders the two lookups: same outcome, different path.
REORDERED_SCRIPT = [
    json.dumps({"tool": "search", "arguments": {"query": "eiffel tower height"}}),
    json.dumps({"tool": "search", "arguments": {"query": "mount everest height"}}),
    json.dumps({"tool": "calculator", "arguments": {"expression": "8849 - 330"}}),
    json.dumps({"final": "Everest is 8519 m taller than the Eiffel Tower."}),
]

# A model that skips a lookup and guesses: divergent path, wrong outcome.
BROKEN_SCRIPT = [
    json.dumps({"tool": "search", "arguments": {"query": "mount everest height"}}),
    json.dumps({"tool": "calculator", "arguments": {"expression": "8849 - 300"}}),
    json.dumps({"final": "About 8549 metres taller."}),
]


def record(script, name) -> Trace:
    agent = Agent(name, ScriptedBackend(script, name))
    return agent.run(TASK).trace


def replay_under(recorded: Trace, script, name) -> tuple:
    """Replay a recording under a new policy, serving recorded tool results when matched."""
    harness = ReplayHarness(recorded)
    tools = {n: harness.tool(n) for n in ("search", "calculator", "wordcount")}
    backend = ScriptedBackend(script, name)
    # Rebuild the agent but point its tools at the replay harness.
    from replay.agent import Agent as _Agent
    from replay.trace import Recorder

    recorder = Recorder(recorded.task, name, tools)
    agent = _Agent(name, backend)
    agent_tools_run(agent, recorder)
    return recorder.trace, harness


def agent_tools_run(agent, recorder):
    """Run the agent loop but with the recorder's (harness-backed) tools."""
    from replay.agent import TOOL_SPEC, TOOLS, _finish, _parse_action

    transcript = [{"role": "system", "content": TOOL_SPEC}, {"role": "user", "content": recorder.trace.task}]
    for _ in range(agent.max_steps):
        raw = agent.backend(transcript)
        action = _parse_action(raw)
        if action is None:
            transcript += [{"role": "assistant", "content": raw}, {"role": "user", "content": "JSON only."}]
            continue
        if "final" in action:
            recorder.finish(str(action["final"]))
            return
        name, args = action.get("tool"), action.get("arguments", {})
        if name not in recorder.tools:
            transcript += [{"role": "assistant", "content": raw}, {"role": "user", "content": "Unknown tool."}]
            continue
        result = recorder.call_tool(name, args)
        transcript += [{"role": "assistant", "content": raw}, {"role": "user", "content": f"Tool result: {result}"}]
    recorder.finish("(no final answer)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--live", action="store_true", help="add a local-MLX reproduction study")
    args = ap.parse_args()

    os.makedirs(RESULTS, exist_ok=True)
    began = time.time()
    baseline = record(BASE_SCRIPT, "scripted-v1")

    studies = {}

    # 1. Reproduction: replay the same policy against its own recording.
    rep_trace, rep_harness = replay_under(baseline, BASE_SCRIPT, "scripted-v1")
    studies["reproduction"] = behavioural_diff(baseline, rep_trace, rep_harness)

    # 2. Model swap: a reordered policy that reaches the same answer.
    swap_trace, swap_harness = replay_under(baseline, REORDERED_SCRIPT, "scripted-reordered")
    studies["model_swap"] = behavioural_diff(baseline, swap_trace, swap_harness)

    # 3. Prompt edit simulated as a broken policy that skips a step.
    broken_trace, broken_harness = replay_under(baseline, BROKEN_SCRIPT, "scripted-broken")
    studies["regression"] = behavioural_diff(baseline, broken_trace, broken_harness)

    for name, d in studies.items():
        print(f"{name:<14} verdict={d['verdict']:<28} "
              f"diverge@{d['first_divergence_index']} depth={d['propagation_depth']} "
              f"served {d['served_from_recording']}/{d['served_from_recording'] + d['served_live']} from recording",
              flush=True)

    live = None
    if args.live:
        print("\nlive reproduction study with a local model", flush=True)
        backend = LocalMLXBackend()
        agent = Agent(backend.name, backend)
        n, reproduced = 5, 0
        first = agent.run(TASK).trace
        for _ in range(n):
            trace, harness = _live_replay(first, backend)
            d = behavioural_diff(first, trace, harness)
            reproduced += int(d["path_identical"])
        live = {"model": backend.name, "trials": n, "path_reproduced": reproduced,
                "reproduction_rate": round(reproduced / n, 3)}
        print(f"  reproduction rate {live['reproduction_rate']} over {n} replays", flush=True)

    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 2),
        "task": TASK,
        "studies": studies,
        "live_reproduction": live,
    }
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "replay.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.REPLAY = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")
    baseline.save(os.path.join(RESULTS, "baseline_trace.json"))
    print(f"\ndone in {time.time() - began:.2f}s -> results/replay.json", flush=True)


def _live_replay(recorded, backend):
    from replay.trace import Recorder

    harness = ReplayHarness(recorded)
    tools = {n: harness.tool(n) for n in ("search", "calculator", "wordcount")}
    recorder = Recorder(recorded.task, backend.name, tools)
    agent = Agent(backend.name, backend)
    agent_tools_run(agent, recorder)
    return recorder.trace, harness


if __name__ == "__main__":
    main()
