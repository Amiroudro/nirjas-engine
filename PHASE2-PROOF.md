# Phase 2 — Side-by-side proof

One engine (`nirjas-run.py`), replayed on real collected data, against the
live published editions. All commands run with
`~/workspace/venvs/sarangsho-plus/bin/python` from
`~/workspace/nirjas-engine-next/`. All publishes went to scratch dirs under
`proof/` — never to the live editions or the live engine. Logs are kept in
`proof/*.log`; quotes below are copied from them.

Live baseline (re-checked from `~/workspace/sarangsho-plus/`):

- **Edition 24, 2026-11-30 (live):** collected 1583; decisions keep 119 /
  maybe 329 / reject 1007; page 15 stories; words 20; phrases 10; revision
  5; Q&A 400; MCQ raw 138; SRS 538; editorial filled ("A generation growing
  up online", The Financial Express); gate 15/15; longest-correct 2/25.
  Words had IPA 0/20 (the blank-words bug); phrases collocations 2/10.
- **2026-11-29 (live):** collected 1472; keep 110 / maybe 288 / reject 953;
  page 15; words **1** ('endure'); phrases 10; revision 5; Q&A 386; MCQ raw
  139; SRS 525; editorial filled. A v1-fallback publish day (v2 gate failed
  on words). Bank at the time: 281 words, 197 phrases.

## 1. Main path, 2026-11-30 — run C4 (final code)

Command:

```
~/workspace/venvs/sarangsho-plus/bin/python nirjas-run.py --date 2026-11-30 \
  --reuse-articles --auto-publish --inject-convert-failure \
  --editions-dir proof/editions-2026-11-30 \
  --app-editions-dir proof/app-editions-2026-11-30 \
  --tracker-md proof/tracker-2026-11-30.md > proof/run-C4-convert-injection.log 2>&1
# EXIT: 0
```

This run is BOTH the main-path proof and the convert-injection proof (see
§3). The main pipeline ran first with the final code (both §5 fixes in),
then the injected converter crash, then tier-1 recovery. The main edition
itself (before injection) is the comparison below — the recovery re-ran
convert/export on the same artefacts and published the same edition.

Re-checked from the published scratch file
`proof/editions-2026-11-30/data-2026-11-30.json` vs the live file:

| | Live Edition 24 | New engine (C4) |
|---|---|---|
| Collected / decisions | 1583; 119 / 329 / 1007 | 1583; 119 / 329 / 1007 (identical) |
| Page stories | 15 | 15 (14/15 same headlines; 1 marginal swap: "Overdue export bills surge at six state banks" in, "46th BCS: 1,416 candidates appointed to cadres" out — body re-fetch variance at the 15th rank) |
| Words | 20 | 20, identical set (one rank-order swap: 'trade' moved up) |
| Phrases | 10 | 10 (9/10 same; 'trade fair' in, 'import duties' out — body re-fetch variance) |
| Revision | 5 (decision, expect, data, factory, market) | 5, byte-identical to live |
| Q&A / MCQ raw / SRS | 400 / 138 / 538 | 405 / 143 / 548 (re-fetch variance) |
| Editorial | filled | filled, same headline |
| Convert self-checks | 23/24 live (needed a hand repair on CA05 '768') | **24/24** |
| Gate | 15/15 | **15/15**, longest-correct 2/25 (live 2/25) |
| Words with IPA | 0/20 | **20/20** |
| Words with synonyms / collocations | — | 20/20 / 20/20 |
| Phrases with collocations | 2/10 | **10/10** |
| Status / index / tracker | published, 30 entries, 6/7 | published, 30 entries, 6/7 |

RUN_REPORT (`engine-v2/runs/2026-11-30/RUN_REPORT.md`): "Gate: 15/15 pass
(after tier-1 recovery); published", "Fallback: tier 1 recovery:
convert/export re-run from surviving artefacts after main convert failure",
"Exit code: 0 (published (tier-1 recovery))". No fallback key on the
edition (`engine: v2`); no `*-fallback` run dir exists.

## 2. Main path, 2026-11-30 — run A3 (pre-fix code, supporting evidence)

Same command without `--inject-convert-failure`
(`proof/run-A3-2026-11-30.log`, exit 0, no fallback dir):

- Collected 1583; decisions identical (119 / 329 / 1007); page 15 story IDs
  identical and in the same order; word set identical (one rank swap);
  revision identical; editorial identical; phrases 9/10 same.
- Q&A 399 vs live 400; MCQ raw 142 vs 138; SRS 541 vs 538 (re-fetch
  variance). Convert 24/24; gate 15/15; longest-correct 1/25 (live 2/25).
- Enrichment better than live: words IPA 20/20 (live 0/20), synonyms 20/20,
  collocations 20/20; phrases collocations 10/10 (live 2/10).

Note: A3 ran before the two fixes in §5. C4 (§1) is the main-path proof
with the final code; A3 is retained as supporting evidence. The fixes only
change behaviour for glued decimals ("52.62million") and for dump-quotes
(>500 chars) / >2 missing numbers — neither case occurred in A3's
artefacts (A3's convert already passed 24/24).

## 3. Failure injection — converter crash (runs C, C2, C3, C4)

Same command as §1. Four attempts, each teaching something:

- **C (first):** tier-1 re-convert failed counts — words 12, not 20.
  Cause (found, not guessed): replay B had overwritten
  `runs/2026-11-29/vocab-2026-11-29.json` with 20 words, so the 30 Nov
  dedupe set grew by 16 overlapping words. Tier 2 then ran: v1 collector
  yielded 10 articles (0 kept) → 0 items. Exit 1. Lesson recorded: replay
  runs must not overwrite the run history later replays depend on; the
  29 Nov dir was restored from `proof/orig-2026-11-29/`.
- **C2:** tier-1 re-convert failed 23/24 on the learning-module shape:
  "CA05: mcq_practice[3] correct answer '৫২' does not trace to the story".
  Tier 2 then published a stale-batch edition (29 Nov articles as a
  30 Nov edition), gate 15/15, exit 0, honestly labelled
  `engine: nirjas-fallback`, `fallback: {reason: INJECTED FAILURE...,
  path: stale-batch, stale_from: 2026-11-30}`. This run exposed the
  decimal-glue bug fixed in §5 and proved tier 2 end-to-end.
- **C3:** tier-1 recovery succeeded (convert 24/24, gate 15/15) but the
  publish was BLOCKED by the double-publish guard: "editions/index.json
  already has an entry for 2026-11-30 -- refusing to publish twice.
  Nothing written." Cause: the scratch-reset script filtered on
  `e.get('date')`; the index key is `edition_date`. Proof-harness bug, not
  an engine bug — the guard did its job. Exit 1.
- **C4 (final, §1):** tier-1 recovery succeeded and published the main
  edition, exit 0. The intended outcome, demonstrated: honest report of
  the injected failure, explicit tier-1 recovery with reason, still a
  publishable day, no silent fallback.

## 4. Failure injection — collector returns nothing (runs D, D2)

Command:

```
~/workspace/venvs/sarangsho-plus/bin/python nirjas-run.py --date 2026-12-01 \
  --inject-collect-failure --auto-publish \
  --editions-dir proof/editions-2026-11-30 \
  --app-editions-dir proof/app-editions-2026-11-30 \
  --tracker-md proof/tracker-2026-11-30.md > proof/run-D2-collect-injection.log 2>&1
# EXIT: 1
```

Log (`proof/run-D2-collect-injection.log`):

```
[nirjas-run] main path failed: INJECTED FAILURE (test flag --inject-collect-failure): main collector returns nothing
[fallback] v1 collector: 11 articles
[fallback] v1 batch too thin (11 < 12) -- trying the most recent good batch
[fallback] reusing STALE batch from 2026-11-30 (1583 articles) -- reported as stale, not fresh
[convert] ... only 2 phrases -- need 10 (Step 10 target 20/10/5); phrase bank exhausted, convert stopped before building MCQs
```

Fallback edition (`engine-v2/runs/2026-12-01-fallback/edition-2026-12-01.json`,
re-checked): `engine: nirjas-fallback`, `fallback: {reason: INJECTED
FAILURE..., path: stale-batch, stale_from: 2026-11-30}`; collected 1583;
decisions 119 / 329 / 1007; page 15 items; vocab **12 words / 2 phrases /
5 revision** (matched 214, deduped 202 → 12 fresh words; matched 74,
deduped 72 → 2 fresh phrases — the 30 Nov edition had already used the
fresh pool). Convert stopped on counts; no gate review; nothing published.

RUN_REPORT (`engine-v2/runs/2026-12-01/RUN_REPORT.md`): "Engine path: main
(v2) FAILED; fallback (nirjas-fallback)", "Collected: 1583 articles; keep
119 / maybe 329 / reject 1007", "Vocabulary: 12 words / 2 phrases /
5 revision (target 20/10/5)", "Published: NO -- not published -- no path
produced a gate-passing edition", "Exit code: 1", "Failures on record: MAIN
PATH FAILED: ... / FALLBACK GATE FAILED: no gate review -- convert",
"What is still needed: Operator step needed: paste today's articles
(engine-v1/paste/paste-<date>.md) and run the v1 prompt path ..., or fix
the failing stage and re-run nirjas-run.py."

This is the honest limit, demonstrated, not hidden: the fallback is
attempted and recorded, not promised. A stale batch one day after a full
edition cannot refill the word/phrase pool — the dedupe pool is the
binding constraint. Exit 1 with a named operator step is the correct
outcome for that day, not a silent publish of a short edition and not a
gap day with no report.

## 5. Fixes found by the proof runs (all in the shipped code)

1. **Step 6 quote-numbers, constrained** (`engine-v2/step6_style.py`):
   the original fix appended every number present in a fact's verified
   quote but missing from its line. On a dump-quote (Step 4 occasionally
   stores a whole article paragraph as one fact's quote) that produced
   12-number soup in one line. Now: only quotes ≤ 500 chars contribute,
   at most 2 numbers per line. The Edition 24 CA05 '768' case still works
   (quote is one sentence, missing numbers [11, 768]). Verified on the
   a060 fact: line 1 ends "(১১; ৭৬৮)", line 2 "(৭৬৩; ২৮.৫)", line 3
   "(১০; ২০২৬)" — max 2 appended, no soup.
2. **Learning-module decimal glue** (`engine-v2/learning_module.py`,
   `_quote_numbers`): body text writes "$52.62million" (no space). The
   number regex rejected "52.62" (followed by "m") and fell back to "52",
   so the Tier 3a cloze blanked only "52" and the answer '৫২' could not
   trace to the verified value '৫২.৬২'. The tokeniser now extends over
   ".<digits>" when it follows immediately. Unit-checked:
   `_quote_numbers("$52.62million in 2021, $72.33million in 2020")` →
   `[(52.62, '52.62', ...), (72.33, '72.33', ...)]`, no "52" split.
   Convert on the failing C2 artefacts went from 23/24 to **24/24**
   with only this change.
3. **v1-batch acceptance 10 → 12** (`engine-v2/nirjas_fallback.py`): the
   gate floor is 12 page items and a page item needs a distinct kept
   article, so a batch of fewer than 12 articles can never clear the
   gate. A thin v1 batch now falls through to the stale batch instead of
   wasting a full pipeline run. (D2: v1 yielded 11 → stale batch.)
4. **RUN_REPORT counts from the fallback edition** (`nirjas-run.py`): when
   the main path dies before producing an edition, the report's count
   lines read "?" — they now fill from the fallback edition's stats.
   (D2 report shows the real 1583 / 119-329-1007 / 12-2-5.)

## 6. Earlier proof runs (kept in the log, superseded by §1–§4)

- **Run A** (first 30 Nov replay): main convert failed 21/24 — counts
  (revision 1/5: the copy lacked the vocab history) — then tier-2
  stale-batch publish. Led to copying the live vocab history
  (2026-11-14–28 vocab files + `_scratch-unit-fix`) into the copy.
- **Run A2** (after the history copy): main convert failed 23/24 on
  "BN summary numbers preserved — CA05 '768'" (twice: main + tier-1),
  then tier-2 stale-batch publish. Led to the Step 6 fix in §5.1.
- **Replay B** (2026-11-29, `--reuse-articles --no-fallback`, exit 1):
  collected 1472 = live; decisions identical; page 13/15 story IDs
  identical (live-only a054, a978; new-only a004, a047 — body re-fetch
  variance); words 20/20 in replay vs live 1/20 — **not** a faithful
  shortfall reproduction, because the bank had grown from 281 words
  (live, 08:00 29 Nov) to 311 (replay, incl. the 30-word batch added
  later on 29 Nov); phrases 10/10; revision 5/5; Q&A 389, MCQ raw 140,
  SRS 529. Convert failed 23/24 on a latent check: "learning_module v2
  shape — CA08: revision.flashcards has 2 cards, need 3-5". Exit 1,
  honest report, nothing published. The CA08 latent issue is a found
  issue for Phase 3/4 (see PHASE2-NOTES.md).

## 7. Test suites (re-checked, pre-existing failures)

`test_step3` PASS. `test_step456`: 85 PASS, 0 FAIL. `test_step789`:
243 PASS, 0 FAIL. `test_step10` PASS. `test_step2`: 9 passed, 0 failed
(real-batch check skipped — no 14 Nov articles file in the copy at that
time). `test_publish_v2`: 5 failures, all the 15 Nov gate reproduction at
14/15 (check 15 fails: the staged 15 Nov data file predates `image_url` —
0/15 stories carry it). `test_run_v2_daily`: 35 passed, 3 failed, same
root cause (check 15; validator also flags one_liner CA12–14 on the stale
staged file). `test_learning_module`: fails on missing
`runs/2026-11-17/page-2026-11-17.json` (fixture gap). `test_step1`:
inconclusive (timed out on live fetches). Verified by running the same
two suites in the LIVE directory: identical failures (35 passed / 3
failed; 5 failures). Pre-existing stale-fixture failures, NOT caused by
Phase 2 changes.

## 8. Caveats, stated plainly

- Body re-fetch variance: replaying the same collected articles re-fetches
  bodies live, so scores, the 15th story, one phrase, and Q&A/MCQ/SRS
  counts move slightly between runs. The comparison above is on counts
  and sets, not byte identity — the engine is deterministic given the same
  bodies, not given the same article list.
- Replay B's word count is not comparable to live (bank state changed
  between the live run and the replay).
- Runs A/A2/C/C2/C3 published stale 29 Nov news as a 30 Nov edition into
  scratch — honestly labelled fallback/stale, never live. That is the
  fallback working, not a clean day.
- The 15 checks verify form, not content against sources (Edition 7
  lesson). Every auto-publish report says so.
