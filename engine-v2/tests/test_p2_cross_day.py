#!/usr/bin/env python3
"""P2 cross-day repeated-story guard tests. Runnable both ways:
  python3 tests/test_p2_cross_day.py
  pytest tests/test_p2_cross_day.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cross_day_guard import (  # noqa: E402
    classify, load_prior_stories, numerals, partition)

SHIP = ("Shipbreaking workers threaten Dhaka-Ctg highway blockade "
        "on 12 Jan over delayed wage gazette")


def story(sid, headline, summary="", edition="2026-12-19", url=""):
    s = {"id": sid, "headline": headline, "summary": summary,
         "_edition_date": edition}
    if url:
        s["sources"] = [{"publication": "Wire", "url": url}]
    return s


class TestClassify(unittest.TestCase):
    def test_stale_repeat_verbatim(self):
        prior = [story("CA19", SHIP,
                       "Workers demanded a Tk 22,000 minimum wage.",
                       url="https://example.com/ship")]
        cand = story("CA01", SHIP,
                     "Workers demanded a Tk 22,000 minimum wage.",
                     edition="2026-12-20",
                     url="https://example.com/ship")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "stale_repeat")
        self.assertEqual(ev["matched_prior_id"], "CA19")
        self.assertTrue(ev["same_headline"])
        self.assertTrue(ev["same_source_url"])
        self.assertEqual(ev["new_numerals"], [])

    def test_stale_repeat_reworded_same_figures(self):
        prior = [story("CA05", "Cold wave sweeps northern districts, "
                               "temperature falls to 8.5 degrees",
                       "The cold wave gripped Rangpur as the "
                       "temperature fell to 8.5 degrees.")]
        cand = story("CA03", "Cold wave grips northern districts as "
                             "temperature drops to 8.5 degrees",
                     "Rangpur shivered in a cold wave with the "
                     "temperature at 8.5 degrees.",
                     edition="2026-12-20")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "stale_repeat", ev)

    def test_meaningful_update_new_toll(self):
        prior = [story("CA10", "Death toll rises to 7 in Gopalganj "
                               "clash between activists and police",
                       "Seven people were killed and 33 injured in "
                       "the clash.")]
        cand = story("CA02", "Death toll rises to 9 in Gopalganj "
                             "clash between activists and police",
                     "Nine people were killed and 41 injured in "
                     "the clash, hospital officials said.",
                     edition="2026-12-20")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "update", ev)
        self.assertIn("9", ev["new_headline_numerals"])

    def test_meaningful_update_blockade_held(self):
        prior = [story("CA19", SHIP,
                       "Workers threatened a blockade on 12 Jan "
                       "over the delayed wage gazette.")]
        cand = story("CA01", "Shipbreaking workers hold Dhaka-Ctg "
                             "highway blockade over delayed wage "
                             "gazette",
                     "Traffic on the Dhaka-Ctg highway was halted "
                     "as workers held the blockade.",
                     edition="2026-12-20")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "update", ev)
        self.assertTrue(ev["new_development_markers"])

    def test_same_topic_different_event_is_new(self):
        prior = [story("CA12", "One dies of dengue, 218 hospitalised "
                               "in 24 hours in Dhaka",
                       "218 dengue patients were hospitalised.")]
        cand = story("CA07", "Malaria outbreak in Chattogram hill "
                             "tracts leaves 40 hospitalised",
                     "40 malaria patients were admitted to "
                     "hospitals in Bandarban.",
                     edition="2026-12-20")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "new", ev)

    def test_lookback_expiry(self):
        prior = [story("CA19", SHIP, "Workers demanded Tk 22,000.",
                       edition="2026-12-15",
                       url="https://example.com/ship")]
        cand = story("CA01", SHIP, "Workers demanded Tk 22,000.",
                     edition="2026-12-20",
                     url="https://example.com/ship")
        # 5 days later with a 3-day lookback: expired -> new
        label, ev = classify(cand, prior, lookback_days=3,
                             candidate_date="2026-12-20")
        self.assertEqual(label, "new", ev)
        self.assertEqual(ev["prior_considered"], 0)
        # same pair inside a 7-day lookback: stale repeat
        label, _ = classify(cand, prior, lookback_days=7,
                            candidate_date="2026-12-20")
        self.assertEqual(label, "stale_repeat")

    def test_old_article_date_does_not_expire_match(self):
        # Candidate article is from Dec 18 but it is being published
        # in the Dec 20 edition; the Dec 19 edition already ran it.
        prior = [story("CA19", SHIP, "Tk 22,000 wage demanded.")]
        cand = {"id": "CA01", "headline": SHIP,
                "summary": "Tk 22,000 wage demanded.",
                "article_date": "2026-12-18",
                "edition_date": "2026-12-20"}
        label, _ = classify(cand, prior)
        self.assertEqual(label, "stale_repeat")

    def test_generic_template_headline_different_figure_is_new(self):
        # Real Dec19/20 proof pattern: template headlines differing
        # only in the numeral are different articles, not updates.
        prior = [story("CA03", "There are 9 district",
                       "There are 9 district.",
                       url="https://example.com/a")]
        cand = story("CA08", "There are 12 district",
                     "There are 12 district.", edition="2026-12-20",
                     url="https://example.com/b")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "new", ev)

    def test_short_headline_repeat_with_corroboration(self):
        prior = [story("CA02", "Exports fall 9.25%",
                       "Export earnings fell 9.25 percent in "
                       "November, the bureau reported.")]
        cand = story("CA04", "Exports fall 9.25%",
                     "Export earnings fell 9.25 percent in "
                     "November, officials said.",
                     edition="2026-12-20")
        label, ev = classify(cand, prior, candidate_date="2026-12-20")
        self.assertEqual(label, "stale_repeat", ev)

    def test_partition(self):
        prior = [story("CA19", SHIP, "Tk 22,000 wage demanded.")]
        cands = [story("CA01", SHIP, "Tk 22,000 wage demanded.",
                       edition="2026-12-20"),
                 story("CA02", "Bangladesh Bank holds policy rate "
                               "at 10 percent",
                       "The central bank kept the rate unchanged.",
                       edition="2026-12-20")]
        kept, dropped = partition(cands, prior,
                                  candidate_date="2026-12-20")
        self.assertEqual([s["id"] for s, _, _ in kept], ["CA02"])
        self.assertEqual([s["id"] for s, _, _ in dropped], ["CA01"])


class TestLoaderAndNumerals(unittest.TestCase):
    def test_load_prior_stories_prefers_data_over_bn(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "data-2026-12-19.json").write_text(json.dumps({
                "edition_date": "2026-12-19",
                "stories": [{"id": "CA01", "headline": "Alpha story",
                             "summary": "s"}]}))
            Path(tmp, "bn-2026-12-19.json").write_text(json.dumps({
                "edition_date": "2026-12-19",
                "stories": {"CA01": {"headline": "আলফা",
                                     "summary": "s"}}}))
            Path(tmp, "data-2026-12-20.json").write_text(json.dumps({
                "edition_date": "2026-12-20",
                "stories": [{"id": "CA01", "headline": "Today",
                             "summary": "s"}]}))
            stories = load_prior_stories(tmp, before_date="2026-12-20",
                                         lookback_days=3)
        self.assertEqual(len(stories), 1)
        self.assertEqual(stories[0]["headline"], "Alpha story")
        self.assertEqual(stories[0]["_edition_date"], "2026-12-19")

    def test_numerals_normalisation(self):
        self.assertEqual(numerals("Tk 22,000 in 2026, up 9.25%"),
                         {"22000", "9.25"})
        self.assertEqual(numerals("সাতজন নিহত, ৯ আহত"), {"7", "9"})
        self.assertEqual(numerals("five shot on 2026-12-19"), {"5"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
