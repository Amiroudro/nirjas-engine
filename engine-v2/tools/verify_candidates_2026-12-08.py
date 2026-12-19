#!/usr/bin/env python3
"""Verify candidate phrases for the 2026-12-07 phrase top-up.

For each candidate: per-day occurrence counts in headline + fact
quotes (Step 10 _phrase_re semantics, plural tolerated), whether it
is in the bank, and whether it was used in any earlier edition
(load_previous_headwords for 2026-12-07). Read-only.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from step10_vocab import load_bank, load_previous_headwords, _phrase_re  # noqa: E402

DAYS = ["2026-12-05", "2026-12-06", "2026-12-07"]
CANDIDATES = [
    "second term", "mobile health camp", "academic year",
    "admission test", "land records", "member companies",
    "welfare trust", "awareness programmes", "bangladeshi industries",
    "cleanliness awareness", "one-party rule", "research centre",
    "monthly allowance", "district administration", "free healthcare",
    "global leader", "joint initiative", "legal battle",
    "nomination papers", "opposition leader", "peaceful coexistence",
    "police force", "political forces", "road development",
    "signing ceremony", "skills development", "religious figures",
]

def day_texts(day):
    data = json.loads((HERE / "runs" / day / f"items-{day}.json").read_text(encoding="utf-8"))
    items = data.get("items") or data.get("final_items") or []
    texts = []
    for it in items:
        h = (it.get("headline") or "").strip()
        if h:
            texts.append(("H", h))
        for f in it.get("facts", []) or []:
            q = (f.get("quote") or f.get("text") or "").strip()
            if q:
                texts.append(("Q", q))
    return texts

def main():
    bank = load_bank()
    bank_phrases = {e["p"].strip().lower() for e in bank.get("phrases", [])}
    _pw, prev_phrases = load_previous_headwords("2026-12-08", runs_dir=str(HERE / "runs"))
    per_day = {d: day_texts(d) for d in DAYS}
    print(f"{'phrase':26s} {'5Dec':>4s} {'6Dec':>4s} {'7Dec':>4s}  days  bank? used?")
    for c in CANDIDATES:
        re_ = _phrase_re(c)
        counts = []
        for d in DAYS:
            n = sum(1 for _k, t in per_day[d] if re_.search(t))
            counts.append(n)
        ndays = sum(1 for n in counts if n > 0)
        print(f"{c:26s} {counts[0]:4d} {counts[1]:4d} {counts[2]:4d}  {ndays}d   "
              f"{'BANK' if c in bank_phrases else '-':4s} {'USED' if c in prev_phrases else '-'}")
        for d in DAYS:
            ex = next((t for _k, t in per_day[d] if re_.search(t)), "")
            print(f"    {d}: {ex[:180]}")

if __name__ == "__main__":
    main()
