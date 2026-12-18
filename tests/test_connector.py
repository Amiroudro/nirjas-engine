import io
import socket
import unittest
from email.message import Message
from unittest.mock import patch

from nirjas_engine.connector import (
    MAX_BYTES, CollectionError, endpoint, fetch_page, public_address, read_page,
)


def response(body, kind="text/plain", status=200):
    stream = io.BytesIO(body)
    stream.status = status
    stream.headers = Message()
    stream.headers["Content-Type"] = kind
    return stream


class ConnectorTests(unittest.TestCase):
    def test_only_simple_https_routes(self):
        self.assertEqual(endpoint("https://example.org"), ("example.org", "/"))
        for url in (
            None, "http://example.org", "file:///tmp/page", "https://localhost",
            "https://127.0.0.1", "https://[::1]", "https://example.org:8080",
            "https://x@example.org", "https://example.org/a?secret=1",
            "https://example.org/../", "https://example.org/\n", "https://example.org/#a",
        ):
            with self.subTest(url=url), self.assertRaises(CollectionError):
                endpoint(url)

    @patch("socket.getaddrinfo")
    def test_mixed_resolution_is_denied(self, resolve):
        for ip in ["127.0.0.1", "169.254.169.254", "10.0.0.1", "::1", "ff02::1", "100.64.0.1"]:
            resolve.return_value = [
                (socket.AF_INET, 1, 6, "", (address, 443)) for address in ["8.8.8.8", ip]
            ]
            with self.subTest(ip=ip), self.assertRaises(CollectionError):
                public_address("example.org")

    @patch("nirjas_engine.connector.HTTPSConnection")
    @patch("ssl.create_default_context")
    @patch("socket.create_connection")
    @patch("socket.getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 443))])
    def test_connect_only_to_checked_address_with_original_tls_host(self, resolve, dial, tls, http):
        conn = http.return_value
        conn.getresponse.return_value = response(b"story")
        self.assertEqual(fetch_page("https://example.org/news"), "story")
        resolve.assert_called_once()
        dial.assert_called_once_with(("8.8.8.8", 443), timeout=10)
        self.assertEqual(tls.return_value.wrap_socket.call_args.kwargs["server_hostname"], "example.org")
        self.assertEqual(conn.request.call_args.args, ("GET", "/news"))
        conn.close.assert_called_once()

    def test_html_article_and_bangla(self):
        html = """<head>noise</head><nav>menu</nav><article><p>বাংলা</p>
        <style>junk</style><p>news</p><script>bad()</script></article>footer"""
        page = read_page(response(html.encode(), "text/html; charset=utf-8"))
        self.assertEqual(page.split(), ["বাংলা", "news"])

    def test_redirect_and_bad_responses(self):
        for item in (
            response(b"", status=302), response(b"", status=429),
            response(b"", "image/png"), response(b"", "text/html; charset=latin-1"),
            response(b"x" * (MAX_BYTES + 1)),
        ):
            with self.assertRaises(CollectionError):
                read_page(item)
        with self.assertRaises(UnicodeDecodeError):
            read_page(response(b"\xff"))

    def test_lengths_and_content_encoding(self):
        for name, value in (
            ("Content-Length", "99"), ("Content-Length", "-1"),
            ("Content-Length", str(MAX_BYTES + 1)), ("Content-Encoding", "gzip"),
        ):
            item = response(b"short")
            item.headers[name] = value
            with self.assertRaises(CollectionError):
                read_page(item)
