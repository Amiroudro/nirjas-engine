# Top-up apply — words — 2026-12-16

- Bank: 513 -> 528 (+15: collaboration, convention, equivalent, expatriate, incentive, metropolitan, personnel, custody, ecosystem, incorporate, infectious, maintenance, maritime, mechanism, resolution)
- Enrichment: +15 entries (collaboration, convention, equivalent, expatriate, incentive, metropolitan, personnel, custody, ecosystem, incorporate, infectious, maintenance, maritime, mechanism, resolution)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 4
  - metropolitan: no synonyms from Free Dictionary API / Datamuse
  - personnel: no usable IPA from Free Dictionary API (returned /-el/); bangla phonetic left empty with it
  - ecosystem: no synonyms from Free Dictionary API / Datamuse
  - infectious: no IPA from Free Dictionary API
- Backups: vocab_bank.json.bak-2026-12-16, enrichment.json.bak-2026-12-16
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Last 3 run days are 8/9/10 Dec (11–15 Dec hold gap, no editions).
Step 10 matching (tools/pool_check_words_2026-12-16.py) against bank
513 and used-before 848: fresh per day 9 / 9 / 7; recurring fresh
pool (>=2 of 3 days) **9** — well under the ~20 comfortable line.
Of those 9, only `attested` is gate-KEEP; the other 8 (consistent,
contain, elderly, import, package, temporary, uniform, vital) are
gate-DEMOTE and build_vocab will not pick them, so the truly usable
recurring pool was 1. After applying: recurring fresh **24**
(verified by re-running the pool check; fresh per day 23/24/21),
of which 16 are usable headwords (attested + the 15 new, all
ungated but passing the top1500 / family-root guards).

## Why these 15

Mined with tools/mine_word_candidates_2026-12-16.py: each occurs
verbatim in a headline or fact quote on at least 2 of 8/9/10 Dec
(counts of kept items, 8/9/10 Dec: collaboration 2/4/2, convention
3/3/2, equivalent 3/2/1, expatriate 3/2/0, incentive 3/1/1,
metropolitan 2/3/0, personnel 0/1/4, custody 2/2/0, ecosystem
1/1/2, incorporate 2/2/0, infectious 1/2/1, maintenance 0/2/2,
maritime 0/2/2, mechanism 2/1/1, resolution 2/1/1). None was in
the bank, none used in any earlier edition, none in top1500 or
top3000, no family root in top3000. Standard BCS/Bank exam words,
base forms, checked Bangla meaning + one-line definition each.
Enrichment hand-checked: Bangla phonetics cleaned, collocations
trimmed to clean verbatim phrases, wrong-sense synonyms dropped
(e.g. collaboration "quislingism").

## Honest limits

Several words recur partly because the same article was carried
across days (remittance-governance story: incentive, ecosystem;
judges' salary: equivalent; third terminal: maintenance) — kept
because each is a core exam word. Gap-flagged 4, fields left empty
with reasons, never invented: metropolitan + ecosystem (no
synonyms from Free Dictionary API / Datamuse), infectious (no IPA;
Bangla phonetic empty with it), personnel (API IPA was the broken
"/-el/", so IPA + phonetic left empty). Today's 08:00 run still
depends on today's news actually using these words; if it cannot
reach the word floor, the engine's own fallback will be attempted
and the run will report plainly if no edition publishes.
