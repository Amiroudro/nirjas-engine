# P1 shadow selection — slice A report (2026-12-20)

SHADOW ONLY. Nothing here is wired into live selection.
`step3_decide.py`, `nirjas-run.py` and the publish path are untouched;
no live module imports `p1_*` (verified by grep). Tomorrow's 08:00
edition runs exactly as before.

## What was built

- `docs/taxonomy/bcs.json`, `docs/taxonomy/bank.json` — 30 nodes each.
  Fields: `id, label, profile_weights, durability_days,
  required_slots, question_types, canonical_sources, counterexamples`
  plus `legacy_topic, keywords{en,bn}, syllabus_ref, uncertain`.
  Legacy topic IDs (BD-GOV, BD-ECO, BD-BANK, BD-NATL, INT-ORG,
  INT-REL, PEOPLE, SPORT) are reused verbatim; NEW-* topics map to
  finer nodes via `legacy_topic`. BCS grounding: 50th BCS prelim
  marks (Bangla 30, English 30, BD Affairs 25, Intl 25, Geography 10,
  Science 15, ICT 15, Math 20, Mental 15, Ethics 15; total 200),
  constitution 17 amendments / 18th pending. News cannot serve
  Bangla/English/Math/Mental directly, so node weights are a
  judgement allocation renormalised over news-servable domains
  (sum 1.0 per profile), not a mark share. Bank: no recruitment
  circular was verified; exact mark splits are not claimed and
  bank-specific nodes carry `uncertain: true`.
  Keyword lexicon: each legacy topic's RULES.md Strong terms merged
  into its primary node (without this, 40/55 operator keeps on
  2026-12-19 got `no_node`). This shares vocabulary with the
  incumbent decider — see circularity below.
- `engine-v2/p1_features.py` — section 6 vector exactly: 10
  positives, 8 penalties with canonical weights, 6 hard rejects,
  fixed order, `SCHEMA_VERSION = "p1-features/1"`. Score
  `Σ(w·f)/Σ(w_pos) − Σ(w_pen·f)` clamped 0–1; tiers 0.65/0.45/0.25.
  `buildability` weight cap 0.5 enforced in `validate_weights`
  (raises). Node assignment: EN word-boundary / BN start-boundary
  keyword matching, headline-anchored (headline hit or ≥3 lead hits).
  BN short terms need both boundaries so ধান does not match inside
  প্রধানমন্ত্রী and জিন does not match জিনিয়াস (regression-tested;
  both fired in the first replay).
- `engine-v2/p1_selection.py` — hard rejects → score → tier →
  quota (per-node cap 4, legacy-topic cap 6 preserved) → MMR
  λ=0.75 → stop at target 30 (range 12–50 validated). Quality floor
  = maybe tier (≥0.25); no padding below floor. One article per
  event cluster (best-scored survives, rest `duplicate_event`).
  Pure function over article dicts; deterministic (id tie-breaks).
- `engine-v2/p1_judged.py` + `p1_judged_seed.json` — PROXY judged
  infrastructure. No human raters exist. Labels are operator
  keep/maybe/reject from `decisions-*.json` (Dec 17–20) plus
  published-edition inclusion (URL, then exact headline). Seed:
  2,329 keep/maybe/published rows; rejects as counts only.
- `engine-v2/tests/test_p1_selection.py` — 24 tests, all passing
  (`python tests/test_p1_selection.py`, ~2 s; no pytest in venv).

## Replay: current vs P1 shadow (PROXY labels)

Method: P1 runs over all collected articles with bodies merged from
`bodies-cache-*.json`, cluster map from `clusters-*.json`, reference
date = run date, target 30, BCS profile. Current = page
`selection_order`. Precision@15 PROXY = share of top 15 that are
operator-keep or published. Convertible = selected ids already in
`items-*.json` (passed Step 4/5/6 build) — a lower bound; P1 picks
outside that pool were never attempted. Duplicate rate =
(selected − distinct clusters)/selected.

| date | path | selected | precision@15 PROXY | in items pool | dup rate | proxy labels in selection |
|---|---|---|---|---|---|---|
| 2026-12-19 | current | 29 | 1.00 (15/15) | 29/29 | 0.0 | keep 29 |
| 2026-12-19 | P1 shadow | 30 | 0.13 (2/15) | 2/30 | 0.0 | keep 2, maybe 20, reject 8 |
| 2026-12-20 | current | 29 | 1.00 (15/15) | 29/29 | 0.0 | keep 29 |
| 2026-12-20 | P1 shadow | 30 | 0.07 (1/15) | 10/30 | 0.0 | keep 1, maybe 22, reject 7 |

Published stories in run artifacts: 13 (Dec 19, first publish; the
live edition was later rebuilt to 30) and 25 (Dec 20). Overlap
between P1 and current selections: 2/30 and 1/30. P1 eligible pool
(≥0.25, no hard reject): 377 and 420; tier counts Dec 19:
must-consider 11, keep 218, maybe 148. Hard rejects Dec 19:
no_node 1,919, no_body 918, body<300 296, duplicate_event 88
(counts overlap per article).

## Honest reading

- The P1 exit test (precision@15 ≥ 0.75, yield ≥ 20, duplicate < 5%
  on a judged set) is NOT met on proxy labels. Yield (30 at floor)
  and duplicate rate (0, by construction) pass trivially; precision
  does not. Do not wire P1 into live selection on this evidence.
- Proxy precision is circular in both directions. Current scores
  1.00 by construction (its top 15 are its own keeps). P1 shares
  signals and lexicon with the incumbent, yet still disagrees —
  because the incumbent keep pool is narrow and English-heavy
  (48/55 keeps on Dec 19 have English headlines) while P1 ranks
  Bengali maybe-pool material highly (20/30 and 22/30 of its picks
  are operator-maybe). Eye-reading P1's Dec 19 top 15: EC suspending
  UP polls, e-bail bond in 6 districts, ACC embezzlement suit,
  Ganges water-sharing — plausible exam material the incumbent
  labelled maybe/reject — alongside genuinely weak picks (a campus
  protest filed DATA-STAT, Iran energy crisis). Which ranking is
  editorially better cannot be settled by proxy labels; it needs
  the real judged set (300 articles, 3 raters, α ≥ 0.7).
- Duplicate rate 0 is by construction (cluster hard reject) and the
  cluster map itself misses same-event cross-source pairs: P1's
  Dec 19 top 15 contains two EC poll-suspension stories and two
  EU–India FTA stories from different clusters.
- Convertible lower bound is weak evidence: Dec 19's items pool
  (54) was built from keeps plus a promoted maybe subset, so P1
  picks outside it are untested, not unconvertible. A real
  convertibility estimate needs P1 picks run through Step 4/5/6.
- Feature limits: node assignment is keyword matching (a Padma Bank
  story can land in BD-GEO via "পদ্মা"); consequence/actor lexicons
  are hand lists; corroboration is mostly 1-source in these runs;
  weights are judgement, not learned (P4 logistic regression needs
  ≥200 real labels).

## Reproduce

```
cd engine-v2
~/workspace/venvs/sarangsho-plus/bin/python tests/test_p1_selection.py
~/workspace/venvs/sarangsho-plus/bin/python p1_judged.py \
    --write-seed p1_judged_seed.json   # ~60 s for two replay days
```
