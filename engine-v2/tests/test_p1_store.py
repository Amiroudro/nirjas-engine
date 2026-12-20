#!/usr/bin/env python3
"""P1 slice B tests: derived SQLite store + backfill (MASTER_PROMPT P1).

Covers: migrations idempotent + version recorded, WAL mode on, FK
integrity, upsert dedupe, fail-open on a corrupted file (garbage bytes ->
None, no raise), label round-trip, backfill on a small fixture dir
(idempotent re-run, honest 0-approved permissions).

Run: ~/workspace/venvs/sarangsho-plus/bin/python tests/test_p1_store.py
"""
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
sys.path.insert(0, str(ENGINE))

import p1_backfill  # noqa: E402
import p1_store  # noqa: E402

FAIL = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name +
          (f" -- {detail}" if detail and not cond else ""))
    if not cond:
        FAIL.append(name)


def test_migrations_wal_fk():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "state" / "nirjas.db"
        store = p1_store.open_store(db)
        check("open_store creates store", store is not None)
        check("WAL mode on", store.journal_mode().lower() == "wal",
              store.journal_mode())
        v1 = store.schema_version()
        check("schema version recorded", v1 == max(v for v, _ in p1_store.MIGRATIONS),
              str(v1))
        tables = {r[0] for r in store.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        check("all P1 tables exist",
              set(p1_store.TABLES) <= tables, str(sorted(tables)))
        # migrations idempotent: run again + reopen, version/counts unchanged
        check("migration re-run is no-op",
              p1_store.run_migrations(store.conn) == v1)
        store.close()
        store = p1_store.open_store(db)
        check("reopen keeps version", store.schema_version() == v1)
        # FK integrity: bogus FK rejected, real graph clean
        try:
            with store.transaction():
                store.conn.execute(
                    "INSERT INTO event_article(event_id, article_id) VALUES ('x','y')")
            check("FK violation rejected", False, "insert unexpectedly succeeded")
        except sqlite3.IntegrityError:
            check("FK violation rejected", True)
        check("foreign_key_check clean", store.foreign_key_violations() == [])
        store.close()


def test_upsert_dedupe_and_labels():
    with tempfile.TemporaryDirectory() as td:
        store = p1_store.open_store(Path(td) / "nirjas.db")
        with store.transaction():
            a1 = store.upsert_article(url="https://example.com/a", title="A",
                                      source_name="Example", local_id="a001",
                                      run_date="2026-12-20")
            a1b = store.upsert_article(url="https://example.com/a", title="A2",
                                       source_name="Example", local_id="a007",
                                       run_date="2026-12-21")
            a2 = store.upsert_article(url="https://example.com/b", title="B",
                                      source_name="Example", local_id="a002",
                                      run_date="2026-12-20")
            e1 = store.upsert_event("2026-12-20", a1, title="A", node_id="BD-ECO")
            store.upsert_event("2026-12-20", a1, title="A", node_id="BD-ECO")
            store.link_event_article(e1, a1, role="main")
            store.link_event_article(e1, a1, role="member")  # dedupe, keep main
            store.link_event_article(e1, a2)
            store.upsert_label("2026-12-20", "keep", article_id=a1, event_id=e1,
                               score=3, total_score=12, node_id="BD-ECO",
                               reason="exam relevant")
            store.upsert_label("2026-12-20", "maybe", article_id=a1, event_id=e1,
                               score=2, total_score=8, node_id="BD-ECO",
                               reason="revised")
            store.upsert_label("2026-12-20", "reject", article_id=a2,
                               reason="no body")
            store.upsert_edition("2026-12-20", status="published",
                                 counts={"stories": 1})
            store.upsert_edition_story("2026-12-20", "CA01", position=1,
                                       headline="A", category="Economy",
                                       event_id=e1, article_id=a1)
            store.upsert_edition_story("2026-12-20", "CA01", position=1,
                                       headline="A", category="Economy",
                                       event_id=e1, article_id=a1)
            store.record_gate_run("2026-12-20", "publish-gate", tally="18/18 pass",
                                  passed=18, total=18, status="draft")
            store.record_gate_run("2026-12-20", "publish-gate", tally="18/18 pass",
                                  passed=18, total=18, status="draft")
        check("same URL -> same article_id", a1 == a1b)
        counts = store.counts()
        check("article dedupe", counts["article"] == 2, str(counts))
        check("event dedupe", counts["event"] == 1, str(counts))
        check("event_article dedupe", counts["event_article"] == 2, str(counts))
        check("edition_story dedupe", counts["edition_story"] == 1, str(counts))
        check("gate_run dedupe", counts["gate_run"] == 1, str(counts))
        check("node stable TEXT id", counts["node"] == 1 and
              store.conn.execute("SELECT node_id FROM node").fetchone()[0] == "BD-ECO")
        labels = store.labels_by_date("2026-12-20")
        check("label round-trip count", len(labels) == 2, str(labels))
        revised = [l for l in labels if l["article_id"] == a1][0]
        check("label upsert updates in place",
              revised["label"] == "maybe" and revised["reason"] == "revised"
              and revised["node_id"] == "BD-ECO", str(revised))
        check("labels filtered by label",
              len(store.labels_by_date("2026-12-20", label="reject")) == 1)
        stories = store.edition_stories("2026-12-20")
        check("edition stories query",
              len(stories) == 1 and stories[0]["headline"] == "A", str(stories))
        hist = store.gate_history("publish-gate")
        check("gate history query",
              len(hist) == 1 and hist[0]["passed"] == 18 and hist[0]["total"] == 18,
              str(hist))
        check("FK clean after upserts", store.foreign_key_violations() == [])
        store.close()


def test_fail_open():
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / "nirjas.db"
        bad.write_bytes(b"this is not a sqlite database" * 64)
        logs = []
        try:
            store = p1_store.open_store(bad, log=logs.append)
            raised = False
        except Exception as exc:  # must never happen
            store, raised = "raised", exc
        check("corrupted file -> None, no raise", store is None and not raised,
              repr(raised))
        check("corruption is logged", len(logs) == 1 and "unavailable" in logs[0],
              str(logs))
        # unwritable location also fails open
        blocker = Path(td) / "blocker"
        blocker.write_text("file, not a dir")
        store = p1_store.open_store(blocker / "nirjas.db", log=logs.append)
        check("unwritable path -> None, no raise", store is None)


def _fixture_run(root, date="2026-12-20"):
    run = Path(root) / date
    run.mkdir(parents=True)
    def w(name, obj):
        (run / f"{name}-{date}.json").write_text(json.dumps(obj), encoding="utf-8")
    w("articles", {"date": date, "collected": 2, "articles": [
        {"id": "a001", "title": "Rates held", "url": "https://example.com/1",
         "source": "Example", "section": "", "published": "", "summary": "s",
         "found_via": "rss", "image_url": ""},
        {"id": "a002", "title": "Rates held too", "url": "https://example.com/2",
         "source": "Other", "section": "", "published": "", "summary": "",
         "found_via": "bing", "image_url": ""}]})
    w("clusters", {"date": date, "clusters": [
        {"members": ["a001", "a002"], "main_id": "a001", "size": 2,
         "members_detail": [{"id": "a001", "title": "Rates held",
                             "url": "https://example.com/1", "source": "Example"}]}]})
    w("decisions", {"date": date, "decided": 1, "clusters": [], "decisions": [
        {"id": "a001", "decision": "keep", "score": 3, "total_score": 12,
         "topic_primary": "BD-BANK", "topic_secondary": "", "reason": "core",
         "evidence_quote": "held", "dimensions": {}, "scoring": "x",
         "body_chars": 900, "verifiable_facts": 4}]})
    w("page", {"date": date, "sections": {"Economy": [
        {"id": "a001", "headline": "Rates held", "facts_en": [
            {"what": "policy rate", "value": "10", "unit": "%",
             "date": date, "status": "happened", "quote": "rate held at 10%"}]}]}})
    w("published", {"edition_date": date, "status": "published",
                    "counts": {"stories": 1}, "approved_by": "auto",
                    "stories": [{"id": "CA01", "headline": "Rates held",
                                 "category": "Economy",
                                 "key_facts": [{"label": "Rate?", "value": "10%",
                                                "original": "held at 10%"}],
                                 "sources": [{"publication": "Example",
                                              "url": "https://example.com/1"}]}]})
    w("review-v2", {"date": date, "tally": "18/18 pass", "status": "draft",
                    "evaluated_by": "publish_v2.py --check", "verdict": "READY",
                    "checks": [{"n": 1, "check": "x", "detail": "y", "pass": True}]})
    w("content-gate", {"date": date, "gate": "content-gate (Phase 3)",
                       "items_checked": 1, "passed": True, "failures": []})
    w("sources", {"date": date, "sources": {
        "Example": {"method": "rss", "host": "example.com", "status": "HTTP 200",
                    "items": 3}}})
    # no route-health file on purpose: missing artifacts are reported, not fatal


def test_backfill_fixture():
    with tempfile.TemporaryDirectory() as td:
        runs = Path(td) / "runs"
        _fixture_run(runs)
        rights = Path(td) / "rights_registry.json"
        rights.write_text(json.dumps({"records": [
            {"host": "example.com", "name": "Example",
             "status": "no_permission_on_record", "basis": "none",
             "operations": {"discovery": {"allowed": False,
                                          "status": "not_approved"}},
             "reviewed_at": "2026-12-19", "notes": "skeleton"}]}),
            encoding="utf-8")
        db = Path(td) / "state" / "nirjas.db"
        report = p1_backfill.backfill(db_path=db, runs_dir=runs,
                                      rights_path=rights, dates=["2026-12-20"])
        check("backfill returns report", report is not None)
        counts = report["row_counts"]
        expected = {"article": 2, "event": 1, "event_article": 2, "label": 1,
                    "node": 1, "edition": 1, "edition_story": 1, "fact": 2,
                    "gate_run": 2, "permission": 1, "claim": 0, "correction": 0}
        for table, n in expected.items():
            check(f"backfill {table}={n}", counts[table] == n,
                  f"{table}={counts[table]}")
        check("permissions honestly 0 approved",
              report["rights"] == {"records": 1, "approved": 0, "note": ""},
              str(report["rights"]))
        check("missing artifact reported, not fatal",
              report["dates"]["2026-12-20"]["missing_artifacts"] == ["route-health"],
              str(report["dates"]))
        check("backfill FK clean", report["foreign_key_violations"] == 0)
        # idempotent re-run: identical counts, no duplicates
        again = p1_backfill.backfill(db_path=db, runs_dir=runs,
                                     rights_path=rights, dates=["2026-12-20"])
        check("backfill re-run idempotent", again["row_counts"] == counts,
              f"{again['row_counts']} vs {counts}")
        store = p1_store.open_store(db)
        labels = store.labels_by_date("2026-12-20", label="keep")
        check("backfilled label round-trip",
              len(labels) == 1 and labels[0]["node_id"] == "BD-BANK", str(labels))
        store.close()


if __name__ == "__main__":
    test_migrations_wal_fk()
    test_upsert_dedupe_and_labels()
    test_fail_open()
    test_backfill_fixture()
    print(f"\n{'ALL PASS' if not FAIL else 'FAILURES: ' + ', '.join(FAIL)}")
    raise SystemExit(1 if FAIL else 0)
