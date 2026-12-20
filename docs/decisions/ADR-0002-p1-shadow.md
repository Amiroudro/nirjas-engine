# ADR-0002 — P1 selection ships shadow-only (2026-12-20)
Decision: P1 taxonomy/features/selection/store/primary-sources
built; live selection unchanged. Shadow runs after each daily
run (NIRJAS_P1_SHADOW=0 disables), fail-open, writes
runs/<date>/p1-shadow-<date>.json + SQLite index ingest.
Evidence: replay Dec19/20 precision@15 PROXY current 1.00
(circular) vs P1 0.13/0.00-0.07; yield 30 both; dup 0 both.
Exit test (>=0.75) not met on proxy labels; proxy measures
agreement with incumbent, not quality. No human judged set
(300/3 raters/alpha>=0.7) exists yet.
Promotion requires: real judged set OR operator-labelled
shadow review over >=7 days showing P1 top-15 quality >=
current, plus convertibility proof through Step4/5/6.
Rollback: NIRJAS_P1_SHADOW=0; delete p1_* modules.
