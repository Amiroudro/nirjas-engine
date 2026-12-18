import gzip
import io
import json
from email.message import Message
from pathlib import Path
from unittest.mock import Mock

import pytest

from nirjas_engine.connector import CollectionError, endpoint, read_document
from nirjas_engine.discovery import discover, extract_story, story_url
from nirjas_engine.publishers import CollectionPolicy, run

BASE = "https://example.org/"
BODY = "বাংলাদেশের অর্থনীতি ও শিক্ষা নিয়ে আজ সংসদে আলোচনা হয়েছে। " * 8
REGISTRY = Path("publishers/bangladesh.json")
POLICY = Path("publishers/collection-policy.json")
TITLE = "New annual education budget announced"
HOME = f'<a href="/news/12345">{TITLE}</a><a href="https://other.org/news/123">{TITLE}</a>'
STORY = '<meta property="og:type" content="article"><p>' + BODY + '</p>'


def response(body, mime="text/html", status=200):
    stream = io.BytesIO(body.encode() if isinstance(body, str) else body)
    stream.status = status
    stream.headers = Message()
    stream.headers["Content-Type"] = mime
    return stream


@pytest.fixture
def settings(tmp_path):
    registry, policy = tmp_path / "sources.json", tmp_path / "policy.json"
    registry.write_text(json.dumps([{
        "source_id": "source:demo", "name": "Demo", "host": "example.org",
    }]))
    policy.write_text(json.dumps({
        "basis": "Fixture", "reviewed_at": "2020-01-01T00:00:00Z",
        "sources": {"source:demo": "example.org"},
    }))
    return registry, policy


def test_roster_and_rights(monkeypatch):
    # Keep fixture tests independent of the runner clock.
    import nirjas_engine.engine_peak as engine
    from datetime import datetime, timezone
    monkeypatch.setattr(engine.NirjasEnginePeak, "_now", lambda self: datetime(2026, 12, 19, tzinfo=timezone.utc))
    network = Mock()
    report = run(REGISTRY, POLICY, transport=network)
    network.assert_not_called()
    assert (report["configured"], report["eligible"], report["disabled"]) == (53, 52, 1)
    hosts = {r["source_id"]: r["host"] for r in report["sources"]}
    assert hosts["source:businesspostbd.com"] is None
    assert "www.amadershomoys.com" not in hosts.values()
    assert len(set(hosts.values())) == 53
    policy = CollectionPolicy(POLICY, hosts)
    for key, host in hosts.items():
        if host:
            record = policy.get_current_for_source(key, at=None)
            assert {k for k, v in record["operations"].items() if v["allowed"]} == {
                "discovery", "metadata", "full_text_storage",
            }


def test_all_enabled_origins_end_to_end_with_synthetic_pages(tmp_path):
    current = json.loads(POLICY.read_text())
    current["reviewed_at"] = "2020-01-01T00:00:00Z"
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(current))

    def transport(url, reader):
        if url.endswith("/robots.txt"):
            return reader(response("", "text/plain", 404))
        if url.endswith("/news/12345"):
            return reader(response(STORY))
        return reader(response(HOME))

    result = run(REGISTRY, path, collect=True, transport=transport, sleep=lambda _: None)
    assert result["sources_collected"] == 52
    assert result["articles"]["unique"] == 1
    assert len(result["candidates"][0]["observations"]) == 52
    assert BODY not in json.dumps(result, ensure_ascii=False)


@pytest.mark.parametrize("path", [
    "https://example.org.evil.com/news/123", "//bad.org/news/123", "/logout/user",
    "http://example.org/news/123", "/news/a%2Fb", "/images/pic.jpg", "javascript:alert(1)",
])
def test_foreign_or_unsafe_links_are_ignored(path):
    assert story_url(BASE, path) is None


def test_bangla_paths_and_queries():
    url = story_url(BASE, "/বাংলাদেশ/খবর-123?utm_source=test#view")
    assert endpoint(url)[0] == "example.org"
    assert "?" not in url and "#" not in url and "%" in url


def test_feed_formats():
    rss = """<rss><channel><item><link>https://example.org/news/1</link>
    <pubDate>Fri, 18 Dec 2026 09:00:00 +0600</pubDate></item></channel></rss>"""
    sitemap = """<urlset xmlns="urn:sitemap" xmlns:news="urn:news"><url>
    <loc>https://example.org/news/1</loc><news:news>
    <news:publication_date>2026-12-18T03:00:00Z</news:publication_date></news:news></url></urlset>"""
    atom = """<feed xmlns="urn:atom"><entry><link href="https://example.org/news/1"/>
    <published>2026-12-18T03:00:00Z</published></entry></feed>"""
    for doc in (rss, sitemap, atom):
        item, = discover(BASE, "application/xml", doc, 2)
        assert item[0] == BASE + "news/1" and item[1].hour == 3
    with pytest.raises(CollectionError):
        discover(BASE, "application/xml", "<!DOCTYPE test><rss/>", 2)


def test_article_signal_and_publication_timestamp():
    with pytest.raises(CollectionError):
        extract_story(HOME + "<p>" + BODY + "</p>")
    data = {"@graph": [{"@type": "NewsArticle", "articleBody": BODY,
                        "datePublished": "2026-12-18T09:00:00+06:00"}]}
    text, date = extract_story('<script type="application/ld+json">' + json.dumps(data) + '</script>')
    assert text == BODY.strip() and date.hour == 3


def test_gzip_limit():
    item = response(gzip.compress(b"x" * 10000))
    item.headers["Content-Encoding"] = "gzip"
    with pytest.raises(CollectionError, match="invalid_size"):
        read_document(item, limit=500)


def test_origin_substitution_and_revocation(settings):
    registry, policy = settings
    network = Mock()
    registry.write_text(registry.read_text().replace("example.org", "other.org"))
    assert run(*settings, collect=True, transport=network)["eligible"] == 0
    network.assert_not_called()
    registry.write_text(registry.read_text().replace("other.org", "example.org"))

    def withdraw(url, reader):
        policy.write_text("{}")
        return reader(response("", "text/plain"))

    result = run(*settings, collect=True, transport=withdraw, sleep=lambda _: None)
    assert result["sources_failed"] == 1 and not result["candidates"]


def test_robots_cannot_be_bypassed(settings):
    calls = []

    def transport(url, reader):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return reader(response("User-agent: *\nDisallow: /news/", "text/plain"))
        return reader(response(HOME))

    result = run(*settings, collect=True, transport=transport, sleep=lambda _: None)
    assert calls == [BASE + "robots.txt", BASE]
    assert result["sources"][0]["errors"] == ["robots_denied"]
    assert result["sources_collected"] == 0


def test_article_body_outside_p_tags():
    fragment = '<h1>Daily bulletin</h1><div class="article-body">' + BODY + '</div>'
    assert extract_story(fragment)[0] == BODY.strip()
    assert discover(BASE, "text/html", '<a href="/general">All local news stories</a>' + HOME, 1)[0][0] == BASE + "news/12345"


@pytest.mark.parametrize("destination", ["/robots.txt/", "https://unrelated.org/robots.txt", "/new-route"])
def test_allow_one_canonical_slash_change_only(settings, destination):
    calls = []

    def transport(url, reader):
        calls.append(url)
        if url.endswith("/robots.txt"):
            stream = response("", status=302)
            stream.headers["Location"] = destination
            return reader(stream)
        if url.endswith("/robots.txt/"):
            return reader(response("User-agent: *\nAllow: /", "text/plain"))
        return reader(response(HOME if url == BASE else STORY))

    result = run(*settings, collect=True, transport=transport, sleep=lambda _: None)
    if destination == "/robots.txt/":
        assert result["sources_collected"] == 1
    else:
        assert result["sources_collected"] == 0
        assert calls == [BASE + "robots.txt"]


def test_publisher_declared_news_sitemap_and_numbered_category_story(settings):
    calls = []

    def transport(url, reader):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return reader(response("User-agent: *\nAllow: /\nSitemap: https://other.org/news_map.xml\n"
                                   "Sitemap: https://example.org/news_sitemap.xml", "text/plain"))
        if url == BASE:
            return reader(response("<html>JS application</html>"))
        if url.endswith(".xml"):
            return reader(response("<urlset><url><loc>https://example.org/category/city/test/56614</loc>"
                                   "</url></urlset>", "application/xml"))
        return reader(response(STORY))

    result = run(*settings, collect=True, transport=transport, sleep=lambda _: None)
    assert result["sources_collected"] == 1
    assert all(url.startswith(BASE) for url in calls)
    assert story_url(BASE, "/category/section") is None


def test_403_is_not_retried(settings):
    calls = []

    def transport(url, reader):
        calls.append(url)
        if url.endswith("/robots.txt"):
            return reader(response("User-agent: *\nAllow: /", "text/plain"))
        return reader(response("Denied", status=403))

    result = run(*settings, collect=True, transport=transport, sleep=lambda _: None)
    assert result["sources"][0]["reason"] == "http_403"
    assert len(calls) == 2


def test_post_details_and_image_only_hex_detail_link():
    fragment = '<h1>Bulletin</h1><div class="post-details-content">' + BODY + '</div>'
    assert extract_story(fragment)[0] == BODY.strip()
    page = '<a href="/details/01a23b17ebe8"><img src="/preview.jpg"></a>'
    assert discover(BASE, "text/html", page, 1) == [(BASE + "details/01a23b17ebe8", None)]


def test_multimedia_teasers_do_not_crowd_out_news():
    video = '<a href="/star-multimedia/news/short-video-123456">Watch this short video</a>'
    assert discover(BASE, "text/html", video + HOME, 1)[0][0] == BASE + "news/12345"
