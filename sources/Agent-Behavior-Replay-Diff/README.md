# Agent Record & Replay

The CI layer that tool-using agents do not yet have. When you change an agent's
model or prompt, the usual way to see what happened is to run it again and eyeball
the output. This records a run as a deterministic trace and replays it under the
change, producing a *behavioural diff*: which step diverged, how far the divergence
propagated, and, kept separate on purpose, whether the final outcome survived.

## Why the outcome is judged separately from the path

The central design decision is that two runs reaching the same answer by different
routes is **not** a regression. A model that reorders two independent lookups, or
paraphrases its final answer, has changed its path but not its behaviour in any way a
user cares about. So the diff reports path divergence and outcome equivalence as two
different things, and only a changed *outcome* is a regression.

## Replay and re-anchoring

Replay serves recorded tool results when a call matches the recording, so the
environment cannot move underneath the comparison. Tool results are content-addressed
so an identical return is recognised for free. The hard part is that once two runs
diverge, replay becomes undefined, the new run asks for a result the recording never
captured, so replay re-anchors: a call whose (tool, arguments) fuzzy-matches a
recorded one is served the recording; a call that does not match is logged as the
divergence point and run live from there. The diff is explicit about how many calls
were served from the recording versus live, so you know how far to trust it.

## The three studies

| Study | Verdict | First divergence | Propagation | Outcome |
|---|---|---|---|---|
| reproduction | identical | none | 0 | identical |
| model_swap | same outcome, different path | step 0 | 5 | identical |
| regression | diverged | step 1 | 3 | changed |

- **Reproduction** replays the baseline policy against its own recording: identical,
  as it must be, and the baseline every other comparison is measured against.
- **Model swap** replays a policy that reorders the two lookups. The path diverges at
  step 0 and stays divergent, but the answer is the same number, so the verdict is
  *same outcome, different path*, not a regression.
- **Regression** replays a policy that skips a lookup and guesses. It diverges at step
  1, and this time the outcome changes ('Mount Everest is 8519 metres taller than the Eiffel Tower.' becomes
  'About 8549 metres taller.'), so it is a true regression.

## The reproduction baseline

At temperature zero, a local model reproduces its own recorded path exactly:
**1.00** over 5 replays with `local:Qwen2.5-1.5B-Instruct-4bit`. That number is
the baseline: any divergence in a real study is then attributable to the change under
test rather than to sampling noise. On a sampled (non-greedy) model this rate is
below one, and knowing it is the prerequisite for reading any diff.

## Running it

```bash
python3 run_replay.py           # the scripted studies, fully offline and deterministic
python3 run_replay.py --live    # add a local-MLX reproduction-rate study
python3 -m http.server 8938 --directory dashboard
```

## Layout

```
run_replay.py             record a baseline, replay under changes, diff
replay/
  trace.py                the recordable, content-addressed trace format
  agent.py                a small tool-using agent and a deterministic mock world
  backend.py              scripted and local-MLX model backends
  diff.py                 the replay harness, re-anchoring, and the behavioural diff
dashboard/                self-contained, no build step, no CDN
```
