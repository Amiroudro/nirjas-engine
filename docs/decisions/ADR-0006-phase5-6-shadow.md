# ADR-0006 Phase 5-6 vocab/question quality: shadow only
Date: 2026-12-20. Status: accepted (shadow), promotion staged.

Context: P1+P2 go live 2026-12-21; Phase 5-6 must not endanger
that rollout. Audits Dec17-20 found real defects (vocab severe
example defects 7/5/10/15 per day; question quarantine items
Dec18 3, Dec19 4+4; stem-language mismatch 39; digit-script
cueing 17) but live fixes need replacement-pool measurement.

Decision: ship validators + flag-gated fixes default OFF
(NIRJAS_VOCAB_* , NIRJAS_QQ_*). Nothing promoted to gate/live
selection. Shadow A/B: vocab severe example defects 3->0,
7->0 with counts 20/10/5 preserved; question quarantine
must-replace MCQ Dec19 4, Dec20 0.

Promotion criteria: (A) after Dec21 live day: logging-only
audit + root fixes behind flags (phrase quote split, converter
ex2 usable-or-blank, QQ digit-script + distractor dedup).
(B) selection-affecting only after >=3-day shadow A/B severe->0
counts preserved, gate records 100% bank words, phrase bank
graded (Rudro value bar), replacement pool measured for MCQ
quarantine. Rollback: flags 0.

## Promotion addendum 2026-12-21

Dec 21 live day verified (27 unique stories, gate 18/18). Rudro
approved the phrase value bar: syllabus/exam relevance + authentic
context + collocation, proper-noun/event labels quarantined.
Promoted individually (proof: engine-v2/PHASE56_PROMOTION_PROOF.md),
each default ON with per-flag rollback "=0": phrase rubric guard,
example ranking (+ phrase quote split, converter ex2
usable-paragraph/quote fill rejecting severe sentences),
prerequisite ordering, spaced revision from published editions
only (orphan impossible), canonical distractor dedup, digit-script
normalisation. Replay Dec 19-21: stories 28/20/28 both variants,
gate 18/18, bn_sense 0 severe, counts 20/10/25/5, converted
severe 11/14/5 -> 0/0/0, digit cue 9/10/10 -> 0, quarantined
phrases selected 0. Kept shadow: audit logging, explanation
check, QQ shadow, MCQ quarantine/hold selection (replacement
pool unmeasured). Fallback tiers force promoted flags 0.
