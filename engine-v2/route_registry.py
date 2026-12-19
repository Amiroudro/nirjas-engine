#!/usr/bin/env python3
"""Collector route registry: integration point for new publishers.

2026-12-19 expanded scope: make blocked publishers actually
collect through legitimate routes only (RSS / sitemap / news
sitemap / AMP / publisher API / section feeds), robots-compliant,
honest UA, NO bot-protection bypass, UA spoofing, CAPTCHA solving
or proxy tricks. A separate route-engineering pass live-tests the
publisher roster and produces routes.json; this module is where
proven routes land in the collector safely:

  * Registry file: engine-v2/routes_registry.json (ours, committed
    shape below). External candidate files (the route pass's
    routes.json) are normalised by normalise_candidates() and are
    NEVER auto-enabled: a candidate becomes a collecting route
    only when it is copied into the registry with enabled=true
    after the weekly route check (tools/check_routes.py) proves
    it, or explicitly staged enabled with failure isolation.
  * Every route is failure-isolated: its own timeout, its own
    try/except, its own report record. One dead/slow/hostile
    route can never take the morning collection down.
  * Stop-origin applies per host (fetch_guard.HostHealth): a
    newly-wired publisher that starts 403ing is stopped for the
    run, not hammered.
  * Robots is checked before every fetch (common.robots_allowed)
    and crawl-delay honoured (common.robots_wait).

Registry record shape:
  {"name": "Paper", "host": "www.example.com",
   "kind": "rss|sitemap|news-sitemap|section|api|bing",
   "url": "https://www.example.com/feed",
   "enabled": false, "timeout": 15,
   "provenance": "how this route was proven, when"}
Disabled records are documentation + weekly-check targets; the
collector skips them. The shipped registry starts with zero
enabled routes, so tomorrow's 08:00 run is byte-for-byte the
proven collection until a route is deliberately enabled.
"""
import json
from pathlib import Path
from urllib.parse import urlparse

HERE = Path(__file__).resolve().parent
REGISTRY_PATH = HERE / "routes_registry.json"
KINDS = ("rss", "sitemap", "news-sitemap", "section", "api",
         "bing")
DEFAULT_TIMEOUT = 15
MAX_TIMEOUT = 30


def validate_route(route):
    """Problems list for one registry record ([] = well-formed)."""
    if not isinstance(route, dict):
        return ["route is not an object"]
    problems = []
    if not str(route.get("name") or "").strip():
        problems.append("name missing")
    if route.get("kind") not in KINDS:
        problems.append(f"kind {route.get('kind')!r} not in {KINDS}")
    url = route.get("url") or ""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        problems.append(f"url {url!r} is not an http(s) URL")
    host = route.get("host") or ""
    if host and parts.hostname and host.lower() != parts.hostname.lower():
        problems.append(f"host {host!r} != url host {parts.hostname!r}")
    if not isinstance(route.get("enabled"), bool):
        problems.append("enabled must be an explicit bool "
                        "(no implicit enablement)")
    timeout = route.get("timeout", DEFAULT_TIMEOUT)
    if not isinstance(timeout, (int, float)) or not (
            1 <= timeout <= MAX_TIMEOUT):
        problems.append(f"timeout {timeout!r} outside 1..{MAX_TIMEOUT}")
    if route.get("enabled") and not str(
            route.get("provenance") or "").strip():
        problems.append("enabled route needs provenance (how/when "
                        "this route was proven to collect)")
    return problems


def load_registry(path=None):
    """(routes, problems). Missing file -> ([], []) : no registry
    is a valid, safe state (proven hardcoded routes only)."""
    path = Path(path) if path else REGISTRY_PATH
    if not path.exists():
        return [], []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [], [f"registry unreadable: {exc}"]
    routes = data.get("routes") if isinstance(data, dict) else data
    if not isinstance(routes, list):
        return [], ["registry routes is not a list"]
    problems = []
    seen = set()
    for route in routes:
        problems.extend(
            f"{route.get('name', '?')}: {p}"
            for p in validate_route(route))
        key = (route.get("name"), route.get("url"))
        if key in seen:
            problems.append(f"duplicate route {key}")
        seen.add(key)
    # Fail safe: a malformed registry enables nothing.
    if problems:
        return [], problems
    return routes, []


def expand_url_pattern(url, day=None):
    """Expand {YYYY-MM-DD} / {YYYY-MM} placeholders in a route URL.

    Daily sitemaps (Sangram, Barta24) need today + yesterday in
    Asia/Dhaka -- at 08:00 today's file may hold only the early
    items while yesterday's holds the full day. Monthly sitemaps
    (Amader Shomoy) need the current month. Returns a list of
    concrete URLs (one for a plain URL).
    """
    from datetime import datetime, timedelta
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Asia/Dhaka")
    except Exception:
        from datetime import timezone
        tz = timezone(timedelta(hours=6))
    today = day or datetime.now(tz).date()
    if "{YYYY-MM-DD}" in url:
        return [url.replace("{YYYY-MM-DD}", d.isoformat())
                for d in (today, today - timedelta(days=1))]
    if "{YYYY-MM}" in url:
        return [url.replace("{YYYY-MM}", today.strftime("%Y-%m"))]
    return [url]


def enabled_routes(path=None):
    routes, _problems = load_registry(path)
    return [r for r in routes if r.get("enabled")]


def normalise_candidates(data):
    """Normalise an external routes.json into registry records.

    Accepts the shapes a route-engineering pass plausibly emits:
    a list of records, or {routes|publishers|results: [...]},
    with field aliases (publisher/paper/name, route_url/url/feed,
    type/kind/method, collecting/works/status). Every normalised
    record is enabled=False regardless of the source file: proof
    of collection is necessary but enablement is a separate,
    deliberate step (weekly check first if tomorrow's run is at
    risk). Records that cannot be understood are returned in the
    problems list, never guessed into routes.
    """
    if isinstance(data, dict):
        rows = None
        for key in ("routes", "publishers", "results", "sources"):
            if isinstance(data.get(key), list):
                rows = data[key]
                break
        if rows is None:
            return [], ["candidate file: no routes/publishers/"
                        "results list found"]
    elif isinstance(data, list):
        rows = data
    else:
        return [], ["candidate file is not a list or object"]
    records, problems = [], []
    for row in rows:
        if not isinstance(row, dict):
            problems.append(f"candidate row not an object: {row!r:.80}")
            continue
        # A publisher row may carry several routes.
        sub = row.get("routes") if isinstance(row.get("routes"), list) \
            else [row]
        for item in sub:
            if not isinstance(item, dict):
                continue
            merged = {**row, **item}
            name = (merged.get("name") or merged.get("publisher")
                    or merged.get("paper") or "")
            url = (merged.get("route_url") or merged.get("url")
                   or merged.get("feed") or merged.get("feed_url")
                   or merged.get("sitemap") or "")
            kind_raw = str(merged.get("route_type")
                           or merged.get("kind") or merged.get("type")
                           or merged.get("method") or "").lower()
            # Longest-kind-first: "news-sitemap" must not collapse
            # to "sitemap"; wp-rest-api maps to api; bing-rss to bing.
            if "wp-rest" in kind_raw or kind_raw == "api":
                kind = "api"
            elif "bing" in kind_raw:
                kind = "bing"
            else:
                kind = next((k for k in sorted(
                    KINDS, key=len, reverse=True) if k in kind_raw),
                    None)
            if kind is None and url:
                if "sitemap" in url:
                    kind = "news-sitemap" if "news" in url else "sitemap"
                elif any(s in url for s in ("/feed", "/rss", ".xml")):
                    kind = "rss"
            collecting = merged.get("collecting")
            if collecting is None and str(
                    merged.get("status") or "").startswith("collecting"):
                collecting = True
            if collecting is None:
                collecting = merged.get("works")
            status = str(merged.get("status") or "").lower()
            if collecting is None and status:
                collecting = status in ("collecting", "live", "works",
                                        "ok", "proven")
            if not name or not url or kind is None:
                problems.append(
                    f"candidate not understood (name={name!r} "
                    f"url={url!r} kind={kind_raw!r}); skipped, "
                    "not guessed")
                continue
            record = {
                "name": name,
                "host": urlparse(url).hostname or "",
                "kind": kind,
                "url": url,
                "enabled": False,
                "timeout": DEFAULT_TIMEOUT,
                "provenance": (
                    "candidate from route-engineering pass "
                    f"(collecting={collecting}); enable only after "
                    "weekly route check proves it"),
                "candidate_collecting": bool(collecting),
            }
            errs = validate_route(record)
            if errs:
                problems.append(f"{name}: {errs}")
            else:
                records.append(record)
    return records, problems
