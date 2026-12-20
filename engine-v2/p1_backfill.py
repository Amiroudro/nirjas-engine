#!/usr/bin/env python3
"""P1 slice B backfill: run artifacts -> derived SQLite index (p1_store).

Loads engine-v2/runs/<date>/ artifacts into engine-v2/state/nirjas.db.
Idempotent: every write is an upsert keyed on stable identity (article URL
hash, run-date+main-article event, topic TEXT id), so re-running adds no
duplicates. The DB is a derived index only -- editions JSON stays the
publishing truth and this script is never on the publish path.

Artifact shapes (inspected Dec 17-20, 2026):
  articles-<d>.json    {date, collected, articles:[{id,title,url,source,...}]}
  clusters-<d>.json    {date, clusters:[{members:[local ids], main_id, size}]}
  decisions-<d>.json   {date, decisions:[{id,decision keep|maybe|reject,
                        score,total_score,topic_primary,reason,...}], clusters}
  page-<d>.json        {date, sections:{name:[{id,headline,facts_en:[...]}]}}
  published-<d>.json   {edition_date,status,counts,stories:[{id,headline,
                        category,key_facts,sources:[{publication,url}]}]}
  review-v2-<d>.json   {date,tally,checks:[{n,check,detail,pass}],status,...}
  content-gate-<d>.json{date,passed,failures:[{item_id,check,claim,detail}]}
  sources-<d>.json     {date, sources:{name:{method,host,status,items,...}}}
  route-health-<d>.json{date,summary,records:[]}  (Dec 19-20 only; empty)
  rights_registry.json {records:[{host,name,status,basis,operations,...}]}
                       -- 46 hosts, 0 approved; recorded honestly as such.

Usage:
  python p1_backfill.py [--db PATH] [--runs-dir DIR] [--rights PATH]
                        [--dates 2026-12-17,2026-12-18,...]
Prints a JSON report (per-date seen/missing + final row counts).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import p1_store  # noqa: E402

DEFAULT_DATES = ["2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20"]


def _load(path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"[p1_backfill] unreadable {path}: {exc}", file=sys.stderr)
        return None


def _host_of(url):
    try:
        return (urlparse(url or "").hostname or "").lower()
    except Exception:
        return ""


def _tally_parts(tally):
    m = re.match(r"\s*(\d+)\s*/\s*(\d+)", tally or "")
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def backfill_date(store, runs_dir, date, report):
    run = Path(runs_dir) / date
    seen, missing = {}, []
    local_to_article = {}   # "a001" -> article_id (this run only)
    article_to_event = {}   # article_id -> event_id (this run only)

    def load(name):
        data = _load(run / f"{name}-{date}.json")
        if data is None:
            missing.append(name)
        return data

    # -- sources / route health -------------------------------------------
    sources = load("sources")
    if sources:
        rows = sources.get("sources") or {}
        for name, meta in rows.items():
            meta = meta if isinstance(meta, dict) else {}
            store.upsert_source(
                name=name, host=meta.get("host", ""), method=meta.get("method", ""),
                url=meta.get("url", ""), status=meta.get("status", ""),
                last_seen_date=date, meta=meta)
        seen["sources"] = len(rows)

    route_health = load("route-health")
    if route_health is not None:
        records = route_health.get("records") or []
        for rec in records:
            if isinstance(rec, dict):
                store.upsert_source(
                    name=rec.get("name", ""), host=rec.get("host", ""),
                    status=str(rec.get("status") or rec.get("actual") or ""),
                    last_seen_date=date, meta=rec)
        seen["route_health_records"] = len(records)
        seen["route_health_summary"] = route_health.get("summary") or {}

    # -- articles ----------------------------------------------------------
    articles = load("articles")
    if articles:
        rows = articles.get("articles") or []
        for a in rows:
            aid = store.upsert_article(
                url=a.get("url", ""), title=a.get("title", ""),
                source_name=a.get("source", ""), section=a.get("section", ""),
                published_at=a.get("published", ""), summary=a.get("summary", ""),
                found_via=a.get("found_via", ""), image_url=a.get("image_url", ""),
                local_id=a.get("id", ""), run_date=date)
            if a.get("id"):
                local_to_article[a["id"]] = aid
        seen["articles"] = len(rows)

    # -- decisions first for topic lookup, labels after events ------------
    decisions_doc = load("decisions")
    decisions = (decisions_doc or {}).get("decisions") or []
    topic_by_local = {d.get("id"): d.get("topic_primary") for d in decisions
                      if d.get("topic_primary")}

    # -- clusters -> events -------------------------------------------------
    clusters_doc = load("clusters")
    clusters = (clusters_doc or {}).get("clusters") or []
    # decisions file carries the post-dedup cluster view; prefer it when present
    if decisions_doc and decisions_doc.get("clusters"):
        clusters = decisions_doc["clusters"]
    n_links = 0
    for c in clusters:
        main_local = c.get("main_id")
        main_aid = local_to_article.get(main_local)
        if not main_aid:
            continue
        detail = {m.get("id"): m for m in c.get("members_detail") or []}
        title = (detail.get(main_local) or {}).get("title", "")
        eid = store.upsert_event(
            run_date=date, main_article_id=main_aid, title=title,
            node_id=topic_by_local.get(main_local) or None,
            size=c.get("size") or len(c.get("members") or [main_local]))
        for member_local in c.get("members") or [main_local]:
            maid = local_to_article.get(member_local)
            if not maid:
                # member not in articles file: keep it via members_detail URL
                md = detail.get(member_local) or {}
                if md.get("url"):
                    maid = store.upsert_article(
                        url=md["url"], title=md.get("title", ""),
                        source_name=md.get("source", ""), local_id=member_local,
                        run_date=date)
                    local_to_article[member_local] = maid
                else:
                    continue
            store.link_event_article(
                eid, maid, role="main" if member_local == main_local else "member")
            article_to_event.setdefault(maid, eid)
            n_links += 1
    seen["clusters"] = len(clusters)
    seen["event_article_links"] = n_links

    # -- operator decisions -> labels (+ topic nodes) -----------------------
    n_labels = 0
    for d in decisions:
        aid = local_to_article.get(d.get("id"))
        if not aid or not d.get("decision"):
            continue
        if d.get("topic_secondary"):
            store.upsert_node(d["topic_secondary"])
        store.upsert_label(
            run_date=date, label=d["decision"], article_id=aid,
            event_id=article_to_event.get(aid), origin="operator-decision",
            score=d.get("score"), total_score=d.get("total_score"),
            node_id=d.get("topic_primary") or None, reason=d.get("reason", ""),
            evidence=d.get("evidence_quote", ""),
            meta={k: d.get(k) for k in
                  ("dimensions", "scoring", "body_chars", "verifiable_facts",
                   "topic_secondary") if k in d})
        n_labels += 1
    seen["labels"] = n_labels

    # -- page facts ----------------------------------------------------------
    page = load("page")
    n_facts = 0
    if page:
        for items in (page.get("sections") or {}).values():
            for item in items or []:
                aid = local_to_article.get(item.get("id"))
                for f in item.get("facts_en") or []:
                    if not isinstance(f, dict):
                        continue
                    store.upsert_fact(
                        run_date=date, article_id=aid,
                        event_id=article_to_event.get(aid),
                        label=f.get("what", ""), value=f.get("value", ""),
                        unit=f.get("unit", ""), fact_date=f.get("date", ""),
                        status=f.get("status", ""), quote=f.get("quote", ""),
                        origin="page-facts_en")
                    n_facts += 1
    seen["page_facts"] = n_facts

    # -- published edition ---------------------------------------------------
    published = load("published")
    if published:
        edition_date = published.get("edition_date") or date
        payload_sha = hashlib.sha256(
            json.dumps(published, ensure_ascii=False, sort_keys=True)
            .encode("utf-8")).hexdigest()
        store.upsert_edition(
            edition_date, status=published.get("status", ""),
            counts=published.get("counts") or {},
            approved_by=published.get("approved_by", ""),
            payload_sha256=payload_sha)
        stories = published.get("stories") or []
        for pos, s in enumerate(stories, start=1):
            story_article = None
            for src in s.get("sources") or []:
                if not isinstance(src, dict):
                    continue
                store.upsert_source(
                    name=src.get("publication", ""), host=_host_of(src.get("url", "")),
                    last_seen_date=date)
                if src.get("url"):
                    cand = p1_store.article_id_for(src["url"])
                    row = store.conn.execute(
                        "SELECT article_id FROM article WHERE article_id = ?",
                        (cand,)).fetchone()
                    if row and story_article is None:
                        story_article = cand
            store.upsert_edition_story(
                edition_date, s.get("id", f"S{pos:02d}"), position=pos,
                headline=s.get("headline", ""), category=s.get("category", ""),
                event_id=article_to_event.get(story_article),
                article_id=story_article,
                payload={k: s.get(k) for k in
                         ("event_date", "article_date", "one_liner", "figures",
                          "keywords", "sources") if k in s})
            for kf in s.get("key_facts") or []:
                if isinstance(kf, dict):
                    store.upsert_fact(
                        run_date=date, article_id=story_article,
                        event_id=article_to_event.get(story_article),
                        edition_date=edition_date, story_id=s.get("id", ""),
                        label=kf.get("label", ""), value=kf.get("value", ""),
                        quote=kf.get("original", ""), origin="published-key-fact")
        seen["edition_stories"] = len(stories)

    # -- gates ---------------------------------------------------------------
    review = load("review-v2")
    if review:
        passed, total = _tally_parts(review.get("tally"))
        store.record_gate_run(
            run_date=date, gate_name="publish-gate", tally=review.get("tally", ""),
            passed=passed, total=total, status=review.get("status", ""),
            evaluated_by=review.get("evaluated_by", ""),
            checks=review.get("checks") or [], verdict=review.get("verdict", ""))
        seen["publish_gate"] = review.get("tally", "")

    content_gate = load("content-gate")
    if content_gate:
        failures = content_gate.get("failures") or []
        items = content_gate.get("items_checked")
        store.record_gate_run(
            run_date=date, gate_name="content-gate",
            tally=f"{'pass' if content_gate.get('passed') else 'fail'}"
                  f" ({len(failures)} failures)",
            passed=1 if content_gate.get("passed") else 0, total=items,
            status="passed" if content_gate.get("passed") else "failed",
            evaluated_by="content_gate.py", checks=failures,
            verdict=content_gate.get("gate", ""))
        for f in failures:
            if isinstance(f, dict):
                aid = local_to_article.get(f.get("item_id"))
                store.upsert_claim(
                    run_date=date, article_id=aid,
                    event_id=article_to_event.get(aid),
                    claim_text=f.get("claim", ""), check_name=f.get("check", ""),
                    verdict="failed", detail=f.get("detail", ""),
                    origin="content-gate")
        seen["content_gate_failures"] = len(failures)

    report["dates"][date] = {"seen": seen, "missing_artifacts": missing}


def backfill_rights(store, rights_path, report):
    doc = _load(Path(rights_path))
    if not doc:
        report["rights"] = {"missing": str(rights_path)}
        return
    records = doc.get("records") or []
    approved = 0
    for r in records:
        sid = store.upsert_source(name=r.get("name", ""), host=r.get("host", ""))
        is_approved = r.get("status") == "approved"
        approved += 1 if is_approved else 0
        store.upsert_permission(
            sid, status=r.get("status", ""), approved=is_approved,
            basis=r.get("basis", ""), operations=r.get("operations") or {},
            reviewed_at=r.get("reviewed_at", ""), notes=r.get("notes", ""))
    report["rights"] = {"records": len(records), "approved": approved,
                        "note": doc.get("note", "")[:200]}


def backfill(db_path=None, runs_dir=None, rights_path=None, dates=None):
    """Run the backfill; return the report dict (or None if store unavailable)."""
    store = p1_store.open_store(db_path)
    if store is None:
        return None
    report = {"db": str(store.path), "dates": {}}
    try:
        with store.transaction():
            for date in dates or DEFAULT_DATES:
                backfill_date(store, runs_dir or (HERE / "runs"), date, report)
            backfill_rights(store, rights_path or (HERE / "rights_registry.json"),
                            report)
        report["schema_version"] = store.schema_version()
        report["journal_mode"] = store.journal_mode()
        report["row_counts"] = store.counts()
        report["foreign_key_violations"] = len(store.foreign_key_violations())
        return report
    finally:
        store.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", default=str(p1_store.DEFAULT_DB_PATH))
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--rights", default=str(HERE / "rights_registry.json"))
    ap.add_argument("--dates", default=",".join(DEFAULT_DATES),
                    help="comma-separated run dates")
    args = ap.parse_args(argv)
    report = backfill(db_path=args.db, runs_dir=args.runs_dir,
                      rights_path=args.rights,
                      dates=[d.strip() for d in args.dates.split(",") if d.strip()])
    if report is None:
        print("[p1_backfill] store unavailable (see log above); "
              "nothing written, publishing unaffected", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
