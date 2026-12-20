"""Ground-truth eval sets for the real cross-model benchmark.

Everything here has a verifiable answer so accuracy is measured, not judged.
"""

# Grade-school word problems with exact integer answers.
REASONING = [
    ("A store sells pens at $3 each. Maria buys 7 pens and pays with a $50 bill. "
     "How much change does she get? Answer with only the number.", 29),
    ("A train travels 60 mph for 2.5 hours. How many miles does it cover? "
     "Answer with only the number.", 150),
    ("There are 24 students in a class. One third of them leave. How many remain? "
     "Answer with only the number.", 16),
    ("Tom has 45 apples, gives away 18, then buys 12 more. How many apples now? "
     "Answer with only the number.", 39),
    ("A book has 300 pages. Sara reads 25 pages per day for 8 days. How many pages "
     "are left? Answer with only the number.", 100),
    ("A shirt costs $40 and is 25% off. What is the sale price? Answer with only the number.", 30),
    ("Three friends split a $96 bill equally. How much does each pay? "
     "Answer with only the number.", 32),
    ("A car uses 4 gallons of fuel per 100 miles. How many gallons for 250 miles? "
     "Answer with only the number.", 10),
    ("Lisa earns $15 per hour, works 6 hours, and gets a $20 bonus. What are her total "
     "earnings? Answer with only the number.", 110),
    ("A tank holds 500 liters and is 60% full. How many liters are in it? "
     "Answer with only the number.", 300),
    ("A pizza is cut into 8 slices. Three people eat 2 slices each. How many slices are "
     "left? Answer with only the number.", 2),
    ("What is the sum of the first 10 positive integers? Answer with only the number.", 55),
    ("A farmer has 5 boxes with 12 apples each. He sells 27 apples. How many are left? "
     "Answer with only the number.", 33),
    ("A rectangle is 8 cm by 5 cm. What is its perimeter in cm? Answer with only the number.", 26),
    ("If a number tripled and then increased by 7 equals 34, what is the number? "
     "Answer with only the number.", 9),
]

# Structured-extraction tasks. Each asks for a strict JSON object with known keys
# and types; validity = parses AND has all required keys AND types match.
STRUCTURED = [
    {"prompt": "Extract this as a JSON object with keys name (string), age (number), "
               "city (string). Respond with ONLY the JSON, no markdown, no prose. "
               "Text: John Smith is 34 years old and lives in Boston.",
     "required": {"name": str, "age": (int, float), "city": str}},
    {"prompt": "Extract as JSON with keys product (string), price (number), "
               "in_stock (boolean). Respond with ONLY the JSON. "
               "Text: The Widget Pro costs $49.99 and is currently in stock.",
     "required": {"product": str, "price": (int, float), "in_stock": bool}},
    {"prompt": "Extract as JSON with keys title (string), year (number), "
               "rating (number). Respond with ONLY the JSON. "
               "Text: The film Inception was released in 2010 and scored 8.8.",
     "required": {"title": str, "year": (int, float), "rating": (int, float)}},
    {"prompt": "Extract as JSON with keys city (string), high (number), low (number), "
               "unit (string). Respond with ONLY the JSON. "
               "Text: In Denver the high was 72F and the low was 48F.",
     "required": {"city": str, "high": (int, float), "low": (int, float), "unit": str}},
    {"prompt": "Extract as JSON with keys company (string), employees (number), "
               "founded (number). Respond with ONLY the JSON. "
               "Text: Acme Corp was founded in 1998 and has 1200 employees.",
     "required": {"company": str, "employees": (int, float), "founded": (int, float)}},
    {"prompt": "Extract as JSON with keys dish (string), calories (number), "
               "vegetarian (boolean). Respond with ONLY the JSON. "
               "Text: The veggie bowl has 540 calories and is vegetarian.",
     "required": {"dish": str, "calories": (int, float), "vegetarian": bool}},
    {"prompt": "Extract as JSON with keys author (string), pages (number), "
               "genre (string). Respond with ONLY the JSON. "
               "Text: Dune, by Frank Herbert, is a 412-page science fiction novel.",
     "required": {"author": str, "pages": (int, float), "genre": str}},
    {"prompt": "Extract as JSON with keys team (string), wins (number), losses (number). "
               "Respond with ONLY the JSON. "
               "Text: The Rangers finished the season with 45 wins and 37 losses.",
     "required": {"team": str, "wins": (int, float), "losses": (int, float)}},
]

# Prompts used only for latency / throughput measurement.
LATENCY = [
    "Write two sentences about why the sky is blue.",
    "List three benefits of regular exercise.",
    "Explain what a hash table is in about three sentences.",
]
