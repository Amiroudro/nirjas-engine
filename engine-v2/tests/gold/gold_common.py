#!/usr/bin/env python3
"""Shared helpers for the P2 gold EN/BN pairs (2026-12-20).

Used by extract_gold.py (builds gold_pairs_vN.json), tm_probe.py
(headline-skeleton translation-memory assessment) and
tests/test_p2_gold.py (regression). Stdlib only.

Numeral rule (the gold filter): digit-normalised numeral MULTISETS of
EN headline+summary and BN headline+summary must be exactly equal.
Bengali digits map to Latin, thousands commas are dropped, trailing
decimal zeros are dropped ('4.60' == '4.6'). Nothing smarter: unit
conversions (Tk418.79 billion == 41,879 crore), spelled-out numbers
('Fifty-five' == 55, 'three' == 3) and headline-only figures all count
as mismatches and exclude the story from gold. That is deliberate --
gold is the strict subset a regression test can assert on without
exceptions; every exclusion is recorded in the gold file metadata.
"""
import re
import unicodedata
from collections import Counter

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
BN_SCRIPT_RE = re.compile(r"[ঀ-৿]")


def numerals(text):
    """Digit-normalised numerals in *text*, in order of appearance."""
    out = []
    for m in _NUM_RE.finditer((text or "").translate(BN_DIGITS)):
        v = m.group(0).replace(",", "")
        if "." in v:
            v = v.rstrip("0").rstrip(".") or "0"
        if "." not in v:
            v = v.lstrip("0") or "0"
        out.append(v)
    return out


def numeral_diff(en_text, bn_text):
    """(en_only, bn_only) numeral lists; both empty == preserved."""
    en, bn = Counter(numerals(en_text)), Counter(numerals(bn_text))
    return (sorted((en - bn).elements(), key=float),
            sorted((bn - en).elements(), key=float))


# ---------------------------------------------------------------- entities
# Latin proper nouns / acronyms in the English side. In the Bengali
# side they are almost always transliterated into Bengali script
# (US -> যুক্তরাষ্ট্র, EU -> ইইউ), so presence in Latin form is RECORDED,
# never asserted. Sentence-initial capitalised common words and
# month/weekday names are not entities.
_SENTENCE_STARTERS = {
    "The", "A", "An", "In", "On", "At", "After", "Before", "According",
    "Opinion", "Counting", "Speaking", "There", "It", "He", "She",
    "They", "This", "That", "Nearly", "More", "Three", "Four", "Two",
    "First", "Second", "New", "Key", "US",  # US handled as acronym below
}
_MONTHS_WEEKDAYS = {
    "January", "February", "March", "April", "May", "June", "July",
    "August", "September", "October", "November", "December",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
    "Saturday", "Sunday",
}
_ENTITY_RE = re.compile(
    r"\b(?:[A-Z]{2,6}|[A-Z][a-z]+(?:['’][a-z]+)?)"
    r"(?:\s+(?:of|the|for)\s+(?:[A-Z]{2,6}|[A-Z][a-z]+)"
    r"|\s+(?:[A-Z]{2,6}|[A-Z][a-z]+(?:['’][a-z]+)?))*")


def entities(en_text, bn_text):
    """[{text, kind: acronym|proper, in_bn_latin: bool}], de-duplicated.

    A capitalised sequence counts as an entity when it is an acronym,
    has 2+ words, or appears capitalised mid-sentence at least once.
    Single capitalised words seen only at sentence starts are dropped
    (they are usually ordinary words), as are months/weekdays.
    """
    text = en_text or ""
    seen = {}
    for m in _ENTITY_RE.finditer(text):
        ent = re.sub(r"^(?:The|A|An)\s+", "", m.group(0).strip())
        words = ent.split()
        if ent in _MONTHS_WEEKDAYS or ent in _SENTENCE_STARTERS - {"US"}:
            continue
        # Sentence-initial? (start of text or after . ! ? : --)
        before = text[:m.start()].rstrip()
        initial = not before or before[-1] in ".!?:—-\"'‘’“”("
        kind = "acronym" if re.fullmatch(r"[A-Z]{2,6}", ent) else "proper"
        strong = kind == "acronym" or len(words) > 1 or not initial
        prev = seen.get(ent)
        if prev is None:
            seen[ent] = {"text": ent, "kind": kind,
                         "in_bn_latin": ent in (bn_text or ""),
                         "_strong": strong}
        elif strong:
            prev["_strong"] = True
    out = []
    for ent in seen.values():
        if ent.pop("_strong"):
            out.append(ent)
    return out


# ---------------------------------------------------------------- skeleton
def normalise_bn(text):
    """NFC (which folds the nukta forms য়/ড়/ঢ় to one spelling) +
    ZW(N)J removal, so the same Bengali word typed two ways
    skeletons identically."""
    t = unicodedata.normalize("NFC", text or "")
    return t.replace("‌", "").replace("‍", "")


def headline_skeleton(headline_bn):
    """BN headline with numerals masked to <NUM> and punctuation
    stripped: the translation-memory key. Entities are NOT masked --
    Bengali has no capitalisation to spot them with, and masking
    guessed entities would manufacture false matches."""
    t = normalise_bn(headline_bn)
    t = re.sub(r"[০-৯0-9][০-৯0-9,\.]*%?", "<NUM>", t)
    # Keep the whole Bengali block: \w alone strips vowel signs.
    t = re.sub(r"[^\w<>ঀ-৿ ]", " ", t, flags=re.UNICODE)
    return " ".join(t.split())


def skeleton_tokens(headline_bn):
    return set(headline_skeleton(headline_bn).split())


def facts_from_bn_story(bn_story):
    """Composer-shaped facts {quote, value, unit, status} extracted
    from a BN overlay story's key_facts. value is the first numeral
    of the key_fact value (Latin digits); unit is '%' when the value
    carries শতাংশ/%, else ''. Facts with no numeral are skipped."""
    facts = []
    for kf in bn_story.get("key_facts") or []:
        raw_value = kf.get("value") or ""
        nums = numerals(raw_value)
        if not nums:
            continue
        facts.append({
            "quote": kf.get("original") or bn_story.get("summary") or "",
            "value": nums[0],
            "unit": "%" if ("শতাংশ" in raw_value or "%" in raw_value) else "",
            "status": "happened",
        })
    return facts
