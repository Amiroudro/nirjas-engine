# Phrase-bank top-up — 25 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 25 Nov 2026 ~07:00 Dhaka. Bank 137 -> 152 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (281), backup
`vocab_bank.json.bak-2026-11-25` intact at 137 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 24 (was 9),
per-day fresh 36 / 24 / 21 (was 24 / 9 / 9). Today's run burns 10, so
a today-like tomorrow has about 14 recurring — below the comfortable
line again. No user message needed: pool after adding is 24 recurring,
well above the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 22, 23 and 24 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-25", runs_dir=...)`, 270 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 22 Nov | 84 | 24 |
| 23 Nov | 63 | 9 |
| 24 Nov | 70 | 9 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **9** —
bilateral trade, chief justice, liberation war, military crackdown,
oil prices, public sector, refugee camp, solar power, stock market.
Plus 21 once-only fresh, mostly 24 Nov's leftovers (air defence, air
pollution, armed forces, awareness seminar, bilateral meeting, breast
cancer, cancer risk, cyclonic storm, energy reforms, energy sector,
executive director, food security, foreign debt, foreign investment,
gdp growth, good governance, host communities, market access, per
share, social welfare, trilateral meeting).

9 is far below the comfortable ~20, and today's run will burn 10 of
them — more than the whole recurring pool. So a top-up is needed under
the standing rule (Rudro, 20 Nov: "keep adding each morning").

Note on the 24 Nov forecast: it predicted "about 22 recurring" for
today, but the real number is 9. Two reasons: (1) the window shifted —
21 Nov dropped out, and several 24 Nov recurring phrases recurred on
21+22 Nov; (2) the 24 Nov run burned 4 of yesterday's 15 new phrases
(middle east, directorate general, climate deal, clearance
operations), so they are no longer fresh. The forecast also assumed
today's stories would resemble yesterday's; 23 and 24 Nov were thin
days for bank phrases (9 fresh each). Forecasts are not reliable —
the measured pool each morning is what counts.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days
(counts below are per-day occurrences in headline + fact quotes, Step
10 regex semantics, plural tolerated — verified with a second script
that counts each occurrence once). None is in the bank, none was used
in any earlier edition, none is a story-specific name — all are
standard BCS/Bank exam phrases. Each was checked against a real
example sentence from the newspaper text before drafting.

| phrase | 22 Nov | 23 Nov | 24 Nov |
|---|---|---|---|
| human trafficking | 0 | 4 | 4 |
| fossil fuels | 2 | 5 | 5 |
| climate change conference | 4 | 7 | 13 |
| paris agreement | 2 | 3 | 3 |
| climate talks | 3 | 6 | 6 |
| extreme weather | 1 | 3 | 2 |
| secretary general | 1 | 2 | 2 |
| un security council | 1 | 2 | 1 |
| climate diplomacy | 1 | 1 | 2 |
| strategic partnership | 0 | 2 | 3 |
| non-tariff barriers | 2 | 2 | 0 |
| trade diplomacy | 2 | 2 | 0 |
| good agricultural practices | 2 | 2 | 0 |
| plenary session | 0 | 4 | 3 |
| deputy prime minister | 1 | 1 | 1 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 24 (9 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 14 — below
  the comfortable line. The daily top-up still matters, and tomorrow
  morning will likely need another one.
- Six of the 15 are climate/COP31 terms (fossil fuels, climate change
  conference, paris agreement, climate talks, extreme weather, climate
  diplomacy). They are genuine generic exam phrases, not story names,
  but the cluster reflects one dominant news story, not a broad base.
- Several hits are the same article carried over two days
  (human trafficking: one Teknaf story on 23+24 Nov; non-tariff
  barriers / trade diplomacy / good agricultural practices: one TBS
  agro-export story on 22+23 Nov; deputy prime minister: one Dar
  story on 23+24 Nov; climate diplomacy: one Copenhagen sentence on
  22+23 Nov). Same reasoning as 24 Nov's foreign investment: kept
  because each is a core exam phrase, not a story-specific name.
- Method correction, caught before drafting: the mining script's
  first-pass counts double-counted a phrase when it occurred twice
  inside one item's headline+quotes. The table above uses the
  corrected counts from a second script that counts each occurrence
  once. All 15 still qualify on at least 2 days under the corrected
  counts.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Story-specific names were deliberately left out (awami league,
  cyclone akvan, strait of hormuz, cox's bazar, murat kurum, rohingya
  refugees, european union, united states, new york, new delhi,
  bay of bengal, rakhine state, genocide ruling, dublar char).
- Alternates that also qualified this morning and can be mined another
  day: pre-industrial levels (1/1/1), climate summit (3/2/0),
  cross-cultural exchange (4/4/0, one COP youths story), case backlog
  (0/4/4), gdp share (0/4/4), marine life (4/4/0), managing director
  (4/0/1), court of justice (6/1/0 — fragment of the ICJ name;
  "international court of justice" itself occurs on fewer than 2 days).

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json.bak-2026-11-25
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-25-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 137 -> 152 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-25`.
