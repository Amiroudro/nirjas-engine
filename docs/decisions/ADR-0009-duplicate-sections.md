# ADR-0009 — Duplicate-section emission stop + gate check 19 (2026-12-23)

Decision: the converter stops emitting prose sections that duplicate
another section on the same story page (Rudro 2026-12-23: same fact
4-6x — hero, মূল সংখ্যা, এক লাইনে, stickers, Remember, "Why it
matters" = "মূল তথ্য: <question>", "How it appears in exams" =
Remember Q/A). App render-time dedupe is a parallel app-worker task;
this is the source-data fix for future editions. Rollback:
`NIRJAS_DEDUPE_SECTIONS=0` restores the exact old shape; fallback
tiers (standard retry + tier-1 re-convert in nirjas-run.py) force
rollback + advisory gate, so a failure here can never block an
edition.

## Emission (engine-v2/duplicate_sections.py + convert_to_app.py)

- `why_it_matters` (EN+BN): only a source-supported context sentence
  distinct from one_liner/summary/key_fact Q+A. The pipeline has
  none today (`why_important` is a fixed per-topic template from
  step4 WHY_TEMPLATES; old EN line was the one-liner in a
  "Key fact to remember:" frame), so it emits `""` (key kept,
  contract v1; section hides). Never "মূল তথ্য: <question>".
- `exam_relevance`: only a story-specific subject/syllabus-node/
  question-type (`syllabus_node`/`node_label` when an item carries
  one). The fixed per-topic template is omitted (`""`).
- `exam_facts`: only sentences beyond the summary, minus any that
  restate the one-liner; no summary fallback (`""` when none).
- `exam_qa` ("How it appears in exams"): 0-2 DISTINCT Q&A; a
  verbatim Remember (key_fact) repeat and the generic why-QA are
  dropped. Renovated standard relaxed exactly-2 -> <=2 in
  convert self-check, story_quality_problems, publish_v2
  check_renovated_standard. NOTE: the editions-repo renovated
  validator must accept <=2 / empty why+exam_facts before the
  first deduped edition publishes there, or its CI will fail the
  push (local tools/validate_editions.py already updated).
- Stickers (`key_facts[].original`): prefer a supporting sentence
  distinct from the one-liner when another composed sentence
  carries the value; otherwise keep the evidence sentence (never
  deleted) — gate advisory, app hides the duplicate sticker.
- Editorial slot: why/exam_facts/relevance omitted (no distinct
  context exists); exam_qa kept (argument/publication, distinct
  from its key_fact).
- bn_sense repair no longer refills why/exam_facts from the summary.
- learning_module written_prep outline drops the generic
  why_important template bullet.
- Format transforms are NOT duplicates and stay: hero,
  verified_facts, revision flashcards, recall cloze, MCQ practice,
  detail/what_happened containers.

## Gate check 19 (publish_v2.py)

Normalized comparison (BN digits -> Latin, lowercase, punctuation
stripped, template prefixes removed; equality / containment /
token-Jaccard >= 0.85) over why/exam_facts/exam_relevance/exam_qa
vs one_liner/summary/key_facts, EN+BN. Sticker-vs-one_liner is
advisory in every mode. Default `NIRJAS_DUP_GATE=advisory`
(reports, never blocks); `=blocking` fails on any duplicate flag;
`=off` skips. Gate is now 19 checks.

## Replay proof (2026-12-23)

Live editions Dec 19-23 (hand-repaired shape): 205/226/243/244/261
duplicate flags, every story flagged (29-story Dec 23; the
republished 26-story Dec 23 still flags 234, 26/26 stories).
Converter replay Dec 22 + Dec 23 (--learning-modules, scratch
staging): counts preserved 30 stories/20/10/25/5 both days
(rollback Dec 23 also 30/20/10/25/5), duplicate flags 0/0,
bn_sense 0 severe, convert self-checks 24/24, gate check 19 PASS
in blocking mode both days. Gate overall 18/19 locally — check 15
fails on pre-existing stale local app/assets/editions (missing
Dec 18-22 BN/data files), identically on the original staging;
not caused by this change. Sticker advisory flags 39 (Dec 22) /
47 (Dec 23): evidence sentence = one-liner, no distinct sentence
exists in the composed set; true duplicates, advisory by design,
zero false positives in the blocking-eligible classes.

Promotion to blocking: after one live edition passes check 19
clean AND hand-repair scripts stop reintroducing the templates
(repair_dec19/20/23 pattern), set NIRJAS_DUP_GATE=blocking in the
daily run env. Until then advisory.
