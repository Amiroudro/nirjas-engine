#!/usr/bin/env python3
"""Adoption tests 2026-12-19: cross-source advisory, route health,
fetch guard, rights registry, deterministic replay, story range.

Standalone like the other engine tests: run directly, prints
PASS/FAIL lines, exit 1 on any failure. No network except the
optional bounded live-fetch check (skipped unless
NIRJAS_TEST_LIVE_FETCH=1).
"""
import ipaddress
import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "tools"))

import canonical  # noqa: E402
import cross_source  # noqa: E402
import fetch_guard  # noqa: E402
import rights_registry  # noqa: E402
import route_health  # noqa: E402
import route_registry  # noqa: E402
import story_config  # noqa: E402

FAILURES = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name
          + (f" -- {detail}" if detail and not ok else ""))
    if not ok:
        FAILURES.append(name)


# ---------------------------------------------------------- story range
def test_story_config():
    for key in ("NIRJAS_STORY_TARGET", "NIRJAS_STORY_MIN",
                "NIRJAS_STORY_MAX"):
        os.environ.pop(key, None)
    check("story default 12/30/50",
          story_config.story_range() == (12, 30, 50),
          str(story_config.story_range()))
    check("news target 29 with editorial",
          story_config.news_target(True) == 29)
    check("topic cap scales 14->3, 29->6, 49->10",
          (story_config.topic_cap(14), story_config.topic_cap(29),
           story_config.topic_cap(49)) == (3, 6, 10))
    os.environ["NIRJAS_STORY_TARGET"] = "15"
    check("rollback target 15 -> 14 news, cap 3",
          story_config.news_target(True) == 14
          and story_config.topic_cap(14) == 3)
    os.environ["NIRJAS_STORY_TARGET"] = "999"
    check("target clamped to ceiling 50",
          story_config.story_range()[1] == 50)
    os.environ["NIRJAS_STORY_TARGET"] = "junk"
    check("invalid target falls back to 30",
          story_config.story_range()[1] == 30)
    os.environ.pop("NIRJAS_STORY_TARGET", None)


# ------------------------------------------------------- cross-source
def test_cross_source():
    articles = [
        {"title": "ADB Bangladesh sign loan deal education agriculture",
         "summary": "The bank signed loan agreements totaling "
                    "$795.19 million to improve learning outcomes.",
         "url": "https://www.ittefaq.com.bd/news/1",
         "source": "Ittefaq"},
        {"title": "Central bank raises policy rate to 10 percent",
         "summary": "The central bank raised its policy rate to "
                    "12 percent on Thursday amid inflation.",
         "url": "https://www.tbsnews.net/economy/2",
         "source": "TBS"},
        {"title": "ADB Bangladesh sign loan deal education agriculture",
         "summary": "",
         "url": "https://www.thedailystar.net/news/3",
         "source": "Daily Star"},
    ]
    items = [
        {"id": "a1", "headline": "ADB, Bangladesh sign $795m loan deal "
         "to improve education, agriculture",
         "sources": [{"url": "https://www.thedailystar.net/news/9"}],
         "facts_en": [{"quote": "ADB and Bangladesh signed a $795m "
                        "loan deal for education and agriculture."}]},
        {"id": "a2", "headline": "Central bank raises policy rate "
         "to 10 percent amid inflation pressure",
         "sources": [{"url": "https://en.prothomalo.com/news/9"}],
         "facts_en": [{"quote": "The central bank raised its policy "
                        "rate to 10 percent on Thursday."}]},
        {"id": "a3", "headline": "Village fair draws crowds in "
         "northern district this winter",
         "sources": [{"url": "https://en.prothomalo.com/news/10"}],
         "facts_en": [{"quote": "A village fair drew crowds."}]},
    ]
    out = cross_source.check_edition(items, articles)
    by_id = {r["id"]: r for r in out["stories"]}
    check("cross-source corroborated (795 vs 795.19 rounding)",
          by_id["a1"]["status"] == "corroborated"
          and "ittefaq.com.bd" in by_id["a1"]["evidence_hosts"],
          str(by_id["a1"]))
    check("cross-source own host never corroborates",
          "thedailystar.net" not in by_id["a1"]["evidence_hosts"])
    check("cross-source conflict on differing figure",
          by_id["a2"]["status"] == "conflict", str(by_id["a2"]))
    check("cross-source single-source honest",
          by_id["a3"]["status"] == "single-source")
    check("cross-source advisory flag set",
          out["advisory"] is True
          and all(r["advisory"] for r in out["stories"]))


# --------------------------------------------------------- fetch guard
def _resolver(ips):
    return lambda host, port: [ipaddress.ip_address(i) for i in ips]


def test_fetch_guard():
    def blocked(url, resolver=None):
        try:
            fetch_guard.validate_destination(url, resolver=resolver)
            return False
        except fetch_guard.FetchGuardError:
            return True

    check("SSRF loopback literal blocked",
          blocked("http://127.0.0.1/admin"))
    check("SSRF private literal blocked",
          blocked("https://192.168.1.1/"))
    check("SSRF fake-IP literal blocked (allowance is hostnames)",
          blocked("https://198.18.0.5/"))
    check("SSRF localhost blocked", blocked("https://localhost/x"))
    check("SSRF credentials blocked",
          blocked("https://user:pass@example.com/"))
    check("SSRF scheme blocked", blocked("file:///etc/passwd"))
    check("SSRF DNS private answer blocked",
          blocked("https://example.com/",
                  resolver=_resolver(["93.184.216.34", "10.0.0.5"])))
    check("fake-IP proxy hostname allowed",
          not blocked("https://example.com/",
                      resolver=_resolver(["198.18.200.11"])))
    check("public hostname allowed",
          not blocked("https://example.com/",
                      resolver=_resolver(["93.184.216.34"])))
    check("mixed fake+private blocked",
          blocked("https://example.com/",
                  resolver=_resolver(["198.18.200.11", "172.16.0.5"])))
    check("DNS failure fails closed",
          blocked("https://example.com/",
                  resolver=_resolver([])))
    # stop-origin
    health = fetch_guard.HostHealth()
    for _ in range(3):
        health.note_result("blocked.example", 403)
    check("stop-origin after 3x403 no success",
          health.stopped_reason("blocked.example") is not None)
    health2 = fetch_guard.HostHealth()
    health2.note_result("mixed.example", 200)
    for _ in range(5):
        health2.note_result("mixed.example", 403)
    check("host with success not stopped by isolated 403s",
          health2.stopped_reason("mixed.example") is None)
    health3 = fetch_guard.HostHealth()
    health3.note_result("limited.example", 429)
    check("429 stops origin immediately",
          health3.stopped_reason("limited.example") is not None)
    check("error codes stable",
          fetch_guard.error_code(
              fetch_guard.FetchGuardError("robots_denied"))
          == "robots_denied")


# -------------------------------------------------------- route health
def test_route_health():
    records = [
        {"paper": "A", "expected": "live", "actual": "live",
         "verdict": "ok"},
        {"paper": "B", "expected": "live", "actual": "blocked",
         "verdict": "regression"},
        {"paper": "C", "expected": "blocked", "actual": "live",
         "verdict": "new"},
        {"paper": "D", "expected": "live",
         "actual": "skipped_stop_origin", "verdict": "regression"},
    ]
    summary = route_health.summarize(records)
    check("route health counts",
          summary["configured"] == 4 and summary["live"] == 2
          and summary["regressions"] == 2 and summary["new"] == 1,
          str(summary))
    check("route health partial coverage warning",
          summary["partial_coverage_warning"] is True
          and "partial coverage" in summary["warning"])
    check("verdict skipped expected-live is regression",
          route_health.verdict_for("live", "skipped_stop_origin")
          == "regression")
    check("route host from bing target",
          route_health.route_host("bing", "site:example.com")
          == "example.com")


# ------------------------------------------------------- route registry
def test_route_registry():
    routes, problems = route_registry.load_registry()
    enabled = route_registry.enabled_routes()
    check("shipped registry valid; 12 enabled live-tested routes, "
          "4 staged disabled, all with provenance",
          problems == [] and len(enabled) == 12
          and len(routes) == 16
          and all(r.get("provenance") for r in enabled),
          f"{len(routes)} routes {len(enabled)} enabled {problems}")
    check("daily pattern expands today+yesterday Dhaka",
          len(route_registry.expand_url_pattern(
              "https://x.example/sitemap/{YYYY-MM-DD}.xml")) == 2)
    check("monthly pattern expands current month",
          route_registry.expand_url_pattern(
              "https://x.example/sitemaps/{YYYY-MM}.xml")[0]
          .count("{") == 0)
    records, probs = route_registry.normalise_candidates([{
        "name": "P", "status": "collecting-direct",
        "route_type": "wp-rest-api",
        "route_url": "https://p.example/wp-json/wp/v2/posts"}])
    check("wp-rest-api candidate maps to api kind, never auto-enabled",
          records and records[0]["kind"] == "api"
          and records[0]["enabled"] is False, f"{records} {probs}")
    records, probs = route_registry.normalise_candidates([{
        "name": "D", "status": "collecting-direct",
        "route_type": "news-sitemap",
        "route_url": "https://d.example/googlenews.xml"}])
    check("news-sitemap kind does not collapse to sitemap",
          records and records[0]["kind"] == "news-sitemap",
          f"{records} {probs}")
    import http.client
    import common
    inner = http.client.IncompleteRead(b"partial-bytes", 100)
    outer = http.client.IncompleteRead(b"", 100)
    outer.__cause__ = inner
    check("chunked IncompleteRead partial salvaged via cause chain",
          common._incomplete_partial(outer) == b"partial-bytes")
    import step1_collect as s1
    wp = s1.parse_wp_rest(
        '[{"link":"https://p.example/a","date":"2026-12-19T01:00:00",'
        '"title":{"rendered":"শিরোনাম"},"excerpt":{"rendered":"<p>x</p>"}}]',
        "P")
    check("WP REST parser yields title/link/date item",
          len(wp) == 1 and wp[0]["title"] == "শিরোনাম", f"{wp}")
    records, problems = route_registry.normalise_candidates([
        {"publisher": "Paper X", "url": "https://x.example/feed",
         "kind": "rss", "collecting": True},
        {"name": "Paper Y", "routes": [
            {"url": "https://y.example/news_sitemap.xml",
             "type": "news sitemap", "status": "live"}]},
        {"name": "Mystery", "url": "", "kind": "???"},
    ])
    check("candidates normalised, never auto-enabled",
          len(records) == 2
          and all(r["enabled"] is False for r in records)
          and records[0]["candidate_collecting"] is True,
          str(records))
    check("ununderstood candidate reported, not guessed",
          len(problems) == 1, str(problems))
    bad = {"name": "Z", "host": "z.example", "kind": "rss",
           "url": "https://z.example/feed", "enabled": True,
           "timeout": 15}
    check("enabled route without provenance invalid",
          route_registry.validate_route(bad) != [])


# ------------------------------------------------------- rights registry
def test_rights_registry():
    data = rights_registry.load_registry()
    check("rights registry validates",
          rights_registry.validate_registry(data) == [],
          str(rights_registry.validate_registry(data)[:3]))
    counts = rights_registry.summary(data)
    check("rights registry honest: 0 approved",
          counts["approved"] == 0 and counts["records"] >= 40,
          str(counts))
    host = data["records"][0]["host"]
    allowed, reason = rights_registry.evaluate(
        data, host, "full_text_storage")
    check("rights evaluate fail-closed on real record",
          allowed is False and reason == "permission_not_approved")
    allowed, reason = rights_registry.evaluate(
        data, "unlisted.example", "discovery")
    check("rights evaluate unknown host denied",
          allowed is False and reason == "no_permission_record")
    fake = json.loads(json.dumps(data))
    fake["records"][0]["status"] = "approved"
    fake["records"][0]["basis"] = "operator confirmed permission"
    check("operator assertion rejected as basis",
          rights_registry.validate_registry(fake) != [])


# ---------------------------------------------------- deterministic replay
def test_canonical():
    a = {"b": [1, 2], "a": {"x": "বাংলা"}}
    b = {"a": {"x": "বাংলা"}, "b": [1, 2]}
    check("canonical hash order-independent",
          canonical.sha256_fingerprint(a)
          == canonical.sha256_fingerprint(b))
    try:
        canonical.canonical_json_bytes({"x": float("nan")})
        nan_rejected = False
    except ValueError:
        nan_rejected = True
    check("canonical rejects NaN", nan_rejected)


def test_replay_determinism():
    """Convert the Dec 18 run twice in scratch; hashes identical.

    Uses the existing run artifacts as input (item 7). Skips with
    a printed note if the run dir is absent.
    """
    date = "2026-12-18"
    src = BASE / "runs" / date
    if not (src / f"page-{date}.json").exists():
        print("SKIP replay determinism (no Dec 18 run artifacts)")
        return
    import convert_to_app
    hashes = []
    for _ in range(2):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            run_dir = tmp / "run"
            run_dir.mkdir()
            for name in (f"page-{date}.json", f"questions-{date}.json",
                         f"vocab-{date}.json", f"articles-{date}.json",
                         f"items-{date}.json",
                         f"content-gate-{date}.json"):
                source = src / name
                if source.exists():
                    (run_dir / name).write_bytes(source.read_bytes())
            editions = tmp / "editions"
            editions.mkdir()
            live_index = json.loads(
                (BASE.parent / "editions" / "index.json")
                .read_text(encoding="utf-8"))
            (editions / "index.json").write_text(
                json.dumps(live_index), encoding="utf-8")
            staging = tmp / "staging"
            convert_to_app.convert(
                date, run_dir, staging, learning_modules=True,
                editions_dir=editions)
            hashes.append({
                name: canonical.file_fingerprint(staging / name)
                for name in (f"data-{date}.json", f"bn-{date}.json",
                             f"index-{date}.json",
                             f"conversion-report-{date}.json")})
    check("deterministic replay: identical hashes twice",
          hashes[0] == hashes[1], str(hashes))


def main():
    test_story_config()
    test_cross_source()
    test_fetch_guard()
    test_route_health()
    test_route_registry()
    test_rights_registry()
    test_canonical()
    test_replay_determinism()
    print(f"\n{'FAILURES: ' + ', '.join(FAILURES) if FAILURES else 'ALL ADOPT TESTS PASS'}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    raise SystemExit(main())
