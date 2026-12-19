#!/usr/bin/env python3
"""Content-gate tests (Phase 3) — runnable as: python3 tests/test_content_gate.py

1. The Edition 20 GDP regression: the IMF's 3.2% FY2026-27 forecast
   stated as a fact ("GDP growth hits 25-year low of 3.2%") MUST be
   caught (forecast-as-fact, naming the number), while the same story
   with a hedged headline ("IMF forecasts GDP growth of 3.2%") passes.
2. Clean real editions pass: the live 30 Nov and 29 Nov page items
   (15 each) + their page MCQs produce 0 content failures.
3. MCQ checks: a key-option number not in the body fails; a
   distractor number not in the body does NOT fail (distractors are
   wrong answers by design); a source quote not verbatim in the body
   fails; an MCQ for a non-page story is not gated.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from content_gate import check_edition, _check_item, _check_mcqs  # noqa: E402

HERE = Path(__file__).resolve().parent
ENGINE_V2 = HERE.parent
FAILURES = []


def check(cond, label):
    print(("  PASS " if cond else "  FAIL ") + label)
    if not cond:
        FAILURES.append(label)


GDP_BODY = (
    "The International Monetary Fund forecasts GDP growth of 3.2 percent "
    "for Bangladesh in FY2026-27, its October 2026 outlook said. If "
    "realised, it would be the lowest growth in 37 years. The World Bank "
    "forecasts growth of 3.4 percent, while the Asian Development Bank "
    "projects 4 percent. The government targets 6.5 percent growth."
)


def gdp_item(headline):
    return {
        "id": "gdp1",
        "headline": headline,
        "score": 3,
        "topic_primary": "BD-ECO",
        "status": "forecast",
        "body_text": GDP_BODY,
        "facts": [
            {"what": "IMF forecast GDP growth", "value": "3.2",
             "unit": "percent", "date": "2026-10-01", "status": "forecast",
             "quote": "The International Monetary Fund forecasts GDP "
                      "growth of 3.2 percent for Bangladesh in FY2026-27, "
                      "its October 2026 outlook said."},
            {"what": "World Bank forecast GDP growth", "value": "3.4",
             "unit": "percent", "date": "2026-10-01", "status": "forecast",
             "quote": "The World Bank forecasts growth of 3.4 percent."},
        ],
        "fact_lines": ["IMF পূর্বাভাস: জিডিপি প্রবৃদ্ধি ৩.২% (২০২৬-২৭ অর্থবছর)।"],
        "why_important": "[পটভূমি] অর্থনীতির এই তথ্য বাজেট, প্রবৃদ্ধি ও "
                         "বাণিজ্য সংক্রান্ত প্রশ্নের ভিত্তি।",
    }


def test_gdp_regression():
    print("== Edition 20 GDP regression (forecast stated as fact) ==")
    bad = gdp_item("GDP growth hits 25-year low of 3.2%")
    fails = _check_item(bad)
    fc = [f for f in fails if f["check"] == "forecast-as-fact"]
    check(len(fc) == 1 and "3.2" in fc[0]["detail"],
          "GDP-as-fact headline caught, naming 3.2 -> %s" % fc)
    check(any("IMF" in f["detail"] or "forecast" in f["detail"]
              for f in fc),
          "failure names the source (IMF forecast) -> %s" % fc)

    good = gdp_item("IMF forecasts GDP growth of 3.2% for FY2026-27")
    fails = _check_item(good)
    check(not [f for f in fails if f["check"] == "forecast-as-fact"],
          "hedged headline passes -> %s" % fails)

    # The same forecast number in a bare fact line without assertive
    # phrasing is the story's data, not a claim — it must not fail.
    plain = gdp_item("IMF outlook for Bangladesh")
    plain["fact_lines"] = ["জিডিপি প্রবৃদ্ধি ৩.২% (২০২৬-২৭ অর্থবছর)।"]
    fails = _check_item(plain)
    check(not [f for f in fails if f["check"] == "forecast-as-fact"],
          "bare dated figure in a fact line passes -> %s" % fails)


def test_mcq_rules():
    print("== MCQ content rules ==")
    item = gdp_item("IMF forecasts GDP growth of 3.2% for FY2026-27")
    items = {"gdp1": item}
    base_mcq = {
        "id": "gdp1-mcq1",
        "stem": "According to the IMF forecast, what is GDP growth for FY2026-27?",
        "options": {"ক": "3.2 percent", "খ": "3.4 percent",
                    "গ": "4 percent", "ঘ": "6.5 percent"},
        "key": "ক",
        "source_quote": "The International Monetary Fund forecasts GDP "
                        "growth of 3.2 percent for Bangladesh in FY2026-27, "
                        "its October 2026 outlook said.",
        "why_wrong": {"ক": "3.2 percent is the IMF forecast.",
                      "খ": "3.4 percent is the World Bank forecast.",
                      "গ": "4 percent is the ADB projection.",
                      "ঘ": "6.5 percent is the government target."},
    }
    # Clean MCQ passes — including distractor numbers 3.4/4/6.5, which
    # ARE in the body here, and would pass anyway as distractors.
    fails, n = _check_mcqs({"mcq": [base_mcq]}, items,
                           page_ids={"gdp1"})
    check(n == 1 and not fails, "clean MCQ passes -> %s" % fails)

    # Key number not in the body fails; distractor numbers never fail.
    bad_key = dict(base_mcq)
    bad_key["options"] = {"ক": "9.9 percent", "খ": "3.4 percent",
                          "গ": "4 percent", "ঘ": "6.5 percent"}
    fails, n = _check_mcqs({"mcq": [bad_key]}, items, page_ids={"gdp1"})
    check(any(f["check"] == "mcq-number" and "9.9" in f["detail"]
              for f in fails),
          "key number not in body fails -> %s" % fails)
    distractor_only = dict(base_mcq)
    distractor_only["options"] = {"ক": "3.2 percent", "খ": "99 percent",
                                  "গ": "88 percent", "ঘ": "77 percent"}
    fails, n = _check_mcqs({"mcq": [distractor_only]}, items,
                           page_ids={"gdp1"})
    check(not [f for f in fails if f["check"] == "mcq-number"],
          "distractor numbers are not claims -> %s" % fails)

    # Non-verbatim source quote fails.
    bad_quote = dict(base_mcq)
    bad_quote["source_quote"] = "The IMF said growth would be 3.2 percent."
    fails, n = _check_mcqs({"mcq": [bad_quote]}, items, page_ids={"gdp1"})
    check(any(f["check"] == "mcq-quote" for f in fails),
          "non-verbatim MCQ quote fails -> %s" % fails)

    # MCQ for a non-page story is not gated.
    fails, n = _check_mcqs({"mcq": [bad_key]}, items, page_ids={"other"})
    check(n == 0 and not fails, "non-page MCQ skipped -> %s" % fails)


def test_compound_modifier_number_is_not_forecast_as_fact():
    """a317 (2026-11-29 replay): "11-party alliance to press govt
    on referendum verdict in dialogue" — the 11 counts the alliance
    (a present fact), only the pressing is future. The gate must
    not flag the 11."""
    from content_gate import _check_item
    body = ("11-party alliance to press govt on referendum verdict "
            "in dialogue 27 November, 2026, 09:20 pm The alliance "
            "says it will join the proposed government dialogue as "
            "a united platform. The 11-party alliance will press "
            "for the implementation of the July Charter and the "
            "referendum verdict in the proposed dialogue with the "
            "government.")
    item = {"id": "a317x",
            "headline": "11-party alliance to press govt on "
                        "referendum verdict in dialogue",
            "body_text": body,
            "facts": [{"value": "11", "what": "party alliance will "
                       "press for the implementation",
                       "status": "proposed",
                       "quote": "The 11-party alliance will press "
                       "for the implementation of the July Charter."}],
            "fact_lines": []}
    fails = _check_item(item)
    check(not [f for f in fails if f["check"] == "forecast-as-fact"],
          "11-party compound modifier is not forecast-as-fact -> %s"
          % fails)


def test_future_tense_headline_is_not_forecast_as_fact():
    """Replay 30 Nov a544: headline "2 neuroscience centres to be
    set up in Dhaka, Chattogram: Health minister" with a body that
    says "the government plans to allocate funds..." — the number 2
    is a plan, and the headline states it AS a plan ("to be set
    up"), not as an accomplished fact. The gate must NOT flag it
    (the Edition 20 shape is present-tense "hits 25-year low")."""
    item = {
        "id": "a544", "headline": "2 neuroscience centres to be set "
        "up in Dhaka, Chattogram: Health minister",
        "facts": [{"what": "neuroscience centres to be set up",
                   "value": "2", "unit": "", "date": "2026-11-30",
                   "status": "proposed",
                   "quote": "The government plans to allocate funds "
                   "for 2 neuroscience centres."}],
        "fact_lines": ["২টি নিউরোসায়েন্স কেন্দ্র স্থাপনের পরিকল্পনা।"],
        "body_text": ("2 neuroscience centres to be set up in Dhaka, "
                      "Chattogram: Health minister 30 November, 2026, "
                      "12:40 am the government plans to allocate funds "
                      "within the current fiscal year, while also moving "
                      "to recruit specialists."),
    }
    fails = _check_item(item)
    check(not [f for f in fails if f["check"] == "forecast-as-fact"],
          "future-tense headline ('to be set up') is not "
          "forecast-as-fact -> %s" % fails)


def test_clean_editions():
    print("== clean real editions pass (live 29 + 30 Nov page items) ==")
    for date in ("2026-11-29", "2026-11-30"):
        run_dir = ENGINE_V2 / "runs" / date
        if not (run_dir / ("items-%s.json" % date)).exists():
            print("  SKIP %s (no items file)" % date)
            continue
        rep = check_edition(run_dir, date)
        check(rep["passed"] and not rep["failures"],
              "%s: %d items + %d MCQs, 0 failures -> %s"
              % (date, rep["items_checked"], rep["mcqs_checked"],
                 rep["failures"][:2]))


def main():
    test_gdp_regression()
    test_mcq_rules()
    test_future_tense_headline_is_not_forecast_as_fact()
    test_clean_editions()
    print("=" * 60)
    if FAILURES:
        print("OVERALL: FAIL (%d failures)" % len(FAILURES))
        for f in FAILURES:
            print("  - " + f)
        return 1
    print("OVERALL: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
