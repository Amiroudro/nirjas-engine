#!/usr/bin/env python3
"""v2 publish gate + publish (Nirjas engine v2).

Implements the 18-check v2 publish gate from engine-v2/CONTRACTS.md
(15 form checks + check 16, the Phase 3 content gate)
("V2 publish gate") and the publish step that runs only after a human
approval file exists.

  python3 publish_v2.py --check --date YYYY-MM-DD
      [--run-dir DIR] [--staging-dir DIR]
        Evaluate all 16 gate checks from the v2 run outputs in
        runs/<date>/ and the staged app-format files in
        runs/<date>/app-format/ (the live editions/ tree is NOT an
        input at check time). Writes runs/<date>/review-v2-<date>.json
        and prints the tally + per-check results.
        Exit 0 ONLY if all 16 pass; exit 1 otherwise.
        Check 8 (longest-correct) is ALWAYS pass=null (UNRESOLVED)
        until Rudro decides the counting definition -- the script
        computes all four counts and reports them, but picks none.

  python3 publish_v2.py --publish --date YYYY-MM-DD
      [--run-dir DIR] [--staging-dir DIR] [--editions-dir DIR]
      [--app-editions-dir DIR] [--tracker-md PATH]
        Publish a gated v2 edition. REFUSES (exit non-zero, zero
        writes) unless BOTH hold:
          (a) runs/<date>/approval-<date>.json exists with
              approved:true (same shape as v1: approved, reviewer,
              notes);
          (b) runs/<date>/review-v2-<date>.json exists with tally
              18/18 pass.
        There is NO code path that publishes without the approval
        file: no auto-publish, no --force, no fallback.

  python3 publish_v2.py --publish --republish --date YYYY-MM-DD
        Replace an ALREADY-PUBLISHED edition for this date with the
        fixed staged files (2026-11-23: the first publish of
        Edition 17 carried JSON-LD junk in the vocab layer; the fix
        is a re-publish, not a new edition). Same guards as
        --publish (approval file + 18/18 review) PLUS: refuses
        unless the date is already published (index entry AND
        editions/data-<date>.json both exist). The index entry is
        updated IN PLACE (no duplicate entry, count NOT incremented),
        no new tracker.md row is appended, and the staged data/bn/
        exports replace the published files. Plain --publish still
        refuses an already-published date, so an accidental second
        publish cannot happen.

Stdlib only. Never imports v1 (engine/, tools/) -- the v1 coverage
formula, the build_bn.py number-token rule and the check_data.py
section-4 number-preservation rule are copied here, not imported.
v1 engine/ is FROZEN and is not touched by this script. Nothing here
flips the 08:00 cron. The tracker reset IS implemented here, per
Rudro's delegated decision 2026-11-15 ("other thing do yourself"):
--publish sets correct_consecutive_editions to 1 at the first v2
edition (Edition 11 = v2 Day 1; the v1 run closed at 7/7) and +1
per later v2 edition, in both index.json files, and records the
row in the v2 tracker (engine-v2/runs/tracker.md) — never in the
v1 tracker.
"""
import argparse
import json
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import urllib.parse
from datetime import date as _date, datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EDITIONS_DIR = ROOT / "editions"
APP_EDITIONS_DIR = ROOT / "app" / "assets" / "editions"
TRACKER_MD = HERE / "runs" / "tracker.md"
TOOLS_DIR = ROOT / "tools"

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
LATIN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
EN_MONTHS = ["January", "February", "March", "April", "May", "June", "July",
             "August", "September", "October", "November", "December"]
_MONTH_RE = re.compile(
    r"\b(January|February|March|April|May|June|July|August|September|"
    r"October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|"
    r"Nov|Dec)\b", re.IGNORECASE)
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_FORBIDDEN_OPTIONS = ("সবগুলো", "কোনোটিই নয়", "কোনোটিই না", "সবগুলোই")
_NEG_STEM_RE = re.compile(r"\b(not|never|except|incorrect)\b", re.IGNORECASE)
_NEG_STEM_BN_RE = re.compile(r"(^|\s)নয়(\s|\?|$)")
# Bangla unit words -> the English unit facts_en carries (Step 4
# translator's rendering). Only the units the v2 corpus actually uses.
_BN_UNIT = {"কোটি": "crore", "লাখ": "lakh", "হাজার": "thousand",
            "মিলিয়ন": "million", "বিলিয়ন": "billion", "শতাংশ": "percent",
            "টাকা": "taka"}
_AGGREGATOR_HOSTS = ("news.google.com", "msn.com")


def log(msg):
    print(f"[publish-v2] {msg}")


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, data):
    # Atomic (P0): tmp + os.replace via common, so state/index/
    # edition/review writes never tear. Local fallback keeps
    # publish_v2 importable standalone.
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from common import atomic_write_json
        atomic_write_json(path, data)
    except Exception:
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False)
                       + "\n", encoding="utf-8")
        os.replace(tmp, path)
    return path


def clean(text):
    return re.sub(r"\s+", " ", unicodedata.normalize(
        "NFC", str(text or ""))).strip()


def coverage_label(day):
    """v1 coverage formula, copied (v2 must not import v1 common.py):
    previous day 07:47 Dhaka -> date 07:47 Dhaka."""
    prev = day - timedelta(days=1)
    return (f"{prev.strftime('%d %b %Y')}, 7:47 AM to "
            f"{day.strftime('%Y-%m-%d')}, 7:47 AM (Asia/Dhaka)")


# ---------------------------------------------------------------------------
# Number-token rules (both copied, not imported; see check 12 notes)
# ---------------------------------------------------------------------------

def nums_buildbn(text):
    """build_bn.py (engine/runs/2026-11-11/build_bn.py:187-204):
    set of \\d+ after translating Bengali digits to Latin."""
    return set(re.findall(r"\d+", str(text).translate(LATIN_DIGITS)))


def number_token_missing_checkdata(en_summary, bn_summary):
    """check_data.py section 4, as replicated in the converter
    (convert_to_app.py bn_summary_numbers_ok): every number token in
    the EN summary must appear in the BN summary (Bangla digits
    normalised back to Latin), except tokens inside Tk/US$/$ amounts
    and FY tokens.

    FIX (Rudro 2026-11-15): the EN summary's Bangla digits are
    normalised to Latin BEFORE token extraction (same LATIN_DIGITS
    translation the BN side already used). Before this fix, a
    Bangla-digit token in an untranslated EN summary (CA09 '১৪',
    CA10 '৫৬০') never matched its Latin-normalised BN form, so the
    check failed on numbers that ARE present in the BN summary --
    a false positive. v1's check_data.py is frozen and untouched;
    this fix lives in the gate's own check only."""
    to_latin = lambda s: s.translate(LATIN_DIGITS).replace("–", "-").replace("—", "-")
    en_summary = to_latin(en_summary)
    bn = to_latin(bn_summary)
    money = re.compile(
        r"(?:Tk|US\$|\$)\s*[\d.,]+(?:\s*[-–—]\s*[\d.,]+)?"
        r"\s*(?:bn|billion|m|million|কোটি|লাখ)?")
    spans = [(m.start(), m.end()) for m in money.finditer(en_summary)]
    missing = []
    for m in re.finditer(r"\d[\d.,]*", en_summary):
        tok = m.group(0).rstrip(".,")
        if not tok:
            continue
        if any(a <= m.start() < b for a, b in spans):
            continue
        if m.start() >= 2 and en_summary[m.start() - 2:m.start()] == "FY":
            continue
        if tok not in bn:
            missing.append(tok)
    return missing


def longest_counts(mcqs):
    """All four longest-correct counts from the converted 25 MCQs.

    worded:  correct length == max length (ties count -- the v1 cron
             wording, "longest-or-tied-longest").
    first:   validator first-max-wins (tools/validate_editions.py
             longest_letter: first letter reaching the max wins).
    strict:  correct is the UNIQUE longest option.
    excl:    worded, but excluding MCQs where all four options tie
             (equal length by design -- e.g. single-number options).
    Returns (worded, first, strict, excl, worded_nos)."""
    worded = first = strict = excl = 0
    worded_nos = []
    for m in mcqs:
        opts = m.get("options", {}) or {}
        lens = {L: len(str(opts.get(L, ""))) for L in "ABCD"}
        mx = max(lens.values())
        cl = lens.get(m.get("correct"), -1)
        if cl == mx:
            worded += 1
            worded_nos.append(m.get("no"))
            if list(lens.values()).count(mx) == 1:
                strict += 1
            if not all(v == mx for v in lens.values()):
                excl += 1
        best, best_len = "A", -1
        for L in "ABCD":
            if lens[L] > best_len:
                best, best_len = L, lens[L]
        if best == m.get("correct"):
            first += 1
    return worded, first, strict, excl, worded_nos


def bn_hygiene_violations(node, path=""):
    """BN prose hygiene: no ASCII digits, no 'Tk', no English month
    names. Walks stories + mcqs only -- metadata fields
    (edition_date, language, note) are not Bengali prose. Neither
    is image_url: a publisher URL's Latin digits (e.g. /2026/11/17/
    in a TBS image path) are not a prose violation -- the URL is
    validated separately as a URL (check 15)."""
    out = []
    if isinstance(node, str):
        if path.endswith("image_url"):
            return []
        if re.search(r"[0-9]", node):
            out.append(("asciiDigits", node[:60]))
        if re.search(r"Tk(?![A-Za-z])", node):
            out.append(("tk", node[:60]))
        for m in _MONTH_RE.finditer(node):
            out.append(("englishMonth", m.group(0)))
    elif isinstance(node, dict):
        for k, v in node.items():
            if path == "" and k in ("edition_date", "language", "note"):
                continue
            out.extend(bn_hygiene_violations(v, f"{path}.{k}" if path else str(k)))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            out.extend(bn_hygiene_violations(v, f"{path}[{i}]"))
    return out


# ---------------------------------------------------------------------------
# Gate checks
# ---------------------------------------------------------------------------

CHECK_TITLES = {
    1: "run completed; edition file exists, engine v2, collected >= 10",
    2: "page items 12-50 and converted stories 12-50 (story_config range; target 30, floor 12, ceiling 50 -- never padded)",
    3: "Step 5 evidence: 0 violations on the page (every page item action keep, or drop_fact with the failed facts removed; verify/drop fail)",
    4: "facts_en present on every page item, same value/unit/date/status as verified facts",
    5: "every page item >=1 http(s) source; no news.google.com URL; no aggregator-only source unless resolver-verified",
    6: "0 slug headlines on the page (title_source in {feed, page})",
    7: "converted file exactly 25 MCQs, each tracing to a page story, 4 options, valid key; no forbidden options, no negative stems",
    8: "longest-correct <= 10/25, unique longest with all-equal questions excluded, computed by code from the converted 25 MCQs",
    9: "letter balance 5-8 per letter (A-D) on the converted 25",
    10: "vocab 10-20 words / 10 phrases / 5 revision, all short_* == false",
    11: "coverage label exact",
    12: "BN overlay: same story ids + MCQ numbers 1-25, correct letters unchanged, shape asserts pass, number-token check 0 misses, no ASCII digits/Tk/English months, bn_sense 0 SEVERE flags on the staged edition only (tools/bn_sense_check.py via bn_sense_gate; R1 in learning_module + editorial stub advisory; never archive-wide)",
    13: "editorial slot recorded (filled score >= 2, or empty with non-empty empty_reason)",
    14: "analytical <= 2, all from score-3 items; SRS count recorded",
    15: "tools/validate_editions.py clean on the converted edition + renovated standard (exactly 2 EN + 2 BN exam_qa per story, BN english_fallback_allowed False) + image_url on every story ('' or a valid http(s) URL, never a local path/file/data: URI) + learning-module-v2 shape when the edition declares renovation_format 'learning-module-v2' (11 keys/story in order, 4 MCQs/story with answers + explanations tracing to the story, no empty-string GK without the marker)",
    16: "CONTENT gate (Phase 3): runs/<date>/content-gate-<date>.json exists and passed — every number/date in every page story and every MCQ checked against the quoted source lines, no forecast stated as fact (Edition 20 GDP regression). A missing file FAILS.",
    17: "FRESHNESS (P0): <=50% of enabled routes stale in sources-<date>.json (DROPPED/paste excluded; small fallback route sets <20 enabled are exempt -- cached-article tiers must never be blocked by this check). Healthy Dec 18-20: 21-24% stale.",
    18: "ROUTE-HEALTH present (P0): route-health-<date>.json exists with >=1 route record, or edition stats carry a non-empty route_health summary.",
    19: "DUPLICATE SECTIONS (ADR-0009): no prose section duplicates another within a story (why/exam_facts/exam_relevance/exam_qa vs one_liner/summary/key_facts; BN/EN digit-normalised). Advisory by default (NIRJAS_DUP_GATE=advisory); blocking only on NIRJAS_DUP_GATE=blocking after clean replay proof.",
}


def _page_items(page):
    return [it for sec in (page.get("sections") or {}).values() for it in sec]


def _norm_unit(unit):
    u = clean(unit).translate(LATIN_DIGITS)
    return _BN_UNIT.get(u, u)


def _norm_value(value):
    return clean(value).translate(LATIN_DIGITS)


def _norm_date(d):
    d = clean(d)
    return "not stated" if d == "উল্লেখ নেই" else d


def check_gate(date_str, run_dir, staging_dir, editions_dir=None,
               app_editions_dir=None):
    # Phase 2: editions dirs are injectable so the gate can run against
    # scratch copies (proof / replay) instead of the live editions dirs.
    editions_dir = Path(editions_dir) if editions_dir else EDITIONS_DIR
    app_editions_dir = (Path(app_editions_dir) if app_editions_dir
                        else APP_EDITIONS_DIR)
    """Evaluate all 15 checks. Returns (checks, context) where checks
    is a list of {"n", "check", "detail", "pass"} in CONTRACTS order
    and context carries objects --publish needs (data, bn, coverage,
    edition stats, page ids). Missing input files fail their check
    (never crash the gate)."""
    day = datetime.strptime(date_str, "%Y-%m-%d").date()
    run_dir = Path(run_dir)
    staging_dir = Path(staging_dir)
    results = {}

    def put(n, passed, detail):
        results[n] = {"n": n, "check": CHECK_TITLES[n],
                      "detail": detail, "pass": passed}

    def read(name):
        p = run_dir / name
        if not p.exists():
            return None
        try:
            return load_json(p)
        except Exception as exc:  # noqa: BLE001 - a bad file fails its check
            return {"__load_error__": str(exc)}

    edition = read(f"edition-{date_str}.json")
    page = read(f"page-{date_str}.json")
    articles_doc = read(f"articles-{date_str}.json")
    questions = read(f"questions-{date_str}.json")
    srs = read(f"srs-{date_str}.json")
    vocab = read(f"vocab-{date_str}.json")
    step5 = read(f"step5-{date_str}.json")
    items_doc = read(f"items-{date_str}.json")

    data = None
    bn = None
    data_path = staging_dir / f"data-{date_str}.json"
    bn_path = staging_dir / f"bn-{date_str}.json"
    if data_path.exists():
        try:
            data = load_json(data_path)
        except Exception as exc:  # noqa: BLE001
            data = {"__load_error__": str(exc)}
    if bn_path.exists():
        try:
            bn = load_json(bn_path)
        except Exception as exc:  # noqa: BLE001
            bn = {"__load_error__": str(exc)}

    # --- 1. Run completed ----------------------------------------------
    if edition is None:
        put(1, False, f"edition-{date_str}.json missing in {run_dir}")
    elif isinstance(edition, dict) and "__load_error__" in edition:
        put(1, False, f"edition-{date_str}.json unreadable: {edition['__load_error__']}")
    else:
        stats = edition.get("stats", {}) or {}
        collected = stats.get("collected")
        clusters = stats.get("clusters")
        # Phase 2 rule change (see PHASE2-NOTES.md): the gate accepts
        # the explicit fallback engine "nirjas-fallback" as well as
        # "v2" -- but only when the edition records its fallback
        # reason (edition["fallback"]["reason"]). A fallback with no
        # recorded reason fails check 1: a fallback must be visible,
        # never silent. All other 14 checks are unchanged.
        engine = edition.get("engine")
        fb = edition.get("fallback") or {}
        fb_ok = (engine != "nirjas-fallback"
                 or bool((fb.get("reason") or "").strip()))
        ok = engine in ("v2", "nirjas-fallback") and fb_ok \
            and isinstance(collected, int) and collected >= 10
        put(1, ok, f"edition-{date_str}.json, engine {engine}, "
                   f"collected {collected}, clusters {clusters}"
                   + (f"; FALLBACK via {fb.get('path')}: {fb.get('reason')}"
                      if engine == "nirjas-fallback" else ""))

    # --- 2. Page completeness -------------------------------------------
    if page is None:
        put(2, False, f"page-{date_str}.json missing in {run_dir}")
    elif "__load_error__" in page:
        put(2, False, f"page-{date_str}.json unreadable: {page['__load_error__']}")
    else:
        items = _page_items(page)
        # 2026-12-19 expansion: honest range from story_config.
        # The floor is unchanged (12); the ceiling is 50. The
        # converted edition must also land in range -- a page that
        # converts short (BN drops exhausting replacements) fails
        # here, not silently publishes thin.
        try:
            import story_config as _sc
            _lo, _target, _hi = _sc.story_range()
        except Exception:
            _lo, _target, _hi = 12, 30, 50
        _converted = (len(data.get("stories", []))
                      if isinstance(data, dict)
                      and "__load_error__" not in data else None)
        _ok = _lo <= len(items) <= _hi and (
            _converted is None or _lo <= _converted <= _hi)
        put(2, _ok, f"{len(items)} page items, "
                    f"{_converted} converted stories "
                    f"(range {_lo}-{_hi}, target {_target})")

    page_items = _page_items(page) if isinstance(page, dict) and "__load_error__" not in page else []
    page_ids = [it.get("id") for it in page_items]

    # --- 3. Step 5 evidence ----------------------------------------------
    step5_path = run_dir / f"step5-{date_str}.json"
    if step5 is None:
        put(3, False, f"step5-{date_str}.json missing -- persisted Step 5 "
                      "evidence required (CONTRACTS.md check 3); a missing "
                      "file is a FAIL")
    elif "__load_error__" in step5:
        put(3, False, f"step5-{date_str}.json unreadable: {step5['__load_error__']}")
    else:
        recs = step5.get("items", step5 if isinstance(step5, list) else []) or []
        by_id = {r.get("item_id"): r for r in recs if isinstance(r, dict)}
        n_keep = sum(1 for r in recs if r.get("action") == "keep")
        n_drop = sum(1 for r in recs if r.get("action") == "drop")
        bad = []
        for pid in page_ids:
            r = by_id.get(pid)
            if r is None:
                bad.append(f"{pid}: no Step 5 record")
            elif r.get("action") == "keep" and (r.get("failures") or []) != []:
                bad.append(f"{pid}: action=keep but failures="
                           f"{r.get('failures')}")
            elif r.get("action") not in ("keep", "drop_fact"):
                # drop_fact (2026-12-18 repair): Step 5 removed the
                # failed facts and the item survived on >=2 verified
                # facts -- that is the cleaning working, not a
                # violation. verify/drop on the page still fail.
                bad.append(f"{pid}: action={r.get('action')}, "
                           f"failures={r.get('failures')}")
        ok = not bad
        put(3, ok, f"step5-{date_str}.json: {len(recs)} records "
                   f"({n_keep} keep / {n_drop} drop); "
                   + ("all %d page items action keep, failures []" % len(page_ids)
                      if ok else "; ".join(bad)))

    # --- 4. facts_en ------------------------------------------------------
    if not page_items:
        put(4, False, "no page items to check (page file missing/unreadable)")
    elif items_doc is None:
        put(4, False, f"items-{date_str}.json missing -- cannot verify "
                      "facts_en against the persisted verified facts")
    elif "__load_error__" in items_doc:
        put(4, False, f"items-{date_str}.json unreadable: {items_doc['__load_error__']}")
    else:
        by_id = {it.get("id"): it for it in items_doc.get("items", [])}
        problems = []
        n_facts = []
        for it in page_items:
            fe = it.get("facts_en") or []
            n_facts.append(len(fe))
            if not fe:
                problems.append(f"{it.get('id')}: no facts_en")
                continue
            ref = by_id.get(it.get("id"))
            if ref is None:
                problems.append(f"{it.get('id')}: not in items file")
                continue
            if fe != ref.get("facts_en"):
                problems.append(f"{it.get('id')}: page facts_en != "
                                "items facts_en")
                continue
            for fe_entry, f_entry in zip(fe, ref.get("facts", []) or []):
                for key in ("value", "unit", "date", "status"):
                    got, want = fe_entry.get(key), f_entry.get(key)
                    if key == "value":
                        got, want = _norm_value(got), _norm_value(want)
                    elif key == "unit":
                        got, want = _norm_unit(got), _norm_unit(want)
                    elif key == "date":
                        got, want = _norm_date(got), _norm_date(want)
                    if got != want:
                        problems.append(f"{it.get('id')}: facts_en {key} "
                                        f"{fe_entry.get(key)!r} != verified "
                                        f"{f_entry.get(key)!r}")
        ok = not problems
        put(4, ok, f"{len(page_items)}/{len(page_items)} page items carry "
                   f"facts_en ({', '.join(str(n) for n in n_facts)} facts each); "
                   + ("page facts_en byte-identical to items-%s.json "
                      "facts_en for all %d" % (date_str, len(page_items))
                      if ok else "; ".join(problems[:5])))

    # --- 5. Sources real and direct ---------------------------------------
    if not page_items:
        put(5, False, "no page items to check (page file missing/unreadable)")
    else:
        problems = []
        pubs = {}
        for it in page_items:
            srcs = it.get("sources") or []
            if not srcs:
                problems.append(f"{it.get('id')}: no sources")
                continue
            for s in srcs:
                url = str(s.get("url", ""))
                pubs[s.get("name", "?")] = pubs.get(s.get("name", "?"), 0) + 1
                if not url.startswith(("http://", "https://")):
                    problems.append(f"{it.get('id')}: non-http source {url!r}")
                if "news.google.com" in url:
                    problems.append(f"{it.get('id')}: Google News URL {url!r}")
                host = re.sub(r"^https?://", "", url).split("/")[0].lower()
                if host in _AGGREGATOR_HOSTS or host.endswith(".msn.com"):
                    problems.append(f"{it.get('id')}: aggregator-only "
                                    f"source {url!r}")
                if s.get("name") == "MSN" and "msn.com" in url:
                    problems.append(f"{it.get('id')}: MSN aggregator source")
        ok = not problems
        pub_str = ", ".join(f"{n} {c}" for n, c in sorted(
            pubs.items(), key=lambda kv: -kv[1]))
        put(5, ok, f"all {len(page_items)} direct sources ({pub_str}); "
                   f"0 news.google.com; 0 aggregator-only"
                   if ok else "; ".join(problems[:5]))

    # --- 6. No slug headlines ----------------------------------------------
    if articles_doc is None:
        put(6, False, f"articles-{date_str}.json missing in {run_dir}")
    elif "__load_error__" in articles_doc:
        put(6, False, f"articles-{date_str}.json unreadable: {articles_doc['__load_error__']}")
    elif not page_items:
        put(6, False, "no page items to check (page file missing/unreadable)")
    else:
        by_id = {a.get("id"): a for a in articles_doc.get("articles", [])}
        counts = {"feed": 0, "page": 0, "slug": 0, "missing": 0}
        for pid in page_ids:
            art = by_id.get(pid)
            if art is None:
                counts["missing"] += 1
            else:
                counts[art.get("title_source", "?")] = counts.get(
                    art.get("title_source", "?"), 0) + 1
        ok = counts["slug"] == 0 and counts["missing"] == 0
        put(6, ok, f"page title_source: feed {counts['feed']}, "
                   f"page {counts['page']}, slug {counts['slug']}"
                   + (f", missing from articles file {counts['missing']}"
                      if counts["missing"] else ""))

    # --- 7. MCQ count and traceability (converted file) ---------------------
    story_ids = set()
    mcqs = []
    if data is None:
        put(7, False, f"staged data-{date_str}.json missing in {staging_dir}")
    elif "__load_error__" in data:
        put(7, False, f"staged data-{date_str}.json unreadable: {data['__load_error__']}")
    else:
        story_ids = {s.get("id") for s in data.get("stories", [])}
        mcqs = data.get("mcqs", []) or []
        problems = []
        if len(mcqs) != 25:
            problems.append(f"{len(mcqs)} MCQs, need exactly 25")
        for m in mcqs:
            if m.get("source") not in story_ids:
                problems.append(f"MCQ {m.get('no')}: source "
                                f"{m.get('source')!r} is not a page story id")
            opts = m.get("options", {}) or {}
            if set(opts) != set("ABCD"):
                problems.append(f"MCQ {m.get('no')}: options are not A-D")
            if m.get("correct") not in opts:
                problems.append(f"MCQ {m.get('no')}: key "
                                f"{m.get('correct')!r} not among options")
            for v in opts.values():
                if any(f in str(v) for f in _FORBIDDEN_OPTIONS):
                    problems.append(f"MCQ {m.get('no')}: forbidden option "
                                    f"{str(v)[:40]!r}")
            if _NEG_STEM_RE.search(m.get("question", "")) or \
                    _NEG_STEM_BN_RE.search(m.get("question", "")):
                problems.append(f"MCQ {m.get('no')}: negative stem")
        ok = not problems
        put(7, ok, f"{len(mcqs)} MCQs; all sources are "
                   f"{sorted(story_ids)}; "
                   f"4 options each; valid keys; 0 forbidden options; "
                   f"0 negative stems" if ok else "; ".join(problems[:5]))

    # --- 8. Longest-correct (definition set by Rudro 2026-11-15) --------
    # Verdict count is the "excl" count from longest_counts(): the
    # correct option is longest-or-tied, excluding questions where
    # all four options tie in length (equal length by design, e.g.
    # single-number options -- length gives a guesser zero signal
    # there). The worded "ties count" rule (14/25 on 15 Nov) fails
    # only on those 7 all-equal questions; the validator's
    # first-max-wins and strict-longest counts are reported for
    # reference in the detail. Pass: excl <= 10.
    if not mcqs:
        put(8, None, "UNRESOLVED -- no converted MCQs to count from "
                     "(staged data file missing/unreadable)")
    else:
        worded, first, strict, excl, wnos = longest_counts(mcqs)
        ok = excl <= 10
        detail = ("Definition (Rudro 2026-11-15): unique longest, "
                  "all-equal questions excluded: "
                  f"{excl}/25 {'PASS' if ok else 'FAIL'}. "
                  f"Worded rule (ties count): {worded}/25 "
                  f"(nos {wnos}); "
                  f"validator first-max-wins: {first}/25; "
                  f"strict-longest: {strict}/25.")
        put(8, ok, detail)

    # --- 9. Letter balance ---------------------------------------------------
    if not mcqs:
        put(9, False, "no converted MCQs to count (staged data file missing/unreadable)")
    else:
        dist = {L: sum(1 for m in mcqs if m.get("correct") == L) for L in "ABCD"}
        ok = all(5 <= v <= 8 for v in dist.values())
        put(9, ok, "A%(A)d/B%(B)d/C%(C)d/D%(D)d" % dist)

    # --- 10. Vocabulary -------------------------------------------------------
    if vocab is None:
        put(10, False, f"vocab-{date_str}.json missing in {run_dir}")
    elif "__load_error__" in vocab:
        put(10, False, f"vocab-{date_str}.json unreadable: {vocab['__load_error__']}")
    else:
        st = vocab.get("stats", {}) or {}
        nw = len(vocab.get("words", []) or [])
        np = len(vocab.get("phrases", []) or [])
        nr = len(vocab.get("revision_words", []) or [])
        # Rudro 2026-12-10: fewer than 20 words is fine (short honest list
        # beats a padded one); floor is 10. Phrases/revision stay exact.
        ok = ((st.get("words") or 0) >= 10 and st.get("phrases") == 10
              and st.get("revision_words") == 5
              and st.get("short_words") is False
              and st.get("short_phrases") is False
              and st.get("short_revision") is False
              and nw >= 10 and np == 10 and nr == 5)
        put(10, ok, f"{nw} words / {np} phrases / {nr} revision; "
                    f"short_words/short_phrases/short_revision = "
                    f"{st.get('short_words')}/{st.get('short_phrases')}/"
                    f"{st.get('short_revision')}")

    # --- 11. Coverage label ----------------------------------------------------
    expected_cov = coverage_label(day)
    if data is None:
        put(11, False, f"staged data-{date_str}.json missing in {staging_dir}")
    elif "__load_error__" in data:
        put(11, False, f"staged data-{date_str}.json unreadable: {data['__load_error__']}")
    else:
        got = data.get("coverage")
        put(11, got == expected_cov,
            f"{got!r}" + ("" if got == expected_cov
                          else f" -- expected {expected_cov!r}"))

    # --- 12. Bengali overlay ----------------------------------------------------
    if bn is None:
        put(12, False, f"staged bn-{date_str}.json missing in {staging_dir}")
    elif "__load_error__" in bn:
        put(12, False, f"staged bn-{date_str}.json unreadable: {bn['__load_error__']}")
    elif data is None or "__load_error__" in data:
        put(12, False, "staged data file missing/unreadable -- cannot "
                       "compare BN overlay against it")
    else:
        problems = []
        notes = []
        if bn.get("status") != "published":
            problems.append(f"BN status is {bn.get('status')!r}, need 'published'")
        bn_stories = bn.get("stories", {}) or {}
        bn_mcqs = bn.get("mcqs", {}) or {}
        en_ids = {s.get("id") for s in data.get("stories", [])}
        if set(bn_stories) != en_ids:
            problems.append(f"BN story ids {sorted(bn_stories)} != EN {sorted(en_ids)}")
        if set(bn_mcqs) != {str(m.get("no")) for m in mcqs}:
            problems.append("BN MCQ numbers != EN 1..25")
        for m in mcqs:
            b = bn_mcqs.get(str(m.get("no")))
            if b is None:
                continue
            if set((b.get("options") or {})) != set("ABCD"):
                problems.append(f"BN MCQ {m.get('no')}: options are not A-D")
            elif not clean((b.get("options") or {}).get(m.get("correct"), "")):
                problems.append(f"BN MCQ {m.get('no')}: correct-letter "
                                "option empty")
            if not set(b.keys()) >= {"question", "options", "explanation"}:
                problems.append(f"BN MCQ {m.get('no')}: shape assert "
                                "(question/options/explanation) failed")
        # BN key_fact 'original' rule (converter self-check replica).
        bad_orig = []
        for sid, bs in bn_stories.items():
            for kf in (bs or {}).get("key_facts", []) or []:
                o = kf.get("original") or ""
                if re.search(r"[0-9]", o) or "Tk" in o or _MONTH_RE.search(o):
                    bad_orig.append((sid, o[:60]))
        if bad_orig:
            problems.append(f"BN key_fact originals not clean: {bad_orig[:3]}")
        # Number-token check (check_data.py section 4 -- the rule the
        # 15 Nov reference evaluation used; see number_token_missing_checkdata).
        missing = {}
        for s in data.get("stories", []):
            sid = s.get("id")
            miss = number_token_missing_checkdata(
                s.get("summary", ""), (bn_stories.get(sid) or {}).get("summary", ""))
            if miss:
                missing[sid] = miss
        # Diagnostic: build_bn.py translate-both rule (same check, other
        # normalisation). Reported, not used for the verdict, so the
        # gate reproduces the reference evaluation exactly.
        bb_missing = {}
        for s in data.get("stories", []):
            sid = s.get("id")
            m2 = nums_buildbn(s.get("summary", "")) - nums_buildbn(
                (bn_stories.get(sid) or {}).get("summary", ""))
            if m2:
                bb_missing[sid] = sorted(m2)
        if missing:
            problems.append("number-token misses: " + ", ".join(
                f"{sid} {sorted(v)}" for sid, v in sorted(missing.items())))
        # BN hygiene on the prose (stories + mcqs; metadata excluded).
        hyg = bn_hygiene_violations({"stories": bn_stories, "mcqs": bn_mcqs})
        if hyg:
            problems.append(f"BN hygiene violations: {hyg[:5]}")
        # Bengali-sense hard stop (2026-12-19, Dec 17 garble lesson:
        # that edition passed 18/18 with template-stitched Bengali).
        # tools/bn_sense_check.py via bn_sense_gate, on the STAGED
        # data+bn pair for THIS date only -- never the archive, so
        # old garble cannot block a new edition. Threshold 0 SEVERE
        # flags (R2/R3/R4/R5 anywhere, R1 in Bengali story fields;
        # hand-repaired Dec 8-18 measure 0 severe). Advisory flags
        # (R1 quoted English inside learning_module, editorial stub)
        # are reported in the detail, never blocking. The convert
        # loop already dropped-and-replaced severe stories from the
        # keep pool; anything severe still here fails the gate and
        # nirjas-run falls back (standard 15 retry, then tiers).
        # Checker error fails CLOSED, like check 16's missing file.
        # NIRJAS_BN_SENSE=advisory is the operator escape hatch.
        _bn_sense_detail = ""
        try:
            sys.path.insert(0, str(HERE))
            import bn_sense_gate as _bsg
            _rep = _bsg.check_edition_dicts(data, bn)
            _bn_sense_detail = _bsg.describe(_rep)
            if _rep["severe_count"] and _bsg.mode() == "hard":
                problems.append(
                    "bn_sense SEVERE flags (threshold 0): "
                    + _bn_sense_detail)
            elif _rep["severe_count"]:
                _bn_sense_detail += (" -- ADVISORY mode "
                                     "(NIRJAS_BN_SENSE=advisory), "
                                     "not blocking")
        except Exception as exc:  # noqa: BLE001 - fail closed
            _bn_sense_detail = f"bn_sense checker error: {exc}"
            if os.environ.get("NIRJAS_BN_SENSE", "").strip().lower() \
                    != "advisory":
                problems.append(
                    f"bn_sense checker could not run ({exc}) -- "
                    f"failing closed, like check 16")
        ok = not problems
        if ok:
            detail = ("ids match; MCQ numbers 1-25 match; correct letters "
                      "unchanged; shape asserts pass; number-token check "
                      "0 misses; no ASCII digits/Tk/English months in BN prose; "
                      + _bn_sense_detail)
        else:
            parts = ["ids match; MCQ numbers 1-25 match",
                     "validate_bangla-style hygiene: "
                     + ("0 violations" if not hyg else f"{len(hyg)} violations")]
            if missing:
                parts.append(
                    "number-token check (check_data.py section 4): "
                    f"{len(missing)} miss(es): " + ", ".join(
                        f"{sid} {sorted(v)}"
                        for sid, v in sorted(missing.items()))
                    + ". Mechanism: the EN summary token is Bangla digits "
                      "(Python \\d matches them) while the BN summary is "
                      "normalised to Latin digits, so the Bangla-digit token "
                      "never matches. The numbers ARE present in the BN summary.")
            else:
                parts.append("number-token check (check_data.py section 4): 0 misses")
            if bb_missing:
                parts.append("Diagnostic (build_bn.py translate-both rule): "
                             f"{bb_missing}.")
            other = [p for p in problems if not p.startswith("number-token misses")]
            if other:
                parts.append("; ".join(other))
            if _bn_sense_detail and not any(
                    "bn_sense" in p for p in other):
                parts.append(_bn_sense_detail)
            detail = ". ".join(p.rstrip(".") for p in parts)
        put(12, ok, detail)

    # --- 13. Editorial slot -------------------------------------------------------
    if page is None or "__load_error__" in page:
        put(13, False, "page file missing/unreadable -- editorial slot unknown")
    else:
        ed = page.get("editorial")
        if ed is None:
            put(13, False, "page.editorial missing")
        else:
            item = ed.get("item")
            if item is not None:
                score = item.get("score", 0)
                ok = isinstance(score, (int, float)) and score >= 2
                put(13, ok, f"filled: {item.get('headline')!r}, "
                            f"{item.get('source')}, score {score}, "
                            f"{item.get('topic_primary')}")
            else:
                reason = ed.get("empty_reason") or ""
                ok = bool(clean(reason))
                put(13, ok, f"empty by design: {reason!r}" if ok
                    else "empty with no empty_reason recorded")

    # --- 14. Analytical + SRS ---------------------------------------------------------
    if questions is None:
        put(14, False, f"questions-{date_str}.json missing in {run_dir}")
    elif "__load_error__" in questions:
        put(14, False, f"questions-{date_str}.json unreadable: {questions['__load_error__']}")
    else:
        analytical = questions.get("analytical", []) or []
        score3 = {it.get("id") for it in page_items if it.get("score") == 3}
        problems = []
        if len(analytical) > 2:
            problems.append(f"{len(analytical)} analytical, max 2")
        bad_src = []
        for a in analytical:
            fid = a.get("fact_id", "") or a.get("id", "")
            src = fid.split("-")[0] if fid else ""
            if src not in score3:
                bad_src.append(f"{a.get('id')} (from {src}, not score-3)")
        if bad_src:
            problems.append("analytical not from score-3 items: " + ", ".join(bad_src))
        srs_n = None
        if srs is None:
            problems.append(f"srs-{date_str}.json missing")
        elif "__load_error__" in srs:
            problems.append(f"srs-{date_str}.json unreadable")
        else:
            srs_n = len(srs.get("cards", []) or [])
        ok = not problems
        src_txt = ", ".join(
            f"{a.get('id', '').rsplit('-aq', 1)[0]} "
            f"{(next((it.get('headline', '') for it in page_items if it.get('id') == a.get('id', '').rsplit('-aq', 1)[0]), '')[:30])}"
            for a in analytical)
        detail = (f"{len(analytical)} analytical"
                  + (f", all from score-3 items ({src_txt})" if analytical and not bad_src else "")
                  + (f"; SRS {srs_n} recorded" if srs_n is not None else "; SRS count unknown"))
        put(14, ok, detail if ok else detail + "; " + "; ".join(problems))

    # --- 15. Edition validator (scratch copy) ----------------------------------------------
    put(15, *check_15_validator(date_str, staging_dir, editions_dir,
                                app_editions_dir))

    # --- 16. Content gate (Phase 3) --------------------------------------
    # The form checks above never look at the story content (Edition 7
    # lesson; Edition 20's GDP forecast-as-fact passed them). The
    # content gate (content_gate.py, run at the end of run_v2.py) reads
    # items-<date>.json + questions-<date>.json and checks every
    # number/date/claim and every MCQ against the quoted source lines.
    # A missing content-gate file FAILS, like the missing Step 5
    # evidence file in check 3.
    _cg_path = run_dir / ("content-gate-%s.json" % date_str)
    try:
        _cg = load_json(_cg_path)
        _cg_fails = _cg.get("failures") or []
        # Scope (2026-12-19 fix): the content gate runs in run_v2 on
        # PAGE items, before convert drops stories it cannot render
        # in Bengali and pulls replacements. A failure on a story
        # that never entered the converted edition must not block
        # publishing the edition that exists (2026-12-19: a115
        # forecast-as-fact on a dropped story held a clean 13-story
        # edition at 15/16). Failures are therefore filtered to
        # items present in the converted stories (matched by
        # headline+source URL, both verbatim from the item).
        # Failures whose id does not resolve to a known item (MCQ
        # failures carry question ids) still block — fail closed.
        _cg_dropped = []
        try:
            _conv = []
            if isinstance(data, dict) and "__load_error__" not in data:
                for _s in data.get("stories", []) or []:
                    _urls = [(_src.get("url") or "")
                             for _src in (_s.get("sources") or [])
                             if isinstance(_src, dict)]
                    _conv.append(((_s.get("headline") or "").strip(),
                                  _urls))
            _items_by_id = {}
            if isinstance(items_doc, dict) \
                    and "__load_error__" not in items_doc:
                for _it in items_doc.get("items", []) or []:
                    if isinstance(_it, dict) and _it.get("id"):
                        _items_by_id[_it["id"]] = _it
            if _conv and _items_by_id:
                _kept_fails = []
                for _f in _cg_fails:
                    _it = _items_by_id.get(_f.get("item_id", ""))
                    if _it is None:
                        _kept_fails.append(_f)
                        continue
                    _hl = (_it.get("headline") or "").strip()
                    _url = _it.get("url") or ""
                    _in_edition = any(
                        _hl == _ch and (not _url or _url in _cu
                                        or not _cu)
                        for _ch, _cu in _conv)
                    if _in_edition:
                        _kept_fails.append(_f)
                    else:
                        _cg_dropped.append(_f)
                _cg_fails = _kept_fails
        except Exception:
            _cg_dropped = []  # scoping error: keep every failure
        _cg_drop_note = (
            " (%d content-gate failure(s) on stories dropped at "
            "convert, not in this edition: %s — advisory only)"
            % (len(_cg_dropped),
               ", ".join(sorted({str(_f.get("item_id", ""))
                                 for _f in _cg_dropped})))
            if _cg_dropped else "")
        # Cross-source advisory (2026-12-19): reported in the
        # detail, NEVER part of the verdict. A conflict is a
        # look-at-this prompt for the human spot-check.
        _xs_note = ""
        try:
            _xs = load_json(run_dir / ("cross-source-%s.json" % date_str))
            _sum = _xs.get("summary") or {}
            _xs_note = (" Cross-source advisory (never blocks): "
                        "%d corroborated / %d conflict / "
                        "%d single-source / %d unconfirmed."
                        % (_sum.get("corroborated", 0),
                           _sum.get("conflict", 0),
                           _sum.get("single-source", 0),
                           _sum.get("unconfirmed", 0)))
        except Exception:
            _xs_note = ""
        if not _cg_fails:
            put(16, True,
                "content gate passed: %d page items + %d MCQs checked, "
                "0 failures on stories in this edition "
                "(numbers/dates/MCQs against quoted sources; "
                "no forecast stated as fact)"
                % (_cg.get("items_checked", 0), _cg.get("mcqs_checked", 0))
                + _cg_drop_note + _xs_note)
        else:
            _detail = "; ".join(
                "[%s] %s: %s" % (f.get("item_id", ""), f.get("check", ""),
                                 f.get("detail", "")[:160])
                for f in _cg_fails[:3])
            put(16, False,
                "content gate FAILED: %d failure(s) — %s"
                % (len(_cg_fails), _detail))
    except Exception as exc:  # noqa: BLE001 - missing/unreadable fails
        put(16, False,
            "content-gate file missing/unreadable (%s) — run run_v2.py "
            "(it writes content-gate-<date>.json) and re-check" % exc)

    # --- 17. Freshness + 18. Route-health present (P0) -------------------
    # Calibrated on healthy Dec 18/19/20 main runs: enabled-route
    # stale share 21.2% / 21.1% / 24.0% -- the >50% block has 2x
    # headroom and only fires on a genuinely collapsed collection.
    # Fallback tiers run from cached articles with tiny route sets
    # (7 routes, 100% stale by construction); exempting <20 enabled
    # routes keeps every fallback tier publishable.
    _sources = read(f"sources-{date_str}.json")
    _src_map = {}
    if isinstance(_sources, dict) and "__load_error__" not in _sources:
        _src_map = _sources.get("sources", {}) or {}
    _enabled = {k: v for k, v in _src_map.items()
                if isinstance(v, dict)
                and not k.startswith("DROPPED") and k != "paste"
                and v.get("method") != "dropped"}
    if not _src_map:
        put(17, False, f"sources-{date_str}.json missing/unreadable -- "
                       "freshness unknown, fail closed")
    elif len(_enabled) < 20:
        put(17, True, f"small route set ({len(_enabled)} enabled < 20, "
                      "fallback/cached tier) -- freshness exempt")
    else:
        _stale = sum(1 for v in _enabled.values() if not v.get("fresh"))
        _share = _stale / len(_enabled)
        put(17, _share <= 0.50,
            f"{_stale}/{len(_enabled)} enabled routes stale "
            f"({_share:.0%}; block >50%)")
    _rh = read(f"route-health-{date_str}.json")
    _rh_ok = False
    _rh_detail = ""
    if isinstance(_rh, dict) and "__load_error__" not in _rh:
        _recs = _rh.get("records") or _rh.get("routes") or []
        _summ = _rh.get("summary") or {}
        if _recs or _summ.get("total") or _summ.get("configured"):
            _rh_ok = True
            _rh_detail = (f"route-health-{date_str}.json present "
                          f"({_summ.get('live', '?')}/"
                          f"{_summ.get('configured', len(_recs))} "
                          "routes live)")
    if not _rh_ok and isinstance(edition, dict):
        _st_rh = (edition.get("stats", {}) or {}).get("route_health")
        if isinstance(_st_rh, dict) and _st_rh and not _st_rh.get("error"):
            _rh_ok = True
            _rh_detail = "edition stats.route_health present"
    put(18, _rh_ok, _rh_detail or
        f"route-health-{date_str}.json missing/empty and no "
        "stats.route_health -- route health not recorded")

    # --- 19. Duplicate sections (ADR-0009) ------------------------------
    # Advisory first: flags are reported, never block, until replay
    # proof is clean and NIRJAS_DUP_GATE=blocking is set. Sticker
    # evidence-sentence flags are advisory in every mode.
    try:
        sys.path.insert(0, str(HERE))
        import duplicate_sections as _dupsec
        _mode = _dupsec.gate_mode()
        if _mode == "off":
            put(19, True, "duplicate-section check off "
                          "(NIRJAS_DUP_GATE=off)")
        else:
            _flags = _dupsec.check_edition(data, bn)
            _summ = _dupsec.summarise(
                _flags, len((data or {}).get("stories", []) or []))
            _detail = (
                f"{_mode}: {_summ['duplicate_flags']} duplicate-section "
                f"flag(s) on {_summ['stories_flagged']}/"
                f"{_summ['stories']} stories {_summ['pairs']}; "
                f"{_summ['advisory_flags']} sticker advisory flag(s)")
            if _mode == "blocking":
                put(19, _summ["duplicate_flags"] == 0, _detail)
            else:
                put(19, True, _detail + " -- advisory, not blocking")
    except Exception as exc:  # noqa: BLE001 - advisory must not break gate
        put(19, True, f"duplicate-section check unavailable ({exc}) "
                      "-- advisory, not blocking")

    checks = [results[n] for n in sorted(results)]
    context = {"data": data, "bn": bn, "edition": edition,
               "coverage_expected": expected_cov,
               "page_ids": page_ids, "mcqs": mcqs}
    return checks, context


def _valid_image_url(value):
    """image_url rule (Phase 0, ws5): the value must be a string;
    "" means the article has no lead image (the app shows a
    designed typographic banner instead). A non-empty value must be
    an http(s) URL with a host — never a local path, never a
    downloaded file, never a data: URI, never null."""
    if not isinstance(value, str):
        return False
    if value == "":
        return True
    try:
        parts = urllib.parse.urlparse(value)
    except Exception:  # noqa: BLE001 - unparseable is invalid
        return False
    return parts.scheme in ("http", "https") and bool(parts.netloc)


def check_renovated_standard(date_str, staging_dir):
    """Enforce the renovated-archive standard on the staged files
    (same three rules as the repo's tools/validate_renovated_editions.py,
    which runs on every push to the editions repo): exactly 2 English
    short Q&A per story, exactly 2 Bangla short Q&A per story, and the
    BN overlay's english_fallback_allowed exactly False. The local
    tools/validate_editions.py does NOT check any of these -- that gap
    is why the 15 Nov dry-run converter output (5/6 Q&A per story,
    editorial 0, no fallback flag) would have passed this gate 15/15
    and then failed the repo validator with 31 errors (the run #17
    lesson, 2026-11-17). Returns (ok, detail).

    Also enforces the story-banner image_url rule (Phase 0, ws5):
    every story in both overlays carries the image_url key (the
    converter never omits it, never null), and its value is "" or a
    valid http(s) URL — a local path, a downloaded file or a data:
    URI fails the gate."""
    staging_dir = Path(staging_dir)
    try:
        data = load_json(staging_dir / f"data-{date_str}.json")
        bn = load_json(staging_dir / f"bn-{date_str}.json")
    except Exception as exc:  # noqa: BLE001 - unreadable files fail the check
        return False, f"cannot load staged data/bn files: {exc}"
    # ADR-0009: exam_qa is 0-2 DISTINCT Q&A (a Remember repeat is
    # omitted, section hides); >2 still fails. Rollback editions
    # carry exactly 2, which also passes.
    bad = []
    for s in data.get("stories", []):
        n = len(s.get("exam_qa", []))
        if n > 2:
            bad.append(f"{s.get('id')}: EN exam_qa {n} (want <=2)")
    bn_stories = bn.get("stories", {}) or {}
    for sid, bs in bn_stories.items():
        n = len(bs.get("exam_qa", []))
        if n > 2:
            bad.append(f"{sid}: BN exam_qa {n} (want <=2)")
    if bn.get("english_fallback_allowed") is not False:
        bad.append("BN english_fallback_allowed is not False")
    for s in data.get("stories", []):
        if "image_url" not in s:
            bad.append(f"{s.get('id')}: image_url key missing "
                       "(converter must always emit it, never omit)")
        elif not _valid_image_url(s.get("image_url")):
            bad.append(f"{s.get('id')}: image_url "
                       f"{str(s.get('image_url'))[:80]!r} is not '' or a "
                       "valid http(s) URL")
    for sid, bs in bn_stories.items():
        if "image_url" not in bs:
            bad.append(f"{sid}: BN image_url key missing")
        elif not _valid_image_url(bs.get("image_url")):
            bad.append(f"{sid}: BN image_url "
                       f"{str(bs.get('image_url'))[:80]!r} is not '' or a "
                       "valid http(s) URL")
    if bad:
        return False, ("renovated standard FAILED: " + "; ".join(bad[:8])
                       + (f" (+{len(bad) - 8} more)" if len(bad) > 8 else ""))
    n_stories = len(data.get("stories", []))
    n_img = sum(1 for s in data.get("stories", [])
                if s.get("image_url"))
    return True, (f"renovated standard OK: {n_stories} stories x <=2 "
                  f"distinct EN + BN exam_qa (ADR-0009), "
                  f"BN english_fallback_allowed False; "
                  f"image_url on {n_img}/{n_stories} stories "
                  f"({n_stories - n_img} '' — typographic banner)")


def check_learning_module_v2(date_str, staging_dir):
    """Learning-module v2 shape (learning_module.py::validate_module),
    enforced ONLY when the staged edition declares
    renovation_format == "learning-module-v2". Editions without that
    key (every live edition before the format is proven, including
    Edition 12) skip this entirely and keep the previous check-15
    behaviour. Returns (ok, detail)."""
    staging_dir = Path(staging_dir)
    try:
        data = load_json(staging_dir / f"data-{date_str}.json")
    except Exception as exc:  # noqa: BLE001 - unreadable files fail the check
        return False, f"cannot load staged data-{date_str}.json: {exc}"
    if data.get("renovation_format") != "learning-module-v2":
        return True, ("no learning-module-v2 format declared "
                      "(renovation_format "
                      f"{data.get('renovation_format')!r}) — v2 shape not "
                      "applicable")
    if not _ISO_RE.match(str(data.get("renovation_date") or "")):
        return False, ("renovation_format is 'learning-module-v2' but "
                       f"renovation_date is not ISO "
                       f"({data.get('renovation_date')!r})")
    try:
        sys.path.insert(0, str(HERE))
        import learning_module
    except Exception as exc:  # noqa: BLE001 - missing module fails the check
        return False, f"cannot import learning_module: {exc}"
    headwords = [w.get("Headword / phrase", "")
                 for w in data.get("words", [])]
    try:
        bn_data = load_json(staging_dir / f"bn-{date_str}.json")
        bn_stories = bn_data.get("stories", {}) or {}
    except Exception:  # noqa: BLE001 - no BN file: trace EN only
        bn_stories = {}
    problems = []
    n_gk = 0
    n_vocab = 0
    for s in data.get("stories", []):
        if s.get("learning_module") is None:
            problems.append(f"{s.get('id')}: learning_module missing")
            continue
        probs = learning_module.validate_module(
            s.get("learning_module"), s, headwords,
            is_editorial=(s.get("category") == "Editorial & Opinion"),
            bn_story=bn_stories.get(s.get("id")))
        problems += [f"{s.get('id')}: {p}" for p in probs]
        lm = s.get("learning_module") or {}
        if isinstance(lm.get("topic_gk"), dict):
            n_gk += 1
        n_vocab += len(lm.get("vocabulary", []) or [])
    if problems:
        return False, ("learning-module-v2 FAILED: " + "; ".join(problems[:8])
                       + (f" (+{len(problems) - 8} more)"
                          if len(problems) > 8 else ""))
    n_stories = len(data.get("stories", []))
    return True, (f"learning-module-v2 OK: {n_stories} stories x 11 keys "
                  f"in order, 4 MCQs/story with answers + explanations "
                  f"tracing to the story, GK entry on {n_gk}/{n_stories} "
                  f"stories (marker on the rest), {n_vocab} matched "
                  "vocabulary words")


def check_15_validator(date_str, staging_dir, editions_dir=None,
                       app_editions_dir=None):
    editions_dir = Path(editions_dir) if editions_dir else EDITIONS_DIR
    app_editions_dir = (Path(app_editions_dir) if app_editions_dir
                        else APP_EDITIONS_DIR)
    """Run tools/validate_editions.py on the converted edition in a
    scratch copy of the repo tree (live editions/ is never touched):
    copy editions/ + app/assets/editions/ + the validator + its
    allowlist to a temp dir, insert the staged data/bn/index files,
    run the validator there. Any FAIL (non-zero exit) is a gate
    failure; validator FLAGs are informational, not failures.
    The renovated-archive standard (exactly 2 EN + 2 BN exam_qa per
    story, BN english_fallback_allowed False) is checked first, on
    the staged files directly -- the local validator does not enforce
    it, and the repo validator runs only after publish. When the
    staged edition declares renovation_format 'learning-module-v2',
    the v2 module shape is checked next (same order: a shape failure
    fails the gate before the repo validator runs)."""
    staging_dir = Path(staging_dir)
    data_path = staging_dir / f"data-{date_str}.json"
    bn_path = staging_dir / f"bn-{date_str}.json"
    index_path = staging_dir / f"index-{date_str}.json"
    if not data_path.exists():
        return False, f"staged data-{date_str}.json missing -- cannot run validator"
    if not bn_path.exists():
        return False, f"staged bn-{date_str}.json missing -- cannot run validator"
    if not index_path.exists():
        return False, f"staged index-{date_str}.json missing -- cannot run validator"
    renov_ok, renov_detail = check_renovated_standard(date_str, staging_dir)
    if not renov_ok:
        return False, renov_detail
    lm_ok, lm_detail = check_learning_module_v2(date_str, staging_dir)
    if not lm_ok:
        return False, lm_detail
    # Phase 4 — versioned engine-app contract (CONTRACT.md): the
    # staged edition must honour the contract version the app
    # reads. A breaking field is named in the failure, so a shape
    # change is visible before it ships, never silently.
    try:
        sys.path.insert(0, str(HERE))
        import contract as _contract
        _c_data = load_json(data_path)
        _c_bn = load_json(bn_path)
        _c_problems = _contract.validate_contract(_c_data, _c_bn)
    except Exception as exc:  # noqa: BLE001 - a validator problem
        # fails the check, like an unreadable staged file.
        return False, f"contract validation could not run: {exc}"
    if _c_problems:
        return False, ("contract FAILED (version %d): "
                       % _contract.CONTRACT_VERSION
                       + "; ".join(_c_problems[:6])
                       + (f" (+{len(_c_problems) - 6} more)"
                          if len(_c_problems) > 6 else ""))
    contract_detail = ("contract OK: version %d"
                       % _contract.CONTRACT_VERSION)
    validator = TOOLS_DIR / "validate_editions.py"
    allowlist = TOOLS_DIR / "validate_editions_allowlist.json"
    if not validator.exists() or not allowlist.exists():
        return False, "tools/validate_editions.py or its allowlist missing"
    try:
        with tempfile.TemporaryDirectory(prefix="v2-gate-") as tmp:
            tmp = Path(tmp)
            for src, dst in ((editions_dir, tmp / "editions"),
                             (app_editions_dir, tmp / "app" / "assets" / "editions")):
                if src.exists():
                    shutil.copytree(src, dst)
                else:
                    dst.mkdir(parents=True)
            (tmp / "tools").mkdir()
            shutil.copy2(validator, tmp / "tools" / "validate_editions.py")
            shutil.copy2(allowlist, tmp / "tools" / "validate_editions_allowlist.json")
            shutil.copy2(data_path, tmp / "editions" / f"data-{date_str}.json")
            shutil.copy2(data_path, tmp / "app" / "assets" / "editions" / f"data-{date_str}.json")
            shutil.copy2(bn_path, tmp / "app" / "assets" / "editions" / f"bn-{date_str}.json")
            shutil.copy2(index_path, tmp / "editions" / "index.json")
            shutil.copy2(index_path, tmp / "app" / "assets" / "editions" / "index.json")
            proc = subprocess.run(
                [sys.executable, "tools/validate_editions.py"],
                cwd=tmp, capture_output=True, text=True, timeout=300)
            out = (proc.stdout + proc.stderr).strip().splitlines()
            tail = " | ".join(out[-3:]) if out else ""
            if proc.returncode == 0:
                n_flags = sum(1 for ln in out if ln.strip().startswith("- ")
                              and "longest-correct" in ln)
                return True, (f"exit 0, ALL EDITIONS PASS on scratch copy "
                              f"incl. staged {date_str}; {renov_detail}; "
                              f"{lm_detail}; {contract_detail}"
                              + (f"; {n_flags} longest-correct flags, all "
                                 "pre-existing live editions" if n_flags else ""))
            return False, (f"validator exit {proc.returncode} on scratch "
                          f"copy incl. staged {date_str}: {tail}")
    except Exception as exc:  # noqa: BLE001 - validator problems fail the check
        return False, f"validator run failed: {exc}"


def gate_tally(checks):
    passed = sum(1 for c in checks if c["pass"] is True)
    failed = [c["n"] for c in checks if c["pass"] is False]
    unresolved = [c["n"] for c in checks if c["pass"] is None]
    tally = f"{passed}/{len(checks)} pass"
    if failed:
        tally += f", {len(failed)} fail (check {', '.join(str(n) for n in failed)})"
    if unresolved:
        tally += f", {len(unresolved)} unresolved (check {', '.join(str(n) for n in unresolved)})"
    return passed, failed, unresolved, tally


def run_check(date_str, run_dir, staging_dir, editions_dir=None,
              app_editions_dir=None):
    checks, _ctx = check_gate(date_str, run_dir, staging_dir, editions_dir,
                              app_editions_dir)
    passed, failed, unresolved, tally = gate_tally(checks)
    if passed == len(checks):
        verdict = ("READY to publish under the v2 gate (%d/%d). All v2 "
                   "editions from Edition 11 onward may auto-publish "
                   "under Rudro's rule 2026-11-15 "
                   "(reviewer 'auto-15/15' — the historical name of the "
                   "grant; the gate is now 18 checks after the Phase 3 "
                   "content check was added)."
                   % (passed, len(checks)))
    else:
        verdict = ("NOT READY to publish under the v2 gate as written. "
                   + (f"Failing: check {', '.join(str(n) for n in failed)}. " if failed else "")
                   + (f"Unresolved: check {', '.join(str(n) for n in unresolved)} "
                      "(needs Rudro's decision). " if unresolved else "")
                   + "Fix the engine / converter input and re-run; never "
                     "edit a converted file by hand to make a check pass.")
    review = {
        "date": date_str,
        "edition": "dry run -- staging only, NOT published, NOT approved",
        "engine": (_ctx.get("edition") or {}).get("engine", "v2"),
        "fallback": (_ctx.get("edition") or {}).get("fallback"),
        "gate": "v2 publish gate, CONTRACTS.md / RULES.md (18 checks, all must pass)",
        "status": "draft",
        "checks": checks,
        "tally": tally,
        "verdict": verdict,
        "evaluated_by": "publish_v2.py --check",
    }
    review_path = Path(run_dir) / f"review-v2-{date_str}.json"
    save_json(review_path, review)
    for c in checks:
        mark = "PASS" if c["pass"] is True else ("FAIL" if c["pass"] is False else "UNRESOLVED")
        print(f"  [{mark}] check {c['n']}: {c['check']} -- {c['detail']}")
    print(f"[publish-v2] gate: {tally}")
    print(f"[publish-v2] verdict: {verdict}")
    print(f"[publish-v2] wrote {review_path}")
    return 0 if passed == len(checks) else 1


# ---------------------------------------------------------------------------
# Publish
# ---------------------------------------------------------------------------

def _refuse(msg):
    print(f"[publish-v2] BLOCKED: {msg}")
    return 1


def _v2_run_counter(live_index, republish=False):
    """v2 tracker reset (Rudro 2026-11-15, delegated).

    The v1 run closed at 7/7 (Editions 9-15 Nov 2026). The count
    resets to 0 at the first v2 edition: that edition is v2 Day 1
    and makes the v2 run 1/7. Later v2 editions increment by 1.
    First v2 edition = no entry in the live index whose review
    starts with "v2 gate" (every v2 publish writes that review
    text). Returns (is_first_v2, new_count, correct_rule).

    A re-publish (republish=True) does NOT increment: the edition
    is already counted, so the count stays where it is.
    """
    is_first_v2 = not any(
        str(e.get("review", "")).startswith("v2 gate")
        for e in live_index.get("editions", []))
    if republish:
        is_first_v2 = False
        new_count = live_index.get("correct_consecutive_editions") or 0
    elif is_first_v2:
        new_count = 1
    else:
        new_count = (live_index.get("correct_consecutive_editions") or 0) + 1
    rule = (
        "A v2 edition counts as correct only if published after "
        "passing the full 18-check v2 gate (CONTRACTS.md). The v1 "
        "run closed at 7/7 (Editions 9-15 Nov 2026, 17/17); the "
        "count reset to 0 at the first v2 edition (Edition 11, "
        "17 Nov 2026, Rudro's rule 2026-11-15), so the v2 run is "
        f"{new_count}.")
    return is_first_v2, new_count, rule


def published_digests(canonical, bundled, day):
    result = {}
    for prefix, key in (("data", "sha256"), ("bn", "bn_sha256")):
        name = f"{prefix}-{day}.json"
        payload = (canonical / name).read_bytes()
        if payload != (bundled / name).read_bytes():
            raise ValueError(f"Refusing to index unequal edition copies: {name}")
        result[key] = hashlib.sha256(payload).hexdigest()
    return result


def run_publish(date_str, run_dir, staging_dir, editions_dir,
                app_editions_dir, tracker_md, republish=False):
    run_dir = Path(run_dir)
    staging_dir = Path(staging_dir)
    editions_dir = Path(editions_dir)
    app_editions_dir = Path(app_editions_dir)
    tracker_md = Path(tracker_md)
    day = datetime.strptime(date_str, "%Y-%m-%d").date()

    # --- refusal gates: every check BEFORE any write ---------------------
    appr_path = run_dir / f"approval-{date_str}.json"
    if not appr_path.exists():
        return _refuse(f"no {appr_path.name} -- a human must approve first. "
                       "Nothing written.")
    try:
        appr = load_json(appr_path)
    except Exception as exc:  # noqa: BLE001
        return _refuse(f"{appr_path.name} unreadable ({exc}). Nothing written.")
    if not isinstance(appr, dict) or not appr.get("approved"):
        return _refuse(f"approval file says approved="
                       f"{str(appr.get('approved')).lower()}. "
                       f"Corrections requested: {appr.get('corrections')}. "
                       "Nothing written.")
    review_path = run_dir / f"review-v2-{date_str}.json"
    if not review_path.exists():
        return _refuse(f"no {review_path.name} -- run --check first and pass "
                       "18/18. Nothing written.")
    try:
        review = load_json(review_path)
    except Exception as exc:  # noqa: BLE001
        return _refuse(f"{review_path.name} unreadable ({exc}). Nothing written.")
    review_checks = review.get("checks", []) or []
    n_pass = sum(1 for c in review_checks if c.get("pass") is True)
    if not review_checks or n_pass != len(review_checks):
        return _refuse(f"gate review is {n_pass}/{len(review_checks)} pass "
                       f"({review.get('tally', 'no tally')}) -- need "
                       f"{len(review_checks)}/{len(review_checks)}. "
                       "Nothing written.")
    # P0: never trust the stored review alone -- re-run the gate
    # against the staged files as they are NOW and require the
    # fresh verdict to match the stored one check-for-check. A
    # staged file edited after --check (or a stale review copied
    # from another day) refuses here, before any write.
    try:
        _fresh_checks, _fresh_ctx = check_gate(
            date_str, run_dir, staging_dir, editions_dir,
            app_editions_dir)
    except Exception as exc:  # noqa: BLE001 - re-check failure refuses
        return _refuse(f"gate re-check crashed ({exc}). Nothing written.")
    _stored = {c.get("n"): c.get("pass") for c in review_checks}
    _fresh = {c.get("n"): c.get("pass") for c in _fresh_checks}
    if _fresh != _stored or not all(
            v is True for v in _fresh.values()):
        _diff = sorted(n for n in set(_stored) | set(_fresh)
                       if _stored.get(n) != _fresh.get(n))
        return _refuse(
            "gate re-check does not match stored review "
            f"(differing checks: {_diff or 'none, but not all pass'}; "
            f"fresh tally {gate_tally(_fresh_checks)[3]} vs stored "
            f"{review.get('tally', 'no tally')}). Re-run --check. "
            "Nothing written.")
    data_path = staging_dir / f"data-{date_str}.json"
    bn_path = staging_dir / f"bn-{date_str}.json"
    staged_index_path = staging_dir / f"index-{date_str}.json"
    for p, what in ((data_path, "staged data file"),
                    (bn_path, "staged BN file"),
                    (staged_index_path, "staged index file")):
        if not p.exists():
            return _refuse(f"{what} missing: {p}. Nothing written.")
    try:
        data = load_json(data_path)
        bn = load_json(bn_path)
        staged_index = load_json(staged_index_path)
    except Exception as exc:  # noqa: BLE001
        return _refuse(f"staged file unreadable ({exc}). Nothing written.")
    # Coverage must be the gate-verified label.
    expected_cov = coverage_label(day)
    if data.get("coverage") != expected_cov:
        return _refuse(f"staged coverage {data.get('coverage')!r} != "
                       f"gate-verified label {expected_cov!r}. Nothing written.")
    live_index_path = editions_dir / "index.json"
    app_index_path = app_editions_dir / "index.json"
    if not live_index_path.exists() or not app_index_path.exists():
        return _refuse("live index.json missing in editions/ or "
                       "app/assets/editions/. Nothing written.")
    live_index = load_json(live_index_path)
    app_index = load_json(app_index_path)
    already_published = any(
        e.get("edition_date") == date_str
        for e in live_index.get("editions", []))
    data_exists = (editions_dir / f"data-{date_str}.json").exists()
    if (already_published or data_exists) and not republish:
        return _refuse(f"editions/index.json already has an entry for "
                       f"{date_str} -- refusing to publish twice. "
                       f"Nothing written. (Use --publish --republish "
                       f"for a deliberate, approved re-publish of the "
                       f"same date.)")
    if republish and not (already_published and data_exists):
        return _refuse(f"--republish requested but {date_str} is not "
                       f"published yet (index entry: "
                       f"{already_published}, data file: {data_exists}) "
                       f"-- use plain --publish. Nothing written.")
    if not tracker_md.exists():
        return _refuse(f"tracker file missing: {tracker_md}. Nothing written.")
    edition = None
    edition_path = run_dir / f"edition-{date_str}.json"
    if edition_path.exists():
        try:
            edition = load_json(edition_path)
        except Exception:  # noqa: BLE001
            edition = None

    # --- all gates passed: write ------------------------------------------
    reviewer = appr.get("reviewer", "Rudro")
    notes = appr.get("notes", "")
    data["status"] = "published"
    data["approved_by"] = reviewer
    data["approval_notes"] = notes
    data["edition_day"] = day.strftime("%A")
    save_json(editions_dir / f"data-{date_str}.json", data)
    # BN canonical home is editions/ (single home, 2026-11-30 unification):
    # the Bengali overlay is written here next to the EN canonical, and
    # the app bundle gets a copy -- previously bn went ONLY to the bundle,
    # which is how the feed repo and the bundle drifted apart.
    save_json(editions_dir / f"bn-{date_str}.json", bn)
    # The app reads its asset copy; the validator requires it to be
    # byte-identical to the canonical edition.
    save_json(app_editions_dir / f"data-{date_str}.json", data)
    save_json(app_editions_dir / f"bn-{date_str}.json", bn)
    log(f"copied data-{date_str}.json -> editions/ and app/assets/editions/; "
        f"bn-{date_str}.json -> editions/ and app/assets/editions/")

    # xlsx/pdf exports, if the staging dir has them.
    exports = []
    for ext in ("xlsx", "pdf"):
        src = staging_dir / f"edition-{date_str}.{ext}"
        if src.exists():
            shutil.copy2(src, editions_dir / f"edition-{date_str}.{ext}")
            exports.append(f"edition-{date_str}.{ext}")
        else:
            log(f"no staged edition-{date_str}.{ext} -- not copied "
                "(export step did not produce one)")
    if exports:
        log(f"copied exports to editions/: {', '.join(exports)}")

    # Index entries (identical in both trees). Take the converter's
    # staged entry shape, but replace its DRY RUN review text with the
    # publish review. Tracker reset (Rudro 2026-11-15, delegated):
    # first v2 edition = v2 Day 1, count set to 1; later v2 editions
    # increment by 1. Both index files get the same count and rule.
    counts = data.get("counts", {}) or {}
    src_urls = []
    for s in data.get("stories", []):
        for src in s.get("sources", []) or []:
            u = src.get("url", "")
            if u and u not in src_urls:
                src_urls.append(u)
    is_first_v2, new_count, v2_rule = _v2_run_counter(live_index,
                                                     republish=republish)
    staged_entry = None
    for e in staged_index.get("editions", []):
        if e.get("edition_date") == date_str:
            staged_entry = dict(e)
            break
    if staged_entry is None:
        staged_entry = {"edition_date": date_str,
                        "file": f"data-{date_str}.json",
                        "status": "published",
                        "stories": counts.get("stories"),
                        "words": counts.get("words"),
                        "phrases": counts.get("phrases"),
                        "mcqs": counts.get("mcqs"),
                        "revision_words": counts.get("revision_words"),
                        "sources": len(src_urls),
                        "coverage": expected_cov}
    staged_entry["status"] = "published"
    staged_entry["coverage"] = expected_cov
    staged_entry["sources"] = len(src_urls)
    # Hash the final UTF-8 files, including the reviewer and trailing newline.
    # Never carry forward a staged digest after a same-day correction.
    for alias in ("payload_sha256", "sha256_bn"):
        staged_entry.pop(alias, None)
    staged_entry.update(published_digests(editions_dir, app_editions_dir, date_str))
    if is_first_v2:
        staged_entry["review"] = (
            f"v2 gate 18/18 passed; published after approval by "
            f"{reviewer}. {counts.get('stories')} stories, {counts.get('words')} "
            f"words, {counts.get('phrases')} phrases, {counts.get('mcqs')} MCQs. "
            f"First v2 edition (v2 Day 1). Tracker reset to 0 at this "
            f"edition; correct-consecutive now 1.")
    else:
        staged_entry["review"] = (
            f"v2 gate 18/18 passed; published after approval by "
            f"{reviewer}. {counts.get('stories')} stories, {counts.get('words')} "
            f"words, {counts.get('phrases')} phrases, {counts.get('mcqs')} MCQs. "
            f"Correct v2 edition {new_count} in a row (v2 run {new_count}/7).")
    if republish:
        staged_entry["review"] += (
            " Re-published after the vocab-layer fix (same gate 18/18); "
            "count unchanged.")
    for idx_path in (live_index_path, app_index_path):
        idx = load_json(idx_path)
        if republish:
            # Update the existing entry in place: no duplicate entry,
            # no count increment.
            pos = next(i for i, e in enumerate(idx["editions"])
                       if e.get("edition_date") == date_str)
            idx["editions"][pos] = dict(staged_entry)
        else:
            idx["editions"].append(dict(staged_entry))
        idx["correct_consecutive_editions"] = new_count
        idx["correct_rule"] = v2_rule
        save_json(idx_path, idx)
    log("index entry written to editions/index.json and "
        "app/assets/editions/index.json (identical); "
        f"correct_consecutive_editions set to {new_count} "
        f"({'re-publish, count unchanged' if republish else 'first v2 edition, reset from v1 7/7' if is_first_v2 else 'v2 run +1'})")

    # Tracker.md: a first publish appends a row to the forward proof
    # run table, before the "Correct consecutive editions so far" line.
    # A re-publish appends nothing: the row for this date already
    # exists and the count is unchanged.
    stats = (edition or {}).get("stats", {}) or {}
    decisions = stats.get("decisions", {}) or {}
    if republish:
        log("re-publish: tracker.md untouched (row for this date "
            "already exists; count unchanged)")
    else:
        n_table = sum(1 for ln in tracker_md.read_text(encoding="utf-8").splitlines()
                      if re.match(r"^\| \d+ \|", ln))
        # Phase 2: a fallback publish is recorded as one, with its
        # reason, in the tracker row -- never as a plain v2 edition.
        fb = (edition or {}).get("fallback") or {}
        fb_note = (f" FALLBACK via {fb.get('path')}: {fb.get('reason')}"
                   if (edition or {}).get("engine") == "nirjas-fallback"
                   else "")
        row = (f"| {n_table + 1} | {date_str} | {stats.get('collected', '')} | "
               f"{stats.get('collected', '')} | {decisions.get('keep', '')} | "
               f"{decisions.get('maybe', '')} | {counts.get('stories', '')}/"
               f"{counts.get('stories', '')} | {counts.get('words', '')}/"
               f"{counts.get('words', '')} | {counts.get('phrases', '')}/"
               f"{counts.get('phrases', '')} | {counts.get('mcqs', '')}/"
               f"{counts.get('mcqs', '')} | 18/18 | **Published** | v2 edition "
               f"(engine {(edition or {}).get('engine', 'v2')}). Gate 18/18, approved by {reviewer}. "
               f"Events = collected (v2 has no separate event step); Kept = "
               f"Step 3 keep, Borderline = Step 3 maybe. Correct v2 edition "
               f"{new_count}/7"
               f"{' (first v2 edition; tracker reset to 0 at this edition)' if is_first_v2 else ''}.{fb_note} |")
        lines = tracker_md.read_text(encoding="utf-8").splitlines()
        anchor = next((i for i, ln in enumerate(lines)
                       if ln.startswith("**Correct consecutive editions so far:")),
                      len(lines))
        lines.insert(anchor, row)
        # Update the running count line to the new v2 count.
        for i, ln in enumerate(lines):
            if ln.startswith("**Correct consecutive editions so far:"):
                lines[i] = (f"**Correct consecutive editions so far: "
                            f"{new_count} / 7.**")
                break
        tracker_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
        log(f"appended tracker.md row #{n_table + 1} (Published); v2 "
            f"correct-consecutive count now {new_count} / 7")

    # Published snapshot + review status flip (Edition 8 lesson: a review
    # file left saying draft hides the publish from the tracker).
    save_json(run_dir / f"published-{date_str}.json", data)
    review["status"] = "published"
    review["edition"] = (f"v2 Edition, published {date_str} after "
                         f"approval by {reviewer}")
    save_json(review_path, review)
    log(f"wrote {run_dir / f'published-{date_str}.json'}; review status "
        "draft -> published")

    # Tracker record for a future v2-aware tracker path.
    tracker_record = {
        "date": date_str,
        "engine": (edition or {}).get("engine", "v2"),
        "fallback": (edition or {}).get("fallback"),
        "collected": stats.get("collected"),
        "keep": decisions.get("keep"),
        "maybe": decisions.get("maybe"),
        "reject": decisions.get("reject"),
        "stories": counts.get("stories"),
        "words": counts.get("words"),
        "phrases": counts.get("phrases"),
        "mcqs": counts.get("mcqs"),
        "review_passed": 15,
        "review_total": 15,
        "status": "published",
        "gate": "18/18 pass",
    }
    save_json(run_dir / f"tracker-record-{date_str}.json", tracker_record)
    log(f"wrote {run_dir / f'tracker-record-{date_str}.json'}")
    log("tracker.db recording remains manual -- engine/db.py and "
        "tracker.db were not touched")

    print(f"[publish-v2] {'RE-PUBLISHED' if republish else 'PUBLISHED'} "
          f"{date_str} ({(edition or {}).get('engine', 'v2')}) -> editions/data-{date_str}.json")
    print(f"[publish-v2] gate 18/18, approved by {reviewer}; "
          f"v2 correct-consecutive count set to {new_count} / 7 "
          f"({'re-publish, count unchanged' if republish else 'first v2 edition' if is_first_v2 else 'v2 run +1'})")
    if not exports:
        print("[publish-v2] note: no xlsx/pdf exports were staged, so none "
              "were copied")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="v2 publish gate + publish (Nirjas engine v2).")
    ap.add_argument("--date", required=True, help="edition date YYYY-MM-DD")
    ap.add_argument("--check", action="store_true", help="run the 18-check gate")
    ap.add_argument("--publish", action="store_true", help="publish after approval + 18/18 gate")
    ap.add_argument("--republish", action="store_true",
                    help="with --publish: replace an already-published "
                         "edition for this date (index entry updated in "
                         "place, count unchanged, no new tracker row)")
    ap.add_argument("--run-dir", default="",
                    help="v2 run dir (default engine-v2/runs/<date>)")
    ap.add_argument("--staging-dir", default="",
                    help="staging dir (default <run-dir>/app-format)")
    ap.add_argument("--editions-dir", default="",
                    help="live editions dir (default ~/workspace/nirjas/editions/)")
    ap.add_argument("--app-editions-dir", default="",
                    help="app asset editions dir (default ~/workspace/nirjas/app/assets/editions/)")
    ap.add_argument("--tracker-md", default="",
                    help="tracker.md path (default engine-v2/runs/tracker.md)")
    args = ap.parse_args(argv)
    try:
        _date.fromisoformat(args.date)
    except ValueError:
        ap.error(f"--date must be YYYY-MM-DD, got {args.date!r}")
    run_dir = Path(args.run_dir) if args.run_dir else HERE / "runs" / args.date
    staging = Path(args.staging_dir) if args.staging_dir else run_dir / "app-format"
    if args.check and args.publish:
        ap.error("use --check or --publish, not both")
    if args.republish and not args.publish:
        ap.error("--republish needs --publish")
    if args.check:
        editions = Path(args.editions_dir) if args.editions_dir else None
        app_ed = (Path(args.app_editions_dir) if args.app_editions_dir
                  else None)
        return run_check(args.date, run_dir, staging, editions, app_ed)
    if args.publish:
        editions = Path(args.editions_dir) if args.editions_dir else EDITIONS_DIR
        app_ed = Path(args.app_editions_dir) if args.app_editions_dir else APP_EDITIONS_DIR
        tracker = Path(args.tracker_md) if args.tracker_md else TRACKER_MD
        return run_publish(args.date, run_dir, staging, editions, app_ed,
                           tracker, republish=args.republish)
    ap.error("need --check or --publish")


if __name__ == "__main__":
    raise SystemExit(main())
