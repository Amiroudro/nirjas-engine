# Node tagging + knowledge_map emission — SHADOW design/proof

Flag `NIRJAS_NODE_TAGGING_SHADOW` default OFF. Live path imports
nothing here. Code: `node_tagging_shadow.py`, replay
`node_tagging_replay.py` → `node_tagging_shadow_report.json`,
tests `tests/test_node_tagging_shadow.py` (18 pass).

## Why knowledge_map is 0/747 (traced)

1. Converter never emits `knowledge_map`: `convert_to_app.py` only
   *reads* it for the convert report (branches/edges counts).
   No generator exists in the live path.
2. Concept chains are opt-in (`--concept-chains`, live run never
   passes it) AND their eligibility gate requires
   `topic_gk.facts >= 4`. Since learning-module v2 (2026-11-15)
   GK entries carry `tables/distinctions/intro/sources` — no
   `facts` key in any of 55 entries. Rich topic_gk: Nov 1–14
   ~13/day, Nov 15+ **0/day** (Nov 25–26 hand-repaired editions
   excepted). Chain gate has been unsatisfiable since 15 Nov.
3. GK entry match is headline-keyword-only
   (`learning_module.find_gk_entry`): Dec 20 matched 4/25 stories;
   headline+summary would match 19/25 (Dec 19: 16→22/30,
   Dec 17: 8→11/15, Dec 18: 11→12/15). Widening match widens
   extra_knowledge/institutions too — needs false-match audit
   before promotion, not a silent flip.

## node_ids[] contract (additive, backward compatible)

Story and MCQ objects gain optional fields; app `Story.fromJson`
reads named keys only, unknown keys ignored (verified in
`lib/models.dart`), so old apps ignore them and new apps can
consume without a contract-version bump:

```json
"node_ids": ["BD-BANK", "BD-ECO"],
"node_tags": [{"id": "BD-BANK", "confidence": 0.8, "score": 12.0,
  "evidence": [{"field": "headline", "term": "policy rate",
                "span": [21, 32]}]}]
```

- IDs are taxonomy stable IDs (BD-GOV style), never renamed.
- Empty `node_ids` = abstained (weak evidence), not "no topic".
- Index/manifest: no change needed; counts unchanged. Payload
  digests already cover file bytes. Advisory gate proposal:
  check 19 (advisory first) reports tagged-story share +
  abstain list; blocking only after ≥3 live days ≥50% tagged
  with zero hard-negative violations in fixtures.

## Replay coverage (BCS profile)

| Date | Stories tagged | Distinct nodes | CA MCQ tagged | knowledge_map |
|---|---|---|---|---|
| Dec 17 | 9/15 (60%) | 6 | 9/13 | 11/15 |
| Dec 18 | 11/15 (73%) | 9 | 9/13 | 11/15 |
| Dec 19 | 17/30 (57%) | 13 | 9/13 | 15/30 |
| Dec 20 | 15/25 (60%) | 10 | 10/13 | 4/25 |

Bank profile: 10/15, 11/15, 16/30, 11/25 stories tagged.
Vocabulary/Phrase MCQs (12/25) abstain by design — taxonomy has
no language node; inventing one breaks stable IDs. MCQ coverage
ceiling is therefore 13/25 until a language node is approved.
Nodes/story: mostly 1, some 2, rare 3. Per-node share vs
syllabus weight in the JSON report; BD-GEO generic-term false
tags (district/জেলা) removed via shadow stoplist.

P1 consistency: tagger top vs `NodeMatcher.assign` top agree
1/2, 5/5, 8/9, 1/3 on stories both tag — small denominators
because P1 matcher sees headline+summary only, tagger also BN
headline/summary + supplement lexicon. Disagreement is evidence
scope, not contradiction; promotion should unify on one matcher.

## knowledge_map shadow emission

Built only from edition material: extra_knowledge terms,
institutions, topic_gk distinctions, study_brief lesson; centre
node = story (BN headline). Edges `related_term` (distinction
pair labelled পার্থক্য); no invented causal edges. Abstains below
centre+3 sourced nodes. Shape matches app `KnowledgeMap.fromJson`
(nodes id/label_bn/label_en/kind/detail_bn/source; edges
from/to/label_bn/kind). Honest limit: nodes are GK-entry terms,
generic to the topic, not story-specific entities; label_bn is
often the English term with BN meaning in detail_bn.

## Promotion path (after Dec 21 rollout verified)

1. Merge shadow supplement/stoplist into taxonomy; re-run P1
   benchmark + shadow-convert proof (taxonomy feeds live P1).
2. GK match widening (headline+summary) with false-match audit.
3. Emit node_ids/node_tags/knowledge_map in convert behind flag;
   advisory gate check 19; 3 shadow days vs incumbent editions.
4. App: consume node_ids for topic drill/mastery; chains gate
   accepts tables rows as facts (mirror in Dart + Python).
Rollback at every step: flag OFF.
