"""Permission-gated collection and deterministic triage for editorial review."""

from __future__ import annotations

import json
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import HTTPException
from typing import Callable, Iterable

from .canonical import sha256_fingerprint
from .connector import MAX_BYTES, Article, CollectionError, endpoint, fetch_page
from .contracts import ContractValidationError, validate_payload
from .permissions import evaluate_permission
from .ports import SourcePermissionRepository
from .quality import check_rank, fingerprint, publication_time, score_parts

# The connector reads article bodies. Metadata-only licenses cannot authorize it.
REQUIRED = ("discovery", "metadata", "full_text_storage")


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _failure(index: int, reason: str) -> dict:
    return {"index": index, "status": "failed", "reason": reason}


class NirjasEnginePeak:
    """One trusted registry snapshot. Only process_pipeline performs collection."""

    def __init__(
        self,
        publishers_registry: Iterable[dict],
        *,
        permissions: SourcePermissionRepository | None = None,
        fetch: Callable[[str], str | Article] = fetch_page,
        clock: Callable[[], datetime] = _utc_now,
        max_workers: int = 6,
    ):
        if type(max_workers) is not int or not 1 <= max_workers <= 20:
            raise ValueError("max_workers must be between 1 and 20")
        self.publishers = tuple(
            dict(row) if isinstance(row, dict) else {} for row in publishers_registry
        )
        self._permissions = permissions
        self._fetch = fetch
        self._clock = clock
        self._workers = max_workers
        self.processed_data = []
        self.outcomes = []
        self.summary = {"status": "not_started"}

    def _now(self) -> datetime:
        value = self._clock()
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError("clock must return an aware datetime")
        return value.astimezone(timezone.utc)

    @staticmethod
    def semantic_hash(text: str) -> str:
        """Compatibility name for exact normalized identity, not story similarity."""
        return fingerprint(text)

    def calculate_wqi(self, content, publisher_rank, published_at=None) -> float:
        parts = score_parts(content, publisher_rank, publication_time(published_at), self._now())
        return round(sum(parts.values()), 2)

    def authorize(self, source_id: str, at: datetime) -> str:
        if self._permissions is None:
            raise CollectionError("no_permission_record")
        record = self._permissions.get_current_for_source(source_id, at=at)
        if record is None:
            raise CollectionError("no_permission_record")
        try:
            validate_payload("source-permission", record)
        except ContractValidationError:
            raise CollectionError("invalid_permission") from None
        if record["source_id"] != source_id:
            raise CollectionError("source_mismatch")
        if (not record["basis"].strip() or publication_time(record["reviewed_at"]) > at
                or record["id"] != record["id"].strip()):
            raise CollectionError("invalid_permission")
        for op in REQUIRED:
            decision = evaluate_permission(record, op, now=at)
            if not decision.allowed:
                raise CollectionError(op + ":" + decision.reason)
        return record["id"]

    def preflight(self) -> list[dict]:
        """Check the trusted registry and policy locally without scheduling any fetch."""
        reference = self._now()
        return [
            self._collect(index, reference, check_only=True)[0]
            for index in range(len(self.publishers))
        ]

    def _collect(
        self, index: int, reference: datetime, *, check_only: bool = False
    ) -> tuple[dict, dict | None]:
        row = self.publishers[index]
        try:
            endpoint(row.get("url"))
            source = row["source_id"]
            name = row["name"]
            if (not isinstance(source, str) or not source.strip() or source != source.strip()
                    or not isinstance(name, str) or not name.strip() or len(name) > 160):
                raise CollectionError("invalid_publisher")
            check_rank(row["rank"])
            published = publication_time(row.get("published_at"))
            permission = self.authorize(source, self._now())
            if check_only:
                return {"index": index, "status": "eligible", "permission_id": permission}, None
            text = self._fetch(row["url"])
            if isinstance(text, Article):
                published = text.published_at or published
                text = text.text
            if not isinstance(text, str) or len(text.encode("utf-8")) > MAX_BYTES:
                raise CollectionError("invalid_content")
            observed = self._now()
            if self.authorize(source, observed) != permission:
                raise CollectionError("permission_changed")
            parts = score_parts(text, row["rank"], published, reference)
            digest = fingerprint(text)
            observation = {
                "schema_version": "1.0.0",
                "source_id": source,
                "observed_at": observed.isoformat(),
                "canonical_uri": row["url"],
                "connector": "nirjas-page",
                "connector_version": "1",
                "operation": "full_text_storage",
                "result": "success",
                "permission_id": permission,
                "observation_hash": digest,
            }
            observation["id"] = "observation:" + sha256_fingerprint(observation).split(":")[1]
            validate_payload("source-observation", observation)
            score = round(sum(parts.values()), 2)
            candidate = {
                "schema_version": "1.0.0",
                "source": name,
                "score": score,
                "score_parts": parts,
                "status": "PENDING_REVIEW" if score >= 40 else "REJECTED",
                "published_at": published.isoformat() if published else None,
                "timestamp": observed.isoformat(),
                "fingerprint": digest,
                "observations": [observation],
            }
            return {"index": index, "status": "collected", "fingerprint": digest}, candidate
        except CollectionError as exc:
            return _failure(index, str(exc)), None
        except (OSError, HTTPException):
            return _failure(index, "network_error"), None
        except (KeyError, TypeError, ValueError, OverflowError):
            return _failure(index, "invalid_input"), None
        except Exception:
            # A provider failure must neither expose response text nor discard other sources.
            return _failure(index, "provider_error"), None

    def _host_batch(self, indices: list[int], reference: datetime) -> list:
        results = []
        for offset, index in enumerate(indices):
            if offset and self._fetch is fetch_page:
                time.sleep(1)
            results.append(self._collect(index, reference))
        return results

    def process_pipeline(self) -> dict:
        self.processed_data = []
        self.outcomes = []
        self.summary = {"status": "incomplete"}
        reference = self._now()
        hosts = defaultdict(list)
        candidates = []
        for index, row in enumerate(self.publishers):
            try:
                host, _ = endpoint(row.get("url"))
                hosts[host].append(index)
            except CollectionError as exc:
                self.outcomes.append(_failure(index, str(exc)))

        with ThreadPoolExecutor(max_workers=self._workers) as pool:
            jobs = [pool.submit(self._host_batch, batch, reference) for batch in hosts.values()]
            for job in jobs:
                for outcome, item in job.result():
                    self.outcomes.append(outcome)
                    if item:
                        candidates.append(item)

        self.outcomes.sort(key=lambda event: event["index"])
        grouped = {}
        # Strongest representative first. A tie cannot depend on network timing.
        for item in sorted(candidates, key=lambda row: (
            -row["score"], row["fingerprint"], row["observations"][0]["source_id"],
            row["observations"][0]["canonical_uri"], row["source"],
        )):
            key = item["fingerprint"]
            if key in grouped:
                grouped[key]["observations"].extend(item["observations"])
            else:
                grouped[key] = item

        results = list(grouped.values())
        for item in results:
            validate_payload("review-candidate", item)
        total = len(self.publishers)
        count = len(candidates)
        self.processed_data = results
        self.summary = {
            "status": "failed" if not count else "partial" if count < total else "succeeded",
            "as_of": reference.isoformat(),
            "attempted": total,
            "collected": count,
            "failed": total - count,
            "duplicates": count - len(results),
            "unique": len(results),
            "pending_review": sum(item["status"] == "PENDING_REVIEW" for item in results),
            "output_hash": sha256_fingerprint(results),
        }
        return self.summary.copy()

    def export_results(self) -> str:
        """Serialize validated review candidates. Never export article text."""
        for item in self.processed_data:
            validate_payload("review-candidate", item)
        if self.summary.get("output_hash") != sha256_fingerprint(self.processed_data):
            raise ValueError("missing run or modified results")
        return json.dumps(self.processed_data, ensure_ascii=False, sort_keys=True, allow_nan=False)
