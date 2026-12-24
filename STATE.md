# STATE

Cross-day guard second fix (2026-12-24, pushed with this note):
identical source URL always stale; article predating prior edition
never an update (no figure-precision exception); scale numerals
(lakh/লাখ, crore/কোটি/cr, thousand/হাজার, million, billion/bn) so
১ লাখ == 100,000; cross-language arm >=3 shared headline/keyword
tokens + distinctive shared numeral. Tests 15/15
(engine-v2/tests/test_p2_cross_day.py). Replay Dec22-24: every flip
a genuine repeat. Converter now logs guard crashes (fail-open,
never silent) + matched_prior_id. nirjas-run.py GATE_TOTAL 18->19
(Dec24 regression: 19/19 edition discarded, retries ~2h).
Gate now 19 checks, check 19 advisory. Within-day cross-language
duplicates still eye-read only. Phrase top-up Dec24 applied:
bank 595->610 (+15), enrichment +15 (see rules/*2026-12-24*).
Duplicate sections (ADR-0009, 2026-12-23): converter omits
why/exam_relevance/exam_facts when they would duplicate another
section (no distinct context sentence exists in the pipeline);
exam_qa 0-2 distinct (Remember repeats dropped); gate check 19
duplicate-sections ADVISORY (NIRJAS_DUP_GATE=blocking to enforce,
=off to skip); rollback NIRJAS_DEDUPE_SECTIONS=0, fallback tiers
force rollback+advisory. Replay Dec22/23 convert: 30/20/10/25/5,
dup flags 0, bn_sense 0 severe, check19 blocking PASS; local gate
18/19 (check15 pre-existing stale app assets). Editions-repo
renovated validator must accept <=2 exam_qa + empty why/exam_facts
before first deduped publish. Promote gate to blocking after one
clean live edition + repair scripts stop reintroducing templates.

Phase: P1 selection + P2 language LIVE from 2026-12-21 (ADR-0004/0005).
P2 proof Dec19/20: yield 30/22, gate 18/18, bn_sense 0 severe;
cross-day stale guard + EN composer fixes; rollback
NIRJAS_P2_EN_STUB_GUARD=0 / NIRJAS_P2_CROSS_DAY_GUARD=0.
Shadow-convert proof Dec19/20 pool300: yield 30/27, gate 18/18,
bn_sense 0 severe, dup 0. Rollback NIRJAS_P1_SELECTION=0;
standard/fallback tiers force incumbent. No human labeling.
P0 stabilise done, gate 18 checks.
Last green: gate 18/18 on 2026-12-20 run data (25 stories);
engine suites green except KNOWN_FAILURES.md item 1.
Live truth: editions in Amiroudro/nirjas-editions (Pages);
engine repo Amiroudro/nirjas-engine; app repo Amiroudro/nirjas-app.
Daily run: 08:00 Asia/Dhaka, nirjas-run.py, gate 18/18 auto-publish
(Rudro rule 2026-11-15), fallback tiers intact, bn_sense hard stop.
Yield: Dec 19 = 30 stories (rebuilt), Dec 20 = 25 stories/20 words.
Open blockers: none for tomorrow's run. Watch: keep-pool crime-story
mix (Bengali selection widening), first hashed-index app sync,
archive Bengali phases Nov 1-6 / Nov 14-30 / Dec 1-7.
Phase 5-6 PROMOTED live 2026-12-21 (ADR-0006 addendum,
engine-v2/PHASE56_PROMOTION_PROOF.md): phrase rubric guard
(Rudro-approved: syllabus/exam + authentic context + collocation,
proper/event labels quarantined), example ranking, prerequisite
ordering, spaced revision (published only), distractor canonical
dedup, digit-script normalisation — each default ON, rollback
flag=0, fallback tiers force incumbent. Replay Dec19-21:
28/20/28 stories both variants, gate 18/18, bn_sense 0 severe,
20/10/25/5, converted severe 11/14/5->0/0/0, digit cue
9/10/10->0, quarantined phrases selected 0, below-bar fills 0.
Shadow kept: audit logging, explanation check, MCQ quarantine
selection (pool unmeasured). Dec22 live verified: 10/10 keep (62-94), quarantine 2 logged,
below-bar fills 0, empty collocation 1, gate 18/18, 27 stories;
ex2 duplicates 5/10 residual (single-example phrases, validator
forces complement in both examples — see proof). Pushed 2026-12-22.
Node tagging/knowledge_map shadow done (ADR-0007): flag OFF,
Dec17-20 BCS tagged 9/15,11/15,17/30,15/25; km 11,11,15,4.
Root: converter never emits km; chain gate facts>=4 vs GK tables
since Nov15; GK headline-only match. Promote after Dec21 verified.

Master Architect PROMOTED live 2026-12-21 (ADR-0008,
engine-v2/MASTER_ARCHITECT_PROOF.md): authority blend 0.15
(dominant 0.50 benchmarked: held composite -0.032,
corroboration halved — not shipped), dedupe+conflicting-figure
QUARANTINE (Dec20 tolls 7/4/7 quarantined in replay, FP 0),
Power Word feeder (gate unchanged, <=4 syllabus slots),
density soft penalty 0.02 node-relative law/policy protected,
SRS 7/30 maintained (curve discarded +41% load). Replay
Dec17-20: 28/28/28/20 stories, gate 18/18, bn_sense 0 severe,
20/10/5. Rollback NIRJAS_AUTHORITY_WEIGHT=0 /
NIRJAS_DENSITY_PENALTY=0 / NIRJAS_DEDUPE_QUARANTINE=0 /
NIRJAS_POWER_WORDS=0; fallback forces incumbent+feeder off,
quarantine stays on. Learning-module outline/duplicate-option
root fixes included (replay found convert self-check failing
on baseline too). Watch Dec21: yield, quarantine log.
