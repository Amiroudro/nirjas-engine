# Phase 2 notes — one engine

## What was built

`nirjas-run.py` (repo root) is the single entry point:

```
nirjas-run.py --date YYYY-MM-DD [--auto-publish] [--publish]
  [--reuse-articles] [--run-dir DIR] [--editions-dir DIR]
  [--app-editions-dir DIR] [--tracker-md FILE]
  [--learning-modules | --no-learning-modules] [--no-fallback]
  [--collect-attempts N] [--inject-collect-failure] [--inject-convert-failure]
```

Exit codes: 0 = published; 1 = stopped at the human gate (below 15/15, or
15/15 awaiting approval); 2 = failed with no edition. Runs with the
existing venv python (`~/workspace/venvs/sarangsho-plus/bin/python`),
stdlib + already-installed libs only. Writes `RUN_REPORT.md` +
`run-report-<date>.json` into the run dir. Never syncs (sync is a separate
browser step).

### One engine, one path

- `engine-v2/run_v2.py` refactored: `run()` does Step 1 (collect, with
  retries — `--collect-attempts`, default 3, delays 30s/60s; attempts in
  `stats["collect_attempts"]`, stale sources in `stats["stale_sources"]`;
  raises if still < 10 articles) and delegates to new
  `run_from_articles()` (editorial split + Steps 2–10 + edition file).
- Main path and fallback both run through `run_from_articles`, so a
  fallback edition is built by the same steps and the same gate.
- Edition carries `"engine": "v2"` or `"nirjas-fallback"`, plus
  `"fallback": {"reason", "path", "stale_from"}` when applicable.

### Fallback tiers (`engine-v2/nirjas_fallback.py`, `nirjas-run.py`)

- **Tier 1** — convert/export crash with a good surviving edition: re-run
  convert+export from the surviving artefacts. (Proven: run C4.)
- **Tier 2** — v1-collector rebuild: v1 `collect.py` subprocess into a
  scratch dir, mapped to v2 article shape, same Steps 2–10. The v1 batch
  is accepted only if it has ≥ 12 articles (the gate floor — a smaller
  batch can never clear it). If it is thinner, the most recent good batch
  is reused and flagged STALE with its date. (Proven: runs C2/A2
  published via stale-batch; run D2 showed the v1 batch at 11 falling
  through to the stale batch.)
- **Tier 3** — nothing publishable: exit 2 (or exit 1 with the edition
  existing but short) with a loud report naming the operator step (paste
  file / v1 Claude-pack path). Fallback is attempted and recorded, not
  promised: a stale batch one day after a full edition cannot refill the
  word/phrase pool (D2: 12 words / 2 phrases), so a short day ends
  honestly unpublished rather than silently short.

## Explicit rule changes (the only changes to gate/validator behaviour)

1. **Gate check 1** (`engine-v2/publish_v2.py`): accepts engine `"v2"` or
   `"nirjas-fallback"`, but a fallback engine FAILS check 1 unless
   `edition["fallback"]["reason"]` is non-empty. Review file records
   `engine` + `fallback`; tracker row and `tracker_record` record the
   fallback with its reason. All other 14 checks unchanged.
2. **Step 6 quote-numbers** (`engine-v2/step6_style.py`): the Bengali
   branch appends numbers present in a fact's verified quote but missing
   from its fact line, in Bengali digits (e.g. line ends "(১১; ৭৬৮)").
   Only quote numbers — never invented; Step 5 already verified the
   quote. Constrained after proof: only quotes ≤ 500 chars, at most 2
   numbers per line (dump-quotes produce soup otherwise). Limitation:
   only facts 1–2 reach the page's truncated fact lines, so numbers in
   facts 3–5 still cannot reach the Bengali summary.
3. **Learning-module decimal glue** (`engine-v2/learning_module.py`,
   `_quote_numbers`): a decimal glued to its unit ("$52.62million") is
   now tokenised as the full decimal, not split at the dot. Without this,
   the Tier 3a cloze blanked only "52" and the answer '৫২' could not
   trace to the verified value '৫২.৬২' (convert 23/24 → 24/24 on the
   failing artefacts).
4. **v1-batch acceptance 10 → 12** (`engine-v2/nirjas_fallback.py`):
   see tiers above.
5. **RUN_REPORT counts** (`nirjas-run.py`): when the main path dies
   before producing an edition, the count lines fill from the fallback
   edition's stats instead of reading "?".

## Plumbing (no behaviour change, needed for the single path)

- `convert_to_app.py`: `--editions-dir` flag + `convert(...,
  editions_dir=None)`.
- `export_app_format.py`: `--run-dir` flag; v1 import tries `engine-v1/`
  first, then `engine/`.
- `publish_v2.py`: editions/app-editions dirs threaded through
  `check_gate` / `check_15_validator` / `run_check` / `main --check`.
- `step1_collect.py`: `PASTE_DIR` tries `engine-v1/paste` first, then
  `engine/paste` (unified layout first).
- `tests/test_publish_v2.py`: v1 tracker path tries
  `engine-v1/runs/tracker.md` first, then `engine/runs/tracker.md`.
- `tools/validate_editions.py` + `tools/validate_editions_allowlist.json`:
  copied verbatim from the live engine so the gate can run in the copy.
- `nirjas-run.py` passes `--learning-modules` to the converter by default
  (the live 30 Nov run used it); `--no-learning-modules` opts out.

## Enrichment wired into the morning word top-up

Tool: `engine-v2/tools/enrich_topup.py` — subcommands `audit` / `draft` /
`fill-phrase-gaps` / `apply`. Sources are free, no key: Free Dictionary API
(IPA + synonyms) and Datamuse (syn/ant, word-family existence check);
collocations are verbatim windows from recent kept stories (quotes first,
bodies as fallback, chrome markers filtered). Bangla phonetic is derived
from IPA via a fixed phoneme table — approximate by construction, drafts
marked "hand-check required", provenance NEVER claims "hand-checked".
`apply` REFUSES (exit 2, nothing written) when any new bank word/phrase
lacks an enrichment entry; gap-flagged entries (empty fields +
`enrichment_gap` reason) are allowed and listed in the report. Step 10
ignores the extra `enrichment_gap` key.

- Audit 2026-11-30: bank words 311, enrichment 311, **word gaps 0**.
  Bank phrases 212, enrichment 76, **phrase gaps 136** (all MISSING ENTRY).
- One-off phrase fill: `fill-phrase-gaps` over live kept-story items
  files 2026-11-14–30 produced 136 phrase entries, 0 gap-flagged, 0
  chrome leftovers. Applied to the copy's `enrichment.json` (backup
  `enrichment.json.bak-2026-11-30-phase2`): now 311 words / 212 phrases.
  Re-audit: 0 word gaps, 0 phrase gaps. Verified through Step 10's own
  `_phrase_enrichment`: 0 of 212 phrases with empty collocations.
- The 136 phrase entries are auto-drafted (provenance "auto-drafted
  2026-11-30 — hand-check required") — verbatim story windows,
  chrome-filtered, but NOT yet hand-checked like the 30 Nov word
  additions. **Hand-check of those 136 is outstanding work to schedule;
  it does not block the top-up change.**
- Draft test on two novel words (`resilience`, `scrutiny`): both complete
  (IPA + synonyms + word family + story collocations).
- Apply refusal test: bank draft with `quixotic` and an empty enrichment
  draft → REFUSED, exit 2, nothing written. Happy-path test on
  already-present `crisis` → 311 → 311, +0, backups written, verification
  passed.
- Draft revised cron bodies in `WORD_TOPUP_CRON_BODY.md` (word 07:15,
  phrase 07:00) with mandatory `draft` → hand-check → `apply` flow.
  NOT applied to the live crons — the parent applies cron changes after
  verification. Paths note: use `~/workspace/nirjas-engine-next/engine-v2/`
  after the switch, `~/workspace/sarangsho-plus/engine-v2/` before it.

## Honest limits

- The v1 collector measured 7 articles on 2026-11-30 and 10–11 in the
  injection tests (Prothom Alo English the only fresh source; Daily Star
  fetch failed IncompleteRead, TBS 1 stale item, Dhaka Tribune 404, FE
  failed, New Age/Observer 403). Below the 12-story gate floor — a
  v1-collector rebuild alone cannot guarantee a publishable day. The old
  v1 publishable path needed the Claude pack (a human step).
- A stale-batch fallback one day after a full edition cannot refill the
  word/phrase pool (D2: 12/2/5). The fallback is attempted, not promised.
- The 15 checks verify form, not content against sources (Edition 7
  lesson). Every auto-publish report says so.
- Body re-fetch variance: replaying the same collected articles
  re-fetches bodies live, so scores, the 15th story, one phrase, and
  Q&A/MCQ/SRS counts move slightly between runs. Comparisons are on
  counts and sets, not byte identity.
- Step 6 fix only reaches facts 1–2 (truncated fact lines); numbers in
  facts 3–5 still cannot reach the Bengali summary.
- The Step 6 append can add a year/month token (e.g. "(১০; ২০২৬)") —
  honest numbers from the quote, but slightly noisy. Cosmetic; a future
  pass could skip 4-digit years.

## Found issues — for Phase 3 / Phase 4 (NOT fixed in Phase 2)

1. **Revision-words quirk** (`step10_vocab.load_previous_words`): returns
   after the FIRST non-empty vocab file in reverse-glob order, and
   `runs/_scratch-unit-fix/vocab-2026-11-15.json` sorts before all dated
   dirs (`_` > digits), so revision words silently always come from that
   stale 15 Nov scratch file (live 30 Nov revision words
   decision/expect/data/factory/market are from it). Not changed in Phase
   2 (it would change live behaviour); record it as a found issue.
2. **Replay B CA08 latent failure**: "learning_module v2 shape — CA08:
   revision.flashcards has 2 cards, need 3-5" — convert 23/24 on the
   29 Nov replay. The module-shape check is fetch-dependent (see §5.3
   fix for the decimal case); the revision.flashcards count path still
   needs a look.
3. **Stale test fixtures**: `test_publish_v2` (5 failures) and
   `test_run_v2_daily` (3 failures) fail on the staged 15 Nov data file
   (predates `image_url`); `test_learning_module` fails on a missing
   `runs/2026-11-17/page-2026-11-17.json`. Verified identical in the live
   directory — pre-existing, not caused by Phase 2.
4. **136 phrase enrichment entries need hand-check** (see above).
5. **Step 4 dump-quotes**: occasionally a whole article paragraph lands
   as one fact's quote (seen on a060 in run C2). Step 6 now guards
   against it, but the extraction itself is a Phase 3 robustness item.

## Repo sync list (after proof passes)

Sync only these to `Amiroudro/nirjas` via the GitHub connector's
`create_or_update_file` (check each file's current repo content/sha
first; do NOT touch `.github/workflows`):

- `nirjas-run.py`
- `engine-v2/run_v2.py`, `engine-v2/nirjas_fallback.py`,
  `engine-v2/publish_v2.py`, `engine-v2/convert_to_app.py`,
  `engine-v2/export_app_format.py`, `engine-v2/step1_collect.py`,
  `engine-v2/step6_style.py`, `engine-v2/learning_module.py`
- `engine-v2/tools/enrich_topup.py`
- `engine-v2/tests/test_publish_v2.py`
- `engine-v2/rules/enrichment.json` (+
  `engine-v2/rules/enrichment-additions-2026-11-30-phrases.json`)
- `PHASE2-NOTES.md`, `PHASE2-PROOF.md`, `WORD_TOPUP_CRON_BODY.md`
- `tools/validate_editions.py` + `tools/validate_editions_allowlist.json`
  only if the repo lacks them (verify first — do not overwrite newer repo
  copies blindly)

Do NOT sync: `proof/`, `editions/`, `app/`, run dirs, `.bak` files, or
any live data.
