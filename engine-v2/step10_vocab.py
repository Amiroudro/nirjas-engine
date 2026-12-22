#!/usr/bin/env python3
"""Step 10 — vocabulary (engine v2).

Deterministic extraction from the kept articles' fact lists.
NO LLM, no paid APIs, stdlib only.

Method
------
A curated, editable word/phrase bank lives in rules/vocab_bank.json
(each entry carries a Bengali meaning and an English definition).
Step 10 selects from the bank ONLY the words/phrases that occur
verbatim in a kept article (fact quote first, else a sentence of the
article body). Every selected item therefore traces to an article
sentence, which is used as its example. Words/phrases are enriched
from rules/enrichment.json FIRST (curated IPA, Bangla phonetic,
synonyms, antonyms, word family, collocations — checked against the
Free Dictionary API and Datamuse), falling back to an earlier
edition's record via load_v1_enrichment().

A headword used in a recent edition is not selected again
(load_previous_headwords): the 17 Nov edition repeated
"postpone" from 13 Nov, which the repo validator flagged.
Reuse is allowed only >= WORD_REUSE_DAYS after the last use;
phrases never repeat (see WORD_REUSE_DAYS).

Revision words come from the previous editions' word lists: the most
recent v2 dry-run vocab file if one exists, else the v1 editions dir.
The first 5 words not already in today's 20 are copied verbatim.

Output matches the v1 app contract exactly (see
editions/data-2026-11-14.json): 20 words + 10 phrases + 5 revision
words, with the same field names the app reads.
"""
import json
import re
import sys
from datetime import date as _date, timedelta
from pathlib import Path

from common import CUT_SUBSTRINGS  # noqa: E402  (footer markers)

HERE = Path(__file__).resolve().parent
BANK_PATH = HERE / "rules" / "vocab_bank.json"
ENRICHMENT_PATH = HERE / "rules" / "enrichment.json"
TOP3000_PATH = HERE / "rules" / "top3000.txt"
EDITIONS_DIR = HERE.parent / "editions"

N_WORDS = 20
N_PHRASES = 10
N_REVISION = 5
# Rudro 2026-12-10: fewer than 20 words is fine — a short honest list beats
# a padded one. The gate floor is 10: below that the list is a stub.
MIN_WORDS = 10
# Word reuse window (2026-12-17): a headword may repeat only when
# its last use was at least this many days ago. The old
# never-repeat-ever rule exhausted the honest pool — 2026-12-17
# matched 194 bank words in the day's news but 185 had appeared in
# some earlier edition, leaving 9 (< MIN_WORDS) and failing the
# gate. The Dec 2026 words rebuild already settled on reuse only
# >=14 days apart; this makes Step 10 follow the same rule.
# Phrases keep never-repeat: their pool still yields 10 fresh
# phrases a day, and frequency-ranked phrase picks degrade to
# "prime minister" / "bangladesh bank" when old phrases return.
WORD_REUSE_DAYS = 14

# Difficulty order for word ranking (2026-12-10): Advanced first,
# then Intermediate, then Basic. Frequency-first systematically
# picked the commonest words in the news (close, direct, friendly),
# because common words occur in the most articles. An unknown or
# missing difficulty ranks last, never first.
_DIFF_RANK = {"Advanced": 0, "Intermediate": 1, "Basic": 2}


def load_top3000(path=TOP3000_PATH):
    """Oxford 3000 set (Rudro's gate, 2026-12-10).

    rules/top3000.txt is the official Oxford University Press list
    (The Oxford 3000 by CEFR level, Sep 2026 PDF), one headword
    per line, '#' comments skipped. Being in this set is NOT
    automatic death (that was the superseded 2026-12-10 rule): the
    gate demotes or kills a top3000 word by hard sense / zipf, and
    exam_hits always saves it. This loader only supplies the set;
    the decision lives in the gate file (load_gate).
    """
    out = set()
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            w = line.strip().lower()
            if w and not w.startswith("#"):
                out.add(w)
    except FileNotFoundError:
        return frozenset()
    return frozenset(out)


TOP1500_PATH = HERE / "rules" / "top1500.txt"
GATE_PATH = HERE / "rules" / "word-gate-2026-12-10.json"


def load_top1500(path=TOP1500_PATH):
    """wordfreq top 1500 English words by frequency (Rudro's gate).

    rules/top1500.txt is wordfreq 3.1.1 top_n_list('en', 1500).
    A lemma in this set is KILL unless exam_hits > 0 (the gate
    file's KEEP overrides this guard — past papers always win).
    """
    out = set()
    try:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            w = line.strip().lower()
            if w and not w.startswith("#"):
                out.add(w)
    except FileNotFoundError:
        return frozenset()
    return frozenset(out)


def load_gate(path=None):
    """Gate outcomes per word (Rudro's gate, 2026-12-10).

    rules/word-gate-2026-12-10.json maps each bank word to KEEP /
    DEMOTE / KILL with a reason. Returns (outcomes, demoted_killed)
    where demoted_killed is the set of words the picker must never
    take as a daily-20 headword. Missing file -> empty (the hard
    guards in build_vocab still apply to un-gated words). The path
    is resolved at call time so tests can point it elsewhere.
    """
    if path is None:
        path = GATE_PATH
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}, frozenset()
    outcomes = {}
    for rec in data.get("words", []) or []:
        w = str(rec.get("word", "")).strip().lower()
        o = str(rec.get("outcome", "")).strip().upper()
        if w and o in ("KEEP", "DEMOTE", "KILL"):
            outcomes[w] = o
    blocked = frozenset(w for w, o in outcomes.items()
                        if o in ("DEMOTE", "KILL"))
    return outcomes, blocked


# Family/root rule (Rudro, 2026-12-10): a word that is a form of an
# easier word dies. "Easier" is mechanical: the root is in the
# Oxford 3000. Only suffix-stripping is used (never prefix
# stripping: "enact" is not a form of "act", "suppress" is not a
# form of "press" — both survive). A root only kills when it is in
# the top3000 set, so over-generating candidates is safe.
#
# Suffix -> candidate roots ("" means strip only; "e" means strip
# and add a silent e; "ude"/"ent"/"ant"/"y" are the irregular
# pairs). Each rule is attested by a real kill:
#   progressive -> progress (-ive), inclusion -> include (-usion),
#   completion -> complete (-tion + e), delayed -> delay (-ed),
#   planned -> plan (doubled -ed), encouraging -> encourage
#   (-ing + e), stability -> stable (-ity + e).
_FAMILY_SUFFIXES = (
    ("isation", ("", "e")),
    ("ization", ("", "e")),
    ("ation", ("", "e")),
    ("ion", ("", "e")),
    ("sion", ("", "e")),
    ("usion", ("ude",)),
    ("ility", ("le",)),
    ("ing", ("", "e")),
    ("ied", ("y",)),
    ("ed", ("",)),
    ("ity", ("", "e")),
    ("ive", ("",)),
    ("ment", ("",)),
    ("ness", ("",)),
    ("ance", ("", "e", "ant")),
    ("ence", ("", "e", "ent")),
    ("able", ("",)),
    ("ible", ("",)),
    ("ful", ("",)),
    ("iful", ("y",)),
    ("less", ("",)),
    ("ous", ("", "e")),
    ("al", ("",)),
    ("ly", ("",)),
)
# Known false roots: the stripped form is a top3000 word but is
# NOT the word's derivation ("evening" is not a form of "even";
# "critical" = crucial, as in "critical juncture", is not a form
# of "critic" — Rudro's verified gate DEMOTEs it on hard sense,
# 2026-12-10; "ally" is not a form of "al", "early" is not a form
# of "ear" — the -ly strip catches fragments, 2026-12-10).
_FAMILY_EXCEPTIONS = {"evening", "critical", "ally", "early"}


def _root_candidates(word):
    """Candidate roots of `word` by suffix-stripping."""
    w = word.lower()
    out = set()
    for suffix, adds in _FAMILY_SUFFIXES:
        if not w.endswith(suffix) or len(w) <= len(suffix) + 1:
            continue
        stem = w[:-len(suffix)]
        for add in adds:
            cand = stem + add
            if cand and cand != w:
                out.add(cand)
    # Doubled consonant + ed: "planned" -> "plan", "stopped" -> "stop".
    if (w.endswith("ed") and len(w) > 4 and w[-3] == w[-4]
            and w[-3].isalpha()):
        out.add(w[:-3])
    return out


def _family_root(word, top3000):
    """The top3000 root that kills `word`, or None.

    Returns the root when stripping a derivational suffix leaves a
    word in the Oxford 3000 (an easier word the headword is a form
    of). Returns None when the word survives (no root in top3000,
    or the word is in the exceptions set).
    """
    w = word.lower()
    if w in _FAMILY_EXCEPTIONS:
        return None
    for cand in sorted(_root_candidates(w)):
        # A 1-2 letter "root" is a fragment, not a word ("ally" is
        # not a form of "al", "only" is not a form of "on").
        if len(cand) < 3:
            continue
        if cand in top3000:
            return cand
    return None

DEFAULT_BCS = ("BCS/Bank English vocabulary — common in newspaper "
               "reporting and exam passages.")
DEFAULT_USAGE = "News and formal writing"
DEFAULT_EXAM_VALUE = ("Common in BCS/Bank English and newspaper "
                      "vocabulary.")

WORD_KEYS = ["Headword / phrase", "IPA", "Bangla phonetic",
             "Part of speech / type", "Difficulty", "Bangla meaning",
             "English definition", "Synonyms", "Antonyms",
             "Word family / derivatives", "Collocations / patterns",
             "Original example", "Newspaper context note",
             "Source publication", "Article headline",
             "Publication date", "Direct source URL",
             "BCS / Bank relevance", "Priority"]
PHRASE_KEYS = ["Phrase", "Type", "Bangla meaning",
               "English explanation", "Usage / register",
               "Original example 1", "Original example 2",
               "Common collocations / grammar pattern",
               "Source publication", "Article headline",
               "Publication date", "Direct source URL", "Exam value"]


def load_bank(bank_path=BANK_PATH):
    """Return the vocab bank {"words": [...], "phrases": [...]}."""
    return json.loads(Path(bank_path).read_text(encoding="utf-8"))


def load_v1_enrichment(editions_dir=EDITIONS_DIR):
    """Map headword/phrase (lowercased) -> full v1 record, newest first.

    Used to fill IPA, phonetics, synonyms, antonyms, word family and
    collocations for words/phrases that appeared in an earlier edition.
    """
    words, phrases = {}, {}
    d = Path(editions_dir)
    if not d.is_dir():
        return words, phrases
    for f in sorted(d.glob("data-*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        for rec in data.get("words", []) or []:
            k = str(rec.get("Headword / phrase", "")).strip().lower()
            if k and k not in words:
                words[k] = rec
        for rec in data.get("phrases", []) or []:
            k = str(rec.get("Phrase", "")).strip().lower()
            if k and k not in phrases:
                phrases[k] = rec
    return words, phrases


def load_enrichment(enrichment_path=ENRICHMENT_PATH):
    """Curated enrichment {"words": {...}, "phrases": {...}}.

    Keys are lowercased headwords/phrases. Word entries carry
    ipa / bangla_phonetic / synonyms / antonyms / word_family /
    collocations (+ provenance); phrase entries carry collocations /
    usage / exam_value (+ provenance). Returns ({}, {}) when the
    file is absent, so the archive fallback still works.
    """
    p = Path(enrichment_path)
    if not p.is_file():
        return {}, {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}, {}
    words = {str(k).strip().lower(): v
             for k, v in (data.get("words", {}) or {}).items()}
    phrases = {str(k).strip().lower(): v
               for k, v in (data.get("phrases", {}) or {}).items()}
    return words, phrases


def load_previous_headwords(date, runs_dir=None,
                            editions_dir=EDITIONS_DIR):
    """Headwords/phrases used by editions strictly before `date`.

    Scans v2 dry-run vocab files (runs/<d>/vocab-<d>.json) and the v1
    editions dir (data-<d>.json). Returns (words, phrases) as sets of
    lowercased headwords. Used to dedupe: a headword never repeats
    within WORD_REUSE_DAYS of its last use (17 Nov repeated
    "postpone" from 13 Nov — 4 days apart; reuse >=14 days apart
    is the settled rule, see WORD_REUSE_DAYS). Phrases never
    repeat at all.
    """
    try:
        cutoff = (_date.fromisoformat(date)
                  - timedelta(days=WORD_REUSE_DAYS)).isoformat()
    except ValueError:
        cutoff = ""
    words, phrases = set(), set()

    def _collect(data, when):
        # Words only block reuse inside the window: an edition
        # dated on/before the cutoff is >= WORD_REUSE_DAYS before
        # `date`, so its words may honestly return.
        if when > cutoff:
            for rec in data.get("words", []) or []:
                k = str(rec.get("Headword / phrase", "")).strip().lower()
                if k:
                    words.add(k)
        for rec in data.get("phrases", []) or []:
            k = str(rec.get("Phrase", "")).strip().lower()
            if k:
                phrases.add(k)

    if runs_dir is not None:
        rd = Path(runs_dir)
        if rd.is_dir():
            for f in sorted(rd.glob("*/vocab-*.json")):
                m = re.search(r"vocab-(\d{4}-\d{2}-\d{2})\.json$",
                              f.name)
                if not m or m.group(1) >= date:
                    continue
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                except Exception:
                    continue
                _collect(data, m.group(1))
    d = Path(editions_dir)
    if d.is_dir():
        for f in sorted(d.glob("data-*.json")):
            m = re.search(r"data-(\d{4}-\d{2}-\d{2})\.json$", f.name)
            if not m or m.group(1) >= date:
                continue
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            _collect(data, m.group(1))
    return words, phrases


def _word_enrichment(w, curated_words, enr_words):
    """Merged enrichment for one word, app field names.

    Curated rules/enrichment.json wins; the v1 archive record fills
    any field the curated entry leaves empty.
    """
    arch = enr_words.get(w.lower(), {}) or {}
    cur = curated_words.get(w.lower(), {}) or {}
    return {
        "IPA": cur.get("ipa") or arch.get("IPA", ""),
        "Bangla phonetic": (cur.get("bangla_phonetic")
                            or arch.get("Bangla phonetic", "")),
        "Synonyms": cur.get("synonyms") or arch.get("Synonyms", ""),
        "Antonyms": cur.get("antonyms") or arch.get("Antonyms", ""),
        "Word family / derivatives": (cur.get("word_family")
                                      or arch.get(
                                          "Word family / derivatives", "")),
        "Collocations / patterns": (cur.get("collocations")
                                    or arch.get(
                                        "Collocations / patterns", "")),
        "BCS / Bank relevance": arch.get("BCS / Bank relevance",
                                         DEFAULT_BCS),
    }


def _phrase_enrichment(p, curated_phrases, enr_phrases):
    """Merged enrichment for one phrase, app field names.

    Curated rules/enrichment.json wins; the v1 archive record fills
    any field the curated entry leaves empty.
    """
    arch = enr_phrases.get(p.lower(), {}) or {}
    cur = curated_phrases.get(p.lower(), {}) or {}
    return {
        "Usage / register": (cur.get("usage")
                             or arch.get("Usage / register", "")
                             or DEFAULT_USAGE),
        "Common collocations / grammar pattern": (
            cur.get("collocations")
            or arch.get("Common collocations / grammar pattern", "")),
        "Exam value": (cur.get("exam_value")
                       or arch.get("Exam value", "")
                       or DEFAULT_EXAM_VALUE),
    }


def load_previous_words(date, runs_dir=None, editions_dir=EDITIONS_DIR,
                        limit=5):
    """Previous editions' word lists, newest edition first.

    Prefers v2 dry-run vocab files (runs/<date>/vocab-<date>.json),
    falls back to the v1 editions dir (data-<date>.json). Returns a
    flat list of v1-shaped word records, deduped by headword, newest
    occurrence kept. Only editions dated before `date` are used.

    Accumulates across editions until `limit` words (Phase 3 fix,
    replay 30 Nov): the old code returned after the FIRST non-empty
    vocab file, so when the newest previous edition was thin (29 Nov
    had exactly 1 word, "endure") revision came out SHORT (1 of 5)
    even though older editions had words to spare.
    """
    out, seen = [], set()
    # v2 dry-run vocab files first.
    # Phase 3 fix (found issue, Phase 2 notes): the old glob sorted by
    # PATH, so runs/_scratch-unit-fix/vocab-2026-11-15.json sorted
    # before every dated dir ("_" > digits) and revision words
    # silently always came from that stale 15 Nov scratch file (live
    # 30 Nov revision words decision/expect/data/factory/market are
    # from it). Only real edition dirs count now (YYYY-MM-DD, plus
    # YYYY-MM-DD-fallback), ordered by the vocab file's own date,
    # newest first.
    if runs_dir is not None:
        rd = Path(runs_dir)
        if rd.is_dir():
            cands = []
            for f in rd.glob("*/vocab-*.json"):
                if not re.match(r"^\d{4}-\d{2}-\d{2}(-fallback)?$",
                                f.parent.name):
                    continue
                m = re.search(r"vocab-(\d{4}-\d{2}-\d{2})\.json$", f.name)
                if not m or m.group(1) >= date:
                    continue
                cands.append((m.group(1), str(f), f))
            for _d, _s, f in sorted(cands, reverse=True):
                m = re.search(r"vocab-(\d{4}-\d{2}-\d{2})\.json$", f.name)
                try:
                    data = json.loads(f.read_text(encoding="utf-8"))
                except Exception:
                    continue
                for rec in data.get("words", []) or []:
                    k = str(rec.get("Headword / phrase", "")).strip().lower()
                    if k and k not in seen:
                        seen.add(k)
                        out.append(rec)
                if len(out) >= limit:
                    return out
    # v1 editions dir.
    d = Path(editions_dir)
    if d.is_dir():
        for f in sorted(d.glob("data-*.json"), reverse=True):
            m = re.search(r"data-(\d{4}-\d{2}-\d{2})\.json$", f.name)
            if not m or m.group(1) >= date:
                continue
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
            except Exception:
                continue
            for rec in data.get("words", []) or []:
                k = str(rec.get("Headword / phrase", "")).strip().lower()
                if k and k not in seen:
                    seen.add(k)
                    out.append(rec)
            if len(out) >= limit:
                return out
    return out


_SENT_SPLIT = re.compile(r"(?<!\.\.)([.!?][\"”'’)\]]?)\s+")


def _sentences(text):
    """Split article text into sentences (kept verbatim).

    The boundary is terminal punctuation, optionally followed by a
    closing quote/bracket, then whitespace. The (?<!\\.\\.) guard
    keeps "..." (ellipsis) from splitting a sentence (2026-12-10,
    Dec 10 'apathy': "Everyone who truly loves this country... must
    now throw off their apathy." stays one sentence). A plain
    lookbehind split cannot see the quote: a sentence ending
    'days." A ...' has a quote, not punctuation, before the space,
    so the split captures the punctuation+quote and rejoins it
    (2026-12-10, Dec 10 'inactive': the locker quote held two
    sentences and the example carried both).
    """
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    parts = _SENT_SPLIT.split(text)
    out, cur = [], ""
    for i, p in enumerate(parts):
        if i % 2 == 0:
            cur = p
        else:
            out.append((cur + p).strip())
            cur = ""
    if cur.strip():
        out.append(cur.strip())
    return [s for s in out if s]


def _usable_para(block, headline=""):
    """True when a body block is a usable paragraph (Rudro, 2026-12-10).

    A paragraph is usable only if it has >= 8 words, contains a real
    sentence (terminal punctuation), does not start with a chrome
    label (Home / Share / Read more / Copyright), is not the
    article's own headline repeated in the body, and carries no
    footer-list chrome. Headline blocks, datelines ("10 December,
    2026, 12:35 am" — 5 words), bylines and "most read" lists all
    fail one of these. Fact quotes are NOT paragraphs and are not
    passed through here (they are already-vetted fact sentences).
    """
    b = (block or "").strip()
    if len(b.split()) < 8:
        return False
    low = b.lower()
    if low.startswith(("home", "share", "read more", "copyright")):
        return False
    if headline and " ".join(b.split()).lower() == \
            " ".join(headline.split()).lower():
        return False
    if any(m in low for m in CUT_SUBSTRINGS):
        return False
    if any(m in low for m in _EXAMPLE_JUNK_MARKERS):
        return False
    # A "most read" list or a headline + dateline block is not a
    # body paragraph, even when it runs long (the sentence-level
    # _is_good_example rejects the same patterns sentence by
    # sentence; the paragraph check keeps them out of the pool
    # entirely). _TIMESTAMP_RE / _LIST_NUM_RE are defined below
    # with the example filter and resolved at call time.
    if _TIMESTAMP_RE.search(b):
        return False
    if _LIST_NUM_RE.search(b):
        return False
    # A real paragraph contains a real sentence.
    if not re.search(r"[.!?][\"”'’)\]]?(\s|$)", b):
        return False
    return True


def _item_text(item):
    """(search_text, quote_sentences, body_sentences) for one item.

    quote_sentences are the Step 5 fact quotes (preferred for
    examples); body_sentences are the article body split up —
    from USABLE paragraphs only (Rudro, 2026-12-10): a headline,
    dateline, byline or footer list is never an example source, so
    its sentences never reach _find_example. The search text still
    covers the whole body (matching is unchanged: a word may match
    anywhere, but its example must come from a usable paragraph).
    """
    quotes = []
    for f in item.get("facts", []) or []:
        q = (f.get("quote") or "").strip()
        if q:
            quotes.append(q)
    raw_body = item.get("body_text", "") or ""
    headline = item.get("headline", "") or ""
    usable = "\n".join(
        blk for blk in raw_body.split("\n")
        if _usable_para(blk, headline))
    body = _sentences(usable)
    search = " ".join([headline] + quotes + _sentences(raw_body))
    return search, quotes, body


def _word_re(word, pos=""):
    """Match a bank word with its ordinary inflections.

    News text rarely uses the base form: verbs appear as announced /
    announcing, nouns as ministers / policies. The headword shown to
    the learner stays the base form; the match tolerates the regular
    inflections only (irregular forms such as sought / children are
    simply not matched).
    """
    w = word.lower()
    if pos == "Verb":
        if w.endswith("e"):
            return re.compile(r"\b" + re.escape(w[:-1])
                              + r"(?:e|ed|es|ing)\b", re.IGNORECASE)
        if len(w) > 1 and w[-1] == "y" and w[-2] not in "aeiou":
            return re.compile(r"\b" + re.escape(w[:-1])
                              + r"(?:y|ies|ied|ying)\b", re.IGNORECASE)
        return re.compile(r"\b" + re.escape(w)
                          + r"(?:s|d|ed|ing)?\b", re.IGNORECASE)
    if pos == "Noun":
        if len(w) > 1 and w[-1] == "y" and w[-2] not in "aeiou":
            return re.compile(r"\b" + re.escape(w[:-1])
                              + r"(?:y|ies)\b", re.IGNORECASE)
        if w.endswith(("s", "x", "ch", "sh")):
            return re.compile(r"\b" + re.escape(w) + r"(?:es)?\b",
                              re.IGNORECASE)
        return re.compile(r"\b" + re.escape(w) + r"s?\b", re.IGNORECASE)
    return re.compile(r"\b" + re.escape(w) + r"\b", re.IGNORECASE)


def _phrase_re(phrase):
    """Match a bank phrase, tolerating a plural on its last word."""
    return re.compile(r"\b" + re.escape(phrase.lower()) + r"s?\b",
                      re.IGNORECASE)


def _find_example(word, word_re, quotes, body):
    """First GOOD sentence containing the word: fact quote, else body.

    Prefer a sentence containing the EXACT headword: the app validator
    requires the example to contain the headword as a substring, and
    an inflected form ("factories") does not contain it ("factory").
    Only if no sentence carries the exact form do we fall back to an
    inflected-form sentence — and build_vocab drops the word then,
    because the validator would reject it (2026-11-15).

    Every candidate must also pass _is_good_example: a footer dump
    or headline list containing the word is not an example
    (2026-12-10: festival/dispute/extraordinary). A word whose only
    sentences are junk is dropped, and the next-ranked word fills
    the slot.
    """
    exact = word.lower()
    # The exact-form check is a WHOLE-WORD match, not a substring:
    # a raw substring check matches the headword inside another word
    # ("ally" inside "eventually") and returns a sentence that never
    # uses the headword at all (2026-12-10, Dec 10 'ally').
    exact_re = re.compile(r"\b" + re.escape(exact) + r"\b",
                          re.IGNORECASE)
    # Fact quotes can hold two sentences; split them so the example
    # is the single sentence that uses the word, not the whole quote
    # (2026-12-10, Dec 10 'inactive': the quote's first sentence
    # never mentions the word). Splitting keeps each sentence
    # verbatim (a substring of a verbatim quote).
    quote_sents = [s for q in quotes for s in _sentences(q)]
    for q in quote_sents:
        if exact_re.search(q) and _is_good_example(q):
            return q
    for s in body:
        if exact_re.search(s) and _is_good_example(s):
            return s
    for q in quote_sents:
        if word_re.search(q) and _is_good_example(q):
            return q
    for s in body:
        if word_re.search(s) and _is_good_example(s):
            return s
    return ""


def _find_examples(phrase_re, quotes, body, n=2, split_quotes=False):
    """Up to n distinct GOOD sentences containing the phrase.

    Quotes first. Junk sentences (footer/headline lists) are skipped
    by the same _is_good_example check as _find_example.
    split_quotes (promoted 2026-12-21, ADR-0006): fact quotes are
    split into sentences like word examples already are, so a glued
    headline/dateline quote never becomes a phrase example.
    """
    if split_quotes:
        quotes = [sent for q in quotes for sent in _sentences(q)]
    found = []
    for q in quotes + body:
        if phrase_re.search(q) and _is_good_example(q) and q not in found:
            found.append(q)
            if len(found) == n:
                break
    return found


# Example-sentence junk (2026-12-10): bodies still carry site chrome
# the body cleaner misses — Scroll.in numbered "most read" headline
# lists, related-headline + timestamp blocks, and section
# sub-headlines glued to the next sentence. A "sentence" from one of
# those is not an example: it is several headlines, a bare headline,
# or a headline + the real sentence.
_TIMESTAMP_RE = re.compile(
    r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|"
    r"August|September|October|November|December),?\s+\d{4},?\s+"
    r"\d{1,2}:\d{2}\s*(?:am|pm)\b", re.IGNORECASE)
_LIST_NUM_RE = re.compile(
    r"(?:^|\s)(?:[1-9]|1\d|20)\s+(?=[A-Z])"
    r"(?!(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|"
    r"Aug|Sep|Sept|Oct|Nov|Dec)\b)")
_EXAMPLE_JUNK_MARKERS = (
    "rush hour:",  # Scroll.in list header, not in common.py
)
# Glued headline lists run long; the longest real Dec 9/10 example
# is 269 chars. A candidate over this is a list, not a sentence.
_MAX_EXAMPLE_LEN = 320
_VERB_WORDS = frozenset(
    "is are was were has have had will would can could shall should "
    "may might must do does did said says say told tell asked ask "
    "noted notes note warned warns added adds stated states claimed "
    "claims announced announces reported reports called calls wrote "
    "writes according".split())


def _has_verb(text):
    """Cheap verb test for a short clause: an explicit reporting /
    auxiliary verb, a past-tense -ed word, or a determiner + noun +
    -s verb ("The roadmap focuses"). Used only to tell a real clause
    ("The roadmap focuses on five areas") from a verbless headline
    fragment ("Beyond emissions reduction") before a colon."""
    for tok in re.findall(r"[A-Za-z]+", text):
        low = tok.lower()
        if low in _VERB_WORDS:
            return True
        if low.endswith("ed") and len(low) > 3:
            return True
    if re.search(r"\b(?:The|This|That|A|An|His|Her|Their|Its|Our)\s+"
                 r"[A-Za-z]+\s+[A-Za-z]+s\b", text):
        return True
    return False


def _is_good_example(sentence):
    """True when the sentence is a real article sentence usable as a
    word/phrase example. Rejects footer/headline-list junk
    (2026-12-10: festival/dispute/extraordinary/impose/integrity/
    critical). A rejected candidate is skipped, never shown."""
    s = (sentence or "").strip()
    if not s:
        return False
    # A sentence that starts with a lowercase letter is a fragment
    # (the tail of a sentence split at an ellipsis or abbreviation),
    # not a sentence: "must now throw off their apathy." is the
    # middle of a quote, not a standalone example (2026-12-10).
    # Skip leading quotes/brackets to find the first letter.
    first = re.search(r"[A-Za-z\u0980-\u09FF]", s)
    if first and first.group(0).islower():
        return False
    low = s.lower()
    # A real sentence ends with terminal punctuation (a bare headline
    # or a list tail does not).
    if not s.rstrip("\"”'’)]}").rstrip().endswith((".", "!", "?")):
        return False
    # Glued headline lists are long; real example sentences are not.
    if len(s) > _MAX_EXAMPLE_LEN:
        return False
    # Footer markers (common.py) and list headers never occur in a
    # real sentence.
    if any(m in low for m in CUT_SUBSTRINGS):
        return False
    if any(m in low for m in _EXAMPLE_JUNK_MARKERS):
        return False
    # A timestamp means a headline + dateline block glued to a
    # sentence ("...accountability 08 December, 2026, 07:55 pm The
    # chairman says...").
    if _TIMESTAMP_RE.search(s):
        return False
    # A standalone number before a capitalised word is a "most read"
    # list item ("...shows EC data 3 In a new book..."). Day numbers
    # before month names are dates, not list numbers; and a count
    # above 20 ("78 Ansar members") is a quantity, not a list item
    # (lists run to about 10).
    if _LIST_NUM_RE.search(s):
        return False
    # A sub-headline glued to the next sentence: a short verbless
    # fragment before a colon, followed by a capitalised fragment
    # ("Beyond emissions reduction: Addressing Bangladesh's
    # development challenges The recommendations come..."). A real
    # clause before the colon ("The roadmap focuses on five areas:
    # ...") has a verb and is kept.
    m = re.search(r":\s+([A-Z])", s)
    if m:
        prefix = s[:m.start()]
        if len(prefix) <= 60 and not _has_verb(prefix):
            return False
    return True


def build_vocab(items, date, runs_dir=None, editions_dir=EDITIONS_DIR,
                bank=None, previous_words=None, page_ids=None,
                exclude_words=None):
    """Build the vocabulary lists from kept (final) items.

    items: Step 5/6 final_items — each with facts[{quote}], body_text,
    headline, source, url, date. Returns {"date", "words", "phrases",
    "revision_words", "stats"} in the v1 app contract shape.

    page_ids (Phase 3, arrangement fix): the 15 page-story ids.
    A word/phrase is cited from a PAGE story whenever it occurs in
    one — the learning module's vocabulary section matches words to
    stories by headline/URL, so a word cited from a kept-but-unpaged
    story attaches to no story at all (live 30 Nov: 14 of 20 words
    cited non-page stories, and 12 of 15 stories showed an empty
    vocabulary section). Non-page hits are still the backfill when a
    word occurs in no page story, so the 20/10 counts are kept.

    exclude_words (2026-12-10, Rudro's word test): an optional set
    of lowercase headwords to skip during matching. A word that
    fails Rudro's test — a 10-year-old knows it, a form of an easy
    word, the sentence uses its boring meaning, the meaning in the
    sentence is unclear — is excluded here so the next-ranked word
    fills the slot, instead of hand-editing the built vocab (which
    would leave the word MCQs testing the wrong word). Exclusions
    are recorded with reasons in a rules/word-exclusions file.

    Rudro's gate (2026-12-10, replaces the earlier "in top3000 =
    dead" rule) is enforced here as well as in the bank:
      exam_hits > 0 -> KEEP (past papers always win);
      lemma in TOP_1500 -> KILL; lemma in TOP_3000 -> DEMOTE if
      hard_sense or zipf < 4.6, else KILL; else KEEP. DEMOTE =
      stays in the bank but is NOT a daily-20 headword; KILL =
      removed from the bank. The gate file (load_gate) carries the
      per-word outcomes; a word the gate file says KEEP is picked
      even if a hard guard would skip it. Words with no gate entry
      (e.g. added by a morning top-up before the gate runs) are
      guarded by the hard rules: top1500 -> skip, family root in
      top3000/top1500 -> skip. The family rule stands alongside
      the gate.
    """
    bank = bank or load_bank()
    # Phase 5 quality promotions (ADR-0006, 2026-12-21): each fix
    # behind its own flag, default ON, "=0" rolls that fix back to
    # incumbent behaviour.  Import is lazy (vocab_quality imports
    # this module) and failure-isolated: if it cannot load, the
    # incumbent build runs unchanged rather than missing an edition.
    _vq = None
    _qflags = {}
    try:
        import vocab_quality as _vq
        _qflags = {name: _vq.flag_enabled(name) for name in (
            "NIRJAS_VOCAB_EXAMPLE_RANK", "NIRJAS_VOCAB_PREREQ_ORDER",
            "NIRJAS_VOCAB_PHRASE_GUARD",
            "NIRJAS_VOCAB_REVISION_SPACED")}
    except Exception:
        _vq = None
        _qflags = {}
    _quality = {"flags": _qflags, "word_swaps": [],
                "word_dropped_severe": [], "phrase_quarantine": [],
                "phrase_below_bar_fills": [],
                "phrase_quarantine_relaxed": [],
                "phrase_selected": [], "revision_source": "incumbent",
                "prereq_unmet": {}}
    curated_words, curated_phrases = load_enrichment()
    enr_words, enr_phrases = load_v1_enrichment(editions_dir)
    prev_words, prev_phrases = load_previous_headwords(
        date, runs_dir=runs_dir, editions_dir=editions_dir)

    # Per-item text, computed once. Page items first (stable):
    # hits[0] is then a page story whenever the word occurs in one.
    page_ids = set(page_ids or [])
    ordered_items = sorted(
        items, key=lambda it: 0 if it.get("id") in page_ids else 1)
    per_item = []
    for it in ordered_items:
        search, quotes, body = _item_text(it)
        per_item.append((it, search, quotes, body))

    # ---- words -------------------------------------------------------
    # Rudro's gate (2026-12-10): the gate file decides; the hard
    # guards cover words with no gate entry. A KEEP outcome beats
    # every guard (past papers always win).
    _top1500 = load_top1500()
    _top3000 = load_top3000()
    _gate_outcomes, _gate_blocked = load_gate()
    # Power Word feeder (ADR-0008): syllabus-noun candidates from
    # story text re-rank gate-passing bank words. The gate above and
    # below is UNCHANGED (exam_hits>0 keep / TOP_1500 kill / TOP_3000
    # demote rules / family rule / reuse >=14d); the feeder invents
    # no meanings, so non-bank candidates can never be selected.
    # Rollback: NIRJAS_POWER_WORDS=0 (boost 0 = incumbent ranking).
    _power = {}
    _power_stats = {"candidates": 0, "gate_pass": 0, "picked": []}
    try:
        from master_architect import (power_word_candidates,
                                      power_words_enabled)
        if power_words_enabled():
            _exam_hits = {}
            try:
                _gate_doc = json.loads(
                    GATE_PATH.read_text(encoding="utf-8"))
                _exam_hits = {
                    str(r.get("word", "")).lower():
                    int(r.get("exam_hits") or 0)
                    for r in _gate_doc.get("words", []) or []}
            except (OSError, ValueError):
                _exam_hits = {}
            _cands = power_word_candidates(
                ordered_items,
                bank_words=[e["w"] for e in bank.get("words", [])],
                gate_outcomes=_gate_outcomes, exam_hits=_exam_hits,
                limit=200)
            _power_stats["candidates"] = len(_cands)
            _power_stats["gate_pass"] = sum(
                1 for c in _cands if c["gate_pass"])
            _power = {c["word"]: c for c in _cands if c["gate_pass"]}
    except Exception:
        _power = {}
    _easy_roots = _top1500 | _top3000
    excluded = {str(w).strip().lower()
                for w in (exclude_words or [])}
    gate_stats = {"gate_blocked": 0, "gate_top1500": 0,
                  "gate_family": 0}
    matched = []
    for entry in bank.get("words", []):
        w = entry["w"]
        wl = w.lower()
        if wl in excluded:
            continue
        if _gate_outcomes.get(wl) in ("DEMOTE", "KILL"):
            gate_stats["gate_blocked"] += 1
            continue
        if _gate_outcomes.get(wl) != "KEEP":
            if wl in _top1500:
                gate_stats["gate_top1500"] += 1
                continue
            if _family_root(wl, _easy_roots) is not None:
                gate_stats["gate_family"] += 1
                continue
        w_re = _word_re(w, entry.get("pos", ""))
        hits = []  # (item, example sentence)
        for it, search, quotes, body in per_item:
            if w_re.search(search):
                ex = _find_example(w, w_re, quotes, body)
                hits.append((it, ex))
        if not hits:
            continue
        # The app validator (and the converter's self-check) requires
        # the example to contain the headword as a substring. The
        # match regex tolerates inflections ("factories" matches
        # "factory"), so the first hit's example may only carry the
        # plural form — keep the first hit whose example contains the
        # exact headword, and drop the word entirely if no hit does
        # (2026-11-15: 'factory'/'company' failed the check on
        # plural-only examples). The next-ranked word fills the slot.
        hits = [(it, ex) for it, ex in hits
                if w.lower() in (ex or "").lower()]
        if not hits:
            continue
        # Rank: difficulty first (Advanced, then Intermediate, then
        # Basic — 2026-12-10), then in the most articles, then longer
        # word, then A-Z. Difficulty-first also enforces the floor:
        # when 12+ Advanced words matched (after dedupe), they occupy
        # the first 12+ slots, so the daily 20 always holds at least
        # 12 Advanced; and a Basic word is never picked while an
        # unused Intermediate/Advanced word matched, because Basics
        # sort last.
        # Power boost only with a usable example (>=8 real words,
        # exact headword already required above): a syllabus noun
        # whose only sentence is a stub never jumps the queue.
        _boost = 0.0
        _cand = _power.get(wl)
        if _cand and len((hits[0][1] or "").split()) >= 8:
            _boost = _cand["score"]
        matched.append((_DIFF_RANK.get(entry.get("diff", ""), 2),
                        -_boost, -len(hits), -len(w), w, entry, hits))
    matched.sort(key=lambda t: (t[0], t[1], t[2], t[3], t[4]))

    # Dedupe: a headword used within WORD_REUSE_DAYS never repeats
    # (prev_words is windowed in load_previous_headwords). Filter
    # BEFORE taking the top 20 so the next-ranked words fill the
    # slots (2026-11-18: 17 Nov repeated "postpone" from 13 Nov).
    deduped_words = [t for t in matched if t[4].lower() not in prev_words]

    # Power Word reserved slots (ADR-0008): up to 4 gate-passing
    # syllabus nouns (or exam_hits>0) with a usable >=8-word example
    # are prioritised ahead of the difficulty ranking — difficulty
    # labels alone buried constitution/legislation-class nouns under
    # 20 Advanced picks (Dec 17 replay: power_picked 0). The gate,
    # reuse window and example floor above are unchanged; remaining
    # slots fill in incumbent rank order. Flag off: _power is empty
    # and this is exactly the incumbent top-20.
    _power_slots = [t for t in deduped_words
                    if t[1] < 0 and _power.get(t[4].lower(), {}).get(
                        "syllabus_noun")
                    or (t[1] < 0 and _power.get(
                        t[4].lower(), {}).get("exam_hits", 0) > 0)]
    _power_slots.sort(key=lambda t: t[1])
    _power_slots = _power_slots[:4]
    _slot_words = {t[4].lower() for t in _power_slots}
    _picked = _power_slots + [t for t in deduped_words
                              if t[4].lower() not in _slot_words]
    def _word_record(t):
        (_diff_rank, _neg_boost, _neg_n, _neg_l, w, entry, hits) = t
        it, example = hits[0]
        enr = _word_enrichment(w, curated_words, enr_words)
        return {
            "Headword / phrase": w,
            "IPA": enr["IPA"],
            "Bangla phonetic": enr["Bangla phonetic"],
            "Part of speech / type": entry.get("pos", ""),
            "Difficulty": entry.get("diff", ""),
            "Bangla meaning": entry.get("bn", ""),
            "English definition": entry.get("def", ""),
            "Synonyms": enr["Synonyms"],
            "Antonyms": enr["Antonyms"],
            "Word family / derivatives": enr["Word family / derivatives"],
            "Collocations / patterns": enr["Collocations / patterns"],
            "Original example": example,
            "Newspaper context note": it.get("headline", ""),
            "Source publication": it.get("source", ""),
            "Article headline": it.get("headline", ""),
            "Publication date": it.get("date", ""),
            "Direct source URL": it.get("url", ""),
            "BCS / Bank relevance": enr["BCS / Bank relevance"],
            "Priority": "High" if len(hits) >= 2 else "Medium",
        }

    words = [_word_record(t) for t in _picked[:N_WORDS]]
    if _vq is not None and _qflags.get("NIRJAS_VOCAB_EXAMPLE_RANK"):
        # Example ranking (promoted): repair severe examples from
        # the day's article sentences; a word whose example stays
        # severe is swapped for the next-ranked candidate (count
        # preserved, no padding).  If the pool runs dry, a severe
        # word is dropped only while the list stays >= MIN_WORDS
        # (Rudro: fewer than 20 is fine, never pad).
        _spare = [t for t in _picked[N_WORDS:]
                  if t[4].lower() not in
                  {w["Headword / phrase"].lower() for w in words}]
        for _round in range(len(_spare) + N_WORDS + 1):
            _repaired = _vq.shadow_repair_vocab(
                {"words": words, "phrases": [], "revision_words": []},
                ordered_items)
            words = _repaired["words"]
            _severe = [w for w in words
                       if _vq.SEVERE_EXAMPLE & set(
                           _vq.example_defects(
                               w["Headword / phrase"],
                               w.get("Original example", ""),
                               w.get("Article headline", "")))]
            if not _severe:
                break
            _bad = _severe[0]
            _repl = None
            while _spare:
                # Swap-in must itself be clean after repair; taking
                # the next-ranked spare blindly cascades (each
                # severe spare swaps in the next, burning the pool
                # and dropping good words -- test_step10 fixture,
                # 2026-12-22). Severe spares are skipped, logged.
                _cand = _vq.shadow_repair_vocab(
                    {"words": [_word_record(_spare.pop(0))],
                     "phrases": [], "revision_words": []},
                    ordered_items)["words"][0]
                if _vq.SEVERE_EXAMPLE & set(_vq.example_defects(
                        _cand["Headword / phrase"],
                        _cand.get("Original example", ""),
                        _cand.get("Article headline", ""))):
                    _quality.setdefault(
                        "word_spare_severe_skipped", []).append(
                        _cand["Headword / phrase"])
                    continue
                _repl = _cand
                break
            if _repl is not None:
                _quality["word_swaps"].append({
                    "out": _bad["Headword / phrase"],
                    "in": _repl["Headword / phrase"],
                    "reason": "severe example irreparable"})
                words = [_repl if w is _bad else w for w in words]
            elif len(words) > MIN_WORDS:
                _quality["word_dropped_severe"].append(
                    _bad["Headword / phrase"])
                words = [w for w in words if w is not _bad]
            else:
                break

    # ---- phrases -----------------------------------------------------
    matched_ph = []
    for entry in bank.get("phrases", []):
        p = entry["p"]
        p_re = _phrase_re(p)
        hits = []  # (item, [example sentences])
        for it, search, quotes, body in per_item:
            if p_re.search(search):
                exs = _find_examples(
                    p_re, quotes, body, n=2,
                    split_quotes=bool(_vq is not None and (
                        _qflags.get("NIRJAS_VOCAB_PHRASE_GUARD")
                        or _qflags.get(
                            "NIRJAS_VOCAB_EXAMPLE_RANK"))))
                hits.append((it, exs))
        # A phrase with no usable example sentence is not
        # shippable (2026-12-17: 'import bill', 'civil service'
        # and 'home minister' matched search text but had empty
        # examples, failing convert's complement check). Keep
        # only hits whose first example carries the phrase's
        # complement words; drop the phrase if none does — the
        # next-ranked phrase fills the slot, never a blank pad.
        _comp = p.lower().split()[1:]
        hits = [(it, exs) for it, exs in hits if exs and all(
            w in exs[0].lower() or w[:4] in exs[0].lower()
            for w in _comp)]
        if not hits:
            continue
        matched_ph.append((-len(hits), -len(p), p, entry, hits))
    matched_ph.sort(key=lambda t: (t[0], t[1], t[2]))

    # Dedupe phrases the same way as words (see above).
    deduped_phrases = [t for t in matched_ph
                       if t[2].lower() not in prev_phrases]

    def _phrase_record(t):
        _neg_n, _neg_l, p, entry, hits = t
        it, exs = hits[0]
        enr = _phrase_enrichment(p, curated_phrases, enr_phrases)
        return {
            "Phrase": p,
            "Type": entry.get("type", ""),
            "Bangla meaning": entry.get("bn", ""),
            "English explanation": entry.get("explanation", ""),
            "Usage / register": enr["Usage / register"],
            "Original example 1": exs[0] if exs else "",
            "Original example 2": exs[1] if len(exs) > 1 else "",
            "Common collocations / grammar pattern":
                enr["Common collocations / grammar pattern"],
            "Source publication": it.get("source", ""),
            "Article headline": it.get("headline", ""),
            "Publication date": it.get("date", ""),
            "Direct source URL": it.get("url", ""),
            "Exam value": enr["Exam value"],
        }

    if _vq is not None and _qflags.get("NIRJAS_VOCAB_PHRASE_GUARD"):
        # Phrase rubric guard (Rudro-approved 2026-12-21): grade
        # every candidate on syllabus/exam relevance + authentic
        # context + collocation; proper-noun/event labels and the
        # curated low-value list are quarantined (logged, never
        # selected while any honest refill exists).  Below-bar
        # phrases fill only when the keep pool cannot reach 10, and
        # are logged as fills -- counts preserved, never padded
        # with a quarantined label unless the whole pool is < 10.
        _graded = []
        for _rank, t in enumerate(deduped_phrases):
            _neg_n, _neg_l, p, entry, hits = t
            enr = _phrase_enrichment(p, curated_phrases, enr_phrases)
            _examples = [ex for _it, exs in hits[:2] for ex in exs]
            _rubric = _vq.phrase_rubric(
                p, entry,
                {"collocations": enr[
                    "Common collocations / grammar pattern"],
                 "usage": enr["Usage / register"],
                 "exam_value": enr["Exam value"]},
                _examples,
                enr["Common collocations / grammar pattern"],
                hits=len(hits), headline=hits[0][0].get(
                    "headline", ""))
            _usable_ex = len({
                e.strip().lower() for e in _examples
                if e.strip() and not (
                    _vq.SEVERE_EXAMPLE & set(_vq.example_defects(
                        p, e, hits[0][0].get("headline", ""))))})
            _graded.append((_rubric, _rank, t, _usable_ex))
            if _rubric["tier"] == "quarantine":
                _quality["phrase_quarantine"].append({
                    "phrase": p, "score": _rubric["score"],
                    "reasons": _rubric["reasons"]})
        _tier_rank = {"keep": 0, "below_bar": 1, "quarantine": 2}
        # Authentic context preference: within a tier, a phrase
        # with two usable examples outranks a one-example phrase
        # (one-example phrases ship a duplicated ex2 at convert --
        # the validator requires the complement in both examples).
        _graded.sort(key=lambda g: (_tier_rank[g[0]["tier"]],
                                    -min(g[3], 2),
                                    -g[0]["score"], g[1]))
        _selected, _selected_names = [], []
        for _rubric, _rank, t, _usable_ex in _graded:
            if len(_selected) >= N_PHRASES:
                break
            if _rubric["tier"] == "quarantine" and \
                    len(_selected) + sum(
                        1 for g in _graded
                        if g[0]["tier"] != "quarantine"
                        and g[2][2].lower() not in _selected_names) \
                    >= N_PHRASES:
                continue
            _name = t[2].lower()
            if "PHRASE_OVERLAP" in _vq.phrase_defects(
                    t[2], [], other_phrases=_selected_names):
                continue
            _selected.append((_rubric, t))
            _selected_names.append(_name)
            if _rubric["tier"] == "below_bar":
                _quality["phrase_below_bar_fills"].append({
                    "phrase": t[2], "score": _rubric["score"],
                    "reasons": _rubric["reasons"]})
            elif _rubric["tier"] == "quarantine":
                _quality["phrase_quarantine_relaxed"].append(t[2])
        phrases = [_phrase_record(t) for _rubric, t in _selected]
        _quality["phrase_selected"] = [
            {"phrase": t[2], "score": _rubric["score"],
             "tier": _rubric["tier"],
             "components": _rubric["components"]}
            for _rubric, t in _selected]
        if _quality["phrase_quarantine"]:
            print("[step10] phrase quarantine: " + ", ".join(
                q["phrase"] for q in _quality["phrase_quarantine"]))
        # Severe-example refill: after example repair, a phrase
        # whose shipped example is still severe is swapped for the
        # next graded candidate (overlap re-checked).
        if _qflags.get("NIRJAS_VOCAB_EXAMPLE_RANK"):
            _spare_ph = [(r, t) for r, _rank, t, _u in _graded
                         if t[2].lower() not in _selected_names
                         and r["tier"] != "quarantine"]
            for _round in range(len(_spare_ph) + N_PHRASES + 1):
                phrases = _vq.shadow_repair_vocab(
                    {"words": [], "phrases": phrases,
                     "revision_words": []}, ordered_items)["phrases"]
                _bad_ph = [ph for ph in phrases
                           if any(
                               _vq.SEVERE_EXAMPLE & set(
                                   _vq.example_defects(
                                       ph["Phrase"],
                                       ph.get(key, ""),
                                       ph.get("Article headline",
                                              "")))
                               for key in ("Original example 1",
                                           "Original example 2")
                               if (ph.get(key, "") or "").strip())]
                if not _bad_ph or not _spare_ph:
                    break
                _bad = _bad_ph[0]
                _repl_rubric, _repl_t = _spare_ph.pop(0)
                _quality.setdefault("phrase_swaps", []).append({
                    "out": _bad["Phrase"], "in": _repl_t[2],
                    "reason": "severe example irreparable"})
                phrases = [_phrase_record(_repl_t) if ph is _bad
                           else ph for ph in phrases]
                _selected_names = [ph["Phrase"].lower()
                                   for ph in phrases]
    else:
        phrases = [_phrase_record(t)
                   for t in deduped_phrases[:N_PHRASES]]
        if _vq is not None and _qflags.get(
                "NIRJAS_VOCAB_EXAMPLE_RANK"):
            phrases = _vq.shadow_repair_vocab(
                {"words": [], "phrases": phrases,
                 "revision_words": []}, ordered_items)["phrases"]

    # ---- revision ----------------------------------------------------
    if previous_words is None:
        previous_words = load_previous_words(date, runs_dir=runs_dir,
                                            editions_dir=editions_dir)
    today = {w["Headword / phrase"].lower() for w in words}
    revision = []
    if _vq is not None and _qflags.get(
            "NIRJAS_VOCAB_REVISION_SPACED"):
        # Spaced revision (promoted): stratified ages 2/4/7/10/14
        # from PUBLISHED editions only (editions_dir data-*.json),
        # so an orphan word -- taught in a run file but replaced
        # before publication (Dec 18 'violation') -- is impossible
        # by construction.  Incumbent previous_words only tops up
        # when the published pool cannot field 5.
        _prev_editions = []
        _ed_dir = Path(editions_dir)
        if _ed_dir.is_dir():
            for _f in sorted(_ed_dir.glob("data-*.json")):
                _m = re.search(r"data-(\d{4}-\d{2}-\d{2})\.json$",
                               _f.name)
                if not _m or _m.group(1) >= date:
                    continue
                try:
                    _data = json.loads(
                        _f.read_text(encoding="utf-8"))
                except Exception:
                    continue
                _prev_editions.append({
                    "edition_date": _m.group(1),
                    "words": _data.get("words", []) or []})
        if _prev_editions:
            revision = _vq.shadow_revision(
                _prev_editions, date,
                [w["Headword / phrase"] for w in words],
                n=N_REVISION)
            if revision:
                _quality["revision_source"] = (
                    "spaced-published" if len(revision) >= N_REVISION
                    else "spaced-published+incumbent-topup")
    for rec in previous_words:
        if len(revision) >= N_REVISION:
            break
        k = str(rec.get("Headword / phrase", "")).strip().lower()
        if not k or k in today:
            continue
        if k in {r["Headword / phrase"].lower() for r in revision}:
            continue
        revision.append({k2: rec.get(k2, "") for k2 in WORD_KEYS})

    if _vq is not None and _qflags.get("NIRJAS_VOCAB_EXAMPLE_RANK") \
            and revision:
        revision = _vq.shadow_repair_vocab(
            {"words": [], "phrases": [], "revision_words": revision},
            ordered_items)["revision_words"]
    if _vq is not None and _qflags.get("NIRJAS_VOCAB_PREREQ_ORDER"):
        # Prerequisite ordering (promoted): easier family member
        # before its harder derivative within the day; never drops
        # a word, unmet prerequisites logged.
        _bank_words = [e["w"] for e in bank.get("words", [])]
        _taught = []
        _ed_dir = Path(editions_dir)
        if _ed_dir.is_dir():
            for _f in sorted(_ed_dir.glob("data-*.json")):
                _m = re.search(r"data-(\d{4}-\d{2}-\d{2})\.json$",
                               _f.name)
                if not _m or _m.group(1) >= date:
                    continue
                try:
                    _data = json.loads(
                        _f.read_text(encoding="utf-8"))
                except Exception:
                    continue
                _taught.extend(
                    w.get("Headword / phrase", "")
                    for w in _data.get("words", []) or [])
        words, _unmet = _vq.order_by_prerequisites(
            words, _bank_words, _taught)
        _quality["prereq_unmet"] = _unmet

    # How many words/phrases were cited from a page story (the
    # learning module can only attach those to a story).
    _page_hls = {it.get("headline", "") for it in items
                 if it.get("id") in page_ids}
    stats = {"bank_words": len(bank.get("words", [])),
             "bank_phrases": len(bank.get("phrases", [])),
             "excluded_words": sum(
                 1 for e in bank.get("words", [])
                 if e["w"].lower() in excluded),
             "gate_blocked": gate_stats["gate_blocked"],
             "gate_top1500": gate_stats["gate_top1500"],
             "gate_family": gate_stats["gate_family"],
             "matched_words": len(matched),
            "power_candidates": _power_stats["candidates"],
            "power_gate_pass": _power_stats["gate_pass"],
            "power_picked": [w["Headword / phrase"] for w in words
                             if w["Headword / phrase"].lower()
                             in _power],
             "matched_advanced": sum(
                 1 for t in matched if t[0] == 0),
             "matched_intermediate": sum(
                 1 for t in matched if t[0] == 1),
             "matched_basic": sum(
                 1 for t in matched if t[0] == 2),
             "advanced_picked": sum(
                 1 for w in words if w.get("Difficulty") == "Advanced"),
             "intermediate_picked": sum(
                 1 for w in words
                 if w.get("Difficulty") == "Intermediate"),
             "basic_picked": sum(
                 1 for w in words if w.get("Difficulty") == "Basic"),
             "matched_phrases": len(matched_ph),
             "words_from_page": sum(
                 1 for w in words
                 if w.get("Article headline", "") in _page_hls),
             "phrases_from_page": sum(
                 1 for ph in phrases
                 if ph.get("Article headline", "") in _page_hls),
             "deduped_words": len(matched) - len(deduped_words),
             "deduped_phrases": len(matched_ph) - len(deduped_phrases),
             "words": len(words),
             "phrases": len(phrases),
             "revision_words": len(revision),
             "short_words": len(words) < MIN_WORDS,
             "short_phrases": len(phrases) < N_PHRASES,
             "short_revision": len(revision) < N_REVISION,
             "quality": _quality}
    return {"date": date, "words": words, "phrases": phrases,
            "revision_words": revision, "stats": stats}


if __name__ == "__main__":
    # Quick manual check: python3 step10_vocab.py runs/2026-11-14
    print("bank: %s" % load_bank())
    sys.exit(0)
