#!/usr/bin/env python3
"""Versioned engine-to-app contract (Phase 4).

The engine's output format is the app's input. A change on one side
used to break the other late (at the app's build gate). This module
makes the contract explicit and versioned:

  * CONTRACT_VERSION = 1 — the shape the app already reads today
    (the 11 learning-module keys in order, 25 MCQs, 20/10/5 vocab).
    It is stamped on every converted edition (data-<date>.json,
    "contract_version") and on the run edition file
    (edition-<date>.json). A converted edition that breaks the
    contract FAILS the publish gate (check 15 runs this validator;
    the breaking field is named in the failure detail) — never
    silently.
  * Versioning rules (see engine-v2/CONTRACT.md): a BREAKING change
    (a field removed / renamed / retyped, the 11 module keys
    reordered, the MCQ count changed) bumps CONTRACT_VERSION and
    must ship with an app update. An ADDITIVE change (a new
    OPTIONAL top-level key, e.g. "bank2026") does NOT bump the
    version — old app builds ignore unknown keys — but it must be
    documented in CONTRACT.md the day it ships.
  * Any shape change the engine NEEDS but the app does not read yet
    is a PROPOSAL in CONTRACT.md, not a shipped change.

validate_contract(data, bn=None) returns a list of problems, each
naming the breaking field ("contract_version missing",
"stories[3].learning_module keys out of order: ..."). [] = the
edition honours the contract. It checks SHAPE only — content
(facts against sources) is the content gate's job (check 16).

Stdlib only.
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTRACT_VERSION = 1
RENOVATION_FORMAT = "learning-module-v2"

# The 11 learning-module keys, IN ORDER (the app renders them in
# this order; reordering them is a breaking change).
MODULE_KEYS = ("hero", "news_summary", "verified_facts", "topic_gk",
               "institutions", "extra_knowledge", "mcq_practice",
               "written_prep", "vocabulary", "revision", "deep_prep")

REQUIRED_TOP = ("edition_date", "edition_day", "coverage", "status",
                "counts", "stories", "words", "revision_words",
                "phrases", "mcqs", "sources")
REQUIRED_STORY = ("id", "headline", "category", "image_url",
                  "event_date", "article_date", "summary",
                  "why_it_matters", "exam_facts", "exam_relevance",
                  "key_people", "figures", "sources", "one_liner",
                  "key_facts", "what_happened", "exam_qa",
                  "recall_cards", "keywords", "detail")
REQUIRED_MCQ = ("no", "section", "question", "options", "correct",
                "explanation")
COUNT_FIELDS = ("stories", "words", "phrases", "mcqs", "revision_words")


def _is_url_or_empty(v):
    return isinstance(v, str) and (
        v == "" or v.startswith(("http://", "https://")))


def validate_contract(data, bn=None):
    """Problems (list of strings, each naming the breaking field)
    with the converted edition ``data`` (and its BN overlay ``bn``
    when given). [] = contract honoured."""
    problems = []
    if not isinstance(data, dict):
        return ["edition data is not an object"]
    if data.get("__load_error__"):
        return ["edition data unreadable: %s" % data["__load_error__"]]
    # --- version ------------------------------------------------------
    if "contract_version" not in data:
        problems.append(
            "contract_version missing (this edition predates the "
            "versioned contract — stamp CONTRACT_VERSION on convert)")
    elif data.get("contract_version") != CONTRACT_VERSION:
        problems.append(
            "contract_version is %r, the app reads %r — a breaking "
            "shape change shipped without a version bump"
            % (data.get("contract_version"), CONTRACT_VERSION))
    # --- top-level shape ----------------------------------------------
    for k in REQUIRED_TOP:
        if k not in data:
            problems.append("top-level field %r missing" % k)
    counts = data.get("counts") or {}
    if isinstance(counts, dict):
        for f in COUNT_FIELDS:
            want = counts.get(f)
            got = len(data.get(f, [])) if isinstance(
                data.get(f), list) else None
            if isinstance(want, int) and got is not None and want != got:
                problems.append(
                    "counts.%s is %d but %s has %d entries"
                    % (f, want, f, got))
    # --- stories --------------------------------------------------------
    stories = data.get("stories")
    if not isinstance(stories, list) or not stories:
        problems.append("stories is not a non-empty list")
        stories = []
    for i, s in enumerate(stories):
        if not isinstance(s, dict):
            problems.append("stories[%d] is not an object" % i)
            continue
        sid = s.get("id", "stories[%d]" % i)
        for k in REQUIRED_STORY:
            if k not in s:
                problems.append("%s: story field %r missing" % (sid, k))
        if "image_url" in s and not _is_url_or_empty(s.get("image_url")):
            problems.append(
                "%s: image_url %r is not '' or an http(s) URL"
                % (sid, str(s.get("image_url"))[:80]))
        lm = s.get("learning_module")
        if data.get("renovation_format") == RENOVATION_FORMAT:
            if not isinstance(lm, dict):
                problems.append(
                    "%s: learning_module missing (renovation_format "
                    "declares learning-module-v2)" % sid)
            else:
                keys = list(lm.keys())
                if keys != list(MODULE_KEYS):
                    problems.append(
                        "%s: learning_module keys out of order or "
                        "changed: %s (want %s)"
                        % (sid, keys, list(MODULE_KEYS)))
    # --- MCQs -----------------------------------------------------------
    mcqs = data.get("mcqs")
    if not isinstance(mcqs, list):
        problems.append("mcqs is not a list")
    else:
        if len(mcqs) != 25:
            problems.append("mcqs has %d entries, the app reads "
                            "exactly 25" % len(mcqs))
        for i, m in enumerate(mcqs):
            if not isinstance(m, dict):
                problems.append("mcqs[%d] is not an object" % i)
                continue
            mid = "mcqs[%d]" % i
            for k in REQUIRED_MCQ:
                if k not in m:
                    problems.append("%s: MCQ field %r missing" % (mid, k))
            opts = m.get("options")
            if isinstance(opts, dict):
                if set(opts) != {"A", "B", "C", "D"}:
                    problems.append(
                        "%s: options keys are %s (want A/B/C/D)"
                        % (mid, sorted(opts)))
                if m.get("correct") not in opts:
                    problems.append(
                        "%s: correct %r is not one of its options"
                        % (mid, m.get("correct")))
            elif "options" in m:
                problems.append("%s: options is not an object" % mid)
    # --- Bank 2026 (additive, optional) ---------------------------------
    bank = data.get("bank2026")
    if bank is not None:
        if not isinstance(bank, dict):
            problems.append("bank2026 is not an object")
        else:
            for group in ("analytical_skill", "banking_knowledge"):
                for j, q in enumerate(bank.get(group, []) or []):
                    qid = "bank2026.%s[%d]" % (group, j)
                    if not isinstance(q, dict):
                        problems.append("%s is not an object" % qid)
                        continue
                    for k in ("id", "stem", "options", "key", "kind"):
                        if k not in q:
                            problems.append(
                                "%s: field %r missing" % (qid, k))
    # --- BN overlay -------------------------------------------------------
    if bn is not None:
        if not isinstance(bn, dict):
            problems.append("BN overlay is not an object")
        else:
            if bn.get("edition_date") != data.get("edition_date"):
                problems.append(
                    "bn.edition_date %r != data.edition_date %r"
                    % (bn.get("edition_date"), data.get("edition_date")))
            if bn.get("english_fallback_allowed") is not False:
                problems.append(
                    "bn.english_fallback_allowed is not False")
            bn_stories = bn.get("stories") or {}
            if isinstance(bn_stories, dict):
                data_ids = {s.get("id") for s in stories
                            if isinstance(s, dict)}
                if set(bn_stories) != data_ids:
                    problems.append(
                        "bn.stories ids %s != data stories ids %s"
                        % (sorted(bn_stories), sorted(data_ids)))
            bn_mcqs = bn.get("mcqs") or {}
            if isinstance(bn_mcqs, dict) and isinstance(mcqs, list):
                if set(bn_mcqs) != {str(m.get("no")) for m in mcqs
                                    if isinstance(m, dict)}:
                    problems.append(
                        "bn.mcqs keys do not cover MCQ numbers 1-25")
    return problems


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="Validate a converted edition against the "
                    "versioned engine-app contract")
    ap.add_argument("data", help="data-<date>.json (staging or live)")
    ap.add_argument("--bn", default="", help="bn-<date>.json")
    args = ap.parse_args(argv)
    data = load_json(args.data)
    bn = load_json(args.bn) if args.bn else None
    problems = validate_contract(data, bn)
    if not problems:
        print("contract OK: version %d, %d stories, %d MCQs"
              % (CONTRACT_VERSION, len(data.get("stories", [])),
                 len(data.get("mcqs", []))))
        return 0
    print("contract FAILED (%d problems):" % len(problems))
    for p in problems:
        print("  - " + p)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
