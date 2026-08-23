"""A suite of multi-step reasoning tasks with exact-match answers.

Grade-school arithmetic word problems: each has a single integer answer, so scoring is
exact and needs no judge, and each takes a few reasoning steps, so architectures that
spend more tokens on reasoning can actually earn their cost. A fixed, seeded set means
every architecture is measured on identical problems, and the differences are
attributable to the architecture and its budget, not to which questions it drew.
"""
from __future__ import annotations

PROBLEMS = [
    ("A shop sells notebooks at 3 for $7. How many dollars for 12 notebooks?", 28),
    ("Maria has 4 shelves with 15 books each. She removes 22 books. How many remain?", 38),
    ("A cyclist rides 18 km/h for 2.5 hours, then 12 km/h for 1 hour. Total km?", 57),
    ("A tank holds 240 litres and fills at 8 litres/min but leaks 2 litres/min. Minutes to fill?", 40),
    ("Tickets cost $12 each, or $50 for a group of 5. A class of 23 buys the cheapest way. Dollars?", 236),
    ("A recipe needs 3 eggs per batch. How many eggs for 9 batches minus 4 eggs already used?", 23),
    ("A rectangle is 14 by 9. A square of side 6 is cut out. Remaining area?", 90),
    ("A worker earns $16/hour for 38 hours plus $24/hour for 5 overtime hours. Total dollars?", 728),
    ("A bus seats 42. A school of 275 students needs buses. How many buses?", 7),
    ("A jar has 120 marbles: 1/4 red, 1/3 blue, rest green. How many green?", 50),
    ("A phone is $540 after a 10% discount. What was the original price in dollars?", 600),
    ("Sam saves $18/week for 6 weeks, then spends $40. How many dollars left?", 68),
    ("A garden path is 3 m wide around a 10 by 8 lawn. Area of the path in square metres?", 132),
    ("A book has 360 pages. Ana reads 40 pages/day for 5 days, then 60/day. Days to finish?", 8),
    ("Three friends split a $138 bill; one pays double the other two each. What does the big payer pay?", 69),
    ("A factory makes 250 widgets/hour with 8% defective. How many good widgets in 4 hours?", 920),
]


def problems(limit=None):
    return PROBLEMS[:limit] if limit else PROBLEMS
