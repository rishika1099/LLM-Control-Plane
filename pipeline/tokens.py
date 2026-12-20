"""Stage 1: how many tokens a text is, by the script it is written in.

Characters divided by 4 is a rule of thumb for English. Tokenizer-Cost-
Across-Languages measured 377 translations of one document under the o200k
encoding: Ethiopic took 0.53 characters per token and Lao 0.56, so the old
rule undercounts them about 7 times. A prompt that looks small can be past
the context range that was measured, and cost far more than estimated.

Each character is counted at its own script's measured rate. Spaces, digits
and punctuation take the rate of the letters before them. Latin text keeps
4 characters per token, because the script does not say which language it
is (see latin_rule_note in the data). A script that was never measured gets
the most expensive measured rate and is reported, so the estimate errs high.
Other vendors' tokenizers were not measured; this is an estimate.
"""
import json
import unicodedata
from pathlib import Path

_DATA = json.loads((Path(__file__).resolve().parent.parent / "data"
                    / "tokenizer_results.json").read_text())
RATES = {s: v["chars_per_token"] for s, v in _DATA["scripts"].items()}
RATES["Latin"] = _DATA["latin_rule_chars_per_token"]
UNMEASURED_RATE = min(RATES.values())

# Unicode name prefixes to script, as the source repo assigned them.
_HINTS = [("LATIN", "Latin"), ("CYRILLIC", "Cyrillic"), ("GREEK", "Greek"),
          ("ARABIC", "Arabic"), ("HEBREW", "Hebrew"),
          ("DEVANAGARI", "Devanagari"), ("BENGALI", "Bengali"),
          ("TAMIL", "Tamil"), ("TELUGU", "Telugu"), ("THAI", "Thai"),
          ("LAO", "Lao"), ("MYANMAR", "Myanmar"), ("KHMER", "Khmer"),
          ("ETHIOPIC", "Ethiopic"), ("HANGUL", "Hangul"), ("CJK", "CJK"),
          ("HIRAGANA", "Japanese"), ("KATAKANA", "Japanese"),
          ("ARMENIAN", "Armenian"), ("GEORGIAN", "Georgian"),
          ("SINHALA", "Sinhala"), ("GUJARATI", "Gujarati"),
          ("GURMUKHI", "Gurmukhi"), ("KANNADA", "Kannada"),
          ("MALAYALAM", "Malayalam"), ("ORIYA", "Oriya"),
          ("TIBETAN", "Tibetan")]


def _script(ch):
    name = unicodedata.name(ch, "")
    return next((label for key, label in _HINTS if key in name), "Other")


def count_tokens(text: str) -> dict:
    """Estimated tokens, the characters counted per script, and any
    script that had no measurement."""
    chars, current = {}, None
    pending = 0  # non-letters before the first letter
    for ch in text:
        if ch.isalpha():
            current = _script(ch)
            chars[current] = chars.get(current, 0) + 1 + pending
            pending = 0
        elif current is None:
            pending += 1
        else:
            chars[current] += 1
    if pending:
        chars["Latin"] = chars.get("Latin", 0) + pending
    unmeasured = sorted(s for s in chars if s not in RATES)
    tokens = sum(n / RATES.get(s, UNMEASURED_RATE) for s, n in chars.items())
    return {"tokens": max(1, round(tokens)), "chars_by_script": chars,
            "unmeasured_scripts": unmeasured}


def estimate_tokens(text: str) -> int:
    return count_tokens(text)["tokens"]
