#!/usr/bin/env python3
"""Collector fetch discipline (adopted pattern, 2026-12-19).

Adapted from the Astra engine's connector/publisher discipline
(audit adopt-list #2/#3), fitted to a collector that must keep
working tomorrow morning:

  * SSRF: only http/https, no URL credentials, no localhost /
    .local / .internal hosts, no private/loopback/link-local/
    reserved/multicast destinations -- checked on IP literals
    directly and on DNS answers before connecting, and again on
    every redirect hop. Fail closed for truly private/unsafe
    destinations.
  * Fake-IP proxy allowance: this sandbox's DNS returns
    198.18.0.0/15 (benchmarking range) fake addresses for public
    hosts; Astra's ip.is_global guard therefore collected 0/53
    here. A host whose answers are ALL in 198.18.0.0/15 is
    treated as proxied-public and allowed (the proxy resolves
    the real destination). A mix of fake-IP and private answers
    still fails closed, as does any private answer on a normal
    network. An IP-literal URL in 198.18.0.0/15 is NOT allowed:
    the allowance is for proxied hostnames, not literal targets.
  * Redirects: at most MAX_REDIRECTS hops, every hop re-validated
    (scheme/host/SSRF). Astra allowed only canonical-slash
    redirects on registered routes; our article URLs legitimately
    redirect (http->https, www, slug canonicalisation), so the
    adapted rule is validate-every-hop, not slash-only.
  * Size cap: response bodies are read with a hard byte cap
    (default 16 MiB, NIRJAS_FETCH_MAX_BYTES); an over-cap body
    raises instead of exhausting memory. Partial reads
    (IncompleteRead, the Daily Star truncation) still return the
    partial bytes under the cap, as before.
  * Stop-origin: a host that answers 429 is stopped for the rest
    of the run immediately; a host that answers 403/401/503 three
    times with no success in between is stopped too (Astra stops
    on the first 403; adapted to three strikes because some of
    our hosts 403 individual paths while serving others -- a host
    with successes is never stopped by isolated 403s). Stopped
    hosts are skipped with the reason recorded, never hammered.
  * Robots crawl-delay is parsed by common.robots_crawl_delay();
    enforcement lives in common.robots_wait().

Residual vs Astra: they connect to the validated IP with SNI
pinning; urllib re-resolves, so a DNS-rebinding TOCTOU window
remains between our check and the connect. Closing it needs a
custom transport for http+https+redirects+gzip+partial reads --
recorded as a known limit in ADOPT-2026-12-19.md, not silently
claimed away.
"""
import ipaddress
import os
import socket
import threading
import urllib.parse

MAX_REDIRECTS = 5
DEFAULT_MAX_BYTES = 16 * 1024 * 1024
FAKE_IP_NETWORK = ipaddress.ip_network("198.18.0.0/15")
STOP_STATUSES = (401, 403, 503)
STOP_STRIKES = 3


class FetchGuardError(ValueError):
    """Stable reason code safe for a run report (str(exc) is the code)."""


def max_bytes():
    raw = os.environ.get("NIRJAS_FETCH_MAX_BYTES")
    try:
        value = int(raw) if raw else DEFAULT_MAX_BYTES
    except (TypeError, ValueError):
        return DEFAULT_MAX_BYTES
    return max(65536, value)


def _is_fake_ip(ip):
    return isinstance(ip, ipaddress.IPv4Address) and ip in FAKE_IP_NETWORK


def _ip_unsafe(ip):
    return (ip.is_private or ip.is_loopback or ip.is_link_local
            or ip.is_multicast or ip.is_reserved
            or ip.is_unspecified or not ip.is_global)


def validate_url(url):
    """Structural URL validation. Returns (host, port, is_ip_literal).

    Raises FetchGuardError with a stable code. Does no DNS.
    """
    if not isinstance(url, str) or not url or len(url) > 4096:
        raise FetchGuardError("invalid_url")
    try:
        parts = urllib.parse.urlsplit(url)
    except ValueError:
        raise FetchGuardError("invalid_url") from None
    if parts.scheme not in ("http", "https"):
        raise FetchGuardError("unsupported_scheme")
    if parts.username or parts.password:
        raise FetchGuardError("url_credentials")
    host = (parts.hostname or "").lower()
    if not host:
        raise FetchGuardError("invalid_url")
    if host in ("localhost",) or host.endswith(
            (".localhost", ".local", ".internal", ".home", ".lan")):
        raise FetchGuardError("non_public_destination")
    try:
        port = parts.port
    except ValueError:
        raise FetchGuardError("invalid_url") from None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host, port, False
    # IP literal: only a genuinely global address may be fetched.
    # 198.18.x literals are refused -- the fake-IP allowance below
    # is for proxied hostnames, never literal targets.
    if _ip_unsafe(ip):
        raise FetchGuardError("non_public_destination")
    return host, port, True


_DNS_CACHE = {}
_DNS_LOCK = threading.Lock()


def _resolve(host, port):
    key = (host, port or 443)
    with _DNS_LOCK:
        if key in _DNS_CACHE:
            return _DNS_CACHE[key]
    answers = socket.getaddrinfo(host, port or 443,
                                 type=socket.SOCK_STREAM)
    ips = []
    for *_rest, sockaddr in answers:
        try:
            ips.append(ipaddress.ip_address(sockaddr[0]))
        except ValueError:
            continue
    with _DNS_LOCK:
        _DNS_CACHE[key] = ips
    return ips


def validate_destination(url, resolver=None):
    """Full pre-connect validation: structure + DNS answers.

    ``resolver(host, port) -> [ip, ...]`` is injectable for tests.
    Returns the host. Raises FetchGuardError (fail closed) for
    private/unsafe destinations. DNS failure raises
    FetchGuardError("dns_failure") -- the fetch would fail anyway,
    and failing here keeps the reason stable in reports.
    """
    host, port, is_literal = validate_url(url)
    if is_literal:
        return host
    try:
        ips = (resolver(host, port) if resolver is not None
               else _resolve(host, port))
    except FetchGuardError:
        raise
    except Exception:
        raise FetchGuardError("dns_failure") from None
    if not ips:
        raise FetchGuardError("dns_failure")
    if all(_is_fake_ip(ip) for ip in ips):
        return host  # fake-IP proxy: public host behind the sandbox
    for ip in ips:
        if _is_fake_ip(ip):
            continue  # mixed fake + global: global answers judged below
        if _ip_unsafe(ip):
            raise FetchGuardError("non_public_destination")
    return host


# ------------------------------------------------------- stop-origin
class HostHealth:
    """Per-run stop-origin registry (see module docstring)."""

    def __init__(self):
        self._lock = threading.Lock()
        self._strikes = {}
        self._stopped = {}
        self._successes = {}

    def note_result(self, host, status):
        """Record one fetch outcome (HTTP status int, or None for a
        transport error -- transport errors never stop a host)."""
        if not host or status is None:
            return
        host = host.lower()
        with self._lock:
            if host in self._stopped:
                return
            if 200 <= status < 400:
                self._successes[host] = self._successes.get(host, 0) + 1
                self._strikes[host] = 0
                return
            if status == 429:
                self._stopped[host] = "http_429_rate_limited"
                return
            if status in STOP_STATUSES:
                self._strikes[host] = self._strikes.get(host, 0) + 1
                if (self._strikes[host] >= STOP_STRIKES
                        and not self._successes.get(host)):
                    self._stopped[host] = (
                        f"http_{status}_stop_origin_after_"
                        f"{self._strikes[host]}_strikes")

    def stopped_reason(self, host):
        if not host:
            return None
        with self._lock:
            return self._stopped.get(host.lower())

    def snapshot(self):
        with self._lock:
            return {"stopped": dict(self._stopped),
                    "strikes": dict(self._strikes),
                    "successes": dict(self._successes)}


HOST_HEALTH = HostHealth()


def error_code(exc):
    """Stable machine-readable code for a fetch exception."""
    if isinstance(exc, FetchGuardError):
        return str(exc)
    code = getattr(exc, "code", None)  # urllib HTTPError
    if isinstance(code, int):
        return f"http_{code}"
    name = type(exc).__name__
    if name in ("TimeoutError", "timeout"):
        return "timeout"
    if name == "URLError":
        reason = getattr(exc, "reason", None)
        if isinstance(reason, FetchGuardError):
            return str(reason)
        return "network_error"
    return name.lower()
