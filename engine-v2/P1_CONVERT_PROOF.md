# P1 shadow-convert proof — 2026-12-20 (ADR-0004)

Scratch: ~/workspace/p1-convert-proof-2026-12-20/ (pool30-*,
pool174-*, pool174u-*, pool300u-*). Cached articles/clusters/
bodies/sources copied from runs/<date>; live editions and
tomorrow's run untouched. Each variant: run_v2 pipeline
(Step 4/5/6/7/8/9/10) -> convert_to_app -> export -> publish
gate --check (18 checks) in scratch editions copy.

| Variant | Dec 19 yield | Dec 20 yield | Gate | bn_sense severe | Vocab |
|---|---|---|---|---|---|
| Strict top-30 | ~2 (convert abort, phrases) | pipeline only | 10/18 Dec19 | 0 | 5/2, 8/2 w/p |
| Pool174 + BN filter | 11 | 11 | 16/18 | 0 | 20/10/5 |
| Pool174 unfiltered | 16 | 16 | 18/18 | 0 | 20/10/5 |
| Pool300 unfiltered | 30 | 27 | 18/18 | 0 | 20/10/5 |

Drop diagnosis: BN-headline picks drop at convert "Bengali
headline has no English translation" (104/101 of pool174u
drops); EN-headline picks drop "no Bengali headline can be
built" (9/11) + per-story quality (23/21). Eligible pool
373/417 at quality floor 0.25; BN filter collapses it to
53/64. Pool depth, not page quality, carries yield — same
architecture as incumbent keep+maybe-promotion (pool 174,
converted 30/25).

Final (pool300): MCQ 25 both, revision 5, duplicate
headlines/URLs 0 both, content gate pass (failures only on
convert-dropped stories, advisory), cross-source advisory
Dec19 14 corroborated/5 conflict/10 single, Dec20 16/2/11.
BN eye-read sample: mostly real source Bengali, readable
(e.g. ইউরোপের বাজারে ১০ মাসে পোশাক রপ্তানি কমেছে ৯.২৫ শতাংশ;
দেশে রোহিঙ্গার প্রকৃত সংখ্যা '১৫ লাখের বেশি'); occasional
template headline (জাহাজ ভাঙা শ্রমিক চট্টগ্রাম ২২,০০০ টাকা).
EN template headlines weak (There are 9 district).
