#!/usr/bin/env python3
"""Simulate build_vocab with the augmented bank (IN-MEMORY ONLY).

Bank: current vocab_bank.json + the ready 10-word ed28 batch + the new
15-phrase rerun batch. Runs Step 10 matching against TODAY's collected
items (main + fallback item sets) with each set's page ids, exactly as
the real run does. Prints word/phrase counts and the lists.
Nothing is written to the live bank or any run dir.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent  # engine-v2/
sys.path.insert(0, str(HERE))
from step10_vocab import build_vocab, load_bank  # noqa: E402

RUNS = HERE / "runs"
DATE = "2026-12-06"

def load_items(run_dir):
    data = json.loads((RUNS / run_dir / f"items-{DATE}.json").read_text(encoding="utf-8"))
    items = data["items"]
    page = json.loads((RUNS / run_dir / f"page-{DATE}.json").read_text(encoding="utf-8"))
    page_ids = [s["id"] for s in page["selection_order"]]
    return items, page_ids

def main():
    bank = load_bank()
    words10 = json.loads((HERE / "rules" / "word-bank-additions-2026-12-04-ed28-DRAFT.json").read_text(encoding="utf-8"))
    phrases15 = json.loads((HERE / "rules" / "phrase-bank-additions-2026-12-06-rerun-DRAFT.json").read_text(encoding="utf-8"))
    bank_words = {e["w"].lower() for e in bank["words"]}
    bank_phrases = {e["p"].lower() for e in bank["phrases"]}
    assert all(w["w"].lower() not in bank_words for w in words10), "word batch overlaps bank!"
    assert all(p["p"].lower() not in bank_phrases for p in phrases15), "phrase batch overlaps bank!"
    aug = {"words": bank["words"] + words10, "phrases": bank["phrases"] + phrases15}
    print(f"augmented bank: {len(aug['words'])} words, {len(aug['phrases'])} phrases "
          f"(live bank untouched: {len(bank['words'])}/{len(bank['phrases'])})")
    for label, run_dir in (("MAIN", DATE), ("FALLBACK", DATE + "-fallback")):
        items, page_ids = load_items(run_dir)
        v = build_vocab(items, DATE, runs_dir=str(RUNS), bank=aug, page_ids=page_ids)
        words = [w["Headword / phrase"] for w in v["words"]]
        phrases = [p["Phrase"] for p in v["phrases"]]
        st = v["stats"]
        print(f"\n{label}: words {len(words)}/20 (short={st['short_words']}), "
              f"phrases {len(phrases)}/10 (short={st['short_phrases']}), "
              f"revision {len(v['revision_words'])}/5")
        print(f"  words: {words}")
        print(f"  phrases: {phrases}")
        print(f"  new-batch words used: {[w for w in words if w in {x['w'] for x in words10}]}")
        print(f"  new-batch phrases used: {[p for p in phrases if p in {x['p'] for x in phrases15}]}")

if __name__ == "__main__":
    main()
