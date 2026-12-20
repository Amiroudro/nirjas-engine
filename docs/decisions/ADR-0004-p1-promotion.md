# ADR-0004 — P1 selection promoted live (2026-12-20)

Decision: P1 selection (v1-corroboration-up weights) is the live
selection for the daily edition from 2026-12-21 08:00.
Rollback: NIRJAS_P1_SELECTION=0 (incumbent Step-3 keep/maybe).
Standard-15 retry and tier-2 fallback force incumbent selection,
so a P1-path failure can never miss an edition.

Wiring: p1_live.py ranked pool (default 300, NIRJAS_P1_POOL)
replaces keep+maybe-promotion as convert-pool source; page picks
are P1 top-30 (quota caps bind first 30), pool tail is convert
replacement pool. Step 4/5/6, page, questions, vocab, convert,
18-check gate, bn_sense hard stop unchanged.

Shadow-convert proof (cached Dec 19 + Dec 20, scratch only,
full pipeline + convert + export + gate; report
engine-v2/P1_CONVERT_PROOF.md):
- Strict top-30: yield ~2, vocab 5/2 and 8/2 words/phrases.
  23/26 BN-headline picks drop: no English headline composition.
- Pool 174 + BN-headline convertibility filter: eligible
  373->53 / 417->64, yield 11/11, gate 16/18 (check 2 yield;
  check 15 scratch artifact). Filter rejected as default.
- Pool 174 unfiltered: yield 16/16, gate 18/18, bn_sense
  0 severe, vocab 20/10/5. Below >=20 bar.
- Pool 300 unfiltered: yield 30/27, gate 18/18 both,
  bn_sense 0 severe both, vocab 20/10/5, MCQ 25, duplicate
  headlines/URLs 0 both. Criteria met (>=20, 18/18, 0 severe,
  dup <5%).

Honest limits: converted stories are largely pool-tail
replacements, not page top-30 (page picks mostly drop at EN
composition); EN template headlines are weak ("There are 9
district"); BN side is mostly real source text, eye-read
readable, occasional template headline. Cross-day repeats
observed (shipbreaking, cold wave). Composer EN-from-BN
coverage remains the root fix; until then pool depth carries
yield. Incumbent comparison: Dec 19 30 stories, Dec 20 25.

Rollback: NIRJAS_P1_SELECTION=0 in cron env, or revert this
commit; backup ~/workspace/nirjas-backups/pre-p1-convert-2026-12-20/.
