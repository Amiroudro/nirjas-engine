#!/usr/bin/env python3
"""bn_sense gate tests (2026-12-19) — python3 tests/test_bn_sense_gate.py

1. Dec 17 garble class is SEVERE (mixed-script + figure template).
2. Hand-repaired canonical Dec 8-18 pass with 0 severe (Dec 18's
   11 learning_module R1 flags are advisory). Read-only on editions/.
3. R1 inside learning_module is advisory; R1 in a BN story field
   is severe; editorial stub is advisory.
4. convert story_quality_problems drops a garbled story (problem
   reported) and keeps a clean one; advisory mode keeps garbled.
5. publish check 12 fails on a staged garbled edition and passes
   bn_sense on a clean staged pair (other checks may fail on the
   synthetic fixture -- only check 12's bn_sense verdict is read).
6. nirjas-run run_cmd accepts env_extra (2026-12-19 crash fix).
"""
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE_V2 = HERE.parent
ROOT = ENGINE_V2.parent
sys.path.insert(0, str(ENGINE_V2))
import bn_sense_gate as g  # noqa: E402

FAILURES = []


def check(cond, label):
    print(("  PASS " if cond else "  FAIL ") + label)
    if not cond:
        FAILURES.append(label)


GARBLE_BN = {
    "headline": "পেট্রোলিয়াম করপোরেশনের খবর",
    "summary": "ডিসেম্বরে বাংলাদেশ Petroleum Corporation ৫,০০০ কোটি "
               "টাকায় দাঁড়িয়েছে।",
    "one_liner": "বাংলাদেশ পেট্রোলিয়াম করপোরেশন নিয়ে খবর প্রকাশিত "
                 "হয়েছে।",
    "why_it_matters": "এই খবরটি অর্থনীতির জন্য গুরুত্বপূর্ণ।",
    "exam_facts": "করপোরেশনটি জ্বালানি খাতে কাজ করে।",
    "detail": "করপোরেশনটি জ্বালানি খাতে কাজ করে।",
    "figures": "৫,০০০ কোটি টাকা।",
    "key_facts": [], "what_happened": [], "recall_cards": [],
}
CLEAN_BN = {
    "headline": "রিজার্ভ বেড়ে ৩২ বিলিয়ন ডলার হয়েছে",
    "summary": "বাংলাদেশ ব্যাংকের বৈদেশিক মুদ্রার রিজার্ভ বেড়ে ৩২ "
               "বিলিয়ন ডলারে দাঁড়িয়েছে। কেন্দ্রীয় ব্যাংক এই তথ্য "
               "প্রকাশ করেছে।",
    "one_liner": "রিজার্ভ বেড়ে ৩২ বিলিয়ন ডলার হয়েছে।",
    "why_it_matters": "রিজার্ভ বাড়লে আমদানি ব্যয় মেটানো সহজ হয়।",
    "exam_facts": "কেন্দ্রীয় ব্যাংকের হিসাবে রিজার্ভ এখন ৩২ বিলিয়ন ডলারে দাঁড়িয়েছে।",
    "detail": "কেন্দ্রীয় ব্যাংকের হিসাবে রিজার্ভ এখন ৩২ বিলিয়ন ডলারে দাঁড়িয়েছে।",
    "figures": "৩২ বিলিয়ন ডলার।",
    "key_facts": [], "what_happened": [], "recall_cards": [],
}

# 1. garble severe, clean passes
r = g.check_bn_story(GARBLE_BN, "CA02")
check(r["severe_count"] >= 2 and not r["passed"],
      f"Dec17-class garble severe ({r['severe_by_rule']})")
r = g.check_bn_story(CLEAN_BN, "CA01")
check(r["severe_count"] == 0 and r["passed"],
      f"clean BN story passes (flags {r['flags_by_rule']})")

# 2. canonical Dec 8-18: 0 severe (read-only)
for d in range(8, 19):
    date = f"2026-12-{d:02d}"
    data = json.loads((ROOT / "editions" / f"data-{date}.json")
                      .read_text(encoding="utf-8"))
    bn = json.loads((ROOT / "editions" / f"bn-{date}.json")
                    .read_text(encoding="utf-8"))
    r = g.check_edition_dicts(data, bn)
    check(r["severe_count"] == 0,
          f"canonical {date}: 0 severe "
          f"({r['advisory_count']} advisory)")

# 3. severity classes
check(g.is_severe({"rule": "R1-mixed-script", "field": "summary"}),
      "R1 in BN summary = severe")
check(not g.is_severe({"rule": "R1-mixed-script",
                       "field": "learning_module/mcq_practice[3]/"
                                "explanation"}),
      "R1 in learning_module = advisory")
check(not g.is_severe({"rule": "R2-editorial-stub",
                       "field": "summary"}),
      "editorial stub = advisory")
check(g.is_severe({"rule": "R2-figure-dariyeche",
                   "field": "learning_module/news_summary/text"}),
      "R2 in learning_module = severe")

# 4. convert per-story loop
import convert_to_app as conv  # noqa: E402

EN = {"id": "CA02", "summary": "Bangladesh Petroleum Corporation "
                              "stood at Tk 5,000 crore in December.",
      "exam_qa": [{}, {}], "key_facts": [{}]}
# BN summary numbers must match EN for the non-bn_sense checks;
# garble summary carries ৫,০০০ so only bn_sense should fire.
probs = conv.story_quality_problems(EN, dict(GARBLE_BN, exam_qa=[{}, {}]))
check(any("bn_sense severe" in p for p in probs),
      f"convert drops garbled story ({probs})")
EN_CLEAN = {"id": "CA01", "summary": "Reserves rose to $32 billion.",
            "exam_qa": [{}, {}], "key_facts": [{}]}
probs = conv.story_quality_problems(
    EN_CLEAN, dict(CLEAN_BN, exam_qa=[{}, {}]))
check(not any("bn_sense" in p for p in probs),
      f"convert keeps clean story (problems {probs})")
os.environ["NIRJAS_BN_SENSE"] = "advisory"
probs = conv.story_quality_problems(EN, dict(GARBLE_BN, exam_qa=[{}, {}]))
check(not any("bn_sense severe" in p for p in probs),
      "advisory mode: convert keeps garbled story (report-only)")
del os.environ["NIRJAS_BN_SENSE"]

# 4b. sentence-level repair: flagged template sentence deleted,
# clean remainder kept, EN parity sentence deleted, key_fact refilled
import copy  # noqa: E402
en_r = {"id": "CA01",
        "summary": "The Bangladesh apparel exports stood at 66%. "
                   "Export earnings stood at $10.15 billion.",
        "exam_qa": [{}, {}],
        "key_facts": [{"label": "What?", "value": "66%",
                       "original": "stood at 66%."}]}
bn_r = {"headline": "পোশাক রপ্তানির খবর",
        "summary": "বাংলাদেশ রপ্তানি ৬৬% হয়েছে। জুলাই-নভেম্বরে "
                   "রপ্তানি আয় ১০.১৫ বিলিয়ন ডলারে দাঁড়িয়েছে।",
        "one_liner": "রপ্তানি আয় ১০.১৫ বিলিয়ন ডলারে দাঁড়িয়েছে।",
        "why_it_matters": "রপ্তানি আয় অর্থনীতির জন্য গুরুত্বপূর্ণ।",
        "exam_facts": "রপ্তানি আয় ১০.১৫ বিলিয়ন ডলারে দাঁড়িয়েছে।",
        "detail": "বাংলাদেশ রপ্তানি ৬৬% হয়েছে। রপ্তানি আয় ১০.১৫ "
                  "বিলিয়ন ডলারে দাঁড়িয়েছে।",
        "figures": "১০.১৫ বিলিয়ন ডলার।",
        "key_facts": [{"label": "বাংলাদেশ রপ্তানি কত?",
                       "value": "৬৬%",
                       "original": "বাংলাদেশ রপ্তানি ৬৬% হয়েছে।"}],
        "what_happened": ["বাংলাদেশ রপ্তানি ৬৬% হয়েছে।"],
        "recall_cards": [], "exam_qa": [{}, {}]}
ok, acts = g.repair_bn_story(
    en_r, bn_r,
    missing_numbers_fn=lambda e, b: conv.bn_summary_numbers_ok(e, b),
    story_id="CA01")
check(ok and g.check_bn_story(bn_r, "CA01")["severe_count"] == 0,
      f"repair: garbled sentence deleted, story clean ({acts})")
check("৬৬%" not in bn_r["summary"] and "66%" not in en_r["summary"],
      "repair: EN parity sentence deleted with BN flagged sentence")
check(1 <= len(bn_r["key_facts"]) <= 4 and bn_r["what_happened"],
      "repair: key_facts/what_happened refilled, not emptied")
check(not conv.story_quality_problems(en_r, bn_r),
      "repair: story passes per-story quality after repair")
# headline garble is unrepairable (drop-and-replace, never rewrite)
bn_h = copy.deepcopy(GARBLE_BN)
bn_h["headline"] = "Cosmos কেন্দ্র ৬৯"
ok, acts = g.repair_bn_story({}, bn_h, story_id="CA15")
check(not ok, f"repair: garbled headline unrepairable ({acts})")

# 5. publish check 12 on staged pairs (scratch, synthetic)
import tempfile  # noqa: E402
import publish_v2  # noqa: E402


def staged_check12(bn_story):
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, staging = Path(tmp) / "run", Path(tmp) / "staging"
        run_dir.mkdir(); staging.mkdir()
        data = {"edition_date": "2026-12-19", "coverage": "x",
                "stories": [{"id": "CA01", "summary": "Reserves rose "
                             "to $32 billion."}],
                "mcqs": []}
        bn = {"edition_date": "2026-12-19", "status": "published",
              "stories": {"CA01": bn_story}, "mcqs": {}}
        (staging / "data-2026-12-19.json").write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8")
        (staging / "bn-2026-12-19.json").write_text(
            json.dumps(bn, ensure_ascii=False), encoding="utf-8")
        checks, _ctx = publish_v2.check_gate(
            "2026-12-19", run_dir, staging,
            editions_dir=Path(tmp) / "editions",
            app_editions_dir=Path(tmp) / "app-editions")
        return next(c for c in checks if c["n"] == 12)


c12 = staged_check12(GARBLE_BN)
check(c12["pass"] is False and "bn_sense SEVERE" in c12["detail"],
      f"gate check 12 FAILS garbled staged edition "
      f"({c12['detail'][:110]}...)")
c12 = staged_check12(CLEAN_BN)
check("bn_sense: 0 severe" in c12["detail"],
      f"gate check 12 bn_sense clean on clean staged pair "
      f"({c12['detail'][:110]}...)")

# 6. nirjas-run run_cmd env_extra regression
spec = importlib.util.spec_from_file_location(
    "nirjas_run", ROOT / "nirjas-run.py")
nr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nr)
rc, out = nr.run_cmd(
    [sys.executable, "-c",
     "import os; print(os.environ.get('NIRJAS_STORY_TARGET'))"],
    "env test", env_extra={"NIRJAS_STORY_TARGET": "15"})
check(rc == 0 and out.strip() == "15",
      f"nirjas-run run_cmd env_extra works (rc={rc}, out={out.strip()!r})")
rc, out = nr.run_cmd([sys.executable, "-c", "print('ok')"], "plain")
check(rc == 0 and out.strip() == "ok", "nirjas-run run_cmd plain works")

print()
if FAILURES:
    print(f"FAIL: {len(FAILURES)} failure(s)")
    sys.exit(1)
print("ALL PASS")
