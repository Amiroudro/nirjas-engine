# ADR-0007 Node tagging + knowledge_map: shadow only
Date: 2026-12-20. Status: accepted (shadow), promotion staged.

Context: Phase 7 audit root blocker — syllabus taxonomy consumed
nowhere (0/747 stories tagged), knowledge_map 0/747, chains blank
since 13 Nov. P1+P2 go live 2026-12-21; nothing may endanger it.
Traced causes: converter never emits knowledge_map; chain gate
requires topic_gk.facts>=4 but GK entries carry tables since
2026-11-15; GK match headline-only (Dec20 4/25).

Decision: ship deterministic shadow tagger + knowledge_map
emitter behind NIRJAS_NODE_TAGGING_SHADOW (default OFF, live path
imports nothing). Taxonomy files untouched (P1 live reads them);
supplement/stoplist live in the shadow module. Abstain on weak
evidence and crime-without-instrument; vocab/phrase MCQs abstain
(no language node). Replay Dec17-20 BCS: stories tagged
9/15, 11/15, 17/30, 15/25; CA MCQ 9-10/13; knowledge_map
11/15, 11/15, 15/30, 4/25. Tests 18/18, deterministic.

Promotion: after Dec21 verified — merge lexicon into taxonomy +
P1 re-proof; GK match widening with false-match audit; convert
emission behind flag + advisory gate check 19; app consumption.
Rollback: flag OFF / revert commit.
