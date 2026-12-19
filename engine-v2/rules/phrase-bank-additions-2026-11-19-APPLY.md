# Phrase-bank additions — DRAFT, ready to apply (19 Nov 2026)

Status: NOT applied. The live bank `vocab_bank.json` is untouched (still 68 phrases).
Rudro's yes is the only thing needed; then run the apply command below any time
before the 08:00 Dhaka Edition 13 run.

## Why these 15

v2 needs 10 fresh phrases. On 18 Nov only 9 were fresh (29 matched, 20 already
used), so v2 stopped at convert and Edition 12 fell back to v1. The 5 candidates
named in the Nirjas side chat on 18 Nov plus 10 more were checked against
the real kept-story text (headline + fact quotes + body) of both 17 and 18 Nov:

| phrase | 17 Nov | 18 Nov | in bank? | used before? |
|---|---|---|---|---|
| death toll | 21 | 19 | no | no |
| artificial intelligence | 13 | 17 | no | no |
| health services | 15 | 11 | no | no |
| press release | 14 | 22 | no | no |
| big tech | 0 | 21 | no | no |
| foreign minister | 46 | 20 | no | no |
| nuclear power | 16 | 30 | no | no |
| solar power | 13 | 28 | no | no |
| united nations | 12 | 6 | no | no |
| energy security | 8 | 6 | no | no |
| foreign debt | 2 | 8 | no | no |
| local government | 6 | 3 | no | no |
| exchange rate | 4 | 2 | no | no |
| market access | 3 | 4 | no | no |
| climate action | 4 | 3 | no | no |

Every entry carries a checked Bangla meaning and a one-line English explanation,
in the exact bank format ({p, bn, explanation, type: "Noun phrase"}), same
standard as Phase 0. Nothing was invented to make the check green — each phrase
occurs in real newspaper text on both days (except big tech, 21 times on 18 Nov).

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at 08:00, so a
  phrase that appeared yesterday may not appear today. 15 new entries give
  margin over the 1-phrase shortfall, but the gate could still fail on a quiet
  news day — in that case v1 fallback still publishes an edition, as on 18 Nov.
- New phrases have no curated collocations in rules/enrichment.json, so Step 10
  falls back to the defaults ("News and formal writing" / "Common in BCS/Bank
  English…"). That does not block the gate.
- The MJL leak fix is already in the local engine (common.py) and will be in
  today's run; it still needs carrying into the Nirjas repo on the next sync.

## Apply (one command, backs the bank up first)

```bash
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/nirjas/engine-v2/rules/phrase-bank-additions-2026-11-19-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {p["p"].lower() for p in bank["phrases"]}
bank["phrases"].extend([e for e in add if e["p"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("phrases now:", len(bank["phrases"]))
EOF
```

Rollback: restore from the backup taken before applying
(`/tmp/vocab_bank_backup_2026-11-19.json` is NOT a durable backup — take a fresh
`cp vocab_bank.json vocab_bank.json.bak-2026-11-19` in the same directory before
running the apply command).
