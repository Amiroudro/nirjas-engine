# Phrase-bank top-up — 30 Nov 2026 (morning, before the 08:00 run)

Status: APPLIED 30 Nov 2026 ~07:00 Dhaka. Bank 197 -> 212 phrases.
Verified: no duplicate headwords, every phrase has bn + explanation,
all 15 new phrases present, words untouched (311), backup
`vocab_bank.json.bak-2026-11-30` intact at 197 phrases. Post-top-up
pool check (same 3 days, same used-set): recurring fresh 25 (was 10),
per-day fresh 25 / 25 / 11 (was 12 / 10 / 3). Today's run burns 10, so
a today-like tomorrow has about 15 recurring — still below the
comfortable ~20 line, and tomorrow morning will very likely need
another top-up. No user message needed: pool after adding is 25
recurring, above the under-10 alert threshold.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 27, 28 and 29 Nov,
against the current bank and the used-before list
(`load_previous_headwords("2026-11-30", runs_dir=...)`, 359 phrases
already used):

| day | bank phrases matched | fresh (never used) |
|---|---|---|
| 27 Nov | 90 | 12 |
| 28 Nov | 78 | 10 |
| 29 Nov | 73 | 3 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **10** —
courtesy call, deputy speaker, direct procurement, export earners,
gender-based violence, new tariffs, trade bloc, unfair trade practices,
wage board, water sharing. Plus 2 once-only fresh, both 27 Nov only
(big tech, chief justice).

10 is below the comfortable ~20. Yesterday's forecast was about 9, so
this is as expected: the 29 Nov edition burned 10 of yesterday's 19
recurring phrases (inflation rate, foreign debt, humanitarian
assistance, non-performing loans, cabinet committee, livestock sector,
estimated cost, breast cancer, air quality, cancer risk). The used-set
grew 339 -> 359. So a top-up is needed under the standing rule (Rudro,
20 Nov: "keep adding each morning").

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

| phrase | 27 Nov | 28 Nov | 29 Nov |
|---|---|---|---|
| parliamentary committees | 2 | 2 | 0 |
| standing committees | 2 | 2 | 0 |
| trade fair | 2 | 2 | 1 |
| refugee response | 2 | 2 | 0 |
| heart disease | 3 | 1 | 1 |
| violence against women | 1 | 1 | 0 |
| women and girls | 2 | 2 | 0 |
| excess industrial capacity | 1 | 2 | 1 |
| water resources | 4 | 1 | 0 |
| trading partners | 0 | 1 | 1 |
| party alliance | 0 | 4 | 4 |
| us president | 3 | 4 | 1 |
| finance minister | 2 | 2 | 1 |
| fuel prices | 0 | 1 | 1 |
| readymade garments | 2 | 1 | 0 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batches 1 + 2. Nothing was
invented — each phrase occurs in real newspaper text on at least two days.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a wider pool.
  In that case v1 fallback still publishes an edition.
- After this top-up the recurring fresh pool is 25 (10 old + 15 new);
  today's run burns 10, so a today-like tomorrow has about 15 — still
  below the comfortable line. The daily top-up still matters, and
  tomorrow morning will very likely need another one. The pool depends
  heavily on the 28/29 Nov stories carrying over.
- Several hits are the same article carried over two days
  (parliamentary/standing committees, refugee response, violence
  against women, women and girls, water resources: one story on
  27+28 Nov; trading partners, party alliance, fuel prices: tariff /
  hunger stories on 28+29 Nov; finance minister, readymade garments:
  one story on 27+28 Nov). Same reasoning as 24–30 Nov: kept because
  each is a core exam phrase, not a story-specific name.
- "us president" and "finance minister" are titles, kept on the same
  precedent as "deputy speaker" (29 Nov batch). "trade fair" occurs
  only inside "trade fair grounds"; "water resources" only inside
  "Water Resources Minister"; "refugee response" only inside "Rohingya
  refugee response" — kept because each is a standard exam term on its
  own, same precedent as "cabinet committee" / "trade bloc".
- "export promotion" also qualified (2/2/0) but was left out: its only
  hits are inside the institution name "Export Promotion Bureau". It
  can be mined another day if it appears standalone.
- New phrases have no curated collocations in rules/enrichment.json, so
  Step 10 falls back to the defaults ("News and formal writing" /
  "Common in BCS/Bank English…"). That does not block the gate. Same
  limit as batches 1 + 2.
- Story-specific names were deliberately left out (awami league,
  health services dghs, nvidia ceo jensen huang, donald trump as a
  name, ganges water sharing as a treaty fragment, shahiduddin
  chowdhury anee, unfinished gogol novel). Near-duplicates of bank
  phrases were also left out (direct procurement method, humanitarian
  assistance programme, minimum wage board — longer forms of bank
  phrases; last year, previous fiscal year — generic time phrases).
- Alternates that qualified on only 1 day this morning and can be mined
  another day: status quo (2/0/0), high court order (2/0/0), ai systems
  (3/0/0), ai models (2/0/0). Research centre, early warning and large
  industries did not occur at all in this window.

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json /home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json.bak-2026-11-30
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/sarangsho-plus/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/sarangsho-plus/engine-v2/rules/phrase-bank-additions-2026-11-30-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 197 -> 212 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-30`.
