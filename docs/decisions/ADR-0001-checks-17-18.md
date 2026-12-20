# ADR-0001: Blocking checks 17 (freshness) and 18 (route-health)

Context: MASTER_PROMPT P0 adds both as blocking. Risk: a new check
blocks tomorrow's edition or a fallback tier.
Evidence: enabled-route stale share on healthy main runs —
Dec 18: 14/66 (21%), Dec 19: 16/76 (21%), Dec 20: 18/75 (24%).
Fallback route sets: 7 routes, 100% stale by construction (cached
articles). Route-health was computed but never persisted (report
showed None on cached/fallback paths).
Choice: check 17 blocks only when >50% of enabled routes stale AND
>=20 enabled routes (fallback exempt). Check 18 requires
route-health-<date>.json or stats.route_health; run_v2 now derives
and writes it on every path. Gate total 16 -> 18 everywhere
(nirjas-run GATE_TOTAL, publish tally len(checks)).
Cost: gate is stricter; a collapsed collection (>50% stale) now
stops at the human gate instead of auto-publishing thin.
Rollback: remove put(17)/put(18) + GATE_TOTAL=16 (one commit).
Verified: Dec 20 gate 18/18, exit 0; P0 tests green.
