# Word-bank top-up — 25 Nov 2026 (DRAFT — NOT applied)

Status: **DRAFT, awaiting Rudro's tap.** Nothing in `vocab_bank.json`
has changed. This is the word-bank equivalent of the phrase batches
(19/20 Nov): 30 checked words, ready to apply before tomorrow's
08:00 run if Rudro picks option (a) — grow the word bank.

Bank today: 281 words. After applying: **281 → 311 words**.

## Why a top-up today

Edition 19 (25 Nov) fell back to v1: v2 found only 11 fresh words
against 20 needed — 196 of the 207 bank words in today's stories
were already used in earlier editions. There is no morning top-up
for words like there is for phrases.

Measured with the used-set as of tomorrow (26 Nov, i.e. everything
used in any edition up to and including 25 Nov), running Step 10's
own `build_vocab` on each of the last 3 days' final items:

| day's stories | fresh words picked, bank as-is | with this batch |
|---|---|---|
| 23 Nov | 5 | **20 / 20** |
| 24 Nov | 5 | **20 / 20** |
| 25 Nov | **0** | **20 / 20** |

On a today-like day tomorrow, v2 finds **0 fresh words** without
this batch — it will fail again, and the day falls back to v1.
With the batch, all three test days fill the full 20-word slot.
(The 23/24 Nov baselines of 5, not 40/28, are because the used-set
here is as of 26 Nov, so those days' own picked words count as used —
the same framing as the phrase top-up pool checks.)

## Why these 30

Mined the same way the phrase batches were mined: every one occurs
in real newspaper text (headline + fact quotes + body of the v2
final items) on **all 3 of the last 3 days**, with a valid example
sentence containing the exact headword (Step 10's own rule — a word
with no exact-form example is dropped by the engine). None is in
the bank, none was used in any earlier edition (checked against
`load_previous_headwords("2026-11-26")`, 598 used headwords), none
is a story-specific name. All are standard BCS/Bank exam words.
Counts below are items per day with a valid exact-form example
(Step 10 semantics: `_word_re` match + `_find_example`).

| word | pos | diff | 23 Nov | 24 Nov | 25 Nov |
|---|---|---|---|---|---|
| crisis | Noun | Intermediate | 16 | 18 | 19 |
| trade | Noun | Basic | 9 | 9 | 11 |
| justice | Noun | Intermediate | 8 | 10 | 5 |
| finance | Noun | Basic | 8 | 8 | 4 |
| growth | Noun | Basic | 8 | 5 | 6 |
| risk | Noun | Basic | 7 | 9 | 11 |
| trial | Noun | Intermediate | 1 | 4 | 5 |
| record | Noun | Basic | 6 | 19 | 9 |
| draft | Noun | Intermediate | 7 | 7 | 3 |
| capital | Noun | Intermediate | 8 | 7 | 5 |
| exchange | Noun | Basic | 5 | 7 | 7 |
| operation | Noun | Basic | 5 | 10 | 12 |
| negotiation | Noun | Intermediate | 9 | 11 | 3 |
| security | Noun | Basic | 7 | 12 | 9 |
| industry | Noun | Basic | 6 | 7 | 11 |
| investment | Noun | Intermediate | 5 | 13 | 8 |
| development | Noun | Basic | 9 | 13 | 15 |
| research | Noun | Basic | 6 | 7 | 7 |
| financial | Adjective | Intermediate | 8 | 9 | 9 |
| economic | Adjective | Intermediate | 7 | 9 | 9 |
| average | Adjective | Basic | 6 | 6 | 6 |
| annual | Adjective | Basic | 4 | 4 | 6 |
| human | Adjective | Basic | 4 | 5 | 3 |
| responsible | Adjective | Intermediate | 3 | 8 | 10 |
| limit | Verb | Intermediate | 12 | 15 | 13 |
| maintain | Verb | Intermediate | 4 | 13 | 12 |
| remain | Verb | Basic | 23 | 19 | 22 |
| affect | Verb | Intermediate | 4 | 6 | 5 |
| reach | Verb | Basic | 10 | 16 | 15 |
| fail | Verb | Basic | 10 | 13 | 8 |

Each entry carries a checked Bangla meaning and a one-line English
definition, in the exact bank format ({w, bn, def, diff, pos}),
same standard as Phase 0. Difficulty follows the bank's own
calibration (everyday words Basic, formal/exam words
Intermediate). Nothing was invented — each word was checked
against a real example sentence from the newspaper text before
drafting. Verified with the engine's own functions
(`_word_re` + `_find_example` on `items-2026-11-2{3,4,5}.json`),
then confirmed end-to-end by running `build_vocab` with the
augmented bank: 20/20 words on all three days.

## Honest limits

- **This batch buys about 1–2 days, not a fix.** Tomorrow's run
  burns 20 of these 30. The day after, only ~10 new words remain
  plus the old bank's ~0–5 fresh — so v2 will likely fail again
  on 27 Nov unless the top-up keeps coming each morning. The
  durable fix is the second half of option (a): a daily 07:00
  word top-up, same as the phrase one. Without it, this is a
  one-day rescue.
- Recurrence is not guaranteed: tomorrow's stories are collected
  at 08:00. A quiet news day could still fall short of 20, even
  with a wider pool. In that case v1 fallback still publishes an
  edition.
- Example quality varies — Step 10 takes the first hit's example,
  so two words may surface with weak examples: `record` can come
  with a sports-ticker fragment ("Simeone sets LaLiga win record
  with Atletico…"), and `limit` with an adjective form ("limited
  effectiveness"). The words themselves are correct and frequent;
  the examples are real newspaper text, just not always clean
  sentences. Same class of wart as existing bank words.
- `exchange` is defined in the generic sense ("giving one thing
  and receiving another") because its examples include "Foreign
  Exchange Policy Department" as well as stock-market use.
- New words have no curated enrichment in `rules/enrichment.json`
  (no IPA, synonyms, antonyms, collocations) and no v1 archive
  record, so Step 10 falls back to the defaults. That does not
  block the gate. Same limit as phrase batches 1 + 2.
- Deliberately left out: function words (following, including,
  several), names/places (hasina, dhaka, india), and words whose
  base form is already in the bank or used before — checked
  including irregular forms (`admitted` → `admit` is already in
  the bank; `committed` does not match the engine's verb regex
  for `commit`, so `commit` was dropped as fragile; `hold` was
  dropped — its examples are masthead fragments).

## Alternates that also qualified (for the next top-up)

All verified 3-day, not in bank, never used: toll, warming,
fossil, intelligence, artificial, initiative, percent, number,
period, group, press, plan, rise, schedule, sign, begin, die,
kill, mount, rule, issue (noun), death, attack, resident, crore,
joint, final, total, private, humanitarian, military, chief.

## Apply (backs the bank up first)

```bash
cp /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json /home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json.bak-2026-11-25-words
python3 - <<'EOF'
import json
bank_path = "/home/hatch/workspace/nirjas/engine-v2/rules/vocab_bank.json"
draft_path = "/home/hatch/workspace/nirjas/engine-v2/rules/word-bank-additions-2026-11-25-DRAFT.json"
bank = json.load(open(bank_path))
add = json.load(open(draft_path))
have = {e["w"].lower() for e in bank["words"]}
bank["words"].extend([e for e in add if e["w"].lower() not in have])
json.dump(bank, open(bank_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("words now:", len(bank["words"]))
EOF
```

Expected result: 281 -> 311 words. Rollback: restore from
`vocab_bank.json.bak-2026-11-25-words`. Apply any time before the
08:00 run on 26 Nov for it to help Edition 20 (the earlier the
better — the phrase top-up runs at 07:00, so applying alongside
it keeps the morning routine in one place).
