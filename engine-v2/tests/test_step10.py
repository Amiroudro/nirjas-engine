#!/usr/bin/env python3
"""Test Step 10 vocabulary (engine v2).

Runnable as:  python3 tests/test_step10.py   (from engine-v2/)
or:            python3 test_step10.py        (from engine-v2/tests/)

Asserts: exactly 20 words + 10 phrases + 5 revision words; every
word/phrase traces to a verbatim article sentence; every word carries
a Bengali meaning and an English definition; output keys match the
v1 app contract exactly; revision words come from previous editions
and never duplicate today's words. Plus a live-coverage check: the
bank must match >=20 words and >=10 phrases on the real 14 Nov
kept-article summaries (a stricter test than the dry-run, which uses
full body text).
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = HERE.parent
sys.path.insert(0, str(ENGINE))

import step10_vocab  # noqa: E402  (for GATE_PATH monkeypatching)
from step10_vocab import (  # noqa: E402
    WORD_KEYS, PHRASE_KEYS, _find_example, _is_good_example,
    _usable_para, _family_root, _item_text, _word_re,
    load_top1500, load_top3000, load_gate,
    build_vocab, load_bank, load_previous_words)

FAILURES = []


def check(name, ok, detail=""):
    print("  %s %s%s" % ("PASS" if ok else "FAIL", name,
                         ("  " + str(detail)) if (detail and not ok) else ""))
    if not ok:
        FAILURES.append(name + " " + str(detail))


def _item(iid, headline, quotes, source="Test Paper", date="2026-11-15"):
    body = " ".join(quotes)
    return {"id": iid, "headline": headline, "score": 2,
            "topic_primary": "BD-GOV",
            "facts": [{"what": "fact", "value": "", "unit": "",
                       "date": date, "status": "happened", "quote": q}
                      for q in quotes],
            "body_text": body, "source": source,
            "url": "https://example.com/%s" % iid, "date": date,
            "published": date + "T06:00:00+00:00"}


def synthetic_items():
    return [
        _item("s1", "Cabinet approves ordinance after tribunal verdict",
              ["The cabinet approved the ordinance after the tribunal "
               "delivered its verdict on the corruption allegation.",
               "The government will implement the fiscal policy and "
               "protect the rule of law."]),
        _item("s2", "Inflation rises as deficit widens",
              ["Inflation rose as the deficit widened, while revenue "
               "fell and export earnings dropped.",
               "The central bank raised the interest rate as the "
               "monetary policy tightened and the trade deficit grew."]),
        _item("s3", "Remittance slows, reserves fall",
              ["Remittance inflow slowed while foreign exchange reserves "
               "fell, and the gross domestic product growth was revised "
               "down.",
               "The budget deficit widened as public procurement costs "
               "rose."]),
        _item("s4", "Cyclone floods coast as climate talks stall",
              ["The cyclone brought flood waters, and climate change "
               "made the emission cuts crucial for sustainable "
               "development.",
               "Renewable energy can help, but the damage will escalate "
               "if the drought continues."]),
        _item("s5", "Curriculum changes before admissions open",
              ["The curriculum changed before admission opened, and "
               "scholarship offers rose as higher education expanded.",
               "Students must pledge to follow the rules, and the "
               "university will launch the new syllabus next year."]),
        _item("s6", "Minister to reveal plan, postpone decision",
              ["The minister will reveal the plan and postpone the "
               "decision, but the economy may thrive if exports rebound.",
               "Human rights groups warned that law and order must "
               "improve and food security remains a concern."]),
    ]


def _prev_words():
    # 8 previous-edition records: 6 fresh + 2 overlapping today's words.
    def rec(w):
        return {"Headword / phrase": w, "IPA": "/x/", "Bangla phonetic": "ব",
                "Part of speech / type": "Noun", "Difficulty": "Basic",
                "Bangla meaning": "অর্থ", "English definition": "def",
                "Synonyms": "", "Antonyms": "",
                "Word family / derivatives": "",
                "Collocations / patterns": "",
                "Original example": "Old example with %s." % w,
                "Newspaper context note": "old headline",
                "Source publication": "Old Paper",
                "Article headline": "old headline",
                "Publication date": "2026-11-14",
                "Direct source URL": "https://example.com/old",
                "BCS / Bank relevance": "old", "Priority": "High"}
    return [rec(w) for w in
            ["stagnant", "robust", "feasible", "inevitable", "plunge",
             "withstand", "cabinet", "inflation"]]


def test_load_previous_words_skips_scratch():
    """Phase 3 regression (found issue, Phase 2 notes): the old
    load_previous_words sorted vocab files by PATH, so
    runs/_scratch-unit-fix/vocab-2026-11-15.json sorted before every
    dated dir and revision words silently always came from that stale
    15 Nov scratch file. Only real edition dirs (YYYY-MM-DD, plus
    -fallback) count now, newest first."""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        runs = Path(td)
        scratch = runs / "_scratch-unit-fix"
        scratch.mkdir()
        (scratch / "vocab-2026-11-15.json").write_text(
            json.dumps({"words": [{"Headword / phrase": "stale-scratch-word"}]}),
            encoding="utf-8")
        dated = runs / "2026-11-29"
        dated.mkdir()
        (dated / "vocab-2026-11-29.json").write_text(
            json.dumps({"words": [{"Headword / phrase": "fresh-dated-word"}]}),
            encoding="utf-8")
        prev = load_previous_words("2026-11-30", runs_dir=runs,
                                   editions_dir=runs / "no-such-dir")
        heads = [r.get("Headword / phrase") for r in prev]
        check("load_previous_words ignores _scratch* dirs",
              "stale-scratch-word" not in heads
              and "fresh-dated-word" in heads, str(heads))
        # Same-date and future files are still excluded.
        prev2 = load_previous_words("2026-11-29", runs_dir=runs,
                                    editions_dir=runs / "no-such-dir")
        check("load_previous_words excludes same-date vocab",
              all(r.get("Headword / phrase") != "fresh-dated-word"
                  for r in prev2), str(prev2))


_QUALITY_FLAGS = ("NIRJAS_VOCAB_EXAMPLE_RANK", "NIRJAS_VOCAB_PREREQ_ORDER",
                  "NIRJAS_VOCAB_PHRASE_GUARD",
                  "NIRJAS_VOCAB_REVISION_SPACED")


def _quality_off(fn):
    """Picker-mechanics tests run with the promoted Phase 5 quality
    fixes (ADR-0006, default ON) rolled back: synthetic fixture
    sentences are severe examples by design, and spaced revision
    intentionally breaks previous-edition order. Promotion behaviour
    is covered by test_vocab_quality.py."""
    def wrap(*a, **k):
        old = {f: os.environ.get(f) for f in _QUALITY_FLAGS}
        for f in _QUALITY_FLAGS:
            os.environ[f] = "0"
        try:
            return fn(*a, **k)
        finally:
            for f, v in old.items():
                if v is None:
                    os.environ.pop(f, None)
                else:
                    os.environ[f] = v
    return wrap


@_quality_off
def test_synthetic():
    print("== synthetic items (controlled vocabulary) ==")
    # The picker-mechanics test: run it with NO gate file (hard
    # guards only), so the gate's DEMOTE/KILL outcomes do not shrink
    # the synthetic pool. The gate itself is covered by
    # test_gate_picker; this test is about ranking/dedupe/counts.
    old_gate = step10_vocab.GATE_PATH
    step10_vocab.GATE_PATH = "/tmp/does-not-exist-gate.json"
    try:
        items = synthetic_items()
        vocab = build_vocab(items, "2026-11-15",
                            previous_words=_prev_words())
    finally:
        step10_vocab.GATE_PATH = old_gate
    print("  stats: %s" % vocab["stats"])
    check("exactly 20 words", len(vocab["words"]) == 20,
          len(vocab["words"]))
    check("exactly 10 phrases", len(vocab["phrases"]) == 10,
          len(vocab["phrases"]))
    check("exactly 5 revision words", len(vocab["revision_words"]) == 5,
          len(vocab["revision_words"]))
    check("no shortfall flags",
          not (vocab["stats"]["short_words"]
               or vocab["stats"]["short_phrases"]
               or vocab["stats"]["short_revision"]),
          vocab["stats"])

    # Traceability: every example is verbatim in some item's text.
    all_text = []
    for it in items:
        all_text.append(it["body_text"])
        all_text.extend(f["quote"] for f in it["facts"])
    for w in vocab["words"]:
        check("word %r: example verbatim in an article"
              % w["Headword / phrase"],
              w["Original example"] and any(
                  w["Original example"] in t for t in all_text),
              w["Original example"][:60])
        check("word %r: Bengali meaning + definition present"
              % w["Headword / phrase"],
              bool(w["Bangla meaning"]) and bool(w["English definition"]))
        check("word %r: keys match v1 contract"
              % w["Headword / phrase"],
              list(w.keys()) == WORD_KEYS, list(w.keys()))
    for p in vocab["phrases"]:
        check("phrase %r: example 1 verbatim in an article" % p["Phrase"],
              p["Original example 1"] and any(
                  p["Original example 1"] in t for t in all_text),
              p["Original example 1"][:60])
        check("phrase %r: Bengali meaning + explanation present"
              % p["Phrase"],
              bool(p["Bangla meaning"])
              and bool(p["English explanation"]))
        check("phrase %r: keys match v1 contract" % p["Phrase"],
              list(p.keys()) == PHRASE_KEYS, list(p.keys()))

    # Revision: first 5 non-overlapping previous words, in order.
    today = {w["Headword / phrase"] for w in vocab["words"]}
    rev = [r["Headword / phrase"] for r in vocab["revision_words"]]
    check("revision: 5 words, none in today's 20",
          len(rev) == 5 and not (set(rev) & today), rev)
    check("revision: in previous-edition order",
          rev == ["stagnant", "robust", "feasible", "inevitable",
                  "plunge"], rev)
    print("  words: %s"
          % [w["Headword / phrase"] for w in vocab["words"]])
    print("  phrases: %s" % [p["Phrase"] for p in vocab["phrases"]])


def test_gate_lists():
    """Rudro's gate data (2026-12-10): top1500 (wordfreq) and
    top3000 (Oxford) load, and the Dec 9+10 calibration words sit
    where the gate says they sit."""
    print("== gate lists ==")
    t15 = load_top1500()
    t3 = load_top3000()
    check("gate: top1500 has 1500 words", len(t15) == 1500, len(t15))
    check("gate: top3000 has 2978 words", len(t3) == 2978, len(t3))
    for w in ("bill", "close", "change", "action"):
        check("gate: %s in top1500" % w, w in t15, w)
    check("gate: impose in top3000, not top1500",
          "impose" in t3 and "impose" not in t15, "impose")
    for w in ("integrity", "alliance", "dispute", "negotiate"):
        check("gate: %s in neither list" % w,
              w not in t15 and w not in t3, w)
    for w in ("affair", "conflict", "friendly"):
        check("gate: %s in top3000" % w, w in t3, w)


def test_family_root():
    """Family/root rule (Rudro, 2026-12-10): a word that is a form
    of an easier (top3000/top1500) word dies. The 8 Dec 9+10 family
    kills die; the 4 survivors, the prefix words and the false
    roots survive."""
    print("== family root ==")
    easy = load_top1500() | load_top3000()
    kills = {"progressive": "progress", "inclusion": "include",
             "completion": "complete", "delayed": "delay",
             "planned": "plan", "encouraging": "encourage",
             "stability": "stable", "recommendation": "recommend"}
    for w, root in kills.items():
        got = _family_root(w, easy)
        check("family: %s -> %s" % (w, root), got == root, got)
    for w in ("integrity", "alliance", "dispute", "negotiate",
              "stringent", "evening", "critical", "ally", "early",
              "only", "enact", "suppress",
              "ubiquitous", "pernicious", "tenacious", "esoteric"):
        check("family: %s survives" % w,
              _family_root(w, easy) is None, _family_root(w, easy))
    check("family: liquidity dies (root liquid)",
          _family_root("liquidity", easy) == "liquid",
          _family_root("liquidity", easy))


def test_gate_picker():
    """Gate enforcement in the picker (2026-12-10): a DEMOTE/KILL
    word in the gate file is never a daily-20 headword; a KEEP word
    is picked even when a hard guard (top1500) would skip it; a
    top1500 / family-killed word with NO gate entry is skipped by
    the hard guards."""
    print("== gate picker ==")
    import json as _json
    import tempfile as _tf
    gate = {"words": [
        {"word": "abate", "outcome": "DEMOTE",
         "reason": "test demote"},
        {"word": "close", "outcome": "KEEP",
         "reason": "test keep beats top1500"},
    ]}
    with _tf.NamedTemporaryFile("w", suffix=".json",
                                delete=False) as f:
        _json.dump(gate, f)
        gate_path = f.name
    old = step10_vocab.GATE_PATH
    step10_vocab.GATE_PATH = gate_path
    try:
        bank = {"words": [
            {"w": "abate", "pos": "Verb", "diff": "Advanced",
             "bn": "অর্থ", "def": "def"},
            {"w": "close", "pos": "Verb", "diff": "Basic",
             "bn": "অর্থ", "def": "def"},
            {"w": "progressive", "pos": "Adjective",
             "diff": "Intermediate", "bn": "অর্থ", "def": "def"},
            {"w": "quaint", "pos": "Adjective", "diff": "Basic",
             "bn": "অর্থ", "def": "def"},
        ], "phrases": []}
        items = [_item("g1", "Gate words",
                       ["The story mentioned abate yesterday.",
                        "The story mentioned close yesterday.",
                        "The story mentioned progressive yesterday.",
                        "The story mentioned quaint yesterday."])]
        vocab = build_vocab(items, "2026-11-15", bank=bank,
                            previous_words=[])
        got = [w["Headword / phrase"] for w in vocab["words"]]
        check("gate: DEMOTE word not picked", "abate" not in got, got)
        check("gate: KEEP beats the top1500 guard",
              "close" in got, got)
        check("gate: family-killed word (no gate entry) not picked",
              "progressive" not in got, got)
        check("gate: stats count the blocks",
              vocab["stats"]["gate_blocked"] == 1
              and vocab["stats"]["gate_family"] == 1,
              vocab["stats"])
    finally:
        step10_vocab.GATE_PATH = old


def test_usable_para():
    """usable_para (Rudro, 2026-12-10): a paragraph is usable only
    with >= 8 words, a real sentence, no chrome start, and not the
    article's own headline. On the real Dec 10 Ganga item, the
    dispute example must come from a real paragraph, never the
    headline list."""
    print("== usable_para ==")
    head = "The India-Bangladesh Ganga dispute is not about water"
    check("usable: real paragraph passes",
          _usable_para("The Ganges water dispute has always been "
                       "more about politics than water.", head), True)
    check("usable: headline block fails",
          not _usable_para(head, head), head)
    check("usable: dateline fails (too short)",
          not _usable_para("10 December, 2026, 12:35 am", head), True)
    check("usable: chrome start fails",
          not _usable_para("Share this article with friends and "
                           "family across the country today.", head),
          True)
    check("usable: footer list fails",
          not _usable_para("Most were Gen Z, shows EC data 3 In a "
                           "new book, a writer remembers her mother.",
                           head), True)
    import json as _json
    import os as _os
    p = ENGINE / "runs" / "2026-12-10" / "items-2026-12-10.json"
    if not _os.path.exists(p):
        print("  !! Dec 10 run files missing — usable_para live "
              "check skipped")
        return
    raw = _json.load(open(p))
    items = raw["items"] if isinstance(raw, dict) else raw
    ganga = [it for it in items if it.get("id") == "a006"]
    if not ganga:
        print("  !! Ganga item missing — usable_para live check "
              "skipped")
        return
    _s, _q, body = _item_text(ganga[0])
    check("usable: real dispute sentence in body pool",
          "The Ganges water dispute has always been more about "
          "politics than water." in body, body)
    check("usable: headline-list sentence NOT in body pool",
          not any("This book examines how older generations" in s
                  for s in body), body)


def test_example_whole_word_and_fragments():
    """Whole-word examples + no fragments (2026-12-10, Dec 10 rebuild).

    (1) The exact-form check is a whole-word match: a sentence that
    only contains the headword inside another word ("ally" inside
    "eventually") is NOT an example for "ally" — the Dec 10 'ally'
    example was exactly this bug. (2) _sentences does not split on
    "..." (ellipsis), so a quoted sentence keeps its head: the Dec 10
    'apathy' quote "Everyone who truly loves this country... must now
    throw off their apathy." stays one sentence. (3) A sentence that
    starts with a lowercase letter is a fragment, not an example.
    """
    print("== whole-word examples + fragments ==")
    from step10_vocab import _sentences
    items = [_item("w1", "Israel seeks support",
                   ["While an Eisenkot government would leave Netanyahu "
                    "out of office, few Israelis would entirely discount "
                    "him eventually staging another comeback."])]
    bank = {"words": [
        {"w": "ally", "pos": "Noun", "diff": "Basic",
         "bn": "মিত্র", "def": "a supporter"},
    ], "phrases": []}
    vocab = build_vocab(items, "2026-11-15", bank=bank,
                        previous_words=[])
    got = [w["Headword / phrase"] for w in vocab["words"]]
    check("whole-word: 'ally' not picked from an 'eventually' sentence",
          "ally" not in got, got)
    sents = _sentences("Everyone who truly loves this country... must "
                       "now throw off their apathy. No-one can say they "
                       "didn't see this coming.")
    check("ellipsis: quoted sentence stays whole",
          len(sents) == 2
          and sents[0] == "Everyone who truly loves this country... "
          "must now throw off their apathy.",
          sents)
    sents2 = _sentences("\"The bank must hand over the assets within 30 "
                        "working days.\" A customer will be considered "
                        "inactive if they have not inspected their locker.")
    check("quote-end: sentence ending '.\"' still splits",
          len(sents2) == 2
          and sents2[1] == "A customer will be considered inactive if "
          "they have not inspected their locker.",
          sents2)
    check("fragment: lowercase-start sentence is not a good example",
          not _is_good_example("must now throw off their apathy."),
          "must now throw off their apathy.")
    check("fragment: the whole quoted sentence IS a good example",
          _is_good_example("Everyone who truly loves this country... "
                           "must now throw off their apathy."),
          "apathy quote")


def test_exclude_words():
    """exclude_words (2026-12-10, Rudro's test): an excluded headword
    never matches, and the next-ranked word fills its slot."""
    print("== exclude_words ==")
    bank = {"words": [
        {"w": "abate", "pos": "Verb", "diff": "Advanced",
         "bn": "অর্থ", "def": "def"},
        {"w": "quaint", "pos": "Adjective", "diff": "Basic",
         "bn": "অর্থ", "def": "def"},
    ], "phrases": []}
    items = [_item("x1", "Words",
                   ["The story mentioned abate yesterday.",
                    "The story mentioned quaint yesterday."])]
    vocab = build_vocab(items, "2026-11-15", bank=bank,
                        previous_words=[],
                        exclude_words={"abate"})
    got = [w["Headword / phrase"] for w in vocab["words"]]
    check("exclude: excluded word not picked", "abate" not in got, got)
    check("exclude: next-ranked word fills the slot",
          got == ["quaint"], got)
    check("exclude: stat counts it",
          vocab["stats"]["excluded_words"] == 1, vocab["stats"])


@_quality_off
def test_ranking_difficulty_first():
    """Difficulty-first ranking (2026-12-10): Advanced first, then
    Intermediate, then Basic; within a difficulty, most articles,
    then longer word, then A-Z. Frequency-first picked the commonest
    words (close, direct, friendly) because common words occur in
    the most articles. The floor: at least 12 Advanced in the daily
    20 whenever that many matched; never a Basic while an unused
    Intermediate/Advanced word matched."""
    print("== difficulty-first ranking ==")

    def bank_of(adv, inter, basic):
        words = []
        for w in adv:
            words.append({"w": w, "pos": "Noun", "diff": "Advanced",
                          "bn": "অর্থ", "def": "def"})
        for w in inter:
            words.append({"w": w, "pos": "Noun", "diff": "Intermediate",
                          "bn": "অর্থ", "def": "def"})
        for w in basic:
            words.append({"w": w, "pos": "Noun", "diff": "Basic",
                          "bn": "অর্থ", "def": "def"})
        return {"words": words, "phrases": []}

    def quote(w):
        return "The story mentioned %s yesterday." % w

    # 14 Advanced (1 hit each) + 10 Intermediate (1 hit each) +
    # 12 Basic (5 hits each: frequency-first would pick them).
    adv = ["abate", "aberration", "abject", "abrogate", "acumen",
           "adversity", "alacrity", "ameliorate", "anomaly",
           "antipathy", "apathy", "arduous", "ascertain", "assiduous"]
    inter = ["mandate", "amendment", "protocol", "conviction",
             "quorum", "consensus", "plebiscite", "treasury",
             "boundary", "tribunal"]
    basic = ["quaint", "plump", "soggy", "drowsy", "murky", "terse",
             "witty", "shabby", "sturdy", "gloomy", "clumsy", "frisky"]
    items = []
    for i in range(5):
        items.append(_item("f%d" % i, "Frequent words",
                           [quote(w) for w in basic]))
    items.append(_item("r1", "Rare words",
                       [quote(w) for w in adv + inter]))
    vocab = build_vocab(items, "2026-11-15", bank=bank_of(adv, inter,
                                                          basic),
                        previous_words=[])
    got = [w["Headword / phrase"] for w in vocab["words"]]
    check("ranking: exactly 20 words", len(got) == 20, len(got))
    check("ranking: 14 Advanced picked (floor 12 met)",
          vocab["stats"]["advanced_picked"] == 14,
          vocab["stats"])
    check("ranking: no Basic picked while Advanced/Intermediate "
          "matched", vocab["stats"]["basic_picked"] == 0,
          vocab["stats"])
    check("ranking: Advanced come before Intermediate",
          all(got.index(a) < got.index(b)
              for a in adv for b in inter if b in got),
          got)
    check("ranking: matched counts by difficulty",
          vocab["stats"]["matched_advanced"] == 14
          and vocab["stats"]["matched_intermediate"] == 10
          and vocab["stats"]["matched_basic"] == 12,
          vocab["stats"])

    # Floor when fewer than 12 Advanced matched: all available
    # Advanced are picked, still no Basic while Intermediate remain.
    adv8 = adv[:8]
    items2 = []
    for i in range(5):
        items2.append(_item("g%d" % i, "Frequent words",
                            [quote(w) for w in basic]))
    items2.append(_item("r2", "Rare words",
                        [quote(w) for w in adv8 + inter]))
    vocab2 = build_vocab(items2, "2026-11-15",
                         bank=bank_of(adv8, inter, basic),
                         previous_words=[])
    got2 = [w["Headword / phrase"] for w in vocab2["words"]]
    check("floor: all 8 available Advanced picked",
          all(a in got2 for a in adv8)
          and vocab2["stats"]["advanced_picked"] == 8,
          vocab2["stats"])
    # Only 8 Advanced + 10 Intermediate matched (18 non-Basic), so
    # 2 Basics MUST fill the daily 20 — but only after every
    # available Intermediate/Advanced word is taken.
    check("floor: Basics only fill leftover slots",
          vocab2["stats"]["intermediate_picked"] == 10
          and vocab2["stats"]["basic_picked"] == 2,
          vocab2["stats"])


def test_example_junk_rejected():
    """Example finder rejects footer/headline-list junk (2026-12-10)
    and keeps real sentences. Each bad case triggers exactly one
    rule; each good case is a real Dec 9/10 example shape."""
    print("== example junk rejected ==")
    bad = {
        # Bare headline: no terminal punctuation.
        "bare headline":
            "Delhi Police Imposes 60-Day Drone Ban Near IGI Airport "
            "Amid Terror Attack Fears",
        # Timestamp: headline + dateline glued to a sentence.
        "timestamp":
            "Mongla Port chairman calls for reforms to ensure "
            "transparency, accountability 08 December, 2026, 07:55 pm "
            "The chairman says digitalisation is essential.",
        # Numbered "most read" list item.
        "list number":
            "Most were Gen Z, shows EC data 3 In a new book, a writer "
            "remembers her mother.",
        # Sub-headline glued to the next sentence.
        "sub-headline colon":
            "Beyond emissions reduction: Addressing Bangladesh's "
            "development challenges The recommendations come at a "
            "critical juncture for Bangladesh.",
        # Glued headline list, over the length cap (the real Dec 10
        # 'dispute' example, 369 chars: several bare headlines with
        # no sentence breaks between them).
        "glued list":
            "The India-Bangladesh Ganga dispute is not about water "
            "– it has always been about politics This book examines "
            "how older generations in India are coping as the young "
            "migrate to other cities ‘Did not vote, votes taken away "
            "from us’: How BJP allegedly rigged a Muslim-majority "
            "seat in Bengal Anant Gupta & Ayush Tiwari despite "
            "threats, falling ad revenues and rising costs.",
        # List header marker.
        "rush hour header":
            "9 Rush Hour: Madurai dargah allowed to hold annual "
            "festival, HC asks why.",
    }
    for name, s in bad.items():
        check("junk rejected: %s" % name, not _is_good_example(s), s[:60])
    good = {
        # Real sentence, ends with a period.
        "real sentence":
            "Around 500 million of the people affected live in Africa, "
            "in the continent's northeast and in countries close to "
            "the equator.",
        # Real clause before a colon: verb present, kept.
        "colon with verb":
            "The roadmap focuses on five areas: macroeconomic "
            "stability, trade and market access, industrial "
            "transformation and human capital development.",
        # Parenthetical date (no time) is not a timestamp.
        "parenthetical date":
            "The call was made at a national seminar presenting the "
            "findings of a study at Pan Pacific Sonargaon Hotel in "
            "Dhaka today (7 December), according to the press "
            "release.",
    }
    for name, s in good.items():
        check("good kept: %s" % name, _is_good_example(s), s[:60])
    # End to end: junk first in the body, good second — the good
    # sentence is returned, never the junk one.
    junk = ("9 Rush Hour: Madurai dargah allowed to hold annual "
            "festival, HC asks why CJP and AISA targeted and more 10 "
            "The India-Bangladesh Ganga dispute is not about water.")
    good_s = "The annual festival drew thousands of visitors to the city."
    ex = _find_example("festival", _word_re("festival", "Noun"), [],
                       [junk, good_s])
    check("_find_example skips junk, returns the real sentence",
          ex == good_s, ex)


def test_plural_example():
    """Example must contain the exact headword (Level 1 wiring, 2026-11-15).

    _word_re tolerates inflections, so "factory" matches "factories"
    — but the app validator requires the example to contain the
    headword as a substring, and "factories" does not contain
    "factory". A word whose sentences carry only the plural form is
    dropped; a word with an exact-form sentence keeps that example.
    """
    print("== plural-only examples ==")
    bank = {"words": [
        {"w": "factory", "pos": "Noun", "diff": "Basic",
         "bn": "কারখানা", "def": "a building where goods are made"},
        {"w": "monarchy", "pos": "Noun", "diff": "Basic",
         "bn": "রাজতন্ত্র", "def": "rule by a king or queen"},
    ], "phrases": []}
    items = [
        _item("p1", "RMG unrest shuts factories",
              ["RMG unrest: 50 factories remain closed in Savar-Ashulia."]),
        _item("p2", "Monarchies face reform",
              ["The ceremony recognised monarchies for their reforms.",
               "The monarchy said it would publish its annual report."]),
    ]
    vocab = build_vocab(items, "2026-11-15", bank=bank)
    got = {w["Headword / phrase"]: w for w in vocab["words"]}
    check("plural-only word 'factory' is dropped",
          "factory" not in got, list(got))
    check("'monarchy' kept with the exact-form example",
          "monarchy" in got
          and "monarchy" in got["monarchy"]["Original example"].lower()
          and "monarchies" not in got["monarchy"]["Original example"].lower(),
          got.get("monarchy", {}).get("Original example", ""))


def test_live_coverage():
    """Bank coverage on the real 14 Nov kept-article summaries."""
    print("== live coverage (14 Nov kept summaries, stricter than body) ==")
    run14 = ENGINE / "runs" / "2026-11-14"
    arts_path = run14 / "articles-2026-11-14.json"
    dec_path = run14 / "decisions-2026-11-14.json"
    if not (arts_path.exists() and dec_path.exists()):
        print("  !! 14 Nov run files missing — coverage check skipped")
        return
    arts = json.loads(arts_path.read_text(encoding="utf-8"))
    arts = arts.get("articles", arts) if isinstance(arts, dict) else arts
    decs = json.loads(dec_path.read_text(encoding="utf-8"))
    decided = decs.get("decisions", decs) if isinstance(decs, dict) else decs
    keep_ids = {d["id"] for d in decided if d.get("decision") == "keep"}
    items = []
    for a in arts:
        if a.get("id") not in keep_ids:
            continue
        summary = (a.get("summary") or a.get("description") or "").strip()
        if not summary:
            continue
        items.append(_item(a["id"], a.get("title", ""), [summary],
                           source=a.get("source", ""),
                           date=(a.get("published", "")[:10]
                                 or "2026-11-14")))
    print("  kept items with summaries: %d" % len(items))
    prev = load_previous_words("2026-11-15", runs_dir=ENGINE / "runs",
                               editions_dir=ENGINE.parent / "editions")
    vocab = build_vocab(items, "2026-11-15", previous_words=prev)
    print("  stats: %s" % vocab["stats"])
    check("live coverage: >=20 bank words match kept summaries",
          vocab["stats"]["matched_words"] >= 20,
          vocab["stats"]["matched_words"])
    # Phrases need longer text than a 1-2 sentence summary, so the
    # summary bar is >=3; the full-body dry-run is the real 10-phrase
    # test (see TEST_REPORT_2026-11-15.md). The bar was >=5 when the
    # fixture still carried the original 14 Nov summaries (52 words /
    # 7 phrases, report 2026-11-14 17:31); articles-2026-11-14.json
    # was rewritten 2026-11-15 11:58 with the fetched bodies lost
    # (0 bodies on kept articles), so summaries now yield 3 phrases.
    # Do NOT raise the bar back without restoring the bodies.
    check("live coverage: >=3 bank phrases match kept summaries",
          vocab["stats"]["matched_phrases"] >= 3,
          vocab["stats"]["matched_phrases"])
    check("live coverage: 20 words selected",
          len(vocab["words"]) == 20, len(vocab["words"]))
    check("live coverage: 5 revision words (from v1 editions)",
          len(vocab["revision_words"]) == 5,
          len(vocab["revision_words"]))


@_quality_off
def test_dedupe_and_enrichment():
    """Dedupe + curated-enrichment-first (Phase 0 ws1, 2026-11-18).

    A headword used in any earlier edition is never selected again
    (17 Nov repeated "postpone" from 13 Nov); the next-ranked words
    fill the slots. Enrichment comes from rules/enrichment.json
    first, falling back to the v1 archive record.
    """
    import tempfile
    from step10_vocab import (_word_enrichment, load_enrichment,
                              load_v1_enrichment)
    print("== dedupe + curated enrichment first ==")
    with tempfile.TemporaryDirectory() as td:
        ed = Path(td) / "editions"
        ed.mkdir()
        prior = {"words": [
            {"Headword / phrase": "cabinet"},
            {"Headword / phrase": "inflation"},
            {"Headword / phrase": "decision", "IPA": "/old/",
             "Bangla phonetic": "", "Synonyms": "old syn",
             "Antonyms": "", "Word family / derivatives": "",
             "Collocations / patterns": ""},
        ], "phrases": [{"Phrase": "fiscal policy"}]}
        (ed / "data-2026-11-14.json").write_text(
            json.dumps(prior), encoding="utf-8")
        runs = Path(td) / "runs"
        runs.mkdir()
        vocab = build_vocab(synthetic_items(), "2026-11-15",
                            runs_dir=runs, editions_dir=ed,
                            previous_words=_prev_words())
        got_w = [w["Headword / phrase"] for w in vocab["words"]]
        got_p = [p["Phrase"] for p in vocab["phrases"]]
        check("dedupe: 'cabinet'/'inflation' from 14 Nov not re-selected",
              "cabinet" not in got_w and "inflation" not in got_w, got_w)
        check("dedupe: 'decision' from 14 Nov not re-selected "
              "(gate: top1500, not dedupe)",
              "decision" not in got_w, got_w)
        check("dedupe: still exactly 20 words (next-ranked fill in)",
              len(got_w) == 20, len(got_w))
        check("dedupe: 'fiscal policy' from 14 Nov not re-selected",
              "fiscal policy" not in got_p, got_p)
        check("dedupe: still exactly 10 phrases",
              len(got_p) == 10, len(got_p))
        check("dedupe: no shortfall flags",
              not (vocab["stats"]["short_words"]
                   or vocab["stats"]["short_phrases"]
                   or vocab["stats"]["short_revision"]),
              vocab["stats"])
        check("dedupe: stats count the dropped words "
              "('decision' is gate-blocked, not deduped)",
              vocab["stats"]["deduped_words"] == 2
              and vocab["stats"]["deduped_phrases"] == 1
              and vocab["stats"]["gate_blocked"] >= 1,
              vocab["stats"])

    # Curated enrichment wins over the archive; the archive fills
    # words the curated file does not cover.
    cur_w, cur_p = load_enrichment()
    bank = load_bank()
    check("enrichment: curated file covers the whole bank",
          len(cur_w) == len(bank["words"])
          and len(cur_p) == len(bank["phrases"]),
          (len(cur_w), len(cur_p)))
    arch_w, _arch_p = load_v1_enrichment()
    # 'decision' was the old probe word; the gate KILLed it
    # (top1500) and the merge removed it from the bank and the
    # curated file, so the probe moves to 'tribunal' (KEEP), whose
    # curated IPA/synonyms still differ from the stale archive.
    got = _word_enrichment("tribunal", cur_w, arch_w)
    check("enrichment: curated IPA/synonyms beat the stale archive",
          got["IPA"] == "/traɪˈbjuːnəl/"
          and got["Synonyms"] == "court; judicature"
          and got["Bangla phonetic"] == "ট্রাইব্যুনাল", got)
    got2 = _word_enrichment("postpone", cur_w, arch_w)
    check("enrichment: archive fills a word the curated file lacks",
          got2["IPA"] == "/poʊstˈpoʊn/"
          and got2["Synonyms"] != "", got2)
    for w, e in cur_w.items():
        check("enrichment: word %r fully filled" % w,
              all(str(e.get(k, "")).strip() for k in
                  ("ipa", "bangla_phonetic", "synonyms", "antonyms",
                   "word_family", "collocations")), e)
    for p, e in cur_p.items():
        check("enrichment: phrase %r has collocations" % p,
              bool(str(e.get("collocations", "")).strip()), e)


def main():
    bank = load_bank()
    print("bank: %d words, %d phrases"
          % (len(bank["words"]), len(bank["phrases"])))
    test_load_previous_words_skips_scratch()
    test_synthetic()
    test_ranking_difficulty_first()
    test_exclude_words()
    test_gate_lists()
    test_family_root()
    test_gate_picker()
    test_usable_para()
    test_example_whole_word_and_fragments()
    test_example_junk_rejected()
    test_plural_example()
    test_dedupe_and_enrichment()
    test_live_coverage()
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
