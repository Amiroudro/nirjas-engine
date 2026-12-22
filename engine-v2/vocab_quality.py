#!/usr/bin/env python3
"""Phase 5 vocabulary quality (shadow 2026-12-20, promoted 2026-12-21).

Deterministic validators + Step 10 vocab improvements.  Promoted
individually per ADR-0006 after the Dec 21 live day verified and
Rudro approved the phrase rubric (syllabus/exam relevance +
authentic context + collocation; proper-noun/event labels
quarantined): example ranking, prerequisite ordering, phrase guard
and spaced revision are wired into step10_vocab.build_vocab behind
flags that now default ON; "=0" is the per-fix rollback restoring
incumbent behaviour for that fix only.  Audit logging stays shadow.

Flags:
  NIRJAS_VOCAB_QUALITY_SHADOW  audit logging only (default OFF)
  NIRJAS_VOCAB_EXAMPLE_RANK    rank/repair examples (default ON, 0=off)
  NIRJAS_VOCAB_PREREQ_ORDER    prerequisite ordering (default ON, 0=off)
  NIRJAS_VOCAB_PHRASE_GUARD    phrase rubric guard (default ON, 0=off)
  NIRJAS_VOCAB_REVISION_SPACED spaced revision (default ON, 0=off)

Word standard enforced by the validators (Rudro's gate, 2026-12-10,
as recorded in rules/word-gate-2026-12-10.json):
  exam_hits > 0            -> KEEP (past papers always win)
  family root in easy set  -> KILL (form of an easier word)
  lemma in TOP_1500        -> KILL
  lemma in TOP_3000        -> DEMOTE if hard_sense or zipf < 4.6 else KILL
  otherwise                -> KEEP
  examples: usable paragraph sentence, >= 8 real words, never
            headline-only, never site chrome / boilerplate
  reuse:    words >= 14 days after last use; phrases never repeat
  counts:   fewer than 20 words is fine, never pad

No LLM, no human labelling, stdlib only.  Sense correctness is scored
deterministically (definition/synonym keyword evidence in the example
context) and reported as a score, never as a fabricated verdict.
"""
import copy
import os
import re
from datetime import date as _date

import step10_vocab as _s10

FLAGS = (
    "NIRJAS_VOCAB_QUALITY_SHADOW",
    "NIRJAS_VOCAB_EXAMPLE_RANK",
    "NIRJAS_VOCAB_PREREQ_ORDER",
    "NIRJAS_VOCAB_PHRASE_GUARD",
    "NIRJAS_VOCAB_REVISION_SPACED",
)
# Promoted 2026-12-21 (ADR-0006): default ON, rollback "=0".
# QUALITY_SHADOW (audit logging) was not in the promotion list and
# stays default OFF ("1" enables).
FLAG_DEFAULTS = {
    "NIRJAS_VOCAB_QUALITY_SHADOW": "0",
    "NIRJAS_VOCAB_EXAMPLE_RANK": "1",
    "NIRJAS_VOCAB_PREREQ_ORDER": "1",
    "NIRJAS_VOCAB_PHRASE_GUARD": "1",
    "NIRJAS_VOCAB_REVISION_SPACED": "1",
}


def flag_enabled(name, environ=None):
    """Promoted flags: on unless explicitly "0" (rollback).
    Shadow flags: on only when explicitly "1"."""
    env = os.environ if environ is None else environ
    default = FLAG_DEFAULTS.get(name, "0")
    value = env.get(name, default)
    return value != "0" if default == "1" else value == "1"


# ---------------------------------------------------------------- text utils
_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")
_STOP = frozenset(
    "the a an and or of to in for on with by as at from is are was were "
    "be been being it its this that these those something someone "
    "especially often usually relating connected used use using made "
    "make makes way ways thing things person people".split())
_ZERO_WIDTH = "​‌‍⁠﻿"
# Site chrome / boilerplate that is never a teaching example, even when
# it is a grammatical sentence (Dec 19 'liable' copyright footer,
# Dec 20 'robust' ad banner).
_BOILERPLATE = (
    "any reproduction of our content", "copyright infringement",
    "all rights reserved", "ad monetization", "blazing-fast frontend",
    "subscribe to", "sign up for", "read more:", "follow us on",
    "advertisement", "sponsored content",
)
_TIMESTAMP_RE = _s10._TIMESTAMP_RE


def tokens(text):
    return _WORD_RE.findall(text or "")


def real_word_count(text):
    """Words that carry meaning: alphabetic tokens of length >= 2,
    plus single letters only when they are real words (a/I)."""
    return sum(1 for t in tokens(text)
               if len(t) >= 2 or t.lower() in ("a", "i"))


def _stem(w):
    w = w.lower().strip("'-")
    for suf in ("isation", "ization", "ations", "ation", "ingly",
                "edly", "ing", "ies", "ied", "es", "ed", "ly", "s"):
        if w.endswith(suf) and len(w) > len(suf) + 2:
            return w[:-len(suf)] + ("y" if suf in ("ies", "ied") else "")
    return w


def _content_stems(text, exclude=()):
    ex = {_stem(e) for e in exclude}
    return {_stem(t) for t in tokens(text)
            if t.lower() not in _STOP and len(t) >= 3
            and _stem(t) not in ex}


# ------------------------------------------------------------------- gate
def gate_outcome(record):
    """Recompute Rudro's gate outcome from a gate-file record.

    Returns KEEP/DEMOTE/KILL, or None when the record is missing the
    fields needed to decide (never invent exam_hits/zipf)."""
    if not record:
        return None
    if (record.get("exam_hits") or 0) > 0:
        return "KEEP"
    if record.get("family_root"):
        return "KILL"
    if record.get("in_top1500"):
        return "KILL"
    if record.get("in_top3000"):
        zipf = record.get("zipf")
        if record.get("hard_sense") or (zipf is not None and zipf < 4.6):
            return "DEMOTE"
        return "KILL"
    return "KEEP"


def load_gate_records(path=None):
    """word -> full gate record (exam_hits/zipf/hard_sense/tiers)."""
    import json
    from pathlib import Path
    p = Path(path) if path else _s10.GATE_PATH
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return {str(r.get("word", "")).strip().lower(): r
            for r in data.get("words", []) or [] if r.get("word")}


# ------------------------------------------------------------- example checks
def _headword_occurrences(headword, example):
    """[(start, matched_text)] whole-word occurrences, case-insensitive."""
    return [(m.start(), m.group(0)) for m in re.finditer(
        r"\b" + re.escape(headword) + r"\b", example or "", re.IGNORECASE)]


def _proper_name_only(headword, example):
    """True when every occurrence sits inside a capitalised proper
    name / job title ("Society of Physical Medicine and
    Rehabilitation", "House Oversight Committee", "Regional Advisor
    for Migration and Protection") — the sentence teaches the name,
    not the word's meaning."""
    occ = _headword_occurrences(headword, example)
    if not occ:
        return False
    for start, matched in occ:
        if not matched[:1].isupper():
            return False
        # Sentence-initial capital is normal prose; a common-noun
        # headword capitalised mid-sentence is being used as a name
        # or title ("Society of Physical Medicine and
        # Rehabilitation", "House Oversight Committee").
        before = example[:start].rstrip(" \"“'‘(")
        if not before or before.endswith((".", "!", "?", ":", "\n")):
            return False
    return True


def example_defects(headword, example, headline=""):
    """Deterministic defect codes for one example sentence."""
    out = []
    ex = (example or "").strip()
    if not ex:
        return ["EXAMPLE_EMPTY"]
    if real_word_count(ex) < 8:
        out.append("EXAMPLE_SHORT")
    norm = " ".join(ex.split()).lower()
    if headline and norm == " ".join(headline.split()).lower():
        out.append("EXAMPLE_HEADLINE_ONLY")
    if "\n" in ex:
        out.append("EXAMPLE_GLUED_NEWLINE")
    if _TIMESTAMP_RE.search(ex) or re.search(
            r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|"
            r"Dec) \d{4}, \d{1,2}:\d{2} [AP]M\b", ex):
        out.append("EXAMPLE_TIMESTAMP")
    if len(ex) > _s10._MAX_EXAMPLE_LEN:
        out.append("EXAMPLE_OVERLONG")
    # More than one sentence glued together (phrase examples taken
    # from unsplit fact quotes: headline + dateline + sentence).
    # Honorifics ("Dr. ANM ...") are not sentence boundaries.
    deabbr = re.sub(r"\b(Dr|Mr|Mrs|Ms|Prof|Sr|Jr|St)\.\s", r"\1 ", ex)
    if len(_s10._sentences(deabbr)) > 1:
        out.append("EXAMPLE_MULTI_SENTENCE")
    if any(c in ex for c in _ZERO_WIDTH):
        out.append("EXAMPLE_ZERO_WIDTH")
    low = ex.lower()
    if any(m in low for m in _BOILERPLATE):
        out.append("EXAMPLE_BOILERPLATE")
    if not _headword_occurrences(headword, ex):
        if headword.lower() in low:
            out.append("EXAMPLE_INFLECTED_ONLY")
        else:
            out.append("EXAMPLE_HEADWORD_ABSENT")
    elif _proper_name_only(headword, ex):
        out.append("EXAMPLE_PROPER_NAME_ONLY")
    if not re.search(r"[.!?][\"”'’)\]]?$", ex):
        out.append("EXAMPLE_NO_TERMINAL")
    if not _s10._is_good_example(ex) and not out:
        out.append("EXAMPLE_JUNK")
    return out


# Severe = the example cannot teach the word as shipped.
SEVERE_EXAMPLE = frozenset({
    "EXAMPLE_EMPTY", "EXAMPLE_SHORT", "EXAMPLE_HEADLINE_ONLY",
    "EXAMPLE_GLUED_NEWLINE", "EXAMPLE_TIMESTAMP", "EXAMPLE_OVERLONG",
    "EXAMPLE_MULTI_SENTENCE", "EXAMPLE_BOILERPLATE",
    "EXAMPLE_HEADWORD_ABSENT", "EXAMPLE_PROPER_NAME_ONLY",
    "EXAMPLE_JUNK",
})


def sense_evidence_score(headword, definition, synonyms, example):
    """0..1 deterministic sense evidence: share of definition content
    stems (plus synonym stems) that also appear in the example.

    0 does not prove the sense is wrong (a good example need not
    repeat the definition); it means the example carries no
    machine-checkable evidence for the taught sense, so it ranks
    below an example that does."""
    keys = _content_stems(definition, exclude=[headword])
    keys |= _content_stems((synonyms or "").replace(";", " "),
                           exclude=[headword])
    if not keys:
        return 0.0
    ctx = _content_stems(example, exclude=[headword])
    return round(len(keys & ctx) / len(keys), 3)


def example_quality_score(headword, example, definition="",
                          synonyms="", collocations="", headline=""):
    """0..100 ranking score for candidate examples of one headword."""
    defects = example_defects(headword, example, headline)
    score = 100.0
    for d in defects:
        score -= 45 if d in SEVERE_EXAMPLE else 12
    n = real_word_count(example)
    if n < 8:
        score -= (8 - n) * 4
    elif n > 40:
        score -= min(15, (n - 40) // 4)
    score += 20 * sense_evidence_score(headword, definition, synonyms,
                                       example)
    # A taught collocation actually used in the example is evidence
    # the sentence shows the word in its exam pattern.
    low = (example or "").lower()
    for seg in (collocations or "").split(";"):
        seg = seg.strip().lower()
        if seg and headword.lower() in seg and seg in low:
            score += 8
            break
    return round(max(0.0, min(120.0, score)), 1)


# --------------------------------------------------------- collocation checks
_DANGLING = frozenset("of to in for with on at by from and or the a an "
                      "over under into across titled".split())


def collocation_defects(headword, collocations):
    """Defect codes for a collocations field ("a; b; c")."""
    field = (collocations or "").strip()
    if not field:
        return ["COLLOCATION_EMPTY"]
    out = []
    for seg in field.split(";"):
        s = seg.strip()
        if not s:
            continue
        toks = tokens(s)
        if len(toks) > 8 or re.search(r"[.!?][\"”'’)\]]?(\s|$)", s):
            out.append("COLLOCATION_SENTENCE_FRAGMENT")
        elif len(toks) > 4 and s.split()[-1].strip(".,;:%)\"”'").lower() \
                in _DANGLING:
            # "controversy over" is a real pattern; "a corruption
            # case filed by" is a truncated extraction.
            out.append("COLLOCATION_DANGLING")
        elif headword.lower() not in s.lower().replace("-", " ") and \
                _stem(headword) not in {_stem(t) for t in toks}:
            out.append("COLLOCATION_NO_HEADWORD")
    return sorted(set(out))


def clean_collocations(headword, collocations):
    """Shadow repair: keep only well-formed segments; never invent."""
    kept = []
    for seg in (collocations or "").split(";"):
        s = seg.strip()
        if s and not collocation_defects(headword, s):
            kept.append(s)
    return "; ".join(kept)


# ------------------------------------------------------------ prerequisites
# Derivation rules beyond step10's family-kill suffixes: these map a
# harder derivative to the easier base a learner should meet first.
# A prerequisite is only emitted when the base is teachable (in the
# word bank) or is named in the record's own word-family field.
_PREREQ_RULES = (
    ("ification", ("ify",)),
    ("isation", ("ise", "ize")),
    ("ization", ("ize", "ise")),
    ("ation", ("ate", "e", "")),
    ("ition", ("ite", "e")),
    ("ution", ("ute",)),
    ("usion", ("ude",)),
    ("sion", ("de", "d", "")),
    ("tion", ("t", "te", "")),
    ("ment", ("", "e")),
    ("ance", ("", "e")),
    ("ence", ("", "e")),
    ("ity", ("e", "")),
    ("ism", ("",)),
    ("ist", ("",)),
    ("ness", ("",)),
    ("ship", ("",)),
    ("hood", ("",)),
    ("ful", ("",)),
    ("less", ("",)),
    ("ous", ("", "e")),
    ("ive", ("e", "")),
    ("able", ("", "e")),
    ("ible", ("",)),
    ("al", ("", "e")),
    ("ic", ("", "y")),
    ("er", ("", "e")),
    ("or", ("e", "")),
)


def prerequisite_candidates(word):
    w = word.lower()
    out = set(_s10._root_candidates(w))
    for suffix, adds in _PREREQ_RULES:
        if w.endswith(suffix) and len(w) > len(suffix) + 2:
            stem = w[:-len(suffix)]
            for add in adds:
                cand = stem + add
                if len(cand) >= 3 and cand != w:
                    out.add(cand)
    # diversify -> diversification is the -ify/-ification pair above;
    # liable -> liability and similar -ble/-bility pairs:
    if w.endswith("bility"):
        out.add(w[:-6] + "ble")
    return out


def prerequisites(word, family_field="", bank_words=()):
    """requires:[word] — easier family members to teach first.

    Sources, in order: the record's word-family field (a shorter
    base form listed there), then derivation candidates that exist
    in the teachable bank.  Bases that are neither in the bank nor
    in the family field are not invented as prerequisites."""
    w = word.lower()
    bank = {b.lower() for b in bank_words}
    fam = [x.strip().lower() for x in (family_field or "").split(";")
           if x.strip()]
    req = []
    for f in fam:
        # Base forms only: "embezzle" is a prerequisite of
        # "embezzlement"; its inflections "embezzled/embezzling"
        # are not separate teaching steps.
        if f != w and len(f) < len(w) and " " not in f \
                and not f.startswith(w) \
                and not f.endswith(("ed", "ing")):
            req.append(f)
    for cand in sorted(prerequisite_candidates(w)):
        if cand in bank and cand not in req:
            req.append(cand)
    return req


def order_by_prerequisites(words, bank_words=(), taught_before=()):
    """Stable topological order: an easier family member in the same
    list is taught before its harder derivative.  Words whose
    prerequisite was already taught (taught_before) or is absent
    keep their relative order.  Returns (ordered, unmet) where
    unmet maps headword -> prerequisites neither taught nor listed."""
    taught = {t.lower() for t in taught_before}
    by_name = {w["Headword / phrase"].lower(): w for w in words}
    reqs = {name: prerequisites(name, w.get("Word family / derivatives",
                                            ""), bank_words)
            for name, w in by_name.items()}
    ordered, done, pending = [], set(), list(words)
    while pending:
        progressed = False
        for w in list(pending):
            name = w["Headword / phrase"].lower()
            blockers = [r for r in reqs[name]
                        if r in by_name and r not in done]
            if not blockers:
                ordered.append(w)
                done.add(name)
                pending.remove(w)
                progressed = True
        if not progressed:  # cycle: keep original order, never drop
            ordered.extend(pending)
            break
    unmet = {name: [r for r in rs if r not in taught and r not in by_name]
             for name, rs in reqs.items()}
    return ordered, {k: v for k, v in unmet.items() if v}


# ---------------------------------------------------------------- phrase guard
# Phrases that carry no exam vocabulary value as taught items:
# proper names, place names, and transparent noun+noun labels whose
# meaning is just the sum of two easy words.  Curated from the
# Dec 17-20 audit; shadow-only, promotion needs Rudro's call.
SHADOW_PHRASE_BLOCKLIST = frozenset({
    "west bengal", "ganges water", "sharing treaty", "bcs examination",
    "fish production", "mother language", "victory day",
    "over the past", "least developed", "developed country",
    "direct investment", "economic development", "public safety",
    "information technology", "foreign policy",
})


# ---------------------------------------------------------------- phrase rubric
# Rudro-approved value bar (2026-12-21): a taught phrase must earn its
# slot on (1) syllabus/exam relevance, (2) authentic context (a real
# article sentence that shows the meaning), and (3) collocation (a
# learnable pattern, not just two words side by side).
# Proper-noun / event labels are quarantined outright: they teach a
# name, not vocabulary ("victory day", "west bengal", an institution
# or place label used capitalised in every example).
PHRASE_RUBRIC_BAR = 45.0
_EVENT_LABEL_WORDS = frozenset(
    "day festival anniversary celebration parade fair expo summit "
    "conference ceremony".split())
# Grammar-pattern phrases carry direct BCS/Bank English value
# (phrasal verbs, prepositional and linking patterns are tested as
# patterns, not as topic vocabulary).
_GRAMMAR_TYPES = frozenset({
    "Phrasal verb", "Prepositional phrase", "Linking phrase",
    "Adverbial phrase", "Adjective phrase"})
_TAXONOMY_KEYWORDS = None


def _taxonomy_keywords():
    """English syllabus keywords from docs/taxonomy/{bcs,bank}.json
    (node keyword lexicons).  Empty when the taxonomy is absent --
    the rubric then relies on its other signals, never invents."""
    global _TAXONOMY_KEYWORDS
    if _TAXONOMY_KEYWORDS is not None:
        return _TAXONOMY_KEYWORDS
    import json
    from pathlib import Path
    here = Path(__file__).resolve().parent
    kws = set()
    for base in (here.parent / "docs" / "taxonomy", here / "taxonomy"):
        for name in ("bcs.json", "bank.json"):
            try:
                data = json.loads((base / name).read_text(
                    encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for node in data.get("nodes", []) or []:
                for kw in (node.get("keywords", {}) or {}).get(
                        "en", []) or []:
                    kw = str(kw).strip().lower()
                    if kw:
                        kws.add(kw)
    _TAXONOMY_KEYWORDS = frozenset(kws)
    return _TAXONOMY_KEYWORDS


def _phrase_proper_label(phrase, examples):
    """True when the phrase is used as a proper name / event label:
    an event word in the phrase itself, or every example occurrence
    capitalised mid-sentence (a name/title, not common vocabulary)."""
    p = phrase.lower()
    if set(p.split()) & _EVENT_LABEL_WORDS and p not in (
            "day to day",):
        return True
    occ = []
    for ex in examples or []:
        for m in re.finditer(r"\b" + re.escape(phrase) + r"s?\b",
                             ex or "", re.IGNORECASE):
            before = (ex or "")[:m.start()].rstrip(" \"\u201c'\u2018(")
            sentence_initial = (not before or before.endswith(
                (".", "!", "?", ":", "\n")))
            occ.append((m.group(0), sentence_initial))
    if not occ:
        return False
    return all(not initial and any(c.isupper() for c in text)
               and text[:1].isupper()
               for text, initial in occ)


def phrase_rubric(phrase, entry=None, enrichment=None, examples=(),
                  collocations="", hits=1, headline=""):
    """Grade one phrase candidate under Rudro's rubric.

    entry: bank entry {p,type,bn,explanation}; enrichment: curated
    {collocations,usage,exam_value}; examples: candidate example
    sentences from today's articles; hits: articles containing it.
    Returns {score 0..100, tier keep|below_bar|quarantine,
    components {syllabus, context, collocation}, reasons [...]}.
    Deterministic; no invented exam data -- syllabus relevance is a
    taxonomy-keyword match, reported as such."""
    entry = entry or {}
    enrichment = enrichment or {}
    p = phrase.lower().strip()
    reasons = []
    if p in SHADOW_PHRASE_BLOCKLIST:
        return {"score": 0.0, "tier": "quarantine",
                "components": {"syllabus": 0.0, "context": 0.0,
                               "collocation": 0.0},
                "reasons": ["curated low-value blocklist"]}
    if _phrase_proper_label(phrase, examples):
        return {"score": 0.0, "tier": "quarantine",
                "components": {"syllabus": 0.0, "context": 0.0,
                               "collocation": 0.0},
                "reasons": ["proper-noun/event label"]}

    # (1) Syllabus / exam relevance, 0..40.
    syllabus = 0.0
    text = (p + " " + (entry.get("explanation", "") or "")).lower()
    kws = _taxonomy_keywords()
    matched = [kw for kw in kws
               if re.search(r"\b" + re.escape(kw) + r"\b", text)]
    if matched:
        syllabus += 24.0
        reasons.append("syllabus keyword: " + sorted(matched)[0])
    if entry.get("type", "") in _GRAMMAR_TYPES:
        syllabus += 22.0
        reasons.append("grammar pattern (" + entry.get("type", "")
                       + ")")
    # A content word outside the easy lists carries vocabulary value;
    # two transparent easy words ("fish production") carry little.
    content = [t for t in p.split()
               if t not in _STOP and len(t) >= 3]
    top3000 = _s10.load_top3000()
    hard = [t for t in content if t not in top3000]
    if hard:
        syllabus += 10.0
        reasons.append("non-easy word: " + hard[0])
    elif content:
        reasons.append("transparent easy words only")
    exam_value = str(enrichment.get("exam_value", "") or "").strip()
    if exam_value and exam_value.lower() not in (
            "medium", "general", "news"):
        syllabus += 6.0
        reasons.append("exam_value on record")
    syllabus = min(40.0, syllabus)

    # (2) Authentic context, 0..30: real, non-severe example
    # sentence(s) that show the phrase in use.
    context = 0.0
    exs = [e for e in (examples or []) if (e or "").strip()]
    usable = [e for e in exs
              if not (SEVERE_EXAMPLE & set(
                  example_defects(phrase, e, headline)))]
    if usable:
        context += 16.0
        best = max(example_quality_score(
            phrase, e, entry.get("explanation", ""), "",
            collocations, headline) for e in usable)
        context += 8.0 * max(0.0, min(1.0, best / 100.0))
        if len({e.strip().lower() for e in usable}) >= 2:
            context += 4.0
            reasons.append("two authentic examples")
    else:
        reasons.append("no usable authentic example")
    if hits >= 2:
        context += 2.0
    context = min(30.0, context)

    # (3) Collocation, 0..30: a clean, learnable pattern on record.
    collocation = 0.0
    field = collocations or enrichment.get("collocations", "") or ""
    clean = clean_collocations(phrase, field)
    if clean:
        collocation += 18.0
        if p in clean.lower():
            collocation += 8.0
            reasons.append("collocation pattern on record")
    elif field.strip():
        collocation += 4.0
        reasons.append("collocation field present but unclean")
    else:
        reasons.append("no collocation on record")
    usage = str(enrichment.get("usage", "") or "").strip()
    if usage and usage.lower() not in ("general", "news reporting"):
        collocation += 4.0
    collocation = min(30.0, collocation)

    score = round(syllabus + context + collocation, 1)
    tier = "keep" if score >= PHRASE_RUBRIC_BAR else "below_bar"
    if tier == "below_bar":
        reasons.append("score %.1f below bar %.0f"
                       % (score, PHRASE_RUBRIC_BAR))
    return {"score": score, "tier": tier,
            "components": {"syllabus": round(syllabus, 1),
                           "context": round(context, 1),
                           "collocation": round(collocation, 1)},
            "reasons": reasons}


def phrase_defects(phrase, examples, collocations="", headline="",
                   other_phrases=()):
    out = []
    p = phrase.lower()
    if p in SHADOW_PHRASE_BLOCKLIST:
        out.append("PHRASE_LOW_VALUE")
    for other in other_phrases:
        o = other.lower()
        if o == p:
            continue
        # Substring overlap, or adjacent fragments of one longer
        # phrase ("least developed" + "developed country" are both
        # fragments of "least developed country").
        pw, ow = p.split(), o.split()
        fragment = any(
            (pw[-k:] == ow[:k] or ow[-k:] == pw[:k])
            and all(len(t) >= 6 for t in pw[-k:])
            for k in range(1, min(len(pw), len(ow)) + 1))
        if p in o or o in p or fragment:
            out.append("PHRASE_OVERLAP")
            break
    exs = [e for e in examples if (e or "").strip()]
    if len(exs) < 2:
        out.append("PHRASE_EXAMPLE2_MISSING")
    if len(exs) == 2 and " ".join(exs[0].split()).lower() == \
            " ".join(exs[1].split()).lower():
        out.append("PHRASE_EXAMPLE_DUPLICATE")
    for e in exs:
        out.extend(example_defects(phrase, e, headline))
    out.extend(collocation_defects(phrase, collocations))
    return sorted(set(out))


# ------------------------------------------------------------------- auditing
def _defect(code, section, item, detail=""):
    return {"code": code, "section": section, "item": item,
            "detail": detail}


def audit_vocab(vocab, date="", gate_records=None, bank_words=(),
                history_words=None, history_phrases=None,
                taught_before=()):
    """Audit one day's {words, phrases, revision_words}.

    history_words/history_phrases: name -> sorted list of prior
    edition dates (strictly before `date`).  Returns counts per
    defect code, the defect list, and per-word sense scores."""
    gate_records = gate_records or {}
    history_words = history_words or {}
    history_phrases = history_phrases or {}
    defects, sense_scores = [], {}
    words = vocab.get("words", []) or []
    phrases = vocab.get("phrases", []) or []
    revision = vocab.get("revision_words", []) or []
    today = _date.fromisoformat(date) if date else None

    seen = set()
    for w in words:
        h = w["Headword / phrase"].lower()
        if h in seen:
            defects.append(_defect("WORD_DUPLICATE_IN_DAY", "words", h))
        seen.add(h)
        rec = gate_records.get(h)
        if rec is None:
            defects.append(_defect(
                "GATE_RECORD_MISSING", "words", h,
                "no exam_hits/zipf/hard_sense on record; gate "
                "compliance unverifiable"))
        else:
            outcome = gate_outcome(rec)
            if outcome in ("DEMOTE", "KILL"):
                defects.append(_defect("GATE_" + outcome + "_SELECTED",
                                       "words", h, rec.get("reason", "")))
            if rec.get("outcome") and outcome != rec["outcome"]:
                defects.append(_defect(
                    "GATE_RECORD_INCONSISTENT", "words", h,
                    "stored %s recomputed %s" % (rec["outcome"], outcome)))
        for code in example_defects(h, w.get("Original example", ""),
                                    w.get("Article headline", "")):
            defects.append(_defect(code, "words", h))
        for code in collocation_defects(
                h, w.get("Collocations / patterns", "")):
            defects.append(_defect(code, "words", h))
        fam = [x.strip().lower() for x in
               (w.get("Word family / derivatives", "") or "").split(";")
               if x.strip()]
        if fam and all(f == h or f.startswith(h) for f in fam):
            defects.append(_defect("FAMILY_FIELD_TRIVIAL", "words", h,
                                   "; ".join(fam)))
        for field in ("IPA", "Bangla phonetic", "Bangla meaning",
                      "English definition"):
            if not str(w.get(field, "")).strip():
                defects.append(_defect("FIELD_EMPTY", "words", h, field))
        sense_scores[h] = sense_evidence_score(
            h, w.get("English definition", ""), w.get("Synonyms", ""),
            w.get("Original example", ""))
        if sense_scores[h] == 0.0:
            defects.append(_defect("SENSE_EVIDENCE_ZERO", "words", h))
        if today and history_words.get(h):
            last = _date.fromisoformat(history_words[h][-1])
            gap = (today - last).days
            if gap < _s10.WORD_REUSE_DAYS:
                defects.append(_defect(
                    "REUSE_INTERVAL", "words", h,
                    "last used %s, %d days (< %d)"
                    % (last, gap, _s10.WORD_REUSE_DAYS)))

    _ordered, unmet = order_by_prerequisites(words, bank_words,
                                             taught_before)
    for h, req in sorted(unmet.items()):
        defects.append(_defect("PREREQ_UNTAUGHT", "words", h,
                               "requires " + ", ".join(req)))

    phrase_names = [p["Phrase"] for p in phrases]
    for p in phrases:
        name = p["Phrase"]
        for code in phrase_defects(
                name,
                [p.get("Original example 1", ""),
                 p.get("Original example 2", "")],
                p.get("Common collocations / grammar pattern", ""),
                p.get("Article headline", ""), phrase_names):
            defects.append(_defect(code, "phrases", name.lower()))
        if history_phrases.get(name.lower()):
            defects.append(_defect(
                "PHRASE_REPEAT", "phrases", name.lower(),
                "last used " + history_phrases[name.lower()][-1]))
        _rubric = phrase_rubric(
            name,
            {"type": p.get("Type", ""),
             "explanation": p.get("English explanation", "")},
            {"usage": p.get("Usage / register", ""),
             "exam_value": p.get("Exam value", "")},
            [p.get("Original example 1", ""),
             p.get("Original example 2", "")],
            p.get("Common collocations / grammar pattern", ""),
            headline=p.get("Article headline", ""))
        if _rubric["tier"] == "quarantine":
            defects.append(_defect(
                "PHRASE_QUARANTINED", "phrases", name.lower(),
                "; ".join(_rubric["reasons"])))
        elif _rubric["tier"] == "below_bar":
            defects.append(_defect(
                "PHRASE_BELOW_BAR", "phrases", name.lower(),
                "score %.1f" % _rubric["score"]))

    today_words = {w["Headword / phrase"].lower() for w in words}
    for w in revision:
        h = w["Headword / phrase"].lower()
        if h in today_words:
            defects.append(_defect("REVISION_DUPLICATES_TODAY",
                                   "revision_words", h))
        for code in example_defects(h, w.get("Original example", ""),
                                    w.get("Article headline", "")):
            defects.append(_defect(code, "revision_words", h))
        for field in ("IPA", "Bangla phonetic"):
            if not str(w.get(field, "")).strip():
                defects.append(_defect("FIELD_EMPTY", "revision_words",
                                       h, field))

    counts = {}
    for d in defects:
        counts[d["code"]] = counts.get(d["code"], 0) + 1
    return {"date": date,
            "counts": {"words": len(words), "phrases": len(phrases),
                       "revision_words": len(revision)},
            "defect_counts": dict(sorted(counts.items())),
            "defects": defects,
            "sense_scores": sense_scores}


def audit_archive(editions):
    """Reuse-interval violations across the whole archive.

    editions: [{edition_date, words, phrases}] any order.  Words
    must be >= WORD_REUSE_DAYS apart; phrases must never repeat."""
    out = {"word_reuse_violations": [], "phrase_repeats": []}
    last_word, seen_phrase = {}, {}
    for ed in sorted(editions, key=lambda e: e["edition_date"]):
        d = _date.fromisoformat(ed["edition_date"])
        for w in ed.get("words", []) or []:
            h = w["Headword / phrase"].lower()
            if h in last_word and \
                    (d - last_word[h]).days < _s10.WORD_REUSE_DAYS:
                out["word_reuse_violations"].append(
                    {"word": h, "previous": last_word[h].isoformat(),
                     "date": ed["edition_date"],
                     "gap_days": (d - last_word[h]).days})
            last_word[h] = d
        for p in ed.get("phrases", []) or []:
            h = p["Phrase"].lower()
            if h in seen_phrase:
                out["phrase_repeats"].append(
                    {"phrase": h, "previous": seen_phrase[h],
                     "date": ed["edition_date"]})
            seen_phrase[h] = ed["edition_date"]
    return out


def revision_rationale(vocab, previous_editions):
    """Explain where today's revision words came from.

    previous_editions: [{edition_date, words}] before today, any
    order.  Returns per revision word the edition it was taught in
    (or None = orphan, never in a published edition's word list)
    and the age in days."""
    taught = {}
    for ed in previous_editions:
        for w in ed.get("words", []) or []:
            taught[w["Headword / phrase"].lower()] = ed["edition_date"]
    today = vocab.get("date") or vocab.get("edition_date") or ""
    out = []
    for w in vocab.get("revision_words", []) or []:
        h = w["Headword / phrase"].lower()
        src = taught.get(h)
        age = None
        if src and today:
            age = (_date.fromisoformat(today)
                   - _date.fromisoformat(src)).days
        out.append({"word": h, "taught_in": src, "age_days": age,
                    "orphan": src is None})
    return out


# ---------------------------------------------------------- shadow improvements
def split_example_candidates(text):
    """Sentences inside a possibly glued example, zero-width stripped."""
    clean = "".join(c for c in (text or "") if c not in _ZERO_WIDTH)
    parts = []
    for line in clean.split("\n"):
        parts.extend(_s10._sentences(line))
    return [p.strip() for p in parts if p.strip()]


def best_example(headword, candidates, definition="", synonyms="",
                 collocations="", headline=""):
    """Highest-quality candidate sentence containing the headword,
    or "" when none is usable (never fabricate)."""
    scored = []
    for c in candidates:
        if not _headword_occurrences(headword, c):
            continue
        scored.append((example_quality_score(
            headword, c, definition, synonyms, collocations, headline), c))
    if not scored:
        return ""
    scored.sort(key=lambda t: (-t[0], len(t[1])))
    return scored[0][1]


def _item_sentences(items):
    """All usable example sentences from kept items, with provenance."""
    out = []
    for it in items or []:
        _search, quotes, body = _s10._item_text(it)
        sents = [s for q in quotes for s in split_example_candidates(q)]
        sents.extend("".join(c for c in s if c not in _ZERO_WIDTH)
                     for s in body)
        for s in sents:
            out.append((s, it))
    return out


def shadow_repair_vocab(vocab, items=None):
    """Repair examples/collocations in a copy of vocab (shadow).

    - glued phrase examples are split into their sentences and the
      best distinct pair is kept; a duplicate second example is
      replaced from the day's items when possible, else left blank
      (honest short, never a padded duplicate);
    - a word example with a severe defect is replaced by the best
      alternative sentence from the day's items when one scores
      higher; otherwise it is kept and stays flagged;
    - garbage collocation segments are dropped, never invented.
    Counts (20/10/5) are preserved exactly."""
    v = copy.deepcopy(vocab)
    pool = _item_sentences(items)
    pool_sents = [s for s, _it in pool]

    for w in v.get("words", []) + v.get("revision_words", []):
        h = w["Headword / phrase"]
        w["Collocations / patterns"] = clean_collocations(
            h, w.get("Collocations / patterns", ""))
        # Zero-width characters are extraction noise, never content.
        cur = "".join(c for c in w.get("Original example", "")
                      if c not in _ZERO_WIDTH)
        w["Original example"] = cur
        cur_score = example_quality_score(
            h, cur, w.get("English definition", ""),
            w.get("Synonyms", ""), w.get("Collocations / patterns", ""),
            w.get("Article headline", ""))
        severe = bool(SEVERE_EXAMPLE & set(example_defects(
            h, cur, w.get("Article headline", ""))))
        # Rank every candidate sentence from the day's items; replace
        # a severe example with any better one, and a merely weak
        # example only with a clearly better one (margin avoids
        # churn away from the page story the word was cited from).
        best, best_score, best_item = "", cur_score, None
        for sent, it in pool:
            if not _headword_occurrences(h, sent):
                continue
            score = example_quality_score(
                h, sent, w.get("English definition", ""),
                w.get("Synonyms", ""),
                w.get("Collocations / patterns", ""),
                it.get("headline", ""))
            if score > best_score:
                best, best_score, best_item = sent, score, it
        if best and (severe or best_score > cur_score + 10):
            w["Original example"] = best
            if best_item is not None:
                w["Article headline"] = best_item.get("headline", "")
                w["Newspaper context note"] = best_item.get(
                    "headline", "")
                w["Source publication"] = best_item.get("source", "")
                w["Publication date"] = best_item.get("date", "")
                w["Direct source URL"] = best_item.get("url", "")

    for p in v.get("phrases", []):
        name = p["Phrase"]
        p["Common collocations / grammar pattern"] = clean_collocations(
            name, p.get("Common collocations / grammar pattern", ""))
        cands = []
        for key in ("Original example 1", "Original example 2"):
            cands.extend(split_example_candidates(p.get(key, "")))
        cands.extend(pool_sents)
        ranked, seen = [], set()
        for c in cands:
            norm = " ".join(c.split()).lower()
            # Tolerate a plural on the last word ("non-performing
            # loans"), matching step10's phrase matcher; a strict
            # whole-phrase check ranked zero candidates and blanked
            # the shipped example (promoted replay Dec 19).
            if norm in seen or not re.search(
                    r"\b" + re.escape(name) + r"s?\b", c, re.IGNORECASE):
                continue
            seen.add(norm)
            ranked.append((example_quality_score(
                name, c, p.get("English explanation", ""), "",
                p.get("Common collocations / grammar pattern", ""),
                p.get("Article headline", "")), c))
        ranked.sort(key=lambda t: (-t[0], len(t[1])))
        usable = [c for score, c in ranked
                  if not (SEVERE_EXAMPLE & set(example_defects(name, c)))]
        if usable:
            p["Original example 1"] = usable[0]
            p["Original example 2"] = usable[1] \
                if len(usable) > 1 else ""
        elif ranked:
            p["Original example 1"] = ranked[0][1]
            p["Original example 2"] = ""
        # No ranked candidate: keep the original examples exactly.
        # Repair must never blank a shipped example (convert
        # self-check requires the complement in both examples).
    return v


def shadow_revision(previous_editions, date, today_words, n=5):
    """Spaced revision: prefer words taught ~7 days ago (then 3/14),
    Advanced first, never today's words, never an orphan.

    previous_editions: [{edition_date, words}] before `date`."""
    today = _date.fromisoformat(date)
    exclude = {w.lower() for w in today_words}
    cands = {}
    for ed in previous_editions:
        age = (today - _date.fromisoformat(ed["edition_date"])).days
        if age < 2 or age > 21:
            continue
        for w in ed.get("words", []) or []:
            h = w["Headword / phrase"].lower()
            if h in exclude:
                continue
            # Keep the most recent teaching of each word.
            if h not in cands or age < cands[h][0]:
                cands[h] = (age, w)
    diff_rank = {"Advanced": 0, "Intermediate": 1, "Basic": 2}
    # Stratified spacing: one word near each age target, so revision
    # is not five arbitrary words from yesterday (the incumbent
    # first-5-of-yesterday rule) nor five from a single old day.
    targets = [2, 4, 7, 10, 14, 3, 5, 21]
    picked, used = [], set()
    for target in targets:
        if len(picked) >= n:
            break
        ranked = sorted(
            ((h, age, w) for h, (age, w) in cands.items()
             if h not in used),
            key=lambda t: (abs(t[1] - target),
                           diff_rank.get(t[2].get("Difficulty", ""), 2),
                           t[0]))
        if ranked:
            h, _age, w = ranked[0]
            used.add(h)
            picked.append(w)
    return [{k: rec.get(k, "") for k in _s10.WORD_KEYS} for rec in picked]


def shadow_build(items, date, runs_dir=None, editions_dir=None,
                 page_ids=None, previous_editions=(), bank=None,
                 max_rounds=3):
    """Shadow A/B build: baseline build_vocab, then flagged
    improvements.  Selection changes only by excluding words whose
    example is severely defective and irreparable from the day's
    items (next-ranked word fills the slot; count preserved, no
    padding) and, under the phrase guard, removing low-value /
    overlapping phrases from the bank copy.  Returns
    (baseline_vocab, shadow_vocab)."""
    bank = bank or _s10.load_bank()
    baseline = _s10.build_vocab(
        items, date, runs_dir=runs_dir, editions_dir=editions_dir,
        bank=copy.deepcopy(bank), page_ids=page_ids)

    # Calling shadow_build() is the explicit opt-in for this offline
    # comparison; live wiring is in step10_vocab.build_vocab behind
    # the NIRJAS_VOCAB_* flags (promoted 2026-12-21).
    shadow_bank = copy.deepcopy(bank)
    # Rubric quarantine (blocklist + event labels; proper-label
    # detection needs examples and happens in live selection).
    shadow_bank["phrases"] = [
        e for e in shadow_bank.get("phrases", [])
        if phrase_rubric(e["p"], e)["tier"] != "quarantine"]

    exclude, shadow = set(), None
    for _round in range(max_rounds):
        shadow = _s10.build_vocab(
            items, date, runs_dir=runs_dir, editions_dir=editions_dir,
            bank=copy.deepcopy(shadow_bank), page_ids=page_ids,
            exclude_words=exclude)
        shadow = shadow_repair_vocab(shadow, items)
        severe = [w["Headword / phrase"].lower()
                  for w in shadow["words"]
                  if SEVERE_EXAMPLE & set(example_defects(
                      w["Headword / phrase"],
                      w.get("Original example", ""),
                      w.get("Article headline", "")))]
        # Overlap guard: drop the shorter of two overlapping phrases
        # from the bank copy and rebuild (next phrase fills in).
        # Phrases whose examples stay severely defective after repair
        # (e.g. proper-name-only titles) are dropped the same way.
        names = [p["Phrase"].lower() for p in shadow["phrases"]]
        overlap = [a for a in names for b in names
                   if a != b and a in b]
        bad_phrases = [
            p["Phrase"].lower() for p in shadow["phrases"]
            if any(SEVERE_EXAMPLE & set(example_defects(
                p["Phrase"], p.get(key, ""), p.get("Article headline", "")))
                for key in ("Original example 1", "Original example 2")
                if p.get(key, "").strip())]
        if not severe and not overlap and not bad_phrases:
            break
        exclude.update(severe)
        drop = set(overlap) | set(bad_phrases)
        if drop:
            shadow_bank["phrases"] = [
                e for e in shadow_bank["phrases"]
                if e["p"].lower() not in drop]

    bank_words = [e["w"] for e in bank.get("words", [])]
    taught = [w["Headword / phrase"]
              for ed in previous_editions
              for w in ed.get("words", []) or []]
    shadow["words"], _unmet = order_by_prerequisites(
        shadow["words"], bank_words, taught)
    if previous_editions:
        rev = shadow_revision(
            previous_editions, date,
            [w["Headword / phrase"] for w in shadow["words"]],
            n=len(baseline["revision_words"]) or 5)
        if len(rev) == len(baseline["revision_words"]):
            shadow["revision_words"] = rev
    # Final repair pass so swapped-in revision words get the same
    # example/collocation treatment as the day's words.
    shadow = shadow_repair_vocab(shadow, items)
    return baseline, shadow
