"""Recording an agent run as a deterministic, replayable trace.

An agent run is a sequence of steps: the model is asked something, it emits a tool
call, the tool returns, and the loop continues until a final answer. To make runs
comparable across a model or prompt change, every one of those events is captured,
and tool results are content-addressed so an identical return is cheap to recognise
later. The trace is the unit that record/replay and the behavioural diff both work on.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field


@dataclass
class Step:
    index: int
    kind: str  # "tool_call" or "final"
    tool: str | None
    arguments: dict
    result: str | None
    result_hash: str | None
    model: str
    latency_ms: float
    tokens: int = 0

    @staticmethod
    def hash_result(result: str) -> str:
        return hashlib.sha256(result.encode()).hexdigest()[:16]


@dataclass
class Trace:
    task: str
    model: str
    steps: list = field(default_factory=list)
    final_answer: str | None = None
    metadata: dict = field(default_factory=dict)

    def add(self, kind, tool, arguments, result, model, latency_ms, tokens=0) -> Step:
        step = Step(
            index=len(self.steps),
            kind=kind,
            tool=tool,
            arguments=arguments,
            result=result,
            result_hash=Step.hash_result(result) if result is not None else None,
            model=model,
            latency_ms=round(latency_ms, 2),
            tokens=tokens,
        )
        self.steps.append(step)
        return step

    def to_dict(self) -> dict:
        return {
            "task": self.task,
            "model": self.model,
            "final_answer": self.final_answer,
            "metadata": self.metadata,
            "steps": [asdict(s) for s in self.steps],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Trace":
        trace = cls(task=data["task"], model=data["model"], metadata=data.get("metadata", {}))
        trace.final_answer = data.get("final_answer")
        trace.steps = [Step(**s) for s in data["steps"]]
        return trace

    def save(self, path: str) -> None:
        with open(path, "w") as handle:
            json.dump(self.to_dict(), handle, indent=2)

    @classmethod
    def load(cls, path: str) -> "Trace":
        return cls.from_dict(json.load(open(path)))


class Recorder:
    """Wraps a tool registry so every call is timed and captured into a trace."""

    def __init__(self, task: str, model_name: str, tools: dict):
        self.trace = Trace(task=task, model=model_name)
        self.tools = tools
        self.model_name = model_name

    def call_tool(self, name: str, arguments: dict) -> str:
        began = time.time()
        result = self.tools[name](**arguments)
        latency = (time.time() - began) * 1000
        self.trace.add("tool_call", name, arguments, result, self.model_name, latency)
        return result

    def finish(self, answer: str) -> Trace:
        self.trace.final_answer = answer
        return self.trace
