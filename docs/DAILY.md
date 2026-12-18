# Daily Android delivery

The source of published stories is the existing [Nirjas editions archive](https://github.com/Amiroudro/nirjas-editions). This service generates a mobile edition from a same-date published English file, Bangla overlay and index. It leaves the archive and publisher sites unchanged. A new publisher report cannot publish itself.

## Output and timing

The daily workflow requests a run at 08:37 and 11:37 Asia/Dhaka. The second run covers a late morning edition. GitHub Actions can delay scheduled starts. If today's input is missing, the workflow fails before replacing the reader's last edition. Manual dispatch uses the same checks.

The reader downloads [latest.json](https://raw.githubusercontent.com/Amiroudro/nirjas-engine/delivery/latest.json) from the delivery branch. Files contain a UTF-8 JSON payload and its SHA-256 checksum. The checksum detects accidental corruption, while origin trust depends on GitHub HTTPS and repository write access. Only the delivery job can write. It uses an ordinary fast-forward push and refuses a date rollback.

## Local replay

From the repository root, install with Python 3.12 and run the following commands. Replace the archive argument with a checkout of the published editions repository.

```bash
python -m pip install -e ".[test]"
python -m pytest -q
python -m nirjas_engine.daily ../nirjas-editions/editions review.json
```

Add `--compare` for a bounded live check, or `--require-today` to refuse older upstream editions. An offline replay uses earlier published evidence only.

## Editorial scope

- Extractive summaries select intact English and Bangla statements from the supplied bilingual material. This does not translate or publish raw scraped articles.
- The comparison checks publisher families, word overlap, numbers and negation. It skips verbatim copies, distinguishes disagreements from overlap, and preserves source links. It may miss paraphrases and cannot establish independence or truth. Disagreements need editorial review and do not generate numeric quiz items.
- Numeric practice requires a matching value in both languages. A deterministic vocabulary exercise uses distinct published definitions and contextual examples. Additional whole-word glossary matches come from the previous 14 published editions.
- Source outages can reduce the comparison pool. A published story with one citation remains single-source unless a qualifying comparison is found. The reader shows the actual edition date and preserves its last good copy offline.

## Publisher-supplied alternatives

HTTP 403, robots exclusions and rate limits are respected. A publisher can instead supply individual UTF-8 JSON files in a local private directory. Pass `--partner-dir /path/to/partner-input` for comparisons. Each record uses source_id from the roster, url on the exact approved HTTPS host, published_at with a timezone, and body with at least 200 characters. The article must be within two calendar days of today's Dhaka date. Unapproved or mismatched files fail closed. Do not commit these files or credentials. No such files are bundled. Re-enable the retired Business Post entry only after its publisher supplies a valid new endpoint and the operator updates the host binding.

## Recovery

Disable the Daily Android edition workflow to stop updates. Correct invalid content in the upstream editorial process and rerun for the same date. Android rejects malformed, future and older cached replacements. No code in this workflow can sign an APK or submit a Play Store release.
