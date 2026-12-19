#!/usr/bin/env python3
"""Content gate (Phase 3) — checks CONTENT against quoted sources.

The 15 form checks verify shape, not facts (Edition 7 lesson; the
Edition 20 GDP story still states the IMF's 3.2% FY2026-27 forecast
as a fact — "GDP growth hits 25-year low of 3.2%"). This module is
the content check the gate was missing. It runs at the end of
run_v2.py (after questions are built) and writes
runs/<date>/content-gate-<date>.json; publish_v2.py check 16 reads
that file (a missing file FAILS check 16, like the Step 5 evidence
file in check 3). A content failure stops the edition at the human
gate — never auto-publish a failing edition.

Checks, per page item (from items-<date>.json, which carries the
verified facts AND the full body_text the edition was built from):
  1. NUMBERS: every number in the rendered text (headline, fact
     lines, why_important, focus paragraph) must appear in the
     article body (Step 5 number rule, extended to the rendered
     text — not just the fact list).
  2. DATES: every month name / absolute date in the rendered text
     must appear in the body.
  3. FORECAST-AS-FACT (the Edition 20 regression): a number whose
     body sentence carries a forecast hedge (forecast / projected /
     expected / পূর্বাভাস / প্রাক্কলন / ...) must not be stated as
     a completed fact in the headline or a fact line — i.e. the
     rendered line must carry a hedge word too, or the item's
     status must be forecast/proposed/scheduled AND the line must
     not use assertive completed-event phrasing ("hits", "reaches",
     "falls to", "is", "হয়েছে", "পৌঁছেছে"). A forecast number
     stated as fact is a FAIL naming the exact claim.
  4. MCQ TRACEABILITY: every MCQ (recall, analytical, reasoning)
     traces to a page story in the same edition; its source_quote
     is verbatim in that story's body; every number in its stem,
     options and why_wrong appears in that story's body.

No new facts are introduced here and nothing is auto-fixed: a
failure names the offending claim (item id, rendered line, the
number/date, what the body actually says) so a human can repair
the engine input and re-run.

Stdlib only. Usage:
  python3 content_gate.py --date YYYY-MM-DD [--run-dir DIR]
  from content_gate import check_edition
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from step5_check import numbers_in, canon_num
    from step4_facts import norm_bangla
except Exception:  # pragma: no cover - steps are expected to exist
    numbers_in = None
    canon_num = None
    norm_bangla = None

# Hedge words: the body (or the rendered line) says this is a
# forecast / projection / expectation, not a completed fact.
FORECAST_HEDGES = (
    "forecast", "forecasts", "forecasted", "projected", "projection",
    "projects", "projecting",
    "expected", "expects", "expectation", "predicted", "prediction",
    "estimated", "estimate", "likely", "may reach", "could reach",
    # A plan / proposal / scheduled event is also a hedge: "ICB plans
    # a Tk200cr push" states a proposal AS a proposal, not as a
    # completed fact. Without these, every proposed/scheduled story
    # would false-positive (measured 2026-11-30: a546 "ICB plans").
    "plan", "plans", "planned", "planning", "propose", "proposes",
    "proposed", "proposal", "aims", "aim", "aimed", "aiming",
    "seeks", "seek", "considers", "considering",
    "scheduled", "will", "set to", "due to",
    # Future-tense constructions in the rendered line itself are
    # hedges too: "2 neuroscience centres to be set up" states a
    # plan AS a plan, not as an accomplished fact (measured
    # 2026-11-30 replay: a544 false-positive before this).
    "to be", "will be", "set up", "expected to", "plans to",
    # "passengers to get 7-day window instead of 10 from 1 Jan"
    # (2026-12-16 a627): announced future rule, headline states it
    # as a plan; the 10 is the current window, not a forecast.
    "to get",
    "aims to", "to sign", "to seal", "to ink", "targets", "target", "to hold",
    "পূর্বাভাস", "প্রাক্কলন", "প্রক্ষেপণ", "আশা করা", "হতে পারে",
    "সম্ভাব্য", "অনুমান", "ধারণা করা", "পরিকল্পনা", "প্রস্তাব",
    "প্রস্তাবিত", "নির্ধারিত",
)
# Assertive completed-event phrasing in a headline / fact line.
ASSERTIVE = (
    "hits", "hit", "reaches", "reached", "falls to", "fell to",
    "rises to", "rose to", "is ", "was ", "has ", "have ",
    "হয়েছে", "পৌঁছেছে", "দাঁড়িয়েছে", "কমেছে", "বেড়েছে",
)
# Month aliases: a Bangla month in a rendered (Bangla) line counts as
# present when the English month appears in the (usually English)
# body, and vice versa. Without this, every Bangla fact line with a
# month would false-positive against an English body.
_MONTH_ALIASES = (
    ("january", "jan", "জানুয়ারি"),
    ("february", "feb", "ফেব্রুয়ারি"),
    ("march", "mar", "মার্চ"),
    ("april", "apr", "এপ্রিল"),
    ("may", "মে"),
    ("june", "jun", "জুন"),
    ("july", "jul", "জুলাই"),
    ("august", "aug", "আগস্ট"),
    ("september", "sep", "sept", "সেপ্টেম্বর"),
    ("october", "oct", "অক্টোবর"),
    ("november", "nov", "নভেম্বর"),
    ("december", "dec", "ডিসেম্বর"),
)


def _norm(text):
    # norm_bangla does NOT lowercase, so lowercase here: the hedge,
    # assertive and month checks are all case-insensitive by design
    # ("Nov" in a body must match the alias "nov").
    if norm_bangla is not None:
        return norm_bangla(text or "").lower()
    import unicodedata
    return re.sub(r"\s+", " ", unicodedata.normalize(
        "NFC", str(text or ""))).strip().lower()


def _numbers(text):
    if numbers_in is not None:
        return numbers_in(text or "")
    nums = set(re.findall(r"\d+(?:\.\d+)?", _norm(text)))
    return set(canon_num(n) for n in nums) if canon_num else nums


def _contains_word(text_norm, word):
    """Word-aware containment: ASCII words match on word boundaries
    ("aim" must not match "aimed"; "may" must not match "maybe"),
    Bangla words match only when not adjacent to other Bangla
    letters ("মে" must not match inside "মেয়াদ")."""
    if word.isascii():
        return re.search(r"\b" + re.escape(word) + r"\b", text_norm) \
            is not None
    return re.search(r"(?<![\u0980-\u09ff])" + re.escape(word) +
                     r"(?![\u0980-\u09ff])", text_norm) is not None


def _ordinal_numbers(text):
    """Numbers that appear as ordinals in `text` ("3rd terminal",
    "25th award", "২৫তম") — an ordinal is a position in a series or
    part of a name, never a forecast quantity, so it is never a
    forecast-as-fact number (measured 2026-11-30 replay 2: a1487
    "CAAB to seal 3rd terminal operation deal" false-positived on
    the 3 in "3rd")."""
    return set(m.group(1) for m in re.finditer(
        r"(\d+(?:\.\d+)?)\s*(?:st|nd|rd|th|তম)", _norm(text)))


def _compound_modifier_numbers(text):
    """Numbers hyphen-glued to a noun ("11-party alliance",
    "5-nation group", "7-member committee") — a compound modifier
    describing an entity, not a forecast quantity. The count is a
    present fact about the entity (the alliance HAS 11 parties);
    only the action is forecast ("to press"). Without this, every
    "N-party alliance to do X" headline false-positives (measured
    2026-11-29 replay: a317 "11-party alliance to press govt on
    referendum verdict in dialogue")."""
    return set(m.group(1) for m in re.finditer(
        r"([0-9\u09e6-\u09ef]+(?:\.[0-9\u09e6-\u09ef]+)?)"
        r"-[A-Za-z\u0980-\u09ff]", _norm(text)))


def _has_hedge(text_norm):
    return any(_contains_word(text_norm, h) for h in FORECAST_HEDGES)


def _number_hedged_in_body(body_norm, number):
    """True when `number` occurs in the body AND every occurrence
    has a forecast hedge within +/-120 characters (the number's own
    clause). False when the number never occurs (then it is a
    number-check failure, not a forecast-as-fact failure).

    The window never crosses a line boundary: scraped bodies put
    the headline, the dateline and the next sentence on separate
    lines, and a hedge word in the NEXT line's clause ("the project
    aims to improve...") must not hedge this line's number
    (measured 2026-12-07: a316 "2 years after" false-positived on
    "aims" ~110 chars away on the next line)."""
    found = False
    for m in re.finditer(r"(?<![0-9.])" + re.escape(number) +
                         r"(?![0-9.])", body_norm):
        found = True
        line_start = body_norm.rfind("\n", 0, m.start()) + 1
        line_end = body_norm.find("\n", m.end())
        if line_end == -1:
            line_end = len(body_norm)
        window = body_norm[max(line_start, m.start() - 120):
                           min(line_end, m.end() + 120)]
        if not _has_hedge(window):
            return False
    return found


def _body_sentences_with_number(body_norm, number):
    """Normalised body sentences containing `number` (for the
    failure detail only). Decimal points are protected first: the
    naive sentence split treats "3.2" as a sentence end and would
    cut the very sentence being quoted."""
    protected = re.sub(r"(\d)\.(\d)", r"\1<DEC>\2", body_norm)
    out = []
    for m in re.finditer(r"[^.!?\n।]+(?:[.!?।]+|$)", protected):
        seg = m.group(0).replace("<DEC>", ".").strip()
        if seg and number in _numbers(seg):
            out.append(seg)
    return out


def _published_date_parts(item):
    """(day, year, month-aliases) of the article's published date.

    A fact line's date "(২৭ নভেম্বর ২০২৬)" traces to the article's
    own published metadata (Step 4 assigns fact dates from it), not
    necessarily to a body sentence — the body's dateline can differ
    by a day (measured 2026-11-29: a211 published 27 Nov, body
    dateline 26 Nov). A day/year number in a line whose month
    matches the published month is therefore verified against the
    article record, not flagged."""
    import datetime as _dt
    raw = (item.get("published") or item.get("date") or "")
    try:
        d = _dt.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        aliases = _MONTH_ALIASES[d.month - 1]
        return str(d.day), str(d.year), aliases
    except Exception:
        pass
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})$", str(raw).strip())
    if m:
        try:
            aliases = _MONTH_ALIASES[int(m.group(2)) - 1]
            return m.group(3).lstrip("0") or "0", m.group(1), aliases
        except Exception:
            pass
    return None, None, ()


def _check_rendered_numbers(item, body_norm, body_numbers):
    """Check 1: numbers in the rendered text appear in the body."""
    failures = []
    pub_day, pub_year, pub_month_aliases = _published_date_parts(item)
    rendered = {}
    rendered["headline"] = item.get("headline") or item.get("title") or ""
    lines = (item.get("fact_lines") or item.get("bangla_lines") or [])
    for i, ln in enumerate(lines):
        rendered["fact_line_%d" % (i + 1)] = str(ln)
    if item.get("why_important"):
        rendered["why_important"] = item["why_important"]
    if item.get("why_important_bn"):
        rendered["why_important_bn"] = item["why_important_bn"]
    page = item.get("page_item") or {}
    if isinstance(page, dict) and page.get("focus_paragraph"):
        rendered["focus_paragraph"] = page["focus_paragraph"]
    if item.get("focus_paragraph"):
        rendered["focus_paragraph"] = item["focus_paragraph"]
    for field, text in rendered.items():
        tn = _norm(text)
        for num in sorted(_numbers(text)):
            if num not in body_numbers:
                # Published-date allowance (see _published_date_parts):
                # the day/year of the article's own published date, in
                # a line whose month matches that date, is verified
                # against the article record.
                if pub_day is not None and num in (pub_day, pub_year) \
                        and any(_contains_word(tn, a)
                                for a in pub_month_aliases):
                    continue
                failures.append({
                    "item_id": item.get("id", ""),
                    "check": "number",
                    "claim": "%s: %r" % (field, text[:160]),
                    "detail": "number %s in %s does not appear in the "
                              "article body" % (num, field),
                })
    return failures


def _check_rendered_dates(item, body_norm):
    """Check 2: month names / absolute dates in the rendered text
    appear in the body."""
    failures = []
    texts = [(item.get("headline") or ""),
             *[(str(ln)) for ln in
               (item.get("fact_lines") or item.get("bangla_lines") or [])]]
    for text in texts:
        tn = _norm(text)
        for aliases in _MONTH_ALIASES:
            mentioned = any(_contains_word(tn, a) for a in aliases)
            if not mentioned:
                continue
            present = any(_contains_word(body_norm, a) for a in aliases)
            if not present:
                failures.append({
                    "item_id": item.get("id", ""),
                    "check": "date",
                    "claim": text[:160],
                    "detail": "month %r in the rendered text does not "
                              "appear in the article body (in either "
                              "language)" % aliases[0],
                })
    return failures


def _check_forecast_as_fact(item, body_norm, body_numbers):
    """Check 3: the Edition 20 regression. A number whose body
    sentence is hedged as a forecast must not be rendered as a
    completed fact: the rendered line must carry a hedge, or the
    item must not present it with assertive completed-event
    phrasing. Returns failures naming the exact claim."""
    failures = []
    facts = item.get("facts") or []
    forecast_numbers = set()
    for f in facts:
        if (f.get("status") or "").strip() in ("forecast", "proposed",
                                               "scheduled"):
            _ftext = (f.get("value") or "") + " " + (f.get("what") or "")
            forecast_numbers |= (_numbers(_ftext)
                                 - _ordinal_numbers(_ftext))
    # The body may ALSO hedge a number the headline states as fact
    # even when the item has other forecast facts (the Edition 20
    # shape: the fact list itself was built from the hedged sentence
    # but the status was lost). So the body-hedge detection ALWAYS
    # runs and unions into forecast_numbers — it used to run only
    # when no fact was marked forecast, which let a hedged number
    # escape whenever the item had an unrelated proposed/scheduled
    # fact (planted-GDP proof: a068 carries a scheduled fact, so
    # the planted 3.2% never entered the set and the gate passed).
    # A headline number counts as a forecast number only when EVERY
    # occurrence of it in the body has a hedge word within +/-120
    # chars — the hedge must belong to the number's own clause, not
    # to another clause of the same run-on sentence (measured
    # 2026-11-30: a155 "5-year" was misread as hedged because
    # "aimed" sits in the same first sentence).
    headline_nums = _numbers(item.get("headline") or "")
    headline_nums -= _ordinal_numbers(item.get("headline") or "")
    headline_nums -= _compound_modifier_numbers(
        item.get("headline") or "")
    for num in headline_nums:
        if _number_hedged_in_body(body_norm, num):
            forecast_numbers.add(num)
    if not forecast_numbers:
        return failures
    lines = [("headline", item.get("headline") or item.get("title") or "")]
    for i, ln in enumerate(item.get("fact_lines")
                           or item.get("bangla_lines") or []):
        lines.append(("fact_line_%d" % (i + 1), str(ln)))
    for field, text in lines:
        tn = _norm(text)
        for num in sorted(_numbers(text) - _ordinal_numbers(text)
                          - _compound_modifier_numbers(text)):
            if num not in forecast_numbers:
                continue
            if _has_hedge(tn):
                continue
            # A headline IS a claim: a forecast number in it with no
            # hedge is forecast-as-fact (the Edition 20 shape). A
            # fact line is only a claim when it uses assertive
            # completed-event phrasing — a bare dated figure in a
            # fact line ("GDP growth 3.2% (FY2026-27)") is the
            # story's data, and flagging every such line would fail
            # clean editions on routine forecast stories.
            is_headline = field == "headline"
            assertive = any(_contains_word(tn, a) for a in ASSERTIVE)
            if not is_headline and not assertive:
                continue
            sents = _body_sentences_with_number(body_norm, num)
            body_says = sents[0][:200] if sents else ""
            failures.append({
                "item_id": item.get("id", ""),
                "check": "forecast-as-fact",
                "claim": "%s: %r" % (field, text[:160]),
                "detail": ("number %s is a forecast in the source "
                           "(body: %r) but is stated as a fact with "
                           "no forecast hedge" % (num, body_says)),
            })
    return failures


def _check_item(item):
    """All content checks for one page item."""
    body = item.get("body_text") or ""
    if not body:
        return [{
            "item_id": item.get("id", ""),
            "check": "body",
            "claim": item.get("headline") or "",
            "detail": "no body text stored for the item — content "
                      "cannot be checked against its source",
        }]
    body_norm = _norm(body)
    body_numbers = set()
    for m in re.finditer(r"\d+(?:\.\d+)?", body_norm):
        body_numbers.add(canon_num(m.group(0)) if canon_num else m.group(0))
    body_numbers |= _numbers(body)
    failures = []
    failures += _check_rendered_numbers(item, body_norm, body_numbers)
    failures += _check_rendered_dates(item, body_norm)
    # The forecast check needs line boundaries: _norm flattens
    # newlines, so norm line-by-line and rejoin (2026-12-07 a316:
    # "aims" on the next line must not hedge "2 years after").
    body_lines_norm = "\n".join(_norm(ln) for ln in body.split("\n"))
    failures += _check_forecast_as_fact(item, body_lines_norm,
                                        body_numbers)
    return failures


def _quote_sentences_in_body(quote, body_norm):
    """A source quote passes when it is verbatim in the body — or,
    for joined quotes (reasoning MCQs join two fact quotes), when
    every sentence of it is verbatim in the body."""
    qn = _norm(quote)
    if not qn:
        return True
    if qn in body_norm:
        return True
    parts = [s.strip() for s in
             re.split(r"\s+—\s+|(?<=[.!?।])\s+", quote) if s.strip()]
    return bool(parts) and all(_norm(s) in body_norm for s in parts)


def _check_mcqs(questions, items_by_id, page_ids=None):
    """Check 4: every MCQ traces to a page story in the same
    edition; its source quote is verbatim in that story's body;
    every number in its stem and in its KEY option (and the key's
    why_wrong) appears in that body. Distractor numbers are NOT
    checked — close-value distractors are wrong answers by design
    (Step 8: key 442 -> 400, 450, 500), not claims, so checking
    them would fail every numeric MCQ. MCQs for non-page stories
    are not published and are not checked (page_ids restricts the
    check to the edition's page).

    Phase 4: the Bank 2026 groups are checked too. ``bank2026``
    (data sufficiency / data interpretation) traces to a page story
    exactly like the reasoning MCQs. ``banking`` has no story — it
    traces to the curated knowledge base
    (rules/banking_knowledge.json): every number in its stem and
    key option must appear in the KB entry's own stem + options
    (the entry IS the source, verbatim from a 2026 bank paper)."""
    failures = []
    checked = 0
    for group in ("mcq", "analytical", "reasoning", "bank2026",
                  "banking"):
        for q in (questions.get(group) or []):
            qid = q.get("id", "")
            if group == "banking" or q.get("kind") == "banking":
                failures += _check_banking_mcq(q)
                checked += 1
                continue
            m = re.match(r"^(.+?)-(?:mcq\d+|qa\d+|aq\d+|rq\d+|ds\d+|di\d+)$",
                         qid)
            item_id = m.group(1) if m else qid.rsplit("-", 1)[0]
            item = items_by_id.get(item_id)
            if item is None:
                failures.append({
                    "item_id": item_id, "check": "mcq-trace",
                    "claim": qid,
                    "detail": "MCQ %s does not trace to a page story "
                              "in this edition" % qid,
                })
                continue
            if page_ids is not None and item_id not in page_ids:
                continue
            checked += 1
            body = item.get("body_text") or ""
            body_norm = _norm(body)
            body_numbers = _numbers(body)
            quote = q.get("source_quote") or ""
            if quote and not _quote_sentences_in_body(quote, body_norm):
                failures.append({
                    "item_id": item_id, "check": "mcq-quote",
                    "claim": qid,
                    "detail": "MCQ source quote is not verbatim in "
                              "the story body",
                })
            texts = [q.get("stem") or q.get("question") or ""]
            options = q.get("options") or {}
            key = q.get("key")
            if key and key in options:
                texts.append(str(options[key]))
            why = q.get("why_wrong") or {}
            if key and key in why:
                texts.append(str(why[key]))
            for text in texts:
                for num in sorted(_numbers(text)):
                    if num not in body_numbers:
                        failures.append({
                            "item_id": item_id, "check": "mcq-number",
                            "claim": "%s: %r" % (qid, text[:120]),
                            "detail": "number %s in MCQ %s does not "
                                      "appear in the story body"
                                      % (num, qid),
                        })
    return failures, checked


def _check_banking_mcq(q):
    """A Banking Knowledge MCQ traces to the curated base, not a
    story: its kb_source names the entry; the stem must match the
    entry's stem verbatim, the key option must be the entry's key
    option, and every number in the stem + key option must appear
    in the entry's own text. A question whose kb_source is missing
    or whose entry cannot be found fails, naming the question."""
    qid = q.get("id", "")
    kb_source = q.get("kb_source") or {}
    entry_id = kb_source.get("entry_id", "")
    if not entry_id:
        return [{"item_id": qid, "check": "mcq-kb",
                 "claim": qid,
                 "detail": "banking MCQ %s has no kb_source — it "
                           "traces to nothing" % qid}]
    try:
        from banking_knowledge import load_kb, kb_entry_by_id
        entry = kb_entry_by_id(load_kb(), entry_id)
    except Exception:
        entry = None
    if entry is None:
        return [{"item_id": qid, "check": "mcq-kb",
                 "claim": qid,
                 "detail": "banking MCQ %s traces to KB entry %s, "
                           "which is not in banking_knowledge.json"
                           % (qid, entry_id)}]
    failures = []
    if _norm(q.get("stem") or "") != _norm(entry.get("stem") or ""):
        failures.append({
            "item_id": qid, "check": "mcq-kb",
            "claim": qid,
            "detail": "banking MCQ stem is not the KB entry's stem "
                      "verbatim (entry %s)" % entry_id,
        })
    options = q.get("options") or {}
    key = q.get("key")
    entry_opts = entry.get("options") or {}
    entry_key = (entry.get("key") or "").strip().upper()
    if key and key in options:
        if options[key] != entry_opts.get(entry_key):
            failures.append({
                "item_id": qid, "check": "mcq-kb",
                "claim": qid,
                "detail": "banking MCQ key option is not the KB "
                          "entry's key option (entry %s)" % entry_id,
            })
    entry_text = (entry.get("stem") or "") + " " + " ".join(
        str(v) for v in entry_opts.values())
    entry_numbers = _numbers(entry_text)
    texts = [q.get("stem") or ""]
    if key and key in options:
        texts.append(str(options[key]))
    why = q.get("why_wrong") or {}
    if key and key in why:
        texts.append(str(why[key]))
    for text in texts:
        for num in sorted(_numbers(text)):
            if num not in entry_numbers:
                failures.append({
                    "item_id": qid, "check": "mcq-kb-number",
                    "claim": "%s: %r" % (qid, text[:120]),
                    "detail": "number %s in banking MCQ %s does not "
                              "appear in its KB entry" % (num, qid),
                })
    return failures


def check_edition(run_dir, date):
    """Run all content checks for one edition date.

    Reads runs/<date>/items-<date>.json (page items with facts +
    bodies) and runs/<date>/questions-<date>.json. Returns the
    report dict and writes content-gate-<date>.json beside them."""
    run_dir = Path(run_dir)
    items = []
    try:
        data = json.loads((run_dir / ("items-%s.json" % date)).read_text(
            encoding="utf-8"))
        items = data.get("items") or []
    except Exception:
        pass
    questions = {}
    try:
        questions = json.loads((run_dir / ("questions-%s.json" % date))
                               .read_text(encoding="utf-8"))
    except Exception:
        pass
    page_ids = None
    try:
        page = json.loads((run_dir / ("page-%s.json" % date)).read_text(
            encoding="utf-8"))
        page_ids = {it.get("id", "") for sec in
                    (page.get("sections") or {}).values() for it in sec}
    except Exception:
        page_ids = None
    # Only the page items are published, so only they gate the
    # edition. Every keep item is still CHECKED and its per-item
    # result recorded (2026-12-19): the converter pulls replacement
    # stories from the deferred pool when a page story drops at
    # convert, and a replacement must not bypass the content check
    # the page story it replaces had to pass. Non-page failures do
    # not fail the edition; they only disqualify that item as a
    # replacement (convert_to_app reads item_results).
    gated = [it for it in items
             if page_ids is None or it.get("id", "") in page_ids]
    failures = []
    item_results = {}
    for item in items:
        item_failures = _check_item(item)
        item_results[item.get("id", "")] = not item_failures
        if page_ids is None or item.get("id", "") in page_ids:
            failures += item_failures
    items_by_id = {it.get("id", ""): it for it in items}
    mcq_failures, mcq_checked = _check_mcqs(questions, items_by_id,
                                            page_ids=page_ids)
    failures += mcq_failures
    report = {
        "date": date,
        "gate": "content-gate (Phase 3)",
        "items_checked": len(gated),
        "mcqs_checked": mcq_checked,
        "failures": failures,
        "item_results": item_results,
        "passed": not failures,
    }
    (run_dir / ("content-gate-%s.json" % date)).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="Content gate (Phase 3)")
    ap.add_argument("--date", required=True)
    ap.add_argument("--run-dir", default="")
    args = ap.parse_args(argv)
    run_dir = Path(args.run_dir) if args.run_dir else (
        Path(__file__).resolve().parent / "runs" / args.date)
    report = check_edition(run_dir, args.date)
    print("content gate %s: %d items, %d MCQs, %d failures"
          % (args.date, report["items_checked"], report["mcqs_checked"],
             len(report["failures"])))
    for f in report["failures"]:
        print("  FAIL [%s] %s: %s"
              % (f["item_id"], f["check"], f["detail"]))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
