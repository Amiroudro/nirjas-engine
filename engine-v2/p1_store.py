#!/usr/bin/env python3
"""P1 slice B: derived SQLite index store for the Nirjas engine.

MASTER_PROMPT section 5 / P1. Stdlib sqlite3 only, no new dependencies.

CONTRACT (non-negotiable): this DB is a DERIVED INDEX ONLY. The editions
JSON remains the publishing truth. Nothing in the publish path may depend
on this store: ``open_store`` is fail-open -- on corruption or any error it
logs and returns ``None`` instead of raising, so a broken DB can never
block tomorrow's edition. Callers must treat ``None`` as "no index today"
and carry on.

Identity rules:
  * article_id  -- sha256 of the canonical URL (local run ids like "a001"
    repeat every day and are NOT stable, so they are stored only as
    provenance in ``local_id``/``last_run_date``).
  * event_id    -- "evt:" + sha256(run_date | main article_id); one row per
    cluster per run. Cross-day event identity is deliberately not guessed.
  * node_id     -- stable topic IDs as TEXT exactly as the engine emits
    them (e.g. "BD-ECO", "INT-REL"); never renumbered.
  * source_id   -- host when known, else a slug of the publication name.
"""
import hashlib
import json
import re
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "state" / "nirjas.db"

# --------------------------------------------------------------------------
# Migrations: append-only. Each entry is (version, [statements]). The runner
# applies pending versions in order, each in its own transaction, and records
# them in schema_version. Re-running is a no-op (idempotent).
# --------------------------------------------------------------------------
MIGRATIONS = [
    (1, [
        """CREATE TABLE IF NOT EXISTS schema_version (
               version    INTEGER PRIMARY KEY,
               applied_at TEXT NOT NULL
           )""",
        """CREATE TABLE IF NOT EXISTS source (
               source_id      TEXT PRIMARY KEY,
               name           TEXT NOT NULL DEFAULT '',
               host           TEXT NOT NULL DEFAULT '',
               method         TEXT NOT NULL DEFAULT '',
               url            TEXT NOT NULL DEFAULT '',
               status         TEXT NOT NULL DEFAULT '',
               last_seen_date TEXT NOT NULL DEFAULT '',
               meta_json      TEXT NOT NULL DEFAULT '{}'
           )""",
        """CREATE TABLE IF NOT EXISTS permission (
               permission_id  TEXT PRIMARY KEY,
               source_id      TEXT NOT NULL REFERENCES source(source_id),
               status         TEXT NOT NULL DEFAULT '',
               approved       INTEGER NOT NULL DEFAULT 0,
               basis          TEXT NOT NULL DEFAULT '',
               operations_json TEXT NOT NULL DEFAULT '{}',
               reviewed_at    TEXT NOT NULL DEFAULT '',
               notes          TEXT NOT NULL DEFAULT ''
           )""",
        """CREATE TABLE IF NOT EXISTS node (
               node_id   TEXT PRIMARY KEY,
               kind      TEXT NOT NULL DEFAULT 'topic',
               label     TEXT NOT NULL DEFAULT '',
               parent_id TEXT REFERENCES node(node_id)
           )""",
        """CREATE TABLE IF NOT EXISTS article (
               article_id      TEXT PRIMARY KEY,
               url             TEXT NOT NULL UNIQUE,
               title           TEXT NOT NULL DEFAULT '',
               source_id       TEXT REFERENCES source(source_id),
               source_name     TEXT NOT NULL DEFAULT '',
               section         TEXT NOT NULL DEFAULT '',
               published_at    TEXT NOT NULL DEFAULT '',
               summary         TEXT NOT NULL DEFAULT '',
               found_via       TEXT NOT NULL DEFAULT '',
               image_url       TEXT NOT NULL DEFAULT '',
               local_id        TEXT NOT NULL DEFAULT '',
               first_seen_date TEXT NOT NULL DEFAULT '',
               last_seen_date  TEXT NOT NULL DEFAULT ''
           )""",
        """CREATE TABLE IF NOT EXISTS event (
               event_id        TEXT PRIMARY KEY,
               run_date        TEXT NOT NULL,
               title           TEXT NOT NULL DEFAULT '',
               main_article_id TEXT REFERENCES article(article_id),
               node_id         TEXT REFERENCES node(node_id),
               status          TEXT NOT NULL DEFAULT '',
               size            INTEGER NOT NULL DEFAULT 1
           )""",
        """CREATE TABLE IF NOT EXISTS event_article (
               event_id   TEXT NOT NULL REFERENCES event(event_id),
               article_id TEXT NOT NULL REFERENCES article(article_id),
               role       TEXT NOT NULL DEFAULT 'member',
               PRIMARY KEY (event_id, article_id)
           )""",
        """CREATE TABLE IF NOT EXISTS label (
               label_id    TEXT PRIMARY KEY,
               run_date    TEXT NOT NULL,
               article_id  TEXT REFERENCES article(article_id),
               event_id    TEXT REFERENCES event(event_id),
               label       TEXT NOT NULL,
               origin      TEXT NOT NULL DEFAULT 'operator-decision',
               score       REAL,
               total_score REAL,
               node_id     TEXT REFERENCES node(node_id),
               reason      TEXT NOT NULL DEFAULT '',
               evidence    TEXT NOT NULL DEFAULT '',
               meta_json   TEXT NOT NULL DEFAULT '{}',
               UNIQUE (run_date, article_id, origin)
           )""",
        """CREATE TABLE IF NOT EXISTS edition (
               edition_date TEXT PRIMARY KEY,
               status       TEXT NOT NULL DEFAULT '',
               counts_json  TEXT NOT NULL DEFAULT '{}',
               approved_by  TEXT NOT NULL DEFAULT '',
               payload_sha256 TEXT NOT NULL DEFAULT ''
           )""",
        """CREATE TABLE IF NOT EXISTS edition_story (
               edition_date TEXT NOT NULL REFERENCES edition(edition_date),
               story_id     TEXT NOT NULL,
               position     INTEGER NOT NULL DEFAULT 0,
               headline     TEXT NOT NULL DEFAULT '',
               category     TEXT NOT NULL DEFAULT '',
               event_id     TEXT REFERENCES event(event_id),
               article_id   TEXT REFERENCES article(article_id),
               payload_json TEXT NOT NULL DEFAULT '{}',
               PRIMARY KEY (edition_date, story_id)
           )""",
        """CREATE TABLE IF NOT EXISTS fact (
               fact_id      TEXT PRIMARY KEY,
               run_date     TEXT NOT NULL DEFAULT '',
               article_id   TEXT REFERENCES article(article_id),
               event_id     TEXT REFERENCES event(event_id),
               edition_date TEXT NOT NULL DEFAULT '',
               story_id     TEXT NOT NULL DEFAULT '',
               label        TEXT NOT NULL DEFAULT '',
               value        TEXT NOT NULL DEFAULT '',
               unit         TEXT NOT NULL DEFAULT '',
               fact_date    TEXT NOT NULL DEFAULT '',
               status       TEXT NOT NULL DEFAULT '',
               quote        TEXT NOT NULL DEFAULT '',
               origin       TEXT NOT NULL DEFAULT ''
           )""",
        """CREATE TABLE IF NOT EXISTS claim (
               claim_id   TEXT PRIMARY KEY,
               run_date   TEXT NOT NULL DEFAULT '',
               article_id TEXT REFERENCES article(article_id),
               event_id   TEXT REFERENCES event(event_id),
               claim_text TEXT NOT NULL DEFAULT '',
               check_name TEXT NOT NULL DEFAULT '',
               verdict    TEXT NOT NULL DEFAULT '',
               detail     TEXT NOT NULL DEFAULT '',
               origin     TEXT NOT NULL DEFAULT ''
           )""",
        """CREATE TABLE IF NOT EXISTS gate_run (
               gate_run_id  TEXT PRIMARY KEY,
               run_date     TEXT NOT NULL,
               gate_name    TEXT NOT NULL,
               tally        TEXT NOT NULL DEFAULT '',
               passed       INTEGER,
               total        INTEGER,
               status       TEXT NOT NULL DEFAULT '',
               evaluated_by TEXT NOT NULL DEFAULT '',
               checks_json  TEXT NOT NULL DEFAULT '[]',
               verdict      TEXT NOT NULL DEFAULT '',
               UNIQUE (run_date, gate_name)
           )""",
        """CREATE TABLE IF NOT EXISTS correction (
               correction_id TEXT PRIMARY KEY,
               edition_date  TEXT NOT NULL DEFAULT '',
               story_id      TEXT NOT NULL DEFAULT '',
               field         TEXT NOT NULL DEFAULT '',
               old_value     TEXT NOT NULL DEFAULT '',
               new_value     TEXT NOT NULL DEFAULT '',
               reason        TEXT NOT NULL DEFAULT '',
               applied_at    TEXT NOT NULL DEFAULT '',
               origin        TEXT NOT NULL DEFAULT ''
           )""",
    ]),
    (2, [
        "CREATE INDEX IF NOT EXISTS idx_article_source ON article(source_id)",
        "CREATE INDEX IF NOT EXISTS idx_article_last_seen ON article(last_seen_date)",
        "CREATE INDEX IF NOT EXISTS idx_event_run_date ON event(run_date)",
        "CREATE INDEX IF NOT EXISTS idx_event_node ON event(node_id)",
        "CREATE INDEX IF NOT EXISTS idx_event_article_article ON event_article(article_id)",
        "CREATE INDEX IF NOT EXISTS idx_label_date_label ON label(run_date, label)",
        "CREATE INDEX IF NOT EXISTS idx_label_node ON label(node_id)",
        "CREATE INDEX IF NOT EXISTS idx_fact_article ON fact(article_id)",
        "CREATE INDEX IF NOT EXISTS idx_fact_edition ON fact(edition_date, story_id)",
        "CREATE INDEX IF NOT EXISTS idx_claim_article ON claim(article_id)",
        "CREATE INDEX IF NOT EXISTS idx_gate_run_date ON gate_run(run_date)",
        "CREATE INDEX IF NOT EXISTS idx_edition_story_article ON edition_story(article_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_source_host ON source(host) WHERE host <> ''",
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_permission_source ON permission(source_id)",
    ]),
]

TABLES = ["source", "permission", "node", "article", "event", "event_article",
          "label", "edition", "edition_story", "fact", "claim", "gate_run",
          "correction"]


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _hash(*parts):
    return hashlib.sha256("\x1f".join(str(p) for p in parts).encode("utf-8")).hexdigest()


def article_id_for(url, title="", source_name="", run_date=""):
    """Stable article identity: URL first; title+source+date only as fallback."""
    url = (url or "").strip()
    if url:
        return "art:" + _hash(url)[:32]
    return "art:" + _hash(title, source_name, run_date)[:32]


def event_id_for(run_date, main_article_id):
    return "evt:" + _hash(run_date, main_article_id)[:32]


def source_id_for(name="", host=""):
    host = (host or "").strip().lower()
    if host:
        return host
    slug = re.sub(r"[^a-z0-9]+", "-", (name or "").strip().lower()).strip("-")
    return slug or "unknown-source"


def run_migrations(conn):
    """Apply pending migrations transactionally; return current version."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version "
        "(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
    applied = {r[0] for r in conn.execute("SELECT version FROM schema_version")}
    for version, statements in MIGRATIONS:
        if version in applied:
            continue
        with conn:  # one transaction per migration; rolls back on failure
            for stmt in statements:
                conn.execute(stmt)
            conn.execute(
                "INSERT OR IGNORE INTO schema_version(version, applied_at) VALUES (?, ?)",
                (version, _now()))
    row = conn.execute("SELECT COALESCE(MAX(version), 0) FROM schema_version").fetchone()
    return row[0]


class Store:
    """Thin wrapper around a sqlite3 connection. Derived index only."""

    def __init__(self, conn, path):
        self.conn = conn
        self.path = Path(path)

    def close(self):
        try:
            self.conn.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    @contextmanager
    def transaction(self):
        with self.conn:
            yield self

    # -- upserts ---------------------------------------------------------
    def upsert_source(self, name="", host="", method="", url="", status="",
                      last_seen_date="", meta=None):
        sid = source_id_for(name, host)
        self.conn.execute(
            """INSERT INTO source(source_id, name, host, method, url, status,
                                  last_seen_date, meta_json)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(source_id) DO UPDATE SET
                 name=CASE WHEN excluded.name<>'' THEN excluded.name ELSE source.name END,
                 host=CASE WHEN excluded.host<>'' THEN excluded.host ELSE source.host END,
                 method=CASE WHEN excluded.method<>'' THEN excluded.method ELSE source.method END,
                 url=CASE WHEN excluded.url<>'' THEN excluded.url ELSE source.url END,
                 status=CASE WHEN excluded.status<>'' THEN excluded.status ELSE source.status END,
                 last_seen_date=MAX(source.last_seen_date, excluded.last_seen_date),
                 meta_json=CASE WHEN excluded.meta_json<>'{}' THEN excluded.meta_json
                                ELSE source.meta_json END""",
            (sid, name or "", (host or "").strip().lower(), method or "", url or "",
             status or "", last_seen_date or "",
             json.dumps(meta or {}, ensure_ascii=False)))
        return sid

    def upsert_permission(self, source_id, status="", approved=False, basis="",
                          operations=None, reviewed_at="", notes=""):
        pid = "perm:" + source_id
        self.conn.execute(
            """INSERT INTO permission(permission_id, source_id, status, approved,
                                      basis, operations_json, reviewed_at, notes)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(permission_id) DO UPDATE SET
                 status=excluded.status, approved=excluded.approved,
                 basis=excluded.basis, operations_json=excluded.operations_json,
                 reviewed_at=excluded.reviewed_at, notes=excluded.notes""",
            (pid, source_id, status or "", 1 if approved else 0, basis or "",
             json.dumps(operations or {}, ensure_ascii=False), reviewed_at or "",
             notes or ""))
        return pid

    def upsert_node(self, node_id, kind="topic", label="", parent_id=None):
        if not node_id:
            return None
        if parent_id:
            self.upsert_node(parent_id, kind=kind)
        self.conn.execute(
            """INSERT INTO node(node_id, kind, label, parent_id) VALUES (?,?,?,?)
               ON CONFLICT(node_id) DO UPDATE SET
                 kind=excluded.kind,
                 label=CASE WHEN excluded.label<>'' THEN excluded.label ELSE node.label END,
                 parent_id=COALESCE(excluded.parent_id, node.parent_id)""",
            (node_id, kind, label or "", parent_id))
        return node_id

    def upsert_article(self, url="", title="", source_name="", source_id=None,
                       section="", published_at="", summary="", found_via="",
                       image_url="", local_id="", run_date=""):
        aid = article_id_for(url, title, source_name, run_date)
        if source_id is None and source_name:
            source_id = self.upsert_source(name=source_name, last_seen_date=run_date)
        self.conn.execute(
            """INSERT INTO article(article_id, url, title, source_id, source_name,
                                   section, published_at, summary, found_via,
                                   image_url, local_id, first_seen_date, last_seen_date)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(article_id) DO UPDATE SET
                 title=CASE WHEN excluded.title<>'' THEN excluded.title ELSE article.title END,
                 source_id=COALESCE(excluded.source_id, article.source_id),
                 source_name=CASE WHEN excluded.source_name<>''
                                  THEN excluded.source_name ELSE article.source_name END,
                 section=CASE WHEN excluded.section<>'' THEN excluded.section
                              ELSE article.section END,
                 published_at=CASE WHEN excluded.published_at<>''
                                   THEN excluded.published_at ELSE article.published_at END,
                 summary=CASE WHEN excluded.summary<>'' THEN excluded.summary
                              ELSE article.summary END,
                 found_via=CASE WHEN excluded.found_via<>'' THEN excluded.found_via
                                ELSE article.found_via END,
                 image_url=CASE WHEN excluded.image_url<>'' THEN excluded.image_url
                                ELSE article.image_url END,
                 local_id=CASE WHEN excluded.last_seen_date>=article.last_seen_date
                               THEN excluded.local_id ELSE article.local_id END,
                 first_seen_date=CASE WHEN article.first_seen_date=''
                                      THEN excluded.first_seen_date
                                      ELSE MIN(article.first_seen_date,
                                               excluded.first_seen_date) END,
                 last_seen_date=MAX(article.last_seen_date, excluded.last_seen_date)""",
            (aid, (url or "").strip() or aid, title or "", source_id, source_name or "",
             section or "", published_at or "", summary or "", found_via or "",
             image_url or "", local_id or "", run_date or "", run_date or ""))
        return aid

    def upsert_event(self, run_date, main_article_id, title="", node_id=None,
                     status="", size=1, event_id=None):
        eid = event_id or event_id_for(run_date, main_article_id)
        if node_id:
            self.upsert_node(node_id)
        self.conn.execute(
            """INSERT INTO event(event_id, run_date, title, main_article_id,
                                 node_id, status, size)
               VALUES (?,?,?,?,?,?,?)
               ON CONFLICT(event_id) DO UPDATE SET
                 title=CASE WHEN excluded.title<>'' THEN excluded.title ELSE event.title END,
                 main_article_id=COALESCE(excluded.main_article_id, event.main_article_id),
                 node_id=COALESCE(excluded.node_id, event.node_id),
                 status=CASE WHEN excluded.status<>'' THEN excluded.status ELSE event.status END,
                 size=MAX(event.size, excluded.size)""",
            (eid, run_date, title or "", main_article_id, node_id, status or "",
             int(size or 1)))
        return eid

    def link_event_article(self, event_id, article_id, role="member"):
        self.conn.execute(
            """INSERT INTO event_article(event_id, article_id, role) VALUES (?,?,?)
               ON CONFLICT(event_id, article_id) DO UPDATE SET
                 role=CASE WHEN excluded.role='main' THEN 'main' ELSE event_article.role END""",
            (event_id, article_id, role))

    def upsert_label(self, run_date, label, article_id=None, event_id=None,
                     origin="operator-decision", score=None, total_score=None,
                     node_id=None, reason="", evidence="", meta=None):
        if node_id:
            self.upsert_node(node_id)
        lid = "lbl:" + _hash(run_date, article_id or "", event_id or "", origin)[:32]
        self.conn.execute(
            """INSERT INTO label(label_id, run_date, article_id, event_id, label,
                                 origin, score, total_score, node_id, reason,
                                 evidence, meta_json)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(run_date, article_id, origin) DO UPDATE SET
                 event_id=COALESCE(excluded.event_id, label.event_id),
                 label=excluded.label, score=excluded.score,
                 total_score=excluded.total_score, node_id=excluded.node_id,
                 reason=excluded.reason, evidence=excluded.evidence,
                 meta_json=excluded.meta_json""",
            (lid, run_date, article_id, event_id, label, origin, score, total_score,
             node_id, reason or "", evidence or "",
             json.dumps(meta or {}, ensure_ascii=False)))
        return lid

    def upsert_edition(self, edition_date, status="", counts=None, approved_by="",
                       payload_sha256=""):
        self.conn.execute(
            """INSERT INTO edition(edition_date, status, counts_json, approved_by,
                                   payload_sha256)
               VALUES (?,?,?,?,?)
               ON CONFLICT(edition_date) DO UPDATE SET
                 status=CASE WHEN excluded.status<>'' THEN excluded.status
                             ELSE edition.status END,
                 counts_json=CASE WHEN excluded.counts_json<>'{}'
                                  THEN excluded.counts_json ELSE edition.counts_json END,
                 approved_by=CASE WHEN excluded.approved_by<>''
                                  THEN excluded.approved_by ELSE edition.approved_by END,
                 payload_sha256=CASE WHEN excluded.payload_sha256<>''
                                     THEN excluded.payload_sha256
                                     ELSE edition.payload_sha256 END""",
            (edition_date, status or "", json.dumps(counts or {}, ensure_ascii=False),
             approved_by or "", payload_sha256 or ""))
        return edition_date

    def upsert_edition_story(self, edition_date, story_id, position=0, headline="",
                             category="", event_id=None, article_id=None, payload=None):
        self.upsert_edition(edition_date)
        self.conn.execute(
            """INSERT INTO edition_story(edition_date, story_id, position, headline,
                                         category, event_id, article_id, payload_json)
               VALUES (?,?,?,?,?,?,?,?)
               ON CONFLICT(edition_date, story_id) DO UPDATE SET
                 position=excluded.position, headline=excluded.headline,
                 category=excluded.category,
                 event_id=COALESCE(excluded.event_id, edition_story.event_id),
                 article_id=COALESCE(excluded.article_id, edition_story.article_id),
                 payload_json=excluded.payload_json""",
            (edition_date, story_id, int(position or 0), headline or "", category or "",
             event_id, article_id, json.dumps(payload or {}, ensure_ascii=False)))
        return (edition_date, story_id)

    def record_gate_run(self, run_date, gate_name, tally="", passed=None, total=None,
                        status="", evaluated_by="", checks=None, verdict=""):
        gid = "gate:" + _hash(run_date, gate_name)[:32]
        self.conn.execute(
            """INSERT INTO gate_run(gate_run_id, run_date, gate_name, tally, passed,
                                    total, status, evaluated_by, checks_json, verdict)
               VALUES (?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(run_date, gate_name) DO UPDATE SET
                 tally=excluded.tally, passed=excluded.passed, total=excluded.total,
                 status=excluded.status, evaluated_by=excluded.evaluated_by,
                 checks_json=excluded.checks_json, verdict=excluded.verdict""",
            (gid, run_date, gate_name, tally or "", passed, total, status or "",
             evaluated_by or "", json.dumps(checks or [], ensure_ascii=False),
             verdict or ""))
        return gid

    def upsert_fact(self, run_date="", article_id=None, event_id=None, edition_date="",
                    story_id="", label="", value="", unit="", fact_date="",
                    status="", quote="", origin=""):
        fid = "fact:" + _hash(run_date, article_id or "", edition_date, story_id,
                              label, value, quote, origin)[:32]
        self.conn.execute(
            """INSERT INTO fact(fact_id, run_date, article_id, event_id, edition_date,
                                story_id, label, value, unit, fact_date, status,
                                quote, origin)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(fact_id) DO UPDATE SET
                 event_id=COALESCE(excluded.event_id, fact.event_id),
                 unit=excluded.unit, fact_date=excluded.fact_date,
                 status=excluded.status""",
            (fid, run_date or "", article_id, event_id, edition_date or "",
             story_id or "", label or "", str(value if value is not None else ""),
             unit or "", fact_date or "", status or "", quote or "", origin or ""))
        return fid

    def upsert_claim(self, run_date="", article_id=None, event_id=None, claim_text="",
                     check_name="", verdict="", detail="", origin=""):
        cid = "claim:" + _hash(run_date, article_id or "", check_name,
                               claim_text, detail, origin)[:32]
        self.conn.execute(
            """INSERT INTO claim(claim_id, run_date, article_id, event_id, claim_text,
                                 check_name, verdict, detail, origin)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(claim_id) DO UPDATE SET verdict=excluded.verdict""",
            (cid, run_date or "", article_id, event_id, claim_text or "",
             check_name or "", verdict or "", detail or "", origin or ""))
        return cid

    def add_correction(self, edition_date="", story_id="", field="", old_value="",
                       new_value="", reason="", applied_at="", origin=""):
        cid = "corr:" + _hash(edition_date, story_id, field, old_value,
                              new_value, applied_at, origin)[:32]
        self.conn.execute(
            """INSERT INTO correction(correction_id, edition_date, story_id, field,
                                      old_value, new_value, reason, applied_at, origin)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(correction_id) DO NOTHING""",
            (cid, edition_date or "", story_id or "", field or "", old_value or "",
             new_value or "", reason or "", applied_at or "", origin or ""))
        return cid

    # -- queries ---------------------------------------------------------
    def _rows(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def labels_by_date(self, run_date, label=None):
        sql = "SELECT * FROM label WHERE run_date = ?"
        params = [run_date]
        if label:
            sql += " AND label = ?"
            params.append(label)
        return self._rows(sql + " ORDER BY label, article_id", params)

    def edition_stories(self, edition_date):
        return self._rows(
            "SELECT * FROM edition_story WHERE edition_date = ? ORDER BY position",
            (edition_date,))

    def gate_history(self, gate_name=None, limit=100):
        sql = "SELECT * FROM gate_run"
        params = []
        if gate_name:
            sql += " WHERE gate_name = ?"
            params.append(gate_name)
        sql += " ORDER BY run_date DESC, gate_name LIMIT ?"
        params.append(int(limit))
        return self._rows(sql, params)

    def counts(self):
        return {t: self.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in TABLES}

    def schema_version(self):
        return self.conn.execute(
            "SELECT COALESCE(MAX(version),0) FROM schema_version").fetchone()[0]

    def journal_mode(self):
        return self.conn.execute("PRAGMA journal_mode").fetchone()[0]

    def foreign_key_violations(self):
        return self.conn.execute("PRAGMA foreign_key_check").fetchall()


def open_store(path=None, log=None):
    """Fail-open open: return a Store, or None (logged) on any error.

    Never raises into the publish path. A corrupt/garbage file, an
    unwritable directory, or a failed migration all yield None; the caller
    proceeds without the derived index and the editions JSON stays truth.
    """
    log = log or (lambda msg: print(msg, file=sys.stderr))
    path = Path(path) if path else DEFAULT_DB_PATH
    conn = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(path), timeout=5.0)
        conn.execute("PRAGMA busy_timeout = 5000")
        mode = conn.execute("PRAGMA journal_mode = WAL").fetchone()[0]
        if str(mode).lower() != "wal":
            # e.g. :memory: or a filesystem without WAL; still usable, but say so.
            log(f"[p1_store] WARNING journal_mode={mode!r} (not WAL) for {path}")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA foreign_keys = ON")
        # Touch the schema: garbage bytes raise DatabaseError here.
        check = conn.execute("PRAGMA quick_check").fetchone()
        if not check or check[0] != "ok":
            raise sqlite3.DatabaseError(f"quick_check failed: {check!r}")
        run_migrations(conn)
        conn.commit()
        return Store(conn, path)
    except Exception as exc:  # fail-open by design
        log(f"[p1_store] derived store unavailable at {path}: "
            f"{type(exc).__name__}: {exc} -- continuing without index "
            f"(editions JSON remains publishing truth)")
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
        return None
