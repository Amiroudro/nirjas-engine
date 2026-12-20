#!/usr/bin/env python3
"""P2 gold EN/BN regression (2026-12-20).

  python3 tests/test_p2_gold.py        (also unittest/pytest-discoverable)

Gold: tests/gold/gold_pairs_v1.json -- 68 hand-repaired Dec 17-20
2026 stories whose EN/BN headline+summary numeral multisets match
exactly and whose BN side is bn_sense 0 severe (17 numeral-mismatch
stories excluded and recorded in the file; see tests/gold/README.md).

Asserted (must hold for gold v1 + current composer):
  * gold file integrity: counts, unique pair_ids, non-empty fields
  * bn_sense 0 SEVERE on every gold BN headline+summary
  * numeral preservation EN <-> BN, recomputed, equals stored lists
  * entity recording recomputes identically (Latin proper nouns are
    transliterated into Bengali script in gold -- recorded via
    in_bn_latin, never asserted present)
  * composer EN output: no Bengali-script leak, no 'There are 1 ...',
    no 'There is <count>1'
  * known composer defects do not EXCEED the measured 2026-12-20
    baseline (ratchet ceilings below; lower them as fixes land)

Measured, printed, NOT asserted (divergence baseline):
  * headline/sentence composition coverage vs gold, exact matches,
    token F1, headline numerals absent from gold
  * headline-skeleton TM coverage of dropped BN headlines
    (tests/gold/tm_probe.py; exact match asserted 0 for v1, which is
    the evidence for the SKIP recommendation)

Severe composer defects in the 2026-12-20 baseline (examples from
gold; pattern-detectable ones are ratcheted, the rest are divergence;
the composer was being fixed in parallel during this slice, so the
printed baseline is the live record):
  * wrong subject: 'Inflation falls 7.9%' (story: no political
    appointments), 'Kilometres at 30 km' x3 (unit as subject)
  * over-pluralised participles: 'There are 15 injureds.' x4
    (agreement 'Exports was X%' x8 and singular 'There are 5
    worker.' were fixed in parallel the same day; ceilings now 0)
  * label-as-subject level: 'Share was 60.14%.'
"""
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE_V2 = HERE.parent
GOLD_DIR = HERE / "gold"
sys.path.insert(0, str(ENGINE_V2))
sys.path.insert(0, str(GOLD_DIR))
import bn_sense_gate  # noqa: E402
import gold_common as gc  # noqa: E402
import sentence_composer as sc  # noqa: E402
import tm_probe  # noqa: E402

GOLD = json.loads((GOLD_DIR / "gold_pairs_v1.json")
                  .read_text(encoding="utf-8"))
PAIRS = GOLD["pairs"]

# Ratchet ceilings = counts measured 2026-12-20 on gold v1. The
# composer was being fixed in parallel during this slice: plural
# 'was' went 8 -> 0 and 'There are 5 worker.' was fixed the same
# day, so those ceilings are already 0; naive pluralisation left
# 'injureds'/'killeds' x4. Lower ceilings as fixes land; never raise
# without recording why in tests/gold/README.md.
BASELINE_CEILINGS = {
    "singular_countable_after_plural": 0,
    "plural_subject_was": 0,
    "overpluralised_participle": 4,  # 'There are 15 injureds.' etc.
}
_SINGULAR_COUNTABLES = {
    "seat", "ward", "worker", "bank", "student", "vote", "woman",
    "man", "person", "district", "council", "municipality", "region",
    "farmer", "expatriate", "child", "village", "school",
}
_OVERPLURALISED = {"injureds", "killeds", "deads", "womens", "mens",
                   "peoples", "childs"}


def defect_counts(outputs):
    counts = Counter()
    for out in outputs:
        if gc.BN_SCRIPT_RE.search(out):
            counts["bengali_leak"] += 1
        if re.search(r"\bThere are 1\b", out):
            counts["there_are_1"] += 1
        m = re.search(r"\bThere is (\d+)\b", out)
        if m and int(m.group(1)) != 1:
            counts["there_is_plural_count"] += 1
        m = re.search(r"\bThere are (\d+) ([a-z]+)\b", out)
        if m and int(m.group(1)) != 1 \
                and m.group(2) in _SINGULAR_COUNTABLES:
            counts["singular_countable_after_plural"] += 1
        if re.search(r"\b\w+s was\b", out):
            counts["plural_subject_was"] += 1
        if _OVERPLURALISED & set(re.findall(r"[a-z]+", out.lower())):
            counts["overpluralised_participle"] += 1
    return counts


def token_f1(a, b):
    ta = Counter(re.findall(r"[a-z0-9%\.]+", a.lower()))
    tb = Counter(re.findall(r"[a-z0-9%\.]+", b.lower()))
    overlap = sum((ta & tb).values())
    if not overlap:
        return 0.0
    p, r = overlap / sum(ta.values()), overlap / sum(tb.values())
    return 2 * p * r / (p + r)


def composer_outputs():
    """(headline_rows, sentence_rows, fact_total, skipped_facts)
    headline_rows: (pair, output); sentence_rows: (pair, fact, output)
    Empty composer returns are counted as skipped, never hidden."""
    headline_rows, sentence_rows = [], []
    fact_total = skipped = 0
    for pair in PAIRS:
        out = (sc.compose_headline_en_from_bn(pair["bn_facts"],
                                              pair["bn"]["headline"])
               or sc.translate_headline_bn_to_en(pair["bn"]["headline"]))
        headline_rows.append((pair, out))
        for fact in pair["bn_facts"]:
            fact_total += 1
            sent = sc.compose_sentence_en_from_bn(
                fact, pair["bn"]["headline"])
            if sent:
                sentence_rows.append((pair, fact, sent))
            else:
                skipped += 1
    return headline_rows, sentence_rows, fact_total, skipped


class TestGoldFile(unittest.TestCase):
    def test_metadata_counts_match_content(self):
        meta = GOLD["metadata"]
        self.assertEqual(meta["version"], 1)
        self.assertEqual(meta["counts"]["included"], len(PAIRS))
        self.assertEqual(
            meta["counts"]["stories_seen"],
            len(PAIRS) + len(GOLD["excluded"]))
        self.assertLessEqual(len(PAIRS), meta["cap"])
        ids = [p["pair_id"] for p in PAIRS]
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_fields_non_empty_with_provenance(self):
        for p in PAIRS:
            for side in ("en", "bn"):
                self.assertTrue(p[side]["headline"].strip(), p["pair_id"])
                self.assertTrue(p[side]["summary"].strip(), p["pair_id"])
            self.assertTrue(p["date"] and p["story_id"], p["pair_id"])
            self.assertTrue(p["source"]["host"], p["pair_id"])


class TestBnSense(unittest.TestCase):
    def test_zero_severe_on_all_gold_bn(self):
        for p in PAIRS:
            self.assertEqual(p["bn_sense"]["severe"], 0, p["pair_id"])
            report = bn_sense_gate.check_bn_story(
                {"headline": p["bn"]["headline"],
                 "summary": p["bn"]["summary"]}, p["story_id"])
            self.assertEqual(report["severe_count"], 0,
                             f"{p['pair_id']}: {report['severe']}")


class TestNumerals(unittest.TestCase):
    def test_numeral_preservation_en_bn(self):
        for p in PAIRS:
            en = p["en"]["headline"] + " " + p["en"]["summary"]
            bn = p["bn"]["headline"] + " " + p["bn"]["summary"]
            en_only, bn_only = gc.numeral_diff(en, bn)
            self.assertEqual((en_only, bn_only), ([], []), p["pair_id"])
            self.assertEqual(p["numerals"]["headline_en"],
                             gc.numerals(p["en"]["headline"]))
            self.assertEqual(p["numerals"]["headline_bn"],
                             gc.numerals(p["bn"]["headline"]))
            self.assertEqual(p["numerals"]["summary_en"],
                             gc.numerals(p["en"]["summary"]))
            self.assertEqual(p["numerals"]["summary_bn"],
                             gc.numerals(p["bn"]["summary"]))


class TestEntities(unittest.TestCase):
    def test_entity_recording_recomputes(self):
        total = in_latin = 0
        for p in PAIRS:
            recomputed = gc.entities(
                p["en"]["headline"] + " " + p["en"]["summary"],
                p["bn"]["headline"] + " " + p["bn"]["summary"])
            self.assertEqual(recomputed, p["entities"], p["pair_id"])
            total += len(p["entities"])
            in_latin += sum(e["in_bn_latin"] for e in p["entities"])
        print(f"\n[gold] entities recorded {total}, kept in Latin form "
              f"in BN {in_latin}, transliteration-absent "
              f"{total - in_latin}")
        self.assertGreater(total, 0)


class TestComposerRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.headlines, cls.sentences,
         cls.fact_total, cls.skipped) = composer_outputs()
        cls.outputs = [o for _, o in cls.headlines if o] + \
                      [s for _, _, s in cls.sentences]

    def test_no_severe_defect_patterns(self):
        counts = defect_counts(self.outputs)
        for pattern in ("bengali_leak", "there_are_1",
                        "there_is_plural_count"):
            self.assertEqual(counts[pattern], 0,
                             f"{pattern}: {counts[pattern]}")
        for pattern, ceiling in BASELINE_CEILINGS.items():
            self.assertLessEqual(
                counts[pattern], ceiling,
                f"{pattern} regressed: {counts[pattern]} > baseline "
                f"ceiling {ceiling} (see module docstring)")

    def test_divergence_baseline_reported(self):
        composed_h = [(p, o) for p, o in self.headlines if o]
        exact = sum(1 for p, o in composed_h
                    if o == p["en"]["headline"])
        f1 = (sum(token_f1(o, p["en"]["headline"])
                  for p, o in composed_h) / len(composed_h)
              if composed_h else 0.0)
        stray = [(p["pair_id"], o) for p, o in composed_h
                 if not set(gc.numerals(o)) <= set(
                     gc.numerals(p["en"]["headline"] + " "
                                 + p["en"]["summary"]))]
        pairs_with_sentence = len({p["pair_id"]
                                   for p, _, _ in self.sentences})
        print(f"\n[composer baseline] headlines composed "
              f"{len(composed_h)}/{len(PAIRS)} "
              f"({len(composed_h) / len(PAIRS):.1%}), exact {exact}, "
              f"mean token F1 vs gold {f1:.2f}, headline numerals "
              f"absent from gold {len(stray)} {stray}")
        print(f"[composer baseline] sentences composed "
              f"{len(self.sentences)}/{self.fact_total} facts "
              f"({len(self.sentences) / max(1, self.fact_total):.1%}), "
              f"skipped {self.skipped}, pairs with >=1 sentence "
              f"{pairs_with_sentence}/{len(PAIRS)}")
        print(f"[composer baseline] defect counts "
              f"{dict(defect_counts(self.outputs))} "
              f"(ceilings {BASELINE_CEILINGS})")
        self.assertEqual(len(self.sentences) + self.skipped,
                         self.fact_total)


class TestTranslationMemoryProbe(unittest.TestCase):
    def test_skeleton_masking(self):
        self.assertEqual(
            gc.headline_skeleton("ঢাকার ৯৫% ইটভাটা অবৈধ"),
            "ঢাকার <NUM> ইটভাটা অবৈধ")
        # Nukta spelling variants (precomposed য় vs য+়) skeleton
        # identically via NFC folding.
        self.assertEqual(gc.headline_skeleton("জেলা\u09df চালু"),
                         gc.headline_skeleton("জেলা\u09af\u09bc চালু"))

    def test_tm_coverage_of_dropped_headlines(self):
        dropped = tm_probe.dropped_headlines(tm_probe.DEFAULT_LOGS)
        if not dropped:
            self.skipTest("pool174u convert logs not present")
        r = tm_probe.coverage(PAIRS, dropped)
        print(f"\n[tm probe] gold skeletons {r['gold_skeletons']}, "
              f"dropped {r['dropped_lines']} lines / "
              f"{r['dropped_unique']} unique, exact "
              f"{len(r['exact'])} ({r['exact_rate']:.1%}), "
              f"Jaccard>=0.8 {r['jaccard_ge_0_8']}, "
              f">=0.6 {r['jaccard_ge_0_6']}, >=0.5 {r['jaccard_ge_0_5']}")
        # v1 evidence for SKIP: no dropped headline is an exact
        # skeleton match. If this ever fails, revisit the TM call in
        # tests/gold/README.md -- do not just update the number.
        self.assertEqual(len(r["exact"]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
