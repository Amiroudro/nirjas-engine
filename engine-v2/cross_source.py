#!/usr/bin/env python3
"""Cross-source overlap/conflict ADVISORY signal (adopted 2026-12-19).

Adapted from the Astra engine's daily.check_claims (audit adopt-list
#1), tuned for our inputs. Astra compared a one-sentence brief
against live-collected third-party article sentences with
overlap >= 5 tokens AND overlap/max(len) >= 0.65, and got 0/15
corroborations. Our evidence is different: the day's own collected
batch (titles + feed summaries from ~40 routes, including same-event
cluster members from other outlets). Headline-vs-summary alignment
is naturally looser than sentence-vs-sentence, so the alignment
test here is overlap >= MIN_OVERLAP tokens AND
overlap/min(len(anchor), len(evidence)) >= MIN_RATIO (containment,
not Jaccard-style max). Thresholds were tuned on the real
2026-12-17/18 batches (see ADOPT-2026-12-19.md): corroborations
appear, conflicts stay rare, and nothing is forced.

ADVISORY ONLY. This signal never blocks publishing, never changes
a gate verdict, and never edits a story. It writes a per-story
record (corroborated / conflict / single-source / unconfirmed,
with the evidence hosts) for the run report and the human
spot-check. A "conflict" means an aligned independent report
carries different figures or opposite negation -- a prompt to
look, not a verdict: the aligned report may be about a different
sub-event, and figures legitimately differ by rounding/scope.
A "corroborated" means an independent host aligned AND its figure
set matched (or neither side carried figures); verbatim
syndication (identical normalised text) never counts, and the
story's own host family never counts as independent.
"""
import re
import unicodedata
from urllib.parse import urlparse

# Alignment thresholds (tuned on 2026-12-17/18; see module docstring).
# Corroboration: overlap >= 3 at ratio >= 0.5, or overlap >= 5 at
# ratio >= 0.35 (long lead quote vs a summary sentence). Conflict
# needs the stronger overlap >= 4 -- at overlap 3 the aligned
# sentence is too often a neighbouring sub-event with its own
# figures (3 false conflicts on 2026-12-17, all at overlap 3).
MIN_OVERLAP = 3
MIN_RATIO = 0.5
LONG_OVERLAP = 5
LONG_RATIO = 0.35
CONFLICT_MIN_OVERLAP = 4
MIN_ANCHOR_TOKENS = 3

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")
_TOKEN_RE = re.compile(r"[a-z]+|[\u0980-\u09e3\u09f0-\u09ff]+")
_NEGATIVE_RE = re.compile(
    r"(?:\b(?:no|not|never|denied|denies|without)\b"
    r"|(?:^|\s)(?:না|নয়|নয়|নেই|নি|হয়নি|হয়নি|করেনি|দেয়নি|দেয়নি|পায়নি|পায়নি)(?:\s|[।.]|$))")
_STOP = frozenset(
    "the and for with from that this will have has had are was were "
    "been after before over under into about says said".split())


def tokens(text):
    """Content tokens (EN words len>=4 minus stopwords; BN words)."""
    norm = unicodedata.normalize("NFC", (text or "").casefold())
    norm = norm.translate(_BN_DIGITS)
    return {t for t in _TOKEN_RE.findall(norm)
            if len(t) >= 4 and t not in _STOP}


def figures(text):
    """Figure set: numbers with commas stripped, BN digits folded."""
    norm = (text or "").translate(_BN_DIGITS)
    return {m.group().replace(",", "") for m in _NUMBER_RE.finditer(norm)}


def host_family(url):
    """Registrable-ish host family: www/en/bn prefixes stripped."""
    try:
        host = (urlparse(url or "").hostname or "").lower().rstrip(".")
    except (TypeError, ValueError):
        return ""
    while host.startswith(("www.", "en.", "bn.", "m.", "bangla.", "english.")):
        host = host.partition(".")[2]
    return host


def _sentences(text):
    parts = re.split(r"(?<=[.!?।])\s+", (text or "").strip())
    return [p for p in parts if 25 <= len(p) <= 700]


def index_evidence(articles):
    """Pre-tokenise evidence sentences from collected articles.

    Each article contributes its title and its summary sentences.
    Returns [(host_family, source_name, url, [(sentence, tokens,
    figures, negated), ...]), ...]. Duplicate normalised sentences
    (syndication) are kept once per host family.
    """
    indexed = []
    seen = set()
    for art in articles or []:
        url = art.get("url") or ""
        family = host_family(url)
        if not family:
            continue
        texts = []
        title = (art.get("title") or "").strip()
        if title:
            texts.append(title)
        texts.extend(_sentences(art.get("summary") or ""))
        rows = []
        for text in texts:
            key = (family, " ".join(text.casefold().split()))
            if key in seen:
                continue
            seen.add(key)
            toks = tokens(text)
            if len(toks) < MIN_ANCHOR_TOKENS:
                continue
            rows.append((text, toks, figures(text),
                         bool(_NEGATIVE_RE.search(text.casefold()))))
        if rows:
            indexed.append((family, art.get("source") or family,
                            url, rows))
    return indexed


def _figures_near(a, b):
    """True when two figure strings match exactly or by rounding
    (795 vs 795.19 is the same loan, not a conflict)."""
    if a == b:
        return True
    try:
        x, y = float(a), float(b)
    except ValueError:
        return False
    # Distinct integers (including years and seat counts) never round
    # into one another. Only compare a rounded integer to a decimal.
    if x == y:
        return True
    if x.is_integer() == y.is_integer():
        return False
    return abs(x - y) < 0.5 and abs(x - y) <= 0.01 * max(abs(x), abs(y))


def _figure_relation(claim_figs, evidence_figs):
    """'conflict' | 'match' | 'neutral' for two figure sets.

    Match: every figure on the smaller side has a near-match on
    the other (an independent report confirming the figures it
    mentions; the claim may carry more). Conflict: each side has
    a figure the other cannot account for. Neutral: one side has
    no figures at all.
    """
    if not claim_figs or not evidence_figs:
        return "neutral"
    claim_unmatched = [f for f in claim_figs
                       if not any(_figures_near(f, g)
                                  for g in evidence_figs)]
    evidence_unmatched = [g for g in evidence_figs
                          if not any(_figures_near(g, f)
                                     for f in claim_figs)]
    if claim_unmatched and evidence_unmatched:
        return "conflict"
    return "match"


def _aligned(overlap, ratio):
    return ((overlap >= MIN_OVERLAP and ratio >= MIN_RATIO)
            or (overlap >= LONG_OVERLAP and ratio >= LONG_RATIO))


_MOVES = (
    (r"\b(?:rise[sn]?|rose|rising|increase[ds]?|raised?|raises|grew|grows?)\b|বেড়েছে|বেড়েছে|বৃদ্ধি|বাড়ল",
     r"\b(?:falls?|fell|falling|decrease[ds]?|cuts?|cutting|decline[ds]?|dropped)\b|কমেছে|কমল|হ্রাস"),
    (r"\b(?:approved?|approves|accepted|accepts)\b|অনুমোদিত",
     r"\b(?:reject(?:ed)?|rejects|refused|refuses)\b|প্রত্যাখ্যান"),
)


def _opposite(a, b):
    # Mixed movements in one report are ambiguous. Only flag a
    # one-directional pair that actually reverses a claim.
    for up, down in _MOVES:
        lhs = bool(re.search(up, a, re.I)) - bool(re.search(down, a, re.I))
        if lhs and lhs == bool(re.search(down, b, re.I)) - bool(re.search(up, b, re.I)):
            return True
    return False


def _copy_key(text):
    text = unicodedata.normalize("NFC", (text or "").casefold().translate(_BN_DIGITS))
    return tuple(re.findall(r"\d+(?:[.,]\d+)*|[a-z]+|[\u0980-\u09e3]+|[%$]", text))


def check_story(headline, anchors, own_urls, evidence_index):
    """Advisory verdict for one story against indexed evidence.

    ``anchors`` is [(label, claim_text), ...] -- the headline and
    the lead verified fact quote are checked separately (a long
    combined anchor dilutes headline-vs-title alignment below any
    usable threshold). Returns a record dict; never raises on odd
    input (no usable anchor -> single-source/unconfirmed).
    """
    own_families = {host_family(u) for u in (own_urls or []) if u}
    corroborated, conflicts = {}, {}
    best_overlap = 0
    claim_figures = set()
    for label, claim_text in anchors or []:
        anchor = tokens(claim_text)
        if len(anchor) < MIN_ANCHOR_TOKENS:
            continue
        claim_figs = figures(claim_text)
        claim_figures |= claim_figs
        claim_neg = bool(_NEGATIVE_RE.search(
            (claim_text or "").casefold()))
        claim_norm = _copy_key(claim_text)
        for family, name, url, rows in evidence_index or []:
            if family in own_families:
                continue
            for text, toks, figs, neg in rows:
                overlap = len(anchor & toks)
                ratio = overlap / max(1, min(len(anchor), len(toks)))
                if not _aligned(overlap, ratio):
                    continue
                if _copy_key(text) == claim_norm:
                    continue  # verbatim syndication != confirmation
                best_overlap = max(best_overlap, overlap)
                entry = {"host": family, "source": name, "url": url,
                         "overlap": overlap, "ratio": round(ratio, 3),
                         "anchor": label}
                relation = _figure_relation(claim_figs, figs)
                # Weak disagreement is uncertainty, never corroboration.
                reversed_claim = neg != claim_neg or _opposite(claim_text, text)
                if overlap < CONFLICT_MIN_OVERLAP and reversed_claim:
                    continue
                entry["reason"] = ("negation" if reversed_claim else
                                   "figures" if relation == "conflict" else
                                   "shared_figures" if relation == "match" else "wording")
                if overlap >= CONFLICT_MIN_OVERLAP and (
                        reversed_claim or relation == "conflict"):
                    conflicts.setdefault(family, entry)
                elif relation in ("match", "neutral"):
                    corroborated.setdefault(family, entry)
    # A host cannot both corroborate and conflict; conflict wins
    # for that host (it is the look-at-this prompt).
    for family in conflicts:
        corroborated.pop(family, None)
    if conflicts:
        status, hits = "conflict", conflicts
    elif corroborated:
        status, hits = "corroborated", corroborated
    elif len(own_families) <= 1:
        status, hits = "single-source", {}
    else:
        status, hits = "unconfirmed", {}
    return {
        "headline": headline,
        "status": status,
        "advisory": True,
        "evidence_hosts": sorted(hits)[:3],
        "evidence": [hits[h] for h in sorted(hits)[:3]],
        "best_overlap": best_overlap,
        "claim_figures": sorted(claim_figures),
    }


def check_edition(page_items, articles):
    """Advisory records for every page item + summary counts.

    ``page_items``: dicts with id/headline/sources/facts_en (the
    run's final items restricted to the page). ``articles``: the
    day's collected batch (evidence). Pure function of its inputs;
    callers persist the result. Never blocks anything.
    """
    evidence_index = index_evidence(articles)
    records = []
    for item in page_items or []:
        facts = item.get("facts_en") or []
        lead = ""
        if facts and isinstance(facts[0], dict):
            lead = facts[0].get("quote") or ""
        anchors = [("headline", item.get("headline") or ""),
                   ("lead", lead)]
        urls = [s.get("url") for s in (item.get("sources") or [])
                if isinstance(s, dict)]
        if item.get("url"):
            urls.append(item["url"])
        rec = check_story(item.get("headline") or "", anchors, urls,
                          evidence_index)
        rec = {"id": item.get("id"), **rec}
        records.append(rec)
    summary = {"corroborated": 0, "conflict": 0,
               "single-source": 0, "unconfirmed": 0}
    for rec in records:
        summary[rec["status"]] = summary.get(rec["status"], 0) + 1
    return {
        "advisory": True,
        "note": ("Cross-source overlap/conflict is an advisory "
                 "second-opinion signal only; it never blocks "
                 "publishing and never changes a gate verdict."),
        "thresholds": {"min_overlap": MIN_OVERLAP,
                       "min_ratio": MIN_RATIO,
                       "long_overlap": LONG_OVERLAP,
                       "long_ratio": LONG_RATIO,
                       "conflict_min_overlap": CONFLICT_MIN_OVERLAP},
        "summary": summary,
        "stories": records,
    }
