"""Model backends for the agent: a local MLX model and a deterministic scripted one.

The scripted backend makes the record/replay machinery testable without any model at
all: it plays a fixed policy, so reproduction is exact by construction and the diff
logic can be validated against known-correct behaviour. The MLX backend is the real
thing, and greedy decoding keeps it as reproducible as a sampled model can be.
"""
from __future__ import annotations

import json


class ScriptedBackend:
    """Replays a fixed list of responses, optionally perturbed to simulate a change."""

    def __init__(self, script: list, name: str):
        self.script = script
        self.name = name
        self._i = 0

    def __call__(self, messages) -> str:
        if self._i < len(self.script):
            out = self.script[self._i]
            self._i += 1
            return out
        return json.dumps({"final": "done"})

    def reset(self):
        self._i = 0


class LocalMLXBackend:
    """A local instruction-tuned model through MLX, greedy-decoded for reproducibility."""

    def __init__(self, model_id: str = "mlx-community/Qwen2.5-1.5B-Instruct-4bit", max_tokens: int = 120):
        from mlx_lm import load

        self.model_id = model_id
        self.name = "local:" + model_id.split("/")[-1]
        self.max_tokens = max_tokens
        self.model, self.tokenizer = load(model_id)

    def __call__(self, messages) -> str:
        from mlx_lm import generate

        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return generate(self.model, self.tokenizer, prompt=text, max_tokens=self.max_tokens, verbose=False).strip()
