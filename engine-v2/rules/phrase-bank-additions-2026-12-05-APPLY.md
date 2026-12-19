# Top-up apply — phrases — 2026-12-05

- Bank: 271 -> 286 (+15: nobel peace prize, crude oil, constitutional amendment, right to information, faculty members, upper house, asian development bank, persons with disabilities, expatriate bangladeshis, legal aid, financial assistance, code of criminal procedure, education ministry, agricultural inputs, foreign ministry)
- Enrichment: +15 entries (agricultural inputs, asian development bank, code of criminal procedure, constitutional amendment, crude oil, education ministry, expatriate bangladeshis, faculty members, financial assistance, foreign ministry, legal aid, nobel peace prize, persons with disabilities, right to information, upper house)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-05, enrichment.json.bak-2026-12-05
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 2, 3 and 4 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-05", runs_dir=...)`, 419 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 2 Dec | 127 | 6 |
| 3 Dec | 114 | 9 |
| 4 Dec | 113 | 10 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **9** —
big tech, cold storage, development project, energy crisis, family
welfare, islamic banking, plenary session, tax rate, vice-chairman —
far below the comfortable line of ~20. Two things collapsed it
overnight: the window shifted (1 Dec, which had 13 fresh, dropped
out), and Edition 28's vocab files now count as used even though
Edition 28 never published — the failed 4 Dec main run selected 9 of
yesterday's 15 new phrases (bank accounts, lok sabha, writ petition,
lower house, executive magistrates, educational institutions,
european union, international monetary fund, human development
index), and the fallback run's vocab burned 2 more (export promotion,
garment exports), and `load_previous_headwords` treats any vocab
file as used, published or not. Only 4 of yesterday's 15 are still
fresh (development project, energy crisis, islamic banking, banking
services), and banking services is single-day in the shifted window.
A top-up was needed.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days (counts
below are per-day occurrences in headline + fact quotes, Step 10 regex
semantics, plural tolerated). None is in the bank, none was used in any
earlier edition, none is a story-specific name — all are standard
BCS/Bank exam phrases. Each was checked against a real example sentence
from the newspaper text before drafting. Eight of the 15 are
yesterday's held alternates, promoted now that they still recur
(expatriate bangladeshis, education ministry, foreign ministry, legal
aid, financial assistance, code of criminal procedure, agricultural
inputs, faculty members).

| phrase | 2 Dec | 3 Dec | 4 Dec |
|---|---|---|---|
| nobel peace prize | 0 | 15 | 11 |
| crude oil | 0 | 7 | 7 |
| constitutional amendment | 0 | 7 | 7 |
| right to information | 8 | 2 | 2 |
| faculty members | 3 | 3 | 3 |
| upper house | 0 | 4 | 4 |
| asian development bank | 0 | 4 | 4 |
| persons with disabilities | 0 | 4 | 4 |
| expatriate bangladeshis | 3 | 2 | 2 |
| legal aid | 3 | 2 | 2 |
| financial assistance | 3 | 1 | 1 |
| code of criminal procedure | 3 | 1 | 1 |
| education ministry | 2 | 1 | 1 |
| agricultural inputs | 0 | 2 | 2 |
| foreign ministry | 1 | 1 | 1 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. Twelve of the 15
auto-draft collocation windows were corrected from the real quotes
(scrambled fragments, e.g. "of the nobel peace prize committee a",
"farming the asian development bank (adb) will"; truncated tails,
e.g. "tonnes of crude oil would be", "in the upper house late on";
sentence-boundary artefacts, e.g. "largest democracy. upper house of
india's", "lives of persons with disabilities . rtv"; headline
artefacts, e.g. "aware of right to information : helal", "asterisk in
foreign ministry : report"; a join-boundary artefact, e.g.
"accelerate digital legal aid services with"; near-duplicates, e.g.
"on, the education ministry had announced"). Eleven usage labels
were corrected (nobel peace prize: News reporting -> foreign-affairs
reporting; crude oil -> environment and energy reporting;
constitutional amendment, upper house -> politics reporting; right to
information, code of criminal procedure -> legal reporting; faculty
members, education ministry -> education reporting; persons with
disabilities -> social reporting; expatriate bangladeshis, financial
assistance -> banking and economy reporting; agricultural inputs ->
agriculture and social reporting). Final: 15/15 enrichment entries,
0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 24 (9 old + 15 new);
  per-day fresh 18 / 24 / 25. Today's run burns 10, and the window
  shifts tomorrow (2 Dec drops out), so tomorrow will very likely need
  another top-up. The bank is now 286 phrases against 419 used-before:
  most bank phrases have already been used at least once, so the pool
  depends on fresh mining, not on the bank's depth.
- Several hits are the same article carried over two/three days
  (nobel peace prize / labour party: the Nobel committee story on 3/4
  Dec; constitutional amendment / upper house / lok sabha: the Indian
  delimitation bills on all three days; crude oil: the fuel-import
  approvals on 3/4 Dec; asian development bank: the $100mn + $350mn
  loans on 3 Dec; right to information: the information fair on 2 Dec).
  Kept because each is a core exam phrase or institution, not a
  story-specific name.
- "foreign exchange reserves" [2,3,3] and "water sharing treaty"
  [3,1,1] are blocked by the bank phrases "foreign exchange" and
  "water sharing" (same overlap rule as yesterday). "high
  commissioner" [0,2,2] held again (overlaps "high commission").
  "ganges water" is a fragment of the treaty name; "sonali bank" is a
  specific bank's name; "engineering and technology" / "university of
  engineering" are fragments of the BUET name; "information
  commissioners" overlaps the used "information commission".
- Qualified alternates held for another day: pass rate, marine
  fisheries, fuel imports, dollar rate, dhaka university, national
  university, labour party (party name — borderline). Single-day only
  today, so not recurring: application deadline, public funds, bank
  chairman, appeals process, cabinet decision, amendment ordinance,
  health minister.
- Note on Edition 28: its 10 phrases count as used under the engine's
  own dedupe although the edition never published. If Edition 28 is
  repaired and re-run, those 9 phrases from yesterday's batch will not
  be re-selected; the re-run draws from the same fresh pool as today.
- No user message needed: pool after adding is 24 recurring, above
  the under-10 alert threshold, and no phrase was applied gap-flagged.
