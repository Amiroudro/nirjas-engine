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
