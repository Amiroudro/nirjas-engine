#!/usr/bin/env python3
"""Weekly route-health check for the v2 source registry (SOURCES.md).

Stdlib only (plus the engine's own common + step1_collect parsers,
so results are exactly what the engine would see). Checks every
registry route — HTTP + freshness — and prints a per-source
alive/stale/blocked table with a summary line.

Exit 0: no live route regressed (a blocked route that starts
working prints "NEW — now works, consider wiring" and is good
news, not a failure).
Exit 1: at least one route that was live is now dead/stale.

Usage:  python3 tools/check_routes.py [--json]   (from engine-v2/)
Update SOURCES.md whenever this reports a change.

2026-12-19 (adopt-list #2): structured per-route records with
stable error codes, a summary with partial-coverage warning
(route_health.py), 403/429 stop-origin within the check (a host
that refuses is not asked again for its other routes), and
routes_registry.json records checked as candidates (enabled or
not -- the weekly check is where a candidate proves itself
before enablement). --json prints the structured report instead
of the table; exit codes are unchanged.
"""
import json
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import common  # noqa: E402
import route_health  # noqa: E402
import step1_collect as s1  # noqa: E402

YEAR = str(datetime.now(timezone.utc).year)
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")

# (paper, method label, kind, target, expected, flaky_ok)
# kind: rss | sitemap | sitemap-index | bing
# expected: "live" | "blocked"  (stale counts as not-live)
# flaky_ok: an HTTP-200-but-0-items result is a known truncation,
# not a regression (Daily Star sitemap child only).
ROUTES = [
    ("Prothom Alo Bangla", "RSS /feed", "rss",
     "https://www.prothomalo.com/feed", "live", False),
    ("Prothom Alo Bangla", "news sitemap", "sitemap",
     "https://www.prothomalo.com/news_sitemap.xml", "live", False),
    ("Prothom Alo English", "RSS /feed", "rss",
     "https://en.prothomalo.com/feed", "live", False),
    ("Prothom Alo English", "news sitemap", "sitemap",
     "https://en.prothomalo.com/news_sitemap.xml", "live", False),
    ("Jugantor", "news sitemap", "sitemap",
     "https://www.jugantor.com/news_sitemap.xml", "live", False),
    ("The Business Standard", "sitemap index", "sitemap-index",
     "https://www.tbsnews.net/sitemap.xml", "live", False),
    ("The Daily Star", f"sitemap {YEAR} child", "sitemap",
     f"https://www.thedailystar.net/sitemaps/{YEAR}/sitemap-{YEAR}-1.xml",
     "live", True),
    ("bdnews24", "news sitemap", "sitemap",
     "https://bdnews24.com/news_sitemap.xml", "live", False),
    ("The Daily Star", "Bing site:thedailystar.net", "bing",
     "site:thedailystar.net", "live", False),
    ("The Business Standard", "Bing site:tbsnews.net", "bing",
     "site:tbsnews.net", "live", False),
    ("Dhaka Tribune", "Bing site:dhakatribune.com", "bing",
     "site:dhakatribune.com", "live", False),
    ("The Financial Express", "Bing site:thefinancialexpress.com.bd",
     "bing", "site:thefinancialexpress.com.bd", "live", False),
    ("Prothom Alo English", "Bing site:en.prothomalo.com", "bing",
     "site:en.prothomalo.com", "live", False),
    ("Ittefaq", "Bing site:ittefaq.com.bd", "bing",
     "site:ittefaq.com.bd", "live", False),
    ("Bangla Tribune", "Bing site:banglatribune.com", "bing",
     "site:banglatribune.com", "live", False),
    ("Jago News 24", "Bing site:jagonews24.com", "bing",
     "site:jagonews24.com", "live", False),
    ("bdnews24", "Bing site:bdnews24.com", "bing",
     "site:bdnews24.com", "live", False),
    ("UNB", "Bing site:unb.com.bd", "bing",
     "site:unb.com.bd", "live", False),
    ("BSS", "Bing site:bssnews.net", "bing",
     "site:bssnews.net", "live", False),
    ("New Age", "Bing site:newagebd.net", "bing",
     "site:newagebd.net", "live", False),
    # Level 2 (added 2026-12-09, enrichment; probe-verified).
    ("Daily Bangladesh", "news sitemap", "sitemap",
     "https://www.daily-bangladesh.com/news-sitemap.xml", "live", False),
    ("Ajker Patrika", "news sitemap", "sitemap",
     "https://www.ajkerpatrika.com/news-sitemap.xml", "live", False),
    ("Amar Desh", "news sitemap", "sitemap",
     "https://www.dailyamardesh.com/news-sitemap.xml", "live", False),
    ("The Bangladesh Today", "RSS /feed", "rss",
     "https://thebangladeshtoday.com/feed", "live", False),
    ("Daily Azadi", "RSS /feed", "rss",
     "https://www.dainikazadi.net/feed", "live", False),
    ("Sonali Sangbad", "RSS /feed", "rss",
     "https://www.sonalisangbad.com/feed", "live", False),
    ("Dhaka Post", "Bing site:dhakapost.com", "bing",
     "site:dhakapost.com", "live", False),
    ("Daily Sun", "Bing site:daily-sun.com", "bing",
     "site:daily-sun.com", "live", False),
    ("RTV Online", "Bing site:rtvonline.com", "bing",
     "site:rtvonline.com", "live", False),
    ("Sarabangla", "Bing site:sarabangla.net", "bing",
     "site:sarabangla.net", "live", False),
    ("NewsBangla24", "Bing site:newsbangla24.com", "bing",
     "site:newsbangla24.com", "live", False),
    ("Bangladesh Post", "Bing site:bangladeshpost.net", "bing",
     "site:bangladeshpost.net", "live", False),
    ("The Asian Age", "Bing site:dailyasianage.com", "bing",
     "site:dailyasianage.com", "live", False),
    ("Naya Diganta", "Bing site:dailynayadiganta.com", "bing",
     "site:dailynayadiganta.com", "live", False),
    ("Inqilab", "Bing site:dailyinqilab.com", "bing",
     "site:dailyinqilab.com", "live", False),
    ("Desh Rupantor", "Bing site:deshrupantor.com", "bing",
     "site:deshrupantor.com", "live", False),
    ("Kalbela", "Bing site:kalbela.com", "bing",
     "site:kalbela.com", "live", False),
    ("Shomoyer Alo", "Bing site:shomoyeralo.com", "bing",
     "site:shomoyeralo.com", "live", False),
    ("The Daily Observer", "Bing site:observerbd.com", "bing",
     "site:observerbd.com", "live", False),
    ("Ittefaq English", "Bing site:en.ittefaq.com.bd", "bing",
     "site:en.ittefaq.com.bd", "live", False),
    # Blocked from this VM (expected — a route that starts working
    # is reported as NEW, not as a failure).
    ("Bangladesh Pratidin", "RSS", "rss",
     "https://www.bd-pratidin.com/rss", "blocked", False),
    ("Kaler Kantho", "RSS", "rss",
     "https://www.kalerkantho.com/rss", "blocked", False),
    ("Samakal", f"daily sitemap {TODAY}", "sitemap",
     f"https://samakal.com/sitemap/sitemap-daily-{TODAY}.xml",
     "blocked", False),
    ("Bonik Barta", "RSS", "rss",
     "https://www.bonikbarta.net/rss", "blocked", False),
    ("Bangla Tribune", "RSS (direct)", "rss",
     "https://www.banglatribune.com/rss", "blocked", False),
    ("Jago News 24", "RSS (direct)", "rss",
     "https://www.jagonews24.com/rss", "blocked", False),
    ("UNB", "RSS (direct)", "rss",
     "https://unb.com.bd/rss", "blocked", False),
    ("BSS", "RSS (direct)", "rss",
     "https://www.bssnews.net/rss", "blocked", False),
    ("New Age", "RSS (direct)", "rss",
     "https://www.newagebd.net/rss", "blocked", False),
    ("Dhaka Tribune", "/feed (direct)", "rss",
     "https://www.dhakatribune.com/feed", "blocked", False),
    ("The Financial Express", "sitemap", "sitemap",
     "https://thefinancialexpress.com.bd/sitemap.xml", "blocked", False),
    ("The Business Standard", "RSS", "rss",
     "https://www.tbsnews.net/rss.xml", "blocked", False),
    ("The Daily Star", "RSS", "rss",
     "https://www.thedailystar.net/rss.xml", "blocked", False),
]


def _fresh(dates):
    return bool(dates) and (datetime.now(timezone.utc) - max(dates)).days <= 2


def _parse(text, label):
    """Parse fetched text the way the engine would. Returns
    (items, latest_iso_or_None, format)."""
    if "<item>" in text:
        items = s1.parse_rss_items(text, label, "rss")
        fmt = "rss"
    elif "<news:title>" in text:
        items = s1.parse_news_sitemap(text, label)
        fmt = "news-sitemap"
    elif "<sitemapindex" in text:
        fmt = "sitemap-index"
        cutoff = datetime.now(timezone.utc) - timedelta(days=2)
        children = []
        for block in re.findall(r"<sitemap>(.*?)</sitemap>", text, re.S):
            loc = s1._grab(block, "loc")
            mod = s1._grab(block, "lastmod")
            dt = common.parse_pubdate(mod) if mod else None
            if loc and dt and dt >= cutoff:
                children.append(loc)
        return children, None, fmt
    elif "<urlset" in text:
        items = s1.parse_plain_sitemap(
            text, label,
            cutoff=datetime.now(timezone.utc) - timedelta(days=2))
        fmt = "plain-sitemap"
    else:
        return [], None, "not-a-feed"
    dates = [common.parse_pubdate(i.get("published") or "")
             for i in items if i.get("published")]
    dates = [d for d in dates if d]
    latest = max(dates).isoformat() if dates else None
    return items, latest, fmt


def check_one(paper, method, kind, target, expected, flaky_ok,
              timeout=15):
    """Returns (actual, items, latest, note, error_code) where
    actual is one of live / stale / blocked / flaky-empty /
    skipped_stop_origin."""
    url = target
    if "{" in url:  # daily/monthly sitemap pattern: check today
        try:
            import route_registry as _rr
            url = _rr.expand_url_pattern(url)[0]
        except Exception:
            pass
    if kind == "bing":
        url = ("https://www.bing.com/news/search?q="
               + urllib.parse.quote(target) + "&format=rss")
    stopped = common.host_stopped_reason(url)
    if stopped:
        return ("skipped_stop_origin", 0, None,
                f"host stopped earlier in this check ({stopped})",
                stopped)
    if not common.robots_allowed(url):
        return "blocked", 0, None, "blocked by robots.txt", "robots_denied"
    if not common.robots_wait(url):
        return ("blocked", 0, None, "robots crawl-delay > 60s",
                "slow_crawl_required")
    try:
        text = common.fetch_text(url, timeout=timeout)
    except Exception as e:
        try:
            import fetch_guard as _fg
            code = _fg.error_code(e)
        except Exception:
            code = "fetch_failed"
        return "blocked", 0, None, f"fetch failed: {e}", code
    if kind == "bing":
        items = s1.parse_rss_items(text, "Bing News", "bing")
        dates = [common.parse_pubdate(i.get("published") or "")
                 for i in items if i.get("published")]
        dates = [d for d in dates if d]
        latest = max(dates).isoformat() if dates else None
        if not items:
            return "blocked", 0, None, "HTTP 200, 0 items", "no_items"
        return ("live" if _fresh(dates) else "stale", len(items), latest,
                f"HTTP 200, {len(items)} items", "")
    if kind == "api":
        parsed = s1.parse_wp_rest(text, paper)
        latest, fmt = None, "wp-rest"
    else:
        parsed, latest, fmt = _parse(text, paper)
    if fmt == "sitemap-index":
        if parsed:
            return "live", len(parsed), None, \
                f"HTTP 200, {len(parsed)} fresh child sitemap(s)", ""
        return ("blocked", 0, None, "HTTP 200, no fresh child sitemaps",
                "no_items")
    if fmt == "not-a-feed":
        return "blocked", 0, None, \
            f"HTTP 200, {len(text.encode('utf-8', 'ignore'))} bytes, not a feed", \
            "not_a_feed"
    if not parsed:
        if flaky_ok:
            return "flaky-empty", 0, None, \
                "HTTP 200, 0 in-window items (known truncation)", ""
        return "blocked", 0, None, "HTTP 200, 0 items", "no_items"
    dates = [common.parse_pubdate(i.get("published") or "")
             for i in parsed if i.get("published")]
    dates = [d for d in dates if d]
    return ("live" if _fresh(dates) else "stale", len(parsed), latest,
            f"HTTP 200, {len(parsed)} items ({fmt})", "")


def _all_routes():
    """Hardcoded routes + registry candidates (expected blocked
    until proven: a candidate that answers live prints NEW, which
    is the signal to consider enabling it in the collector)."""
    routes = list(ROUTES)
    try:
        import route_registry as _rr
        registry, problems = _rr.load_registry()
        for route in registry:
            kind = {"rss": "rss", "sitemap": "sitemap",
                    "news-sitemap": "sitemap", "section": "sitemap",
                    "api": "api", "bing": "rss"}[route["kind"]]
            routes.append((route["name"],
                           f"registry {route['kind']}"
                           + ("" if route.get("enabled")
                              else " (candidate, disabled)"),
                           kind, route["url"],
                           "live" if route.get("enabled") else "blocked",
                           False))
        if problems:
            print(f"route registry invalid (candidates skipped): "
                  f"{problems}")
    except Exception as exc:
        print(f"route registry unreadable (candidates skipped): {exc}")
    return routes


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    records = []
    for paper, method, kind, target, expected, flaky_ok in _all_routes():
        actual, n, latest, note, code = check_one(
            paper, method, kind, target, expected, flaky_ok)
        records.append({
            "paper": paper, "method": method, "kind": kind,
            "target": target,
            "host": route_health.route_host(kind, target),
            "expected": expected, "actual": actual, "items": n,
            "latest_item": latest, "note": note,
            "error_code": code,
            "verdict": route_health.verdict_for(expected, actual)})
    summary = route_health.summarize(records)
    if as_json:
        print(json.dumps(route_health.report(
            records, datetime.now(timezone.utc).isoformat()),
            ensure_ascii=False, indent=2))
    else:
        print("Nirjas engine v2 — route health check "
              f"({datetime.now(timezone.utc).date().isoformat()})")
        print(f"{'source':22s} {'method':38s} {'actual':22s} "
              f"{'items':>5s}  latest / note")
        for rec in records:
            verdict = {"regression": "REGRESSION",
                       "new": "NEW — now works, consider wiring",
                       "still_blocked": "still blocked (expected)",
                       "flaky_known":
                           "flaky, known truncation (not a regression)",
                       }.get(rec["verdict"], "")
            print(f"{rec['paper'][:22]:22s} {rec['method'][:38]:38s} "
                  f"{rec['actual']:22s} {rec['items']:5d}  "
                  f"{rec['latest_item'] or ''} {rec['note']} {verdict}")
        print(f"\nALIVE {summary['live']} / STALE {summary['stale']} / "
              f"BLOCKED {summary['blocked']} / FLAKY-EMPTY "
              f"{summary['flaky_empty']} / SKIPPED-STOP-ORIGIN "
              f"{summary['skipped_stop_origin']} — regressions: "
              f"{summary['regressions']}, newly working: "
              f"{summary['new']}")
        if summary["partial_coverage_warning"]:
            print(f"WARNING: {summary['warning']}")
    if summary["regressions"]:
        if not as_json:
            print("REGRESSION: a live route is dead — update SOURCES.md "
                  "and fix or drop the route.")
        return 1
    if summary["new"] and not as_json:
        print("NOTE: a blocked route now works — update SOURCES.md "
              "and consider wiring it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
