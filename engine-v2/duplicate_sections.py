#!/usr/bin/env python3
"""Duplicate-section detection + emission guards (2026-12-23).

Rudro's complaint: the same fact repeated 4-6x per story -- hero
question, মূল সংখ্যা, এক লাইনে, stickers, Remember, "Why it
matters" = "মূল তথ্য: <question>", "How it appears in exams" =
Remember Q/A repeat. The app worker dedupes at render time; this
module stops the ENGINE emitting the duplicates for future editions.

What counts as a duplicate SECTION (prose blocks the reader sees as
distinct sections on one story page):

  * why_it_matters duplicating one_liner / summary / a key_fact
    Q+A / an exam_qa Q+A, or carrying a template frame
    ("Key fact to remember:", "মূল তথ্য:", "মনে রাখার তথ্য:").
  * exam_facts duplicating summary / one_liner (the old fallback
    exam_facts = summary when no sentence was left over).
  * exam_relevance carrying only the fixed per-topic template
    (no story-specific subject/node/question-type).
  * exam_qa repeating a key_fact (Remember) Q+A verbatim.
  * a sticker statement (key_facts[].original first sentence)
    duplicating the one_liner -- ADVISORY only: original is also
    the evidence sentence, so it is never deleted here; the
    converter prefers a distinct supporting sentence when one
    exists and the app hides a duplicate sticker.

What does NOT count (format transforms of the same fact for a
different study mode / time, by design): hero figure+label,
verified_facts (= key_facts in the learning module), revision
flashcards, recall cloze, MCQ practice, detail/what_happened
(container fields holding the full sentence set). Flagging those
would flag 100% of stories and teach nothing.

Normalization: Bengali digits -> Latin, lowercase, punctuation
stripped, whitespace collapsed, template prefixes removed.
Containment: normalized A inside normalized B (or vice versa)
with the shorter side >= 4 tokens counts as duplication; token
Jaccard >= 0.85 also counts.

Flags:
  NIRJAS_DEDUPE_SECTIONS=0  rollback: converter emits old shape.
  NIRJAS_DUP_GATE=advisory|blocking|off
                            gate check 19 mode (default advisory
                            until replay proof is clean; see
                            docs/decisions/ADR-0009-duplicate-sections.md).
Stdlib only.
"""
import os
import re
import unicodedata

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

_TEMPLATE_PREFIXES = (
    "key fact to remember", "মূল তথ্য", "মনে রাখার তথ্য",
    "key fact", "মূল সংখ্যা",
)

# Fixed per-topic templates: why_important (step4_facts WHY_TEMPLATES)
# and EXAM_RELEVANCE (convert_to_app). A why/relevance line that is
# one of these carries no story-specific context.
GENERIC_TEMPLATES = {
    "এই খবরটি পরীক্ষার সাধারণ জ্ঞান ও সাম্প্রতিক ঘটনা অংশের জন্য প্রাসঙ্গিক",
    "আইন, অধ্যাদেশ বা সরকারি সিদ্ধান্ত পরীক্ষায় রাষ্ট্র, আইন ও প্রশাসন অংশে জিজ্ঞাসা করা হয়",
    "অর্থনীতির এই তথ্য বাজেট, প্রবৃদ্ধি ও বাণিজ্য সংক্রান্ত প্রশ্নের ভিত্তি",
    "বিজ্ঞান ও প্রযুক্তির অগ্রগতি সাধারণ বিজ্ঞান অংশের প্রশ্নের উৎস",
    "প্রতিবেশী দেশ ও বৈশ্বিক সম্পর্কের খবর আন্তর্জাতিক বিষয়াবলি অংশের জন্য গুরুত্বপূর্ণ",
    "আন্তর্জাতিক সংস্থার সিদ্ধান্ত বাংলাদেশের অর্থনীতি ও কূটনীতির সঙ্গে যুক্ত বলে পরীক্ষায় আসে",
    "জলবায়ু ও দুর্যোগ সংক্রান্ত তথ্য পরিবেশ ও ভূগোল অংশে জিজ্ঞাসা করা হয়",
    "পুরস্কার, নিয়োগ ও বিশিষ্ট ব্যক্তির তথ্য পরীক্ষার সাধারণ জ্ঞান অংশে থাকে",
    "বাংলাদেশ ব্যাংকের নীতি ও ব্যাংক খাতের সিদ্ধান্ত ব্যাংক নিয়োগ পরীক্ষায় গুরুত্বপূর্ণ",
    "বড় টুর্নামেন্ট ও রেকর্ড খেলাধুলা বিষয়ক সাধারণ জ্ঞানে আসে",
    "politics, law and administration -- core bcs/bank bangladesh-affairs topic",
    "bangladesh affairs -- core bcs/bank topic",
    "economy and banking -- core bcs/bank economy topic",
    "banking and finance -- core bcs/bank economy topic",
    "international organisations -- core bcs/bank international-affairs topic",
    "international relations -- core bcs/bank international-affairs topic",
    "environment and health -- bcs/bank science and environment topic",
    "science and technology -- core bcs/bank science topic",
    "sports and current events -- bcs/bank current-affairs topic",
    "people and awards -- bcs/bank current-affairs topic",
    "editorial and opinion -- focus writing and bcs/bank analysis material",
}


def dedupe_enabled():
    return os.environ.get("NIRJAS_DEDUPE_SECTIONS", "1") != "0"


def gate_mode():
    mode = os.environ.get("NIRJAS_DUP_GATE", "advisory").strip().lower()
    return mode if mode in ("advisory", "blocking", "off") else "advisory"


def normalize(text):
    """Normalized comparison form: BN digits -> Latin, lowercase,
    template prefix + punctuation stripped, spaces collapsed."""
    t = (text or "").translate(BN_DIGITS).lower().strip()
    t = re.sub(r"^\[পটভূমি\]\s*", "", t)
    for prefix in _TEMPLATE_PREFIXES:
        if t.startswith(prefix):
            t = t[len(prefix):].lstrip(" :：-—")
            break
    # Keep letters/marks/numbers (Bengali vowel signs are combining
    # marks, not \w -- stripping them mangles every BN word).
    t = "".join(ch if (ch.isspace() or ch == "%" or
                       unicodedata.category(ch)[0] in "LMN")
                else " " for ch in t)
    return re.sub(r"\s+", " ", t).strip()


def is_generic_template(text):
    return normalize(text) in {normalize(g) for g in GENERIC_TEMPLATES}


def has_template_frame(text):
    t = (text or "").strip().lower()
    return any(t.startswith(p) for p in _TEMPLATE_PREFIXES)


def duplicates(a, b):
    """True when normalized a and b state the same content:
    equality, containment (shorter side >= 4 tokens), or token
    Jaccard >= 0.85."""
    na, nb = normalize(a), normalize(b)
    if not na or not nb:
        return False
    if na == nb:
        return True
    ta, tb = na.split(), nb.split()
    if min(len(ta), len(tb)) >= 4 and (na in nb or nb in na):
        return True
    sa, sb = set(ta), set(tb)
    if sa and sb and len(sa & sb) / len(sa | sb) >= 0.85:
        return True
    return False


def distinct_why(candidate, *already_shown):
    """The why line to emit: candidate only when it is a real,
    source-supported context sentence -- non-empty, not a generic
    template, no template frame, and not duplicating anything
    already shown (one_liner/summary/key_fact Q+A/...). Else ''
    (section omitted; key stays for contract v1)."""
    text = (candidate or "").strip()
    if not text or has_template_frame(text) or is_generic_template(text):
        return ""
    if any(duplicates(text, other) for other in already_shown if other):
        return ""
    return text


def distinct_exam_relevance(candidate, *already_shown):
    """Exam angle to emit: only a story-specific subject/node/
    question-type line. The fixed per-topic template is not
    story-specific, so it is omitted ('')."""
    text = (candidate or "").strip()
    if not text or is_generic_template(text):
        return ""
    if any(duplicates(text, other) for other in already_shown if other):
        return ""
    return text


def _qa_text(qa):
    return f"{qa.get('q', '')} {qa.get('a', '')}".strip()


def check_story(story, bn_story=None):
    """Duplicate-section flags for one story: list of dicts
    {story, pair, kind, detail}. kind: 'duplicate' (blocking-
    eligible) or 'advisory' (sticker evidence sentence)."""
    sid = story.get("id", "?")
    flags = []

    def flag(pair, kind, detail):
        flags.append({"story": sid, "pair": pair, "kind": kind,
                      "detail": detail[:160]})

    for lang, s in (("en", story), ("bn", bn_story or {})):
        if not s:
            continue
        why = (s.get("why_it_matters") or "").strip()
        if why:
            if has_template_frame(why):
                flag(f"{lang}.why_it_matters~template", "duplicate", why)
            elif is_generic_template(why):
                flag(f"{lang}.why_it_matters~generic", "duplicate", why)
            else:
                for other in ("one_liner", "summary"):
                    if duplicates(why, s.get(other, "")):
                        flag(f"{lang}.why_it_matters~{other}",
                             "duplicate", why)
                for kf in s.get("key_facts", []) or []:
                    if duplicates(why, f"{kf.get('label', '')} "
                                       f"{kf.get('value', '')}"):
                        flag(f"{lang}.why_it_matters~key_fact",
                             "duplicate", why)
                        break
        exam_facts = (s.get("exam_facts") or "").strip()
        if exam_facts:
            for other in ("summary", "one_liner"):
                if duplicates(exam_facts, s.get(other, "")):
                    flag(f"{lang}.exam_facts~{other}", "duplicate",
                         exam_facts)
        relevance = (s.get("exam_relevance") or "").strip()
        if relevance and is_generic_template(relevance):
            flag(f"{lang}.exam_relevance~generic", "duplicate", relevance)
        # exam_qa (How it appears in exams) vs key_facts (Remember)
        kf_pairs = {(normalize(kf.get("label", "")),
                     normalize(kf.get("value", "")))
                    for kf in s.get("key_facts", []) or []}
        for qa in s.get("exam_qa", []) or []:
            if (normalize(qa.get("q", "")), normalize(qa.get("a", ""))) \
                    in kf_pairs:
                flag(f"{lang}.exam_qa~key_fact", "duplicate",
                     _qa_text(qa))
        # Sticker statement (key_fact original) vs one_liner: advisory.
        one = s.get("one_liner", "")
        for kf in s.get("key_facts", []) or []:
            orig = (kf.get("original") or "").strip()
            if orig and one and duplicates(orig, one):
                flag(f"{lang}.sticker~one_liner", "advisory", orig)
                break
    return flags


def check_edition(data, bn=None):
    """All flags for an edition dict (+ optional BN overlay)."""
    bn_stories = (bn or {}).get("stories") or {}
    flags = []
    for story in (data or {}).get("stories", []) or []:
        flags.extend(check_story(story, bn_stories.get(story.get("id"))))
    return flags


def summarise(flags, n_stories):
    dup = [f for f in flags if f["kind"] == "duplicate"]
    adv = [f for f in flags if f["kind"] == "advisory"]
    stories = {f["story"] for f in dup}
    pairs = {}
    for f in dup:
        pairs[f["pair"]] = pairs.get(f["pair"], 0) + 1
    return {"stories": n_stories, "duplicate_flags": len(dup),
            "stories_flagged": len(stories),
            "advisory_flags": len(adv), "pairs": pairs}
