#!/usr/bin/env python3
"""nirjas-run — ONE COMMAND, ONE ENGINE (Phase 2).

Single entry point for the daily Nirjas edition. No agent is needed
to run it:

  python3 nirjas-run.py --date YYYY-MM-DD [--auto-publish]

Pipeline (main path, engine "v2"):
  paste check -> run_v2 (Steps 1-10, collection retried with
  backoff) -> convert (bn_sense severe stories dropped-and-
  replaced from the keep pool) -> export -> 18-check gate (15 form
  incl. check 12 bn_sense hard stop, 0 severe, staged edition
  only + check 16 content gate) -> publish-or-stop. Expanded
  failure retries the standard 15-story shape, then the tiers
  below -- never publish garbled, never miss the edition.

Exit codes:
  0  published (gate 18/18 + approval, publish step succeeded)
  1  stopped at the human gate -- an edition was built but NOT
     published: either the gate is below 18/18, or it is 18/18 and
     no approval exists (re-run with --auto-publish, or write an
     approval file and re-run with --publish). The run report says
     which. This is a stop, not a silent gap: nothing is published.
  2  FAILED with no edition -- no path (main or fallback) built an
     edition at all. Must never happen silently: the run report
     names the failing stage, the fallback attempt, and the operator
     step still needed (paste file / Claude pack via the v1 prompt
     path). Nothing is published.

Explicit fallback (never silent, never the frozen v1 engine):
when the main path fails -- collection exhausted after retries,
a step crash, convert/export failure, or a gate below 18/18 --
the run records the stage + reason in the run report, then runs
nirjas_fallback.py (v1 collector + the SAME Steps 2-10, engine
"nirjas-fallback", reason on the edition file, in the review
notes and in the tracker row) and gates that edition the same way.
If the fallback gates 18/18 it publishes under the same approval
rule; if it does not, the run stops at the human gate (exit 1)
with both attempts on record.

Honest limit (measured 2026-11-30): the v1 collector yielded
only 7 fresh articles that day, below the 12-story gate floor,
so a v1-collector rebuild cannot guarantee a publishable day.
The fallback is therefore attempted and recorded, not promised.
The old v1 publishable path needed the Claude pack (a human
step); no automatic code can honestly replace that. What this
runner guarantees is: retries on transient failures, recovery
from a convert/export crash out of the surviving artefacts, an
attempted + recorded v1-collector rebuild, and a loud, specific
report when no publishable edition exists -- never a silent
fallback, never a silent gap.

Other flags:
  --reuse-articles   reuse runs/<date>/articles-<date>.json instead
                     of a fresh collect (replay / proof runs).
  --run-dir DIR      run dir (default engine-v2/runs/<date>).
  --editions-dir / --app-editions-dir / --tracker-md
                     publish targets (defaults: <root>/editions,
                     <root>/app/assets/editions,
                     engine-v2/runs/tracker.md). Proof runs point
                     these at scratch copies; the live daily run
                     uses the real dirs.
  --learning-modules pass --learning-modules to the converter
                     (default ON: the live 30 Nov 2026 run used it
                     -- its published file carries renovation_format
                     "learning-module-v2"). --no-learning-modules
                     turns it off.
  --no-fallback      do not run the fallback path (replay fidelity).
  --inject-collect-failure / --inject-convert-failure
                     failure-injection test flags: simulate a main-
                     path failure to exercise the fallback. Never
                     used by the daily run.
  --collect-attempts N  collection retries (default 3).

Free-only, stdlib only. Bengali news by default. Never invents
facts, figures, MCQs or URLs. Sync to GitHub is a SEPARATE step:
this script never syncs anything; after publish, sync via the
browser route and verify the live index.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE_V2 = HERE / "engine-v2"
RUNS_DIR = ENGINE_V2 / "runs"
PY = sys.executable

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
GATE_TOTAL = 19  # 15 form + 16 content + 17 freshness + 18 route-health (P0)
# + 19 duplicate-sections advisory (ADR-0009, added 2026-12-23).
# 2026-12-24 regression: this stayed 18 after check 19 landed, so a
# 19/19 READY gate was treated as failure, the expanded 30-story
# edition was discarded for the standard-15 retry, and the fallback
# tiers then ran until the process was killed -- nothing published.
AUTO_REVIEWER = "auto-15/15 (Rudro's rule 2026-11-15)"


def log(msg):
    print(f"[nirjas-run] {msg}")


def run_cmd(argv, label, env_extra=None):
    """Run a subprocess, echoing output. Returns (rc, output).

    env_extra (2026-12-19 fix): extra environment variables merged
    over os.environ -- the standard-15 retry passes
    NIRJAS_STORY_TARGET=15 this way. This parameter was called by
    convert_export_gate and the retry but never accepted here, so
    every convert/gate call raised TypeError; the daily run would
    have crashed before publishing. Regression-tested in
    engine-v2/tests/test_bn_sense_gate.py.
    """
    log(f"{label}: {' '.join(str(a) for a in argv)}"
        + (f" [env {env_extra}]" if env_extra else ""))
    env = None
    if env_extra:
        env = dict(os.environ)
        env.update(env_extra)
    proc = subprocess.run(argv, capture_output=True, text=True, env=env)
    out = (proc.stdout or "") + (proc.stderr or "")
    if out.strip():
        print(out.rstrip())
    return proc.returncode, out


def _load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def _save_json(path, data):
    # Atomic (P0): tmp + os.replace; crash never tears state/index.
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


def paste_check(date):
    """Optional paste file (07:30 deadline, optional-only)."""
    sys.path.insert(0, str(ENGINE_V2))
    from step1_collect import read_paste_file
    for cand in (ENGINE_V2.parent / "engine-v1" / "paste",
                 ENGINE_V2.parent / "engine" / "paste"):
        p = cand / f"paste-{date}.md"
        if p.exists():
            articles, found = read_paste_file(date, path=p)
            return found, len(articles), str(p)
    return False, 0, ""


def edition_stats(run_dir, date):
    data = _load_json(Path(run_dir) / f"edition-{date}.json")
    return (data or {}).get("stats", {}) if isinstance(data, dict) else {}


def read_gate_review(run_dir, date):
    path = Path(run_dir) / f"review-v2-{date}.json"
    data = _load_json(path)
    if not isinstance(data, dict):
        return None
    checks = data.get("checks", []) or []
    passed = [c.get("n") for c in checks if c.get("pass") is True]
    failed = [c.get("n") for c in checks if c.get("pass") is False]
    longest = next((c.get("detail", "") for c in checks
                    if c.get("n") == 8), "")
    return {"passed": passed, "failed": failed, "total": len(checks),
            "tally": data.get("tally", ""), "verdict": data.get("verdict", ""),
            "engine": data.get("engine", ""), "fallback": data.get("fallback"),
            "longest_detail": longest}


def staleness(run_dir, date):
    """Honest freshness report from sources-<date>.json."""
    data = _load_json(Path(run_dir) / f"sources-{date}.json")
    sources = (data or {}).get("sources", {}) or {}
    stale, fresh = [], []
    for name, rec in sources.items():
        if not isinstance(rec, dict):
            continue
        (fresh if rec.get("fresh") else stale).append(
            {"source": name, "status": rec.get("status", ""),
             "items": rec.get("items"),
             "latest_item": rec.get("latest_item"),
             "last_success": rec.get("last_success")})
    return {"fresh": fresh, "stale": stale}


def convert_export_gate(date, run_dir, staging, editions_dir,
                        learning_modules, app_editions_dir=None,
                        env_extra=None):
    """Convert -> export -> gate for one run dir.

    Returns (ok, failed_stage, gate_review). failed_stage is "" when
    ok, else "convert" / "export" / "gate".
    """
    conv = [PY, str(ENGINE_V2 / "convert_to_app.py"), "--date", date,
            "--run-dir", str(run_dir), "--staging", str(staging),
            "--editions-dir", str(editions_dir)]
    if learning_modules:
        conv.append("--learning-modules")
    rc, _ = run_cmd(conv, "convert", env_extra=env_extra)
    if rc != 0:
        return False, "convert", None
    rc, _ = run_cmd([PY, str(ENGINE_V2 / "export_app_format.py"),
                     "--date", date, "--run-dir", str(run_dir)], "export")
    if rc != 0:
        return False, "export", None
    gate = [PY, str(ENGINE_V2 / "publish_v2.py"), "--check",
            "--date", date, "--run-dir", str(run_dir),
            "--staging-dir", str(staging),
            "--editions-dir", str(editions_dir)]
    if app_editions_dir:
        gate += ["--app-editions-dir", str(app_editions_dir)]
    rc, _ = run_cmd(gate, "gate", env_extra=env_extra)
    review = read_gate_review(run_dir, date)
    if review is None:
        return False, "gate", None
    ok = (not review["failed"]
          and len(review["passed"]) == review["total"] == GATE_TOTAL)
    return ok, ("" if ok else "gate"), review


def try_publish(date, run_dir, staging, editions_dir, app_editions_dir,
                tracker_md, auto_publish, publish_flag, fallback_note=""):
    """Publish only with approval. Returns (published, reason)."""
    appr_path = Path(run_dir) / f"approval-{date}.json"
    if auto_publish:
        notes = ("Auto-publish on 19/19 under Rudro's rule 2026-11-15 "
                 "(reviewer 'auto-15/15' is the historical name of the "
                 "grant; the gate is now 19 checks (Phase 3 content + P0 "
                 "freshness/route-health + duplicate-sections advisory). "
                 "Checks 1-15 verify form, check 16 verifies content "
                 "against quoted sources (Edition 7 / Edition 20 "
                 "lessons) -- spot-check before relying on it.")
        if fallback_note:
            notes += " " + fallback_note
        _save_json(appr_path, {"approved": True,
                               "reviewer": AUTO_REVIEWER,
                               "notes": notes})
        log(f"auto-publish approval written ({AUTO_REVIEWER})")
    elif publish_flag:
        data = _load_json(appr_path)
        if not isinstance(data, dict) or not data.get("approved"):
            return False, (f"refusing to publish: no approval file "
                           f"({appr_path.name} missing or not approved)")
    else:
        return False, "gate passed 18/18 -- awaiting approval " \
                      "(re-run with --auto-publish, or write an " \
                      "approval file and re-run with --publish)"
    rc, _ = run_cmd([PY, str(ENGINE_V2 / "publish_v2.py"), "--publish",
                     "--date", date, "--run-dir", str(run_dir),
                     "--staging-dir", str(staging),
                     "--editions-dir", str(editions_dir),
                     "--app-editions-dir", str(app_editions_dir),
                     "--tracker-md", str(tracker_md)], "publish")
    if rc != 0:
        return False, f"publish_v2.py --publish exited {rc}"
    return True, (AUTO_REVIEWER if auto_publish
                  else f"approved by {(_load_json(appr_path) or {}).get('reviewer', '?')}")


def write_run_report(run_dir, date, report):
    _save_json(Path(run_dir) / f"run-report-{date}.json", report)
    lines = [f"# Nirjas run report — {date} (nirjas-run.py, one engine)",
             "",
             f"- Engine path: {report['engine_path']}",
             f"- Collected: {report['counts'].get('collected', '?')} articles; "
             f"keep {report['counts'].get('keep', '?')} / maybe "
             f"{report['counts'].get('maybe', '?')} / reject "
             f"{report['counts'].get('reject', '?')} / clustered "
             f"duplicates {report['counts'].get('clustered_duplicates', '?')} "
             f"(funnel sums to collected)",
             f"- Page items: {report['counts'].get('page_items', '?')} "
             f"(floor 12, target 30 total, ceiling 50); Q&A {report['counts'].get('qa', '?')}, "
             f"MCQ {report['counts'].get('mcq', '?')} raw, analytical "
             f"{report['counts'].get('analytical', '?')}, reasoning "
             f"{report['counts'].get('reasoning', '?')}, SRS cards "
             f"{report['counts'].get('srs_cards', '?')}",
             f"- Vocabulary: {report['counts'].get('words', '?')} words / "
             f"{report['counts'].get('phrases', '?')} phrases / "
             f"{report['counts'].get('revision_words', '?')} revision "
             f"(target 20/10/5)",
             f"- Editorial slot: {report['counts'].get('editorial', '?')}",
             f"- Stale sources ({len(report['staleness']['stale'])}): "
             + (", ".join(s['source'] for s in report['staleness']['stale'])
                or "none"),
             f"- Gate: {report['gate']}",
             f"- Cross-source advisory (never blocks): "
             f"{report['counts'].get('cross_source', 'not recorded')}",
             f"- Route health: {report['counts'].get('route_health', 'not recorded')}",
             f"- Fallback: {report['fallback']}",
             f"- Published: {'YES -- ' + report['published'] if report['published_flag'] else 'NO -- ' + report['published']}",
             f"- Exit code: {report['exit_code']} ({report['exit_meaning']})",
             "- Sync: NOT done by nirjas-run -- sync is a separate "
             "browser step; after publish, sync and verify the live index.",
             "",
             "## Honest limit of the gate",
             "",
             "Checks 1-15 verify form; check 16 (Phase 3) verifies "
             "content against quoted sources (Edition 7 lesson: a wrong "
             "MCQ once auto-published; Edition 20 lesson: an IMF "
             "forecast stated as fact). A 18/18 auto-publish still "
             "needs a human spot-check of figures and MCQ answers "
             "against their sources.",
             ""]
    if report.get("failures"):
        lines += ["## Failures on record", ""] + \
            [f"- {f}" for f in report["failures"]] + [""]
    if report.get("next_steps"):
        lines += ["## What is still needed", ""] + \
            [f"- {s}" for s in report["next_steps"]] + [""]
    Path(run_dir, f"RUN_REPORT.md").write_text("\n".join(lines),
                                               encoding="utf-8")
    return lines


def _main_impl(argv=None):
    ap = argparse.ArgumentParser(
        description="Nirjas one-command daily run (one engine, one path)")
    ap.add_argument("--date", required=True, help="edition date YYYY-MM-DD")
    ap.add_argument("--auto-publish", action="store_true",
                    help="on gate 18/18, write the auto-15/15 approval "
                         "(Rudro's rule 2026-11-15) and publish")
    ap.add_argument("--publish", action="store_true",
                    help="publish on gate 18/18 only with an existing "
                         "approval file (approved: true)")
    ap.add_argument("--reuse-articles", action="store_true",
                    help="reuse runs/<date>/articles-<date>.json instead "
                         "of a fresh collect (replay / proof runs)")
    ap.add_argument("--run-dir", default="",
                    help="run dir (default engine-v2/runs/<date>)")
    ap.add_argument("--editions-dir", default="",
                    help="editions dir holding live index.json "
                         "(default <root>/editions)")
    ap.add_argument("--app-editions-dir", default="",
                    help="app asset editions dir "
                         "(default <root>/app/assets/editions)")
    ap.add_argument("--tracker-md", default="",
                    help="tracker.md path "
                         "(default engine-v2/runs/tracker.md)")
    ap.add_argument("--learning-modules", dest="learning_modules",
                    action="store_true", default=True,
                    help="pass --learning-modules to the converter "
                         "(default: on -- the live 30 Nov 2026 run used it)")
    ap.add_argument("--no-learning-modules", dest="learning_modules",
                    action="store_false", help="do not attach learning modules")
    ap.add_argument("--no-fallback", action="store_true",
                    help="do not run the fallback path (replay fidelity)")
    ap.add_argument("--collect-attempts", type=int, default=3)
    ap.add_argument("--inject-collect-failure", action="store_true",
                    help="TEST ONLY: simulate a total main-collector failure")
    ap.add_argument("--inject-convert-failure", action="store_true",
                    help="TEST ONLY: simulate a main-path convert crash")
    args = ap.parse_args(argv)
    date = args.date
    if not DATE_RE.match(date):
        print(f"[nirjas-run] bad --date {date!r}: use YYYY-MM-DD")
        return 2

    run_dir = Path(args.run_dir) if args.run_dir else RUNS_DIR / date
    run_dir.mkdir(parents=True, exist_ok=True)
    staging = run_dir / "app-format"
    editions_dir = Path(args.editions_dir) if args.editions_dir \
        else HERE / "editions"
    app_editions_dir = Path(args.app_editions_dir) if args.app_editions_dir \
        else HERE / "app" / "assets" / "editions"
    tracker_md = Path(args.tracker_md) if args.tracker_md \
        else RUNS_DIR / "tracker.md"

    report = {"date": date, "engine_path": "main (v2)", "counts": {},
              "staleness": {"fresh": [], "stale": []}, "gate": "did not run",
              "fallback": "none", "published": "", "published_flag": False,
              "failures": [], "next_steps": [], "exit_code": 2,
              "exit_meaning": "failed with no edition"}
    failures = report["failures"]

    paste_found, paste_count, paste_path = paste_check(date)
    log(f"paste: {'found ' + str(paste_count) + ' article(s) at ' + paste_path if paste_found else 'no file (optional-only; normal)'}")

    # ---- Main attempt -----------------------------------------------
    stats, gate_review, failed_stage, main_exc = {}, None, "", None
    try:
        if args.inject_collect_failure:
            raise RuntimeError("INJECTED FAILURE (test flag "
                               "--inject-collect-failure): main collector "
                               "returns nothing")
        rc, _ = run_cmd(
            [PY, str(ENGINE_V2 / "run_v2.py"), "--date", date]
            + ([] if args.reuse_articles else ["--fresh"])
            + ["--collect-attempts", str(args.collect_attempts)],
            "main pipeline (run_v2 Steps 1-10)")
        if rc != 0:
            raise RuntimeError(f"run_v2.py exited {rc}")
        stats = edition_stats(run_dir, date)
        if not stats:
            raise RuntimeError("run_v2.py exited 0 but wrote no "
                               f"edition-{date}.json")
        if args.inject_convert_failure:
            failed_stage = "convert"
            raise RuntimeError("INJECTED FAILURE (test flag "
                               "--inject-convert-failure): converter crash "
                               "after a good edition build")
        ok, failed_stage, gate_review = convert_export_gate(
            date, run_dir, staging, editions_dir, args.learning_modules,
            app_editions_dir)
        if not ok and failed_stage in ("convert", "export"):
            raise RuntimeError(f"main path failed at {failed_stage}")
    except Exception as exc:  # noqa: BLE001 - main failure -> fallback
        main_exc = str(exc)
        failures.append(f"MAIN PATH FAILED: {main_exc}")
        log(f"main path failed: {main_exc}")
        failed_stage = failed_stage or "pipeline"

    counts = {}
    if stats:
        dec = stats.get("decisions", {}) or {}
        vocab = stats.get("vocab", {}) or {}
        ed = stats.get("editorial", {}) or {}
        _coll = stats.get("collected") or 0
        _decided = sum(dec.get(k) or 0
                       for k in ("keep", "maybe", "reject"))
        counts = {"collected": stats.get("collected"),
                  "keep": dec.get("keep"), "maybe": dec.get("maybe"),
                  "reject": dec.get("reject"),
                  # Funnel reconciliation (P0): only cluster mains are
                  # decided; the remainder is clustered duplicates.
                  # keep+maybe+reject+clustered_duplicates == collected.
                  "clustered_duplicates": max(_coll - _decided, 0),
                  "page_items": stats.get("page_items"),
                  "qa": stats.get("qa"), "mcq": stats.get("mcq"),
                  "analytical": stats.get("analytical"),
                  "reasoning": stats.get("reasoning"),
                  "srs_cards": stats.get("srs_cards"),
                  "cross_source": stats.get("cross_source"),
                  "route_health": stats.get("route_health"),
                  "words": vocab.get("words"), "phrases": vocab.get("phrases"),
                  "revision_words": vocab.get("revision_words"),
                  "editorial": ("filled: " + ed.get("headline", "")
                                if ed.get("filled")
                                else "empty (" + ed.get("reason", "") + ")")}
    report["counts"] = counts
    report["staleness"] = staleness(run_dir, date)

    published, published_reason = False, ""
    gate_ok = bool(gate_review) and not gate_review["failed"] \
        and len(gate_review["passed"]) == gate_review["total"] == GATE_TOTAL
    if gate_review is not None:
        report["gate"] = (f"{gate_review['tally']} "
                          f"(engine {gate_review.get('engine') or '?'}; "
                          f"failing: {gate_review['failed'] or 'none'}; "
                          f"longest-correct: {gate_review['longest_detail']})")
    if main_exc is None and gate_ok:
        published, published_reason = try_publish(
            date, run_dir, staging, editions_dir, app_editions_dir,
            tracker_md, args.auto_publish, args.publish)
        if published:
            report["published_flag"] = True
            report["published"] = published_reason
            report["exit_code"] = 0
            report["exit_meaning"] = "published"
        else:
            failures.append(f"NOT PUBLISHED: {published_reason}")
            report["published"] = published_reason
            report["exit_code"] = 1
            report["exit_meaning"] = ("stopped at the human gate "
                                      "(18/18, awaiting approval)")
            report["next_steps"].append(published_reason)
        report["gate"] += "; published" if published else "; not published"
        write_run_report(run_dir, date, report)
        print("\n".join(write_run_report(run_dir, date, report)[1:12]))
        return report["exit_code"]

    # ---- Fallback -----------------------------------------------------
    # Main path failed (crash / convert / export / gate < 18/18).
    if main_exc is None and gate_review is not None and not gate_ok:
        failures.append(
            f"MAIN PATH GATE {gate_review['tally']} "
            f"(failing checks: {gate_review['failed']}) -- fallback "
            f"attempted instead of publishing nothing")
    if args.no_fallback:
        failures.append("fallback disabled (--no-fallback); stopping")
        report["fallback"] = "disabled by --no-fallback"
        report["published"] = ("not published -- main path failed and "
                               "fallback was disabled")
        report["exit_code"] = 1 if stats else 2
        report["exit_meaning"] = ("stopped at the human gate"
                                  if stats else "failed with no edition")
        if not stats:
            report["next_steps"].append(
                "No edition exists for this date. Operator step needed: "
                "paste today's articles (engine-v1/paste/) and run the "
                "v1 prompt path (summarise_exam.py --prompt -> Claude "
                "pack -> --import-pack -> publish.py).")
        write_run_report(run_dir, date, report)
        return report["exit_code"]

    # Standard-shape retry (2026-12-19 expansion safety): if the
    # expanded edition (target > 15) failed at convert/export/gate,
    # rebuild the pre-expansion 15-story edition from the SAME
    # collected articles (bodies cache makes this minutes, not a
    # re-collect) and gate that. A standard quality edition beats
    # nothing; the expanded failure stays on record above.
    _target_env = os.environ.get("NIRJAS_STORY_TARGET", "30")
    try:
        _target_n = int(_target_env)
    except ValueError:
        _target_n = 30
    if _target_n > 15 and (run_dir / f"articles-{date}.json").exists():
        log("expanded edition failed; retrying standard 15-story "
            "shape from cached articles")
        failures.append(
            "EXPANDED EDITION FAILED -- standard 15-story retry "
            "attempted from cached articles")
        # Standard retry also reverts P1 selection to incumbent
        # (ADR-0004): a P1-path failure must never miss an edition.
        # ADR-0008: fallback also disables authority/density/power
        # feeder (exact incumbent); dedupe quarantine stays ON in
        # every tier — conflicting tolls must never publish.
        # ADR-0006 promotions also revert in fallback: the retry
        # is the exact incumbent edition, every promoted fix off.
        _std_env = {"NIRJAS_STORY_TARGET": "15",
                    "NIRJAS_P1_SELECTION": "0",
                    "NIRJAS_AUTHORITY_WEIGHT": "0",
                    "NIRJAS_DENSITY_PENALTY": "0",
                    "NIRJAS_POWER_WORDS": "0",
                    "NIRJAS_VOCAB_EXAMPLE_RANK": "0",
                    "NIRJAS_VOCAB_PREREQ_ORDER": "0",
                    "NIRJAS_VOCAB_PHRASE_GUARD": "0",
                    "NIRJAS_VOCAB_REVISION_SPACED": "0",
                    "NIRJAS_QQ_DISTRACTOR_DEDUP": "0",
                    "NIRJAS_QQ_DIGIT_SCRIPT": "0",
                    # ADR-0009: fallback = exact incumbent shape;
                    # duplicate-section gate advisory, never blocks
                    # a recovery edition.
                    "NIRJAS_DEDUPE_SECTIONS": "0",
                    "NIRJAS_DUP_GATE": "advisory"}
        try:
            rc, _ = run_cmd(
                [PY, str(ENGINE_V2 / "run_v2.py"), "--date", date],
                "standard retry pipeline (run_v2, target 15)",
                env_extra=_std_env)
            if rc != 0:
                raise RuntimeError(f"standard retry run_v2 exited {rc}")
            ok, stage_std, gate_std = convert_export_gate(
                date, run_dir, staging, editions_dir,
                args.learning_modules, app_editions_dir,
                env_extra=_std_env)
            if ok:
                stats = edition_stats(run_dir, date)
                published, published_reason = try_publish(
                    date, run_dir, staging, editions_dir,
                    app_editions_dir, tracker_md, args.auto_publish,
                    args.publish,
                    fallback_note=(
                        "Standard 15-story edition: the expanded "
                        "edition failed convert/gate and was retried "
                        "at the pre-expansion shape from the same "
                        "collected articles."))
                report["fallback"] = (
                    "standard 15-story retry after expanded failure")
                report["published_flag"] = published
                report["published"] = (
                    published_reason if published
                    else f"not published -- {published_reason}")
                report["gate"] = (
                    f"{gate_std['tally']} (standard retry); "
                    + ("published" if published else "not published"))
                report["exit_code"] = 0 if published else 1
                report["exit_meaning"] = (
                    "published (standard retry)"
                    if published else
                    "stopped at the human gate (standard retry "
                    "18/18, awaiting approval)")
                write_run_report(run_dir, date, report)
                return report["exit_code"]
            failures.append(
                f"STANDARD RETRY GATE FAILED: "
                f"{gate_std['tally'] if gate_std else stage_std} "
                f"(failing: {(gate_std or {}).get('failed')})")
        except Exception as exc:  # noqa: BLE001 - fall through to tiers
            failures.append(f"STANDARD RETRY FAILED: {exc}")
            log(f"standard retry failed: {exc}")

    fb_reason = (main_exc or
                 f"main path gate {gate_review['tally'] if gate_review else '?'} "
                 f"(failing: {(gate_review or {}).get('failed')})")
    fb_dir = RUNS_DIR / f"{date}-fallback"
    fb_staging = fb_dir / "app-format"
    fb_note = f"FALLBACK edition: {fb_reason}"
    # Tier 1: convert/export crash with a good surviving edition --
    # recover by re-running convert+export from the artefacts.
    recovered = False
    if (failed_stage in ("convert", "export") and main_exc
            and (run_dir / f"edition-{date}.json").exists()):
        log("fallback tier 1: re-running convert+export from surviving "
            "artefacts")
        # Tier-1 recovery re-convert: newest convert fixes off, so
        # a convert crash they caused cannot repeat here.
        ok, stage2, gate2 = convert_export_gate(
            date, run_dir, staging, editions_dir, args.learning_modules,
            app_editions_dir,
            env_extra={"NIRJAS_QQ_DISTRACTOR_DEDUP": "0",
                       "NIRJAS_QQ_DIGIT_SCRIPT": "0",
                       "NIRJAS_VOCAB_EXAMPLE_RANK": "0",
                       "NIRJAS_DEDUPE_SECTIONS": "0",
                       "NIRJAS_DUP_GATE": "advisory"})
        if ok:
            recovered = True
            gate_review = gate2
            report["fallback"] = ("tier 1 recovery: convert/export "
                                  "re-run from surviving artefacts after "
                                  f"main {failed_stage} failure")
            failures.append(f"RECOVERED via tier 1 re-convert "
                            f"(main {failed_stage} failure)")
    if recovered:
        published, published_reason = try_publish(
            date, run_dir, staging, editions_dir, app_editions_dir,
            tracker_md, args.auto_publish, args.publish,
            fallback_note="Recovered via tier-1 re-convert after a main "
                          "convert/export failure; edition built by the "
                          "main v2 path.")
        report["published_flag"] = published
        report["published"] = published_reason if published \
            else f"not published -- {published_reason}"
        report["exit_code"] = 0 if published else 1
        report["exit_meaning"] = ("published (tier-1 recovery)"
                                  if published else
                                  "stopped at the human gate "
                                  "(18/18 after recovery, awaiting approval)")
        if published:
            report["gate"] = (f"{gate_review['tally']} (after tier-1 "
                              f"recovery); published")
        write_run_report(run_dir, date, report)
        return report["exit_code"]

    # Tier 2: v1-collector rebuild through the same Steps 2-10.
    log(f"fallback tier 2: v1-collector rebuild ({fb_reason})")
    report["fallback"] = f"attempted: {fb_reason}"
    report["engine_path"] = "main (v2) FAILED; fallback (nirjas-fallback)"
    try:
        rc, _ = run_cmd(
            [PY, str(ENGINE_V2 / "nirjas_fallback.py"), "--date", date,
             "--reason", fb_reason, "--out", str(fb_dir)],
            "fallback (v1 collector + v2 Steps 2-10)",
            env_extra={"NIRJAS_P1_SELECTION": "0",
                       "NIRJAS_AUTHORITY_WEIGHT": "0",
                       "NIRJAS_DENSITY_PENALTY": "0",
                       "NIRJAS_POWER_WORDS": "0",
                       "NIRJAS_VOCAB_EXAMPLE_RANK": "0",
                       "NIRJAS_VOCAB_PREREQ_ORDER": "0",
                       "NIRJAS_VOCAB_PHRASE_GUARD": "0",
                       "NIRJAS_VOCAB_REVISION_SPACED": "0",
                       "NIRJAS_QQ_DISTRACTOR_DEDUP": "0",
                       "NIRJAS_QQ_DIGIT_SCRIPT": "0"})
        if rc != 0:
            raise RuntimeError(f"nirjas_fallback.py exited {rc}")
        fb_stats = edition_stats(fb_dir, date)
        fb_dec = (fb_stats.get("decisions", {}) or {})
        fb_vocab = (fb_stats.get("vocab", {}) or {})
        fb_ed = (fb_stats.get("editorial", {}) or {})
        # Phase 2: when the main path died before producing an
        # edition, the report's count lines would read "?" -- fill
        # them from the fallback edition's own stats (labelled by the
        # Fallback line below), so the report states what actually ran.
        if not report.get("counts"):
            report["counts"] = {
                "collected": fb_stats.get("collected"),
                "keep": fb_dec.get("keep"), "maybe": fb_dec.get("maybe"),
                "reject": fb_dec.get("reject"),
                "page_items": fb_stats.get("page_items"),
                "qa": fb_stats.get("qa"), "mcq": fb_stats.get("mcq"),
                "analytical": fb_stats.get("analytical"),
                "reasoning": fb_stats.get("reasoning"),
                "srs_cards": fb_stats.get("srs_cards"),
                "words": fb_vocab.get("words"),
                "phrases": fb_vocab.get("phrases"),
                "revision_words": fb_vocab.get("revision_words"),
                "editorial": (("filled: " + fb_ed.get("headline", ""))
                              if fb_ed.get("filled") else
                              "empty (" + fb_ed.get("reason", "") + ")")}
        report["fallback"] = (
            f"v1-collector rebuild in runs/{date}-fallback: collected "
            f"{fb_stats.get('collected')} articles, page "
            f"{fb_stats.get('page_items')} items, "
            f"{fb_vocab.get('words')}/{fb_vocab.get('phrases')}/"
            f"{fb_vocab.get('revision_words')} vocab; reason: {fb_reason}")
        ok, failed_stage2, gate2 = convert_export_gate(
            date, fb_dir, fb_staging, editions_dir, args.learning_modules,
            app_editions_dir,
            env_extra={"NIRJAS_VOCAB_EXAMPLE_RANK": "0",
                       "NIRJAS_QQ_DISTRACTOR_DEDUP": "0",
                       "NIRJAS_QQ_DIGIT_SCRIPT": "0"})
        gate_review = gate2
        if ok:
            report["gate"] = (f"fallback {gate2['tally']} "
                              f"(engine {gate2.get('engine') or '?'}; "
                              f"longest-correct: {gate2['longest_detail']})")
            published, published_reason = try_publish(
                date, fb_dir, fb_staging, editions_dir, app_editions_dir,
                tracker_md, args.auto_publish, args.publish,
                fallback_note=fb_note)
            report["published_flag"] = published
            report["published"] = published_reason if published \
                else f"not published -- {published_reason}"
            report["exit_code"] = 0 if published else 1
            report["exit_meaning"] = ("published via explicit fallback"
                                      if published else
                                      "stopped at the human gate (fallback "
                                      "18/18, awaiting approval)")
            write_run_report(fb_dir, date, report)
            write_run_report(run_dir, date, report)
            return report["exit_code"]
        failures.append(
            f"FALLBACK GATE FAILED: {gate2['tally'] if gate2 else 'no gate review -- ' + (failed_stage2 or 'convert/export failed')} "
            f"(failing: {(gate2 or {}).get('failed')})")
        report["gate"] = (f"main failed; fallback "
                          f"{(gate2 or {}).get('tally', 'no gate review')}")
    except Exception as exc:  # noqa: BLE001 - fallback failed too
        failures.append(f"FALLBACK FAILED: {exc}")
        report["fallback"] += f"; fallback itself failed: {exc}"
        log(f"fallback failed: {exc}")

    # Nothing publishable from any path.
    report["published"] = ("not published -- no path produced a "
                           "gate-passing edition")
    report["exit_code"] = 1 if (stats or (fb_dir / f"edition-{date}.json").exists()) else 2
    report["exit_meaning"] = ("stopped at the human gate (edition exists "
                              "but below 18/18)"
                              if report["exit_code"] == 1
                              else "failed with no edition")
    report["next_steps"].append(
        "Operator step needed: paste today's articles "
        "(engine-v1/paste/paste-<date>.md) and run the v1 prompt path "
        "(summarise_exam.py --prompt -> Claude pack -> --import-pack "
        "-> publish.py), or fix the failing stage and re-run nirjas-run.py.")
    write_run_report(run_dir, date, report)
    return report["exit_code"]


def main(argv=None):
    """Daily run + P1 shadow (fail-open, never affects publish)."""
    rc = _main_impl(argv)
    try:
        argv = list(sys.argv[1:] if argv is None else argv)
        date = argv[argv.index("--date") + 1] if "--date" in argv else ""
        if DATE_RE.match(date or ""):
            sys.path.insert(0, str(HERE / "engine-v2"))
            from p1_shadow import run_shadow
            run_shadow(date)
    except Exception as exc:  # shadow must never break the run
        log(f"p1 shadow skipped: {exc}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
