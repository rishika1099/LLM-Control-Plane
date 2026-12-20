"""A small tool-using agent, and a mock world for it to act in.

The agent is deliberately simple and driven by a local model through MLX, so the
whole system runs offline. What matters is not the agent's cleverness but that its
behaviour is a well-defined function of (model, prompt, tools), so that changing one
of those and replaying produces a diff worth reading.

The tools are a small mock world with deterministic returns, so a replay can mock
them exactly and any behavioural change is attributable to the model or prompt, not
to the environment moving underneath.
"""
from __future__ import annotations

import json
import re
import time

from .trace import Recorder

# ---- a deterministic mock world -------------------------------------------------

_KB = {
    "eiffel tower height": "The Eiffel Tower is 330 metres tall including antennas.",
    "speed of light": "The speed of light is 299,792,458 metres per second.",
    "python creator": "Python was created by Guido van Rossum, first released in 1991.",
    "mount everest height": "Mount Everest is 8,849 metres tall.",
    "water boiling point": "Water boils at 100 degrees Celsius at sea level.",
}


def tool_search(query: str) -> str:
    q = query.lower().strip()
    for key, value in _KB.items():
        if all(word in q for word in key.split()[:2]):
            return value
    return "No results found."


def tool_calculator(expression: str) -> str:
    if not re.fullmatch(r"[\d\s+\-*/().]+", expression):
        return "Error: only arithmetic expressions are allowed."
    try:
        return f"{eval(expression, {'__builtins__': {}})}"  # sandboxed to arithmetic by the guard above
    except Exception as exc:
        return f"Error: {exc}"


def tool_wordcount(text: str) -> str:
    return str(len(text.split()))


TOOLS = {"search": tool_search, "calculator": tool_calculator, "wordcount": tool_wordcount}

TOOL_SPEC = """You have these tools:
- search(query): look up a fact
- calculator(expression): evaluate arithmetic
- wordcount(text): count words

To use a tool, reply with exactly one line of JSON:
{"tool": "<name>", "arguments": {...}}
When you have the answer, reply with:
{"final": "<your answer>"}
Reply with JSON only, nothing else."""


# ---- the agent loop -------------------------------------------------------------


class Agent:
    def __init__(self, model_name: str, backend, max_steps: int = 6):
        self.model_name = model_name
        self.backend = backend  # callable(messages) -> str
        self.max_steps = max_steps

    def run(self, task: str) -> "Recorder":
        recorder = Recorder(task, self.model_name, TOOLS)
        transcript = [
            {"role": "system", "content": TOOL_SPEC},
            {"role": "user", "content": task},
        ]
        for _ in range(self.max_steps):
            raw = self.backend(transcript)
            action = _parse_action(raw)
            if action is None:
                transcript.append({"role": "assistant", "content": raw})
                transcript.append({"role": "user", "content": "Reply with JSON only: a tool call or a final answer."})
                continue
            if "final" in action:
                return _finish(recorder, str(action["final"]))
            name = action.get("tool")
            args = action.get("arguments", {})
            if name not in TOOLS:
                transcript.append({"role": "assistant", "content": raw})
                transcript.append({"role": "user", "content": f"Unknown tool {name}. Choose from search, calculator, wordcount."})
                continue
            result = recorder.call_tool(name, args)
            transcript.append({"role": "assistant", "content": raw})
            transcript.append({"role": "user", "content": f"Tool result: {result}"})
        return _finish(recorder, "(no final answer within step budget)")


def _finish(recorder, answer):
    recorder.finish(answer)
    return recorder


def _parse_action(raw: str) -> dict | None:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except Exception:
        return None
