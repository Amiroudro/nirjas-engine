# Publisher route engineering — Nirjas (2026-12-19)

Live probe 00:44–01:15 Asia/Dhaka from this sandbox, honest UA
`Nirjas-Collector/2.0 (+https://github.com/Amiroudro/nirjas-editions; …)`,
robots.txt fetched/parsed first per host, crawl-delay honoured,
serial per host, stop-origin on first 403, 10s timeout, size-capped
reads with partial-read salvage, max 1 article-body sample per
publisher. No UA spoofing, CAPTCHA solving, proxy or header tricks.
Routes tried, in order: robots-declared sitemaps → /feed →
/news_sitemap.xml → /news-sitemap.xml → /sitemap.xml → /rss.xml →
/rss → WordPress REST public API → homepage feed-link discovery →
Bing News RSS `site:` aggregator (bing.com robots allows /news/search).
Machine-readable evidence: `routes.json` (per-publisher attempts,
robots summary, sample titles, body evidence). Raw probe files and
scripts kept alongside (`probe.py`, `probe2.py`, `build_outputs.py`,
`raw-probe*.json`).

## Headline counts

Merged roster = Astra 53 + our 2 wired extras (RTV Online, Ittefaq
English) = **55 publishers**. Overlap: 34 of our wired publishers are
in Astra's 53; all other Astra entries were not wired in ours.

| | Before | After this pass (live-tested) |
|---|---|---|
| Astra Actions run | 26/53 collected, 20×403, 6 other, 1 disabled | — |
| Our engine wired | 34/55 publishers (12 direct, 22 Bing-only) | **46/55 collecting** |
| Direct route fresh ≤48h | 12 | **23** |
| Bing-aggregator only, fresh | 22 | 23 |
| Stale (route exists, >48h) | — | 3 (Samakal, Janakantha, Share Biz) |
| Blocked honestly | 4 recorded (Pratidin, Kaler Kantho, Samakal, Bonik Barta) | 5 (Pratidin, Kaler Kantho, Jaijaidin, Banglanews24, Karatoa) |
| Dead | — | 1 (The Business Post, parked domain) |

**12 publishers newly collecting** that were not wired before:
Manabzamin, Sangram, Amar Sangbad, Dinkal Digital, Barta24,
Dainik Purbokone, Dainik Bangla, The Sangbad, Amader Shomoy (all
direct), Risingbd, Alokito Bangladesh, Bonik Barta-English (Bing).
**2 upgrades** Bing-only → direct: Sarabangla, NewsBangla24.
**2 fuller direct routes** for already-direct papers: Daily Star and
TBS via robots-declared `googlenews.xml` news sitemaps.

Note on "before": our 34 wired were re-verified in this pass — every
one still collects (direct or Bing). No wired route was found dead,
but Daily Star/bdnews24 direct routes only work with partial-read
salvage (below).

## Publisher-by-publisher (55 merged)

`wired` = our engine before this pass. Age = hours since latest item
at probe. /day = items dated in last 24h in the route window
(lower bound where the feed caps). Body = 1 sampled article fetched
with usable text.

| Publisher | wired | status | route | items | age h | /day | body |
|---|---|---|---|---|---|---|---|
| The Daily Star | direct+bing | collecting-direct | news-sitemap | 134 | 0.1 | 113 | partial |
| The Business Standard | direct+bing | collecting-direct | news-sitemap | 284 | 0.5 | 114 | True |
| Dhaka Tribune | bing | collecting-bing | bing-rss | 12 | 16.5 | 12 | False |
| The Financial Express | bing | collecting-bing | bing-rss | 12 | 16.8 | 12 | True |
| Prothom Alo English | direct+bing | collecting-direct | rss | 3 | 1.8 | >=3 (feed capped at 3) | True |
| Prothom Alo Bangla | direct | collecting-direct | rss | 36 | 0.7 | 35 | True |
| Jugantor | direct | collecting-direct | news-sitemap | 378 | 0.5 | 259 | False |
| Bangladesh Sangbad Sangstha (BSS) | bing | collecting-bing | bing-rss | 12 | 8.0 | 10 | False |
| Bangladesh Pratidin | — | blocked | bing-rss | 12 | 7841.6 | 0 | False |
| Kaler Kantho | — | blocked | bing-rss | 12 | 3370.8 | 0 | False |
| Ittefaq | bing | collecting-bing | bing-rss | 12 | 12.7 | 7 | False |
| Samakal | — | stale | bing-rss | 12 | 105.4 | 0 | False |
| Janakantha | — | stale | bing-rss | 12 | 88.8 | 0 | False |
| Manabzamin | — | collecting-direct | sitemap | 3000 (capped read) | 0.8 | 93 | True |
| Naya Diganta | bing | collecting-bing | bing-rss | 12 | 8.5 | 12 | False |
| Inqilab | bing | collecting-bing | bing-rss | 12 | 9.8 | 12 | partial |
| Bonik Barta | — | collecting-bing | bing-rss | 12 | 27.0 | 0 in last 24h; ~12 per 1-2 days | True |
| Desh Rupantor | bing | collecting-bing | bing-rss | 12 | 8.9 | 12 | False |
| Ajker Patrika | direct | collecting-direct | news-sitemap | 639 | 1.5 | 220 | True |
| Kalbela | bing | collecting-bing | bing-rss | 12 | 8.9 | 12 | False |
| Jaijaidin | — | blocked | bing-rss | 0 | None | None | None |
| Sangram | — | collecting-direct | sitemap | 85 | 2.1 | 85 | True |
| Amar Desh | direct | collecting-direct | news-sitemap | 211 | 0.2 | 207 | True |
| Amar Sangbad | — | collecting-direct | news-sitemap | 50 | 6.2 | 50 (window cap) | True |
| Dinkal Digital | — | collecting-direct | news-sitemap | 100 | 2.0 | 20 | True |
| Share Biz | — | stale | bing-rss | 12 | 70.8 | 0 | True |
| The Business Post | — | dead | bing-rss | 0 | None | None | None |
| Daily Sun | bing | collecting-bing | bing-rss | 12 | 16.9 | 12 | False |
| The Daily Observer | bing | collecting-bing | bing-rss | 12 | 9.6 | 12 | False |
| Bangladesh Post | bing | collecting-bing | bing-rss | 12 | 9.4 | 12 | True |
| The Bangladesh Today | direct | collecting-direct | rss | 10 | 4.7 | 1 | True |
| bdnews24.com | direct+bing | collecting-direct | news-sitemap | 10 (partial salvage) | 0.6 | >=10 | True |
| Banglanews24 | — | blocked | bing-rss | 4 | 14542.1 | 0 | False |
| Jago News 24 | bing | collecting-bing | bing-rss | 12 | 18.7 | 3 | False |
| Bangla Tribune | bing | collecting-bing | bing-rss | 12 | 9.1 | 12 | False |
| Dhaka Post | bing | collecting-bing | bing-rss | 12 | 8.0 | 12 | False |
| Risingbd | — | collecting-bing | bing-rss | 12 | 8.6 | 12 | False |
| The Asian Age | bing | collecting-bing | bing-rss | 12 | 16.9 | 12 | False |
| Barta24 | — | collecting-direct | sitemap | 163 | 1.2 | 163 | False |
| Sarabangla | bing | collecting-direct | rss | 50 | 1.0 | 50 | True |
| NewsBangla24 | bing | collecting-direct | news-sitemap | 124 | 1.0 | 8 | None |
| Daily Bangladesh | direct | collecting-direct | news-sitemap | 100 | ~0 (dates run ~3.5h into future) | 87 | None |
| Dainik Purbokone | — | collecting-direct | wp-rest-api | 10 | 1.6 | >=10 (page cap; use per_page=50) | True |
| Karatoa | — | blocked | bing-rss | 0 | None | None | None |
| United News of Bangladesh (UNB) | bing | collecting-bing | bing-rss | 12 | 8.0 | 12 | True |
| Dainik Bangla | — | collecting-direct | news-sitemap | 125 | 0.9 | 8 | True |
| The Sangbad | — | collecting-direct | news-sitemap | 2360 (capped read) | 25.0 | daily batch; 0 in last 24h at 01:00 Dhaka | True |
| Shomoyer Alo | bing | collecting-bing | bing-rss | 12 | 16.9 | 12 | False |
| Alokito Bangladesh | — | collecting-bing | bing-rss | 12 | 11.6 | 3 | True |
| Amader Shomoy | — | collecting-direct | sitemap | 2962 | 0.9 | 69 | True |
| New Age | bing | collecting-bing | bing-rss | 12 | 10.5 | 2 | False |
| Dainik Azadi | direct | collecting-direct | rss | 10 | 0.6 | 10 | True |
| Sonali Sangbad | direct | collecting-direct | rss | 10 | 2.6 | >=10 | None |
| RTV Online | bing | collecting-bing | bing-rss | 12 | 11.3 | 9 | True |
| Ittefaq English | bing | collecting-bing | bing-rss | 12 | 12.8 | 7 | False |
Full route URLs, robots status, attempts and notes per publisher are
in `routes.json`. Daily-pattern routes (Sangram, Barta24) and the
monthly pattern (Amader Shomoy) are recorded with `{YYYY-MM-DD}` /
`{YYYY-MM}` placeholders — fetch today + yesterday (Dhaka), because
at 00:44 today's file held 2 items (Barta24) while yesterday's held
163.

## New / upgraded routes worth wiring (all live-tested above)

Direct, titles+dates, bodies fetch — wire first:
Amar Sangbad news-sitemap (50/day), Dinkal Digital news-sitemap
(20/day), Dainik Bangla news-sitemap (8/day), The Sangbad
post-sitemap (daily batch, latest 25h at 01:00), Dainik Purbokone
WP REST API (≥10/day, Chattogram regional), Sarabangla
`sitemap.rss` RSS (50/day), NewsBangla24 news-sitemap (8/day,
crawl-delay 10s, flaky first try), Daily Star `googlenews.xml`
(113/day, partial-salvage required), TBS `googlenews.xml` EN
(114/day) + `bangla/googlenews.xml` (60/day, crawl-delay 10s).

Direct, no titles (slug/ID only) — wire with headline-from-body or
slug handling: Manabzamin post-sitemap (93/day, newest in tail of a
size-capped file), Sangram daily sitemap (85/day), Amader Shomoy
monthly sitemap (69/day, ID URLs, huge embedded-JSON bodies),
Barta24 daily sitemap (163/day, body is JS shell — headline-only,
weakest of the set).

Bing aggregator additions (one query each, headline/link/date):
Risingbd (fresh now, was 0 items on 2026-12-09; body 403),
Alokito Bangladesh (fresh now, was stale; bodies fetch),
Bonik Barta `site:bonikbarta.com` (English edition, latest 27h;
the `.net` host tried before is stale since 2024).

## Honestly blocked / stale / dead (9) — evidence

- **Bangladesh Pratidin** — robots.txt 403, /feed 403, Bing latest
  ~327 days old. Blocks automation as policy.
- **Kaler Kantho** — robots declares sitemaps, sitemap.xml itself
  403 (stop-origin; other declared files not hammered), Bing latest
  ~140 days old, body 403.
- **Jaijaidin** — /feed 403, Bing 0 items.
- **Banglanews24** — declared sitemaps disconnect/403, body 403,
  Bing latest ~1.7 years old.
- **Karatoa** — robots disconnect, /feed 403, Bing 0 items.
- **Samakal** (stale) — robots/feed/body 403; Bing latest 105h,
  path-qualified query 58h. Aggregator lag, not daily-grade.
- **Janakantha** (stale) — robots/feed/body 403; Bing latest ~89h.
- **Share Biz** (stale) — no feed/sitemap endpoints; homepage and
  bodies are server-rendered, so homepage link-extraction is
  technically possible but fragile (no dates/titles contract) — not
  recommended; Bing latest 71h.
- **The Business Post** (dead) — domain redirects to its hosting
  provider; parked. Astra's disabled flag is correct.

Alternative coverage for the same beats is recorded per publisher in
`routes.json` (`alternative_coverage`): national Bangla coverage is
redundant across the 23 direct + 23 Bing routes; the real gaps left
are Pratidin/Kaler Kantho/Samakal print exclusives, Karatoa's
Bogura/north regional coverage, Share Biz market detail, and Bonik
Barta's Bangla edition (English now reachable via Bing). No other
legitimate public aggregator/wire route for these was found; BSS/UNB
agency copy is already collected via Bing.

## Candidate volume impact (estimate, not measured dedupe)

New direct routes gross ≈ **500 candidate items/day**
(Barta24 163 + Manabzamin 93 + Sangram 85 + Amader Shomoy 69 +
Amar Sangbad 50 + Dinkal 20 + Purbokone ≥10 + Dainik Bangla 8 +
Sangbad daily batch), plus ~27/day new Bing headlines, plus
upgrades (Sarabangla 50, Daily Star 113, TBS 114 fuller windows).
Most national events will duplicate the existing pool; the genuinely
new material is regional/print-exclusive (Purbokone, Sangbad,
Dinkal, Sangram) and depth on shared events. Reasonable planning
estimate: **15–40 new unique story candidates/day** after event
dedupe — enough selection depth to move from 15 toward 30–50
stories, provided body-fetchable routes are preferred (Barta24 and
the Bing-only additions are headline-only). This must be measured
with the engine's event fingerprint on a dry run before promising
edition size.

## Integration recommendations / risks for tomorrow 08:00

1. **Do not enable everything at once.** Stage behind the weekly
   route check: enable the 9 title+body direct routes first
   (failure-isolated, own timeout each), slug-only routes second,
   Bing additions any time (same mechanism as existing queries).
   Registry candidates land `enabled=false` — verified:
   `route_registry.normalise_candidates(routes.json)` yields 54/55
   records; Dainik Purbokone is skipped because registry KINDS has
   no `api` kind (add one, or map WP REST explicitly). Also note the
   normaliser collapses `news-sitemap` → `sitemap` (substring match
   order) — title parsing must key off the URL/body, not kind alone.
2. **Partial-read salvage is mandatory** for Daily Star
   googlenews.xml, bdnews24 news sitemap, Jugantor news sitemap and
   FE bodies: connections drop mid-body; salvaged partials yielded
   134/10/378 fresh items. A collector that discards IncompleteRead
   loses these routes entirely (one bdnews24 attempt salvaged 0B —
   retry once, then Bing fallback).
3. **Crawl-delay is real**: TBS 10s, NewsBangla24 10s, Bangladesh
   Post 30s (keep it Bing-only; do not direct-crawl). Honouring
   delays serially inside one host is fine; do not let one delayed
   host serialise the whole run — parallelise across hosts.
4. **Daily/monthly sitemap patterns**: Sangram/Barta24 fetch
   today+yesterday Dhaka; Amader Shomoy current month. Manabzamin
   and Sangbad files exceed size caps — newest-first (Sangbad) is
   safe head-only; Manabzamin newest are in the tail, so stream and
   date-filter rather than truncating the head.
5. **Date hygiene**: Daily Bangladesh dates run ~3.5h into the
   future (clamp); Purbokone /feed dates unparseable (use WP REST);
   several sitemaps have no titles (headline from slug/body only —
   never invent); Alokito sitemap is undated (tail = newest).
6. **Headline-only routes** (body 403/shell): Jugantor, Barta24,
   Risingbd, Asian Age, and most Bing-only papers. They can
   corroborate/seed candidates but cannot supply facts — keep them
   out of body-dependent steps, as now.
7. **UA change risk**: this probe used a fully honest UA (no
   Mozilla prefix) and 46/55 collected, so the honest UA is not
   what blocks the other 9 (403s also hit robots.txt itself).
   Switching the engine UA to the honest form is low-risk for the
   routes tested, but do it as its own change with the weekly check
   watching, not bundled with new-route enablement.
8. Rights/permission is unchanged by route health: routes.json
   records technical reachability only, same caveat as SOURCES.md.
