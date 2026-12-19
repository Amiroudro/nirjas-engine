# Pre-staged word batch for 6 Dec — READY, not applied

Prepared 2026-12-05 afternoon by Trisha (research run). Live bank untouched:
still 387 words. Nothing here has been applied; the 07:15 top-up cron and the
08:00 run will proceed as usual unless Rudro taps apply.

## Why this batch exists

Forecast for the 6 Dec run, run this afternoon with the engine's own matching
(`step10_vocab.build_vocab` semantics, headline + fact quotes + body, over the
kept stories of 3, 4 and 5 Dec, against the current bank and the used-before
list for 2026-12-06, which includes the failed Edition 28 and 29 drafts):

- Current bank: 387 words, only 16 never used — and NONE of those 16 occurs
  in the kept stories of 3, 4 or 5 Dec. Recurring fresh pool without this
  batch: **0**.
- With this batch applied (bank 387 -> 402): recurring fresh pool **15 on
  each of 3, 4 and 5 Dec** — all 15 words recur on all 3 days, verified
  end-to-end by re-running the pool check with the augmented bank.

Files:
- `rules/word-bank-additions-2026-12-06-PRESTAGED.json` — 15 words, bank format
- `rules/enrichment-additions-2026-12-06-PRESTAGED.json` — 15 enrichment entries
- this note

## The 15 words

social, information, role, include, control, officer, various, independence,
request, position, community, protect, allow, awareness, diplomatic.

All are from the verified alternates list in the 5 Dec top-up report
(`word-bank-additions-2026-12-05-APPLY.md`, "Alternates that also qualified"):
not in the bank, never used in any edition, valid exact-form example
(Step 10 regex with the assigned part of speech) on 3, 4 and 5 Dec. Counts in
Dec 5 kept stories (headline + fact quotes): social 9, information 8, role 7,
include 7, control 7, officer 6, various 6, independence 6, request 6,
position 5, community 4, protect 4, allow 4, awareness 4, diplomatic 4.
No overlap with the pending 10-word fix batch (director, former, division,
training, package, population, emergency, grant, quality, primary), which is
still unapplied and awaiting Rudro's tap. `conduct` was deliberately left out
— its examples are mostly the substring trap "misconduct" / inflected
"conducting".

## Enrichment hand-check (done 2026-12-05)

Drafted with `tools/enrich_topup.py draft` from the 3/4/5 Dec kept stories,
then hand-checked the same way as the 5 Dec batch. Every auto-derived Bangla
phonetic was wrong and was corrected to natural pronunciation (সোশ্যাল,
ইনফরমেশন, রোল, ইনক্লুড, কন্ট্রোল, অফিসার, ভেরিয়াস, ইনডিপেনডেন্স, রিকোয়েস্ট,
পজিশন, কমিউনিটি, প্রটেক্ট, অ্যালাউ, অ্যাওয়ারনেস, ডিপ্লোম্যাটিক). IPAs
normalised to the bank's British style (non-rhotic, syllable dots, no
parenthesised optionals; officer corrected from American /ˈɑfɪsɚ/ to
/ˈɒf.ɪ.sə/). Wrong-sense synonyms dropped (social 'herding; ethnic', control
'widget; besteer; bewield; puppeteer', information 'entropy', request
'prayer; beseech', community 'profession; community of interests', allow
'allot; assign; bestow', various 'motley', diplomatic 'smooth; suave').
Junk word-family forms dropped ('socials; socialness', 'informations',
'roling', 'controled; controling; controlment', 'officered; officering',
'variousness', 'independences', 'awarenesses', 'diplomatics'). Collocations
trimmed to the clean verbatim core (trailing fragments, cross-headline
mashes, proper-name tails and a zero-width character removed); every kept
collocation was verified as a verbatim substring of the 3/4/5 Dec story
texts — 0 non-verbatim.

Gap-flagged (fields empty WITH a recorded reason, never invented): 3
- officer — synonyms empty. Noun sense (a person in authority); both sources
  list only verb senses (conduct; direct; manage).
- position — synonyms empty. Both sources list only 'stead; stell'.
- protect — synonyms empty. Both sources list only 'bergh; beshield'.

## Honest limits

- 15 is still below the 20 the run needs. This batch takes the pool from 0
  to 15; the 6 Dec run still needs ~5 more from tomorrow's new stories, from
  the pending 10-word batch if Rudro applies it (pool would be 25), or from
  tomorrow's 07:15 top-up mining further alternates (33 more verified
  alternates remain beyond these 15, and 48 of the 60 recur on 5 Dec).
- Recurrence is not guaranteed: tomorrow's stories are collected at 08:00.
  These 15 recurred on 3, 4 and 5 Dec, which is the strongest signal the
  top-up standard has, but it is a signal, not a promise.
- If the 07:15 top-up mines the same words tomorrow, this batch is redundant
  — that is fine, it is insurance against the morning mining coming up thin
  or failing, and the apply tool dedupes by headword.
- Applying is one command (the same tool the morning top-up uses):
  `python3 tools/enrich_topup.py apply --kind words --bank-draft
  rules/word-bank-additions-2026-12-06-PRESTAGED.json --enrichment-draft
  rules/enrichment-additions-2026-12-06-PRESTAGED.json --report
  rules/word-bank-additions-2026-12-06-APPLY.md` — it backs up both files
  first and refuses unless every new word has an enrichment entry.
