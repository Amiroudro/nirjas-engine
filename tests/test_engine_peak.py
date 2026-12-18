import json
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

from nirjas_engine import ContractValidationError, evaluate_permission, validate_payload
from nirjas_engine.engine_peak import REQUIRED, NirjasEnginePeak
from nirjas_engine.permissions import OPERATIONS

NOW = datetime(2026, 12, 18, tzinfo=timezone.utc)
TEXT = "বাংলাদেশ শিক্ষা পরীক্ষা বাজেট নির্বাচন " + " ".join(
    f"example{i}" for i in range(90)
)


def publisher(key="a", rank=1):
    return {"source_id": f"source:{key}", "name": f"Publisher {key}", "rank": rank,
            "url": f"https://{key}.example.org/item", "published_at": NOW.isoformat()}


def grant(source_id="source:a"):
    return {
        "schema_version": "1.0.0", "id": "permission:" + source_id.split(":")[1],
        "source_id": source_id, "basis": "Synthetic fixture only", "status": "approved",
        "reviewed_at": "2026-12-01T00:00:00Z", "effective_from": "2026-12-02T00:00:00Z",
        "operations": {
            op: {"allowed": op in REQUIRED, "status": "approved" if op in REQUIRED else "denied"}
            for op in OPERATIONS
        },
    }


class Policy:
    def get_current_for_source(self, source_id, *, at):
        return grant(source_id)


def engine(*rows, fetch=lambda _: TEXT, policy=Policy()):
    return NirjasEnginePeak(rows, permissions=policy, fetch=fetch, clock=lambda: NOW)


@pytest.mark.parametrize("operation", sorted(REQUIRED))
@pytest.mark.parametrize("change", [{"allowed": False}, {"status": "revoked"}, {"conditions": ["review"]}])
def test_every_required_grant_is_checked_before_io(operation, change):
    record = grant()
    record["operations"][operation].update(change)
    policy, fetch = Mock(), Mock()
    policy.get_current_for_source.return_value = record
    run = engine(publisher(), fetch=fetch, policy=policy)
    assert run.process_pipeline()["failed"] == 1
    assert run.outcomes[0]["reason"].startswith(operation + ":")
    fetch.assert_not_called()


@pytest.mark.parametrize("record", [
    None, {}, grant("source:b"), grant() | {"status": "revoked"},
    grant() | {"effective_until": NOW.isoformat()}, grant() | {"basis": " "},
    grant() | {"reviewed_at": "2027-01-01T00:00:00Z"},
    grant() | {"effective_from": "0001-01-01T00:00:00+14:00"},
])
def test_missing_mismatched_or_invalid_permissions_never_fetch(record):
    policy, fetch = Mock(), Mock()
    policy.get_current_for_source.return_value = record
    run = engine(publisher(), fetch=fetch, policy=policy)
    assert run.process_pipeline()["status"] == "failed"
    assert json.loads(run.export_results()) == []
    fetch.assert_not_called()


def test_no_repository_even_if_row_claims_approval():
    fetch = Mock()
    run = engine(publisher() | {"permission": grant()}, policy=None, fetch=fetch)
    assert run.process_pipeline()["failed"] == 1
    fetch.assert_not_called()


def test_withdrawal_during_collection_discards_page():
    policy = Mock()
    policy.get_current_for_source.side_effect = [grant(), None]
    run = engine(publisher(), policy=policy)
    assert run.process_pipeline()["failed"] == 1
    assert not run.processed_data


def test_perfect_score_is_review_only_and_no_payload_is_retained():
    run = engine(publisher())
    assert run.process_pipeline()["pending_review"] == 1
    data = run.export_results()
    item, = json.loads(data)
    validate_payload("review-candidate", item)
    assert item["score"] == sum(item["score_parts"].values()) == 100
    assert item["status"] == "PENDING_REVIEW"
    assert "example12" not in data and "content" not in item
    assert item["observations"][0]["permission_id"] == "permission:a"
    assert item["fingerprint"] == item["observations"][0]["observation_hash"]


def test_dedup_preserves_attribution_and_is_repeatable():
    a, b = publisher("a", 0.2), publisher("b")
    first, second = engine(a, b), engine(b, a)
    assert first.process_pipeline() == second.process_pipeline()
    assert first.export_results() == second.export_results()
    assert first.summary["duplicates"] == 1
    item, = first.processed_data
    assert item["source"] == b["name"]
    assert [obs["source_id"] for obs in item["observations"]] == ["source:b", "source:a"]
    previous = first.export_results()
    first.process_pipeline()
    assert first.export_results() == previous


def test_partial_failures_are_reported_without_exception_details():
    def fetch(url):
        if url == publisher()["url"]:
            raise TimeoutError("private response text")
        return TEXT

    run = engine(publisher(), publisher("b"), {}, None, publisher("c", -1), fetch=fetch)
    stats = run.process_pipeline()
    assert stats["status"] == "partial"
    assert (stats["failed"], stats["collected"], stats["unique"]) == (4, 1, 1)
    assert [x["index"] for x in run.outcomes] == list(range(5))
    assert "private response" not in str(run.outcomes)
    assert run.outcomes[0]["reason"] == "network_error"


def test_deny_tampered_or_uninitialized_export():
    run = engine(publisher())
    with pytest.raises(ValueError):
        run.export_results()
    run.process_pipeline()
    run.processed_data[0]["score"] = 50
    with pytest.raises(ValueError, match="modified"):
        run.export_results()
    run.processed_data[0]["status"] = "AUTO_APPROVED"
    with pytest.raises(ContractValidationError):
        run.export_results()


def test_utc_conversion_overflow_denies():
    record = grant() | {"effective_from": "0001-01-01T00:00:00+14:00"}
    assert not evaluate_permission(record, "discovery", now=NOW).allowed
    instant = datetime.min.replace(tzinfo=timezone(timedelta(hours=1)))
    assert not evaluate_permission(grant(), "metadata", now=instant).allowed


def test_preflight_only_checks_inputs_and_is_not_a_grant():
    policy, fetch = Mock(), Mock()
    policy.get_current_for_source.side_effect = [grant(), None]
    run = engine(publisher(), fetch=fetch, policy=policy)
    assert run.preflight()[0]["status"] == "eligible"
    assert run.process_pipeline()["failed"] == 1
    fetch.assert_not_called()


def test_file_command_network_free_by_default(tmp_path, capsys, monkeypatch):
    from nirjas_engine.__main__ import main

    forbidden = Mock(side_effect=AssertionError("no DNS"))
    monkeypatch.setattr("socket.getaddrinfo", forbidden)
    registry, policy = tmp_path / "registry.json", tmp_path / "permissions.json"
    registry.write_text(json.dumps([publisher(), publisher("b")]))
    monkeypatch.setattr(NirjasEnginePeak, "_now", lambda self: NOW)
    policy.write_text(json.dumps({"source:a": grant()}))
    assert main([str(registry), str(policy)]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["mode"] == "preflight"
    assert [item["status"] for item in report["outcomes"]] == ["eligible", "failed"]
    policy.write_text(json.dumps({"source:a": grant(), "source:b": grant("source:b")}))
    assert main([str(registry), str(policy)]) == 0
    forbidden.assert_not_called()


def test_file_command_rejects_ambiguous_input(tmp_path, capsys):
    from nirjas_engine.__main__ import main

    registry, policy = tmp_path / "registry.json", tmp_path / "permissions.json"
    registry.write_text('[{"rank": 0, "rank": 1}]')
    assert main([str(registry), str(policy)]) == 2
    registry.write_text(json.dumps([publisher()]))
    policy.write_text('{"source:a":null,"source:a":' + json.dumps(grant()) + '}')
    assert main([str(registry), str(policy), "--collect"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["outcomes"][0]["reason"] == "unreadable_policy"
    assert report["candidates"] == []
