# bn_sense gate wiring — 2026-12-19 (Job 1)

Hard stop for NEW editions only. Archive editions are never scanned
by the gate, so Nov 1–Dec 7 garble cannot block a new edition.

## Design

1. **Repair loop (convert)** — `convert_to_app.py`: before the
   per-story quality check, `bn_sense_gate.repair_bn_story()` deletes
   flagged template sentences from BN prose/what_happened, removes
   flagged key_fact/recall pairs (EN pair too), replaces a flagged
   one_liner from the summary, refills emptied fields/key_facts from
   the surviving summary, and deletes the EN summary sentence whose
   number was orphaned (EN/BN parity). Nothing is rewritten/invented.
   Unrepairable (garbled headline, emptied summary) →
   `story_quality_problems()` reports severe flags → existing
   drop-and-replace from the keep pool. Cross-story R4 duplicates:
   later news story dropped + CA renumbered before LM/MCQs (never
   editorial, never below floor 12).
2. **Hard stop (gate)** — `publish_v2.py` check 12 (BN overlay, still
   16 checks total) runs the checker on the **staged data+bn pair for
   --date only**; severe > 0 fails the gate; checker error fails
   closed (like check 16). Gate failure flows into existing
   nirjas-run tiers: standard-15 retry from cached articles, then
   tier-1 re-convert, then tier-2 fallback.
3. **Severity / threshold 0 severe.** Severe = R2/R3/R4/R5 anywhere +
   R1 in BN story fields. Advisory (reported, never blocking) =
   R1 inside `learning_module` (quoted English: 'House of the
   Nation', "সঠিক উত্তর: World।") and R2-editorial-stub (honest
   placeholder, no replacement editorial exists). Calibration:
   hand-repaired canonical Dec 8–17 = 0 flags; Dec 18 = 11 flags,
   all advisory, 0 severe. No clean edition has a severe flag, so
   no non-zero allowance is justified. Garbled Dec 17 (original)
   measured 27 flags.
4. **Escape hatch** — `NIRJAS_BN_SENSE=advisory` makes loop+gate
   report-only (operator decision, logged). Default hard. Exists so
   a checker defect at 08:00 can never miss an edition.
5. **Crash fix** — `nirjas-run.py run_cmd()` never accepted the
   `env_extra` its callers pass; every convert/gate call raised
   TypeError. Tomorrow would have crashed before publishing. Fixed
   + regression test.

Drop-only was measured first and rejected: Dec 17 expanded
23 stories/60 severe → 8 stories, pool exhausted, convert dead on
MCQ count (11 < 13). Repair-first is what makes hard-stop safe.

## Dry-run evidence (scratch only; no publish/sync/live changes)

Expanded target 30, replayed from cached articles/bodies.
"Before" = same run artifacts converted with
`NIRJAS_BN_SENSE=advisory` (no repair/drop); "after" = hard mode.

| Date | Before | After (hard) | Gate |
|---|---|---|---|
| 2026-12-17 | 23 stories, 67 flags, **60 severe** | 16 stories, 1 flag, **0 severe** (1 editorial-stub advisory), 53 repair actions | **16/16** |
| 2026-12-18 | 21 stories, 23 flags, **16 severe** | 19 stories, 7 flags, **0 severe** (6 LM-R1 + 1 stub advisory), 32 repair actions | **16/16** |

Gate check 15 note: with the default `app/assets/editions` dir it
fails on missing archive bn files (Dec 14/15/18 absent there —
pre-existing lag, unrelated to the staged edition). With
`editions/` as both validator trees the staged editions are
validator-clean and the gate is 16/16. Whoever runs tomorrow
should confirm the app-editions dir the cron passes is current.

Eye-read sample (Dec 17 after): CA01 "জুলাই-নভেম্বরে রপ্তানি আয়
১০.১৫ বিলিয়ন ডলারে দাঁড়িয়েছে। নভেম্বরে পোশাক রপ্তানি ৪.৬১%
বেড়েছে।" CA02 "এডিপি থেকে ভর্তুকিতে সরানো হবে ৬০,০০০ কোটি
টাকা।" Clean, complete sentences. Honest limit: some repaired
summaries are thin (Dec 18 CA02 second sentence "সংশ্লিষ্ট
কর্তৃপক্ষ প্রথম ৫ অনুমোদন করেছে।" — grammatical, vague). Repair
deletes garble; it does not add substance.

Standard-15 fallback dry-run (Dec 17, NIRJAS_STORY_TARGET=15):
15 stories, 1 flag, 0 severe, gate 16/16. The fallback shape
passes clean on the worst recent day, so expanded failure ->
standard retry is a real safety net, not a hope.

## Tests

- `engine-v2/tests/test_bn_sense_gate.py` — ALL PASS (garble severe,
  canonical Dec 8–18 zero severe, severity classes, convert
  drop/repair/advisory, gate check 12 fail/pass, run_cmd env fix).
- `test_publish_v2.py` — 1 failure, pre-existing in backup
  ("both scratch index.json files identical"); Nov 15 fixture now
  correctly fails check 12 (137 bn_sense flags on its garbled
  Bengali), tally expectation updated 14/16 → 13/16.
- `test_content_gate.py`, `test_adopt_2026_12_19.py` — PASS.

## Files changed

- NEW `engine-v2/bn_sense_gate.py` (classification, repair, reports)
- `engine-v2/convert_to_app.py` (repair loop, cross-story R4,
  quality problems, BN key_facts/what_happened floors)
- `engine-v2/publish_v2.py` (check 12 hard stop + title)
- `nirjas-run.py` (run_cmd env_extra crash fix, docstring)
- `tools/bn_sense_check.py` (docstring only; rules unchanged)
- NEW `engine-v2/tests/test_bn_sense_gate.py`;
  `engine-v2/tests/test_publish_v2.py` (expectations)
- This file. No archive edition or old-error file touched.
