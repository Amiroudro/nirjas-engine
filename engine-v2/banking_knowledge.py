#!/usr/bin/env python3
"""Banking Knowledge MCQs (Phase 4 — Bank 2026).

The 2026 Bank preliminary replaced General Knowledge with
Analytical Skill (20) + Banking Knowledge (10). The question
generator could make neither. This module makes the Banking
Knowledge half, honestly:

  * It does NOT invent definitions. Every question is a REAL
    question from a 2026 bank preliminary paper in the PYQ bank
    (~/workspace/pyq-bank/bank/), stem and options verbatim, key
    as published in that paper's questions.json. The curated base
    is engine-v2/rules/banking_knowledge.json (23 entries; the
    exclusions — SWIFT's duplicated options, a redacted distractor,
    a doubtful key, time-bound policy rates — are recorded in the
    file's own note, not silently dropped).
  * The generator only ROTATES entries (a deterministic date-based
    start index, so the set varies by edition without a server)
    and re-orders the options into the engine's canonical key-first
    order (key at ক, like every engine MCQ; the app shuffles at
    render time). It never writes a new stem, option or key.
  * Each emitted MCQ carries kb_source {entry_id, paper} so the
    content gate can trace it to the curated base (a banking MCQ
    has no story body to trace to — see content_gate.py).

Stdlib only.
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
KB_PATH = HERE / "rules" / "banking_knowledge.json"
_BN_KEYS = ("ক", "খ", "গ", "ঘ")
BANKING_MAX_PER_EDITION = 2


def load_kb(path=KB_PATH):
    """Curated banking-knowledge entries (list of dicts)."""
    p = Path(path)
    if not p.exists():
        return []
    doc = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        return doc.get("entries", []) or []
    return doc or []


def kb_entry_by_id(entries, entry_id):
    for e in (entries or []):
        if e.get("id") == entry_id:
            return e
    return None


def banking_questions(kb=None, limit=BANKING_MAX_PER_EDITION, date="",
                      used_ids=()):
    """Up to ``limit`` Banking Knowledge MCQs from the curated base.

    Deterministic rotation: the start index is derived from the
    edition date, so different days practise different entries and
    the same day replays identically. Entries in ``used_ids`` are
    skipped (a caller that tracks recent editions can pass them).
    Returns MCQs in the engine's canonical shape (key ক, options
    ক/খ/গ/ঘ, why_wrong per option, kind "banking", kb_source).
    Emits 0 when the base is empty — never a faked question."""
    entries = list(kb if kb is not None else load_kb())
    entries = [e for e in entries if e.get("id") not in set(used_ids or ())]
    if not entries or limit <= 0:
        return []
    start = 0
    if date:
        start = int(hashlib.sha256(
            str(date).encode("utf-8")).hexdigest()[:8], 16) % len(entries)
    out = []
    for i in range(min(limit, len(entries))):
        e = entries[(start + i) % len(entries)]
        opts = e.get("options") or {}
        key_letter = (e.get("key") or "").strip().upper()
        if key_letter not in opts or len(opts) < 4:
            continue
        correct = opts[key_letter]
        distractors = [v for k, v in sorted(opts.items())
                       if k != key_letter][:3]
        if len(distractors) < 3 or len({correct, *distractors}) != 4:
            continue
        options = {_BN_KEYS[0]: correct}
        for k, d in zip(_BN_KEYS[1:], distractors):
            options[k] = d
        why_wrong = {
            # No numbers in the key's why_wrong: the content gate
            # checks every number in it against the KB entry, and
            # this line is a template, not a claim about the entry.
            _BN_KEYS[0]: "সঠিক উত্তর — ব্যাংক পরীক্ষার প্রশ্নের উত্তর অনুযায়ী।",
        }
        for k in _BN_KEYS[1:]:
            why_wrong[k] = ("ভুল — উৎস প্রশ্নের সঠিক উত্তর %s।" % correct)
        out.append({
            "id": "bk-%s" % e["id"],
            "stem": e.get("stem", ""),
            "options": options,
            "key": "ক",
            "source_quote": e.get("stem", ""),
            "why_wrong": why_wrong,
            "fact_id": "bk-%s" % e["id"],
            "kind": "banking",
            "checked": True,
            "kb_source": {
                "entry_id": e.get("id", ""),
                "paper": (e.get("source") or {}).get("paper", ""),
                "subject": (e.get("source") or {}).get("subject", ""),
            },
            "label": "ব্যাংকিং জ্ঞান — Bank 2026 Financial and Banking "
                     "Knowledge; ২০২৬ সালের ব্যাংক পরীক্ষার প্রশ্ন থেকে",
        })
    return out


if __name__ == "__main__":
    import sys
    date = sys.argv[1] if len(sys.argv) > 1 else "2026-11-30"
    kb = load_kb()
    print("banking knowledge base: %d entries" % len(kb))
    for q in banking_questions(kb, date=date):
        print(json.dumps(q, ensure_ascii=False, indent=1))
