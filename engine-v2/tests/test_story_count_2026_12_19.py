#!/usr/bin/env python3
"""Story-count repair tests (2026-12-19): headline fallbacks,
EN-from-BN composition, maybe promotion ordering, duplicate guard
fingerprint. Run: python tests/test_story_count_2026_12_19.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sentence_composer as sc
from maybe_promotion import promote_maybe, is_bn_headline
from event_fingerprint import fingerprint

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)

# EN headline from BN headline parse (direction + % + noun)
h = sc.compose_headline_en_from_bn(
    [{"quote": "ইউরোপের বাজারে ১০ মাসে পোশাক রপ্তানি কমেছে ৯.২৫ শতাংশ",
      "value": "10", "unit": ""}],
    "ইউরোপের বাজারে ১০ মাসে পোশাক রপ্তানি কমেছে ৯.২৫ শতাংশ")
check("BN headline parse exports fall", h == "Exports fall 9.25%", h)

# Time-unit value never headline number; age never headline
h2 = sc.compose_headline_en_from_bn(
    [{"quote": "ফুয়ারা খাতুন (৪০) নামে এক নারী", "value": "40", "unit": ""}],
    "দ্বিতীয় বিয়ের পর প্রথম স্ত্রীর মৃত্যু")
check("age fact no headline", h2 == "", h2)

# Proper nouns transliterated, no Latin left in BN label phrase
t = sc.translate_phrase_en_to_bn("Oman returnee")
check("Oman transliterated", "Oman" not in t and "ওমান" in t, t)
t2 = sc.translate_phrase_en_to_bn("Border Guard Bangladesh platoons")
check("BGB phrase BN", "Border" not in t2, t2)

# EN sentence from BN direction %
s = sc.compose_sentence_en_from_bn(
    {"quote": "রপ্তানি আয় কমেছে ৯.২৫ শতাংশ।", "value": "9.25", "unit": "%"})
check("EN sentence direction %", "fell" in s and "9.25" in s, s)

# Time label never subject
s2 = sc.compose_sentence_en_from_bn(
    {"quote": "১০ মাসে কমেছে ৯.২৫ শতাংশ।", "value": "10", "unit": ""})
check("months not subject", "Months fell" not in s2, s2)

# Veto fingerprint cross-language
fp_en = fingerprint({"headline": "Congress overrides Trump veto",
                     "body_text": "Trump veto override vote"}, date="2026-12-19")
fp_bn = fingerprint({"headline": "ট্রাম্পের ভেটো বাতিল",
                     "body_text": "মার্কিন কংগ্রেসে ভেটো বাতিলের ভোট"},
                    date="2026-12-19")
check("veto fingerprint matches EN/BN", fp_en is not None and fp_en == fp_bn,
      f"{fp_en} vs {fp_bn}")

# Maybe promotion ordering: score desc, BN first within score,
# topic parsed from reason, body required
check("is_bn_headline", is_bn_headline("ঢাকা বিশ্ববিদ্যালয়ে ভর্তি পরীক্ষা"))
items, records, tried = promote_maybe(
    [{"id": "x1", "decision": "maybe", "total_score": 7,
      "reason": "strong match: x (BD-GOV) [4-dim total 7/12]"}],
    {"x1": {"id": "x1", "title": "Test", "url": "https://e.com",
            "source": "S", "body_text": "", "published": ""}},
    5, lambda h, f: h, lambda r: "2026-12-19")
check("promotion skips no-body", items == [] and tried == 0)

print()
if fails:
    print("FAILURES:", fails)
    raise SystemExit(1)
print("ALL PASS")
