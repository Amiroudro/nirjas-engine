#!/usr/bin/env python3
"""nirjas_fallback — the ONE explicit fallback path (Phase 2).

When the main v2 path cannot build an edition for the day, the run
does NOT silently fall back to the frozen v1 engine, and it does NOT
publish nothing. It runs this module, which:

  1. collects a fresh batch with the v1 collector
     (engine-v1/collect.py -- the proven Bing/Google-News-RSS +
     Prothom Alo route, a genuinely different code path from the v2
     Step 1 collector), into a scratch dir -- never into the live
     runs dir, never over the main attempt's files;
  2. maps the v1 articles into the v2 article shape and runs the
     SAME Steps 2-10 through run_v2.run_from_articles, so the
     fallback edition is built by the same pipeline, checked by the
     same 15-check gate, and labelled engine "nirjas-fallback" with
     the reason recorded on the edition file, in the review notes
     and in the tracker row.

Honest limit, measured 2026-11-30: the v1 collector yielded only
7 fresh articles today (Prothom Alo English the only fresh source;
Daily Star fetch failed, TBS stale, Dhaka Tribune 404, FE failed,
New Age / Observer 403) -- below the 12-story gate floor. So a
v1-collector rebuild can only publish on a day when those sources
are healthy; on a day like today it is ATTEMPTED, its counts are
recorded, and the run reports plainly that no publishable fallback
edition exists and what the operator must do instead (paste file /
Claude pack via the v1 prompt path). The old v1 publishable path
needed the Claude pack -- a human step -- and no automatic code
can honestly replace that. A fallback that cannot publish is a
loud, recorded failure, never a silent v1 publish and never a
silent gap.

The fallback also offers the last-resort stale-batch path
(latest_good_batch): re-run Steps 2-10 on the most recent good
collected batch. That batch is reported as STALE with its date;
it is used only when both fresh collections failed, and only if
it still gates 15/15. Reusing yesterday's news as today's edition
without saying so would be dishonest -- so the staleness is on
the edition file, in the review notes and in the tracker row.

Stdlib only. Run only via nirjas-run.py (or directly for a test):
  python3 nirjas_fallback.py --date YYYY-MM-DD --reason "..." [--out DIR]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
V1_DIR = ROOT / "engine-v1"
RUNS_DIR = HERE / "runs"

sys.path.insert(0, str(HERE))

FALLBACK_ENGINE = "nirjas-fallback"


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save_json(path, data):
    # Atomic (P0): tmp + os.replace.
    import os as _os, tempfile as _tf
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = _tf.mkstemp(dir=str(path.parent), prefix=".tmp-",
                          suffix=".part")
    try:
        with _os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            fh.flush(); _os.fsync(fh.fileno())
        _os.replace(tmp, path)
    except BaseException:
        try: _os.unlink(tmp)
        except OSError: pass
        raise
    return path


def v1_collect(date, scratch_dir):
    """Run the v1 collector into scratch_dir. Returns (articles, report).

    articles are the v1 dicts; report is the v1 freshness dict.
    Raises RuntimeError when the collector itself fails.
    """
    scratch_dir = Path(scratch_dir)
    scratch_dir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [sys.executable, str(V1_DIR / "collect.py"),
         "--date", date, "--out", str(scratch_dir)],
        capture_output=True, text=True, timeout=600)
    out = (proc.stdout or "") + (proc.stderr or "")
    if proc.returncode != 0:
        raise RuntimeError(
            f"v1 collector exited {proc.returncode}: {out[-2000:]}")
    articles_path = scratch_dir / f"articles-{date}.json"
    fresh_path = scratch_dir / f"freshness-{date}.json"
    if not articles_path.exists():
        raise RuntimeError("v1 collector wrote no articles file")
    articles = _load_json(articles_path)["articles"]
    report = {}
    if fresh_path.exists():
        report = _load_json(fresh_path).get("sources", {})
    return articles, report, out


def to_v2_articles(v1_articles):
    """Map v1 article dicts to the v2 article shape (CONTRACTS.md).

    v1 RSS items carry real headlines (title_source "feed"); v1
    sitemap items carry slug-derived titles (title_source "slug") --
    those are resolved to real page titles by run_from_articles'
    safety net (resolve_slug_titles) before Step 3 decides, exactly
    as for a v2 batch. Nothing is invented: a title that cannot be
    resolved stays a slug title and Step 3 / the gate deal with it.
    """
    out = []
    for i, a in enumerate(v1_articles, start=1):
        found_via = a.get("found_via", "rss") or "rss"
        title_source = "slug" if found_via == "sitemap" else "feed"
        out.append({
            "id": f"a{i:03d}",
            "title": a.get("title", "") or "",
            "url": a.get("url", "") or "",
            "source": a.get("source", "") or "",
            "section": a.get("section", "") or "",
            "published": a.get("published", "") or "",
            "summary": a.get("summary", "") or "",
            "found_via": found_via,
            "title_source": title_source,
            "image_url": "",
            "body_text": a.get("body_text", "") or "",
            "body_error": a.get("body_error", "") or "",
        })
    return out


def latest_good_batch(runs_dir=None, before_date=None):
    """Most recent run dir with a usable articles file, or None.

    A batch counts as good when its articles file exists and holds
    >= 10 articles. Returns (date_str, Path) or (None, None).
    """
    rd = Path(runs_dir) if runs_dir else RUNS_DIR
    if not rd.is_dir():
        return None, None
    candidates = []
    for d in sorted(rd.iterdir()):
        if not d.is_dir() or not d.name[:4].isdigit():
            continue
        if before_date and d.name >= before_date:
            continue
        p = d / f"articles-{d.name}.json"
        if not p.exists():
            continue
        try:
            n = len(_load_json(p)["articles"])
        except Exception:
            continue
        if n >= 10:
            candidates.append((d.name, d))
    if not candidates:
        return None, None
    return candidates[-1]


def run_fallback(date, reason, outdir=None, scratch_dir=None):
    """Build a fallback edition for `date`. Returns (stats, outdir, info).

    Tries, in order: (a) fresh v1-collector batch; (b) most recent
    good batch, flagged STALE. Raises RuntimeError when neither
    yields a batch, or when Steps 2-10 themselves fail. The caller
    (nirjas-run.py) still has to convert, export and gate the
    result -- a fallback edition publishes only on 15/15.
    """
    outdir = Path(outdir) if outdir else RUNS_DIR / f"{date}-fallback"
    outdir.mkdir(parents=True, exist_ok=True)
    scratch = Path(scratch_dir) if scratch_dir else outdir / "_v1collect"
    info = {"reason": reason, "path": None, "stale_from": None,
            "v1_collected": None, "v1_sources": {}}
    articles = None
    clusters = None
    try:
        v1_articles, report, _out = v1_collect(date, scratch)
        info["v1_collected"] = len(v1_articles)
        info["v1_sources"] = {
            k: {"items": v.get("items"), "fresh": v.get("fresh"),
                "status": v.get("status")}
            for k, v in (report or {}).items()}
        print(f"[fallback] v1 collector: {len(v1_articles)} articles")
        # The gate floor is 12 page items, and a page item needs a
        # distinct kept article -- a batch of fewer than 12 articles
        # can never clear the gate, so it falls through to the stale
        # batch instead of wasting a full pipeline run on it.
        if len(v1_articles) >= 12:
            articles = to_v2_articles(v1_articles)
            info["path"] = "v1-collector"
        else:
            print(f"[fallback] v1 batch too thin ({len(v1_articles)} "
                  f"< 12) -- trying the most recent good batch")
    except Exception as exc:  # noqa: BLE001 - fall through to stale batch
        print(f"[fallback] v1 collector failed: {exc}")
        info["v1_error"] = str(exc)[:500]
    if articles is None:
        good_date, good_dir = latest_good_batch(RUNS_DIR, before_date=date)
        if good_date is None:
            raise RuntimeError(
                "fallback failed: v1 collector yielded no usable batch "
                "and no earlier good batch exists")
        data = _load_json(good_dir / f"articles-{good_date}.json")
        articles = data["articles"]
        clusters = None
        cpath = good_dir / f"clusters-{good_date}.json"
        if cpath.exists():
            clusters = _load_json(cpath)["clusters"]
        info["path"] = "stale-batch"
        info["stale_from"] = good_date
        print(f"[fallback] reusing STALE batch from {good_date} "
              f"({len(articles)} articles) -- reported as stale, not fresh")
    from run_v2 import run_from_articles
    fallback_record = {"reason": reason, "path": info["path"],
                       "stale_from": info.get("stale_from")}
    # The converter + gate read articles-<date>.json (and clusters /
    # sources) from the run dir -- the main path writes them in Step 1,
    # so the fallback must write them here, or its convert fails on a
    # missing file (found by the 30 Nov 2026 proof run).
    _save_json(outdir / f"articles-{date}.json",
               {"date": date, "collected": len(articles),
                "articles": articles})
    if clusters is not None:
        _save_json(outdir / f"clusters-{date}.json",
                   {"date": date, "clusters": clusters})
    _save_json(outdir / f"sources-{date}.json",
               {"date": date, "sources": info.get("v1_sources", {}),
                "fallback": info["path"],
                "stale_from": info.get("stale_from")})
    stats = run_from_articles(date, articles, clusters, outdir,
                              stats={"collected": len(articles)},
                              engine_label=FALLBACK_ENGINE,
                              fallback=fallback_record)
    stats["fallback"] = info
    _save_json(outdir / f"fallback-{date}.json",
               {"date": date, "engine": FALLBACK_ENGINE, **info})
    return stats, outdir, info


def main(argv=None):
    ap = argparse.ArgumentParser(description="Nirjas explicit fallback "
                                            "(v1 collector + v2 steps 2-10)")
    ap.add_argument("--date", required=True)
    ap.add_argument("--reason", default="manual fallback test")
    ap.add_argument("--out", default="",
                    help="fallback run dir (default runs/<date>-fallback)")
    args = ap.parse_args(argv)
    stats, outdir, info = run_fallback(args.date, args.reason,
                                       outdir=args.out or None)
    print(json.dumps({"outdir": str(outdir), "info": info,
                      "stats": stats}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
