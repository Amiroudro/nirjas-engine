#!/usr/bin/env python3
"""Phase 5 vocab quality shadow validators.

Runnable as:  python3 tests/test_vocab_quality.py  (from engine-v2/)
Fixtures are drawn from the Dec 17-20 audit defect classes; every
code the audit can emit has a fixture here.  Promoted 2026-12-21
(ADR-0006): example-rank/prereq/phrase-guard/revision flags default
ON with "=0" rollback; audit logging stays default OFF.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
sys.path.insert(0, str(ENGINE))

import vocab_quality as vq  # noqa: E402

FAILURES = []


def check(name, ok, detail=""):
    print("  %s %s%s" % ("PASS" if ok else "FAIL", name,
                         ("  " + str(detail)) if (detail and not ok) else ""))
    if not ok:
        FAILURES.append(name + " " + str(detail))


def word(headword, example, definition="A thing done carefully",
         synonyms="careful", collocations="", family=None, **kw):
    rec = {"Headword / phrase": headword, "IPA": "/x/",
           "Bangla phonetic": "x", "Part of speech / type": "Noun",
           "Difficulty": "Advanced", "Bangla meaning": "x",
           "English definition": definition, "Synonyms": synonyms,
           "Antonyms": "", "Word family / derivatives":
           family if family is not None else headword,
           "Collocations / patterns": collocations or
           ("use " + headword),
           "Original example": example, "Newspaper context note": "",
           "Source publication": "Test", "Article headline":
           kw.pop("headline", "A headline about other things"),
           "Publication date": "2026-12-19", "Direct source URL": "",
           "BCS / Bank relevance": "", "Priority": "High"}
    rec.update(kw)
    return rec


GOOD = ("The committee showed great diligence in checking every "
        "figure before approving the annual budget report.")

# --- flags: promoted default on, shadow default off ---------------------
for flag in vq.FLAGS:
    if flag == "NIRJAS_VOCAB_QUALITY_SHADOW":
        check("shadow flag default off", not vq.flag_enabled(flag, {}))
        check("shadow flag on only for 1",
              vq.flag_enabled(flag, {flag: "1"})
              and not vq.flag_enabled(flag, {flag: "yes"}))
    else:
        check("promoted flag default on " + flag,
              vq.flag_enabled(flag, {}))
        check("promoted flag rollback 0 " + flag,
              not vq.flag_enabled(flag, {flag: "0"}))

# --- gate recomputation (Rudro's standard) -----------------------------
check("exam_hits saves top1500",
      vq.gate_outcome({"exam_hits": 1, "in_top1500": True,
                       "in_top3000": True}) == "KEEP")
check("top1500 kills", vq.gate_outcome(
    {"exam_hits": 0, "in_top1500": True, "in_top3000": True}) == "KILL")
check("top3000 hard sense demotes", vq.gate_outcome(
    {"exam_hits": 0, "in_top3000": True, "hard_sense": True,
     "zipf": 5.0}) == "DEMOTE")
check("top3000 zipf<4.6 demotes", vq.gate_outcome(
    {"exam_hits": 0, "in_top3000": True, "hard_sense": False,
     "zipf": 4.3}) == "DEMOTE")
check("top3000 easy kills", vq.gate_outcome(
    {"exam_hits": 0, "in_top3000": True, "hard_sense": False,
     "zipf": 4.9}) == "KILL")
check("family root kills", vq.gate_outcome(
    {"exam_hits": 0, "family_root": "progress"}) == "KILL")
check("clean word keeps", vq.gate_outcome(
    {"exam_hits": 0, "in_top1500": False, "in_top3000": False,
     "family_root": None}) == "KEEP")
check("missing record undecidable", vq.gate_outcome(None) is None)

# --- example defect classes --------------------------------------------
check("good example clean",
      vq.example_defects("diligence", GOOD) == [],
      vq.example_defects("diligence", GOOD))
check("short example", "EXAMPLE_SHORT" in vq.example_defects(
    "robust", "Blazing-fast frontend, robust backend ready."))
check("headline only", "EXAMPLE_HEADLINE_ONLY" in vq.example_defects(
    "diligence", "Diligence wins the day for the committee",
    headline="Diligence wins the day for the committee"))
check("glued newline + timestamp", set(vq.example_defects(
    "debt restructuring",
    "12 December, 2026, 10:00 am\nBanks proposed a debt "
    "restructuring plan to ease financial pressure on the "
    "steelmaker and its lenders.")) >=
    {"EXAMPLE_GLUED_NEWLINE", "EXAMPLE_TIMESTAMP"})
check("overlong multi-sentence", set(vq.example_defects(
    "over the past",
    "December 19, 2026\nPolice arrested many people over the past "
    "24 hours in the capital. " + "More detail followed here. " * 20))
    >= {"EXAMPLE_OVERLONG", "EXAMPLE_MULTI_SENTENCE"})
check("zero width", "EXAMPLE_ZERO_WIDTH" in vq.example_defects(
    "acquisition",
    "Turkey's ​acquisition of missile systems triggered sanctions "
    "from its allies in the alliance this year."))
check("boilerplate footer", "EXAMPLE_BOILERPLATE" in vq.example_defects(
    "liable",
    "Any reproduction of our content from this site is a flagrant "
    "copyright infringement liable to legal action."))
check("proper name only", "EXAMPLE_PROPER_NAME_ONLY" in
      vq.example_defects(
          "rehabilitation",
          "Professors were elected president and secretary of the "
          "Bangladesh Society of Physical Medicine and "
          "Rehabilitation for the coming tenure."))
check("inflected only", "EXAMPLE_INFLECTED_ONLY" in vq.example_defects(
    "concession",
    "Washington will lower its tariff rate in exchange for "
    "concessions from its trading partners this year."))
check("headword absent", "EXAMPLE_HEADWORD_ABSENT" in
      vq.example_defects("diligence", GOOD.replace("diligence",
                                                  "care")))
check("empty example", vq.example_defects("x", "") == ["EXAMPLE_EMPTY"])
check("honorific not multi-sentence",
      "EXAMPLE_MULTI_SENTENCE" not in vq.example_defects(
          "mother language",
          "Education Minister Dr. Milon spoke at the International "
          "Mother Language Institute in Dhaka on Saturday."))

# --- sense evidence / quality scoring ----------------------------------
check("sense evidence positive",
      vq.sense_evidence_score(
          "diligence", "Checking figures before approving a budget",
          "checking", GOOD) > 0)
check("sense evidence zero is evidence, not verdict",
      vq.sense_evidence_score(
          "secretariat", "Office handling administration",
          "administrative office",
          "Officials of the OIC Secretariat attended the programme "
          "in Jeddah with university faculty members.") == 0.0)
check("quality ranks clean above boilerplate",
      vq.example_quality_score("diligence", GOOD, "careful effort")
      > vq.example_quality_score(
          "liable",
          "Any reproduction of our content is copyright "
          "infringement liable to legal action.", "responsible"))

# --- collocations --------------------------------------------------------
check("collocation empty",
      vq.collocation_defects("x", "") == ["COLLOCATION_EMPTY"])
check("collocation sentence fragment",
      "COLLOCATION_SENTENCE_FRAGMENT" in vq.collocation_defects(
          "international convention",
          "CEMS Global organised the three-day expo at International "
          "Convention City Bashundhara from 12 to 14 November, 2026."))
check("collocation dangling extraction",
      "COLLOCATION_DANGLING" in vq.collocation_defects(
          "corruption case", "a corruption case filed by"))
check("collocation pattern with preposition kept",
      vq.collocation_defects("controversy", "controversy over") == [])
check("collocation decimal not fragment",
      vq.collocation_defects("market share",
                             "market share rose to 10.88%") == [])
check("collocation hyphen headword",
      vq.collocation_defects("working capital",
                             "fresh working-capital financing") == [])
check("clean collocations drops garbage only",
      vq.clean_collocations(
          "stakeholder",
          "at a stakeholder event titled; stakeholder consultation")
      == "stakeholder consultation")

# --- prerequisites -------------------------------------------------------
check("prereq from family field base only",
      vq.prerequisites("embezzlement",
                       "embezzle; embezzled; embezzling", [])
      == ["embezzle"])
check("prereq diversification requires diversify",
      "diversify" in vq.prerequisites("diversification", "",
                                      ["diversify"]))
check("prereq not invented outside bank/family",
      vq.prerequisites("justification", "justification", []) == [])
ordered, unmet = vq.order_by_prerequisites(
    [word("diversification", GOOD), word("diversify", GOOD)],
    bank_words=["diversify", "diversification"])
check("prereq ordering easier first",
      [w["Headword / phrase"] for w in ordered]
      == ["diversify", "diversification"], ordered)
check("prereq unmet reported",
      vq.order_by_prerequisites(
          [word("embezzlement", GOOD, family="embezzle")], [],
          taught_before=[])[1] == {"embezzlement": ["embezzle"]})
check("prereq taught before satisfies",
      vq.order_by_prerequisites(
          [word("embezzlement", GOOD, family="embezzle")], [],
          taught_before=["embezzle"])[1] == {})

# --- phrases -------------------------------------------------------------
check("phrase low value + duplicate + empty collocation",
      set(vq.phrase_defects(
          "west bengal",
          ["The miners were located in West Bengal state today.",
           "The miners were located in West Bengal state today."], ""))
      >= {"PHRASE_LOW_VALUE", "PHRASE_EXAMPLE_DUPLICATE",
          "COLLOCATION_EMPTY"})
check("phrase fragment overlap",
      "PHRASE_OVERLAP" in vq.phrase_defects(
          "least developed",
          ["Bangladesh will graduate from least developed country "
           "status in the coming year soon.",
           "Negotiators for least developed countries met at the "
           "climate summit in the capital city."],
          "least developed countries",
          other_phrases=["least developed", "developed country"]))
check("phrase sharing stopword not overlap",
      "PHRASE_OVERLAP" not in vq.phrase_defects(
          "participate in",
          ["She had gone to participate in a talk show at the "
           "television office in the capital.",
           "They will participate in the project with partners from "
           "several countries this year."],
          "participate in talks",
          other_phrases=["participate in", "in connection with"]))

# --- phrase rubric (Rudro-approved bar, 2026-12-21) -----------------------
_r = vq.phrase_rubric(
    "victory day", {"type": "Noun phrase", "explanation": "A holiday"},
    {}, ["The nation observed Victory Day with parades across the "
         "capital city on Monday morning."])
check("rubric quarantines event label", _r["tier"] == "quarantine", _r)
_r = vq.phrase_rubric(
    "west bengal", {"type": "Noun phrase", "explanation": "A state"},
    {}, ["The miners were located in West Bengal state today."])
check("rubric quarantines proper label", _r["tier"] == "quarantine", _r)
_r = vq.phrase_rubric(
    "capital adequacy ratio",
    {"type": "Noun phrase",
     "explanation": "A bank capital adequacy measure"},
    {"collocations": "capital adequacy ratio of banks",
     "usage": "banking"},
    ["The capital adequacy ratio of banks fell below the "
     "regulatory requirement during the quarter, the central "
     "bank reported on Tuesday."])
check("rubric keeps syllabus+context+collocation phrase",
      _r["tier"] == "keep" and _r["components"]["syllabus"] > 0
      and _r["components"]["collocation"] > 0, _r)
_r = vq.phrase_rubric(
    "job market", {"type": "Noun phrase",
                   "explanation": "Where people find work"},
    {}, ["The job market remained weak for graduates seeking "
         "employment in the capital this year."])
check("rubric transparent phrase below bar",
      _r["tier"] == "below_bar", _r)
_r = vq.phrase_rubric(
    "handed over", {"type": "Phrasal verb",
                    "explanation": "Gave control to someone"},
    {}, ["Police handed over the suspect to the court after "
         "completing the investigation on Sunday evening."])
check("rubric grammar pattern keeps", _r["tier"] == "keep", _r)

# --- audit_vocab defect classes ------------------------------------------
vocab = {
    "date": "2026-12-19",
    "words": [
        word("diligence", GOOD),
        word("affair", "The whole affair caused great diligence "
             "among officials checking the report carefully today.",
             definition="An event or matter", synonyms="event"),
        word("newcoinage", "The newcoinage spread quickly among "
             "traders in the market during the busy season."),
        word("diligence", GOOD),
    ],
    "phrases": [{"Phrase": "west bengal", "Type": "Noun phrase",
                 "Bangla meaning": "x", "English explanation": "x",
                 "Usage / register": "", "Original example 1":
                 "The miners were located in West Bengal state today.",
                 "Original example 2":
                 "The miners were located in West Bengal state today.",
                 "Common collocations / grammar pattern": "",
                 "Source publication": "", "Article headline": "",
                 "Publication date": "", "Direct source URL": "",
                 "Exam value": ""}],
    "revision_words": [word("diligence", GOOD, IPA="")],
}
gate = {"diligence": {"word": "diligence", "outcome": "KEEP",
                      "exam_hits": 0, "in_top1500": False,
                      "in_top3000": False, "family_root": None},
        "affair": {"word": "affair", "outcome": "DEMOTE",
                   "exam_hits": 0, "in_top1500": False,
                   "in_top3000": True, "hard_sense": False,
                   "zipf": 4.3, "family_root": None,
                   "reason": "top3000 zipf<4.6"}}
audit = vq.audit_vocab(
    vocab, "2026-12-19", gate, bank_words=["diligence"],
    history_words={"diligence": ["2026-12-10"]},
    history_phrases={"west bengal": ["2026-11-01"]},
    taught_before=[])
codes = audit["defect_counts"]
for code in ("WORD_DUPLICATE_IN_DAY", "GATE_DEMOTE_SELECTED",
             "GATE_RECORD_MISSING", "REUSE_INTERVAL", "PHRASE_REPEAT",
             "PHRASE_LOW_VALUE", "PHRASE_EXAMPLE_DUPLICATE",
             "REVISION_DUPLICATES_TODAY", "FIELD_EMPTY",
             "FAMILY_FIELD_TRIVIAL"):
    check("audit emits " + code, code in codes, codes)
check("audit counts preserved",
      audit["counts"] == {"words": 4, "phrases": 1,
                          "revision_words": 1})

# --- archive reuse -------------------------------------------------------
arch = vq.audit_archive([
    {"edition_date": "2026-11-01",
     "words": [word("bilateral", GOOD)],
     "phrases": [{"Phrase": "at risk"}]},
    {"edition_date": "2026-11-07",
     "words": [word("bilateral", GOOD)],
     "phrases": [{"Phrase": "at risk"}]},
    {"edition_date": "2026-11-21",
     "words": [word("bilateral", GOOD)], "phrases": []},
])
check("archive word reuse <14 flagged once",
      len(arch["word_reuse_violations"]) == 1
      and arch["word_reuse_violations"][0]["gap_days"] == 6, arch)
check("archive phrase repeat flagged",
      len(arch["phrase_repeats"]) == 1, arch)

# --- revision rationale / spaced shadow ----------------------------------
prev = [{"edition_date": "2026-12-18",
         "words": [word("sabotage", GOOD)]},
        {"edition_date": "2026-12-12",
         "words": [word("diligence", GOOD),
                   word("scrutiny", GOOD)]}]
rat = vq.revision_rationale(
    {"date": "2026-12-19",
     "revision_words": [word("sabotage", GOOD),
                        word("violation", GOOD)]}, prev)
check("revision orphan detected",
      rat[0]["age_days"] == 1 and rat[1]["orphan"], rat)
rev = vq.shadow_revision(prev, "2026-12-19", today_words=[], n=2)
check("spaced revision prefers ~7 days, no orphans",
      [r["Headword / phrase"] for r in rev]
      == ["diligence", "scrutiny"], rev)

# --- shadow repair ---------------------------------------------------------
items = [{"id": "a1", "headline": "Banks propose bond plan",
          "facts": [{"quote": "Banks proposed converting loans into "
                      "bonds under an unprecedented debt restructuring "
                      "plan to ease financial pressure."}],
          "body_text": "Banks propose bond plan\n"
                       "Banks proposed converting loans into bonds "
                       "under an unprecedented debt restructuring plan "
                       "to ease financial pressure on the steelmaker. "
                       "Lenders said the debt restructuring would also "
                       "enable fresh working capital financing for "
                       "production.",
          "source": "Test", "url": "", "date": "2026-12-19"}]
broken = {"date": "2026-12-19", "words": [], "revision_words": [],
          "phrases": [{"Phrase": "debt restructuring",
                       "English explanation": "Renegotiating debt",
                       "Article headline": "Banks propose bond plan",
                       "Original example 1":
                       "12 December, 2026, 10:00 am\nBanks proposed "
                       "converting loans into bonds under an "
                       "unprecedented debt restructuring plan to ease "
                       "financial pressure on the steelmaker.",
                       "Original example 2":
                       "12 December, 2026, 10:00 am\nBanks proposed "
                       "converting loans into bonds under an "
                       "unprecedented debt restructuring plan to ease "
                       "financial pressure on the steelmaker.",
                       "Common collocations / grammar pattern":
                       "debt restructuring plan; a debt restructuring "
                       "filed by"}]}
repaired = vq.shadow_repair_vocab(broken, items)
p = repaired["phrases"][0]
check("repair splits glued phrase example",
      "\n" not in p["Original example 1"]
      and "10:00 am" not in p["Original example 1"], p)
check("repair de-duplicates phrase examples",
      p["Original example 1"] != p["Original example 2"]
      and p["Original example 2"], p)
check("repair cleans collocations",
      p["Common collocations / grammar pattern"]
      == "debt restructuring plan", p)
check("repair preserves counts",
      len(repaired["phrases"]) == 1 and len(repaired["words"]) == 0)
check("repair does not mutate input",
      "\n" in broken["phrases"][0]["Original example 1"])

# Plural phrase occurrence must not blank the shipped example
# (promoted replay Dec 19: "non-performing loans" ranked zero
# candidates under a strict whole-phrase check).
_plural = {"date": "2026-12-19", "words": [], "revision_words": [],
           "phrases": [{"Phrase": "non-performing loan",
                        "English explanation": "A loan in default",
                        "Article headline": "Banks report defaults",
                        "Original example 1":
                        "Non-performing loans rose sharply across "
                        "the banking sector during the last quarter, "
                        "the central bank reported.",
                        "Original example 2": "",
                        "Common collocations / grammar pattern": ""}]}
_repaired_plural = vq.shadow_repair_vocab(_plural, [])
check("repair keeps plural phrase example",
      "Non-performing loans rose" in
      _repaired_plural["phrases"][0]["Original example 1"],
      _repaired_plural["phrases"][0])

print()
if FAILURES:
    print("FAILURES:", len(FAILURES))
    for f in FAILURES:
        print(" -", f)
    sys.exit(1)
print("ALL PASS")
