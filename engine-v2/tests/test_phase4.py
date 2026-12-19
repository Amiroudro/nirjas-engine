#!/usr/bin/env python3
"""Phase 4 regression tests — learning loop, contract, Bank 2026,
cross-language dedupe, lexicon fixes, bodies cache, GK growth.

Deterministic, no network. Run from engine-v2/:

    python3 tests/test_phase4.py [--test <name>]

The learning loop invokes this file with --test <name> to re-run a
single correction's regression test. Every named test must print
"PASS <name>" on success and exit 0; a failure prints "FAIL <name>"
and the suite exits 1.

Fixtures are synthetic except where a test says otherwise:
  - gdp_forecast_as_fact plants a GDP item + question in a temp dir.
  - edition24_words_enriched reads the real replay vocab file
    runs/<date>/vocab-<date>.json (env NIRJAS_LOOP_DATE, default
    2026-11-30) — the live Edition 24 file itself predates the fix,
    so the replay vocab is the honest target.
  - contract_validator builds a minimal valid edition in memory.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))

from step3_decide import decide
from step4_facts import extract_facts, _make_what
from step7_page import build_page
from event_fingerprint import fingerprint, dedupe_ranked
from step8_questions import (data_sufficiency_question_for_item,
                             data_interpretation_question_for_item)
from banking_knowledge import load_kb, banking_questions
from step1_collect import fetch_bodies_for_mains, save_bodies_cache, load_bodies_cache
from learning_loop import load_corrections, validate_record, verify_all
from contract import validate_contract, CONTRACT_VERSION
import content_gate
import learning_module

CHECKS = [0, 0]


def check(cond, name, detail=""):
    CHECKS[0] += 1
    if cond:
        CHECKS[1] += 1
        print("  PASS %s" % name)
    else:
        print("  FAIL %s %s" % (name, detail))
    return cond


# ------------------------------------------------------------------ #
# 1. GDP forecast as fact (learning-loop correction 1)
# ------------------------------------------------------------------ #
def test_gdp_forecast_as_fact():
    """A forecast stated as fact fails the content gate naming 3.2%;
    the hedged version passes."""
    date = "2026-11-26"
    with tempfile.TemporaryDirectory() as td:
        run_dir = Path(td)
        item = {
            "id": "t-gdp", "headline": "GDP growth hits low of 3.2%",
            "summary": "GDP growth hits low of 3.2%",
            "body_text": "The IMF forecasts GDP growth of 3.2 percent for "
                         "FY2026-27, which if realised would be the "
                         "lowest in 37 years.",
            "body_error": "",
            "facts": [{"what": "GDP growth", "value": "3.2",
                       "unit": "%", "date": "FY2026-27",
                       "status": "forecast",
                       "quote": "The IMF forecasts GDP growth of 3.2 percent "
                                "for FY2026-27, which if realised would be "
                                "the lowest in 37 years.",
                       "fact_id": "t-gdp-f1"}],
            "question_status": "new",
        }
        (run_dir / f"items-{date}.json").write_text(
            json.dumps({"items": [item]}, ensure_ascii=False), encoding="utf-8")
        (run_dir / f"page-{date}.json").write_text(
            json.dumps({"date": date, "sections": {"news": [item]}},
                       ensure_ascii=False), encoding="utf-8")
        (run_dir / f"questions-{date}.json").write_text(
            json.dumps({"mcq": [{"id": "t-gdp-mcq1",
                                 "stem": "The IMF forecasts GDP growth "
                                 "of ____ percent for FY2026-27.",
                                 "options": {"ক": "3.2", "খ": "3.4",
                                             "গ": "4", "ঘ": "6.5"},
                                 "key": "ক",
                                 "source_quote": "The IMF forecasts GDP "
                                 "growth of 3.2 percent for FY2026-27, "
                                 "which if realised would be the lowest "
                                 "in 37 years.",
                                 "why_wrong": {"ক": "সঠিক উত্তর — উৎসের "
                                 "উদ্ধৃতিতে এই তথ্যই আছে।",
                                 "খ": "ভুল — উৎসের সংখ্যা এর চেয়ে "
                                 "আলাদা; সঠিক সংখ্যা 3.2।",
                                 "গ": "ভুল — উৎসের সংখ্যা এর চেয়ে "
                                 "আলাদা; সঠিক সংখ্যা 3.2।",
                                 "ঘ": "ভুল — উৎসের সংখ্যা এর চেয়ে "
                                 "আলাদা; সঠিক সংখ্যা 3.2।"},
                                 "fact_id": "t-gdp-f1",
                                 "kind": "recall",
                                 "checked": True}],
                        "analytical": [], "reasoning": []},
                       ensure_ascii=False), encoding="utf-8")
        result = content_gate.check_edition(run_dir, date)
        f1 = result.get("failures") or []
        ok1 = check(len(f1) == 1 and "3.2" in f1[0]["detail"],
                    "planted forecast-as-fact fails gate naming 3.2%",
                    "failures=%s" % (f1,))
        # Hedged headline: same facts, headline states the forecast.
        item["headline"] = "IMF forecasts GDP growth of 3.2% for FY2026-27"
        item["summary"] = item["headline"]
        (run_dir / f"items-{date}.json").write_text(
            json.dumps({"items": [item]}, ensure_ascii=False), encoding="utf-8")
        (run_dir / f"page-{date}.json").write_text(
            json.dumps({"date": date, "sections": {"news": [item]}},
                       ensure_ascii=False), encoding="utf-8")
        fails2 = content_gate.check_edition(run_dir, date)
        ok2 = check(fails2.get("passed") is True
                    and not (fails2.get("failures") or []),
                    "hedged forecast headline passes gate",
                    "result=%s" % (fails2,))
    return ok1 and ok2


# ------------------------------------------------------------------ #
# 2. Edition 24 words enriched (learning-loop correction 2)
# ------------------------------------------------------------------ #
def test_edition24_words_enriched():
    date = os.environ.get("NIRJAS_LOOP_DATE", "2026-11-30")
    path = ENGINE / "runs" / date / f"vocab-{date}.json"
    ok_exists = check(path.exists(), "replay vocab file exists",
                      str(path))
    if not ok_exists:
        return False
    data = json.loads(path.read_text(encoding="utf-8"))
    words = data.get("words", [])
    ok_n = check(len(words) == 20, "vocab has 20 words",
                 "got %d" % len(words))
    blank = [w.get("Headword / phrase", "?") for w in words
             if not (w.get("IPA") or "").strip()
             or not (w.get("Synonyms") or "").strip()
             or not (w.get("Collocations / patterns") or "").strip()]
    ok_fields = check(not blank,
                      "every word has IPA + synonyms + collocations",
                      "blank: %s" % blank)
    return ok_n and ok_fields


# ------------------------------------------------------------------ #
# 3. _make_what must not eat a year (learning-loop correction 3)
# ------------------------------------------------------------------ #
def test_make_what_token():
    w = _make_what("According to a 2025 report cited by the Institute",
                   "5", "", "")
    ok1 = check("2025" in w, "year 2025 survives _make_what",
                "got %r" % w)
    ok2 = check("5" not in w.replace("2025", ""),
                "standalone 5 still removed", "got %r" % w)
    return ok1 and ok2


# ------------------------------------------------------------------ #
# 4. Compound modifier values (learning-loop correction 4)
# ------------------------------------------------------------------ #
def test_compound_modifier_value():
    article = {
        "id": "t-comp", "headline": "11-party alliance unveils plan",
        "summary": "The 11-party alliance announced a 5-year trade deal.",
        "body_text": "The 11-party alliance announced a 5-year trade deal "
                     "worth Tk 200 crore on 30 November 2026. The deal "
                     "covers 12 sectors.",
        "body_error": "",
    }
    facts = extract_facts(article)["facts"]
    bad = [f for f in facts if f.get("value") in ("11", "5")]
    ok = check(not bad, "no fact takes 11 or 5 from a compound modifier",
               "facts=%s" % facts)
    good = [f for f in facts if f.get("value") in ("200", "12")]
    ok2 = check(bool(good), "real values (200 crore, 12 sectors) still "
                "extracted", "facts=%s" % facts)
    return ok and ok2


# ------------------------------------------------------------------ #
# 4b. Time numbers and borrowed "planned" (learning-loop correction 5)
# ------------------------------------------------------------------ #
def test_time_number_planned_status():
    # a236, Edition 27 (3 Dec 2026): the Rooppur arrival quote.
    # The old extractor took "6" out of "6am" as a value and marked
    # it "scheduled" because the quote says "planned fuel imports"
    # — the arrival itself happened on 1 Dec at 6am. The content
    # gate rightly failed the edition on the forecast-as-fact.
    article = {
        "id": "t-a236", "headline": "Rooppur gets final uranium "
        "shipment, secures 2 years' fuel for both units",
        "summary": "Rooppur gets final uranium shipment.",
        # published date set, as in the real item: without it the
        # date-span exclusion does not apply and "23"/"17" become
        # values, which is not the shape the morning's run had.
        "published": "2026-12-02T10:52:38+06:00",
        "body_text": "The latest consignment reached the project site "
                     "in Pabna at 6am today (1 December), completing "
                     "the planned fuel imports for Unit 2's initial "
                     "loading and Unit 1's first refuelling, according "
                     "to a press release issued by the Bangladesh "
                     "Atomic Energy Commission (BAEC). On 23 November, "
                     "Unit 1 supplied 300-320 megawatts to the "
                     "national grid for 31 hours, starting at 10:20am. "
                     "The Rooppur Nuclear Power Plant has secured "
                     "enough fuel for both units to operate for the "
                     "next two years following the arrival of the 10th "
                     "and final uranium fuel shipment from Russia. "
                     "Meanwhile, Unit 1 continues trial power "
                     "generation and supplies electricity to the "
                     "national grid, one of 2 units at the plant. "
                     "Earlier, on 17 November, the unit "
                     "supplied 350MW to the national grid for the "
                     "first time.",
        "body_error": "",
    }
    facts = extract_facts(article)["facts"]
    bad_time = [f for f in facts if f.get("value") == "6"]
    ok1 = check(not bad_time, "no fact takes 6 out of 6am as a value",
                "facts=%s" % facts)
    # A Unit ordinal is bad only when it IS the value's source: the
    # quote contains "Unit <value>" and no other standalone occurrence
    # of that number. (The Meanwhile fact's value "2" comes from
    # "2 units", not from "Unit 2" — its quote has "Unit 1".)
    bad_ord = []
    for f in facts:
        v = f.get("value") or ""
        if v not in ("1", "2"):
            continue
        q = f.get("quote") or ""
        n_unit = len(re.findall(r"\bUnit\s+" + re.escape(v) + r"\b", q))
        n_all = len(re.findall(r"(?<![0-9.])" + re.escape(v)
                               + r"(?![0-9.])", q))
        if n_unit and n_unit >= n_all:
            bad_ord.append(f)
    ok2 = check(not bad_ord, "no fact takes a Unit ordinal as a value",
                "facts=%s" % facts)
    arrival = [f for f in facts
               if "consignment reached" in (f.get("what") or "")]
    ok3 = check(bool(arrival) and arrival[0].get("status") == "happened",
                "arrival fact is happened, not scheduled",
                "facts=%s" % facts)
    good = [f for f in facts if f.get("value") in ("300", "10", "350")]
    ok4 = check(len(good) == 3, "real values (300, 10, 350) still "
                "extracted", "facts=%s" % facts)
    item = {"id": "t-a236", "headline": article["headline"],
            "facts": facts,
            "fact_lines": [(f.get("what") or "") + ": "
                           + (f.get("value") or "") for f in facts],
            "body_text": article["body_text"]}
    body_norm = content_gate._norm(article["body_text"])
    body_numbers = set(content_gate._numbers(article["body_text"]))
    fails = content_gate._check_forecast_as_fact(
        item, body_norm, body_numbers)
    ok5 = check(not fails, "content gate passes the re-extracted item",
                "fails=%s" % fails)
    return ok1 and ok2 and ok3 and ok4 and ok5


# ------------------------------------------------------------------ #
# 4c. Decimal-atomic cloze (learning-loop correction 6)
# ------------------------------------------------------------------ #
def test_decimal_atomic_cloze():
    # Edition 27 CA08 (3 Dec 2026): the gold story's Tier 3a cloze
    # blanked "38" out of "48.38" — stem "Tk48.______ crore",
    # key "38 crore". A decimal is one number; its fractional part
    # is never a standalone number, and a cloze must never split a
    # grouped number ("2,400MW" -> "2"), a time ("11:50pm" -> "11")
    # or an Indian-grouped figure ("22,06,462" -> "06,462").
    qn = learning_module._quote_numbers
    ciid = ("Customs Intelligence and Investigation Directorate "
            "(CIID) officials have seized 29.5kg of gold paste "
            "worth Tk48.38 crore from 10 female passengers arriving "
            "at Hazrat Shahjalal International Airport, describing "
            "it as the largest-ever consignment of gold paste "
            "seized in Bangladesh.")
    nums = qn(ciid)
    raws = [r for (_n, r, _u, _s, _e) in nums]
    ok1 = check("38" not in raws and "48" not in raws,
                "no fragment of 48.38 in the CIID quote",
                "nums=%s" % (nums,))
    ok2 = check(("29.5" in raws) and ("10" in raws),
                "whole numbers 29.5 and 10 still found",
                "nums=%s" % (nums,))
    ok3 = check(qn("valued at Tk48.38 crore, including duties.") == [],
                "Tk48.38 yields no cloze number at all",
                "nums=%s" % (qn("valued at Tk48.38 crore"),))
    ok4 = check([r for (_n, r, _u, _s, _e)
                 in qn("48.38 crore was seized")] == ["48.38"],
                "decimal at quote start stays whole",
                "nums=%s" % (qn("48.38 crore was seized"),))
    ok5 = check(qn("the units add a combined 2,400MW to the grid")
                == [],
                "2,400MW yields no fragment",
                "nums=%s" % (qn("2,400MW"),))
    ok6 = check([r for (_n, r, _u, _s, _e)
                 in qn("Flight CX-667 landed at around 11:50pm on "
                       "30 November.")] == ["30"],
                "11:50pm yields no time fragment (30 November stays)",
                "nums=%s" % (qn("11:50pm"),))
    ok7 = check(qn("debt stood at Tk22,06,462 crore") == [],
                "Indian-grouped figure yields no fragment",
                "nums=%s" % (qn("Tk22,06,462 crore"),))
    # End to end: the CIID quote's clozes, in order, must include
    # the 10-passengers question with correct ১০ — and never the
    # decimal-split one. The 29.5 cloze comes first (it is the
    # first number); the caller must be able to fall through to
    # the 10 when 29.5 is rejected downstream.
    fact = {"quote": ciid, "value": "29.5"}
    story_values = [(29.5, "29.5", "", ciid),
                    (48.38, "48.38", "crore", ciid)]
    clozes = list(learning_module._synthesise_clozes(
        fact, story_values, qn(ciid)))
    ten = [c for c in clozes
           if "from ______ female passengers" in c["question"]]
    ok8 = check(len(ten) == 1
                and ten[0]["options"][ten[0]["correct"]] == "১০",
                "10-passengers cloze yielded, correct ১০",
                "clozes=%s" % ([c["question"][:60] for c in clozes],))
    ok9 = check(not any("Tk48.______" in c["question"]
                        for c in clozes),
                "no decimal-split cloze among the candidates",
                "clozes=%s" % ([c["question"][:60] for c in clozes],))
    return (ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7
            and ok8 and ok9)


# ------------------------------------------------------------------ #
# 5. Cross-language event dedupe
# ------------------------------------------------------------------ #
def test_cross_language_dedupe():
    a984 = {"id": "a984", "title": "স্পেনে রেকর্ড ভোট, এগিয়ে ডানপন্থীরা",
            "decision": "keep", "score": 3, "total_score": 12,
            "topic_primary": "INT-REL", "evidence_quote": "x",
            "body_text": "স্পেনের সাধারণ নির্বাচনে রেকর্ড সংখ্যক "
                         "ভোট পড়েছে। ডানপন্থী দলগুলো সংসদে "
                         "সংখ্যাগরিষ্ঠতা পেয়েছে।",
            "facts": [], "fact_lines": []}
    a122 = {"id": "a122",
            "title": "Spain's right-wing parties secure majority "
                     "in parliament",
            "decision": "keep", "score": 3, "total_score": 12,
            "topic_primary": "INT-REL", "evidence_quote": "x",
            "body_text": "Spain's right-wing parties secured a "
                         "majority in parliament in the general "
                         "election held on 30 November 2026.",
            "facts": [], "fact_lines": []}
    other = {"id": "b7", "title": "Bangladesh Bank cuts repo rate",
             "decision": "keep", "score": 3, "total_score": 11,
             "topic_primary": "BD-ECO", "evidence_quote": "x",
             "body_text": "Bangladesh Bank cut the repo rate.",
             "facts": [], "fact_lines": []}
    f1 = fingerprint(a984, "2026-11-30")
    f2 = fingerprint(a122, "2026-11-30")
    ok_fp = check(f1 is not None and f1 == f2,
                  "Bangla + English Spain election share one fingerprint",
                  "f1=%s f2=%s" % (f1, f2))
    page = build_page("2026-11-30", [a984, a122, other])
    ids = [it.get("id") for sec in page["sections"].values()
           for it in sec if isinstance(it, dict)]
    ok_page = check(ids.count("a984") + ids.count("a122") == 1,
                    "page holds only one of the pair",
                    "ids=%s" % ids)
    ok_meta = check(len(page.get("cross_language_deduped", [])) == 1
                    and page["distinct_events"] == 2,
                    "page records 1 deduped, 2 distinct events",
                    "meta=%s" % page.get("cross_language_deduped"))
    return ok_fp and ok_page and ok_meta


# ------------------------------------------------------------------ #
# 6. Lexicon fixes (foreign election, record vote, parliament guard)
# ------------------------------------------------------------------ #
def test_lexicon_fixes():
    def art(tid, title, body):
        return {"id": tid, "title": title, "summary": body[:80],
                "body_text": body, "body_error": ""}
    a984 = art("a984", "স্পেনে রেকর্ড ভোট, এগিয়ে ডানপন্থীরা",
               "স্পেনের সাধারণ নির্বাচনে রেকর্ড সংখ্যক ভোট পড়েছে। "
               "ডানপন্থী দলগুলো সংসদে সংখ্যাগরিষ্ঠতা পেয়েছে। "
               "নির্বাচনের ফলাফল ৩০ নভেম্বর ২০২৬ ঘোষণা করা হয়। "
               "মোট ভোটারের ৭২ শতাংশ ভোট দিয়েছে। "
               "দ্বিতীয় দল পেয়েছে ২৮ শতাংশ ভোট।")
    a122 = art("a122", "Spain's right-wing parties secure majority "
                       "in parliament",
               "Spain's right-wing parties secured a majority in "
               "parliament in the general election held on "
               "30 November 2026. Voter turnout reached 72 percent. "
               "The election result was announced on 30 November 2026. "
               "The second party won 28 percent of the vote.")
    a1396 = art("a1396", "Taliban ban Afghan women's names from "
                         "official records",
                "The Taliban has banned Afghan women's names from "
                "official records, officials said on 28 November 2026. "
                "The decision affects 5 million women. "
                "The ban was announced in Kabul.")
    bd_parl = art("bd", "Parliament passes the national budget for "
                        "FY2026-27",
                  "The national parliament of Bangladesh passed the "
                  "national budget for FY2026-27 on 29 November 2026. "
                  "The budget is Tk 8,00,000 crore. The finance "
                  "minister presented the budget in Dhaka.")
    d1 = decide(a984)
    d2 = decide(a122)
    d3 = decide(a1396)
    d4 = decide(bd_parl)
    ok1 = check(d1["decision"] == "keep" and d1["topic_primary"] == "INT-REL",
                "a984 (Bangla Spain election) keeps as INT-REL",
                "%s %s" % (d1["decision"], d1["topic_primary"]))
    ok2 = check(d2["decision"] == "keep" and d2["topic_primary"] == "INT-REL",
                "a122 (English Spain election) keeps as INT-REL",
                "%s %s" % (d2["decision"], d2["topic_primary"]))
    ok3 = check(d3["topic_primary"] != "SPORT",
                "a1396 (official records) is not filed SPORT",
                "%s %s" % (d3["decision"], d3["topic_primary"]))
    ok4 = check(d4["topic_primary"] in ("BD-GOV", "BD-ECO"),
                "Bangladesh parliament story stays Bangladeshi",
                "%s %s" % (d4["decision"], d4["topic_primary"]))
    return ok1 and ok2 and ok3 and ok4


# ------------------------------------------------------------------ #
# 7. Contract validator
# ------------------------------------------------------------------ #
def _valid_edition():
    stories = []
    for i in range(15):
        stories.append({
            "id": f"s{i:02d}", "headline": f"Story {i}",
            "category": "BD-ECO", "gist": "Gist.",
            "learning_module": {
                k: {"t": i} if k != "hero" else {"h": i}
                for k in learning_module.SECTION_KEYS},
            "image_url": "",
            "source_url": "https://example.com/x",
            "source_name": "Prothom Alo",
            "publication_date": "2026-11-30",
            "event_date": "2026-11-30", "article_date": "2026-11-30",
            "summary": "Summary.", "why_it_matters": "Why.",
            "exam_facts": ["Fact."], "exam_relevance": "High.",
            "key_people": [], "figures": [], "sources": ["Prothom Alo"],
            "one_liner": "One liner.", "key_facts": ["Fact."],
            "what_happened": "What.", "exam_qa": [], "recall_cards": [],
            "keywords": ["test"], "detail": "Detail.",
        })
    mcqs = [{"no": n, "section": "MCQ", "question": f"Q{n}?",
             "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
             "correct": "A", "explanation": "Because."}
            for n in range(1, 26)]
    return {
        "contract_version": 1, "edition_date": "2026-11-30",
        "edition_day": 30, "coverage": "ok", "status": "published",
        "counts": {"stories": 15, "words": 20, "revision_words": 5,
                   "phrases": 10, "mcqs": 25, "page": 15},
        "stories": stories, "words": [{}] * 20,
        "revision_words": [{}] * 5, "phrases": [{}] * 10,
        "mcqs": mcqs, "sources": [],
        "approved_by": "auto-15/15", "approval_notes": "",
        "renovation_format": "learning-module-v2",
        "renovation_date": "2026-11-15",
    }


def _valid_bn(data):
    return {
        "edition_date": data["edition_date"], "status": "published",
        "language": "bn", "english_fallback_allowed": False,
        "note": "",
        "stories": {s["id"]: {"headline": s["headline"],
                              "learning_module": s["learning_module"]}
                    for s in data["stories"]},
        "mcqs": {str(m["no"]): {"question": m["question"]}
                 for m in data["mcqs"]},
    }


def test_contract_validator():
    data = _valid_edition()
    bn = _valid_bn(data)
    ok1 = check(validate_contract(data, bn) == [],
                "valid edition passes contract v%d" % CONTRACT_VERSION,
                "%s" % validate_contract(data, bn))
    broken = dict(data)
    del broken["contract_version"]
    p = validate_contract(broken, bn)
    ok2 = check(any("contract_version" in x for x in p),
                "missing contract_version fails naming the field",
                "%s" % p)
    reordered = json.loads(json.dumps(data))
    lm = reordered["stories"][0]["learning_module"]
    keys = list(lm.keys())
    lm.clear()
    for k in reversed(keys):
        lm[k] = {"t": 0}
    p2 = validate_contract(reordered, bn)
    ok3 = check(any("s00" in x and "module keys" in x for x in p2),
                "reordered learning-module keys fail naming the story",
                "%s" % p2)
    short = json.loads(json.dumps(data))
    short["mcqs"] = short["mcqs"][:24]
    short["counts"]["mcqs"] = 24
    p3 = validate_contract(short, _valid_bn(short))
    ok4 = check(any("25" in x for x in p3),
                "24 MCQs fail naming the 25-MCQ requirement",
                "%s" % p3)
    bad_bn = _valid_bn(data)
    bad_bn["english_fallback_allowed"] = True
    p4 = validate_contract(data, bad_bn)
    ok5 = check(any("english_fallback_allowed" in x for x in p4),
                "BN fallback allowed fails naming the field",
                "%s" % p4)
    return ok1 and ok2 and ok3 and ok4 and ok5


# ------------------------------------------------------------------ #
# 8. Bank 2026 generators
# ------------------------------------------------------------------ #
def _bank_item():
    body = ("The bank's net profit rose to 24 percent while the "
            "previous year's profit was 18 percent. A third measure "
            "showed 9 percent growth. The bank reported the figures "
            "on 30 November 2026.")
    facts = [
        {"what": "net profit this year", "value": "24", "unit": "%",
         "date": "2026", "status": "happened",
         "quote": "The bank's net profit rose to 24 percent",
         "fact_id": "t-b-f1"},
        {"what": "net profit last year", "value": "18", "unit": "%",
         "date": "2025", "status": "happened",
         "quote": "the previous year's profit was 18 percent",
         "fact_id": "t-b-f2"},
        {"what": "growth in a third measure", "value": "9", "unit": "%",
         "date": "2026", "status": "happened",
         "quote": "A third measure showed 9 percent growth",
         "fact_id": "t-b-f3"},
    ]
    return {"id": "t-bank", "headline": "Bank profit rises",
            "summary": "Profit rises.", "body_text": body,
            "body_error": "", "score": 3,
            "facts": facts, "question_status": "new"}


def test_bank2026_generators():
    item = _bank_item()
    ds = data_sufficiency_question_for_item(item, variant="compare")
    ok1 = check(ds is not None and ds.get("key") in ("ক", "খ", "গ", "ঘ"),
                "data-sufficiency question generated with a key",
                "%s" % (ds,))
    ok2 = check(ds is not None and "24" in ds.get("question", "")
                and "18" in ds.get("question", ""),
                "DS question quotes the story's own numbers",
                "%s" % (ds,))
    # DS wording polish (2026-11-30): the stem must name the
    # statements, never glue a raw fact fragment into the question
    # ("... incurred — 9,800 crore কি ..."). Statements are
    # complete sentences cut from the story's own quotes.
    ok2b = check(ds is not None
                 and "বিবৃতি (I)-এর সংখ্যাটি" in ds.get("question", "")
                 and "বিবৃতি (II)-এর সংখ্যাটি" in ds.get("question", "")
                 and "net profit this year" not in
                 ds.get("question", "")
                 and "net profit last year" not in
                 ds.get("question", ""),
                 "DS stem names the statements, no raw fact fragment",
                 "%s" % (ds,))
    di = data_interpretation_question_for_item(item)
    ok3 = check(di is not None and "24" in
                di["options"][di["key"]],
                "data-interpretation key is the largest value (24)",
                "%s" % (di,))
    kb = load_kb()
    ok4 = check(len(kb) >= 20, "banking KB has >= 20 entries",
                "got %d" % len(kb))
    qs = banking_questions(kb, limit=2, date="2026-11-30")
    ok5 = check(len(qs) == 2 and all(
        q.get("kb_source", {}).get("entry_id") for q in qs),
                "banking rotation emits 2 questions with kb_source",
                "%s" % (qs,))
    if qs:
        entry = next((e for e in kb
                      if e["id"] == qs[0]["kb_source"]["entry_id"]), None)
        ok6 = check(entry is not None and
                    qs[0]["options"][qs[0]["key"]] ==
                    entry["options"][entry["key"]],
                    "banking key matches the KB entry's key",
                    "%s" % (qs[0],))
    else:
        ok6 = check(False, "banking key matches the KB entry's key",
                    "no questions emitted")
    return ok1 and ok2 and ok2b and ok3 and ok4 and ok5 and ok6


# ------------------------------------------------------------------ #
# 9. Bodies cache (save/load + fetch skip)
# ------------------------------------------------------------------ #
def test_bodies_cache():
    with tempfile.TemporaryDirectory() as td:
        cache = Path(td) / "bodies-cache-2026-11-30.json"
        articles = [
            {"id": "c1", "url": "https://example.com/1",
             "source": "Prothom Alo", "body_text": "Full body text.",
             "body_error": ""},
            {"id": "c2", "url": "https://example.com/2",
             "source": "Jugantor", "body_text": "",
             "body_error": "HTTP 403"},
        ]
        save_bodies_cache(articles, cache)
        fresh = [{"id": "c1", "url": "https://example.com/1",
                  "body_text": "", "body_error": ""},
                 {"id": "c2", "url": "https://example.com/2",
                  "body_text": "", "body_error": ""},
                 {"id": "c3", "url": "https://example.com/3",
                  "body_text": "", "body_error": ""}]
        loaded_body, loaded_err = load_bodies_cache(fresh, cache)
        loaded = loaded_body + loaded_err
        ok1 = check(loaded == 2 and fresh[0]["body_text"] == "Full body text."
                    and fresh[1]["body_error"] == "HTTP 403"
                    and fresh[2]["body_text"] == "",
                    "cache round-trip restores body + error, skips "
                    "unknown URL",
                    "loaded=%d fresh=%s" % (loaded, fresh))
    # Fetch skips prefilled body and prefilled error (unreachable URL:
    # if it fetched, the error would change and ok would drop).
    art_body = [{"id": "s1", "url": "http://127.0.0.1:1/x",
                 "source": "Prothom Alo", "body_text": "Prefilled body.",
                 "body_error": ""}]
    ok_b, tried_b, _ = fetch_bodies_for_mains(art_body, workers=1)
    ok2 = check(ok_b == 1 and art_body[0]["body_text"] == "Prefilled body.",
                "fetch skips articles with a prefilled body",
                "ok=%d" % ok_b)
    art_err = [{"id": "s2", "url": "http://127.0.0.1:1/x",
                "source": "Prothom Alo", "body_text": "",
                "body_error": "HTTP 403"}]
    ok_e, tried_e, _ = fetch_bodies_for_mains(art_err, workers=1)
    ok3 = check(ok_e == 0 and art_err[0]["body_error"] == "HTTP 403",
                "fetch skips articles with a prefilled error",
                "ok=%d err=%r" % (ok_e, art_err[0]["body_error"]))
    return ok1 and ok2 and ok3


# ------------------------------------------------------------------ #
# 10. Learning loop: schema + seeded corrections + verify_all
# ------------------------------------------------------------------ #
def test_learning_loop_verify():
    records = load_corrections()
    ok1 = check(len(records) >= 3,
                "learning corrections file seeds >= 3 records",
                "got %d" % len(records))
    bad = [r for r in records if validate_record(r)]
    ok2 = check(not bad, "every seeded record validates",
                "bad=%s" % [r.get("id") for r in bad])
    no_test = dict(records[0])
    no_test.pop("regression_test", None)
    ok3 = check(bool(validate_record(no_test)),
                "a record without a regression test is rejected",
                "%s" % validate_record(no_test))
    with tempfile.TemporaryDirectory() as td:
        result = verify_all(Path(td), date="2026-11-30")
        ok4 = check(result["passed"] == result["checked"]
                    and not result["failed"],
                    "verify_all: every seeded regression test passes",
                    "%s" % result)
    return ok1 and ok2 and ok3 and ok4


# ------------------------------------------------------------------ #
# 11. GK growth
# ------------------------------------------------------------------ #
def _all_sources(obj):
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "source" and isinstance(v, str) and v.strip():
                out.append(v)
            else:
                out += _all_sources(v)
    elif isinstance(obj, list):
        for x in obj:
            out += _all_sources(x)
    return out


def test_gk_entries():
    kb = learning_module.load_gk_entries()
    ok1 = check(len(kb) >= 5, "GK file has >= 5 entries",
                "got %d" % len(kb))
    ok2 = check(all(_all_sources(e) for e in kb),
                "every GK entry cites at least one source on its facts",
                "%s" % [e.get("id") for e in kb if not _all_sources(e)])
    found = learning_module.find_gk_entry(
        "Bangladesh Bank sets the repo rate", "BD-ECO", kb)
    ok3 = check(found is not None and found["id"] == "bangladesh-bank",
                "find_gk_entry matches Bangladesh Bank by ANY keyword",
                "%s" % (found,))
    return ok1 and ok2 and ok3


TESTS = {
    "gdp_forecast_as_fact": test_gdp_forecast_as_fact,
    "edition24_words_enriched": test_edition24_words_enriched,
    "make_what_token": test_make_what_token,
    "compound_modifier_value": test_compound_modifier_value,
    "time_number_planned_status": test_time_number_planned_status,
    "decimal_atomic_cloze": test_decimal_atomic_cloze,
    "cross_language_dedupe": test_cross_language_dedupe,
    "lexicon_fixes": test_lexicon_fixes,
    "contract_validator": test_contract_validator,
    "bank2026_generators": test_bank2026_generators,
    "bodies_cache": test_bodies_cache,
    "learning_loop_verify": test_learning_loop_verify,
    "gk_entries": test_gk_entries,
}


def main(argv):
    only = None
    if "--test" in argv:
        i = argv.index("--test")
        if i + 1 < len(argv):
            only = argv[i + 1]
    names = [only] if only else list(TESTS)
    all_ok = True
    for name in names:
        fn = TESTS.get(name)
        if fn is None:
            print("FAIL unknown test %s" % name)
            all_ok = False
            continue
        print("== %s ==" % name)
        try:
            ok = fn()
        except Exception as exc:  # noqa: BLE001 - never raise
            import traceback
            traceback.print_exc()
            print("  FAIL %s raised %r" % (name, exc))
            ok = False
        print("PASS %s" % name if ok else "FAIL %s" % name)
        all_ok = all_ok and bool(ok)
    if not only:
        print("=" * 60)
        print("CHECKS: %d/%d passed" % (CHECKS[1], CHECKS[0]))
        print("OVERALL: %s" % ("PASS" if all_ok else "FAIL"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
