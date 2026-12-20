# ADR-0003 — Autonomous benchmark; P1 wins signals, promotion gated on convertibility (2026-12-20)

Decision: evaluation is fully autonomous (master prompt principle
12). No human labeling/rating will be requested. Proxy precision
(ADR-0002) is retired as a promotion criterion: it measured
agreement with the incumbent.

Benchmark: engine-v2/p1_benchmark.py (p1-benchmark/1), report
engine-v2/p1_benchmark_report.json. Objective signals only:
PYQ topic weights (pyq-bank, 2023-2026, predates replay),
corroboration across copy-excluded hosts, primary-source hosts,
source independence, freshness, numeric grounding, Bengali
buildability proxy, node coverage, redundancy, quarantine
(>=2 red flags = abstain). Syllabus-node hit and PYQ hit rate are
reported but EXCLUDED from the composite: P1 hard-rejects
no_node, so both are ~1.0 by construction. Overlap is named
overlap, never precision. Split: calibrate Dec 17-18, evaluate
Dec 19-20 untouched.

Evidence (held-out): composite incumbent 0.411/0.406 vs P1
chosen variant v1-corroboration-up 0.519/0.534 (default weights
0.504/0.524). P1 wins corroboration (0.23 vs 0.00/0.03), node
coverage (20 vs 12/9 nodes; 2-day union 24/30 vs 15/30),
Bengali headline rate (0.83-0.87 vs 0.24-0.31), mean PYQ weight,
quarantine (0 vs 0/1). Incumbent wins source independence
slightly (0.38 vs 0.33-0.37; its picks concentrate in TBS
13/29 and 11/29) and freshness rate (0.93/1.00 vs 0.83/0.90).
Primary-source rate 0 for both: primary routes are not wired
into collection. Hard negatives 7/7 blocked (clickbait, stale,
headline-only, trivia, prompt-injection, malformed, ungrounded
number). Duplicate rate 0 both; near-duplicate pairs 0 both.

Promotion verdict: NOT YET. P1 beats the incumbent on
independent signals, but end-to-end convertibility is unproven:
only 10%/30% of P1 picks were in the items pool that passed
Step 4/5/6 (the rest were never attempted, not failed), and no
P1-selected edition has passed convert + gate 18/18 + bn_sense
0 severe. Promoting selection alone risks yield collapse at the
~20% convert rate. Exact gap: shadow-convert P1 top-30 through
Step 4/5/6 + convert + gate on >=2 days; promote (with rollback
flag NIRJAS_P1_SELECTION=0) only if yield >=20, gate 18/18,
bn_sense 0 severe, duplicate <5%.

Rollback: delete p1_benchmark.py; shadow unchanged
(NIRJAS_P1_SHADOW=0 disables). Live selection untouched.
