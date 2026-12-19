# Revised morning top-up cron bodies — Phase 2 (DRAFT, not applied)

**Status:** draft for the parent to apply after verification. Do NOT apply
to the live crons from here. These bodies replace
`sarangsho-plus-word-bank-topup` (07:15) and
`sarangsho-plus-phrase-bank-topup` (07:00).

**What changed vs the current bodies (and why):** Edition 24 (30 Nov 2026)
printed all 20 words blank (no IPA, synonyms, antonyms, collocations,
word family) because the 30-word batch added 29 Nov went into
`vocab_bank.json` with no matching entries in `rules/enrichment.json`.
The old bodies said "curated enrichment may be left for Step 10's
defaults" — that is the gap. The new bodies make enrichment part of
the same run: `tools/enrich_topup.py draft` builds an entry for every
new word/phrase (free dictionary APIs + verbatim story collocations,
never invented), the agent hand-checks the draft, and `apply` REFUSES
to write the bank unless every new entry has an enrichment entry
(complete, or explicitly gap-flagged with the reason, recorded in the
report). A blank field is then always a recorded gap, never silent.

**Paths:** the bodies below use the unified engine copy
(`~/workspace/nirjas-engine-next/engine-v2/`, the repo layout). Until
the daily 08:00 run switches to that copy, use
`~/workspace/sarangsho-plus/engine-v2/` instead — same files, same
commands. Do not run the top-up against both copies on the same
morning.

---

## 1. Word bank top-up (07:15 Asia/Dhaka, id `sarangsho-plus-word-bank-topup`)

Daily morning top-up of the Nirjas v2 word bank, so the 08:00 daily
engine run has enough fresh words (it needs 20 fresh words per
edition; the bank was 311 words on 30 Nov 2026). Rudro authorised
this standing rule as part of the 2026-11-30 engine improvement
go-ahead ("Go on. Do your best.") — no further tap is needed for the
top-up itself.

Work in `~/workspace/nirjas-engine-next/engine-v2/` (see Paths note
above for the pre-switch directory). Each morning before the 08:00 run:

1. Check the fresh-word pool: run Step 10's matching (headline + fact
   quotes + article body, as `step10_vocab.py:build_vocab` does) over
   the kept-story text of the last 3 days
   (`engine-v2/runs/YYYY-MM-DD/items-*.json`) against the current bank
   (`rules/vocab_bank.json`) and the used-before list
   (`load_previous_headwords` for today's date). Fresh = occurs in
   recent kept stories and never used in any earlier edition.
2. If the recurring fresh pool is already comfortable (about 20 or
   more words that recurred on at least 2 of the last 3 days), add
   nothing and stay silent.
3. If it is thin, mine ~10–15 new single words the same way the
   29 Nov batch of 30 was mined: each must occur verbatim in a
   headline or fact quote on at least 2 of the last 3 days; standard
   BCS/Bank exam vocabulary only (advanced Latinate words like the
   ones actually tested — see
   `~/workspace/pyq-bank/analysis/exam-vocabulary.json` for the tested
   set), never story-specific names; not in the bank, not used in any
   earlier edition. Headwords in base form (the validator requires
   base forms). Each entry gets a checked Bangla meaning and a
   one-line English definition in the exact bank format — the Phase 0
   enrichment standard. Nothing invented: every word must be traced
   to real newspaper text.
4. Save the draft as `rules/word-bank-additions-YYYY-MM-DD-DRAFT.json`
   plus a short `-APPLY.md` note (counts per day, why these, honest
   limits) so the addition is auditable.
5. **Enrich in the same run (Phase 2 — this step is mandatory, not
   optional).** Draft enrichment for every new word:
   ```
   python3 tools/enrich_topup.py draft --kind words \
     --draft rules/word-bank-additions-YYYY-MM-DD-DRAFT.json \
     --story-dirs runs/<3 most recent dates> \
     --out rules/enrichment-additions-YYYY-MM-DD.json
   ```
   The draft uses the Free Dictionary API (IPA + synonyms) and
   Datamuse (synonyms/antonyms, word-family existence check), and
   collocations are verbatim windows from the recent kept stories —
   never invented. Hand-check the draft before applying: the Bangla
   phonetic is derived from the IPA and is approximate, and any
   collocation that reads as site chrome must be fixed or dropped
   (dropping leaves the field empty WITH a gap flag — that is
   allowed, inventing a replacement is not). If a word's enrichment
   cannot be derived, leave its fields empty WITH the gap flag the
   tool writes (`enrichment_gap`) — never invent.
6. Apply bank + enrichment together (the tool refuses when any new
   word lacks an enrichment entry):
   ```
   python3 tools/enrich_topup.py apply --kind words \
     --bank-draft rules/word-bank-additions-YYYY-MM-DD-DRAFT.json \
     --enrichment-draft rules/enrichment-additions-YYYY-MM-DD.json \
     --report rules/word-bank-additions-YYYY-MM-DD-APPLY.md
   ```
   The tool backs up both files first
   (`vocab_bank.json.bak-YYYY-MM-DD-words`,
   `enrichment.json.bak-YYYY-MM-DD`), dedupes by lowercase headword,
   and verifies afterwards: total count went up by the number added,
   no duplicate headwords, every entry has bn and definition, every
   new word has an enrichment entry. Re-read the bank fresh at apply
   time — the phrase top-up may have just updated it.
7. Never touch anything else: no edition files, no gate or threshold
   changes, no live sync, no app code. Do not lower the 20-word gate.

Stay silent in chat on a normal top-up. Message the user only if the
pool is still thin after adding (fewer than 10 recurring fresh words,
so today's v2 run may still fail), if the top-up itself failed, or if
any new word was applied gap-flagged (list the word and the missing
fields) — then say plainly what happened and that the v1 fallback
will still publish an edition.

---

## 2. Phrase bank top-up (07:00 Asia/Dhaka, id `sarangsho-plus-phrase-bank-topup`)

Daily morning top-up of the Nirjas v2 phrase bank, so the 08:00 daily
engine run has enough fresh phrases. Rudro approved this standing
rule on 2026-11-20 ("keep adding each morning") — no further tap is
needed for the top-up itself.

Work in `~/workspace/nirjas-engine-next/engine-v2/` (see Paths note
above for the pre-switch directory). Each morning before the 08:00 run:

1. Check the fresh-phrase pool: run Step 10's matching (headline +
   fact quotes + article body, as `step10_vocab.py:build_vocab` does)
   over the kept-story text of the last 3 days
   (`engine-v2/runs/YYYY-MM-DD/items-*.json`) against the current bank
   (`rules/vocab_bank.json`) and the used-before list
   (`load_previous_headwords` for today's date). Fresh = occurs in
   recent kept stories and never used in any earlier edition.
2. If the recurring fresh pool is already comfortable (about 20 or
   more phrases that recurred on at least 2 of the last 3 days), add
   nothing and stay silent.
3. If it is thin, mine ~10–15 new phrases the same way batch 2 was
   mined: each must occur verbatim in a single headline or fact quote
   on at least 2 of the last 3 days; standard BCS/Bank exam phrases
   only, never story-specific names; not in the bank, not used in any
   earlier edition. Each entry gets a checked Bangla meaning and a
   one-line English explanation in the exact bank format
   `{p, bn, explanation, type: "Noun phrase"}` — the Phase 0
   enrichment standard. Nothing invented: every phrase must be traced
   to real newspaper text.
4. Save the draft as `rules/phrase-bank-additions-YYYY-MM-DD-DRAFT.json`
   plus a short `-APPLY.md` note (counts per day, why these, honest
   limits) so the addition is auditable.
5. **Enrich in the same run (Phase 2 — mandatory).** Phrase
   enrichment is straightforward: collocations from verbatim story
   windows, usage from the phrase's domain. Draft them:
   ```
   python3 tools/enrich_topup.py draft --kind phrases \
     --draft rules/phrase-bank-additions-YYYY-MM-DD-DRAFT.json \
     --story-dirs runs/<3 most recent dates> \
     --out rules/enrichment-additions-YYYY-MM-DD.json
   ```
   Hand-check the draft (usage label, collocation windows) before
   applying. A phrase with no story collocation keeps empty
   collocations WITH the gap flag — never invent one.
6. Apply bank + enrichment together:
   ```
   python3 tools/enrich_topup.py apply --kind phrases \
     --bank-draft rules/phrase-bank-additions-YYYY-MM-DD-DRAFT.json \
     --enrichment-draft rules/enrichment-additions-YYYY-MM-DD.json \
     --report rules/phrase-bank-additions-YYYY-MM-DD-APPLY.md
   ```
   Backups first (`vocab_bank.json.bak-YYYY-MM-DD`,
   `enrichment.json.bak-YYYY-MM-DD`), dedupe by lowercase phrase,
   verify afterwards: total count went up by the number added, no
   duplicates, every entry has bn and explanation, every new phrase
   has an enrichment entry. Note: the word top-up uses the `-words`
   backup suffix; never overwrite its backup.
7. Never touch anything else: no edition files, no gate or threshold
   changes, no live sync, no app code. Do not lower the 10-phrase gate.

Stay silent in chat on a normal top-up. Message the user only if the
pool is still thin after adding (fewer than 10 recurring fresh
phrases, so today's v2 run may still fail), if the top-up itself
failed, or if any new phrase was applied gap-flagged (list the phrase
and the missing fields).

---

## Verification of this draft (Phase 2, 30 Nov 2026)

- `tools/enrich_topup.py audit` on the current banks: 311/311 words
  fully enriched (0 gaps); 212/212 phrases enriched after the one-off
  phrase fill (was 76/212, 136 missing) — verified through Step 10's
  own `_phrase_enrichment` (0 empty collocations).
- Draft path tested on two novel words (`resilience`, `scrutiny`):
  IPA + synonyms + word family + story collocations all filled from
  the free APIs + recent kept stories; Bangla phonetic approximate
  (hand-check required — see the draft's provenance note).
- Apply refusal tested: a bank draft whose word has no enrichment
  entry is refused (exit 2, nothing written). Apply happy path
  tested on an already-present entry (311 -> 311, 0 added, backups
  written, verification passed).
- The 136 phrase entries added in the one-off fill are auto-drafted
  (provenance says so) — they are verbatim story windows, chrome
  filtered, but not yet hand-checked like the 30 Nov word additions.
  The hand-check of those 136 is outstanding work for the parent to
  schedule; it does not block the top-up change.
