"""The Universal Declaration of Human Rights, in every language NLTK ships it in.

This is the point of using it: the document is the same document everywhere. Comparing token
counts across languages only means something if the content is held fixed, and a parallel
corpus is the only way to do that honestly.
"""
from __future__ import annotations

import re
import unicodedata

import nltk
from nltk.corpus import udhr2

# Scripts are assigned from the characters actually present, not from an assumed mapping
# between language and writing system, which is wrong often enough to matter.
SCRIPT_HINTS = [
    ("LATIN", "Latin"), ("CYRILLIC", "Cyrillic"), ("GREEK", "Greek"), ("ARABIC", "Arabic"),
    ("HEBREW", "Hebrew"), ("DEVANAGARI", "Devanagari"), ("BENGALI", "Bengali"),
    ("TAMIL", "Tamil"), ("TELUGU", "Telugu"), ("THAI", "Thai"), ("LAO", "Lao"),
    ("MYANMAR", "Myanmar"), ("KHMER", "Khmer"), ("ETHIOPIC", "Ethiopic"),
    ("HANGUL", "Hangul"), ("CJK", "CJK"), ("HIRAGANA", "Japanese"), ("KATAKANA", "Japanese"),
    ("ARMENIAN", "Armenian"), ("GEORGIAN", "Georgian"), ("SINHALA", "Sinhala"),
    ("GUJARATI", "Gujarati"), ("GURMUKHI", "Gurmukhi"), ("KANNADA", "Kannada"),
    ("MALAYALAM", "Malayalam"), ("ORIYA", "Oriya"), ("TIBETAN", "Tibetan"),
]


def ensure():
    try:
        udhr2.fileids()
    except LookupError:
        nltk.download("udhr2", quiet=True)


def dominant_script(text):
    counts = {}
    for ch in text:
        if not ch.isalpha():
            continue
        try:
            name = unicodedata.name(ch)
        except ValueError:
            continue
        for key, label in SCRIPT_HINTS:
            if key in name:
                counts[label] = counts.get(label, 0) + 1
                break
    return max(counts, key=counts.get) if counts else "Unknown"


def load(min_chars=4000, max_chars=60000):
    """Every translation long enough to be a real rendering of the document.

    Short files are partial translations or stubs; including them would make a language look
    cheap for the wrong reason.
    """
    ensure()
    out = {}
    for fid in udhr2.fileids():
        try:
            text = udhr2.raw(fid)
        except Exception:
            continue
        text = re.sub(r"\s+", " ", text).strip()
        if not (min_chars <= len(text) <= max_chars):
            continue
        out[fid.replace(".txt", "")] = {"text": text, "chars": len(text),
                                        "script": dominant_script(text)}
    return out
