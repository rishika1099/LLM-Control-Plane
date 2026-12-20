#!/usr/bin/env python3
"""What does the same sentence cost in your language?

    python3 run_tax.py

Language models are billed, rate-limited and context-limited in tokens, and a token is not a
unit of meaning. It is a unit of whatever the tokenizer's training corpus made cheap. So the
same document, saying the same thing, costs a different amount depending on the language it is
written in, and that difference is a price, a latency, and a shorter memory.

Measuring it needs a corpus where the content is genuinely held fixed. The Universal Declaration
of Human Rights is that corpus: 377 real translations of one document, which is the only honest
way to compare token counts across languages.

Three real tokenizer generations are measured, so the question is not only how large the tax is
but whether it has been going down.
"""
from __future__ import annotations

import json
import os
import statistics
import time

import tiktoken

from tax.config import CONTEXT_WINDOW, DASHBOARD, ENCODINGS, PRICE_PER_MTOK, RESULTS
from tax.corpus import load


def main() -> None:
    began = time.time()
    docs = load()
    print(f"UDHR, {len(docs)} translations of one document\n", flush=True)

    encoders = {name: tiktoken.get_encoding(enc) for name, enc in ENCODINGS.items()}
    for name, enc in encoders.items():
        print(f"  {name:<22} vocabulary {enc.n_vocab:,}", flush=True)

    rows = {}
    for lang, d in docs.items():
        counts = {name: len(enc.encode(d["text"])) for name, enc in encoders.items()}
        rows[lang] = {"script": d["script"], "chars": d["chars"], "tokens": counts}

    english = rows["eng"]
    for lang, r in rows.items():
        r["tax"] = {name: round(r["tokens"][name] / english["tokens"][name], 3)
                    for name in encoders}
        r["chars_per_token"] = {name: round(r["chars"] / r["tokens"][name], 3)
                                for name in encoders}

    latest = list(ENCODINGS)[-1]
    ranked = sorted(rows.items(), key=lambda kv: -kv[1]["tax"][latest])

    print(f"\n  token cost of the same document, relative to English ({latest}):", flush=True)
    print("    most expensive:", flush=True)
    for lang, r in ranked[:8]:
        print(f"      {lang:<8} {r['script']:<12} {r['tax'][latest]:5.2f}x  "
              f"({r['tokens'][latest]:,} tokens vs English's {english['tokens'][latest]:,})",
              flush=True)
    print("    least expensive:", flush=True)
    for lang, r in ranked[-4:]:
        print(f"      {lang:<8} {r['script']:<12} {r['tax'][latest]:5.2f}x", flush=True)

    # By script, which is the axis the tax actually tracks.
    by_script = {}
    for lang, r in rows.items():
        by_script.setdefault(r["script"], []).append(r)
    scripts = []
    for s, items in sorted(by_script.items(), key=lambda kv: -statistics.median(
            [x["tax"][latest] for x in kv[1]])):
        if len(items) < 1 or s == "Unknown":
            continue
        scripts.append({
            "script": s, "n": len(items),
            "median_tax": {name: round(statistics.median([x["tax"][name] for x in items]), 3)
                           for name in encoders},
            "max_tax": round(max(x["tax"][latest] for x in items), 3),
            "median_chars_per_token": round(statistics.median(
                [x["chars_per_token"][latest] for x in items]), 3),
        })
    print(f"\n  median tax by script, across tokenizer generations:", flush=True)
    header = "    " + "script".ljust(12) + "n".rjust(4) + "  " + "".join(
        n.rjust(19) for n in encoders)
    print(header, flush=True)
    for s in scripts:
        line = f"    {s['script']:<12}{s['n']:>4}  " + "".join(
            f"{s['median_tax'][n]:>18.2f}x" for n in encoders)
        print(line, flush=True)

    # Did the newer tokenizers help, and who did they help?
    first, last = list(ENCODINGS)[0], list(ENCODINGS)[-1]
    improvement = []
    for s in scripts:
        before, after = s["median_tax"][first], s["median_tax"][last]
        improvement.append({"script": s["script"], "before": before, "after": after,
                            "reduction_pct": round(100 * (1 - after / before), 1)})
    improvement.sort(key=lambda x: -x["reduction_pct"])
    print(f"\n  change in tax from {first} to {last}:", flush=True)
    for i in improvement:
        print(f"    {i['script']:<12} {i['before']:5.2f}x -> {i['after']:5.2f}x  "
              f"({i['reduction_pct']:+5.1f}%)", flush=True)

    # What the tax means in the units people actually hit.
    consequences = []
    for lang, r in ranked:
        if lang not in ("eng", "fra", "deu", "spa", "rus", "ell", "hin", "arb", "ben", "amh"):
            continue
        t = r["tax"][latest]
        consequences.append({
            "lang": lang, "script": r["script"], "tax": t,
            "effective_context": int(CONTEXT_WINDOW / t),
            "price_per_doc": round(r["tokens"][latest] / 1e6 * PRICE_PER_MTOK, 5),
        })
    consequences.sort(key=lambda c: -c["tax"])

    over2 = [l for l, r in rows.items() if r["tax"][latest] > 2.0]
    over5 = [l for l, r in rows.items() if r["tax"][latest] > 5.0]
    # Latin-script languages that are still expensive, which is the evidence that the tax
    # tracks how much of a language the tokenizer saw, not what alphabet it is written in.
    latin_expensive = sorted(
        [{"lang": l, "tax": r["tax"][latest]} for l, r in rows.items()
         if r["script"] == "Latin" and r["tax"][latest] > 4.0],
        key=lambda x: -x["tax"])[:10]
    worst = ranked[0]
    med_latin = next(s for s in scripts if s["script"] == "Latin")["median_tax"][latest]
    payload = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "runtime_seconds": round(time.time() - began, 1),
        "corpus": "Universal Declaration of Human Rights (NLTK udhr2)",
        "n_languages": len(rows), "encodings": ENCODINGS,
        "vocab": {n: e.n_vocab for n, e in encoders.items()},
        "english_tokens": {n: english["tokens"][n] for n in encoders},
        "latest": latest, "first": first,
        "context_window": CONTEXT_WINDOW, "price_per_mtok": PRICE_PER_MTOK,
        "languages": rows, "scripts": scripts, "improvement": improvement,
        "consequences": consequences,
        "worst": {"lang": worst[0], "script": worst[1]["script"], "tax": worst[1]["tax"][latest]},
        "median_latin_tax": med_latin,
        "n_over_2x": len(over2), "n_over_5x": len(over5),
        "latin_expensive": latin_expensive,
        "top20": [{"lang": l, "script": r["script"], "tax": r["tax"][latest],
                   "tokens": r["tokens"][latest]} for l, r in ranked[:20]],
    }
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(DASHBOARD, exist_ok=True)
    json.dump(payload, open(os.path.join(RESULTS, "tax.json"), "w"), indent=2)
    with open(os.path.join(DASHBOARD, "data.js"), "w") as handle:
        handle.write("window.TAX = ")
        json.dump(payload, handle, indent=2)
        handle.write(";\n")

    print(f"\n  in the units people actually hit ({CONTEXT_WINDOW:,}-token window, "
          f"${PRICE_PER_MTOK}/Mtok):", flush=True)
    for c in consequences:
        print(f"    {c['lang']:<6} {c['tax']:5.2f}x   effective context "
              f"{c['effective_context']:>7,} tokens of content   "
              f"${c['price_per_doc']:.5f} for this document", flush=True)
    print(f"\ndone in {time.time() - began:.1f}s -> results/tax.json", flush=True)


if __name__ == "__main__":
    main()
