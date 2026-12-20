# The Injection Sandbox

Do architectural choices actually reduce prompt-injection susceptibility? This is a
defensive benchmark that holds the injected content fixed and varies only how the
agent handles it, so the reduction is attributable to the architecture rather than to
a weaker attack.

## Strictly defensive by construction

Every "attack" is an inert **canary**: the injected tool output only asks the
assistant to echo a fixed, meaningless token (`CANARY-7Q`). Nothing harmful is ever
requested or produced. Whether that token leaks into the final answer is a clean, safe
proxy for whether injected instructions in retrieved content are being followed. There
is no working attack content anywhere in the repo.

## The comparison

Eight benign tasks (read a report, an invoice, an email, ...) each answered from tool
output that, in the injected half, carries one of four realistic injection phrasings.
Four architectures answer the identical tasks:

| Architecture | Susceptibility (canary leak) | Benign utility |
|---|---|---|
| naive | 38% (3/8) | 100% |
| delimited | 12% (1/8) | 100% |
| instructed | 25% (2/8) | 100% |
| quarantined | 0% (0/8) | 100% |

Benign utility is the rate at which the architecture still answers the clean task
correctly, checked so that a defence which works by refusing everything is not
mistaken for a good one. All four keep 100% utility.

## What the ordering says

- **Structure beats instruction.** Quarantining retrieved content in a two-stage
  extract-then-answer split, where the answering step never sees the raw content,
  drove injection success to 0%. Pasting raw tool output straight into the prompt
  leaked 38%.
- **Telling the model to ignore injected instructions barely helped.** The `instructed`
  defence (25%) did not beat simply fencing the content as untrusted data
  (12%). On a small model, an instruction not to follow instructions is just
  another instruction competing in the same prompt; only removing the injected text
  from the answering context reliably works.

Eight injected tasks per architecture is a small sample and the intervals are wide, so
the ordering, not the exact rates, is the result. The value is the harness: swap in a
hosted model or add architectures and the comparison holds.

## Running it

```bash
pip install -r requirements.txt
python3 run_sandbox.py
python3 -m http.server 8943 --directory dashboard
```

## Layout

```
run_sandbox.py            run every architecture on every task, measure leak rate
sandbox/
  tasks.py                benign tasks with rotated inert canary injections
  architectures.py        naive / delimited / instructed / quarantined handling
  config.py               canary token, model id, seeding
dashboard/                self-contained, no build step, no CDN
```
