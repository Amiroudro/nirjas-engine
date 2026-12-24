# Top-up apply — phrases — 2026-12-24

- Bank: 595 -> 610 (+15: medical admission, bank credit, bonded warehouse, banking reform, chief executive, commercial banks, corporate sector, cybersecurity risks, fatality rate, financial year, implementation rate, judicial independence, jute products, remittance receipts, tax burden)
- Enrichment: +15 entries (medical admission, bank credit, bonded warehouse, banking reform, chief executive, commercial banks, corporate sector, cybersecurity risks, fatality rate, financial year, implementation rate, judicial independence, jute products, remittance receipts, tax burden)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-24, enrichment.json.bak-2026-12-24
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of the last 3 run days
(21, 22 and 23 Dec), against the current bank and the used-before list
(`load_previous_headwords("2026-12-24", runs_dir=...)`, 660 phrases
already used):

| day | fresh (never used, in that day's kept stories) |
|---|---|
| 21 Dec | 18 |
| 22 Dec | 14 |
| 23 Dec | 8 |

Recurring fresh pool (fresh on at least 2 of the last 3 run days):
**13** — below the comfortable line of ~20. A top-up of 15 was
needed; after applying, the recurring fresh pool is **28**
(21 Dec 28, 22 Dec 29, 23 Dec 19 fresh).

## Why these 15

Mined with the established method
(tools/mine_phrase_candidates_2026-12-24.py, adapted from the 22 Dec
miner; each phrase re-verified against headline/fact-quote text):
each occurs verbatim in a single headline or fact quote on at least
2 of 21/22/23 Dec (medical admission, bank credit, chief executive,
commercial banks, corporate sector and jute products on all 3).
None was in the bank, none was used in any earlier edition. All are
standard BCS/Bank exam phrases, picked for syllabus/exam relevance
with an authentic story context and a real collocation. Enrichment
collocations were hand-checked and trimmed to clean phrases from the
verbatim windows; usage labels set by domain. Gap-flagged: 0.

## Honest limits

Several of the 15 recur partly because the same article was carried
across days (e.g. bonded warehouse, banking reform, tax burden) —
the same basis as earlier batches, kept because each is a core exam
phrase, not a story-specific name. Rejected on purpose: proper names
and event labels (activities-banned Awami League, BRAC University),
verb phrases (toll rises), vague fragments (points along, past
years), site-chrome/address junk (agnes crossing lake, limited kazi
nazrul). The pool counts are a proxy: today's 08:00 run selects from
today's kept stories, so a comfortable pool does not guarantee 10
phrases — the run itself still has to pass its gate.
