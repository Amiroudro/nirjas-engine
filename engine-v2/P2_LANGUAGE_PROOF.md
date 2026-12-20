# P2 language proof — 2026-12-20

Scratch: ~/workspace/p2-proof-2026-12-20/ (run-2026-12-19,
run-2026-12-20 copied from p1-convert-proof pool300u; editions
scratch copy). Live editions untouched.

| Metric | Dec19 base | Dec19 P2 | Dec20 base | Dec20 P2 |
|---|---|---|---|---|
| Stories | 30 | 30 | 27 | 22 |
| Gate | 18/18 | 18/18 | 18/18 | 18/18 |
| bn_sense severe | 0 | 0 | 0 | 0 |
| EN-translation drops | 33 | 21 | 169 | 171 |
| Words/phrases/MCQ | 20/10/25 | 20/10/25 | 20/10/25 | 20/10/25 |

Headline defects fixed: 'There are 9 district' -> 'There are 9
districts'; 'The Farmers is currently around 6 to 7' -> abstain;
'Bangladesh falls 75'/'Number rises 200' -> abstain;
'Water rises 54%' (oil) -> 'Oil rises 54%'; 'Exports fall 9.25%'
unchanged. Remaining weak: bare-count headlines grammatical but
thin; duplicate bare-count headlines possible (17 unions x2).

Cross-day: Dec19 vs Dec18 incumbent 2 stale; Dec20 vs Dec19
proof 6 stale (shipbreaking verbatim), 0 updates, 21 new.
Guard wired in convert (lookback 3, fail-open, rollback flag).

Gold: tests/gold/gold_pairs_v1.json 68 pairs Dec17-20,
17 strict-numeral exclusions recorded. TM skip (0/205 exact).

Suites: p2_en_composition 49, p2_cross_day 12, p2_gold 9,
p1/p0/bn_sense/content/adopt/story-count/study-brief/step3 pass.
