# Top-up apply — phrases — 2026-12-02

- Bank: 227 -> 242 (+15: far right, deputy commissioner, capital restructuring, msme financing, executive committee, family welfare, parliamentary election, land management, inclusive banking, computer science, written examination, member of parliament, city corporation, essential commodities, vice-chairman)
- Enrichment: +15 entries (far right, deputy commissioner, capital restructuring, msme financing, executive committee, family welfare, parliamentary election, land management, inclusive banking, computer science, written examination, member of parliament, city corporation, essential commodities, vice-chairman)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-02, enrichment.json.bak-2026-12-02
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 29, 30 Nov and 1 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-02", runs_dir=...)`, 381 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 29 Nov | 96 | 12 |
| 30 Nov | 87 | 11 |
| 1 Dec | 97 | 6 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **11** —
8 of yesterday's new 15 still unused (civil service, classified loan,
data security, digital privacy, general secretary, letter of credit,
loan recovery, trade deal) + 3 old (breast cancer, social welfare,
courtesy call). The 1 Dec edition burned 7 of yesterday's 15, which is
why the pool fell from 18 to 11 overnight. Note: this morning's window
uses the REAL 1 Dec items (Edition 25, the new engine's first live
run), not the 30 Nov fallback test run yesterday's counts relied on.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days (counts
below are per-day occurrences in headline + fact quotes only, Step 10
regex semantics, plural tolerated). None is in the bank, none was used
in any earlier edition, none is a story-specific name — all are
standard BCS/Bank exam phrases. Each was checked against a real
example sentence from the newspaper text before drafting.

| phrase | 29 Nov | 30 Nov | 1 Dec |
|---|---|---|---|
| far right | 0 | 2 | 6 |
| deputy commissioner | 4 | 4 | 1 |
| capital restructuring | 4 | 4 | 0 |
| msme financing | 0 | 4 | 4 |
| executive committee | 2 | 3 | 2 |
| family welfare | 1 | 3 | 3 |
| parliamentary election | 3 | 1 | 2 |
| land management | 3 | 3 | 0 |
| inclusive banking | 0 | 3 | 3 |
| computer science | 2 | 2 | 1 |
| written examination | 1 | 1 | 2 |
| member of parliament | 1 | 1 | 1 |
| city corporation | 1 | 2 | 1 |
| essential commodities | 0 | 2 | 2 |
| vice-chairman | 0 | 2 | 2 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. Eleven collocation windows
were corrected from the real quotes (sentence-boundary and tokenisation
artefacts in the auto-draft, e.g. "with the far right . spaniards",
"the th executive committee election 2026", "disability- inclusive
banking", "trade in essential commodities 'he was" — replaced with
clean verbatim windows, nothing invented). Six usage labels were
corrected (far right: News reporting -> News; politics reporting;
deputy commissioner: legal -> government reporting; capital
restructuring and msme financing: News reporting -> banking and
economy reporting; family welfare: News reporting -> health reporting;
land management: News reporting -> government reporting). Final: 15/15
enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 26 (11 old + 15 new);
  per-day fresh 22 / 26 / 19. Today's run burns 10, so a today-like
  tomorrow has about 16 recurring — above the comfortable line, but the
  pool still depends on fresh mining each morning, and tomorrow will
  very likely need another top-up. The bank is now 242 phrases against
  381 used-before: most bank phrases have already been used at least
  once, so the pool depends on fresh mining, not on the bank's depth.
- The used-before count (381) includes 2 phrases from the 30 Nov 08:20
  fallback test run's vocab that the real 1 Dec edition did not use —
  the same semantics the engine itself uses, so the pool is, if
  anything, counted conservatively.
- Several hits are the same article carried over two/three days
  (capital restructuring / land management: the BSEC and land-automation
  stories on 29/30 Nov; msme financing / inclusive banking: one
  workshop and one training story). Kept because each is a core exam
  phrase, not a story-specific name.
- "anti-corruption commission" looked like a candidate in the tokenised
  mining pass but is NOT new: the bank already holds it in hyphenated
  form. "vice chairman" only occurs hyphenated ("Vice-Chairman"), so
  the hyphenated "vice-chairman" was added instead. "machine learning"
  no longer qualifies (1/0/0 with the real 1 Dec items; it was 1/0/1
  on the fallback). Left out: "sustainability report" and "summit
  power" (single-story carry-over / company name), "third terminal"
  (story-specific), "health minister" (generic role title, held as an
  alternate).
- Qualified alternates held for another day: bcs examination (0/1/1),
  special tribunal (1/1/0), education reform (1/1/0), hsc examination
  (1/1/0), admission test (1/1/0), government employee (1/1/0),
  written-off loan (1/1/0), health minister (0/3/4).
- No user message needed: pool after adding is 26 recurring, above
  the under-10 alert threshold, and no phrase was applied gap-flagged.
