# Phase 5 Notes — Vocabulary Quality (SHADOW ONLY, 2026-12-20)

Nothing here changes live selection/composer/gate behaviour for the
2026-12-21 run. No live code imports `vocab_quality.py`. All
improvements sit behind default-off flags (below) and are exercised
only by the offline `shadow_build()` A/B.

## Files

- `engine-v2/vocab_quality.py` — deterministic validators, example /
  sense-evidence / collocation scoring, prerequisite ordering,
  phrase guard, spaced revision, shadow repair + shadow A/B build.
- `engine-v2/tests/test_vocab_quality.py` — fixture per defect class.
- This file. STATE/BACKLOG untouched (parent owns them). No push.

## Audit: Dec 17–20 editions (20 words / 10 phrases / 5 revision daily)

Counts held 20/10/5 all four days. Defects per day (validator codes,
269 total over 4 days; severe example defects 7/5/10/15):

| Code | 4-day | Reading |
|---|---|---|
| FAMILY_FIELD_TRIVIAL | 70/80 words | family field = headword (+plural) only |
| SENSE_EVIDENCE_ZERO | 60/80 | no definition/synonym keyword in example (evidence score mean 0.035–0.057; zero ≠ wrong sense, = unverifiable) |
| EXAMPLE_INFLECTED_ONLY | 25 | concessions/withholding/enacted… substring match, not headword form |
| COLLOCATION_EMPTY | 22/40 phrases | Dec 19: 10/10, Dec 20: 8/10 (enrichment covers 427/580 phrases; new top-up phrases have none) |
| PHRASE_LOW_VALUE | 15/40 | west bengal, ganges water, sharing treaty, bcs examination, fish production, over the past, mother language, victory day, least developed + developed country, direct investment, economic development, foreign policy, public safety, information technology |
| EXAMPLE_PROPER_NAME_ONLY | 14 | rehabilitation (society name), oversight (House Oversight Committee photo caption), migration (job title), secretariat/aviation/director general/metropolitan (titles), mother language (institute name) |
| PHRASE_EXAMPLE_DUPLICATE | 11/40 | ex1 == ex2 verbatim |
| GATE_RECORD_MISSING | 8/80 | concession, corridor, acquisition, migration, tolerance, aviation, distortion (Dec 17), infectious (Dec 20): no exam_hits/zipf/hard_sense on record, gate compliance unverifiable (all 8 verified outside TOP_1500/TOP_3000, no easy family root) |
| EXAMPLE_GLUED_NEWLINE | 8 | headline/dateline glued to sentence |
| EXAMPLE_TIMESTAMP | 5 | dateline inside example |
| EXAMPLE_OVERLONG | 4 | >320 chars (over the past 404, freedom fighter 401, least developed/developed country 370) |
| PREREQ_UNTAUGHT | 5 | distortion→distort, embezzlement→embezzle, indictment→indict, rehabilitation→rehabilitate, malnutrition→malnourish (base never taught, not in bank) |
| FIELD_EMPTY | 4 | personnel + infectious: IPA and Bangla phonetic blank |
| EXAMPLE_BOILERPLATE | 3 | liable ×2 (copyright footer, unrelated headline), robust (ad banner "Blazing-fast frontend, robust backend & ad monetization ready.", 7 words) |
| EXAMPLE_ZERO_WIDTH | 3 | acquisition, oversee, over the past |
| COLLOCATION_SENTENCE_FRAGMENT | 4 | international convention (venue sentences, wrong sense), letter of credit, bcs examination, fish production |
| COLLOCATION_DANGLING | 2 | stakeholder ("at a stakeholder event titled"), corruption case ("a corruption case filed by") |
| EXAMPLE_SHORT | 2 | robust (7), freedom fighter ex1 "Garo female freedom fighter Tushi Hagidok." (6) |
| PHRASE_OVERLAP | 2 | least developed + developed country same day, same sentence |
| COLLOCATION_NO_HEADWORD | 1 | zero-coupon bond |
| EXAMPLE_MULTI_SENTENCE | 1 | direct investment ex2 |

Gate compliance (gated words, 72/80): **0 violations** — no
DEMOTE/KILL selected, 0 in TOP_1500, 0 in TOP_3000, 0 family roots.
exam_hits>0 for only 2/80 (controversy, anarchy): the daily list is
almost entirely frequency/difficulty-selected, not past-paper-led.
Difficulty mix: Dec 17 20 Advanced; Dec 19 only 4 Advanced/16
Intermediate.

Reuse: **0 violations Dec 17–20** (min gap 14 days; exactly-14 on
6/8/7 words Dec 18/19/20 — the window is the binding constraint,
pool is recycling at the boundary). Archive (50 editions):
11 word reuse violations, all Nov 1–13 (gaps 3–10 days, pre-rule);
14 phrase repeats, last Dec 8; none since. Phrases never repeat
Dec 17–20. Note revision exposure is not counted in the reuse
window (word taught Dec 17, revised Dec 18, eligible again Dec 31).

Revision rationale: incumbent = first 5 words of yesterday, every
day (age 1, arbitrary rank order, no spacing/difficulty rationale).
Dec 18 revision includes **violation, an orphan**: it was in the
Dec 17 run vocab but replaced by corridor/distortion in the
published Dec 17 edition, so learners revise a word never taught.
Dec 17 edition likewise swapped amnesty/violation → corridor/
distortion vs the run file (both swaps lack gate records).

Root causes (code, not data):
1. `step10_vocab._find_examples` takes fact quotes unsplit →
   glued headline/dateline phrase examples. Words split quotes;
   phrases don't.
2. `convert_to_app.py` phrase-ex2 repair splits raw body on
   `(?<=[.!?])\s+` (headline/dateline lines glue on) and falls back
   to copying ex1 → duplicates. Step 10 itself leaves ex2 blank
   10/10 (Dec 19) and 7/10 (Dec 20); the converter manufactures
   the second example.
3. Example choice is first-match, unranked: boilerplate/proper-name
   sentences win over teaching sentences in the same article pool.
4. Phrase bank (580) is ungraded — no gate like words have — and
   phrase ranking is frequency-first, so transparent/proper phrases
   win. Enrichment (collocations) covers only 427/580.
5. Morning word top-ups enter the bank without gate records
   (8/80 selected words unverifiable) and sometimes without
   IPA/phonetic enrichment (infectious).

## Shadow improvements (`vocab_quality.py`)

- Validators for every code above; gate outcome recomputed from
  record fields (exam_hits/family/TOP_1500/TOP_3000+hard_sense/zipf).
- `example_quality_score` (defects, length, sense evidence, taught
  collocation actually used) ranks candidate sentences from the
  day's items; severe examples replaced, weak ones only on a clear
  margin, provenance (headline/source/url/date) updated with it.
- `prerequisites()` → requires:[word] from family-field base forms
  and derivation rules when the base is in the teachable bank
  (diversification→diversify was taught the day before ✓;
  facilitation→facilitate, feasibility→feasible, withdrawal→withdraw,
  deployment→deploy all taught earlier in archive ✓).
  `order_by_prerequisites` stable-toposorts within the day and
  reports unmet prerequisites; never drops a word.
- Collocation check + clean (drop garbage segments, never invent;
  empty is honest).
- Phrase guard: curated low-value blocklist + overlap + severe-
  example phrase drop, next phrase fills the slot.
- Spaced revision: stratified age targets 2/4/7/10/14 days,
  Advanced first, orphans impossible by construction.
- Shadow build excludes words whose example stays severe after
  repair (next-ranked fills; counts preserved, no padding).

## A/B on cached Dec 19/20 items (baseline = build_vocab replay,
verified identical to run vocab; shadow = shadow_build)

| | Dec 19 base → shadow | Dec 20 base → shadow |
|---|---|---|
| counts | 20/10/5 → 20/10/5 | 20/10/5 → 20/10/5 |
| total defects | 66 → 53 | 73 → 58 |
| severe example defects | 3 → 0 | 7 → 0 |
| PHRASE_LOW_VALUE | 4 → 0 | 6 → 0 |
| phrase ex2 blank (step10 level) | 10 → 5 | 7 → 9 (honest blank vs converter duplicate; see below) |
| sense-evidence mean / zero | 0.035/16 → 0.028/16 | 0.050/15 → 0.050/15 |
| words swapped | liable, rehabilitation → refugee, reshape | robust → competent |
| phrases swapped | over the past, foreign policy, public safety, information technology, freedom fighter → balance of payments, long-term stability, ahead of schedule, on the other hand, transport sector | direct investment, least developed, mother language, victory day, economic development, developed country → national anthem, chief justice, in particular, national flag, in memory of, land dispute |
| revision | yesterday-first-5 → acquisition/biodiversity/disrupt/cumulative/applicable (stratified ages) | liable…rehabilitation → controversy/collaboration/optimism/apathy/collateral |

Honest limits: sense-evidence did not improve (example ranking
fixes severity, not definition-keyword overlap — most news sentences
simply don't repeat definition words). Phrase guard is a blocklist,
not a grading: Dec 20 replacements national anthem/chief justice/
national flag are barely better. FAMILY_FIELD_TRIVIAL (15–18/day)
and COLLOCATION_EMPTY are enrichment-bank gaps shadow code cannot
invent away. Phrase ex2 blank rising on Dec 20 is the honest
shadow state; the published duplicate/glued ex2 is converter-made.

## Flags (all default OFF, "1" enables)

- `NIRJAS_VOCAB_QUALITY_SHADOW` — audit logging only (pure).
- `NIRJAS_VOCAB_EXAMPLE_RANK` — example ranking/repair.
- `NIRJAS_VOCAB_PREREQ_ORDER` — prerequisite ordering.
- `NIRJAS_VOCAB_PHRASE_GUARD` — phrase guard.
- `NIRJAS_VOCAB_REVISION_SPACED` — spaced revision.

No live wiring exists yet; flags gate the future wiring, so
tomorrow's run cannot be affected by this phase.

## ADR draft (for parent to file, e.g. ADR-0006)

Decision proposed: promote vocabulary quality in two steps.
Step A (safe, provably output-neutral): wire `audit_vocab` as
logging-only behind `NIRJAS_VOCAB_QUALITY_SHADOW`, and fix the two
root causes behind flags — split fact quotes in `_find_examples`
like words do, and make the converter ex2 repair use usable-
paragraph sentences (or leave ex2 blank) instead of raw-body split
+ ex1 copy. Step B (selection-affecting, needs Rudro's call):
example-rank exclusion, phrase guard, spaced revision.

Promotion criteria (all deterministic, no human labelling):
1. Shadow A/B on ≥3 cached days: counts 20/10/5 preserved, severe
   example defects → 0, no new gate/reuse violations, no padding.
2. Gate records exist for 100% of bank words (top-up path runs the
   gate before a word can be selected); IPA/phonetic enrichment
   complete or word held.
3. Phrase bank graded like the word bank (value tiers for all 580)
   before the blocklist guard goes live — blocklist alone swaps
   one weak phrase for another (Dec 20 evidence).
4. Converter ex2: blank-or-real second example; duplicate ex2 = 0
   and glued/timestamp examples = 0 on replayed Dec 19/20.
5. Revision orphans = 0 by construction (revision sourced from
   published editions, not run files).
6. Rollback: each flag =0 restores incumbent behaviour exactly;
   baseline replay identity (Dec 19/20) is the regression test.

Recommendation: approve Step A wiring after Dec 21 P1+P2 live day
is observed; hold Step B until phrase grading + gate-record
completeness land and Rudro calls the phrase-value bar.
