#!/usr/bin/env python3
"""Mine word-bank candidates for the 2026-12-08 top-up (read-only).

Counts, per day, the kept items whose headline or fact quotes contain
a word (whole-word, case-insensitive). Candidates must occur on >= 2
of 2026-12-05/06/07, must not be in the bank, must never have been
used in any earlier edition, and must not duplicate the pending
2026-12-08 ed28 fix batch (awaiting Rudro's tap). Prints a ranked
candidate table plus a headline-overlap check.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from step10_vocab import load_bank, load_previous_headwords  # noqa: E402

DAYS = ["2026-12-05", "2026-12-06", "2026-12-07"]
RUN_DATE = "2026-12-08"
PENDING = {"director", "former", "division", "training", "package",
           "population", "emergency", "grant", "quality", "primary"}
STOP = set("""a an the and or but of to in on for with at by from as is are was were be been
being have has had do does did will would shall should can could may might must
this that these those it its he she they we you i me him her us them his her their
our your my not no yes if then than so such very more most other some any all each
both either neither one two three first second new old own same per via vs etc
into over under between through after before during while when where which who
whom whose what how why there here about against among within without upon
also just only even still already yet now today yesterday tomorrow""".split())
WORD_RE = re.compile(r"[a-z][a-z\-]{2,}")

def headline_quotes_text(item):
    parts = [item.get("headline", "")]
    for f in item.get("facts", []) or []:
        q = (f.get("quote") or "").strip()
        if q:
            parts.append(q)
    return " ".join(parts)

def main():
    bank = load_bank()
    bank_words = {e["w"].strip().lower() for e in bank.get("words", [])}
    prev_words, _ = load_previous_headwords(RUN_DATE, runs_dir=str(HERE / "runs"))
    print(f"bank words: {len(bank_words)}; used-before words: {len(prev_words)}")

    per_day_items = {}
    headlines = {}
    for day in DAYS:
        data = json.loads((HERE / "runs" / day / f"items-{day}.json").read_text(encoding="utf-8"))
        items = data.get("items") or data.get("final_items") or []
        per_day_items[day] = items
        headlines[day] = { (it.get("headline") or "").strip().lower() for it in items }
        print(f"{day}: {len(items)} kept items")

    # headline overlap (carry-over check)
    for a, b in [("2026-12-05", "2026-12-06"), ("2026-12-06", "2026-12-07"), ("2026-12-05", "2026-12-07")]:
        print(f"headline overlap {a} x {b}: {len(headlines[a] & headlines[b])}")

    # per-day item counts per word (headline + fact quotes only)
    counts = {day: defaultdict(int) for day in DAYS}
    for day in DAYS:
        for it in per_day_items[day]:
            text = headline_quotes_text(it).lower()
            for w in set(WORD_RE.findall(text)):
                counts[day][w] += 1

    all_words = set()
    for day in DAYS:
        all_words |= set(counts[day])
    cands = []
    for w in sorted(all_words):
        if w in STOP or w in bank_words or w in prev_words or w in PENDING:
            continue
        if "-" in w:
            continue
        days_present = [d for d in DAYS if counts[d][w] > 0]
        if len(days_present) >= 2:
            cands.append((w, [counts[d][w] for d in DAYS], days_present))
    # rank: days present desc, then total count desc
    cands.sort(key=lambda c: (-len(c[2]), -sum(c[1]), c[0]))
    print(f"\nCandidates (>=2 of 3 days, not in bank, never used, not pending): {len(cands)}")
    print("word | 4Dec 5Dec 6Dec | days")
    for w, cs, dp in cands:
        print(f"{w} | {cs[0]} {cs[1]} {cs[2]} | {','.join(d[-2:] for d in dp)}")
    # also: words on all 3 days
    all3 = [c for c in cands if len(c[2]) == 3]
    print(f"\nOn all 3 days: {len(all3)}")

if __name__ == "__main__":
    main()
