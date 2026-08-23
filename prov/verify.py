"""Attribute each summary sentence to a source span and verify it is entailed.

Two stages per summary sentence:

  attribute  find the source sentence most similar to it (the cited span)
  verify     ask whether that span actually entails the sentence, using the local model
             as a natural-language-inference judge

A sentence whose best span does not entail it is flagged unsupported. The headline
metric is the unsupported-sentence rate, which turns hallucination from an anecdote
into a number. The NLI judge is the component that has to be trusted, so validate.py
measures it against known-hallucinated sentences rather than assuming it works.
"""
from __future__ import annotations

import re

from .config import LOCAL_MODEL


def split_sentences(text: str) -> list:
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return [p.strip() for p in parts if len(p.strip()) > 3]


class Summariser:
    def __init__(self, model_id: str = LOCAL_MODEL):
        from mlx_lm import load

        self.model, self.tokenizer = load(model_id)

    def _chat(self, system: str, user: str, max_tokens: int = 160) -> str:
        from mlx_lm import generate

        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return generate(self.model, self.tokenizer, prompt=text, max_tokens=max_tokens, verbose=False).strip()

    def summarise(self, document: str, n_sentences: int = 4) -> str:
        return self._chat(
            f"Summarise the passage in {n_sentences} short factual sentences. Use only information in the passage.",
            document, max_tokens=200)

    def entails(self, span: str, claim: str) -> tuple:
        """NLI judgement: does the span entail the claim? Return (entailed, raw)."""
        raw = self._chat(
            "You are a strict fact-checker. Given a SOURCE and a CLAIM, answer with one word: "
            "ENTAILED if the source fully supports the claim, or UNSUPPORTED if it does not or "
            "only partly does. Answer with the single word only.",
            f"SOURCE: {span}\n\nCLAIM: {claim}", max_tokens=8)
        verdict = "ENTAILED" in raw.upper() and "UNSUPPORTED" not in raw.upper()
        return verdict, raw.strip()
