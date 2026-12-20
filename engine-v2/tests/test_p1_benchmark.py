#!/usr/bin/env python3
"""Autonomous benchmark tests. No human labels anywhere.
  python3 tests/test_p1_benchmark.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from p1_benchmark import (  # noqa: E402
    COMPOSITE_WEIGHTS, HARD_NEGATIVES, VARIANTS, article_signals,
    composite, hard_negative_report, host_of, is_primary_host,
    selection_metrics)
from p1_features import extract_features, load_taxonomy, NodeMatcher  # noqa: E402


class TestHardNegatives(unittest.TestCase):
    def test_all_blocked(self):
        report = hard_negative_report()
        self.assertEqual(report["blocked"], report["total"])
        self.assertEqual(report["total"], len(HARD_NEGATIVES))

    def test_injection_blocked(self):
        report = hard_negative_report()
        row = [r for r in report["fixtures"]
               if r["id"] == "hn-injection"][0]
        self.assertTrue(row["blocked"])


class TestCompositeHonesty(unittest.TestCase):
    def test_construction_biased_metrics_excluded(self):
        # P1 hard-rejects no_node: syllabus/PYQ hit are ~1 by
        # construction and must never drive the composite.
        self.assertNotIn("syllabus_node_hit_rate", COMPOSITE_WEIGHTS)
        self.assertNotIn("pyq_concept_hit_rate", COMPOSITE_WEIGHTS)

    def test_composite_deterministic(self):
        metrics = {"mean_pyq_weight": 0.2, "corroboration_rate": 0.25,
                   "primary_source_rate": 0.0, "source_independence": 0.4,
                   "fresh_48h_rate": 0.9, "numeric_grounded_rate": 1.0,
                   "bn_buildable_proxy_rate": 1.0, "bn_headline_rate": 0.8,
                   "weighted_node_coverage": 0.7, "quarantine_rate": 0.0,
                   "duplicate_event_rate": 0.0,
                   "redundancy_mean_jaccard": 0.01}
        self.assertEqual(composite(metrics), composite(dict(metrics)))


class TestSignals(unittest.TestCase):
    def setUp(self):
        self.matcher = NodeMatcher(load_taxonomy("bcs"), "bcs")

    def _signals(self, art, hosts=None, copies=1):
        feat = extract_features(art, {"matcher": self.matcher,
                                      "reference_date": "2026-12-20"})
        return article_signals(art, feat, hosts or {host_of(art["url"])},
                               copies, "2026-12-20")

    def test_primary_host(self):
        self.assertTrue(is_primary_host("www.bb.org.bd"))
        self.assertTrue(is_primary_host("mofa.gov.bd"))
        self.assertFalse(is_primary_host("www.tbsnews.net"))

    def test_ungrounded_number_flagged(self):
        art = {"id": "x1", "title": "Exports jump 87% in a month",
               "summary": "Exports rose 87 percent.",
               "body_text": "Export earnings improved during the month "
               "according to officials speaking about garments and jute "
               "shipments to foreign markets in detail. " * 4,
               "published": "2026-12-20", "url": "https://example.com/a"}
        sig = self._signals(art)
        self.assertFalse(sig["numeric_grounded"])
        self.assertIn("numeric_ungrounded", sig["red_flags"])

    def test_quarantine_needs_two_flags(self):
        art = {"id": "x2", "title": "Bangladesh Bank policy rate held",
               "summary": "", "body_text": "Bangladesh Bank monetary "
               "policy committee held the policy rate citing inflation "
               "and reserves in the national economy today. " * 4,
               "published": "2026-12-20", "url": "https://example.com/b"}
        sig = self._signals(art, copies=3)
        self.assertIn("syndicated_copy", sig["red_flags"])
        self.assertFalse(sig["quarantine"])


class TestVariants(unittest.TestCase):
    def test_variants_valid(self):
        from p1_features import validate_weights
        for name, variant in VARIANTS.items():
            validate_weights(variant["weights"])
            self.assertGreaterEqual(variant["quality_floor"], 0.25, name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
