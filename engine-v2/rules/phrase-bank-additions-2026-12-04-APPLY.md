# Top-up apply — phrases — 2026-12-04

- Bank: 256 -> 271 (+15: bank accounts, lok sabha, writ petition, lower house, executive magistrates, educational institutions, energy crisis, garment exports, islamic banking, european union, export promotion, banking services, development project, human development index, international monetary fund)
- Enrichment: +15 entries (bank accounts, banking services, development project, educational institutions, energy crisis, european union, executive magistrates, export promotion, garment exports, human development index, international monetary fund, islamic banking, lok sabha, lower house, writ petition)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-04, enrichment.json.bak-2026-12-04
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 1, 2 and 3 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-04", runs_dir=...)`, 406 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 1 Dec | 124 | 13 |
| 2 Dec | 113 | 3 |
| 3 Dec | 100 | 7 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **4** —
family welfare, income tax, tax rate, vice-chairman — far below the
comfortable line of ~20. The 3 Dec edition burned 5 of yesterday's 14
new phrases (high commission, information commission, civil aviation
authority, concession agreement, cabinet division), and the window
shifted (30 Nov, which had 18 fresh, dropped out; 3 Dec brought only
7), so the pool collapsed from 25 to 4 overnight. A top-up was needed.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days (counts
below are per-day occurrences in headline + fact quotes, Step 10 regex
semantics, plural tolerated). None is in the bank, none was used in any
earlier edition, none is a story-specific name — all are standard
BCS/Bank exam phrases. Each was checked against a real example sentence
from the newspaper text before drafting.

| phrase | 1 Dec | 2 Dec | 3 Dec |
|---|---|---|---|
| bank accounts | 4 | 7 | 0 |
| lok sabha | 2 | 5 | 4 |
| writ petition | 4 | 4 | 3 |
| lower house | 0 | 3 | 6 |
| executive magistrates | 2 | 4 | 2 |
| educational institutions | 4 | 3 | 0 |
| energy crisis | 2 | 2 | 3 |
| garment exports | 0 | 3 | 3 |
| islamic banking | 1 | 0 | 5 |
| european union | 0 | 2 | 3 |
| export promotion | 0 | 3 | 2 |
| banking services | 2 | 2 | 0 |
| development project | 2 | 3 | 0 |
| human development index | 0 | 2 | 2 |
| international monetary fund | 0 | 1 | 2 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. All 15 auto-draft
collocation windows were corrected from the real quotes (scrambled
fragments, e.g. "freezes 10 bank accounts the order", "of the lok
sabha by ahead"; truncated tails, e.g. "by the export promotion bureau
(epb", "bodies the islamic banking regulation and"; sentence-boundary
artefacts, e.g. "the global energy crisis . cabinet", "women india's
lower house of parliament"; near-duplicate windows with leading
fragments, e.g. "saying bangladesh's garment exports fall to"). Eight
usage labels were corrected (lok sabha, lower house: News reporting ->
politics reporting; writ petition, executive magistrates: News
reporting -> legal reporting; educational institutions: social ->
education reporting; european union: News reporting -> diplomacy
reporting; development project: News reporting -> government reporting;
human development index: News reporting -> development reporting).
Final: 15/15 enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 19 (4 old + 15 new);
  per-day fresh 24 / 17 / 21. Today's run burns 10, so a today-like
  tomorrow has about 9 recurring — below the comfortable line, so
  tomorrow will very likely need another top-up. The bank is now 271
  phrases against 406 used-before: most bank phrases have already been
  used at least once, so the pool depends on fresh mining, not on the
  bank's depth.
- Several hits are the same article carried over two/three days (bank
  accounts / banking services: the Abdul Wadud seizure and Premier Bank
  stories on 1/2 Dec; lok sabha / lower house: the Indian delimitation
  bill on all three days; executive magistrates: the magistrate-powers
  story; garment exports / export promotion: the November export figures
  on 2/3 Dec; human development index: the HDI story on 2/3 Dec). Kept
  because each is a core exam phrase or institution, not a story-specific
  name.
- "foreign exchange reserves" [1,2,3] and "water sharing treaty"
  [2,3,1] are blocked by the bank phrases "foreign exchange" and "water
  sharing" (same overlap rule as yesterday). "high commissioner" held
  again (overlaps "high commission", added yesterday). "health minister"
  held again (generic role title, as yesterday). "amendment ordinance"
  [1,1,0] is verbatim but only one occurrence on each of two days, and
  really a fragment of the Speedy Trial Tribunal (Amendment) Ordinance
  name — held as a weak alternate.
- Qualified alternates held for another day: application deadline,
  expatriate bangladeshis, public funds, education ministry, foreign
  ministry, faculty members, bank chairman, legal aid, financial
  assistance, code of criminal procedure, agricultural inputs, appeals
  process, cabinet decision. "big tech", "cold storage", "harvest
  losses", "plenary session" appeared fresh on 3 Dec only (single-day),
  so not recurring — left out.
- No user message needed: pool after adding is 19 recurring, above
  the under-10 alert threshold, and no phrase was applied gap-flagged.
