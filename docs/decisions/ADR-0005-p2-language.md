# ADR-0005 — P2 language quality live (2026-12-20)

Decision: EN-from-BN composer fixes, convert stub-headline guard,
and cross-day stale-repeat guard go live for 2026-12-21 edition.
P1 selection/ranking unchanged.

Evidence (cached Dec19/20 pool300 replay, scratch):
- Yield 30/22 (baseline 30/27), gate 18/18 both, bn_sense
  0 severe both, vocab 20/10/5, MCQ 25.
- EN-translation drops Dec19 33 -> 21; Dec20 169 -> 171
  (pool-tail composition, not page quality).
- Cross-day: Dec20 proof-vs-proof 6 stale repeats identified
  (22% of edition); guard drops stale, keeps meaningful updates.
- Gold pairs v1: 68 pairs, bn_sense 0 severe, numeral-preserved.
  Translation memory SKIP: exact skeleton coverage 0/205.

Tradeoff recorded: rejecting bare-count headlines collapsed
yield 30/27 -> 13/11; guard narrowed to misleading stubs only
(direction bare-number, range nonsense, level template).
Dec20 yield 22 reflects stale removal + composer abstention;
floor 12 and incumbent fallback tiers unchanged.

Rollback: NIRJAS_P2_EN_STUB_GUARD=0,
NIRJAS_P2_CROSS_DAY_GUARD=0, or revert push commit.
Backup: ~/workspace/nirjas-backups/pre-p2-language-2026-12-20/
