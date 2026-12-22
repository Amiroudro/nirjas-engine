# KNOWN_FAILURES

Tolerated failures, each with owner and reason. Anything not listed
here failing is a regression.

## Engine

- `engine-v2/tests/test_publish_v2.py`: 1 failure —
  "both scratch index.json files identical". Pre-existing fixture
  drift: the scratch editions index and scratch app index are seeded
  from two live files that legitimately differ outside the test
  date. Owner: engine. Fix belongs in the fixture seeding, not the
  gate. (Verified 2026-12-20: suite otherwise green, incl. P0
  gate-recheck refusal.)
- `ruff` not installed on the build machine; lint step of the
  verification ladder is compileall-only until ruff is available
  free/offline. Owner: engine.

## App (separate repo, recorded here for the shared picture)

- Flutter suite: ~78+ pre-existing stale-fixture/golden failures
  (138 on the pre-v1.7.2 backup baseline incl. bundle-count tests).
  Owner: app. Never claim "all tests pass" for the app.
- Suite sweep 2026-12-22 (phrase-rubric promotion verification):
  test_phase4 (Rooppur time-number fact), test_step456 (a003
  drop_fact), test_run_v2_daily (2026-11-15 fixture vs 18-check
  gate/bn_sense), test_step1 (300s timeout), test_step10 data
  checks (synthetic 14 words, enrichment gaps for 11 words,
  curated/bank count drift after Dec22 top-up) all fail with
  promotion flags OFF too — pre-existing, not promotion
  regressions. Promotion suites test_vocab_quality +
  test_question_quality pass; test_step10 picker tests pass with
  quality flags isolated off. Owner: engine.
