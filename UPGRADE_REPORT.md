# Nirjas 0.2.0 upgrade report

**18 December 2026 · Asia/Dhaka**
[Engine changes](https://github.com/Amiroudro/nirjas-engine/pull/14) · [Bilingual alignment and publisher fixes](https://github.com/Amiroudro/nirjas-engine/pull/15) · [Android changes](https://github.com/Amiroudro/nirjas-app/pull/9) · [Live edition](https://raw.githubusercontent.com/Amiroudro/nirjas-engine/delivery/latest.json)

## What readers get

Open **দৈনিক সংস্করণ** on the Android home screen. Switch between বাংলা and English, open the original source links, study words and phrases, and answer four-choice questions. Each answer has feedback and an explanation. The score updates as you go. Restart clears the attempt.

**Live snapshot** · 15 bilingual stories, 41 study cards and 37 questions. The questions include 7 current-affairs number exercises and 30 definitions. The cards include 20 words, 10 phrases, 5 revision items and 6 contextual examples. The comparison pool contained 74 articles from 26 roster entries. All 15 stories remained single-source. No second report met the matching threshold. The published briefs and numerical questions therefore rely on their cited source.

[Final delivery run](https://github.com/Amiroudro/nirjas-engine/actions/runs/50341719945) · [Snapshot on GitHub](https://github.com/Amiroudro/nirjas-engine/blob/f18e4779ffa6d593711ca26fbf09e419008980fe/latest.json)
Payload SHA-256 `0e82be8436df9df0e1ccd88be7cc234287a91cf9429bb8b196477eb2df911484`

The mobile service builds from an approved English edition and its published Bangla counterpart in the [Nirjas archive](https://github.com/Amiroudro/nirjas-editions). It uses current newspaper articles as comparison material. It cannot generate an original approved edition from a pile of articles, translate a missing language file or establish that a claim is true. Those editorial decisions remain with the publisher.

## Before and after

| Area | Before this upgrade | What changed |
| --- | --- | --- |
| Collection | The prototype took a name, URL and rank. Source permission checks were separate from the fetch path. | A trusted registry binds routes to source IDs. The engine checks current discovery, metadata and full-text permissions before and after reads. A configuration check can run offline. |
| Discovery | The engine expected individual article URLs. | The Bangladesh profile reads same-host news sitemaps, RSS, Atom and headline links, then extracts JSON-LD and visible article text. The daily run tries up to three links per eligible entry. |
| Network handling | The prototype lacked the current per-host limits and reporting. | HTTPS, public-address checks, a fixed user agent, response limits, robots rules, pacing, bounded workers and explicit failure codes. Only a canonical slash change can redirect a request. Access denials stop further attempts on that origin during the run. |
| Duplicate detection | Sampling the ends of text could hide changes in the middle. Removing punctuation and marks could collapse different numbers and Bangla spellings. | SHA-256 covers full normalized text. The engine retains punctuation, digits and vowel signs. Each duplicate keeps its own attribution and permission ID. |
| Review scoring | Repetition could inflate scores and recency was unconditional. A high score could trigger automatic approval. | Distinct topics, vocabulary, length, formatting, rank and dated recency determine a 0–100 score. Missing and future dates get no recency points. A score of 40 queues review. No score approves an article. |
| Summaries | No live mobile briefing in this engine. | Selects full statements from published text. Matches Bangla to the English lead using figures and position. A regression test covers a river story where one statement gives a distance and another gives a duration. |
| Cross-source checks | Duplicate text could be mistaken for separate evidence. | Groups language hosts, skips exact copies and checks substantial shared wording before comparing numbers and negation. Stores source links and labels single source, unconfirmed, overlap or conflict. It can miss paraphrases or shared wire copy. |
| Exam practice | Prototype screens showed sample material. | Numeric questions need a shared figure in both languages, including Bangla classifiers such as ৩৪টি. A detected conflict suppresses that story’s numeric exercise. Vocabulary questions use four distinct meanings and contextual explanations. |
| Learning | No daily Android extraction from the published glossary. | Deduplicates vocabulary, phrases and revision cards. Matches whole words in current summaries against up to 14 earlier editions for up to six more contextual cards. |
| Delivery | Android used local sample data. | A scheduled workflow checks the approved pair and index, builds the mobile JSON, verifies its digest and updates only the delivery branch. The app validates and stores the latest good copy. Other prototype screens can still show labelled samples. |
| Verification | Package and live reader integration were incomplete. | Bundled schema files, regression tests, installed-package checks, daily collection counts, emulator tests and a signed Android APK. |

## Code and operations

- [Engine Peak](docs/ENGINE_PEAK.md) explains the new input contract, scoring, migration and rollback. [Review candidate schema](contracts/v1/review-candidate.schema.json) defines the queue. The collector exports hashes and provenance without article text.
- [Bangladesh profile](docs/BANGLADESH.md) documents the [roster](publishers/bangladesh.json) and [host bindings](publishers/collection-policy.json). The profile records the operator’s confirmation of collection rights. It carries no independent licence verification and grants no new publication, image, excerpt or translation rights. A neutral rank of 0.5 avoids invented trust ratings.
- [Daily builder](src/nirjas_engine/daily.py) and [workflow](.github/workflows/daily.yml) request runs at **08:37 and 11:37 Dhaka time**. GitHub can delay a scheduled start. The second run can pick up a late edition. If neither finds today’s complete published pair, readers keep the last good date. Use manual dispatch after the upstream edition is ready.
- [Android reader](https://github.com/Amiroudro/nirjas-app/tree/76dc3fc1810d4f6fabd914b83a7eee62a0082e01/app/src/main/java/com/nirjas/app) refreshes on entry, on demand and on resume after 15 minutes. It checks the HTTPS response, byte limit, SHA-256, schema, options and dates before an atomic cache replacement. The digest detects corruption. Trust in the origin depends on GitHub HTTPS and repository integrity.
- The app can fall back to its packaged December 18 edition with 36 questions before the first successful refresh. The final alignment change ships over the feed. The app does not need a reinstall for a daily data update.
- No data was written to the legacy application or the published editions archive. The daily job cannot sign a release. No Play Store rollout or physical-device test took place.

## Signed APK

[Download the signed ZIP](https://github.com/Amiroudro/nirjas-app/actions/runs/50340367678/artifacts/17246681519) · [Signing job](https://github.com/Amiroudro/nirjas-app/actions/runs/50340367678) · [Tested app source](https://github.com/Amiroudro/nirjas-app/tree/76dc3fc1810d4f6fabd914b83a7eee62a0082e01)

Sign in to GitHub, download and extract the ZIP. GitHub lists expiry on 17 January 2027. The repository's manual Direct APK Release workflow can create another signed build. The one-time run used an owner-triggered workflow pinned to the tested commit. The default branch retains the manual signing trigger. GitHub Actions ran the unit tests, built the release, verified the APK v2 signature with apksigner and checked the file checksum.

| Item | Value |
| --- | --- |
| Android | com.nirjas.app · version 0.2.0 · code 2 · minimum API 26 |
| APK SHA-256 after extraction | `42647504e558663ae7a8af6923a5a803e1e8cfd31e2db445fc0a1b60573f9c24` |
| Signing certificate SHA-256 | `f76d55f5ad92aff42ab93396dfb9406c34bdd476ff40abab0f6db5ab5a0ddeef` |

## Verification and unresolved dependencies

- [Engine validation on main](https://github.com/Amiroudro/nirjas-engine/actions/runs/50341497754) passed 131 tests. Two PostgreSQL test modules were skipped because the optional adapter and migration runner are absent. The mobile delivery service does not use them.

- [Android CI](https://github.com/Amiroudro/nirjas-app/actions/runs/50338572122) passed the JVM checks and all 47 API 28 emulator tests, including the daily reader. KVM acceleration resolved the earlier emulator crash. Device-specific rendering and accessibility remain unverified.
- [Signed APK installation and live reader check](https://github.com/Amiroudro/nirjas-app/actions/runs/50342007180) downloaded the exact release ZIP, checked the APK digest and installed it on a fresh API 28 emulator. It completed Bangla onboarding and displayed **15 সংবাদ · 41 শব্দ ও বাক্যাংশ · 37 প্রশ্ন**. The APK has 36 questions bundled, so the observed 37 confirm the device fetched the updated edition. It switched to English, verified the reader was online and opened the quiz.
- A five-day replay of December 14–18 checked four distinct choices and reconstructed each numeric answer in both languages. The local replay used a smaller glossary history than the live runner. The live counts below come from the deployed JSON.
- The [archive's separate validator](https://github.com/Amiroudro/nirjas-editions/actions/runs/50335793581) reported repeated headwords across dates, incomplete vocabulary counts on some dates and missing fields, including four grammar or collocation fields on December 18. The mobile reader uses definitions and examples and does not require those grammar fields. Its success does not clear the archive warnings. Historical published data and quality rules were left intact.

## Publisher-by-publisher results

The 55 original domain records map to 53 entries. Dainik Azadi and The Sangbad each had a duplicate domain. Both Prothom Alo language editions remain separate roster entries, but cannot corroborate each other. One obsolete address is disabled. A successful entry means at least one article parsed. An error beside a successful entry refers to another attempted article.

[First check](https://github.com/Amiroudro/nirjas-engine/actions/runs/50332201862) found 30 articles from 17 entries. A [second check](https://github.com/Amiroudro/nirjas-engine/actions/runs/50332781346) found 40 from 20. The [earlier December 18 mobile snapshot](https://github.com/Amiroudro/nirjas-engine/actions/runs/50336130647) used 66 from 23. These runs used different link budgets and changing newspaper homepages.

The last pass checked [response formats](https://github.com/Amiroudro/nirjas-engine/actions/runs/50340590190) and [discovery paths](https://github.com/Amiroudro/nirjas-engine/actions/runs/50341143371). It filtered video-only teasers, recognized additional article containers and image links, updated Dinkal Digital’s host and selected more specific section routes. The Naya Diganta check observed a certificate verification failure. The collector keeps TLS verification enabled.

**26 collected · 20 HTTP 403 · 6 other failures · 1 disabled**

The final pass recovered The Daily Star (2 articles), Dinkal Digital (3) and Bangladesh Post (3). These eight articles account for the increase from 66 to 74. The six remaining technical failures were Naya Diganta (network or TLS), Jaijaidin (redirect), The Asian Age (invalid robots response), Amader Shomoy (no qualifying story links), and Bonik Barta and Barta24 (no usable article body). They remain configured for future attempts.

| Newspaper or edition | Configured host | Articles | Result or error codes |
| --- | --- | ---: | --- |
| The Daily Star | `www.thedailystar.net` | 2 | Collected · http_404 |
| The Business Standard | `www.tbsnews.net` | 3 | Collected |
| Dhaka Tribune | `www.dhakatribune.com` | 0 | Failed · http_403 |
| The Financial Express | `thefinancialexpress.com.bd` | 3 | Collected |
| Prothom Alo English | `en.prothomalo.com` | 3 | Collected |
| Prothom Alo Bangla | `www.prothomalo.com` | 3 | Collected |
| Jugantor | `www.jugantor.com` | 0 | Failed · http_403, blocked_origin |
| Bangladesh Sangbad Sangstha (BSS) | `www.bssnews.net` | 0 | Failed · http_403 |
| Bangladesh Pratidin | `www.bd-pratidin.com` | 0 | Failed · http_403 |
| Kaler Kantho | `www.kalerkantho.com` | 0 | Failed · http_403 |
| Ittefaq | `www.ittefaq.com.bd` | 0 | Failed · http_403 |
| Samakal | `samakal.com` | 0 | Failed · http_403 |
| Janakantha | `www.dailyjanakantha.com` | 0 | Failed · http_403 |
| Manabzamin | `www.mzamin.com` | 3 | Collected |
| Naya Diganta | `www.dailynayadiganta.com` | 0 | Failed · network_error |
| Inqilab | `dailyinqilab.com` | 0 | Failed · http_403 |
| Bonik Barta | `www.bonikbarta.com` | 0 | Failed · no_article_body |
| Desh Rupantor | `www.deshrupantor.com` | 0 | Failed · http_403 |
| Ajker Patrika | `www.ajkerpatrika.com` | 3 | Collected |
| Kalbela | `www.kalbela.com` | 0 | Failed · http_403 |
| Jaijaidin | `www.jaijaidinbd.com` | 0 | Failed · http_301 |
| Sangram | `dailysangram.com` | 3 | Collected |
| Amar Desh | `www.dailyamardesh.com` | 3 | Collected |
| Amar Sangbad | `www.amarsangbad.com` | 3 | Collected |
| Dinkal Digital | `www.dinkaldigital.com` | 3 | Collected |
| Share Biz | `www.sharebiz.net` | 3 | Collected |
| The Business Post | Retired | 0 | Disabled · non_news_destination |
| Daily Sun | `www.daily-sun.com` | 0 | Failed · http_403 |
| The Daily Observer | `www.observerbd.com` | 0 | Failed · http_403 |
| Bangladesh Post | `www.bangladeshpost.net` | 3 | Collected |
| The Bangladesh Today | `thebangladeshtoday.com` | 2 | Collected · http_301 |
| The Asian Age | `dailyasianage.com` | 0 | Failed · invalid_robots |
| bdnews24.com | `bdnews24.com` | 3 | Collected |
| Banglanews24 | `www.banglanews24.com` | 0 | Failed · http_403 |
| Jago News 24 | `www.jagonews24.com` | 0 | Failed · http_403 |
| Bangla Tribune | `www.banglatribune.com` | 0 | Failed · http_403 |
| Dhaka Post | `www.dhakapost.com` | 3 | Collected |
| Risingbd | `www.risingbd.com` | 0 | Failed · http_403 |
| Barta24 | `barta24.com` | 0 | Failed · no_article_body |
| Sarabangla | `sarabangla.net` | 3 | Collected |
| NewsBangla24 | `www.newsbangla24.com` | 3 | Collected |
| Daily Bangladesh | `www.daily-bangladesh.com` | 3 | Collected |
| Dainik Purbokone | `dainikpurbokone.net` | 3 | Collected |
| Karatoa | `www.karatoa.com.bd` | 0 | Failed · http_403 |
| United News of Bangladesh (UNB) | `unb.com.bd` | 3 | Collected |
| Dainik Bangla | `www.dainikbangla.com.bd` | 3 | Collected |
| The Sangbad | `sangbad.net` | 1 | Collected · no_article_body |
| Shomoyer Alo | `www.shomoyeralo.com` | 0 | Failed · http_403 |
| Alokito Bangladesh | `www.alokitobangladesh.com` | 3 | Collected |
| Amader Shomoy | `www.dainikamadershomoy.com` | 0 | Failed · no_story_links |
| New Age | `www.newagebd.net` | 0 | Failed · http_403 |
| Dainik Azadi | `dainikazadi.net` | 3 | Collected |
| Sonali Sangbad | `sonalisangbad.com` | 3 | Collected |

## How to operate and recover

1. Review the daily job summary for story, question and comparison counts. The project job log shows the status codes per source. A green delivery job can have partial publisher coverage.
2. For HTTP 403, obtain an approved feed or allowlisting from the publisher. A private publisher-supplied JSON import is available through the [partner directory option](docs/DAILY.md). No credentials or publisher files are included. Avoid reactivating The Business Post until its publisher confirms a current news endpoint.
3. For a changed host, verify the publisher destination and update the roster and host binding together. Check robots, TLS and content format before running the owner-only publisher check. Never interpret HTTP 200 alone as article collection.
4. For a bad edition, pause Daily Android edition, correct the approved inputs and run again for the same date. The delivery job rejects a date rollback. The Android reader retains a validated copy when an update fails.

See [local verification and replay](docs/DAILY.md) for the commands. Original engine baseline [47cc83a](https://github.com/Amiroudro/nirjas-engine/tree/47cc83a96350a5d7ca6194680cdeb71a5458de2c) and Android baseline [61c8a47](https://github.com/Amiroudro/nirjas-app/tree/61c8a4706930f38e87ff8c79876f4b4576bfe686) remain in Git history.
