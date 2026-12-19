#!/usr/bin/env python3
"""Structured route-health reporting (adopted pattern, 2026-12-19).

Adapted from the Astra publisher preflight report (audit
adopt-list #2): per-source records with stable error codes and a
summary with an explicit partial-coverage warning, instead of a
table a human must eyeball. Used by tools/check_routes.py
(--json) and by the collector's sources report summary.

A route record: {paper, method, kind, target, host, expected,
actual, items, latest_item, note, error_code, verdict} where
actual is live | stale | blocked | flaky-empty |
skipped_stop_origin and verdict is ok | regression | new |
still_blocked | flaky_known | skipped.
"""
from urllib.parse import urlparse


def route_host(kind, target):
    if kind == "bing":
        return (target or "").removeprefix("site:")
    return urlparse(target or "").hostname or ""


def verdict_for(expected, actual):
    if actual == "skipped_stop_origin":
        # The origin refused earlier in this check; an expected-live
        # route we could not even ask is a regression signal, an
        # expected-blocked one is just still blocked.
        return "regression" if expected == "live" else "still_blocked"
    if expected == "live" and actual not in ("live", "flaky-empty"):
        return "regression"
    if expected == "blocked" and actual == "live":
        return "new"
    if expected == "blocked":
        return "still_blocked"
    if actual == "flaky-empty":
        return "flaky_known"
    return "ok"


def summarize(records):
    """Counts + partial-coverage warning for route records."""
    counts = {"configured": len(records), "live": 0, "stale": 0,
              "blocked": 0, "flaky_empty": 0,
              "skipped_stop_origin": 0, "regressions": 0, "new": 0}
    for rec in records:
        actual = rec.get("actual")
        if actual == "flaky-empty":
            counts["flaky_empty"] += 1
        elif actual in counts:
            counts[actual] += 1
        if rec.get("verdict") == "regression":
            counts["regressions"] += 1
        if rec.get("verdict") == "new":
            counts["new"] += 1
    expected_live = sum(1 for r in records
                        if r.get("expected") == "live")
    live = counts["live"] + counts["flaky_empty"]
    counts["expected_live"] = expected_live
    counts["coverage"] = (round(live / expected_live, 3)
                          if expected_live else None)
    counts["partial_coverage_warning"] = bool(
        expected_live and live < expected_live)
    if counts["partial_coverage_warning"]:
        counts["warning"] = (
            f"partial coverage: {live}/{expected_live} expected-live "
            "routes are live; the edition is built from the routes "
            "that answered, and the missing ones are named in the "
            "per-route records")
    else:
        counts["warning"] = ""
    return counts


def report(records, generated_at):
    return {
        "generated_at": generated_at,
        "kind": "route-health",
        "summary": summarize(records),
        "routes": records,
    }
