# STATE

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
Phase 5-6 shadow done (ADR-0006): vocab/question validators +
flag-gated fixes default OFF; nothing promoted before Dec21
rollout verified. Resume point: BACKLOG.md top item. Watch first live P1 edition
2026-12-21: yield, EN template headlines, cross-day repeats.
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
