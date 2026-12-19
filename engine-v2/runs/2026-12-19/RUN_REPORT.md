# Nirjas run report — 2026-12-19 (nirjas-run.py, one engine)

- Engine path: main (v2)
- Collected: 2705 articles; keep 55 / maybe 421 / reject 1886
- Page items: 29 (floor 12, target 30 total, ceiling 50); Q&A 308, MCQ 95 raw, analytical 2, reasoning 2, SRS cards 403
- Vocabulary: 20 words / 10 phrases / 5 revision (target 20/10/5)
- Editorial slot: filled: Policies on paper, poison in the air: Who are we deceiving?
- Stale sources (35): Bing News: Bangladesh bank, Bing News: Bangladesh education jobs, Google News: Bangladesh, Google News: Bangladesh economy, Google News: Bangladesh politics, Google News: Bangladesh bank, Google News: Bangladesh education jobs, Google News: site:thedailystar.net, Google News: site:tbsnews.net, Google News: site:dhakatribune.com, Google News: site:thefinancialexpress.com.bd, Prothom Alo English, Daily Star sitemap 2026, Daily Star section: Bangladesh, Daily Star section: Business, Daily Star section: World, paste, DROPPED: The Daily Star RSS, DROPPED: TBS RSS, DROPPED: Dhaka Tribune /feed, DROPPED: New Age, DROPPED: The Daily Observer, DROPPED: BSS, DROPPED: Kaler Kantho, DROPPED: Ittefaq, DROPPED: Financial Express sitemap, DROPPED: Daily Star sitemap index, DROPPED: Bangladesh Pratidin, DROPPED: Samakal, DROPPED: Bonik Barta, DROPPED: Bangla Tribune (direct), DROPPED: Jago News 24 (direct), DROPPED: UNB (direct), DROPPED: BSS (direct), DROPPED: New Age (direct)
- Gate: 16/16 pass (engine v2; failing: none; longest-correct: Definition (Rudro 2026-11-15): unique longest, all-equal questions excluded: 0/25 PASS. Worded rule (ties count): 9/25 (nos [14, 16, 17, 18, 19, 20, 21, 24, 25]); validator first-max-wins: 1/25; strict-longest: 0/25.); published
- Cross-source advisory (never blocks): {'corroborated': 8, 'conflict': 2, 'single-source': 19, 'unconfirmed': 0}
- Route health: None
- Fallback: none
- Published: YES -- auto-15/15 (Rudro's rule 2026-11-15)
- Exit code: 0 (published)
- Sync: NOT done by nirjas-run -- sync is a separate browser step; after publish, sync and verify the live index.

## Honest limit of the gate

Checks 1-15 verify form; check 16 (Phase 3) verifies content against quoted sources (Edition 7 lesson: a wrong MCQ once auto-published; Edition 20 lesson: an IMF forecast stated as fact). A 16/16 auto-publish still needs a human spot-check of figures and MCQ answers against their sources.

## Operator repair note (2026-12-19, before sync)
- First run failed at convert in expanded, standard-15 and tier-1 shapes: only 7 phrases (need 10) — phrase bank exhausted (115 matched, 108 previously used, phrases never repeat). Phrase top-up applied: 45 real phrases occurring in today's kept articles added to rules/vocab_bank.json (535 -> 580, backup vocab_bank.json.bak-2026-12-19-topup).
- Step 1b body fetch took 3,336s: robots crawl-delay (TBS 236 mains, NewsBangla24 87, Bangladesh Post 12, all 10s spacing) was serialised through one global lock in common.robots_wait. Fixed to per-host locks; a delayed host still spaces its own fetches.
- Check 16 initially failed on a115, a story dropped at convert and not in the edition. publish_v2 check 16 now scopes content-gate failures to stories in the converted edition (unknown/MCQ ids still block).
- After 16/16 publish, eye-read found template Bengali headlines/summaries (e.g. CA01, CA04, CA09) and contaminated EN summaries despite bn_sense 0 severe. Hand-repaired all 13 stories EN+BN from source bodies (repair_dec19.py, Dec 17/18 pattern), re-gated 16/16, eye-read clean, regenerated PDF/XLSX, then synced. Converted stories 13 (target 30 not reached: Bengali composer drops).
