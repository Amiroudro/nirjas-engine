#!/usr/bin/env python3
"""Pool check for the 2026-12-19 word top-up (read-only).

Step 10's own word matching (_word_re with the bank word's pos, over
headline + fact quotes + article body via _item_text) over the kept
stories of 2026-12-16/17/18, against the current bank and the
used-before list for 2026-12-19. Prints per-day bank-matched / fresh
counts and the recurring fresh pool (fresh on >= 2 of the last 3 days).
"""
import json, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # engine-v2/
sys.path.insert(0, str(HERE))
from step10_vocab import load_bank, load_previous_headwords, _word_re, _item_text, load_gate, load_top1500, load_top3000, _family_root  # noqa: E402

DAYS = ["2026-12-16", "2026-12-17", "2026-12-18"]
RUN_DATE = "2026-12-19"

def main():
    bank = load_bank()
    bank_words = {e["w"].strip().lower(): e for e in bank.get("words", [])}
    prev_words, _pp = load_previous_headwords(RUN_DATE, runs_dir=str(HERE / "runs"))
    print(f"bank words: {len(bank_words)}; used-before words: {len(prev_words)}")

    per_day_matched = {}
    per_day_fresh = {}
    for day in DAYS:
        data = json.loads((HERE / "runs" / day / f"items-{day}.json").read_text(encoding="utf-8"))
        items = data.get("items") or data.get("final_items") or []
        print(f"{day}: {len(items)} kept items")
        matched = set()
        for it in items:
            search, _q, _b = _item_text(it)
            for w_lower, entry in bank_words.items():
                if _word_re(w_lower, entry.get("pos", "")).search(search):
                    matched.add(w_lower)
        fresh = {w for w in matched if w not in prev_words}
        per_day_matched[day] = matched
        per_day_fresh[day] = fresh
        print(f"  {day}: bank matched {len(matched)}, fresh (never used) {len(fresh)}")

    counts = defaultdict(int)
    for day in DAYS:
        for w in per_day_fresh[day]:
            counts[w] += 1
    recurring = sorted(w for w, c in counts.items() if c >= 2)
    print(f"\nRecurring fresh pool (>=2 of last 3 days): {len(recurring)}")
    for w in recurring:
        days = [d for d in DAYS if w in per_day_fresh[d]]
        print(f"  {w}  {days}")
    gate,_blocked = load_gate(); top1500=load_top1500(); top3000=load_top3000()
    def usable(w):
        if gate.get(w) in ("DEMOTE","KILL"): return False
        if gate.get(w)=="KEEP": return True
        if w in top1500: return False
        if _family_root(w, top1500|top3000) is not None: return False
        return True
    ru=[w for w in recurring if usable(w)]
    print(f"Recurring usable (gate/guards): {len(ru)} {ru}")
    print(f"Recurring unusable: {[w for w in recurring if not usable(w)]}")
    union = set().union(*per_day_fresh.values()) if per_day_fresh else set()
    print(f"\nFresh union (any day): {len(union)}")
    for w in sorted(union):
        days = [d for d in DAYS if w in per_day_fresh[d]]
        print(f"  {w}  {days}")

if __name__ == "__main__":
    main()
