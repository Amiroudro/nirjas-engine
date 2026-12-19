# Top-up apply — words — 2026-12-01

- Bank: 311 -> 326 (+15: plan, chief, initiative, commission, election, leader, intelligence, discussion, attend, address, strengthen, publish, international, final, artificial)
- Enrichment: +15 entries (plan, chief, initiative, commission, election, leader, intelligence, discussion, attend, address, strengthen, publish, international, final, artificial)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-01, enrichment.json.bak-2026-12-01
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 29, 30 Nov and 1 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-01", runs_dir=...)`, 717 words
already used):

| day | bank words matched | fresh (never used) |
|---|---|---|
| 29 Nov | 233 | 10 |
| 30 Nov | 227 | 13 |
| 1 Dec | 214 | 8 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **12** —
average, curriculum, dissent, draft, fail, fee, human, justice,
pension, scheme, trial, unemployment. Plus 2 once-only fresh
(deter, hinder). 12 is below the comfortable ~20, and every day was
already short of the 20 the gate needs, so a top-up was required.
Note on day 3: runs/2026-12-01 has no main items file — the 08:00 run
has not happened yet; the 1 Dec items used here are from
runs/2026-12-01-fallback/items-2026-12-01.json, the 30 Nov 08:20 test
run (injected collector failure) that collected 1,583 real articles
and built 15 page items. Same kept-story text, different provenance —
flagged here so the 08:00 run's own collection is the real test.
(Same caveat as this morning's phrase top-up.)

## Why these 15

Mined the same way the 25 Nov batch of 30 was mined: every one occurs
in real newspaper text (headline + fact quotes, Step 10 regex
semantics with the assigned part of speech) on **all 3 of the last
3 days**, with a valid exact-form example sentence (Step 10's own
rule). None is in the bank, none was used in any earlier edition, none
is a story-specific name. All are standard BCS/Bank exam words.
Counts below are per-day items with a Step 10 match in headline +
fact quotes, verified with the assigned pos (`_word_re` + `_find_example`).

| word | pos | diff | 29 Nov | 30 Nov | 1 Dec |
|---|---|---|---|---|---|
| plan | Noun | Basic | 7 | 9 | 5 |
| chief | Noun | Intermediate | 7 | 16 | 6 |
| initiative | Noun | Intermediate | 8 | 12 | 2 |
| commission | Noun | Intermediate | 5 | 8 | 6 |
| election | Noun | Basic | 10 | 8 | 4 |
| leader | Noun | Basic | 4 | 9 | 9 |
| intelligence | Noun | Intermediate | 3 | 4 | 7 |
| discussion | Noun | Intermediate | 4 | 5 | 3 |
| attend | Verb | Basic | 7 | 14 | 7 |
| address | Verb | Intermediate | 3 | 8 | 2 |
| strengthen | Verb | Intermediate | 5 | 6 | 2 |
| publish | Verb | Basic | 4 | 4 | 2 |
| international | Adjective | Basic | 9 | 11 | 6 |
| final | Adjective | Basic | 6 | 6 | 2 |
| artificial | Adjective | Intermediate | 2 | 3 | 7 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}), same
standard as Phase 0 / the 25 Nov batch. Nothing was invented — each
word was checked against a real example sentence from the newspaper
text before drafting. Confirmed end-to-end by running `build_vocab`
with the augmented bank: **20/20 fresh words on all three days**
(29 Nov: 20, 30 Nov: 20, 1 Dec: 20), all 15 new words picked on every
day. After applying, the recurring fresh pool is **20** (15 new + 5
old: average, fail, human, justice, unemployment).

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. The auto-derived Bangla
phonetics were wrong for several words (leader -> 'loid', plan ->
'polaan') and were corrected to natural pronunciations matching the
311 existing entries (লিডার, প্ল্যান, চিফ, ইনিশিয়েটিভ, কমিশন,
ইলেকশন, ইন্টেলিজেন্স, ডিসকাশন, অ্যাটেন্ড, অ্যাড্রেস, স্ট্রেংদেন,
পাবলিশ, ইন্টারন্যাশনাল, ফাইনাল, আর্টিফিশিয়াল); IPAs normalised to
the bank's British style (non-rhotic, syllable dots, no parenthesised
optionals). Wrong-sense synonyms from other meanings were replaced
with sense-correct ones from the same two sources (Free Dictionary
API meanings + Datamuse): plan 'floor plan' -> design; programme;
project; election 'chosenness' -> vote; ballot; poll; artificial
'artificious' -> man-made; fake; imitation; final 'dernier; endly'
-> last; closing; concluding; attend 'pay attention' sense -> go to;
be present; chief 'gaffer; honcho' -> boss; head; initiative
'direct initiative' -> enterprise; first step; leader 'conductor'
-> chief; head; guide; discussion 'treatment; word' -> discourse;
give-and-take; debate; address noun-sense list -> speak to; lecture;
strengthen 'tone; tone up' -> fortify; beef up; international
trimmed to adjective senses. Collocations: cross-headline mashes and
site-chrome fragments dropped, bracket/punctuation artifacts trimmed
to the clean verbatim core (plan, chief, initiative, commission,
election, intelligence, discussion, address, final, artificial);
nothing added — every kept window is verbatim from the kept stories.
Word family: dropped 'internationales' (French) and 'finales'
(plural of 'finale', a different word). Final: 15/15 enrichment
entries, 0 gaps, every field filled.

File note: the word enrichment draft is
`rules/enrichment-additions-2026-12-01-words.json`, not the plain
`enrichment-additions-2026-12-01.json` — the phrase top-up already
used the plain name at 07:00 today (15 phrases), and overwriting it
would have destroyed its audit trail. The 07:00 backups were also
preserved first as `vocab_bank.json.bak-2026-12-01-phrases` and
`enrichment.json.bak-2026-12-01-phrases`; the `.bak-2026-12-01`
backups this apply wrote hold the pre-word (post-phrase) state.
The first draft attempt was interrupted by a service restart before
it wrote anything; it was re-run cleanly afterwards.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. A quiet news day could still fall short of 20, even with a
  wider pool. In that case the new engine's own fallback will be
  attempted and the run will report plainly if no edition publishes.
- The recurring pool is exactly 20 — at the comfortable line, not
  above it. Today's run burns those 20, so a today-like tomorrow has
  only the once-only leftovers (curriculum, draft, scheme) plus
  whatever the new stories bring, and tomorrow morning will very
  likely need another top-up. The bank is now 326 words against 717
  used-before: most bank words have already been used at least once,
  so the pool depends on fresh mining each morning, not on the bank's
  depth.
- Several hits are the same articles carried over two/three days
  (the FCC/SpaceX satellite story, the 46th BCS gazette story, the
  IGP meeting story). Same reasoning as 24–30 Nov: kept because each
  is a core exam word, not a story-specific name.
- Example quality varies — Step 10 takes the first hit's example, so
  some words can surface with ticker-mash or masthead-prefixed
  examples: 'plan' and 'chief' on 29 Nov, 'artificial' and
  'intelligence' on 29–30 Nov, 'publish' on 30 Nov, 'international'
  on 1 Dec, 'final' on 30 Nov. Same class of wart as the 25 Nov
  batch and existing bank words. The words themselves are correct
  and frequent; the examples are real newspaper text, just not
  always clean sentences.
- 'intelligence' is taught in its 'artificial intelligence' sense
  (বুদ্ধিমত্তা), which is how it occurs in these three days' stories
  — not the spy-agency sense.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as this morning's phrase top-up); its 20 words are treated
  as already used.
- No user message needed: pool after adding is 20 recurring, above
  the under-10 alert threshold, and no word was applied gap-flagged.

## Alternates that also qualified (for the next top-up)

All verified 3-day, not in bank, never used: administration (2/2/5),
institution (3/5/4), management (6/5/1), account (2/1/3), energy
(4/3/6), challenge (3/2/2), secretary (6/3/3), court (3/2/3), rule
(3/4/2), test (4/2/5), treatment (3/3/5), resource (5/5/2),
foreign (6/4/5), academic (5/6/2), local (1/4/8), major (6/2/2),
global (5/3/2), civil (2/3/2), professional (2/1/2), potential
(1/3/1), previous (2/2/6), executive (5/4/1), additional (4/8/3),
private (2/2/1), develop (1/0/5), begin (4/3/1), prevent (1/2/1),
encourage (3/4/2), secure (4/4/1). Two were left out on purpose:
'press' (verb counts are inflated by 'Associated Press' proper-noun
hits) and 'issue' (noun; its examples risk being 'issued' verb
sentences).
