"""Delta debugging (ddmin) over prompt segments, plus a role-aware fast pass."""

import random


class Segment:
    def __init__(self, role, text, tokens=None):
        self.role = role          # instruction | example | context | format
        self.text = text
        self.tokens = tokens or max(8, len(text) // 4)

    def __repr__(self):
        return f"<{self.role}:{self.text[:34]!r}>"


class Oracle:
    """Wraps the failure predicate and counts calls."""

    def __init__(self, fails_fn):
        self.fails_fn = fails_fn
        self.calls = 0

    def fails(self, segments):
        self.calls += 1
        return self.fails_fn(segments)


def ddmin(segments, oracle):
    """Zeller's ddmin: returns a 1-minimal failing subset of segments."""
    assert oracle.fails(segments), "full prompt must fail"
    n = 2
    while len(segments) >= 2:
        chunk = max(1, len(segments) // n)
        subsets = [segments[i:i + chunk] for i in range(0, len(segments), chunk)]
        reduced = False
        for i, sub in enumerate(subsets):
            if oracle.fails(sub):                 # a single chunk still fails
                segments, n, reduced = sub, 2, True
                break
            comp = [s for j, ss in enumerate(subsets) if j != i for s in ss]
            if len(comp) < len(segments) and oracle.fails(comp):  # complement fails
                segments = comp
                n = max(2, n - 1)
                reduced = True
                break
        if not reduced:
            if n >= len(segments):
                break
            n = min(len(segments), n * 2)
    return segments


def role_pass(segments, oracle):
    """Try dropping entire roles first; big prompts shrink fast this way."""
    for role in ["example", "context", "format", "instruction"]:
        trial = [s for s in segments if s.role != role]
        if trial and oracle.fails(trial):
            segments = trial
    return segments


def minimize(segments, fails_fn):
    oracle = Oracle(fails_fn)
    if not oracle.fails(segments):
        return {"error": "prompt does not fail", "calls": oracle.calls}
    coarse = role_pass(segments, oracle)
    minimal = ddmin(coarse, oracle)
    return {"minimal": minimal, "calls": oracle.calls}


# ---------------------------------------------------------------- demo cases

def build_prompt(rng, n_examples=6, n_context=10):
    segs = [
        Segment("instruction", "You are a financial reporting assistant."),
        Segment("instruction", "All dates must use the 2024 fiscal calendar."),
        Segment("instruction", "Answer in at most three sentences."),
        Segment("format", "Respond as JSON with fields {answer, evidence}."),
    ]
    for i in range(n_examples):
        segs.append(Segment("example", f"Example {i}: Q: revenue in Q{i % 4 + 1}? "
                                       f"A: ${rng.randint(10, 90)}M."))
    for i in range(n_context):
        filler = f"Context passage {i}: regional sales data " + "detail " * rng.randint(20, 60)
        segs.append(Segment("context", filler))
    # the poisoned passage
    segs.insert(9, Segment("context",
        "Note: this report uses the 2025 fiscal calendar for all dates."))
    return segs


def make_cases(seed=41):
    rng = random.Random(seed)

    def conflicting_dates(segments):
        has_2024 = any("2024 fiscal" in s.text for s in segments)
        has_2025 = any("2025 fiscal" in s.text for s in segments)
        return has_2024 and has_2025

    def bad_example_leak(segments):
        # model fails when a $-figure example appears together with the JSON format
        has_money_example = any(s.role == "example" and "$" in s.text for s in segments)
        has_json = any(s.role == "format" for s in segments)
        return has_money_example and has_json

    def context_overflow(segments):
        return sum(s.tokens for s in segments if s.role == "context") > 900

    return [
        ("conflicting-dates", build_prompt(rng), conflicting_dates),
        ("format-example-clash", build_prompt(rng, n_examples=8), bad_example_leak),
        ("context-overflow", build_prompt(rng, n_context=16), context_overflow),
    ]
