#!/usr/bin/env python3
"""P1 shadow selection (MASTER_PROMPT section 5 P1 + section 6). SHADOW ONLY.

Pipeline: hard rejects -> score -> tier -> quota -> MMR (lambda=0.75)
-> stop at target. Pure function over article dicts like the run
artifacts (id/title/summary/body_text/published/source/url); the only
I/O is loading the taxonomy when nodes are not injected.

Rules that must not drift:
- target 30, allowed range 12-50; quality floor is the maybe tier
  minimum (score >= 0.25). Below-floor items are never used to pad.
- per-node cap (default 4) and per-legacy-topic cap 6 (the live page
  balance cap, preserved). Caps are hard: if they block the target,
  the selection is honestly short and `deferred_by_quota` says why.
- one article per event cluster: within a cluster only the
  best-scored article stays eligible, the rest are duplicate_event
  hard rejects.
- deterministic: every tie breaks on article id.
"""
import hashlib
import re
from collections import Counter

from p1_features import (NodeMatcher, extract_features, load_taxonomy,
                         tier_for_score,
                         validate_weights, DEFAULT_POSITIVE_WEIGHTS)

MMR_LAMBDA = 0.75
DEFAULT_TARGET = 30
MIN_TARGET, MAX_TARGET = 12, 50
QUALITY_FLOOR = 0.25          # maybe tier minimum
DEFAULT_NODE_CAP = 4
TOPIC_CAP = 6                 # preserved from live page balance


def _title_tokens(title):
    return set(re.findall(r"[a-z0-9]+|[\u0980-\u09ff]+",
                          (title or "").lower()))


def _fingerprint(article):
    """Event fingerprint fallback when no cluster map is supplied."""
    # keep numeric tokens: headlines differing only in a figure are
    # different updates, not the same event
    tokens = sorted(t for t in _title_tokens(article.get("title")
                                              or article.get("headline"))
                    if len(t) > 2 or t.isdigit())
    return "fp:" + hashlib.sha1(" ".join(tokens).encode("utf-8")).hexdigest()


def _similarity(a, b):
    """0-1 redundancy between two scored candidates."""
    # same node is mild redundancy, not near-duplication: quota caps
    # already enforce spread, MMR mainly breaks content clones
    sim = 0.0
    if a["node_id"] and a["node_id"] == b["node_id"]:
        sim = max(sim, 0.3)
    if a["legacy_topic"] and a["legacy_topic"] == b["legacy_topic"]:
        sim = max(sim, 0.15)
    ta, tb = a["_tokens"], b["_tokens"]
    if ta and tb:
        sim = max(sim, len(ta & tb) / len(ta | tb))
    return min(1.0, sim)


def select(articles, profile="bcs", target=DEFAULT_TARGET, nodes=None,
           weights=None, reference_date=None, cluster_map=None,
           cluster_sizes=None, node_cap=DEFAULT_NODE_CAP,
           topic_cap=TOPIC_CAP, mmr_lambda=MMR_LAMBDA,
           quality_floor=QUALITY_FLOOR, pool_target=None,
           exclude_ids=None, authority_weight=None,
           density_penalty=None):
    """Run selection. Returns a JSON-serialisable dict.

    cluster_map: article_id -> cluster/event id (from clusters-*.json).
    cluster_sizes: cluster id -> distinct-source count for the
    corroboration feature (falls back to member count).
    pool_target: ranked convert-pool continuation beyond the story
    target (ADR-0004). Quota caps bind only the first `target`
    picks; the tail is the convert replacement pool, exactly like
    incumbent keep+maybe-promotion. `selected` then holds the whole
    ranked pool, page picks first.
    exclude_ids: article ids barred from the pool (convertibility
    gate in p1_live); counted in excluded_count.
    authority_weight / density_penalty (ADR-0008): Master Architect
    sort terms; None reads the env flags (defaults 0.15 / 0.02).
    Both 0 reproduce incumbent P1 sorting exactly (rollback).
    """
    if not (MIN_TARGET <= target <= MAX_TARGET):
        raise ValueError("target %r outside allowed range %d-%d"
                         % (target, MIN_TARGET, MAX_TARGET))
    if pool_target is not None and pool_target < target:
        raise ValueError("pool_target %r below target %r"
                         % (pool_target, target))
    if not (0.0 <= mmr_lambda <= 1.0):
        raise ValueError("mmr_lambda must be 0-1")
    weights = validate_weights(weights or DEFAULT_POSITIVE_WEIGHTS)
    matcher = NodeMatcher(nodes or load_taxonomy(profile), profile)
    cluster_map = cluster_map or {}
    member_counts = Counter(cluster_map.values())

    scored = []
    for article in articles:
        aid = article.get("id", "")
        cluster_id = cluster_map.get(aid) or _fingerprint(article)
        if cluster_sizes and cluster_id in cluster_sizes:
            corroborating = cluster_sizes[cluster_id]
        else:
            corroborating = member_counts.get(cluster_id, 1)
        result = extract_features(article, {
            "profile": profile, "matcher": matcher, "weights": weights,
            "reference_date": reference_date,
            "corroborating_sources": corroborating,
        })
        result["cluster_id"] = cluster_id
        result["title"] = article.get("title") or article.get("headline") or ""
        result["_tokens"] = _title_tokens(result["title"])
        scored.append(result)

    # Master Architect sort terms (ADR-0008): authority blend, then
    # node-relative density soft penalty (law/policy protected).
    # Applied before duplicate_event so a cluster's winner is the
    # best authority-weighted article, not merely the best base score.
    from master_architect import (apply_density_penalty,
                                  authority_weight as _auth_w,
                                  blend_authority,
                                  density_penalty as _dens_p)
    _aw = _auth_w() if authority_weight is None else authority_weight
    _dp = _dens_p() if density_penalty is None else density_penalty
    for cand in scored:
        cand["base_score"] = cand["score"]
        if not cand["hard_rejects"]:
            cand["score"] = round(
                blend_authority(cand["score"],
                                cand.get("authority", 0.65), _aw), 6)
            cand["tier"] = tier_for_score(cand["score"])
    _density_applied = apply_density_penalty(scored, _dp)
    for cand in scored:
        if not cand["hard_rejects"]:
            cand["score"] = round(cand["score"], 6)

    # duplicate_event: best-scored article per cluster stays eligible.
    # Score before the duplicate flag is applied, so compare raw tier
    # score; hard-rejected-for-other-reasons items never win a cluster.
    by_cluster = {}
    for cand in scored:
        by_cluster.setdefault(cand["cluster_id"], []).append(cand)
    for members in by_cluster.values():
        if len(members) < 2:
            continue
        eligible = [m for m in members if not m["hard_rejects"]]
        if not eligible:
            continue
        winner = sorted(eligible, key=lambda m: (-m["score"],
                                                 m["article_id"]))[0]
        for m in members:
            if m is not winner and "duplicate_event" not in m["hard_rejects"]:
                m["hard_rejects"] = m["hard_rejects"] + ["duplicate_event"]
                m["score"] = 0.0
                m["tier"] = "reject"

    hard_counts = Counter()
    for cand in scored:
        for reason in cand["hard_rejects"]:
            hard_counts[reason] += 1
    tier_counts = Counter(c["tier"] for c in scored)

    exclude = set(exclude_ids or ())
    pool = [c for c in scored
            if not c["hard_rejects"] and c["score"] >= quality_floor
            and c["article_id"] not in exclude]
    excluded_count = sum(
        1 for c in scored
        if not c["hard_rejects"] and c["score"] >= quality_floor
        and c["article_id"] in exclude)
    pool.sort(key=lambda c: (-c["score"], c["article_id"]))

    # quota + MMR greedy (caps bind page picks only; pool tail is
    # the convert replacement pool, ADR-0004)
    limit = pool_target or target
    selected, deferred = [], []
    node_counts, topic_counts = Counter(), Counter()
    remaining = list(pool)
    while remaining and len(selected) < limit:
        best, best_key = None, None
        for cand in remaining:
            if len(selected) < target and (
                    node_counts[cand["node_id"]] >= node_cap or
                    topic_counts[cand["legacy_topic"]] >= topic_cap):
                continue
            redundancy = max((_similarity(cand, s) for s in selected),
                             default=0.0)
            mmr = mmr_lambda * cand["score"] - (1 - mmr_lambda) * redundancy
            key = (mmr, cand["score"])
            if best_key is None or key > best_key or \
                    (key == best_key
                     and cand["article_id"] < best["article_id"]):
                best, best_key = cand, key
        if best is None:
            break                    # everything left is quota-blocked
        best["mmr_score"] = round(best_key[0], 6)
        selected.append(best)
        remaining.remove(best)
        node_counts[best["node_id"]] += 1
        topic_counts[best["legacy_topic"]] += 1
    # only meaningful when the target was missed: quota-blocked
    # candidates that could not be taken despite the shortfall
    deferred = [c for c in remaining
                if node_counts[c["node_id"]] >= node_cap
                or topic_counts[c["legacy_topic"]] >= topic_cap] \
        if len(selected) < target else []

    def public(cand):
        return {k: v for k, v in cand.items() if not k.startswith("_")}

    return {
        "shadow": True,
        "profile": profile,
        "target": target,
        "quality_floor": quality_floor,
        "mmr_lambda": mmr_lambda,
        "node_cap": node_cap,
        "topic_cap": topic_cap,
        "pool_target": limit,
        "authority_weight": _aw,
        "density_penalty": _dp,
        "density_penalised": len(_density_applied),
        "excluded_count": excluded_count,
        "input_count": len(scored),
        "eligible_count": len(pool),
        "selected_count": len(selected),
        "shortfall": max(0, target - len(selected)),
        "tier_counts": dict(tier_counts),
        "hard_reject_counts": dict(hard_counts),
        "deferred_by_quota": len(deferred),
        "node_counts": dict(node_counts),
        "topic_counts": dict(topic_counts),
        "selected": [public(c) for c in selected],
    }
