"""Check or collect the configured Bangladesh newspaper roster."""

import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
from urllib.robotparser import RobotFileParser

from .__main__ import _read
from .connector import Article, CollectionError, endpoint, read_document, request
from .discovery import discover, extract_story
from .engine_peak import REQUIRED, NirjasEnginePeak
from .permissions import OPERATIONS

AGENT = "NirjasEngine"


class CollectionPolicy:
    """Expand only explicit, host-bound operator confirmations into v1 records."""

    def __init__(self, path: Path, hosts: dict):
        self.path = path
        self.hosts = hosts

    def get_current_for_source(self, source_id, *, at):
        try:
            data = _read(self.path)
            host = self.hosts[source_id]
            if not host or data["sources"].get(source_id) != host:
                return None
            record = {
                "schema_version": "1.0.0", "id": "permission:collection-" + host,
                "source_id": source_id, "basis": data["basis"], "status": "approved",
                "reviewed_at": data["reviewed_at"], "effective_from": data["reviewed_at"],
                "operations": {
                    name: {"allowed": name in REQUIRED,
                           "status": "approved" if name in REQUIRED else "denied"}
                    for name in OPERATIONS
                },
            }
            if "effective_until" in data:
                record["effective_until"] = data["effective_until"]
            return record
        except (KeyError, ValueError, TypeError, AttributeError, OSError, RecursionError):
            raise CollectionError("unreadable_policy") from None


def _robots(response):
    if response.status in (404, 410):
        return ""
    kind, text = read_document(response, limit=512_000)
    if text.lstrip().startswith("<") or (kind != "text/plain" and "user-agent:" not in text.lower()):
        raise CollectionError("invalid_robots")
    return text


class Site:
    """One origin, one robots check, one bounded series of requests per run."""

    def __init__(self, row, policy, transport=request, sleep=time.sleep):
        self.row = row
        self.transport = transport
        self.sleep = sleep
        self.gate = NirjasEnginePeak([], permissions=policy)
        self.robots = RobotFileParser()
        self.delay = 1
        self.stopped = False

    def _get(self, url, reader, *, robots=False):
        if self.stopped or endpoint(url)[0] != self.row["host"]:
            raise CollectionError("blocked_origin")
        if not robots:
            if not self.robots.can_fetch(AGENT, url):
                raise CollectionError("robots_denied")
            self.sleep(self.delay)
        source = self.row["source_id"]
        permission = self.gate.authorize(source, datetime.now(timezone.utc))
        def canonical_response(response):
            # Handle only a canonical slash change, never another origin or route.
            if response.status in (301, 302, 307, 308):
                location = response.headers.get("Location")
                target = urljoin(url, location) if location else None
                if target and target != url and target.rstrip("/") == url.rstrip("/"):
                    if target == url + "/" or url == target + "/":
                        return target
                raise CollectionError(f"http_{response.status}")
            return None

        def inspect(response):
            target = canonical_response(response)
            return (target, None) if target else (None, reader(response))

        try:
            target, result = self.transport(url, inspect)
            if target:
                if not robots and not self.robots.can_fetch(AGENT, target):
                    raise CollectionError("robots_denied")
                self.sleep(self.delay)
                if self.gate.authorize(source, datetime.now(timezone.utc)) != permission:
                    raise CollectionError("permission_changed")
                result = self.transport(target, reader)
        except CollectionError as exc:
            if str(exc) in {"rate_limited", "http_401", "http_403", "http_503"}:
                self.stopped = True
            raise
        if self.gate.authorize(source, datetime.now(timezone.utc)) != permission:
            raise CollectionError("permission_changed")
        return result

    def links(self, limit):
        origin = "https://" + self.row["host"]
        raw = self._get(origin + "/robots.txt", _robots, robots=True)
        self.robots.parse(raw.splitlines())
        self.delay = max(self.delay, self.robots.crawl_delay(AGENT) or 0)
        rate = self.robots.request_rate(AGENT)
        if rate and rate.requests:
            self.delay = max(self.delay, rate.seconds / rate.requests)
        if self.delay > 60:
            raise CollectionError("slow_crawl_required")
        start = self.row.get("start", "/")
        # Only attempt publisher-declared RSS/news maps on the approved origin.
        paths = [start, "/"]
        for line in raw.splitlines():
            if line.lower().startswith("sitemap:"):
                target = line.partition(":")[2].strip()
                if target.startswith(origin + "/") and re.search(r"news.*map|map.*news", target, re.I):
                    paths.append(target[len(origin):])
                    break
        for path in dict.fromkeys(paths):
            url = origin + path
            try:
                kind, document = self._get(
                    url, lambda r: read_document(r, discovery=True, limit=4_194_304)
                )
                links = discover(url, kind, document, limit)
                if links:
                    return links
            except CollectionError as exc:
                if path == "/" or str(exc) not in {"http_404", "http_410", "invalid_xml", "unsupported_type"}:
                    raise
        raise CollectionError("no_story_links")

    def article(self, url):
        try:
            kind, text = self._get(url, lambda r: read_document(r, limit=4_194_304))
        except (TimeoutError, ConnectionResetError):
            # One bounded retry only for a dropped connection, never 403/429.
            self.sleep(2)
            kind, text = self._get(url, lambda r: read_document(r, limit=4_194_304))
        if "html" not in kind:
            raise CollectionError("expected_html")
        return Article(*extract_story(text))


def _discover(site, limit):
    try:
        return site.links(limit), None
    except CollectionError as exc:
        return [], str(exc)
    except (TimeoutError, OSError):
        return [], "network_error"
    except Exception:
        return [], "discovery_error"


def run(registry, policy_path, *, collect=False, limit=2, transport=request, sleep=time.sleep, evidence=None):
    if type(limit) is not int or not 1 <= limit <= 5:
        raise ValueError("invalid limit")
    rows = _read(registry)
    if not isinstance(rows, list) or not rows:
        raise ValueError("invalid registry")
    hosts = {}
    sites = {}
    reports = []
    for row in rows:
        source, host = row["source_id"], row["host"]
        if source in hosts or (host and host in hosts.values()):
            raise ValueError("duplicate publisher")
        hosts[source] = host
        if host:
            if endpoint("https://" + host + "/")[0] != host:
                raise ValueError("invalid host")
            if not row.get("start", "/").startswith("/"):
                raise ValueError("invalid start")
        elif not row.get("disabled"):
            raise ValueError("missing host")
    policy = CollectionPolicy(policy_path, hosts)
    for row in rows:
        source = row["source_id"]
        report = {"source_id": source, "name": row["name"], "host": row["host"]}
        reports.append(report)
        if row.get("disabled"):
            report.update(status="disabled", reason=row["disabled"])
            continue
        start = "https://" + row["host"] + row.get("start", "/")
        check = NirjasEnginePeak([dict(row, url=start, rank=0.5)], permissions=policy)
        outcome = check.preflight()[0]
        report.update({k: v for k, v in outcome.items() if k != "index"})
        if report["status"] == "eligible":
            sites[row["host"]] = Site(row, policy, transport, sleep)

    result = {"mode": "collection" if collect else "preflight", "sources": reports,
              "configured": len(rows), "eligible": len(sites),
              "disabled": sum(r["status"] == "disabled" for r in reports)}
    if not collect:
        return result

    entries = []
    by_host = {r["host"]: r for r in reports if r["host"] in sites}
    with ThreadPoolExecutor(max_workers=6) as pool:
        jobs = {host: pool.submit(_discover, site, limit) for host, site in sites.items()}
        for host, job in jobs.items():
            report = by_host[host]
            links, reason = job.result()
            if reason:
                report.update(status="failed", reason=reason)
                continue
            report.update(status="discovered", stories=len(links), collected=0, errors=[])
            for url, date in links:
                entries.append(dict(sites[host].row, url=url, rank=0.5, published_at=date))

    # Only retain temporary in-process text when the caller requests comparison.
    # Export it to that caller only after both engine permission checks pass.
    pages = {}

    def fetch(url):
        page = sites[endpoint(url)[0]].article(url)
        if evidence is not None:
            pages[url] = page.text
        return page

    engine = NirjasEnginePeak(entries, permissions=policy, fetch=fetch)
    result["articles"] = engine.process_pipeline()
    result["candidates"] = json.loads(engine.export_results())
    for event in engine.outcomes:
        report = by_host[entries[event["index"]]["host"]]
        if event["status"] == "collected":
            report["collected"] += 1
            if evidence is not None:
                url = entries[event["index"]]["url"]
                evidence[url] = (report["name"], pages[url])
        else:
            report["errors"].append(event["reason"])
    for report in reports:
        if report["status"] == "discovered":
            report["status"] = "collected" if report["collected"] else "failed"
    result["sources_collected"] = sum(r["status"] == "collected" for r in reports)
    result["sources_failed"] = sum(r["status"] == "failed" for r in reports)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=Path("publishers/bangladesh.json"))
    parser.add_argument("--policy", type=Path, default=Path("publishers/collection-policy.json"))
    parser.add_argument("--collect", action="store_true")
    parser.add_argument("--limit", type=int, default=2, choices=range(1, 6))
    args = parser.parse_args(argv)
    try:
        report = run(args.registry, args.policy, collect=args.collect, limit=args.limit)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError):
        print("Invalid registry or collection settings.", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, allow_nan=False, sort_keys=True))
    if report["eligible"] + report["disabled"] != report["configured"] or not report["eligible"]:
        return 1
    if args.collect and (report["sources_failed"] or report["articles"]["failed"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
