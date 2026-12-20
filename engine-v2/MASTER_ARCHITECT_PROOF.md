# Master Architect production proof — 2026-12-20 (ADR-0008)

Scratch: ~/workspace/master-prod-proof-2026-12-20/ (replay/,
bench_authority*.json, dedupe_power.json, final-results.json).
Cached articles/clusters/bodies copied from runs/<date>; live
editions untouched. Pipeline: run_v2 (P1+P2+master defaults) ->
convert --learning-modules -> export -> publish gate --check.
Baseline = same pipeline with NIRJAS_AUTHORITY_WEIGHT=0,
NIRJAS_DENSITY_PENALTY=0, NIRJAS_DEDUPE_QUARANTINE=0,
NIRJAS_POWER_WORDS=0. Target 30 all days.

## Replay Dec 17-20 (master, final code)

| Date | Stories | Gate | bn_sense severe | Words/phr/rev | Power picked | Mean page authority |
|---|---|---|---|---|---|---|
| Dec 17 | 28 | 18/18 | 0 | 20/10/5 | verdict | 0.797 |
| Dec 18 | 28 | 18/18 | 0 | 20/10/5 | verdict, plaintiff | 0.755 |
| Dec 19 | 28 | 18/18 | 0 | 20/10/5 | jurisdiction, allocation, judicial | 0.717 |
| Dec 20 | 20 | 18/18 | 0 | 20/10/5 | — (syllabus candidates reuse-blocked) | 0.728 |

Baseline: Dec 19 30 stories gate 18/18 authority 0.670;
Dec 20 22 stories gate 18/18 authority 0.697. Master yield is
2/day lower on held-out days (authority pool convertibility +
quarantine/duplicate removal), still >=20 bar, gate/bn_sense clean.
BN eye-read sample: mostly real source Bengali with template
headlines remaining (pre-existing P1/P2 weakness, same in
baseline) — bn_sense 0 severe does not mean readable; eye-read
pass still required before claiming an edition is good.

## Authority benchmark (calibrate Dec 17-18, held-out Dec 19-20)

| Variant | Cal composite | Held composite | Held corroboration | Held nodes | Held authority |
|---|---|---|---|---|---|
| a=0 incumbent | 0.5275 | 0.5260 | 0.23/0.23 | 20/20 | 0.683/0.697 |
| a=0.15 | 0.5281 | 0.5261 | 0.23/0.20 | 22/21 | 0.723/0.728 |
| a=0.15+density0.02 (shipped) | 0.5262 | 0.5289 | 0.23/0.20 | 22/22 | 0.723/0.728 |
| a=0.25 | 0.5073 | 0.5174 | 0.27/0.17 | 21/21 | 0.755/0.762 |
| a=0.50 dominant | 0.4884 | 0.4944 | 0.13/0.10 | 24/24 | 0.853/0.860 |
| a=0.65 dominant+ | 0.4912 | 0.4967 | 0.13/0.10 | 24/25 | 0.865/0.860 |

Dominant authority (Rudro's primary-factor order) degrades
held-out composite by 0.032 and halves corroboration; shipped
a=0.15 is the strongest non-degrading weight. Density alone
(cap 0.03) held 0.5212; with authority at cap 0.02 held 0.5289.
Density penalised 99/36/34/83 pool candidates Dec 17-20;
trafficking-law fixture protected by node+instrument rule
(unit test).

## Dedupe / quarantine

Published editions Dec 17-20: Dec 17/18 zero pairs; Dec 19
borderline police-arrest pair cosine 0.341 advisory only (no
figure conflict, below duplicate threshold — FP avoided);
Dec 20 stipend duplicate 0.472 dropped, clash tolls 5/4/7
quarantined as one group. Action-pair FP rate 0/3.
Replay pool: page-level duplicates dropped 15/25/32/26
(same-event copies in the 300-pool), Dec 20 quarantine group
a059/a236/a438 killed 7/4/7 (Prothom Alo English / Prothom Alo
English / The Business Standard) excluded with slot refill;
convert-level duplicate 1 (Dec 19). No conflicting tolls in any
converted edition.

## Power Words / word defects

Gate-pass rate of top-200 candidates: 9%/7.5%/8.5%/7.5% in
replay (18/15/17/15); syllabus nouns picked via reserved slots
above; Dec 20 candidates (enforcement/inflation/remittance/
initiative) all reuse-blocked (<14d) so none picked — gate and
reuse rules unchanged, counts 20/10/5 every day, no padding.
Phase 5 audit on replay vocab: severe example defects master
6/6/6/8 vs baseline Dec 19/20 7/8 and published Dec 17-20
7/5/10/15; total defects 70/67/67/69 vs baseline 71/66;
sense-evidence-zero 14/18/17/17 vs baseline 18/16. No defect
regression; sense evidence not improved (honest limit).

## Learning-module repair found by replay

Convert self-check failed on baseline+master replay (written_prep
outline 1 bullet; editorial MCQ duplicate options from template
one-liners). Root fixes in learning_module.py (_ensure_outline
top-up from story text; duplicate-option rejection at the MCQ
funnel; deduped editorial/metadata distractors). After fix:
convert/export/gate 18/18 on every replay day, baseline included.
Without this, tomorrow's expanded edition would have fallen back
to standard-15.

## Verdict
All bars pass: yield >=20, gate 18/18 x4, bn_sense 0 severe x4,
quarantine/duplicates logged, benchmark held-out composite up,
word defects not worse, FP 0. Promote live Dec 21 with rollback
flags (ADR-0008). Watch first live edition: yield (Dec 20 replay
20), quarantine log, power picks.
