# Phrase-bank top-up — 23 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 23 Nov 2026 ~07:00 Dhaka. Bank 107 -> 122 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (281), backup
`vocab_bank.json.bak-2026-11-23` intact at 107 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 30 (was 15),
per-day fresh 26 / 31 / 25 (was 12 / 16 / 12). Today's run burns 10,
so a today-like tomorrow has about 20 — at the comfortable line.
No user message needed: pool after adding is 30 recurring, well above
the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 20, 21 and 22 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-23")`, 250 phrases already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 20 Nov | 62 | 12 |
| 21 Nov | 67 | 16 |
| 22 Nov | 57 | 12 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **15** —
air defence, air pollution, commerce minister, data centres, energy
security, food security, international crimes, local government,
national grid, nuclear power, per share, power plant, social welfare,
solar power, warning signal. Plus 4 once-only fresh: foreign debt,
grid connection, mineral resources, national parliament.

15 is below the comfortable ~20, and today's run will burn 10 of them,
leaving about 5 for tomorrow. So a top-up is needed under the standing
rule (Rudro, 20 Nov: "keep adding each morning").

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days
(counts below are per-day occurrences in headline + fact quotes, Step 10
regex semantics, plural tolerated; body hits are extra). None is in the
bank, none was used in any earlier edition, none is a story-specific
name — all are standard BCS/Bank exam phrases. Verified with
`verify_finalists.py` (ALL CHECKS PASS).

| phrase | 20 Nov | 21 Nov | 22 Nov |
|---|---|---|---|
| international court | 25 | 25 | 4 |
| armed forces | 1 | 14 | 5 |
| security forces | 6 | 8 | 4 |
| energy sector | 3 | 4 | 1 |
| economic cooperation | 4 | 7 | 2 |
| executive director | 4 | 4 | 4 |
| cyclonic storm | 6 | 5 | 2 |
| meteorological department | 3 | 7 | 6 |
| liberation war | 0 | 8 | 4 |
| refugee camp | 10 | 12 | 3 |
| early detection | 2 | 5 | 3 |
| chief justice | 4 | 4 | 0 |
| security council | 4 | 1 | 3 |
| gdp growth | 1 | 3 | 3 |
| agricultural loans | 3 | 3 | 0 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 30 (15 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 20 — right
  at the comfortable line, not far above it. The daily top-up still
  matters.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Weakest recurrences: liberation war, chief justice and agricultural
  loans each occur on only 2 of the 3 days (0 on one day). They were kept
  because they are core BCS/Bank phrases, not story-specific names.
- The last 3 days were dominated by two big stories (ICJ Rohingya ruling,
  Cyclone Akvan), so several strong candidates are tied to those stories
  and were deliberately left out (rohingya refugees, cyclone akvan,
  genocide ruling, world court as a duplicate of international court,
  highest court as a near-duplicate of the bank's supreme court).
  Alternates that also qualified and can be mined another morning:
  asia pacific, middle east, conflict zones, host communities,
  breast cancer, military crackdown, directorate general,
  trilateral meeting, southeast asia, foreign investment,
  disaster management, war crimes, youth entrepreneurship,
  bilateral meeting, border guard, greenhouse gas, humanitarian aid.

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json.bak-2026-11-23
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-23-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 107 -> 122 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-23`.
