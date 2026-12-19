# Phrase-bank top-up — 24 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 24 Nov 2026 ~07:00 Dhaka. Bank 122 -> 137 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (281), backup
`vocab_bank.json.bak-2026-11-24` intact at 122 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 32 (was 17),
per-day fresh 35 / 30 / 13 (was 21 / 16 / 7 — 14 of the 15 new phrases
occur in 21 and 22 Nov stories, but only 6 in 23 Nov stories).
Today's run burns 10, so a today-like tomorrow has about 22 recurring
— just above the comfortable line. No user message needed: pool after
adding is 32 recurring, well above the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 21, 22 and 23 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-24", runs_dir=...)`, 260 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 21 Nov | 82 | 21 |
| 22 Nov | 70 | 16 |
| 23 Nov | 57 | 7 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **17** —
air defence, air pollution, armed forces, chief justice, cyclonic
storm, economic cooperation, energy sector, executive director, food
security, gdp growth, liberation war, national grid, per share, power
plant, refugee camp, social welfare, solar power. Plus 6 once-only
fresh: agricultural loans, commerce minister, foreign debt, nuclear
power, public sector, stock market.

17 is below the comfortable ~20, and today's run will burn 10 of them,
leaving about 7 for tomorrow. So a top-up is needed under the standing
rule (Rudro, 20 Nov: "keep adding each morning").

Note on method: the first pool check ran `load_previous_headwords`
without `runs_dir`, which scans only the v1 editions dir (227 used
phrases) and overstated the pool at 32 recurring. Re-running with
`runs_dir` — the same call `build_vocab` makes — gives the true used
set of 260 and the true pool of 17. The 23 Nov APPLY.md's 250 used
phrases + 10 burned on 23 Nov = 260 confirms the corrected figure.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days
(counts below are per-day occurrences in headline + fact quotes, Step 10
regex semantics, plural tolerated). None is in the bank, none was used
in any earlier edition, none is a story-specific name — all are standard
BCS/Bank exam phrases. Each was checked against a real example sentence
from the newspaper text before drafting.

| phrase | 21 Nov | 22 Nov | 23 Nov |
|---|---|---|---|
| middle east | 3 | 1 | 2 |
| host communities | 3 | 2 | 0 |
| breast cancer | 5 | 5 | 0 |
| military crackdown | 4 | 3 | 2 |
| directorate general | 4 | 5 | 4 |
| trilateral meeting | 4 | 1 | 0 |
| bilateral meeting | 2 | 1 | 0 |
| bilateral trade | 0 | 2 | 2 |
| climate deal | 1 | 0 | 3 |
| energy reforms | 2 | 2 | 0 |
| cancer risk | 2 | 2 | 0 |
| clearance operations | 3 | 1 | 0 |
| oil prices | 0 | 2 | 2 |
| awareness seminar | 2 | 2 | 0 |
| foreign investment | 1 | 1 | 0 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 32 (17 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 22 — just
  above the comfortable line, not far above it. The daily top-up still
  matters.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Weakest recurrence: foreign investment occurs only 1/1/0, both hits
  the same solar-plant article carried over two days. It was kept
  because it is a core BCS/Bank economics phrase, not a story-specific
  name — same reasoning as 23 Nov's liberation war / chief justice /
  agricultural loans.
- Several finalists are tied to the big running stories (ICJ Rohingya
  ruling, Cyclone Akvan, COP31): military crackdown, clearance
  operations and host communities all come from the Rohingya coverage.
  Story-specific names were deliberately left out (rohingya refugees,
  cyclone akvan, genocide ruling).
- infrastructure development was a candidate (1/1/0) but was DROPPED:
  both hits are inside the proper name "Private Infrastructure
  Development Group (PIDG)", not generic use of the phrase.
- Alternates that also qualified this morning and can be mined another
  day: trade agreement, world cup, health awareness, foreign currency.
  Most of the 23 Nov alternates did NOT recur on 21–23 Nov (asia
  pacific 0, conflict zones / southeast asia / disaster management /
  war crimes / youth entrepreneurship / border guard / greenhouse gas /
  humanitarian aid each on 1 day only), so they are not queued.

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json.bak-2026-11-24
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-24-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 122 -> 137 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-24`.
