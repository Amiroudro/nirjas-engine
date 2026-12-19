# Phrase-bank top-up — 26 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 26 Nov 2026 ~07:00 Dhaka. Bank 152 -> 167 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (281), backup
`vocab_bank.json.bak-2026-11-26` intact at 152 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 28 (was 13),
per-day fresh 24 / 29 / 25 (was 16 / 14 / 13). (The 23 Nov figure is
24, not 20: four of the new phrases occur in 23 Nov article bodies
as well as in headlines/quotes on other days.) Today's run burns 10, so
a today-like tomorrow has about 18 recurring — still just below the
comfortable ~20 line. No user message needed: pool after adding is 28
recurring, well above the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 23, 24 and 25 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-26", runs_dir=...)`, 289 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 23 Nov | 78 | 16 |
| 24 Nov | 82 | 14 |
| 25 Nov | 79 | 13 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **13** —
bilateral trade, chief justice, deputy prime minister, human
trafficking, market access, paris agreement, plenary session, public
sector, refugee camp, secretary general, solar power, stock market,
strategic partnership. Plus 11 once-only fresh (armed forces,
executive director, food security, foreign debt, good agricultural
practices, inflation rate, military crackdown, money laundering, oil
prices, trade deficit, trade diplomacy).

13 is below the comfortable ~20, and today's run will burn 10 of them
— most of the recurring pool. So a top-up is needed under the standing
rule (Rudro, 20 Nov: "keep adding each morning").

Method check: the same script re-run over 22/23/24 Nov reproduces the
25 Nov report's pattern (bank matched 96/78/82 vs reported 84/63/70;
the rise is the 15 phrases added on 25 Nov, several of which match
those days' stories). The kept-story set is all items in
`items-*.json`, as the body names that file.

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

| phrase | 23 Nov | 24 Nov | 25 Nov |
|---|---|---|---|
| global south | 0 | 1 | 11 |
| managing director | 0 | 1 | 11 |
| nuclear power plant | 0 | 6 | 5 |
| electricity supply | 0 | 4 | 4 |
| generation capacity | 0 | 5 | 3 |
| climate investment | 0 | 5 | 3 |
| across the country | 5 | 3 | 7 |
| rooftop solar | 0 | 3 | 3 |
| trial basis | 0 | 4 | 3 |
| coastal regions | 0 | 3 | 3 |
| social media | 0 | 3 | 3 |
| fish production | 3 | 3 | 0 |
| prolonged conflict | 3 | 3 | 0 |
| final results | 0 | 3 | 3 |
| active satellites | 5 | 3 | 0 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 28 (13 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 18 — still
  just below the comfortable line. The daily top-up still matters, and
  tomorrow morning will likely need another one.
- Five of the 15 are Rooppur / power-sector terms (nuclear power plant,
  electricity supply, generation capacity, rooftop solar, trial basis).
  They are genuine generic exam phrases, not story names, but the
  cluster reflects one dominant news story, not a broad base.
- Several hits are the same article carried over two days (rooftop
  solar, trial basis, coastal regions, social media, final results:
  one story on 24+25 Nov; fish production, prolonged conflict, active
  satellites: one story on 23+24 Nov; global south, managing director:
  several stories on 25 Nov after one on 24 Nov). Same reasoning as
  24–25 Nov: kept because each is a core exam phrase, not a
  story-specific name.
- Method correction, caught before drafting: the mining script's
  first-pass n-grams strip numbers and hyphens, so it suggested
  "magnitude earthquake", "dengue death toll", "flood hit" and "cop
  talks" — none of which occurs verbatim in a single headline or quote
  (the verification script found 0 hits for each). All four were
  dropped. The table above uses the verified counts.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Story-specific names were deliberately left out (murat kurum,
  antalya turkey, cop president, awami league, cyclone akvan,
  european union, united states, rohingya genocide, strait of hormuz,
  cox's bazar, sheikh hasina, grameen bank, donald trump, rooppur
  nuclear on its own, champions league, atletico madrid).
- Alternates that also qualified this morning and can be mined another
  day: solar project (0/3/3, same story as rooftop solar), bcs
  examination (0/1/1, same story as final results), degrees celsius
  (7/4/1, a unit rather than a phrase).

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json.bak-2026-11-26
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-26-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 152 -> 167 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-26`.
