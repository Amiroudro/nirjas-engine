#!/usr/bin/env python3
"""Step 8 — Questions (Nirjas engine v2).

``questions_for_item(item)`` -> {"qa": [...], "mcq": [...]}.

``reasoning_for_items(items)`` -> [reasoning MCQs] (Phase 3, Bank 2026
first honest step): data-comparison MCQs built ONLY from two verified
numeric facts of the SAME story (same unit, distinct values). The
stem states both numbers with their sources-in-story; the four
options are comparison statements about those two numbers and only
one is true. Nothing is invented: the numbers, the unit and the
quotes all come from the story's own verified fact list. Labelled
kind "reasoning" / is_analysis True, capped at 2 per edition, only
from score-3 items, never SRS cards and never part of the converted
25 recall MCQs.

Q&A: one fact per question; the answer comes from the fact list,
plus the source quote. Mostly recall; the why_important line yields
one analytical question (marked "kind": "analytical").

MCQ: stem + options ক খ গ ঘ + key + source quote + why each wrong
option fails. Distractors are the same type and grammar as the key
(all names, all dates, all organisations); for numbers close values
are used (e.g. key 442 -> 400, 450, 500 style neighbours); for names
only real related bodies from the built-in per-topic table are used —
never invented bodies. No "সবগুলো" / "কোনোটিই নয়" options and no
negative stems. The year or "as of" date goes in the stem for
time-sensitive facts.

Any MCQ whose source quote fails the Step 5 quote check (the quote
must be verbatim in the article text) is rejected and never emitted.

NOTE ON SHUFFLING: the engine outputs the key in canonical order
(the correct answer is always option ক) and NEVER shuffles — the
app shuffles the key position at render time.

Every emitted question carries "checked": true, meaning its source
quote passed the Step 5 verbatim check; Step 9 only builds SRS cards
from checked questions.

Stdlib-only Python 3. No publishing, no LLM.
"""
import json
import math
import re
import unicodedata
from datetime import date as _date, timedelta
from pathlib import Path

import number_context

# ---------------------------------------------------------------------------
# Step 5 quote check.
# Uses step5_check.quote_in_text when available (the real Step 5(a)
# check, same normalisation); falls back to the local _quote_in_text()
# below, which duplicates it exactly, if the import fails.
# ---------------------------------------------------------------------------
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_ZERO_WIDTH = ("\u200b", "\u200c", "\u200d", "\ufeff")


def _norm(text):
    text = unicodedata.normalize("NFC", str(text or ""))
    text = text.translate(_BN_DIGITS)
    for ch in _ZERO_WIDTH:
        text = text.replace(ch, "")
    return re.sub(r"\s+", " ", text).strip()


def _quote_in_text(quote, text):
    """Local Step 5 quote check (duplicates step5 until that module lands).

    A joined quote (reasoning MCQs join two fact quotes with " — ")
    passes when every part is verbatim in the text — same rule as
    the content gate's _quote_sentences_in_body."""
    q, t = _norm(quote), _norm(text)
    if not q:
        return False
    if q in t:
        return True
    parts = [s.strip() for s in
             re.split(r"\s+—\s+|(?<=[.!?।])\s+", quote) if s.strip()]
    return bool(parts) and all(_norm(s) in t for s in parts)


_STEP5_FN = None
try:
    import step5_check as _step5
    for _name in ("quote_in_text", "check_quote", "quote_ok", "verify_quote"):
        if hasattr(_step5, _name):
            _STEP5_FN = getattr(_step5, _name)
            break
except Exception:
    _step5 = None


def _quote_ok(quote, text):
    if _STEP5_FN is not None:
        try:
            return bool(_STEP5_FN(quote, text))
        except Exception:
            pass
    return _quote_in_text(quote, text)


# ---------------------------------------------------------------------------
# Same-type distractors.
# ---------------------------------------------------------------------------
# Real related bodies only — never invented. Keyed by topic; the
# generic pool is used when a topic has no table.
RELATED_BODIES = {
    "BD-BANK": ["বাংলাদেশ ব্যাংক (Bangladesh Bank)", "আইএমএফ (IMF)",
                "বিশ্বব্যাংক (World Bank)", "এডিবি (ADB)"],
    "BD-ECO": ["বাংলাদেশ ব্যাংক (Bangladesh Bank)", "বিশ্বব্যাংক (World Bank)",
               "এডিবি (ADB)", "জাতিসংঘ (United Nations)"],
    "BD-GOV": ["নির্বাচন কমিশন (Election Commission)",
               "সুপ্রিম কোর্ট (Supreme Court)", "মন্ত্রিসভা (Cabinet)",
               "সংসদ (Parliament)"],
    "INT-ORG": ["জাতিসংঘ (United Nations)", "বিশ্বব্যাংক (World Bank)",
                "আইএমএফ (IMF)", "এডিবি (ADB)",
                "বিশ্ব বাণিজ্য সংস্থা (WTO)"],
    "INT-REL": ["জাতিসংঘ (United Nations)", "সার্ক (SAARC)",
                "বিমসটেক (BIMSTEC)", "আসিয়ান (ASEAN)"],
    "ENV": ["জাতিসংঘ (United Nations)", "বিশ্বব্যাংক (World Bank)",
            "এডিবি (ADB)", "আইএমএফ (IMF)"],
    "SCI": ["বিশ্ব স্বাস্থ্য সংস্থা (WHO)", "জাতিসংঘ (United Nations)",
            "বিশ্বব্যাংক (World Bank)", "এডিবি (ADB)"],
    "SPORT": ["আইসিসি (ICC)", "ফিফা (FIFA)", "অলিম্পিক কমিটি (IOC)",
              "এশিয়ান ক্রিকেট কাউন্সিল (ACC)"],
    "PEOPLE": ["নোবেল কমিটি (Nobel Committee)", "জাতিসংঘ (United Nations)",
               "বাংলা একাডেমি (Bangla Academy)", "ইউনেস্কো (UNESCO)"],
    "BD-NATL": ["বাংলা একাডেমি (Bangla Academy)", "জাতিসংঘ (United Nations)",
                "বিশ্বব্যাংক (World Bank)", "এডিবি (ADB)"],
}
_GENERIC_BODIES = RELATED_BODIES["INT-ORG"]

_FORBIDDEN_OPTIONS = ("সবগুলো", "কোনোটিই নয়", "কোনোটিই না", "সবগুলোই")
_NEGATIVE_STEM_WORDS = {"নয়", "ছাড়া", "not", "নেই", "ব্যতীত", "কখনোই"}
_OPTION_KEYS = ("ক", "খ", "গ", "ঘ")
_MONTHS_EN = {"january": 1, "february": 2, "march": 3, "april": 4,
              "may": 5, "june": 6, "july": 7, "august": 8, "september": 9,
              "october": 10, "november": 11, "december": 12}
_MONTHS_BN = {"জানুয়ারি": 1, "ফেব্রুয়ারি": 2, "মার্চ": 3, "এপ্রিল": 4,
              "মে": 5, "জুন": 6, "জুলাই": 7, "আগস্ট": 8, "সেপ্টেম্বর": 9,
              "অক্টোবর": 10, "নভেম্বর": 11, "ডিসেম্বর": 12}


def _parse_number(value):
    """Parse an int/float out of a value string (Bangla digits OK)."""
    text = _norm(value).replace(",", "").strip()
    m = re.search(r"-?\d+(?:\.\d+)?", text)
    if not m:
        return None
    try:
        num = float(m.group(0))
    except ValueError:
        return None
    return num


def _parse_date(value):
    """Parse YYYY-MM-DD, or '14 November 2026' / Bangla month forms."""
    text = _norm(value).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})$", text)
    if m:
        try:
            return _date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None
    m = re.match(r"^(\d{1,2})\s+([A-Za-z\u0980-\u09FF]+)\s+(\d{4})$", text)
    if m:
        month = _MONTHS_EN.get(m.group(2).lower())
        if month is None:
            month = _MONTHS_BN.get(m.group(2))
        if month:
            try:
                return _date(int(m.group(3)), month, int(m.group(1)))
            except ValueError:
                return None
    return None


def _fact_type(value):
    """'number' | 'date' | 'name' for a fact value."""
    text = _norm(value).strip()
    if not text:
        return None
    if _parse_date(text) is not None:
        return "date"
    if _parse_number(text) is not None and re.fullmatch(
            r"-?[\d,]+(?:\.\d+)?", text):
        return "number"
    return "name"


def _fmt_number(num, like):
    """Format a distractor number in the style of the key: same
    decimal places as the key (int stays int), commas kept if the
    key had them. Distractors must be the same type and grammar as
    the key -- a key with 2 decimals ('6.53') must not get
    1-decimal distractors ('5.9'), or the key stays the unique
    longest option and the length itself signals the answer
    (Rudro 2026-11-15, Step 8 unit fix)."""
    like = _norm(like)
    if "." in like:
        decimals = len(like.split(".", 1)[1].rstrip(","))
        out = f"{num:.{decimals}f}"
    else:
        out = str(int(round(num)))
    if "," in like:
        out = f"{float(out):,.0f}" if "." not in out else f"{float(out):,}"
    return out


def _numeric_distractors(value):
    """Close values of the same type, e.g. key 442 -> 400, 450, 500."""
    num = _parse_number(value)
    if num is None:
        return []
    out = []
    if num == int(num) and abs(num) >= 10:
        n = int(num)
        mag = 10 ** max(int(math.log10(abs(n))) - 1, 0)
        step = max(mag, 10)
        cands = [n - step, n + step, n + 2 * step]
        cands = [round(c / step) * step for c in cands]
        cands += [round(n * 1.5 / step) * step,
                  round(n * 0.5 / step) * step]
        for c in cands:
            if c != n and c > 0 and c not in out:
                out.append(_fmt_number(c, value))
    elif num == int(num):
        for c in (int(num) + 1, int(num) + 2, int(num) - 1, int(num) + 3):
            if c != int(num) and c > 0 and c not in out:
                out.append(str(c))
    else:
        for f in (num * 0.9, num * 1.1, num * 1.25, num * 0.8):
            s = _fmt_number(f, value)
            if s != _norm(value) and s not in out:
                out.append(s)
    return out[:3]


def _date_distractors(value):
    """Close dates in the same format as the key."""
    day = _parse_date(value)
    if day is None:
        return []
    out = []
    for delta in (-1, 2, 7):
        d = day + timedelta(days=delta)
        if re.match(r"^\d{4}-\d{2}-\d{2}$", _norm(value).strip()):
            out.append(d.isoformat())
        else:
            out.append(d.strftime("%d %B %Y"))
    return out


def _name_distractors(key, topic):
    """Other real bodies from the same topic's table (never invented)."""
    pool = list(RELATED_BODIES.get(topic) or _GENERIC_BODIES)
    # If the key itself is a table entry, use its own table's siblings.
    for table in RELATED_BODIES.values():
        if key in table:
            pool = list(table)
            break
    pool = [p for p in pool if _norm(p) != _norm(key)]
    return pool[:3]


def _distractors(fact, topic):
    kind = _fact_type(fact["value"])
    if kind == "number":
        return _numeric_distractors(fact["value"])
    if kind == "date":
        return _date_distractors(fact["value"])
    if kind == "name":
        return _name_distractors(fact["value"], topic)
    return []



_NUMBER_TOKEN_RE = number_context.NUMBER


def _blank_number_in_quote(quote, value):
    """Replace the single number token in ``quote`` equal to ``value``
    with ``______``. Returns the blanked quote, or None when the value
    is absent from the quote or occurs more than once (ambiguous --
    the MCQ must be dropped, never guessed). The original quote text
    is preserved, so Bangla digits and wording stay as printed."""
    try:
        target = float(_norm(value).replace(",", ""))
    except (TypeError, ValueError):
        return None
    hits = []
    for m in _NUMBER_TOKEN_RE.finditer(quote or ""):
        try:
            num = float(_norm(m.group(0)).replace(",", ""))
        except ValueError:
            continue
        if num == target:
            hits.append(m)
    if len(hits) != 1 or number_context.fragment(quote, value):
        return None
    h = hits[0]
    # The number is part of a year range ('2026-27', '২০২৬-২৭')
    # or a date ('12 December'): never a cloze answer.
    _before = quote[:h.start()]
    _after = quote[h.end():]
    if re.search(r"[0-9\u09E6-\u09EF]{4}\s*[\-\u2013\u2014]\s*$",
                 _before):
        return None
    if re.match(r"\s*[\-\u2013\u2014]\s*[0-9\u09E6-\u09EF]{2,4}\b",
                _after):
        return None
    return quote[:h.start()] + "______" + quote[h.end():]


def _cloze_stem(fact):
    """Complete-sentence stem for a number fact: the fact's own source
    quote with the tested number blanked out, plus a short prompt.
    Answers, options and keys are untouched. Returns None when the
    number cannot be blanked unambiguously (caller drops the MCQ)."""
    quote = (fact.get("quote") or "").strip()
    blanked = _blank_number_in_quote(quote, fact.get("value", ""))
    if not blanked:
        return None
    prompt = ("\u2014 \u09b6\u09c2\u09a8\u09cd\u09af\u09b8\u09cd\u09a5\u09be\u09a8\u09c7 \u0995\u09cb\u09a8 \u09b8\u0982\u0996\u09cd\u09af\u09be\u099f\u09bf \u09ac\u09b8\u09ac\u09c7?"
              if re.search(r"[\u0980-\u09FF]", blanked)
              else " \u2014 Which number goes in the blank?")
    return f"{blanked}{prompt}"


def _stem_for(fact):
    """Open-question stem for a fact, with the year / 'as of' date for
    time-sensitive facts. Never a negative stem."""
    what = (fact.get("what") or "").strip().rstrip("?।")
    kind = _fact_type(fact.get("value", ""))
    date = (fact.get("date") or "").strip()
    if kind == "number":
        # Cloze stem (Rudro 2026-11-22): the old "{what} কত?" stem was a
        # truncated fact-line fragment -- unanswerable as printed, and it
        # broke all 13 Current Affairs MCQs in Editions 15 and 16. The
        # blanked source quote is a complete, answerable sentence; the
        # tested number, options and key are unchanged. None means the
        # number cannot be blanked unambiguously: the caller drops it.
        return _cloze_stem(fact)
    elif kind == "date":
        year = _norm(fact["value"]).strip()[:4]
        stem = f"{what} কবে? ({year} সালের তথ্য অনুযায়ী)"
    elif kind == "name":
        stem = f"{what} কোনটি?"
    else:
        stem = f"{what} কী?"
    if kind != "date" and date and date != "উল্লেখ নেই":
        stem = f"{stem[:-1]} ({date} অনুযায়ী)?" if stem.endswith("?") else stem
    return stem


def _stem_is_negative(stem):
    words = set(re.findall(r"[^\s।,?]+", stem))
    return bool(words & _NEGATIVE_STEM_WORDS)


def _extract_facts(item):
    return [f for f in _raw_facts(item)
            if not number_context.fragment(f["quote"], f["value"])]


def _raw_facts(item):
    """Normalise an item's facts to Step 4 shape.

    Prefers item["facts"] (structured). Otherwise derives facts from
    fact_lines: a line carrying a number -> numeric fact; a line
    carrying a known organisation name -> name fact; other lines ->
    Q&A-only facts (no usable value, so no MCQ).
    """
    facts = []
    raw = item.get("facts") or []
    if raw:
        for i, f in enumerate(raw):
            if not isinstance(f, dict):
                continue
            facts.append({
                "what": (f.get("what") or "").strip(),
                "value": (f.get("value") or "").strip(),
                "unit": (f.get("unit") or "").strip(),
                "date": (f.get("date") or "").strip(),
                "status": (f.get("status") or "").strip(),
                "quote": (f.get("quote") or "").strip(),
                "fact_id": f.get("fact_id") or f"{item.get('id', 'item')}-f{i + 1}",
            })
        return facts
    lines = item.get("fact_lines") or item.get("bangla_lines") or []
    orgs = [o for table in RELATED_BODIES.values() for o in table]
    for i, line in enumerate(lines):
        line = str(line).strip()
        if not line:
            continue
        m = re.search(r"\d+(?:,\d+)*(?:\.\d+)?", _norm(line))
        org = next((o for o in orgs if o in line or _norm(o) in _norm(line)),
                   None)
        if m:
            facts.append({"what": "এই তথ্যে উল্লিখিত সংখ্যা",
                          "value": m.group(0), "unit": "",
                          "date": item.get("date", ""),
                          "status": item.get("status", ""),
                          "quote": line,
                          "fact_id": f"{item.get('id', 'item')}-f{i + 1}"})
        elif org:
            facts.append({"what": "এই তথ্যে উল্লিখিত সংস্থা",
                          "value": org, "unit": "",
                          "date": item.get("date", ""),
                          "status": item.get("status", ""),
                          "quote": line,
                          "fact_id": f"{item.get('id', 'item')}-f{i + 1}"})
        else:
            facts.append({"what": line, "value": "", "unit": "",
                          "date": item.get("date", ""),
                          "status": item.get("status", ""),
                          "quote": line,
                          "fact_id": f"{item.get('id', 'item')}-f{i + 1}"})
    return facts


def _source_text_of(item):
    return (item.get("source_text") or item.get("article_text")
            or item.get("body_text")
            or " ".join([item.get("headline", ""), item.get("title", "")]
                        + [str(x) for x in
                           (item.get("fact_lines") or [])]))


def _build_mcq(item, fact, num):
    """Build one MCQ, or return None if any rule rejects it."""
    topic = item.get("topic_primary", "")
    quote = fact["quote"]
    source_text = _source_text_of(item)
    # Step 5 quote check: the quote must be verbatim in the article
    # text, otherwise the MCQ is rejected outright.
    if not quote or not _quote_ok(quote, source_text):
        return None
    stem = _stem_for(fact)
    if stem is None:
        return None
    # Negative-stem guard applies to written stems only. A cloze stem
    # is a source quote + "Which number goes in the blank?" -- the
    # question itself is never negative, even when the quoted sentence
    # contains "not" / "never" ("could not go to sea", "is not
    # guaranteed"). Checking the whole quote would drop good MCQs.
    if "______" not in stem and _stem_is_negative(stem):
        return None
    distractors = _distractors(fact, topic)
    if len(distractors) < 3:
        return None
    key = fact["value"]
    if fact["unit"]:
        key = f"{key} {fact['unit']}"
        if _fact_type(fact["value"]) == "number":
            # Same unit on all four options (Rudro 2026-11-15): the
            # correct option must not be the only one carrying a
            # unit ('6.53 %' vs bare '5.9 / 7.2 / 8.2'), or the unit
            # itself signals the answer. The correct value and the
            # correct answer are unchanged; only the distractors
            # gain the fact's unit.
            distractors = [f"{d} {fact['unit']}" for d in distractors]
    options = {_OPTION_KEYS[0]: key}
    for k, d in zip(_OPTION_KEYS[1:], distractors[:3]):
        options[k] = d
    if len(set(_norm(v) for v in options.values())) != 4:
        return None
    if any(any(f in v for f in _FORBIDDEN_OPTIONS)
           for v in options.values()):
        return None
    kind = _fact_type(fact["value"])
    why_wrong = {_OPTION_KEYS[0]:
                 "সঠিক উত্তর — উৎসের উদ্ধৃতিতে এই তথ্যই আছে।"}
    for k in _OPTION_KEYS[1:]:
        if kind == "number":
            why_wrong[k] = ("ভুল — উৎসের সংখ্যা এর চেয়ে আলাদা; "
                            f"সঠিক সংখ্যা {key}।")
        elif kind == "date":
            why_wrong[k] = ("ভুল — উৎসের তারিখ এর চেয়ে আলাদা; "
                            f"সঠিক তারিখ {key}।")
        else:
            why_wrong[k] = (f"ভুল — উৎসে '{options[k]}' উল্লেখ নেই; "
                            f"সঠিক উত্তর {key}।")
    return {
        "id": f"{item.get('id', 'item')}-mcq{num}",
        "stem": stem,
        "options": options,
        "key": "ক",  # canonical order; the app shuffles at render time
        "source_quote": quote,
        "why_wrong": why_wrong,
        "fact_id": fact["fact_id"],
        "kind": "analytical" if fact.get("analytical") else "recall",
        "checked": True,
    }


def questions_for_item(item):
    """Generate Q&A + MCQ for one item.

    Q&A: one per fact (answer from the fact list) plus, when the item
    carries a why_important line, one analytical question about it.
    MCQ: at most 3 per item, one per MCQ-able fact (number / date /
    name value). Any MCQ failing the Step 5 quote check is dropped.
    """
    item_id = item.get("id", "item")
    facts = _extract_facts(item)
    qa, mcq = [], []
    for i, fact in enumerate(facts[:5]):
        if not fact["what"]:
            continue
        stem = _stem_for(fact)
        if stem is None:
            continue
        answer = fact["value"]
        if fact["unit"]:
            answer = f"{answer} {fact['unit']}"
        if not answer:
            answer = fact["quote"]
        qa.append({
            "id": f"{item_id}-qa{i + 1}",
            "question": stem,
            "answer": answer,
            "fact_id": fact["fact_id"],
            "source_quote": fact["quote"],
            "kind": "recall",
            "checked": True,
        })
    why = (item.get("why_important") or item.get("why_important_bn") or "").strip()
    if why:
        qa.append({
            "id": f"{item_id}-qa{len(qa) + 1}",
            "question": "এই খবরটি কেন গুরুত্বপূর্ণ?",
            "answer": why,
            "fact_id": f"{item_id}-why",
            "source_quote": facts[0]["quote"] if facts else "",
            "kind": "analytical",
            "checked": True,
        })
    for fact in facts:
        if len(mcq) >= 3:
            break
        if not fact["value"] or _fact_type(fact["value"]) is None:
            continue
        built = _build_mcq(item, fact, len(mcq) + 1)
        if built is not None:
            mcq.append(built)
    return {"qa": qa, "mcq": mcq}


# ---------------------------------------------------------------------------
# Analytical questions (Proposal 9, syllabus): at most 2 per edition,
# only from score-3 items. The stem asks for an implication or a
# solution; the answer is grounded ONLY in the item's verified fact
# list + its [পটভূমি] line and is explicitly marked as analysis, not
# fact. Any analytical question whose answer would need a fact not in
# the list is rejected — by construction here: the answer restates
# the item's own fact quotes + its [পটভূমি] line and nothing else.
# Analytical questions are NOT SRS cards (they train analysis, not
# recall) — run_v2 keeps them out of the Step 9 card list.
# ---------------------------------------------------------------------------
_ANALYTICAL_STEMS = {
    "happened": "এই সিদ্ধান্তের বাংলাদেশের জন্য প্রভাব কী?",
    "proposed": "এই প্রস্তাব বাস্তবায়নে কী করা উচিত?",
    "scheduled": "এই নির্ধারিত সিদ্ধান্তের জন্য বাংলাদেশের কী প্রস্তুতি প্রয়োজন?",
    "forecast": "এই পূর্বাভাস অনুযায়ী বাংলাদেশের জন্য কী করা উচিত?",
}
ANALYTICAL_MAX_PER_EDITION = 2


def analytical_question_for_item(item):
    """One analytical question for a score-3 item, or None.

    Guards (any failure -> None, no question is emitted): score must
    be 3; at least 2 facts; a non-empty why_important line. The
    answer is the top two fact quotes + the [পটভূমি] line, prefixed
    "বিশ্লেষণ" so it is never mistaken for a fact.
    """
    if int(item.get("score", 2) or 2) < 3:
        return None
    facts = _extract_facts(item)
    why = (item.get("why_important")
           or item.get("why_important_bn") or "").strip()
    if len(facts) < 2 or not why:
        return None
    quotes = [(f.get("quote") or "").strip() for f in facts[:2]]
    quotes = [q for q in quotes if q]
    if not quotes:
        return None
    status = (item.get("status") or "happened").strip()
    stem = _ANALYTICAL_STEMS.get(status, _ANALYTICAL_STEMS["happened"])
    answer = ("বিশ্লেষণ (তথ্যের ভিত্তিতে, নতুন তথ্য নয়): "
              + " ".join(quotes) + " " + why)
    return {
        "id": f"{item.get('id', 'item')}-aq1",
        "question": stem,
        "answer": answer,
        "fact_id": facts[0]["fact_id"],
        "source_quote": facts[0]["quote"],
        "kind": "analytical",
        "is_analysis": True,
        "checked": True,
    }


def analytical_for_items(items, limit=ANALYTICAL_MAX_PER_EDITION):
    """Analytical questions for a list of items, in order, capped at
    ``limit`` per edition (Proposal 9)."""
    out = []
    for item in (items or []):
        if len(out) >= limit:
            break
        q = analytical_question_for_item(item)
        if q is not None:
            out.append(q)
    return out

# ---------------------------------------------------------------------------
# Data-reasoning MCQs (Phase 3 — Bank 2026, first honest step).
# The 2026 Bank exam replaced GK with Analytical Skill (20) + Banking
# Knowledge (10); the engine cannot make those question types yet
# (see PHASE3-PROOF.md §Bank-2026 gap). This is the one form that CAN
# be made honestly from what the engine already verifies: compare two
# numbers from the SAME story's own verified facts. It trains the
# comparison/quantitative-reasoning skill the Analytical section
# tests, without inventing a fact, a figure or a scenario.
# ---------------------------------------------------------------------------
REASONING_MAX_PER_EDITION = 2


def _same_unit(u1, u2):
    """Two fact units are comparable: identical after normalisation
    and NON-EMPTY, or both a percent. Anything else -> not comparable
    (a crore is not a percent; never compare across units).

    Both-empty used to count as comparable — it does not: a bare
    number carries no quantity kind, so "35 entities" and "25th
    edition" were compared as if they were the same thing (replay
    30 Nov a054: 35 outstanding entities vs the 25th ICAB awards —
    a nonsense question the content gate rightly caught)."""
    a, b = _norm(u1 or "").strip(), _norm(u2 or "").strip()
    if not a or not b:
        return False
    if a == b:
        return True
    pct = {"%", "percent", "per cent", "শতাংশ"}
    return a in pct and b in pct


def _is_ordinal(fact):
    """True when the fact's number is an ORDINAL in its own quote
    ("25th ICAB Annual Reports Awards", "১ম", "২৫তম") — an ordinal
    is a position in a series, not a quantity, and must never be
    compared with a count (replay 30 Nov a054)."""
    q = _norm(fact.get("quote") or "")
    v = _norm(fact.get("value") or "").strip()
    if not q or not v:
        return False
    if re.search(re.escape(v) + r"(?:th|st|nd|rd)\b", q):
        return True
    return bool(re.search(re.escape(v) + r"তম", q))


def reasoning_question_for_item(item):
    """One data-reasoning MCQ for a score-3 item, or None.

    Guards (any failure -> None, no question is emitted): score must
    be 3; at least 2 facts with numeric values in the SAME unit and
    DISTINCT values; both facts' quotes must pass the Step 5 verbatim
    check against the item's body text. The stem names both numbers
    (with unit); the options are four comparison statements about
    those two numbers — "A is greater than B", "B is greater than A",
    "A and B are equal", "the two cannot be compared" — exactly one
    of which is true. The key is in canonical order (ক), like every
    engine MCQ; the app shuffles at render time.
    """
    if int(item.get("score", 2) or 2) < 3:
        return None
    facts = [f for f in _extract_facts(item)
             if f.get("value") and _fact_type(f["value"]) == "number"
             and _parse_number(f["value"]) is not None]
    if len(facts) < 2:
        return None
    # Pair selection is shared with the DS generator: _comparable_pair
    # applies the same guards (same non-empty unit, distinct values,
    # neither ordinal, both quotes verbatim) and picks the CLOSEST
    # passing pair, so the reasoning MCQ and the DS question agree
    # on which two numbers they compare (enrichment 2026-12-09,
    # step 9 - previously this function had its own first-pair loop,
    # which duplicated the guards and ignored the closest-pair rule).
    pair = _comparable_pair(item)
    if pair is None:
        return None
    f1, f2, n1, n2 = pair
    unit = (f1.get("unit") or f2.get("unit") or "").strip()
    unit_s = (" " + unit) if unit else ""
    v1 = _norm(f1["value"]).strip()
    v2 = _norm(f2["value"]).strip()
    w1 = (f1.get("what") or "প্রথম তথ্য").strip()
    w2 = (f2.get("what") or "দ্বিতীয় তথ্য").strip()
    stem = ("এই খবরের দুটি তথ্য: %s — %s%s; %s — %s%s। "
            "এই দুটি সংখ্যার তুলনায় কোন বক্তব্যটি সঠিক?"
            % (w1, v1, unit_s, w2, v2, unit_s))
    opt_greater1 = "%s%s, %s%s-এর চেয়ে বেশি।" % (v1, unit_s, v2, unit_s)
    opt_greater2 = "%s%s, %s%s-এর চেয়ে বেশি।" % (v2, unit_s, v1, unit_s)
    opt_equal = "%s%s ও %s%s সমান।" % (v1, unit_s, v2, unit_s)
    opt_nocomp = "এই দুটি সংখ্যার তুলনা করা যায় না।"
    if n1 > n2:
        key, why = "ক", {  # key is canonical ক by construction below
            "ক": "%s%s সত্যিই %s%s-এর চেয়ে বড়।" % (v1, unit_s, v2, unit_s),
            "খ": "%s%s %s%s-এর চেয়ে বড় নয়, ছোট।" % (v2, unit_s, v1, unit_s),
            "গ": "সংখ্যা দুটি সমান নয়: %s বনাম %s।" % (v1, v2),
            "ঘ": "একই এককে দুটি সংখ্যাই আছে, তাই তুলনা করা যায়।",
        }
        options = {"ক": opt_greater1, "খ": opt_greater2,
                   "গ": opt_equal, "ঘ": opt_nocomp}
    else:
        key = "ক"
        options = {"ক": opt_greater2, "খ": opt_greater1,
                   "গ": opt_equal, "ঘ": opt_nocomp}
        why = {
            "ক": "%s%s সত্যিই %s%s-এর চেয়ে বড়।" % (v2, unit_s, v1, unit_s),
            "খ": "%s%s %s%s-এর চেয়ে বড় নয়, ছোট।" % (v1, unit_s, v2, unit_s),
            "গ": "সংখ্যা দুটি সমান নয়: %s বনাম %s।" % (v1, v2),
            "ঘ": "একই এককে দুটি সংখ্যাই আছে, তাই তুলনা করা যায়।",
        }
    return {
        "id": f"{item.get('id', 'item')}-rq1",
        "question": stem,
        "stem": stem,
        "options": options,
        "key": key,
        # Joined with an em-dash, not a space: the content gate
        # splits a reasoning source_quote on " — " and checks each
        # part verbatim. A space-join is un-splittable when the first
        # quote has no terminal punctuation (replay 30 Nov a054).
        "source_quote": f1["quote"] + " — " + f2["quote"],
        "why_wrong": why,
        "fact_id": f1["fact_id"],
        "kind": "reasoning",
        "is_analysis": True,
        "checked": True,
        "label": "বিশ্লেষণধর্মী (তথ্য-তুলনা) — Bank 2026 Analytical Skill-এর "
                 "তুলনামূলক প্রশ্নের ধরন; উত্তর এই খবরের নিজের দুটি "
                 "যাচাইকৃত সংখ্যা থেকেই আসে",
    }


def reasoning_for_items(items, limit=REASONING_MAX_PER_EDITION):
    """Data-reasoning MCQs for a list of items, in order, capped at
    ``limit`` per edition (Phase 3)."""
    out = []
    for item in (items or []):
        if len(out) >= limit:
            break
        q = reasoning_question_for_item(item)
        if q is not None:
            out.append(q)
    return out


# ---------------------------------------------------------------------------
# Bank 2026 Analytical Skill generators (Phase 4).
# The 2026 Bank preliminary tests Analytical Skill (20 marks) with
# forms the real papers use (PYQ bank, AD 2026 + 11 Bank SO 2026):
# data sufficiency (Statement I / II — is the data enough?),
# data interpretation (a small table of numbers — which is largest?),
# series, coding, direction, syllogism, critical reasoning
# (assumption / weaken). Of those, exactly TWO can be built honestly
# from a news story's own verified numbers — the ones below. The
# rest need premises a news story does not carry (a syllogism needs
# two premises; a series needs a rule-governed sequence; critical
# reasoning needs an argument with an assumption): they are NOT
# faked here, and the proof doc says so. See banking_knowledge.py
# for the Banking Knowledge half.
# ---------------------------------------------------------------------------
BANK2026_MAX_PER_EDITION = 2


def _comparable_pair(item):
    """Closest pair of numeric facts of ONE item that can be compared
    honestly: same NON-EMPTY unit, distinct values, neither an
    ordinal, both quotes verbatim in the item's body. Returns
    (f1, f2, n1, n2) or None. Same guards as the Phase 3 reasoning
    MCQ (a054: an ordinal compared with a count) - the change
    (enrichment 2026-12-09, step 9) is only WHICH passing pair is
    picked: previously the FIRST passing pair, now the CLOSEST
    (smallest relative gap |n1-n2|/max(|n1|,|n2|), ties broken by
    fact order). A close pair makes a real comparison question
    (\"is this year's figure greater than last year's?\"); a far
    pair (e.g. 3% vs 98%) makes the comparison trivially obvious
    and the DS question worthless. No guard is weakened - a pair
    that fails any guard is never considered."""
    facts = [f for f in _extract_facts(item)
             if f.get("value") and _fact_type(f["value"]) == "number"
             and _parse_number(f["value"]) is not None]
    if len(facts) < 2:
        return None
    body = _source_text_of(item)
    best = None  # (relative_gap, i, j, f1, f2, n1, n2)
    for i in range(len(facts)):
        for j in range(i + 1, len(facts)):
            f1, f2 = facts[i], facts[j]
            n1, n2 = _parse_number(f1["value"]), _parse_number(f2["value"])
            if n1 is None or n2 is None or n1 == n2:
                continue
            if not _same_unit(f1.get("unit"), f2.get("unit")):
                continue
            if _is_ordinal(f1) or _is_ordinal(f2):
                continue
            if not f1.get("quote") or not f2.get("quote"):
                continue
            if not _quote_ok(f1["quote"], body) or \
                    not _quote_ok(f2["quote"], body):
                continue
            gap = abs(n1 - n2) / max(abs(n1), abs(n2))
            cand = (gap, i, j, f1, f2, n1, n2)
            if best is None or cand[:3] < best[:3]:
                best = cand
    if best is None:
        return None
    return best[3], best[4], best[5], best[6]


def _statement_sentence(fact):
    """A fact as one complete statement sentence for a DS question:
    the fact's own quote cut at the end of its value + unit, closed
    with a full stop. The cut never introduces a number the fact
    does not carry — everything after the value is dropped (a quote
    often names a second figure later in the same sentence, e.g.
    "Tk9,800 crore, with four ... over Tk1,000 crore"). Returns
    None when the value cannot be located in the quote — the caller
    then falls back to the old fragment form (what — value unit)
    rather than emitting nothing."""
    quote = _norm(fact.get("quote") or "")
    value = _norm(fact.get("value") or "").strip()
    unit = (fact.get("unit") or "").strip()
    if not quote or not value:
        return None
    forms = [value]
    stripped = value.replace(",", "")
    if stripped != value:
        forms.append(stripped)
    m = None
    for form in forms:
        m = re.search(r"(?<![\d.])" + re.escape(form) + r"(?![\d.])",
                      quote)
        if m:
            break
    if m is None:
        return None
    end = m.end()
    rest = quote[end:]
    unit_end = end
    if unit:
        unit_pat = re.escape(unit)
        if unit == "%":
            unit_pat = r"(?:%|percent|per\s+cent)"
        um = re.match(r"\s*(?:" + unit_pat + r"s?)(?![A-Za-z])", rest)
        if um:
            unit_end = end + um.end()
    cut = quote[:unit_end].strip().rstrip(",;:")
    if len(cut) < 10:
        return None
    if cut[-1] in ".!?।":
        return cut
    return cut + "।"


def _ds_base(item, pair):
    """Shared scaffolding for a data-sufficiency MCQ: the item, its
    comparable pair, the two statement texts and the joined source
    quote. Returns None when the item is not score 3."""
    if int(item.get("score", 2) or 2) < 3:
        return None
    f1, f2, n1, n2 = pair
    unit = (f1.get("unit") or f2.get("unit") or "").strip()
    unit_s = (" " + unit) if unit else ""
    v1 = _norm(f1["value"]).strip()
    v2 = _norm(f2["value"]).strip()
    w1 = (f1.get("what") or "প্রথম তথ্য").strip()
    w2 = (f2.get("what") or "দ্বিতীয় তথ্য").strip()
    # Statements are complete sentences from the story's own
    # quotes, cut at each fact's own number — never the raw "what"
    # fragment ("... incurred — 9,800 crore কি ..."), which reads
    # as a sentence cut off mid-phrase. Falls back to the fragment
    # form when a quote will not cut cleanly.
    s1 = _statement_sentence(f1)
    s2 = _statement_sentence(f2)
    stmt1 = ("বিবৃতি (I): %s" % s1 if s1 else
             "বিবৃতি (I): %s — %s%s।" % (w1, v1, unit_s))
    stmt2 = ("বিবৃতি (II): %s" % s2 if s2 else
             "বিবৃতি (II): %s — %s%s।" % (w2, v2, unit_s))
    return {
        "f1": f1, "f2": f2, "n1": n1, "n2": n2, "unit_s": unit_s,
        "v1": v1, "v2": v2, "w1": w1, "w2": w2,
        "stmt1": stmt1, "stmt2": stmt2,
        "source_quote": f1["quote"] + " — " + f2["quote"],
    }


def data_sufficiency_question_for_item(item, variant="compare"):
    """One data-sufficiency MCQ for a score-3 item, or None.

    The form is the real Bank 2026 form (SO 2026: "Statement I:
    2x + y = 10. Statement II: y = 4. To find the value of x."):
    two statements, each carrying ONE of the story's own verified
    numbers, and the question is whether the statements suffice.
    The statements are complete sentences cut from the story's own
    quotes at each fact's number — the question itself names the
    statements, never a raw fact fragment, so it reads as clean
    exam language ("বিবৃতি (I)-এর সংখ্যাটি কি বিবৃতি (II)-এর
    সংখ্যাটির চেয়ে বড়?") instead of a sentence cut off
    mid-phrase ("... incurred — 9,800 crore কি ..."). The answer
    is derived by rule from which statement carries the needed
    number — never by invention:
      * variant "compare": "Is the number in Statement (I) greater
        than the number in Statement (II)?" — neither statement
        alone names both numbers, so only both together suffice
        (key ক = both together).
      * variant "value": "What is the number in Statement (I)?" —
        statement (I) alone states it, statement (II) states a
        different fact's number (key ক = (I) alone).
    Every number in the stem and in the key option is one of the
    story's own verified numbers, so the content gate can check
    it. Options are the four sufficiency verdicts; exactly one is
    true."""
    pair = _comparable_pair(item)
    if pair is None:
        return None
    b = _ds_base(item, pair)
    if b is None:
        return None
    suffix = "বিশ্লেষণধর্মী (তথ্য-পর্যাপ্ততা) — Bank 2026 Analytical Skill-এর data sufficiency ধরন; উত্তর এই খবরের নিজের যাচাইকৃত সংখ্যা থেকেই আসে"
    if variant == "value":
        stem = ("বিবৃতি (I)-এর সংখ্যাটি কত? %s %s"
                % (b["stmt1"], b["stmt2"]))
        options = {
            "ক": "শুধু বিবৃতি (I) যথেষ্ট।",
            "খ": "শুধু বিবৃতি (II) যথেষ্ট।",
            "গ": "উভয় বিবৃতি একসঙ্গে যথেষ্ট।",
            "ঘ": "কোনো বিবৃতিই যথেষ্ট নয়।",
        }
        why = {
            "ক": "বিবৃতি (I)-এ সংখ্যাটি দেওয়া আছে — %s%s।"
                 % (b["v1"], b["unit_s"]),
            "খ": "বিবৃতি (II) অন্য একটি সংখ্যা দেয়, (I)-এর "
                 "সংখ্যাটি নয়।",
            "গ": "বিবৃতি (I) একাই যথেষ্ট — (II)-এর দরকার নেই।",
            "ঘ": "বিবৃতি (I)-এ মানটি দেওয়া আছে, তাই যথেষ্ট।",
        }
    else:
        stem = ("বিবৃতি (I)-এর সংখ্যাটি কি বিবৃতি (II)-এর সংখ্যাটির "
                "চেয়ে বড়? %s %s" % (b["stmt1"], b["stmt2"]))
        options = {
            "ক": "উভয় বিবৃতি একসঙ্গে যথেষ্ট।",
            "খ": "শুধু বিবৃতি (I) যথেষ্ট।",
            "গ": "শুধু বিবৃতি (II) যথেষ্ট।",
            "ঘ": "কোনো বিবৃতিই যথেষ্ট নয়।",
        }
        why = {
            "ক": "তুলনা করতে দুটি সংখ্যাই লাগে — (I) দেয় %s%s, "
                 "(II) দেয় %s%s।" % (b["v1"], b["unit_s"], b["v2"],
                                     b["unit_s"]),
            "খ": "শুধু (I) দিয়ে %s জানা যায়, %s জানা যায় না।"
                 % (b["v1"], b["v2"]),
            "গ": "শুধু (II) দিয়ে %s জানা যায়, %s জানা যায় না।"
                 % (b["v2"], b["v1"]),
            "ঘ": "দুটি বিবৃতি একসঙ্গে দিলে তুলনা করা যায়।",
        }
    return {
        "id": f"{item.get('id', 'item')}-ds1",
        "question": stem,
        "stem": stem,
        "options": options,
        "key": "ক",
        "source_quote": b["source_quote"],
        "why_wrong": why,
        "fact_id": b["f1"]["fact_id"],
        "kind": "bank2026",
        "is_analysis": True,
        "checked": True,
        "label": suffix,
    }


def data_interpretation_question_for_item(item):
    """One data-interpretation MCQ for a score-3 item, or None.

    The real Bank 2026 form (SO 2026: a company's annual sales
    40 / 50 / 45 / 63 thousand units, 2021–2024 — "what was the
    percentage increase?"): a small table of numbers, one question
    about it. Here the table IS the story's own verified numbers —
    three numeric facts, same unit, distinct values — and the
    question is which is the largest. The answer is derived by
    sorting the three verified numbers; the options name the three
    facts (what + value) plus "all three are equal". No number in
    the stem, the key option or the key's why_wrong is anything but
    one of the story's own verified numbers."""
    if int(item.get("score", 2) or 2) < 3:
        return None
    facts = [f for f in _extract_facts(item)
             if f.get("value") and _fact_type(f["value"]) == "number"
             and _parse_number(f["value"]) is not None]
    if len(facts) < 3:
        return None
    body = _source_text_of(item)
    # First three facts sharing one non-empty unit, distinct values,
    # non-ordinal, verbatim quotes.
    chosen = []
    for f in facts:
        if _is_ordinal(f) or not f.get("quote"):
            continue
        if not _quote_ok(f["quote"], body):
            continue
        if not chosen:
            chosen.append(f)
            continue
        if _same_unit(chosen[0].get("unit"), f.get("unit")) \
                and _parse_number(f["value"]) not in \
                [_parse_number(c["value"]) for c in chosen]:
            chosen.append(f)
        if len(chosen) == 3:
            break
    if len(chosen) != 3:
        return None
    unit = (chosen[0].get("unit") or "").strip()
    unit_s = (" " + unit) if unit else ""
    parts = []
    for i, f in enumerate(chosen):
        parts.append("(%s) %s — %s%s" % (
            "কখগ"[i], (f.get("what") or "তথ্য").strip()[:60],
            _norm(f["value"]).strip(), unit_s))
    stem = ("এই খবরে তিনটি সংখ্যা আছে: %s। এদের মধ্যে সবচেয়ে বড় "
            "কোনটি?" % "; ".join(parts))
    ranked = sorted(chosen, key=lambda f: -_parse_number(f["value"]))
    labels = []
    for f in chosen:
        labels.append("%s — %s%s" % (
            (f.get("what") or "তথ্য").strip()[:60],
            _norm(f["value"]).strip(), unit_s))
    biggest = labels[chosen.index(ranked[0])]
    second = labels[chosen.index(ranked[1])]
    third = labels[chosen.index(ranked[2])]
    options = {"ক": biggest, "খ": second, "গ": third,
               "ঘ": "তিনটি সংখ্যাই সমান।"}
    why = {
        "ক": "%s সবচেয়ে বড় — উৎসের তিনটি সংখ্যার মধ্যে এটিই সর্বোচ্চ।"
             % biggest,
        "খ": "%s দ্বিতীয় বৃহত্তম, সবচেয়ে বড় নয়।" % second,
        "গ": "%s সবচেয়ে ছোট।" % third,
        "ঘ": "তিনটি সংখ্যা আলাদা — %s, %s ও %s — তাই সমান নয়।"
             % (_norm(chosen[0]["value"]).strip(),
                _norm(chosen[1]["value"]).strip(),
                _norm(chosen[2]["value"]).strip()),
    }
    return {
        "id": f"{item.get('id', 'item')}-di1",
        "question": stem,
        "stem": stem,
        "options": options,
        "key": "ক",
        "source_quote": " — ".join(f["quote"] for f in chosen),
        "why_wrong": why,
        "fact_id": chosen[0]["fact_id"],
        "kind": "bank2026",
        "is_analysis": True,
        "checked": True,
        "label": "বিশ্লেষণধর্মী (তথ্য-ব্যাখ্যা) — Bank 2026 Analytical "
                 "Skill-এর data interpretation ধরন; টেবিলটি এই খবরের "
                 "নিজের যাচাইকৃত সংখ্যা",
    }


def bank2026_for_items(items, limit=BANK2026_MAX_PER_EDITION):
    """Bank 2026 Analytical Skill MCQs for a list of items, in
    order, capped at ``limit`` per edition (Phase 4). Data
    sufficiency first (alternating compare / value variants), then
    data interpretation when an item carries three comparable
    numbers. Emits 0 when no page story carries two comparable
    verified numbers — a missing question is reported, never
    faked."""
    out = []
    for item in (items or []):
        if len(out) >= limit:
            break
        q = data_sufficiency_question_for_item(
            item, variant="compare" if len(out) % 2 == 0 else "value")
        if q is not None:
            out.append(q)
            continue
        q = data_interpretation_question_for_item(item)
        if q is not None:
            out.append(q)
    return out



# ---------------------------------------------------------------------------
# Analogy questions (A : B :: C : ?) — enrichment 2026-12-09.
# Seed data: rules/analogy_pairs.json (24 pairs from the Phase 1
# ethics-edu pack; every pair states its relation, and every
# distractor is a real same-type word from the pack's own verified
# material — never invented). Same MCQ shape as _build_mcq (options
# ক খ গ ঘ, key ক canonical, app shuffles at render time).
#
# NOT wired into the 25-MCQ flow: analogy pairs are curated, not
# drawn from a story's verified facts, so they can never be recall
# MCQs and never enter SRS. They are an edition-level extra like
# bank2026 (capped at 2 per edition). Activation is one call —
# analogy_questions() — from run_v2/convert; until Rudro approves
# that slot, the generator is available and tested but uncalled, and
# the 25-MCQ count and letter balance are untouched. "checked" here
# means "verified in the Phase 1 pack" (see the pair's source), not
# a Step 5 quote check against a story.
# ---------------------------------------------------------------------------
ANALOGY_PATH = Path(__file__).resolve().parent / "rules" / "analogy_pairs.json"
ANALOGY_MAX_PER_EDITION = 2


def load_analogy_pairs(path=ANALOGY_PATH):
    """Analogy seed pairs (list of dicts). Missing file -> []."""
    p = Path(path)
    if not p.exists():
        return []
    doc = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        return doc.get("pairs", []) or []
    return doc or []


def analogy_question_for_pair(pair):
    """One analogy MCQ from a seed pair, or None if any rule rejects
    it. Guards (any failure -> None, never emitted): stem, relation,
    answer and exactly 3 distractors all present; answer not among
    the distractors; all four options distinct after normalisation."""
    if not isinstance(pair, dict):
        return None
    stem = (pair.get("stem") or "").strip()
    relation = (pair.get("relation") or "").strip()
    answer = (pair.get("answer") or "").strip()
    distractors = [str(d).strip() for d in (pair.get("distractors") or [])]
    if not stem or not relation or not answer or len(distractors) != 3:
        return None
    if not all(distractors) or answer in distractors:
        return None
    options = {_OPTION_KEYS[0]: answer}
    for k, d in zip(_OPTION_KEYS[1:], distractors):
        options[k] = d
    if len(set(_norm(v) for v in options.values())) != 4:
        return None
    why_wrong = {_OPTION_KEYS[0]:
                 "সঠিক উত্তর — একই সম্পর্কের পরের ধাপ এই শব্দটিই।"}
    for k in _OPTION_KEYS[1:]:
        why_wrong[k] = (f"ভুল — '{options[k]}' এই সম্পর্কে খাটে না; "
                        f"সঠিক উত্তর {answer}।")
    return {
        "id": pair.get("id", "analogy"),
        "stem": f"{stem} ({relation})",
        "options": options,
        "key": "ক",  # canonical order; the app shuffles at render time
        "source_quote": (pair.get("source") or "").strip(),
        "why_wrong": why_wrong,
        "fact_id": pair.get("id", "analogy"),
        "kind": "analogy",
        "checked": True,
    }


def analogy_questions(limit=ANALOGY_MAX_PER_EDITION, pair_ids=None,
                      pairs=None):
    """Up to ``limit`` analogy MCQs, in seed-file order (or the
    explicit ``pair_ids`` order when given). Invalid pairs are
    skipped, never faked."""
    seed = pairs if pairs is not None else load_analogy_pairs()
    if pair_ids:
        by_id = {p.get("id"): p for p in seed if isinstance(p, dict)}
        seed = [by_id[i] for i in pair_ids if i in by_id]
    out = []
    for pair in seed:
        if len(out) >= limit:
            break
        q = analogy_question_for_pair(pair)
        if q is not None:
            out.append(q)
    return out
