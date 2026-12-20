#!/usr/bin/env python3
"""Shadow replay: node_ids + knowledge_map coverage Dec17-20.
Writes node_tagging_shadow_report.json. No live files touched."""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import node_tagging_shadow as nts
import p1_features

ROOT = Path(__file__).resolve().parent.parent
DATES = ["2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20"]


def main():
    report = {"schema": nts.SCHEMA, "dates": {}}
    for date in DATES:
        ed = json.loads((ROOT / "editions" /
                         ("data-%s.json" % date)).read_text())
        bn_path = ROOT / "editions" / ("bn-%s.json" % date)
        bn = json.loads(bn_path.read_text()) if bn_path.exists() \
            else None
        entry = {}
        for profile in ("bcs", "bank"):
            ann, info = nts.shadow_annotate(ed, bn, profile)
            st, mcq = ann["stories"], ann["mcqs"]
            ca = [m for m in mcq if m.get("section") ==
                  "Current Affairs"]
            nodes = collections.Counter(
                n for s in st for n in s["node_ids"])
            weights = {n["id"]: n["profile_weights"].get(profile, 0)
                       for n in p1_features.load_taxonomy(profile)}
            total_tags = sum(nodes.values()) or 1
            entry[profile] = {
                "stories_tagged": sum(1 for s in st if s["node_ids"]),
                "stories": len(st),
                "nodes_per_story": dict(collections.Counter(
                    len(s["node_ids"]) for s in st)),
                "node_counts": dict(nodes.most_common()),
                "node_share_vs_weight": {
                    k: {"share": round(v / total_tags, 3),
                        "weight": weights.get(k)}
                    for k, v in nodes.most_common()},
                "distinct_nodes": len(nodes),
                "mcq_tagged": sum(1 for m in mcq if m["node_ids"]),
                "mcq": len(mcq),
                "ca_mcq_tagged": sum(1 for m in ca if m["node_ids"]),
                "ca_mcq": len(ca),
                "knowledge_map": info["knowledge_map"],
                "untagged": [s["id"] for s in st if not s["node_ids"]],
            }
        # P1 consistency: tagger top vs NodeMatcher.assign top
        ann, _ = nts.shadow_annotate(ed, bn, "bcs")
        matcher = p1_features.NodeMatcher(
            p1_features.load_taxonomy("bcs"), "bcs")
        both = agree = 0
        for s in ann["stories"]:
            node, _, _ = matcher.assign(s["headline"],
                                        s.get("summary") or "")
            if node and s["node_ids"]:
                both += 1
                agree += node["id"] == s["node_ids"][0]
        entry["p1_top_agreement"] = {"agree": agree, "both": both}
        report["dates"][date] = entry
        b = entry["bcs"]
        print(date, "bcs stories %d/%d km %d mcq %d/%d ca %d/%d "
              "nodes %d p1agree %d/%d" % (
                  b["stories_tagged"], b["stories"],
                  b["knowledge_map"], b["mcq_tagged"], b["mcq"],
                  b["ca_mcq_tagged"], b["ca_mcq"],
                  b["distinct_nodes"], agree, both))
    out = Path(__file__).resolve().parent / \
        "node_tagging_shadow_report.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print("wrote", out)


if __name__ == "__main__":
    main()
