# Top-up apply — words — 2026-12-08

- Bank: 470 -> 500 (+30: proposal, institute, creative, practical, corporate, disability, industrial, resolve, ambassador, facility, welfare, chamber, equity, protection, strategic, campaign, competitive, dialogue, setback, cancellation, confederation, customs, evade, inclusion, presence, prospective, regulatory, statistics, structural, suspicious)
- Enrichment: +30 entries (proposal, institute, creative, practical, corporate, disability, industrial, resolve, ambassador, facility, welfare, chamber, equity, protection, strategic, campaign, competitive, dialogue, setback, cancellation, confederation, customs, evade, inclusion, presence, prospective, regulatory, statistics, structural, suspicious)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 4
  - corporate: no sense-correct synonyms from Free Dictionary API / Datamuse (both sources list only the 'of a body' senses: bodied; corporal; corporeal; embodied; incarnate)
  - cancellation: no synonyms from Free Dictionary API / Datamuse
  - customs: no sense-correct synonyms from Free Dictionary API / Datamuse (sources list only the tax senses: custom; customs duty; impost)
  - statistics: no synonyms from Free Dictionary API / Datamuse
- Backups: vocab_bank.json.bak-2026-12-08, enrichment.json.bak-2026-12-08
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Backfill notes (Phase 1, 2026-12-08)

Why these 30: the per-day fresh pools (Step 10 matching over each
day's saved items, vs that day's used-before list) already cleared
20/10 before this top-up (100/84/67/55 words, 71/52/38/30 phrases),
but the four backfilled editions must not repeat a word across each
other. A sequential-allocation simulation (days in order, each day's
top-20/top-10 consumed) showed a shortfall under the worst-case
model where every failed draft counts as used forever: 6 Dec short
9 words, 7 Dec short 18 words + 5 phrases. These 30 words (12 on
both 6+7 Dec, 18 on 7 Dec only) + 8 phrases close that shortfall
with margin. Mined from the 4-7 Dec saved stories, verified with
Step 10 regex semantics + exact-form examples; `equity` is a PYQ
tested headword. Dropped after verification: `circumstance` (only
ever plural, no exact-form example), `solidarity` (only the event
title "Solidarity for Peace 2026"), `chancellor` (only inside
"Vice-Chancellor"), `principal`/`network` (only the "Principal
Network Meet" event name), `lack` (noun/verb use split across days),
`range` (6 Dec use is the "Chandpai Range Office" name).
Enrichment hand-check: all 30 auto-draft Bangla phonetics corrected
to natural pronunciation; IPAs normalised to British style; 19
synonym sets hand-corrected (wrong-sense/verb-sense forms dropped);
junk word-family forms dropped; all 104 collocation windows verified
verbatim against the 4-7 Dec story texts (11 fixed: curly-apostrophe
mismatches, one wrong figure, two mashed windows). `structural` IPA
hand-supplied (API gave none). Gap-flagged, never invented: 4 —
corporate, cancellation, customs, statistics (no sense-correct
synonyms from either source).
Final check: per-day fresh after applying — 132/111/96/95 words,
84/63/47/43 phrases; sequential allocation reaches 20/10 every day
under BOTH models (realistic: failed drafts replaced as days
backfill; worst-case: all failed drafts count as used).
