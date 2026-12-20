"""A small, fixed accuracy task so quality sits on the same axes as cost.

GSM8K-style grade-school arithmetic word problems: the answer is a single integer,
so scoring is exact and needs no judge. A fixed, seeded subset is used so every
configuration is graded on identical problems and the accuracy differences are
attributable to the configuration, not to sampling different questions.
"""
from __future__ import annotations

import re

from .util import seed as _seed

PROMPT_TEMPLATE = (
    "Solve the problem. Show brief reasoning, then end with a line 'Answer: <integer>'.\n\n"
    "Problem: {q}\n"
)

# A compact hand-checked set, so the repo needs no dataset download to grade.
PROBLEMS = [
    ("A store sells pens at 3 for $2. How many dollars for 18 pens?", 12),
    ("Sara has 5 boxes with 12 apples each. She gives away 17 apples. How many are left?", 43),
    ("A train travels 60 miles per hour for 2.5 hours. How many miles?", 150),
    ("Tom reads 20 pages a day. How many pages in 3 weeks?", 420),
    ("A rectangle is 8 by 5. What is its area?", 40),
    ("There are 24 students. Each needs 3 pencils. Pencils come in packs of 8. How many packs?", 9),
    ("A phone costs $600 with 20% off. What is the sale price in dollars?", 480),
    ("Ann saves $15 a week. How many dollars after 12 weeks?", 180),
    ("A recipe needs 3 eggs per cake. How many eggs for 7 cakes?", 21),
    ("A tank holds 200 liters and drains 8 liters a minute. Minutes to empty?", 25),
    ("Five friends split a $95 bill equally. How many dollars each?", 19),
    ("A book has 320 pages. Jim read 3/4. How many pages left?", 80),
    ("A car uses 6 liters per 100 km. How many liters for 250 km?", 15),
    ("There are 3 red and 5 blue marbles per bag, 6 bags. How many marbles total?", 48),
    ("A worker earns $18 an hour for 40 hours. How many dollars?", 720),
    ("A garden is 12 meters long and twice as wide. What is its area in square meters?", 288),
    ("A pizza has 8 slices. Four people eat 3 each but run out. How many slices short?", 4),
    ("A bus holds 44 people. How many buses for 300 people?", 7),
    ("A shirt was $40, now $30. What percent discount?", 25),
    ("A clock loses 2 minutes an hour. How many minutes lost in a day?", 48),
]


def problems(limit: int | None = None) -> list:
    items = list(PROBLEMS)
    if limit:
        items = items[:limit]
    return items


def extract_answer(text: str) -> int | None:
    m = re.findall(r"[Aa]nswer:\s*\$?(-?\d[\d,]*)", text)
    if m:
        return int(m[-1].replace(",", ""))
    nums = re.findall(r"-?\d[\d,]*", text)
    return int(nums[-1].replace(",", "")) if nums else None


def grade(text: str, gold: int) -> bool:
    return extract_answer(text) == gold
