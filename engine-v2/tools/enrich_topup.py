#!/usr/bin/env python3
"""enrich_topup — enrichment wired into the morning word/phrase top-up.

Why this exists: Edition 24 (30 Nov 2026) printed all 20 words blank
(no IPA, synonyms, antonyms, collocations, word family) because the
30-word batch added 29 Nov went into vocab_bank.json without any
entry in rules/enrichment.json. Step 10 enriches from enrichment.json
first; a word with no entry there and no earlier edition prints
blank. This tool makes that impossible by construction:

  * `draft` builds an enrichment entry for EVERY new bank word /
    phrase in the same run, from free public sources + verbatim
    story text -- never invented.
  * `apply` REFUSES to apply bank additions unless every new word /
    phrase has a matching enrichment entry (complete, or explicitly
    gap-flagged with the reason). The flag travels into
    enrichment.json ("enrichment_gap") and into the top-up report,
    so a blank field is always a recorded gap, never a silent one.
  * `audit` checks the whole bank against enrichment.json and lists
    every gap.

Sources (all free, no key, no card):
  * Free Dictionary API (dictionaryapi.dev) -- IPA + synonyms from
    the word's own meanings. This is the same source the existing
    enrichment.json cites ("Free Dictionary API (IPA) + Datamuse
    (syn/ant), hand-checked").
  * Datamuse (api.datamuse.com) -- synonyms / antonyms, and an
    existence check for word-family forms.
  * The recent kept stories themselves (runs/*/items-*.json) --
    collocations are verbatim windows around the word/phrase in real
    newspaper text, traced to the story they came from. When a word
    never occurs in the recent stories, its collocations stay empty
    WITH a gap flag -- never invented from a pattern book.

Bangla phonetic is derived from the IPA through a fixed phoneme
table (documented below); it is approximate by construction and
the draft is marked "hand-check required" -- the top-up cron body
requires the agent to hand-check the draft (especially the
phonetic) before --apply. Auto-draft provenance NEVER claims
"hand-checked".

Usage (run from engine-v2/):
  python3 tools/enrich_topup.py audit
  python3 tools/enrich_topup.py draft --kind words \\
      --draft rules/word-bank-additions-YYYY-MM-DD-DRAFT.json \\
      --story-dirs runs/2026-11-2* --out rules/enrichment-additions-YYYY-MM-DD.json
  python3 tools/enrich_topup.py draft --kind phrases \\
      --draft rules/phrase-bank-additions-YYYY-MM-DD-DRAFT.json \\
      --story-dirs runs/2026-11-2* --out rules/enrichment-additions-YYYY-MM-DD.json
  python3 tools/enrich_topup.py apply --kind words \\
      --bank-draft rules/word-bank-additions-YYYY-MM-DD-DRAFT.json \\
      --enrichment-draft rules/enrichment-additions-YYYY-MM-DD.json \\
      --report rules/word-bank-additions-YYYY-MM-DD-APPLY.md
  python3 tools/enrich_topup.py fill-phrase-gaps \\
      --story-dirs runs/2026-11-* --out rules/enrichment-additions-YYYY-MM-DD.json

Stdlib only. Network failures never invent data: a failed lookup
leaves the field empty with a gap flag and a report line.
"""
import argparse
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
RULES = HERE / "rules"
BANK_PATH = RULES / "vocab_bank.json"
ENRICHMENT_PATH = RULES / "enrichment.json"
RUNS_DIR = HERE / "runs"

UA = {"User-Agent": "Nirjas-Enrichment/1.0 (free dictionary lookup)"}
TODAY = date.today().isoformat()

# IPA phoneme -> Bangla, for the approximate Bangla phonetic. Fixed
# table, documented as approximate; the top-up hand-check corrects it.
_IPA_MAP = [
    ("aɪ", "আই"), ("aʊ", "আউ"), ("eɪ", "এই"), ("oʊ", "ও"), ("ɔɪ", "অই"),
    ("ɪə", "ইয়া"), ("eə", "এয়া"), ("ʊə", "উয়া"),
    ("tʃ", "চ"), ("dʒ", "জ"), ("ʃ", "শ"), ("ʒ", "ঝ"), ("ŋ", "ং"),
    ("θ", "থ"), ("ð", "দ"), ("ɹ", "র"), ("ɾ", "র"), ("ʔ", ""),
    ("iː", "ঈ"), ("uː", "ঊ"), ("ɔː", "অ"), ("ɑː", "আ"), ("ɜː", "আ"),
    ("æ", "অ্যা"), ("ə", "অ"), ("ʌ", "আ"), ("ɒ", "অ"), ("ɛ", "এ"),
    ("ɪ", "ই"), ("i", "ই"), ("ʊ", "উ"), ("u", "উ"), ("e", "এ"),
    ("ɔ", "অ"), ("a", "আ"), ("o", "ও"),
    ("p", "প"), ("b", "ব"), ("t", "ট"), ("d", "ড"), ("k", "ক"),
    ("g", "গ"), ("f", "ফ"), ("v", "ভ"), ("s", "স"), ("z", "জ"),
    ("m", "ম"), ("n", "ন"), ("l", "ল"), ("r", "র"), ("h", "হ"),
    ("w", "ও"), ("j", "ইয়"),
]
_STRESS = ("ˈ", "ˌ", ".", "ː")


def ipa_to_bangla(ipa):
    """Approximate Bangla phonetic from an IPA string (no stress)."""
    if not ipa:
        return ""
    s = ipa.strip().strip("/").replace("ˈ", "").replace("ˌ", "")
    out, i = [], 0
    while i < len(s):
        matched = False
        for src, dst in _IPA_MAP:
            if s.startswith(src, i):
                out.append(dst)
                i += len(src)
                matched = True
                break
        if not matched:
            i += 1  # unknown symbol (e.g. ".") -- skip, never invent
    return "".join(out)


def _http_json(url, timeout=15):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def dictionary_lookup(word):
    """Free Dictionary API: (ipa, synonyms). Empty on any failure."""
    try:
        data = _http_json(
            f"https://api.dictionaryapi.dev/api/v2/entries/en/"
            f"{urllib.request.quote(word)}")
    except Exception:
        return "", []
    if not isinstance(data, list) or not data:
        return "", []
    entry = data[0]
    ipa = ""
    for ph in entry.get("phonetics", []) or []:
        if ph.get("text"):
            ipa = ph["text"]
            break
    if not ipa:
        ipa = entry.get("phonetic", "") or ""
    syns = []
    for meaning in entry.get("meanings", []) or []:
        for s in meaning.get("synonyms", []) or []:
            if s and s.lower() != word.lower() and s not in syns:
                syns.append(s)
        for d in meaning.get("definitions", []) or []:
            for s in d.get("synonyms", []) or []:
                if s and s.lower() != word.lower() and s not in syns:
                    syns.append(s)
    return ipa, syns


def datamuse(word, rel, limit=8):
    """Datamuse rel_syn / rel_ant. Empty list on any failure."""
    try:
        data = _http_json(
            f"https://api.datamuse.com/words?rel_{rel}="
            f"{urllib.request.quote(word)}&max={limit}")
    except Exception:
        return []
    return [d.get("word", "") for d in data if d.get("word")]


def datamuse_exists(form):
    """True when Datamuse lists `form` as a word (family check)."""
    try:
        data = _http_json(
            f"https://api.datamuse.com/words?sp="
            f"{urllib.request.quote(form)}&max=1")
    except Exception:
        return False
    return any((d.get("word", "") or "").lower() == form.lower()
               for d in data)


def word_family(word):
    """Morphological family, keeping only forms Datamuse confirms.

    Candidates are the standard inflections/derivations of the base
    form; a candidate that no dictionary lists is dropped, never
    kept on a guess. When the lookup itself fails, the family is
    empty with a gap flag (the caller records it).
    """
    base = word.lower()
    cands = []
    if base.endswith("e"):
        stem = base[:-1]
        cands = [base, base + "s", stem + "ing", stem + "ed",
                 base + "ly", base + "ness", stem + "ation"]
    elif base.endswith("y") and len(base) > 2 and base[-2] not in "aeiou":
        stem = base[:-1]
        cands = [base, base + "s", stem + "ies", stem + "ied",
                 stem + "ying", base + "ly", base + "ness"]
    else:
        cands = [base, base + "s", base + "es", base + "ed",
                 base + "ing", base + "ly", base + "ness",
                 base + "ment"]
    kept = [c for c in dict.fromkeys(cands) if datamuse_exists(c)]
    return kept


def load_story_text(story_dirs):
    """Verbatim text (headline + fact quotes + body) per run dir.

    Returns [(kind, items_file, text)] with kind "quote" (headline +
    verified fact quotes -- clean, checked sentences) or "body"
    (article body -- noisier, site chrome leaks in). Collocation
    windows are taken from quotes first and only fall back to bodies,
    so the patterns stay readable.
    """
    texts = []
    for d in story_dirs:
        d = Path(d)
        for f in sorted(d.glob("items-*.json")):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            for it in data.get("items", []) or []:
                parts = [it.get("headline", "")]
                for fact in it.get("facts", []) or []:
                    parts.append(fact.get("quote", ""))
                    parts.append(fact.get("what", ""))
                texts.append(("quote", f.name,
                              " ".join(p for p in parts if p)))
                texts.append(("body", f.name, it.get("body_text", "") or ""))
    return texts


# Windows containing these are site chrome / footer junk, never a
# collocation -- skip them rather than print them in the app.
_CHROME_MARKERS = ("©", "@", "google news", "fibre2fashion",
                   "submit your", "all rights reserved", "subscribe",
                   "newsletter", "most viewed", "staff correspondent")


def _windows(needle, texts, before=2, after=2, limit=3):
    """Verbatim windows around `needle` (case-insensitive, word-bound).

    Quotes first, bodies only as a fallback; chrome windows skipped.
    Returns up to `limit` distinct "… w1 w2 NEEDLE w3 w4 …" patterns,
    lowercased, with the needle in its story spelling. These are
    collocations traced to real newspaper text, not patterns from a
    book: every window records which items file it came from.
    """
    pat = re.compile(r"\b" + re.escape(needle.lower()) + r"\b")
    out, seen = [], set()
    for kind in ("quote", "body"):
        for _kind, fname, text in texts:
            if _kind != kind:
                continue
            low = text.lower()
            for m in pat.finditer(low):
                start, end = m.start(), m.end()
                left = low[:start].split()
                right = low[end:].split()
                window = " ".join(left[-before:] + [low[start:end]] +
                                  right[:after])
                window = re.sub(r"\s+", " ", window).strip(" .,;:\"'()[]")
                if not window or window in seen:
                    continue
                if any(mark in window for mark in _CHROME_MARKERS):
                    continue
                seen.add(window)
                out.append({"pattern": window, "from": fname})
                if len(out) >= limit:
                    return out
    return out


def enrich_word(word, texts):
    """Enrichment entry for one word. Gap-flagged, never invented."""
    ipa, dict_syns = dictionary_lookup(word)
    syns = dict_syns or datamuse(word, "syn")
    ants = datamuse(word, "ant")
    fam = word_family(word)
    wins = _windows(word, texts)
    gaps = []
    if not ipa:
        gaps.append("no IPA from Free Dictionary API")
    if not syns:
        gaps.append("no synonyms from Free Dictionary API / Datamuse")
    if not fam:
        gaps.append("no word-family forms confirmed by Datamuse")
    if not wins:
        gaps.append("no collocation in recent kept stories")
    entry = {
        "ipa": ipa,
        "bangla_phonetic": ipa_to_bangla(ipa),
        "synonyms": "; ".join(syns[:6]),
        "antonyms": "; ".join(ants[:6]) if ants else "No direct antonym",
        "word_family": "; ".join(fam),
        "collocations": "; ".join(w["pattern"] for w in wins),
        "provenance": (
            "Free Dictionary API (IPA) + Datamuse (syn/ant), "
            f"auto-drafted {TODAY} -- hand-check required; "
            "collocations are verbatim windows from recent kept stories"
            + (f" ({'; '.join(sorted({w['from'] for w in wins}))})" if wins else "")),
    }
    if not entry["bangla_phonetic"] and ipa:
        gaps.append("Bangla phonetic could not be derived from IPA")
    if gaps:
        entry["enrichment_gap"] = "; ".join(gaps)
    return entry, gaps


_USAGE_KEYWORDS = [
    (("minister", "parliament", "election", "cabinet", "alliance"),
     "News; politics reporting"),
    (("bank", "fiscal", "monetary", "trade", "import", "export",
      "economy", "economic", "finance", "market", "tax", "budget"),
     "News; banking and economy reporting"),
    (("court", "legal", "law", "tribunal", "commission", "justice"),
     "News; legal reporting"),
    (("climate", "environment", "pollution", "energy", "power",
      "solar", "water"), "News; environment and energy reporting"),
    (("health", "education", "school"), "News; social reporting"),
    (("war", "defence", "security", "border", "foreign", "international",
      "united nations", "world bank"), "News; foreign-affairs reporting"),
]


def phrase_usage(phrase):
    low = phrase.lower()
    for keys, usage in _USAGE_KEYWORDS:
        if any(k in low for k in keys):
            return usage
    return "News reporting"


def enrich_phrase(phrase, texts):
    """Enrichment entry for one phrase. Gap-flagged, never invented."""
    wins = _windows(phrase, texts)
    gaps = []
    if not wins:
        gaps.append("no collocation in recent kept stories")
    entry = {
        "collocations": "; ".join(w["pattern"] for w in wins),
        "provenance": (
            "auto-drafted " + TODAY + " -- hand-check required; "
            "collocations are verbatim windows from recent kept stories"
            + (f" ({'; '.join(sorted({w['from'] for w in wins}))})" if wins else "")),
        "usage": phrase_usage(phrase),
    }
    if gaps:
        entry["enrichment_gap"] = "; ".join(gaps)
    return entry, gaps


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    return path


def cmd_audit(args):
    bank = _load(BANK_PATH)
    enr = _load(ENRICHMENT_PATH)
    words, phrases = enr.get("words", {}), enr.get("phrases", {})
    fields = ["ipa", "bangla_phonetic", "synonyms", "antonyms",
              "word_family", "collocations"]
    w_gaps, p_gaps = [], []
    for w in bank.get("words", []):
        k = (w.get("w") or "").lower()
        e = words.get(k)
        if e is None:
            w_gaps.append((k, "MISSING ENTRY"))
            continue
        missing = [f for f in fields if not (e.get(f) or "").strip()]
        if missing:
            w_gaps.append((k, "empty: " + ",".join(missing)))
        elif e.get("enrichment_gap"):
            w_gaps.append((k, "flagged: " + e["enrichment_gap"]))
    for p in bank.get("phrases", []):
        k = (p.get("p") or "").lower()
        e = phrases.get(k)
        if e is None:
            p_gaps.append((k, "MISSING ENTRY"))
            continue
        if not (e.get("collocations") or "").strip():
            p_gaps.append((k, "empty collocations"))
        elif e.get("enrichment_gap"):
            p_gaps.append((k, "flagged: " + e["enrichment_gap"]))
    print(f"bank words: {len(bank.get('words', []))} "
          f"(enrichment entries: {len(words)}); word gaps: {len(w_gaps)}")
    for k, why in w_gaps:
        print(f"  WORD GAP {k}: {why}")
    print(f"bank phrases: {len(bank.get('phrases', []))} "
          f"(enrichment entries: {len(phrases)}); "
          f"phrase gaps: {len(p_gaps)}")
    for k, why in p_gaps:
        print(f"  PHRASE GAP {k}: {why}")
    if args.json:
        _save(args.json, {"words": len(bank.get("words", [])),
                          "word_gaps": w_gaps,
                          "phrases": len(bank.get("phrases", [])),
                          "phrase_gaps": p_gaps})
    return 0


def _story_dirs(args):
    dirs = []
    for pat in args.story_dirs:
        dirs.extend(sorted(Path(".").glob(pat)) if "*" in pat
                    else [Path(pat)])
    return [d for d in dirs if d.is_dir()]


def cmd_draft(args):
    draft = _load(args.draft)
    texts = load_story_text(_story_dirs(args))
    print(f"[enrich] story text from {len(texts)} kept-item sets")
    out_words, out_phrases, gaps = {}, {}, []
    for rec in draft:
        if args.kind == "words":
            key = (rec.get("w") or "").strip().lower()
            if not key:
                continue
            entry, g = enrich_word(key, texts)
            out_words[key] = entry
        else:
            key = (rec.get("p") or "").strip().lower()
            if not key:
                continue
            entry, g = enrich_phrase(key, texts)
            out_phrases[key] = entry
        if g:
            gaps.append((key, "; ".join(g)))
        print(f"  {key}: "
              + ("GAP -- " + "; ".join(g) if g else "complete"))
    payload = {"words": out_words, "phrases": out_phrases}
    _save(args.out, payload)
    print(f"[enrich] wrote {args.out}: "
          f"{len(out_words)} words, {len(out_phrases)} phrases, "
          f"{len(gaps)} gap-flagged")
    print("[enrich] DRAFT -- hand-check required before --apply "
          "(especially Bangla phonetic and collocations).")
    return 0


def cmd_fill_phrase_gaps(args):
    bank = _load(BANK_PATH)
    enr = _load(ENRICHMENT_PATH)
    phrases = enr.get("phrases", {})
    texts = load_story_text(_story_dirs(args))
    missing = [(p.get("p") or "").strip().lower()
               for p in bank.get("phrases", [])
               if (p.get("p") or "").strip().lower() not in phrases]
    print(f"[enrich] {len(missing)} bank phrases lack enrichment entries")
    out, gaps = {}, []
    for key in missing:
        entry, g = enrich_phrase(key, texts)
        out[key] = entry
        if g:
            gaps.append(key)
    _save(args.out, {"words": {}, "phrases": out})
    print(f"[enrich] wrote {args.out}: {len(out)} phrase entries, "
          f"{len(gaps)} gap-flagged (no story collocation found)")
    return 0


def cmd_apply(args):
    """Apply bank additions + enrichment additions, with backups.

    Refuses when any new bank word/phrase has NO enrichment entry
    in the enrichment-draft -- that is the by-construction guarantee.
    Entries may be gap-flagged (fields empty + enrichment_gap), but
    they must exist and the gaps must be listed in the report.
    """
    bank_draft = _load(args.bank_draft)
    enr_draft = _load(args.enrichment_draft)
    bank = _load(BANK_PATH)
    enr = _load(ENRICHMENT_PATH)
    kind = args.kind
    bank_key = "words" if kind == "words" else "phrases"
    head_key = "w" if kind == "words" else "p"
    enr_key = bank_key
    new_entries = enr_draft.get(enr_key, {}) or {}
    missing_enr = []
    for rec in bank_draft:
        k = (rec.get(head_key) or "").strip().lower()
        if k and k not in new_entries and k not in enr.get(enr_key, {}):
            missing_enr.append(k)
    if missing_enr:
        print(f"[enrich] REFUSING to apply: {len(missing_enr)} new "
              f"{kind} have no enrichment entry: "
              f"{', '.join(missing_enr)}")
        print("[enrich] Run `draft` first -- every new word/phrase "
              "needs an enrichment entry (complete or gap-flagged).")
        return 2
    today = date.today().isoformat()
    bak_bank = BANK_PATH.with_suffix(f".json.bak-{today}")
    bak_enr = ENRICHMENT_PATH.with_suffix(f".json.bak-{today}")
    for src, dst in ((BANK_PATH, bak_bank), (ENRICHMENT_PATH, bak_enr)):
        dst.write_bytes(src.read_bytes())
    existing = {(r.get(head_key) or "").strip().lower()
                for r in bank[bank_key]}
    added_bank, added_enr, gaps = [], [], []
    for rec in bank_draft:
        k = (rec.get(head_key) or "").strip().lower()
        if not k or k in existing:
            continue
        bank[bank_key].append(rec)
        existing.add(k)
        added_bank.append(k)
    for k, entry in new_entries.items():
        if k in enr.get(enr_key, {}):
            continue
        enr.setdefault(enr_key, {})[k] = entry
        added_enr.append(k)
        if entry.get("enrichment_gap"):
            gaps.append((k, entry["enrichment_gap"]))
    _save(BANK_PATH, bank)
    _save(ENRICHMENT_PATH, enr)
    # Verify: counts moved, no dupes, every new entry has bn + def.
    bank2 = _load(BANK_PATH)
    heads = [(r.get(head_key) or "").strip().lower()
             for r in bank2[bank_key]]
    assert len(heads) == len(set(heads)), "duplicate headwords after apply"
    need = "def" if kind == "words" else "explanation"
    bad = [r for r in bank2[bank_key]
           if not (r.get("bn") or "").strip()
           or not (r.get(need) or "").strip()]
    assert not bad, f"entries missing bn/{need}: {bad[:3]}"
    enr2 = _load(ENRICHMENT_PATH)
    still_missing = [k for k in added_bank
                     if k not in enr2.get(enr_key, {})]
    assert not still_missing, f"enrichment missing after apply: {still_missing}"
    lines = [f"# Top-up apply — {kind} — {today}", "",
             f"- Bank: {len(bank[bank_key]) - len(added_bank)} -> "
             f"{len(bank[bank_key])} (+{len(added_bank)}: "
             f"{', '.join(added_bank) or 'none'})",
             f"- Enrichment: +{len(added_enr)} entries "
             f"({', '.join(added_enr) or 'none'})",
             f"- Gap-flagged (fields empty WITH a recorded reason, "
             f"never invented): {len(gaps)}",
             ] + [f"  - {k}: {why}" for k, why in gaps] + [
             f"- Backups: {bak_bank.name}, {bak_enr.name}",
             f"- Verified: no duplicate headwords; every entry has bn "
             f"and {need}; every new {kind[:-1]} has an enrichment entry.",
             ""]
    report = Path(args.report) if args.report else None
    if report:
        report.write_text("\n".join(lines), encoding="utf-8")
        print(f"[enrich] report: {report}")
    print("\n".join(lines))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Nirjas enrichment top-up")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("audit", help="list bank vs enrichment gaps")
    p.add_argument("--json", default="")
    p.set_defaults(fn=cmd_audit)
    p = sub.add_parser("draft", help="draft enrichment for a bank draft")
    p.add_argument("--kind", choices=["words", "phrases"], required=True)
    p.add_argument("--draft", required=True)
    p.add_argument("--story-dirs", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_draft)
    p = sub.add_parser("fill-phrase-gaps",
                       help="draft enrichment for bank phrases lacking it")
    p.add_argument("--story-dirs", nargs="+", required=True)
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_fill_phrase_gaps)
    p = sub.add_parser("apply", help="apply bank + enrichment additions")
    p.add_argument("--kind", choices=["words", "phrases"], required=True)
    p.add_argument("--bank-draft", required=True)
    p.add_argument("--enrichment-draft", required=True)
    p.add_argument("--report", default="")
    p.set_defaults(fn=cmd_apply)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
