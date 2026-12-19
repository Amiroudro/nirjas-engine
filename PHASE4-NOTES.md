# Phase 4 Notes — Learning Loop + Contract + Green Tests

## What Phase 4 built (all inside `~/workspace/nirjas-engine-next/`)

### 1. Learning loop — `engine-v2/learning_loop.py` + `rules/learning_corrections.json`
Honest scope: there is no server and no reader analytics, so the loop
learns ONLY from (a) correction records, (b) the PYQ calibration,
(c) gate failure history. It does NOT invent reader statistics.
- Fixed schema: id, date, title, what_was_wrong, where, fix,
  rule_implied {kind, rule}, regression_test {file, name}, status,
  applied_in. `validate_record()` rejects a record with no regression
  test, or a duplicate id on ingest (`--ingest FILE`).
- `run_regression()` runs `python3 tests/test_phase4.py --test <name>`
  (env NIRJAS_LOOP_DATE); pass = exit 0 + `PASS <name>` in output.
  (Fixed during this phase: the check looked for `"PASS  <name>"` —
  two spaces — which could never match; now one space.)
- `verify_all(run_dir)` writes `learning-loop-<date>.json`; run_v2
  calls it after the content gate. A failure is reported, never fatal
  to the edition.
- 4 seeded corrections, all status "verified", all regression tests
  passing: GDP forecast-as-fact (Edition 20 CA11), Edition 24 blank
  words, a290 "2025"→"202" (`_make_what`), a317 "11-party"→value 11.
- What it CANNOT learn yet + the app-feed PROPOSAL (app reports
  aggregate open/finish/bookmark/MCQ counts per edition/story/
  question id; no per-user identity, no free text) are documented in
  the module docstring and in the corrections file note.

### 2. Contract — `engine-v2/contract.py` + `CONTRACT.md`, version 1
- `CONTRACT_VERSION = 1`, stamped into every converted `data-*.json`
  by `convert_to_app.py` (plus additive `bank2026` field).
- `validate_contract(data, bn)` names the breaking field (missing/
  wrong contract_version, missing story/MCQ fields, counts mismatch,
  bad image_url, learning-module keys out of order/changed, mcqs != 25,
  options keys != A/B/C/D, correct not in options, bank2026 shape,
  BN overlay mismatches incl. english_fallback_allowed not False,
  BN story ids != EN ids, BN MCQ keys != 1–25).
- publish_v2 check 15 runs it on staged data+bn; a broken edition
  fails the gate with the field named. Proved by test_phase4
  (valid passes; removed contract_version / reordered module keys /
  24 MCQs / BN fallback allowed all fail naming the field).
- Versioning rules in CONTRACT.md: breaking change → bump + app
  update; additive optional key → no bump, documented same day.
  Proposals (NOT shipped): merge the three GK sections into one
  `background` (breaking, 11→9 keys, needs Rudro); per-reader
  learning feed; Bank 2026 questions in the app UI.

### 3. Phase 3 carry-forwards — all done
- (a) Cross-language event dedupe — NEW `event_fingerprint.py`:
  fingerprint = (country, event-kind, edition date); country in EN
  and BN (~40 countries); kinds narrow: election, treaty, summit,
  disaster, central-bank; Bangladesh excluded (same-script clustering
  already handles domestic duplicates). No country or no kind → no
  fingerprint, never deduped on a guess. `dedupe_ranked` runs after
  ranking, before the balance cap (freed slot goes to the next ranked
  story); deduped items join the maybe list; page records
  `cross_language_deduped` and `distinct_events`. Phase 3's 30 Nov
  page held BOTH a984 (Bangla) and a122 (English) Spain election;
  the Phase 4 replay must hold one (see PHASE4-PROOF.md).
- (b) Topic-lexicon fixes in `step3_decide.py` + RULES.md:
  foreign-parliament guard (mirrors the foreign-court guard);
  record-vote guard ("record vote"/"রেকর্ড ভোট" is a ballot count,
  never a sports record or a Proposal-1 first/record signal);
  "official"/"government" added to the record exclusions; foreign
  elections routed to INT-REL Strong ("foreign election"); NEW score-3
  rule 7 — election term + result word in the headline, number + date
  in the article → score 3 (INT-REL foreign / BD-GOV Bangladeshi).
  Rule 7 is checked BEFORE the Strong-headline gate in `_score3`
  (a "by-election" headline carries no Strong term at all).
  Inflection fix: `_has_any_term` (ASCII word-boundary, Bangla
  substring) — step3's matcher missed inflected Bangla ("স্পেনে" did
  not match "স্পেন"); `_has_bd_marker` / `_has_foreign_anchor` use it.
  INT-REL Support gained election/vote/voter/parliament terms and
  BD-GOV Support gained vote/ভোট so verifiability can find real
  sentences (the synthetic "foreign election" term alone produced
  zero verifiable sentences and demoted a984 to maybe).
  Judgement recorded: a1396 (Taliban ban on women's names in
  official records) now rejects — the record fix removed its only
  score path. If Rudro wants Taliban/Afghanistan policy covered, that
  is a lexicon decision for him, not a silent re-add.
- (c) Step 4 compound modifiers (`step4_facts.py`):
  `_is_compound_modifier` skips a number glued to a letter by "-"
  ("11-party", "5-year") as a VALUE; numbers still count for sentence
  scoring. Proved by test_phase4 (no fact value 11 or 5; real values
  200 crore / 12 sectors still extracted).
- (d) Bodies cache (`step1_collect.py`, `run_v2.py`):
  `save_bodies_cache` / `load_bodies_cache`, file
  `runs/<date>/bodies-cache-<date>.json`, {id: {body_text, body_error,
  source, url, fetched_at}}; load applies only same-URL entries.
  `fetch_bodies_for_mains` skips prefilled bodies AND prefilled
  errors; `ok` counts only articles WITH a body (fixed the over-count
  the skip change would have caused). run_v2 Step 1b loads before
  fetching, saves after; stats gain `from_cache` / `cached_articles`.
- (e) GK file grown, NOT merged: `rules/gk_knowledge.json` 1 → 5
  entries (version 2): adp (kept), bangladesh-bank, imf, bcs,
  monetary-policy. Every fact verified against a named source before
  writing; every entry cites sources on its facts. IMF member count
  deliberately NOT stated (sources disagree 190 vs 191 after
  Liechtenstein joined Oct 2024). `find_gk_entry` changed ALL-keywords
  → ANY-keyword match. Merge proposal (three GK sections → one
  `background`) is in PHASE4-PROOF.md for Rudro — NOT done unilaterally.

### 4. Bank 2026 generators
- Curated base `rules/banking_knowledge.json` — 23 entries, every one
  a REAL question from a 2026 bank preliminary paper (BB AD 2026,
  11 Bank SO 2026, 11 Bank SO May 2026), stem + options verbatim,
  key as published. Exclusions recorded in the file note: SWIFT
  full-form (paper prints two identical options A and B);
  collecting-banker question (source option C literally reads
  "bearer [word redacted in source fetch]" — must NOT be filled in by
  guess); "bank draft is not a negotiable instrument" (paper key
  conflicts with standard treatment — doubtful key); SLF rate,
  e-loan refinancing rate, stimulus-package amount, 4% lending-deposit
  spread (time-bound policy numbers). Dated entries keep dates in the
  stem. Stems use curly apostrophes exactly as in the sources.
- `banking_knowledge.py`: `load_kb`, `kb_entry_by_id`,
  `banking_questions(kb, limit=2, date, used_ids)` — deterministic
  date-hash rotation; canonical key-first options (key at ক);
  why_wrong key text has NO numbers (the content gate checks numbers
  in the key's why_wrong against the KB entry); each MCQ carries
  `kb_source` {entry_id, paper, subject}, kind "banking". Emits 0
  when the base is empty — never faked.
- `step8_questions.py`: `data_sufficiency_question_for_item`
  (variants "compare" / "value"), `data_interpretation_question_for_item`
  (three same-unit verified numbers, "which is largest?"), both kind
  "bank2026", is_analysis True, NOT SRS, NOT part of the converted 25.
  Guards inherited from the Phase 3 reasoning MCQ: same non-empty unit,
  distinct values, ordinals excluded, quotes verbatim in the body,
  score-3 items only. Documented in code: series / coding / direction /
  syllogism / critical-reasoning forms CANNOT be built honestly from a
  news story (they need premises/arguments a story does not carry) —
  NOT faked.
- `content_gate.py`: `_check_mcqs` now checks groups mcq / analytical /
  reasoning / bank2026 / banking; qid regex extended with ds\d+|di\d+;
  NEW `_check_banking_mcq`: stem must match the KB entry stem verbatim,
  key option must be the KB entry's key option, numbers in stem + key
  option + key's why_wrong must appear in the KB entry text.
- `run_v2.py`: Step 8 builds `all_bank2026` + `all_banking`, saves them
  in `questions-<date>.json`, stats `bank2026` / `banking`.

### 5. Green tests (run 2026-11-30, venv python, from engine-v2/)
- test_step2 9/0 · test_step3 PASS · test_step456 87/0 ·
  test_step789 149/0 · test_step10 PASS · test_content_gate PASS ·
  test_publish_v2 PASS · test_run_v2_daily 38/0 ·
  test_learning_module PASS · test_phase4 37/37 (NEW).
- test_step789 pinned: the fallback snapshot is now the DEFAULT
  (live fetch only with NIRJAS_LIVE_TEST=1). The count variance is
  explained: the coordinator's 149 = fallback snapshot; the Phase 3
  builder's 259 = a live-fetch day with more RSS items. With the pin,
  the count is stable at 149 across runs (verified twice).
- test_step1: INCONCLUSIVE — runs a real live fetch for 2026-11-14;
  produced no output in 120 s on this VM (live fetches time out here,
  same as the Jugantor blindness). Left failing with this named
  reason, never hidden. No other suite depends on it.
- test_phase4.py fixes found during its own first run (all fixed in
  the test or the code, none silently dropped): learning_loop
  double-space PASS check; content_gate returns a dict (failures under
  ["failures"], pass under ["passed"]); extract_facts returns a dict
  {"facts": [...]}; fingerprint(item, date) / build_page(date, items)
  argument order; DS/DI/banking MCQs use "key" (Bengali ক) not
  "correct"; load_bodies_cache returns (n_body, n_error); GK entries
  cite sources per-fact, not top-level.

## Files changed / added in Phase 4
New: engine-v2/event_fingerprint.py, engine-v2/learning_loop.py,
engine-v2/contract.py, engine-v2/CONTRACT.md,
engine-v2/banking_knowledge.py, engine-v2/rules/banking_knowledge.json,
engine-v2/rules/learning_corrections.json, engine-v2/tests/test_phase4.py.
Modified: engine-v2/step3_decide.py, engine-v2/step4_facts.py,
engine-v2/step1_collect.py, engine-v2/step7_page.py,
engine-v2/step8_questions.py, engine-v2/run_v2.py,
engine-v2/content_gate.py, engine-v2/convert_to_app.py,
engine-v2/publish_v2.py, engine-v2/learning_module.py
(find_gk_entry only), engine-v2/rules/gk_knowledge.json,
engine-v2/rules/RULES.md, engine-v2/tests/test_step789.py.
Sync batch: repo-sync-batches/paths-p4-batch1.txt (23 paths,
NUL-separated, same format as the p3 batch files). No repo sync
attempted (per instructions — two earlier attempts timed out/were
killed; head still 8b7c43b9).

## Open flags carried forward (do NOT decide)
- NEW-EDU re-added per Phase 0 calibration, reversing Rudro's
  2026-11-14 "No Need" — needs his confirmation.
- Auto-publish grant says 15/15, reviewer "auto-15/15"; gate is now
  16 checks — needs his confirmation it covers 16/16.
- Jugantor blindness (66 would-have-keeps/day, 0/407 fetchable from
  this VM) — needs a different network path, not a scoring change.
- GK merge decision (three sections → one `background`) — proposal in
  PHASE4-PROOF.md, needs Rudro.
- Edition 20 GDP repair still awaits his tap (repair brief ready).
- a1396 (Taliban official-records policy) now rejects — lexicon
  decision for Rudro if he wants it covered.
