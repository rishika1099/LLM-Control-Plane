"""Backend abstraction + analytical performance model for LLM inference profiling.

The simulated backend models a 7B decoder-only transformer served on an A100-class
GPU. Prefill is compute-bound; decode is memory-bandwidth-bound (weights + KV cache
must be streamed per token). Quantization shrinks the weight stream and speeds up
decode more than prefill, which matches what vLLM/TGI users see in practice.
"""

from dataclasses import dataclass, field
import random


@dataclass
class GenConfig:
    precision: str = "fp16"        # fp16 | int8 | int4
    batch_size: int = 1
    context_len: int = 2048        # prompt tokens
    gen_tokens: int = 256
    kv_cache: bool = True


@dataclass
class RequestProfile:
    ttft_ms: float
    itl_ms: float                  # mean inter-token latency
    prefill_ms: float
    decode_ms: float
    tokens_per_s: float            # aggregate across the batch
    memory_gb: float
    itl_trace: list = field(default_factory=list)


# 7B model constants
LAYERS = 32
HIDDEN = 4096
KV_HEADS = 8
HEAD_DIM = 128
PARAMS_B = 7.0

BYTES = {"fp16": 2.0, "int8": 1.0, "int4": 0.5}
# Effective compute speedup for prefill (kernel overheads eat some of the win)
PREFILL_SPEEDUP = {"fp16": 1.0, "int8": 1.25, "int4": 1.35}
GPU_BW_GBS = 1550.0        # effective HBM bandwidth
GPU_TFLOPS = 240.0         # effective fp16 tensor throughput
KV_BYTES_PER_TOKEN = 2 * LAYERS * KV_HEADS * HEAD_DIM * 2  # K+V, fp16 cache


class Backend:
    def measure(self, cfg: GenConfig) -> RequestProfile:
        raise NotImplementedError


class SimulatedBackend(Backend):
    def __init__(self, seed: int = 7):
        self.rng = random.Random(seed)

    def _weights_gb(self, precision: str) -> float:
        return PARAMS_B * BYTES[precision]

    def _kv_gb(self, tokens: int, batch: int) -> float:
        return tokens * batch * KV_BYTES_PER_TOKEN / 1e9

    def _prefill_ms(self, cfg: GenConfig) -> float:
        # 2 * params flops per token, batched prefill is compute-bound
        flops = 2 * PARAMS_B * 1e9 * cfg.context_len * cfg.batch_size
        t = flops / (GPU_TFLOPS * 1e12) * 1000 / PREFILL_SPEEDUP[cfg.precision]
        # attention cost grows quadratically and starts to matter at long context
        attn = (cfg.context_len / 8192) ** 2 * 45.0 * cfg.batch_size
        return (t + attn + 8.0) * self.rng.uniform(0.97, 1.03)

    def _itl_ms(self, cfg: GenConfig, pos: int) -> float:
        # decode streams weights once per step (shared across batch) + each
        # sequence's KV cache; batching amortizes the weight read
        weight_bytes = self._weights_gb(cfg.precision) * 1e9
        kv_bytes = (cfg.context_len + pos) * cfg.batch_size * KV_BYTES_PER_TOKEN
        t = (weight_bytes + kv_bytes) / (GPU_BW_GBS * 1e9) * 1000
        t += 2.2  # kernel launch / sampling / scheduler overhead per step
        return t * self.rng.uniform(0.96, 1.05)

    def measure(self, cfg: GenConfig) -> RequestProfile:
        prefill = self._prefill_ms(cfg)
        itl_trace = []
        if cfg.kv_cache:
            for pos in range(cfg.gen_tokens):
                itl_trace.append(self._itl_ms(cfg, pos))
        else:
            # no KV cache: every step re-runs prefill over the growing sequence
            for pos in range(cfg.gen_tokens):
                grown = GenConfig(cfg.precision, cfg.batch_size,
                                  cfg.context_len + pos, 1, True)
                itl_trace.append(self._prefill_ms(grown))
        decode = sum(itl_trace)
        total_s = (prefill + decode) / 1000
        mem = (self._weights_gb(cfg.precision)
               + self._kv_gb(cfg.context_len + cfg.gen_tokens, cfg.batch_size)
               + 1.6)  # activations + fragmentation headroom
        return RequestProfile(
            ttft_ms=prefill + itl_trace[0],
            itl_ms=decode / max(1, len(itl_trace)),
            prefill_ms=prefill,
            decode_ms=decode,
            tokens_per_s=cfg.gen_tokens * cfg.batch_size / total_s,
            memory_gb=mem,
            itl_trace=itl_trace,
        )


# Quality proxy: accuracy per task slice and precision. INT8 is nearly lossless,
# INT4 loses most on math and code, consistent with published quant evals.
QUALITY = {
    "fp16": {"general_qa": 0.712, "math": 0.418, "code": 0.365, "extraction": 0.842},
    "int8": {"general_qa": 0.708, "math": 0.409, "code": 0.358, "extraction": 0.839},
    "int4": {"general_qa": 0.691, "math": 0.377, "code": 0.331, "extraction": 0.828},
}


class HTTPBackend(Backend):
    """Profile a real OpenAI-compatible endpoint (vLLM, TGI, Ollama, llama.cpp).

    Streams a completion and derives TTFT/ITL from chunk arrival timestamps.
    Left as a stub so the experiment suite has no network dependency; the
    interface is identical to SimulatedBackend.
    """

    def __init__(self, base_url: str, model: str, api_key: str = ""):
        self.base_url, self.model, self.api_key = base_url, model, api_key

    def measure(self, cfg: GenConfig) -> RequestProfile:
        raise NotImplementedError(
            "Point this at a live server: stream /v1/completions, record chunk "
            "timestamps, and fill the same RequestProfile fields.")
