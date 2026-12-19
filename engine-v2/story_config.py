#!/usr/bin/env python3
"""Story-count configuration (2026-12-19 expansion, Rudro's order).

Daily stories go 15 -> target 30, up to 50 only when the material
supports it, never padded. The numbers here are the ONE place the
target/range live; step7 (page), convert_to_app (edition) and
publish_v2 (gate check 2) all read them so the three cannot drift.

Semantics:
  * TARGET counts TOTAL edition stories including the 1 editorial
    story (the old shape was 14 news + 1 editorial = 15). The page
    therefore carries TARGET-1 news items when the editorial slot is
    filled, TARGET news items when it is empty.
  * MIN is the publishable floor (the old gate floor, 12): an
    edition below it fails the gate exactly as before. A day whose
    quality pool cannot fill the target publishes fewer (down to
    MIN) with the shortfall on record -- never weak/duplicate
    padding to reach the target.
  * MAX is the hard ceiling (50): selection never exceeds it even
    if the pool is deep.
  * The per-topic balance cap scales with the target so one topic
    cannot flood a bigger edition either: max(3, ceil(news/5))
    (14 news -> 3, the old cap; 29 news -> 6; 49 news -> 10).

Knobs (environment, read fresh on every call so a retry can change
them without a code edit):
  NIRJAS_STORY_TARGET  total stories incl. editorial (default 30)
  NIRJAS_STORY_MIN     publishable floor (default 12)
  NIRJAS_STORY_MAX     hard ceiling (default 50)
Invalid values fall back to the defaults; values are clamped to
MIN <= TARGET <= MAX and 1 <= MIN <= MAX <= 50. Rollback to the
pre-expansion shape is NIRJAS_STORY_TARGET=15 (14 news + editorial,
topic cap 3) -- no code change needed.

Quality floor is unchanged: selection still takes only Step-3
"keep" items that survived Step 5, in the existing rank order,
under the topic cap and cross-language dedupe. Expansion only
widens how many of those already-qualified items are carried.
"""
import math
import os

DEFAULT_TARGET = 30
DEFAULT_MIN = 12
DEFAULT_MAX = 50
HARD_MAX = 50


def _env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return default


def story_range():
    """(min_stories, target_stories, max_stories), clamped + sane."""
    lo = _env_int("NIRJAS_STORY_MIN", DEFAULT_MIN)
    hi = _env_int("NIRJAS_STORY_MAX", DEFAULT_MAX)
    target = _env_int("NIRJAS_STORY_TARGET", DEFAULT_TARGET)
    hi = max(1, min(HARD_MAX, hi))
    lo = max(1, min(hi, lo))
    target = max(lo, min(hi, target))
    return lo, target, hi


def news_target(editorial_filled=True):
    """News items for the page: total target minus the editorial."""
    _lo, target, _hi = story_range()
    return max(1, target - 1) if editorial_filled else target


def topic_cap(news_items=None):
    """Per-topic balance cap scaled to the edition size."""
    if news_items is None:
        news_items = news_target(True)
    return max(3, math.ceil(max(1, int(news_items)) / 5))


def describe():
    lo, target, hi = story_range()
    return {
        "min_stories": lo,
        "target_stories": target,
        "max_stories": hi,
        "news_target_with_editorial": news_target(True),
        "topic_cap": topic_cap(),
    }
