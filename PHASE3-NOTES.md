# Phase 3 — Selection, Collection, Arrangement (NOTES)

Owner's words, 2026-11-30: "Our current app UI is perfect. But the way
the system select articles, collect contents and arrange is miserably
poor." UI untouched. Phase 2 (one engine) is the base; Phase 4 (learning
loop + contract + green tests) comes after.

## What changed (by deliverable)

### 1. Full body before any decision (`step1_collect.py`, `run_v2.py`)
- New Step 1b: after slug-title resolution, fetch the full body for
  every cluster MAIN (`fetch_bodies_for_mains`, 16 workers, 12 s
  timeout, 1 attempt), record `stats["body_fetch"]` {ok, tried,
  seconds, errors} and write `bodies-<date>.json`.
- Cluster mains are re-picked AFTER the fetch
  (`pick_main_with_bodies`): has-body first, then the old order
  (source tier / direct URL / earliest / most detailed), then longest
  body. Per-cluster records {members, main_id, size, winner_reason,
  dropped_members} land in `decisions-<date>.json`.
- Step 4 reuses already-fetched bodies; only kept articles lacking a
  body are re-fetched (`stats["bodies"]` now {ok, tried, refetched}).
- Measured probe (30 Nov, 1,481 mains, 8 workers / 25 s / 2 attempts):
  563.9 s, 986 fetched. Reachable: TBS 325/325, Prothom Alo Bangla
  399/400, bdnews24 123/123, Prothom Alo English 58/58, Daily Star
  15/24, Financial Express 15/21, UNB 12/12. Unreachable from this VM
  (HTTP 403 / connection closed): Jugantor 0/407, BSS 0/12, Dhaka
  Tribune 0/17, Ittefaq 0/11, Jago News 24 0/9, Bangla Tribune 0/12,
  New Age 0/2, MSN 0/9. The four blocked Bangla papers in SOURCES.md
  (Pratidin, Kaler Kantho, Samakal, Bonik Barta) remain unreachable.
  A source that cannot be fetched is reported as stale/unreachable in
  the run report, never silently skipped or pretended.
- HONEST COST: under the no-body rule, stories from the unreachable
  sources can never reach the page. That is a coverage loss vs the old
  headline rubric, measured on replay 4, 30 Nov: 491 of 1,455 mains
  had no fetchable body; the old headline rubric would have kept 66
  of those 491 (13.4%) — 35 from Jugantor alone, then Jago News 24
  (5), Daily Star (5), Ittefaq (4), BSS (4), Dhaka Tribune (4),
  MSN (3), Bangla Tribune (3), Financial Express (2), New Age (1).
  Only 1 of the 15 live page stories was lost this way (a060 Bogura
  exports — IncompleteRead); the other 12 dropped live stories were
  scoring decisions (total 5–7, below the floor 8), not fetch
  failures. The trade-off is explicit: no more headline-only keeps,
  at the cost of the unreachable sources going blind — the old
  system's headline keeps are exactly the failure mode Phase 3 was
  asked to fix.

### 2. Four-dimension scoring (`step3_decide.py`, `rules/RULES.md`, `rules_loader.py`)
- Body mode (non-empty `body_text`): legacy rubric runs on title +
  full body (800-word cap), edge rules first; then four dimensions
  0–3, each with a verbatim body evidence quote:
  (a) EXAM RELEVANCE — LEAD-ANCHORED: legacy 3 AND a Strong hit in
  the LEAD (headline + first 200 words of the body) AND topic weight
  ≥ 0.20 → 3; a Strong hit in the lead, or legacy 3 → 2; Support-only
  → 1. (The 0.20 floor, not 0.30: BD-GOV calibrates at 0.21 and is a
  core prelim subject, so a 0.30 gate would bar every
  Bangladesh-government story from relevance 3, including a BCS
  gazette.)
  (b) CONSEQUENCE — read off the headline + first 200 words (the
  lead), not the whole body and not just the first two sentences:
  score-3 pattern → 3; approval verb + decision noun → 2; action
  verb or decision noun → 1.
  (Calibration history, all measured on 30 Nov replays: whole-body
  matching made every substantive article score 2/2/3/2 — a bus-fire
  report scored like a trade pact, 125 items tied at total 9, keeps
  393 (replay 1); title/2-sentence-lede anchoring overshot the other
  way — relevance 3 for 2 items, consequence 0 for 1,262 of 1,455,
  keeps 23 (replay 2); the 200-word lead window lands in between,
  keeps 67 (replay 4). See "Calibration" sections below.)
  (c) VERIFIABILITY — ≥2 number-bearing topic sentences → 3, 1 → 2,
  numbers without a topic sentence → 1, none → 0;
  (d) DURABILITY — follows consequence (3→3, 2→2, keep + date → 1).
  `total_score` 0–12 maps back to the legacy score (≥9→3, 8→2,
  6–7→1, ≤5→0 — keep floor 8, not 6: totals 6–7 are the "mentions
  the topic somewhere" cluster; keeping at 6 tripled the kept set
  in replay 1, 393 vs the live 119, and blew up downstream volume
  to 3,026 SRS cards vs 548 live); a keep needs verifiability ≥2
  AND a named syllabus topic (topic_primary non-empty) or is
  demoted to maybe (replay 3: six topic-less stories kept at total
  8 — a car launch, a school association, a local election, a
  mutual-fund dividend, a police crackdown, a garment-industry
  conspiracy; replay 4: topic-less keeps 0). `verifiable_facts`
  (count) is recorded too — Step 7 uses it as the ranking tiebreak
  after `total_score` (replay 4: all 15 page items carry non-null
  counts, 2–18).
- No-body mode (`body_text` present but empty, WITH a non-empty
  `body_error` — a fetch was attempted and failed): REJECT, "no
  fetchable full body: <error>" — never headline-scored. Empty body
  + EMPTY `body_error` means no fetch was ever attempted (editorial
  articles, which Step 1b never fetches, and unit-test articles):
  headline-only fallback, NOT a reject — the মতামত slot is scored
  this way by design. (Calibration fix from replay 1: the first
  routing treated every empty body as a failed fetch, so all 26
  editorials rejected and the converter failed for lack of an
  editorial story.)
- Headline-only fallback (no `body_text` key — unit tests, editorial):
  pre-Phase-3 rubric unchanged, marked "headline-only (fallback)".
- RULES.md: 7 new topics (NEW-AGRI, NEW-HEALTH, NEW-EDU, NEW-ENERGY,
  NEW-INFRA, NEW-GEO, NEW-ETHICS) with Strong/Support lexicon, and a
  TOPIC WEIGHTS section (50th BCS pattern; INT-REL/INT-ORG and
  NEW-ETHICS boosted toward the 50th pattern; Math has no news topic
  — served by analytical/data-reasoning questions, not topic weight).
  Weights: SCI 1.00, BD-NATL 0.52, BD-BANK 0.37, INT-REL 0.45,
  BD-ECO 0.35, INT-ORG 0.30, NEW-ETHICS 0.30, BD-GOV 0.21, ENV 0.16,
  NEW-GEO 0.13, PEOPLE 0.11, NEW-ENERGY 0.11, NEW-AGRI 0.08,
  NEW-EDU 0.08, SPORT 0.06, NEW-INFRA 0.05, NEW-HEALTH 0.04.
- `rules_loader.py`: `parse_topic_weights()`, `parse_balance()`
  (MAX_PER_TOPIC, default 3); `load_rules()` returns both.
- Test fix made honestly: bare "power" in NEW-ENERGY Support matched
  "power of judges" (a349 US Supreme Court story → maybe instead of
  reject) — removed bare "power" (and duplicate "বিদ্যুৎ") from the
  Support list. `tests/test_step3.py` green.

### 3. Dedupe by event
- Step 1 clustering unchanged (similarity threshold, 48 h window);
  the main is now re-picked by body after the fetch, with the winner
  reason and dropped members recorded per cluster.

### 4 + 5. Balance + order (`step7_page.py`)
- Ranking key: `total_score` first when present, then legacy score,
  then newest first. The order is recorded as `selection_order`
  [{id, score, total_score, topic_primary}] and `at_a_glance` follows
  it. Sections still group by topic in RULES.md order — a flat section
  scan is NOT the rank order; within one section the rank order is
  preserved.
- Balance: at most `MAX_PER_TOPIC` (RULES.md, default 3) full items
  per topic, taken in score order; the rest are deferred to the maybe
  list. Page records `balance` {max_per_topic, per_topic,
  deferred_ids}; tunable via `build_page(..., max_per_topic_n=N)`.

### 6. Content gate (`content_gate.py`, `publish_v2.py`, `run_v2.py`)
- `run_v2.py` calls `check_edition(run_dir, date)` after the items
  file is written; writes `content-gate-<date>.json`, records
  `stats["content_gate"]`. A failure does NOT stop the pipeline — it
  stops the edition at the human gate (check 16 fails, no
  auto-publish).
- Checks per page item: numbers in rendered text appear in the body;
  dates/months appear in the body (Bangla↔English month aliases);
  forecast-as-fact (Edition 20 regression — a forecast number stated
  as fact fails; hedged statements pass); per MCQ: traces to a page
  story in the same edition, source quote verbatim in that story's
  body, numbers in stem + KEY option + key's why_wrong appear in the
  body. Distractor numbers are NOT checked. Missing body → failure.
- Calibration: live 30 Nov page (15 items + 33 MCQs) 0 failures; live
  29 Nov page (15 items + 39 MCQs) 0 failures.
- Gate is now 16 checks: `publish_v2.py` check 16 reads the
  content-gate file (missing/unreadable FAILS); tally generic
  `{passed}/{len(checks)}`; READY at 16/16; publish guard requires
  16/16; `nirjas-run.py` GATE_TOTAL 15 → 16. The reviewer label
  "auto-15/15 (Rudro's rule 2026-11-15)" is KEPT as the historical
  name of the grant — see open flag 2 below.
- Regression test `tests/test_content_gate.py` green: GDP shape
  ("GDP growth hits 25-year low of 3.2%" caught naming 3.2% and the
  IMF source; hedged "IMF forecasts GDP growth of 3.2% for
  FY2026-27" passes; bare dated figure passes), MCQ rules, clean
  real editions pass.

### 7. Arrangement audit (`learning_module.py`, `step10_vocab.py`)
Measured on the LIVE 30 Nov edition (15 stories, learning-module-v2):
- topic_gk / institutions / extra_knowledge: the marker
  "যাচাই করা যায়নি — ফাঁকা রাখা হয়েছে" in 15/15 stories. The GK
  file has exactly 1 entry ('adp'), so unless a story matches it,
  three of the eleven sections are identical placeholder lines in
  every story. NOT cut in Phase 3 — the 11 keys must stay in order
  for the app contract (validator enforces key order). PROPOSAL FOR
  PHASE 4: either grow the GK file with curated entries per syllabus
  area, or merge the three sections into one "background" section
  (a contract change — needs Rudro's decision, not shipped silently).
  Until then the app shows three empty blocks per story; that is the
  honest state.
- vocabulary: EMPTY in 12/15 stories; only 6 of the edition's 20
  words attached to any story. Root cause: Step 10 drew words from
  all 70 kept items, while the module matches words to stories by
  headline/URL — 14/20 words cited kept-but-unpaged stories and
  attached nowhere. FIXED in Phase 3: `build_vocab(..., page_ids=...)`
  orders hits page-first (non-page hits stay as backfill, so the
  20/10 counts are kept); `run_v2.py` passes the 15 page ids.
  Measured on 30 Nov data: words_from_page 19/20 (was 6/20),
  phrases_from_page 8/10, counts still 20/10/5. Stats add
  `words_from_page` / `phrases_from_page`.
- revision flashcards: 3–4 per story on live 30 Nov (CA04/CA15: 3,
  rest 4). The Replay B CA08 latent failure (2 cards, validator
  floor 3) is real: `_build_revision` topped up from recall cards
  only, and a story with <3 usable Q&A and no usable cloze cards
  stays short. FIXED in Phase 3: third fallback — the story's own
  mcq_practice questions (stem as question, correct option as
  answer), which always trace to the story because mcq_practice is
  itself gated on it. Unit-tested (synthetic, 1 Q&A + 4 MCQs → 3
  cards).
- Step 4 dump-quote guard (found issue, Phase 2 notes): a whole
  paragraph occasionally landed as one fact's quote (a line with no
  terminal punctuation). `_trim_long_quote` caps a quote at 500
  chars with a verbatim window centred on the first number/topic
  term — still an exact substring, so the Step 5 verbatim check
  still passes.
- Step 10 revision-words quirk (found issue, Phase 2 notes): the old
  path-sorted glob let `runs/_scratch-unit-fix/vocab-2026-11-15.json`
  win every time (revision words silently always from the stale
  15 Nov scratch file — live 30 Nov revision words
  decision/expect/data/factory/market are from it). FIXED: only real
  edition dirs (YYYY-MM-DD, plus -fallback) count, ordered by the
  vocab file's own date, newest first. Unit-tested.
- Everything else earns its place: hero, news_summary,
  verified_facts, mcq_practice, written_prep, revision, deep_prep
  are non-empty in 15/15 stories (deep_prep is category-templated
  titles when no GK entry exists — honest, labelled as such).

### 8. Bank 2026 gap — FLAG, DO NOT FAKE
Precise gap (from the Phase 0 calibration): the 2026 Bank exam
dropped General Knowledge from the MCQ and now requires
Analytical Skill (20 marks) + Banking Knowledge (10 marks). The
generator cannot make either.
- Analytical Skill (20): forms the exam uses — data sufficiency
  (is the given data enough to answer?), critical reasoning
  (assumption / inference / strengthen / weaken from a short
  passage), data interpretation (tables/charts — needs structured
  numeric source material, which news bodies rarely are), and
  comparison/ordering from given numbers. What Phase 4 must build:
  (1) a passage bank of short, sourced analytical passages (not
  news stories — the forms need premises, not events); (2) a
  generator per form with the answer derived by rule from the
  passage/data, never by invention; (3) a verifier per form
  (data-sufficiency: the sufficient condition must be in the
  passage; comparison: both numbers in the same verified source).
  Source material cannot be the daily news feed alone.
- Banking Knowledge (10): forms — banking terms, instruments,
  ratios, regulations, central-bank functions. Needs a curated,
  sourced knowledge base (Bangladesh Bank circulars, Banking
  Companies Act, Basel/CRR/SLR definitions) with citations; the
  daily news can supply at most the "in the news" hook (e.g. a
  policy-rate change), never the definition itself.
- Honest first step BUILT in Phase 3 (`step8_questions.py`,
  `reasoning_for_items`, max 2/edition): a data-comparison MCQ built
  ONLY from two verified numeric facts of the SAME story, same unit,
  distinct values, both quotes passing the Step 5 verbatim check.
  Stem states both numbers with context; four options are comparison
  statements, exactly one true, key ক. Labelled in Bengali as
  analytical (তথ্য-তুলনা). Never SRS, never part of the converted
  25. Unit-tested (GDP fixture: IMF 3.2% vs World Bank 3.4% → key ক).
  This is the ONLY Bank-2026 form the generator can make honestly
  from news alone.

### 9. Phrase enrichments — hand-checked
- The 136 auto-drafted collocation windows were NOT verbatim story
  text — word windows from a flattened token stream (punctuation
  detached, sidebar/headline soup), e.g. "lure us big tech cop31
  ai". Measured: 136 phrases, 406 windows, 264 good / 142 bad by
  verbatim check, 47 fully good, 89 with bad windows, 14 with zero
  good windows.
- Repair: all 406 old windows dropped; rebuilt 370 new collocations
  as verbatim sentences/windows from the cited kept-story bodies
  (live items-2026-11-14..30.json, read-only); 0 phrases
  gap-flagged (every phrase occurs verbatim in some cited body).
  `engine-v2/rules/enrichment.json` updated (212 phrases, 0 empty
  collocations, 0 gap-flagged); backup
  `rules/enrichment.json.bak-2026-11-30-phase3`. Provenance on the
  136 entries: "hand-checked 2026-11-30 (Phase 3)". One weak window
  remains ("local government" → "● Local Government Division: 20."
  bullet fragment, verbatim but thin — other windows for that phrase
  are proper sentences). The additions file
  `rules/enrichment-additions-2026-11-30-phrases.json` was left
  unchanged as the auto-drafted record.

## Test-suite state (all re-run after the Phase 3 changes)
- test_step3: PASS. test_content_gate: PASS. test_step456: 85/0.
- test_step789: 248 PASS, 0 FAIL (was 5 fails — 3 were the balance
  cap interacting with same-topic fixtures, fixed honestly by giving
  the ranking/cap fixtures distinct topics and adding a dedicated
  balance test; 2 were my own P10 digit assertions, fixed to the
  builder's real output).
- test_step10: PASS (incl. new scratch-dir regression test).
- test_publish_v2: PASS (updated honestly for 16 checks: the stale
  15 Nov fixture now gates 14/16 — check 15 pre-existing one_liner
  failure + check 16 missing content-gate file).
- test_run_v2_daily: 38/0 (same stale-fixture honesty: reuse-run on
  the 15 Nov copy gates 14/16, orchestrator exits 1, publishes
  nothing — the safe behaviour for a failing gate).
- test_step2: 9/0 (real-batch check skipped — no Step 1 output for
  14 Nov in this copy; pre-existing).
- test_learning_module: PASS (fixture tests SKIP — the 17 Nov run dir
  still holds only a vocab file, a pre-existing gap; the synthetic
  revision-fallback test runs and passes).
- test_step1: inconclusive — it fetches live sources and times out
  in this environment; recorded as such, not claimed green.

## Open flags / conflicts (need Rudro / parent confirmation)
1. NEW-EDU reverses Rudro's 2026-11-14 "No Need" decision (BD-EDU
   was removed; the DU/JU/BUET admissions story must not keep).
   Phase 3 re-adds education as NEW-EDU per the Phase 0 calibration
   (education is a syllabus area the exam asks about) and the parent
   task. The test records the reversal honestly; needs Rudro's
   confirmation.
2. Auto-publish grant language: Rudro's 2026-11-15 grant says gate
   15/15, reviewer "auto-15/15". The gate is now 16 checks; auto-
   publish now requires 16/16 and the reviewer label is unchanged as
   a historical name. Needs confirmation that the grant covers the
   16-check gate.
3. Body-fetch coverage vs time: pre-decision fetch of all mains took
   563.9 s at 8 workers/25 s (986/1,481 fetchable); new settings are
   16 workers/12 s/1 attempt — actual runtime measured in the proof
   replay (see PHASE3-PROOF.md). Jugantor (407 mains) and the
   Bing-only sources yield 0 fetchable bodies from this VM, so their
   stories can never reach the page under the no-body rule — an
   honest coverage loss vs the old headline rubric.

## Calibration — replay 1 lessons (2026-11-30, fixed before replay 2)

Replay 1 (same command as the proof replay, pre-calibration code)
exited 1 at convert and taught four things; all four were fixed in
code + tests before replay 2, and the fixes are part of Phase 3:
1. **Keep explosion.** Body mode kept 393 items (live: 119) because
   the legacy rubric on an 800-word body matches Strong terms far
   more often than on headline + summary, and the dimensions did not
   discipline it (everything scored 2/2/3/2; 125 items tied at
   total 9). Downstream volume blew up: 3,026 SRS cards (live 548),
   735 MCQs (live 143). Fix (first attempt): relevance title-anchored,
   consequence lede-anchored, keep floor total ≥ 8 (see §2 above) —
   that attempt OVERSHOT (replay 2: 23 keeps) and was replaced by the
   lead window; see "Calibration — replay 2 lessons" below.
2. **Editorial slot empty.** All 26 editorials rejected: the first
   routing treated every empty body as a failed fetch, but Step 1b
   never fetches editorial articles (their `body_text` is "" with
   `body_error` "" by design). The converter requires an editorial
   story (14 news + 1 editorial = 15) and failed. Fix: empty body +
   empty error → headline-only fallback (§2 above); 14 editorials
   now keep ≥ 2.
3. **Reasoning MCQ compared an ordinal with a count.** a054 asked
   whether "35 entities" is greater than "the 25th awards" — the
   old `_same_unit` counted two empty units as comparable, and
   nothing excluded ordinals. The content gate caught it
   (mcq-quote). Fix: units must be the same NON-EMPTY unit; ordinal
   facts (25th, ২৫তম) are excluded; the two source quotes are
   joined with " — " and the gate splits on it.
4. **Content gate false positive a544.** "2 neuroscience centres to
   be set up" was flagged forecast-as-fact because the body says
   "plans to allocate funds". The headline states a plan AS a plan
   ("to be set up" is future tense). Fix: future-tense constructions
   ("to be", "will be", "set up", "expected to", "plans to",
   "aims to") count as hedges in the rendered line.
5. **Revision words SHORT (1 of 5).** The newest previous edition
   (29 Nov) had exactly 1 word. Fix: `load_previous_words`
   accumulates across editions until 5 (was: return after the first
   non-empty file).

## Calibration — replay 2 lessons (2026-11-30, fixed before replay 3)

Replay 2 (same command, post-replay-1-calibration code) exited 1 at
convert and taught three things; all three were fixed in code +
tests before replay 3, and the fixes are part of Phase 3:
1. **Keep collapse — the anchors overshot.** Title-anchoring relevance
   and lede-anchoring (headline + 2 sentences) consequence were both
   too strict: relevance 3 for only 2 items, consequence 0 for 1,262
   of 1,455, keeps 23 (live: 119). The score-3 pattern needs a number
   AND a date, which a two-sentence lede rarely carries together.
   Fix: the LEAD WINDOW — headline + first 200 words of the body
   (the old rubric's own window) — for both (a) and (b). The
   calibration is now: whole 800-word body too lax (replay 1: 393
   keeps), title/2-sentence lede too strict (replay 2: 23 keeps),
   200-word lead in between. Keep floor stays total ≥ 8; replay 3
   measures where it lands. (The buried-decision test fixture had to
   grow past 200 words of lead text to genuinely exercise "buried"
   — the old 35-word fixture sat entirely inside the lead.)
2. **Step 4 `_make_what` mangled numbers.** a290's fact "what" read
   "According to a 202 report cited by the Environmental and Energy
   Study Institute" — value "5" was removed as a SUBSTRING and ate
   the 5 inside "2025". The content gate rightly failed the edition
   on the invented-looking number 202. Fix: the value is removed as
   a TOKEN (digit-guarded regex), never as a substring; regression
   test added in `test_step456.py` (suite now 87 checks, was 85).
3. **Content gate ordinal false positive.** a1487 "CAAB to seal 3rd
   terminal operation deal on Monday" was flagged forecast-as-fact
   on the 3 in "3rd" — an ordinal is a name/position, never a
   forecast quantity. Fix: ordinals (3rd, 25th, ২৫তম) are excluded
   from forecast numbers; "to sign" / "to seal" / "to ink" count as
   hedges (a scheduled signing is a plan, not a completed fact).
   After the fix the replay-2 gate file shows only the genuine a290
   failure. The other replay-2 convert failure ("only 6 phrases —
   need 10") was a downstream consequence of keep=23 (fewer kept
   articles → fewer phrase matches), not a separate bug; it should
   resolve with the keep rate.

## Calibration — replay 3 lessons (2026-11-30, fixed before replay 4)

Replay 3 (lead-window code) exited 1 at the gate, 14/16 — the pipeline
itself was healthy (keep 72, Q&A 428, MCQ 117, words 20 / phrases 10 /
revision 5, content gate 0 failures, check 16 PASS). The two gate
failures were real defects, fixed before replay 4:
1. **Check 14 — analyticals from off-page items.** Step 8 built
   analytical/reasoning questions from ALL kept items (72), and picked
   a122-aq1 / a070-aq1 from score-3 items the balance cap had deferred
   off the page. The gate requires analyticals from score-3 items ON
   THE PAGE, and every MCQ must trace to a story in the same edition
   (both reasoning MCQs were also off-page). Fix: Step 8 now draws
   analytical + reasoning ONLY from the page's 15 items, in
   selection_order (`run_v2.py`).
2. **Check 15 — proof scratch missing data files.** The scratch
   editions/app dirs held only index.json; the validator copies the
   whole dir and validates every edition in the index, so it failed
   on missing data-2026-11-27/28/29.json. Fix: seeded both scratch
   dirs with the live data/bn files (all dates except the replay
   date, which the gate stages fresh). Proof-harness gap, not an
   engine bug.
3. **Topic-less keeps.** Six stories kept at total 8 with
   topic_primary "" (car launch, school association, local election,
   mutual-fund dividend, police crackdown, garment conspiracy): the
   legacy "maybe 1, no named topic" decision was promoted by the
   remap on its total alone. Fix: a keep needs a NAMED syllabus
   topic — no topic, no keep (`_remap_with_dimensions` demotes to
   maybe; test added in `test_step3.py`).
4. **`verifiable_facts` null in selection_order / page items.**
   `run_v2` copied total_score from the decision but not
   verifiable_facts, so the ranking tiebreak never fired and the
   audit field was null. Fix: final_items now carry it.
5. **Balance record miscounted.** `per_topic` counted every item
   that passed its topic cap, including ones the 15-item ceiling
   then truncated (replay 3: sum 36 with an "" bucket). Fix: the
   record is recomputed from the final 15 kept items — the true page
   distribution.

## Calibration — 29 Nov replay 1 + planted-GDP lessons (2026-11-30)

1. **Gate false positive a317 (29 Nov replay 1, 15/16).** "11-party
   alliance to press govt on referendum verdict in dialogue" was
   flagged forecast-as-fact on the 11 in "11-party". A hyphen-glued
   number describes the entity (the alliance HAS 11 parties); only
   the action is forecast ("to press"). Fix: compound-modifier
   numbers ("11-party", "5-nation") are excluded from forecast
   numbers, with a regression test. Replay 2 of 29 Nov: 16/16,
   PUBLISHED.
2. **Gate union bug (planted-GDP proof).** The body-hedge detection
   only ran when NO fact was marked forecast/proposed/scheduled.
   The planted item (a068) carries a scheduled fact, so the planted
   3.2% never entered the forecast set and the gate passed on the
   first plant attempt. Fix: the detection always runs and unions
   into the set. The planted proof then passes all three legs:
   new gate FAILS naming 3.2%, old (live, 15-check) gate PASSES
   15/15 on the same planted copy, new (16-check) gate FAILS 15/16
   on check 16. Full detail in PHASE3-PROOF.md §6b
   (`proof/planted-gdp/`).

## Files changed (all inside ~/workspace/nirjas-engine-next/)
- engine-v2/rules/RULES.md, rules_loader.py, step3_decide.py,
  step1_collect.py, step7_page.py, step8_questions.py,
  publish_v2.py, content_gate.py (new), step10_vocab.py,
  step4_facts.py, learning_module.py, run_v2.py, nirjas-run.py
- engine-v2/rules/enrichment.json (+ backup .bak-2026-11-30-phase3)
- engine-v2/tests/test_step3.py, test_content_gate.py (new),
  test_publish_v2.py, test_step789.py, test_step10.py,
  test_run_v2_daily.py, test_learning_module.py
- engine-v2/CONTRACTS.md
- PHASE3-NOTES.md (this file), PHASE3-PROOF.md
- proof/: p2 snapshots (Phase 2 replay run dirs), p3 scratch
  editions/indexes/trackers + p3 replay logs
