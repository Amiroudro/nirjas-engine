# Top-up apply — phrases — 2026-12-06

- Bank: 286 -> 301 (+15: labour party, international law, rajya sabha, house of representatives, us senate, election manifesto, nuclear deterrence, constitutional changes, marine fisheries, dhaka university, commerce secretary, bangla academy, sonali bank, fuel imports, dollar rate)
- Enrichment: +15 entries (labour party, international law, rajya sabha, house of representatives, us senate, election manifesto, nuclear deterrence, constitutional changes, marine fisheries, dhaka university, commerce secretary, bangla academy, sonali bank, fuel imports, dollar rate)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 0
- Backups: vocab_bank.json.bak-2026-12-06, enrichment.json.bak-2026-12-06
- Verified: no duplicate headwords; every entry has bn and explanation; every new phrase has an enrichment entry.
## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 3, 4 and 5 Dec,
against the current bank and the used-before list
(`load_previous_headwords("2026-12-06", runs_dir=...)`, 433 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 3 Dec | 129 | 11 |
| 4 Dec | 128 | 11 |
| 5 Dec | 82 | 3 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **11** —
big tech, cold storage, energy crisis, islamic banking, plenary
session, tax rate, vice-chairman, code of criminal procedure,
education ministry, expatriate bangladeshis, financial assistance —
well below the comfortable line of ~20. The 5 Dec run kept only 60
items (vs ~100 on 3/4 Dec), which shrank the 5 Dec fresh count to 3.
A top-up was needed.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days (counts
below are per-day occurrences in headline + fact quotes, Step 10 regex
semantics, plural tolerated). None is in the bank, none was used in any
earlier edition, none is a story-specific name — all are standard
BCS/Bank exam phrases (parliamentary institutions, law, banking and
economy, education, defence). Each was checked against a real example
sentence from the newspaper text before drafting.

| phrase | 3 Dec | 4 Dec | 5 Dec |
|---|---|---|---|
| labour party | 6 | 4 | 4 |
| international law | 4 | 3 | 3 |
| rajya sabha | 3 | 3 | 3 |
| house of representatives | 3 | 3 | 2 |
| us senate | 3 | 3 | 2 |
| election manifesto | 2 | 3 | 3 |
| nuclear deterrence | 3 | 3 | 3 |
| constitutional changes | 3 | 3 | 3 |
| marine fisheries | 4 | 4 | 4 |
| dhaka university | 4 | 4 | 3 |
| commerce secretary | 4 | 4 | 3 |
| bangla academy | 3 | 3 | 3 |
| sonali bank | 5 | 5 | 0 |
| fuel imports | 4 | 4 | 0 |
| dollar rate | 4 | 4 | 0 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the same three days'
kept stories; hand-checked before applying. All 15 auto-draft
collocation windows were corrected or replaced (scrambled fragments,
e.g. "women the rajya sabha , the", "65 against. rajya sabha , the";
join-boundary artefacts, e.g. "outcome-based education dhaka university
of engineering", "khairuzzaman mozumder, commerce secretary sonali
bank", "restrain rising dollar rate the bangladesh"; truncated tails,
e.g. "charge as bangla academy president the", "by the house of
representatives by 419"; near-duplicates, e.g. "corporate award sonali
bank plc has" / "corporate award. sonali bank plc has"; stray
punctuation, e.g. "the veteran us senate democratic leader?"). Every
replacement window was verified verbatim against the 3 days' kept-story
text (0 non-verbatim windows after correction). All 15 usage labels
were corrected to their domains (politics, legal, defence,
banking/economy, education, trade, agriculture). Final: 15/15
enrichment entries, 0 gaps.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case the new engine's own fallback will be attempted and the
  run will report plainly if no edition publishes.
- After this top-up the recurring fresh pool is 26 (11 old + 15 new);
  per-day fresh 26 / 26 / 15. Today's run burns 10, and the window
  shifts tomorrow (3 Dec drops out), so tomorrow will very likely need
  another top-up. The bank is now 301 phrases against 433 used-before:
  most bank phrases have already been used at least once, so the pool
  depends on fresh mining, not on the bank's depth.
- Several hits are the same article carried over two/three days
  (labour party / international law: the Nobel prize story on all three
  days; rajya sabha / constitutional changes: the Indian delimitation
  bills on all three days; sonali bank / fuel imports / dollar rate: the
  3/4 Dec economy stories). Kept because each is a core exam phrase or
  institution, not a story-specific name.
- Held alternates for tomorrow if they still recur: former prime
  minister, world cup, national university, pass rate, census data,
  cultural heritage, special committee, primary school, congress party,
  bangladeshi workers, national award, charge framing, teachers'
  association, justice department.
