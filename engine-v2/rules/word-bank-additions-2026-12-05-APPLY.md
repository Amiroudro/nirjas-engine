# Top-up apply — words — 2026-12-05

- Bank: 372 -> 387 (+15: expansion, assistance, process, majority, technical, independent, essential, supreme, obtain, commitment, consultation, contribution, coordination, recognition, stakeholder)
- Enrichment: +15 entries (assistance, commitment, consultation, contribution, coordination, essential, expansion, independent, majority, obtain, process, recognition, stakeholder, supreme, technical)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 4
  - commitment: no IPA from Free Dictionary API
  - consultation: no sense-correct synonyms from Free Dictionary API / Datamuse (discussion-meeting sense; both sources list only audience; interview; reference)
  - coordination: no synonyms from Free Dictionary API / Datamuse
  - stakeholder: no synonyms from Free Dictionary API / Datamuse
- Backups: vocab_bank.json.bak-2026-12-05, enrichment.json.bak-2026-12-05
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 2, 3 and 4 Dec,
against the current bank (372 words) and the used-before list
(`load_previous_headwords("2026-12-05", runs_dir="runs")`, 796 words
already used):

| day | bank words matched | fresh (never used) |
|---|---|---|
| 2 Dec | 295 | 1 |
| 3 Dec | 296 | 1 |
| 4 Dec | 296 | 1 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **1** —
salary only. 1 is far below the comfortable ~20, so a top-up was
required. Yesterday's 15 new words were all consumed by Edition 28
(4 Dec), which then failed at the gate — and the failed edition's
vocab file still counts its 15 words as used, so the pool fell back
to 1 overnight.

## Why these 15

Mined the same way the 25 Nov batch of 30 was mined: every one occurs
verbatim in a headline or fact quote, with a valid exact-form example
(Step 10 regex semantics with the assigned part of speech,
`_word_re` + `_find_example`, word-boundary exact form confirmed
separately), on **at least 2 of the last 3 days** — in fact all 15
occur on all 3 days, including 2 Dec, which is the real recurrence
signal (see Honest limits on the 3/4 Dec overlap). None is in the
bank, none was used in any earlier edition, none is in the pending
2026-12-04 ed28 fix batch (10 words, awaiting Rudro's tap — not
duplicated here), none is a story-specific name. All are standard
BCS/Bank exam words. Counts below are per-day items with a Step 10
match in headline + fact quotes.

| word | pos | diff | 2 Dec | 3 Dec | 4 Dec |
|---|---|---|---|---|---|
| expansion | Noun | Intermediate | 8 | 8 | 7 |
| assistance | Noun | Intermediate | 5 | 6 | 7 |
| process | Noun | Intermediate | 22 | 15 | 13 |
| majority | Noun | Intermediate | 5 | 10 | 9 |
| technical | Adjective | Intermediate | 11 | 14 | 14 |
| independent | Adjective | Intermediate | 11 | 9 | 9 |
| essential | Adjective | Intermediate | 6 | 15 | 14 |
| supreme | Adjective | Intermediate | 4 | 7 | 7 |
| obtain | Verb | Intermediate | 5 | 6 | 6 |
| commitment | Noun | Intermediate | 12 | 7 | 8 |
| consultation | Noun | Intermediate | 4 | 5 | 5 |
| contribution | Noun | Intermediate | 7 | 6 | 6 |
| coordination | Noun | Intermediate | 6 | 7 | 7 |
| recognition | Noun | Intermediate | 5 | 6 | 5 |
| stakeholder | Noun | Intermediate | 7 | 11 | 10 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}), same
standard as Phase 0 / the 25 Nov batch. Nothing was invented — each
word was checked against a real example sentence from the newspaper
text before drafting. Confirmed end-to-end by re-running the pool
check with the augmented bank: **16 fresh words on 2 Dec, 16 on
3 Dec, 16 on 4 Dec** (15 new + salary). After applying, the
recurring fresh pool is **16**.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. The auto-derived Bangla
phonetics were wrong for all 15 words and were corrected to natural
pronunciations matching the existing entries (এক্সপ্যানশন,
অ্যাসিসট্যান্স, প্রসেস, মেজরিটি, টেকনিক্যাল, ইনডিপেনডেন্ট,
এসেনশিয়াল, সুপ্রিম, অবটেইন, কনসালটেশন, কনট্রিবিউশন, কোঅর্ডিনেশন,
রেকগনিশন, স্টেকহোল্ডার; commitment has no phonetic — no IPA, see
gaps). IPAs normalised to the bank's British style (non-rhotic,
syllable dots, no parenthesised optionals). Wrong-sense synonyms from
other meanings were replaced with sense-correct ones from the same
two sources (Free Dictionary API meanings + Datamuse, re-queried):
expansion 'expanding upon' dropped; assistance 'assist; helping'
dropped, kept aid; help; process 'act; appendage; cognitive
operation; cognitive process; litigate; march' -> operation;
procedure; majority 'legal age' dropped; technical 'abstract;
commercial; theoretical' dropped, 'specialized' -> specialised;
independent 'selfstanding' dropped, kept autonomous; free;
supreme 'predominant; preponderant; regnant' -> dominant; sovereign;
superior; ultimate; obtain 'find; hold; incur; prevail' dropped,
kept get; receive; commitment 'charge; committal; consignment;
devoir' -> dedication; obligation; pledge; promise; undertaking
(from the API's own meaning-level list); consultation synonyms
dropped entirely (see gaps); recognition 'acknowledgment'
(duplicate) and 'preferment' dropped. Antonyms: majority 'nonage'
dropped; technical 'untechnical' dropped; independent 'indulgence;
pleasing; pampering; indulging' dropped; essential 'adjective;
procedural' dropped. Word family: dropped rare/junk forms
('assistances', 'processs', 'technicals; technicalness',
'independents', 'essentialness', 'supremes; supremeness',
'obtainment', 'coordinations', 'recognitions'). Collocations: the
three draft windows that are NOT verbatim substrings of the kept
stories were dropped (supreme's two cross-headline mashes, obtain's
'previously helped obtain of settlements', consultation's 'a nov
consultation , student'); the remaining windows were verified by
substring check against the three days' items, with cross-headline
mashes, list fragments and proper-name/byline fragments dropped and
punctuation artifacts trimmed to the clean verbatim core (expansion,
assistance, process, majority, technical, independent, essential,
supreme, commitment, consultation, contribution, coordination,
recognition, stakeholder); nothing added — every kept window is
verbatim from the kept stories.
Final: 15/15 enrichment entries, 4 gaps (below), every other field
filled.

## Gap-flagged words (fields empty WITH a recorded reason, never invented)

- **commitment** — IPA and Bangla phonetic empty. Free Dictionary API
  returns no phonetics for this word (re-queried 5 Dec; phonetics
  array empty). Synonyms, word family and collocations are all filled.
- **consultation** — synonyms empty. Neither source lists a
  sense-correct synonym for the discussion-meeting sense (Free
  Dictionary API: none; Datamuse: only audience; interview;
  reference — all wrong for this sense), so the list was dropped
  rather than kept. IPA, phonetic, word family and collocations are
  all filled.
- **coordination** — synonyms empty. Free Dictionary API lists none;
  Datamuse returns none (re-queried 5 Dec). IPA, phonetic, antonym,
  word family and collocations are all filled.
- **stakeholder** — synonyms empty. Free Dictionary API lists none;
  Datamuse returns none (re-queried 5 Dec). IPA, phonetic, word
  family and collocations are all filled.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. The recurring pool is 16 — below the comfortable ~20,
  though above the under-10 alert line. Today's run burns those 16
  if it uses them, so a today-like tomorrow has only the once-only
  leftovers (culinary) plus whatever the new stories bring, and
  tomorrow morning will very likely need another top-up. The bank is
  now 387 words against 796 used-before: most bank words have
  already been used at least once, so the pool depends on fresh
  mining each morning, not on the bank's depth.
- The 3 Dec and 4 Dec items files share 94 of ~100 headlines — the
  same articles carried over. Recurrence across that pair alone
  would be weak evidence, so all 15 were required to occur on 2 Dec
  as well (all do, on all 3 days). Same reasoning as 24 Nov–4 Dec:
  kept because each is a core exam word, not a story-specific name.
- The pending ed28 fix batch (director, former, division, training,
  package, population, emergency, grant, quality, primary) is still
  unapplied, awaiting Rudro's tap. If he approves it, the pool grows
  by up to 10 more. This batch deliberately does not duplicate it.
- None of the 15 is a TESTED headword in the PYQ analysis
  (exam-vocabulary.json) — same basis as yesterday's batch: standard
  BCS/Bank vocabulary (synonym/antonym staples) verified in real
  news text on 3 of 3 days, but that is the basis, stated plainly.
- The 08:00 run still needs 20 fresh words; 16 recurring plus
  whatever today's new stories bring may or may not reach 20. If it
  falls short, the new engine's own fallback will be attempted and
  the run will report plainly if no edition publishes.
- Backup chain: the 07:00 phrase run's backups were copied to
  `-phrases` names BEFORE this apply (lesson from 4 Dec), so the
  pre-phrase state is preserved; the plain `-2026-12-05` backups now
  hold the pre-word (post-phrase) state. The word enrichment draft
  is `rules/enrichment-additions-2026-12-05-words.json` — the plain
  name belongs to the phrase run, as yesterday.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as the 1–4 Dec top-ups); its 20 words are treated as
  already used.
- User message needed: 4 words applied gap-flagged (commitment —
  no IPA/phonetic; consultation, coordination, stakeholder — no
  synonyms; see above). Pool after adding is 16 recurring, above
  the under-10 alert threshold.

## Alternates that also qualified (for the next top-up)

All verified, not in bank, never used, valid exact-form examples on
all 3 days (2, 3, 4 Dec): community (11/16/17), information
(17/11/12), production (6/8/6), officer (14/16/16), role (17/8/8),
social (12/14/15), various (16/8/7), military (4/5/5), protect
(15/15/16), include (37/38/38), allow (11/14/14), appointment
(4/8/7), announcement (6/2/2), approach (5/7/7), awareness (6/5/5),
complaint (7/4/4), complex (4/3/3), conduct (4/4/4), consideration
(3/2/2), control (4/10/11), declaration (2/2/2), dialogue (2/1/1),
diplomatic (5/6/5), environment (9/8/7), expertise (3/3/2),
fundamental (3/2/2), importance (10/10/10), independence (3/9/8),
instability (1/1/1), insurance (2/2/1), intervention (5/3/3),
judicial (2/4/4), judiciary (2/2/2), migration (1/4/4), momentum
(5/2/2), performance (4/7/6), permanent (4/2/4), position (9/8/7),
pressure (8/7/6), prominent (3/2/2), promotion (5/4/3), protest
(7/8/7), publication (2/3/3), punishment (1/1/1), reconstruction
(2/1/1), refusal (1/1/1), request (5/8/7), reserve (6/9/8), respond
(6/3/3), review (5/4/4), separate (6/6/6), separation (2/1/1),
setback (2/2/2), severe (3/2/2), uncertainty (2/1/1), vocational
(1/2/2), writ (5/3/3), achievement (3/8/7), accordance (4/1/1),
visit (9/11/12). Left out on purpose: hold, petition
(substring-trap risk — first examples can be 'household',
'stakeholders', 'competition'); file, sign (first examples can be
the 'File Photo' caption / the noun use); become (first example is
the inflected 'becoming' — needs an exact-form re-check). Salary is
already in the bank and is the 16th recurring pool member.
