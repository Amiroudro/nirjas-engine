# Top-up apply — words — 2026-12-07

- Bank: 402 -> 417 (+15: production, military, announcement, environment, expertise, instability, separate, visit, appointment, momentum, uncertainty, achievement, declaration, importance, writ)
- Enrichment: +15 entries (achievement, announcement, appointment, declaration, environment, expertise, importance, instability, military, momentum, production, separate, uncertainty, visit, writ)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 4
  - importance: no sense-correct synonyms from Free Dictionary API / Datamuse (both sources list only 'grandness')
  - instability: no IPA from Free Dictionary API (Bangla phonetic also empty — derived from IPA)
  - production: no sense-correct synonyms from Free Dictionary API / Datamuse (both sources list only 'product')
  - writ: no sense-correct synonyms from Free Dictionary API / Datamuse (API lists verb senses of 'writ' as the past of 'write' and 'claim form'; Datamuse lists only 'judicial writ')
- Backups: vocab_bank.json.bak-2026-12-07, enrichment.json.bak-2026-12-07
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.
## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 4, 5 and 6 Dec,
against the current bank (402 words) and the used-before list
(`load_previous_headwords("2026-12-07", runs_dir="runs")`, 828 words
already used):

| day | kept items | bank words matched | fresh (never used) |
|---|---|---|---|
| 4 Dec | 100 | 357 | 0 |
| 5 Dec | 60 | 308 | 0 |
| 6 Dec | 57 | 296 | 0 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **0**.
Same pattern as 5→6 Dec: the 6 Dec builds (main 15 words + fallback
15 words) consumed all 15 words added on 6 Dec and both builds failed
at the gate, so the pool fell back to 0 overnight. A top-up was
required.

## Why these 15

Mined the same way the 29 Nov batch of 30 was mined: every one occurs
verbatim in a headline or fact quote, with a valid exact-form example
(Step 10 regex semantics with the assigned part of speech,
`_word_re` + `_find_example`, word-boundary exact form confirmed
separately), on **at least 2 of the last 3 days** — 8 on all 3 days, 4
on the 4+6 Dec pair (only 1 headline is shared between 4 and 6 Dec,
so that pair is the strongest recurrence signal), 3 on 4+5 Dec in two
distinct stories each. None is in the bank, none was used in any
earlier edition, none is in the pending 2026-12-04 ed28 fix batch
(10 words, awaiting Rudro's tap — not duplicated here), none is a
story-specific name. All are standard BCS/Bank exam words. Counts
below are per-day items with a Step 10 match in headline + fact quotes.

| word | pos | diff | 4 Dec | 5 Dec | 6 Dec |
|---|---|---|---|---|---|
| production | Noun | Intermediate | 3 | 1 | 2 |
| military | Adjective | Intermediate | 4 | 1 | 1 |
| announcement | Noun | Intermediate | 1 | 1 | 1 |
| environment | Noun | Intermediate | 2 | 2 | 3 |
| expertise | Noun | Intermediate | 1 | 1 | 1 |
| instability | Noun | Intermediate | 1 | 1 | 1 |
| separate | Adjective | Intermediate | 1 | 1 | 1 |
| visit | Verb | Basic | 3 | 3 | 3 |
| appointment | Noun | Intermediate | 2 | 0 | 1 |
| momentum | Noun | Intermediate | 2 | 0 | 1 |
| uncertainty | Noun | Intermediate | 1 | 0 | 1 |
| achievement | Noun | Intermediate | 1 | 0 | 1 |
| declaration | Noun | Intermediate | 2 | 2 | 0 |
| importance | Noun | Intermediate | 4 | 2 | 0 |
| writ | Noun | Intermediate | 3 | 2 | 0 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}), same
standard as Phase 0 / the 25 Nov batch. Nothing was invented — each
word was checked against a real example sentence from the newspaper
text before drafting. Confirmed end-to-end by re-running the pool
check with the augmented bank: **15 fresh words on 4 Dec, 13 on
5 Dec, 13 on 6 Dec** (all 15 new). After applying, the recurring
fresh pool is **15**.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. Every auto-derived
Bangla phonetic was wrong and was corrected to natural pronunciation
(প্রোডাকশন, মিলিটারি, অ্যানাউন্সমেন্ট, এনভায়রনমেন্ট, এক্সপারটিজ,
সেপারেট, ভিজিট, অ্যাপয়েন্টমেন্ট, মোমেন্টাম, আনসারটেনটি,
অ্যাচিভমেন্ট, ডিক্লারেশন, ইমপর্ট্যান্স, রিট; instability has no
phonetic — no IPA, see gaps). IPAs normalised to the bank's British
style (non-rhotic, syllable dots, no parenthesised optionals).
Wrong-sense synonyms dropped (production 'product'; military 'armed
forces; combatant; expeditionary; noncombatant' — kept martial;
soldierly; warlike; announcement 'publication'; appointment 'command;
direction; equipment; establishment; order' — kept designation;
assignment; achievement 'trophy'; declaration 'notice'; separate's
verb synonyms 'split up; tear apart; partition; split; break down;
come apart' — kept apart; writ's verb senses; uncertainty's rare
'dubiety; dubiousness; uncertainness' — kept doubt; doubtfulness;
incertitude). Antonyms: military 'unmilitary' dropped; separate
'unite; unify' (verbs) dropped — kept joint; instability 'balance;
stableness' dropped — kept stability. Word family: dropped junk forms
('expertises; expertising; expertised', 'visites', 'writes; writing',
'importances'; 'militaries' replaced with the adverb militarily).
Collocations: cross-sentence mashes, proper-name tails, stray
fragments and punctuation artifacts trimmed to the clean verbatim
core (military's 'narrows former military chief gadi', announcement's
'an nsa announcement that leading', all three of environment's draft
windows, expertise's cross-sentence 'importance of expertise and
highlighting', momentum's doubled-'the' window, uncertainty's 'or
face uncertainty the government', achievement's 'celebrate learner
achievement a highlight / pearson principal', writ's cross-sentence
windows); every kept collocation was verified as a verbatim substring
of the 4/5/6 Dec story texts — 0 non-verbatim (41 windows checked).
Environment's IPA corrected: the Free Dictionary API returns only the
suffix '/-mɪnt/' for this word (re-queried 7 Dec); the standard
British IPA /ɪnˈvaɪ.rən.mənt/ was used instead of leaving a broken
value — same hand-correction practice as the officer IPA fix on 5 Dec.
Final: 15/15 enrichment entries, 4 gaps (below), every other field
filled.

## Gap-flagged words (fields empty WITH a recorded reason, never invented)

- **production** — synonyms empty. Neither source lists a
  sense-correct synonym (Free Dictionary API: none; Datamuse: only
  'product'). IPA, phonetic, word family and collocations are all
  filled.
- **instability** — IPA and Bangla phonetic empty. Free Dictionary API
  returns no phonetics for this word (re-queried 7 Dec; phonetics
  array empty); the phonetic is derived from the IPA, so it is empty
  too. Synonyms, antonym, word family and collocations are all filled.
- **importance** — synonyms empty. Neither source lists a
  sense-correct synonym (Free Dictionary API: none; Datamuse: only
  'grandness'). IPA, phonetic, antonym, word family and collocations
  are all filled.
- **writ** — synonyms empty. Neither source lists a sense-correct
  synonym for the court-order sense (Free Dictionary API: verb senses
  of 'writ' as the past of 'write', plus 'claim form'; Datamuse: only
  'judicial writ'). IPA, phonetic, word family and collocations are
  all filled.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. The recurring pool is 15 — below the comfortable ~20,
  though above the under-10 alert line. The 08:00 run still needs 20
  fresh words; 15 recurring plus whatever today's new stories bring
  may or may not reach 20. If it falls short, the new engine's own
  fallback will be attempted and the run will report plainly if no
  edition publishes.
- The 4 Dec and 5 Dec items files share 39 headlines; 5 and 6 Dec
  share 17; 4 and 6 Dec share only 1. Eight of the 15 occur on all 3
  days and four more on the 4+6 Dec pair, so the recurrence signal
  does not rest on the carried-over pair alone. The three 4+5-only
  words (declaration, importance, writ) each occur in two distinct
  stories across the two days.
- The pending ed28 fix batch (director, former, division, training,
  package, population, emergency, grant, quality, primary) is still
  unapplied, awaiting Rudro's tap. If he approves it, the pool grows
  by up to 10 more. This batch deliberately does not duplicate it.
- None of the 15 is a TESTED headword in the PYQ analysis
  (exam-vocabulary.json) — same basis as the 5/6 Dec batches:
  standard BCS/Bank vocabulary verified in real news text on at
  least 2 of 3 days, but that is the basis, stated plainly. A
  tested-set scan for 4/5/6 Dec found only apology, vital, soft,
  musk and time qualifying; musk is a name, soft occurs only as
  'soft opening', time is too generic — apology and vital are listed
  as alternates below.
- Backup chain: the 07:00 phrase run's backups were copied to
  `-phrases` names BEFORE this apply (lesson from 4 Dec), so the
  pre-phrase state is preserved; the plain `-2026-12-07` backups now
  hold the pre-word (post-phrase) state. The word enrichment draft
  is `rules/enrichment-additions-2026-12-07-words.json` — the plain
  name belongs to the phrase run.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as the 1–6 Dec top-ups); its 20 words are treated as
  already used.
- User message needed: 4 words applied gap-flagged (production,
  importance, writ — no synonyms; instability — no IPA/phonetic;
  see above). Pool after adding is 15 recurring, above the
  under-10 alert threshold.

## Alternates that also qualified (for the next top-up)

All verified, not in bank, never used, valid exact-form examples on
at least 2 of the last 3 days (4, 5, 6 Dec), headline+quote item
counts in brackets: performance (Noun) [2,1,0], review (Verb)
[2,1,0], vital (Adjective, TESTED headword) [1,1,0], consideration
(Noun) [1,1,0], apology (Noun, TESTED headword) [2,1,0] — one story
carried over (Chile runners), reserve (Verb) [5,1,0] — one event
(Delimitation Bill), promotion (Noun) [2,1,0] — 4 Dec occurrence is
the proper name Export Promotion Bureau, publication (Noun) [2,0,1]
— 6 Dec occurrence is a department name, permanent (Adjective)
[1,2,0] — same FIFA story carried over, migration (Noun) [2,2,0] —
same article carried over, fundamental (Adjective) [1,1,0] — same
sentence carried over, conduct [1,1,0] — same sentence carried over;
left out on purpose (substring-trap risk: misconduct / conducting),
vocational (Adjective) [1,1,0] — same sentence carried over,
punishment (Noun) [1,1,0] — same sentence carried over. Left out on
purpose: insurance (body only — sponsor list), approach, complaint,
complex, dialogue, intervention, judicial, judiciary, pressure,
prominent, protest, separation, setback, severe (1 day in
headline+quotes), soft (only 'soft opening', one article carried
over), time (too generic), musk (a name).
