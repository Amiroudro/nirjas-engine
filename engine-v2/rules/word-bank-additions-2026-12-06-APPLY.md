# Top-up apply — words — 2026-12-06

- Bank: 387 -> 402 (+15: social, information, role, include, control, officer, various, independence, request, position, community, protect, allow, awareness, diplomatic)
- Enrichment: +15 entries (social, information, role, include, control, officer, various, independence, request, position, community, protect, allow, awareness, diplomatic)
- Gap-flagged (fields empty WITH a recorded reason, never invented): 3
  - officer: no sense-correct synonyms from Free Dictionary API / Datamuse (noun sense, a person in authority; both sources list only verb senses: conduct; direct; manage)
  - position: no usable synonyms from Free Dictionary API / Datamuse (both sources list only stead; stell)
  - protect: no usable synonyms from Free Dictionary API / Datamuse (both sources list only bergh; beshield)
- Backups: vocab_bank.json.bak-2026-12-06, enrichment.json.bak-2026-12-06
- Verified: no duplicate headwords; every entry has bn and def; every new word has an enrichment entry.

## Why a top-up today

Step 10's own matching (`step10_vocab.py:build_vocab`, headline + fact
quotes + article body) over the kept stories of 3, 4 and 5 Dec,
against the current bank (387 words) and the used-before list
(`load_previous_headwords("2026-12-06", runs_dir="runs")`, 812 words
already used):

| day | kept items | bank words matched | fresh (never used) |
|---|---|---|---|
| 3 Dec | 103 | 343 | 0 |
| 4 Dec | 100 | 342 | 0 |
| 5 Dec | 60 | 293 | 0 |

Recurring fresh pool (fresh on at least 2 of the last 3 days): **0** —
and once-only fresh is 0 too. The pool is empty, so a top-up was
required. Yesterday's 15 new words were all consumed by the
5 Dec builds (main 15-word vocab + fallback 16-word vocab), which
then both failed at the gate, so the pool fell back to 0 overnight.

## Why these 15

This batch was mined, enriched and hand-checked yesterday afternoon
(5 Dec) from the verified alternates list in the 5 Dec top-up report
(`word-bank-additions-2026-12-05-APPLY.md`, "Alternates that also
qualified"), staged as the -PRESTAGED files, and re-verified this
morning before applying: the pool check above was re-run fresh, the
draft and enrichment files were re-checked (15 words, none in the
bank, every one with an enrichment entry), and the apply was made
under the standing rule (Rudro's 2026-11-30 "Go on. Do your best." —
no further tap is needed for the top-up itself). Rudro did not tap
the one-tap ask sent with the week-ahead note; the cron proceeded as
usual, as the READY.md anticipated. Every word occurs verbatim in a
headline or fact quote, with a valid exact-form example (Step 10
regex with the assigned part of speech), on **all 3 days**. None is
in the bank, none was used in any earlier edition, none overlaps the
pending 10-word fix batch (director, former, division, training,
package, population, emergency, grant, quality, primary), none is a
story-specific name. All are standard BCS/Bank exam words. Counts
below are per-day kept items with a Step 10 match (headline + fact
quotes + body).

| word | pos | diff | 3 Dec | 4 Dec | 5 Dec |
|---|---|---|---|---|---|
| social | Adjective | Basic | 14 | 15 | 9 |
| information | Noun | Basic | 11 | 12 | 8 |
| role | Noun | Basic | 8 | 8 | 7 |
| include | Verb | Intermediate | 38 | 38 | 27 |
| control | Noun | Intermediate | 10 | 11 | 7 |
| officer | Noun | Basic | 16 | 16 | 6 |
| various | Adjective | Basic | 8 | 7 | 6 |
| independence | Noun | Intermediate | 9 | 8 | 6 |
| request | Noun | Intermediate | 8 | 7 | 6 |
| position | Noun | Intermediate | 8 | 7 | 5 |
| community | Noun | Basic | 16 | 17 | 6 |
| protect | Verb | Intermediate | 15 | 16 | 11 |
| allow | Verb | Intermediate | 14 | 14 | 6 |
| awareness | Noun | Intermediate | 5 | 5 | 4 |
| diplomatic | Adjective | Intermediate | 6 | 5 | 4 |

Confirmed end-to-end by re-running the pool check with the augmented
bank: **15 fresh words on 3 Dec, 15 on 4 Dec, 15 on 5 Dec** (all 15
new). After applying, the recurring fresh pool is **15**.

## Enrichment hand-check

Drafted with `tools/enrich_topup.py draft` from the 3/4/5 Dec kept
stories and hand-checked on 5 Dec, the same way as the 5 Dec batch.
Every auto-derived Bangla phonetic was wrong and was corrected to
natural pronunciation (সোশ্যাল, ইনফরমেশন, রোল, ইনক্লুড, কন্ট্রোল,
অফিসার, ভেরিয়াস, ইনডিপেনডেন্স, রিকোয়েস্ট, পজিশন, কমিউনিটি,
প্রটেক্ট, অ্যালাউ, অ্যাওয়ারনেস, ডিপ্লোম্যাটিক). IPAs normalised to
the bank's British style (non-rhotic, syllable dots, no parenthesised
optionals; officer corrected from American /ˈɑfɪsɚ/ to
/ˈɒf.ɪ.sə/). Wrong-sense synonyms dropped (social 'herding; ethnic',
control 'widget; besteer; bewield; puppeteer', information 'entropy',
request 'prayer; beseech', community 'profession; community of
interests', allow 'allot; assign; bestow', various 'motley',
diplomatic 'smooth; suave'). Junk word-family forms dropped
('socials; socialness', 'informations', 'roling', 'controled;
controling; controlment', 'officered; officering', 'variousness',
'independences', 'awarenesses', 'diplomatics'). Collocations trimmed
to the clean verbatim core (trailing fragments, cross-headline
mashes, proper-name tails and a zero-width character removed); every
kept collocation was verified as a verbatim substring of the 3/4/5
Dec story texts — 0 non-verbatim.
Final: 15/15 enrichment entries, 3 gaps (below), every other field
filled.

## Gap-flagged words (fields empty WITH a recorded reason, never invented)

- **officer** — synonyms empty. Noun sense (a person in authority);
  both sources list only verb senses (conduct; direct; manage).
- **position** — synonyms empty. Both sources list only 'stead;
  stell'.
- **protect** — synonyms empty. Both sources list only 'bergh;
  beshield'.

Rudro was already told about these three gaps in yesterday's
week-ahead note; the apply itself still triggers the standing
gap-flag notice.

## Honest limits

- Recurrence is not guaranteed: today's stories are collected at
  08:00. The recurring pool is 15 — below the comfortable ~20,
  though above the under-10 alert line. The 08:00 run still needs 20
  fresh words; 15 recurring plus whatever today's new stories bring
  may or may not reach 20. If it falls short, the new engine's own
  fallback will be attempted and the run will report plainly if no
  edition publishes.
- The 3 Dec and 4 Dec items files share 94 of ~100 headlines — the
  same articles carried over. Recurrence across that pair alone would
  be weak evidence, so all 15 were required to occur on 5 Dec as
  well (all do — see the counts above; 5 Dec is a distinct collection
  day with 60 kept items).
- The pending 10-word batch (director, former, division, training,
  package, population, emergency, grant, quality, primary) is still
  unapplied, awaiting Rudro's tap. If he approves it, the pool grows
  by up to 10 more (to 25). This batch deliberately does not
  duplicate it.
- None of the 15 is a TESTED headword in the PYQ analysis
  (exam-vocabulary.json) — same basis as the 4 and 5 Dec batches:
  standard BCS/Bank vocabulary verified in real news text on 3 of 3
  days, stated plainly.
- Today's run burns these 15 if it uses them, so tomorrow morning
  will very likely need another top-up. 33 more verified alternates
  remain beyond these 15 from the 5 Dec list (48 of the 60 recur on
  5 Dec).
- Backup chain: the 07:00 phrase run's backups were copied to
  `-phrases` names BEFORE this apply (lesson from 4 Dec), so the
  pre-phrase state is preserved; the plain `-2026-12-06` backups now
  hold the pre-word (post-phrase) state. The word enrichment draft is
  `rules/enrichment-additions-2026-12-06-PRESTAGED.json` — the plain
  name belongs to the phrase run, as yesterday.
- Minor, pre-existing: the used-before set counts the test fixture
  `runs/_scratch-unit-fix/vocab-2026-11-15.json` as used (same
  framing as the 1–5 Dec top-ups); its 20 words are treated as
  already used.
