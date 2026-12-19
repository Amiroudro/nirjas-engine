# Top-up apply — phrases — 2026-12-01

- Bank: 212 -> 227 (+15: loan recovery, banking sector, civil service, public service commission, data security, digital privacy, cancer screening, general secretary, public administration, letter of credit, risk management, classified loan, securities and exchange commission, medical college, trade deal)
- Enrichment: +15 entries (loan recovery, banking sector, civil service, public service commission, data security, digital privacy, cancer screening, general secretary, public administration, letter of credit, risk management, classified loan, securities and exchange commission, medical college, trade deal)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-01, enrichment.json.bak-2026-12-01
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 29, 30 Nov and 1 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-01", runs_dir=...)`, 369 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 29 Nov | 82 | 5 |
| 30 Nov | 72 | 4 |
| 1 Dec | 74 | 5 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **3** —
breast cancer, social welfare, water sharing. Plus 7 once-only fresh
(courtesy call, foreign debt, host communities, inflation rate,
plenary session, rooftop solar, trade bloc).

3 is far below the comfortable ~20. Yesterday's forecast of ~15 was
wrong: the window rolled forward (27/28 Nov dropped out), the 30 Nov
edition burned 10 more phrases (used-set 359 -> 369), and the 29/30
Nov items files were regenerated at midday on 30 Nov, so the pool
counts shifted. Note on day 3: runs/2026-12-01 has no main items file
— the 08:00 run has not happened yet; the 1 Dec items used here are
from runs/2026-12-01-fallback/items-2026-12-01.json, the 30 Nov 08:20
test run (injected collector failure) that collected 1,583 real
articles and built 15 page items. Same kept-story text, different
provenance — flagged here so the 08:00 run's own collection is the
real test.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days
(counts below are per-day occurrences in headline + fact quotes only,
Step 10 regex semantics, plural tolerated). None is in the bank, none
was used in any earlier edition, none is a story-specific name — all
are standard BCS/Bank exam phrases. Each was checked against a real
example sentence from the newspaper text before drafting.

| phrase | 29 Nov | 30 Nov | 1 Dec |
|---|---|---|---|
| loan recovery | 3 | 3 | 2 |
| banking sector | 2 | 3 | 2 |
| civil service | 1 | 3 | 2 |
| public service commission | 1 | 3 | 2 |
| data security | 1 | 1 | 5 |
| digital privacy | 1 | 1 | 4 |
| cancer screening | 1 | 5 | 4 |
| general secretary | 2 | 2 | 1 |
| public administration | 0 | 2 | 4 |
| letter of credit | 1 | 1 | 1 |
| risk management | 2 | 6 | 0 |
| classified loan | 1 | 1 | 1 |
| securities and exchange commission | 2 | 2 | 0 |
| medical college | 1 | 2 | 1 |
| trade deal | 0 | 2 | 2 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. Three usage labels were
corrected (data security: foreign-affairs -> plain News reporting;
public service commission: legal -> government reporting; securities
and exchange commission: legal -> legal and banking reporting; trade
deal: banking and economy -> economy and trade reporting). One
extractor miss was hand-fixed from the real quote: "classified loan"
had empty collocations because the phrase ends its sentence
("...largely due to mounting classified loans."); the collocation
"mounting classified loans" is verbatim from that quote (29 + 30 Nov),
not invented — so no phrase was applied gap-flagged. Final: 15/15
enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 18 (3 old + 15 new);
  per-day fresh 19 / 19 / 19. Today's run burns 10, so a today-like
  tomorrow has about 8 recurring — still below the comfortable line,
  and tomorrow morning will very likely need another top-up. The bank
  is now 227 phrases against 369 used-before: most bank phrases have
  already been used at least once, so the pool depends on fresh mining
  each morning, not on the bank's depth.
- Several hits are the same article carried over two/three days (data
  security / digital privacy / cancer screening: one seminar + one
  awareness story on 29/30 Nov + 1 Dec; banking sector / classified
  loan: one corporate-profit story on all three days; civil service /
  public service commission: the 46th BCS gazette story). Same
  reasoning as 24–30 Nov: kept because each is a core exam phrase,
  not a story-specific name.
- "default loan" also qualified (0/2/2) but was left out: the bank
  already has "non-performing loans" with the same Bangla meaning
  (খেলাপি ঋণ) — a near-duplicate under the batch precedent. "data
  centre" and "non-performing loan" (singular) were also excluded:
  both already exist in the bank in plural form. "high court
  division" was excluded as a near-duplicate of bank phrase "high
  court". "ganges water sharing treaty" was excluded as a treaty
  fragment (same precedent as 30 Nov). Proper names left out (awami
  league, pedro sanchez, padma bridge, jamaat-e-islami).
- Alternates that qualified and can be mined another day: special
  tribunal (1/1/0), machine learning (1/0/1), trade deal was taken;
  bcs examination (0/1/1), member of parliament (1/1/0), city
  corporation (1/2/0), education reform (1/1/0), far right (1/4/1),
  essential commodities (0/2/1), hsc examination (1/1/0), admission
  test (1/1/0), government employee (1/1/0), written-off loan (1/1/0).
- No user message needed: pool after adding is 18 recurring, above
  the under-10 alert threshold, and no phrase was applied gap-flagged.
