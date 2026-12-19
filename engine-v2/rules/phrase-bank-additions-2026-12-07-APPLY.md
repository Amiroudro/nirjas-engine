# Top-up apply — phrases — 2026-12-07

- Bank: 301 -> 316 (+15: police station, bangladeshi workers, charge framing, cultural heritage, primary school, atomic bomb, nuclear weapons, professional development, primary healthcare, labour unrest, electoral overhaul, press secretary, census data, founding anniversary, former prime minister)
- Enrichment: +15 entries (atomic bomb, bangladeshi workers, census data, charge framing, cultural heritage, electoral overhaul, former prime minister, founding anniversary, labour unrest, nuclear weapons, police station, press secretary, primary healthcare, primary school, professional development)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-07, enrichment.json.bak-2026-12-07
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.
## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 4, 5 and 6 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-07", runs_dir=...)`, 450 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 4 Dec | 143 | 15 |
| 5 Dec | 94 | 5 |
| 6 Dec | 83 | 0 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **5** —
bangla academy, big tech, cold storage, rajya sabha, us senate —
well below the comfortable line of ~20. The 6 Dec run kept only 57
items and used 12 of the 15 phrases added on 6 Dec (main + fallback
vocab files both count as used), which drained the pool; no unused
bank phrase occurred in the 6 Dec kept stories at all. A top-up was
needed.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days (counts
below are per-day occurrences in headline + fact quotes, Step 10 regex
semantics, plural tolerated). None is in the bank, none was used in any
earlier edition, none is a story-specific name — all are standard
BCS/Bank exam phrases (law and order, labour/migration, education,
health, defence, politics, statistics). Each was checked against a
real example sentence from the newspaper text before drafting.

| phrase | 4 Dec | 5 Dec | 6 Dec |
|---|---|---|---|
| police station | 3 | 2 | 4 |
| bangladeshi workers | 4 | 4 | 0 |
| charge framing | 3 | 3 | 0 |
| cultural heritage | 4 | 2 | 0 |
| primary school | 2 | 3 | 1 |
| atomic bomb | 0 | 3 | 3 |
| nuclear weapons | 0 | 3 | 3 |
| professional development | 2 | 2 | 1 |
| primary healthcare | 3 | 1 | 1 |
| labour unrest | 1 | 0 | 4 |
| electoral overhaul | 3 | 2 | 0 |
| press secretary | 0 | 1 | 4 |
| census data | 3 | 1 | 0 |
| founding anniversary | 2 | 2 | 3 |
| former prime minister | 4 | 2 | 0 |

Rejected from the miner's list on purpose: story-specific names
(epstein files, apo national award, nobel citation, peace prize
committee), vague fragments (new term, second term held as alternate),
a verb phrase that does not fit the Noun-phrase bank format (jointly
organised), and 'development projects' — the plural of 'development
project', already used on 5 Dec. Yesterday's held alternates mostly
did not recur (former prime minister and national university did;
pass rate and congress party fell to 1 day; teachers' association to
0 — the source spells it with an apostrophe).

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. All 15 auto-draft
collocation windows were corrected or replaced (detached-punctuation
artefacts, e.g. "with banani police station , setting", "charge as
bangla academy"-style join-boundary windows, e.g. "union's first
atomic bomb five staff", "two principal nuclear weapons
laboratories. formerly", "the institution's founding anniversary
ekushey padak"; truncated tails, e.g. "the same police station
submitted a", "undergo blended professional development training.
at"; near-duplicates, e.g. the curly- vs straight-apostrophe pair
for cultural heritage). Every replacement window was verified
verbatim against the 3 days' kept-story text (43 windows, 0
non-verbatim after correction). All 15 usage labels were corrected
to their domains (legal, labour/migration, culture, education,
defence, health, politics, statistics). Two phrases have only 2
collocation windows (cultural heritage, census data) — that is all
the recent stories offer; both windows are verbatim. Final: 15/15
enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 20 (5 old + 15 new);
  per-day fresh 28 / 19 / 9. Today's run burns 10, and the window
  shifts tomorrow (4 Dec drops out), so tomorrow will very likely need
  another top-up. The bank is now 316 phrases against 450 used-before:
  most bank phrases have already been used at least once, so the pool
  depends on fresh mining, not on the bank's depth.
- Several hits are the same article carried over two/three days
  (bangladeshi workers, charge framing, cultural heritage: the same
  stories on 4/5 Dec; atomic bomb / nuclear weapons: the Sarov story
  on 5/6 Dec; founding anniversary: the Bangla Academy story on all
  three days). Kept because each is a core exam phrase, not a
  story-specific name.
- Held alternates for tomorrow if they still recur: healthcare
  services, special committee, national university, national award,
  justice department, world cup, world record, arms case, second term,
  mobile health camp.
