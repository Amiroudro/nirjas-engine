# Top-up apply — words — 2026-12-17

- Bank: 528 -> 543 (+15: aviation, terminal, conservation, gazette, hostage, machinery, migration, optimism, terrorism, tolerance, venture, acquisition, concession, disrupt, violation)
- Enrichment: +15 entries (aviation, terminal, conservation, gazette, hostage, machinery, migration, optimism, terrorism, tolerance, venture, acquisition, concession, disrupt, violation)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 8
  - terminal: no usable synonyms from Free Dictionary API / Datamuse (returned synonyms were for a different sense and were dropped in hand-check)
  - gazette: no synonyms from Free Dictionary API / Datamuse
  - hostage: no usable synonyms from Free Dictionary API / Datamuse (returned synonyms were for a different sense and were dropped in hand-check)
  - machinery: no synonyms from Free Dictionary API / Datamuse
  - migration: no synonyms from Free Dictionary API / Datamuse
  - optimism: no synonyms from Free Dictionary API / Datamuse
  - terrorism: no synonyms from Free Dictionary API / Datamuse
  - venture: no usable synonyms from Free Dictionary API / Datamuse (returned synonyms were for a different sense and were dropped in hand-check)
- Backups: vocab_bank.json.bak-2026-12-17, enrichment.json.bak-2026-12-17
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.
## Why a top-up today

Last 3 run days are 9/10/16 Dec (11–15 Dec hold gap, no editions).
Step 10 matching (tools/pool_check_words_2026-12-17.py) against bank
528 and used-before 845: fresh per day 18 / 16 / 11; recurring fresh
pool (>=2 of 3 days) **18** — under the ~20 comfortable line, and of
those 18 only 5 are usable headwords (attested gate-KEEP plus
equivalent, incentive, incorporate, infectious ungated); the other 13
(consistent, contain, critical, elderly, extraordinary, immediate,
import, impose, narrow, package, temporary, uniform, vital) are
gate-DEMOTE and build_vocab will not pick them, so the truly usable
recurring pool was 5. After applying: recurring fresh **33**
(verified by re-running the pool check; fresh per day 33/31/26),
of which 20 are usable headwords (the 5 above + the 15 new, all
ungated but passing the top1500 / top3000 / family-root guards).

## Why these 15

Mined with tools/mine_word_candidates_2026-12-17.py: each occurs
verbatim in a headline or fact quote on at least 2 of 9/10/16 Dec
(counts of kept items, 9/10/16 Dec: aviation 1/3/5, terminal 2/4/1,
conservation 1/1/1, gazette 1/1/1, hostage 1/1/1, machinery 1/1/1,
migration 1/1/1, optimism 1/1/1, terrorism 1/1/1, tolerance 1/1/1,
venture 1/1/1, acquisition 0/1/2, concession 0/1/1, disrupt 0/1/1,
violation 1/0/2) — all 15 also occur on 16 Dec, the most recent run
day. None was in the bank, none used in any earlier edition, none in
top1500 or top3000, no family root in top1500/top3000. Standard
BCS/Bank exam words, base forms, checked Bangla meaning + one-line
definition each. Enrichment hand-checked: Bangla phonetics cleaned,
collocations trimmed to clean verbatim phrases, wrong-sense synonyms
dropped (e.g. terminal "endly/endsome", venture "accident/chance",
hostage "surety").

## Honest limits

Several words recur partly because the same article was carried
across 9+10 Dec (third terminal: aviation, terminal, concession;
Reko Diq attack: hostage, terrorism, tolerance; joint venture
complaint: venture) — kept because each is a core exam word and each
also occurs in a different 16 Dec story. Gap-flagged 8, synonyms left
empty with reasons, never invented: gazette, machinery, migration,
optimism, terrorism (no synonyms from Free Dictionary API /
Datamuse), terminal, hostage, venture (returned synonyms were for a
different sense and were dropped in hand-check). Today's 08:00 run
still depends on today's news actually using these words; if it
cannot reach the word floor, the engine's own fallback will be
attempted and the run will report plainly if no edition publishes.
