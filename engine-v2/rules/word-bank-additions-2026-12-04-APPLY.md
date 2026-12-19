# Top-up apply — words — 2026-12-04

- Bank: 357 -> 372 (+15: department, ministry, business, approval, association, application, constitution, leadership, culinary, legal, joint, effective, central, receive, develop)
- Enrichment: +15 entries (department, ministry, business, approval, association, application, constitution, leadership, culinary, legal, joint, effective, central, receive, develop)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 2
  - ministry: no synonyms from Free Dictionary API / Datamuse
  - application: no sense-correct synonyms from Free Dictionary API / Datamuse (request sense; both sources list only the computing sense: app; program; software)
- Backups: vocab_bank.json.bak-2026-12-04, enrichment.json.bak-2026-12-04
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 1, 2 and 3 Dec,
against the current bank (357 words) and the used-before list
(`load_previous_headwords("2026-12-04", runs_dir="runs")`, 780 words
already used):

| day | bank words matched | fresh (never used) |
|---|---|---|
| 1 Dec | 293 | 0 |
| 2 Dec | 296 | 0 |
| 3 Dec | 314 | 2 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **0** —
salary and seized were once-only on 3 Dec. 0 is far below the
comfortable ~20, and every day was already short of the 20 the gate
needs, so a top-up was required. Yesterday's 15 new words plus
"seized" were all consumed by Edition 28 (3 Dec), which is why the
pool fell back to 0.

## Why these 15

Mined the same way the 25 Nov batch of 30 was mined: every one occurs
verbatim in a headline or fact quote, with a valid exact-form example
(Step 10 regex semantics with the assigned part of speech,
`_word_re` + `_find_example`), on **at least 2 of the last 3 days**.
None is in the bank, none was used in any earlier edition, none is a
story-specific name. All are standard BCS/Bank exam words. Counts below
are per-day items with a Step 10 match in headline + fact quotes.

| word | pos | diff | 1 Dec | 2 Dec | 3 Dec |
|---|---|---|---|---|---|
| department | Noun | Intermediate | 12 | 11 | 12 |
| ministry | Noun | Intermediate | 12 | 7 | 12 |
| business | Noun | Basic | 13 | 11 | 5 |
| approval | Noun | Intermediate | 5 | 5 | 9 |
| association | Noun | Intermediate | 5 | 6 | 7 |
| application | Noun | Intermediate | 7 | 9 | 3 |
| constitution | Noun | Intermediate | 2 | 4 | 4 |
| leadership | Noun | Intermediate | 5 | 4 | 1 |
| culinary | Adjective | Intermediate | 1 | 1 | 0 |
| legal | Adjective | Basic | 5 | 7 | 3 |
| joint | Adjective | Basic | 5 | 8 | 6 |
| effective | Adjective | Intermediate | 6 | 4 | 4 |
| central | Adjective | Basic | 2 | 3 | 5 |
| receive | Verb | Basic | 9 | 11 | 9 |
| develop | Verb | Basic | 1 | 2 | 5 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}), same
standard as Phase 0 / the 25 Nov batch. Nothing was invented — each
word was checked against a real example sentence from the newspaper
text before drafting. Confirmed end-to-end by re-running the pool
check with the augmented bank: **15 fresh words on 1 Dec, 15 on
2 Dec, 16 on 3 Dec** (15 new + salary on 3 Dec). After applying, the
recurring fresh pool is **15**.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. The auto-derived Bangla
phonetics were wrong for all 15 words and were corrected to natural
pronunciations matching the existing entries (ডিপার্টমেন্ট, মিনিস্ট্রি,
বিজনেস, অ্যাপ্রুভাল, অ্যাসোসিয়েশন, অ্যাপ্লিকেশন, কনস্টিটিউশন,
লিডারশিপ, কুলিনারি, লিগ্যাল, জয়েন্ট, ইফেক্টিভ, সেন্ট্রাল, রিসিভ,
ডেভেলপ); IPAs normalised to the bank's British style (non-rhotic,
syllable dots, no parenthesised optionals). Wrong-sense synonyms from
other meanings were replaced with sense-correct ones from the same two
sources (Free Dictionary API meanings + Datamuse, re-queried):
department 'province; specialty' -> section; ministry; business
'byplay; clientele' -> business concern; business enterprise;
commercial enterprise; application 'app; program; software'
(computing sense) -> dropped, no request-sense synonym exists (see
gap below); constitution 'configuration; form' -> fundamental law;
organic law; leadership 'leaders' -> leading (the activity sense);
culinary 'magiric; magiristic; magirological' -> cooking; legal
'eligible; ineligible' dropped, 'bucerotidae; family bucerotidae'
antonyms dropped, kept illegal; joint 'hinge; pivot' -> combined;
concerted; cooperative; mutual; shared; effective 'uneffective'
dropped; receive 'encounter; experience; find; incur' -> get; have;
obtain, 'say farewell' antonym dropped; develop 'acquire; arise;
break; civilize; educate' -> evolve; grow; modernise. Word family:
dropped rare/junk forms ('leaderships', 'legals; legalness',
'joints; jointed; jointing; jointness', 'effectives', 'centrals;
centrales; centralness'). Collocations: cross-headline mashes and
site-chrome fragments dropped and punctuation artifacts trimmed to
the clean verbatim core (department, ministry, approval,
application, constitution, leadership, legal, joint, central);
nothing added — every kept window is verbatim from the kept stories
(verified by substring check against the three days' items).
Final: 15/15 enrichment entries, 2 gaps (below), every other field
filled.

## Gap-flagged words (fields empty WITH a recorded reason, never invented)

- **ministry** — synonyms empty. Neither the Free Dictionary API nor
  Datamuse lists a synonym for "ministry" (re-queried 4 Dec); the
  obvious near-synonym "department" is not returned by either source,
  so it was not added. IPA, phonetic, word family and collocations
  are all filled.
- **application** — synonyms empty. Both sources list only the
  computing sense for this word (app; program; software); no
  sense-correct synonym exists for the bank's "formal written
  request" sense, so the wrong-sense list was dropped rather than
  kept. IPA, phonetic, word family and collocations are all filled.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. A quiet news day could still fall short of 20, even with a
  wider pool. In that case the new engine's own fallback will be
  attempted and the run will report plainly if no edition publishes.
- The recurring pool is 15 — below the comfortable ~20, though above
  the under-10 alert line. Today's run burns those 15, so a
  today-like tomorrow has only the once-only leftovers (salary,
  seized) plus whatever the new stories bring, and tomorrow morning
  will very likely need another top-up. The bank is now 372 words
  against 780 used-before: most bank words have already been used at
  least once, so the pool depends on fresh mining each morning, not
  on the bank's depth.
- Several hits are the same articles carried over two/three days
  (the Pitha Utsob story behind culinary, the India delimitation
  story behind constitution/population, the Spain election story).
  Same reasoning as 24 Nov–3 Dec: kept because each is a core exam
  word, not a story-specific name.
- Example quality varies — Step 10 takes the first hit's example, so
  some words can surface with title-flavoured or inflected examples:
  'receive'/'develop'/'sign'-class verbs mostly show past forms
  ('received', 'developed'); 'protect'/'allow' first examples can be
  the noun forms ('protection', 'allowances'); 'independent' first
  examples are the adverb ('independently'). Same class of wart as
  the 25 Nov batch and existing bank words. The words themselves are
  correct and frequent; the examples are real newspaper text, just
  not always clean sentences.
- Step 10's `_find_example` matches the headword as a substring, so
  a headword that sits inside a longer word can surface a wrong
  example: 'petition' was dropped (first examples were 'competition',
  not a petition), 'hold' was dropped ('household', 'stakeholders'),
  'corporate' was dropped ('incorporated' + a breadcrumb example),
  'centre' was dropped (its examples are a footer address). These
  four qualified on counts but were left out on purpose; the
  substring-trap itself is a pipeline wart, not fixed here (no gate
  or code changes in a top-up).
- 'culinary' is the one TESTED headword in this batch (PYQ analysis,
  exam-vocabulary.json); the other 14 were mined from the frequency
  scan of the recent kept stories, not from the tested-headword list
  — they are standard BCS/Bank vocabulary (synonym/antonym staples)
  and verified in real news text on at least 2 of 3 days, but that is
  the basis, stated plainly.
- 'salary' was left out on purpose: it matched only on 3 Dec
  (once-only, 3 items), so it does not meet the 2-day rule; it stays
  an alternate for tomorrow.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as the 1–3 Dec top-ups); its 20 words are treated as
  already used.
- File note: the word enrichment draft is
  `rules/enrichment-additions-2026-12-04-words.json`, not the plain
  `enrichment-additions-2026-12-04.json` — the phrase top-up already
  used the plain name at 07:00 today, and overwriting it would have
  destroyed its audit trail. Backup-chain gap, owned: unlike
  yesterday, the 07:00 phrase backups were NOT preserved first under
  `-phrases` names, so this apply overwrote
  `vocab_bank.json.bak-2026-12-04` and
  `enrichment.json.bak-2026-12-04` — both now hold the pre-word
  (post-phrase) state, and the phrase run's pre-phrase backups are
  gone. Nothing is unrecoverable: the phrase additions are fully
  recorded in `phrase-bank-additions-2026-12-04-DRAFT.json`, and the
  pre-phrase state (357 words, 256 phrases) can be rebuilt from it.
  Tomorrow's top-up should copy the 07:00 backups to `-phrases`
  names before applying, as 3 Dec did.
- User message needed: 2 words applied gap-flagged (ministry,
  application — synonyms missing, see above). Pool after adding is
  15 recurring, above the under-10 alert threshold.

## Alternates that also qualified (for the next top-up)

All verified, not in bank, never used, valid exact-form examples on
at least 2 of 3 days: population (1/3/7), expansion (2/4/5),
community (4/6/6), assistance (3/4/3), information (3/6/4), quality
(4/2/6), production (3/5/4), process (6/6/2), training (4/4/7),
officer (5/8/5), role (4/7/3), majority (6/3/4), technical (2/7/4),
independent (4/5/3), essential (5/2/4), social (3/2/5), supreme
(2/3/5), various (2/4/4), military (4/3/4), sign (12/13/7 — verb;
3 Dec first example is the noun use "a sign of"), file (9/14/9 —
verb; 3 Dec first example is the "File Photo" caption), include
(12/13/16 — 3 Dec inflected-only), allow (5/3/5), become (2/4/8),
protect (1/2/5), visit (5/4/5). Left out on purpose: petition,
hold, corporate, centre (substring-trap / chrome examples — see
Honest limits). Salary (once-only, 3 Dec) also remains an alternate.
