#!/usr/bin/env python3
"""P1 shadow selection tests. Runnable both ways:
  python3 tests/test_p1_selection.py
  pytest tests/test_p1_selection.py
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from p1_features import (  # noqa: E402
    FEATURE_ORDER, HARD_REJECTS, PENALTY_WEIGHTS, POSITIVE_FEATURES,
    SCHEMA_VERSION, extract_features, load_taxonomy, score_features,
    tier_for_score, validate_weights, DEFAULT_POSITIVE_WEIGHTS)
from p1_selection import select  # noqa: E402

ENGINE_ROOT = Path(__file__).resolve().parent.parent.parent
BODY = ("Bangladesh Bank cut the policy rate to 9.5 percent on Tuesday, "
        "the governor said, citing inflation falling to 8.2 percent in "
        "November. \"The decision takes effect immediately,\" the central "
        "bank said in a statement. Reserves rose to 32 billion dollars. ") * 4


def art(aid, title, body=BODY, published="2026-12-19T04:00:00+00:00",
        source="Test Wire", summary="", url="https://example.com/x"):
    return {"id": aid, "title": title, "summary": summary,
            "body_text": body, "published": published, "source": source,
            "url": url}


GOOD = art("a1", "Bangladesh Bank cuts policy rate to 9.5 percent")


class TestVector(unittest.TestCase):
    def test_shape_and_order(self):
        r = extract_features(GOOD, {"reference_date": "2026-12-19"})
        self.assertEqual(r["schema_version"], SCHEMA_VERSION)
        self.assertEqual(tuple(r["features"]), FEATURE_ORDER)
        self.assertEqual(len(r["features"]), 18)
        self.assertEqual(FEATURE_ORDER[:10], POSITIVE_FEATURES)
        for value in r["features"].values():
            self.assertGreaterEqual(value, 0.0)
            self.assertLessEqual(value, 1.0)

    def test_penalty_weights_canonical(self):
        self.assertEqual(PENALTY_WEIGHTS, {
            "crime_without_instrument": 0.35, "celebrity": 0.40,
            "sports_fixture": 0.45, "opinion_without_number": 0.35,
            "syndicated_copy": 0.50, "listicle": 0.40,
            "clickbait": 0.20, "stale": 0.60})

    def test_determinism(self):
        a = extract_features(GOOD, {"reference_date": "2026-12-19"})
        b = extract_features(dict(GOOD), {"reference_date": "2026-12-19"})
        self.assertEqual(a, b)

    def test_node_assignment_en_and_bn(self):
        self.assertEqual(extract_features(GOOD)["node_id"], "BD-BANK")
        bn = art("a2", "বাংলাদেশ ব্যাংক নীতি সুদহার কমিয়েছে",
                 body="বাংলাদেশ ব্যাংক নীতি সুদহার কমিয়েছে। " * 30)
        self.assertEqual(extract_features(bn)["node_id"], "BD-BANK")

    def test_bn_keyword_not_matched_inside_word(self):
        # ধান (paddy) inside প্রধানমন্ত্রী and জিন (gene) inside
        # জিনিয়াস must not claim BD-AGRI / SCI-LIFE
        pm = art("a3", "প্রধানমন্ত্রীর ভারত সফর নিয়ে আলোচনা",
                 body="প্রধানমন্ত্রীর সফর নিয়ে আলোচনা চলছে। " * 30)
        self.assertNotEqual(extract_features(pm)["node_id"], "BD-AGRI")
        kids = art("a4", "জিনিয়াস কিডস সিজন-৪-এর সিলেকশন রাউন্ড সম্পন্ন",
                   body="জিনিয়াস কিডস অনুষ্ঠান সম্পন্ন হয়েছে। " * 30)
        self.assertNotEqual(extract_features(kids)["node_id"], "SCI-LIFE")


class TestHardRejects(unittest.TestCase):
    def rejects(self, article, **ctx):
        return extract_features(article, ctx)["hard_rejects"]

    def test_no_body(self):
        self.assertIn("no_body", self.rejects(art("x", GOOD["title"], body="")))

    def test_body_under_300(self):
        r = self.rejects(art("x", GOOD["title"], body="short body text"))
        self.assertIn("body<300", r)
        self.assertNotIn("no_body", r)

    def test_no_node(self):
        r = self.rejects(art("x", "Local man finds unusual stone near pond",
                             body="A man found a stone. " * 40))
        self.assertIn("no_node", r)

    def test_undated(self):
        self.assertIn("undated", self.rejects(art("x", GOOD["title"],
                                                  published="")))
        self.assertIn("undated", self.rejects(art("x", GOOD["title"],
                                                  published="not a date")))

    def test_duplicate_event(self):
        self.assertIn("duplicate_event",
                      self.rejects(GOOD, duplicate_event=True))

    def test_slug_headline(self):
        r = self.rejects(art("x", "bangladesh-bank-cuts-policy-rate"))
        self.assertIn("slug_headline", r)

    def test_hard_reject_order_and_zero_score(self):
        r = extract_features(art("x", "slug-headline-here", body="",
                                 published=""))
        self.assertEqual(r["hard_rejects"],
                         [h for h in HARD_REJECTS if h in r["hard_rejects"]])
        self.assertEqual(r["score"], 0.0)
        self.assertEqual(r["tier"], "reject")


class TestScoring(unittest.TestCase):
    def test_tier_boundaries(self):
        self.assertEqual(tier_for_score(0.65), "must-consider")
        self.assertEqual(tier_for_score(0.6499), "keep")
        self.assertEqual(tier_for_score(0.45), "keep")
        self.assertEqual(tier_for_score(0.4499), "maybe")
        self.assertEqual(tier_for_score(0.25), "maybe")
        self.assertEqual(tier_for_score(0.2499), "reject")
        self.assertEqual(tier_for_score(0.0), "reject")
        self.assertEqual(tier_for_score(1.0), "must-consider")

    def test_score_formula(self):
        feats = {name: 1.0 for name in POSITIVE_FEATURES}
        self.assertEqual(score_features(feats), 1.0)
        feats["stale"] = 1.0
        self.assertAlmostEqual(score_features(feats), 0.4)
        self.assertEqual(score_features({}), 0.0)

    def test_buildability_cap_enforced(self):
        bad = dict(DEFAULT_POSITIVE_WEIGHTS, buildability=0.51)
        with self.assertRaises(ValueError):
            validate_weights(bad)
        with self.assertRaises(ValueError):
            score_features({}, bad)
        with self.assertRaises(ValueError):
            extract_features(GOOD, {"weights": bad})
        with self.assertRaises(ValueError):
            select([GOOD], weights=bad)
        ok = dict(DEFAULT_POSITIVE_WEIGHTS, buildability=0.5)
        self.assertEqual(validate_weights(ok)["buildability"], 0.5)


class TestSelection(unittest.TestCase):
    def pool(self, n=40):
        topics = [
            ("Bangladesh Bank cuts policy rate to %d percent",
             "Bangladesh Bank cut the policy rate, the governor said. "
             "Inflation fell and reserves rose, the central bank said. "),
            ("Parliament passes ordinance on local government %d",
             "Parliament passed the ordinance after a cabinet meeting. "
             "The prime minister said the gazette would follow. "),
            ("IMF approves %d million dollar tranche for Bangladesh",
             "The IMF board approved the tranche under the loan "
             "programme. The World Bank welcomed the decision. "),
            ("Dhaka metro rail carries %d lakh passengers",
             "The metro rail carried record passengers through Dhaka. "
             "The railway authority said the expressway link opened. "),
            ("Cyclone crosses coast, %d districts affected",
             "The cyclone crossed the coast near the Sundarbans. "
             "Flood water entered villages and embankments broke. "),
            ("University admission test result published for %d students",
             "The university published the admission test result. "
             "The education ministry said textbook supply was ready. "),
        ]
        arts = []
        for i in range(n):
            title, body = topics[i % len(topics)]
            arts.append(art("a%02d" % i, title % (i + 2), body=body * 6))
        return arts

    def test_target_and_floor(self):
        r = select(self.pool(), target=12, reference_date="2026-12-19")
        self.assertEqual(r["selected_count"], 12)
        for cand in r["selected"]:
            self.assertGreaterEqual(cand["score"], 0.25)
            self.assertEqual(cand["hard_rejects"], [])

    def test_no_padding_below_floor(self):
        junk = [art("j%d" % i, "Local man finds unusual stone %d" % i,
                    body="A man found a stone near a pond. " * 40)
                for i in range(20)]
        r = select(junk, target=12, reference_date="2026-12-19")
        self.assertEqual(r["selected_count"], 0)
        self.assertEqual(r["shortfall"], 12)

    def test_target_range(self):
        with self.assertRaises(ValueError):
            select(self.pool(), target=11)
        with self.assertRaises(ValueError):
            select(self.pool(), target=51)

    def test_determinism(self):
        a = select(self.pool(), target=15, reference_date="2026-12-19")
        b = select(list(reversed(self.pool())), target=15,
                   reference_date="2026-12-19")
        self.assertEqual([c["article_id"] for c in a["selected"]],
                         [c["article_id"] for c in b["selected"]])

    def test_pool_target_and_exclude(self):
        # ADR-0004: ranked pool continuation beyond story target;
        # excluded ids never enter, page prefix unchanged by tail.
        base = select(self.pool(60), target=12,
                      reference_date="2026-12-19")
        pooled = select(self.pool(60), target=12, pool_target=30,
                        reference_date="2026-12-19")
        self.assertGreater(pooled["selected_count"], 12)
        self.assertEqual(
            [c["article_id"] for c in pooled["selected"][:12]],
            [c["article_id"] for c in base["selected"]])
        top = base["selected"][0]["article_id"]
        excl = select(self.pool(60), target=12, pool_target=30,
                      reference_date="2026-12-19",
                      exclude_ids={top})
        self.assertNotIn(top,
                         [c["article_id"] for c in excl["selected"]])
        self.assertEqual(excl["excluded_count"], 1)
        with self.assertRaises(ValueError):
            select(self.pool(), target=12, pool_target=11)

    def test_duplicate_cluster_one_survivor(self):
        arts = [art("d1", "Bangladesh Bank cuts policy rate to 9.5 percent"),
                art("d2", "Bangladesh Bank cuts policy rate, governor says")]
        r = select(arts, target=12, reference_date="2026-12-19",
                   cluster_map={"d1": "c1", "d2": "c1"})
        self.assertEqual(r["selected_count"], 1)
        self.assertEqual(r["hard_reject_counts"].get("duplicate_event"), 1)

    def test_quota_caps(self):
        words = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot",
                 "golf", "hotel", "india", "juliet", "kilo", "lima",
                 "mike", "november", "oscar", "papa", "quebec", "romeo",
                 "sierra", "tango"]
        same = [art("s%02d" % i,
                    "Bangladesh Bank policy rate decision %s percent" % w)
                for i, w in enumerate(words)]
        r = select(same, target=12, reference_date="2026-12-19",
                   node_cap=4, topic_cap=6,
                   cluster_map={a["id"]: "cl-" + a["id"] for a in same})
        self.assertLessEqual(r["node_counts"].get("BD-BANK", 0), 4)
        for count in r["topic_counts"].values():
            self.assertLessEqual(count, 6)
        self.assertGreater(r["deferred_by_quota"], 0)

    def test_mmr_diversity(self):
        # near-identical high scorers vs one slightly weaker different
        # story: MMR must not fill the head with clones only
        clones = [art("c%d" % i,
                      "Bangladesh Bank cuts policy rate to 9.5 percent")
                  for i in range(6)]
        other = art("z1", "Parliament passes ordinance on local "
                          "government reform, 300 members vote")
        r = select(clones + [other], target=12,
                   reference_date="2026-12-19")
        ids = [c["article_id"] for c in r["selected"]]
        self.assertIn("z1", ids)
        self.assertLess(ids.index("z1"), len(ids) - 1,
                        "diverse story buried behind all clones: %s" % ids)


class TestTaxonomy(unittest.TestCase):
    REQUIRED = {"id", "label", "profile_weights", "durability_days",
                "required_slots", "question_types", "canonical_sources",
                "counterexamples"}

    def check_profile(self, profile):
        path = ENGINE_ROOT / "docs" / "taxonomy" / ("%s.json" % profile)
        doc = json.loads(path.read_text(encoding="utf-8"))
        nodes = doc["nodes"]
        self.assertEqual(len(nodes), 30)
        ids = [n["id"] for n in nodes]
        self.assertEqual(len(set(ids)), 30, "duplicate node ids")
        for node in nodes:
            self.assertTrue(self.REQUIRED <= set(node), node["id"])
            self.assertRegex(node["id"], r"^[A-Z]+(-[A-Z]+)?$")  # PEOPLE/SPORT are legacy single-word IDs
            self.assertIn("bcs", node["profile_weights"])
            self.assertIn("bank", node["profile_weights"])
            self.assertGreater(node["durability_days"], 0)
            self.assertTrue(node["required_slots"])
            self.assertTrue(node["question_types"])
            self.assertTrue(node["canonical_sources"])
            self.assertTrue(node["counterexamples"])
            self.assertTrue(node["keywords"]["en"], node["id"])
            self.assertTrue(node["keywords"]["bn"], node["id"])
        total = sum(n["profile_weights"][profile] for n in nodes)
        self.assertAlmostEqual(total, 1.0, places=3)
        self.assertEqual(load_taxonomy(profile), nodes)
        return set(ids)

    def test_bcs_taxonomy(self):
        ids = self.check_profile("bcs")
        # stable legacy IDs preserved verbatim
        for legacy in ("BD-GOV", "BD-ECO", "BD-BANK", "BD-NATL",
                       "INT-ORG", "INT-REL", "PEOPLE", "SPORT"):
            self.assertIn(legacy, ids)

    def test_bank_taxonomy(self):
        ids = self.check_profile("bank")
        self.assertIn("BD-BANK", ids)
        self.assertTrue(any(i.startswith("BNK-") for i in ids))


if __name__ == "__main__":
    unittest.main(verbosity=2)
