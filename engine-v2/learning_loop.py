#!/usr/bin/env python3
"""Learning loop (Phase 4 — Module 7, the original design's Learn
module, never built until now).

HONEST CONSTRAINT, stated up front: there is no server and no reader
analytics. The loop therefore does NOT learn from what readers read,
bookmark or get wrong in MCQs — no such data exists, and inventing
reader statistics would be fabrication. What DOES exist, and what
this loop learns from:
  (a) correction records — a wrong edition, a wrong fact, a wrong
      word list, a validator flag — each a labelled training signal
      (what was wrong, where, the fix, the rule it implies);
  (b) the PYQ calibration (topic weights) as the exam-truth anchor
      (already wired into Step 3 by Phase 3; this loop records
      weight changes as corrections, it does not silently edit them);
  (c) the gate's own failure history (each content-gate failure is
      a correction waiting to be filed).

How it works:
  1. INGEST: a correction record in a fixed schema (see
     rules/learning_corrections.json) — what was wrong, where, the
     fix, the rule it implies, the regression test that proves the
     fix. ``learning_loop.py --ingest FILE`` validates the record
     and appends it. A record with no regression test is rejected:
     an unverifiable correction is not a correction, it is a note.
  2. APPLY (durable rule): the fix itself lives in the code the
     record names (``applied_in`` — a file + the change). The loop
     never edits scoring, weights or content on its own: a weight
     change is a proposal in the record until a human applies it
     and names the code. What the loop DOES do durably is keep the
     record, re-verify it every run, and refuse to forget it.
  3. VERIFY: ``verify_all(run_dir)`` runs every seeded correction's
     regression test (each a named test in tests/test_phase4.py)
     and writes learning-loop-<date>.json into the run dir. run_v2
     calls it after the content gate, so every daily edition
     re-proves that past corrections still hold. A correction whose
     test goes red is reported in the run stats and in the proof —
     never silently dropped.

What the loop CANNOT learn yet (documented, not hidden): per-reader
signal — which stories a reader finished, which words they
bookmarked, which MCQs they got wrong. Until the app reports that
(see PROPOSAL below), the loop learns only from corrections, the
PYQ calibration and gate failures. That is the honest scope.

PROPOSAL — what the loop needs from the app to learn more (not
built, not invented data): the app would report, per edition and
per story, anonymised aggregate counts only — stories opened,
stories finished, words bookmarked, MCQ attempts right/wrong per
question id — in a small JSON the engine can read at 07:00 before
the run. No per-user identity, no free text. With that, the loop
could (a) demote topics whose stories are never finished, (b)
promote words readers bookmark into revision, (c) retire MCQ
patterns readers always get wrong for the wrong reason. Until
that feed exists, those three behaviours are OFF and the loop
says so in its report.

Stdlib only.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORRECTIONS_PATH = HERE / "rules" / "learning_corrections.json"
TESTS_DIR = HERE / "tests"

REQUIRED_FIELDS = ("id", "date", "title", "what_was_wrong", "where",
                   "fix", "rule_implied", "regression_test", "status")
RULE_KINDS = ("decider-guard", "topic-weight", "question-pattern",
              "word-enrichment", "gate", "regression-test",
              "vocab-supply", "other")


def load_corrections(path=CORRECTIONS_PATH):
    """Correction records (list). Missing file -> []."""
    p = Path(path)
    if not p.exists():
        return []
    doc = json.loads(p.read_text(encoding="utf-8"))
    if isinstance(doc, dict):
        return doc.get("corrections", []) or []
    return doc or []


def validate_record(rec):
    """Schema problems for one correction record ([] = valid)."""
    problems = []
    if not isinstance(rec, dict):
        return ["record is not an object"]
    for f in REQUIRED_FIELDS:
        if not (rec.get(f) or "").strip() if isinstance(rec.get(f), str) \
                else rec.get(f) is None:
            problems.append("missing/empty field: %s" % f)
    rule = rec.get("rule_implied") or {}
    if isinstance(rule, dict):
        if rule.get("kind") not in RULE_KINDS:
            problems.append("rule_implied.kind must be one of %s "
                            "(got %r)" % (sorted(RULE_KINDS),
                                         rule.get("kind")))
        if not (rule.get("rule") or "").strip():
            problems.append("rule_implied.rule is empty")
    else:
        problems.append("rule_implied must be an object")
    rt = rec.get("regression_test") or {}
    if isinstance(rt, dict):
        if not (rt.get("file") or "").strip():
            problems.append("regression_test.file is empty")
        if not (rt.get("name") or "").strip():
            problems.append("regression_test.name is empty")
    else:
        problems.append("regression_test must be an object")
    if rec.get("status") not in ("recorded", "applied", "verified",
                                 "regressed"):
        problems.append("status must be recorded/applied/verified/"
                        "regressed (got %r)" % rec.get("status"))
    return problems


def run_regression(rec, date=""):
    """Run one correction's regression test. Returns (passed, detail).

    The test is a named test in tests/test_phase4.py, run as
    ``python3 tests/test_phase4.py --test <name> [--date <date>]``.
    Exit 0 + the test's PASS line = the correction holds."""
    rt = (rec or {}).get("regression_test") or {}
    test_file = TESTS_DIR / (rt.get("file") or "test_phase4.py")
    name = rt.get("name") or ""
    if not test_file.exists() or not name:
        return False, "regression test %s::%s not found" % (
            test_file.name, name)
    env = dict(__import__("os").environ)
    if date:
        env["NIRJAS_LOOP_DATE"] = date
    try:
        proc = subprocess.run(
            [sys.executable, str(test_file), "--test", name],
            capture_output=True, text=True, timeout=300, env=env,
            cwd=str(HERE))
    except Exception as exc:  # noqa: BLE001 - a test that cannot
        # run is a failed verification, not a pass.
        return False, "regression test could not run: %s" % exc
    out = (proc.stdout or "") + (proc.stderr or "")
    passed = proc.returncode == 0 and ("PASS %s" % name) in out
    return passed, (out.strip().splitlines() or [""])[-1][:300]


def verify_all(run_dir=None, date=""):
    """Re-verify every correction. Returns the summary dict and, when
    ``run_dir`` is given, writes learning-loop-<date>.json there."""
    corrections = load_corrections()
    if run_dir is not None:
        date = date or Path(run_dir).name
    results = []
    for rec in corrections:
        problems = validate_record(rec)
        if problems:
            results.append({"id": rec.get("id", "?"), "passed": False,
                            "detail": "invalid record: "
                                      + "; ".join(problems)})
            continue
        passed, detail = run_regression(rec, date=date)
        results.append({"id": rec.get("id", ""), "passed": passed,
                        "detail": detail,
                        "rule": (rec.get("rule_implied") or {}).get(
                            "rule", "")})
    summary = {
        "date": date,
        "checked": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "failed": [r["id"] for r in results if not r["passed"]],
        "results": results,
        "cannot_learn_yet": (
            "No per-reader data exists (no server, no analytics): "
            "the loop learns from corrections, the PYQ calibration "
            "and gate failures only. Per-reader learning needs the "
            "app to report aggregate open/finish/bookmark/MCQ counts "
            "(see module docstring PROPOSAL) — until then it is OFF."),
    }
    if run_dir is not None:
        out = Path(run_dir) / ("learning-loop-%s.json" % (date or "run"))
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=2)
                       + "\n", encoding="utf-8")
    return summary


def ingest(record_path, path=CORRECTIONS_PATH):
    """Validate + append one correction record from a JSON file."""
    rec = json.loads(Path(record_path).read_text(encoding="utf-8"))
    problems = validate_record(rec)
    if problems:
        return False, problems
    doc = {"corrections": load_corrections(path)}
    if any(c.get("id") == rec.get("id") for c in doc["corrections"]):
        return False, ["a correction with id %r already exists"
                       % rec.get("id")]
    doc["corrections"].append(rec)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
                 encoding="utf-8")
    return True, ["ingested %s" % rec.get("id")]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Nirjas learning loop")
    ap.add_argument("--ingest", default="",
                    help="validate + append a correction record JSON")
    ap.add_argument("--run-dir", default="",
                    help="run dir to verify into (default: verify only)")
    ap.add_argument("--date", default="")
    args = ap.parse_args(argv)
    if args.ingest:
        ok, msgs = ingest(args.ingest)
        for m in msgs:
            print(("OK: " if ok else "FAIL: ") + m)
        return 0 if ok else 1
    summary = verify_all(Path(args.run_dir) if args.run_dir else None,
                         date=args.date)
    print("learning loop: %d/%d corrections re-verified"
          % (summary["passed"], summary["checked"]))
    for r in summary["results"]:
        print("  %s %s: %s" % ("PASS" if r["passed"] else "FAIL",
                               r["id"], r["detail"][:160]))
    if summary["failed"]:
        print("FAILED: " + ", ".join(summary["failed"]))
    return 0 if not summary["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
