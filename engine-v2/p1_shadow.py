"""P1 shadow runner (MASTER_PROMPT P1, 2026-12-20).

Runs AFTER the daily pipeline, fail-open: P1 selection replay +
SQLite index ingest for the date. Never affects selection,
conversion, gate, or publish. Disable with NIRJAS_P1_SHADOW=0.
Promotion to live selection requires ADR + judged-set evidence
(see docs/decisions/ADR-0002-p1-shadow.md).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run_shadow(date, runs_dir=None):
    if os.environ.get("NIRJAS_P1_SHADOW", "1") == "0":
        return {"shadow": "disabled"}
    runs = Path(runs_dir) if runs_dir else HERE / "runs"
    out = {"shadow": "p1", "date": date}
    try:
        sys.path.insert(0, str(HERE))
        from p1_judged import replay
        out["replay"] = replay(date, runs_dir=runs)
    except Exception as exc:  # fail-open, never block publish
        out["replay_error"] = f"{type(exc).__name__}: {exc}"
    try:
        from p1_backfill import backfill
        out["store"] = backfill(dates=[date])
    except Exception as exc:
        out["store_error"] = f"{type(exc).__name__}: {exc}"
    try:
        dest = runs / date / f"p1-shadow-{date}.json"
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, ensure_ascii=False, indent=1,
                                  default=str), encoding="utf-8")
        os.replace(tmp, dest)
    except Exception as exc:
        out["write_error"] = f"{type(exc).__name__}: {exc}"
    return out
