#!/usr/bin/env python3
"""v2 -> app converter (Nirjas engine v2).

Reads one v2 dry-run directory (page + questions + vocab + articles,
and items-<date>.json when run_v2.py persisted it) and writes
app-format edition files to a STAGING directory
(runs/<date>/app-format/ -- NEVER editions/):

  data-<date>.json   English canonical edition (v1 app contract)
  bn-<date>.json     Bengali overlay (v1 app contract)
  index-<date>.json  full index.json with the new entry appended
                     (built by copying the live editions/index.json)
  conversion-report-<date>.json / .md

Stdlib only. Never imports v1 (engine/, tools/) -- the v1 coverage
formula and the check_data.py #4 number-preservation rule are copied
here, not imported. Nothing is published, synced or switched live.

Honesty rules (see the conversion report for the full mapping table):
  * Every string traces to a v2 verified fact, a v2 question, or the
    vocab bank. EN prose is rendered from facts_en QUOTES (verbatim
    article sentences), never from the fragmentary "what" fields.
  * No fact, number, name or quote is invented. Where the v1 contract
    wants something v2 does not have (key_people, Bangla structured
    facts for 15 Nov), the field is left empty and the report says so.
  * The editorial slot carries headline/source/url/summary only, so
    its structured fields are mechanically derived from that summary
    (labelled as such in the report).

Usage:
  python3 convert_to_app.py --date 2026-11-15
  python3 convert_to_app.py --date 2026-11-15 --run-dir runs/2026-11-15 \
      --staging runs/2026-11-15/app-format
  python3 convert_to_app.py --date 2026-11-17 --learning-modules \
      --run-dir <scratch-run> --staging <scratch-staging>
      # opt-in ONLY: attach the 11-section learning_module (v2) to
      # every story (learning_module.py) and set renovation_format
      # "learning-module-v2". Default OFF -- the live daily path
      # (run_v2_daily.py) never passes the flag, so Edition 12 (18 Nov
      # 08:00) and every unproven run convert exactly as before. The
      # new format is wired into the live path only after a dry-run
      # proves gate 15/15 with it (target: Edition 13 at the earliest).
"""
import argparse
import copy
import json
import os
import random
import re
import sys
import unicodedata
from datetime import date as _date, datetime, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path

try:
    import learning_module
except ImportError:  # imported from another cwd: engine-v2 dir is HERE
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import learning_module

import number_context

try:
    import sentence_composer as sc
except ImportError:  # imported from another cwd: engine-v2 dir is HERE
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import sentence_composer as sc

try:
    import concept_chains
except ImportError:  # imported from another cwd: engine-v2 dir is HERE
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import concept_chains

try:
    import bn_sense_gate
except ImportError:  # imported from another cwd: engine-v2 dir is HERE
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bn_sense_gate

try:
    import duplicate_sections as dupsec
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import duplicate_sections as dupsec

try:
    import question_quality
except ImportError:  # imported from another cwd: engine-v2 dir is HERE
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import question_quality

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EDITIONS_DIR = ROOT / "editions"
MAX_STORIES = 50          # hard ceiling (story_config, 2026-12-19
                          # expansion: target 30 total incl. editorial,
                          # up to 50 when material supports, floor 12)
N_MCQS = 25
N_VOCAB_MCQ = 10
N_PHRASE_MCQ = 2
N_PHRASES = 10          # Step 10 target (step10_vocab.N_PHRASES);
                        # the self-checks below require exactly 10 phrases
N_CA_MCQ = 13

# v2 topic -> v1 fixed category (validate_editions.py FIXED_CATEGORIES).
# v1 has no Environment/Health or Sports bucket: ENV maps to Bangladesh
# (v2 ENV items in this corpus are Bangladesh stories); SPORT/PEOPLE map
# to Bangladesh when the headline names Bangladesh, else World.
CATEGORY_MAP = {
    "BD-GOV": "Politics", "BD-NATL": "Bangladesh",
    "BD-ECO": "Economy & Banking", "BD-BANK": "Economy & Banking",
    "INT-ORG": "World", "INT-REL": "World",
    "ENV": "Bangladesh", "SCI": "Technology",
}
EXAM_RELEVANCE = {
    "BD-GOV": "Politics, law and administration -- core BCS/Bank Bangladesh-affairs topic.",
    "BD-NATL": "Bangladesh affairs -- core BCS/Bank topic.",
    "BD-ECO": "Economy and banking -- core BCS/Bank economy topic.",
    "BD-BANK": "Banking and finance -- core BCS/Bank economy topic.",
    "INT-ORG": "International organisations -- core BCS/Bank international-affairs topic.",
    "INT-REL": "International relations -- core BCS/Bank international-affairs topic.",
    "ENV": "Environment and health -- BCS/Bank science and environment topic.",
    "SCI": "Science and technology -- core BCS/Bank science topic.",
    "SPORT": "Sports and current events -- BCS/Bank current-affairs topic.",
    "PEOPLE": "People and awards -- BCS/Bank current-affairs topic.",
    "EDITORIAL": "Editorial and opinion -- Focus Writing and BCS/Bank analysis material.",
}
TOPIC_LABEL = {
    "BD-GOV": "politics, law and administration",
    "BD-NATL": "Bangladesh affairs",
    "BD-ECO": "the economy and banking",
    "BD-BANK": "banking and finance",
    "INT-ORG": "international organisations",
    "INT-REL": "international relations",
    "ENV": "the environment and public health",
    "SCI": "science and technology",
    "SPORT": "sport and current events",
    "PEOPLE": "people and awards",
}
STOPWORDS = set("""a an the of in on at to for and or by with from as is are was were
be been it its this that these those after before over under into about has
have had will would can could should may might not no nor but if then than
so such only own same too very just also more most other some any each when
while who whom which what how why always never""".split())
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
LATIN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
BN_MONTHS = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন",
             "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]
_MONTH_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|"
    r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|"
    r"Nov|Dec)\b", re.IGNORECASE)
_ISO_DATE_RE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_DMY_RE = re.compile(
    r"\b(\d{1,2})\s+(January|February|March|April|May|June|July|August|"
    r"September|October|November|December)\s+(\d{4})\b", re.IGNORECASE)
_BN_SUFFIXES = ("এর", "গুলোর", "গুলো", "দের", "সহ", "থেকে", "জন্য", "মধ্যে",
                "দিয়ে", "পর", "আগে", "কে", "তে", "য়", "টি", "টা", "এ", "র")
_HYPHEN_SUFFIX_RE = re.compile(
    "[A-Za-z][A-Za-z0-9./]*[-–](?:" + "|".join(_BN_SUFFIXES) + ")"
    r"(?![\u0980-\u09FF])")
_ZERO_WIDTH = ("\u200b", "\u200c", "\u200d", "\ufeff")
_FORBIDDEN_OPTIONS = ("সবগুলো", "কোনোটিই নয়", "কোনোটিই না", "সবগুলোই")


def log(msg):
    print(f"[convert] {msg}")


def clean(text):
    """Strip zero-width chars, collapse whitespace. No content change."""
    t = unicodedata.normalize("NFC", str(text or ""))
    for ch in _ZERO_WIDTH:
        t = t.replace(ch, "")
    return re.sub(r"\s+", " ", t).strip()


def norm(text):
    """Normalised text for comparisons: NFC, Bangla->Latin digits."""
    return re.sub(r"\s+", " ", clean(text).translate(LATIN_DIGITS)).strip().lower()


def bn_sanitise(text):
    """Make a string safe for bn-*.json under tools/validate_bangla.dart.

    Mirrors lib/utils/bangla_format.dart detectors exactly: no Latin
    digits, no English months, no 'Tk', no Latin-word+hyphen+Bangla
    suffix, no $...Latin-digit figure. Conversions only -- nothing is
    added or removed except a hyphen turned into a space.
    """
    t = clean(text)
    # ISO dates -> Bangla date ("2026-11-15" -> "১৫ নভেম্বর ২০২৬").
    def _iso(m):
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            _date(y, mo, d)
        except ValueError:
            return m.group(0)
        return f"{str(d).translate(BN_DIGITS)} {BN_MONTHS[mo - 1]} {str(y).translate(BN_DIGITS)}"
    t = _ISO_DATE_RE.sub(_iso, t)
    # "15 November 2026" -> Bangla date.
    def _dmy(m):
        d, mon, y = int(m.group(1)), m.group(2), m.group(3)
        idx = [e.lower() for e in EN_MONTHS].index(mon.lower())
        return f"{str(d).translate(BN_DIGITS)} {BN_MONTHS[idx]} {y.translate(BN_DIGITS)}"
    t = _DMY_RE.sub(_dmy, t)
    # Remaining English month names -> Bangla months.
    def _mon(m):
        w = m.group(0)
        low = w.lower()
        for i, name in enumerate(EN_MONTHS):
            if low == name.lower() or low in (
                    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep",
                    "sept", "oct", "nov", "dec"):
                if low in ("jan", "feb", "mar", "apr", "jun", "jul", "aug",
                           "sep", "sept", "oct", "nov", "dec"):
                    abbr = ["jan", "feb", "mar", "apr", "may", "jun", "jul",
                            "aug", "sep", "oct", "nov", "dec"]
                    if low in abbr:
                        return BN_MONTHS[abbr.index(low)]
                return BN_MONTHS[i]
        return w
    t = _MONTH_RE.sub(_mon, t)
    # Latin digits -> Bangla digits.
    t = t.translate(BN_DIGITS)
    # 'Tk' (not followed by a Latin letter) -> 'টাকা'.
    t = re.sub(r"Tk(?![A-Za-z])", "টাকা", t)
    # Latin word + hyphen + Bangla suffix -> space instead of hyphen.
    t = _HYPHEN_SUFFIX_RE.sub(lambda m: m.group(0).replace("-", " ", 1).replace("–", " ", 1), t)
    return t


def bn_violations(text):
    """Python re-implementation of findBanglaViolations() (Dart) for the
    converter's own self-check. Returns a list of (kind, match)."""
    out = []
    # NOTE: Dart's \d matches ASCII 0-9 only (Dart RegExp is not
    # Unicode-aware for \d), so the replica must use [0-9], not \d --
    # Python's \d would also match Bangla digits ০-৯.
    for m in re.finditer(r"[0-9][0-9,]*(?:\.[0-9]+)?", text):
        out.append(("latinDigits", m.group(0)))
    for m in _MONTH_RE.finditer(text):
        out.append(("englishMonth", m.group(0)))
    for m in re.finditer(r"\b(?:May|March|Mar)\b", text):
        out.append(("englishMonth", m.group(0)))
    for m in re.finditer(r"Tk(?![A-Za-z])", text):
        out.append(("tk", m.group(0)))
    for m in _HYPHEN_SUFFIX_RE.finditer(text):
        out.append(("hyphenSuffix", m.group(0)))
    for m in re.finditer(
            r"(?:US)?\$\s*[0-9][0-9,]*(?:\.[0-9]+)?(?:\s*[-–]\s*[0-9][0-9,]*(?:\.[0-9]+)?)?"
            r"\s*(?:মিলিয়ন|বিলিয়ন|কোটি|লাখ)", text):
        out.append(("hyphenSuffix", m.group(0)))
    return out


def parse_pubdate(raw):
    """Article published date -> datetime or None. Copied logic (v2 must
    not import v1): RFC-2822 via email.utils, ISO via fromisoformat."""
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return parsedate_to_datetime(raw)
    except Exception:
        pass
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except Exception:
        return None


def pub_date_iso(raw):
    dt = parse_pubdate(raw)
    return dt.strftime("%Y-%m-%d") if dt is not None else ""


def coverage_label(day):
    """v1 coverage formula, copied (v2 must not import v1 common.py):
    previous day 07:47 Dhaka -> date 07:47 Dhaka."""
    prev = day - timedelta(days=1)
    return (f"{prev.strftime('%d %b %Y')}, 7:47 AM to "
            f"{day.strftime('%Y-%m-%d')}, 7:47 AM (Asia/Dhaka)")


def words_of(text, limit=None):
    return (clean(text).split()[:limit] if limit else clean(text).split())


def truncate_words(text, limit):
    w = words_of(text)
    if len(w) <= limit:
        return clean(text)
    return " ".join(w[:limit]) + "…"


# --- one_liner gist rule (2026-11-29, Rudro's rule) ----------------------
# A one_liner is the FULL news statement, very briefly: 1-2 complete
# sentences, at most 45 words in total, carrying who did what, the key
# numbers (from/to, amounts), the date, and the trigger when they are
# part of the news. "One line" does NOT mean literally one line: 1
# sentence or 2, very short, but a reader who reads ONLY the gist
# must know the whole news. It is NEVER produced by cutting a
# sentence after N words: the old truncate_words(..., 20) appended
# '…' and shipped 314/367 EN and 310/367 BN one_liners as
# mid-sentence fragments (the 26 Nov Trump tariff story ended
# '…including Bangladesh, China, India and the…'). The 2026-11-26
# fix then cut at clause boundaries to <=28 words -- but a clause
# cut drops the numbers (26 Nov CA02: "Bangladesh raised garment
# workers' minimum wage by 36%." lost Tk 12,500 -> Tk 17,000, $139,
# 25 November and the protests). So: keep the whole first sentence
# when it fits in 45 words; only when it is longer, cut at a clause
# boundary keeping the LONGEST complete head <=45 words; if the
# first sentence is short (<15 words) and a second sentence exists,
# append it when the total stays <=45 words. The 20-word cap
# (2026-11-27) is SUPERSEDED by this rule -- it is what made gists
# empty. A "fact: value (date)" line is not a gist sentence.
# validate_one_liner() RAISES on any violation -- a bad one_liner
# must fail the run, never publish silently. NOTE on the BN story
# site (2026-11-30 fix for the a343 crash): v2 BN text is built from
# "fact: value (date)" fact lines, so there is usually no real
# Bengali sentence to gist from -- and the old derivation
# (gist_sentence(fact_lines[0])) crashed the run on 14 of the 15
# page stories on 2026-11-29, not just a343. bn_gist_for_story()
# below derives the BN gist in tiers instead: a real Bengali sentence
# when one exists (fact line, else a Bengali quote), else a
# telegraphic digest of the first fact line (topic + key number +
# date, untranslated English dropped -- no verb, because the
# glossary has no verb translations and guessing one would invent
# the news). Two validator adjustments in the same fix, both
# documented at validate_one_liner: (1) the salad test counts only
# LOWERCASE Latin runs -- capitalised runs are proper nouns, which
# v2 BN text keeps in Latin by design, and the old all-Latin ratio
# made any gist about foreign names unpassable; (2) an EN one_liner
# may be Bengali only for a Bengali-source story, where no English
# sentence exists at all. The lasting fix at source is still a real
# Bengali summary sentence per v2 story (Step 6). The v1 fallback
# still publishes: its BN summaries are real sentences.
_GIST_CUTS_EN = [", while ", ", as ", ", after ", ", before ", ", which ",
                 ", where ", ", amid ", ", despite ", ", citing ",
                 ", pushing ", ", ending ", ", centring ", ", driven by ",
                 ", with ", ", according to ", ", even as ", ", even ",
                 ", up ", ", down ", ", accounting for ", ", who ",
                 ", to ", ", following ", ", over ", ", under ",
                 "; ", " — ", " -- ", ", and ", ", but "]
_GIST_CUTS_BN = [" — ", "; ", ", যেখানে ", ", যদিও ", ", কারণ ", ", ফলে ",
                 ", তবে ", ", আর ", ", এবং ", ", যা ", ", এতে ", ", যখন "]
_GIST_FN_WORDS = {"of", "and", "the", "for", "in", "on", "at", "to",
                  "by", "with", "from", "per", "vs", "a", "an"}
_GIST_FACTLINE_RE = re.compile(r":\s*[^।]*\(\d{1,2} [^)]+ \d{4}\)\s*।?\s*$")
_GIST_BN_ABBREV = {"মো", "ড", "ডা", "প্রো", "মি", "শ্রী", "মোঃ", "ডঃ"}


_GIST_MAX_WORDS = 45
_GIST_SHORT_WORDS = 15


def _gist_sentences(text):
    """Complete sentences in text (danda / '.' / '?' / '!', except '.'
    between two digits and '.' after a Bengali abbreviation). Leading
    fragments ('St.', 'U.') are joined into the first sentence until
    it has >= 5 words. The first entry is the lead sentence; later
    entries are the following sentences in order."""
    t = clean(text)
    raw, start = [], 0

    def _is_digit(c):
        return ("0" <= c <= "9") or ("\u09e6" <= c <= "\u09ef")

    for i, c in enumerate(t):
        if c not in ("।", ".", "?", "!"):
            continue
        if c == "." and i > 0 and i + 1 < len(t) \
                and _is_digit(t[i - 1]) and _is_digit(t[i + 1]):
            continue
        if c == "." and i > 0:
            j = i - 1
            while j >= 0 and t[j] not in (" ", "\n", "\t", "।"):
                j -= 1
            if t[j + 1:i] in _GIST_BN_ABBREV:
                continue
        s = t[start:i + 1].strip()
        if s:
            raw.append(s)
        start = i + 1
    tail = t[start:].strip()
    if tail:
        raw.append(tail)
    if not raw:
        return []
    parts, out = [], []
    for s in raw:
        parts.append(s)
        if len(" ".join(parts).split()) >= 5:
            break
    out.append(" ".join(parts).strip())
    out.extend(raw[len(parts):])
    return out


def _gist_first_sentence(text, min_words=5):
    """First complete sentence, joining leading fragments until it
    has >= min_words (kept for callers that need one sentence)."""
    sents = _gist_sentences(text)
    if not sents:
        return ""
    parts = [sents[0]]
    while len(" ".join(parts).split()) < min_words and len(parts) < len(sents):
        parts.append(sents[len(parts)])
    return " ".join(parts).strip()


def gist_sentence(text, lang):
    """The full news statement, very briefly (Rudro 2026-11-29): 1-2
    complete sentences, at most 45 words, carrying who did what, the
    key numbers, the date and the trigger. Never truncates
    mid-sentence, never appends '…'."""
    sents = _gist_sentences(text)
    if not sents:
        return ""
    ender = "।" if lang == "bn" else "."
    cuts = _GIST_CUTS_BN if lang == "bn" else _GIST_CUTS_EN
    sent = sents[0]
    if len(sent.split()) <= _GIST_MAX_WORDS:
        gist = sent
        # Short first sentence: take the second too when the total
        # stays within the cap ("1 sentence or 2 maybe").
        if (len(gist.split()) < _GIST_SHORT_WORDS and len(sents) > 1
                and len((gist + " " + sents[1]).split()) <= _GIST_MAX_WORDS):
            gist = gist + " " + sents[1]
        # Headlines have no terminal punctuation: a short gist still
        # needs its sentence ending, exactly as the long branch adds
        # below (2026-11-27 fix, kept).
        if gist[-1:] not in (".", "।", "?", "!", "”", '"'):
            gist += ender
        return gist
    # First sentence too long: cut ONLY at a clause boundary, keeping
    # the LONGEST complete head within the cap -- the old code took
    # the earliest cut and dropped the numbers (CA02).
    cands = []
    for cut in cuts:
        start = 0
        while True:
            i = sent.find(cut, start)
            if i < 0:
                break
            head = sent[:i].strip().rstrip(",;:—-").strip()
            if 8 <= len(head.split()) <= _GIST_MAX_WORDS:
                tail = head.rsplit(":", 1)[1].strip().rstrip(".।?!") \
                    if ":" in head else ""
                if not (tail and len(tail.split()) <= 2
                        and not re.match(r"^\d{2}\s*(am|pm)\b", tail)):
                    cands.append((len(head.split()), head))
            start = i + 1
    if not cands:
        # No clause boundary at all: keep the first 45 words and
        # close the sentence. A complete 45-word head beats failing
        # the whole run over one long sentence -- and gist_sentence
        # must never produce text validate_one_liner rejects.
        head = " ".join(sent.split()[:_GIST_MAX_WORDS]).rstrip(",;:—-").strip()
        if head[-1:] not in (".", "।", "?", "!", "”", '"'):
            head += ender
        return head
    cands.sort()
    head = cands[-1][1]
    if head[-1:] not in (".", "।", "?", "!", "”", '"'):
        head += ender
    return head


def validate_one_liner(text, lang, story_id, allow_bn=False):
    """Raise ValueError unless text is a complete gist sentence. Never
    silently accept a fragment: the caller must fail the run.

    allow_bn (EN only): the story is Bengali-source -- no English
    sentence exists anywhere in the run data for it (its EN
    summary/detail are already Bengali, by the Step 4 design) -- so a
    Bengali EN one_liner is the story's own text, not a leak. The
    caller passes it only when the story's first quote is
    Bengali-dominant; an English-source story still raises here.
    """
    s = clean(text)
    if not s:
        raise ValueError(f"{story_id}: one_liner is empty")
    if "…" in s:
        raise ValueError(f"{story_id}: one_liner ends mid-sentence ('…'): {s[:80]}")
    # Rudro's rule (2026-11-29, supersedes the 2026-11-27 20-word
    # cap): a gist is 1-2 complete sentences, at most 45 words in
    # total, carrying the full news statement very briefly. A longer
    # gist FAILS the run -- never silently truncated (truncation is
    # what shipped the '…' fragments, and clause cuts are what
    # emptied the CA02 gist of its numbers). The app test
    # 'one-liner is at most 45 words, 1-2 sentences' enforces the
    # same rule.
    if len(s.split()) > _GIST_MAX_WORDS:
        raise ValueError(f"{story_id}: one_liner is {len(s.split())} words, over the 45-word cap: {s[:80]}")
    if len(_gist_sentences(text)) > 2:
        raise ValueError(f"{story_id}: one_liner is more than 2 sentences: {s[:80]}")
    if s[-1] in ";,":
        raise ValueError(f"{story_id}: one_liner ends mid-clause ('{s[-1]}'): {s[:80]}")
    if s[-1] not in ".?!”\"।":
        raise ValueError(f"{story_id}: one_liner has no sentence ending: {s[:80]}")
    if lang == "bn" and _GIST_FACTLINE_RE.search(s):
        raise ValueError(f"{story_id}: one_liner is a fact line, not a gist: {s[:80]}")
    if lang == "en" and not allow_bn and re.search(r"[\u0980-\u09FF]", s):
        raise ValueError(f"{story_id}: EN one_liner contains Bengali text: {s[:80]}")
    # Sections fix (2026-12-09): a gist is a SENTENCE — it must
    # carry a verb in its own language, not just end with a period.
    # A Bengali gist with no Bengali verb is a noun-phrase fragment
    # ("ঘাটতি অর্থবছর ১.০৩ বিলিয়ন") and fails the run.
    if lang == "bn" and not sc.has_bn_verb(s):
        raise ValueError(f"{story_id}: BN one_liner has no Bengali verb: {s[:80]}")
    if lang == "en" and not allow_bn and not sc.has_en_verb(s):
        raise ValueError(f"{story_id}: EN one_liner has no verb: {s[:80]}")
    if lang == "bn":
        latin = re.findall(r"[A-Za-z]+", s)
        words = s.split()
        lower = [w for w in latin
                 if len(w) > 1 and w.islower() and w not in _GIST_FN_WORDS]
        # Salad is LOWERCASE English prose. Capitalised Latin runs are
        # proper nouns / titles, which v2 BN text deliberately keeps in
        # Latin -- Step 6 keeps a proper noun with no Bangla form in its
        # printed Latin form rather than guessing, and the BN overlay
        # contract keeps publication names in English. The old test
        # counted every Latin run (len(latin)/len(words) > 0.40), so a
        # gist about foreign names -- 'Nvidia CEO Jensen Huang ...' --
        # could never pass: the names alone are most of the words.
        # Counting only the lowercase runs keeps the check's power
        # against real salad (lowercase English phrases) while letting
        # a Bengali gist that names foreign people/places through.
        if len(lower) >= 2 or (words and len(lower) / len(words) > 0.40):
            raise ValueError(f"{story_id}: BN one_liner is mixed-language salad: {s[:80]}")


_BN_SCRIPT_RE = re.compile(r"[\u0980-\u09FF]")
_BN_CREDIT_RE = re.compile(r"সৌজন্যে|^\s*(ছবি|ভিডিও|সংগৃহীত)\s*:")
_GIST_FACTLINE_PARTS_RE = re.compile(r"^(.*?):\s*(.+?)\s*\(([^)]*)\)\s*।?\s*$")
_GIST_COLON_PARTS_RE = re.compile(r"^(.*?):\s*(.+?)\s*।?$")
_GIST_DATE_TAIL_RE = re.compile(r"^(.*?)\s*\(([^)]*)\)\s*।?\s*$")
_GIST_PAREN_RE = re.compile(r"\([^)]*\)")
# Function / pronoun / question words: glue, never gist content. The
# digest drops a token whose word is one of these in any case -- a
# sentence-initial 'The' or 'It' is capitalised only by position,
# not because it names anything.
_BN_DIGEST_DROP = _GIST_FN_WORDS | {
    "it", "its", "this", "that", "these", "those", "he", "she", "we",
    "you", "they", "i", "is", "are", "was", "were", "be", "been",
    "has", "have", "had", "will", "would", "can", "could", "should",
    "may", "might", "do", "does", "did", "what", "which", "who",
    "whom", "how", "why", "when", "while", "more", "most", "other",
    "some", "any", "each", "after", "before", "over", "under", "into",
    "about", "not", "no", "nor", "as", "only", "own", "same", "too",
    "very", "just", "also", "than", "then", "so", "such"}


def _bn_dominant(text):
    """True when text carries more Bengali-script chars than Latin
    letters -- i.e. the text is Bengali, not English with a Bengali
    word in it."""
    t = text or ""
    bn = len(_BN_SCRIPT_RE.findall(t))
    lat = len(re.findall(r"[A-Za-z]", t))
    return bn > 0 and bn > lat


def _close_bn(gist):
    """Close a Bengali gist with a danda (any trailing '.' is the
    Latin full stop, not a Bengali ending)."""
    g = clean(gist).rstrip(".").rstrip()
    if g and g[-1:] not in ("।", "?", "!", "”", '"'):
        g += "।"
    return g


def _bn_digest(text):
    """Telegraphic Bengali digest of an already-rendered line: keep
    Bengali words, numbers and capitalised Latin runs (proper nouns);
    drop every token carrying an untranslated lowercase English word
    (verbs, glue words, hyphenated compounds such as 'collateral-free'
    or 'Student-made' -- Step 6 drops verbs from labels for exactly
    this reason: translating one in English word order produces word
    salad, and the number + unit + date carry the fact). Drop
    parenthesised groups with no Bengali script in them -- redundant
    Latin glosses such as '(Bangladesh Bank)' / '(ICJ)' / '(budget)'
    whose Bengali term already stands beside them; a Bengali date in
    parens is kept. A paren group with no digit at all is dropped even
    when it holds a Bengali word -- Step 4 sometimes leaves a bare
    '( November)' (the day was never stated), and a dateless month in
    parens is a fragment, not content. Nothing is added, translated
    or invented: every surviving token comes from the input line."""
    t = clean(text).replace("…", "").replace("...", "")
    t = _GIST_PAREN_RE.sub(
        lambda m: m.group(0)
        if re.search(r"[0-9০-৯]", m.group(0)) else "",
        t)
    out = []
    for tok in t.split():
        tok = tok.strip(":,;")
        if not tok:
            continue
        if not re.search(r"[\w\u0980-\u09FF%]", tok):
            continue
        runs = re.findall(r"[A-Za-z]+", tok)
        if any(len(r) > 1 and r.islower() for r in runs):
            continue
        core = re.sub(r"[^A-Za-z]", "", tok).lower()
        if core and core in _BN_DIGEST_DROP:
            continue
        out.append(tok)
    return " ".join(out).strip().rstrip(",;:—-").strip()


def bn_gist_for_story(item, fact_lines, event_date, headline, story_id):
    """BN one_liner for one story: the best verified Bengali gist the
    run data actually contains, in tiers. Returns (gist, notes).

    Tier 1 -- the fact-line gist, exactly as before: when the first
    fact line already is a real Bengali sentence it is used unchanged.
    Tier 2 -- a real Bengali quote: Bengali-source articles carry real
    Bengali sentences in facts_en; photo-credit lines are skipped
    (they are not the news). Tier 3 -- a telegraphic digest of the
    first fact line (glossary-rendered what + value/unit + Bengali
    date, untranslated English dropped; see _bn_digest): the magazine's
    own digest lines are telegraphic in exactly this way, and every
    token is the story's own verified fact. Tier 3 has no verb -- the
    glossary has no verb translations, and guessing one would invent
    the news -- so the digest carries the topic, the key number and
    the date; the BN summary beside it carries the full fact lines.
    The lasting fix is a real Bengali sentence per story at source
    (Step 6); until then this is the honest derivation. The result is
    always passed through validate_one_liner: a digest that still
    fails raises here and fails the run, never publishes silently.
    """
    notes = []
    if fact_lines:
        cand = gist_sentence(fact_lines[0], "bn")
        try:
            validate_one_liner(cand, "bn", story_id)
            return cand, notes
        except ValueError:
            pass
    for q in quotes_of(item):
        if not _BN_SCRIPT_RE.search(q):
            continue
        if _BN_CREDIT_RE.search(q):
            continue
        cand = gist_sentence(q, "bn")
        try:
            validate_one_liner(cand, "bn", story_id)
            notes.append("BN one_liner from the story's Bengali quote: "
                         "the fact line is a fragment, not a sentence")
            return cand, notes
        except ValueError:
            continue
    if fact_lines:
        line = clean(fact_lines[0])
        m = _GIST_FACTLINE_PARTS_RE.match(line)
        if m:
            what_raw, val_raw, date_raw = m.group(1), m.group(2), m.group(3)
        else:
            m2 = _GIST_COLON_PARTS_RE.match(line)
            if m2:
                what_raw, val_raw, date_raw = m2.group(1), m2.group(2), ""
            else:
                m3 = _GIST_DATE_TAIL_RE.match(line)
                if m3:
                    what_raw, val_raw, date_raw = m3.group(1), "", m3.group(2)
                else:
                    what_raw, val_raw, date_raw = line.rstrip("।").strip(), "", ""
        if not date_raw:
            date_raw = bn_sanitise(event_date or "")
        what = _bn_digest(what_raw)
        val = _bn_digest(val_raw)
        if not what and not val:
            head = _close_bn(
                _bn_digest(bn_sanitise(gist_sentence(headline, "bn"))))
            if head:
                validate_one_liner(head, "bn", story_id)
                notes.append("BN one_liner digested from the headline: "
                             "the first fact line digests to nothing")
                return head, notes
            raise ValueError(
                f"{story_id}: BN one_liner has no gist material: "
                f"fact line digests to nothing: {line[:80]}")
        parts = [p for p in (what, val, clean(date_raw)) if p]
        gist = _close_bn(" ".join(parts))
        validate_one_liner(gist, "bn", story_id)
        notes.append("BN one_liner is a telegraphic digest of the first "
                     "fact line (topic + key number + date; no verb -- "
                     "the glossary has no verb translations): the fact "
                     "line is a fragment, not a sentence")
        return gist, notes
    cand = _close_bn(_bn_digest(bn_sanitise(gist_sentence(headline, "bn"))))
    if cand:
        validate_one_liner(cand, "bn", story_id)
        notes.append("BN one_liner digested from the headline: no fact "
                     "lines and no Bengali quote exist for this story")
        return cand, notes
    raise ValueError(f"{story_id}: BN one_liner has no gist material: "
                     f"no fact lines, no Bengali quote, empty headline")


def first_number(text):
    # The EN figures field is ASCII: a Bengali-source quote's first
    # number ('২০২৮') must come back as ASCII digits, never Bengali
    # ones. (2026-12-10, Phase A Dec 1 CA09: EN figures read
    # '২০২৮'.)
    m = re.search(r"\d[\d,]*(?:\.\d+)?", clean(text))
    if not m:
        return ""
    return m.group(0).rstrip(",.").translate(
        str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))


def content_words(text):
    toks = re.findall(r"[a-z0-9'\u0980-\u09FF]+", clean(text).lower())
    out = []
    for t in toks:
        t = t.strip("'")
        if len(t) >= 4 and t not in STOPWORDS:
            out.append(t)
    return out


# ---------------------------------------------------------------------------
# Story building
# ---------------------------------------------------------------------------

def category_for(item):
    topic = item.get("topic_primary", "")
    if topic in CATEGORY_MAP:
        return CATEGORY_MAP[topic]
    if topic in ("SPORT", "PEOPLE"):
        return ("Bangladesh" if "bangladesh" in
                clean(item.get("headline", "")).lower() else "World")
    return "Bangladesh"


def story_dates(item, article, day_iso):
    d = pub_date_iso(article.get("published", "")) or item.get("date", "")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", d or ""):
        d = day_iso
    return d, d


def quotes_of(item):
    """facts_en quotes: verbatim article sentences, cleaned, HTML-free."""
    out = []
    for f in item.get("facts_en", []) or []:
        q = clean(f.get("quote", ""))
        if q and "<" not in q and ">" not in q:
            out.append(q)
    return out


def bn_summary_numbers_ok(en_summary, bn_summary):
    """Replica of app/tools/check_data.py section 4: every number token
    in the EN summary must appear in the BN summary (Bangla digits
    normalised back), except tokens inside Tk/US$/$ amounts and FY
    tokens. Returns a list of missing tokens."""
    to_latin = lambda s: s.translate(LATIN_DIGITS).replace("–", "-").replace("—", "-")
    bn = to_latin(bn_summary)
    # The EN side must be normalised too: for Bangla-article stories
    # facts_en is untranslated Bangla, so its number tokens are Bangla
    # digits. Python's \d matches Unicode digits, so without this the
    # tokens come out Bangla ("৫৫") while bn is Latin ("55") and every
    # such token is falsely reported missing (CA11, 2026-11-15).
    # to_latin is a 1:1 character translation, so span positions in
    # the money/FY checks below are unchanged.
    en = to_latin(en_summary)
    money = re.compile(
        r"(?:Tk|US\$|\$)\s*[\d.,]+(?:\s*[-–—]\s*[\d.,]+)?"
        r"\s*(?:bn|billion|m|million|কোটি|লাখ)?")
    spans = [(m.start(), m.end()) for m in money.finditer(en)]
    missing = []
    for m in re.finditer(r"\d[\d.,]*", en):
        tok = m.group(0).rstrip(".,")
        if not tok:
            continue
        if any(a <= m.start() < b for a, b in spans):
            continue
        if m.start() >= 2 and en[m.start() - 2:m.start()] == "FY":
            continue
        if tok not in bn:
            missing.append(tok)
    return missing


_EN_STUB_PATTERNS = (
    # NOTE: bare-count headlines ('There are 9 districts') are
    # weak but grammatical and honest after P2 pluralization;
    # rejecting them collapsed Dec19/20 proof yield 30/27 ->
    # 13/11. Only misleading stubs are rejected below.
    # Range template: 'The Farmers is currently around 6 to 7'.
    re.compile(r"(?i)^the \w+(?: \w+)? (?:is|are) currently "
               r"around [\d,.]+ to [\d,.]+%?$"),
    # Direction with bare number, no %/unit: 'Number rises 200',
    # 'Bangladesh falls 75', 'District rises 12'.
    re.compile(r"(?i)^\w+(?: \w+)? (?:falls?|rises?|rose|fell|"
               r"exceeds?|doubles?) \d[\d,.]*$"),
    # Level template: 'District at 9', 'Gold at 65'.
    re.compile(r"(?i)^\w+(?: \w+)? at \d[\d,.]*$"),
    # Time/percent subject direction stub.
    re.compile(r"(?i)^(months|years|days|weeks|percent|lakh|"
               r"crore) (fell|rose|was|falls|rises)\b"),
)


def en_headline_is_stub(text):
    """True when a composed English sentence is a template stub,
    not a headline (P2 language, 2026-12-20). Such sentences may
    still serve as summary facts; as headlines they mislead
    ('Bangladesh falls 75' when the rate fell 75%). Rejecting the
    stub drops the story to the replacement pool rather than
    shipping it. Rollback: NIRJAS_P2_EN_STUB_GUARD=0."""
    if os.environ.get("NIRJAS_P2_EN_STUB_GUARD", "1") == "0":
        return False
    h = (text or "").rstrip(".").strip()
    if len(h.split()) < 4:
        # Short direction-% headlines are real ('Exports fall
        # 9.25%'); other <4-word fragments are not headlines.
        return not re.match(
            r"(?i)^\w+(?: \w+)? (?:falls?|rises?|rose|fell) "
            r"\d[\d,.]*%$", h)
    return any(p.match(h) for p in _EN_STUB_PATTERNS)


def build_story_fields(item, article, day_iso, items_by_id):
    """EN + BN story fields for one v2 page item. Returns
    (en_story, bn_story, notes).

    Sections fix (2026-12-09): every display sentence is COMPOSED
    from the story's verified facts (sentence_composer) — never
    word-substituted, never a truncated fragment. Bengali: complete
    Bengali sentences with a verb, natural Bangladeshi wording.
    English: complete grammatical sentences composed from the same
    facts (one value, one unit, no Bengali digits or units leaking
    in). One language never leaks into the other. The fact-card
    format follows Rudro's rule: the label is a clean noun phrase
    (the app turns it into the question, "{label} কত?") and the
    value is ONE number with ONE correct unit (the big answer).
    The lead fact (first fact with a value) opens the one-liner
    and the summary; a comparison fact ("a year earlier") follows
    it, so the one-liner tells the whole news in 1-2 sentences."""
    notes = []
    facts = item.get("facts_en", []) or []
    quotes = quotes_of(item)
    headline = clean(item.get("headline", ""))
    topic = item.get("topic_primary", "")
    event_date, article_date = story_dates(item, article, day_iso)

    # --- Per-fact composed material ---------------------------------
    bn_by_fi, en_by_fi = {}, {}      # fact_idx -> complete sentence
    lab_en, lab_bn, val_en, val_bn = {}, {}, {}, {}
    cur_by_fi = {}                   # fact_idx -> detected currency
    orig_en = {}                     # fact_idx -> verbatim quote (clean)
    for fi, f in enumerate(facts):
        q = f.get("quote", "")
        v = clean(f.get("value", ""))
        u = clean(f.get("unit", ""))
        cur = sc.detect_currency(q, v)
        cur_by_fi[fi] = cur
        lab_en[fi] = sc.fact_label_en(q, v, u, headline)
        lab_bn[fi] = sc.fact_label_bn(lab_en[fi], q, v)
        if sc.is_bn_text(q):
            # Bengali-source fact: the English label is the Bengali
            # label translated (never the English-label machinery's
            # reading of a Bengali quote), or '' so the fact is
            # skipped for key_facts rather than carrying Bengali
            # into the English file.
            lab_en[fi] = sc.bn_label_to_en(lab_bn[fi])
        val_en[fi] = sc.en_value(v, u, cur)
        val_bn[fi] = sc.bn_value(v, u, cur)
        # A hand-verified whole-clause translation of the fact's
        # quote beats the template compose: templates leak salad
        # ('representatives ১৫ থেকে ১৬ প্রধানের মধ্যে রয়েছে',
        # 2026-12-17 a345) and state plans as facts, while the
        # clause map carries the quote's own hedges and numbers.
        _ce = sc.first_clause_en(q)
        bs = (sc.clause_headline_bn(_ce) if _ce else "") \
            or sc.clause_headline_bn(sc._clean(q))
        if bs and sc.has_bn_verb(bs):
            if not bs.endswith(("।", "?", "!")):
                bs += "।"
        else:
            bs = sc.compose_sentence_bn(f, headline)
        if bs:
            bn_by_fi[fi] = bs
        es = sc.compose_sentence_en(f, headline)
        if not es and sc.is_bn_text(q):
            es = sc.compose_sentence_en_from_bn(f, headline)
        if es:
            en_by_fi[fi] = es
        eq = sc.strip_attribution_en(q)
        if eq and sc.is_complete_sentence_en(eq):
            orig_en[fi] = eq
        elif es:
            orig_en[fi] = es
    # Lead fact: first fact with a value. Comparison fact: first
    # fact whose quote compares with an earlier period.
    # Lead fact: the story's main news — a 'double' fact first,
    # else a fact whose number the headline itself carries ('UCB
    # plans Tk1,000cr bond' -> the 1,000cr fact), else the first
    # fact with a value. The old rule (first fact with a value)
    # led with the comparison ('a year earlier: 1.03bn') instead
    # of the news ('doubled to $2b').
    def _lead_score(fi):
        f = facts[fi]
        if not clean(f.get("value", "")):
            return -1
        d = sc.fact_direction(f.get("quote", ""), f.get("value", ""),
                              f.get("unit", ""))[0]
        if d == "double":
            return 3
        vdigits = re.sub(r"\D", "", clean(f.get("value", "")))
        # Whole-number match only: the value 10 must not match the
        # headline's 108 ('Ctg records 108 new HIV cases' led with
        # the 10-deaths fact, not the 108-cases fact).
        # (2026-12-10, Phase A Dec 3 CA05.)
        _hnums = {re.sub(r"\D", "", _t)
                  for _t in re.findall(r"\d[\d,.]*", headline)}
        if vdigits and vdigits in _hnums:
            return 2
        return 1
    lead_fi = None
    _best = 0
    for fi in range(len(facts)):
        if _lead_score(fi) > _best:
            _best = _lead_score(fi)
            lead_fi = fi
    comp_fi = next((fi for fi, f in enumerate(facts)
                    if sc.fact_is_comparison(f.get("quote", ""),
                                             f.get("value", ""))
                    and fi != lead_fi), None)
    # Reading order: lead, then the comparison fact (the "a year
    # earlier" context), then the rest in fact order.
    order = []
    for fi in ([lead_fi] if lead_fi is not None else []) + \
              ([comp_fi] if comp_fi is not None else []) + \
              list(range(len(facts))):
        if fi is not None and fi not in order:
            order.append(fi)
    # Dedupe: two facts about the same label + value ('rose to $2b'
    # and 'nearly doubled to $2b') tell the same news twice — keep
    # one, preferring the 'double' telling.
    _best_lv = {}
    for fi in order:
        _k = (lab_en.get(fi, "").lower(), val_en.get(fi, ""))
        if not _k[0] or not _k[1]:
            continue
        if _k not in _best_lv:
            _best_lv[_k] = fi
        elif sc.fact_direction(facts[fi].get("quote", ""),
                               facts[fi].get("value", ""),
                               facts[fi].get("unit", ""))[0] == "double":
            _best_lv[_k] = fi
    _keep_lv = set(_best_lv.values())
    # Second dedupe: the same number stated twice with different
    # verbs ('Bangladesh targets 5,000MW' / 'Bangladesh aims to
    # generate 5,000MW') is one fact, not two — the (label, value)
    # key above misses it because the labels differ. Drop the later
    # telling when the value AND the direction match AND the labels
    # share a content word. (2026-12-10, Phase A Dec 1 CA11: the
    # 5,000MW target sentence appeared twice, in both languages.)
    _seen_vd = {}
    _drop_dup = set()
    for fi in order:
        if fi not in _keep_lv:
            continue
        _v = val_en.get(fi, "")
        if not _v:
            continue
        _d = sc.fact_direction(facts[fi].get("quote", ""),
                               facts[fi].get("value", ""),
                               facts[fi].get("unit", ""))[0]
        # No direction is a direction too: two facts with the same
        # value and no direction ('assets worth Tk12.03 crore'
        # reported twice) are one fact, not two — the old guard
        # skipped them and the summary repeated the sentence.
        # (2026-12-10, Phase A Dec 1 CA10.)
        _lab = {w for w in re.split(r"\W+", lab_en.get(fi, "").lower())
                if len(w) >= 3 and w not in ("the", "and", "for")}
        _dup = False
        for (_sv, _sd), _ofi in _seen_vd.items():
            if _sv == _v and _sd == _d:
                _olab = {w for w in re.split(
                    r"\W+", lab_en.get(_ofi, "").lower())
                    if len(w) >= 3 and w not in ("the", "and", "for")}
                if _lab & _olab:
                    _dup = True
                    break
        if _dup:
            # Prefer the telling whose quote is a real sentence (the
            # body quote over a headline fragment): the headline
            # fact's template ('Bangladesh has a target of 5,000
            # MW.') loses to the body quote ('Bangladesh aims to
            # add 5,000MW of solar electricity... by March 2027').
            # (2026-12-10, Phase A Dec 1 CA11.)
            _new_real = bool(sc.first_clause_en(
                facts[fi].get("quote", "")))
            _old_real = bool(sc.first_clause_en(
                facts[_ofi].get("quote", "")))
            if _new_real and not _old_real:
                _drop_dup.add(_ofi)
                _seen_vd[(_v, _d)] = fi
            else:
                _drop_dup.add(fi)
        else:
            _seen_vd[(_v, _d)] = fi
    _keep_lv -= _drop_dup
    bn_sents = [(fi, bn_by_fi[fi]) for fi in order if fi in bn_by_fi
                and (fi in _keep_lv or not lab_en.get(fi) or
                     not val_en.get(fi))]
    en_sents = [(fi, en_by_fi[fi]) for fi in order if fi in en_by_fi
                and (fi in _keep_lv or not lab_en.get(fi) or
                     not val_en.get(fi))]

    # A story with no quantity fact (a by-election race): the
    # fallback sentences come from the story's own quotes — a
    # verbatim English clause, and the contest/schedule templates
    # in Bengali. Nothing is invented; a story matching no template
    # keeps the headline fallbacks below. The Bengali side runs
    # whenever it has no sentence — even when the English side has
    # one (a cusecs fact composes in English but not in Bengali) —
    # and the English side likewise on its own.
    if not bn_sents:
        for fi, f in enumerate(facts):
            cq = f.get("quote", "")
            cb = sc.contest_sentence_bn(cq, headline)
            if cb:
                bn_sents.append((fi, cb))
                break
        for fi, f in enumerate(facts):
            cq = f.get("quote", "")
            sb = sc.schedule_sentence_bn(cq)
            if sb:
                bn_sents.append((fi, sb))
                break
        # A no-quantity story's EN summary is a verbatim quote, so
        # its BN summary must be the SAME quote translated as a
        # whole clause (clause map) — never word-substituted — so
        # the quote's numbers (dates, durations) survive into the
        # BN summary. Falls closed when the lexicon does not cover
        # the quote; the headline translation remains the fallback.
        for fi, f in enumerate(facts):
            if sc.is_photo_caption(f.get("quote", "")):
                continue
            cq = sc.first_clause_en(f.get("quote", ""))
            if not cq:
                continue
            qb = sc.translate_headline_en_to_bn(cq)
            if qb and sc.has_bn_verb(qb):
                # A clause-map headline carries no danda; as a
                # summary/one-liner sentence it must be closed
                # (2026-12-16: HC/Miraj story failed validate).
                if not qb.endswith(("।", "?", "!")):
                    qb += "।"
                bn_sents.append((fi, qb))
                break
    if not en_sents:
        _en_cands = []
        for fi, f in enumerate(facts):
            if sc.is_photo_caption(f.get("quote", "")):
                continue
            ce = sc.first_clause_en(f.get("quote", ""))
            if ce:
                _en_cands.append((fi, ce))
        # The contest clause leads; the schedule clause follows
        # (its only number, 25, survives into the BN summary).
        _en_cands.sort(key=lambda t: (
            0 if "contest" in t[1].lower() else 1, t[0]))
        for _fi, _ce in _en_cands[:2]:
            en_sents.append((_fi, _ce))
    if bn_sents or en_sents:
        notes.append("story has no quantity fact: one-liner and "
                     "summary from verbatim quote clauses and the "
                     "contest/schedule templates")

    # --- Orphan quotes ------------------------------------------------
    # A fact with no composed sentence in either language (a date
    # fact, an ordinal rank) is otherwise invisible in the story —
    # and the MCQs built from it cannot trace to the story. Its
    # verbatim quote is a complete sentence: carry it in the
    # story's text (exam_facts / detail), and its Bengali
    # translation when the clause map covers it. Only complete
    # clauses, never fragments; the summary loop still only takes
    # sentences whose numbers survive into the BN summary.
    _have_en = {fi for fi, _ in en_sents}
    _have_bn = {fi for fi, _ in bn_sents}
    for fi, f in enumerate(facts):
        if fi in _have_en and fi in _have_bn:
            continue
        if sc.is_photo_caption(f.get("quote", "")):
            continue
        ce = sc.first_clause_en(f.get("quote", ""))
        if not ce or not sc.is_complete_sentence_en(ce):
            continue
        if fi not in _have_en:
            en_sents.append((fi, ce))
        if fi not in _have_bn:
            # The BN side of an orphan quote must be a hand-verified
            # clause translation — never word-substituted. The
            # word-level path turned 'It also highlighted the role
            # of remittances in supporting foreign exchange inflows,
            # ...' into salad ('রেমিট্যান্স বৈদেশিক মুদ্রা বৈদেশিক
            # মুদ্রার রিজার্ভ ও আর্থিক প্রবাসী বাংলাদেশিরা ও।').
            # (2026-12-10, Phase A Dec 1 CA08.)
            qb = sc.clause_headline_bn(ce)
            if qb and sc.has_bn_verb(qb):
                if not qb.endswith("।"):
                    qb += "।"
                bn_sents.append((fi, qb))
    en_sents.sort(key=lambda t: order.index(t[0]))
    bn_sents.sort(key=lambda t: order.index(t[0]))
    # Identical sentences from two facts ('৫৪টি সাধারণ নদী রয়েছে।'
    # from both the 'joint management' fact and the 'called for'
    # fact) must not repeat in the one-liner, summary or detail —
    # keep the first telling. (2026-12-10, Phase A Dec 2 CA14.)
    _seen_en = set()
    _dedup_en = []
    for _fi, _s in en_sents:
        if _s in _seen_en:
            continue
        _seen_en.add(_s)
        _dedup_en.append((_fi, _s))
    en_sents = _dedup_en
    _seen_bn = set()
    _dedup_bn = []
    for _fi, _s in bn_sents:
        if _s in _seen_bn:
            continue
        _seen_bn.add(_s)
        _dedup_bn.append((_fi, _s))
    bn_sents = _dedup_bn
    # Skeleton dedupe: same template sentence with only the figure
    # changed ('১৩৪টি প্লাটুন রয়েছে।' / '১০টি প্লাটুন রয়েছে।')
    # is template stitching (bn_sense R2) — keep the first telling
    # in the summary set; the other fact still gets its key_fact
    # card. (2026-12-19 story-count repair.)
    _seen_skel = set()
    _dedup_skel = []
    for _fi, _s in bn_sents:
        _skel = re.sub(r"[০-৯0-9][০-৯0-9,.]*%?", "#", _s)
        if "#" in _skel and len(_s.split()) <= 9 and \
                _s.rstrip("।").split()[-1:] and \
                _s.rstrip("।").split()[-1] in (
                    "রয়েছে", "হবে", "হয়েছে", "দাঁড়িয়েছে"):
            if _skel in _seen_skel:
                continue
            _seen_skel.add(_skel)
        _dedup_skel.append((_fi, _s))
    bn_sents = _dedup_skel

    # --- Headlines --------------------------------------------------
    # EN: the verified headline (ASCII digits). BN: composed from the
    # lead fact — never digit-swapped English. A Bengali-source story
    # has no English headline at all: translate it (fail closed when
    # the lexicon does not cover it — never Bengali in the English
    # file, the old defect).
    en_headline = headline
    if sc.is_bn_text(headline):
        en_headline = sc.translate_headline_bn_to_en(headline)
        if not en_headline and en_sents:
            # 2026-12-19 story-count repair: a Bengali-source story
            # has a real Bengali headline/summary; dropping it whole
            # because the exact-clause EN lexicon missed the
            # headline cost 6 stories today. The lead composed
            # English sentence is an honest headline — unless it is
            # a count/time stub ('There are 5 months'), which is
            # not a headline at all.
            for _fi, _s in en_sents:
                _h = _s.rstrip(".").strip()
                # P2: template stubs are not headlines ('There
                # are 9 districts', 'Bangladesh falls 75', 'The
                # Farmers is currently around 6 to 7').
                if en_headline_is_stub(_h):
                    continue
                en_headline = _h
                notes.append("EN headline from lead composed "
                             "sentence (Bengali headline not in "
                             "clause lexicon)")
                break
        if not en_headline:
            en_headline = sc.compose_headline_en_from_bn(
                facts, headline)
            if en_headline and en_headline_is_stub(en_headline):
                en_headline = ""
            if en_headline:
                notes.append("EN headline composed from Bengali "
                             "lead fact (label+direction+value)")
        if not en_headline:
            raise ValueError(
                "Bengali headline has no English translation: %s"
                % headline)
    bn_headline = headline if sc.is_bn_text(headline) else \
        sc.clause_headline_bn(headline)
    if not bn_headline and lead_fi is not None:
        bn_headline = sc.compose_headline_bn(facts[lead_fi], headline)
    if not bn_headline:
        # A story with no quantity fact still needs a real Bengali
        # headline: translate the headline itself (parties,
        # districts and election terms are in the lexicon).
        bn_headline = sc.translate_headline_en_to_bn(headline)
    if not bn_headline:
        tp = sc.headline_topic_phrase(headline)
        bn_headline = sc.translate_phrase_en_to_bn(tp)
        if bn_headline and re.search(r"[A-Za-z]", bn_headline):
            bn_headline = ""
    if not bn_headline and bn_sents:
        # 2026-12-19 story-count repair: the story already has
        # composed Bengali sentences; the lead one (Latin-free) is
        # a real Bengali headline. Dropping the story because the
        # English headline would not translate cost 23 stories
        # today while their Bengali summaries sat composed.
        for _fi, _s in bn_sents:
            if re.search(r"[A-Za-z]", _s):
                continue
            _h = _s.rstrip("।.").strip()
            if len(_h.split()) >= 3:
                bn_headline = _h
                notes.append("BN headline from lead composed "
                             "Bengali sentence")
                break
    if not bn_headline:
        # A Bengali headline that cannot be composed or translated
        # is a loud failure, never the generic word "মতামত"
        # (opinion) on a news story — the old fallback shipped a
        # wrong headline silently.
        raise ValueError(
            "no Bengali headline can be built for: %s" % headline)
    bn_headline = bn_headline.rstrip(".").strip()
    sc.en_clean(en_headline)   # raises on a Bengali leak — fail closed
    sc.bn_clean(bn_headline)

    # --- One-liners -------------------------------------------------
    # EN: the headline as a sentence (it carries the main verb), else
    # the lead fact's complete sentence. BN: lead sentence + the
    # comparison sentence, capped at 45 words.
    en_one = ""
    if en_headline:
        cand = sc.close_sentence_en(en_headline)
        if sc.is_complete_sentence_en(cand):
            en_one = cand
        else:
            # A headline with an attribution tail after ':' ('Record
            # November temps hit one billion people: AFP analysis of
            # Copernicus data') is a sentence before the colon.
            _pre = en_headline.split(":")[0].strip()
            if _pre and _pre != en_headline:
                cand2 = sc.close_sentence_en(_pre)
                if sc.is_complete_sentence_en(cand2):
                    en_one = cand2
    if not en_one and en_sents:
        en_one = en_sents[0][1]
    if not en_one:
        # A headline used as a one-liner is still a sentence: close
        # it (terminal period), never the raw headline.
        en_one = sc.close_sentence_en(en_headline or headline)
    if len(en_one.split()) > 45:
        _short = [s for _, s in en_sents if len(s.split()) <= 45]
        if _short:
            en_one = min(_short, key=len)
        else:
            en_one = sc.close_sentence_en(en_headline or headline)
    bn_one = ""
    if bn_sents:
        first = bn_sents[0][1]
        bn_one = first
        if len(bn_sents) > 1:
            two = first + " " + bn_sents[1][1]
            if len(two.split()) <= 45:
                bn_one = two
    if not bn_one:
        bn_one = bn_headline if bn_headline.endswith(
            ("?", "।", "!")) else bn_headline + "।"
    # Headline coverage: the one-liner must name the story's
    # subject. When no composed sentence shares a content word
    # with the headline, the headline itself leads the one-liner
    # ('There are 10 women.' never mentions the Jamuna Bridge).
    _bn_stop = {"এবং", "বা", "করে", "করা", "হয়েছে", "হবে", "থেকে",
                "জন্য", "সঙ্গে", "মধ্যে", "প্রতি", "এই", "সেই"}
    _head_bn_words = [w for w in re.findall(r"[\u0980-\u09ff]+",
                                            bn_headline)
                      if len(w) >= 2 and w not in _bn_stop]
    _bn_covered = any(w in bn_one for w in _head_bn_words)
    if _head_bn_words and not _bn_covered:
        _head_sent = bn_headline if bn_headline.endswith(
            ("?", "।", "!")) else bn_headline + "।"
        _first = bn_sents[0][1] if bn_sents else bn_one
        bn_one = _head_sent + (" " + _first if _first else "")
    _en_stop = {"the", "a", "an", "and", "or", "of", "to", "in", "on",
                "for", "with", "by", "at", "from", "is", "are", "was",
                "were", "has", "have", "had", "will", "would", "be",
                "been", "it", "its", "this", "that"}
    _head_en_words = [w.lower() for w in re.findall(r"[A-Za-z]+",
                                                     en_headline)
                      if len(w) >= 4 and w.lower() not in _en_stop]
    _en_covered = any(w in en_one.lower() for w in _head_en_words)
    if _head_en_words and not _en_covered and en_sents:
        _head_sent = sc.close_sentence_en(en_headline or headline)
        if sc.is_complete_sentence_en(_head_sent):
            en_one = _head_sent + " " + en_one

    # --- Summaries --------------------------------------------------
    # BN: composed sentences in reading order, whole sentences only,
    # capped at 90 words. EN: the same sentences in English, whole
    # sentences only, capped at 90 words — a sentence is used only
    # when its numbers survive into the BN summary (check_data #4).
    bn_summary = _join_words([s for _, s in bn_sents], 90)
    if not bn_summary:
        bn_summary = bn_one
    # Headline-number coverage: the EN summary carries the
    # headline figure ('280 seats') while composed BN sentences
    # may not; the BN headline itself is a real Bengali sentence
    # carrying it, so it leads the BN summary (2026-12-19 a1696).
    _hl_nums = set(re.findall(r"[০-৯][০-৯,.]*", bn_headline))
    _sum_nums = set(re.findall(r"[০-৯][০-৯,.]*", bn_summary))
    if _hl_nums - _sum_nums and sc.has_bn_verb(bn_headline) and \
            bn_headline not in bn_summary:
        _head_sent = bn_headline if bn_headline.endswith(
            ("।", "?", "!")) else bn_headline + "।"
        bn_summary = _join_words([_head_sent, bn_summary], 90)
    en_summary = ""
    for _, s in en_sents:
        if len((en_summary + " " + s).split()) > 90 and en_summary:
            break
        if not bn_summary_numbers_ok(s, bn_summary):
            en_summary = (en_summary + " " + s).strip()
    if not en_summary:
        # No sentence's numbers all survive: use the lead sentence
        # (its numbers are the story's own) and note the risk.
        if en_sents:
            en_summary = en_sents[0][1]
            notes.append("summary uses the lead sentence although some "
                         "of its numbers are not all in the BN summary "
                         "(check_data #4 risk)")
        else:
            en_summary = en_one
    en_summary = truncate_words(en_summary, 90)

    # --- EN exam_facts / detail: the composed sentences beyond the
    # summary, else the summary itself. BN mirrors them.
    used_en = set(en_summary.split(". "))  # rough: sentences in summary
    rest_en = [s for _, s in en_sents
               if s not in en_summary]
    # Duplicate sections (2026-12-23, ADR-0009): exam_facts is only
    # the sentences BEYOND the summary. The old fallback
    # (exam_facts = summary) rendered the same prose twice; omit
    # ('') instead. Rollback NIRJAS_DEDUPE_SECTIONS=0.
    _dedupe = dupsec.dedupe_enabled()
    if _dedupe:
        # A leftover sentence that restates the one-liner (often a
        # headline-derived gist not in the summary) is not an
        # exam fact; drop it from exam_facts only.
        rest_en = [s for s in rest_en
                   if not dupsec.duplicates(s, en_one)]
    exam_facts = " ".join(rest_en) if rest_en else \
        ("" if _dedupe else en_summary)
    detail = " ".join(s for _, s in en_sents) if en_sents else en_summary
    rest_bn = [s for _, s in bn_sents if s not in bn_summary]
    if _dedupe:
        rest_bn = [s for s in rest_bn
                   if not dupsec.duplicates(s, bn_one)]
    bn_exam_facts = " ".join(rest_bn) if rest_bn else \
        ("" if _dedupe else bn_summary)
    bn_detail = " ".join(s for _, s in bn_sents) if bn_sents else bn_summary

    # --- key_facts (max 4): the label IS the question (Rudro's
    # rule: first line a question, middle big words the answer),
    # in the card's own language, and the value carries its
    # qualifier ('More than 30%' / '৩০% এর বেশি') — a bound is
    # never stated as an exact number. A fact whose question
    # cannot be formed cleanly is skipped, never shipped as a
    # noun-phrase label; a question that still duplicates an
    # earlier card on the same story is disambiguated (period,
    # then subject) or the fact is skipped.
    key_facts, bn_key_facts = [], []
    seen_questions = set()
    seen_labels = set()
    for fi in order:
        if len(key_facts) >= 4:
            break
        # A fact the summary dedupe already dropped (same number
        # told twice with different verbs) must not get a second
        # card. A fact with no label or value cannot be carded
        # anyway, so only a labelled, valued, dropped fact skips.
        # (2026-12-10, Phase A Dec 2 CA05: two 850 cards.)
        if fi not in _keep_lv and lab_en.get(fi) and val_en.get(fi):
            continue
        le, lb = lab_en.get(fi, ""), lab_bn.get(fi, "")
        if le.strip().lower() in ("year", "years", "month", "months",
                                  "day", "days", "week", "weeks"):
            continue
        _fq = facts[fi].get("quote", "")
        _fv = facts[fi].get("value", "")
        _fu = clean(facts[fi].get("unit", ""))
        _fs = facts[fi].get("status", "")
        if sc._is_range_fact(_fq, _fv) or sc._is_dream_fact(_fq, _fv) \
                or sc._is_bn_decimal_fragment(_fq, _fv):
            continue
        # A negated fact ('did not use') or a conditional one
        # ('would have risen') is not a card: it states what did
        # not happen. The sentence stays in the summary; the card
        # must not state it as a fact.
        if sc._is_negated(_fq, _fv) or sc._is_conditional(_fq, _fv):
            continue
        # No Bengali in an English card label.
        if le and re.search(r"[\u0980-\u09ff]", le):
            continue
        if not lb:
            continue
        # The unit: drop a fragment ('second' of 'secondary'),
        # recover one the extraction dropped ('71' -> '71%').
        if sc.unit_is_fragment(_fu, _fq):
            _fu = ""
        if not _fu:
            _rec = sc.recover_unit(_fv, _fq)
            if _rec:
                _fu = _rec
        _cur = cur_by_fi.get(fi, "")
        ve = sc.en_value(_fv, _fu, _cur)
        vb = sc.bn_value(_fv, _fu, _cur)
        _qual = sc.fact_qualifier(_fq, _fv)
        ve = sc.qualify_value_en(ve, _qual)
        vb = sc.qualify_value_bn(vb, _qual)
        # A multiplier card carries its word ('6 times' / '৬ গুণ').
        if re.search(r"\btimes\s+more\s+likely\b", _fq, re.I):
            ve = f"{_fv} times"
            vb = f"{sc.to_bn_digits(str(_fv).replace(',', ''))} গুণ"
        if not le:
            continue
        # The question, in the card's own language. The Bengali
        # count question also gets the English counted noun, so a
        # broken Bengali sentence ('Designed ১২ মিলিয়নে
        # দাঁড়িয়েছে।') still asks about the right thing
        # ('কতজন যাত্রী?').
        _bn_s = bn_by_fi.get(fi, "") or vb
        qe = sc.fact_question_en(le, _fq, _fv, _fu, _fs, _cur)
        qb = sc.fact_question_bn(lb, _bn_s, _fv, _fu, le, _cur,
                                 en_noun=sc.en_count_noun(qe),
                                 quote=_fq)
        if not qe or not qb:
            continue
        # A comparison fact on a subject already carded carries
        # its period in the question ('What was the deficit in
        # the same period of the previous fiscal year?'), even
        # when the tense alone already differs.
        _bp, _ep, _comp = sc.fact_period(_fq, _fv, _fs)
        if _comp and le.strip().lower() in seen_labels:
            qe = sc.disambiguate_question_en(qe, _fq, _fv, _fs)
            qb = sc.disambiguate_question_bn(qb, _fq, _fv, _fs)
        # Duplicate questions: period first, then the subject
        # from the quote, else skip the fact.
        if (qe, ve) in seen_questions or (qb, vb) in seen_questions:
            continue
        if qe in seen_questions or qb in seen_questions:
            _qe2 = sc.disambiguate_question_en(qe, _fq, _fv, _fs)
            _qb2 = sc.disambiguate_question_bn(qb, _fq, _fv, _fs)
            if _qe2 != qe or _qb2 != qb:
                qe, qb = _qe2, _qb2
            if qe in seen_questions or qb in seen_questions:
                _noun = sc._noun_after_number(_fq, _fv)
                _qe3 = sc.disambiguate_subject_en(qe, _fq, _fv, _noun)
                _qb3 = sc.disambiguate_subject_bn(qb, _bn_s, _fv, lb)
                if _qe3:
                    qe = _qe3
                if _qb3:
                    qb = _qb3
            if qe in seen_questions or qb in seen_questions:
                continue
        orig = number_context.supporting_line(ve, orig_en.get(fi),
            en_by_fi.get(fi), _fq if not sc.is_bn_text(_fq) else "")
        orig_bn = number_context.supporting_line(vb, bn_by_fi.get(fi),
            _fq if sc.is_bn_text(_fq) else "")
        if not orig or not orig_bn:
            notes.append(f"omitted card {fi}: no matching sentence in both languages")
            continue
        seen_questions.add((qe, ve))
        seen_questions.add((qb, vb))
        seen_questions.add(qe)
        seen_questions.add(qb)
        seen_labels.add(le.strip().lower())
        key_facts.append({"label": qe, "value": ve, "original": orig})
        bn_key_facts.append({"label": qb, "value": vb,
                             "original": orig_bn})
    if not key_facts and quotes:
        # No quantity fact: the honest card is the publication
        # date — never a bare date-number lifted from a quote
        # ('headline: 15').
        pub_en = datetime.strptime(event_date, "%Y-%m-%d").strftime(
            "%d %B %Y")
        key_facts = [{"label": "When was this published?",
                      "value": pub_en,
                      "original": f"Published on {pub_en}."}]
        bn_key_facts = [{"label": "এটি কবে প্রকাশিত হয়েছে?",
                         "value": bn_sanitise(event_date),
                         # Complete sentence with a finite verb:
                         # "প্রকাশিত <date>।" alone is an R3 fragment
                         # to bn_sense and the repair refill then
                         # substitutes a mismatched key-figure card.
                         "original": bn_sanitise(
                             f"এটি {event_date} প্রকাশিত হয়েছে।")}]
        notes.append("key_facts fell back to the publication date: "
                     "no quantity facts")

    # --- figures: one clean value per fact, else the first number.
    figs = []
    for fi in order[:5]:
        ve = val_en.get(fi, "")
        fq = facts[fi].get("quote", "")
        if ve and not sc.fact_is_date_value(
                fq, facts[fi].get("value", "")):
            fdate = clean(facts[fi].get("date", ""))
            piece = ve
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", fdate or ""):
                piece += f" ({fdate})"
            figs.append(piece)
        else:
            # A bare number from a quote is a figure only when the
            # quote carries no month name — otherwise it is a day
            # of the month ('15 November'), not a figure.
            num = first_number(fq)
            _has_month = bool(re.search(
                r"\b(?:january|february|march|april|may|june|july|"
                r"august|september|october|november|december|jan|feb|"
                r"mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\b",
                fq, re.I))
            if num and not _has_month:
                figs.append(num)
    seen_figs, figs_dd = set(), []
    for _f in figs:
        if _f not in seen_figs:
            seen_figs.add(_f)
            figs_dd.append(_f)
    figures = "; ".join(figs_dd[:5])
    _figs_fallback = False
    if not figures:
        figures = f"Published {datetime.strptime(event_date, '%Y-%m-%d').strftime('%d %B %Y')}."
        _figs_fallback = True
        notes.append("figures fell back to the publication date: no numbers "
                     "in any fact")
    bn_figures = "; ".join(
        (val_bn.get(fi, "") or "") for fi in order[:5]
        if val_bn.get(fi, "") and not sc.fact_is_date_value(
            facts[fi].get("quote", ""), facts[fi].get("value", ""))
    ).strip("; ")
    if not bn_figures:
        if _figs_fallback:
            # The Bengali fallback says 'প্রকাশিত', never 'Published'
            # — bn_sanitise converts digits and months but not the
            # English word. (2026-12-10, Phase A Dec 1 CA13: BN
            # figures read 'Published ৩০ নভেম্বর ২০২৬.')
            bn_figures = bn_sanitise(
                f"প্রকাশিত {datetime.strptime(event_date, '%Y-%m-%d').strftime('%d %B %Y')}.")
        else:
            bn_figures = bn_sanitise(figures)

    # --- what_happened: one complete sentence per fact.
    what_happened = [s for _, s in en_sents] or [en_summary]
    bn_what = [s for _, s in bn_sents] or [bn_summary]

    # --- exam_qa: filtered v2 Q&A (no HTML, no why-QA in EN).
    # Duplicate sections (2026-12-23, ADR-0009): "How it appears in
    # exams" must not repeat a Remember (key_fact) Q+A verbatim, and
    # the why-QA answer is the generic per-topic template, so both
    # are dropped when dedupe is on; 0-2 distinct Q&A remain (the
    # section hides when empty). Rollback restores exactly-2.
    qa_all = items_by_id.get("_qa", {}).get(item["id"], [])
    exam_qa_en, exam_qa_bn = [], []
    why_qa = None
    _kf_en = {(dupsec.normalize(k["label"]), dupsec.normalize(k["value"]))
              for k in key_facts}
    _kf_bn = {(dupsec.normalize(k["label"]), dupsec.normalize(k["value"]))
              for k in bn_key_facts}
    for q in qa_all:
        if q.get("id", "").endswith("-why") or \
                q.get("question", "").strip() == "এই খবরটি কেন গুরুত্বপূর্ণ?":
            why_qa = q
            continue
        qq, aa = clean(q.get("question", "")), clean(q.get("answer", ""))
        if number_context.fragment(q.get("source_quote", ""), aa):
            continue
        if not qq or not aa or "<" in qq or ">" in qq or "<" in aa or ">" in aa:
            continue
        if _dedupe and (dupsec.normalize(qq), dupsec.normalize(aa)) in _kf_en:
            continue
        if len(exam_qa_en) < 2:
            exam_qa_en.append({"q": qq, "a": aa})
        _bq, _ba = bn_sanitise(qq), bn_sanitise(aa)
        if _dedupe and (dupsec.normalize(_bq),
                        dupsec.normalize(_ba)) in _kf_bn:
            continue
        if len(exam_qa_bn) < 2:
            exam_qa_bn.append({"q": _bq, "a": _ba})
    if why_qa and not _dedupe:
        wa = clean(why_qa.get("answer", ""))
        if wa:
            exam_qa_bn.insert(0, {"q": "এই খবরটি কেন গুরুত্বপূর্ণ?",
                                  "a": bn_sanitise(wa)})
    exam_qa_en = exam_qa_en[:2]
    exam_qa_bn = exam_qa_bn[:2]

    # --- recall cards: blank the value in its complete sentence
    # (EN) / the Bangla number in the composed sentence (BN).
    # Max 2 each. The cloze is a complete sentence, the answer is
    # one whole number. Leave units visible in the sentence.
    recall_en, recall_bn = [], []
    for sentences, values, dest in ((en_sents, val_en, recall_en),
                                    (bn_sents, val_bn, recall_bn)):
        for fi, sentence in sentences:
            card = number_context.recall_card(sentence, values.get(fi, ""))
            if card and card not in dest:
                dest.append(card)
            if len(dest) == 2:
                break

    # Prefer a complete same-language sentence over a mixed-script stem.
    # Retain the authored fallback if the source offers no replacement.
    for rows, cards, bengali in ((exam_qa_en, recall_en, False),
                                 (exam_qa_bn, recall_bn, True)):
        for i, row in enumerate(rows):
            if (_bn_dominant(row["q"]) == bengali and
                    (bengali or not _BN_SCRIPT_RE.search(row["q"]))):
                continue
            for card in cards:
                cloze = card["cloze"]
                if _bn_dominant(cloze) != bengali or any(
                        cloze in existing["q"] for existing in rows):
                    continue
                prompt = ("শূন্যস্থানে কোন সংখ্যাটি বসবে?" if bengali
                          else "Which number fills the blank?")
                rows[i] = {"q": f"{cloze} — {prompt}", "a": card["answer"]}
                break
    # A recall-card substitution must not reintroduce a Remember
    # repeat into exam_qa.
    if _dedupe:
        exam_qa_en = [r for r in exam_qa_en
                      if (dupsec.normalize(r["q"]),
                          dupsec.normalize(r["a"])) not in _kf_en]
        exam_qa_bn = [r for r in exam_qa_bn
                      if (dupsec.normalize(r["q"]),
                          dupsec.normalize(r["a"])) not in _kf_bn]

    # --- why_it_matters (ADR-0009). Only a source-supported context
    # sentence that is distinct from everything already shown.
    # The pipeline's why_important is a fixed per-topic template
    # (step4 WHY_TEMPLATES) and the old EN line was the one-liner
    # in a "Key fact to remember:" frame -- both are duplicates /
    # generic, so the section is omitted ('') until a real context
    # sentence exists. Never "মূল তথ্য: <question>".
    why_bn_raw = clean(item.get("why_important", ""))
    why_bn_raw = re.sub(r"^\[পটভূমি\]\s*", "", why_bn_raw)
    _shown_en = [en_one, en_summary] + [
        f"{k['label']} {k['value']}" for k in key_facts]
    _shown_bn = [bn_one, bn_summary] + [
        f"{k['label']} {k['value']}" for k in bn_key_facts]
    if _dedupe:
        en_why = dupsec.distinct_why(
            clean(item.get("why_important_en", "")), *_shown_en)
        bn_why = dupsec.distinct_why(
            bn_sanitise(why_bn_raw) if why_bn_raw else "", *_shown_bn)
        if not en_why and not bn_why:
            notes.append("why_it_matters omitted: no distinct "
                         "source-supported context sentence "
                         "(template/one-liner repeat suppressed)")
    else:
        en_why = (f"Key fact to remember: {en_one} This is the one to carry "
                  f"into BCS/Bank questions on {TOPIC_LABEL.get(topic, 'current affairs')}.")
        if why_bn_raw:
            bn_why = bn_sanitise(why_bn_raw)
        elif bn_sents:
            bn_why = f"মনে রাখার তথ্য: {bn_sents[0][1]}"
        else:
            bn_why = "মনে রাখার তথ্য: এই খবরের তথ্যগুলো পরীক্ষার জন্য গুরুত্বপূর্ণ।"
            notes.append("BN why_it_matters is a generic template: no "
                         "why_important line and no composed sentence")

    # --- exam_relevance (ADR-0009): only a story-specific subject /
    # syllabus node / question-type. The fixed per-topic template
    # is omitted; a node tag, when the item carries one, is kept.
    _node = clean(item.get("syllabus_node") or item.get("node_label")
                  or "")
    if _dedupe:
        exam_relevance = dupsec.distinct_exam_relevance(
            _node, *_shown_en)
    else:
        exam_relevance = EXAM_RELEVANCE.get(topic,
                                            EXAM_RELEVANCE["BD-NATL"])

    # --- stickers (ADR-0009): key_facts[].original is the sticker
    # statement. Prefer a supporting sentence distinct from the
    # one-liner when another composed sentence carries the value;
    # otherwise keep the evidence sentence (gate advisory, app
    # hides the duplicate sticker -- evidence is never deleted).
    if _dedupe:
        for _kfs, _sents, _one in ((key_facts, en_sents, en_one),
                                   (bn_key_facts, bn_sents, bn_one)):
            for _kf in _kfs:
                if not dupsec.duplicates(_kf.get("original", ""), _one):
                    continue
                _val = dupsec.normalize(_kf.get("value", ""))
                _nums = re.findall(r"\d[\d,.]*", _val)
                for _, _sent in _sents:
                    if dupsec.duplicates(_sent, _one):
                        continue
                    if _nums and not any(
                            n in dupsec.normalize(_sent) for n in _nums):
                        continue
                    _kf["original"] = _sent
                    break

    keywords = []
    for w in content_words(headline):
        if w not in keywords:
            keywords.append(w)
        if len(keywords) >= 5:
            break

    src = (item.get("sources") or [{}])[0]
    # Story banner image: the lead image URL (og:image) Step 1
    # captured for the article — the URL only, never a downloaded
    # file. Empty string when the article has none (the app shows a
    # designed typographic banner instead). The key is always
    # present, never null. Page item first, article record fallback.
    image_url = (item.get("image_url") or article.get("image_url")
                 or "")
    en_story = {
        "id": "",  # filled by caller (CA number)
        "headline": en_headline,
        "category": category_for(item),
        "image_url": image_url,
        "event_date": event_date,
        "article_date": article_date,
        "summary": en_summary,
        "why_it_matters": en_why,
        "exam_facts": exam_facts,
        "exam_relevance": exam_relevance,
        "key_people": "",
        "figures": figures,
        "sources": [{"publication": src.get("name", ""),
                     "headline": en_headline,
                     "date": article_date,
                     "url": src.get("url", "")}],
        "one_liner": en_one,
        "key_facts": key_facts,
        "what_happened": what_happened,
        "exam_qa": exam_qa_en,
        "recall_cards": recall_en,
        "keywords": keywords,
        "detail": detail,
    }
    bn_story = {
        "headline": bn_headline,
        "image_url": image_url,
        "summary": bn_summary,
        "why_it_matters": bn_why,
        "exam_facts": bn_exam_facts,
        "key_people": "",
        "figures": bn_figures,
        "one_liner": bn_one,
        "key_facts": bn_key_facts,
        "what_happened": bn_what,
        "exam_qa": exam_qa_bn,
        "recall_cards": recall_bn,
        "keywords": [bn_sanitise(k) for k in keywords],
        "detail": bn_detail,
    }
    # One-liner gate (2026-11-26 'এক লাইনে' fix): a fragment, a fact
    # line or mixed-language salad raises here and fails the run --
    # it is never truncated or published silently. Both are
    # re-validated here so a path that bypassed the composer is
    # still caught. Bengali one-liners must also carry a Bengali
    # verb (validate_one_liner enforces it).
    validate_one_liner(en_story["one_liner"], "en", item.get("id") or "?")
    validate_one_liner(bn_story["one_liner"], "bn", item.get("id") or "?")
    # Script-purity gate: no Bengali in the English fields, no
    # lowercase English salad in the Bengali fields (capitalised
    # Latin proper nouns are allowed in Bengali — the overlay
    # contract keeps publication/person names in Latin). A
    # violation raises and fails the run.
    for _f in ("headline", "summary", "one_liner", "why_it_matters",
              "exam_facts", "detail"):
        sc.en_clean(en_story[_f])
        sc.bn_salad_check(bn_story[_f])
    for _kf in key_facts:
        sc.en_clean(_kf["label"])
        sc.en_clean(_kf["value"])
    for _kf in bn_key_facts:
        sc.bn_salad_check(_kf["label"])
        sc.bn_salad_check(_kf["value"])
    return en_story, bn_story, notes


def _join_words(sentences, max_words):
    """Join whole sentences up to max_words (never cut mid-sentence)."""
    out = []
    total = 0
    for s in sentences:
        n = len(s.split())
        if out and total + n > max_words:
            break
        out.append(s)
        total += n
    return " ".join(out)
def build_editorial_story(ed_item, day_iso, ca_id):
    """The মতামত slot as a v1 story. Only headline/source/url/summary
    exist in v2, so every structured field is mechanically derived from
    that one summary sentence -- labelled in the report, no invented
    facts. event/article dates come from the matched article when the
    run dir has it, else the edition date."""
    notes = ["EDITORIAL: structured fields are mechanically derived from "
             "the slot's single summary sentence (headline/source/url/ "
             "summary is all v2 carries for the মতামত slot); no figures, "
             "no key people, no Q&A exist for it -- except the 2 exam_qa "
             "below, which are mechanically derived from the same "
             "sentence + source (renovated-archive standard: exactly 2 "
             "short Q&A per story)."]
    headline = clean(ed_item.get("headline", ""))
    summary_src = clean(ed_item.get("summary", ""))
    # The v2 slot truncates the excerpt with "..." — strip it so the
    # sentence reads complete instead of ending on a dangling ellipsis.
    _ed_truncated = summary_src.rstrip().endswith("...")
    summary_src = re.sub(r"\s*\.\.\.\s*$", "", summary_src).strip()
    # The truncation can also leave a dangling one-word start of
    # the next sentence ('... basis. The.'): drop it too, so the
    # summary never ends mid-thought. The word may carry no period
    # yet (the '...' strip leaves 'The' bare), so the period is
    # optional in the match.
    summary_src = re.sub(r"\s+(The|And|But|It|He|She|They)\.?$", "",
                         summary_src).strip()
    # The editorial summary is a sentence, not a fragment: it ends
    # with terminal punctuation (the v2 slot truncates the excerpt
    # with '...', which was stripped above without adding one).
    if summary_src and summary_src[-1:] not in ".!?।":
        summary_src += "।" if _bn_dominant(summary_src) else "."
    # The truncation can also cut a sentence mid-number ('...hovering
    # around 4 ...'): a trailing bare number is a cut artefact, not a
    # figure — drop the trailing comma-clause carrying it, so the
    # summary ends on a complete sentence. Only when the slot was
    # truncated; a real final number is never dropped.
    if _ed_truncated:
        _m = re.search(r",\s*[^,.]*?\b\d+(?:\.\d+)?\s*\.\s*$", summary_src)
        if _m:
            summary_src = summary_src[:_m.start()].strip()
            if summary_src and summary_src[-1:] not in ".!?":
                summary_src += "."
    # The truncation can also cut a sentence at a dangling
    # conjunction + gerund ('... or signing.'): the tail is the
    # start of the next clause, not a complete thought — drop it,
    # so the summary ends on the complete sentence before it.
    # Only when the slot was truncated. (2026-12-10, Phase A Dec 2
    # CA15: the summary ended '... or signing.')
    if _ed_truncated:
        _m2 = re.search(r"\s+(?:or|and)\s+\w+ing\.?\s*$", summary_src)
        if _m2:
            summary_src = summary_src[:_m2.start()].strip()
            if summary_src and summary_src[-1:] not in ".!?":
                summary_src += "."
    # The truncation can also cut a sentence at a dangling
    # comma-clause ending in a preposition ('... in the last fiscal
    # year, committing to.'): the tail is the start of the next
    # clause, not a complete thought — drop it, so the summary ends
    # on the complete sentence before it. Only when the slot was
    # truncated. (2026-12-10, Phase A Dec 3 CA15.)
    if _ed_truncated:
        _m3 = re.search(
            r",\s*[^,.]*?\b(?:to|of|for|with|in|on|by|at|from)\.?\s*$",
            summary_src)
        if _m3:
            summary_src = summary_src[:_m3.start()].strip()
            if summary_src and summary_src[-1:] not in ".!?":
                summary_src += "."
    summary = f"Opinion: {summary_src}" if summary_src else (
        headline if headline[-1:] in ".!?।" else headline + ".")
    source_name = clean(ed_item.get("source", ""))
    # Exactly 2 mechanical Q&A (renovated-archive standard): the
    # editorial's main argument (= its one summary sentence) and its
    # publication. No invented facts; if the source is missing, the
    # second Q&A falls back to the headline.
    ed_qa_en = [
        {"q": "What is the main argument of this editorial?",
         "a": summary_src if summary_src else headline},
        {"q": "Which publication carried this editorial?",
         "a": source_name if source_name else headline},
    ]
    # Sections fix (2026-12-09): the মতামত slot has no Bengali
    # sentence anywhere — no facts, no Bengali quote — so the BN
    # fields are built from the headline's topic, translated with
    # the composer's lexicon (never word-substituted English). The
    # BN one-liner is a complete Bengali sentence about the topic;
    # the BN Q&A asks the topic, which has a real Bengali answer.
    # The Bengali headline is the translated headline itself
    # (never digit-swapped English); the one-liner's topic is the
    # headline's main part before ':' ('মুক্তিযুদ্ধ'), so the
    # one-liner is a complete sentence about a real topic. The
    # fallback is a complete sentence too (with a verb), never a
    # bare noun phrase.
    # 2026-12-10 (Phase A, Dec 1 CA15): the phrase fallback must
    # fail closed like the clause path — an uncovered headline
    # ('Rising fiscal strain: Time for austerity') otherwise came
    # back as the Latin fragment 'Rising Time'. A phrase result
    # carrying Latin letters or fewer than 3 Bengali words is
    # rejected, so the headline falls through to 'মতামত'.
    _ed_phrase_bn = sc.translate_phrase_en_to_bn(headline)
    if _ed_phrase_bn and (re.search(r"[A-Za-z]", _ed_phrase_bn)
                          or len(_ed_phrase_bn.split()) < 3):
        _ed_phrase_bn = ""
    ed_bn_headline = sc.translate_headline_en_to_bn(headline) or \
        _ed_phrase_bn or "মতামত"
    # The BN summary is the summary's first sentence translated as
    # a whole clause when the clause map covers it (it carries the
    # numbers, e.g. 'FY 26' -> '২০২৫-২৬ অর্থবছর'); otherwise the
    # topic-only line.
    _ed_first = sc.first_clause_en(summary_src)
    _ed_bn_sum = sc.translate_headline_en_to_bn(_ed_first) \
        if _ed_first else ""
    # A second clause carrying a number ('... by over 32% ...')
    # belongs in the BN summary too — otherwise the number check
    # fails (the EN summary has the 32%, the BN summary does not).
    # Only when the clause map covers it as a whole clause.
    # (2026-12-10, Phase A Dec 3 CA15.)
    _ed_rest = summary_src[len(_ed_first):].strip() if _ed_first else ""
    # The second clause may be a fragment ('Despite surging ...')
    # whose main clause was truncated away — first_clause_en
    # rejects it as incomplete. Take the raw clause text (up to
    # its period) and look it up directly; the clause map carries
    # the complete Bengali sentence for it.
    _ed_second = _ed_rest.split(".")[0].strip() if _ed_rest else ""
    _ed_bn_second = sc.translate_headline_en_to_bn(_ed_second) \
        if _ed_second else ""
    if _ed_bn_second and sc.has_bn_verb(_ed_bn_second) and \
            _ed_bn_second.rstrip().endswith(("।", "?", "!")):
        _ed_bn_sum = (_ed_bn_sum.rstrip() + " " + _ed_bn_second) \
            if _ed_bn_sum else _ed_bn_second
    ed_bn_summary = _ed_bn_sum if _ed_bn_sum and \
        sc.has_bn_verb(_ed_bn_sum) and \
        _ed_bn_sum.rstrip().endswith(("।", "?", "!")) else None
    ed_topic_bn = ed_bn_headline.split(":")[0].strip() or \
        sc.translate_phrase_en_to_bn(
            sc.headline_topic_phrase(headline)) or ""
    if ed_bn_summary:
        ed_bn_one = ed_bn_summary
    elif ed_topic_bn and len(ed_topic_bn.split()) <= 6:
        ed_bn_one = f"এই সম্পাদকীয়টি {ed_topic_bn} নিয়ে লেখা হয়েছে।"
    else:
        ed_bn_one = ("এই সম্পাদকীয়টি একটি মতামতমূলক লেখা হিসেবে "
                     "প্রকাশিত হয়েছে।")
    # Stub summary + a full date in the EN summary: the date's
    # numbers must survive into the BN summary or the numbers-
    # preserved check fails the whole convert (2026-12-20: EN
    # 'polling set for January 21, 2027' vs the মতামত stub).
    # Append the date, in Bengali, as its own sentence to the
    # summary fields only; the one-liner stays the stub. Any
    # other EN number still fails closed as before.
    ed_bn_summary_text = ed_bn_one
    if not ed_bn_summary:
        _mdy = re.findall(
            r"\b(January|February|March|April|May|June|July|August|"
            r"September|October|November|December)\s+(\d{1,2}),\s*(\d{4})\b",
            summary_src or "")
        _dmy = _DMY_RE.findall(summary_src or "")
        _bn_dates = []
        for _mon, _d, _y in _mdy:
            _idx = [e.lower() for e in EN_MONTHS].index(_mon.lower())
            _bn_dates.append(
                f"{str(int(_d)).translate(BN_DIGITS)} "
                f"{BN_MONTHS[_idx]} {_y.translate(BN_DIGITS)}")
        for _d, _mon, _y in _dmy:
            _idx = [e.lower() for e in EN_MONTHS].index(_mon.lower())
            _bn_dates.append(
                f"{str(int(_d)).translate(BN_DIGITS)} "
                f"{BN_MONTHS[_idx]} {_y.translate(BN_DIGITS)}")
        for _bn_date in dict.fromkeys(_bn_dates):
            ed_bn_summary_text += (
                f" সম্পাদকীয়টিতে {_bn_date} তারিখটি উল্লেখ করা হয়েছে।")
        # Same stub-summary problem for any other EN number
        # (2026-12-22: EN '11-day rural fair' vs the মতামত stub
        # failed convert, and the standard-shape retry then
        # overwrote the expanded 28-story artefacts with a
        # 15-story edition that failed the same check). Append
        # each missing number, in Bengali digits, as a mentioned
        # number -- honest, no invented context.
        for _tok in dict.fromkeys(
                bn_summary_numbers_ok(summary, ed_bn_summary_text)):
            ed_bn_summary_text += (
                f" সম্পাদকীয়টিতে {_tok.translate(BN_DIGITS)} "
                "সংখ্যাটি উল্লেখ করা হয়েছে।")
    ed_qa_bn = [
        {"q": "এই সম্পাদকীয়টি কোন বিষয়ে?",
         "a": ed_topic_bn or "মতামত"},
        {"q": "কোন প্রকাশনা এই সম্পাদকীয়টি প্রকাশ করেছে?",
         "a": bn_sanitise(source_name) if source_name else bn_sanitise(headline)},
    ]
    article_date = ed_item.get("_article_date", day_iso)
    keywords = []
    for w in content_words(headline):
        if w not in keywords:
            keywords.append(w)
        if len(keywords) >= 5:
            break
    # --- one_liners ---------------------------------------------------
    # EN: the summary sentence. BN: the topic sentence built above
    # (the slot has no Bengali sentence to digest from). If the
    # summary itself is Bengali, the EN one_liner reuses the Bengali
    # gist — no English sentence exists.
    ed_en_gist = gist_sentence(summary_src, "en") if summary_src else gist_sentence(headline, "en")
    ed_en_is_bn = _bn_dominant(ed_en_gist)
    if ed_en_is_bn:
        ed_en_one = ed_bn_one
        notes.append("EN one_liner reuses the Bengali gist: Bengali-source "
                     "editorial, no English sentence exists")
    else:
        ed_en_one = ed_en_gist
    # An editorial one-liner must be a complete sentence: a
    # truncated fragment that merely gained a period ('...and
    # transparent.') is not one — fall back to the summary.
    if ed_en_one and not ed_en_is_bn and not sc.is_complete_sentence_en(ed_en_one):
        _cand = sc.close_sentence_en(summary_src or headline)
        ed_en_one = _cand if sc.is_complete_sentence_en(_cand) \
            else summary
    # Recall cards (enrichment 2026-12-09; 8 Dec decision: the
    # editorial gets 2 like the other 14 stories). Built by
    # learning_module.editorial_recall_cards from this slot's own
    # summary + source, with the same fallbacks as ed_qa above.
    ed_recall_en, ed_recall_bn = learning_module.editorial_recall_cards(
        summary_src, source_name, headline,
        bn_sanitise(summary_src) if summary_src else bn_sanitise(headline),
        bn_sanitise(source_name) if source_name else bn_sanitise(headline),
        ed_bn_headline)
    notes.append("EDITORIAL recall_cards: 2 mechanical cards "
                 "(main argument + publication) via "
                 "learning_module.editorial_recall_cards")
    en_story = {
        "id": ca_id,
        "headline": headline,
        "category": "Editorial & Opinion",
        # Editorial articles are never fetched by Step 1 (they are
        # excluded from clusters), so no og:image is ever captured
        # for the মতামত slot: always "" — the app shows its
        # typographic banner. The key is always present, never null.
        "image_url": "",
        "event_date": article_date,
        "article_date": article_date,
        "summary": summary,
        # ADR-0009: no distinct context sentence exists for the
        # editorial slot; omit why/exam_facts/relevance instead of
        # restating the summary. Rollback restores the old shape.
        "why_it_matters": ("" if dupsec.dedupe_enabled() else
                           f"Opinion: {summary_src} -- the argument to carry "
                           f"into Focus Writing practice."),
        "exam_facts": ("" if dupsec.dedupe_enabled() else
                       summary_src + " (Opinion -- " +
                       clean(ed_item.get("source", "")) + ".)"),
        "exam_relevance": ("" if dupsec.dedupe_enabled()
                           else EXAM_RELEVANCE["EDITORIAL"]),
        "key_people": "",
        "figures": f"Published {datetime.strptime(article_date, '%Y-%m-%d').strftime('%d %B %Y')}.",
        "sources": [{"publication": clean(ed_item.get("source", "")),
                     "headline": headline,
                     "date": article_date,
                     "url": clean(ed_item.get("url", ""))}],
        "one_liner": ed_en_one,
        "key_facts": [{"label": "Where was this opinion published?",
                       "value": clean(ed_item.get("source", "")),
                       "original": summary_src}],
        "what_happened": [summary_src] if summary_src else [headline],
        "exam_qa": ed_qa_en,
        "recall_cards": ed_recall_en,
        "keywords": keywords,
        "detail": summary_src if summary_src else headline,
    }
    bn_story = {
        "headline": ed_bn_headline,
        "image_url": "",
        "summary": ed_bn_summary_text,
        "why_it_matters": ("" if dupsec.dedupe_enabled()
                           else f"মতামত: {ed_bn_summary_text}"),
        "exam_facts": ("" if dupsec.dedupe_enabled()
                       else ed_bn_summary_text),
        "key_people": "",
        "figures": bn_sanitise(f"প্রকাশিত {datetime.strptime(article_date, '%Y-%m-%d').strftime('%d %B %Y')}."),
        "one_liner": ed_bn_one,
        "key_facts": [{"label": "মতামতটি কোথায় প্রকাশিত হয়েছে?",
                       "value": sc.pub_bn(clean(ed_item.get("source", ""))) or
                       bn_sanitise(clean(ed_item.get("source", ""))),
                       "original": ed_bn_one}],
        "what_happened": [ed_bn_summary_text],
        "exam_qa": ed_qa_bn,
        "recall_cards": ed_recall_bn,
        "keywords": [bn_sanitise(k) for k in keywords],
        "detail": ed_bn_summary_text,
    }
    # One-liner gate (2026-11-26 'এক লাইনে' fix): see build_story_fields.
    validate_one_liner(en_story["one_liner"], "en", ca_id,
                       allow_bn=ed_en_is_bn)
    validate_one_liner(bn_story["one_liner"], "bn", ca_id)
    return en_story, bn_story, notes


# ---------------------------------------------------------------------------
# MCQs
# ---------------------------------------------------------------------------

def _stem_core(stem):
    core = re.sub(r"\s*\([^)]*অনুযায়ী\)\s*\??\s*$", "", clean(stem))
    core = re.sub(r"\s*(কত|কী|কবে|কোনটি)\s*\??\s*$", "", core).strip()
    return core


def mcq_filters(mcq, story, kept_stories, articles):
    """Return (usable, reason). Filters, in order:
    HTML / shape -> quote traces to this story's facts -> the quote is
    not sidebar boilerplate shared with another story -> the stem is
    not another article's headline -> no duplicate within the story."""
    stem = clean(mcq.get("stem", ""))
    if "<" in stem or ">" in stem:
        return False, "stem contains HTML"
    if not stem.endswith("?"):
        return False, "stem does not end with '?'"
    if len(stem) < 12:
        return False, "stem too short"
    # Negative stems are rejected by the gate (publish_v2 check 7):
    # a Step 8 cloze can carry an incidental 'not' from its quote
    # ("the government is not satisfied") -- never select it.
    if (learning_module._NEG_STEM_RE.search(stem)
            or learning_module._NEG_STEM_BN_RE.search(stem)):
        return False, "negative stem"
    opts = mcq.get("options", {}) or {}
    vals = [clean(opts.get(k, "")) for k in ("ক", "খ", "গ", "ঘ")]
    if not vals[0]:
        return False, "empty correct option"
    if len({norm(v) for v in vals}) != 4:
        return False, "duplicate options"
    if any(any(f in v for f in _FORBIDDEN_OPTIONS) for v in vals):
        return False, "forbidden option (all/none of the above)"
    quote = clean(mcq.get("source_quote", ""))
    if not quote:
        return False, "no source quote"
    story_quotes = [norm(f.get("quote", "")) for f in
                    story.get("facts_en", [])]
    qn = norm(quote)
    if not any(qn and (qn in q or q in qn) for q in story_quotes):
        return False, "source quote not in this story's facts"
    for other in kept_stories:
        if other["id"] == story["id"]:
            continue
        oq = [norm(f.get("quote", "")) for f in other.get("facts_en", [])]
        if any(qn and (qn in q or q in qn) for q in oq):
            return False, f"quote also appears in story {other['id']} (sidebar boilerplate)"
    core = _stem_core(stem)
    core_toks = set(content_words(core))
    if len(core_toks) >= 5:
        for art in articles:
            if art["id"] == story["id"]:
                continue
            title_toks = set(content_words(art.get("title", "")))
            if title_toks and len(core_toks & title_toks) / len(core_toks) >= 0.7:
                return False, f"stem matches another article's headline ({art['id']})"
    return True, ""


def select_ca_mcqs(page_items, questions, articles):
    """Select 13 Current Affairs MCQs: round-robin across stories in CA
    order, one per story first. Returns (selected, dropped, per_story)."""
    mcq_by_story = {}
    for m in questions.get("mcq", []):
        sid = m.get("id", "").rsplit("-mcq", 1)[0]
        mcq_by_story.setdefault(sid, []).append(m)
    usable, dropped = {}, []
    for story in page_items:
        pool = mcq_by_story.get(story["id"], [])
        seen_stem, seen_opts = set(), set()
        good = []
        for m in pool:
            ok, reason = mcq_filters(m, story, page_items, articles)
            if not ok:
                dropped.append({"id": m.get("id"), "story": story["id"],
                                "reason": reason})
                continue
            stem_n = norm(m.get("stem", ""))
            opts_key = tuple(norm(m.get("options", {}).get(k, ""))
                             for k in ("ক", "খ", "গ", "ঘ"))
            if stem_n in seen_stem:
                dropped.append({"id": m.get("id"), "story": story["id"],
                                "reason": "duplicate stem in story"})
                continue
            if opts_key in seen_opts:
                dropped.append({"id": m.get("id"), "story": story["id"],
                                "reason": "duplicate options in story"})
                continue
            seen_stem.add(stem_n)
            seen_opts.add(opts_key)
            good.append(m)
        usable[story["id"]] = good
    selected = []
    per_story = {s["id"]: 0 for s in page_items}
    order = [s["id"] for s in page_items]
    idx = {sid: 0 for sid in order}
    while len(selected) < N_CA_MCQ:
        progressed = False
        for sid in order:
            if len(selected) >= N_CA_MCQ:
                break
            pool = usable.get(sid, [])
            if idx[sid] < len(pool):
                selected.append((sid, pool[idx[sid]]))
                idx[sid] += 1
                per_story[sid] += 1
                progressed = True
        if not progressed:
            break
    return selected, dropped, per_story


def best_source_story(article_headline, example, page_items):
    """Best-overlap page story for a vocab/phrase MCQ's source field.
    v2 vocab traces to the 60 final items, mostly non-page articles, so
    this is best-effort provenance (logged), not an exact trace."""
    best, best_score = None, -1
    for it in page_items:
        score = len(set(content_words(article_headline)) &
                    set(content_words(it["headline"])))
        score += len(set(content_words(example)) &
                     set(content_words(" ".join(
                         f.get("quote", "") for f in it.get("facts_en", [])))))
        if score > best_score:
            best, best_score = it, score
    return best


def build_vocab_mcq(no, word, distractor_words, letter, source_id):
    """Vocabulary MCQ: 'What does 'X' mean?' -- correct = the word's
    English definition, distractors = other words' definitions.
    ``distractor_words`` are full word records so the BN overlay can
    use their Bangla meanings as the BN options."""
    headword = word.get("Headword / phrase", "")
    correct = clean(word.get("English definition", ""))
    if len(distractor_words) < 3:
        raise ValueError(
            f"vocab MCQ for '{headword}': only "
            f"{len(distractor_words)} distractor(s), need 3 to fill "
            f"A-D -- word pool too small, do not invent options")
    options = {}
    letters = [L for L in "ABCD" if L != letter]
    options[letter] = correct
    for L, d in zip(letters, distractor_words):
        options[L] = clean(d.get("English definition", ""))
    bn_options = {}
    for L in "ABCD":
        bn_options[L] = (clean(word.get("Bangla meaning", "")) if L == letter
                         else "")
    for L, d in zip(letters, distractor_words):
        bn_options[L] = clean(d.get("Bangla meaning", ""))
    return {
        "no": no, "section": "Vocabulary",
        "question": f"What does '{headword}' mean?",
        "options": {L: options[L] for L in "ABCD"},
        "correct": letter,
        "explanation": (f"'{headword}' means: {correct} E.g. "
                        f"{clean(word.get('Original example', ''))}"),
        "source": source_id,
        "_bn": {
            "question": f"‘{headword}’ বলতে কী বোঝায়?",
            "options": bn_options,
            "explanation": f"‘{headword}’ মানে {clean(word.get('Bangla meaning', ''))}।",
        },
    }


def build_phrase_mcq(no, phrase, distractor_phrases, letter, source_id):
    name = phrase.get("Phrase", "")
    correct = clean(phrase.get("English explanation", ""))
    if len(distractor_phrases) < 3:
        raise ValueError(
            f"phrase MCQ for '{name}': only "
            f"{len(distractor_phrases)} distractor(s), need 3 to fill "
            f"A-D -- phrase pool too small, do not invent options")
    options = {}
    letters = [L for L in "ABCD" if L != letter]
    options[letter] = correct
    for L, d in zip(letters, distractor_phrases):
        options[L] = clean(d.get("English explanation", ""))
    bn_options = {}
    for L in "ABCD":
        bn_options[L] = (clean(phrase.get("Bangla meaning", "")) if L == letter
                         else "")
    for L, d in zip(letters, distractor_phrases):
        bn_options[L] = clean(d.get("Bangla meaning", ""))
    return {
        "no": no, "section": "Phrases",
        "question": f"What does the phrase '{name}' mean?",
        "options": {L: options[L] for L in "ABCD"},
        "correct": letter,
        "explanation": (f"'{name}' means: {correct} E.g. "
                        f"{clean(phrase.get('Original example 1', ''))}"),
        "source": source_id,
        "_bn": {
            "question": f"‘{name}’ বলতে কী বোঝায়?",
            "options": bn_options,
            "explanation": f"‘{name}’ বলতে {clean(phrase.get('Bangla meaning', ''))} বোঝায়।",
        },
    }


def build_ca_mcq(no, story_id, mcq, letter):
    opts_v2 = mcq.get("options", {}) or {}
    vals = [clean(opts_v2.get(k, "")) for k in ("ক", "খ", "গ", "ঘ")]
    key_text = vals[0]
    options = {}
    letters = [L for L in "ABCD" if L != letter]
    options[letter] = key_text
    for L, v in zip(letters, vals[1:]):
        options[L] = v
    # Phase 6 root fix, promoted 2026-12-21 (rollback
    # NIRJAS_QQ_DIGIT_SCRIPT=0): render numeric
    # distractors in the key's digit script. Dec 19/20 CA MCQs
    # repeatedly had a Bengali-digit key among Latin-digit
    # distractors (6 and 10 of 13), cueing the answer by script.
    if question_quality.flag_enabled("NIRJAS_QQ_DIGIT_SCRIPT"):
        normalised = question_quality.normalise_digit_script(
            [options[L] for L in "ABCD"], "ABCD".index(letter),
            enabled=True)
        options = dict(zip("ABCD", normalised))
    quote = clean(mcq.get("source_quote", ""))
    if len(quote) > 300:
        quote = quote[:300].rstrip() + "…"
    explanation = f"Correct answer: {key_text}. Source: {quote}"
    why = (mcq.get("why_wrong", {}) or {}).get("ক", "")
    # Explain a numeric cloze with its own unit and surrounding text.
    # Only complete a single blank that exactly reconstructs source text.
    stem = clean(mcq.get("stem", ""))
    if (stem.count("______") == 1 and _bn_dominant(stem)
            and re.search(r"\d", key_text) and len(stem) <= 180
            and not re.search(r"[<>]", stem + key_text)):
        cloze = stem.split("— শূন্যস্থানে", 1)[0].strip()
        complete = cloze.replace("______", key_text)
        if complete not in quote and len(number_context.numbers(key_text)) == 1:
            token = number_context.NUMBER.search(key_text).group()
            complete = cloze.replace("______", token)
        if complete and complete in quote:
            why = f"সঠিক উত্তর {key_text}। সম্পূর্ণ বাক্যটি হলো — {complete}"
    return {
        "no": no, "section": "Current Affairs",
        "question": clean(mcq.get("stem", "")),
        "options": {L: options[L] for L in "ABCD"},
        "correct": letter,
        "explanation": explanation,
        "source": story_id,
        "_bn": {
            "question": bn_sanitise(clean(mcq.get("stem", ""))),
            "options": {L: bn_sanitise(options[L]) for L in "ABCD"},
            "explanation": bn_sanitise(clean(why)) or bn_sanitise(explanation),
        },
        "_v2_id": mcq.get("id", ""),
    }


def longest_letter(mcq):
    best, best_len = "A", -1
    for letter in "ABCD":
        n = len(str(mcq["options"][letter]))
        if n > best_len:
            best, best_len = letter, n
    return best


# ---------------------------------------------------------------------------
# Main conversion
# ---------------------------------------------------------------------------

def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, data):
    # Atomic (P0): tmp + os.replace; crash never tears state/index.
    import os as _os, tempfile as _tf
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = _tf.mkstemp(dir=str(path.parent), prefix=".tmp-",
                          suffix=".part")
    try:
        with _os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            fh.flush(); _os.fsync(fh.fileno())
        _os.replace(tmp, path)
    except BaseException:
        try: _os.unlink(tmp)
        except OSError: pass
        raise
    return path


def pick_distractors(correct_text, pool, used=None):
    """3 distractor records from ``pool`` (records with a 'text' key).
    Prefer definitions LONGER than the correct one, so the correct
    answer is not the longest option (validator flags longest-correct
    > 10/25); among those, prefer texts not yet used as an option in
    an earlier MCQ, so the same longest definitions do not recur as
    distractors in every question; then longest first, then A-Z.
    Deterministic."""
    used = used or set()
    # Phase 6 root fix, promoted 2026-12-21 (rollback
    # NIRJAS_QQ_DISTRACTOR_DEDUP=0): canonical dedup also
    # folds digit script / grouping / unit synonyms / spelling
    # variants ('1,400' vs '1400' vs '১৪০০'), which plain norm()
    # equality misses. Flag =0 = previous behaviour exactly.
    if question_quality.flag_enabled("NIRJAS_QQ_DISTRACTOR_DEDUP"):
        key = question_quality.canonical_option
    else:
        key = norm
    cands = [r for r in pool if clean(r["text"]) and
             key(r["text"]) != key(correct_text)]
    cands.sort(key=lambda r: (0 if len(clean(r["text"])) > len(correct_text) else 1,
                              0 if norm(r["text"]) not in used else 1,
                              -len(clean(r["text"])), r["key"]))
    seen, out = set(), []
    for r in cands:
        if key(r["text"]) in seen:
            continue
        seen.add(key(r["text"]))
        out.append(r)
        if len(out) == 3:
            break
    return out


def timeline_map_stats(story):
    """UI Directions feed (2026-11-26, Worker 1 data work): per-story
    counts the app's Living Timeline / Knowledge Map / 'Learn the
    connection' features read. timeline_depth = number of dated events
    (1 = anchor-only, 3+ = a real multi-step history); map_branches =
    knowledge-map nodes (5-7 = a full map); connection_prompts = how many
    'Learn the connection' prompts the story carries. Pure measurement:
    it reads fields the renovation/enrichment steps already wrote and
    invents nothing. Only emitted when --emit-timeline-map-stats is
    passed (see convert()); the live 08:00 daily path never passes it,
    so live convert output is byte-identical with the flag off.
    """
    tl = story.get("timeline") or []
    km = story.get("knowledge_map") or {}
    prompts = story.get("connection_prompts") or []
    return {
        "id": story.get("id"),
        "timeline_depth": len(tl),
        "timeline_events_with_why": sum(1 for e in tl if e.get("why_bn")),
        "timeline_categories": sorted({e.get("category") for e in tl
                                       if e.get("category")}),
        "knowledge_map_branches": len(km.get("nodes", [])),
        "knowledge_map_edges": len(km.get("edges", [])),
        "knowledge_map_edge_kinds": sorted({e.get("kind") for e in
                                            km.get("edges", [])
                                            if e.get("kind")}),
        "connection_prompts": len(prompts),
    }


def bn_headline_buildable(item):
    """Cheap probe: can a Bengali headline be built for this item?

    Mirrors the headline logic in build_story_fields without
    building the whole story, so the replacement pool can be
    ordered buildable-first (2026-12-19: on Dec 18 only 27/63
    keep items were BN-buildable; trying unbuildable replacements
    in rank order wasted most of the pool). Never raises.
    """
    try:
        headline = clean(item.get("headline", ""))
        facts = item.get("facts_en", []) or []
        if sc.is_bn_text(headline):
            # BN headline itself is the BN headline; buildable when
            # an EN headline exists via clause lexicon, composed
            # EN sentence, or label+direction+value composition
            # (2026-12-19 story-count repair).
            if sc.translate_headline_bn_to_en(headline):
                return True
            if sc.compose_headline_en_from_bn(facts, headline):
                return True
            return any(sc.compose_sentence_en_from_bn(f, headline)
                       for f in facts)
        if sc.clause_headline_bn(headline):
            return True
        lead = next((f for f in facts if clean(f.get("value", ""))),
                    facts[0] if facts else None)
        if lead is not None and sc.compose_headline_bn(lead, headline):
            return True
        if sc.translate_headline_en_to_bn(headline):
            return True
        tp = sc.headline_topic_phrase(headline)
        _tp_bn = sc.translate_phrase_en_to_bn(tp) if tp else ""
        if _tp_bn and not re.search(r"[A-Za-z]", _tp_bn):
            return True
        # Lead composed Bengali sentence as headline (2026-12-19).
        for f in facts:
            _bs = sc.compose_sentence_bn(f, headline)
            if _bs and not re.search(r"[A-Za-z]", _bs):
                return True
        return False
    except Exception:
        return False


def story_quality_problems(en, bn):
    """Per-story gate-quality checks (2026-12-19).

    A story that would fail the edition gate (BN number
    preservation, BN hygiene, exam_qa shape, summary length) is
    dropped-and-replaced at convert instead of failing the whole
    expanded edition at the gate. Same standards, applied per
    story; nothing is loosened.
    """
    problems = []
    missing = bn_summary_numbers_ok(en.get("summary", ""),
                                    bn.get("summary", ""))
    if missing:
        problems.append(f"BN summary numbers missing {missing}")
    def _walk(node, path=""):
        if isinstance(node, str):
            yield path, node
        elif isinstance(node, dict):
            for k, v in node.items():
                yield from _walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from _walk(v, f"{path}[{i}]")
    for path, val in _walk(bn):
        if path.endswith(".image_url") or path == "image_url":
            continue
        viol = bn_violations(val)
        if viol:
            problems.append(f"BN hygiene {path}: {viol[:2]}")
            break
    # ADR-0009: exam_qa 0-2 distinct (Remember repeats omitted);
    # exactly 2 only on rollback.
    _qa_bad = (lambda n: n > 2) if dupsec.dedupe_enabled() \
        else (lambda n: n != 2)
    if _qa_bad(len(en.get("exam_qa", []))):
        problems.append(f"EN exam_qa {len(en.get('exam_qa', []))}")
    if _qa_bad(len(bn.get("exam_qa", []))):
        problems.append(f"BN exam_qa {len(bn.get('exam_qa', []))}")
    if not (1 <= len(en.get("key_facts", [])) <= 4):
        problems.append(f"key_facts {len(en.get('key_facts', []))}")
    if not (1 <= len(bn.get("key_facts", [])) <= 4):
        problems.append(f"BN key_facts {len(bn.get('key_facts', []))}")
    if not (bn.get("what_happened") or []):
        problems.append("BN what_happened empty")
    if len(en.get("summary", "").split()) > 90:
        problems.append("EN summary > 90 words")
    # ADR-0009: why_it_matters/exam_facts '' = omitted duplicate
    # section, not a quality failure.
    _required_bn = ("headline", "summary", "figures") \
        if dupsec.dedupe_enabled() else \
        ("headline", "summary", "why_it_matters", "exam_facts",
         "figures")
    for field in _required_bn:
        if not bn.get(field):
            problems.append(f"BN {field} empty")
    # Bengali-sense (2026-12-19): a story whose Bengali is
    # template-stitched garble (tools/bn_sense_check.py SEVERE
    # flags -- R2/R3/R4/R5, R1 in story fields) drops-and-replaces
    # here, from the keep pool, instead of reaching the gate.
    # Threshold 0 severe (hand-repaired Dec 8-18 measure 0 severe;
    # garbled Dec 17 measured 27). Advisory flags never drop a
    # story. NIRJAS_BN_SENSE=advisory = report-only escape hatch.
    # A checker error fails OPEN here (log loudly) because the
    # publish gate check 12 re-runs the checker fail-closed on
    # the staged edition -- the loop is repair, the gate is stop.
    try:
        _bn_rep = bn_sense_gate.check_bn_story(bn, en.get("id") or "CA??")
        if _bn_rep["severe_count"]:
            _msg = ("bn_sense severe: "
                    + "; ".join(
                        f"[{f['rule']}] {f['field']}: {f['quote'][:80]}"
                        for f in _bn_rep["severe"][:3])
                    + (f" (+{_bn_rep['severe_count'] - 3} more)"
                       if _bn_rep["severe_count"] > 3 else ""))
            if bn_sense_gate.mode() == "hard":
                problems.append(_msg)
            else:
                log(f"bn_sense ADVISORY mode -- story kept despite "
                    f"{_msg}")
    except Exception as exc:  # noqa: BLE001 - gate re-checks fail-closed
        log(f"bn_sense checker error in story_quality_problems "
            f"(story kept; gate check 12 will fail closed): {exc}")
    return problems


def convert(date_str, run_dir, staging_dir, learning_modules=False,
            emit_timeline_map_stats=False, concept_chains_flag=False,
            editions_dir=None):
    # Phase 2: editions_dir is injectable (default: the live
    # <root>/editions) so a replay / proof run can convert against a
    # scratch copy of the live index without touching live files.
    day = datetime.strptime(date_str, "%Y-%m-%d").date()
    day_iso = date_str
    run_dir = Path(run_dir)
    staging_dir = Path(staging_dir)
    report = {"date": day_iso, "mapping": [], "empty_fields": [],
              "repairs": [], "mcq": {}, "editorial": {}, "bn": {},
              "self_checks": [], "unmeetable": [], "notes": []}
    log(f"converting v2 run {run_dir} -> staging {staging_dir}")

    page = load_json(run_dir / f"page-{date_str}.json")
    questions = load_json(run_dir / f"questions-{date_str}.json")
    vocab = load_json(run_dir / f"vocab-{date_str}.json")
    articles_doc = load_json(run_dir / f"articles-{date_str}.json")
    articles = articles_doc.get("articles", [])
    by_id = {a["id"]: a for a in articles}
    items_path = run_dir / f"items-{date_str}.json"
    items_doc = load_json(items_path) if items_path.exists() else None
    items_by_id = {}
    if items_doc:
        for it in items_doc.get("items", []):
            items_by_id[it["id"]] = it
        log(f"items file present: {len(items_by_id)} final items")
    else:
        log("no items file for this run (run_v2.py persistence not yet "
            "in place for 15 Nov) -- BN key_fact labels fall back to "
            "sanitised English 'what' text; see report")
        report["notes"].append(
            "No items-<date>.json for the 15 Nov run (it was produced "
            "before run_v2.py persisted final_items). BN key_fact labels "
            "are sanitised English 'what' text; from the next run the "
            "items file supplies Bangla structured facts.")
    qa_by_story = {}
    for q in questions.get("qa", []):
        sid = q.get("id", "").rsplit("-qa", 1)[0]
        qa_by_story.setdefault(sid, []).append(q)
    items_by_id["_qa"] = qa_by_story

    # --- story order: at_a_glance order (score desc, then newest) ----
    sections = page.get("sections", {})
    flat = [it for sec in sections.values() for it in sec]
    by_headline = {it["headline"]: it for it in flat}
    ordered = []
    for row in page.get("at_a_glance", []):
        it = by_headline.get(row.get("event", ""))
        if it is not None and it not in ordered:
            ordered.append(it)
    for it in flat:  # fallback: anything missing from at_a_glance
        if it not in ordered:
            ordered.append(it)
    log(f"page order ({len(ordered)} items): "
        + ", ".join(it["id"] for it in ordered))

    # --- news + 1 editorial = total stories (2026-12-19 expansion).
    # The page already carries the story_config news target (29 for
    # a 30-story edition; 14 for the pre-expansion 15 shape), so
    # every page news item is kept -- the old ceiling drop of the
    # lowest-ranked item is gone. If a page somehow exceeds the
    # hard ceiling, the excess lowest-ranked items are dropped
    # loudly and head the replacement pool.
    try:
        import story_config as _sc
        _min_stories, _target_stories, _max_stories = _sc.story_range()
    except Exception:
        _min_stories, _target_stories, _max_stories = 12, 30, MAX_STORIES
    ed = (page.get("editorial") or {}).get("item")
    if ed is None:
        raise SystemExit("no editorial item in the page JSON -- cannot "
                         "fill the Editorial & Opinion slot")
    _news_cap = max(1, _max_stories - 1)
    excess_items = ordered[_news_cap:]
    news_items = ordered[:_news_cap]
    dropped_story = excess_items[0] if excess_items else None
    if excess_items:
        log(f"page exceeds {_max_stories}-story ceiling: "
            f"{len(excess_items)} lowest-ranked item(s) held as "
            "replacement pool head")
    report["editorial"] = {
        "decision": (f"{len(news_items)} news + 1 editorial = "
                     f"{len(news_items) + 1} stories "
                     f"(target {_target_stories}, range "
                     f"{_min_stories}-{_max_stories})"),
        "why": ("2026-12-19 expansion (Rudro): target 30 total "
                "stories, up to 50 when material supports, floor "
                "12, never padded. Page selection quality is "
                "unchanged; the converter keeps every page news "
                "item and appends the editorial story."),
        "dropped_news_item": (
            {"id": dropped_story["id"],
             "headline": dropped_story["headline"],
             "reason": "above the hard story ceiling"}
            if dropped_story else None),
        "editorial_headline": ed.get("headline"),
        "editorial_source": ed.get("source"),
    }

    # --- decontaminate facts: a quote that appears in 2+ kept stories'
    # facts is sidebar/related-link boilerplate, not story content (the
    # 15 Nov run carries the "Islami Bank seeks Tk6,000cr..." headline
    # as a "fact" inside the jute/COP31 and other TBS stories). Drop
    # those facts, and <20-char fragment quotes ("cop 31 / Jute"), from
    # every derived field. Logged in the report.
    def _qnorm(q):
        return norm(q)
    quote_owners = {}
    # Whole pool, not just the page: replacement stories carried
    # the same footer sentence into 4 stories (R4 cross-story
    # duplicate, 2026-12-19 '১০২টি কাজী নজরুল ইসলাম রয়েছে।').
    _pool_items = list(ordered) + [
        _it for _id, _it in items_by_id.items()
        if _id != "_qa" and isinstance(_it, dict)]
    for _it in _pool_items:
        for _f in _it.get("facts_en", []) or []:
            _q = _qnorm(_f.get("quote", ""))
            if _q:
                quote_owners.setdefault(_q, set()).add(_it["id"])
    shared = {_q for _q, _owners in quote_owners.items() if len(_owners) >= 2}
    def _is_phone_fact(_f):
        # Footer contact contamination ('Phone : 09617171194, Fax
        # ...') extracted as a fact in many stories; it poisoned
        # BN summaries and dropped whole stories (2026-12-19).
        _v = re.sub(r"\D", "", clean(_f.get("value", "")))
        _q = clean(_f.get("quote", ""))
        return (len(_v) >= 10 and _v.startswith("0")) or \
            bool(re.match(r"(?i)(phone|fax|hotline|contact)\b", _q))
    for _it in ordered:
        kept_facts, removed = [], []
        for _f in _it.get("facts_en", []) or []:
            _q = clean(_f.get("quote", ""))
            if number_context.fragment(_q, _f.get("value")):
                removed.append(("partial-amount", _q[:70]))
                continue
            if _is_phone_fact(_f):
                removed.append(("phone-footer", _q[:70]))
                continue
            if _qnorm(_q) in shared:
                removed.append(("shared-quote", _q[:70]))
                continue
            if len(_q) < 20:
                removed.append(("fragment-quote", _q[:70]))
                continue
            kept_facts.append(_f)
        if removed:
            report["notes"].append(
                f"{_it['id']}: dropped {len(removed)} contaminated fact(s) "
                f"from all derived fields: {removed}")
            log(f"{_it['id']}: dropped {len(removed)} contaminated fact(s)")
        _it["facts_en"] = kept_facts

    # --- build stories -------------------------------------------------
    # A story whose headline cannot be honestly rendered in both
    # languages (an uncovered Bengali headline — 2026-12-17 a1568
    # before its lexicon entry, Edition 34 class) must not crash
    # the whole edition: drop that story loudly (log + report
    # note, never silent), pull a replacement in, and let the gate
    # judge the resulting story count. Any other ValueError still
    # crashes — it signals a defect, not an uncovered headline.
    # Replacement pool (2026-12-18 repair): the ceiling-dropped page
    # item first, then the page balance's deferred keep items in
    # rank order — the old pool held only the ceiling-dropped item,
    # so six headline drops on 2026-12-18 left a 9-story edition
    # while 48 deferred keep items sat unused. A BN one-liner with
    # no Bengali verb is the same uncovered-template class and
    # drops-and-replaces too (it crashed the 2026-12-18 fallback).
    stories_en, stories_bn, story_notes = [], {}, {}
    ca_of = {}
    kept_news_items = []  # parallel to stories_en[:-1] (news only)
    _page_ids = {it["id"] for it in ordered}
    _deduped_ids = {d.get("id") for d in
                    page.get("cross_language_deduped", []) or []}
    # ADR-0008: page-level quarantine/duplicate ids must never re-enter
    # through the replacement pool.
    for _group in page.get("dedupe_quarantine", []) or []:
        _deduped_ids.update(_group.get("ids", []) or [])
    _deduped_ids.update(d.get("id") for d in
                        page.get("dedupe_duplicates", []) or [])
    _deferred_ids = (page.get("balance", {}) or {}).get(
        "deferred_ids", []) or []
    # Content-gate results per keep item (2026-12-19): a deferred
    # item that FAILED the content check is never pulled in as a
    # replacement -- it must not bypass the check the page story
    # it replaces had to pass. Old runs without item_results keep
    # the previous behaviour (no record = no disqualification).
    _cg_results = {}
    try:
        _cg_doc = load_json(run_dir / f"content-gate-{date_str}.json")
        _cg_results = _cg_doc.get("item_results") or {}
    except Exception:
        _cg_results = {}
    def _cg_ok(_iid):
        return _cg_results.get(_iid) is not False
    _replacement = [it for it in excess_items if _cg_ok(it["id"])]
    for _rid in _deferred_ids:
        _rit = items_by_id.get(_rid)
        if (_rit is not None and _rid not in _page_ids
                and _rid not in _deduped_ids and _cg_ok(_rid)):
            _replacement.append(_rit)
    if not _replacement and items_by_id:
        # No balance record: every non-page keep item, best first.
        _extra = [it for _id, it in items_by_id.items()
                  if _id != "_qa" and _id not in _page_ids
                  and _id not in _deduped_ids and _cg_ok(_id)]
        _extra.sort(key=lambda it: -(it.get("total_score") or 0))
        _replacement.extend(_extra)
    # Same fact decontamination for replacement candidates.
    for _it in _replacement:
        _kept = []
        for _f in _it.get("facts_en", []) or []:
            _q = clean(_f.get("quote", ""))
            if _is_phone_fact(_f) or _qnorm(_q) in shared or \
                    len(_q) < 20:
                continue
            if number_context.fragment(_q, _f.get("value")):
                continue
            _kept.append(_f)
        _it["facts_en"] = _kept
    # Buildable-first replacement order (stable within each class,
    # so rank order still decides among buildable candidates).
    _replacement.sort(key=lambda it: 0 if bn_headline_buildable(it) else 1)
    # Master Architect dedupe + conflicting-figure quarantine
    # (ADR-0008), enforcement point: page items and the replacement
    # pool are analysed together, so a quarantined story can never
    # publish alone and a duplicate replacement can never re-enter.
    # Quarantined groups are logged with both figures and sources;
    # the next replacement story fills the slot. Rollback:
    # NIRJAS_DEDUPE_QUARANTINE=0.
    try:
        from master_architect import (analyse_duplicates,
                                      dedupe_enabled, quarantined_ids)
        if dedupe_enabled():
            _analysis = analyse_duplicates(
                list(news_items) + list(_replacement))
            _q_ids = quarantined_ids(_analysis)
            _dup_ids = {d["id"] for d in _analysis["duplicates"]}
            for _group in _analysis["quarantine"]:
                report["notes"].append(
                    "QUARANTINE (conflicting figures, excluded from "
                    f"edition): {_group['ids']} figures="
                    f"{_group['figures']} sources={_group['sources']}")
                log(f"quarantine: {_group['ids']} "
                    f"figures={_group['figures']}")
            for _dup in _analysis["duplicates"]:
                report["notes"].append(
                    f"{_dup['id']}: DROPPED at convert — TF-IDF "
                    f"duplicate of {_dup['duplicate_of']} "
                    f"(cosine {_dup['cosine']}, "
                    f"headline {_dup['headline']!r})")
                log(f"{_dup['id']}: duplicate of "
                    f"{_dup['duplicate_of']} (cosine {_dup['cosine']})")
            if _q_ids or _dup_ids:
                _news_target_n = len(news_items)
                news_items = [it for it in news_items
                              if it["id"] not in _q_ids
                              and it["id"] not in _dup_ids]
                _replacement = [it for it in _replacement
                                if it["id"] not in _q_ids
                                and it["id"] not in _dup_ids]
                # Replacement from pool: freed slots refill in rank
                # order (honest shortfall if the pool runs dry).
                while len(news_items) < _news_target_n and _replacement:
                    _fill = _replacement.pop(0)
                    news_items.append(_fill)
                    report["notes"].append(
                        f"{_fill['id']}: pulled in as replacement "
                        f"story (quarantine/duplicate slot refill)")
                    log(f"{_fill['id']}: quarantine slot refill")
            report["dedupe_quarantine"] = _analysis["quarantine"]
            report["dedupe_duplicates"] = _analysis["duplicates"]
    except Exception as _exc:  # recorded; gate/fallback still guard
        report["notes"].append(
            f"dedupe quarantine analysis failed (non-fatal): {_exc}")
        log(f"dedupe quarantine failed (non-fatal): {_exc}")
    # URLs a replacement must not duplicate: the editorial and the
    # page news items still to build (the ceiling-dropped item is
    # itself the first replacement candidate, so its own URL must
    # not block it).
    _used_urls = {s.get("url") for it in news_items
                  for s in it.get("sources", []) or []}
    if ed.get("url"):
        _used_urls.add(ed["url"])

    def _droppable(exc):
        msg = str(exc)
        return ("Bengali headline has no English translation" in msg
                or "no Bengali headline can be built" in msg
                or "BN one_liner has no Bengali verb" in msg
                or "EN one_liner has no verb" in msg
                # Per-story content defects drop-and-replace; they
                # must never crash the whole edition (2026-12-19:
                # salad check killed the expanded convert).
                or "Bengali text carries English salad" in msg
                or "Bengali text carries untranslated English" in msg
                or "English text carries Bengali script" in msg
                # One-liner gist defects are per-story too
                # (2026-12-20: a2121's 52-word BN gist crashed the
                # expanded convert instead of drop-and-replace).
                or "one_liner is" in msg
                or "one_liner ends" in msg
                or "one_liner has" in msg
                or "one_liner contains" in msg
                or "story failed per-story quality check" in msg)

    # Duplicate-story guard (2026-12-19): replacement/promoted
    # items bypass page dedupe, so the same event entered 3x
    # (Trump veto CA04/CA08/CA16, BGB platoons CA20/CA29). A
    # candidate duplicating a kept story — headline content-word
    # overlap, or same topic + shared large fact value + a shared
    # headline word — is skipped for the next pool item.
    _dup_stop = {"the", "and", "for", "with", "from", "that",
                 "this", "over", "after", "before", "says", "said",
                 "will", "have", "has", "are", "was", "were"}
    def _head_words(_it):
        return {w.lower() for w in re.findall(
            r"[A-Za-z]{4,}", _it.get("headline", ""))
            if w.lower() not in _dup_stop} | {
            w for w in re.findall(r"[\u0980-\u09FF]{3,}",
                                  _it.get("headline", ""))}
    def _fact_values(_it):
        return {re.sub(r"\D", "", clean(_f.get("value", "")))
                for _f in _it.get("facts_en", []) or []
                if clean(_f.get("value", ""))}
    def _is_duplicate(_cand):
        _cw = _head_words(_cand)
        _cv = _fact_values(_cand)
        try:
            from event_fingerprint import fingerprint as _fp
            _cand_fp = _fp(_cand, date=day_iso)
        except Exception:
            _cand_fp = None
        for _kept in kept_news_items:
            if _cand_fp is not None:
                try:
                    if _fp(_kept, date=day_iso) == _cand_fp:
                        return _kept["id"]
                except Exception:
                    pass
            _kw = _head_words(_kept)
            _inter = _cw & _kw
            if len(_inter) >= 3 and _cw and _kw and \
                    len(_inter) / min(len(_cw), len(_kw)) >= 0.6:
                return _kept["id"]
            if _cand.get("topic_primary") and \
                    _cand.get("topic_primary") == \
                    _kept.get("topic_primary") and _inter:
                _shared_vals = {v for v in _cv & _fact_values(_kept)
                                if v.isdigit() and int(v) >= 50}
                if _shared_vals:
                    return _kept["id"]
        return None

    # Cross-day repeat guard (P2, 2026-12-20): same event already
    # published in a prior edition (lookback 3 days) with no new
    # figures/development is dropped-and-replaced; meaningful
    # updates pass. Prior stories from editions_dir (live default;
    # scratch in proof). Fail-open: guard errors never block an
    # edition. Rollback: NIRJAS_P2_CROSS_DAY_GUARD=0.
    _prior_stories = []
    if os.environ.get("NIRJAS_P2_CROSS_DAY_GUARD", "1") != "0":
        try:
            from cross_day_guard import load_prior_stories as _lps
            _prior_stories = _lps(
                Path(editions_dir) if editions_dir else EDITIONS_DIR,
                before_date=day_iso, lookback_days=3)
            log(f"cross-day guard: {len(_prior_stories)} prior "
                f"stories loaded (lookback 3d)")
        except Exception as _exc:  # noqa: BLE001
            log(f"cross-day guard disabled (load error): {_exc}")
            _prior_stories = []

    def _is_stale_repeat(_cand):
        if not _prior_stories:
            return None
        try:
            from cross_day_guard import classify as _classify
            _label, _ev = _classify(
                _cand, _prior_stories, lookback_days=3,
                candidate_date=day_iso)
            if _label == "stale_repeat":
                return _ev
        except Exception:  # noqa: BLE001
            return None
        return None

    for item in news_items:
        ca = f"CA{len(stories_en) + 1:02d}"
        while True:
            _stale_ev = _is_stale_repeat(item)
            if _stale_ev:
                report["notes"].append(
                    f"{item['id']}: DROPPED at convert — cross-day "
                    f"stale repeat of {_stale_ev.get('prior_id')} "
                    f"({_stale_ev.get('prior_edition_date')}): "
                    f"{_stale_ev.get('reason')}")
                log(f"{item['id']}: dropped, cross-day stale repeat")
                item = None
                while _replacement:
                    _cand = _replacement.pop(0)
                    _curls = {s.get("url") for s in
                              _cand.get("sources", []) or []}
                    if _curls & _used_urls:
                        continue
                    if _is_duplicate(_cand) or \
                            _is_stale_repeat(_cand):
                        log(f"{_cand['id']}: replacement skipped "
                            f"(duplicate/stale repeat)")
                        continue
                    item = _cand
                    break
                if item is None:
                    break
                continue
            _dup_of = _is_duplicate(item)
            if _dup_of:
                report["notes"].append(
                    f"{item['id']}: DROPPED at convert — duplicate "
                    f"of kept story {_dup_of} "
                    f"(headline {item['headline'][:80]!r})")
                log(f"{item['id']}: dropped, duplicate of {_dup_of}")
                item = None
                while _replacement:
                    _cand = _replacement.pop(0)
                    _curls = {s.get("url") for s in
                              _cand.get("sources", []) or []}
                    if _curls & _used_urls:
                        continue
                    if _is_duplicate(_cand):
                        log(f"{_cand['id']}: replacement skipped "
                            f"(duplicate of kept story)")
                        continue
                    item = _cand
                    break
                if item is None:
                    break
                continue
            try:
                if not item.get("facts_en"):
                    raise ValueError("story failed per-story quality check: no intact facts")
                en, bn, notes = build_story_fields(
                    item, by_id.get(item["id"], {}), day_iso,
                    items_by_id)
                # bn_sense repair first (2026-12-19): delete flagged
                # template sentences / key_facts / recall cards;
                # only unrepairable stories (garbled headline,
                # emptied summary) fall through to drop-and-replace
                # in story_quality_problems. Advisory mode: no repair,
                # no drop -- report only at the gate.
                if bn_sense_gate.mode() == "hard":
                    try:
                        _ok, _acts = bn_sense_gate.repair_bn_story(
                            en, bn,
                            missing_numbers_fn=(
                                lambda e, b:
                                bn_summary_numbers_ok(e, b)),
                            story_id=ca)
                        for _a in _acts:
                            report["notes"].append(
                                f"{item['id']} ({ca}): bn_sense "
                                f"repair -- {_a}")
                            log(f"{item['id']} ({ca}): bn_sense "
                                f"repair -- {_a}")
                    except Exception as _exc:  # noqa: BLE001
                        log(f"{item['id']}: bn_sense repair error "
                            f"(story judged unrepaired; gate "
                            f"check 12 fail-closed): {_exc}")
                _problems = story_quality_problems(en, bn)
                if _problems:
                    raise ValueError(
                        "story failed per-story quality check: "
                        + "; ".join(_problems))
                break
            except ValueError as exc:
                if not _droppable(exc):
                    raise
                report["notes"].append(
                    f"{item['id']}: DROPPED at convert — {exc} "
                    f"(headline {item['headline'][:80]!r}); extend "
                    f"the sentence_composer lexicon to keep such a "
                    f"story")
                log(f"{item['id']}: dropped at convert ({exc})")
                item = None
                while _replacement:
                    _cand = _replacement.pop(0)
                    _curls = {s.get("url") for s in
                              _cand.get("sources", []) or []}
                    if _curls & _used_urls:
                        log(f"{_cand['id']}: replacement skipped "
                            f"(source URL already on the page)")
                        continue
                    if _is_stale_repeat(_cand):
                        log(f"{_cand['id']}: replacement skipped "
                            f"(cross-day stale repeat)")
                        continue
                    item = _cand
                    break
                if item is None:
                    break
                report["notes"].append(
                    f"{item['id']}: pulled in as replacement story "
                    f"({item['headline'][:80]!r})")
                log(f"{item['id']}: replacement story pulled in")
        if item is None:
            continue
        _used_urls.update(s.get("url") for s in
                          item.get("sources", []) or [])
        ca_of[item["id"]] = ca
        en["id"] = ca
        stories_en.append(en)
        stories_bn[ca] = bn
        story_notes[ca] = notes
        kept_news_items.append(item)
    ed_ca = f"CA{len(stories_en) + 1:02d}"
    ed_item = dict(ed)
    ed_art = next((a for a in articles if a.get("url") == ed.get("url")), None)
    if ed_art is not None:
        ed_item["_article_date"] = pub_date_iso(ed_art.get("published", "")) or day_iso
    else:
        ed_item["_article_date"] = day_iso
        report["notes"].append("editorial article not found in "
                               "articles file; editorial dates fall back "
                               "to the edition date")
    en_ed, bn_ed, ed_notes = build_editorial_story(ed_item, day_iso, ed_ca)
    stories_en.append(en_ed)
    stories_bn[ed_ca] = bn_ed
    story_notes[ed_ca] = ed_notes

    # --- bn_sense cross-story repair (2026-12-19) ---------------------
    # Per-story severe flags already dropped-and-replaced above.
    # What a single-story check cannot see is R4: an identical
    # Bengali summary sentence in 2+ stories (template stitching
    # across stories). Drop the LATER news story (never the
    # editorial, never below the story floor) and renumber CA ids
    # contiguously -- this runs before learning modules and MCQs,
    # so nothing downstream holds the old ids yet. Anything still
    # severe after this (e.g. editorial) is left for gate check 12
    # and the nirjas-run fallback tiers; convert never invents a
    # repair. Advisory mode: report only, drop nothing.
    try:
        for _round in range(10):
            _rep = bn_sense_gate.check_edition_dicts(
                {"stories": stories_en},
                {"stories": stories_bn})
            _cross = [f for f in _rep["severe"]
                      if f["rule"] == "R4-repeated-across-stories"]
            if not _cross:
                break
            if bn_sense_gate.mode() != "hard":
                log(f"bn_sense ADVISORY mode -- cross-story duplicate "
                    f"kept: {_cross[0]['quote'][:80]}")
                break
            _sids = _cross[0]["story"].split("+")
            _drop_ca = next(
                (s for s in reversed(_sids) if s != ed_ca), None)
            if _drop_ca is None or \
                    len(stories_en) - 1 < _min_stories:
                log(f"bn_sense cross-story duplicate cannot drop "
                    f"(story {_cross[0]['story']}, "
                    f"{len(stories_en)} stories, floor "
                    f"{_min_stories}) -- left for gate check 12")
                break
            _idx = next(i for i, s in enumerate(stories_en)
                        if s["id"] == _drop_ca)
            _dropped_item = kept_news_items.pop(_idx)
            stories_en.pop(_idx)
            report["notes"].append(
                f"{_dropped_item['id']} ({_drop_ca}): DROPPED at "
                f"convert -- bn_sense R4 identical Bengali summary "
                f"sentence across stories "
                f"{_cross[0]['story']}: {_cross[0]['quote'][:100]!r}")
            log(f"{_dropped_item['id']} ({_drop_ca}): dropped, "
                f"bn_sense cross-story duplicate")
            # Renumber contiguously (news first, editorial last).
            _new_bn, _new_notes, _new_ca_of = {}, {}, {}
            for _i, _en in enumerate(stories_en):
                _old = _en["id"]
                _new = f"CA{_i + 1:02d}"
                _en["id"] = _new
                _new_bn[_new] = stories_bn[_old]
                _new_notes[_new] = story_notes.get(_old, [])
                if _i < len(kept_news_items):
                    _new_ca_of[kept_news_items[_i]["id"]] = _new
                else:
                    ed_ca = _new
            stories_bn, story_notes, ca_of = \
                _new_bn, _new_notes, _new_ca_of
        _rep = bn_sense_gate.check_edition_dicts(
            {"stories": stories_en}, {"stories": stories_bn})
        report["bn_sense"] = {
            k: _rep[k] for k in ("stories_checked", "flag_count",
                                  "severe_count", "advisory_count",
                                  "flags_by_rule", "severe_by_story",
                                  "passed", "mode")}
        report["notes"].append(
            "bn_sense at convert (pre-learning-module): "
            + bn_sense_gate.describe(_rep))
        log("bn_sense at convert: " + bn_sense_gate.describe(_rep))
    except Exception as exc:  # noqa: BLE001 - gate re-checks fail-closed
        report["notes"].append(
            f"bn_sense checker error at convert (gate check 12 "
            f"will fail closed): {exc}")
        log(f"bn_sense checker error at convert: {exc}")

    # --- vocab: verbatim, except the phrase-example repair ------------
    words = vocab.get("words", [])
    phrases = vocab.get("phrases", [])
    revision = vocab.get("revision_words", [])
    # Stop here with the real reason instead of crashing later in
    # build_phrase_mcq with KeyError when the phrase pool cannot
    # fill 4 MCQ options (2026-11-20: 3 phrases -> KeyError 'C').
    # The self-checks below require exactly 20/10/5 anyway, so a
    # short vocab list can never convert successfully; this only
    # names the blocker plainly for the run report. It does NOT
    # lower the gate or invent phrases.
    if len(phrases) < N_PHRASES:
        raise SystemExit(
            f"only {len(phrases)} phrases -- need {N_PHRASES} "
            f"(Step 10 target 20/10/5); phrase bank exhausted, "
            f"convert stopped before building MCQs")
    if len(words) < N_VOCAB_MCQ:
        raise SystemExit(
            f"only {len(words)} words -- need {N_VOCAB_MCQ} for the "
            f"vocab MCQs; convert stopped before building MCQs")
    items_bodies = {it["id"]: it.get("body_text", "") for it in
                    items_by_id.values()
                    if isinstance(it, dict) and "id" in it}
    items_quotes = [q for it in items_by_id.values()
                    if isinstance(it, dict)
                    for q in ((f.get("quote") or "")
                              for f in it.get("facts", []) or [])
                    if q]
    for p in phrases:
        if not clean(p.get("Original example 2", "")):
            filled = ""
            if items_bodies:
                pre = re.compile(r"\b" + re.escape(p.get("Phrase", "").lower())
                                 + r"s?\b", re.IGNORECASE)
                # Promoted example ranking (ADR-0006): second
                # example only from usable-paragraph sentences
                # (headline/dateline lines never glue on); the raw
                # body split is the rollback behaviour.
                _rank = os.environ.get(
                    "NIRJAS_VOCAB_EXAMPLE_RANK", "1") != "0"
                for body in items_bodies.values():
                    if _rank:
                        try:
                            import step10_vocab as _s10
                            _sents = [sent for blk in
                                      (body or "").split("\n")
                                      if _s10._usable_para(
                                          blk, p.get(
                                              "Article headline", ""))
                                      for sent in _s10._sentences(blk)]
                        except Exception:
                            _sents = re.split(r"(?<=[.!?])\s+",
                                              body or "")
                    else:
                        _sents = re.split(r"(?<=[.!?])\s+", body or "")
                    for sent in _sents:
                        if pre.search(sent) and sent.strip() != clean(p.get("Original example 1", "")):
                            if _rank:
                                # Never fill ex2 with a severe
                                # example (overlong/glued/junk):
                                # a duplicated ex1 is the honest
                                # fallback, a 400-char dump is not.
                                try:
                                    import step10_vocab as _s10g
                                    if not _s10g._is_good_example(
                                            sent.strip()):
                                        continue
                                except Exception:
                                    pass
                            filled = sent.strip()
                            break
                    if filled:
                        break
                if not filled and _rank:
                    # Fact-quote sentences are authentic context too
                    # (split, never glued); body-only search left
                    # ex2 to be copied from ex1 (duplicate defect).
                    try:
                        import step10_vocab as _s10q
                        for _q in items_quotes:
                            for sent in _s10q._sentences(_q):
                                if pre.search(sent) and \
                                        _s10q._is_good_example(sent) \
                                        and sent.strip() != clean(
                                            p.get("Original example 1",
                                                  "")):
                                    filled = sent.strip()
                                    break
                            if filled:
                                break
                    except Exception:
                        pass
            if filled:
                p["Original example 2"] = filled
                report["repairs"].append(
                    f"phrase '{p.get('Phrase')}': empty Original example 2 "
                    f"filled from a body sentence (items file)")
            else:
                p["Original example 2"] = p.get("Original example 1", "")
                report["repairs"].append(
                    f"phrase '{p.get('Phrase')}': empty Original example 2 "
                    f"copied from Original example 1 (no second sentence "
                    f"exists in the v2 outputs; no items file for 15 Nov) "
                    f"-- the validator requires the complement word in "
                    f"both examples")
    log(f"vocab: {len(words)} words, {len(phrases)} phrases, "
        f"{len(revision)} revision (verbatim from v2)")

    # --- learning modules (v2) ----------------------------------------
    # Renovation 2026-11-26: the live daily path (run_v2_daily.py)
    # now passes --learning-modules, so every story gets
    # learning_module.py's 11-section module and the data file
    # declares renovation_format "learning-module-v2". Before that
    # change the flag was off by default and Editions 17-26 shipped
    # with no learning_module at all. The gate (publish_v2.py
    # check 15) validates the shape + answer traces.
    lm_notes = {}
    lm_gk_used = []
    if learning_modules:
        gk_entries = learning_module.load_gk_entries()
        if not learning_module.GK_PATH.exists():
            raise SystemExit(
                "learning modules requested but the GK knowledge file "
                f"is missing: {learning_module.GK_PATH} -- refusing to "
                "emit GK sections without their sourced entries")
        enrichment = learning_module.load_enrichment()
        base_ctx = {
            "questions": questions,
            "vocab_words": words,
            "enrichment": enrichment,
            "gk_entries": gk_entries,
            "page_items": kept_news_items,
            "articles": articles,
            "edition_stories": stories_en,
            "date": day_iso,
        }
        for i, item in enumerate(kept_news_items):
            ca = f"CA{i + 1:02d}"
            ctx = dict(base_ctx)
            ctx["ca_id"] = ca
            module, notes = learning_module.build_module(
                stories_en[i], stories_bn[ca], item, ctx)
            stories_en[i]["learning_module"] = module
            lm_notes[ca] = notes
            if any("GK entry '" in n for n in notes):
                lm_gk_used.append(ca)
        ed_ctx = dict(base_ctx)
        ed_ctx["ca_id"] = ed_ca
        ed_ctx["is_editorial"] = True
        module, notes = learning_module.build_module(
            stories_en[-1], stories_bn[ed_ca], ed_item, ed_ctx)
        stories_en[-1]["learning_module"] = module
        lm_notes[ed_ca] = notes
        log(f"learning modules: {len(stories_en)} stories, GK entry used on "
            f"{lm_gk_used or 'none'}; vocabulary matched "
            f"{sum(len(s.get('learning_module', {}).get('vocabulary', [])) for s in stories_en)} "
            f"edition words in total")

    # --- Concept Chains (Rudro 2026-11-27) ------------------------------
    # Opt-in ONLY, runs AFTER the learning modules are attached (it
    # reads story["learning_module"].topic_gk). Default OFF -- the
    # live 08:00 daily path never passes the flag, so unproven runs
    # convert exactly as before. When on, every story with a rich
    # enough topic_gk gets story["concept_chain"] (2-4 nodes +
    # quizzes, verified-only; thin stories get no chain, never a
    # made-up one). See engine-v2/concept_chains.py for the rules.
    if concept_chains_flag:
        if not learning_modules:
            raise SystemExit(
                "concept chains requested but --learning-modules was "
                "not passed: chains are built from learning_module "
                "topic_gk, so both flags are required together")
        edition_ctx = {"edition_date": day_iso, "stories": stories_en}
        attached, total = concept_chains.attach_concept_chains(
            edition_ctx, [edition_ctx])
        report["notes"].append(
            f"concept chains: {attached}/{total} stories got a chain "
            f"(curated COP31 chain included where present)")
        log(f"concept chains: {attached}/{total} stories")

    # --- MCQs ------------------------------------------------------------
    seed = int(date_str.replace("-", ""))
    rng = random.Random(seed)
    letters = (["A"] * 6 + ["B"] * 6 + ["C"] * 6 + ["D"] * 7)
    rng.shuffle(letters)
    mcqs = []
    # 1-10 Vocabulary (first 10 words, deterministic).
    word_pool = [{"key": w.get("Headword / phrase", ""),
                  "text": w.get("English definition", ""), "rec": w}
                 for w in words]
    used_option_texts = set()
    for i, w in enumerate(words[:N_VOCAB_MCQ]):
        distract = pick_distractors(w.get("English definition", ""), word_pool,
                                    used_option_texts)
        used_option_texts.add(norm(w.get("English definition", "")))
        for d in distract:
            used_option_texts.add(norm(d["text"]))
        src = best_source_story(w.get("Article headline", ""),
                                w.get("Original example", ""), kept_news_items)
        mcqs.append(build_vocab_mcq(
            i + 1, w, [d["rec"] for d in distract], letters[i],
            ca_of.get(src["id"], "CA01") if src else "CA01"))
    # 11-12 Phrases (first 2 phrases).
    phrase_pool = [{"key": p.get("Phrase", ""),
                    "text": p.get("English explanation", ""), "rec": p}
                   for p in phrases]
    for j, p in enumerate(phrases[:N_PHRASE_MCQ]):
        distract = pick_distractors(p.get("English explanation", ""), phrase_pool,
                                    used_option_texts)
        used_option_texts.add(norm(p.get("English explanation", "")))
        for d in distract:
            used_option_texts.add(norm(d["text"]))
        src = best_source_story(p.get("Article headline", ""),
                                p.get("Original example 1", ""), kept_news_items)
        mcqs.append(build_phrase_mcq(
            10 + j + 1, p, [d["rec"] for d in distract], letters[10 + j],
            ca_of.get(src["id"], "CA01") if src else "CA01"))
    # 13-25 Current Affairs.
    selected, dropped, per_story = select_ca_mcqs(kept_news_items, questions, articles)
    log(f"CA MCQ pool: {len(selected)} selected, {len(dropped)} dropped")
    for k, (sid, m) in enumerate(selected):
        mcqs.append(build_ca_mcq(12 + k + 1, ca_of[sid], m, letters[12 + k]))
    if len(selected) < N_CA_MCQ:
        raise SystemExit(f"only {len(selected)} usable CA MCQs -- need "
                         f"{N_CA_MCQ}; see dropped list in report")
    report["notes"].append(
        "Vocab/phrase MCQ sources are best-token-overlap page stories, "
        "not exact traces: v2 vocab words trace to the 60 final items, "
        "mostly non-page articles (0 of the first 10 words' article "
        "headlines match a page story exactly). The source field is "
        "therefore best-effort provenance to satisfy the validator's "
        "'source is a story id' rule; the MCQ itself tests the word, "
        "not the story.")
    letter_counts = {L: sum(1 for m in mcqs if m["correct"] == L) for L in "ABCD"}
    longest_n = sum(1 for m in mcqs if longest_letter(m) == m["correct"])
    longest_list = [m["no"] for m in mcqs if longest_letter(m) == m["correct"]]
    report["mcq"] = {
        "method": ("Vocabulary 1-10: first 10 vocab words, 'What does X "
                   "mean?', correct = English definition, distractors = "
                   "3 other words' definitions (longer-than-correct "
                   "preferred). Phrases 11-12: first 2 phrases, same "
                   "pattern with English explanations. Current Affairs "
                   "13-25: v2 MCQs filtered (HTML/quote-trace/shared-"
                   "quote/other-headline/dupes) then round-robin, one "
                   "per story in CA order. Correct letters: seeded "
                   f"shuffle (seed {seed}), target A6/B6/C6/D7."),
        "letters": letter_counts,
        "longest_correct": longest_n,
        "longest_correct_nos": longest_list,
        "ca_selected": [{"no": m["no"], "v2_id": m.get("_v2_id"),
                         "story": m["source"]} for m in mcqs[12:]],
        "ca_dropped": dropped,
        "ca_per_story": per_story,
        "vocab_sources": [{"no": m["no"], "source": m["source"]}
                          for m in mcqs[:12]],
    }
    log(f"MCQ letters {letter_counts}, longest-correct {longest_n}/25 "
        f"(nos {longest_list})")

    # --- sources ---------------------------------------------------------
    sources = []
    seen_urls = set()
    for i, s in enumerate(stories_en):
        src = s["sources"][0]
        url = src.get("url", "")
        if url in seen_urls:
            report["notes"].append(f"duplicate source URL skipped for "
                                   f"{s['id']}: {url}")
            continue
        seen_urls.add(url)
        sources.append({
            "Source ID": f"S{i + 1:02d}",
            "Publication / organisation": src.get("publication", ""),
            "Headline / report": s["headline"],
            "Publication date": s["article_date"],
            "Direct URL": url,
        })

    # --- assemble data file ----------------------------------------------
    counts = {"stories": len(stories_en), "words": len(words),
              "phrases": len(phrases), "mcqs": len(mcqs),
              "revision_words": len(revision)}
    coverage = coverage_label(day)
    data = {
        # Phase 4: versioned engine-app contract (CONTRACT.md).
        # The app reads shape v1; a breaking change bumps
        # CONTRACT_VERSION and must ship with an app update.
        "contract_version": 1,
        "edition_date": day_iso,
        "edition_day": day.strftime("%A"),
        "coverage": coverage,
        "status": "published",
        "counts": counts,
        "stories": stories_en,
        "words": words,
        "revision_words": revision,
        "phrases": phrases,
        "mcqs": [{k: v for k, v in m.items() if not k.startswith("_")}
                 for m in mcqs],
        "sources": sources,
        # Phase 4 (additive, optional — old app builds ignore it):
        # Bank 2026 practice questions (Analytical Skill from page
        # stories' own verified numbers + Banking Knowledge from
        # the curated base). Never part of the 25 recall MCQs.
        "bank2026": {
            "analytical_skill": questions.get("bank2026", []) or [],
            "banking_knowledge": questions.get("banking", []) or [],
        },
        "approved_by": "dry-run -- not approved",
        "approval_notes": ("Dry-run conversion of the v2 engine outputs for "
                           f"{day_iso}. NOT published, NOT approved under "
                           "Rudro's rule. Status is 'published' only "
                           "because the edition validators hard-code that "
                           "value; these files live in staging only "
                           "(runs/<date>/app-format/) and were never copied "
                           "to editions/."),
    }
    if learning_modules:
        # Learning-module v2 edition: the app renders the 11-section
        # module per story; the gate validates its shape (check 15).
        data["renovation_format"] = learning_module.RENOVATION_FORMAT
        data["renovation_date"] = day_iso
    # counts.sources is not a v1 counts key; index carries sources count.
    bn = {
        "edition_date": day_iso,
        "status": "published",
        "language": "bn",
        # Renovated-archive contract: the repo validator
        # (tools/validate_renovated_editions.py) requires this flag to
        # be exactly False -- English fallback is disabled for the BN
        # overlay. The live v1 editions already carry it.
        "english_fallback_allowed": False,
        "note": ("Bengali overlay rendered from the v2 engine's Bangla "
                 "fact lines (fact_lines) and sanitised v2 questions. "
                 "Figures, dates, names and money are rendered in "
                 "authentic Bengali: Bangla digits, Bangla month names, "
                 "Taka as টাকা/কোটি/লাখ, and Bengali transliterations of "
                 "proper nouns. Source publication names stay as in "
                 "English. English fallback is disabled for this overlay "
                 "(english_fallback_allowed is false)."),
        "stories": stories_bn,
        "mcqs": {str(m["no"]): m["_bn"] for m in mcqs},
    }
    # Optional advisory only. Use final story order after replacements,
    # and never promote a comparison to an attributed primary source.
    try:
        from study_brief import attach
        report["study_brief"] = attach(stories_en, kept_news_items, articles)
        log(f"study brief: {report['study_brief']}")
    except Exception as exc:
        for row in stories_en:
            row.pop("study_brief", None)
        report["notes"].append(f"Study brief unavailable: {type(exc).__name__}")

    # Reading context only. Do not count reference links as evidence.
    # (Merged from nirjas-engine 95b36e03, 2026-12-23: local tree did
    # not carry knowledge_links.py, so this fails soft locally and
    # attaches where the module exists.)
    try:
        from knowledge_links import attach as attach_knowledge
        report["knowledge_matches"] = attach_knowledge(stories_en, stories_bn)
        log(f"knowledge matches: {report['knowledge_matches']}")
    except Exception as exc:
        for row in stories_en:
            row.pop("knowledge_refs", None)
        report["notes"].append(f"Knowledge links unavailable: {type(exc).__name__}")

    # --- staging index: copy the live index, append the new entry ------
    live_index = load_json(Path(editions_dir) / "index.json"
                           if editions_dir else EDITIONS_DIR / "index.json")
    index = copy.deepcopy(live_index)
    index["editions"].append({
        "edition_date": day_iso,
        "file": f"data-{day_iso}.json",
        "status": "published",
        "review": ("DRY RUN (staging only -- not published, not approved): "
                   f"v2->app conversion of the {day.strftime('%d %b %Y')} v2 dry run. "
                   f"{counts['stories']} stories: "
                   f"{counts['stories'] - 1} news in page order + "
                   f"editorial {ed_ca}. "
                   "EN prose is rendered from facts_en quotes; BN from "
                   f"fact_lines. See conversion-report-{day_iso}.md."
                   + (" Learning modules (v2, 11 sections) attached to all "
                      f"{counts['stories']} stories; GK entry used on "
                      f"{', '.join(lm_gk_used) if lm_gk_used else 'no story'}."
                      if learning_modules else "")),
        "stories": counts["stories"],
        "words": counts["words"],
        "phrases": counts["phrases"],
        "mcqs": counts["mcqs"],
        "revision_words": counts["revision_words"],
        "sources": len(sources),
        "coverage": coverage,
    })

    # --- self-checks -------------------------------------------------------
    checks = []
    def check(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        log(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""))
    # Words: Rudro's 2026-12-10 standard -- fewer than 20 is fine,
    # never pad (gate publish_v2 accepts >= 10; 2026-12-16 run: 12).
    check("counts", _min_stories <= counts["stories"] <= _max_stories
          and 10 <= counts["words"] <= 20 and
          counts["phrases"] == 10 and counts["mcqs"] == 25 and
          counts["revision_words"] == 5,
          str(counts))
    check("mcq letters 5-8 each", all(5 <= v <= 8 for v in letter_counts.values()),
          str(letter_counts))
    check("no '[example]'",
          "[example]" not in json.dumps(data, ensure_ascii=False) and
          "[example]" not in json.dumps(bn, ensure_ascii=False))
    check("no 'rice, wheat,'",
          "rice, wheat," not in json.dumps(data, ensure_ascii=False))
    # word / phrase validator rules (validate_editions.py replicas).
    bad_words = [w.get("Headword / phrase") for w in words + revision
                 if (w.get("Headword / phrase") or "").strip().lower()
                 not in (w.get("Original example") or "").lower()]
    check("word examples contain headword", not bad_words, str(bad_words))
    bad_phrases = []
    for p in phrases:
        ph = p.get("Phrase", "")
        ws = [w for w in re.findall(r"[a-z']+", ph.lower()) if len(w) >= 3]
        for key in ("Original example 1", "Original example 2"):
            ex = (p.get(key) or "").lower()
            for w in ws[1:]:
                if w not in ex and w[:4] not in ex:
                    bad_phrases.append((ph, key, w))
    check("phrase examples contain complement", not bad_phrases, str(bad_phrases[:5]))
    # BN summary numbers preserved (check_data.py #4 replica).
    missing_nums = []
    for s in stories_en:
        bn_sum = stories_bn[s["id"]]["summary"]
        missing_nums += [(s["id"], t) for t in
                         bn_summary_numbers_ok(s["summary"], bn_sum)]
    check("BN summary numbers preserved", not missing_nums, str(missing_nums[:5]))
    # BN overlay: no validator violations (python replica of the Dart
    # detectors) in any scanned BN string.
    def _walk(node, path=""):
        if isinstance(node, str):
            yield path, node
        elif isinstance(node, dict):
            for k, v in node.items():
                yield from _walk(v, f"{path}.{k}" if path else str(k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from _walk(v, f"{path}[{i}]")
    bn_viol = []
    for path, val in _walk(bn):
        if path in ("note", "edition_date", "language"):
            continue
        # image_url is a publisher URL, not Bengali prose: its Latin
        # digits (e.g. /2026/11/17/ in a TBS image path) are not a
        # hygiene violation. The gate validates it separately as a
        # URL (check 15); the prose scan must not see it.
        if path.endswith(".image_url"):
            continue
        for kind, match in bn_violations(val):
            bn_viol.append((path, kind, match))
    check("BN overlay: no Bangla violations (python replica)",
          not bn_viol, str(bn_viol[:5]))
    # BN key_fact 'original' rule (validate_editions.py).
    bad_orig = []
    for sid, bs in stories_bn.items():
        for kf in bs.get("key_facts", []):
            o = kf.get("original") or ""
            if (re.search(r"[0-9]", o) or "Tk" in o or
                    re.search(r"\b(?:January|February|March|April|May|June|"
                              r"July|August|September|October|November|"
                              r"December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|"
                              r"Sept|Oct|Nov|Dec)\b", o)):
                bad_orig.append((sid, o[:60]))
    check("BN key_fact originals clean", not bad_orig, str(bad_orig[:3]))
    # Story ids / MCQ sources / dup URLs.
    check("story ids CA01..CA%02d" % len(stories_en),
          [s["id"] for s in stories_en]
          == [f"CA{i + 1:02d}" for i in range(len(stories_en))])
    sids = {s["id"] for s in stories_en}
    check("MCQ sources are story ids",
          all(m["source"] in sids for m in mcqs))
    urls = [x.get("Direct URL") for x in sources]
    check("no dup top-level source URLs", len(urls) == len(set(urls)))
    check("BN story ids == EN", set(stories_bn) == sids)
    check("BN MCQ numbers == EN 1..25",
          set(bn["mcqs"]) == {str(m["no"]) for m in mcqs})
    # ADR-0009: why_it_matters/exam_facts may be '' (omitted
    # duplicate section); headline/summary/figures stay required.
    check("BN story fields non-empty",
          all(bool(bs.get(k)) for bs in stories_bn.values()
              for k in ("headline", "summary", "figures")),
          "all stories carry headline/summary/figures "
          "(why/exam_facts omitted when duplicate)")
    # Renovated-archive standard (repo validator
    # tools/validate_renovated_editions.py): exactly 2 EN + 2 BN
    # short Q&A per story, BN english_fallback_allowed False. The
    # converter enforces this at build time; this self-check fails
    # the conversion (exit 1) if a story ever yields fewer than 2
    # usable Q&A, instead of letting the gate auto-publish a file
    # the repo validator then fails (run #17 lesson, 2026-11-17).
    _qa_ok = (lambda n: n <= 2) if dupsec.dedupe_enabled() \
        else (lambda n: n == 2)
    check("renovated standard: exam_qa per story "
          "(<=2 distinct, ADR-0009; exactly 2 on rollback)",
          all(_qa_ok(len(s.get("exam_qa", []))) for s in stories_en),
          str([(s["id"], len(s.get("exam_qa", []))) for s in stories_en
               if not _qa_ok(len(s.get("exam_qa", [])))]))
    check("renovated standard: BN exam_qa per story (<=2 distinct)",
          all(_qa_ok(len(bs.get("exam_qa", [])))
              for bs in stories_bn.values()),
          str([(sid, len(bs.get("exam_qa", [])))
               for sid, bs in stories_bn.items()
               if not _qa_ok(len(bs.get("exam_qa", [])))]))
    check("renovated standard: BN english_fallback_allowed is False",
          bn.get("english_fallback_allowed") is False)
    # Gist completeness, not a word cap (2026-11-26 'এক লাইনে' fix):
    # the old <=20-word check is what forced the '…' truncation.
    # build_story_fields / build_editorial_story already raise on a bad
    # gist, so reaching here with a violation means a path bypassed
    # them -- list every offender instead of failing silently.
    _ol_bad = []
    for s in stories_en:
        try:
            # allow_bn mirrors the derivation rule, keyed on the story's
            # own EN summary (Bengali for Bengali-source stories) --
            # never on the one_liner itself, so a Bengali leak into an
            # English-source story's EN one_liner still fails here.
            validate_one_liner(s["one_liner"], "en", s["id"],
                               allow_bn=_bn_dominant(s.get("summary", "")))
        except ValueError as _e:
            _ol_bad.append(str(_e))
    for sid, bs in stories_bn.items():
        try:
            validate_one_liner(bs["one_liner"], "bn", sid)
        except ValueError as _e:
            _ol_bad.append(str(_e))
    check("one_liners are complete gist sentences (EN+BN)",
          not _ol_bad, str(_ol_bad[:5]))
    check("key_facts 1-4 per story",
          all(1 <= len(s["key_facts"]) <= 4 for s in stories_en))
    check("EN summaries <= 90 words",
          all(len(s["summary"].split()) <= 90 for s in stories_en),
          str([(s["id"], len(s["summary"].split())) for s in stories_en
               if len(s["summary"].split()) > 90]))
    check("every story has >=1 http source",
          all(s["sources"] and str(s["sources"][0].get("url", "")).startswith("http")
              for s in stories_en))
    # Story banner image (Phase 0, ws5): the key is always present,
    # a string, "" or a valid http(s) URL — never null, never a
    # local path, never a data: URI, never a downloaded file.
    def _img_ok(v):
        return (isinstance(v, str)
                and (v == "" or v.startswith(("http://", "https://"))))
    bad_img = [(s["id"], s.get("image_url")) for s in stories_en
               if not _img_ok(s.get("image_url"))]
    bad_img += [(sid, bs.get("image_url")) for sid, bs in stories_bn.items()
                if not _img_ok(bs.get("image_url"))]
    check("every story carries image_url ('' or http(s) URL, never null/local/data:)",
          not bad_img, str(bad_img))
    # Learning-module v2 shape (opt-in only): the same validator the
    # gate runs (publish_v2.py check 15) — 11 keys in order, 4 MCQs
    # with traced answers + explanations, no unmarked empty GK.
    if learning_modules:
        lm_problems = []
        edition_headwords = [w.get("Headword / phrase", "")
                             for w in words]
        for s in stories_en:
            probs = learning_module.validate_module(
                s.get("learning_module"), s, edition_headwords,
                is_editorial=(s["id"] == ed_ca),
                bn_story=stories_bn.get(s["id"]))
            lm_problems += [f"{s['id']}: {p}" for p in probs]
        check("learning_module v2 shape (11 keys, 4 MCQs, traced "
              "answers, no unmarked empty GK)",
              not lm_problems, str(lm_problems[:5]))
    report["self_checks"] = checks
    report["notes"].extend(
        f"{ca}: {'; '.join(n for n in story_notes[ca])}" for ca in story_notes
        if story_notes[ca])
    if learning_modules:
        report["notes"].append(
            "learning-module v2: GK entry used on "
            f"{', '.join(lm_gk_used) if lm_gk_used else 'no story'}; "
            "every other story carries the per-section marker for "
            "topic_gk/institutions/extra_knowledge (no GK entry in "
            "rules/gk_knowledge.json for its topic — never guessed). "
            f"Vocabulary matched "
            f"{sum(len(s.get('learning_module', {}).get('vocabulary', [])) for s in stories_en)} "
            f"edition Step 10 words in total across {len(stories_en)} stories (most "
            "stories match 0 by headline — the list is left short, "
            "never padded). Written-prep analytical questions are the "
            "Step 8 analytical where one exists for the story, else a "
            "generic template question whose outline is the story's "
            "own facts.")
        report["notes"].extend(
            f"{ca} [learning-module]: {'; '.join(ns)}"
            for ca, ns in sorted(lm_notes.items()) if ns)
    report["empty_fields"] = [
        {"field": "key_people (EN + BN, all stories)",
         "why": "v2 carries no key_people anywhere (no Step 4/5/6 field, "
                "no items-file field). Left empty; neither validator "
                "requires it."},
        {"field": "Synonyms / Antonyms / Word family / Collocations / IPA / "
                  "Bangla phonetic on today's 20 words",
         "why": "v2 Step 10 enriches only words that appeared in an "
                "earlier v1 edition; none of today's 20 words (or 10 "
                "phrases) ever appeared as a v1 headword (checked: 305 "
                "v1 headwords, 0 overlap). No honest source exists in "
                "the repo -- see 'unmeetable'."},
        {"field": "EN why_it_matters (all stories)",
         "why": "v2's why_important line is Bangla ([পটভূমি] ...), so "
                "there is no English why-line to carry. EN why is a "
                "templated frame around the first verified fact quote "
                "(no new facts). BN why uses the real Bangla line where "
                "it exists (score-3 items)."},
        {"field": "EN summary/detail/exam_facts for Bangla-article stories",
         "why": "facts_en for Bangla articles is untranslated Bangla "
                "(render_facts_en did not translate the a784 article). "
                "The 15 Nov page's only Bangla-article story is a784, "
                "kept as CA07, so its EN summary/detail/exam_facts ARE "
                "Bangla text in the staged file. Validators pass (the BN "
                "overlay covers those EN fields, so they are not scanned "
                "as Bengali text), but an English-mode user sees Bangla "
                "for CA07. Its BN overlay is correct Bangla. The gap "
                "belongs in render_facts_en (Step 4), not the converter."},
    ]
    report["unmeetable"] = [
        {"requirement": "check_data.py #7/#8: synonym pool >= 15/20, "
                        "antonym pool >= 10/20, collocation field >= 15/20, "
                        "synonym/antonym distractor pools >= 4",
         "why": "Today's 20 v2 words carry no synonyms/antonyms/"
                "collocations (see empty_fields). The converter cannot "
                "invent them, and no synonym source exists in the repo "
                "(vocab bank has Bangla meaning + English definition "
                "only). check_data.py WILL fail on #7/#8 for this edition. "
                "Fix belongs in Step 10 (a synonym/antonym source) or in "
                "the bank -- not in the converter."},
        {"requirement": "publish.py checklist #13 (every summary AND "
                        "figures carry a digit) and #16 (exam_facts adds "
                        ">= 5 new tokens) for the editorial story CA15",
         "why": "The editorial slot is one summary sentence with no "
                "numbers and no further facts. Its figures fall back to "
                "the publication date (has a digit) but its summary "
                "cannot honestly carry a digit, and its exam_facts "
                "cannot add new facts beyond the one sentence. The two "
                "required validators do not have these checks."},
        {"requirement": "BN key_fact labels in Bangla (15 Nov run only)",
         "why": "No Bangla structured facts were persisted for 15 Nov "
                "(no items file). BN labels are sanitised English 'what' "
                "text. From the next run, run_v2.py persists items-"
                "<date>.json and the converter can use Bangla fact text."},
    ]
    report["mapping"] = [
        ["edition_date", "run date (page date)"],
        ["edition_day", "weekday derived from the date"],
        ["coverage", "v1 formula, copied: previous day 07:47 Dhaka -> date 07:47 Dhaka"],
        ["counts", "len() of each list; sources = deduped story sources"],
        ["story.id", "CA01.. in at_a_glance (ranked) order; editorial last"],
        ["story.headline", "v2 page headline, verbatim"],
        ["story.image_url", "v2 page item image_url (Step 1 og:image, the URL only, never downloaded); '' when the article has none; editorial always '' (editorial articles are never fetched)"],
        ["story.category", "v2 topic_primary mapped to the 7 fixed v1 categories (ENV->Bangladesh, SCI->Technology, SPORT/PEOPLE->Bangladesh if headline names Bangladesh else World)"],
        ["story.event_date / article_date", "articles file 'published' parsed to ISO; fallback edition date"],
        ["story.summary (EN)", "first 2 facts_en QUOTES (verbatim article sentences) whose numbers survive into the BN summary; <=90 words"],
        ["story.why_it_matters (EN)", "templated frame around the first verified quote (v2 why line is Bangla, no English source)"],
        ["story.exam_facts (EN)", "remaining facts_en quotes (3rd-5th)"],
        ["story.exam_relevance", "fixed template per v2 topic (no facts)"],
        ["story.key_people", "EMPTY -- v2 has no key_people anywhere"],
        ["story.figures (EN)", "value+unit per fact, else first number in the quote; fallback publication date"],
        ["story.sources", "v2 page item sources (name+url), headline = story headline"],
        ["story.one_liner (EN)", "first fact quote as a complete gist sentence (never truncated; validated -- see gist_sentence/validate_one_liner); Bengali-source stories reuse the Bengali gist (no English sentence exists in the run data for them)"],
        ["story.key_facts (EN)", "facts_en: label = 'what' (<=12 words), value = value+unit or fact date or first number, original = supporting sentence with matching number"],
        ["story.what_happened (EN)", "one bullet per facts_en quote"],
        ["story.exam_qa (EN)", "filtered v2 Q&A for the story (HTML dropped, why-QA excluded, exactly 2 -- renovated-archive standard)"],
        ["story.recall_cards (EN)", "first 2 facts with values: value blanked in its quote; editorial: 2 mechanical cards (main argument + publication) from the summary sentence + source — learning_module.editorial_recall_cards"],
        ["story.learning_module (opt-in --learning-modules only)",
         "11-section v2 module (learning_module.py): hero/news_summary/verified_facts from the story's own facts; topic_gk/institutions/extra_knowledge from rules/gk_knowledge.json (sourced entries) or the per-section marker; mcq_practice 4/story (usable Step 8 MCQs first, then synthesised from the story's own facts; editorial: 4 mechanical MCQs from the edition file itself); written_prep from the Step 8 analytical where one exists, else a templated question with the story's own facts as outline; vocabulary = matched edition Step 10 words only (headline or source URL); revision from the story's own Q&A/recall cards; deep_prep from the GK entry or a category-templated title list"],
        ["renovation_format / renovation_date (opt-in only)",
         "\"learning-module-v2\" + the edition date, when --learning-modules was passed"],
        ["story.keywords", "headline content words (len>=4, stopwords removed, max 5)"],
        ["story.detail (EN)", "all facts_en quotes joined"],
        ["BN story.headline", "v2 headline, bn_sanitised (digits/months/Tk) -- NOT translated"],
        ["BN story.one_liner", "tiered gist (bn_gist_for_story): a real Bengali sentence when one exists (first fact line, else a Bengali quote), else a telegraphic digest of the first fact line (topic + key number + date, untranslated English dropped, no verb); always validated -- fact-line fragments and lowercase-English salad RAISE instead of publishing; see gist_sentence/validate_one_liner"],
        ["BN story.summary / exam_facts", "v2 fact_lines joined"],
        ["BN story.why_it_matters", "score-3: real [পটভূমি] line minus marker; else 'মনে রাখার তথ্য: <first fact line>'"],
        ["BN story.figures", "bn_sanitised EN figures"],
        ["BN story.key_facts", "label/value = bn_sanitised EN key_fact; original = Bangla fact line"],
        ["BN story.what_happened", "v2 fact_lines"],
        ["BN story.exam_qa", "sanitised v2 Q&A incl. the Bangla why-QA as one of exactly 2 (renovated-archive standard)"],
        ["BN english_fallback_allowed", "False -- renovated-archive contract, repo validator requires it"],
        ["BN story.recall_cards", "first 2 fact lines: first Bangla number blanked; editorial: 2 mechanical cards (মূল বক্তব্য + প্রকাশনা)"],
        ["BN story.detail", "focus_paragraph (score-3) sanitised, else fact_lines joined"],
        ["words / phrases / revision_words", "verbatim from vocab-<date>.json (phrase ex2 repaired when empty -- see repairs)"],
        ["mcqs 1-10 Vocabulary", "generated from vocab: 'What does X mean?', correct = English definition, distractors = 3 other definitions (longer preferred)"],
        ["mcqs 11-12 Phrases", "generated from phrases: 'What does the phrase X mean?', correct = English explanation, distractors = 3 other explanations"],
        ["mcqs 13-25 Current Affairs", "v2 MCQs filtered + round-robin one per story (see mcq section)"],
        ["mcq.explanation (EN)", "CA: 'Correct answer: <key>. Source: <source quote, <=300 chars>'; vocab/phrase: definition + verbatim example"],
        ["mcq BN overlay", "CA: sanitised stem/options/why_wrong[key]; vocab/phrase: Bangla question + Bangla meanings as options"],
        ["sources[]", "one per story: S01.., publication, headline, article_date, URL"],
        ["index entry", "live index.json copied, entry appended (counts from the converted edition, DRY RUN review text)"],
    ]
    report["bn"] = {
        "headline": "v2 headline as-is, bn_sanitised only (digits->Bangla, months->Bangla, Tk->টাকা, hyphen-suffix fixed). NOT translated: an English headline stays English in the BN overlay.",
        "exam_qa_recall": "BN exam_qa/recall_cards are derived from the v2 Bangla fact lines and the (mixed-language) v2 Q&A, sanitised. English words remain where v2 has no Bangla text; the validators only forbid Latin digits, English months, Tk and hyphen-suffixes, which the sanitiser removes.",
        "consequence": "In Bengali mode the user sees genuine Bangla for summary/exam_facts/figures/what_happened/detail, but exam_qa answers and key_fact labels may still read English where v2 never produced Bangla text. The items file (next run) narrows this to key_fact labels only.",
    }

    # --- UI Directions stats (opt-in only) ---------------------------
    # --emit-timeline-map-stats (default OFF): measure what the Living
    # Timeline / Knowledge Map / connection-prompt features can feed on
    # in this edition, and record it in the conversion report. The
    # converter does NOT build timelines or maps -- those are written by
    # the renovation/enrichment steps -- it only counts them, so this
    # cannot change any story content or gate outcome.
    if emit_timeline_map_stats:
        per_story = [timeline_map_stats(s) for s in data["stories"]]
        report["timeline_map_stats"] = {
            "per_story": per_story,
            "totals": {
                "stories": len(per_story),
                "multi_event_timelines": sum(
                    1 for r in per_story if r["timeline_depth"] >= 3),
                "anchor_only_timelines": sum(
                    1 for r in per_story if r["timeline_depth"] <= 1),
                "stories_with_map": sum(
                    1 for r in per_story
                    if r["knowledge_map_branches"] >= 5),
                "connection_prompts": sum(
                    r["connection_prompts"] for r in per_story),
            },
        }
        log("timeline/map stats: "
            f"{report['timeline_map_stats']['totals']}")

    # --- write staging files ----------------------------------------------
    staging_dir.mkdir(parents=True, exist_ok=True)
    save_json(staging_dir / f"data-{day_iso}.json", data)
    save_json(staging_dir / f"bn-{day_iso}.json", bn)
    save_json(staging_dir / f"index-{day_iso}.json", index)
    save_json(staging_dir / f"conversion-report-{day_iso}.json", report)
    md = render_report_md(report, data, stories_en, story_notes)
    (staging_dir / f"conversion-report-{day_iso}.md").write_text(
        md, encoding="utf-8")
    log(f"wrote {staging_dir}/data-{day_iso}.json, bn-{day_iso}.json, "
        f"index-{day_iso}.json, conversion-report-{day_iso}.json/.md")
    failed = [c for c in checks if not c["ok"]]
    log(f"self-checks: {len(checks) - len(failed)}/{len(checks)} passed"
        + (f"; FAILING: {[c['check'] for c in failed]}" if failed else ""))
    return report, data, bn, index


def render_report_md(report, data, stories_en, story_notes):
    lines = [f"# Conversion report — v2 -> app, {report['date']}",
             "",
             "Staging only. Nothing published, synced or switched live.",
             "",
             "## Editorial decision",
             "",
             f"- **{report['editorial']['decision']}**",
             f"- Why: {report['editorial']['why']}",
             ("- Dropped news item: "
              f"{report['editorial']['dropped_news_item']['id']} — "
              f"“{report['editorial']['dropped_news_item']['headline']}” "
              f"({report['editorial']['dropped_news_item']['reason']})."
              if report['editorial'].get('dropped_news_item')
              else "- Dropped news item: none (every page news item carried)."),
             f"- Editorial carried as {data['stories'][-1]['id']}: "
             f"“{report['editorial']['editorial_headline']}” "
             f"({report['editorial']['editorial_source']}).",
             "",
             "## MCQ selection",
             "",
             f"- Letters: {report['mcq']['letters']} (target A6/B6/C6/D7, "
             f"seeded shuffle).",
             f"- Longest-correct: {report['mcq']['longest_correct']}/25 "
             f"(MCQs {report['mcq']['longest_correct_nos']}).",
             f"- Current Affairs: {len(report['mcq']['ca_selected'])} selected, "
             f"{len(report['mcq']['ca_dropped'])} dropped by the filters.",
             "- Dropped CA MCQs:",
             ]
    for d in report["mcq"]["ca_dropped"]:
        lines.append(f"  - {d['id']} ({d['story']}): {d['reason']}")
    lines += ["",
              "## EN summary rendering — examples (rendered from facts_en quotes)",
              ""]
    for s in stories_en[:3]:
        lines.append(f"### {s['id']}: {s['headline']}")
        lines.append("")
        lines.append(f"Summary: {s['summary']}")
        lines.append("")
        lines.append(f"Exam facts: {s['exam_facts'][:400]}")
        lines.append("")
    # UI Directions stats section (only when --emit-timeline-map-stats
    # was passed; absent otherwise, so existing reports are unchanged).
    if "timeline_map_stats" in report:
        t = report["timeline_map_stats"]["totals"]
        lines += ["## Timeline / knowledge-map feed (UI Directions)",
                  "",
                  f"- Stories: {t['stories']}; multi-event timelines "
                  f"(3+ events): {t['multi_event_timelines']}; "
                  f"anchor-only: {t['anchor_only_timelines']}.",
                  f"- Stories with a 5+ branch knowledge map: "
                  f"{t['stories_with_map']}.",
                  f"- Connection prompts: {t['connection_prompts']}.",
                  ""]
        for r in report["timeline_map_stats"]["per_story"]:
            lines.append(
                f"- {r['id']}: timeline {r['timeline_depth']} events "
                f"({r['timeline_events_with_why']} with why_bn), map "
                f"{r['knowledge_map_branches']} nodes / "
                f"{r['knowledge_map_edges']} edges, prompts "
                f"{r['connection_prompts']}.")
        lines += [""]
    lines += ["## Fields left empty",
              ""]
    for e in report["empty_fields"]:
        lines.append(f"- **{e['field']}** — {e['why']}")
    lines += ["",
              "## Repairs made by the converter",
              ""]
    for r in report["repairs"]:
        lines.append(f"- {r}")
    if not report["repairs"]:
        lines.append("- (none)")
    lines += ["",
              "## What the converter CANNOT meet honestly",
              ""]
    for u in report["unmeetable"]:
        lines.append(f"- **{u['requirement']}** — {u['why']}")
    lines += ["",
              "## Self-checks",
              ""]
    for c in report["self_checks"]:
        lines.append(f"- {'PASS' if c['ok'] else 'FAIL'} {c['check']}"
                     + (f" — {c['detail']}" if c['detail'] else ""))
    lines += ["",
              "## Per-story notes",
              ""]
    for ca in sorted(story_notes):
        if story_notes[ca]:
            lines.append(f"- {ca}: {'; '.join(story_notes[ca])}")
    lines += ["",
              "## Mapping table (v1 field <- v2 source)",
              ""]
    for row in report["mapping"]:
        lines.append(f"- **{row[0]}** <- {row[1]}")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Convert a v2 run to app-format edition files (staging only).")
    ap.add_argument("--date", required=True, help="edition date YYYY-MM-DD")
    ap.add_argument("--run-dir", default="",
                    help="v2 run dir (default runs/<date>)")
    ap.add_argument("--staging", default="",
                    help="staging dir (default runs/<date>/app-format)")
    ap.add_argument("--learning-modules", action="store_true",
                    help="opt-in ONLY: attach the 11-section learning_module "
                         "(v2) to every story and set renovation_format "
                         "'learning-module-v2'. Default OFF -- the live "
                         "daily path never passes this flag.")
    ap.add_argument("--editions-dir", default="",
                    help="editions dir holding the live index.json "
                         "(default <root>/editions); a scratch copy for "
                         "replay / proof runs")
    ap.add_argument("--concept-chains", action="store_true",
                    help="opt-in ONLY: attach a concept_chain (2-4 nodes + "
                         "quizzes, verified-only) to every story with a "
                         "rich enough topic_gk. Requires --learning-modules "
                         "(chains are built from it). Default OFF -- the "
                         "live 08:00 daily path never passes this flag.")
    ap.add_argument("--emit-timeline-map-stats", action="store_true",
                    help="opt-in ONLY (UI Directions, 2026-11-26): emit "
                         "timeline depth + knowledge-map branch counts + "
                         "connection-prompt counts per story into the "
                         "conversion report (report['timeline_map_stats']). "
                         "Measurement only -- it counts fields the "
                         "renovation/enrichment steps wrote and changes no "
                         "story content. Default OFF; the live 08:00 daily "
                         "path never passes it.")
    args = ap.parse_args(argv)
    run_dir = Path(args.run_dir) if args.run_dir else HERE / "runs" / args.date
    staging = Path(args.staging) if args.staging else run_dir / "app-format"
    report, _data, _bn, _index = convert(
        args.date, run_dir, staging,
        learning_modules=args.learning_modules,
        emit_timeline_map_stats=args.emit_timeline_map_stats,
        concept_chains_flag=args.concept_chains,
        editions_dir=args.editions_dir or None)
    failed = [c for c in report["self_checks"] if not c["ok"]]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
