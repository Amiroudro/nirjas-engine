# Engine Peak 0.2

Engine Peak produces an internal queue for an editor. It does not publish, generate claims, check factual truth, or create an Android edition. The [publication gates](QUALITY_GATES.md) still apply.

## Check local files without writing an adapter

After installation, run the following command to validate sources and permissions offline. The command makes no DNS or HTTP requests by default.

```bash
python -m nirjas_engine registry.json permissions.json
```

Use a trusted, read-only registry.json array of exact reviewed routes. For example, the following test record will be denied if permissions.json is an empty object (`{}`).

```json
[
  {
    "source_id": "source:demo",
    "name": "Demo",
    "url": "https://demo.example.org/report",
    "rank": 0.8
  }
]
```

Keep permissions.json separate. Each key is a source ID and each value is one current [v1 source permission](../contracts/v1/source-permission.schema.json). Keep both files outside version control. Replace policy files atomically when permissions change. The CLI rereads the policy on every check.

Only append `--collect` to make live requests after independently reviewing routes and permissions. Collection checks permissions again and writes a JSON report to standard output. Exit code 0 means all entries succeeded in the selected mode, 1 indicates failed or partial results, and 2 indicates invalid arguments or registry structure. No mode publishes anything.

## Run a synthetic example

Install the project as shown in the README. This example uses one synthetic record, a fixed clock and an in-memory page. No network calls are made.

```python
from datetime import datetime, timezone

from nirjas_engine.engine_peak import NirjasEnginePeak
from nirjas_engine.permissions import OPERATIONS

class FixturePermissions:
    def get_current_for_source(self, source_id, *, at):
        if source_id != "source:demo":
            return None
        allowed = {"discovery", "metadata", "full_text_storage"}
        return {
            "schema_version": "1.0.0", "source_id": source_id,
            "id": "permission:demo", "status": "approved",
            "basis": "Synthetic exercise only",
            "effective_from": "2026-12-01T00:00:00Z",
            "reviewed_at": "2026-12-01T00:00:00Z",
            "operations": {
                key: {"allowed": key in allowed,
                      "status": "approved" if key in allowed else "denied"}
                for key in OPERATIONS
            },
        }

rows = [{"source_id": "source:demo", "name": "Demo", "rank": 0.8,
         "url": "https://demo.example.org/report",
         "published_at": "2026-12-18T08:00:00+06:00"}]
engine = NirjasEnginePeak(
    rows, permissions=FixturePermissions(),
    fetch=lambda url: "বাংলাদেশ শিক্ষা পরীক্ষা বাজেট",
    clock=lambda: datetime(2026, 12, 18, 4, tzinfo=timezone.utc),
)
summary = engine.process_pipeline()
assert summary["pending_review"] == 1
print(summary, engine.outcomes, engine.export_results())
```

## Before enabling any real source

- Supply a trusted, operator-reviewed registry binding each source ID to its exact public article URL. Never pass user-submitted URLs, unreviewed links, credentials or secrets. The v1 permission record identifies a source, not its domains. The registry owns that binding.
- Supply a thread-safe SourcePermissionRepository backed by independent records. Replace the demo clock with the default UTC clock. The engine validates the full v1 record, checks the source ID and requires current unconditional grants for discovery, metadata and full-text storage before and after collection. The last grant is a conservative prerequisite for reading article bodies. Metadata-only grants cannot use this connector. No text or excerpts enter the exported queue.
- The default connector accepts simple lowercase HTTPS hostnames with ASCII paths, UTF-8 HTML or plain text, a 1 MiB response limit and a 10-second socket timeout. Queries, custom ports, encoded separators, redirects, encodings other than identity or gzip, and non-public addresses are unsupported. UTF-8 Bangla path characters may be percent-encoded. There are six workers by default. Same-host requests run sequentially with a one-second pause. There are no automatic retries. Use an external job deadline and network egress controls. DNS resolution and the full transfer have no hard wall-clock deadline.
- Use only routes that permit this method and cadence. The HTML extractor prefers article elements and may include boilerplate on other pages. Empty text fails. Publication time comes from trusted input, never the HTTP retrieval time. Fetch and clock overrides are for trusted adapters and tests.
- Check the run summary and each outcome by registry index. Failed and partial runs require investigation. The queue contains no publishable artifact. Recheck source rights before any further use.

## Score and identity

The 0–100 score is an uncalibrated review heuristic. At least 40 points queues an item for review. Lower scores remain visible as REJECTED. No score approves content.

| Factor | Points |
| --- | --- |
| Length and vocabulary | 10 above 200 characters with 12 distinct words, 20 above 500 with 30 |
| Topic overlap | 6 per distinct topic across Bangla and English, up to 30 |
| Operator-supplied rank | 0–1 multiplied by 20 |
| Formatting | 15 unless noisy or highly repetitive |
| Publication age | 15 below 24 hours, 7 from 24 to under 72 hours, otherwise 0 |

Missing and future dates earn no recency credit. Invalid or timezone-naive timestamps fail the record. Topic matching uses a small vocabulary, not morphological analysis. Tune it against human-reviewed samples before using this score for editorial decisions.

SHA-256 covers the full NFC-normalized, whitespace-collapsed text. Case, punctuation, digits and Bangla vowel marks are significant. Identical text is grouped under the highest-scoring representative. Every successful observation keeps its source ID, URL, time, permission ID and hash. Multiple observations do not establish independent corroboration. A fixed clock and frozen inputs allow deterministic replay. Live observation times change the output hash.

## Migration and rollback

The old prototype accepted name, URL and rank alone. Add source_id and a separate permission provider. Previously public raw fetch and analysis methods are removed. Use process_pipeline() for each new run. Results do not accumulate across runs. The compatibility scoring and fingerprint methods remain available. Fingerprints are now strings. Discard old process-local integer keys.

Exports use the new review-candidate v1 contract. Replace snippet and AUTO_APPROVED consumers with observation links and explicit editorial review. Existing edition contracts are unchanged. To roll back, stop the collector and restore the prior package with network collection disabled. No database or feed migration is needed.
