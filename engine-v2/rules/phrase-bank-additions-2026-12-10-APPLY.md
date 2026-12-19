# Top-up apply — phrases — 2026-12-10

- Bank: 374 -> 389 (+15: agricultural production, basic salary, customs duties, customs officials, duty evasion, employment opportunities, ganges treaty, green growth, humanitarian law, jet fuel, minority government, preference shares, presidential election, private investment, waste management)
- Enrichment: +15 entries (agricultural production, basic salary, customs duties, customs officials, duty evasion, employment opportunities, ganges treaty, green growth, humanitarian law, jet fuel, minority government, preference shares, presidential election, private investment, waste management)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-10, enrichment.json.bak-2026-12-10
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.
## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 7, 8 and 9 Dec, against
the current bank and the used-before list
(`load_previous_headwords("2026-12-10", runs_dir=...)`, 502 phrases
already used):

| day | fresh (never used, in that day's kept stories) |
|---|---|
| 7 Dec | 22 |
| 8 Dec | 18 |
| 9 Dec | 17 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **19** —
one short of the comfortable line of ~20. A top-up of 15 was needed;
after applying, the recurring fresh pool is **34**.

## Why these 15

Mined with the established method (tools/mine_phrase_candidates_2026-12-10.py,
adapted from the 8 Dec miner; verified with the verify-candidates script):
each occurs verbatim in a single headline or fact quote on at least 2 of
7/8/9 Dec. None is in the bank, none was used in any earlier edition.
All are standard BCS/Bank exam phrases. Enrichment collocations were
hand-checked and trimmed to clean phrases from the verbatim windows;
usage labels set by domain. Gap-flagged: 0.

## Honest limits

Several of the 15 recur partly because the same article was carried
across two days (e.g. jet fuel, basic salary, humanitarian law) — the
same basis as the 7 Dec batch, kept because each is a core exam phrase,
not a story-specific name. Rejected on purpose: proper names (BRAC Bank,
NRB Bank), verb phrases (action against, release issued), vague
fragments (last year, next year, six months), story-specific items
(steel pipes, sucker fish, soybean oil). The pool counts are a proxy:
today's 08:00 run selects from today's kept stories, so a comfortable
pool does not guarantee 10 phrases — the run itself still has to pass
its gate.
