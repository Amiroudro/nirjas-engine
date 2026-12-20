# Master Architect shadow slice — 2026-12-20

PROMOTED to production 2026-12-20 (ADR-0008): live code is
`engine-v2/master_architect.py` (authority 0.15, dedupe quarantine,
Power Word feeder, density penalty; SRS curve discarded).
This file + master_architect_shadow.py remain the shadow record. Free/local stack: Python stdlib (no Pinecone/FastAPI/server),
TF-IDF cosine instead of hosted vectors, SQLite/JSON on device later.
Audience adaptation: BCS/Bank aspirants in Bangladesh, not generic
executives; "professional vocabulary" = exam + workplace/viva English.
Code: `engine-v2/master_architect_shadow.py`; replay:
`engine-v2/master_architect_shadow_report.json`; tests:
`engine-v2/tests/test_master_architect_shadow.py` (5/5 pass).

## 1. Autonomous acquisition: authority tiers + TF-IDF dedupe
- Logic: source name/URL → tier (official 1.00, established national
  0.85, other 0.65, aggregator 0.40); story authority = max source.
  Dedupe: TF-IDF (headline+summary) cosine, pair flag ≥0.30.
- Stack: stdlib re/math/collections; existing 46 publishers + 7 live
  primary sources unchanged, no new routes activated.
- Numbers Dec17–20 mean authority 0.81/0.81/0.78/0.76. Authority
  re-rank top-15: Dec19 0.757→0.860 (overlap 8/15), Dec20
  0.717→0.837 (overlap 6/15); 15-story days unchanged. Authority is
  a useful P1 feature candidate, not a standalone ranker (would demote
  corroborated Bengali-source stories).
- Dedupe: Dec20 catches stipend CA06/CA18 (0.438) and clashes
  CA09/CA23 (0.346), CA09/CA14 (0.319) — the known within-day
  duplicates with conflicting tolls. Dec17/18 zero pairs; Dec19 one
  borderline pair CA09/CA21 (0.309, likely false positive: both
  police-arrest stories). Threshold 0.32 would keep Dec20 catches
  except CA09/CA14; pair with event fingerprint + figure-conflict
  check before any auto-drop.
- Optimization tip: dedupe on headline+figures fingerprint first
  (cheap), TF-IDF only on fingerprint neighbours — same catches,
  near-zero cost at pool-300 scale.

## 2. Power Word extractor
- Logic: ≥7-letter words from story summaries, TOP_1500 excluded,
  proper nouns excluded (capitalisation test), professional-suffix
  and rarity bonus; context sentence verbatim from source; viva/essay
  framing template quotes that sentence — no invented usage.
- Numbers: overlap with current 20 words/day = 1/0/0/1 of 20. The
  extractor surfaces a different set (constitution, encroachment,
  legislation, resolution, enforcement, misinformation…) — mostly
  syllabus-relevant nouns the current gate misses, but also noise
  (billion, exports, districts, upazila, injured). It complements,
  does not replace, Rudro's word gate (exam_hits etc. not available
  in shadow replay; defect rate vs gate unmeasured — honest limit).
- Optimization tip: intersect extractor output with PYQ-tested stems
  (rules/exam-tested-stems) before ranking; that one join converts
  frequency noise into exam signal.

## 3. Information-density Noise-Killer
- Logic: (2·numbers + entities + 2·key_facts)/words·100 − clickbait
  penalty. Relative ranking only; absolute scale inflated by entity
  regex (sentence-initial capitals).
- Numbers: median density 36.8/40.0/36.8/37.2. Lowest-density
  published stories are often legitimate (Dec20 CA16 trafficking law
  14.57 — high exam value, few numbers). A hard density purge would
  false-purge exactly the law/policy stories BCS tests. Verdict:
  usable as a soft P1 penalty feature, never a purge gate.
- Optimization tip: density per syllabus node, not global — law
  stories are number-poor by nature; compare within node.

## 4. User Knowledge Graph + SRS
- Logic: graph nodes = syllabus nodes (shadow node_ids), edges =
  story→node tags; weak nodes from missed cards. SRS: forgetting-
  curve intervals 1/3/7/16/35/75d with grade multipliers vs current
  fixed 7/30 missed-card rule.
- Numbers (synthetic, 100 cards/60d/85% recall): curve schedule
  564 reviews vs fixed 401 — curve costs +41% review load for
  earlier first repeats; retention benefit unproven without learner
  data. Current 7/30 is cheaper; curve only wins if day-1/3 reviews
  measurably cut later failures. Design: local JSON/SQLite on
  device, no server, no sensitive data.
- Optimization tip: schedule by node weakness, not card age alone —
  a missed card in a weak node resurfaces sooner than the same card
  in a mastered node.

## Promotion path (after Dec21 rollout verified)
1. TF-IDF+fingerprint within-day dedupe as advisory gate check,
   then blocking with figure-conflict escalation (never silent drop
   of conflicting-toll stories — quarantine).
2. Authority as one P1 feature variant, benchmarked held-out.
3. Power Words as candidate feeder into existing word gate + PYQ join.
4. Density as soft penalty feature only.
5. Knowledge graph after node_ids promotion; SRS curve A/B on local
   learner data only, default stays 7/30 until evidence.
