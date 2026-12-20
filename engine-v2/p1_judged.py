#!/usr/bin/env python3
"""P1 judged-set infrastructure + replay. PROXY LABELS ONLY. SHADOW.

There are no human raters. Every label here is a PROXY derived from
the operator pipeline's own outputs:

- proxy_label: keep/maybe/reject from decisions-<date>.json
  (step3_decide.py output, i.e. the current rule engine judging
  itself), and
- published: inclusion in published-<date>.json stories, matched by
  source URL, falling back to exact normalised headline.

Circularity warning: P1 features deliberately encode the same signals
the current decider uses (node/topic match, consequence, verifiability,
body presence), the taxonomy keyword lexicon merges the incumbent's
RULES.md Strong terms into primary nodes, and the "current selection"
top-15 is keep-labelled by construction. Proxy precision@15 therefore measures agreement with the
incumbent, NOT editorial quality. It can catch a P1 regression that
disagrees wildly; it cannot prove P1 is better. A real judged set
(300 articles, 3 raters, Krippendorff alpha >= 0.7, MASTER_PROMPT P1)
does not exist yet and nothing here substitutes for it.

Replay metrics (per date, current vs P1):
- precision@15 (PROXY): share of the top 15 that are operator-keep
  or published.
- yield: selected count meeting the quality floor (current: page
  selection_order length; P1: selected at score >= 0.25), plus
  published story count for the current path.
- estimated convertible: selected ids present in items-<date>.json
  (items that already passed Step 4/5/6 build). For P1 selections
  outside items-*.json convertibility was never attempted, so this
  is a lower bound, not an estimate of the true rate.
- duplicate-event rate: (selected - distinct clusters) / selected.
  P1 hard-rejects duplicate cluster members, so its 0 is by
  construction, not a discovery.
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

from p1_selection import select as p1_select

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
PROXY = "PROXY (operator decisions + published inclusion; no human raters)"


def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _norm_title(title):
    return re.sub(r"\s+", " ", (title or "").strip().lower())


def load_run(date, runs_dir=RUNS):
    """Merge one run's artifacts into article dicts + proxy labels."""
    base = Path(runs_dir) / date
    articles = _load(base / ("articles-%s.json" % date))["articles"]
    bodies = _load(base / ("bodies-cache-%s.json" % date))["articles"]
    decisions = {d["id"]: d for d in
                 _load(base / ("decisions-%s.json" % date))["decisions"]}
    clusters = _load(base / ("clusters-%s.json" % date))["clusters"]
    page = _load(base / ("page-%s.json" % date))
    items = _load(base / ("items-%s.json" % date))["items"]
    published = _load(base / ("published-%s.json" % date))

    merged = []
    for art in articles:
        art = dict(art)
        cached = bodies.get(art["id"]) or {}
        if not art.get("body_text"):
            art["body_text"] = cached.get("body_text") or ""
        merged.append(art)

    cluster_map, cluster_sizes = {}, {}
    for idx, cluster in enumerate(clusters):
        cid = "cluster-%d" % idx
        sources = set()
        for member in cluster.get("members_detail", []):
            sources.add(member.get("source") or "")
        for member_id in cluster.get("members", []):
            cluster_map[member_id] = cid
        cluster_sizes[cid] = max(1, len([s for s in sources if s]))

    published_urls = {s.get("Direct URL") for s in published.get("sources", [])}
    published_titles = {_norm_title(s.get("headline"))
                        for s in published.get("stories", [])}
    published_ids = {a["id"] for a in merged
                     if a.get("url") in published_urls
                     or _norm_title(a.get("title")) in published_titles}

    return {
        "date": date,
        "articles": merged,
        "decisions": decisions,
        "cluster_map": cluster_map,
        "cluster_sizes": cluster_sizes,
        "current_selection": [x["id"] for x in page.get("selection_order", [])],
        "item_ids": {i["id"] for i in items},
        "published_ids": published_ids,
        "published_story_count": len(published.get("stories", [])),
    }


def build_judged_set(dates, runs_dir=RUNS):
    """PROXY judged rows for the given run dates."""
    rows = []
    for date in dates:
        run = load_run(date, runs_dir)
        for art in run["articles"]:
            dec = run["decisions"].get(art["id"])
            rows.append({
                "date": date,
                "article_id": art["id"],
                "proxy_label": dec["decision"] if dec else "undecided",
                "published": art["id"] in run["published_ids"],
                "topic_primary": (dec or {}).get("topic_primary", ""),
                "label_source": PROXY,
            })
    return rows


def write_seed(dates, out_path, runs_dir=RUNS):
    """Write the PROXY seed: keep/maybe/published rows in full, reject
    rows as counts only (they are the overwhelming, least informative
    class and would bloat the seed)."""
    rows = build_judged_set(dates, runs_dir)
    kept = [r for r in rows
            if r["proxy_label"] in ("keep", "maybe") or r["published"]]
    seed = {
        "label_source": PROXY,
        "warning": "Agreement with the incumbent decider, not editorial "
                   "quality. See p1_judged.py docstring.",
        "dates": list(dates),
        "counts": dict(Counter((r["date"], r["proxy_label"]) for r in rows)),
        "counts_note": "keys are \"date|proxy_label\" in the written file",
        "rows": kept,
    }
    seed["counts"] = {"%s|%s" % k: v for k, v in seed["counts"].items()}
    Path(out_path).write_text(json.dumps(seed, ensure_ascii=False, indent=1)
                              + "\n", encoding="utf-8")
    return seed


def _metrics(run, selected_ids):
    decisions, published = run["decisions"], run["published_ids"]
    top15 = selected_ids[:15]
    hits = sum(1 for aid in top15
               if (decisions.get(aid) or {}).get("decision") == "keep"
               or aid in published)
    clusters = [run["cluster_map"].get(aid, "solo-" + aid)
                for aid in selected_ids]
    return {
        "selected": len(selected_ids),
        "precision_at_15_proxy": round(hits / len(top15), 4) if top15 else None,
        "precision_at_15_hits": "%d/%d" % (hits, len(top15)),
        "in_items_pool_convertible_lower_bound":
            sum(1 for aid in selected_ids if aid in run["item_ids"]),
        "duplicate_event_rate": round(
            (len(clusters) - len(set(clusters))) / len(clusters), 4)
        if clusters else None,
        "proxy_labels_in_selection": dict(Counter(
            (decisions.get(aid) or {}).get("decision", "undecided")
            for aid in selected_ids)),
    }


def replay(date, profile="bcs", target=30, runs_dir=RUNS):
    """Current selection vs P1 shadow selection on one run's artifacts."""
    run = load_run(date, runs_dir)
    result = p1_select(run["articles"], profile=profile, target=target,
                       reference_date=date, cluster_map=run["cluster_map"],
                       cluster_sizes=run["cluster_sizes"])
    p1_ids = [c["article_id"] for c in result["selected"]]
    current_ids = run["current_selection"]
    return {
        "date": date,
        "label_source": PROXY,
        "articles": len(run["articles"]),
        "published_stories_in_run_artifact": run["published_story_count"],
        "current": _metrics(run, current_ids),
        "p1_shadow": _metrics(run, p1_ids),
        "overlap_selected": len(set(current_ids) & set(p1_ids)),
        "p1_tier_counts": result["tier_counts"],
        "p1_hard_reject_counts": result["hard_reject_counts"],
        "p1_eligible": result["eligible_count"],
        "p1_deferred_by_quota": result["deferred_by_quota"],
        "p1_node_counts": result["node_counts"],
        "p1_top15": [{"id": c["article_id"], "node": c["node_id"],
                      "score": c["score"], "tier": c["tier"],
                      "title": c["title"][:110]}
                     for c in result["selected"][:15]],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dates", nargs="+",
                        default=["2026-12-19", "2026-12-20"])
    parser.add_argument("--profile", default="bcs", choices=["bcs", "bank"])
    parser.add_argument("--target", type=int, default=30)
    parser.add_argument("--write-seed", metavar="PATH",
                        help="also write the PROXY judged seed JSON")
    parser.add_argument("--seed-dates", nargs="+",
                        default=["2026-12-17", "2026-12-18",
                                 "2026-12-19", "2026-12-20"])
    args = parser.parse_args(argv)
    if args.write_seed:
        seed = write_seed(args.seed_dates, args.write_seed)
        print("PROXY seed written: %s (%d rows, counts %s)"
              % (args.write_seed, len(seed["rows"]), seed["counts"]))
    for date in args.dates:
        print(json.dumps(replay(date, args.profile, args.target),
                         ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
