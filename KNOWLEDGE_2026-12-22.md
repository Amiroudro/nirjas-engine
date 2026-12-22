# Article knowledge links · 22 December 2026

This change connects the existing [Nirjas engine](https://github.com/Amiroudro/nirjas-engine) and [Flutter reader](https://github.com/Amiroudro/nirjas-app). It adds background reading to the article flow. A reference explains a concept. Only the article's own evidence can support a claim about the event.

## Changes readers can see

| Feature | Changes |
| --- | --- |
| Concept Chain | Curated and eligible edition chains retain priority. When those are absent, the leading match supplies two cited concepts, four practice questions, a bridge question and links to stories on the same topic. |
| Twin Compare | The article can open up to three comparisons, each with Bangla facts, bilingual names, an English distinction and links to both sides. Existing pair lookup remains available. |
| Passport Stamp Book | The 15 original passports are joined by 13 new study profiles. Related cards appear with matching stories. Stamps now survive restarts on this device. Duplicate stamps, unknown IDs on restore and invalid calendar dates are ignored. |
| Knowledge Map | A story with no authored nodes can use matched pairs and connection questions. Directly mentioned catalogue institutions can appear as nodes. An empty article no longer shows a cyclone example. The design preview retains its labelled sample. |
| Story DNA | Topic nodes feed the existing involved concepts and related story index. Bengali sentence stops are recognised. Historical entries are excluded from reported steps and evidence extraction. |
| Claim Anatomy | Claim text is matched separately and opens optional background reading. No catalogue citation is inserted into a claim's evidence or dispute fields. |
| Story Constellation | Cited nodes connect to chains and relevant institution passports. Concept explanations take priority over a generic comparison label. |
| Event Timeline | Authored timelines win. Otherwise eligible dated sources supply labelled background followed by publication of the article. Future dates are excluded. Empty timelines show the story without a sample step. |
| World Explorer | The former headline checks expand to five regions and 359 place or region terms, including Bangla forms. Cross-section international stories and scrollable place filters show how many articles match. A story can appear in several regions. |

The reader also guards optional sections for articles lacking a reason, bullets, questions or self-tests. Missing “Why it matters” previously caused a null assertion in the disclosure layout.

## Sources and scope

The [engine catalogue](https://github.com/Amiroudro/nirjas-engine/blob/main/engine-v2/rules/knowledge_links.json) holds 56 topic pairs, 112 concepts, 224 short Bangla study statements, 25 distinct dated milestones and 82 source URLs. Each side and event stores a source key. The definitions are editorial summaries. Geography uses [UN M49](https://unstats.un.org/unsd/methodology/m49/overview/) with editorial alias and ambiguity rules. The 359 terms include aliases, regional names and demonyms.

Examples include [WHO measles surveillance](https://www.who.int/emergencies/outbreak-toolkit/disease-outbreak-toolboxes/measles-outbreak-toolbox), [Bangladesh Constitution article 142](https://bdlaws.minlaw.gov.bd/act-367/section-24706.html?lang=en), [Bangladesh Bank customer verification](https://www.bb.org.bd/mediaroom/circulars/aml/jan082020bfiu25.pdf#page=8), [IPC famine classification](https://www.ipcinfo.org/ipcinfo-website/faqs/en/) and [UNESCO AI ethics](https://www.unesco.org/en/legal-affairs/recommendation-ethics-artificial-intelligence).

Additional source links live in the [passport profiles](https://github.com/Amiroudro/nirjas-app/blob/main/lib/data/entity_passports.dart). Six formerly blank fields now cite UNFCCC, ICJ, BGMEA, UGC, NBR and DSE. The association's own 1983 start year is explicitly attributed. Office and contact addresses retain those labels. The IMF card uses a dated accession milestone. The WHO card describes its role without asserting a disputed current member count. Older unchanged passport fields retain their existing sources and review dates.

## Matching and maintenance

1. The engine runs after final story ordering. It adds optional version 1 knowledge_refs with topic IDs only and records knowledge_matches in the conversion report. Failure omits this optional layer and adds a report note. Editorial selection, source records, publication checks and scheduling are unchanged.
2. The app ships an offline snapshot. English and Bangla headlines precede both summaries. Phrase boundaries, case-sensitive abbreviations, common Bangla suffixes and same-field compound rules limit accidental matches. Ties follow catalogue order. The app checks engine hints against the current text and invalidates matches on overlay replacement. Older articles work without a new download.
3. Review new source material manually. Edit engine-v2/rules/knowledge_links.json, validate it, regenerate the Flutter snapshot and ship an app update. Only opening a citation requires internet for this feature. There is no automatic web harvesting or live citation checking.

From sibling checkouts, regenerate the snapshot and run the targeted checks.

```sh
(cd nirjas-engine/engine-v2 && python3 -m unittest discover -s tests -p 'test_knowledge_links.py')
python3 nirjas-engine/engine-v2/knowledge_links.py > nirjas-app/lib/data/knowledge_catalog.g.dart
cd nirjas-app
flutter test test/reference_index_test.dart
```

For a replay, set NIRJAS_REPLAY to a directory containing paired data-YYYY-MM-DD.json and bn-YYYY-MM-DD.json files. Optionally set NIRJAS_RESULTS to a writable JSON path. The Flutter test emits topic IDs by date plus story ID. Compare these with knowledge_links.classify on the same story and its Bangla overlay.

## Verification

| Paired published edition | Matched stories | Total |
| --- | ---: | ---: |
| 19 December | 19 | 30 |
| 20 December | 12 | 25 |
| 21 December | 16 | 27 |
| 22 December | 20 | 27 |
| Total | 67 | 109 |

The two implementations returned identical ordered IDs for all 109 stories, including the 42 without a topic match. There were 85 topic links across 47 topics. All 67 matched stories had a map, chain, constellation and Story DNA involvement. Of those, 60 had a claim with a background match and 32 had a timeline. Across the full sample, 54 articles had related passports and 29 contained international place terms. Counts measure rule coverage. They do not measure accuracy or independent corroboration.

Tested with 20 Python tests across knowledge links and study briefs, and 53 Flutter tests across reference index, reference cards and the December 19 reader suite. Static analysis covered lib and both reference test files. Flutter 3.35.7 ran in a temporary test checkout with published edition fixtures and the unneeded brand and custom font assets omitted. The production manifest is unchanged. Screen checks used Flutter's test renderer including a 360-pixel article, comparison, map and place filter flow. A signed Android build, physical-device QA, production deployment, and republishing archived editions were outside this verification.
