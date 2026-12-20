#!/usr/bin/env python3
"""P2 slice A tests (2026-12-20): English-from-Bengali composition
root-fix in sentence_composer.py.

Reproduced defects (pool300 Dec19/20 app-format data):
- 'There are 9 district' / '539 hospital' / '20 conference' /
  'There are 1 seats' — bare-count singular + plural verb.
- 'The District/Farmers/Death/Days is currently around ...' —
  range frame firing for any label.
- 'Bangladesh falls 75' / 'Number rises 200' / 'Preparations rise
  130' / 'District rises 12' / 'Earthquake rises 8' / 'Bangladesh
  exceeds 12 lakh' / 'Inflation falls 5' — direction headline
  subject picked by longest-noun-anywhere, bare number, no %/unit.
- 'Water rises 54%' (oil rose) / 'Plant rises 3' — subject/value
  mismatch.

Each fixture asserts the fixed output or abstention (''); good
cases (Exports fall 9.25%, seats won, votes cast) stay unchanged.
Run: python3 tests/test_p2_en_composition.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sentence_composer as sc

fails = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name
          + (f" -- {detail}" if detail and not ok else ""))
    if not ok:
        fails.append(name)


def S(quote, value, unit="", **kw):
    fact = {"quote": quote, "value": value, "unit": unit}
    fact.update(kw)
    return sc.compose_sentence_en_from_bn(fact)


def H(quote, value, unit="", headline=""):
    return sc.compose_headline_en_from_bn(
        [{"quote": quote, "value": value, "unit": unit}], headline)


# --- 1. Pluralization / agreement in bare-count frames ----------
check("9 districts", S("৯টি জেলা রয়েছে।", "9")
      == "There are 9 districts.")
check("539 hospitals", S("দেশে ৫৩৯টি হাসপাতাল রয়েছে।", "539")
      == "There are 539 hospitals.")
check("20 conferences", S("২০টি সম্মেলন অনুষ্ঠিত হবে।", "20")
      == "There are 20 conferences.")
check("5 universities", S("৫টি বিশ্ববিদ্যালয় রয়েছে।", "5")
      == "There are 5 universities.")
check("3 cities", S("৩টি শহর রয়েছে।", "3")
      == "There are 3 cities.")
check("1 seat singular", S("১টি আসন খালি রয়েছে।", "1")
      == "There is 1 seat.")
check("1 hospital singular", S("১টি হাসপাতাল রয়েছে।", "1")
      == "There is 1 hospital.")
check("1 university singular", S("১টি বিশ্ববিদ্যালয় রয়েছে।", "1")
      == "There is 1 university.")
check("people irregular unchanged", S("৫ জন মানুষ এসেছেন।", "5")
      == "There are 5 people.")
check("women irregular unchanged", S("৫ জন নারী এসেছেন।", "5")
      == "There are 5 women.")
check("already-plural seats unchanged",
      S("৪৯টি আসন রয়েছে।", "49") == "There are 49 seats.")
check("locative district abstains",
      S("৯ জেলায় শৈত্যপ্রবাহ বইছে।", "9") == "")
check("pluralize helper irregulars",
      sc._pluralize_en_label("police") == "police"
      and sc._pluralize_en_label("children") == "children"
      and sc._pluralize_en_label("district") == "districts"
      and sc._pluralize_en_label("business") == "businesses")

# --- 2. Range frame: measurable + % context only ----------------
check("range district abstains",
      S("জেলায় তাপমাত্রা ২০ থেকে ২৫ ডিগ্রি।", "20") == "")
check("range farmers abstains", S("কৃষক ৬ থেকে ৭ লাখ।", "6") == "")
check("range death abstains", S("মৃত্যু ২৫ থেকে ৪০ জন।", "25") == "")
check("range days abstains", S("দিন ৩০০ থেকে ৪০০।", "300") == "")
check("range tax-GDP kept",
      S("কর-জিডিপি অনুপাত ৭ থেকে ৮ শতাংশ।", "7", "%")
      == "The Tax-GDP ratio is currently around 7 to 8%.")
check("range plural verb agreement",
      S("রিজার্ভ ৭ থেকে ৮ শতাংশ।", "7", "%")
      == "The Reserves are currently around 7 to 8%.")
check("range measurable without % abstains",
      S("প্রবৃদ্ধি ৪ থেকে ৫।", "4") == "")

# --- 3. Direction headline: governing subject + %/unit ----------
check("Bangladesh falls 75 abstains",
      H("বাংলাদেশে হার কমেছে ৭৫।", "75",
        headline="বাংলাদেশে হার কমেছে ৭৫") == "")
check("Number rises 200 abstains",
      H("সংখ্যা বেড়েছে ২০০।", "200",
        headline="সংখ্যা বেড়েছে ২০০") == "")
check("Number rises % still generic abstains",
      H("সংখ্যা বেড়েছে ২০ শতাংশ।", "20", "%") == "")
check("Preparations rise 130 bare abstains",
      H("প্রস্তুতি বেড়েছে ১৩০।", "130") == "")
check("District rises 12 abstains",
      H("জেলায় বেড়েছে ১২।", "12") == "")
check("Earthquake rises 8 abstains",
      H("ভূমিকম্প বেড়েছে ৮।", "8") == "")
check("Bangladesh exceeds lakh -> governing population",
      H("বাংলাদেশে জনসংখ্যা ১২ লাখ ছাড়িয়েছে।", "12")
      == "Population exceeds 12 lakh")
check("Inflation falls 5 bare abstains",
      H("মূল্যস্ফীতি কমেছে ৫।", "5") == "")
check("Inflation falls 5% fixed",
      H("মূল্যস্ফীতি কমেছে ৫ শতাংশ।", "5")
      == "Inflation falls 5%")
check("Water/oil mismatch -> Oil rises",
      H("তেলের দাম বেড়েছে ৫৪ শতাংশ, পানির সরবরাহ স্বাভাবিক।",
        "54", "%", headline="পানির দাম নিয়ে আলোচনা")
      == "Oil rises 54%")
check("Plant rises 3 abstains", H("কেন্দ্র বেড়েছে ৩।", "3") == "")
check("bare rate abstains", H("হার বেড়েছে ২ শতাংশ।", "2", "%")
      == "")
check("qualified interest rate works",
      H("সুদের হার বেড়েছে ২ শতাংশ।", "2", "%")
      == "Interest rate rises 2%")
check("place modifier, inflation subject",
      H("বাংলাদেশে মূল্যস্ফীতি কমেছে ৫ শতাংশ।", "5", "%")
      == "Inflation falls 5%")
check("deaths plural subject + verb",
      H("মৃত্যু বেড়েছে ২৫ শতাংশ।", "25", "%")
      == "Deaths rise 25%")
check("explicit unit exceeds kept",
      H("রিজার্ভ ছাড়িয়েছে ১২ বিলিয়ন ডলার।", "12")
      == "Reserves exceed 12 billion")

# --- 4. Sentence direction-%: subject governs the value ---------
check("market/exports -> Exports fell",
      S("ইউরোপের বাজারে পোশাক রপ্তানি কমেছে ১০ শতাংশ।", "10", "%")
      == "Exports fell 10%.")
check("oil/water -> Oil rose",
      S("তেলের দাম বেড়েছে ৫৪ শতাংশ। পানির দাম স্থির।", "54", "%")
      == "Oil rose 54%.")
check("export earnings -> Exports fell",
      S("রপ্তানি আয় কমেছে ৯.২৫ শতাংশ।", "9.25", "%")
      == "Exports fell 9.25%.")
check("bare rate sentence abstains",
      S("হার বেড়েছে ২ শতাংশ।", "2", "%") == "")
check("bare direction number sentence abstains",
      S("মূল্যস্ফীতি কমেছে ৫।", "5") == "")
check("Dhaka was 95% mismatch abstains",
      S("ঢাকার ৯৫ শতাংশ ইটভাটা অবৈধ।", "95", "%") == "")
check("months never subject",
      S("১০ মাসে কমেছে ৯.২৫ শতাংশ।", "10") == "")

# --- 5. Widened label lexicon -----------------------------------
check("brick kilns label", sc.bn_label_to_en("ইটভাটা")
      == "brick kilns")
check("appointment label", sc.bn_label_to_en("নিয়োগ")
      == "appointment")
check("sit-in label", sc.bn_label_to_en("অবস্থান") == "sit-in")
check("95 brick kilns sentence",
      S("ঢাকায় ৯৫টি ইটভাটা অবৈধ।", "95")
      == "There are 95 brick kilns.")
check("200 institutions sentence",
      S("২০০টি প্রতিষ্ঠান রয়েছে।", "200")
      == "There are 200 institutions.")

# --- 6. Good cases unchanged ------------------------------------
check("Exports fall 9.25% headline unchanged",
      H("ইউরোপের বাজারে ১০ মাসে পোশাক রপ্তানি কমেছে ৯.২৫ শতাংশ",
        "10",
        headline="ইউরোপের বাজারে ১০ মাসে পোশাক রপ্তানি কমেছে "
                 "৯.২৫ শতাংশ")
      == "Exports fall 9.25%")
check("seats won unchanged",
      S("ন্যাশনাল কনফেরেন্স জিতেছে ৪৯টি আসন।", "49")
      == "National Conference won 49 seats.")
check("1 seat won singular",
      S("ন্যাশনাল কনফেরেন্স জিতেছে ১টি আসন।", "1")
      == "National Conference won 1 seat.")
check("votes cast unchanged",
      S("৭১ শতাংশের বেশি ভোট পড়েছে।", "71", "%")
      == "More than 71% of votes were cast.")

print(f"\n{len(fails)} failure(s)" if fails else "\nall passed")
sys.exit(1 if fails else 0)
