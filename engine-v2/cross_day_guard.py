#!/usr/bin/env python3
"""Cross-day repeated-story guard (P2 slice B).

The intra-day duplicate guard in convert_to_app.py stops the same
event entering one edition twice, but nothing stops yesterday's
story being re-collected and re-published today as fresh news
(observed: the shipbreaking-blockade story ran verbatim in both the
Dec 19 and Dec 20 pool300 proof editions; cold-wave stories repeat
the same way).

This module classifies a candidate story against stories from prior
editions:

  classify(candidate, prior_stories, lookback_days=3)
      -> ("new" | "update" | "stale_repeat", evidence dict)

  * "new"          -- no prior story in the lookback window is the
                      same event.
  * "update"       -- same event as a prior story, BUT the candidate
                      carries a meaningful development not in the
                      prior version: a new figure in the headline
                      (death toll 7 -> 9, rate 9.5 -> 9.0), or a new
                      figure plus a new development marker in the
                      summary, or a new outcome/action marker in the
                      headline (blockade announced -> blockade held).
  * "stale_repeat" -- same event, no such development: high
                      headline/summary overlap, same numerals, no new
                      development. The coordinator should drop it
                      (or demote it below fresh candidates).

Design notes (deterministic, stdlib only, no invented content):

  * Same-event matching mirrors the convert guard's headline rule
    (>=3 shared content words and >=0.6 containment of the shorter
    headline) and adds: identical normalised headline, identical
    source URL, headline+summary/numeral corroboration at a lower
    headline overlap, and the cross-language event fingerprint
    (event_fingerprint.py, date ignored) corroborated by a shared
    distinctive numeral -- the BN-vs-EN case where headline tokens
    cannot overlap.
  * Novelty is judged on the reader-facing core (headline +
    summary + one_liner), NOT on figures/exam_facts: re-converting
    the same article extracts a different figure set each run, so
    figure-set differences are converter noise, not developments.
  * Identical source URL is always a stale repeat: it is
    literally the same article re-collected, whatever the headline
    language or verb, and any summary difference is extraction
    noise. A genuine follow-up arrives under a new URL. Likewise
    an article dated before the prior edition ran is re-collected
    coverage, never an update -- a more precise figure in its
    headline (14,032 vs a rounded 14,000) is not a development.
  * Dates: the candidate's date is its EDITION date
    (edition_date / candidate_date / date, or the candidate_date
    argument) -- never article_date, because a Dec 18 article
    re-published in the Dec 20 edition must still match the Dec 19
    edition that already ran it. Likewise a prior story's date is
    its edition date (_edition_date set by load_prior_stories, else
    edition_date / date), never its article_date. When either date
    is unknown the prior story is considered (the loader only loads
    prior editions, so this fails towards catching repeats); when
    both are known, priors outside 1..lookback_days before the
    candidate are ignored.

Coordinator wiring (not done here): load prior editions with
load_prior_stories(editions_dir, before_date=<today>), then run
partition(candidates, prior) or classify() per candidate before
selection/convert; drop "stale_repeat", keep "new" and "update"
(flag updates so the edition can label them as developments).
"""
import json
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

_STOP = {
    "the", "and", "for", "with", "from", "that", "this", "over",
    "after", "before", "says", "said", "will", "have", "has", "are",
    "was", "were", "there", "their", "than", "then", "into", "onto",
    "about", "under", "between", "against", "during", "while",
    "been", "being", "also", "more", "most", "other", "some",
    "such", "only", "very", "just", "now", "new", "first",
}

# Development markers: outcome / escalation / action-start words
# (EN + BN). A marker present in the candidate core but absent from
# the prior core is evidence the story moved on. Deliberately
# excludes announcement verbs (announce/threaten/plan/propose):
# "threatens blockade" -> "blockade held" must register "held" as
# new, while a re-run of the threat registers nothing.
_DEVELOPMENT_MARKERS = {
    # escalation / toll movement
    "rises", "rose", "rising", "climbs", "climbed", "worsens",
    "worsened", "spreads", "spread", "escalates", "escalated",
    "killed", "died", "dead", "injured", "wounded", "missing",
    "rescued", "recovered",
    # outcome
    "signed", "approved", "passed", "rejected", "resigned",
    "arrested", "convicted", "sentenced", "released", "acquitted",
    "elected", "appointed", "dismissed", "sacked", "withdrawn",
    "lifted", "imposed", "enforced", "cancelled", "canceled",
    "postponed", "suspended", "resumed", "restored", "reopened",
    "closed", "banned", "seized", "confiscated",
    # action start / happening
    "began", "begins", "started", "starts", "held", "hold",
    "holds", "observed", "blocked", "signs", "approves",
    "resigns", "arrests", "passes", "rejects", "lifts", "imposes",
    "halted", "clashed", "fired", "launched", "opened", "arrived",
    "reached", "crossed", "struck", "hit", "collapsed",
    # Bangla equivalents (substring-matched via token equality on
    # BN tokens; inflected forms listed where common)
    "নিহত", "আহত", "গ্রেপ্তার", "আটক", "পদত্যাগ", "স্বাক্ষর",
    "অনুমোদন", "অনুমোদিত", "শুরু", "প্রত্যাহার", "স্থগিত",
    "বাতিল", "নিষিদ্ধ", "উদ্ধার", "বেড়ে", "বেড়েছে", "কমেছে",
    "পাস", "নির্বাচিত", "নিয়োগ", "বরখাস্ত", "অবরোধ", "ধর্মঘট",
}

_WORD_NUMERALS = {
    "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
    "seven": "7", "eight": "8", "nine": "9", "ten": "10",
    "eleven": "11", "twelve": "12", "thirteen": "13",
    "fourteen": "14", "fifteen": "15", "sixteen": "16",
    "seventeen": "17", "eighteen": "18", "nineteen": "19",
    "twenty": "20",
    "দুই": "2", "তিন": "3", "চার": "4", "পাঁচ": "5", "ছয়": "6",
    "সাত": "7", "আট": "8", "নয়": "9", "দশ": "10",
}


def _norm(text):
    if not text:
        return ""
    return unicodedata.normalize("NFC", str(text)).translate(
        _BN_DIGITS).lower()


def _stem(word):
    """Very light English stemming so threaten/threatens and
    seat/seats overlap. Applied to both sides, so over-stemming
    only risks merging near-identical words."""
    if not word.isascii() or len(word) <= 4:
        return word
    if word.endswith("ies") and len(word) > 5:
        return word[:-3] + "y"
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 4:
            return word[:-len(suffix)]
    return word


def content_tokens(text):
    """Content-word set of a headline/summary (EN + BN), mirroring
    convert_to_app's _head_words but with light stemming."""
    tn = _norm(text)
    tokens = set()
    for w in re.findall(r"[a-z][a-z'-]{2,}", tn):
        w = w.strip("'-")
        if w and w not in _STOP:
            tokens.add(_stem(w))
    for w in re.findall(r"[\u0980-\u09FF]{3,}", tn):
        tokens.add(w)
    return tokens


_SCALE_WORDS = {
    "thousand": 1_000, "হাজার": 1_000,
    "lakh": 100_000, "লাখ": 100_000, "লক্ষ": 100_000,
    "million": 1_000_000,
    "crore": 10_000_000, "কোটি": 10_000_000, "cr": 10_000_000,
    "billion": 1_000_000_000, "bn": 1_000_000_000,
}


def numerals(text):
    """Numeral set of a text, normalised: BN digits folded,
    thousands commas removed, word numerals (two..twenty) folded,
    scale words applied (1 lakh / ১ লাখ == 100000, 14 thousand
    crore == 14000 crore -- the Dec 24 Grameenphone repeat hid
    behind ১ লাখ vs the prior edition's 100,000), ISO dates and
    bare years (1900-2099) excluded -- a year changing is not a
    development, a toll changing is. A scaled figure replaces its
    raw mantissa, so "1 lakh" does not also register a bare "1"
    that would read as a new headline figure."""
    tn = _norm(text)
    tn = re.sub(r"\b\d{4}-\d{2}-\d{2}\b", " ", tn)
    found = set()
    scaled_spans = []
    scale_alt = "|".join(sorted(_SCALE_WORDS, key=len, reverse=True))
    for m in re.finditer(
            r"(\d[\d,]*(?:\.\d+)?)\s*(" + scale_alt + r")"
            r"(?:\s*(" + scale_alt + r"))?(?![a-z])", tn):
        mantissa = float(m.group(1).replace(",", ""))
        factor = _SCALE_WORDS[m.group(2)]
        # Compound only for "14 thousand crore" / ১৪ হাজার কোটি;
        # "1 lakh 50 thousand" is a sum, not a product.
        if m.group(3) and m.group(2) in ("thousand", "হাজার"):
            factor *= _SCALE_WORDS[m.group(3)]
        value = mantissa * factor
        found.add(str(int(value)) if value == int(value)
                  else str(value).rstrip("0").rstrip("."))
        scaled_spans.append(m.span(1))
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", tn):
        if any(s <= m.start() < e for s, e in scaled_spans):
            continue
        value = m.group(0).replace(",", "").rstrip(".")
        if re.fullmatch(r"(19|20)\d{2}", value):
            continue
        if "." in value:
            value = value.rstrip("0").rstrip(".")
        found.add(value)
    for word, digit in _WORD_NUMERALS.items():
        if word.isascii():
            if re.search(r"\b" + word + r"\b", tn):
                found.add(digit)
        elif word in tn:
            found.add(digit)
    return found


def _headline(story):
    return story.get("headline") or story.get("title") or ""


def _core_text(story):
    return " ".join(str(story.get(k) or "") for k in
                    ("headline", "title", "summary", "one_liner"))


def _urls(story):
    urls = set()
    if story.get("url"):
        urls.add(story["url"])
    for src in story.get("sources") or []:
        if isinstance(src, dict) and src.get("url"):
            urls.add(src["url"])
    return urls


def _parse_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _candidate_date(story, override=None):
    return (_parse_date(override)
            or _parse_date(story.get("edition_date"))
            or _parse_date(story.get("candidate_date"))
            or _parse_date(story.get("date")))


def _prior_date(story):
    return (_parse_date(story.get("_edition_date"))
            or _parse_date(story.get("edition_date"))
            or _parse_date(story.get("date")))


def _fingerprint(story):
    """Cross-language (country, kind) fingerprint, date ignored --
    cross-day matching is the whole point. None when the narrow
    fingerprint does not fire (see event_fingerprint.py)."""
    try:
        from event_fingerprint import fingerprint
    except Exception:
        return None
    probe = {"headline": _headline(story),
              "body_text": _core_text(story)}
    fp = fingerprint(probe, date="")
    return fp[:2] if fp else None


def _containment(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def _compare(candidate, prior):
    """Pairwise evidence + same-event verdict for one prior story."""
    c_head = content_tokens(_headline(candidate))
    p_head = content_tokens(_headline(prior))
    # Cross-language anchor: a Bengali candidate headline shares no
    # tokens with the prior English headline, but prior stories
    # carry Bengali keywords (গ্রামীণফোন, শিক্ষার্থীর, দক্ষতা) that
    # the candidate headline does share (Dec 24 Grameenphone
    # repeat, classified "new" on headline overlap 0.0).
    def _keyword_tokens(story):
        kw = story.get("keywords") or []
        if isinstance(kw, str):
            kw = [kw]
        return content_tokens(" ".join(str(k) for k in kw))
    shared_match = (c_head | _keyword_tokens(candidate)) & \
        (p_head | _keyword_tokens(prior))
    c_sum = content_tokens(candidate.get("summary") or "")
    p_sum = content_tokens(prior.get("summary") or "")
    shared_head = c_head & p_head
    head_overlap = _containment(c_head, p_head)
    sum_overlap = _containment(c_sum, p_sum)
    # Identical headline tokens only prove the same event when the
    # headline carries enough content: template headlines like
    # "There are 12 district" / "There are 9 district" share their
    # single content token but are different articles (observed in
    # the Dec 19/20 proof editions). Short headlines need numeral
    # + summary corroboration instead (below).
    same_headline = len(c_head) >= 3 and c_head == p_head
    short_headline_repeat = bool(
        c_head and c_head == p_head
        and numerals(_headline(candidate))
        and numerals(_headline(candidate))
        == numerals(_headline(prior))
        and sum_overlap >= 0.5 and len(c_sum & p_sum) >= 3)
    same_url = bool(_urls(candidate) & _urls(prior))
    c_core_nums = numerals(_core_text(candidate))
    p_core_nums = numerals(_core_text(prior))
    shared_nums = c_core_nums & p_core_nums
    distinctive_shared = {n for n in shared_nums
                          if "." in n or int(n) >= 50}
    c_fp, p_fp = _fingerprint(candidate), _fingerprint(prior)
    same_fp = c_fp is not None and c_fp == p_fp

    # bool(): the fingerprint arm ends in a set (distinctive_shared),
    # and a set leaking into same_event crashed classify's best-match
    # comparison (set > bool) -- swallowed by the caller's fail-open
    # except, which let the Dec 23 bKash repeat publish.
    same_event = bool(
        same_url
        or same_headline
        or short_headline_repeat
        # convert guard's intra-day rule, reused cross-day
        or (len(shared_head) >= 3 and head_overlap >= 0.6)
        # reworded headline, corroborated by summary or a numeral
        or (len(shared_head) >= 3 and head_overlap >= 0.5
            and (sum_overlap >= 0.4 or shared_nums))
        # heavily overlapping summary with some headline anchor
        or (len(shared_head) >= 2 and sum_overlap >= 0.7
            and len(c_sum & p_sum) >= 5)
        # cross-language: fingerprint + distinctive shared numeral
        or (same_fp and distinctive_shared)
        or (same_fp and len(shared_head) >= 2 and head_overlap >= 0.34)
        # cross-language: >=3 shared headline/keyword tokens plus a
        # distinctive shared numeral (scale-normalised, so
        # ১ লাখ matches 100,000)
        or (len(shared_match) >= 3 and distinctive_shared)
    )
    return {
        "same_event": same_event,
        "same_headline": same_headline,
        "same_source_url": same_url,
        "headline_overlap": round(head_overlap, 3),
        "summary_overlap": round(sum_overlap, 3),
        "shared_headline_tokens": sorted(shared_head),
        "shared_numerals": sorted(shared_nums),
        "fingerprint": list(c_fp) if c_fp else None,
        "prior_fingerprint": list(p_fp) if p_fp else None,
        "_c_head_nums": numerals(_headline(candidate)),
        "_p_core_nums": p_core_nums,
        "_c_core_nums": c_core_nums,
    }


def _novelty(candidate, prior, cmp_evidence):
    """Meaningful-development evidence for a matched pair."""
    new_head_nums = sorted(cmp_evidence["_c_head_nums"]
                           - cmp_evidence["_p_core_nums"])
    new_core_nums = sorted(cmp_evidence["_c_core_nums"]
                           - cmp_evidence["_p_core_nums"])
    # markers are matched on raw tokens (stemming would turn
    # "rises" into "rise" and miss the marker list)
    c_raw = set(re.findall(r"[a-z]+|[\u0980-\u09FF]{2,}",
                           _norm(_core_text(candidate))))
    p_raw = set(re.findall(r"[a-z]+|[\u0980-\u09FF]{2,}",
                           _norm(_core_text(prior))))
    new_markers = sorted((c_raw & _DEVELOPMENT_MARKERS) - p_raw)
    new_head_markers = sorted(
        (set(re.findall(r"[a-z]+|[\u0980-\u09FF]{2,}",
                        _norm(_headline(candidate))))
         & _DEVELOPMENT_MARKERS) - p_raw)

    # An article published before the prior edition ran cannot
    # carry a development after it: a reworded headline verb
    # ("signs" vs "deal", BN "শুরু" vs EN "starts") is not novelty
    # when the article itself predates the prior coverage (Dec 23
    # Grameenphone + income-tax repeats, both Dec 21 articles
    # already covered Dec 22). Strictly-before only, so a same-day
    # afternoon development still passes. No figure exception:
    # Dec 24's Ecnec repeat was a Dec 22 article whose precise
    # Tk14,032cr read as "new" against the prior edition's
    # rounded Tk14,000 crore -- precision is not a development
    # when the article predates the coverage.
    article_date = (_parse_date(candidate.get("article_date"))
                    or _parse_date(candidate.get("published"))
                    or _parse_date(candidate.get("date")))
    prior_date = _prior_date(prior)
    predates_prior = bool(article_date and prior_date
                          and article_date < prior_date)

    if cmp_evidence["same_source_url"]:
        # Same URL is literally the same article, whatever the
        # headline language or verb: Dec 24's Ecnec repeat carried
        # the prior story's own source URL, but page items carry
        # no published date and the Bengali marker অনুমোদন read as
        # a new outcome against the English prior.
        is_update, reason = False, (
            "identical source URL: same article re-collected, "
            "no new development presented")
    elif predates_prior:
        is_update, reason = False, (
            f"article dated {article_date} predates prior edition "
            f"{prior_date}: re-collected coverage, headline "
            "wording or figure precision is not a development")
    elif new_head_nums:
        is_update, reason = True, (
            f"new figure(s) in headline not in prior: {new_head_nums}")
    elif new_core_nums and new_markers:
        is_update, reason = True, (
            f"new figure(s) {new_core_nums} with new development "
            f"marker(s) {new_markers}")
    elif new_head_markers and cmp_evidence["summary_overlap"] < 0.85:
        is_update, reason = True, (
            f"new outcome/action marker(s) in headline: "
            f"{new_head_markers}")
    elif len(new_markers) >= 2 and cmp_evidence["summary_overlap"] < 0.85:
        is_update, reason = True, (
            f"multiple new development markers: {new_markers}")
    else:
        is_update, reason = False, (
            "same event, no new figure or development marker")
    return is_update, {
        "new_headline_numerals": new_head_nums,
        "new_numerals": new_core_nums,
        "new_development_markers": new_markers,
        "reason": reason,
    }


def classify(candidate_story, prior_stories, lookback_days=3,
             candidate_date=None):
    """Classify a candidate against prior editions' stories.

    Returns (label, evidence) with label in
    {"new", "update", "stale_repeat"}. Evidence always carries the
    best-matching prior (when any prior was in window) so callers
    can log *why*, not just the verdict.
    """
    cand_date = _candidate_date(candidate_story, candidate_date)
    best = None  # (sort_key, prior, comparison)
    considered = 0
    for prior in prior_stories or []:
        p_date = _prior_date(prior)
        if cand_date and p_date:
            delta = (cand_date - p_date).days
            if delta < 1 or delta > lookback_days:
                continue
        considered += 1
        cmp_ev = _compare(candidate_story, prior)
        key = (cmp_ev["same_event"], cmp_ev["same_source_url"],
               cmp_ev["headline_overlap"], cmp_ev["summary_overlap"])
        if best is None or key > best[0]:
            best = (key, prior, cmp_ev)

    evidence = {
        "candidate_id": candidate_story.get("id", ""),
        "candidate_headline": _headline(candidate_story),
        "lookback_days": lookback_days,
        "prior_considered": considered,
    }
    if best is None:
        evidence["reason"] = "no prior stories within lookback window"
        return "new", evidence

    _, prior, cmp_ev = best
    evidence.update({
        "matched_prior_id": prior.get("id", ""),
        "matched_prior_headline": _headline(prior),
        "prior_edition_date": (str(_prior_date(prior))
                               if _prior_date(prior) else ""),
    })
    evidence.update({k: v for k, v in cmp_ev.items()
                     if not k.startswith("_")})

    if not cmp_ev["same_event"]:
        evidence["reason"] = (
            "closest prior below same-event threshold "
            f"(headline overlap {cmp_ev['headline_overlap']})")
        return "new", evidence

    is_update, novelty = _novelty(candidate_story, prior, cmp_ev)
    evidence.update(novelty)
    return ("update" if is_update else "stale_repeat"), evidence


def partition(candidates, prior_stories, lookback_days=3,
              candidate_date=None):
    """Split candidates into (kept, dropped) for coordinator wiring.

    Kept entries are (story, label, evidence) with label "new" or
    "update"; dropped are (story, "stale_repeat", evidence).
    Order is preserved; nothing is mutated.
    """
    kept, dropped = [], []
    for story in candidates or []:
        label, evidence = classify(story, prior_stories,
                                   lookback_days=lookback_days,
                                   candidate_date=candidate_date)
        (dropped if label == "stale_repeat" else kept).append(
            (story, label, evidence))
    return kept, dropped


def load_prior_stories(editions_dir, before_date=None,
                       lookback_days=3):
    """Load stories from prior edition files in a directory.

    Reads data-YYYY-MM-DD.json (stories: list) and, only for dates
    with no data- file, bn-YYYY-MM-DD.json (stories: {id: fields}
    overlay of the same edition -- loading both would double-count
    every story). Each returned story is a copy annotated with
    _edition_date and _edition_file. With before_date given, only
    editions in [before_date - lookback_days, before_date) load.
    """
    editions_dir = Path(editions_dir)
    before = _parse_date(before_date)
    by_date = {}
    for path in sorted(editions_dir.glob("*.json")):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", path.name)
        if not m:
            continue
        day = _parse_date(m.group(1))
        if before and not (before - timedelta(days=lookback_days)
                           <= day < before):
            continue
        # data- (full edition) beats bn- (overlay) for the same day
        rank = 0 if path.name.startswith("data-") else 1
        if day not in by_date or rank < by_date[day][0]:
            by_date[day] = (rank, path)

    stories = []
    for day in sorted(by_date):
        path = by_date[day][1]
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        raw = payload.get("stories") if isinstance(payload, dict) \
            else None
        if isinstance(raw, dict):
            items = [dict(fields, id=sid)
                     for sid, fields in raw.items()
                     if isinstance(fields, dict)]
        elif isinstance(raw, list):
            items = [s for s in raw if isinstance(s, dict)]
        else:
            continue
        edition_date = _parse_date(payload.get("edition_date")) or day
        for story in items:
            story = dict(story)
            story["_edition_date"] = edition_date.isoformat()
            story["_edition_file"] = path.name
            stories.append(story)
    return stories
