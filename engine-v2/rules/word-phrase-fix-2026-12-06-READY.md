# Edition 30 fix — READY, not applied — 2026-12-06

## What happened this morning (08:00 run, exit 1 — stopped at the human gate)

- Main path (v2): collected 1,392 (keep 57 / maybe 252 / reject 976); page
  15; 15 words / 9 phrases / 5 revision (target 20/10/5); 69 raw MCQs.
  FAILED AT CONVERT: "only 9 phrases -- need 10 (Step 10 target 20/10/5);
  phrase bank exhausted, convert stopped before building MCQs". No
  app-format, no gate review for the main path. Its content gate also
  failed with 3 failures (a016 forecast-as-fact: "Consultant appointed
  2 years after Tk8,556cr Chattogram-Cox's Bazar highway dev project
  approval" — "2 years" is a forecast in the source; a042 number:
  fact_line_1 "suffering illness some time passed way (১ ডিসেম্বর ২০২৬)
  (০১)।" — number 1 not in the article body; a1294 number: headline
  "Global buyers offer 5-point plan to boost exports" — number 5 not in
  the article body).
- Fallback path (nirjas-fallback, v1 collector): collected 1,478; page
  15; 15 words / 10 phrases / 5 revision. Convert self-checks 22/24,
  failing: counts (words 15/20) and learning-module v2 shape (CA09
  mcq_practice[3] correct answer '২২৯' does not trace to the story).
  Convert exited 1, so no export and no gate review. Its content gate
  also failed with 1 failure (a1412 forecast-as-fact: "ADB to lend
  $100mn for high-value crops" — $100mn is a planned facility in the
  source, the same ADB story as yesterday). MCQ letters 6/6/6/7,
  longest-correct 6/25.
- NOT published. No PDF/XLSX (both paths stopped before export),
  nothing synced, live index unchanged: 33 editions, latest 2026-12-03,
  correct_consecutive 9. Third straight gate failure (4, 5, 6 Dec);
  the app still shows Edition 27.

## Root cause: both banks' fresh pools are exhausted

- Words: bank 402 (this morning's top-up applied the prestaged 15:
  social, information, role, include, control, officer, various,
  independence, request, position, community, protect, allow, awareness,
  diplomatic). Today's builds used 14–15 of them; the fresh pool is 0
  again — every bank word in recent stories has been used in an earlier
  edition or a failed draft.
- Phrases: bank 301 (this morning's top-up added 15). Today's main
  build matched only 9 fresh phrases (83 matched, 74 already used);
  the fallback reached 10. The phrase pool is 9–10 against a 10 target.

## The fix (staged only — live bank NOT touched: still 402 words / 301 phrases)

### Batch 1 — words (already ready since 4 Dec)

- Bank draft: `rules/word-bank-additions-2026-12-04-ed28-DRAFT.json`
  (10 words: director, former, division, training, package, population,
  emergency, grant, quality, primary — checked Bangla + English
  definition, same format as the morning batch)
- Enrichment draft: `rules/enrichment-additions-2026-12-04-ed28.json`
  (all 10 words, hand-checked 2026-12-04; `population` gap-flagged: no
  synonym from either source, recorded not invented)

### Batch 2 — phrases (mined today, 2026-12-06)

- Bank draft: `rules/phrase-bank-additions-2026-12-06-rerun-DRAFT.json`
  (15 phrases: police station, primary school, primary healthcare,
  professional development, white house, equal opportunities, air force,
  atomic bomb, development projects, healthcare services, nuclear
  weapons, labour unrest, press secretary, world record, charge framing)
- Enrichment draft: `rules/enrichment-additions-2026-12-06-rerun.json`
  (all 15 phrases, hand-checked 2026-12-06; collocations are verbatim
  windows from recent kept stories; 0 gap-flagged)
- Method: `tools/mine_phrase_candidates.py` over the kept-story text
  (headlines + fact quotes) of 4, 5 and 6 Dec, same standard as the
  morning top-up — occurs verbatim in a single headline or fact quote
  on at least 2 of the last 3 days; standard BCS/Bank exam phrases
  only; not in the bank; not used in any earlier edition; fragments of
  longer bank phrases and mostly-capitalised names excluded. Full
  candidate list: `tools/phrase_candidates_2026-12-06.txt`.
- One swap during hand-check: `executive officer` was dropped — every
  occurrence in the last 3 days is "chief executive officer", so the
  standalone administrative sense is not evidenced; replaced by
  `equal opportunities` (recurs 5+6 Dec, verbatim collocations checked).

## Verification (simulation, in-memory only — live bank untouched)

`tools/simulate_rerun_vocab.py`: Step 10 matching with the augmented
bank (412 words, 316 phrases) against TODAY's collected items, both
item sets, with each set's page ids:

- main items: **20/20 words, 10/10 phrases, 5/5 revision** (short False)
- fallback items: **20/20 words, 10/10 phrases, 5/5 revision** (short False)

New-batch words used in both sets: director, former, division,
training, quality, primary, grant. New-batch phrases used: main 8
(police station, air force, white house, healthcare services, primary
healthcare, press secretary, professional development, development
projects), fallback 5 (white house, primary healthcare, police station,
primary school, professional development).

## To apply, if Rudro taps "apply both batches and re-run"

1. Preserve this morning's backups first (the apply steps would
   overwrite them):
   `cd ~/workspace/nirjas-engine-next/engine-v2/rules && cp vocab_bank.json.bak-2026-12-06 vocab_bank.json.bak-2026-12-06-morning && cp enrichment.json.bak-2026-12-06 enrichment.json.bak-2026-12-06-morning && cp vocab_bank.json.bak-2026-12-06-phrases vocab_bank.json.bak-2026-12-06-phrases-morning && cp enrichment.json.bak-2026-12-06-phrases enrichment.json.bak-2026-12-06-phrases-morning`
2. Apply the word batch:
   `cd ~/workspace/nirjas-engine-next/engine-v2 && python3 tools/enrich_topup.py apply --kind words --bank-draft rules/word-bank-additions-2026-12-04-ed28-DRAFT.json --enrichment-draft rules/enrichment-additions-2026-12-04-ed28.json --report rules/word-bank-additions-2026-12-04-ed28-APPLY.md`
   (bank 402 -> 412)
3. Apply the phrase batch:
   `python3 tools/enrich_topup.py apply --kind phrases --bank-draft rules/phrase-bank-additions-2026-12-06-rerun-DRAFT.json --enrichment-draft rules/enrichment-additions-2026-12-06-rerun.json --report rules/phrase-bank-additions-2026-12-06-rerun-APPLY.md`
   (bank 301 -> 316)
4. Re-run the engine per the daily cron body
   (`nirjas-run.py --date 2026-12-06 --auto-publish`, app editions dir
   as in the cron definition). It publishes only on 16/16; if the
   fresh collection fails a different check, it stops at the gate again
   and nothing goes live.
5. Then sync + verify the live index and build the pack, as usual.

## What this does NOT do

- Does not guarantee a publish. A re-run re-collects, so the item set
  will shift: the simulation is against today's collections. The
  content-gate failures are story-dependent — the ADB forecast flag (and
  the a016/a042/a1294 flags) may come back, and new ones may appear.
  The gate still decides; nothing publishes unless it passes 16/16.
- Does not fix the fallback's learning-module failure (CA09 '২২৯'
  untraced) — that is a converter/gate issue, separate from the banks.
- Does not change the dedupe rule or the gate. The structural lesson
  stands: the fresh pools must stay comfortably above 20 words / 10
  phrases, or a single day's top-up gets consumed in one edition — and
  words used in failed drafts count as used, so a failed day burns the
  pool twice over.
