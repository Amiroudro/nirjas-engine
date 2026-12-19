# Phrase-bank top-up — 27 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 27 Nov 2026 ~07:00 Dhaka. Bank 167 -> 182 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (281), backup
`vocab_bank.json.bak-2026-11-27` intact at 167 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 33 (was 18),
per-day fresh 30 / 31 / 32 (was 21 / 16 / 20). Today's run burns 10, so
a today-like tomorrow has about 23 recurring — above the comfortable
~20 line for the first time in days. No user message needed: pool after
adding is 33 recurring, well above the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 24, 25 and 26 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-27", runs_dir=...)`, 305 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 24 Nov | 97 | 21 |
| 25 Nov | 91 | 16 |
| 26 Nov | 81 | 20 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **18** —
armed forces, chief justice, climate investment, coastal regions,
electricity supply, final results, food security, foreign debt,
generation capacity, inflation rate, nuclear power plant, paris
agreement, prolonged conflict, refugee camp, rooftop solar, secretary
general, solar power, trial basis. Plus 13 once-only fresh (active
satellites, big tech, budget deficit, deputy prime minister, fish
production, gdp growth, human trafficking, mineral resources, oil
prices, plenary session, public sector, social welfare, trade deficit).

18 is below the comfortable ~20, and today's run will burn 10 of them
— over half the recurring pool. So a top-up is needed under the
standing rule (Rudro, 20 Nov: "keep adding each morning"). As predicted
in the 26 Nov note, yesterday's 15 additions are now counted in the
pool (9 of the 18 recurring are from that batch) and today's burn
leaves about 8 — the top-up restores the margin.

## Why these 15

Mined the same way batch 2 was mined: every one occurs verbatim in a
single headline or fact quote on at least 2 of the last 3 days
(counts below are per-day occurrences in headline + fact quotes only,
Step 10 regex semantics, plural tolerated — verified with a second
script that searches each headline/quote separately). None is in the
bank, none was used in any earlier edition, none is a story-specific
name — all are standard BCS/Bank exam phrases. Each was checked
against a real example sentence from the newspaper text before
drafting.

| phrase | 24 Nov | 25 Nov | 26 Nov |
|---|---|---|---|
| export receipts | 0 | 5 | 5 |
| cold storage | 0 | 5 | 5 |
| un peacekeeping | 0 | 4 | 4 |
| fiscal year | 0 | 3 | 5 |
| hybrid vehicles | 0 | 4 | 4 |
| solar project | 3 | 3 | 0 |
| dengue cases | 1 | 2 | 3 |
| aman paddy | 5 | 3 | 0 |
| average inflation | 1 | 3 | 2 |
| harvest losses | 0 | 3 | 3 |
| economic package | 3 | 2 | 0 |
| political parties | 1 | 3 | 1 |
| clean energy | 2 | 2 | 1 |
| import duties | 0 | 2 | 2 |
| non-performing loans | 1 | 1 | 0 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 33 (18 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 23 — above
  the comfortable line, but the pool still depends on the same
  25/26 Nov stories carrying over, so tomorrow morning will likely
  still need a check and possibly another top-up.
- Several hits are the same article carried over two days (export
  receipts, cold storage, un peacekeeping, hybrid vehicles, fiscal
  year, harvest losses, import duties: one story on 25+26 Nov; solar
  project, aman paddy, economic package: one story on 24+25 Nov).
  Same reasoning as 24–26 Nov: kept because each is a core exam
  phrase, not a story-specific name.
- Method correction, caught before drafting: the mining script's
  first-pass n-grams strip numbers and hyphens, so it suggested
  "post harvest", "cop talks", "flood hit" and "solar powered cold
  storage" — none of which occurs verbatim in a single headline or
  quote (the verification script found 0 hits for each). All four
  were dropped. "measles death" (2/2/0) and "court of justice"
  (0/2/2) and "media summit" (0/3/3) verified but were dropped as
  fragments of longer proper names ("measles death toll", "International
  Court of Justice", "World Media Summit"); "death toll", "climate
  talks" and "climate change conference" were already in the bank.
  The table above uses the verified counts.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Story-specific names were deliberately left out (murat kurum,
  antalya turkey, cop president, awami league, european union,
  donald trump, rohingya genocide, agrani bank, pubali bank, c-suite
  awards as an event, champions league, atletico madrid, jensen huang,
  nvidia ceo, shama obaed, nahar khan, noor mohammed, walton plaza,
  cox's bazar, sri lanka).
- Alternates that also qualified this morning and can be mined another
  day: early warning (1/1/1), research centre (0/2/2), us president
  (1/3/3), large industries (0/2/2), c-suite (0/8/8, inside the
  "Bangladesh C-Suite Awards" name).

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json /home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json.bak-2026-11-27
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/sarangsho-plus/engine-v2/rules/phrase-bank-additions-2026-11-27-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 167 -> 182 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-27`.
