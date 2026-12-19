# Top-up apply — words — 2026-12-03

- Bank: 341 -> 356 (+15: administration, civil, local, major, national, potential, prevent, previous, professional, public, rule, special, private, general, treatment)
- Enrichment: +15 entries (administration, civil, local, major, national, potential, prevent, previous, professional, public, rule, special, private, general, treatment)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-03, enrichment.json.bak-2026-12-03
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 30 Nov, 1 and 2 Dec,
against the current bank (341 words) and the used-before list
(`load_previous_headwords("2026-12-03", runs_dir="runs")`, 760 words
already used):

| day | bank words matched | fresh (never used) |
|---|---|---|
| 30 Nov | 257 | 4 |
| 1 Dec | 276 | 2 |
| 2 Dec | 278 | 0 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **2** —
curriculum, hinder. Plus 2 once-only fresh (dissent, pension). 2 is
far below the comfortable ~20, and every day was already short of the
20 the gate needs, so a top-up was required. Yesterday's 15 new words
were all consumed by Edition 26 (2 Dec), along with rehabilitation,
prevalent, endure, plunge and scheme — which is why the pool fell back
to 2.

## Why these 15

Mined the same way the 25 Nov batch of 30 was mined: every one occurs
verbatim in a headline or fact quote, with a valid exact-form example
(Step 10 regex semantics with the assigned part of speech,
`_word_re` + `_find_example`), on **at least 2 of the last 3 days**.
None is in the bank, none was used in any earlier edition, none is a
story-specific name. All are standard BCS/Bank exam words. Counts below
are per-day items with a Step 10 match in headline + fact quotes.

| word | pos | diff | 30 Nov | 1 Dec | 2 Dec |
|---|---|---|---|---|---|
| administration | Noun | Intermediate | 2 | 2 | 1 |
| civil | Adjective | Intermediate | 3 | 5 | 5 |
| local | Adjective | Basic | 4 | 3 | 2 |
| major | Adjective | Basic | 2 | 5 | 8 |
| national | Adjective | Basic | 13 | 13 | 11 |
| potential | Adjective | Intermediate | 3 | 4 | 1 |
| prevent | Verb | Basic | 2 | 4 | 3 |
| previous | Adjective | Basic | 2 | 2 | 2 |
| professional | Adjective | Intermediate | 1 | 2 | 2 |
| public | Adjective | Basic | 12 | 11 | 8 |
| rule | Noun | Basic | 4 | 6 | 6 |
| special | Adjective | Basic | 9 | 13 | 11 |
| private | Adjective | Basic | 2 | 0 | 2 |
| general | Adjective | Basic | 7 | 11 | 7 |
| treatment | Noun | Intermediate | 3 | 3 | 1 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}), same
standard as Phase 0 / the 25 Nov batch. Nothing was invented — each
word was checked against a real example sentence from the newspaper
text before drafting. Confirmed end-to-end by running `build_vocab`
with the augmented bank: **19 fresh words on 30 Nov, 17 on 1 Dec, 15
on 2 Dec** (all from the new bank, all with valid examples). After
applying, the recurring fresh pool is **17** (15 new + curriculum,
hinder).

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. The auto-derived Bangla
phonetics were wrong for all 15 words and were corrected to natural
pronunciations matching the existing entries (অ্যাডমিনিস্ট্রেশন,
সিভিল, লোকাল, মেজর, ন্যাশনাল, পোটেনশিয়াল, প্রিভেন্ট, প্রিভিয়াস,
প্রফেশনাল, পাবলিক, রুল, স্পেশাল, প্রাইভেট, জেনারেল, ট্রিটমেন্ট);
IPAs normalised to the bank's British style (non-rhotic, syllable
dots, no parenthesised optionals). Wrong-sense synonyms from other
meanings were replaced with sense-correct ones from the same two
sources (Free Dictionary API meanings + Datamuse, re-queried):
administration 'organization' -> organisation, 'regulation' ->
governance; civil 'civilized; polite' -> civic; civilian (antonym
'sidereal' dropped, kept rude; uncivil); local 'stopper; topical' ->
community; homegrown; native (antonym 'express' dropped); major
antonyms 'underage; nonaged' -> minor; potential 'noumenon; spirit;
efficacious; influential; noumenal; spiritual' -> likely; possible;
prospective; latent; previous 'form' dropped; professional
'nonrecreational; professional person' dropped; public 'populace;
semipublic' -> state; rule 'dominate; dominion; find' -> convention;
decree; formula; pattern; private 'bit; private parts' ->
confidential; individual; treatment 'discourse; discussion' ->
handling (medical sense). Word family: dropped rare/junk forms
('civils; civilness', 'locales; localness', 'majores; majored;
majoring; majorly', 'nationalness', 'previousness', 'publics;
publicness', 'privates; privateness', 'generals; generaled;
generalness', 'specialness', verb forms on noun entry 'rule').
Collocations: cross-headline mashes and site-chrome fragments dropped
and punctuation artifacts trimmed to the clean verbatim core
(administration, civil, local, major, national, potential, prevent,
previous, professional, rule, special, general, treatment); nothing
added — every kept window is verbatim from the kept stories (verified
by substring check against the three days' items). Final: 15/15
enrichment entries, 0 gaps, every field filled.

File note: the word enrichment draft is
`rules/enrichment-additions-2026-12-03-words.json`, not the plain
`enrichment-additions-2026-12-03.json` — the phrase top-up already
used the plain name at 07:00 today (14 phrases), and overwriting it
would have destroyed its audit trail. The 07:00 backups were also
preserved first as `vocab_bank.json.bak-2026-12-03-phrases` and
`enrichment.json.bak-2026-12-03-phrases`; the `.bak-2026-12-03`
backups this apply wrote hold the pre-word (post-phrase) state.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. A quiet news day could still fall short of 20, even with a
  wider pool. In that case the new engine's own fallback will be
  attempted and the run will report plainly if no edition publishes.
- The recurring pool is 17 — below the comfortable ~20, though well
  above the under-10 alert line. Today's run burns those 17, so a
  today-like tomorrow has only the once-only leftovers (dissent,
  pension) plus whatever the new stories bring, and tomorrow morning
  will very likely need another top-up. The bank is now 356 words
  against 760 used-before: most bank words have already been used at
  least once, so the pool depends on fresh mining each morning, not
  on the bank's depth.
- Several hits are the same articles carried over two/three days
  (the 46th BCS gazette story, the Spain election story, the
  Eisenkot/potential-partners story). Same reasoning as 24 Nov–2 Dec:
  kept because each is a core exam word, not a story-specific name.
- Example quality varies — Step 10 takes the first hit's example, so
  some words can surface with title-flavoured examples: 'major' as
  'Major General', 'general' as 'general election' / 'Inspector
  General', 'special' as 'Special Branch' / 'Special Envoy',
  'civil' as 'Civil Aviation Authority'. Same class of wart as the
  25 Nov batch and existing bank words. The words themselves are
  correct and frequent; the examples are real newspaper text, just
  not always clean sentences.
- 'national', 'public', 'general' and 'special' were mined from the
  frequency scan of the recent kept stories, not from the
  tested-headword list in exam-vocabulary.json — they are standard
  BCS/Bank vocabulary (synonym/antonym staples) and verified in real
  news text on all 3 days, but that is the basis, stated plainly.
- 'account' was left out on purpose: its 30 Nov example is the verb
  use ('account for 11.6 percent'), and the noun sense is only in
  plural 'accounts' examples. 'issue' left out again: its 30 Nov
  example is 'issued' (verb), same as yesterday. 'test' left out:
  its hits are cricket 'Test' (proper-noun use). 'press' left out:
  counts inflated by 'Associated Press'. 'time' left out: too
  generic for a vocabulary item.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as the 1 Dec top-ups); its 20 words are treated as already
  used.
- No user message needed: pool after adding is 17 recurring, above
  the under-10 alert threshold, and no word was applied gap-flagged.

## Alternates that also qualified (for the next top-up)

All verified, not in bank, never used: business (5/13/11),
department (7/12/11), ministry (6/12/7), develop (0/1/2, 2-day),
equity (0/1/1, 2-day; attested only in the 'Equity Capital Markets
House' award name), account (1/3/5, noun sense only in plural
examples — see above). Two were left out on purpose: 'press' (verb
counts inflated by 'Associated Press' proper-noun hits) and 'issue'
(noun; its examples risk being 'issued' verb sentences) — same as
yesterday.
