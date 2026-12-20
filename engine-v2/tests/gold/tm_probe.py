#!/usr/bin/env python3
"""Headline-skeleton translation-memory assessment (P2 slice C).

Question: would a TM keyed on the gold BN headline skeleton (numerals
masked to <NUM>, punctuation stripped; gold_common.headline_skeleton)
rescue Bengali headlines that convert currently drops with
"no English translation"?

Method: build skeleton -> gold EN headline from gold_pairs_v1.json,
then score the dropped BN headlines in the Dec 19/20 pool174u convert
logs (~/workspace/p1-convert-proof-2026-12-20/pool174u-<date>/
convert.log) at three strictness levels:
  exact skeleton match      -- safe to reuse the EN headline template
  token Jaccard >= 0.8      -- near-duplicate, still needs checking
  token Jaccard >= 0.6      -- same-event territory; reuse is UNSAFE
                               (numbers/details differ: the probe
                               prints examples, e.g. 132 vs 134 BGB
                               platoons)

Run:  python3 tm_probe.py [--gold gold_pairs_v1.json] [--logs ...]
Importable: coverage(gold_pairs, dropped_headlines) -> dict.
Stdlib only. Read-only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gold_common as gc  # noqa: E402

DEFAULT_LOGS = [
    Path.home() / "workspace/p1-convert-proof-2026-12-20"
    / f"pool174u-{d}" / "convert.log"
    for d in ("2026-12-19", "2026-12-20")
]
_DROPPED_RE = re.compile(r"no English translation: (.+)\)\s*$")


def build_tm(pairs):
    """skeleton -> [(pair_id, en_headline, bn_headline)]"""
    tm = {}
    for p in pairs:
        tm.setdefault(gc.headline_skeleton(p["bn"]["headline"]), []).append(
            (p["pair_id"], p["en"]["headline"], p["bn"]["headline"]))
    return tm


def dropped_headlines(log_paths):
    """[(log_name, headline)] for every 'no English translation' drop."""
    out = []
    for path in log_paths:
        if not Path(path).exists():
            continue
        for line in Path(path).read_text(encoding="utf-8",
                                         errors="replace").splitlines():
            m = _DROPPED_RE.search(line)
            if m:
                out.append((Path(path).parent.name, m.group(1).strip()))
    return out


def coverage(pairs, dropped):
    tm = build_tm(pairs)
    skeletons = [(skel, set(skel.split())) for skel in tm]
    exact, fuzzy = [], []
    for log, headline in dropped:
        skel = gc.headline_skeleton(headline)
        if skel in tm:
            exact.append((log, headline, tm[skel][0][1]))
            continue
        toks = set(skel.split())
        best_j, best = 0.0, None
        for gskel, gtoks in skeletons:
            j = len(toks & gtoks) / max(1, len(toks | gtoks))
            if j > best_j:
                best_j, best = j, tm[gskel][0]
        fuzzy.append((best_j, log, headline, best[1] if best else ""))
    fuzzy.sort(reverse=True)
    n = len(dropped)
    return {
        "gold_pairs": len(pairs),
        "gold_skeletons": len(tm),
        "dropped_lines": n,
        "dropped_unique": len({h for _, h in dropped}),
        "exact": exact,
        "jaccard_ge_0_8": sum(1 for f in fuzzy if f[0] >= 0.8),
        "jaccard_ge_0_6": sum(1 for f in fuzzy if f[0] >= 0.6),
        "jaccard_ge_0_5": sum(1 for f in fuzzy if f[0] >= 0.5),
        "best_fuzzy": fuzzy[:10],
        "exact_rate": (len(exact) / n) if n else 0.0,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gold", default=str(HERE / "gold_pairs_v1.json"))
    ap.add_argument("--logs", nargs="*", default=[str(p) for p in DEFAULT_LOGS])
    args = ap.parse_args()
    pairs = json.loads(Path(args.gold).read_text(encoding="utf-8"))["pairs"]
    dropped = dropped_headlines(args.logs)
    r = coverage(pairs, dropped)
    print(f"gold pairs {r['gold_pairs']}, unique BN headline skeletons "
          f"{r['gold_skeletons']}")
    print(f"dropped BN headlines: {r['dropped_lines']} lines, "
          f"{r['dropped_unique']} unique")
    print(f"exact skeleton match: {len(r['exact'])} "
          f"({r['exact_rate']:.1%} of dropped lines)")
    for log, headline, en in r["exact"]:
        print(f"  EXACT [{log}] {headline} => {en}")
    for th in ("0_8", "0_6", "0_5"):
        print(f"token Jaccard >= {th.replace('_', '.')}: "
              f"{r[f'jaccard_ge_{th}']}")
    print("best fuzzy matches (same event, NOT safe to reuse verbatim):")
    for j, log, headline, en in r["best_fuzzy"]:
        print(f"  {j:.2f} [{log}] {headline}  || gold EN: {en}")
    print("recommendation: SKIP headline-skeleton TM -- exact coverage "
          "is ~0 and fuzzy hits are same-event headlines whose numbers "
          "differ from gold. Clause/lexicon coverage in the composer "
          "is the lever, not skeleton reuse. Revisit only when gold "
          "grows by an order of magnitude.")


if __name__ == "__main__":
    main()
