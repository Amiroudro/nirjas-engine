#!/usr/bin/env python3
"""Shadow node tagging + knowledge_map tests. Run: python3 this file."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import node_tagging_shadow as nts

ROOT = Path(__file__).resolve().parents[2]
PASS = FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
        print("ok", name)
    else:
        FAIL += 1
        print("FAIL", name)


def main():
    check("flag default off", not nts.enabled({}))
    check("flag on", nts.enabled({nts.FLAG: "1"}))
    tagger = nts.NodeTagger("bcs")
    t = tagger.tag_text(
        "Bangladesh Bank raises policy rate",
        "The central bank monetary policy decision affects interest rate.")
    check("bank tagged", t and t[0]["id"] == "BD-BANK")
    check("evidence spans", t and all(
        "span" in e or e["field"] == "source_story"
        for e in t[0]["evidence"]))
    check("confidence bounded", t and 0 < t[0]["confidence"] < 1)
    check("weak abstains", tagger.tag_text(
        "Local man wins raffle", "A happy day in the village.") == [])
    check("crime no instrument abstains", tagger.tag_text(
        "Two killed in attack at home",
        "Police arrested a suspect after the murder.") == [])
    check("generic district no geo", all(
        x["id"] != "BD-GEO" for x in tagger.tag_text(
            "BGB deployed in nine districts",
            "Platoons deployed across the district.")))
    check("max 3 nodes", len(tagger.tag_text(
        "Parliament passes budget as Bangladesh Bank cuts policy rate "
        "and election commission announces polling",
        "inflation gdp export remittance")) <= 3)
    # MCQ inheritance + vocab abstain
    tags = {"CA01": [{"id": "BD-BANK", "confidence": 0.8,
                      "score": 12, "evidence": []}]}
    m = tagger.tag_mcq({"section": "Current Affairs",
                        "source": "CA01", "question": "?"}, tags)
    check("ca mcq inherits", m and m[0]["id"] == "BD-BANK")
    check("vocab mcq abstains", tagger.tag_mcq(
        {"section": "Vocabulary", "source": "CA01",
         "question": "What does benchmark mean?"}, tags) == [])
    # knowledge_map honesty
    story = {"id": "CA01", "headline": "Exports fall",
             "one_liner": "x", "learning_module": {
                 "extra_knowledge": [
                     {"term": "Remittance", "meaning": "প্রবাসী আয়",
                      "source": "Bangladesh Bank"},
                     {"term": "RMG", "meaning": "তৈরি পোশাক",
                      "source": "EPB"}],
                 "institutions": [
                     {"name": "EPB", "role": "রপ্তানি প্রচার",
                      "source": "EPB"}],
                 "topic_gk": {"distinctions": [
                     {"a": "রেমিট্যান্স", "b": "রপ্তানি আয়",
                      "points": ["আলাদা"]}],
                     "sources": [{"name": "BB"}]}}}
    km = nts.build_knowledge_map(story, {"headline": "রপ্তানি কমেছে",
                                         "summary": "সারাংশ"})
    check("km built", km and len(km["nodes"]) >= 4)
    ids = {n["id"] for n in km["nodes"]}
    check("km edges valid", all(e["from"] in ids and e["to"] in ids
                                for e in km["edges"]))
    check("km app shape", all(
        "label_bn" in n and "kind" in n for n in km["nodes"]) and
        all("label_bn" in e for e in km["edges"]))
    check("km thin abstains", nts.build_knowledge_map(
        {"headline": "x", "learning_module": {}}) is None)
    # replay determinism on real edition
    ed = json.loads((ROOT / "editions/data-2026-12-20.json")
                    .read_text())
    bn = json.loads((ROOT / "editions/bn-2026-12-20.json")
                    .read_text())
    a, ia = nts.shadow_annotate(ed, bn, "bcs")
    b, ib = nts.shadow_annotate(ed, bn, "bcs")
    check("deterministic", json.dumps(a, sort_keys=True) ==
          json.dumps(b, sort_keys=True) and ia == ib)
    check("input unmutated", "node_ids" not in ed["stories"][0])
    check("coverage sane", 0 < sum(
        1 for s in a["stories"] if s["node_ids"]) < len(a["stories"]))
    print("PASS %d FAIL %d" % (PASS, FAIL))
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
