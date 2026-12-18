"""Offline registry check by default. Network collection requires --collect."""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from .connector import CollectionError
from .engine_peak import NirjasEnginePeak


def _unique_object(pairs: list) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _invalid_number(value: str):
    raise ValueError("non-finite number")


def _read(path: Path):
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=_unique_object,
        parse_constant=_invalid_number,
    )


class FilePermissions:
    """Read the operator's current local policy on each check, including after I/O."""

    def __init__(self, path: Path):
        self.path = path

    def get_current_for_source(self, source_id: str, *, at: datetime) -> dict | None:
        try:
            records = _read(self.path)
            if not isinstance(records, dict):
                raise ValueError
            return records.get(source_id)
        except (OSError, ValueError, RecursionError):
            raise CollectionError("unreadable_policy") from None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path, help="trusted JSON array of registered routes")
    parser.add_argument("permissions", type=Path, help="JSON map of source IDs to current grants")
    parser.add_argument("--collect", action="store_true", help="fetch permitted pages over HTTPS")
    args = parser.parse_args(argv)
    try:
        rows = _read(args.registry)
        if not isinstance(rows, list) or not rows:
            raise ValueError
    except (OSError, ValueError, RecursionError):
        print("Expected a nonempty, readable JSON registry array.", file=sys.stderr)
        return 2

    engine = NirjasEnginePeak(rows, permissions=FilePermissions(args.permissions))
    if args.collect:
        summary = engine.process_pipeline()
        report = {"mode": "collection", "summary": summary, "outcomes": engine.outcomes,
                  "candidates": json.loads(engine.export_results())}
        ok = summary["status"] == "succeeded"
    else:
        outcomes = engine.preflight()
        report = {"mode": "preflight", "outcomes": outcomes}
        ok = all(row["status"] == "eligible" for row in outcomes)
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
