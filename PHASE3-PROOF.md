# Phase 3 — Side-by-side proof (selection, collection, arrangement)

Owner: Rudro. Task: "Our current app UI is perfect. But the way the
system select articles, collect contents and arrange is miserably
poor." UI untouched. Phase 3 only — selection, collection,
arrangement. Phase 2 (one engine) done before this; Phase 4 comes
after.

Live engine is READ ONLY (`~/workspace/sarangsho-plus/engine-v2/`).
All proof runs use the copy in `~/workspace/nirjas-engine-next/`
with the venv python `~/workspace/venvs/sarangsho-plus/bin/python`.
Proof editions publish into scratch dirs (`proof/p3-editions-*`,
`proof/p3-app-editions-*`), never into the live editions dirs. The
live daily engine was never touched; no gap days.

## 0. What was proven (headline)

Two real days replayed end-to-end with the new pipeline and published
into scratch editions dirs on gate **16/16**:

| Day | Command exit | Gate | Keep / maybe / reject | Page | Q&A / MCQ / analytical / reasoning | Words / phrases / revision | SRS | Content gate |
|---|---|---|---|---|---|---|---|---|
| 2026-11-30 (replay 4) | 0 | 16/16, PUBLISHED | 67 / 306 / 1082 | 15 | 402 / 107 / 2 / 2 | 20 / 10 / 5 | 509 | 15 items + 41 MCQs, 0 failures |
| 2026-11-29 (replay 2) | 0 | 16/16, PUBLISHED | 63 / 243 / 1045 | 15 | 376 / 114 / 2 / 2 | 20 / 10 / 5 | 490 | 15 items + 36 MCQs, 0 failures |

Live published editions for the same days: 30 Nov — 15 stories, 25
MCQs, 20 words, 10 phrases, 5 revision, gate 15/15 (old gate, no
content check). 29 Nov — **12 stories** (not 15), 25 MCQs, 20 words,
10 phrases, 5 revision, gate 15/15. The new selection does not make
the edition worse on any measured axis: counts match (15 stories,
25 MCQs, 20/10/5), gate is now 16/16 (15 form checks + the new
content check), no invented facts (content gate 0 failures on both
days).

## 1. Exact commands (reproduced)

30 Nov (final, replay 4 — `proof/p3-run4-2026-11-30.log`):

```
~/workspace/venvs/sarangsho-plus/bin/python nirjas-run.py --date 2026-11-30 \
  --reuse-articles --no-fallback --auto-publish \
  --editions-dir proof/p3-editions-2026-11-30 \
  --app-editions-dir proof/p3-app-editions-2026-11-30 \
  --tracker-md proof/p3-tracker-2026-11-30.md > proof/p3-run4-2026-11-30.log 2>&1
EXIT=0
[run] step1b: bodies fetched 964/1455 mains in 631.8s; failures: {'empty body': 9,
  'IncompleteRead(0 bytes read)': 17, 'Remote end closed connection without response': 93,
  'HTTP Error 403: Forbidden': 371, "'ascii' codec can't encode characters in position 14-22:
  ordinal not in range(12": 1}
[run] step1b: 0 cluster mains re-picked by body
[run] step3: decided 1455 mains -> {'reject': 1082, 'keep': 67, 'maybe': 306}
  (491 no-body rejects, 1455 body-scored)
[run] step7: page has 15 full items, 358 maybe items
[run] step8: 402 Q&A, 107 MCQ, 2 analytical, 2 reasoning; facts_en on 15/15 page items
[run] step10: 20 words, 10 phrases, 5 revision words
[run] content gate: 15 items, 41 MCQs, 0 failures — passed
[publish-v2] gate: 16/16 pass
[publish-v2] PUBLISHED 2026-11-30 (v2) -> editions/data-2026-11-30.json
```

29 Nov (final, replay 2 — `proof/p3-run2-2026-11-29.log`):

```
~/workspace/venvs/sarangsho-plus/bin/python nirjas-run.py --date 2026-11-29 \
  --reuse-articles --no-fallback --auto-publish \
  --editions-dir proof/p3-editions-2026-11-29 \
  --app-editions-dir proof/p3-app-editions-2026-11-29 \
  --tracker-md proof/p3-tracker-2026-11-29.md > proof/p3-run2-2026-11-29.log 2>&1
EXIT=0
[run] step1b: bodies fetched 863/1351 mains in 580.4s; failures: {'empty body': 2,
  'HTTP Error 403: Forbidden': 363, 'IncompleteRead(0 bytes read)': 20,
  'Remote end closed connection without response': 102,
  "'ascii' codec can't encode characters in position 14-22: ordinal not in range(12": 1}
[run] step1b: 0 cluster mains re-picked by body
[run] step3: decided 1351 mains -> {'reject': 1045, 'maybe': 243, 'keep': 63}
  (488 no-body rejects, 1351 body-scored)
[run] step7: page has 15 full items, 291 maybe items
[run] step8: 376 Q&A, 114 MCQ, 2 analytical, 2 reasoning; facts_en on 15/15 page items
[run] step10: 20 words, 10 phrases, 5 revision words
[run] content gate: 15 items, 36 MCQs, 0 failures — passed
[publish-v2] gate: 16/16 pass
[publish-v2] PUBLISHED 2026-11-29 (v2) -> editions/data-2026-11-29.json
```

Both runs reused the collected articles (`--reuse-articles`, the
Phase 2 replay data), so the comparison is on identical input: the
only difference vs live is the selection/collection/arrangement
code, not the day's news.

## 2. The new page vs the live page (30 Nov)

Live 30 Nov page (15 stories) traced to the replay's articles by
source URL. Disposition of each live story under the new decider:

| Live story | New decider | Why (measured) |
|---|---|---|
| Bangladesh signs 5-year trade deal with Pakistan… | ON PAGE (a155, total 12, BD-ECO) | Top story both systems; relevance 3, consequence 3, verifiability 3, durability 3 |
| Corporate profit dips 24% on inflation… | ON PAGE (a241, total 12, BD-ECO) | Same; official statistic, 12/12 |
| 46th BCS: 1,416 candidates appointed to cadres | KEEP, not on page (a1469, total 9, PEOPLE) | Kept but ranked below the 15 cut; the BCS event IS on the new page via a070 (gazette, total 9) — a different cluster member of the same event |
| ICB plans Tk200cr push to revive Beximco's Korotoa Solar | MAYBE (a546, total 7) | A plan with no decision in the lead (consequence 1); below the floor 8 |
| Men account for 85% of Bangladesh's 2,305 new HIV cases | MAYBE (a432, total 7) | Statistic, no consequence in the lead |
| Govt aims to build diversified energy structure… | MAYBE (a522, total 7) | "Aims to" — a stated aim, no decision |
| Princess Kate opens up about cancer battle | MAYBE (a1458, total 7) | No exam consequence |
| Economic stability takes priority over growth… | MAYBE (a405, total 7) | A stated priority, no decision |
| Death toll from clashes near Padma Bridge rises to 2 | MAYBE (a383, total 6) | Incident report, no instrument |
| Gopalganj mobile banking services (Bangla) | MAYBE (a1042, total 6) | Local notice, no exam consequence |
| Bangladesh seeks renewal of Ganges Water Sharing Treaty | MAYBE (a491, total 7) | A statement seeking renewal; the Ganges event IS on the new page via a407 "No clear roadmap yet for Ganges Treaty talks" (total 9 — it carries the consequence) |
| BNP wants to meet EC after dialogue… | REJECT (a038, total 5) | Statement with no decision or figure |
| IPDC's Rizwan named 'MD of the Year' | REJECT (a061, total 5) | Award, no exam consequence |
| Production-driven Bogura sees decline in exports | REJECT (a060, total 0) | **No fetchable full body** (IncompleteRead) — the one live story lost to fetch, not to scoring |
| A generation growing up online (editorial) | — (editorial article, no news decision) | Live ran it as a story; the new system keeps opinion in the মতামত slot only. New editorial: "Education beyond market demand" (Dhaka Tribune, score 2, NEW-EDU) |

So: 2 of 15 live stories survive onto the new page; 1 more event
survives via a different article (BCS, Ganges); 8 drop to maybe at
total 6–7 (all "mentions the topic, no decision in the lead"); 2
reject at total 5; 1 is a fetch loss. The new page's other 13 slots
go to score-3 stories the old headline rubric scored 2 or missed
because it never read the body — e.g. a122 Spain election (total 9),
a070 46th BCS gazette (9), a326 Ganges talks (9), a385 loan-defaulter
exit policy (9), a544 neuroscience centres (9), a533 IUB astronomy
exhibition (9), a406 third-terminal penalty (9).

### 2a. Page order and balance (30 Nov)

New page, in score order (`selection_order`, all score 3):

```
a241 12 BD-ECO  | Bangladesh signs 5-year trade deal with Pakistan…
a155 12 BD-ECO  | Corporate profit dips 24% on inflation…
a1534 11 SPORT  | Mushfiqur's 21-year legacy etched in records
a984 11 SPORT   | স্পেনে রেকর্ড ভোট, এগিয়ে ডানপন্থীরা…
a122 9 BD-GOV   | Spain's right-wing parties secure majority…
a385 9 BD-GOV   | Why one time exit policy for loan defaulters is not working
a326 9 INT-ORG  | No clear roadmap yet for Ganges Treaty talks…
a070 9 BD-GOV   | 46th BCS: Gazette published; 1,416 candidates…
a068 9 NEW-INFRA| Dhaka airport's 3rd Terminal to be run by Japanese consortium…
a1527 9 NEW-EDU | Italy approves ban on burqa, niqab in school
a406 9 BD-ECO   | Third terminal operator faces up to $35,000 penalty…
a407 9 INT-REL  | PM urges teachers to keep educational institutions above politics
a544 9 NEW-HEALTH| 2 neuroscience centres to be set up in Dhaka, Chattogram…
a1451 9 SPORT   | Bayern stalwart Neuer braces for farewell
a533 9 BD-NATL  | IUB opens exhibition on women in astronomy…
```

Balance (cap 3 per topic, from RULES.md): BD-ECO 3, BD-GOV 3,
SPORT 3, BD-NATL 1, INT-ORG 1, INT-REL 1, NEW-EDU 1, NEW-HEALTH 1,
NEW-INFRA 1 — sums to 15, no topic floods the page. Live page by
contrast: BD-ECO 6, SCI 3, BD-GOV 1, BD-NATL 1, BD-BANK 1, INT-REL 1,
ENV 1, PEOPLE 1 — one topic (BD-ECO) held 6 of 15. The balance cap
is doing its job. The lead story is the highest-scored exam
development (trade deal, 12/12), not the first collected.

**Known shortfall on this page — read this before calling the page
clean.** The Spanish election appears TWICE (a984 Bangla + a122
English) under two different wrong topics (SPORT and BD-GOV). The
clusterer groups same-event articles by text similarity, which fails
across scripts (Bangla vs English headlines never match), so the two
never clustered and the balance cap — which counts topics, not
events — could not catch the duplication. The page holds 14 distinct
events, not 15. The topic labels are also wrong: "record vote" and
"parliament" matched SPORT / BD-GOV Strong terms, but a Spanish
election is INT-REL. The stories themselves deserve the page (a major
election); the labels are wrong, which misleads the balance
accounting. Cross-language event dedupe + foreign-election topic
terms are Phase 4 work (see §8).

## 3. The new page vs the live page (29 Nov)

Live 29 Nov published **12 stories** (not 15). Traced by source URL:

| Live story | New decider | Why |
|---|---|---|
| Finance minister eyes creative economy… | MAYBE (a002, total 7) | Statement, no decision |
| Bangladesh Bank steps in as dollar breaches Tk 130 | MAYBE (a008, total 7) | "Steps in" with no decision in the lead |
| Infrastructure spending outpaces investment in human capital | MAYBE (a055, total 6) | Analysis, no decision |
| Bangladesh, Germany discuss investment, trade, migration | REJECT (a003, total 5) | Discussion, no outcome |
| Malaysian PM Anwar Ibrahim postpones Dhaka visit | REJECT (a061, total 5) | No named topic, no consequence |
| 14 arson attacks in Dhaka, 8 districts | REJECT (a018, total 0) | **No fetchable full body** (IncompleteRead) |
| Bangladesh risks $26bn annual LNG bill… | REJECT (a038, total 0) | **No fetchable full body** (HTTP 403) |
| MODHUMOTI BANK HOSTS ANNUAL RISK CONFERENCE-2026 | REJECT (a046, total 2) | No named topic — a press-release headline |
| Disability in rural Bangladesh (opinion) | REJECT (a063, total 4) | Opinion — correctly kept out of the news page |
| Ganges treaty: Prudent diplomacy needed (opinion) | REJECT (a056, total 6) | Opinion — same; the Ganges event IS on the new page as news (a407-equivalent "No clear roadmap yet for Ganges Treaty talks", total 9) |
| A generation growing up online (editorial) | — (editorial) | New editorial: "Making plastic rules practical" (Dhaka Tribune, score 2, NEW-ETHICS) |
| 100-metre river buffer to strengthen Dhaka's green-blue network | — (cluster member, not a main) | Its cluster main was decided instead |

0 of 12 live stories' source articles reach the new page; the new
page is 15 fresh score-3 stories (top: a220 US imports surge 32%,
a343 corporate profit dips 24%, a1403 US trade deficit — all 12/12).
Two live stories were lost to fetch, not scoring (a018, a038). Two
live "stories" were opinion pieces the old system published as news
— the new system correctly refuses opinion in the news list.

Balance (29 Nov): BD-BANK 3, BD-ECO 3, BD-GOV 3, INT-ORG 1,
NEW-AGRI 1, NEW-EDU 1, SPORT 3 — sums to 15. Same SPORT-label
misfire as 30 Nov: a1396 "Taliban ban Afghan women's names from
official records" is labelled SPORT (total 11) because "records"
matched the SPORT Strong term and the score-3 pattern fired on
"record" + number + date. "Official records" is not a record. The
story deserves the page; the label is wrong. (Also a1350 Mushfiqur,
a1413 Man Utd — genuinely SPORT.)

## 4. Full body before any decision — coverage cost (measured)

30 Nov replay 4: 1,583 articles collected, 1,455 cluster mains,
964 bodies fetched in 631.8 s (16 workers, 12 s timeout, 1 attempt).
Failures: HTTP 403: 371, remote-end-closed: 93, IncompleteRead: 17,
empty body: 9, ascii-codec: 1. 491 mains had no fetchable body and
were rejected with the reason recorded — never scored on a headline.

Unreachable from this VM (0 fetchable bodies, whole sources):
Jugantor 0/407, BSS 0/12, Dhaka Tribune 0/17, Ittefaq 0/11,
Jago News 24 0/9, Bangla Tribune 0/12, New Age 0/2, MSN 0/9. The
four blocked Bangla papers in SOURCES.md (Pratidin, Kaler Kantho,
Samakal, Bonik Barta) remain unreachable. Reachable: The Business
Standard 325/325, Prothom Alo Bangla 399/400, bdnews24 123/123,
Prothom Alo English 58/58, UNB 12/12, Daily Star ~15/24, Financial
Express ~15/21 (probe numbers; replay counts vary slightly by run
as transient failures flip).

**Honest cost.** The old headline rubric would have kept 66 of the
491 no-body mains (13.4%) — 35 from Jugantor alone, then Jago News
24 (5), Daily Star (5), Ittefaq (4), BSS (4), Dhaka Tribune (4),
MSN (3), Bangla Tribune (3), Financial Express (2), New Age (1).
Only 1 of the 15 live 30 Nov stories was lost this way (a060);
on 29 Nov, 2 of 12 (a018, a038). The trade-off is explicit: no more
headline-only keeps, at the cost of the unreachable sources going
blind. The old system's headline keeps are exactly the failure mode
Phase 3 was asked to fix. A source that cannot be fetched is reported
as stale/unreachable in the run report, never silently skipped.

Step 1b takes ~10 minutes per day (580–648 s). That is the price of
reading before deciding; it fits inside the 08:00 run window.
Cluster mains were re-picked by body 0 times on both days — the
original main already had the fullest body in every cluster, so the
re-pick is a safety net, not a changer (yet).

## 5. Four-dimension scoring — calibration history (measured, not guessed)

The scoring went through three calibrations on the same 30 Nov data:

- **Replay 1 (pre-calibration): keep 393** (live: 119). The legacy
  rubric on an 800-word body matches Strong terms far more often
  than on headline + summary, and whole-body dimensions did not
  discipline it (everything scored 2/2/3/2; 125 items tied at total
  9). Downstream blew up: 3,026 SRS cards (live 548), 735 MCQs
  (live 143). Convert failed (no editorial — see below).
- **Replay 2 (title/2-sentence lede anchors): keep 23.** Both
  anchors overshot: relevance 3 for only 2 items, consequence 0
  for 1,262 of 1,455 (the score-3 pattern needs a number AND a date,
  which a two-sentence lede rarely carries together). Phrases SHORT
  (6 of 10 — too few kept articles to match against).
- **Replay 3 (lead window): keep 72, gate 14/16.** The lead window
  is the headline + first 200 words of the body (the old rubric's
  own window): whole body too lax (393), title/2-sentence lede too
  strict (23), 200-word lead in between. Gate failed on check 14
  (analyticals from off-page items) and check 15 (proof scratch
  missing data files) — both fixed, see PHASE3-NOTES.md.
- **Replay 4 (final): keep 67, gate 16/16.** The topic guard
  demoted 6 topic-less keeps (see §5a).

Final scoring (RULES.md): each dimension 0–3 with its own verbatim
body evidence quote. (a) EXAM RELEVANCE — LEAD-ANCHORED: Strong hit
in the lead + legacy 3 + topic weight ≥ 0.20 → 3; Strong in the lead
or legacy 3 → 2; Support-only → 1; none → 0. (b) CONSEQUENCE —
LEAD-ANCHORED: score-3 pattern (law/rate/treaty/budget/appointment/
official statistic decided or published) → 3; approval verb +
decision noun → 2; action verb or decision noun → 1. (c)
VERIFIABILITY — ≥2 number-bearing topic sentences → 3, 1 → 2,
numbers without a topic sentence → 1, none → 0. (d) DURABILITY —
follows consequence (3→3, 2→2, keep + date → 1). Total 0–12 maps
back: ≥9 → 3, 8 → 2, 6–7 → 1 (maybe), ≤5 → 0 (reject). Keep floor
is total ≥ 8.

### 5a. Keep guards (both measured on real data)

- **Verifiability ≥ 2.** A keep with fewer than 2 verifiable facts
  is demoted to maybe.
- **Named syllabus topic.** A story that matched no topic in the
  lead window (legacy "maybe 1, no named topic", topic_primary "")
  is a maybe whatever its total. Replay 3 kept 6 such stories at
  total 8 — a car launch, a school association, a local election, a
  mutual-fund dividend, a police crackdown, a garment-industry
  conspiracy. Replay 4: topic-less keeps = 0.
- **No-body = reject.** Empty body + non-empty fetch error → reject
  with the error recorded. Empty body + empty error (editorial
  articles, which Step 1b never fetches) → headline-only fallback,
  marked as such. 14 editorials kept ≥ 2 on 30 Nov; the editorial
  slot filled on both replay days.

30 Nov final distribution (keeps 67): total 12: 2, 11: 2, 9: 48,
8: 15 (score 3: 52, score 2: 15); maybes by total: 6: 200, 7: 100,
8: 6 (the six total-8 maybes are the demoted ones — no named topic
or verifiability < 2). 29 Nov (keeps 63): total 12: 6, 11: 2, 9: 35,
8: 20 (score 3: 43, score 2: 20); maybes: 6: 167, 7: 75, 8: 1. On
both days the page takes the top 15 by (total, verifiable_facts),
so every page item is score 3 at total 9–12; the total-8 keeps
never reach the page.

## 6. Content gate — the Edition 20 regression proof

New check 16 in `publish_v2.py` (gate now 16 checks): every number,
date and claim in every page story and every MCQ is checked against
the quoted source lines before publishing. A content failure stops
the edition at the human gate with the offending claim named — never
auto-published.

### 6a. Clean replays pass

- 30 Nov replay 4: 15 items + 41 MCQs checked, 0 failures.
- 29 Nov replay 2: 15 items + 36 MCQs, 0 failures.
- Both published 16/16 (see §1). The final gate code was also
  re-run over both days' stored files
  (`tests/test_content_gate.py` clean-editions check): 0 failures.

### 6b. Planted GDP error — the proof (in `proof/planted-gdp/`)

The Edition 20 failure, planted into a copy of the replay-4 run:
item a068's headline changed to **"GDP growth hits 25-year low of
3.2%"** and its body appended with "The IMF forecasts GDP growth of
3.2 percent for FY2026-27, which if realised would be the lowest in
37 years." Nothing else changed (facts, fact lines, MCQs, converted
files all untouched — the plant is form-clean).

- **(a) New content gate catches it.** `content_gate.check_edition`
  on the planted copy: FAILED, exactly 1 failure —
  `[a068] forecast-as-fact: number 3.2 is a forecast in the source
  (body: '…the imf forecasts gdp growth of 3.2 percent for
  fy2026-27, which if realised would be the lowest in 37 years.')
  but is stated as a fact with no forecast hedge`. The planted file
  is `proof/planted-gdp/run/content-gate-2026-11-30.json`.
- **(b) Old (live, 15-check) gate is blind to it.** The live
  `publish_v2.py` (`~/workspace/sarangsho-plus/engine-v2/`,
  `--check`, same planted run + staging): **15/15 pass, READY to
  publish** (`proof/planted-gdp/old-gate.log`). All 15 checks are
  form checks; none reads a headline's meaning.
- **(c) New (16-check) gate stops it.** The Phase 3 `publish_v2.py`
  `--check` on the same planted copy: **15/16, check 16 FAILS,
  NOT READY** (`proof/planted-gdp/new-gate.log`). The edition would
  not auto-publish.

Two gate bugs found BY the plant and fixed (both in the final code,
both with regression tests in `tests/test_content_gate.py`):

- **Union bug.** The body-hedge detection only ran when NO fact was
  marked forecast/proposed/scheduled. a068 carries a scheduled fact,
  so the planted 3.2% never entered the forecast set and the gate
  passed on the first plant attempt. Now the detection always runs
  and unions into the set.
- **Ordinal / compound-modifier false positives** (found on real
  replays, not the plant): "3rd terminal" (a1487) and "11-party
  alliance" (a317) were flagged as forecast numbers. An ordinal is
  a position/name, never a forecast quantity; a hyphen-glued number
  ("11-party") describes the entity, not a predicted value. Both
  are now excluded, with regression tests. A Step 4 wart remains:
  the fact extractor still takes "11" from "11-party" as a fact
  value (the fact line "…referendum: ১১" is meaningless but not
  false) — Phase 4 should stop taking values from compound
  modifiers.

Other genuine catches on real replays (the gate earning its keep):

- **Replay 1:** a054 reasoning MCQ compared "35 entities" with
  "the 25th awards" — an ordinal compared with a count, and the
  joined source quote was not verbatim. Fixed in Step 8 (units must
  be the same NON-EMPTY unit; ordinals excluded; quotes joined with
  " — ").
- **Replay 2:** a290 fact line "According ২০২ report…" — Step 4's
  `_make_what` removed value "5" as a substring and ate the 5 inside
  "2025", so the fact's "what" read "a 202 report". The gate rightly
  failed the edition on the invented-looking number 202. Fixed:
  the value is removed as a TOKEN (digit-guarded regex); regression
  test in `tests/test_step456.py` (suite now 87 checks).
- **Replay 1:** a544 "2 neuroscience centres to be set up" —
  future-tense constructions ("to be", "will be", "set up",
  "expected to", "plans to", "aims to", "to sign", "to seal") count
  as hedges; a headline stating a plan AS a plan is not
  forecast-as-fact.

## 7. Arrangement audit (11 sections)

Measured on the live 30 Nov edition (15 stories, learning-module-v2)
before changing anything:

- **topic_gk / institutions / extra_knowledge: placeholder in 15/15
  stories** ("যাচাই করা যায়নি — ফাঁকা রাখা হয়েছে"). The GK file
  has exactly 1 entry ('adp'), so unless a story matches it, three
  of the eleven sections are identical placeholder lines in every
  story. NOT cut in Phase 3 — the 11 keys must stay in order for the
  app contract (the validator enforces key order). PROPOSAL FOR
  PHASE 4: grow the GK file with curated entries per syllabus area,
  or merge the three sections into one "background" section (a
  contract change — needs Rudro's decision, not shipped silently).
- **vocabulary: EMPTY in 12/15 stories** on the live edition; only
  6 of the edition's 20 words attached to any story. Root cause:
  Step 10 drew words from all 70 kept items, while the module
  matches words to stories by headline/URL — 14/20 words cited
  kept-but-unpaged stories and attached nowhere. FIXED in Phase 3:
  `build_vocab(..., page_ids=[...])` orders hits page-first
  (non-page hits stay as backfill, so 20/10 counts are kept).
  Measured: 30 Nov words_from_page 18/20 (was 6/20), phrases 4/10;
  29 Nov words_from_page 19/20, phrases 8/10.
- **revision flashcards: 3–4 per story** on live 30 Nov. The Replay B
  CA08 latent failure (2 cards, validator floor 3) was real and is
  fixed: a third fallback uses the story's own `mcq_practice`
  questions (stem as question, correct option as answer), which
  always trace to the story.
- **Everything else earns its place:** hero, news_summary,
  verified_facts, mcq_practice, written_prep, revision, deep_prep
  are non-empty in 15/15 stories (deep_prep is category-templated
  titles when no GK entry exists — honest, labelled as such).
- **Step 10 revision-words quirk (Phase 2 found issue):** fixed —
  `load_previous_words` now only counts real edition dirs
  (YYYY-MM-DD), ordered by the vocab file's own date, newest first;
  `_scratch*` dirs ignored. It also now accumulates across editions
  until 5 words (was: return after the first non-empty file — the
  29 Nov edition had exactly 1 word, so revision went SHORT).
- **Step 4 dump-quote guard (Phase 2 found issue):** fixed — quotes
  over 500 chars are trimmed to a verbatim window (≤500) centred on
  the first number or topic term, still an exact substring so the
  Step 5 verbatim check passes.

No section was cut, no JSON shape changed. The 11-section contract
is valid in both published proof editions (gate check 15 passes the
learning-module-v2 shape check).

## 8. Bank 2026 gap — FLAG, DO NOT FAKE (design, not a build)

The gap, precisely: the 2026 Bank exam dropped General Knowledge
from the MCQ and now requires **Analytical Skill (20 marks) +
Banking Knowledge (10 marks)**. The question generator
(`step8_questions.py`) cannot make either.

- **Analytical Skill (20):** data sufficiency, critical reasoning
  (assumption / inference / strengthen / weaken from a short
  passage), data interpretation (tables/charts — needs structured
  numeric source material, which news bodies rarely are),
  comparison/ordering from given numbers. Phase 4 must build: (1) a
  passage bank of short, sourced analytical passages (not news
  stories); (2) a generator per form with the answer derived by rule
  from the passage/data, never by invention; (3) a verifier per form.
  Source material cannot be the daily news feed alone.
- **Banking Knowledge (10):** banking terms, instruments, ratios,
  regulations, central-bank functions. Needs a curated, sourced
  knowledge base (Bangladesh Bank circulars, Banking Companies Act,
  Basel/CRR/SLR definitions) with citations; daily news can supply at
  most the "in the news" hook, never the definition itself.

**Honest first step built in Phase 3:** the reasoning MCQ
(`step8_questions.py`, `REASONING_MAX_PER_EDITION = 2`). Form:
data-comparison MCQ built ONLY from two verified numeric facts of
the SAME story (same non-empty unit — percents comparable; distinct
values; ordinals excluded; both quotes pass the Step 5 verbatim
check). Stem states both numbers with their story context; four
options are comparison statements ("A greater than B", "B greater
than A", "A and B equal", "the two cannot be compared"), exactly one
true; key in canonical order ক; `kind: "reasoning"`,
`is_analysis: True`, labelled in Bengali as analytical
(তথ্য-তুলনা). Only from score-3 items ON THE PAGE, max 2 per
edition, never SRS cards, never part of the converted 25 recall
MCQs. Both proof editions carry 2 reasoning MCQs each, both tracing
to page stories (30 Nov: a241, a385; 29 Nov: a220, a343), and the
content gate checks them (0 failures). This trains the
comparison/quantitative-reasoning skill the Analytical section
tests — it is not a claim to cover Analytical Skill.

## 9. Phrase enrichments — hand-checked (136)

Phase 2 auto-drafted 136 phrase entries (collocations from story
windows). Hand-checked against their sources in Phase 3: the 136
auto-drafted collocation windows were NOT verbatim story text — they
were word windows from a flattened token stream (punctuation
detached, sidebar/headline soup mixed in), e.g. "lure us big tech
cop31 ai", "servants in artificial intelligence shenzhen meeting".
Measured: 136 phrases, 406 windows, 264 good / 142 bad by verbatim
check, 47 fully good, 89 with bad windows, 14 with zero good windows.

Repair: all 406 old windows dropped; 370 new collocations rebuilt as
verbatim sentences/windows from the cited kept-story bodies (live
`items-2026-11-14..30.json`, read-only). 0 phrases gap-flagged
(every phrase occurs verbatim in some cited body).
`engine-v2/rules/enrichment.json` updated (212 phrases, 0 empty
collocations, 0 gap-flagged); backup
`rules/enrichment.json.bak-2026-11-30-phase3`. Provenance on the 136
entries now reads "hand-checked 2026-11-30 (Phase 3): collocations
are verbatim sentences/windows from cited kept stories; auto-drafted
windows dropped". One weak window remains ("local government" →
"● Local Government Division: 20." — verbatim but thin; the phrase's
other windows are proper sentences).

## 10. Dedupe by event (what was built, what it misses)

- Cluster mains are re-picked AFTER bodies are fetched
  (`pick_main_with_bodies`): has-body first, then the old order
  (source tier / direct URL / earliest / most detailed), then longest
  body. Per-cluster records {members, main_id, size, winner_reason,
  dropped_members} land in `decisions-<date>.json`. 30 Nov: 1,455
  clusters for 1,583 articles (1,395 singletons, 78 of size 2, 7 of
  size 3, 1 of size 11). 29 Nov: 1,351 clusters for 1,472 articles.
- **What it misses (honest):** cross-language same-event duplicates.
  The similarity clustering works on normalized text, which never
  matches a Bangla headline against an English one. The Spanish
  election reached the 30 Nov page twice (a984 Bangla + a122
  English). Same-event articles in the same script DO cluster (the
  46th BCS gazette and the Ganges talks each reached the page once,
  via one member). Cross-language event dedupe is Phase 4 work —
  it needs either translated-title matching or entity/number
  fingerprinting (shared proper names + figures), not more text
  similarity.

## 11. Calibration replays (the failures that taught the scoring)

| Replay | Code | Result | Lesson (all fixed in the final code) |
|---|---|---|---|
| 1 (30 Nov) | Whole-body dimensions, floor 6 | EXIT 1 at convert; keep 393; SRS 3,026; MCQ 735 | Keep explosion (see §5); all 26 editorials rejected (empty-body routing treated "never fetched" as "fetch failed"); reasoning MCQ compared an ordinal with a count (a054); gate false positive a544 |
| 2 (30 Nov) | Title/2-sentence lede anchors, floor 8 | EXIT 1 at convert; keep 23; phrases 6/10 SHORT | Anchors overshot (see §5); a290 `_make_what` mangled 2025 → 202; gate ordinal false positive a1487 ("3rd terminal") |
| 3 (30 Nov) | Lead window (200 words), floor 8 | EXIT 1 at gate; 14/16; keep 72 | Check 14: analyticals from off-page items (a122/a070); check 15: proof scratch missing data files; 6 topic-less keeps at total 8; `verifiable_facts` null in selection_order; balance record miscounted (sum 36) |
| 4 (30 Nov) | + topic guard, page-only Step 8, verifiable_facts carry-through, balance recount | EXIT 0; 16/16; PUBLISHED | Final 30 Nov proof |
| 1 (29 Nov) | Same as replay 3 code | EXIT 1 at gate; 15/16; check 16 only | Gate false positive a317 ("11-party alliance") — compound-modifier fix |
| 2 (29 Nov) | + compound-modifier fix | EXIT 0; 16/16; PUBLISHED | Final 29 Nov proof |

The planted-GDP proof then found one more gate bug (the union bug,
§6b) in the final code; the fix was verified by the gate test suite
and by re-running the gate over both days' stored files (0 failures)
— the published proof editions pass the final gate code.

## 12. Test-suite state (all re-run after the final changes)

| Suite | Result |
|---|---|
| `tests/test_step3.py` | OVERALL: PASS (incl. new tests: no-named-topic demotion, buried-decision lead window, editorial fallback) |
| `tests/test_content_gate.py` | OVERALL: PASS (GDP regression, hedged headline passes, MCQ rules, future-tense, ordinal, compound-modifier, clean editions 30 Nov 15+41 and 29 Nov 15+36 with 0 failures) |
| `tests/test_step456.py` | 87 PASS, 0 FAIL (was 85; +2 a290 `_make_what` regression checks) |
| `tests/test_step789.py` | 0 FAIL (check count varies 230–258 run to run — data-dependent checks over unordered collections; the verdict is stable at 0 failures) |
| `tests/test_step10.py` | OVERALL: PASS (incl. scratch-dir skip test) |
| `tests/test_step2.py` | 9 passed, 0 failed |
| `tests/test_publish_v2.py` | ALL TESTS PASS (updated for 16 checks: 15 Nov fixture now honestly expects 14/16 — checks 15 + 16 fail on the stale fixture, which predates `image_url` and the content gate) |
| `tests/test_run_v2_daily.py` | 38 passed, 0 failed |
| `tests/test_learning_module.py` | ALL TESTS PASS (17 Nov fixture gap honestly skipped) |
| `tests/test_step1.py` | Inconclusive — fetches live sources and times out in this environment; not claimed green |

Pre-existing failures known from Phase 2, all handled honestly
rather than deleted: `test_publish_v2` 5 failures on the stale 15 Nov
fixture (now 14/16 expectations), `test_run_v2_daily` 3 failures
(same root cause, now 14/16), `test_learning_module` missing
`runs/2026-11-17/page-2026-11-17.json` (now skipped with the missing
files listed).

## 13. Open flags / conflicts (need Rudro / parent confirmation)

1. **NEW-EDU reverses Rudro's 2026-11-14 "No Need" decision.** The
   test file documented that BD-EDU was removed on 2026-11-14 and a
   DU/JU/BUET admissions story must not keep. Phase 3 re-adds
   education as NEW-EDU per the Phase 0 calibration (education is a
   syllabus area the exam asks about) and the parent task. The test
   was updated honestly with a comment recording the reversal; this
   needs Rudro's confirmation. The new pages carry NEW-EDU stories
   (30 Nov: a1527 Italy burqa-ban in school; 29 Nov: a1343).
2. **Auto-publish grant language.** Rudro's 2026-11-15 grant says
   gate 15/15, reviewer "auto-15/15". The gate is now 16 checks
   (content gate added); auto-publish now requires 16/16 and the
   reviewer label is unchanged as a historical name. Needs
   parent/Rudro confirmation that the grant covers the 16-check gate.
   The review file records the note explicitly.
3. **Jugantor blindness (§4).** 66 would-have-kept stories per day
   are unreachable from this VM. If Rudro wants Jugantor's Bangla
   coverage back, the fetch route needs a different network path
   (not a scoring change) — or the no-body rule needs a deliberate,
   named exception, which Phase 3 did not create.

## 14. Files (all inside `~/workspace/nirjas-engine-next/`)

- `PHASE3-PROOF.md` (this file), `PHASE3-NOTES.md`
- `nirjas-run.py` (GATE_TOTAL 16), `engine-v2/run_v2.py` (Step 1b,
  content-gate wiring, page-only Step 8, verifiable_facts),
  `engine-v2/step1_collect.py` (body fetch for mains, re-pick),
  `engine-v2/step3_decide.py` (four-dimension scoring, lead window,
  topic guard), `engine-v2/step7_page.py` (balance cap, score order,
  selection_order, balance record), `engine-v2/step8_questions.py`
  (reasoning MCQs, analytical/reasoning guards),
  `engine-v2/publish_v2.py` (check 16), `engine-v2/content_gate.py`
  (new), `engine-v2/step4_facts.py` (`_make_what` token fix,
  dump-quote trim), `engine-v2/step10_vocab.py` (page-first words,
  revision accumulation, scratch-dir skip),
  `engine-v2/learning_module.py` (revision MCQ fallback),
  `engine-v2/rules/RULES.md` (7 new topics, topic weights, rubric,
  balance cap), `engine-v2/rules_loader.py` (weights + cap parsing),
  `engine-v2/rules/enrichment.json` (136 phrases hand-checked),
  `engine-v2/CONTRACTS.md`, tests as listed in §12.
- `proof/`: `p3r4-2026-11-30` + `p3r4-run-2026-11-30.log` (final 30
  Nov run dir + log), `p3r2-2026-11-29` + `p3r2-run-2026-11-29.log`
  (final 29 Nov run dir + log), `p3r1-2026-11-30`,
  `p3-editions-2026-11-30` / `p3-app-editions-2026-11-30` (published
  proof edition, 30 Nov), `p3-editions-2026-11-29` /
  `p3-app-editions-2026-11-29` (published proof edition, 29 Nov),
  `planted-gdp/` (planted run copy + staging + `old-gate.log` +
  `new-gate.log` + failing `content-gate-2026-11-30.json`),
  `p2-2026-11-30` / `p2-2026-11-29` (Phase 2 snapshots),
  `p3-run*.log` (all replay logs).
