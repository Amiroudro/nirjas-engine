# Top-up apply — phrases — 2026-12-18

- Bank: 520 -> 535 (+15: islamic banks, imported goods, textbook distribution, technical assistance, authorised dealer, law minister, acting president, charge sheet, climate resilience, enforced disappearances, extrajudicial killings, financial institutions, financial literacy, intellectual property, revenue shortfall)
- Enrichment: +15 entries (islamic banks, imported goods, textbook distribution, technical assistance, authorised dealer, law minister, acting president, charge sheet, climate resilience, enforced disappearances, extrajudicial killings, financial institutions, financial literacy, intellectual property, revenue shortfall)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-18, enrichment.json.bak-2026-12-18
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of the last 3 run days
(10, 16 and 17 Dec — 11–15 Dec was the hold gap, no editions), against
the current bank and the used-before list
(`load_previous_headwords("2026-12-18", runs_dir=...)`, 584 phrases
already used):

| day | fresh (never used, in that day's kept stories) |
|---|---|
| 10 Dec | 33 |
| 16 Dec | 25 |
| 17 Dec | 19 |

Recurring fresh pool (fresh on at least 2 of the last 3 run days):
**13** — below the comfortable line of ~20. A top-up of 15 was
needed; after applying, the recurring fresh pool is **28**
(10 Dec 37, 16 Dec 40, 17 Dec 34 fresh).

## Why these 15

Mined with the established method
(tools/mine_phrase_candidates_2026-12-18.py, adapted from the 17 Dec
miner; each phrase re-verified against headline/fact-quote text):
each occurs verbatim in a single headline or fact quote on at least
2 of 10/16/17 Dec (financial institutions on all 3). None was in the
bank, none was used in any earlier edition. All are standard
BCS/Bank exam phrases. Enrichment collocations were hand-checked and
trimmed to clean phrases from the verbatim windows; usage labels set
by domain. Gap-flagged: 0.

## Honest limits

Most of the 15 recur on 16+17 Dec partly because the same article was
carried across both days (e.g. islamic banks, imported goods,
authorised dealer) — the same basis as earlier batches, kept because
each is a core exam phrase, not a story-specific name. Rejected on
purpose: proper names (Boeing aircraft, BRAC Bank/University, MTB
Foundation), verb phrases (sign deal, release issued), vague fragments
(year earlier, around students), story-specific items (third terminal).
The pool counts are a proxy: today's 08:00 run selects from today's
kept stories, so a comfortable pool does not guarantee 10 phrases —
the run itself still has to pass its gate.
