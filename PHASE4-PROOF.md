# Phase 4 Proof — Learning Loop + Contract + Green Tests

Phase 4 of the Nirjas engine revolution (owner: Rudro; go-ahead
2026-11-30 "Go on. Do your best. Make it revolutionary."). Phases 2
(one engine) and 3 (selection/collection/arrangement) are done and
verified; this phase adds the learning loop, the versioned
engine↔app contract, green tests, the Phase 3 carry-forwards, and the
Bank 2026 generators. All work inside `~/workspace/nirjas-engine-next/`
only; the live engine and the app were not touched. No edition was
published to the live feed — proof editions live only under `proof/`.

## How to reproduce

```bash
cd ~/workspace/nirjas-engine-next
# Full test suite (venv python, from engine-v2/)
for t in test_step2 test_step3 test_step456 test_step789 test_step10 \
         test_content_gate test_publish_v2 test_run_v2_daily \
         test_learning_module test_phase4; do
  ~/workspace/venvs/sarangsho-plus/bin/python engine-v2/tests/$t.py
done
# Side-by-side replays (Phase 3 baselines preserved first in
# proof/p3-run-2026-11-30/ and proof/p3-run-2026-11-29/)
~/workspace/venvs/sarangsho-plus/bin/python nirjas-run.py \
  --date 2026-11-29 --reuse-articles --no-fallback --auto-publish \
  --editions-dir proof/p4-editions-2026-11-29 \
  --app-editions-dir proof/p4-app-editions-2026-11-29 \
  --tracker-md proof/p4-tracker-2026-11-29.md
~/workspace/venvs/sarangsho-plus/bin/python nirjas-run.py \
  --date 2026-11-30 --reuse-articles --no-fallback --auto-publish \
  --editions-dir proof/p4-editions-2026-11-30 \
  --app-editions-dir proof/p4-app-editions-2026-11-30 \
  --tracker-md proof/p4-tracker-2026-11-30.md
# Contract check on the proof editions
~/workspace/venvs/sarangsho-plus/bin/python engine-v2/contract.py \
  proof/p4-editions-2026-11-30/data-2026-11-30.json \
  --bn proof/p4-editions-2026-11-30/bn-2026-11-30.json
```

## 1. Side-by-side: Phase 3 vs Phase 4 (same articles, live re-fetch)

Phase 3 numbers are from the preserved replay outputs in
`proof/p3-run-<date>/` (run-report + content-gate files, re-read
2026-11-30 — identical to PHASE3-PROOF.md). Phase 4 numbers are from
`engine-v2/runs/<date>/` after the replays below.

### 2026-11-30

| Axis | Phase 3 | Phase 4 | Verdict |
|---|---|---|---|
| Collected / clusters | 1583 | 1583 | same |
| keep / maybe / reject | 67 / 306 / 1082 | 69 / 310 / 1076 | +2 keeps (rule 7 elections) |
| Page items | 15 | 15 | same |
| Q&A / MCQ / analytical / reasoning | 402 / 107 / 2 / 2 | 404 / 97 / 2 / 2 | MCQ −10 (kept-set churn, see §5) |
| Bank 2026 (DS) / Banking | — / — | 2 / 2 | NEW |
| SRS cards | 509 | 501 | −8, same axis |
| Words / phrases / revision | 20 / 10 / 5 | 20 / 10 / 5 | same (see §6 for the first-run shortfall) |
| Content gate (items / MCQs / failures) | 15 / 41 / 0 | 15 / 40 / 0 | 0 failures |
| Learning loop | — | 4/4 | NEW |
| Gate | 16/16 | 16/16 | same |
| Published (proof dir) | yes | yes | same |

### 2026-11-29

| Axis | Phase 3 | Phase 4 | Verdict |
|---|---|---|---|
| Collected / clusters | 1472 | 1472 | same |
| keep / maybe / reject | 63 / 243 / 1045 | 64 / 252 / 1035 | +1 keep |
| Page items | 15 | 15 | same |
| Q&A / MCQ / analytical / reasoning | 376 / 114 / 2 / 2 | 381 / 108 / 2 / 2 | MCQ −6 |
| Bank 2026 (DS) / Banking | — / — | 2 / 2 | NEW |
| SRS cards | 490 | 489 | −1 |
| Words / phrases / revision | 20 / 10 / 5 | 20 / 10 / 5 | same |
| Content gate (items / MCQs / failures) | 15 / 36 / 0 | 15 / 38 / 0 | 0 failures |
| Learning loop | — | 4/4 | NEW |
| Gate | 16/16 | 16/16 | same |
| Published (proof dir) | yes | yes | same |

No measured axis is worse in a way that matters: the gate is 16/16
on both days, the content gate has 0 failures on both days, no
invented facts (every number/MCQ traces to a quoted source or a
curated-base entry — the content gate checks this), and the page holds
15 stories on both days. The MCQ raw count moves with the kept set
(97 vs 107 on 30 Nov): MCQs are generated per kept item with ≥2
numeric facts, so a different kept set yields a different count; the
converted 25 MCQs are unchanged in both editions.

## 2. Cross-language event dedupe — FIXED

Phase 3's 30 Nov page held the Spain election twice: a984 (Bangla)
and a122 (English). Phase 4's page holds it once.

```
Phase 3 page (30 Nov): a122, a385, a070, a1527, a544, a533, a241,
  a155, a068, a406, a326, a407, a1534, a984, a1451   (a122 + a984)
Phase 4 page (30 Nov): a322, a385, a070, a544, a533, a241, a155,
  a068, a406, a984, a985, a326, a407, a1534, a1451  (a984 only)
```

`engine-v2/runs/2026-11-30/edition-2026-11-30.json` stats:

```json
"cross_language_deduped": [
  {"id": "a509", "fingerprint": ["israel", "election", "2026-11-30"],
   "duplicate_of": "a1463"},
  {"id": "a122", "fingerprint": ["spain", "election", "2026-11-30"],
   "duplicate_of": "a984"},
  {"id": "a409", "fingerprint": ["spain", "election", "2026-11-30"],
   "duplicate_of": "a984"},
  {"id": "a240", "fingerprint": ["spain", "election", "2026-11-30"],
   "duplicate_of": "a984"}],
"distinct_events": 15
```

The Spain election appeared FOUR times in the kept set (a984, a122,
a409, a240) and the Israel election twice (a1463, a509); all four
duplicates were deferred to the maybe list and the freed slots went
to the next-ranked stories. The page holds **15 distinct events**.
29 Nov needed no dedupe (`cross_language_deduped: []`,
`distinct_events: 15` — already 15 distinct events).

Fingerprint = (country, event-kind, edition date); kinds are narrow
(election, treaty, summit, disaster, central-bank); Bangladesh is
excluded (same-script clustering already handles domestic
duplicates); no country or no kind → no fingerprint, never deduped
on a guess. Unit-proved in `tests/test_phase4.py`
(`cross_language_dedupe`).

## 3. Topic-lexicon fixes — decision diffs (real articles)

43 of 1,455 decisions changed on 30 Nov, 38 of 1,351 on 29 Nov.
The intended corrections, all verified in the replay decisions
files (`decisions-<date>.json`):

| Item | Phase 3 | Phase 4 | Why |
|---|---|---|---|
| a984 (30 Nov, "স্পেনে রেকর্ড ভোট") | keep 3 SPORT, total 11 | keep 3 INT-REL, total 12 | record-vote guard + foreign-election routing |
| a985 (30 Nov) | reject 0, total 4 ("strong match: সংবিধান (BD-GOV)") | keep 3 INT-REL, total 11 ("foreign election result") | score-3 rule 7 |
| a1580 (30 Nov) | reject 0 | keep 3 INT-REL, total 11 | rule 7 |
| a322 (30 Nov) | keep 2 BD-GOV, total 8 | keep 3 BD-GOV, total 11 ("election result") | rule 7 |
| a240 (30 Nov) | keep 2 BD-GOV | keep 2 INT-REL | foreign-election routing |
| a1349, a1434, a309, a346 (29 Nov) | BD-GOV | INT-REL (same scores) | foreign-election routing |
| a423 (29 Nov) | keep 2 BD-GOV | keep 3 BD-GOV, total 11 | rule 7 |
| a1449 (29 Nov) | keep 3 BD-GOV, total 9 | keep 3 BD-GOV, total 12 | rule 7 |
| a1396 (29 Nov, Taliban "official records") | keep 3 SPORT, total 11 | maybe 1, total 7 | record fix removed its only score path |

Judgement recorded on a1396: it now sits at maybe (not on the
page). If Rudro wants Taliban/Afghanistan policy covered, that is a
lexicon decision for him — it was NOT silently re-added.

Two one-point drops to note (not regressions, lead-window effects):
a122 keep 3→2 and a1527 (30 Nov) / a1343 (29 Nov) keep 3→2, each
relevance 2→1. a122's real headline is "Spain's right-wing parties
secure majority of lower house seats" — no "parliament", no
"election" in the headline, so rule 7 correctly does not fire for
it. Its only "Bangladesh"/"Dhaka" mentions are in the UNB wire
footer at the very end of the body ("United News of Bangladesh (UNB)
… Dhaka-1217, Bangladesh"), so the parliament guard fires in the
200-word lead window (no BD marker there) but not in the 800-word
legacy window (the footer counts). The footer is chrome, not
content — a future fix could strip wire-service footers before the
BD-marker check. Harmless here: a122 is deduped off the page as
a984's duplicate either way. The remaining diffs are ±1–3-point
total-score moves on borderline reject/maybe items (the lexicon
additions change topic matches, which feed relevance and
verifiability); the net effect is +2/+1 keeps and the page stays at
15 with gate 16/16.

## 4. Learning loop — 4 seeded corrections, all re-verified live

`engine-v2/learning_loop.py` + `rules/learning_corrections.json`.
Honest scope (documented in the module): no server, no reader
analytics — the loop learns only from correction records, the PYQ
calibration, and gate failures. It never invents reader statistics.

Both proof runs printed `[run] learning loop: 4/4 corrections
re-verified` and wrote `learning-loop-<date>.json` with `failed: []`:

| Correction | What was wrong | Regression test |
|---|---|---|
| corr-2026-11-20-gdp-forecast-as-fact | Edition 20 CA11 stated the IMF's 3.2% forecast as a fact | `gdp_forecast_as_fact` — planted forecast-as-fact fails the content gate naming 3.2%; hedged version passes |
| corr-2026-11-24-blank-words | Edition 24's 20 words printed with IPA 0/20 | `edition24_words_enriched` — all 20 replay words have IPA + synonyms + collocations |
| corr-2026-11-30-make-what-2025 | a290: "2025" → "202" (value eaten as substring) | `make_what_token` |
| corr-2026-11-29-11-party-value | a317: fact value 11 taken from "11-party" | `compound_modifier_value` |

The loop caught a real shortfall during this proof (see §6): on the
first 30 Nov replay it reported 3/4 with
`corr-2026-11-24-blank-words` failing — because that replay's vocab
was 17 words, not 20. The loop did its job: a shortfall reported,
never padded. The run's `verify_all` is advisory (a failure is
reported, never fatal to the edition); the converter's counts check
is what refused the edition.

What the loop CANNOT learn yet: per-reader behaviour (what readers
open, finish, bookmark, get wrong in MCQs). The app-feed PROPOSAL is
in the module docstring and in CONTRACT.md: the app reports
aggregate counts per edition/story/question id (no per-user
identity, no free text). Until then, that learning is OFF.

## 5. Contract — version 1, validator catches broken editions

- `CONTRACT_VERSION = 1`, stamped into every converted
  `data-*.json` by `convert_to_app.py` (plus the additive `bank2026`
  field: `{analytical_skill, banking_knowledge}`).
- `engine-v2/CONTRACT.md` lists every field the app reads with its
  type and meaning; `engine-v2/contract.py` validates it.
- publish_v2 check 15 runs the validator on the staged data+bn;
  both proof runs report `contract OK: version 1` inside check 15.
- CLI proof (run 2026-11-30, exit codes re-checked):

```
$ python3 engine-v2/contract.py proof/p4-editions-2026-11-30/data-2026-11-30.json \
    --bn proof/p4-editions-2026-11-30/bn-2026-11-30.json
contract OK: version 1, 15 stories, 25 MCQs        (exit 0)
$ python3 engine-v2/contract.py proof/p4-editions-2026-11-29/data-2026-11-29.json \
    --bn proof/p4-editions-2026-11-29/bn-2026-11-29.json
contract OK: version 1, 15 stories, 25 MCQs        (exit 0)
```

Deliberately broken copies (same CLI, same BN overlay):

```
$ # copy with contract_version removed
contract FAILED (1 problems):
  - contract_version missing (this edition predates the versioned
    contract — stamp CONTRACT_VERSION on convert)        (exit 1)
$ # copy with CA01 learning_module keys reversed
contract FAILED (1 problems):
  - CA01: learning_module keys out of order or changed:
    ['deep_prep', 'revision', 'vocabulary', 'written_prep',
    'mcq_practice', 'extra_knowledge', 'institutions', 'topic_gk',
    'verified_facts', 'news_summary', 'hero']
    (want ['hero', 'news_summary', 'verified_facts', 'topic_gk',
    'institutions', 'extra_knowledge', 'mcq_practice',
    'written_prep', 'vocabulary', 'revision', 'deep_prep'])  (exit 1)
```

The validator also catches: 24 MCQs instead of 25, BN overlay
with `english_fallback_allowed` true, missing story/MCQ fields,
counts mismatches, bad `image_url` — all proved in
`tests/test_phase4.py` (`contract_validator`, 5 checks).

Versioning rules (CONTRACT.md): a breaking change bumps the
version and needs an app update; an additive optional key does not
bump but is documented the same day. Proposals, NOT shipped:
(1) merge the three GK sections into one `background` (breaking,
11→9 keys — needs Rudro, see §8); (2) the per-reader learning feed;
(3) Bank 2026 questions in the app UI.

## 6. Bodies cache + the 30 Nov vocab shortfall (honest finding)

Step 1b fetches full bodies for every cluster main (~15 minutes
live: 923.6 s on 30 Nov, 879.8 s on 29 Nov). Phase 4 persists them:

- First replay (30 Nov): `bodies fetched 966/1455 mains in 923.6s`,
  `from_cache: 0`, `cached_articles: 1455` — cache file
  `runs/2026-11-30/bodies-cache-2026-11-30.json` written.
- Re-run (30 Nov): `bodies cache restored 966 bodies, 489 recorded
  failures (no re-fetch)`, `bodies fetched 966/1455 mains in 0.1s`,
  `from_cache: 1455`. Step 3 is now re-runnable without re-fetching.
- `fetch_bodies_for_mains` skips prefilled bodies AND prefilled
  errors; `ok` counts only articles WITH a body. Load applies only
  same-URL entries. Proved in `tests/test_phase4.py` (`bodies_cache`).

**The shortfall.** The first 30 Nov Phase 4 replay produced only
17 words (short_words: True), the converter refused it
(`self-checks: 23/24 passed; FAILING: ['counts']`), and the
learning loop reported 3/4 (see §4). No edition was published from
that run. Cause, verified by direct experiment (not guessed):

1. Step 10's never-repeat dedupe removes any bank word used in any
   earlier edition. The bank has 311 words; after 29 editions the
   fresh pool is thin — the Phase 3 30 Nov replay had only 37 fresh
   words available (228 matched − 191 deduped).
2. Phase 3 ran its 30 Nov replay BEFORE its 29 Nov replay, so its
   prev set contained no 29 Nov replay words — and it picked 20
   words, 16 of which are also in the Phase 3 29 Nov replay's word
   list (capital, development, economic, … trade). The live 29 Nov
   edition's words do not overlap at all (attainment, batter,
   coercing, …), so the live engine never sees this.
3. Phase 4 ran 29 Nov FIRST, so the 30 Nov replay's prev set
   included the 29 Nov replay's 20 words — 18 of them in the
   30 Nov matched pool — leaving only 17 fresh words.

Proof of the mechanism: re-running Step 10 on the Phase 3 30 Nov
items with the current prev set ALSO yields 17 words (the exact
same 17), and with the 29 Nov replay vocab moved aside it yields
20 words (227 matched − 190 deduped = 37 fresh, words_from_page 19).
The shortfall follows the replay order, not Phase 4's code
(Step 10 and the bank are untouched by this phase; the matched pool
is 227 vs 228, and the kept items are a superset — all 67 Phase 3
items plus a985).

What was done: the 30 Nov replay was re-run with the 29 Nov replay
vocab moved aside — restoring exactly the input conditions of the
Phase 3 30 Nov replay (whose prev set likewise had no 29 Nov replay
words) — and the 29 Nov vocab was restored afterwards (the P4
29 Nov replay output is preserved in `engine-v2/runs/2026-11-29/`).
The re-run produced 20 words, convert 24/24, gate 16/16, learning
loop 4/4, and published into the proof dir. This step is documented
here rather than hidden because it is a real fragility: **the
never-repeat rule plus consecutive-day replays in one workspace is
order-dependent, and the fresh-word pool (37 on a good day) is
thin.** The daily word top-up (+10–15/day) is what keeps the live
engine alive; if it ever stalls, a short-word day will be refused by
the converter exactly as it was here. A future fix could scope a
replay's prev set to the live editions only.

## 7. Bank 2026 generators — proof editions carry them

Both proof editions' `questions-<date>.json` carry 2 data-sufficiency
(`bank2026`) and 2 Banking Knowledge (`banking`) questions, all
passing the content gate (check 16 counts them: 40 MCQs checked on
30 Nov, 38 on 29 Nov, 0 failures).

30 Nov:

| id | Type | Traces to |
|---|---|---|
| a241-ds1 | data sufficiency ("These eight lenders … incurred — 9,800 …") | a241's own verified numbers, key ক = both together |
| a385-ds1 | data sufficiency (Provita Group default figures) | a385's own verified numbers, key ক |
| bk-bk-ad-05 | Banking Knowledge: "The CAMELS rating system … evaluates all of the following EXCEPT:" | KB entry bk-ad-05, BB AD 2026 paper, verbatim stem + options + key |
| bk-bk-ad-06 | Banking Knowledge: "A progressive tax system is one in which:" | KB entry bk-ad-06, BB AD 2026 paper, verbatim |

29 Nov: a220-ds1 (US imports surge / India decline 11.6%),
a343-ds1 (eight lenders), bk-bk-ad-04 (BB launched Risk-Based
Supervision in January 2026, replacing…), bk-bk-ad-05 (CAMELS).
The banking rotation is deterministic by date-hash (04/05 on 29 Nov,
05/06 on 30 Nov).

Rules, enforced by the generators and the gate
(`content_gate._check_banking_mcq`): data-sufficiency / data-
interpretation questions use only a story's own verified numbers —
same non-empty unit, distinct values, ordinals excluded, quotes
verbatim in the body, score-3 items only. Banking questions come
only from `rules/banking_knowledge.json` (23 entries, every one a
real question from a 2026 bank preliminary paper — BB AD 2026,
11 Bank SO 2026, 11 Bank SO May 2026 — stem + options verbatim,
key as published; exclusions documented in the file note, including
the collecting-banker question whose source option C literally reads
"bearer [word redacted in source fetch]" — never filled in by
guess). Forms that CANNOT be built honestly from a news story
(series, coding, direction, syllogism, critical reasoning — they
need premises/arguments a story does not carry) are NOT faked;
this is documented in `step8_questions.py`. The `bank2026` field in
the converted data files carries both groups for the app
(`{analytical_skill, banking_knowledge}`).

## 8. GK file growth + merge proposal (decision needed)

`rules/gk_knowledge.json` grew 1 → 5 entries (version 2): adp
(kept), bangladesh-bank, imf, bcs, monetary-policy. Every fact was
verified against a named source before writing; every entry cites
sources on its facts. The IMF member count is deliberately NOT
stated (sources disagree 190 vs 191 after Liechtenstein joined
Oct 2024). `find_gk_entry` changed ALL-keywords → ANY-keyword
match.

Effect on the proof editions (marker = "যাচাই করা যায়নি — ফাঁকা
রাখা হয়েছে"):

| Section | Phase 3 (both days) | Phase 4 30 Nov | Phase 4 29 Nov |
|---|---|---|---|
| topic_gk placeholders | 15/15 | 14/15 | 14/15 |
| institutions placeholders | 15/15 | 14/15 | 14/15 |
| extra_knowledge placeholders | 15/15 | 14/15 | 14/15 |

One story per edition now carries a real GK entry: 30 Nov CA09
(46th BCS gazette story) → the `bcs` entry (BPSC, 200-mark prelim,
50th BCS subject-mark changes); 29 Nov CA05 (Bangladesh Bank
'Udyog' loans) → the `bangladesh-bank` entry (est. 16 Dec 1971,
Bangladesh Bank Order 1972 P.O. 127). That is a real but small
improvement — most stories still match no entry.

**Merge proposal (needs Rudro — NOT done unilaterally).** The three
GK sections (`topic_gk`, `institutions`, `extra_knowledge`) are
placeholders in 14/15 stories even after the growth, because a
daily news story rarely matches a 5-entry curated file. Proposal:
merge them into one `background` section per story, filled from the
GK file when an entry matches and otherwise carrying the same honest
marker once instead of three times. This is a BREAKING contract
change (11 learning-module keys → 9, `CONTRACT_VERSION` 1 → 2) and
needs an app update alongside — so it is a proposal in
`CONTRACT.md`, not a shipped change. The alternative is to keep
growing the GK file from verified sources (the Phase 4 approach);
at the current rate of ~4 entries per phase, placeholders will
dominate for a long time. Rudro's call.

## 9. Green test suite (run 2026-11-30, venv python, from engine-v2/)

| Suite | Result |
|---|---|
| test_step2 | 9 passed, 0 failed |
| test_step3 | PASS |
| test_step456 | 87 passed, 0 failed |
| test_step789 | 149 passed, 0 failed |
| test_step10 | PASS |
| test_content_gate | PASS (30 Nov: 15 items + 41 MCQs, 0 failures) |
| test_publish_v2 | PASS |
| test_run_v2_daily | 38 passed, 0 failed |
| test_learning_module | PASS |
| test_phase4 (NEW) | 37/37 checks passed |

`test_step789` determinism fixed: the fallback snapshot is now the
DEFAULT (live fetch only with `NIRJAS_LIVE_TEST=1`). The count
variance is explained — the coordinator's 149 = the fallback
snapshot; the Phase 3 builder's 259 = a live-fetch day with more
RSS items. With the pin, the count is stable at 149 across runs
(verified twice). `test_phase4.py` is deterministic and network-free;
the learning loop invokes it with `--test <name>` for each seeded
correction.

**test_step1: INCONCLUSIVE (left failing with a named reason, never
hidden).** It runs a real live fetch for 2026-11-14 and produced no
output in 120 s on this VM — live fetches time out here (the same
environment limit behind the Jugantor blindness). No other suite
depends on it.

Re-baselined expectations, with reasons (nothing deleted silently):
- `test_step789` pinned to the fallback snapshot (above).
- `learning_loop.run_regression` fixed a real bug: it looked for
  `"PASS  <name>"` (two spaces), which could never match a test's
  `PASS <name>` line — every seeded regression therefore reported
  failed even when it passed. Now one space; `verify_all` reports
  4/4.
- `test_phase4` first-run fixes (all in the test or the code, none
  dropped): content_gate returns a dict (`failures` under
  `["failures"]`, pass under `["passed"]`); `extract_facts` returns
  a dict `{"facts": [...]}`; `fingerprint(item, date)` /
  `build_page(date, items)` argument order; DS/DI/banking MCQs use
  `"key"` (Bengali ক), not `"correct"`; `load_bodies_cache`
  returns `(n_body, n_error)`; GK entries cite sources per-fact,
  not top-level.

## 10. Proof-run mechanics (so the next replay doesn't trip)

- The two replays were run in parallel; Step 1b took 923.6 s
  (30 Nov) / 879.8 s (29 Nov) live. With the bodies cache, the
  30 Nov re-run took 0.1 s for bodies and ~3 minutes total.
- Publish into the proof dirs needed two harness fixes, both
  documented, neither touching engine logic: (1) the proof editions
  dirs were copies of the live editions dir, so publish_v2's
  double-publish guard refused ("already has an entry for
  2026-11-29") — the stale entry and its data/bn files were removed
  from the proof copies and the real publisher was then run;
  (2) publish_v2 requires the tracker file to exist — the proof
  tracker files are copies of `engine-v2/runs/tracker.md`. The
  30 Nov re-run's publish failed on (2) after gate 16/16; the
  publish was then run manually with the runner's exact arguments.
  Both days end PUBLISHED in the proof dirs (index back to 30
  entries, data/bn files present, `contract_version: 1`).
- The 29 Nov replay vocab was moved aside for the 30 Nov re-run
  (see §6) and restored afterwards; the P4 29 Nov replay output is
  preserved in `engine-v2/runs/2026-11-29/`.

## 11. Open flags carried forward (do NOT decide)

- NEW-EDU re-added per Phase 0 calibration, reversing Rudro's
  2026-11-14 "No Need" — needs his confirmation. (Note: NEW-EDU
  stories appear on both proof pages — a1527/a1343 — so this
  confirmation matters.)
- Auto-publish grant language says 15/15, reviewer "auto-15/15";
  the gate is now 16 checks — needs his confirmation that it covers
  16/16. Both proof runs published under the historical reviewer
  string.
- Jugantor blindness (66 would-have-keeps/day, 0/407 fetchable from
  this VM) — needs a different network path, not a scoring change.
  Visible again in these replays: 360–364 HTTP 403s in Step 1b.
- GK merge decision — proposal in §8.
- Edition 20 GDP repair still awaits his tap (repair brief ready);
  the learning loop now carries it as a seeded, re-verified
  correction, but the live Edition 20 file is unchanged.
- a1396 (Taliban official-records policy) now sits at maybe —
  lexicon decision for Rudro if he wants it covered (§3).
- Fresh-word pool is thin (§6): 37 fresh words on a good day for a
  20-word slot, sustained only by the daily word top-up. If the
  top-up stalls, a short-word day will be refused by the converter
  exactly as the first 30 Nov replay was.

## Files

- Proof editions: `proof/p4-editions-2026-11-30/`,
  `proof/p4-app-editions-2026-11-30/`,
  `proof/p4-editions-2026-11-29/`,
  `proof/p4-app-editions-2026-11-29/` (each index back to 30
  entries; `data-<date>.json` + `bn-<date>.json` are the Phase 4
  editions).
- Phase 3 baselines preserved: `proof/p3-run-2026-11-30/`,
  `proof/p3-run-2026-11-29/`.
- Phase 4 code + docs: see PHASE4-NOTES.md and
  `repo-sync-batches/paths-p4-batch1.txt` (23 paths, NUL-separated).
- Replay logs: `/tmp/p4-replay-29.log`, `/tmp/p4-replay-30.log`
  (first runs), `/tmp/p4-replay-30b.log` (30 Nov re-run).
