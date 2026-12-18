"""Small HTTPS connector for explicitly registered UTF-8 text and HTML pages."""

from __future__ import annotations

import gzip
import io
import ipaddress
import re
import socket
import ssl
from dataclasses import dataclass
from datetime import datetime
from html.parser import HTMLParser
from http.client import HTTPSConnection
from urllib.parse import unquote, urlsplit

MAX_BYTES = 1_048_576
TIMEOUT = 10


@dataclass(frozen=True)
class Article:
    text: str
    published_at: datetime | None


class CollectionError(ValueError):
    """Stable reason code safe for a run report."""


def endpoint(url: str) -> tuple[str, str]:
    # Exact operator-configured routes only. No credentials, queries, ports,
    # encoded path separators, IP literals, fragments or redirects.
    if not isinstance(url, str) or len(url) > 2048 or not re.fullmatch(
        r"https://[a-z0-9.-]+(?:/(?:[A-Za-z0-9._~/-]|%[89A-Fa-f][0-9A-Fa-f])*)?", url
    ):
        raise CollectionError("invalid_url")
    parts = urlsplit(url)
    try:
        decoded = unquote(parts.path, errors="strict")
    except UnicodeDecodeError:
        raise CollectionError("invalid_url") from None
    if any(not c.isascii() and not ("\u0980" <= c <= "\u09ff") for c in decoded):
        raise CollectionError("invalid_url")
    host = parts.netloc
    labels = host.split(".")
    if (len(host) > 253 or not labels[-1].isalpha() or len(labels) < 2
            or any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s)
                   for s in labels)
            or any(s in (".", "..") for s in parts.path.split("/"))):
        raise CollectionError("invalid_url")
    return host, parts.path or "/"


def public_address(host: str) -> str:
    answers = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    if not answers:
        raise CollectionError("no_address")
    for *_, address in answers:
        ip = ipaddress.ip_address(address[0])
        if (not ip.is_global or ip.is_multicast or ip.is_reserved
                or isinstance(ip, ipaddress.IPv6Address) and (
                    ip.is_site_local or ip.ipv4_mapped or ip.sixtofour or ip.teredo
                )):
            raise CollectionError("non_public_destination")
    return answers[0][4][0]


class _PageText(HTMLParser):
    """Extract visible prose, preferring a page's article element."""

    ignored = {"script", "style", "head", "nav", "footer", "aside", "template", "noscript"}
    breaks = {"p", "br", "div", "article", "section", "li", "h1", "h2", "h3", "tr"}

    def __init__(self):
        super().__init__()
        self.hidden = []
        self.depth = 0
        self.page = []
        self.article = []

    def handle_starttag(self, tag, attrs):
        if tag in self.ignored:
            self.hidden.append(tag)
        if self.hidden:
            return
        if tag == "article":
            self.depth += 1
        if tag in self.breaks:
            self.handle_data(" ")

    def handle_endtag(self, tag):
        if self.hidden:
            if self.hidden[-1] == tag:
                self.hidden.pop()
            return
        if tag in self.breaks:
            self.handle_data(" ")
        if tag == "article":
            self.depth = max(0, self.depth - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.page.append(data)
            if self.depth:
                self.article.append(data)


def read_document(response, *, discovery=False, limit=MAX_BYTES) -> tuple[str, str]:
    """Limit both bytes transferred and decompressed size before parsing."""
    if response.status != 200:
        raise CollectionError("rate_limited" if response.status == 429 else f"http_{response.status}")
    headers = response.headers
    kind = headers.get_content_type()
    supported = {"text/plain", "text/html", "application/xhtml+xml"}
    if discovery:
        supported.update({"application/xml", "application/rss+xml", "application/atom+xml", "text/xml"})
    if not headers.get("Content-Type") or kind not in supported:
        raise CollectionError("unsupported_type")
    encoding = headers.get("Content-Encoding", "identity").lower()
    if encoding not in ("identity", "gzip"):
        raise CollectionError("unsupported_encoding")
    if headers.get_content_charset("utf-8") not in ("utf-8", "utf8"):
        raise CollectionError("unsupported_charset")
    size = headers.get("Content-Length")
    if size is not None and (not re.fullmatch(r"[0-9]{1,10}", size) or int(size) > limit):
        raise CollectionError("invalid_size")
    raw = response.read(limit + 1)
    if len(raw) > limit or (size is not None and len(raw) != int(size)):
        raise CollectionError("invalid_size")
    if encoding == "gzip":
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
                raw = stream.read(limit + 1)
        except (OSError, EOFError):
            raise CollectionError("invalid_gzip") from None
        if len(raw) > limit:
            raise CollectionError("invalid_size")
    return kind, raw.decode("utf-8-sig")


def read_page(response) -> str:
    kind, text = read_document(response)
    if kind in ("text/html", "application/xhtml+xml"):
        parser = _PageText()
        parser.feed(text)
        parser.close()
        text = "".join(parser.article or parser.page)
    return text


def fetch_page(url: str) -> str:
    return request(url, read_page)


def request(url: str, reader):
    """Apply the same TLS and DNS checks to every document type."""
    host, path = endpoint(url)
    address = public_address(host)
    # Connect to the validated numeric address while verifying TLS and sending
    # SNI/Host for the registered hostname. Never follow a Location header.
    conn = HTTPSConnection(host, timeout=TIMEOUT)
    try:
        with socket.create_connection((address, 443), timeout=TIMEOUT) as raw:
            conn.sock = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
            conn.request("GET", path, headers={
                "User-Agent": "NirjasEngine/0.2",
                "Accept": "text/html, text/plain, application/xml, application/rss+xml, */*;q=0.1",
                "Accept-Encoding": "identity",
            })
            with conn.getresponse() as response:
                return reader(response)
    finally:
        conn.close()
