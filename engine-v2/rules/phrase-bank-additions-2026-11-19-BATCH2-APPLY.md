# Phrase-bank additions, batch 2 — DRAFT, ready to apply (19 Nov 2026)

Status: NOT applied. The live bank `vocab_bank.json` is untouched (still 68 phrases).
Batch 1 (`phrase-bank-additions-2026-11-19-DRAFT.json`, 15 phrases) is also still
unapplied. Rudro's yes is the only thing needed; apply batch 1 first, then batch 2,
any time before the 08:00 Dhaka run on 20 Nov.

## Why a second batch

The 09:59 message on 19 Nov said batch 1 would give "exactly 10, no margin".
That count was quote-only. Re-running Step 10's own code
(`step10_vocab.py:build_vocab`) on the real 19 Nov items — headline + fact
quotes + article body, the exact text Step 10 searches — gives a different,
better picture, and the simulation reproduces the real 19 Nov run exactly
(bank only: fresh pool 8, selected 8, same 8 phrases as `runs/2026-11-19/vocab-2026-11-19.json`).

Fresh-phrase pool (bank phrases occurring in that day's kept stories and never
used in any earlier edition), by day and by bank:

| day | bank only (68) | + batch 1 (83) | + batch 1 + 2 (107) |
|---|---|---|---|
| 17 Nov | 13 | 27 | 51 |
| 18 Nov | 9 (failed) | 24 | 48 |
| 19 Nov | 8 (failed) | 21 | 45 |

Batch 1 alone would have passed on both 18 and 19 Nov (pools 24 and 21, not 10).
But the margin is still thin in the sense that matters for tomorrow: the
19 Nov phrases are now burned — re-running the same 19 Nov stories as a
proxy for 20 Nov, with the used-set now including 19 Nov, gives:

| proxy 20 Nov (19 Nov stories) | fresh pool | selected |
|---|---|---|
| bank only | 0 | 0 |
| + batch 1 | 13 | 10 |
| + batch 1 + 2 | 37 | 10 |

So batch 1 alone leaves 13 recurring phrases on a today-like day; the two
batches together leave 37. That is the margin batch 2 buys. It is still not
a guarantee — tomorrow's stories are collected at 08:00 and could be quieter
— but 37 recurring phrases is a much wider pool than 13.

## Why these 24

Mined from the kept-story text (headline + fact quotes + body) of 17, 18 and
19 Nov, then filtered the way Step 10 filters: not in the bank, not in batch 1,
and never used in any earlier edition (checked with
`load_previous_headwords("2026-11-20")`, which already includes the 19 Nov
v1 and v2 vocab). Every one of the 24 occurs verbatim in a single headline or
fact quote on **all three days** — the counts below are per-day occurrences in
headline + fact quotes (body hits are extra):

| phrase | 17 Nov | 18 Nov | 19 Nov |
|---|---|---|---|
| world bank | 3 | 10 | 5 |
| power plant | 8 | 9 | 2 |
| national grid | 4 | 7 | 6 |
| commerce minister | 9 | 2 | 2 |
| warning signal | 4 | 2 | 5 |
| south china sea | 3 | 3 | 3 |
| grid connection | 3 | 3 | 2 |
| development programme | 3 | 3 | 1 |
| developed countries | 3 | 2 | 2 |
| general assembly | 2 | 2 | 3 |
| air pollution | 1 | 2 | 3 |
| civil war | 2 | 2 | 3 |
| fossil fuel | 4 | 2 | 2 |
| regulatory authority | 2 | 2 | 2 |
| international crimes | 3 | 3 | 1 |
| secondary education | 1 | 1 | 2 |
| foreign affairs | 2 | 2 | 2 |
| planning minister | 2 | 1 | 1 |
| data centres | 3 | 1 | 1 |
| chief guest | 2 | 1 | 2 |
| international convention | 1 | 2 | 2 |
| mineral resources | 1 | 1 | 1 |
| national parliament | 1 | 1 | 1 |
| air defence | 2 | 3 | 1 |

Every entry carries a checked Bangla meaning and a one-line English
explanation, in the exact bank format ({p, bn, explanation, type:
"Noun phrase"}), same standard as Phase 0 / batch 1. Nothing was invented —
each phrase occurs in real newspaper text on all three days.

## Honest limits

- Recurrence is not guaranteed: tomorrow's stories are collected at 08:00.
  A quiet news day could still fall short of 10, even with a pool of 37 on a
  today-like day. In that case v1 fallback still publishes an edition.
- New phrases have no curated collocations in rules/enrichment.json, so Step 10
  falls back to the defaults ("News and formal writing" / "Common in BCS/Bank
  English…"). That does not block the gate. Same limit as batch 1.
- Weakest recurrences: south china sea, mineral resources, national
  parliament, air defence, planning minister each occur in only 1 item on
  19 Nov (but on all three days). They were kept because they are standard
  BCS/Bank phrases, not story-specific names.
- This does not end the daily question by itself: the bank still burns about
  10 phrases per new-engine day. Batches 1 + 2 together buy several days of
  runway; the standing rule (keep adding checked phrases each morning) is
  still the only option that ends the daily asking.

## Apply (after batch 1; backs the bank up first)

```bash
cp /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json.bak-2026-11-19
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
for draft_path in [
    "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-19-DRAFT.json",
    "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-19-BATCH2-DRAFT.json",
]:
    bank = json.load(open(bank_path))
    add = json.load(open(draft_path))
    have = {p["p"].lower() for p in bank["phrases"]}
    bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
    json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(draft_path.split("/")[-1], "-> phrases now:", len(bank["phrases"]))
EOF
```

Expected result: 68 -> 83 -> 107 phrases. Rollback: restore from
`vocab_bank.json.bak-2026-11-19`.
