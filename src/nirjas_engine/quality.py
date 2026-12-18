"""Explainable review priority for already permitted text. Never an approval."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timedelta, timezone

from .canonical import sha256_fingerprint

WQI_WEIGHTS = {
    "length_check": 20,
    "keyword_relevance": 30,
    "source_reliability": 20,
    "formatting_clean": 15,
    "recency": 15,
}

# Count a concept only once, even if both languages are present.
TOPICS = (
    {"বাংলাদেশ", "বাংলাদেশের", "bangladesh"},
    {"শিক্ষা", "শিক্ষার", "education", "university", "বিশ্ববিদ্যালয়"},
    {"পরীক্ষা", "পরীক্ষার", "বিসিএস", "exam", "exams", "bcs"},
    {"অর্থনীতি", "ব্যাংক", "বাজেট", "economy", "bank", "budget"},
    {"সংসদ", "সংবিধান", "নির্বাচন", "parliament", "constitution", "election"},
)


def normalized(text: str) -> str:
    # Preserve combining marks, numbers, punctuation and case in identity.
    return unicodedata.normalize("NFC", " ".join(text.split()))


def fingerprint(text: str) -> str:
    return sha256_fingerprint(normalized(text))


def check_rank(value: float) -> None:
    if type(value) not in (int, float) or not 0 <= value <= 1:
        raise ValueError("invalid_rank")


def publication_time(value: str | datetime | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError("invalid_publication_time")
    return value.astimezone(timezone.utc)


def score_parts(text: str, rank: float, published_at: datetime | None, now: datetime) -> dict:
    check_rank(rank)
    clean = normalized(text)
    # Python's \w excludes Bangla dependent vowels. Keep Unicode marks in words.
    words = "".join(
        c if unicodedata.category(c)[0] in "LMN" else " " for c in clean.casefold()
    ).split()
    unique = set(words)
    if not any(word[0].isalnum() for word in unique):
        raise ValueError("empty_content")
    hits = sum(bool(unique & topic) for topic in TOPICS)
    age = now - published_at if published_at is not None else None
    freshness = 0
    if age is not None and timedelta(0) <= age < timedelta(days=3):
        freshness = WQI_WEIGHTS["recency"] if age < timedelta(days=1) else 7

    # Repeated boilerplate should not earn length or formatting credit.
    substantial = len(unique) >= 30 and len(clean) > 500
    readable = len(unique) >= 12 and len(clean) > 200
    noisy = bool(re.search(r"[\x00-\x08\x0b-\x1f\ufffd]|<[^>]{1,256}>", clean))
    repetitive = len(words) >= 20 and len(unique) * 10 < len(words)
    return {
        "length_check": WQI_WEIGHTS["length_check"] if substantial else 10 if readable else 0,
        "keyword_relevance": round(WQI_WEIGHTS["keyword_relevance"] * hits / len(TOPICS)),
        "source_reliability": round(rank * WQI_WEIGHTS["source_reliability"], 2),
        "formatting_clean": 0 if noisy or repetitive else WQI_WEIGHTS["formatting_clean"],
        "recency": freshness,
    }
