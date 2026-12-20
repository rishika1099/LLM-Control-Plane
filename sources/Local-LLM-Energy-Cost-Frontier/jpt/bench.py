"""The measurement harness: one generation, fully instrumented.

Every configuration is measured for wall-clock throughput, peak memory, task
accuracy, and (when a power sampler is available) energy. The idle-baseline
protocol lives here because it is what makes an energy number trustworthy: the
machine is measured at rest immediately before and after each generation, and the
generation's energy is the integral above the interpolated baseline.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import mlx.core as mx

from .power import PowerSampler


@dataclass
class RunResult:
    prompt_tokens: int
    gen_tokens: int
    seconds: float
    tokens_per_second: float
    peak_memory_gb: float
    # Energy fields are populated only when a sampler was supplied.
    joules: float | None = None
    joules_per_token: float | None = None
    mean_watts: float | None = None
    idle_watts: float | None = None
    baseline_ok: bool | None = None
    extra: dict = field(default_factory=dict)


def _idle_watts(sampler: PowerSampler, seconds: float) -> float:
    sampler.start()
    time.sleep(seconds)
    joules, mean, _ = PowerSampler.integrate(sampler.stop())
    return mean


def generate_once(model, tokenizer, prompt_text: str, max_tokens: int, draft_model=None, num_draft_tokens: int = 4):
    """One generation via MLX, returning (text, prompt_tokens, gen_tokens)."""
    from mlx_lm import generate, stream_generate

    prompt_ids = tokenizer.encode(prompt_text)
    if draft_model is not None:
        pieces, gen = [], 0
        for response in stream_generate(
            model, tokenizer, prompt=prompt_text, max_tokens=max_tokens,
            draft_model=draft_model, num_draft_tokens=num_draft_tokens,
        ):
            pieces.append(response.text)
            gen += 1
        return "".join(pieces), len(prompt_ids), gen
    text = generate(model, tokenizer, prompt=prompt_text, max_tokens=max_tokens, verbose=False)
    gen_ids = tokenizer.encode(text)
    return text, len(prompt_ids), len(gen_ids)


def measure(
    model,
    tokenizer,
    prompt_text: str,
    max_tokens: int,
    sampler: PowerSampler | None = None,
    baseline_seconds: float = 1.5,
    baseline_tolerance: float = 0.25,
    draft_model=None,
    num_draft_tokens: int = 4,
) -> RunResult:
    mx.clear_cache()
    mx.reset_peak_memory()

    idle_before = _idle_watts(sampler, baseline_seconds) if sampler else None

    if sampler:
        sampler.start()
    began = time.time()
    text, prompt_tokens, gen_tokens = generate_once(
        model, tokenizer, prompt_text, max_tokens, draft_model, num_draft_tokens
    )
    elapsed = time.time() - began
    samples = sampler.stop() if sampler else []

    peak_gb = mx.get_peak_memory() / 1e9

    result = RunResult(
        prompt_tokens=prompt_tokens,
        gen_tokens=gen_tokens,
        seconds=round(elapsed, 4),
        tokens_per_second=round(gen_tokens / elapsed, 2) if elapsed else 0.0,
        peak_memory_gb=round(peak_gb, 3),
        extra={"chars": len(text)},
    )

    if sampler:
        idle_after = _idle_watts(sampler, baseline_seconds)
        run_joules, run_mean, span = PowerSampler.integrate(samples)
        idle = (idle_before + idle_after) / 2 if idle_before and idle_after else (idle_before or 0.0)
        # Energy attributable to the generation is the area above idle.
        active_joules = max(run_joules - idle * span, 0.0)
        drift = abs(idle_before - idle_after) / max(idle_before, 1e-6) if idle_before else 1.0
        result.joules = round(active_joules, 3)
        result.joules_per_token = round(active_joules / gen_tokens, 4) if gen_tokens else None
        result.mean_watts = round(run_mean, 2)
        result.idle_watts = round(idle, 2)
        result.baseline_ok = bool(drift <= baseline_tolerance)

    return result
