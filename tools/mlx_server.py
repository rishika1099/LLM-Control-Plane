"""Start mlx_lm.server with working random sampling.

Needs mlx_lm, so it is a tool for the Mac track and not part of the
standard-library pipeline. In mlx_lm 0.31.3 the compiled sampler keeps the
random state of the thread that imported it, while the server generates on
another thread. Every sample at temperature 0.7 then comes out identical,
which makes any model look unanimous. An uncompiled sampler reads the
current state. The calibration numbers depend on this launcher.

    python3 tools/mlx_server.py --host 127.0.0.1 --port 8080
"""
import mlx.core as mx
from mlx_lm import sample_utils, server

sample_utils.categorical_sampling = (
    lambda logits, temp: mx.random.categorical(logits * (1 / temp)))

if __name__ == "__main__":
    server.main()
