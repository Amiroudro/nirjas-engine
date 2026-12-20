# Question-quality shadow report (Phase 6, 2026-12-20)

Shadow only: no live selection/composer/gate behaviour changed.
Validators: `question_quality.py`; tests:
`tests/test_question_quality.py` (37 tests). Autonomous,
deterministic checks only — verbatim/whole-number support against
the cited source text, canonical option comparison, cue signals,
duplicate detection. No human labelling.

## Verdicts (release/hold/quarantine)

| date | MCQ EN 25 | MCQ BN 25 | practice | cloze (recall EN+BN) |
|---|---|---|---|---|
| Dec 17 | 20/5/0 | 22/3/0 | 58/2/0 of 60 | 51/0/1 of 52 |
| Dec 18 | 20/2/3 | 11/14/0 | 24/36/0 of 60 | 56/0/0 of 56 |
| Dec 19 | 17/4/4 | 14/7/4 | 76/34/10 of 120 | 63/29/3 of 95 |
| Dec 20 | 14/11/0 | 18/7/0 | 70/29/1 of 100 | 99/0/1 of 100 |

Prior pool for duplicate detection accumulates from Dec 17.

## Defect inventory, Dec 17–20 (all kinds)

Info-level distribution signals first: distractor_reused 291 items
contain a distractor recurring ≥4× in the edition (vocab: same 3
longest definitions reused 7–9×/day); longest_correct_tied 204
(equal-length numeric options — the desired state, counted per the
longest-correct rule); generic_template_question 108
(publication/category/date/headline practice templates, by design);
shortest_correct_unique 44; implausible_distractor 48 (practice).

Hold/quarantine defects:

- longest_correct_unique 53 — headline MCQ only 3 EN + 7 BN over
  4 days (≤2/day, rule holding); practice 43 (Dec 18: 16/60,
  Dec 20: 17/100 — practice tiers that draw options from other
  stories' values break length parity).
- stem_language_mismatch 39 — BN overlay stems still English
  (Dec 18: 12/13 CA) and EN-edition stems in Bengali (Dec 20:
  10/13 CA). Largest single user-visible defect class.
- distractor_type_mismatch 39 (practice only; e.g. key
  'প্রায় ৫ শতাংশ' vs '১৪.৪১ বিলিয়ন ডলার', 'কুমিল্লা-৪').
- generic_cloze_stem 27 (Dec 19 recall: '______ জন মানুষ রয়েছে।').
- explanation_quote_truncated 26 (Dec 19 practice, 200-char cap
  cutting mid-number: 'Tk22,00' for Tk22,000).
- cue_digit_script 17 (EN MCQ key in Bengali digits among Latin
  distractors; Dec 19: 6/13 CA, Dec 20: 10/13 CA; BN overlay clean).
- duplicate_question 11 — exact cross-day CA MCQ repeats
  (Dec 18: 3 of Dec 17; Dec 19: 3 EN + 3 BN of Dec 18) plus one
  within-edition Dec 20 practice/cloze pair. P2 cross-day guard
  (live Dec 21) should kill the story-level source of these.
- cloze_reconstruction_mismatch 8 (stem edited away from quote).
- trivial_hyphen_blank 7 (কুমিল্লা-______, রাজবাড়ী-______, C-______).
- stem_mangled 7 (Dec 19 practice: Latin sentence cut into a
  'কত?' tail, e.g. '...enact the কত?', '-35 unidentified people').
- numeric_ungrounded 6 (e.g. practice key '৯৭ % ডলার'; recall
  answer '14,' truncated; bail-hearing '20' absent from story text).
- cue_answer_in_stem 4; numeric_fragment 3 (Dec 19 MCQ key
  '১ হাজার' of '১ হাজার ৫১৩ কোটি'); negative_stem 3;
  answer_language_mismatch 3 (BN item, English-paragraph key);
  answer_unsupported 1 (BN vocab meaning expanded beyond record);
  blank_count 1 (recall card with no blank, answer in stem).

Zero in sample: duplicate/also-correct options under canonical
comparison, synonym-headword distractors, explanation key mismatch,
explanation unsupported number/entity, garbled text, conflicting
keys. Generation-time exact dedup works; canonical dedup is still
worth it (pick_distractors today happily picks both '1,400 people'
and '1400 people' as two distractors — reproduced in tests).

Longest-correct distribution, headline 25: unique-longest
1/1/0/1 EN and 2/2/1/2 BN (Dec 17–20); tied-longest 11–13/day;
unique-shortest 8–11 EN (numeric keys shorter than unit-bearing
distractors). Correct-letter balance 6/6/6/7 every day; practice
correct position exactly balanced by rotation.

## Shadow replacement need (Dec 19 / Dec 20)

Headline MCQ 25: must-replace (quarantine) 4 / 0; strict
(quarantine+hold) 8 / 11. Candidate pool to field 25 at observed
rates: 30 / 25 ignoring holds, 37 / 45 release-only. Spare pool
exists on paper (Dec 20: 12 stories without a CA MCQ, 10 unused
words, 8 unused phrases) but CA candidate yield per spare story is
unmeasured — pool math is necessary, not sufficient.
Practice: must-replace 10/120 and 1/100; strict 44 and 30;
release-only pool 190 and 143 candidates.

## Flags (all default off, identity when off)

- NIRJAS_QQ_DISTRACTOR_DEDUP — canonical dedup in
  convert.pick_distractors.
- NIRJAS_QQ_DIGIT_SCRIPT — digit-script normalisation in
  convert.build_ca_mcq.
- NIRJAS_QQ_EXPLANATION_CHECK — explanation_gate() problems only
  when on (not wired to the publish gate).
- NIRJAS_QQ_SHADOW — reserved shadow-logging hook.

## Promotion recommendation

Do not promote to gate yet. Promote in this order, each behind its
flag with a shadow day first: (1) digit-script + canonical dedup
(deterministic, zero sample false positives, fixes 17 cue items);
(2) quarantine-only checks at convert selection (duplicate,
numeric fragment/ungrounded, mangled stem) once the replacement
pool is measured — Dec 19 would have needed 4 MCQ replacements;
(3) hold-level checks as selection preference, never hard fail,
until stem-language overlay is fixed at source (39 items is a
composer gap, not a question defect to quarantine around).
