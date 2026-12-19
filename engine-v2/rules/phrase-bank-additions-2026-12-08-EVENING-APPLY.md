# Top-up apply — phrases — 2026-12-07

- Bank: 316 -> 336 (+20: second term, mobile health camp, academic year, admission test, land records, welfare trust, awareness programmes, one-party rule, research centre, monthly allowance, free healthcare, joint initiative, legal battle, nomination papers, opposition leader, peaceful coexistence, police force, road development, signing ceremony, skills development)
- Enrichment: +20 entries (academic year, admission test, awareness programmes, free healthcare, joint initiative, land records, legal battle, mobile health camp, monthly allowance, nomination papers, one-party rule, opposition leader, peaceful coexistence, police force, research centre, road development, second term, signing ceremony, skills development, welfare trust)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-07, enrichment.json.bak-2026-12-07
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.
## Why a big top-up tonight (evening of 7 Dec, for the 8 Dec run)

Same repair as the word batch: the fresh-phrase pool for 8 Dec was
**0 recurring** (pool check, Step 10 matching over 5/6/7 Dec kept
stories, bank 316, used-before 465): per-day fresh 10 / 0 / 3, all
single-day. This adds 20 phrases in one go.

## Why these 20

Mined with the established method (tools/mine_phrase_candidates_2026-12-08.py,
adapted from the 7 Dec miner; verified with
tools/verify_candidates_2026-12-08.py): each occurs verbatim in a
single headline or fact quote on at least 2 of 5/6/7 Dec. None is in
the bank, none was used in any earlier edition, none is in the closed
Edition 30 staged phrase batch (white house, equal opportunities, air
force, development projects, healthcare services, world record — the
miner excludes them). All are standard BCS/Bank exam phrases. Four
occur in 2 distinct stories (second term, opposition leader, signing
ceremony, skills development — all 3 days); the other 16 recur via the
same article carried across two days, kept because each is a core exam
phrase, not a story-specific name — the same basis as the 7 Dec phrase
batch (bangladeshi workers, charge framing, cultural heritage,
atomic bomb / nuclear weapons, founding anniversary). 'Second term'
and 'mobile health camp' are yesterday's held alternates that still
recurred; the other held alternates (special committee, national
university, national award, justice department, world cup, arms case)
fell to 1 day or 0 and were not used.

Rejected on purpose: story-specific names (second jamuna bridge),
vague fragments (coming years), verb phrases that do not fit the
Noun-phrase bank format (fell vacant, jointly organised),
'project director' (contains the closed-batch word 'director' —
excluded out of caution), 'bangladeshi industries' and 'cleanliness
awareness' (near-duplicates of kept phrases / narrow news
collocations), 'global leader', 'member companies', 'district
administration', 'political forces', 'religious figures' (weakest
generic value — trimmed to reach 20).

## Enrichment hand-check

Drafted with tools/enrich_topup.py draft from the same three days'
kept stories; hand-checked before applying. 26 of the draft's 55
collocation windows were non-verbatim (detached punctuation,
cross-sentence joins, truncated tails, dateline junk) and were
replaced with clean verbatim windows — final check 48/48 verbatim
against the 5/6/7 Dec story texts. Usage labels set to domains
(politics, health, education, administration, social welfare,
research, legal, elections, society, law and order,
infrastructure, employment, general). Free healthcare has only 1
collocation window and awareness programmes 2 — that is all the
recent stories offer. Final: 20/20 enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: tomorrow's stories are collected at
  08:00. The recurring fresh pool is now **20 phrases** (per-day
  fresh 22 / 20 / 19) — double the 10 the run needs — but a quiet
  news day could still fall short, and the 5 Dec stories drop out of
  the window on 9 Dec. If it falls short, the new engine's own
  fallback will be attempted and the run will report plainly if no
  edition publishes.
- File names carry the -EVENING- marker so they cannot collide with
  the 07:00 morning cron drafts for 2026-12-08.
