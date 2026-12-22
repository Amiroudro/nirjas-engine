# Phase 5-6 promotion proof — 2026-12-21 (ADR-0006)

Scratch: ~/workspace/phase56-promote-2026-12-21/ (individual.json,
replay/replay-results.json). Dec 21 live edition verified first
(27 unique stories, gate 18/18). Rudro approved the phrase rubric
2026-12-21: syllabus/exam relevance + authentic context +
collocation; proper-noun/event labels quarantined.

## Individual assessment (Step 10 on cached Dec 19-21 items,
## one flag at a time vs all-flags-off baseline; counts 20/10/5
## in every variant)

| Fix | Severe example defects base->fix (19/20/21) | Other |
|---|---|---|
| Example ranking | 3/8/1 -> 1/4/0 | swaps liable,rehabilitation / robust / mitigation for next-ranked; phrase ex2 blank 10/7/9 -> 4/7/3 |
| Phrase guard (rubric) | 3/8/1 -> 2/6/1 | quarantined-selected 4/6/0 -> 0/0/0; below-bar 1/1/2 -> 0/0/0; quarantine logged (13/7/1 candidates) |
| Prerequisite ordering | unchanged | no within-day prereq pair in sample (order unchanged, violations 0); unmet logged (indictment->indict etc.); unit fixtures prove reordering |
| Spaced revision | 3/8/1 -> 3/6/2 | ages 1,1,1,1,1 -> 2,4,7,10,14 all days; orphans 0 (published editions only) |
| All four | 3/8/1 -> 0/0/0 | quarantined 0, below-bar 0 at Step 10 |

QQ fixes assessed on converted replay output + unit fixtures:
digit-script cue 9/10/10 -> 0/0/0; canonical duplicate options
0 -> 0 (no sample occurrence; fixture proves 1,400/1400/১৪০০ and
66%/৬৬ শতাংশ dedup). All six promoted individually, default ON,
rollback per flag "=0". Kept shadow: audit logging
(NIRJAS_VOCAB_QUALITY_SHADOW, not in promotion list), explanation
check + QQ shadow (hold-level, replacement pool unmeasured),
MCQ quarantine/hold selection (pool unmeasured).

## Full-pipeline replay Dec 19-21 (run_v2 -> convert -> export
## -> publish gate --check, scratch; baseline = six flags 0)

| Date | Stories base->prom | Gate | bn_sense severe | Counts | Converted severe | Quarantined / below-bar phrases | Digit cue | Phrase ex2 dup |
|---|---|---|---|---|---|---|---|---|
| Dec 19 | 28 -> 28 | 18/18 both | 0 both | 20/10/25/5 both | 11 -> 0 | 4/2 -> 0/0 | 9 -> 0 | 0 -> 3 |
| Dec 20 | 20 -> 20 | 18/18 both | 0 both | 20/10/25/5 both | 14 -> 0* | 2/1 -> 0/0 | 10 -> 0 | 1 -> 2* |
| Dec 21 | 28 -> 28 | 18/18 both | 0 both | 20/10/25/5 both | 5 -> 0 | 0/2 -> 0/0 | 10 -> 0 | 1 -> 0 |

*Dec 20 promoted first converted severe 1 (converter ex2 fill
picked a >320-char sentence); fill now rejects severe sentences,
re-convert of the same artefacts: severe 0, ex2 dup 2, self-check
24/24. Yield not regressed (Dec 21 replay 28 = baseline, live
published 28 repaired to 27 unique). No padding: phrase refill
from rubric keep pool reached 10 every day, below-bar fills 0,
quarantine relaxed 0. MCQ verdicts release/hold 15/10,14/11,15/10
-> 14/11,14/11,14/11 (digit cue gone; stem-language mismatch
9/10/10 unchanged — composer gap, not promoted around).
BN eye-read sample (promoted Dec 21): real source Bengali
headlines, one template truncation (বর্ডার গার্ড বাংলাদেশ ৪৯)
pre-existing in baseline too; bn_sense 0 severe is not proof of
readable Bengali.

Honest limits: phrase ex2 duplicates rise where no second
authentic sentence exists (validator requires complement in both
examples, so ex1 is copied rather than a glued/severe sentence
shipped); sense-evidence and family/collocation-empty enrichment
gaps unchanged; rubric syllabus score is a taxonomy-keyword
match, not measured exam frequency; gate records still missing
for some top-up words (unchanged, not in promotion scope).

## Tomorrow protection

Fallback standard-15 and tier-2 force all six flags 0 (exact
incumbent); tier-1 re-convert forces QQ + example-rank 0.
Quarantine/below-bar fills/swaps/revision source/prereq-unmet
logged in vocab stats.quality and printed at Step 10.
Rollback: NIRJAS_VOCAB_EXAMPLE_RANK=0 / NIRJAS_VOCAB_PREREQ_ORDER=0
/ NIRJAS_VOCAB_PHRASE_GUARD=0 / NIRJAS_VOCAB_REVISION_SPACED=0 /
NIRJAS_QQ_DISTRACTOR_DEDUP=0 / NIRJAS_QQ_DIGIT_SCRIPT=0.

## Live verification 2026-12-22 (first promoted edition, Edition 52)

Promotion was completed locally 2026-12-21 but not pushed (repo head
stayed 04c7f7b0); verified and pushed 2026-12-22 on Rudro's "Go,
build". Dec 22 run stats: all four vocab flags ON, phrase quarantine
logged (ldc graduation, world record — proper/event labels),
below-bar fills 0, quarantine relaxed 0, selected 10/10 keep tier
(scores 62-94), revision_source spaced-published. Published counts
27 stories/20/10/25/5, gate 18/18. Independent rubric audit of
published phrases: quarantine 4/6 (Dec19/20) -> 0/0 (Dec21/22),
keep 5/3 -> 8/10, empty collocation 10/8 -> 5/1, avg score
34.8/28.0 -> 66.4/76.3. Residual: duplicate ex2 (=ex1) 5/10 on
Dec22 — five selected phrases had only one authentic example and
the convert self-check requires the complement word in both
examples, so ex1 is copied. Fix needs blank-ex2 allowed through
self-check/gate/app rendering, or two-example preference in
selection; not changed before tomorrow's run.
