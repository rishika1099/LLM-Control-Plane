# Budget-Aware Planning

Compare agent architectures at matched cost, not matched accuracy. Almost every
published agent comparison reports success rate and leaves cost off the axis, which
hides that the winning architecture often paid many times more compute for its extra
points. This gives every architecture the same task, records both success and tokens
spent, and puts cost on the x-axis, where the ranking changes.

## The architectures

Four ways to spend compute on the same multi-step arithmetic problems (exact-match
integer answers, so no judge):

- **direct**: one call, answer only (cheapest)
- **cot**: one call, chain-of-thought then answer
- **self-consistency**: k independent CoT samples, majority vote (k times the cost)
- **plan-execute**: one call to lay out the steps, one to execute them

## Result

| Architecture | Accuracy | Tokens / problem | Success per 1k tokens |
|---|---|---|---|
| self-consistency | 81% | 1107 | 0.73 |
| plan-execute | 69% | 349 | 1.97 |
| cot | 44% | 235 | 1.86 |
| direct | 12% | 68 | 1.85 |

**The two rankings disagree.** self-consistency has the highest accuracy (81%) but the **worst**
efficiency (0.73 success/1k tokens), because it buys those points by sampling
many times. plan-execute has the best efficiency (1.97) at 3.2x lower cost than
self-consistency, giving up only 12 accuracy points.

So which architecture is "best" is a question about budget, not capability. A
matched-accuracy comparison would crown self-consistency and never show that at a fixed
token budget it is the worst use of compute. That reversal is only visible with cost on
the axis, which is exactly what most agent comparisons omit.

## Running it

```bash
pip install -r requirements.txt
python3 run_planner.py
python3 -m http.server 8949 --directory dashboard
```

## Layout

```
run_planner.py            run every architecture on every problem, measure cost + success
planner/
  tasks.py                the multi-step arithmetic suite (exact-match answers)
  architectures.py        direct / cot / self-consistency / plan-execute, with token accounting
  config.py               model id, seeding
dashboard/                self-contained, no build step, no CDN
```
