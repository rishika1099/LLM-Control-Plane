"""Estimate answer entropy by sampling, and use it to flag ambiguous questions.

The idea is information-theoretic: an unambiguous question funnels a model to one
answer, so sampled answers agree; an ambiguous one lets the model wander across the
legitimate readings, so sampled answers scatter. Sampling the model several times and
measuring the entropy of the answers is therefore a direct, model-based signal of
ambiguity, and it needs no labels at inference time.

Entropy over free-text answers only means something after a semantic equivalence step,
because "1945" and "in 1945" are the same answer. Answers are normalised and clustered
by surface + numeric equivalence before the entropy is computed, so paraphrases collapse
to one cluster and only genuinely different answers raise the entropy.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from .config import LOCAL_MODEL, N_SAMPLES


class Sampler:
    def __init__(self, model_id: str = LOCAL_MODEL):
        from mlx_lm import load

        self.model, self.tokenizer = load(model_id)

    def sample(self, question: str, n: int = N_SAMPLES, temperature: float = 0.8) -> list:
        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler

        system = "Answer the question in as few words as possible, just the answer."
        messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        sampler = make_sampler(temp=temperature)
        answers = []
        for _ in range(n):
            out = generate(self.model, self.tokenizer, prompt=text, max_tokens=24, verbose=False, sampler=sampler)
            answers.append(out.strip())
        return answers

    def clarify(self, question: str) -> str:
        from mlx_lm import generate

        system = ("The user's question is underspecified and could have several answers. "
                  "Ask ONE short clarifying question that would pin down which answer they want. "
                  "Reply with the clarifying question only.")
        messages = [{"role": "system", "content": system}, {"role": "user", "content": question}]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return generate(self.model, self.tokenizer, prompt=text, max_tokens=40, verbose=False).strip()

    def disambiguate(self, question: str, clarifying: str) -> str:
        """Produce a concrete, fully-specified rewrite of the question, as if the user
        had answered the clarifying question with the single most common referent."""
        from mlx_lm import generate

        system = ("Rewrite the user's underspecified question as a single fully-specified "
                  "question by filling in the most common real-world referent for the missing "
                  "detail. Reply with the rewritten question only, nothing else.")
        prompt = f"Question: {question}\nMissing detail identified: {clarifying}\nRewrite:"
        messages = [{"role": "system", "content": system}, {"role": "user", "content": prompt}]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        return generate(self.model, self.tokenizer, prompt=text, max_tokens=40, verbose=False).strip()


def _normalise(answer: str) -> str:
    a = answer.lower().strip().rstrip(".")
    a = re.sub(r"^(the|a|an|in|it is|it's|around|about|approximately)\s+", "", a)
    nums = re.findall(r"-?\d[\d,\.]*", a)
    if nums:
        return "num:" + nums[0].replace(",", "")
    a = re.sub(r"[^a-z0-9 ]", "", a)
    return " ".join(a.split()[:4])


def answer_entropy(answers: list) -> tuple:
    """Normalised Shannon entropy of the answer clusters, in [0, 1]."""
    clusters = Counter(_normalise(a) for a in answers)
    n = sum(clusters.values())
    if n <= 1:
        return 0.0, dict(clusters)
    H = -sum((c / n) * math.log(c / n) for c in clusters.values())
    H_norm = H / math.log(n)  # normalise by max possible entropy
    return H_norm, dict(clusters)
