# Nirjas News Engine

A greenfield editorial-intelligence and learning-content engine for Nirjas.

The engine reads the published Nirjas archive and delivers validated editions to the Android client. The legacy application and the archive remain separate.

## Mission

Transform lawfully accessible, attributable reporting into accurate, explainable, bilingual news briefings and useful learning material. Every material claim must have traceable evidence, every source operation must pass an explicit permission policy, and every edition must pass reproducible quality gates.

## Initial engineering direction

- Python 3.12+ as a modular monolith.
- Typed domain models and versioned JSON contracts.
- SQLite initially, behind repository interfaces.
- Deterministic pipeline stages with immutable run manifests and content hashes.
- GitHub Actions for CI and controlled scheduled execution.
- Static, versioned edition artifacts for downstream clients.
- No paid API or LLM required for core operation.

## Non-goals for the first release

- Microservices, Kubernetes, message brokers, or paid always-on infrastructure.
- Autonomous publication without editorial approval.
- Treating robots.txt as a copyright licence.
- Collecting full article bodies unless permission and applicable terms allow it.
- Replacing human judgment in translation, disputed claims, or sensitive editorial decisions.

## Project status

Read the [0.2.0 upgrade report](UPGRADE_REPORT.md) for the before-and-after comparison, live results by newspaper, test runs, signed APK and recovery instructions.

The [daily Android workflow](docs/DAILY.md) converts the published bilingual archive into a mobile edition with source comparisons, practice questions and contextual vocabulary.

The engine can collect individual registered HTTPS pages or discover article links from [Bangladesh publishers](docs/BANGLADESH.md) for editorial triage. Collection requires a trusted permission repository. Review candidates include attributed observations, normalized content hashes and a bilingual priority score. They never grant approval.

See [Engine Peak setup and migration](docs/ENGINE_PEAK.md) for a network-free example, supported inputs and limitations. Original editorial approval and upstream publication remain separate. The Bangladesh profile records the operator’s own scope of collection. It does not license other users or enable a publishing schedule.

## Documents

- docs/PRODUCT_PRINCIPLES.md
- docs/ARCHITECTURE.md
- docs/MIGRATION_PLAN.md
- docs/QUALITY_GATES.md
- docs/DOMAIN_MODEL.md
- contracts/README.md
- contracts/v1/

## Local validation

Requires Python 3.12+.

```bash
python -m pip install -e ".[test]"
python -m pytest -q
```

## Preservation rule

The previous private application repository and public editions repository are not deployment targets. No write-back, merge, overwrite, schedule change, or publication is permitted without separate explicit approval.
