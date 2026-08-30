import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS = os.path.join(ROOT, "results")
DASHBOARD = os.path.join(ROOT, "dashboard")

# Three real tokenizer generations, oldest first.
ENCODINGS = {
    "p50k (GPT-3 era)": "p50k_base",
    "cl100k (GPT-3.5/4)": "cl100k_base",
    "o200k (GPT-4o era)": "o200k_base",
}

CONTEXT_WINDOW = 128000
PRICE_PER_MTOK = 2.50      # a representative published input price, in dollars
