#!/usr/bin/env python3
"""Mine word-bank candidates for the 2026-12-16 top-up (read-only).

Candidates: verbatim in headline or fact quote on >=2 of
2026-12-08/09/10 (last 3 run days; 11-15 Dec hold gap), not in bank,
never used in an earlier edition. Flags top1500/top3000/family-root
(Rudro's 2026-12-10 gate guards for ungated words) and exam-vocab hits.
"""
import json, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
from step10_vocab import (load_bank, load_previous_headwords,  # noqa: E402
                          load_top1500, load_top3000, _family_root)

DAYS = ["2026-12-08", "2026-12-09", "2026-12-10"]
RUN_DATE = "2026-12-16"
STOP = set("""a an the and or but of to in on for with at by from as is are was were be been
being have has had do does did will would shall should can could may might must
this that these those it its he she they we you i me him her us them his her their
our your my not no yes if then than so such very more most other some any all each
both either neither one two three first second new old own same per via vs etc
into over under between through after before during while when where which who
whom whose what how why there here about against among within without upon
also just only even still already yet now today yesterday tomorrow""".split())
WORD_RE = re.compile(r"[a-z][a-z\-]{2,}")

def hq_text(item):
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
    top1500, top3000 = load_top1500(), load_top3000()
    exam = set()
    try:
        ev = json.loads(Path.home().joinpath(
            "workspace/pyq-bank/analysis/exam-vocabulary.json").read_text())
        def collect(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if isinstance(v, (dict, list)):
                        collect(v)
                    elif k in ("word", "headword", "stem"):
                        exam.add(str(v).lower())
            elif isinstance(x, list):
                for v in x:
                    if isinstance(v, str):
                        exam.add(v.lower())
                    else:
                        collect(v)
        collect(ev)
    except Exception as e:
        print("exam vocab load failed:", e)
    print(f"bank {len(bank_words)} used-before {len(prev_words)} exam-set {len(exam)}")

    counts = {day: defaultdict(int) for day in DAYS}
    examples = {}
    for day in DAYS:
        data = json.loads((HERE / "runs" / day / f"items-{day}.json").read_text(encoding="utf-8"))
        items = data.get("items") or data.get("final_items") or []
        print(day, len(items), "kept items")
        for it in items:
            text = hq_text(it)
            for w in set(WORD_RE.findall(text.lower())):
                counts[day][w] += 1
                examples.setdefault(w, []).append((day, it.get("headline", "")[:110]))

    cands = []
    for w in set().union(*[set(counts[d]) for d in DAYS]):
        if w in STOP or w in bank_words or w in prev_words or "-" in w:
            continue
        days = [d for d in DAYS if counts[d][w] > 0]
        if len(days) >= 2:
            cands.append((w, [counts[d][w] for d in DAYS], days))
    cands.sort(key=lambda c: (-len(c[2]), -sum(c[1]), c[0]))
    print(f"\nCandidates >=2 days: {len(cands)}")
    for w, cs, days in cands:
        flags = []
        if w in top1500: flags.append("TOP1500-KILL")
        elif w in top3000: flags.append("top3000")
        fr = _family_root(w, top3000)
        if fr: flags.append(f"family->{fr}")
        if w in exam: flags.append("EXAM")
        print(f"{w} | {cs} | {','.join(d[-2:] for d in days)} | {' '.join(flags)}")
        for d, h in examples[w][:2]:
            print(f"    {d} {h}")

if __name__ == "__main__":
    main()
