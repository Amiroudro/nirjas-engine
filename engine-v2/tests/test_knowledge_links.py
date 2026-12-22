"""Offline regression checks for the article reading layer."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import knowledge_links as links


class KnowledgeTests(unittest.TestCase):
    def test_every_topic_has_a_reachable_cited_pair(self):
        links.validate(links.CATALOG)
        for t in links.CATALOG["topics"]:
            with self.subTest(topic=t["id"]):
                example = t["triggers"][0].replace("+", " ")
                self.assertIn(t["id"], links.classify({"headline": example}))
                self.assertTrue(t["contrast"])
                self.assertNotEqual(*[side["bn"] for side in t["pair"]])

    def test_engine_and_dart_export_share_one_catalog(self):
        dart = subprocess.check_output([sys.executable, links.__file__], text=True)
        self.assertEqual(json.loads(dart.split("'''")[1]), links.CATALOG)

    def test_no_match_across_fields_or_in_substrings(self):
        self.assertEqual(links.classify({"headline": "Congress", "summary": "Trump veto"}), [])
        self.assertEqual(links.classify({"headline": "Who will help us with private matters?"}), [])
        self.assertEqual(links.classify({"headline": "US constitutional amendment"}), [])
        self.assertEqual(links.classify({"headline": "vote on a bill"}), [])

    def test_overlay_priority_and_limit(self):
        matches = links.classify(
            {"headline": "IMF talks", "summary": "GDP inflation remittances"},
            {"headline": "বাংলাদেশ ব্যাংকের নির্দেশনা"})
        self.assertEqual(matches[:2], ["finance", "central"])
        self.assertEqual(len(matches), 3)

    def test_metadata_is_idempotent_and_evidence_is_untouched(self):
        rows = [{"id": "X", "headline": "Nipah virus", "sources": [{"url": "example"}]},
                {"id": "Y", "knowledge_refs": {"topics": ["wrong"]}}]
        before = copy.deepcopy(rows[0])
        self.assertEqual(links.attach(rows, {})["linked"], 1)
        links.attach(rows, {})
        self.assertEqual(rows[0].pop("knowledge_refs"), {"version": 1, "topics": ["nipah"]})
        self.assertEqual(rows[0], before)
        self.assertEqual(rows[1], {"id": "Y"})

    def test_rejects_missing_source_and_duplicate_topic(self):
        catalog = copy.deepcopy(links.CATALOG)
        catalog["topics"].append(catalog["topics"][0])
        with self.assertRaises(ValueError):
            links.validate(catalog)
        catalog["topics"][0]["pair"][0]["src"] = "broken"
        with self.assertRaises(KeyError):
            links.validate(catalog)


if __name__ == "__main__":
    unittest.main()
