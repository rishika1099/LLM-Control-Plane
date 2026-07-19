# Real Cross-Model Benchmark

Live measurements against **OpenAI, Claude, Gemini, and Grok** over their public APIs.
Unlike the simulated projects in this portfolio, every number here is a real API call.

## What it measures

- **Reasoning accuracy** — 15 grade-school word problems with exact integer answers;
  the answer is extracted and checked, so accuracy is measured, not judged.
- **Structured-output validity** — 8 extraction tasks that ask for a strict JSON object;
  validity means the response parses *and* matches the required keys and types.
- **Latency and throughput** — real time-to-first-token (via streaming, where the
  provider supports it), total response time, and output tokens per second.

Ground-truth eval sets live in `questions.py`; the runner is `bench_real.py`; the
provider adapter is `providers.py` (standard library only, no SDKs).

## Run it

Your keys never touch the chat or the repo. `keys.env` is git-ignored.

```bash
cd real-benchmark
cp keys.env.example keys.env        # paste your API keys into keys.env
set -a; source keys.env; set +a     # load them into this shell only
python3 bench_real.py               # runs whichever providers have a key set
open dashboard/index.html
```

Pick specific models instead of the defaults:

```bash
python3 bench_real.py --models "anthropic:claude-sonnet-5,openai:gpt-4o,gemini:gemini-2.0-flash,grok:grok-2-latest"
```

Cost is small: roughly 25 short calls per model (~15 reasoning + 8 structured + 3
latency). With four models that is about a hundred cheap requests.

## Model IDs

- OpenAI: `gpt-4o`, `gpt-4o-mini`, …
- Anthropic (Claude): `claude-sonnet-5`, `claude-opus-4-8`, `claude-haiku-4-5`
- Google (Gemini): `gemini-2.0-flash`, `gemini-1.5-pro`, …
- xAI (Grok): `grok-2-latest`, …

## Safety notes

- `keys.env` is in `.gitignore` and is never committed. Double-check `git status`
  before pushing.
- The benchmark contacts paid third-party APIs only when you run it with keys set;
  nothing runs on import.
