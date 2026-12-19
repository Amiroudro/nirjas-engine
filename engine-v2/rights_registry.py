#!/usr/bin/env python3
"""Rights-registry skeleton (adopted pattern, 2026-12-19).

Adapted from the Astra engine's permission-record format (audit
adopt-list #6): host-bound records, per-operation status,
reviewed_at, fail-closed evaluation. Explicitly NOT adopted:
operator-asserted permission as if it were a licence. Every record
in rights_registry.json therefore says, honestly,
``status: "no_permission_on_record"`` with every operation
``not_approved`` -- because no publisher licence or permission is
on record for this engine. Route health (SOURCES.md /
check_routes.py) is technical reachability, never permission.

This registry is a record-keeping skeleton and validator. It is
NOT enforced in the collector: wiring fail-closed enforcement
would stop collection entirely (0 records are approved), which is
a product/legal decision for Rudro, not an engine change to slip
in. SOURCES.md already states this boundary; this module makes
the records machine-checkable so a future permission (a real
licence, a publisher agreement, a robots/terms review with a
named basis) has an exact place to land.

Fail-closed rules (validate_registry + evaluate):
  * unknown host / missing record        -> denied
  * status other than "approved"         -> denied
  * operation missing or not approved    -> denied
  * reviewed_at missing/unparseable      -> invalid record
  * "approved" without a named basis     -> invalid record
    (basis must name the licence/agreement; "operator confirmed"
    alone is not a basis and is rejected by the validator)
  * duplicate host records               -> invalid registry
"""
import json
import re
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REGISTRY_PATH = HERE / "rights_registry.json"

OPERATIONS = (
    "discovery",
    "metadata",
    "excerpt_storage",
    "full_text_storage",
    "translation",
    "image_storage",
    "republication",
)
STATUSES = ("no_permission_on_record", "approved", "denied",
            "under_review")
_HOST_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
# Phrases that assert permission without naming an instrument.
_NON_BASIS = ("operator confirmed", "operator-asserted",
              "assumed", "implied", "publicly available",
              "robots allows", "route is live")


def _parse_time(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def validate_record(record):
    """Problems list for one record ([] = well-formed)."""
    problems = []
    if not isinstance(record, dict):
        return ["record is not an object"]
    host = record.get("host")
    if not isinstance(host, str) or not _HOST_RE.match(host):
        problems.append(f"host {host!r} is not a bare hostname")
    if not str(record.get("name") or "").strip():
        problems.append(f"{host}: name missing")
    status = record.get("status")
    if status not in STATUSES:
        problems.append(f"{host}: status {status!r} not in {STATUSES}")
    if _parse_time(record.get("reviewed_at")) is None:
        problems.append(
            f"{host}: reviewed_at missing or not timezone-aware ISO")
    basis = str(record.get("basis") or "").strip()
    if not basis:
        problems.append(f"{host}: basis missing (state honestly "
                        "that no permission is on record, or name "
                        "the licence/agreement)")
    if status == "approved":
        low = basis.lower()
        if any(p in low for p in _NON_BASIS) or "no permission" in low:
            problems.append(
                f"{host}: status approved but basis does not name "
                "a licence/agreement -- operator assertion is not "
                "a licence")
    operations = record.get("operations")
    if not isinstance(operations, dict):
        problems.append(f"{host}: operations missing")
        return problems
    for op in OPERATIONS:
        entry = operations.get(op)
        if not isinstance(entry, dict):
            problems.append(f"{host}: operation {op} missing")
            continue
        if entry.get("status") not in ("approved", "not_approved",
                                        "denied"):
            problems.append(
                f"{host}: operation {op} status "
                f"{entry.get('status')!r} invalid")
        if entry.get("allowed") is True and (
                status != "approved"
                or entry.get("status") != "approved"):
            problems.append(
                f"{host}: operation {op} allowed=true but record/"
                "operation is not approved (fail-closed violation)")
    extra = set(operations) - set(OPERATIONS)
    if extra:
        problems.append(f"{host}: unknown operations {sorted(extra)}")
    return problems


def validate_registry(data):
    """Problems list for the whole registry document."""
    if not isinstance(data, dict):
        return ["registry is not an object"]
    problems = []
    if data.get("schema_version") != 1:
        problems.append("schema_version must be 1")
    note = str(data.get("note") or "").lower()
    if not any(p in note for p in ("not a licence", "not licences",
                                    "no licence", "claim no permission")):
        problems.append("registry note must state explicitly that "
                        "these records are not licences")
    records = data.get("records")
    if not isinstance(records, list) or not records:
        return problems + ["records missing or empty"]
    seen = {}
    for record in records:
        problems.extend(validate_record(record))
        host = record.get("host") if isinstance(record, dict) else None
        if host in seen:
            problems.append(f"duplicate host record: {host}")
        seen[host] = True
    return problems


def load_registry(path=None):
    path = Path(path) if path else REGISTRY_PATH
    return json.loads(path.read_text(encoding="utf-8"))


def evaluate(data, host, operation):
    """Fail-closed (allowed, reason) for one host + operation."""
    if operation not in OPERATIONS:
        return False, "unknown_operation"
    records = (data or {}).get("records") or []
    record = next((r for r in records
                   if isinstance(r, dict) and r.get("host") == host),
                  None)
    if record is None:
        return False, "no_permission_record"
    if validate_record(record):
        return False, "invalid_permission_record"
    if record.get("status") != "approved":
        return False, "permission_not_approved"
    entry = (record.get("operations") or {}).get(operation) or {}
    if entry.get("status") != "approved" or entry.get("allowed") is not True:
        return False, "operation_not_approved"
    return True, "approved"


def summary(data):
    records = (data or {}).get("records") or []
    approved = sum(1 for r in records
                   if isinstance(r, dict)
                   and r.get("status") == "approved")
    return {"records": len(records), "approved": approved,
            "no_permission_on_record": len(records) - approved}


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(
        description="Validate the rights registry (fail-closed; "
                    "records are not licences)")
    ap.add_argument("--registry", default=str(REGISTRY_PATH))
    ap.add_argument("--check", action="store_true",
                    help="validate and print the honest summary")
    args = ap.parse_args(argv)
    try:
        data = load_registry(args.registry)
    except Exception as exc:
        print(f"rights registry unreadable: {exc}")
        return 1
    problems = validate_registry(data)
    counts = summary(data)
    print(f"rights registry: {counts['records']} host records, "
          f"{counts['approved']} approved, "
          f"{counts['no_permission_on_record']} with no permission "
          "on record (not licences; not enforced in the collector)")
    for problem in problems:
        print(f"  INVALID: {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
