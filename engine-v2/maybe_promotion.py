"""Maybe-pool promotion (2026-12-19 story-count repair).

Rudro ordered 30 stories; the keep pool (55) converted at ~33%
because Bengali composition is the bottleneck, so the edition
published 13. The maybe pool held 421 scored items (297 Bengali)
that never reached fact extraction. Bengali-source maybe items
are the most convertibility-valuable material in the run: their
Bengali headline/summary is real source text, not template
composition.

Promotion rule: when the keep pool cannot plausibly fill the
story target (pool < 2x news target), top maybe items — score
descending, Bengali-headline first within a score (convertibility
preference, quality floor retained: same Step 4 facts, Step 5
check, Step 6 rendering, content gate and convert quality checks
as keep items) — are built into final items and appended to the
pool. Page selection rank still puts keep items first (higher
total_score), so promoted items fill the page tail and the
convert replacement pool. Nothing is padded: a promoted item
that fails any downstream check drops exactly like a keep item.
"""
import re

from step4_facts import extract_facts, render_facts_en
from step5_check import check as step5_check
from step6_style import render_bangla

_BN_RE = re.compile(r"[\u0980-\u09FF]")


def is_bn_headline(title):
    return len(_BN_RE.findall(title or "")) > 10


def _item_status(facts):
    for f in facts or []:
        s = (f.get("status") or "happened").strip()
        if s and s != "happened":
            return s
    return "happened"


def build_final_item(dec, art, hedge_headline, pub_date):
    """One final item from a decision + article with body, through
    Step 4/5/6 exactly as run_v2 builds keep items. Returns
    (item_or_None, step5_record)."""
    if not art.get("body_text"):
        return None, {"item_id": dec["id"], "action": "drop",
                      "failures": [{"reason": "no body text"}],
                      "facts_kept": 0}
    art = dict(art)
    art["topic_primary"] = dec.get("topic_primary", "")
    extracted = extract_facts(art)
    facts_raw = extracted["facts"]
    res = step5_check({"id": dec["id"], "facts": facts_raw},
                      art["body_text"])
    if res["action"] == "drop":
        return None, {"item_id": dec["id"], "action": "drop",
                      "failures": res["failures"],
                      "facts_kept": res["facts_kept"]}
    dropped_idx = {f["fact_index"] for f in res["failures"]
                   if f.get("fact_index") is not None}
    kept_facts = [f for i, f in enumerate(facts_raw)
                  if i not in dropped_idx]
    if len(kept_facts) < 2:
        return None, {"item_id": dec["id"], "action": "drop",
                      "failures": res["failures"],
                      "facts_kept": len(kept_facts)}
    rendered = render_bangla(kept_facts, dec.get("topic_primary", ""))
    item = {
        "id": dec["id"],
        "headline": hedge_headline(art["title"], kept_facts),
        "score": dec.get("score"),
        "total_score": dec.get("total_score"),
        "verifiable_facts": dec.get("verifiable_facts"),
        "dimensions": dec.get("dimensions"),
        "topic_primary": dec.get("topic_primary", ""),
        "topic_secondary": dec.get("topic_secondary", ""),
        "status": _item_status(kept_facts),
        "facts": kept_facts,
        "facts_en": render_facts_en(kept_facts, art["body_text"]),
        "fact_lines": rendered["bangla_lines"],
        "why_important": extracted["why_important"],
        "why_important_bn": rendered["why_important_bn"],
        "sources": [{"name": art["source"], "url": art["url"]}],
        "url": art["url"],
        "source": art["source"],
        "image_url": art.get("image_url", "") or "",
        "date": pub_date(art.get("published", "")),
        "published": art.get("published", ""),
        "body_text": art["body_text"],
        "check": res["action"],
        "promoted_from_maybe": True,
    }
    return item, {"item_id": dec["id"], "action": res["action"],
                  "failures": res["failures"],
                  "facts_kept": len(kept_facts)}


def promote_maybe(maybe_decisions, by_id, need, hedge_headline,
                  pub_date, exclude_ids=()):
    """Build up to `need` promoted final items from maybe
    decisions. Order: total_score desc, Bengali headline first
    within a score, then id for determinism. Items without a
    fetchable body or with <2 checked facts are skipped (the
    next candidate is tried), never padded.
    Returns (items, step5_records, tried_count)."""
    exclude = set(exclude_ids)
    cands = [d for d in maybe_decisions if d["id"] not in exclude]
    cands.sort(key=lambda d: (
        -(d.get("total_score") or 0),
        0 if is_bn_headline((by_id.get(d["id"]) or {}).get(
            "title", "")) else 1,
        d["id"]))
    items, records, tried = [], [], 0
    for dec in cands:
        if len(items) >= need:
            break
        art = by_id.get(dec["id"])
        if art is None or not art.get("body_text"):
            continue
        # Maybe decisions carry no topic_primary field; the matched
        # topic is in the reason ('strong match: water sharing
        # (INT-REL) [...]'). Parse it; without a topic the item
        # cannot be page-balanced, so skip honestly.
        if not dec.get("topic_primary"):
            _m = re.search(r"\(([A-Z]{2,}-[A-Z]+)\)",
                           dec.get("reason") or "")
            if not _m:
                continue
            dec = dict(dec, topic_primary=_m.group(1))
        tried += 1
        item, rec = build_final_item(dec, art, hedge_headline,
                                     pub_date)
        records.append(rec)
        if item is not None:
            items.append(item)
    return items, records, tried
