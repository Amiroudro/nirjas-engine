#!/usr/bin/env python3
"""Canonical JSON + content fingerprint (adopted pattern, 2026-12-19).

Adapted from the Astra engine's canonical.py (audit adopt-list #7):
deterministic serialization so "same input -> identical output" is
a checkable hash, not a hope. Used by the deterministic-replay
regression test for edition conversion; safe to use anywhere a
stable fingerprint of JSON-compatible data is needed.
"""
import hashlib
import json


def canonical_json_bytes(value):
    """Serialize JSON-compatible data deterministically.

    NaN/Infinity are rejected (not valid JSON); Unicode is kept as
    UTF-8, keys sorted, no insignificant whitespace.
    """
    text = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return text.encode("utf-8")


def sha256_fingerprint(value):
    """Stable 'sha256:<hex>' fingerprint of JSON-compatible data."""
    return "sha256:" + hashlib.sha256(
        canonical_json_bytes(value)).hexdigest()


def file_fingerprint(path):
    """'sha256:<hex>' of a file's raw bytes (streamed)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()
