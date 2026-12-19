#!/usr/bin/env python3
"""Pool check for the 2026-12-08 phrase top-up (read-only).

Step 10's own phrase matching (_phrase_re over headline + fact quotes
+ article body) over the kept stories of 2026-12-05/06/07, against the
current bank and the used-before list for 2026-12-08.
Prints per-day bank-matched / fresh counts and the recurring fresh
pool (fresh on >= 2 of the last 3 days).
"""
import json, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # engine-v2/
sys.path.insert(0, str(HERE))
from step10_vocab import load_bank, load_previous_headwords, _phrase_re, _item_text  # noqa: E402

DAYS = ["2026-12-05", "2026-12-06", "2026-12-07"]
RUN_DATE = "2026-12-08"

def main():
    bank = load_bank()
    bank_phrases = {e["p"].strip().lower(): e["p"] for e in bank.get("phrases", [])}
    _pw, prev_phrases = load_previous_headwords(RUN_DATE, runs_dir=str(HERE / "runs"))
    print(f"bank phrases: {len(bank_phrases)}; used-before phrases: {len(prev_phrases)}")

    per_day_matched = {}
    per_day_fresh = {}
    for day in DAYS:
        data = json.loads((HERE / "runs" / day / f"items-{day}.json").read_text(encoding="utf-8"))
        items = data.get("items") or data.get("final_items") or []
        print(f"{day}: {len(items)} kept items")
        matched = set()
        for it in items:
            search, _q, _b = _item_text(it)
            for p_lower in bank_phrases:
                if _phrase_re(p_lower).search(search):
                    matched.add(p_lower)
        fresh = {p for p in matched if p not in prev_phrases}
        per_day_matched[day] = matched
        per_day_fresh[day] = fresh
        print(f"  {day}: bank matched {len(matched)}, fresh (never used) {len(fresh)}")

    # Recurring fresh pool: fresh on >= 2 of the 3 days.
    counts = defaultdict(int)
    for day in DAYS:
        for p in per_day_fresh[day]:
            counts[p] += 1
    recurring = sorted(p for p, c in counts.items() if c >= 2)
    print(f"\nRecurring fresh pool (>=2 of last 3 days): {len(recurring)}")
    for p in recurring:
        days = [d for d in DAYS if p in per_day_fresh[d]]
        print(f"  {p}  {days}")
    # Also print the full fresh union for reference.
    union = set().union(*per_day_fresh.values())
    print(f"\nFresh union (any day): {len(union)}")
    for p in sorted(union):
        days = [d for d in DAYS if p in per_day_fresh[d]]
        print(f"  {p}  {days}")

if __name__ == "__main__":
    main()
