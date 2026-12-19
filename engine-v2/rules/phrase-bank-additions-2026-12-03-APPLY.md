# Top-up apply — phrases — 2026-12-03

- Bank: 242 -> 256 (+14: speedy trial tribunal, cabinet division, information commission, civil aviation authority, inspector general of police, concession agreement, cabinet meeting, bcs examination, tax rate, income tax, high commission, commodity market, default loans, financial services)
- Enrichment: +14 entries (bcs examination, cabinet division, cabinet meeting, civil aviation authority, commodity market, concession agreement, default loans, financial services, high commission, income tax, information commission, inspector general of police, speedy trial tribunal, tax rate)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-03, enrichment.json.bak-2026-12-03
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 30 Nov, 1 and 2 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-03", runs_dir=...)`, 391 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 30 Nov | 102 | 18 |
| 1 Dec | 110 | 11 |
| 2 Dec | 102 | 3 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **11** —
below the comfortable line of ~20. The 2 Dec edition burned 7 of
yesterday's 15 new phrases, and per-day fresh fell to 3 on 2 Dec, so
the pool was thin and a top-up was needed.

## Why these 14

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days (counts
below are per-day occurrences in headline + fact quotes, Step 10 regex
semantics, plural tolerated). None is in the bank, none was used in any
earlier edition, none is a story-specific name — all are standard
BCS/Bank exam phrases. Each was checked against a real example sentence
from the newspaper text before drafting.

| phrase | 30 Nov | 1 Dec | 2 Dec |
|---|---|---|---|
| speedy trial tribunal | 0 | 6 | 4 |
| cabinet division | 0 | 4 | 4 |
| information commission | 0 | 4 | 4 |
| civil aviation authority | 1 | 3 | 3 |
| inspector general of police | 2 | 2 | 2 |
| concession agreement | 1 | 2 | 2 |
| cabinet meeting | 0 | 2 | 3 |
| bcs examination | 1 | 1 | 0 |
| tax rate | 0 | 4 | 3 |
| income tax | 0 | 2 | 1 |
| high commission | 0 | 2 | 1 |
| commodity market | 2 | 2 | 0 |
| default loans | 2 | 2 | 0 |
| financial services | 1 | 1 | 1 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.
("tax rate" counts include the plural "tax rates", which Step 10's regex
matches; the singular occurs verbatim too.)

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. Fourteen collocation
windows were corrected from the real quotes (sentence-boundary and
tokenisation artefacts in the auto-draft, e.g. "the th cabinet meeting",
"the th bcs examination , nominating", "by the cabinet division today
(302" — a typo in the source text itself — "in reducing default loans .
provita", "banking and financial services , including" — replaced with
clean verbatim windows, nothing invented). Eight usage labels were
corrected (civil aviation authority and inspector general of police:
News reporting -> government reporting; concession agreement, default
loans, financial services: News reporting -> banking and economy
reporting; cabinet division: politics -> government reporting; bcs
examination: News reporting -> education reporting; high commission:
legal -> diplomacy reporting). Final: 14/14 enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 25 (11 old + 14 new);
  per-day fresh 27 / 25 / 14. Today's run burns 10, so a today-like
  tomorrow has about 15 recurring — below the comfortable line, so
  tomorrow will very likely need another top-up. The bank is now 256
  phrases against 391 used-before: most bank phrases have already been
  used at least once, so the pool depends on fresh mining, not on the
  bank's depth.
- The used-before count (391) includes 2 phrases from the 30 Nov 08:20
  fallback test run's vocab that the real 1 Dec edition did not use —
  the same semantics the engine itself uses, so the pool is, if
  anything, counted conservatively.
- Several hits are the same article carried over two/three days
  (speedy trial tribunal / cabinet division: the Cabinet ordinance
  story on 1/2 Dec; civil aviation authority / concession agreement:
  the third-terminal concession story on all three days; commodity
  market / default loans: one story each on 30 Nov/1 Dec). Kept because
  each is a core exam phrase or institution, not a story-specific name.
- "court martial" looked like a candidate in the tokenised mining pass
  ([0,2,2]) but FAILED Step 10 verification ([0,0,0] under the engine's
  own regex — the source text carries it hyphenated / with a zero-width
  character, so the engine would never match it). Dropped, not added.
- "anti-corruption commission" is already in the bank in hyphenated
  form. "ganges water" and "sharing treaty" are fragments of the Ganges
  Water Sharing Treaty, and the bank already holds "water sharing",
  which blocks the fuller "water sharing treaty". "sustainability
  report" is still one Trust Bank story carried over two days — left
  out again, as yesterday. "unity government" is one foreign story.
- Qualified alternates held for another day: speedy trial (overlaps
  speedy trial tribunal), development project, public funds, banking
  services, high commissioner, education ministry, foreign ministry,
  health minister (generic role title, held again).
- No user message needed: pool after adding is 25 recurring, above
  the under-10 alert threshold, and no phrase was applied gap-flagged.
