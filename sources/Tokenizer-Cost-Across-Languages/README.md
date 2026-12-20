# Tokenizer Tax

**The same sentence costs 18x more in some languages than in English. Not because the model
understands it less, but because a token is not a unit of meaning.**

Language models are billed, rate-limited and context-limited in tokens. A token is a unit of
whatever the tokenizer's training corpus made cheap. So identical content costs a different
amount depending on the language it is written in, and that difference is a price, a latency,
and a shorter memory.

```bash
pip install tiktoken nltk
python3 run_tax.py
open dashboard/index.html
```

About 2 seconds. First run downloads the UDHR corpus.

## Why this corpus

Comparing token counts across languages only means something if the content is held fixed. The
Universal Declaration of Human Rights is the same document in every language, so **377 real
translations of one text** is the only honest way to make the comparison. Translations shorter
than 4000 characters are dropped as partial.

Three real tokenizer generations are measured, so the question is not just how large the tax is
but whether it has been shrinking.

## What it found

**The tax is real and it is large.** Under the newest encoding, the most expensive language in
the corpus needs **18.2x** as many tokens as English for identical content. **165 of 377**
languages still cost more than double.

**It is not about the alphabet.** The obvious explanation, that non-Latin scripts are the
problem, is wrong: Swampy Cree (`csw`) and Ojibwe (`ojb`) are written in the Latin alphabet and
cost **9.2x** and **9.0x**. The median Latin-script language costs 1.93x. The tax tracks how
much of a language was in the tokenizer's training data, which means it falls hardest on exactly
the languages that already have the least representation in everything else.

**It has fallen enormously, and unevenly.** Median tax by script, oldest encoding to newest:

| script | p50k (GPT-3) | cl100k (GPT-3.5/4) | o200k (GPT-4o) | change |
|---|---|---|---|---|
| Tamil | 19.73x | 9.74x | 2.50x | -87% |
| Devanagari | 7.98x | 5.03x | 1.65x | -79% |
| Arabic | 6.15x | 4.40x | 1.84x | -70% |
| Cyrillic | 6.41x | 3.75x | 1.99x | -69% |
| Latin | 2.56x | 2.11x | 1.93x | -25% |
| Ethiopic | 8.27x | 8.07x | 5.79x | -30% |
| Tibetan | 17.80x | 13.28x | 9.69x | -46% |
| Lao | 16.03x | 11.38x | 9.86x | -39% |

Doubling the vocabulary twice, from 50k to 200k, bought most of that. This is real progress and
deserves saying plainly: a Tamil or Hindi user pays a small fraction of what they paid two
tokenizer generations ago.

**The unevenness is the part worth watching.** The scripts that improved least (Ethiopic, Lao,
Tibetan) are the ones that started worst and remain worst. Vocabulary growth is allocated roughly
in proportion to how much text a language contributes, so each generation narrows the gap for
languages that were already close and leaves the far tail where it was.

## What it costs in the units people actually hit

A 128,000-token window, at a representative $2.50 per million input tokens:

| language | tax | effective context | price for this document |
|---|---|---|---|
| English | 1.00x | 128,000 tokens | $0.00494 |
| Arabic | 1.17x | 109,589 | $0.00577 |
| Spanish | 1.25x | 102,564 | $0.00617 |
| Russian | 1.38x | 92,552 | $0.00683 |
| Hindi | 1.65x | 77,764 | $0.00814 |
| Amharic | 5.52x | 23,196 | $0.02728 |

Same conversation, same documents, same task: an Amharic user gets **5.5x less room** and pays
**5.5x more** for it.

None of this appears in a benchmark score. It is not a question of whether the model understands
the language, which is measured constantly, but of what the language costs to put in front of
it, which is measured almost never. **A model can be perfectly fluent in a language it is
expensive to speak.**

## Caveats

The tax is measured per document, which folds in genuine translation-length variation: some
languages simply need more words to say the same thing, and that is not the tokenizer's fault.
The results also report characters per token, which isolates encoding efficiency from verbosity.
Both matter, but only the per-document number is what you are billed for.

UDHR is legal and institutional prose. A tokenizer tuned on web text may handle conversational
registers differently, and the absolute multipliers would move.

These are OpenAI's published encodings because they are the ones anyone can download and check.
Other vendors' tokenizers will have different numbers and, given they are trained on similar
web-scale corpora, very likely the same shape.

Language codes are ISO 639-3 as NLTK ships them. Script assignment is derived from the Unicode
character names actually present in each file rather than from an assumed language-to-script
mapping.

## Layout

```
run_tax.py         the measurement across languages and tokenizer generations
tax/corpus.py      UDHR loading, filtering, and script detection
results/tax.json   every language, every encoding
dashboard/         self-contained dashboard, no CDN
```
