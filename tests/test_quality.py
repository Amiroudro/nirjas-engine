from datetime import datetime, timedelta, timezone
from unittest import TestCase

from nirjas_engine.quality import fingerprint, publication_time, score_parts

NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)


class QualityTests(TestCase):
    def test_distinct_facts_survive(self):
        for first, second in [
            ("কি", "কী"), ("1.5", "15"), ("-1", "1"),
            ("a" * 150 + "12" + "b" * 150, "a" * 150 + "43" + "b" * 150),
        ]:
            self.assertNotEqual(fingerprint(first), fingerprint(second))

    def test_equivalent_text_matches(self):
        self.assertEqual(fingerprint("  ক\u09c7\u09be  খবর"), fingerprint("কো\nখবর"))
        self.assertRegex(fingerprint("test"), r"^sha256:[0-9a-f]{64}$")

    def test_keyword_boundaries_and_equivalent_languages(self):
        for text in ["Bangladesh education exam budget election", "বাংলাদেশ শিক্ষা পরীক্ষা বাজেট নির্বাচন"]:
            self.assertEqual(score_parts(text, 1, NOW, NOW)["keyword_relevance"], 30)
        for text in ["examination example", "ব্যাংকের", "bankruptcy"]:
            self.assertEqual(score_parts(text, 1, NOW, NOW)["keyword_relevance"], 0)
        self.assertEqual(score_parts("bank bank ব্যাংক", 1, NOW, NOW)["keyword_relevance"], 6)

    def test_keyword_stuffing_does_not_earn_length_or_cleanliness(self):
        parts = score_parts("news education bangladesh exam update " * 18, 1, None, NOW)
        self.assertEqual(parts["length_check"], 0)
        self.assertEqual(parts["formatting_clean"], 0)
        self.assertLess(sum(parts.values()), 40)

    def test_freshness_boundaries(self):
        for hours, expected in [(-1, 0), (0, 15), (23, 15), (24, 7), (71, 7), (72, 0)]:
            date = NOW - timedelta(hours=hours)
            self.assertEqual(score_parts("খবর", 1, date, NOW)["recency"], expected)
        self.assertEqual(score_parts("খবর", 1, None, NOW)["recency"], 0)
        self.assertEqual(publication_time("2026-12-18T06:00:00+06:00"), NOW)
        with self.assertRaises(ValueError):
            publication_time("2026-12-18")

    def test_invalid_ranks_and_empty_pages(self):
        for rank in [True, None, "1", 2, -1, float("nan"), float("inf")]:
            with self.assertRaises(ValueError):
                score_parts("news", rank, NOW, NOW)
        for text in [" ", "!!!", "-----"]:
            with self.assertRaises(ValueError):
                score_parts(text, 1, NOW, NOW)
