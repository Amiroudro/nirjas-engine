#!/usr/bin/env python3
"""P1 slice C — primary-source resolvers (2026-12-20).

Registry of primary sources (government / multilateral / market /
court) that Nirjas stories can be grounded against, plus a polite
single-fetch prober and a disabled-by-default collector.

Discipline (same as step1_collect / publisher-routes 2026-12-19):
- honest identification only: common.fetch sends the Nirjas
  Collector UA; NO UA spoofing, CAPTCHA solving, proxy rotation,
  header tricks, or bot-protection bypass of any kind;
- robots.txt checked before every route fetch (common.robots_allowed),
  crawl-delay honoured (common.robots_wait; >60s delay = blocked,
  never fetched anyway);
- failure-isolated: one dead/blocked route never breaks the others;
- NOT wired into live collection. collect_primary() returns [] unless
  explicitly enabled (enabled=True or NIRJAS_PRIMARY_SOURCES=1).
  The coordinator decides if/when this joins step1.

Item shape returned by collect_primary() matches step1_collect items:
{title, url, source, section, published, summary, found_via,
title_source}. Titles/dates are taken from the route payload only —
never invented; listing items without a visible date keep
published="" rather than a fabricated one.

Taxonomy nodes are provisional labels (P1 taxonomy slice lands
separately); they are descriptive, not yet validated against a
taxonomy file.

Probe results: docs/primary-sources-2026-12-20.md +
engine-v2/rules/primary_sources.json (regenerate: --probe).
"""
import html as _html
import json
import os
import re
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))
import common  # noqa: E402

ENABLED_DEFAULT = False
ENV_ENABLE = "NIRJAS_PRIMARY_SOURCES"
STALE_DAYS = 180
MAX_LISTING_ITEMS = 200  # archive pages (BB circulars) list thousands  # primary sources can be monthly/quarterly

# route_kind: rss | atom | sitemap | listing | json-api
# status/robots/evidence fields are filled by probe_all() and mirrored
# into rules/primary_sources.json; the in-code defaults are "unprobed".
REGISTRY = [
    dict(id="pid", name="Press Information Department (PID)",
         base_url="https://pid.gov.bd",
         route_url="https://pid.gov.bd/",
         notes="server closed connection (https+http) 2026-12-20; no bypass attempted",
         route_kind="listing",
         content_type="ministry press releases (BN/EN)",
         taxonomy=["bangladesh/government", "bangladesh/policy"]),
    dict(id="mof", name="Ministry of Finance",
         base_url="https://mof.gov.bd",
         route_url="https://mof.gov.bd/",
         notes="press_release listing path 404 on 2026-12-20; homepage listing used",
         route_kind="listing",
         content_type="finance ministry press releases / notices",
         taxonomy=["bangladesh/economy", "bangladesh/budget"]),
    dict(id="mofa", name="Ministry of Foreign Affairs",
         base_url="https://mofa.gov.bd",
         route_url="https://mofa.gov.bd/",
         notes="press_release listing path 404 on 2026-12-20; homepage listing used",
         route_kind="listing",
         content_type="foreign ministry press releases",
         taxonomy=["bangladesh/foreign-affairs", "world/diplomacy"]),
    dict(id="bangladesh-bank", name="Bangladesh Bank (circulars)",
         base_url="https://www.bb.org.bd",
         route_url="https://www.bb.org.bd/en/index.php/mediaroom/circular",
         route_kind="listing",
         content_type="central bank circulars / monetary policy",
         taxonomy=["bangladesh/banking", "bangladesh/economy"]),
    dict(id="bgpress", name="Bangladesh Gazette (BG Press)",
         base_url="https://bgpress.gov.bd",
         route_url="https://bgpress.gov.bd/",
         notes="server closed connection (https+http) 2026-12-20; no bypass attempted",
         route_kind="listing",
         content_type="gazette notifications (laws, SROs, appointments)",
         taxonomy=["bangladesh/law", "bangladesh/government"]),
    dict(id="dpp", name="Dept. of Printing & Publications (DPP)",
         base_url="https://dpp.gov.bd",
         route_url="https://dpp.gov.bd/",
         route_kind="listing",
         content_type="gazette / government forms & publications",
         taxonomy=["bangladesh/law", "bangladesh/government"]),
    dict(id="un-digital-library", name="UN Digital Library",
         base_url="https://digitallibrary.un.org",
         route_url=("https://digitallibrary.un.org/search?ln=en"
                    "&p=Bangladesh&f=&action_search=Search&rm=wrd&sf=year"
                    "&so=d&rg=10&of=xm"),
         route_kind="listing",
         content_type="UN documents/resolutions mentioning Bangladesh",
         taxonomy=["world/un", "bangladesh/foreign-affairs"],
         notes="robots.txt disallows /search for our UA; route not fetched"),
    dict(id="imf", name="IMF (news RSS)",
         base_url="https://www.imf.org",
         route_url="https://www.imf.org/en/News/RSS",
         notes="403 to honest UA 2026-12-20; blocked honestly, no bypass",
         route_kind="rss",
         content_type="IMF news / country & Article IV releases",
         taxonomy=["world/economy", "bangladesh/economy"]),
    dict(id="world-bank", name="World Bank (documents API)",
         base_url="https://www.worldbank.org",
         route_url=("https://search.worldbank.org/api/v3/wds?format=json"
                    "&qterm=Bangladesh&rows=10&os=0&fl=docdt,display_title,url"
                    "&srt=docdt&order=desc"),
         route_kind="json-api",
         content_type="World Bank documents/reports on Bangladesh",
         taxonomy=["world/economy", "bangladesh/development"]),
    dict(id="adb", name="Asian Development Bank (Bangladesh news)",
         base_url="https://www.adb.org",
         route_url="https://www.adb.org/countries/bangladesh",
         notes="/countries/bangladesh/news 404 on 2026-12-20; country page used",
         route_kind="listing",
         content_type="ADB Bangladesh project/news releases",
         taxonomy=["world/economy", "bangladesh/development"]),
    dict(id="who-bangladesh", name="WHO Bangladesh",
         base_url="https://www.who.int",
         route_url="https://www.who.int/bangladesh/news",
         route_kind="listing",
         content_type="WHO country news / health releases",
         taxonomy=["bangladesh/health", "world/health"]),
    dict(id="supreme-court", name="Supreme Court of Bangladesh",
         base_url="https://supremecourt.gov.bd",
         route_url="https://supremecourt.gov.bd/",
         route_kind="listing",
         content_type="cause lists / judgments / court notices",
         taxonomy=["bangladesh/law", "bangladesh/judiciary"]),
    dict(id="bbs", name="Bangladesh Bureau of Statistics (BBS)",
         base_url="https://bbs.gov.bd",
         route_url="https://bbs.gov.bd/",
         notes="server closed connection (https+http) 2026-12-20; no bypass attempted",
         route_kind="listing",
         content_type="official statistics releases (CPI, GDP, labour)",
         taxonomy=["bangladesh/economy", "bangladesh/statistics"]),
    dict(id="dse", name="Dhaka Stock Exchange (DSE)",
         base_url="https://www.dsebd.org",
         route_url="https://www.dsebd.org/",
         route_kind="listing",
         content_type="exchange notices / market data",
         taxonomy=["bangladesh/markets", "bangladesh/economy"]),
    dict(id="cse", name="Chittagong Stock Exchange (CSE)",
         base_url="https://www.cse.com.bd",
         route_url="https://www.cse.com.bd/",
         notes="server closed connection (https+http) 2026-12-20; no bypass attempted",
         route_kind="listing",
         content_type="exchange notices / market data",
         taxonomy=["bangladesh/markets", "bangladesh/economy"]),
]

REQUIRED_FIELDS = ("id", "name", "base_url", "route_url", "route_kind",
                   "content_type", "taxonomy")
ROUTE_KINDS = {"rss", "atom", "sitemap", "listing", "json-api"}
STATUSES = {"live", "blocked", "stale", "dead", "unprobed"}


def validate_registry(registry=REGISTRY):
    """Return list of schema problems ([] = valid)."""
    problems, seen = [], set()
    for e in registry:
        for f in REQUIRED_FIELDS:
            if not e.get(f):
                problems.append(f"{e.get('id', '?')}: missing {f}")
        if e.get("id") in seen:
            problems.append(f"{e.get('id')}: duplicate id")
        seen.add(e.get("id"))
        if e.get("route_kind") not in ROUTE_KINDS:
            problems.append(f"{e.get('id')}: bad route_kind")
        for u in ("base_url", "route_url"):
            if not str(e.get(u, "")).startswith("https://"):
                problems.append(f"{e.get('id')}: {u} not https")
        if not isinstance(e.get("taxonomy"), list) or not e["taxonomy"]:
            problems.append(f"{e.get('id')}: taxonomy must be non-empty list")
    return problems


# ---------------------------------------------------------------- parsing
def _grab(block, tag):
    m = re.search(rf"<{tag}[^>]*>(.*?)</{tag}>", block, re.S)
    if not m:
        return ""
    v = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", m.group(1), flags=re.S)
    return _html.unescape(re.sub(r"<[^>]+>", "", v)).strip()


def _item(entry, title, url, published="", summary="", title_source="feed"):
    return {"title": title, "url": common.strip_tracking(url),
            "source": entry["name"], "section": "",
            "published": published, "summary": summary[:600],
            "found_via": f"primary:{entry['id']}",
            "title_source": title_source}


def parse_feed(text, entry):
    items = []
    for block in re.findall(r"<item>(.*?)</item>", text, re.S):
        title, link = _grab(block, "title"), _grab(block, "link")
        if title and link:
            items.append(_item(entry, title, link,
                               _grab(block, "pubDate") or _grab(block, "dc:date"),
                               common.clean_html(_grab(block, "description"))))
    for block in re.findall(r"<entry>(.*?)</entry>", text, re.S):  # Atom
        title = _grab(block, "title")
        m = re.search(r'<link[^>]*href="([^"]+)"', block)
        if title and m:
            items.append(_item(entry, title, _html.unescape(m.group(1)),
                               _grab(block, "updated") or _grab(block, "published"),
                               common.clean_html(_grab(block, "summary"))))
    return items


def parse_sitemap(text, entry):
    items = []
    for block in re.findall(r"<url>(.*?)</url>", text, re.S):
        link = _grab(block, "loc")
        title = _grab(block, "news:title")
        if link and title:
            items.append(_item(entry, title, link,
                               _grab(block, "news:publication_date")
                               or _grab(block, "lastmod")))
    return items


_DATE_RE = re.compile(
    r"(20\d{2}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}/\d{1,2}/20\d{2}|\d{1,2}[-/ ](?:Jan|Feb|Mar|Apr|May|Jun|"
    r"Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[-/, ]+20\d{2}|(?:Jan|Feb|Mar|Apr|May|"
    r"Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? 20\d{2})", re.I)
_NAV_TITLES = {"home", "about us", "contact us", "vision and mission",
               "department and offices", "organogram/hierarchy",
               "south-east asia", "eastern mediterranean",
               "western pacific", "visit dse old site"}
_SKIP_HREF = ("javascript:", "mailto:", "tel:", "#", "/login", "facebook.com",
              "twitter.com", "youtube.com", "linkedin.com")


def parse_listing(text, entry):
    """Anchor links with real text on a listing/home page. Date taken
    from text immediately around the link if visible, else ""."""
    items, seen = [], set()
    for m in re.finditer(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                         text, re.S | re.I):
        href = _html.unescape(m.group(1)).strip()
        title = _html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))
        title = re.sub(r"\s+", " ", title).strip()
        title = title.lstrip("\ufeff").strip()
        content_href = any(k in href.lower() for k in
                           (".pdf", "circular", "notice", "press", "news",
                            "gazette", "cause", "judgment", "release"))
        if (not href or href.lower().startswith(_SKIP_HREF)
                or len(title) > 300
                or (len(title) < 20 and not content_href)
                or title.lower() in _NAV_TITLES):
            continue
        url = urllib.parse.urljoin(entry["route_url"], href)
        if url in seen or url.rstrip("/") == entry["route_url"].rstrip("/"):
            continue
        seen.add(url)
        window = re.sub(r"<[^>]+>", " ",
                        text[max(0, m.start() - 300):m.end() + 300])
        window = window.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789"))
        dm = _DATE_RE.search(window)
        items.append(_item(entry, title, url, dm.group(1) if dm else "",
                           title_source="listing"))
        if len(items) >= MAX_LISTING_ITEMS:
            break
    return items


def parse_json_api(text, entry):
    """World Bank documents API shape; generic enough to no-op safely
    on any other JSON."""
    try:
        data = json.loads(text)
    except Exception:
        return []
    docs = (data.get("documents") or {}) if isinstance(data, dict) else {}
    items = []
    for doc in docs.values():
        if not isinstance(doc, dict):
            continue
        title = (doc.get("display_title") or "").strip()
        url = (doc.get("url") or "").strip()
        if title and url:
            items.append(_item(entry, title, url, doc.get("docdt", ""),
                               title_source="api"))
    return items


PARSERS = {"rss": parse_feed, "atom": parse_feed, "sitemap": parse_sitemap,
           "listing": parse_listing, "json-api": parse_json_api}


def parse_route(text, entry):
    return PARSERS[entry["route_kind"]](text, entry)


_DATE_FORMATS = ("%d %B %Y", "%d %b %Y", "%B %d, %Y", "%b %d, %Y",
                 "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d")


def _parse_any_date(raw):
    dt = common.parse_pubdate(raw or "")
    if dt:
        return dt
    raw = (raw or "").strip().rstrip(",")
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def newest_date(items):
    best = None
    for it in items:
        dt = _parse_any_date(it.get("published") or "")
        if dt and (best is None or dt > best):
            best = dt
    return best


# ---------------------------------------------------------------- fetching
def _fetch_entry(entry, fetch_fn, robots_fn, wait_fn):
    """One polite fetch. Returns (text|None, evidence dict)."""
    ev = {"http_status": None, "robots": "unknown", "crawl_delay_s": None,
          "error": ""}
    url = entry["route_url"]
    try:
        allowed = robots_fn(url)
    except Exception as exc:  # robots check itself must not kill others
        allowed, ev["error"] = True, f"robots check error: {exc}"
    host = urllib.parse.urlparse(url).netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    if not allowed:
        ev["robots"] = "disallowed"
    elif host in common.robots_fetch_failures():
        ev["robots"] = "fetch_failed_fail_open"
    else:
        ev["robots"] = "allowed"
    if robots_fn is common.robots_allowed:
        # already fetched+cached by robots_allowed; never an extra fetch,
        # and skipped entirely under mocked robots in tests
        try:
            ev["crawl_delay_s"] = common.robots_crawl_delay(url)
        except Exception:
            pass
    if not allowed:
        ev["error"] = "robots.txt disallows route"
        return None, ev
    try:
        if not wait_fn(url):
            ev["error"] = "robots crawl-delay >60s (treated as blocked)"
            return None, ev
    except Exception as exc:
        ev["error"] = f"robots_wait error: {exc}"
        return None, ev
    try:
        text = fetch_fn(url)
    except Exception as exc:
        ev["http_status"] = getattr(exc, "code", None)
        ev["error"] = f"{type(exc).__name__}: {exc}"[:300]
        return None, ev
    if isinstance(text, bytes):
        text = text.decode("utf-8", "ignore")
    ev["http_status"] = 200
    ev["bytes"] = len(text.encode("utf-8", "ignore"))
    return text, ev


def probe_entry(entry, fetch_fn=None, robots_fn=None, wait_fn=None,
                now=None):
    """Probe one route once; return registry entry + status/evidence."""
    fetch_fn = fetch_fn or (lambda u: common.fetch_text(u, timeout=20))
    robots_fn = robots_fn or common.robots_allowed
    wait_fn = wait_fn or common.robots_wait
    now = now or datetime.now(timezone.utc)
    out = dict(entry)
    text, ev = _fetch_entry(entry, fetch_fn, robots_fn, wait_fn)
    items = []
    if text is not None:
        try:
            items = parse_route(text, entry)
        except Exception as exc:
            ev["error"] = f"parse error: {exc}"[:300]
    nd = newest_date(items)
    if nd and (nd - now).days > 2:
        nd = None  # future event dates in page chrome are not freshness
    ev["item_count"] = len(items)
    ev["newest_date"] = nd.date().isoformat() if nd else None
    ev["sample_titles"] = [i["title"][:120] for i in
                           sorted(items, key=lambda x: -len(x["title"]))[:3]]
    if ev["robots"] == "disallowed" or "crawl-delay >60s" in ev["error"]:
        status = "blocked"
    elif ev["http_status"] in (401, 403, 429):
        status = "blocked"
    elif text is None:
        status = "dead"
    elif not items:
        status = "stale"  # reachable but nothing parseable as items
        ev["error"] = ev["error"] or "200 but 0 items parsed"
    elif nd and (now - nd).days > STALE_DAYS:
        status = "stale"
    else:
        status = "live"
    out.update(status=status, robots_status=ev["robots"],
               crawl_delay_s=ev["crawl_delay_s"], evidence=ev,
               checked_at=now.date().isoformat())
    return out


def probe_all(registry=REGISTRY, **kw):
    """Failure-isolated probe of every route, serially (polite)."""
    results = []
    for entry in registry:
        try:
            results.append(probe_entry(entry, **kw))
        except Exception as exc:  # belt-and-braces isolation
            r = dict(entry, status="dead", robots_status="unknown",
                     crawl_delay_s=None, checked_at=None,
                     evidence={"error": f"probe crash: {exc}"[:300]})
            results.append(r)
    return results


def collect_primary(enabled=None, registry=REGISTRY, fetch_fn=None,
                    robots_fn=None, wait_fn=None, limit_per_source=20):
    """Article-shaped items from primary sources. DISABLED by default:
    returns [] unless enabled=True or NIRJAS_PRIMARY_SOURCES=1.
    Failure-isolated per source; robots-blocked routes skipped."""
    if enabled is None:
        enabled = os.environ.get(ENV_ENABLE, "") == "1"
    if not enabled:
        return []
    fetch_fn = fetch_fn or (lambda u: common.fetch_text(u, timeout=20))
    robots_fn = robots_fn or common.robots_allowed
    wait_fn = wait_fn or common.robots_wait
    items = []
    for entry in registry:
        try:
            text, _ev = _fetch_entry(entry, fetch_fn, robots_fn, wait_fn)
            if text is None:
                continue
            items.extend(parse_route(text, entry)[:limit_per_source])
        except Exception:
            continue  # one dead route never breaks the others
    return items


# ---------------------------------------------------------------- outputs
def write_outputs(results, md_path=None, json_path=None):
    md_path = Path(md_path or BASE / "docs" / "primary-sources-2026-12-20.md")
    json_path = Path(json_path or HERE / "rules" / "primary_sources.json")
    checked = results[0].get("checked_at") if results else None
    payload = {"checked_at": checked, "enabled_by_default": False,
               "stale_days_threshold": STALE_DAYS,
               "note": ("Probed once per route, honest Nirjas Collector UA, "
                        "robots checked first, crawl-delay honoured, no "
                        "bypass of any kind. Not wired into live collection."),
               "sources": results}
    common.atomic_write_json(json_path, payload)
    counts = {}
    for r in results:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    lines = [
        "# Primary sources — probe 2026-12-20 (P1 slice C)", "",
        f"Checked {checked} (Asia/Dhaka run date). One polite fetch per "
        "route, honest `Nirjas-Collector` UA via common.fetch, robots.txt "
        "checked first, crawl-delay honoured, no UA spoofing / CAPTCHA / "
        "proxy / bypass. **Not wired into live collection** — "
        "`collect_primary()` is disabled by default; coordinator decides.",
        "", f"Counts: {counts} of {len(results)} routes. "
        f"Stale = reachable but 0 items parsed, or newest visible date "
        f">{STALE_DAYS} days old. Listing routes parse anchor text; a "
        "missing visible date stays empty, never invented.", "",
        "| Source | Route | Kind | Status | HTTP | Items | Newest | Robots | Evidence |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        ev = r.get("evidence") or {}
        evid = (ev.get("error") or
                "; ".join(ev.get("sample_titles") or [])[:160])
        lines.append(
            f"| {r['name']} | {r['route_url']} | {r['route_kind']} | "
            f"**{r['status']}** | {ev.get('http_status')} | "
            f"{ev.get('item_count')} | {ev.get('newest_date')} | "
            f"{r.get('robots_status')} (delay {r.get('crawl_delay_s')}s) | "
            f"{evid.replace('|', '/')} |")
    lines += ["", "## Content / taxonomy", ""]
    for r in results:
        lines.append(f"- **{r['name']}** ({r['base_url']}): "
                     f"{r['content_type']}; taxonomy "
                     f"{', '.join(r['taxonomy'])} (provisional labels)."
                     + (f" Note: {r['notes']}." if r.get("notes") else ""))
    lines += ["", "Machine-readable: `engine-v2/rules/primary_sources.json`. "
              "Regenerate: `python3 engine-v2/p1_primary_sources.py --probe`.",
              ""]
    common.atomic_write_text(md_path, "\n".join(lines))
    return md_path, json_path


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    problems = validate_registry()
    if problems:
        print("REGISTRY INVALID:", problems)
        return 1
    if "--probe" in argv:
        results = probe_all()
        for r in results:
            ev = r["evidence"]
            print(f"{r['status']:8} {r['id']:22} http={ev.get('http_status')} "
                  f"items={ev.get('item_count')} newest={ev.get('newest_date')} "
                  f"robots={r['robots_status']} {ev.get('error', '')[:100]}")
        md, js = write_outputs(results)
        print("wrote", md, js)
        return 0
    print(f"{len(REGISTRY)} primary sources registered; "
          f"enabled_by_default={ENABLED_DEFAULT}. Use --probe to probe.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
