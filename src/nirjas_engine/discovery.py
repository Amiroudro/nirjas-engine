"""Publisher-local feed and headline discovery. Never fetch links during parsing."""

import json
import re
from datetime import datetime
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
from urllib.parse import quote, unquote, urljoin, urlsplit
from xml.etree import ElementTree

from .connector import CollectionError, endpoint
from .quality import normalized, publication_time


def story_url(base: str, href: str) -> str | None:
    """Only clean, same-host HTTPS paths. Drop fragments and tracking queries."""
    try:
        target = urlsplit(urljoin(base, href.strip()))
        if target.scheme != "https" or target.netloc != urlsplit(base).netloc:
            return None
        path = quote(target.path, safe="/%~.-_")
        if path.lower().startswith("/category/") and not re.search(r"/[0-9]{4,}/?$", path):
            return None
        if not path.strip("/") or path.startswith("//") or len(path) < 6:
            return None
        if re.search(r"\.(?:jpg|jpeg|png|webp|pdf|gif|mp4|xml|zip|svg)$", path, re.I):
            return None
        if re.search(r"/(?:login|logout|register|subscribe|search|tag|author|account|topics|topic|tags|archive|gallery|video|star-multimedia|static)(?:/|$)", path, re.I):
            return None
        url = f"https://{target.netloc}{path}"
        endpoint(url)
        return url if url != base else None
    except (ValueError, UnicodeError):
        return None


def _date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return publication_time(value.strip())
    except (ValueError, OverflowError):
        try:
            return publication_time(parsedate_to_datetime(value))
        except (ValueError, TypeError, OverflowError):
            return None


class _Headlines(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.href = None
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            data = dict(attrs)
            self.href = data.get("href")
            self.label = data.get("title") or data.get("aria-label") or ""
            self.parts = []

    def handle_data(self, data):
        if self.href:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            title = normalized(" ".join(self.parts)) or self.label
            # Image-only headline cards also carry long numeric story IDs.
            story_id = re.search(r"(?:-|/)\d{5,}(?:/)?$", self.href)
            detail_id = re.fullmatch(r"/details/[a-fA-F0-9]{12}/?", self.href)
            if detail_id or (len(title) >= 18 and len(title.split()) >= 3) or story_id:
                self.links.append((self.href, None))
            self.href = None


def _feed(text: str):
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)", text, re.I):
        raise CollectionError("unsafe_xml")
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError:
        raise CollectionError("invalid_xml") from None
    for node in root.iter():
        node.tag = node.tag.split("}")[-1]
    for item in root.iter():
        if item.tag not in ("item", "entry", "url"):
            continue
        href = item.findtext("loc") or item.findtext("link")
        if not href:
            href = next((x.get("href") for x in item.findall("link")
                         if x.get("rel", "alternate") == "alternate"), None)
        published = (item.findtext("pubDate") or item.findtext("published")
                     or item.findtext("news/publication_date"))
        if href:
            yield href, _date(published)


def discover(base: str, kind: str, text: str, limit: int) -> list[tuple]:
    if "html" in kind:
        page = _Headlines()
        page.feed(text)
        page.close()
        links = page.links
    else:
        links = _feed(text)
    unique = {}
    for href, date in links:
        url = story_url(base, href)
        if url:
            unique.setdefault(url, date)
    def priority(item):
        url, date = item
        path = unquote(urlsplit(url).path).strip("/")
        # Prefer story IDs and long headline slugs over section or menu links.
        story = bool(re.search(r"\d{4,}", path)) or path.count("-") >= 3
        return date.isoformat() if date else "", story, "/" in path

    ordered = sorted(unique.items(), key=priority, reverse=True)
    return ordered[:limit]


class _Story(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
        self.scripts = []
        self.json_text = None
        self.in_p = False
        self.parts = []
        self.paragraphs = []
        self.article = False
        self.heading = False
        self.body_depth = 0
        self.body_tag = None
        self.body_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if self.body_depth and tag == self.body_tag:
            self.body_depth += 1
        elif not self.body_depth and tag in ("div", "section", "article", "main"):
            marker = " ".join(attrs.get(key) or "" for key in ("class", "id", "itemprop"))
            if re.search(r"(?i)\b(?:article[-_]?body|story[-_]?body|news[-_]?(?:body|details|content)|entry-content|field-name-body|post-content|post-details-content|detail-content|article-content|story-content|news-description|article-description|paragraph-content|detail-body|news-text)\b", marker):
                self.body_tag = tag
                self.body_depth = 1
        if tag == "meta":
            key = attrs.get("property") or attrs.get("name") or attrs.get("itemprop")
            self.meta[(key or "").lower()] = attrs.get("content") or ""
        elif tag == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
            self.json_text = []
        elif tag == "article":
            self.article = True
        elif tag == "time" and attrs.get("datetime"):
            self.meta.setdefault("datepublished", attrs["datetime"])
        elif tag == "h1":
            self.heading = True
        elif tag == "p":
            self.in_p = True
            self.parts = []

    def handle_data(self, data):
        if self.json_text is not None:
            self.json_text.append(data)
        elif self.cdata_elem is None:
            if self.in_p:
                self.parts.append(data)
            if self.body_depth:
                self.body_parts.append(data)

    def handle_endtag(self, tag):
        if self.body_depth and tag == self.body_tag:
            self.body_depth -= 1
        if tag == "script" and self.json_text is not None:
            self.scripts.append("".join(self.json_text))
            self.json_text = None
        elif tag == "p" and self.in_p:
            paragraph = normalized("".join(self.parts))
            if len(paragraph) >= 35:
                self.paragraphs.append(paragraph)
            self.in_p = False


def extract_story(text: str) -> tuple[str, datetime | None]:
    page = _Story()
    page.feed(text)
    page.close()
    published = _date(page.meta.get("article:published_time") or page.meta.get("datepublished"))
    marked = page.meta.get("og:type", "").lower() in {"article", "newsarticle"}
    for script in page.scripts:
        try:
            obj = json.loads(script)
        except (ValueError, RecursionError):
            continue
        stack = obj if isinstance(obj, list) else [obj]
        for data in stack:
            if not isinstance(data, dict):
                continue
            if isinstance(data.get("@graph"), list):
                stack.extend(data["@graph"])
            types = data.get("@type")
            if not any(t in ("Article", "NewsArticle", "ReportageNewsArticle")
                       for t in (types if isinstance(types, list) else [types])):
                continue
            marked = True
            if isinstance(data.get("datePublished"), str):
                published = _date(data["datePublished"]) or published
            body = data.get("articleBody")
            if isinstance(body, str):
                body = normalized(unescape(re.sub(r"<[^>]{1,512}>", " ", body)))
                if len(body) >= 200:
                    return body, published
    scoped = normalized(" ".join(page.body_parts))
    if len(scoped) >= 200 and (marked or page.heading):
        return scoped, published
    body = " ".join(dict.fromkeys(page.paragraphs))
    if not (marked or (page.heading and (page.article or published))) or len(body) < 200:
        raise CollectionError("no_article_body")
    return body, published
