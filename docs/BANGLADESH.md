# Bangladesh news collection

The Bangladesh profile is for the Nirjas operator who confirmed newspaper collection rights on 18 December 2026. The confirmation is operator-supplied. No licence documents or personal details are distributed here. Forks and other operators need their own records.

## Run from the repository root

Install the package with `python -m pip install .` using Python 3.12 or later. The default command checks the roster and permissions without contacting any publisher.

```bash
python -m nirjas_engine.publishers
python -m nirjas_engine.publishers --collect --limit 2 > review.json
```

The second command performs a single live run. Use a new output file for each run. A partial result returns code 1 and still contains the successful candidates. Code 2 indicates a configuration or argument error. Keep review files private. Collection never updates the app, publishes an edition or stores a raw article.

## Source accounting

The [roster](../publishers/bangladesh.json) maps the earlier [55 domain records](https://github.com/Amiroudro/nirjas/blob/b8aa3d75cbffaeb5d9ab5f8aa5f1b20d6b395a72/engine-v2/state/source_rights.json) to 53 entries. Dainik Azadi uses dainikazadi.net and The Sangbad uses sangbad.net. Their duplicate domains are omitted. Both Prothom Alo language editions are retained. The Business Post stays disabled because its old address resolves to unrelated content. The original source identifiers for Amader Shomoy, Amar Desh and Bonik Barta are kept for continuity. Their current hostnames are separate fields.

The [collection policy](../publishers/collection-policy.json) binds each enabled source ID to one exact host. Only discovery, metadata and full-text collection for internal processing are covered. Translation, images, excerpts and republication remain denied. The timestamp records when the operator confirmation was applied. No expiry date was supplied. Remove a source from the policy to revoke it, or add an earlier effective limit with the UTC field effective_until. Update the file atomically. The collector checks again before and after network reads.

## Reading a report

- configured counts roster entries, including disabled records.
- eligible counts entries with matching current permissions. It measures no network activity.
- sources_collected counts publishers with at least one parsed article. An accepted response alone does not count.
- sources_failed counts unsuccessful enabled entries. Individual source reports list errors, including partial article failures.
- articles counts individual article attempts after discovery. candidates groups matching text while retaining provenance. An article can be collected and still score below the editorial review threshold.

The default is two links per source and the maximum is five. A common neutral source rank of 0.5 avoids inventing reliability differences. This profile uses publisher RSS, Atom, news sitemap or homepage links. It requires same-host HTTPS article links and checks robots rules. Blocked, rate-limited or unsupported pages are reported without trying to evade restrictions. Human editors must still check coverage, dates and factual content. A landing page, paywall or JavaScript shell may yield no story.

The separate Bangladesh publisher check workflow runs only for the owner by manual dispatch or a push to the dedicated ops/check-bd-publishers branch. It prints per-source counts and failure codes. It does not publish article text or upload the review queue. A successful workflow can still show partial coverage. Ordinary CI uses synthetic pages and no publisher requests.
