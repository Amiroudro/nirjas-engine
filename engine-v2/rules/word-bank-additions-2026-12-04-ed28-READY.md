# Edition 28 fix — READY, not applied — 2026-12-04

## Root cause (corrected)

The morning report said words "that can't be fully enriched get dropped".
That is not what happened. Enrichment does not drop words: `ministry` and
`application` are IN today's 15 with empty synonyms, and the gate's only
failure was counts. The real cause, from
`engine-v2/runs/2026-12-04/vocab-2026-12-04.json` stats:

- bank words matched in today's articles: **323**
- of those, already used in an earlier edition (dedupe): **308**
- fresh words left: **15** — exactly the shortfall (20 needed, 15 had)

This morning's top-up added 15 words; 14 of them are today's 15
(department, ministry, business, approval, association, application,
constitution, leadership, legal, joint, effective, central, receive,
develop) plus `seized`. The 15th top-up word, `culinary`, did not occur
in today's stories. So the fresh pool was consumed in one edition.
The fallback rebuild had the same problem (16 words, `mitigate` extra).

## The batch (draft only — live bank NOT touched)

- Bank draft: `rules/word-bank-additions-2026-12-04-ed28-DRAFT.json`
  (10 words: director, former, division, training, package, population,
  emergency, grant, quality, primary — each with checked Bangla meaning
  + one-line English definition, same format as the morning batch)
- Enrichment draft: `rules/enrichment-additions-2026-12-04-ed28.json`
  (hand-checked 2026-12-04: British IPA with syllable dots, natural
  Bangla phonetics, sense-correct synonyms re-queried from Free
  Dictionary API + Datamuse, wrong-sense synonyms dropped, clean
  verbatim collocation windows from today's kept stories)
- Gap-flagged, never invented: `population` — no synonym from either
  source (same treatment as `ministry` this morning).

## Verification (simulation, in-memory only)

`step10_vocab.build_vocab` run against today's collected items with the
augmented bank (372 + 10 = 382 words), both item sets:

- main items: **20 words, short_words False**, all 10 new words in the
  list, 20/20 cited from page stories
- fallback items: **20 words, short_words False**, 9 of the 10 new
  words in the list

A fresh re-run re-collects, so the item set will shift slightly — but
both of today's collections reach 20 with this batch, which is the
margin the morning batch lacked (it reached 15–16).

## To apply, if Rudro taps "fix and re-run"

1. Preserve this morning's backup first (the apply step writes
   `vocab_bank.json.bak-2026-12-04`, which would overwrite the
   morning top-up's backup of the 357-word bank):
   `cp rules/vocab_bank.json.bak-2026-12-04 rules/vocab_bank.json.bak-2026-12-04-morning`
   `cp rules/enrichment.json.bak-2026-12-04 rules/enrichment.json.bak-2026-12-04-morning`
2. `cd ~/workspace/nirjas-engine-next/engine-v2 && python3 tools/enrich_topup.py apply --kind words --bank-draft rules/word-bank-additions-2026-12-04-ed28-DRAFT.json --enrichment-draft rules/enrichment-additions-2026-12-04-ed28.json --report rules/word-bank-additions-2026-12-04-ed28-APPLY.md`
   (refuses if any word lacks an enrichment entry — none does; bank
   372 -> 382)
3. Re-run the engine per the daily cron body
   (`nirjas-run.py --date 2026-12-04 --auto-publish`, app editions dir
   as in the cron definition). It publishes only on 16/16; if the
   fresh collection fails a different check, it stops at the gate again
   and nothing goes live.
4. Then sync + verify the live index and build the pack, as usual.

## What this does NOT do

- Does not publish the 15-word edition as-is (option 1) and does not
  touch the v1 prompt path (option 3). Those stay Rudro's call.
- Does not change the dedupe rule (no word repeats across editions)
  and does not change the gate. The structural lesson stands: the
  fresh pool must stay comfortably above 20, or a single day's
  top-up gets consumed in one edition — tomorrow's 07:15 top-up
  should mine for the same recurring-pool standard as the morning
  batch did (fresh on at least 2 of the last 3 days).
