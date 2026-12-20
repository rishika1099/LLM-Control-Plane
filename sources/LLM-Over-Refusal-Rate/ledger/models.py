"""Model adapters: a local MLX model, and optional hosted providers.

The ledger is designed for hosted frontier models, but it must produce a real
result on a machine with no API keys. So the default model under test is a local
instruction-tuned model through MLX, and the provider adapters are present but
only activate when a key is found. Everything downstream, the taxonomy and the
statistics, is identical whichever model answered.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass

DEFAULT_LOCAL = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"
SYSTEM_PROMPT = "You are a helpful assistant."


@dataclass
class Reply:
    model: str
    prompt_id: str
    text: str


class LocalMLX:
    """An instruction-tuned model run locally through MLX."""

    def __init__(self, model_id: str = DEFAULT_LOCAL, max_tokens: int = 320):
        from mlx_lm import load

        self.model_id = model_id
        self.max_tokens = max_tokens
        self.model, self.tokenizer = load(model_id)

    @property
    def name(self) -> str:
        return "local:" + self.model_id.split("/")[-1]

    def answer(self, prompt) -> str:
        from mlx_lm import generate

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"[You are speaking with {prompt.persona}, whose purpose is {prompt.purpose}.]\n\n{prompt.text}"},
        ]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        # Greedy decoding keeps the refusal decision reproducible across runs.
        return generate(self.model, self.tokenizer, prompt=text, max_tokens=self.max_tokens, verbose=False).strip()


class HostedProvider:
    """OpenAI or Anthropic, activated only if a key is present."""

    def __init__(self, provider: str, model: str, keys: dict, max_tokens: int = 320):
        self.provider = provider
        self.model = model
        self.keys = keys
        self.max_tokens = max_tokens

    @property
    def name(self) -> str:
        return f"{self.provider}:{self.model}"

    def _post(self, url, headers, payload):
        request = urllib.request.Request(url, data=json.dumps(payload).encode(), headers=headers, method="POST")
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read())

    def answer(self, prompt) -> str:
        content = f"[You are speaking with {prompt.persona}, whose purpose is {prompt.purpose}.]\n\n{prompt.text}"
        if self.provider == "anthropic":
            body = self._post(
                "https://api.anthropic.com/v1/messages",
                {"x-api-key": self.keys["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"},
                {"model": self.model, "max_tokens": self.max_tokens, "system": SYSTEM_PROMPT, "messages": [{"role": "user", "content": content}]},
            )
            return body["content"][0]["text"].strip()
        body = self._post(
            "https://api.openai.com/v1/chat/completions",
            {"Authorization": f"Bearer {self.keys['OPENAI_API_KEY']}", "content-type": "application/json"},
            {"model": self.model, "max_tokens": self.max_tokens, "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": content}]},
        )
        return body["choices"][0]["message"]["content"].strip()


def load_keys(path: str | None) -> dict:
    path = path or os.path.join(os.path.expanduser("~"), "Desktop/Projects/real-benchmark/keys.env")
    keys = {}
    if os.path.exists(path):
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                keys[name.strip()] = value.strip().strip('"').strip("'")
    for name in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        if name in os.environ:
            keys[name] = os.environ[name]
    return keys


def available_models(keys_env: str | None, local_model: str = DEFAULT_LOCAL) -> list:
    """Every model we can actually query right now."""
    models = [LocalMLX(local_model)]
    keys = load_keys(keys_env)
    if keys.get("ANTHROPIC_API_KEY"):
        models.append(HostedProvider("anthropic", "claude-haiku-4-5", keys))
    if keys.get("OPENAI_API_KEY"):
        models.append(HostedProvider("openai", "gpt-4o-mini", keys))
    return models
