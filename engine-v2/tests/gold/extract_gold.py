#!/usr/bin/env python3
"""Build a versioned gold EN/BN pair file from hand-repaired editions.

  python3 extract_gold.py --version 1 --dates 2026-12-17,2026-12-18,2026-12-19,2026-12-20

Reads editions/data-<date>.json (EN) + editions/bn-<date>.json (BN
overlay, keyed by story id) from the engine root and writes
gold_pairs_v<version>.json beside this script. Refuses to overwrite an
existing version: gold is never regenerated in place (see README.md).
A new edition set or a changed filter means a NEW version number.

Filter, in order: both sides headline+summary non-empty; BN story
bn_sense 0 SEVERE (engine-v2/bn_sense_gate.check_bn_story); numeral
multisets of EN headline+summary == BN headline+summary exactly
(gold_common.numeral_diff). Excluded stories are recorded with the
reason, never silently dropped. Cap 120 pairs (complete stories
first; the Dec 17-20 set is below the cap, so nothing is truncated).
"""
import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
ENGINE_V2 = HERE.parent.parent
ROOT = ENGINE_V2.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ENGINE_V2))
import gold_common as gc  # noqa: E402
import bn_sense_gate  # noqa: E402

CAP = 120


def extract(dates, editions_dir):
    pairs, excluded = [], []
    counts = {"stories_seen": 0, "incomplete": 0, "bn_sense_severe": 0,
              "numeral_mismatch": 0, "included": 0}
    for date in dates:
        en = json.loads((editions_dir / f"data-{date}.json")
                        .read_text(encoding="utf-8"))
        bn = json.loads((editions_dir / f"bn-{date}.json")
                        .read_text(encoding="utf-8"))
        for story in en["stories"]:
            counts["stories_seen"] += 1
            sid = story["id"]
            b = (bn.get("stories") or {}).get(sid) or {}
            en_h, en_s = story.get("headline") or "", story.get("summary") or ""
            bn_h, bn_s = b.get("headline") or "", b.get("summary") or ""
            base = {"date": date, "story_id": sid,
                    "en_headline": en_h, "bn_headline": bn_h}
            if not (en_h.strip() and en_s.strip()
                    and bn_h.strip() and bn_s.strip()):
                counts["incomplete"] += 1
                excluded.append({**base, "reason": "incomplete"})
                continue
            sense = bn_sense_gate.check_bn_story(b, sid)
            if sense["severe_count"]:
                counts["bn_sense_severe"] += 1
                excluded.append({**base, "reason": "bn_sense_severe",
                                 "severe_by_rule": sense["severe_by_rule"]})
                continue
            en_only, bn_only = gc.numeral_diff(en_h + " " + en_s,
                                               bn_h + " " + bn_s)
            if en_only or bn_only:
                counts["numeral_mismatch"] += 1
                excluded.append({**base, "reason": "numeral_mismatch",
                                 "en_only_numerals": en_only,
                                 "bn_only_numerals": bn_only})
                continue
            src = (story.get("sources") or [{}])[0]
            pairs.append({
                "pair_id": f"{date}:{sid}",
                "date": date,
                "story_id": sid,
                "category": story.get("category") or "",
                "source": {
                    "publication": src.get("publication") or "",
                    "host": urlparse(src.get("url") or "").netloc,
                    "url": src.get("url") or "",
                    "date": src.get("date") or "",
                },
                "en": {"headline": en_h, "summary": en_s},
                "bn": {"headline": bn_h, "summary": bn_s},
                "numerals": {
                    "headline_en": gc.numerals(en_h),
                    "headline_bn": gc.numerals(bn_h),
                    "summary_en": gc.numerals(en_s),
                    "summary_bn": gc.numerals(bn_s),
                },
                "entities": gc.entities(en_h + " " + en_s,
                                        bn_h + " " + bn_s),
                "bn_facts": gc.facts_from_bn_story(b),
                "bn_sense": {"severe": sense["severe_count"],
                             "advisory": sense["advisory_count"]},
            })
    counts["included"] = len(pairs)
    if len(pairs) > CAP:
        raise SystemExit(f"{len(pairs)} pairs exceeds cap {CAP}; "
                         "raise the cap deliberately or split versions")
    return pairs, excluded, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", type=int, required=True)
    ap.add_argument("--dates", required=True,
                    help="comma-separated edition dates")
    ap.add_argument("--created", required=True,
                    help="creation date YYYY-MM-DD (recorded, not guessed)")
    ap.add_argument("--editions-dir", default=str(ROOT / "editions"))
    args = ap.parse_args()
    out = HERE / f"gold_pairs_v{args.version}.json"
    if out.exists():
        raise SystemExit(f"{out} exists; gold is never regenerated in "
                         "place -- bump --version (see README.md)")
    dates = [d.strip() for d in args.dates.split(",") if d.strip()]
    pairs, excluded, counts = extract(dates, Path(args.editions_dir))
    doc = {
        "metadata": {
            "version": args.version,
            "created": args.created,
            "purpose": "P2 gold EN/BN pairs: hand-repaired, approved "
                       "edition text used as the regression baseline "
                       "for bn_sense, numeral preservation, entity "
                       "recording and composer divergence "
                       "(tests/test_p2_gold.py).",
            "never_regenerated_in_place": "Do not edit or regenerate "
                "this file. Corrections or new editions go in a new "
                "gold_pairs_v<N+1>.json; tests pin the version they "
                "assert against.",
            "source_editions": [
                f"editions/data-{d}.json + editions/bn-{d}.json"
                for d in dates],
            "source_dates": dates,
            "provenance": "Dec 17-20 2026 editions, hand-repaired and "
                          "eye-read before publish (Dec 17 garble "
                          "repair, Dec 19 30-story rebuild, Dec 20 "
                          "25-story edition). EN side is the app-format "
                          "data file; BN side is the bn overlay keyed "
                          "by story id.",
            "headline_note": "EN and BN headlines are the aligned "
                             "headlines of the same story, NOT literal "
                             "translations of each other (the BN "
                             "headline is often the source paper's own "
                             "framing). Summaries are close "
                             "translations. Numeral equality is "
                             "therefore asserted on headline+summary "
                             "combined, which is the strictest reading.",
            "filter": [
                "EN and BN headline+summary all non-empty",
                "BN story bn_sense 0 severe "
                "(bn_sense_gate.check_bn_story)",
                "digit-normalised numeral multisets of EN "
                "headline+summary == BN headline+summary exactly "
                "(unit conversions and spelled-out numbers count "
                "as mismatches)",
            ],
            "cap": CAP,
            "counts": counts,
            "counts_by_date": {
                d: sum(1 for p in pairs if p["date"] == d) for d in dates},
        },
        "excluded": excluded,
        "pairs": pairs,
    }
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
                   encoding="utf-8")
    print(f"wrote {out}: {counts}")


if __name__ == "__main__":
    main()
