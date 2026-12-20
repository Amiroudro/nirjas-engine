#!/usr/bin/env python3
"""Master Architect production tests (ADR-0008).
  python3 tests/test_master_architect.py
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from master_architect import (  # noqa: E402
    analyse_duplicates, apply_density_penalty, article_authority,
    authority_tier, blend_authority, density_score, metric_figures,
    power_word_candidates, quarantined_ids)


def story(sid, headline, summary="", source="The Daily Star"):
    return {"id": sid, "headline": headline, "summary": summary,
            "source": source,
            "sources": [{"name": source, "url": "https://x.example/a"}]}


class TestAuthority(unittest.TestCase):
    def test_tiers(self):
        self.assertEqual(authority_tier("Bangladesh Bank"), ("official", 1.00))
        self.assertEqual(authority_tier("Prothom Alo English")[1], 0.85)
        self.assertEqual(authority_tier("Jugantor")[1], 0.65)
        self.assertEqual(authority_tier("Bing")[1], 0.40)

    def test_article_authority_max_source(self):
        art = {"source": "Jugantor", "url": "",
               "sources": [{"name": "UNB", "url": ""}]}
        self.assertEqual(article_authority(art)[1], 0.85)

    def test_blend_rollback_identity(self):
        self.assertEqual(blend_authority(0.4321, 1.0, weight=0), 0.4321)
        self.assertAlmostEqual(blend_authority(0.4, 1.0, weight=0.15),
                               0.49)


class TestDedupeQuarantine(unittest.TestCase):
    def test_conflicting_tolls_quarantined_as_group(self):
        items = [
            story("a1", "Clashes in Gopalganj: 5 Killed, Over 50 Injured",
                  "Security forces clashed with supporters in Gopalganj "
                  "district during the lockdown programme on Saturday."),
            story("a2", "7 killed in clashes over Awami League lockdown",
                  "At least seven people were killed in clashes in "
                  "Gopalganj as security forces faced supporters."),
            story("a3", "Death toll rises to 4 as law enforcement "
                  "agencies clash with activities-banned Awami League "
                  "supporters in Gopalganj",
                  "Security forces clashed with supporters of the "
                  "activities-banned Awami League in Gopalganj "
                  "district during the lockdown programme, and the "
                  "death toll from the clashes rose on Saturday."),
            story("a4", "Bangladesh Bank holds policy rate at 10 percent",
                  "The central bank held the policy rate citing "
                  "inflation and reserve stability in the economy."),
        ]
        result = analyse_duplicates(items)
        self.assertEqual(quarantined_ids(result), {"a1", "a2", "a3"})
        group = result["quarantine"][0]
        self.assertEqual(group["figures"]["killed"],
                         {"a1": 5, "a2": 7, "a3": 4})
        self.assertTrue(all(group["sources"].values()))

    def test_duplicate_without_conflict_drops_lower_ranked(self):
        items = [
            story("b1", "Nearly 1 crore students to get stipends, "
                  "launch on 30 December",
                  "Nearly one crore students will receive stipends "
                  "under the programme launching on 30 December."),
            story("b2", "PM to launch stipends for nearly 1 crore "
                  "students on 30 Dec",
                  "The prime minister will launch stipends for nearly "
                  "one crore students on 30 December nationwide."),
        ]
        result = analyse_duplicates(items)
        self.assertEqual(result["quarantine"], [])
        self.assertEqual([d["id"] for d in result["duplicates"]],
                         ["b2"])

    def test_borderline_false_positive_untouched(self):
        # Dec 19 pair, cosine 0.309: both police-arrest stories, no
        # same-metric figure conflict -> advisory only, never dropped.
        items = [
            story("c1", "Jubo Dal's Noyan detains ex-MP Tuhin, ex-secy "
                  "Shahid; hands them to police",
                  "Jubo Dal leader Noyan detained a former lawmaker "
                  "and handed him over to police in the capital."),
            story("c2", "Police arrest 477 in a day",
                  "Police arrested 477 people in drives across the "
                  "country in a single day, officials said."),
        ]
        result = analyse_duplicates(items)
        self.assertEqual(result["quarantine"], [])
        self.assertEqual(result["duplicates"], [])

    def test_metric_figures(self):
        self.assertEqual(
            metric_figures("Clashes: 5 Killed, Over 50 Injured"),
            {"killed": 5, "injured": 50})
        self.assertEqual(metric_figures("Exports rise in December"), {})


class TestDensity(unittest.TestCase):
    def _cand(self, aid, node, density, title="Story headline here"):
        return {"article_id": aid, "node_id": node, "density": density,
                "score": 0.5, "title": title, "hard_rejects": []}

    def test_trafficking_law_fixture_survives(self):
        # Dec 20 CA16 trafficking-law story: density 14.57, high BCS
        # value. Protected node + instrument headline: no penalty.
        cands = [self._cand("law", "BD-JUD", 14.57,
                            "Trafficking law amendment approved")]
        cands += [self._cand("j%d" % i, "BD-JUD", 40.0)
                  for i in range(6)]
        applied = apply_density_penalty(cands, penalty=0.02)
        self.assertNotIn("law", applied)
        self.assertEqual(cands[0]["score"], 0.5)

    def test_soft_penalty_node_relative_and_capped(self):
        cands = [self._cand("low", "BD-ECO", 10.0)]
        cands += [self._cand("e%d" % i, "BD-ECO", 40.0)
                  for i in range(6)]
        applied = apply_density_penalty(cands, penalty=0.02)
        self.assertIn("low", applied)
        self.assertLessEqual(applied["low"], 0.02)
        self.assertGreater(cands[0]["score"], 0.45)  # never a purge

    def test_zero_penalty_identity(self):
        cands = [self._cand("x", "BD-ECO", 1.0)]
        self.assertEqual(apply_density_penalty(cands, penalty=0), {})
        self.assertEqual(cands[0]["score"], 0.5)

    def test_density_score_shape(self):
        low = density_score({"headline": "Trafficking law discussed",
                             "summary": "Officials discussed the law."})
        high = density_score(
            {"headline": "Exports rise 9.25% to $3.5 billion in Dhaka",
             "summary": "Garment exports from Bangladesh rose."})
        self.assertLess(low, high)


class TestPowerWords(unittest.TestCase):
    def test_feeder_gate_and_context(self):
        items = [{
            "id": "p1", "headline": "Constitution reform debated",
            "source": "The Daily Star",
            "body_text": "Lawmakers debated the constitution and "
                         "encroachment of river land during the "
                         "session in parliament on Sunday morning. "
                         "Exports worth a billion dollars grew quickly during the last "
                         "fiscal year according to official data.",
            "facts": [],
        }]
        cands = power_word_candidates(
            items, bank_words=["constitution", "encroachment"],
            gate_outcomes={"constitution": "KEEP",
                           "encroachment": "KEEP"})
        by_word = {c["word"]: c for c in cands}
        self.assertTrue(by_word["constitution"]["gate_pass"])
        self.assertTrue(by_word["constitution"]["syllabus_noun"])
        self.assertIn("constitution",
                      by_word["constitution"]["source_sentence"])
        # Non-bank candidate can never pass (no invented meaning).
        self.assertFalse(by_word["billion"]["gate_pass"])

    def test_gate_blocked_never_passes(self):
        items = [{"id": "p2", "headline": "H",
                  "body_text": "The legislation was discussed by "
                               "lawmakers during the long session in "
                               "parliament on Sunday morning today.",
                  "facts": []}]
        cands = power_word_candidates(
            items, bank_words=["legislation"],
            gate_outcomes={"legislation": "KILL"})
        self.assertFalse(cands[0]["gate_pass"])


class TestSelectionWiring(unittest.TestCase):
    def _articles(self):
        body = ("Bangladesh Bank monetary policy committee held the "
                "policy rate at 10 percent citing inflation control "
                "and reserve stability in the national economy. ") * 4
        return [
            {"id": "s1", "title": "Bangladesh Bank holds policy rate",
             "summary": "", "body_text": body,
             "published": "2026-12-20", "source": "Jugantor",
             "url": "https://jugantor.example/1"},
            {"id": "s2", "title": "Bangladesh Bank keeps policy rate "
             "unchanged", "summary": "", "body_text": body,
             "published": "2026-12-20", "source": "Bangladesh Bank",
             "url": "https://bb.org.bd/2"},
        ]

    def test_authority_breaks_tie_and_rollback(self):
        from p1_selection import select
        arts = self._articles()
        ranked = select(arts, target=12, pool_target=12,
                        reference_date="2026-12-20",
                        authority_weight=0.15, density_penalty=0)
        self.assertEqual(ranked["selected"][0]["article_id"], "s2")
        self.assertEqual(ranked["authority_weight"], 0.15)
        base = select(arts, target=12, pool_target=12,
                      reference_date="2026-12-20",
                      authority_weight=0, density_penalty=0)
        for cand in base["selected"]:
            self.assertEqual(cand["score"], cand["base_score"])


class TestFlags(unittest.TestCase):
    def test_env_rollback_flags(self):
        from master_architect import (authority_weight, dedupe_enabled,
                                      density_penalty,
                                      power_words_enabled)
        old = dict(os.environ)
        try:
            os.environ.update({"NIRJAS_AUTHORITY_WEIGHT": "0",
                               "NIRJAS_DENSITY_PENALTY": "0",
                               "NIRJAS_DEDUPE_QUARANTINE": "0",
                               "NIRJAS_POWER_WORDS": "0"})
            self.assertEqual(authority_weight(), 0.0)
            self.assertEqual(density_penalty(), 0.0)
            self.assertFalse(dedupe_enabled())
            self.assertFalse(power_words_enabled())
        finally:
            os.environ.clear()
            os.environ.update(old)


class TestLearningModuleRepair(unittest.TestCase):
    def test_outline_topped_up_from_story_text(self):
        from learning_module import _ensure_outline
        en = {"summary": "Exports rose in November. Garments led "
                         "the growth across markets.",
              "headline": "Exports rise", "what_happened": [],
              "key_facts": []}
        out = _ensure_outline(["একটি লাইন।"], en, {}, {})
        self.assertGreaterEqual(len(out), 2)
        self.assertLessEqual(len(out), 4)


if __name__ == "__main__":
    unittest.main(verbosity=2)
