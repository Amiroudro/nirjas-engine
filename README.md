# Nirjas Engine — current working engine (handover 2026-12-19)

[19 December upgrade report, test results and release checklist](RELEASE_2026-12-19.md)

This is the **real, working** Nirjas daily newspaper-study edition engine, pushed
2026-12-19 at Rudro's explicit order so GPT Codex (or any collaborator) can work
with it completely. It replaces/coexists with earlier experimental code in this
repo; where they conflict, **this tree is the truth**.

Companion repos:
- App: `Amiroudro/nirjas-app` (Flutter, package `com.nirjas.app`, v1.7.1-4022)
- Live editions + APK releases: `Amiroudro/nirjas-editions`
  (Pages: https://amiroudro.github.io/nirjas-editions/editions/index.json)
  Edition JSON is NOT duplicated here; that repo is the publishing truth.

## What it does
Every morning it collects Bangladeshi + world news from ~55 publishers
(46 collecting as of 2026-12-19; see `docs/publisher-routes-2026-12-19/`),
selects exam-relevant stories for BCS/Bank job preparation, composes English +
Bengali study editions (stories, vocabulary words, phrases, MCQs, revision),
runs a 19-check publish gate (check 19 duplicate-sections advisory, ADR-0009), and publishes to `nirjas-editions`.

Current edition shape: **30 stories / 20 words / 10 phrases / 25 MCQs / 5 revision**.
2026-12-19 edition: 30 stories, gate 16/16 (see
`engine-v2/runs/2026-12-19/RUN_REPORT.md`).

## How to run
- Entry point: `nirjas-run.py` (one engine; orchestrates collect → decide →
  facts → check → style → page → questions → study → convert → gate → publish).
- Daily schedule: **08:00 Asia/Dhaka** cron. Phrase top-up 07:00, word top-up
  07:15 (standing rules — see `WORD_TOPUP_CRON_BODY.md`).
- Python venv used in production: `~/workspace/venvs/sarangsho-plus/bin/python`
  (any Python 3.12 with the stdlib works for most steps; check imports).
- Key modules (`engine-v2/`):
  - `step1_collect.py` … `step10_vocab.py` — pipeline steps
  - `run_v2.py` — v2 orchestration incl. maybe-pool promotion
  - `maybe_promotion.py` — promotes maybe-pool articles (Bengali-first) when the
    keep pool is too small to reach 30 stories
  - `convert_to_app.py` — converts page → app edition JSON (EN + BN overlay)
  - `sentence_composer.py` — EN↔BN sentence/headline composition
  - `bn_sense_gate.py` + `tools/bn_sense_check.py` — Bengali-sense checker
  - `publish_v2.py` — 19-check publish gate
  - `cross_day_guard.py` — cross-day repeat guard (same-URL always stale;
    predating article never an update; lakh/crore scale numerals;
    Bengali-keyword cross-language matching; Dec 23–24 fixes,
    tests `tests/test_p2_cross_day.py` 15/15)
  - `cross_source.py`, `route_health.py`, `fetch_guard.py`,
    `rights_registry.py` — advisory corroboration, route health, fetch
    discipline, rights registry (0 approved; no permission on record)
  - `rules/` — vocab bank, phrase bank, knowledge/enrichment data, registries
  - `tests/` — test suites (bn_sense gate, content gate, adoption, story count)

## Non-negotiable rules
- **Gate is 19/19 or it does not publish** (check 19 advisory). Never loosen the gate silently;
  gate changes need Rudro's explicit approval.
- **Bengali-sense hard stop:** any severe flag in a new edition fails check 12
  (archive never scanned). Repair-first loop deletes/replaces garble; fallback
  tiers: expanded → standard-15 → tier 1 → tier 2. Emergency escape hatch
  `NIRJAS_BN_SENSE=advisory` exists for checker defects only. See
  `BN_SENSE_GATE_2026-12-19.md`.
- **No invented content:** no fabricated facts, numbers, examples, sources, or
  permission documents. Summaries are the engine's own, with attribution/links;
  banner images are source og:image hotlinks, never copied/hosted.
- **Honest counts, never pad:** story target 30, honest range 12–50; fewer
  real stories beats padded junk. Words follow Rudro's gate (exam_hits>0 keep;
  TOP_1500 kill; TOP_3000 demote only on hard sense or zipf<4.6).
- **No bot-protection bypass:** honest identification, robots respected
  (per-host crawl-delay), no UA spoofing/CAPTCHA solving/proxy rotation.
  Blocked publishers stay honestly blocked.
- **Publishing automation:** GitHub workflows in this repo are DISABLED and
  must stay disabled unless Rudro explicitly says otherwise. Nothing here may
  auto-publish to `nirjas-editions` without his explicit say-so. One engine
  publishes at a time.
- **Secrets never in repo:** no keystore, credentials, tokens, .env.

## Original handover limits (2026-12-19, before this upgrade)
- Convert success ~20%: 30 stories reached via pool scale + headline
  fallbacks + maybe-promotion, not composer quality. English-source Bengali is
  template-grade and needs an eye-read/hand-repair pass before claiming clean.
- Bengali scoring cap in step 3 (BN keep pool starved) and near-singleton
  story clustering are the next root fixes.
- The handover publisher omitted payload hashes. This revision adds both
  hashes to newly published index entries.
- 4 headline-only publishers staged disabled; 5 honestly blocked; 3 stale;
  1 dead (The Business Post). See publisher routes report.
- Archive Bengali repair: Nov 7–13 done (449→0 flags); Nov 1–6, Nov 14–30,
  Dec 1–7 remain (~582 flags).

## Excluded from this push
Run artifacts (`engine-v2/runs/` raw articles/clusters, except the Dec 19 run
report), proof/backfill scratch, edition JSON (live in `nirjas-editions`),
`.bak-*` files, caches, binaries. Sync metadata excluded.

## Article knowledge links

See [the 22 December 2026 upgrade notes](KNOWLEDGE_2026-12-22.md) for sources, feature changes, matching rules and replay results.
