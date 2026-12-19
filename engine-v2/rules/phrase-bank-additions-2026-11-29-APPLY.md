# Phrase-bank top-up — 29 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 29 Nov 2026 ~07:00 Dhaka. Bank 182 -> 197 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (281), backup
`vocab_bank.json.bak-2026-11-29` intact at 182 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 19 (was 4),
per-day fresh 28 / 19 / 15 (was 21 / 4 / 0). Today's run burns 10, so
a today-like tomorrow has about 9 recurring — still below the
comfortable ~20 line, and tomorrow morning will very likely need
another top-up. No user message needed: pool after adding is 19
recurring, above the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 26, 27 and 28 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-29", runs_dir=...)`, 339 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 26 Nov | 93 | 21 |
| 27 Nov | 75 | 4 |
| 28 Nov | 63 | 0 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **4** —
big tech, chief justice, foreign debt, inflation rate. Plus 17
once-only fresh, all 26 Nov only (armed forces, budget deficit, clean
energy, climate investment, cold storage, electricity supply, export
receipts, food security, generation capacity, harvest losses, hybrid
vehicles, import duties, non-performing loans, nuclear power plant,
social welfare, trial basis, un peacekeeping).

4 is far below the comfortable ~20. Yesterday's v2 edition already ran
short: 9 phrases (and 6 words) against the 10-phrase gate, published
as v2 anyway — the pool exhaustion is now biting, not just forecast.
So a top-up is needed under the standing rule (Rudro, 20 Nov: "keep
adding each morning"). The used-set growth is consistent: 289 -> 305
-> 323 -> 339 across the last four mornings (each edition burns ~10
phrases from the v2 vocab file plus a few more recorded in the v1
edition data).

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

| phrase | 26 Nov | 27 Nov | 28 Nov |
|---|---|---|---|
| courtesy call | 2 | 4 | 2 |
| gender-based violence | 5 | 1 | 1 |
| humanitarian assistance | 1 | 2 | 3 |
| unfair trade practices | 2 | 1 | 1 |
| water sharing | 0 | 8 | 4 |
| deputy speaker | 0 | 6 | 6 |
| cabinet committee | 0 | 5 | 4 |
| livestock sector | 0 | 4 | 4 |
| direct procurement | 0 | 3 | 3 |
| wage board | 0 | 3 | 3 |
| trade bloc | 0 | 3 | 3 |
| export earners | 0 | 3 | 3 |
| air quality | 0 | 3 | 3 |
| estimated cost | 1 | 4 | 3 |
| new tariffs | 3 | 4 | 4 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 19 (4 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 9 — still
  below the comfortable line. The daily top-up still matters, and
  tomorrow morning will very likely need another one. The pool depends
  heavily on the 27/28 Nov stories carrying over.
- Several hits are the same article carried over two days (water
  sharing, deputy speaker, cabinet committee, livestock sector, direct
  procurement, wage board, trade bloc, export earners, air quality:
  one story on 27+28 Nov; courtesy call, gender-based violence,
  unfair trade practices, new tariffs: tariff/diplomacy stories across
  days). Same reasoning as 24–28 Nov: kept because each is a core exam
  phrase, not a story-specific name.
- "cabinet committee" and "trade bloc" are the generic part of longer
  names (Cabinet Committee on Government Purchase; Pacific trade bloc)
  — kept because each is a standard exam term on its own. "deputy
  speaker" is a title; "wage board" comes from the RMG wage board story.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Story-specific names were deliberately left out (jensen huang, alice
  huang, donald trump, european union, united states, court of justice
  as a fragment of International Court of Justice, world media summit,
  black friday as an event, awami league, padma bank, delhi high court,
  pope leo, giorgia meloni, amir khosru, ganges water sharing,
  jatiya sangsad, c-suite awards).
- Alternates that also qualified this morning and can be mined another
  day: status quo (2/2/0), high court order (2/2/0), parliamentary
  committees (0/2/2), standing committees (0/2/2), trade fair (0/2/2),
  export promotion (0/2/2), refugee response (0/2/2), heart disease
  (2/3/1), violence against women (1/1/1), women and girls (1/2/2),
  excess industrial capacity (1/1/2), water resources (0/4/1),
  trading partners (4/0/1), party alliance (1/0/4), ai systems
  (3/3/0), ai models (2/2/0), research centre (0/2/2), us president
  (1/3/3), early warning (1/1/1), large industries (0/2/2).

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json /home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json.bak-2026-11-29
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/sarangsho-plus/engine-v2/rules/phrase-bank-additions-2026-11-29-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 182 -> 197 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-29`.
