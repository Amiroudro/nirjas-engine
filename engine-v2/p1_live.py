#!/usr/bin/env python3
"""P1 live selection wiring (ADR-0003/0004, 2026-12-20).

P1 selection (p1_selection.select, chosen variant
v1-corroboration-up from the autonomous benchmark) replaces the
Step-3 keep/maybe split as the source of the convert pool:

- The ranked P1 pool (default top 50, NIRJAS_P1_POOL) becomes the
  "kept" list Step 4/5/6 builds final items from. Page selection
  (Step 7) then takes the top news-target items in P1 rank order;
  the rest of the pool is the convert replacement pool — the exact
  analogue of incumbent keep + maybe-promotion, except every pool
  item is a P1 pick, never an incumbent maybe.
- total_score is set to 1000-rank purely as the page-rank encoding
  (Step 7 ranks by total_score); p1_rank/p1_score/node_id carry
  the real P1 values on the decision record. The legacy Step-3
  score is preserved untouched (analytical gate honesty).
- Master Architect (ADR-0008): authority blend (default weight
  0.15, NIRJAS_AUTHORITY_WEIGHT) + node-relative density soft
  penalty (default 0.02, NIRJAS_DENSITY_PENALTY) inside P1 sorting.
- Rollback: NIRJAS_P1_SELECTION=0 restores incumbent selection;
  NIRJAS_AUTHORITY_WEIGHT=0 + NIRJAS_DENSITY_PENALTY=0 restore
  incumbent P1 sorting exactly.
  The standard-15 fallback retry in nirjas-run.py also forces
  incumbent selection, so a P1 failure can never miss an edition.
"""
import os

from p1_features import DEFAULT_POSITIVE_WEIGHTS
from p1_selection import select as _p1_select

# Chosen variant v1-corroboration-up (p1_benchmark calibration
# Dec 17-18, held-out Dec 19-20; ADR-0003).
CHOSEN_WEIGHTS = dict(DEFAULT_POSITIVE_WEIGHTS,
                      corroboration=1.6, verifiability=1.4)
# Ranked convert pool size: incumbent keep+maybe-promotion pool is
# ~174, but P1 convert rate is lower (BN-headline picks drop at
# EN composition): proof 2026-12-20 pool174 -> 16 stories both
# days, pool300 -> 30/27, gate 18/18. Pool depth is not optional.
DEFAULT_POOL = 300
STORY_TARGET = 30


def p1_enabled():
    return os.environ.get("NIRJAS_P1_SELECTION", "1") != "0"


def pool_size():
    try:
        n = int(os.environ.get("NIRJAS_P1_POOL", str(DEFAULT_POOL)))
    except ValueError:
        n = DEFAULT_POOL
    return max(12, min(300, n))


def cluster_maps(clusters):
    """cluster_map / cluster_sizes exactly as p1_judged.load_run
    builds them, so live picks match benchmark picks."""
    cluster_map, cluster_sizes = {}, {}
    for idx, cluster in enumerate(clusters or []):
        cid = "cluster-%d" % idx
        sources = set()
        for member in cluster.get("members_detail", []):
            sources.add(member.get("source") or "")
        for member_id in cluster.get("members", []):
            cluster_map[member_id] = cid
        cluster_sizes[cid] = max(1, len([s for s in sources if s]))
    return cluster_map, cluster_sizes


def p1_kept_decisions(articles, clusters, decisions, date,
                      pool=None):
    """Return (kept_decisions, stats) for the P1 ranked pool.

    articles: news articles (editorial already split out), bodies
    already restored/fetched for cluster mains (Step 1b).
    decisions: Step-3 decision dicts (for legacy score/topic).
    """
    pool = pool or pool_size()
    cluster_map, cluster_sizes = cluster_maps(clusters)
    # Convertibility gate (ADR-0004): a Bengali-headline article
    # whose headline has no English translation drops at convert
    # 23/26 times (strict top-30 proof, Dec 19) — EN-from-BN
    # composition coverage is the bottleneck, mirrored. Such
    # articles were barred from the pool in one proof variant:
    # eligible collapsed 373->53 and yield fell to 11 both days
    # (EN-headline pool then drops on BN composition). Default
    # OFF: deep unfiltered pool converts better. Kept as an
    # experiment flag (NIRJAS_P1_BN_FILTER=1).
    import sentence_composer as _sc
    exclude_ids = set()
    if os.environ.get("NIRJAS_P1_BN_FILTER", "0") != "0":
        exclude_ids = {
            a["id"] for a in articles
            if _sc.is_bn_text(a.get("title") or "")
            and not _sc.translate_headline_bn_to_en(
                a.get("title") or "")}
    result = _p1_select(
        articles, profile="bcs", target=STORY_TARGET,
        pool_target=pool, weights=CHOSEN_WEIGHTS,
        reference_date=date, cluster_map=cluster_map,
        cluster_sizes=cluster_sizes, exclude_ids=exclude_ids)
    dec_by_id = {d["id"]: d for d in decisions}
    kept = []
    for rank, cand in enumerate(result["selected"]):
        aid = cand["article_id"]
        dec = dict(dec_by_id.get(aid) or {"id": aid})
        dec["decision"] = "keep"
        dec["p1_rank"] = rank
        dec["p1_score"] = cand["score"]
        dec["p1_node_id"] = cand.get("node_id")
        dec["p1_tier"] = cand.get("tier")
        dec["p1_authority"] = cand.get("authority")
        dec["p1_authority_tier"] = cand.get("authority_tier")
        dec["p1_density"] = cand.get("density")
        if not dec.get("topic_primary"):
            dec["topic_primary"] = cand.get("legacy_topic") or ""
        # Page-rank encoding only (see module docstring).
        dec["total_score"] = 1000 - rank
        kept.append(dec)
    stats = {
        "pool_target": pool,
        "selected": len(kept),
        "eligible": result["eligible_count"],
        "excluded_unconvertible_bn_headline":
            result.get("excluded_count", 0),
        "tier_counts": result["tier_counts"],
        "hard_reject_counts": result["hard_reject_counts"],
        "node_counts": result["node_counts"],
        "selected_ids": [d["id"] for d in kept],
        "authority_weight": result.get("authority_weight"),
        "density_penalty": result.get("density_penalty"),
        "density_penalised": result.get("density_penalised"),
        "mean_authority_page": (
            round(sum(d.get("p1_authority") or 0 for d in kept[:30])
                  / max(1, min(30, len(kept))), 3) if kept else None),
    }
    return kept, stats
