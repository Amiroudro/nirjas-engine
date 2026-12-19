#!/usr/bin/env python3
"""Cross-language event fingerprint (Phase 4).

The Phase 3 clusterer groups same-event articles by text similarity,
which never matches a Bangla headline against an English one — so the
Spanish election reached the 30 Nov 2026 page twice (a984 Bangla +
a122 English) under two different wrong topics. This module fingerprints
an event WITHOUT text similarity: (country, event-kind, edition date),
where the country is recognised in English AND Bangla and the kind
comes from a small bilingual keyword set.

Design (deliberately conservative — a false dedupe deletes a real
story, a missed dedupe only duplicates one):
  * A fingerprint fires only when BOTH a country and an event kind
    are found in the headline + lead (first 200 words).
  * Kinds are narrow: election, treaty-signing, summit, disaster
    with a named place, central-bank decision. Two different events
    in the same country on the same day with the same narrow kind
    are treated as one event — for elections that is right (one
    country holds one general election per day); the kinds are
    narrow enough that a football match and an election never
    share a fingerprint.
  * No country / no kind -> no fingerprint (None): the item is
    never deduped on a guess.
  * Bangladesh itself is excluded: domestic stories already cluster
    in the same script, and a (Bangladesh, election) fingerprint
    would wrongly merge distinct domestic election stories.

Used by Step 7 (build_page): after ranking, before the balance cap,
a lower-ranked item whose fingerprint matches a higher-ranked kept
item is deferred to the maybe list, with the reason recorded on the
page ("cross_language_deduped"). The page then holds distinct
events, not just distinct articles.

Stdlib only. No network, no translation service — the country map
is a fixed bilingual table below.
"""
import re
import unicodedata

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")


def _norm(text):
    if not text:
        return ""
    return unicodedata.normalize("NFC", str(text)).translate(
        _BN_DIGITS).lower()


# Country name in English and Bangla (romanised + script). Only
# countries that appear in the news feed regularly; the map is
# data, not a claim — a missing country simply yields no
# fingerprint, never a wrong one.
COUNTRIES = {
    "spain": ["spain", "spanish", "স্পেন"],
    "france": ["france", "french", "ফ্রান্স"],
    "germany": ["germany", "german", "জার্মানি"],
    "italy": ["italy", "italian", "ইতালি"],
    "united kingdom": ["united kingdom", "britain", "british", "uk",
                       "যুক্তরাজ্য", "ব্রিটেন"],
    "united states": ["united states", "u.s.", "usa", "america", "trump", "ট্রাম্প",
                      "american", "যুক্তরাষ্ট্র", "মার্কিন", "আমেরিকা"],
    "india": ["india", "indian", "ভারত"],
    "pakistan": ["pakistan", "pakistani", "পাকিস্তান"],
    "china": ["china", "chinese", "চীন"],
    "russia": ["russia", "russian", "রাশিয়া"],
    "japan": ["japan", "japanese", "জাপান"],
    "turkey": ["turkey", "turkiye", "turkish", "তুরস্ক"],
    "iran": ["iran", "iranian", "ইরান"],
    "israel": ["israel", "israeli", "ইসরায়েল"],
    "ukraine": ["ukraine", "ukrainian", "ইউক্রেন"],
    "australia": ["australia", "australian", "অস্ট্রেলিয়া"],
    "canada": ["canada", "canadian", "কানাডা"],
    "brazil": ["brazil", "brazilian", "ব্রাজিল"],
    "sri lanka": ["sri lanka", "শ্রীলঙ্কা"],
    "nepal": ["nepal", "নেপাল"],
    "myanmar": ["myanmar", "burma", "মিয়ানমার"],
    "thailand": ["thailand", "থাইল্যান্ড"],
    "malaysia": ["malaysia", "মালয়েশিয়া"],
    "indonesia": ["indonesia", "ইন্দোনেশিয়া"],
    "saudi arabia": ["saudi arabia", "saudi", "সৌদি আরব"],
    "egypt": ["egypt", "egyptian", "মিশর"],
    "south africa": ["south africa", "দক্ষিণ আফ্রিকা"],
    "kenya": ["kenya", "কেনিয়া"],
    "nigeria": ["nigeria", "নাইজেরিয়া"],
    "argentina": ["argentina", "আর্জেন্টিনা"],
    "mexico": ["mexico", "মেক্সিকো"],
    "south korea": ["south korea", "কোরিয়া"],
    "north korea": ["north korea", "উত্তর কোরিয়া"],
    "vietnam": ["vietnam", "ভিয়েতনাম"],
    "philippines": ["philippines", "ফিলিপাইন"],
    "netherlands": ["netherlands", "dutch", "নেদারল্যান্ডস"],
    "belgium": ["belgium", "বেলজিয়াম"],
    "switzerland": ["switzerland", "সুইজারল্যান্ড"],
    "austria": ["austria", "অস্ট্রিয়া"],
    "greece": ["greece", "গ্রিস"],
    "poland": ["poland", "পোল্যান্ড"],
    "portugal": ["portugal", "পর্তুগাল"],
    "sweden": ["sweden", "সুইডেন"],
    "norway": ["norway", "নরওয়ে"],
    "denmark": ["denmark", "ডেনমার্ক"],
    "finland": ["finland", "ফিনল্যান্ড"],
    "ireland": ["ireland", "আয়ারল্যান্ড"],
}

# Event kinds: bilingual keyword sets. "election" covers a general
# election, a parliamentary election and a vote count; "vote" alone
# is too broad (a UN vote, a board vote), so it only counts with an
# election word or a parliament word nearby — handled by requiring
# the kind's keyword to appear in the headline/lead at all, and by
# the country requirement: a (Spain, election) pair is one event.
EVENT_KINDS = {
    "election": ["election", "elections", "electoral", "নির্বাচন",
                 "parliamentary election", "general election",
                 "সংসদ নির্বাচন", "সাধারণ নির্বাচন"],
    "treaty": ["treaty signed", "treaty sealed", "peace deal",
               "চুক্তি স্বাক্ষর", "শান্তি চুক্তি"],
    "summit": ["summit", "শীর্ষ সম্মেলন", "সম্মেলন"],
    "disaster": ["earthquake", "cyclone", "flood", "ভূমিকম্প",
                 "ঘূর্ণিঝড়", "বন্যা"],
    "central-bank": ["policy rate", "interest rate cut",
                     "interest rate hike", "নীতি সুদহার",
                     "repo rate", "রেপো রেট"],
    # 2026-12-19: same veto event entered an edition 3x across
    # languages (EN/BN/EN) through the replacement pool.
    "veto": ["veto", "vetoes", "vetoed", "ভেটো"],
    "deployment": ["platoons deployed", "platoon deployed",
                   "প্লাটুন মোতায়েন", "সেনা মোতায়েন"],
}


def _word_hit(text_norm, term):
    """Word-aware containment for ASCII terms; substring for Bangla
    (Bangla has no word boundaries in the same sense)."""
    if not term:
        return False
    if term.isascii():
        return re.search(r"\b" + re.escape(term) + r"\b",
                         text_norm) is not None
    return term in text_norm


def find_country(text):
    """Canonical country key, or "" when none is named."""
    tn = _norm(text)
    for key, names in COUNTRIES.items():
        if any(_word_hit(tn, n) for n in names):
            return key
    return ""


def find_event_kind(text):
    """Event-kind key, or "" when none is named."""
    tn = _norm(text)
    for key, terms in EVENT_KINDS.items():
        if any(_word_hit(tn, t) for t in terms):
            return key
    return ""


def fingerprint(item, date=""):
    """(country, kind, date) for an item dict, or None.

    Text is headline + first 200 words of the body (the lead — the
    same window Step 3 scores on). Bangladesh is excluded (same-
    script clustering already handles domestic duplicates).
    """
    text = ((item.get("headline") or item.get("title") or "") + " "
            + " ".join(((item.get("body_text") or "")).split()[:200]))
    country = find_country(text)
    if not country:
        return None
    kind = find_event_kind(text)
    if not kind:
        return None
    return (country, kind, date or item.get("date", "") or "")


def dedupe_ranked(ranked_norms, date=""):
    """Drop cross-language duplicates from a ranked list.

    ``ranked_norms``: Step 7 normalised items in rank order (each
    carries headline/body_text/date). Returns (kept, deduped) where
    deduped is [{id, fingerprint, duplicate_of}] in rank order.
    The first (highest-ranked) item per fingerprint wins; later
    items sharing it are deferred, never deleted silently.
    """
    seen = {}
    kept, deduped = [], []
    for norm in ranked_norms:
        fp = fingerprint(norm, date=date)
        if fp is None:
            kept.append(norm)
            continue
        if fp in seen:
            deduped.append({
                "id": norm.get("id", ""),
                "fingerprint": list(fp),
                "duplicate_of": seen[fp],
            })
            continue
        seen[fp] = norm.get("id", "")
        kept.append(norm)
    return kept, deduped
