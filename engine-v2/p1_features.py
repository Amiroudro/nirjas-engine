#!/usr/bin/env python3
"""P1 shadow feature extractor (MASTER_PROMPT section 6). SHADOW ONLY.

Not wired into live selection: step3_decide.py remains the production
decider. This module is selectable/importable for replay and for the
coordinator to integrate behind a flag later.

Canonical vector (order fixed; changing it is a schema version bump):
  positives: node_weight, specificity, consequence, actor_tier,
             durability, novelty, verifiability, buildability,
             corroboration, geography
  penalties: crime_without_instrument .35, celebrity .40,
             sports_fixture .45, opinion_without_number .35,
             syndicated_copy .50, listicle .40, clickbait .20,
             stale .60
  hard_reject: no_body, no_node, undated, duplicate_event, body<300,
               slug_headline

score = sum(w*f)/sum(w_pos) - sum(w_pen*f), clamped 0-1.
Tiers: >=0.65 must-consider, >=0.45 keep, >=0.25 maybe, else reject.
buildability weight must never exceed 0.5 (enforced, raises).

Deterministic, stdlib only. Node assignment is keyword/entity matching
(EN word-boundary, BN substring) against docs/taxonomy/{bcs,bank}.json.
"""
import json
import math
import re
import unicodedata
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

SCHEMA_VERSION = "p1-features/1"

POSITIVE_FEATURES = (
    "node_weight", "specificity", "consequence", "actor_tier",
    "durability", "novelty", "verifiability", "buildability",
    "corroboration", "geography",
)
PENALTY_WEIGHTS = {
    "crime_without_instrument": 0.35,
    "celebrity": 0.40,
    "sports_fixture": 0.45,
    "opinion_without_number": 0.35,
    "syndicated_copy": 0.50,
    "listicle": 0.40,
    "clickbait": 0.20,
    "stale": 0.60,
}
PENALTY_FEATURES = tuple(PENALTY_WEIGHTS)
HARD_REJECTS = (
    "no_body", "no_node", "undated", "duplicate_event",
    "body<300", "slug_headline",
)
FEATURE_ORDER = POSITIVE_FEATURES + PENALTY_FEATURES

DEFAULT_POSITIVE_WEIGHTS = {
    "node_weight": 1.0,
    "specificity": 0.9,
    "consequence": 1.1,
    "actor_tier": 0.8,
    "durability": 0.8,
    "novelty": 0.6,
    "verifiability": 1.0,
    "buildability": 0.5,   # hard cap, see validate_weights
    "corroboration": 0.9,
    "geography": 0.6,
}
BUILDABILITY_WEIGHT_CAP = 0.5
TIER_THRESHOLDS = (("must-consider", 0.65), ("keep", 0.45),
                   ("maybe", 0.25), ("reject", 0.0))
MIN_BODY_CHARS = 300

_ENGINE_ROOT = Path(__file__).resolve().parent.parent
_TAXONOMY_CACHE = {}


def validate_weights(weights):
    """Raise ValueError on any config that breaks section 6."""
    if set(weights) != set(POSITIVE_FEATURES):
        raise ValueError(
            "positive weights must cover exactly %s" % (POSITIVE_FEATURES,))
    for name, w in weights.items():
        if not isinstance(w, (int, float)) or isinstance(w, bool) or w < 0:
            raise ValueError("weight %s must be a non-negative number" % name)
    if weights["buildability"] > BUILDABILITY_WEIGHT_CAP:
        raise ValueError(
            "buildability weight %.3f exceeds cap %.3f: the ranker would "
            "learn to prefer easy junk" % (weights["buildability"],
                                           BUILDABILITY_WEIGHT_CAP))
    if sum(weights.values()) <= 0:
        raise ValueError("positive weights sum to zero")
    return dict(weights)


def score_features(features, weights=None):
    """Section 6 score from a feature dict. Missing features count 0."""
    w = validate_weights(weights or DEFAULT_POSITIVE_WEIGHTS)
    pos = sum(w[name] * _clamp(features.get(name, 0.0))
              for name in POSITIVE_FEATURES) / sum(w.values())
    pen = sum(PENALTY_WEIGHTS[name] * _clamp(features.get(name, 0.0))
              for name in PENALTY_FEATURES)
    return _clamp(pos - pen)


def tier_for_score(score):
    for name, floor in TIER_THRESHOLDS:
        if score >= floor:
            return name
    return "reject"


def load_taxonomy(profile="bcs"):
    """Nodes list from docs/taxonomy/<profile>.json (cached)."""
    if profile not in ("bcs", "bank"):
        raise ValueError("unknown profile %r" % (profile,))
    if profile not in _TAXONOMY_CACHE:
        path = _ENGINE_ROOT / "docs" / "taxonomy" / ("%s.json" % profile)
        doc = json.loads(path.read_text(encoding="utf-8"))
        _TAXONOMY_CACHE[profile] = doc["nodes"]
    return _TAXONOMY_CACHE[profile]


# ---------------------------------------------------------------- text utils

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BN_RE = re.compile(r"[\u0980-\u09ff]")
_NUMBER_RE = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:%|percent|শতাংশ)?")
_WORD_RE = re.compile(r"[a-z0-9]+|[\u0980-\u09ff]+")


def _clamp(x):
    return max(0.0, min(1.0, float(x)))


def _norm(text):
    text = unicodedata.normalize("NFC", text or "")
    return text.translate(_BN_DIGITS).lower()


def _title(article):
    return article.get("title") or article.get("headline") or ""


def _body(article):
    return article.get("body_text") or article.get("body") or ""


def parse_published(raw):
    """Best-effort datetime (aware, UTC) or None. Never guesses a date."""
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    if not raw or not isinstance(raw, str):
        return None
    text = raw.strip()
    for candidate in (text, text.replace("Z", "+00:00")):
        try:
            dt = datetime.fromisoformat(candidate)
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    try:
        dt = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        return None
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _reference_dt(context):
    ref = (context or {}).get("reference_date")
    if ref is None:
        return None
    if isinstance(ref, datetime):
        return ref if ref.tzinfo else ref.replace(tzinfo=timezone.utc)
    # date or YYYY-MM-DD: treat as end of that day in UTC for age maths
    dt = parse_published(str(ref))
    if dt is not None and len(str(ref).strip()) == 10:
        return dt.replace(hour=23, minute=59, second=59)
    return dt


_PATTERN_CACHE = {}


def _term_pattern(term):
    """EN: word boundaries. BN: start boundary always (ধান must not
    match inside প্রধানমন্ত্রী); short BN terms (<=3 codepoints, e.g.
    জিন, ধান, সার) also need an end boundary so জিন does not match
    জিনিয়াস. Longer BN terms allow suffixes (ব্যাংকের, সংসদে)."""
    if term not in _PATTERN_CACHE:
        if _BN_RE.search(term):
            pattern = r"(?<![\u0980-\u09ff])" + re.escape(term)
            if len(term) <= 3:
                pattern += r"(?![\u0980-\u09ff])"
        else:
            pattern = (r"(?<![a-z0-9])" + re.escape(term)
                       + r"(?![a-z0-9])")
        _PATTERN_CACHE[term] = re.compile(pattern)
    return _PATTERN_CACHE[term]


def _hits(norm_text, terms):
    """Count distinct terms present. EN: word boundary; BN: substring."""
    found = 0
    for term in terms:
        t = _norm(term)
        if not t:
            continue
        if _term_pattern(t).search(norm_text):
            found += 1
    return found


# ---------------------------------------------------------------- node match

class NodeMatcher:
    """Precompiled keyword matcher over a taxonomy node list."""

    def __init__(self, nodes, profile="bcs"):
        self.nodes = list(nodes)
        self.profile = profile
        self.max_weight = max(
            (n.get("profile_weights", {}).get(profile, 0.0)
             for n in self.nodes), default=0.0) or 1.0
        self._patterns = []
        for node in self.nodes:
            kw = node.get("keywords", {})
            en = [(_term_pattern(_norm(t)),
                   re.split(r"[^a-z0-9]+", _norm(t))[0])
                  for t in kw.get("en", []) if t]
            bn = [_term_pattern(_norm(t)) for t in kw.get("bn", []) if t]
            self._patterns.append((node, en, bn))

    def assign(self, title, lead):
        """Return (node_or_None, strength 0-1, weighted_hits).

        Headline hits weigh 3x lead hits. A node needs at least one
        headline hit or two lead hits, so a passing mention in a long
        body cannot claim the story. Ties break by taxonomy order.
        """
        title_n, lead_n = _norm(title), _norm(lead)
        title_tokens = set(_WORD_RE.findall(title_n))
        lead_tokens = set(_WORD_RE.findall(lead_n))
        best, best_score = None, 0.0
        for node, en, bn in self._patterns:
            head_hits = sum(1 for pat, first in en
                            if first in title_tokens
                            and pat.search(title_n)) + \
                sum(1 for pat in bn if pat.search(title_n))
            lead_hits = sum(1 for pat, first in en
                            if first in lead_tokens
                            and pat.search(lead_n)) + \
                sum(1 for pat in bn if pat.search(lead_n))
            # headline-anchored (live decider lesson): a passing
            # mention deep in the body cannot claim the story
            if head_hits == 0 and lead_hits < 3:
                continue
            score = 3.0 * head_hits + min(lead_hits, 4)
            if score > best_score:
                best, best_score = node, score
        if best is None:
            return None, 0.0, 0.0
        return best, _clamp(best_score / 12.0), best_score


# ---------------------------------------------------------------- lexicons

_CONSEQUENCE = [
    "approved", "approves", "passed", "signed", "launched", "banned",
    "appointed", "resigned", "elected", "announced", "ordered",
    "directive", "ordinance", "rate cut", "rate hike", "raised",
    "lowered", "reduced", "increased", "agreement", "treaty",
    "verdict", "ruled", "gazette", "effective from", "takes effect",
    "অনুমোদন", "পাস হয়েছে", "স্বাক্ষর", "উদ্বোধন", "নিষিদ্ধ", "নিযুক্ত",
    "পদত্যাগ", "নির্বাচিত", "ঘোষণা", "নির্দেশ", "অধ্যাদেশ", "চুক্তি",
    "রায় দিয়েছেন", "কার্যকর", "বাড়ানো হয়েছে", "কমানো হয়েছে",
    "নিয়োগ", "বরাদ্দ", "সিদ্ধান্ত", "জারি", "প্রত্যাহার", "স্থগিত",
    "বাতিল", "চালু", "বন্ধের নির্দেশ", "সমঝোতা", "প্রস্তাব গৃহীত",
]
_ACTOR_TIERS = [
    (1.0, ["prime minister", "chief adviser", "president of bangladesh",
           "bangladesh bank governor", "un secretary-general",
           "প্রধানমন্ত্রী", "প্রধান উপদেষ্টা", "রাষ্ট্রপতি", "গভর্নর"]),
    (0.85, ["minister", "chief justice", "election commission",
            "cabinet", "parliament", "supreme court", "imf", "world bank",
            "মন্ত্রী", "প্রধান বিচারপতি", "নির্বাচন কমিশন", "মন্ত্রিসভা",
            "সংসদ", "সুপ্রিম কোর্ট"]),
    (0.65, ["ministry", "commission", "high court", "university",
            "directorate", "authority", "board", "মন্ত্রণালয়", "কমিশন",
            "হাইকোর্ট", "বিশ্ববিদ্যালয়", "অধিদপ্তর", "কর্তৃপক্ষ"]),
    (0.45, ["company", "bank", "ngo", "association", "federation",
            "কোম্পানি", "ব্যাংক", "এনজিও", "সমিতি", "ফেডারেশন"]),
]
_ATTRIBUTION = ["said", "according to", "told reporters", "stated",
                "বলেছেন", "জানিয়েছেন", "অনুযায়ী", "মতে"]
_CRIME = ["murder", "killed", "arrested", "robbery", "rape", "stabbed",
          "shot dead", "accident", "crash", "detained", "seized",
          "হত্যা", "নিহত", "গ্রেপ্তার", "ডাকাতি", "ধর্ষণ", "ছুরিকাঘাত",
          "গুলিতে", "দুর্ঘটনা", "আটক", "জব্দ"]
_INSTRUMENT = ["ordinance", "law", "commission", "court directive",
               "policy", "gazette", "অধ্যাদেশ", "আইন", "কমিশন",
               "আদালতের নির্দেশ", "নীতি", "গেজেট"]
_CELEBRITY = ["actor", "actress", "singer", "film star", "celebrity",
              "influencer", "tiktoker", "youtuber", "model",
              "অভিনেতা", "অভিনেত্রী", "গায়ক", "গায়িকা", "তারকা",
              "ইনফ্লুয়েন্সার", "মডেল"]
_SPORTS_FIXTURE = ["won by", "wickets", "beat", "defeated", "fixture",
                   "kick-off", "kickoff", "match preview", "squad announced",
                   "উইকেটে জয়", "হারিয়েছে", "ম্যাচে জয়", "একাদশ ঘোষণা"]
_SPORTS_MAJOR = ["world cup", "olympics", "asian games", "champion",
                 "gold medal", "world record", "বিশ্বকাপ", "অলিম্পিক",
                 "চ্যাম্পিয়ন", "স্বর্ণপদক", "বিশ্ব রেকর্ড"]
_OPINION = ["opinion", "editorial", "column", "commentary", "i think",
            "should resign", "মতামত", "সম্পাদকীয়", "কলাম", "মন্তব্য"]
_AGENCY = ["reuters", "associated press", "afp", "xinhua", "tass",
           "—ap", "(ap)", "agency report"]
_AGGREGATORS = {"msn", "yahoo", "aol", "google news", "flipboard"}
_CLICKBAIT = ["you won't believe", "you wont believe", "shocking",
              "what happens next", "will leave you", "jaw-dropping",
              "চমকে যাবেন", "অবিশ্বাস্য", "যা ঘটল"]
_LISTICLE = ["things to know", "ways to", "reasons why", "top 10",
             "top 5", "best places", "জেনে নিন", "টি উপায়"]
_BD_PLACES = ["bangladesh", "dhaka", "chattogram", "chittagong", "khulna",
              "rajshahi", "sylhet", "barishal", "rangpur", "mymensingh",
              "বাংলাদেশ", "ঢাকা", "চট্টগ্রাম", "খুলনা", "রাজশাহী",
              "সিলেট", "বরিশাল", "রংপুর", "ময়মনসিংহ"]
_REGION = ["india", "pakistan", "nepal", "bhutan", "sri lanka", "myanmar",
           "south asia", "ভারত", "পাকিস্তান", "নেপাল", "ভুটান",
           "শ্রীলঙ্কা", "মিয়ানমার", "দক্ষিণ এশিয়া"]
_NOVELTY_WORDS = ["first", "record", "new", "launches", "historic",
                  "প্রথম", "রেকর্ড", "নতুন", "ঐতিহাসিক"]


def _is_slug_headline(title):
    t = (title or "").strip()
    if not t:
        return True
    if " " not in t and ("-" in t or "_" in t):
        return True
    tokens = t.split()
    hyphenated = sum(1 for tok in tokens if tok.count("-") >= 2)
    return bool(tokens) and hyphenated / len(tokens) >= 0.8


def extract_features(article, context=None):
    """Section 6 vector for one article dict.

    context keys (all optional): profile, nodes, matcher, weights,
    reference_date, cluster_size, corroborating_sources,
    duplicate_event (bool).
    Returns dict with schema_version, article_id, node_id,
    node_strength, features (fixed order), hard_rejects, score, tier.
    Hard-rejected articles still get a vector; score is forced to 0
    and tier to "reject" so they can never be selected by score alone.
    """
    context = context or {}
    profile = context.get("profile", "bcs")
    matcher = context.get("matcher")
    if matcher is None:
        matcher = NodeMatcher(context.get("nodes") or load_taxonomy(profile),
                              profile)
    weights = validate_weights(context.get("weights")
                               or DEFAULT_POSITIVE_WEIGHTS)

    title, body = _title(article), _body(article)
    summary = article.get("summary") or ""
    lead = (title + " " + summary + " " + body[:1200]).strip()
    head = (title + " " + summary + " " + body[:300]).strip()
    lead_n, title_n, head_n = _norm(lead), _norm(title), _norm(head)
    published = parse_published(article.get("published")
                                or article.get("date"))
    ref = _reference_dt(context)
    age_hours = None
    if published is not None and ref is not None:
        age_hours = (ref - published).total_seconds() / 3600.0

    node, node_strength, _ = matcher.assign(title, lead)

    # ---- hard rejects (fixed order)
    hard = []
    if not body.strip():
        hard.append("no_body")
    elif len(body.strip()) < MIN_BODY_CHARS:
        hard.append("body<300")
    if node is None:
        hard.append("no_node")
    if published is None:
        hard.append("undated")
    if context.get("duplicate_event") or article.get("duplicate_of") \
            or article.get("is_duplicate"):
        hard.append("duplicate_event")
    if _is_slug_headline(title):
        hard.append("slug_headline")
    hard = [h for h in HARD_REJECTS if h in hard]

    # ---- positives
    numbers = [n for n in _NUMBER_RE.findall(lead_n)
               if not re.fullmatch(r"(?:19|20)\d\d", n.strip())]
    title_numbers = _NUMBER_RE.findall(title_n)
    head_numbers = {n.strip() for n in _NUMBER_RE.findall(head_n)
                    if not re.fullmatch(r"(?:19|20)\d\d", n.strip())}
    specificity = _clamp(0.16 * min(len(head_numbers), 4)
                         + (0.25 if title_numbers else 0.0))

    consequence = _clamp(0.34 * _hits(head_n, _CONSEQUENCE)
                         + 0.12 * _hits(lead_n, _CONSEQUENCE)
                         + (0.15 if title_numbers else 0.0))

    actor_tier = 0.1
    for tier_value, terms in _ACTOR_TIERS:
        if _hits(head_n, terms):
            actor_tier = tier_value
            break

    if node is not None:
        node_weight = _clamp(
            (node.get("profile_weights", {}).get(profile, 0.0)
             / matcher.max_weight) * (0.4 + 0.6 * node_strength))
        days = node.get("durability_days", 365)
        durability = _clamp(days / (days + 365.0))
    else:
        node_weight, durability = 0.0, 0.2
    if _hits(head_n, _INSTRUMENT):
        durability = _clamp(durability + 0.1)

    if age_hours is None:
        novelty = 0.3 if published is not None else 0.0
    elif age_hours < 0:
        novelty = 0.6          # future-dated: suspicious, not fresh
    elif age_hours <= 12:
        novelty = 1.0
    elif age_hours <= 24:
        novelty = 0.85
    elif age_hours <= 72:
        novelty = 0.65
    elif age_hours <= 24 * 7:
        novelty = 0.45
    elif age_hours <= 24 * 30:
        novelty = 0.25
    else:
        novelty = 0.1
    if _hits(title_n, _NOVELTY_WORDS):
        novelty = _clamp(novelty + 0.1)

    quotes = body.count('"') + body.count("“") + body.count("‘")
    verifiability = _clamp(
        0.09 * min(len(numbers), 4)
        + (0.2 if _hits(head_n, _ATTRIBUTION) else 0.0)
        + (0.12 if quotes >= 2 else 0.0)
        + (0.05 if article.get("url") else 0.0)
        + (0.05 if len(body) >= 800 else 0.0))

    body_len = len(body.strip())
    if body_len == 0:
        buildability = 0.0
    else:
        length_score = _clamp(body_len / 2500.0) if body_len <= 6000 \
            else _clamp(1.0 - (body_len - 6000) / 20000.0)
        sentences = len(re.findall(r"[.!?।]", body))
        bn_headline = len(_BN_RE.findall(title)) > 10
        buildability = _clamp(
            0.5 * length_score
            + 0.15 * _clamp(sentences / 12.0)
            + (0.05 if bn_headline else 0.0)   # convertibility evidence:
            # Bengali-source items carry real BN headline/summary text
            # (maybe_promotion.py, 2026-12-19)
            + (0.1 if numbers else 0.0)
            - (0.3 if "\ufffd" in body else 0.0))

    sources = context.get("corroborating_sources")
    if sources is None:
        sources = context.get("cluster_size", article.get("cluster_size", 1))
    try:
        sources = int(sources)
    except (TypeError, ValueError):
        sources = 1
    corroboration = _clamp(0.25 + 0.25 * max(0, sources - 1))

    if _hits(title_n, _BD_PLACES):
        geography = 1.0
    elif _hits(lead_n, _BD_PLACES):
        geography = 0.8
    elif node is not None and node["id"].startswith(("BD-", "BNK-")):
        geography = 0.7
    elif _hits(lead_n, _REGION):
        geography = 0.5
    elif node is not None and node["id"].startswith("INT-"):
        geography = 0.4
    else:
        geography = 0.15

    # ---- penalties (strength 0-1; weight applied in score)
    crime_hits = _hits(lead_n, _CRIME)
    crime = _clamp(0.5 * crime_hits) if crime_hits and \
        not _hits(head_n, _INSTRUMENT) else 0.0

    celebrity = _clamp(0.5 * _hits(lead_n, _CELEBRITY))
    if node is not None and node["id"] == "PEOPLE" and \
            _hits(lead_n, ["nobel", "award", "appointed", "নোবেল",
                           "পুরস্কার", "নিযুক্ত"]):
        celebrity *= 0.4

    fixture = _clamp(0.5 * _hits(lead_n, _SPORTS_FIXTURE))
    if _hits(lead_n, _SPORTS_MAJOR):
        fixture *= 0.3

    opinion = 1.0 if _hits(lead_n, _OPINION) and not numbers else 0.0

    source_name = _norm(article.get("source") or "")
    syndicated = 0.0
    if source_name in _AGGREGATORS:
        syndicated = 0.8
    if _hits(_norm(body[:800]), _AGENCY):
        syndicated = max(syndicated, 0.7)

    listicle = 1.0 if _hits(title_n, _LISTICLE) or re.match(
        r"^\d+\s+(things|ways|reasons|tips|places|facts)\b", title_n) \
        else 0.0

    clickbait = _clamp(0.5 * _hits(title_n, _CLICKBAIT)
                       + (0.3 if title.strip().endswith("?") else 0.0)
                       + (0.3 if title.count("!") >= 1 else 0.0))

    if age_hours is None:
        stale = 0.5 if published is None else 0.0
    elif age_hours <= 72:
        stale = 0.0
    elif age_hours <= 24 * 7:
        stale = 0.3
    elif age_hours <= 24 * 30:
        stale = 0.7
    else:
        stale = 1.0

    values = {
        "node_weight": node_weight, "specificity": specificity,
        "consequence": consequence, "actor_tier": actor_tier,
        "durability": durability, "novelty": novelty,
        "verifiability": verifiability, "buildability": buildability,
        "corroboration": corroboration, "geography": geography,
        "crime_without_instrument": crime, "celebrity": celebrity,
        "sports_fixture": fixture, "opinion_without_number": opinion,
        "syndicated_copy": syndicated, "listicle": listicle,
        "clickbait": clickbait, "stale": stale,
    }
    features = {name: round(_clamp(values[name]), 6)
                for name in FEATURE_ORDER}
    score = 0.0 if hard else round(score_features(features, weights), 6)
    # Master Architect (ADR-0008): authority tier + information
    # density ride alongside the canonical vector (schema unchanged);
    # p1_selection blends/penalises at sort time, so weight 0 /
    # penalty 0 reproduce incumbent sorting exactly.
    from master_architect import article_authority, density_score
    _auth_tier, _auth_value = article_authority(article)
    return {
        "authority": _auth_value,
        "authority_tier": _auth_tier,
        "density": density_score(
            {"headline": title, "summary": summary}),
        "schema_version": SCHEMA_VERSION,
        "article_id": article.get("id", ""),
        "node_id": node["id"] if node else None,
        "legacy_topic": node.get("legacy_topic") if node else None,
        "node_strength": round(node_strength, 6),
        "features": features,
        "hard_rejects": hard,
        "score": score,
        "tier": "reject" if hard else tier_for_score(score),
    }
