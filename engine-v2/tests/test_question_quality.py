#!/usr/bin/env python3
"""Phase 6 question-quality shadow validator tests. Runnable both ways:
  python3 tests/test_question_quality.py
  pytest tests/test_question_quality.py

One fixture per defect class, flag identity when off, and a
real-edition smoke run (Dec 19/20) asserting shape, not exact counts.
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import question_quality as qq  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent.parent


def item(**kw):
    base = {
        "id": "t1", "kind": "mcq", "lang": "en", "section": "Current Affairs",
        "stem": "Exports rose by ______% in November. — Which number "
                "goes in the blank?",
        "options": ["4.61 %", "5.61 %", "3.61 %", "6.61 %"],
        "correct_index": 0,
        "explanation": "Correct answer: 4.61 %. Source: Exports rose "
                       "by 4.61% in November.",
        "source_text": "Exports rose by 4.61% in November.",
        "source_quote": "Exports rose by 4.61% in November.",
    }
    base.update(kw)
    return base


def codes(result):
    return {d["code"] for d in result["defects"]}


class TestCanonical(unittest.TestCase):
    def test_digit_scripts_and_grouping(self):
        self.assertEqual(qq.canonical("১,৪০০"), qq.canonical("1400"))
        self.assertEqual(qq.canonical("66 %"), qq.canonical("৬৬ শতাংশ"))
        self.assertEqual(qq.canonical("10,700 crore"),
                         qq.canonical("১০৭০০ কোটি"))
        self.assertEqual(qq.canonical("6.370"), qq.canonical("৬.৩৭"))

    def test_bengali_marks_survive(self):
        # \w-based stripping shatters বিলিয়ন; canonical must not.
        self.assertEqual(qq.canonical("১০.১৫ বিলিয়ন ডলার"),
                         "10.15 billion dollar")
        self.assertEqual(qq.canonical("১ হাজারে"), "1 thousand")

    def test_spelling_variants(self):
        self.assertEqual(qq.canonical("An organised group"),
                         qq.canonical("organized group"))


class TestSupport(unittest.TestCase):
    def test_clean_item_releases(self):
        r = qq.validate_item(item())
        self.assertEqual(r["verdict"], "release", r["defects"])

    def test_numeric_ungrounded_quarantines(self):
        r = qq.validate_item(item(options=["৯৭ % ডলার", "5 %", "3 %", "6 %"]))
        self.assertEqual(r["verdict"], "quarantine")
        self.assertIn("numeric_ungrounded", codes(r))

    def test_whole_number_not_fragment(self):
        # 38 is not grounded by 48.38.
        r = qq.validate_item(item(
            stem="The rate was ______ crore. — Which number goes in "
                 "the blank?",
            options=["38 crore", "40 crore", "41 crore", "42 crore"],
            source_text="The rate was Tk48.38 crore.",
            source_quote="The rate was Tk48.38 crore.",
            explanation="Correct answer: 38 crore. Source: The rate "
                        "was Tk48.38 crore."))
        self.assertIn("numeric_ungrounded", codes(r))

    def test_composite_fragment_quarantines(self):
        r = qq.validate_item(item(
            stem="রপ্তানি হয়েছে ______ কোটি টাকার পণ্য।— শূন্যস্থানে "
                 "কোন সংখ্যাটি বসবে?",
            options=["১ হাজার", "২ হাজার", "৩ হাজার", "৪ হাজার"],
            source_text="রপ্তানি হয়েছে ১ হাজার ৫১৩ কোটি টাকার পণ্য।",
            source_quote="রপ্তানি হয়েছে ১ হাজার ৫১৩ কোটি টাকার পণ্য।",
            explanation="সঠিক উত্তর: ১ হাজার।"))
        self.assertIn("numeric_fragment", codes(r))
        self.assertEqual(r["verdict"], "quarantine")

    def test_number_word_grounds_digit_answer(self):
        ok, method, _ = qq.answer_supported(
            "১ হাজার", "রোমানিয়ায় এক হাজারের বেশি সেনা মোতায়েন আছে।")
        self.assertTrue(ok, method)

    def test_answer_unsupported_and_vocab_hold(self):
        r = qq.validate_item(item(
            stem="Which body issued the report?",
            options=["World Bank", "IMF", "ADB", "WTO"],
            source_text="Bangladesh Bank issued the report.",
            source_quote="", explanation=""))
        self.assertIn("answer_unsupported", codes(r))
        self.assertEqual(r["verdict"], "quarantine")
        r2 = qq.validate_item(item(
            section="Vocabulary", stem="What does 'distortion' mean?",
            options=["বিকৃতি; তথ্য বিকৃত করে উপস্থাপন", "x", "y", "z"],
            source_text="distortion বিকৃতি", source_quote="",
            explanation=""))
        self.assertEqual(r2["verdict"], "hold")


class TestOptions(unittest.TestCase):
    def test_also_correct_canonical_duplicate(self):
        r = qq.validate_item(item(
            options=["1,400", "1400", "1500", "1600"],
            stem="About ______ people attended. — Which number goes "
                 "in the blank?",
            source_text="About 1,400 people attended.",
            source_quote="About 1,400 people attended.",
            explanation="Correct answer: 1,400."))
        self.assertIn("also_correct_option", codes(r))
        self.assertEqual(r["verdict"], "quarantine")

    def test_duplicate_distractors(self):
        r = qq.validate_item(item(
            options=["4.61 %", "5.61 percent", "৫.৬১ %", "6.61 %"]))
        self.assertIn("duplicate_option", codes(r))

    def test_synonym_distractor(self):
        r = qq.validate_item(item(
            section="Vocabulary", stem="What does 'benchmark' mean?",
            options=["A standard used to judge quality", "criterion",
                     "A disease", "A network"],
            source_text="benchmark standard criterion",
            source_quote="", explanation="",
            answer_synonyms=["criterion"]))
        self.assertIn("also_correct_option", codes(r))

    def test_distractor_also_in_source(self):
        r = qq.validate_item(item(
            stem="Exports rose by ______% in November. — Which "
                 "number goes in the blank?",
            options=["4.61 %", "2.5 %", "3.61 %", "6.61 %"],
            source_text="Exports rose by 4.61% while imports fell "
                        "2.5% in November.",
            source_quote="Exports rose by 4.61% while imports fell "
                         "2.5% in November."))
        self.assertIn("distractor_also_in_source", codes(r))

    def test_type_mismatch_and_implausible(self):
        r = qq.validate_item(item(
            kind="practice", lang="bn",
            stem="আমানত কমেছে কত?",
            options=["প্রায় ৫ শতাংশ", "০.১৫ শতাংশ",
                     "১৪.৪১ বিলিয়ন ডলার", "৮০০"],
            source_text="আমানত কমেছে প্রায় ৫ শতাংশ।",
            source_quote="", explanation="সঠিক উত্তর: প্রায় ৫ শতাংশ।"))
        self.assertIn("distractor_type_mismatch", codes(r))
        self.assertIn("implausible_distractor", codes(r))

    def test_garbled_option_quarantines(self):
        r = qq.validate_item(item(
            options=["4.61 %", "5.61 %", "3.61 %", "���"]))
        self.assertIn("garbled_text", codes(r))
        self.assertEqual(r["verdict"], "quarantine")

    def test_structure(self):
        r = qq.validate_item(item(options=["1", "2", "3"],
                                  correct_index=7))
        self.assertIn("option_count", codes(r))
        self.assertIn("bad_correct_index", codes(r))


class TestCues(unittest.TestCase):
    def test_longest_unique_vs_tied(self):
        r = qq.validate_item(item(
            section="Vocabulary", stem="What does 'concession' mean?",
            options=["A right granted by a government to operate "
                     "something, or something given up",
                     "A disease", "A network", "Effort"],
            source_text="concession A right granted by a government "
                        "to operate something, or something given up",
            source_quote="", explanation=""))
        self.assertIn("longest_correct_unique", codes(r))
        self.assertEqual(r["verdict"], "hold")
        tied = qq.validate_item(item())  # equal-length numeric options
        self.assertIn("longest_correct_tied", codes(tied))
        self.assertEqual(tied["verdict"], "release")

    def test_digit_script_cue(self):
        r = qq.validate_item(item(
            stem="আমানত কমেছে প্রায় ______ শতাংশ।— শূন্যস্থানে কোন "
                 "সংখ্যাটি বসবে?",
            options=["6", "7", "৫", "4"], correct_index=2,
            source_text="আমানত কমেছে প্রায় ৫ শতাংশ।",
            source_quote="আমানত কমেছে প্রায় ৫ শতাংশ।",
            explanation="সঠিক উত্তর ৫।"))
        self.assertIn("cue_digit_script", codes(r))

    def test_answer_in_stem_cue(self):
        r = qq.validate_item(item(
            kind="practice", lang="bn",
            stem="এই মতামতটি প্রকাশিত হয়েছে ঢাকা ট্রিবিউনে। "
                 "শূন্যস্থানে কী বসবে?",
            options=["ঢাকা ট্রিবিউন", "প্রথম আলো", "যুগান্তর", "ইত্তেফাক"],
            source_text="ঢাকা ট্রিবিউন", source_quote="",
            explanation=""))
        self.assertIn("cue_answer_in_stem", codes(r))

    def test_trivial_hyphen_blank(self):
        r = qq.validate_item(item(
            stem="কুমিল্লা-______ আসনের সংসদ সদস্য বলেছেন।— শূন্যস্থানে "
                 "কোন সংখ্যাটি বসবে?",
            options=["5", "৪", "6", "3"], correct_index=1,
            source_text="কুমিল্লা-৪ আসনের সংসদ সদস্য বলেছেন।",
            source_quote="কুমিল্লা-৪ আসনের সংসদ সদস্য বলেছেন।",
            explanation="সঠিক উত্তর ৪।"))
        self.assertIn("trivial_hyphen_blank", codes(r))


class TestExplanation(unittest.TestCase):
    def test_decimal_key_not_truncated(self):
        r = qq.validate_item(item(
            options=["6.37 %", "5 %", "7 %", "8 %"],
            source_text="Exports rose by 6.37% in the quarter.",
            source_quote="Exports rose by 6.37% in the quarter.",
            explanation="Correct answer: 6.37 %. Source: Exports "
                        "rose by 6.37% in the quarter."))
        self.assertNotIn("explanation_key_mismatch", codes(r))

    def test_key_mismatch_quarantines(self):
        r = qq.validate_item(item(
            explanation="Correct answer: 9.99 %. Source: Exports "
                        "rose by 4.61% in November."))
        self.assertIn("explanation_key_mismatch", codes(r))
        self.assertEqual(r["verdict"], "quarantine")

    def test_no_key_stated_is_not_mismatch(self):
        r = qq.validate_item(item(
            explanation="সঠিক উত্তর — উৎসের উদ্ধৃতিতে এই তথ্যই আছে।"))
        self.assertNotIn("explanation_key_mismatch", codes(r))

    def test_unsupported_number_and_entity(self):
        r = qq.validate_item(item(
            explanation="Correct answer: 4.61 %. The World Bank "
                        "reported 777 units in November."))
        self.assertIn("explanation_unsupported_number", codes(r))
        self.assertIn("explanation_unsupported_entity", codes(r))

    def test_truncated_quote(self):
        r = qq.validate_item(item(
            explanation="সঠিক উত্তর: ১২। উৎসের উদ্ধৃতি: Workers "
                        "threatened a blockade over the wage at "
                        "Tk22,00"))
        self.assertIn("explanation_quote_truncated", codes(r))


class TestStemsAndDuplicates(unittest.TestCase):
    def test_mangled_stem(self):
        r = qq.validate_item(item(
            kind="practice", lang="bn",
            stem="However, less than hours later, Congress voted to "
                 "override the veto and enact the কত?",
            options=["৪১৫", "৯৮", "২১.৬", "২৪"], correct_index=3,
            source_text="less than 24 hours later",
            source_quote="", explanation="সঠিক উত্তর: ২৪।"))
        self.assertIn("stem_mangled", codes(r))
        self.assertEqual(r["verdict"], "quarantine")

    def test_stem_language_mismatch(self):
        r = qq.validate_item(item(
            kind="mcq_bn", lang="bn",
            stem="The House debated the bill late on Wednesday and "
                 "lawmakers are expected to back it. — Which number "
                 "goes in the blank?"))
        self.assertIn("stem_language_mismatch", codes(r))

    def test_exact_duplicate_and_conflicting_key(self):
        prior = [item(id="old", date="2026-12-17")]
        r = qq.validate_item(item(id="new"), prior=prior)
        self.assertIn("duplicate_question", codes(r))
        self.assertEqual(r["verdict"], "quarantine")
        changed = item(id="new2", options=["9.99 %", "5.61 %",
                                           "3.61 %", "6.61 %"],
                       source_text="Exports rose by 9.99% in November.",
                       source_quote="", explanation="")
        r2 = qq.validate_item(changed, prior=prior)
        self.assertIn("conflicting_key", codes(r2))

    def test_near_duplicate(self):
        prior = [item(id="old", date="2026-12-17",
                      stem="Exports rose by ______% in November "
                           "overall. — Which number goes in the "
                           "blank?")]
        r = qq.validate_item(item(id="new"), prior=prior)
        self.assertIn("near_duplicate_question", codes(r))

    def test_generic_template_not_conflicting(self):
        prior = [item(id="p1", kind="practice", lang="bn",
                      stem="এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে?",
                      options=["RTV Online", "A", "B", "C"],
                      source_text="RTV Online", source_quote="",
                      explanation="")]
        r = qq.validate_item(item(
            id="p2", kind="practice", lang="bn",
            stem="এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে?",
            options=["The Business Standard", "A", "B", "C"],
            source_text="The Business Standard", source_quote="",
            explanation=""), prior=prior)
        self.assertNotIn("conflicting_key", codes(r))
        self.assertIn("generic_template_question", codes(r))

    def test_generic_cloze_stem(self):
        r = qq.validate_item(item(
            kind="cloze", lang="bn", stem="______ জন মানুষ রয়েছে।",
            options=[], correct_index=None, answer="১০",
            source_text="১০ জন মানুষ রয়েছে।", source_quote="",
            explanation=""))
        self.assertIn("generic_cloze_stem", codes(r))

    def test_cloze_blank_count(self):
        r = qq.validate_item(item(
            kind="cloze", lang="bn",
            stem="এই মতামতটি প্রকাশিত হয়েছে ঢাকা ট্রিবিউনে।",
            options=[], correct_index=None, answer="ঢাকা ট্রিবিউন",
            source_text="ঢাকা ট্রিবিউন", source_quote="",
            explanation=""))
        self.assertIn("blank_count", codes(r))
        self.assertEqual(r["verdict"], "quarantine")


class TestFlags(unittest.TestCase):
    def test_promoted_flags_default_on_rollback_identity(self):
        # Promoted 2026-12-21 (ADR-0006): dedup + digit-script
        # default ON, "=0" rollback is identity; explanation/shadow
        # stay default OFF.
        self.assertTrue(qq.flag_enabled(
            "NIRJAS_QQ_DISTRACTOR_DEDUP", environ={}))
        self.assertTrue(qq.flag_enabled(
            "NIRJAS_QQ_DIGIT_SCRIPT", environ={}))
        self.assertFalse(qq.flag_enabled(
            "NIRJAS_QQ_DISTRACTOR_DEDUP",
            environ={"NIRJAS_QQ_DISTRACTOR_DEDUP": "0"}))
        self.assertFalse(qq.flag_enabled(
            "NIRJAS_QQ_EXPLANATION_CHECK", environ={}))
        self.assertFalse(qq.flag_enabled(
            "NIRJAS_QQ_SHADOW", environ={}))
        cands = ["1400", "1,400", "1500"]
        self.assertEqual(
            qq.dedupe_distractors("66 %", cands, enabled=False), cands)
        opts = ["6", "7", "৫", "4"]
        self.assertEqual(
            qq.normalise_digit_script(opts, 2, enabled=False), opts)
        self.assertEqual(qq.explanation_gate(item(
            explanation="Correct answer: 9.99 %.")), [])

    def test_dedupe_when_enabled(self):
        out = qq.dedupe_distractors(
            "66 %", ["৬৬ শতাংশ", "60 %", "60 percent", "80 %"],
            enabled=True)
        self.assertEqual(out, ["60 %", "80 %"])

    def test_digit_script_when_enabled(self):
        out = qq.normalise_digit_script(["6", "7", "৫", "4"], 2,
                                        enabled=True)
        self.assertEqual(out, ["৬", "৭", "৫", "৪"])
        out = qq.normalise_digit_script(["৬", "৭", "5", "৪"], 2,
                                        enabled=True)
        self.assertEqual(out, ["6", "7", "5", "4"])

    def test_explanation_gate_when_enabled(self):
        problems = qq.explanation_gate(
            item(explanation="Correct answer: 9.99 %."), enabled=True)
        self.assertTrue(problems)


class TestRealEditions(unittest.TestCase):
    def test_dec19_20_shadow_shape(self):
        prior = []
        for date in ("2026-12-19", "2026-12-20"):
            data = json.loads((ROOT / "editions" /
                               ("data-%s.json" % date)).read_text())
            bn = json.loads((ROOT / "editions" /
                             ("bn-%s.json" % date)).read_text())
            items = qq.extract_edition_items(data, bn)
            results = qq.audit_items(items, prior=prior)
            prior += items
            summary = qq.summarise(results)
            self.assertEqual(summary["by_kind"]["mcq"]["n"], 25)
            self.assertEqual(summary["by_kind"]["mcq_bn"]["n"], 25)
            self.assertGreater(summary["by_kind"]["practice"]["n"], 0)
            self.assertGreater(summary["by_kind"]["cloze"]["n"], 0)
            longest = qq.longest_distribution(items)
            self.assertEqual(longest["mcq"]["n"], 25)
            # Longest-correct rule: unique-longest keys stay rare
            # in the headline 25 (Dec 19/20 measured 1 and 1).
            self.assertLessEqual(longest["mcq"].get("unique_longest", 0), 3)
            need = qq.replacement_need(results, 25, kind="mcq")
            self.assertEqual(need["n"], 25)
            self.assertGreaterEqual(need["candidate_pool_no_quarantine"],
                                    25)


if __name__ == "__main__":
    unittest.main(verbosity=2)
