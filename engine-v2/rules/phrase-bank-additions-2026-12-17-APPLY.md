# Top-up apply — phrases — 2026-12-17

- Bank: 389 -> 404 (+15: home minister, political party, director general, child marriage, growth forecast, financial statements, capital adequacy ratio, block market, corporate governance, digital banking, remittance governance, waste collection, revenue share, overall inflation, corruption case)
- Enrichment: +15 entries (home minister, political party, director general, child marriage, growth forecast, financial statements, capital adequacy ratio, block market, corporate governance, digital banking, remittance governance, waste collection, revenue share, overall inflation, corruption case)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-17, enrichment.json.bak-2026-12-17
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of the last 3 run days
(9, 10 and 16 Dec — 11–15 Dec was the hold gap, no editions), against
the current bank and the used-before list
(`load_previous_headwords("2026-12-17", runs_dir=...)`, 522 phrases
already used):

| day | fresh (never used, in that day's kept stories) |
|---|---|
| 9 Dec | 16 |
| 10 Dec | 14 |
| 16 Dec | 7 |

Recurring fresh pool (fresh on at least 2 of the last 3 run days):
**10** — well below the comfortable line of ~20. A top-up of 15 was
needed; after applying, the recurring fresh pool is **25**.

## Why these 15

Mined with the established method
(tools/mine_phrase_candidates_2026-12-17.py, adapted from the 10 Dec
miner; each phrase re-verified against headline/fact-quote text):
each occurs verbatim in a single headline or fact quote on at least
2 of 9/10/16 Dec (home minister, director general and financial
statements span the hold gap onto 16 Dec). None is in the bank, none
was used in any earlier edition. All are standard BCS/Bank exam
phrases. Enrichment collocations were hand-checked and trimmed to
clean phrases from the verbatim windows; usage labels set by domain.
Gap-flagged: 0.

## Honest limits

Most of the 15 recur on 9+10 Dec partly because the same article was
carried across both days (e.g. block market, capital adequacy ratio,
child marriage) — the same basis as earlier batches, kept because
each is a core exam phrase, not a story-specific name. Rejected on
purpose: proper names (BRAC Bank, MTB Foundation), verb phrases
(action against, release issued), vague fragments (last year, six
months), story-specific items (third terminal, mpox case). The pool
counts are a proxy: today's 08:00 run selects from today's kept
stories, so a comfortable pool does not guarantee 10 phrases — the
run itself still has to pass its gate.
