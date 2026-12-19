#!/usr/bin/env python3
"""Verify word candidates for the 2026-12-07 top-up (read-only).

For each candidate word (one per line on stdin, or --words a,b,c):
- per-day kept-item counts in headline + fact quotes (whole-word)
- first exact-form example sentence (Step 10 _find_example semantics,
  but the example must contain the exact base form as a whole word,
  quotes first, then body) on each day
- whether the word is a tested headword in the PYQ exam vocabulary
Prints a table; exit 0.
"""
import argparse, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from step10_vocab import _word_re, _item_text  # noqa: E402

DAYS = ["2026-12-05", "2026-12-06", "2026-12-07"]

def load_days():
    out = {}
    for day in DAYS:
        data = json.loads((HERE / "runs" / day / f"items-{day}.json").read_text(encoding="utf-8"))
        out[day] = data.get("items") or data.get("final_items") or []
    return out

def exact_example(word, pos, items):
    """First sentence containing the exact base form as a whole word."""
    rx = _word_re(word, pos)
    exact = re.compile(r"\b" + re.escape(word.lower()) + r"\b", re.IGNORECASE)
    for it in items:
        search, quotes, body = _item_text(it)
        for s in quotes + body:
            if rx.search(s) and exact.search(s):
                return s
    return ""

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--words", default="")
    ap.add_argument("--pos", default="", help="pos to use for all words, e.g. Noun")
    args = ap.parse_args()
    words = [w.strip().lower() for w in args.words.split(",") if w.strip()]
    if not words:
        words = [l.strip().lower() for l in sys.stdin if l.strip()]

    tested = set()
    try:
        ev = json.loads(Path("/home/hatch/workspace/pyq-bank/analysis/exam-vocabulary.json").read_text(encoding="utf-8"))
        tested = {e["word"].lower() for e in ev.get("entries", []) if e.get("kind") == "tested_headword"}
    except Exception as e:
        print(f"(tested-set load failed: {e})", file=sys.stderr)

    days_items = load_days()
    for w in words:
        pos = args.pos
        counts = []
        examples = {}
        for day in DAYS:
            items = days_items[day]
            n = 0
            for it in items:
                search, _q, _b = _item_text(it)
                # headline + fact quotes only for the count
                hq = " ".join([it.get("headline", "")] + [ (f.get("quote") or "") for f in it.get("facts", []) or [] ])
                if _word_re(w, pos).search(hq):
                    n += 1
            counts.append(n)
            examples[day] = exact_example(w, pos, items)
        days_present = sum(1 for c in counts if c > 0)
        print(f"\n{w}  tested={'YES' if w in tested else 'no'}  counts 5/6/7={counts}  days={days_present}")
        for day in DAYS:
            ex = examples[day]
            print(f"  {day}: {ex[:220] if ex else '(no exact-form example)'}")

if __name__ == "__main__":
    main()
