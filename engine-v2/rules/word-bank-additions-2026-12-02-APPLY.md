# Top-up apply — words — 2026-12-02

- Bank: 326 -> 341 (+15: institution, management, secretary, court, resource, energy, challenge, foreign, academic, global, executive, additional, begin, secure, encourage)
- Enrichment: +15 entries (academic, additional, begin, challenge, court, encourage, energy, executive, foreign, global, institution, management, resource, secretary, secure)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-02, enrichment.json.bak-2026-12-02
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 29, 30 Nov and 1 Dec
(real 1 Dec run this time, not the fallback file used yesterday),
against the current bank (326 words) and the used-before list
(`load_previous_headwords("2026-12-02", runs_dir="runs")`, 740 words
already used):

| day | bank words matched | fresh (never used) |
|---|---|---|
| 29 Nov | 248 | 5 |
| 30 Nov | 242 | 5 |
| 1 Dec | 261 | 5 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **5** —
curriculum, dissent, hinder, pension, scheme. Plus 3 once-only fresh
(deter, plunge, rehabilitation). 5 is far below the comfortable ~20,
and every day was already short of the 20 the gate needs, so a
top-up was required.
Correction note: a first pool-check pass ran `load_previous_headwords`
without `runs_dir` and reported 109 recurring fresh — wrong, because
without `runs_dir` it only scans the v1 editions dir and misses the
v2 runs' vocab files (used-before 619 instead of 740). The numbers
above are the re-run with `runs_dir="runs"`, matching yesterday's
method. Yesterday's 15 new words were all consumed by Edition 25,
which is why the pool fell back to 5.

## Why these 15

Mined the same way the 25 Nov batch of 30 was mined: every one occurs
in real newspaper text (headline + fact quotes, Step 10 regex
semantics with the assigned part of speech, valid exact-form example)
on **all 3 of the last 3 days**. None is in the bank, none was used in
any earlier edition, none is a story-specific name. All are standard
BCS/Bank exam words. Counts below are per-day items with a Step 10
match in headline + fact quotes, verified with the assigned pos
(`_word_re` + `_find_example`). All 15 were already on yesterday's
alternates list and re-verified today against the real 1 Dec items.

| word | pos | diff | 29 Nov | 30 Nov | 1 Dec |
|---|---|---|---|---|---|
| institution | Noun | Intermediate | 3 | 5 | 12 |
| management | Noun | Intermediate | 6 | 5 | 3 |
| secretary | Noun | Intermediate | 6 | 3 | 7 |
| court | Noun | Basic | 3 | 2 | 8 |
| resource | Noun | Intermediate | 5 | 5 | 4 |
| energy | Noun | Basic | 4 | 3 | 4 |
| challenge | Noun | Basic | 3 | 2 | 4 |
| foreign | Adjective | Basic | 6 | 4 | 7 |
| academic | Adjective | Intermediate | 5 | 6 | 5 |
| global | Adjective | Basic | 5 | 3 | 6 |
| executive | Adjective | Intermediate | 5 | 4 | 6 |
| additional | Adjective | Basic | 4 | 8 | 7 |
| begin | Verb | Basic | 4 | 3 | 5 |
| secure | Verb | Intermediate | 3 | 4 | 5 |
| encourage | Verb | Basic | 3 | 4 | 2 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}), same
standard as Phase 0 / the 25 Nov batch. Nothing was invented — each
word was checked against a real example sentence from the newspaper
text before drafting. Confirmed end-to-end by running `build_vocab`
with the augmented bank: **20/20 fresh words on all three days**
(29 Nov: 20, 30 Nov: 20, 1 Dec: 20). After applying, the recurring
fresh pool is **20** (15 new + 5 old: curriculum, dissent, hinder,
pension, scheme).

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. The auto-derived Bangla
phonetics were wrong for all 15 words and were corrected to natural
pronunciations matching the existing entries (ইনস্টিটিউশন,
ম্যানেজমেন্ট, সেক্রেটারি, কোর্ট, রিসোর্স, এনার্জি, চ্যালেঞ্জ, ফরেন,
অ্যাকাডেমিক, গ্লোবাল, এক্সিকিউটিভ, অ্যাডিশনাল, বিগিন, সিকিউর,
এনকারেজ); IPAs normalised to the bank's British style (non-rhotic,
syllable dots, no parenthesised optionals). Wrong-sense synonyms from
other meanings were replaced with sense-correct ones from the same
two sources (Free Dictionary API meanings + Datamuse): management
abbreviations ('Mgmt.; mgt') -> administration; running; control;
secretary furniture sense ('escritoire; secretaire') -> senior
official; administrator; court verb sense ('charm; entrance;
romance') -> tribunal; law court; resource 'imagination;
resourcefulness' -> asset; means; reserve; energy 'pep; vigor; vim'
-> power; fuel; challenge verb sense ('becall; call out') ->
difficulty; problem; test; foreign junk ('chamber foreign; fremd')
-> international; overseas; alien; academic noun senses
('academician; faculty member') + 'pedantic' -> scholarly;
educational; global sphere sense ('ball-shaped; globular; round')
-> worldwide; planetary; executive noun senses -> administrative;
managerial; additional 'else' dropped; secure fortification sense
('bastioned; batten down') -> obtain; ensure; guarantee; encourage
archaic 'bield' -> inspire; motivate; support. Word family: dropped
'begining' (misspelling, -> beginning; began; begun), 'foreignly',
'globals', 'executively', 'secureness', and the verb forms on noun
entries (courted/courting, resourcing/resourced, challenging/
challenged). Collocations: cross-headline mashes and site-chrome
fragments dropped, punctuation artifacts trimmed to the clean
verbatim core (institution, management, secretary, court, energy,
challenge, foreign, academic, global, executive, additional,
secure, encourage); nothing added — every kept window is verbatim
from the kept stories. Final: 15/15 enrichment entries, 0 gaps,
every field filled.

File note: the word enrichment draft is
`rules/enrichment-additions-2026-12-02-words.json`, not the plain
`enrichment-additions-2026-12-02.json` — the phrase top-up already
used the plain name at 07:00 today (15 phrases), and overwriting it
would have destroyed its audit trail. The 07:00 backups were also
preserved first as `vocab_bank.json.bak-2026-12-02-phrases` and
`enrichment.json.bak-2026-12-02-phrases`; the `.bak-2026-12-02`
backups this apply wrote hold the pre-word (post-phrase) state.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. A quiet news day could still fall short of 20, even with a
  wider pool. In that case the new engine's own fallback will be
  attempted and the run will report plainly if no edition publishes.
- The recurring pool is exactly 20 — at the comfortable line, not
  above it. Today's run burns those 20, so a today-like tomorrow has
  only the once-only leftovers (deter, plunge, rehabilitation) plus
  whatever the new stories bring, and tomorrow morning will very
  likely need another top-up. The bank is now 341 words against 740
  used-before: most bank words have already been used at least once,
  so the pool depends on fresh mining each morning, not on the bank's
  depth.
- Several hits are the same articles carried over two/three days
  (the FCC/SpaceX satellite story, the BRAC Bank/Tufts workshop
  story, the Iran hardliners story). Same reasoning as 24 Nov–1 Dec:
  kept because each is a core exam word, not a story-specific name.
- Example quality varies — Step 10 takes the first hit's example, so
  some words can surface with ticker-mash or masthead-prefixed
  examples: 'secure' on 30 Nov ('November 30, 2026, 07:22 AM
  Publish-...'), 'resource' as 'resource person' on 1 Dec, 'court'
  on 30 Nov with a truncated 'dr' fragment. Same class of wart as
  the 25 Nov batch and existing bank words. The words themselves are
  correct and frequent; the examples are real newspaper text, just
  not always clean sentences.
- 'secretary' is taught in its government sense (সচিব — Cabinet
  Secretary, Assistant Secretary General), which is how it occurs in
  these three days' stories.
- 'secure' is taught as a verb (to obtain / make safe or certain);
  its 29 Nov example is the adjective use ('a dedicated, secure IT
  network') — the verb sense is attested on 30 Nov and 1 Dec.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as the 1 Dec top-ups); its 20 words are treated as already
  used.
- No user message needed: pool after adding is 20 recurring, above
  the under-10 alert threshold, and no word was applied gap-flagged.

## Alternates that also qualified (for the next top-up)

All verified 3-day (except develop/private, 2-day), not in bank,
never used: administration (2/2/2), account (2/1/3), rule (3/4/6),
test (4/2/2), treatment (3/3/3), local (1/4/3), major (6/2/5),
civil (2/3/5), professional (2/1/2), potential (1/3/4), previous
(2/2/2), private (2/2/0, 2-day only), develop (1/0/1, 2-day only),
prevent (1/2/4). Two were left out on purpose: 'press' (verb counts
are inflated by 'Associated Press' proper-noun hits) and 'issue'
(noun; its examples risk being 'issued' verb sentences) — same as
yesterday.
