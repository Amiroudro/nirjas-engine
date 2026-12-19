# Top-up apply — words — 2026-12-07

- Bank: 417 -> 460 (+43: implementation, foundation, corporation, organisation, construction, completion, confidence, extension, identity, communication, destination, opportunity, priority, responsibility, distribution, enforcement, competition, movement, municipality, nomination, evaluation, resignation, democracy, experience, assessment, consideration, enhancement, evidence, permanent, arrangement, workplace, dignity, excellence, situation, budget, currency, banking, assembly, candidate, licence, failure, incident, festival)
- Enrichment: +43 entries (arrangement, assembly, assessment, banking, budget, candidate, communication, competition, completion, confidence, consideration, construction, corporation, currency, democracy, destination, dignity, distribution, enforcement, enhancement, evaluation, evidence, excellence, experience, extension, failure, festival, foundation, identity, implementation, incident, licence, movement, municipality, nomination, opportunity, organisation, permanent, priority, resignation, responsibility, situation, workplace)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 2
  - banking: no sense-correct synonyms from Free Dictionary API / Datamuse (only 'bankerage')
  - municipality: no sense-correct synonyms from Free Dictionary API / Datamuse
- Backups: vocab_bank.json.bak-2026-12-07, enrichment.json.bak-2026-12-07
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.
## Why a big top-up tonight (evening of 7 Dec, for the 8 Dec run)

Rudro asked Trisha to solve the problems behind four straight failed
editions (28–31). The fresh-word pool for 8 Dec was **0 recurring**
(pool check, Step 10 matching over 5/6/7 Dec kept stories, bank 417,
used-before 842): per-day fresh 1 / 0 / 0 — the only fresh word was
'writ' on 5 Dec alone. The phrase pool was also 0 recurring. The
07:00/07:15 morning top-ups add ~15 a day and get consumed by one
failed run, so this repair adds a buffer in one go: 43 words.

## Why these 43

Mined with the established method (tools/mine_word_candidates_2026-12-08.py,
adapted from the 7 Dec miner): each occurs verbatim in a headline or
fact quote on at least 2 of 5/6/7 Dec, verified with
tools/verify_word_candidates_2026-12-08.py (Step 10 regex semantics,
whole-word exact-form examples). None is in the bank, none was used in
any earlier edition, none is in the closed Edition 28/30 fix batch
(director, former, division, training, package, population, emergency,
grant, quality, primary), none is a story-specific name. All are
standard BCS/Bank exam words. 13 occur on all 3 days, 7 on the 5+7
pair (no shared headlines — the strongest recurrence signal), 3 on
5+6 in distinct stories, 11 on 6+7 in distinct stories, 9 more from a
second probe round, also verified.

Dropped on purpose after verification (single-story carry-over, or
plural-only with no exact-form example): advancement, ambition,
attendance, automation, deployment, publication, unauthorised,
vigilant, turnover, unopposed, unveiling (same 6 Dec article carried
to 7 Dec), allowance, solidarity, solution (same 6 Dec article),
equality, biodiversity, concession, unconstitutional, undergraduate
(same 5 Dec sentence carried to 6 Dec), violation, trustee (only ever
plural — no exact-form example), fraud, voter, polling, accused
(verb use / ambiguous). None of the 43 is a TESTED headword in the
PYQ exam-vocabulary set — a tested-set scan of 5/6/7 Dec found only
musk (a name), soft (only 'soft opening') and time (too generic)
qualifying, same as 7 Dec. Basis is standard BCS/Bank vocabulary
verified in real news text, stated plainly.

## Enrichment hand-check

Drafted with tools/enrich_topup.py draft from the same three days'
kept stories; hand-checked before applying. Every auto-derived Bangla
phonetic was wrong and was corrected to natural pronunciation. IPAs
normalised to the bank's British style (non-rhotic, syllable dots, no
parenthesised optionals, /r/ not /ɹ/, /t/ not /ɾ/); 8 missing IPAs
hand-supplied from the standard British pronunciation (assessment,
banking, corporation, enforcement, enhancement, implementation,
nomination, workplace — same practice as the environment/officer IPA
fixes). Wrong-sense / wrong-part-of-speech synonyms dropped and
replaced with sense-correct ones (arrangement 'constitution', assembly
'assembler', budget 'low-cost', candidate 'campaigner', communication
'communicating', competition 'contention', currency 'currentness',
democracy 'democratism', enhancement 'sweetening', evidence's verb
list, extension 'denotation', failure 'loser', incident's adjective
list, licence's verb list, organisation 'brass', priority 'dignity',
resignation 'surrender', responsibility 'responsibleness'); junk word
family forms dropped ('candidating', 'bankings', 'incidently',
'permanents', 'permanentness'). Collocations: 41 of the draft's 127
windows were non-verbatim (detached punctuation, cross-sentence joins,
truncated tails) and were replaced with clean verbatim windows — final
check 127/127 verbatim against the 5/6/7 Dec story texts. Destination
and resignation have only 2 windows each — that is all the recent
stories offer.

## Gap-flagged words (fields empty WITH a recorded reason, never invented)

- **banking** — synonyms empty. Neither source lists a sense-correct
  synonym (Free Dictionary API / Datamuse list only 'bankerage').
  IPA, phonetic, antonym, word family and collocations are all filled
  (IPA hand-supplied).
- **municipality** — synonyms empty. Neither source lists a
  sense-correct synonym. IPA, phonetic, antonym, word family and
  collocations are all filled (IPA from the API).

## Honest limits

- Recurrence is not guaranteed: tomorrow's stories are collected at
  08:00. The recurring fresh pool is now **43 words** (per-day fresh
  42 / 39 / 41) — more than double the 20 the run needs — but a quiet
  news day could still fall short of 20, and the 5 Dec stories drop
  out of the window on 9 Dec. If it falls short, the new engine's own
  fallback will be attempted and the run will report plainly if no
  edition publishes.
- The gate fix (a316) was applied to content_gate.py earlier tonight
  under the same authority; it is a separate change, verified by the
  full gate test suite (OVERALL: PASS) with the genuine Edition 20
  GDP and a1294 failures still caught.
- Backup chain: this morning's backups were copied to
  /tmp/bank-backups-2026-12-07-morning/ and to
  .bak-2026-12-07-pre-evening-repair before applying (the tool's
  date.today() backups would otherwise overwrite them). The phrase
  apply's backups were copied to -evening-phrases names before the
  word apply. File names carry the -EVENING- marker so they cannot
  collide with the 07:00/07:15 morning cron drafts for 2026-12-08.
