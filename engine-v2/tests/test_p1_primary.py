#!/usr/bin/env python3
"""P1 slice C tests — primary sources. Offline (mock fetch/robots).
Run: python3 tests/test_p1_primary.py  (from engine-v2/ or anywhere)
"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import p1_primary_sources as ps  # noqa: E402

PASSES, FAILURES = [], []


def check(name, cond, detail=""):
    (PASSES if cond else FAILURES).append(name)
    print(f"  {'PASS' if cond else 'FAIL'}: {name}"
          + (f" — {detail}" if detail else ""))


RSS = """<rss><channel><item><title>IMF Executive Board Concludes
Article IV Consultation</title><link>https://example.org/a?utm_source=x</link>
<pubDate>Wed, 17 Dec 2026 10:00:00 GMT</pubDate>
<description>Summary text here.</description></item></channel></rss>"""
LISTING = """<html><a href="/news/1">Bangladesh Bank issues new circular
on export proceeds</a> 01/12/2026
<a href="/about">About Us</a></html>"""


def entry(**kw):
    base = dict(id="t", name="Test Source", base_url="https://example.org",
                route_url="https://example.org/feed", route_kind="rss",
                content_type="test", taxonomy=["bangladesh/economy"])
    base.update(kw)
    return base


def main():
    # 1. registry schema
    check("registry schema valid", ps.validate_registry() == [],
          str(ps.validate_registry()))
    ids = {e["id"] for e in ps.REGISTRY}
    for want in ("pid", "bangladesh-bank", "bgpress", "dpp",
                 "un-digital-library", "imf", "world-bank", "adb",
                 "who-bangladesh", "supreme-court", "bbs", "dse", "cse"):
        check(f"registry has {want}", want in ids)
    check("schema catches bad entry",
          ps.validate_registry([entry(route_kind="carrier-pigeon")]) != [])
    check("schema catches duplicate id",
          ps.validate_registry([entry(), entry()]) != [])

    # 2. disabled by default (no env, fetch must not be called)
    os.environ.pop(ps.ENV_ENABLE, None)
    called = []
    out = ps.collect_primary(fetch_fn=lambda u: called.append(u) or RSS,
                             robots_fn=lambda u: True,
                             wait_fn=lambda u: True)
    check("disabled by default returns []", out == [])
    check("disabled by default never fetches", called == [])
    check("ENABLED_DEFAULT is False", ps.ENABLED_DEFAULT is False)

    # 3. enabled: step1 item shape
    items = ps.collect_primary(enabled=True, registry=[entry()],
                               fetch_fn=lambda u: RSS,
                               robots_fn=lambda u: True,
                               wait_fn=lambda u: True)
    check("enabled returns 1 item", len(items) == 1, str(items))
    if items:
        check("item shape = step1 keys",
              set(items[0]) == {"title", "url", "source", "section",
                                "published", "summary", "found_via",
                                "title_source"}, str(sorted(items[0])))
        check("tracking params stripped", "utm_" not in items[0]["url"])
        check("found_via primary:<id>",
              items[0]["found_via"] == "primary:t")

    # 4. failure isolation: first route raises, second still collects
    def flaky(url):
        if "bad" in url:
            raise ConnectionError("boom")
        return RSS
    reg = [entry(id="bad", route_url="https://bad.example.org/feed"),
           entry(id="good")]
    items = ps.collect_primary(enabled=True, registry=reg, fetch_fn=flaky,
                               robots_fn=lambda u: True,
                               wait_fn=lambda u: True)
    check("failure isolation in collect", len(items) == 1, str(items))
    results = ps.probe_all(registry=reg, fetch_fn=flaky,
                           robots_fn=lambda u: True, wait_fn=lambda u: True)
    check("failure isolation in probe",
          [r["status"] for r in results] == ["dead", "live"],
          str([r["status"] for r in results]))

    # 5. robots-blocked route skipped, never fetched
    fetched = []
    items = ps.collect_primary(
        enabled=True, registry=[entry()],
        fetch_fn=lambda u: fetched.append(u) or RSS,
        robots_fn=lambda u: False, wait_fn=lambda u: True)
    check("robots-blocked skipped", items == [] and fetched == [])
    r = ps.probe_entry(entry(), fetch_fn=lambda u: RSS,
                       robots_fn=lambda u: False, wait_fn=lambda u: True)
    check("robots-blocked probes as blocked",
          r["status"] == "blocked" and r["robots_status"] == "disallowed")

    # 6. crawl-delay >60s (wait_fn False) = blocked, never fetched
    fetched.clear()
    r = ps.probe_entry(entry(),
                       fetch_fn=lambda u: fetched.append(u) or RSS,
                       robots_fn=lambda u: True, wait_fn=lambda u: False)
    check("slow-crawl route blocked, not fetched",
          r["status"] == "blocked" and fetched == [])

    # 7. 403 = blocked honestly; 404 = dead
    class HttpErr(Exception):
        def __init__(self, code):
            self.code = code
    for code, want in ((403, "blocked"), (404, "dead")):
        def boom(url, code=code):
            raise HttpErr(code)
        r = ps.probe_entry(entry(), fetch_fn=boom,
                           robots_fn=lambda u: True, wait_fn=lambda u: True)
        check(f"HTTP {code} probes as {want}", r["status"] == want)

    # 8. listing parser: real link kept w/ visible date, nav dropped
    items = ps.parse_listing(LISTING, entry(route_kind="listing",
                                            route_url="https://example.org/"))
    check("listing parses 1 content item", len(items) == 1, str(items))
    if items:
        check("listing date from page, not invented",
              items[0]["published"] == "01/12/2026")
    check("newest_date parses dd/mm/yyyy",
          str(ps.newest_date(items).date()) == "2026-12-01")

    # 9. machine-readable probe output exists and is honest-shaped
    path = BASE / "rules" / "primary_sources.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        check("primary_sources.json checked_at set",
              bool(data.get("checked_at")), str(data.get("checked_at")))
        check("primary_sources.json disabled by default",
              data.get("enabled_by_default") is False)
        check("all statuses in enum",
              all(s["status"] in ps.STATUSES for s in data["sources"]))
        check("json covers whole registry",
              {s["id"] for s in data["sources"]} == ids)
    else:
        check("primary_sources.json exists", False, str(path))

    print(f"\n{len(PASSES)} passed, {len(FAILURES)} failed")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
