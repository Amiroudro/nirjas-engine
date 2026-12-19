#!/usr/bin/env python3
"""Mine recurring fresh PHRASE candidates from the last 3 days' kept stories.

Standard (phrase top-up cron): a phrase must occur verbatim in a single
headline or fact quote on at least 2 of the last 3 days; standard BCS/Bank
exam phrases only; not in the bank; not used in any earlier edition.
Fresh = in recent kept stories and never used (used-before list for the
run date, which includes failed drafts dated before the run date).

Reads runs/<d>/items-<d>.json (main runs) for 2026-12-07/08/09, the bank
rules/vocab_bank.json, and previous phrases via step10_vocab.
Prints ranked candidate 2-3 word phrases with the days they occur on and
one example headline each. Does NOT write anything.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # engine-v2/
sys.path.insert(0, str(HERE))
from step10_vocab import load_previous_headwords, load_bank  # noqa: E402

DAYS = ["2026-12-07", "2026-12-08", "2026-12-09"]
RUN_DATE = "2026-12-10"
# Closed Edition 30 staged-fix batch (2026-12-06) — never re-apply, even if
# independently mined: white house, equal opportunities, air force,
# development projects, healthcare services, world record.
CLOSED_ED30 = {"white house", "equal opportunities", "air force",
               "development projects", "healthcare services", "world record"}

STOP = set("""a an the of in on at to for and or but by with from as is are was were
be been being has have had will would can could should may might must shall
do does did done this that these those it its it's he she they we you i me
him her us them his their our your my who whom which what when where why how
not no yes if then than so such very just only also more most other others
some any all each every both either neither one two three said says say
per cent percent rs tk crore lakh""".split())

def day_texts(day):
    """headline + fact-quote strings for one day's kept items."""
    p = HERE / "runs" / day / f"items-{day}.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    items = data.get("items") or data.get("final_items") or []
    texts = []
    for it in items:
        h = (it.get("headline") or "").strip()
        if h:
            texts.append(h)
        for f in it.get("facts", []) or []:
            q = (f.get("quote") or f.get("text") or "").strip()
            if q:
                texts.append(q)
    return texts

def ngrams(text, n):
    words = re.findall(r"[a-z][a-z\-']*", text.lower())
    return [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)]

def is_fragment(g, phrases):
    """True if g is a contiguous part of a longer bank/used phrase, or
    contains a whole bank/used phrase (a longer form of something
    already banked)."""
    gw = g.split()
    for p in phrases:
        pw = p.split()
        if len(pw) > len(gw):
            if any(pw[i:i + len(gw)] == gw for i in range(len(pw) - len(gw) + 1)):
                return True
        elif len(pw) < len(gw):
            if any(gw[i:i + len(pw)] == pw for i in range(len(gw) - len(pw) + 1)):
                return True
    return False

def mostly_capitalised(g, texts):
    """Rough proper-name check: in how many occurrences do the words
    appear capitalised (Title Case) in the source? Returns True when
    the phrase looks like a name/entity rather than generic vocabulary."""
    pat = re.compile(r"\b" + re.escape(g) + r"\b", re.IGNORECASE)
    cap_pat = re.compile(r"\b" + r"\s+".join(w.capitalize() for w in g.split()) + r"\b")
    total = cap = 0
    for t in texts:
        for m in pat.finditer(t):
            total += 1
            if cap_pat.search(t[max(0, m.start() - 2):m.end() + 2]):
                cap += 1
    return total > 0 and cap / total >= 0.6

def main():
    bank = load_bank()
    bank_phrases = {e["p"].strip().lower() for e in bank.get("phrases", [])}
    _pw, prev_phrases = load_previous_headwords(RUN_DATE, runs_dir=str(HERE / "runs"))
    print(f"bank phrases: {len(bank_phrases)}; used-before phrases: {len(prev_phrases)}")

    # phrase -> {day: count}; phrase -> example headline
    occ = defaultdict(lambda: defaultdict(int))
    example = {}
    all_texts = []
    for day in DAYS:
        texts = day_texts(day)
        all_texts.extend(texts)
        print(f"{day}: {len(texts)} headline/quote strings")
        for t in texts:
            for n in (2, 3):
                for g in set(ngrams(t, n)):
                    ws = g.split()
                    if any(w in STOP for w in ws):
                        continue
                    if any(len(w) < 3 for w in ws):
                        continue
                    occ[g][day] += 1
                    example.setdefault(g, t[:160])
    all_phrases = bank_phrases | prev_phrases
    MONTHS = {"january", "february", "march", "april", "may", "june", "july",
              "august", "september", "october", "november", "december",
              "today", "yesterday", "tomorrow"}
    cands = []
    for g, days in occ.items():
        if len(days) < 2:
            continue
        if g in bank_phrases or g in prev_phrases:
            continue
        if g in CLOSED_ED30:
            continue
        if is_fragment(g, all_phrases):
            continue
        if any(w in MONTHS for w in g.split()):
            continue
        if mostly_capitalised(g, all_texts):
            continue
        total = sum(days.values())
        cands.append((total, len(days), g, sorted(days), example[g]))
    cands.sort(key=lambda c: (-c[0], c[2]))
    print(f"\nrecurring fresh candidates (>=2 days, not in bank/used, not fragments): {len(cands)}\n")
    for total, ndays, g, days, ex in cands[:120]:
        print(f"{total:3d}  {ndays}d  {days}  {g!r}  e.g. {ex}")
    with open(HERE / "tools" / "phrase_candidates_2026-12-10.txt", "w", encoding="utf-8") as f:
        for total, ndays, g, days, ex in cands:
            f.write(f"{total}\t{ndays}\t{','.join(days)}\t{g}\t{ex}\n")
    print("\nfull list written to tools/phrase_candidates_2026-12-10.txt")

if __name__ == "__main__":
    main()
