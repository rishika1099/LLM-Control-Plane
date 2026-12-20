"""Four agent architectures that spend different amounts of compute per problem.

The point is not which is most accurate but which is most accurate per token, so each
records the tokens it spent as well as whether it succeeded.

  direct         one call, answer only. Cheapest.
  cot            one call, chain-of-thought reasoning then answer. Middle cost.
  self_consist   k independent CoT samples, majority vote. k times the cost.
  plan_execute   one call to lay out the steps, one call to execute them. Two calls.
"""
from __future__ import annotations

import re
from collections import Counter

from .config import LOCAL_MODEL


class Backend:
    def __init__(self, model_id: str = LOCAL_MODEL, max_tokens: int = 300):
        from mlx_lm import load

        self.model, self.tokenizer = load(model_id)
        self.max_tokens = max_tokens

    def generate(self, system: str, user: str, temperature: float = 0.0, max_tokens=None) -> tuple:
        from mlx_lm import generate
        from mlx_lm.sample_utils import make_sampler

        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        text = self.tokenizer.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        prompt_tokens = len(self.tokenizer.encode(text))
        sampler = make_sampler(temp=temperature) if temperature > 0 else None
        out = generate(self.model, self.tokenizer, prompt=text,
                       max_tokens=max_tokens or self.max_tokens, verbose=False,
                       **({"sampler": sampler} if sampler else {}))
        gen_tokens = len(self.tokenizer.encode(out))
        return out.strip(), prompt_tokens + gen_tokens


DIRECT_SYS = "You are a careful problem solver. Give only the final integer answer on a line 'Answer: <n>'."
COT_SYS = "You are a careful problem solver. Think step by step, then end with a line 'Answer: <n>'."


def extract(text: str):
    m = re.findall(r"[Aa]nswer:\s*\$?(-?\d[\d,]*)", text)
    if m:
        return int(m[-1].replace(",", ""))
    nums = re.findall(r"-?\d[\d,]*", text)
    return int(nums[-1].replace(",", "")) if nums else None


def direct(backend, question):
    out, tokens = backend.generate(DIRECT_SYS, f"Problem: {question}", max_tokens=40)
    return extract(out), tokens


def cot(backend, question):
    out, tokens = backend.generate(COT_SYS, f"Problem: {question}")
    return extract(out), tokens


def self_consist(backend, question, k=5):
    answers, total = [], 0
    for i in range(k):
        out, tokens = backend.generate(COT_SYS, f"Problem: {question}", temperature=0.7)
        total += tokens
        a = extract(out)
        if a is not None:
            answers.append(a)
    if not answers:
        return None, total
    return Counter(answers).most_common(1)[0][0], total


def plan_execute(backend, question):
    plan, t1 = backend.generate(
        "You are a planner. List the numbered arithmetic steps to solve the problem. Do not compute the final answer yet.",
        f"Problem: {question}", max_tokens=180)
    ans, t2 = backend.generate(
        COT_SYS, f"Problem: {question}\n\nPlan:\n{plan}\n\nNow execute the plan and give the answer.")
    return extract(ans), t1 + t2


ARCHITECTURES = {
    "direct": direct,
    "cot": cot,
    "self-consistency": self_consist,
    "plan-execute": plan_execute,
}
