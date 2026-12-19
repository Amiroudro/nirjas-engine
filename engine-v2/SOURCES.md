# Nirjas Engine v2 — Source Registry

**Maintained registry, not a one-time list.** Last verified: **2026-12-09**;
re-probed **2026-12-09** (Phase 3a probe — see "Probe 2026-12-09" below)
and Level 2 wired the same day (see "What changed 2026-12-09").
(probe with the engine's own fetcher; see `tools/check_routes.py` for
the weekly health check). "Fresh" = newest item within 2 days of the
probe. Level 1 = GPT's 50-source directory core (15 papers), adopted
2026-11-15 at Rudro's ask.

**How a paper is reached, in order:** RSS → news sitemap → plain
sitemap → section-page links → Bing News RSS `site:` query (the
discovery layer — how the engine actually reaches papers whose
direct routes are dead). **Google News RSS is OUT** (robots.txt
disallows `/rss/search`); the v2 collector never fetches it.
**Bing News RSS is the discovery layer** and is always kept.

**Status words:** `live` = a route returns fresh items; `stale` =
returns items but the newest is older than 2 days; `blocked` =
403 / 404 / connection closed / challenge page / SPA shell.
A blocked route stays blocked in this file — never silently retried,
never invented. When a route's status changes, update this file and
`tools/check_routes.py` together.

## Separate rights gate — do not confuse route health with permission

The route statuses below describe technical reachability only. They do
**not** authorize automated collection, page inspection or article-body
processing. The rights registry (`engine-v2/rights_registry.py` +
`engine-v2/rights_registry.json`, skeleton added 2026-12-19) holds
46 host records from the wired routes, **0 approved** — every record
says `no_permission_on_record` with every operation `not_approved`,
because no publisher licence or permission is on record. These
records are explicitly not licences; an approved record must name
the actual licence/agreement. Bing News discovery is likewise not
a licence to process the publishers' content it finds. New
collecting routes land in `engine-v2/routes_registry.json`
(enabled=false first, weekly-check proof, then deliberate
enablement with provenance) — legitimate routes only, no
bot-protection bypass. Route probe 2026-12-19 (55 publishers,
46 collecting): 12 registry routes enabled with provenance
(Amar Sangbad, Dinkal Digital, Dainik Bangla, The Sangbad,
Sarabangla + NewsBangla24 upgrades, Dainik Purbokone WP REST,
Daily Star + TBS googlenews.xml fuller routes, Risingbd +
Alokito Bangladesh + Bonik Barta-English via Bing), 4 staged
enabled=false (Manabzamin, Sangram, Amader Shomoy, Barta24 —
slug/ID-only or headline-only). Blocked with no legitimate
route: Pratidin, Kaler Kantho, Jaijaidin, Banglanews24,
Karatoa. Evidence: `~/workspace/publisher-routes-2026-12-19/`.

Note (2026-11-18): the working engine-v2 in this repo does **not**
currently enforce the rights registry at collection time — the registry
is policy, not an operating control (see `phase0-audit-system-b.md`).
Do not report any publisher as an active v2 content source until its
permission evidence and enablement are recorded in the rights registry,
and do not claim the collector enforces it until the wiring exists.

## Level 1 — core daily monitoring (wired)

| Paper | Method (wired) | Freshness evidence (2026-11-15 probe) | Status |
|---|---|---|---|
| Prothom Alo Bangla | RSS `/feed` + news sitemap `/news_sitemap.xml` | feed 55 items; sitemap 470 items, latest 17:30 UTC | live |
| Prothom Alo English | RSS `/feed` + news sitemap + Bing `site:en.prothomalo.com` | feed fresh; sitemap ~80 items/48 h | live |
| Jugantor | news sitemap | ~500 items/48 h | live |
| Ittefaq | Bing `site:ittefaq.com.bd` (direct 403) | 12 items, latest 08:40 UTC | live via Bing |
| The Daily Star | sitemap child `sitemaps/2026/sitemap-2026-1.xml` + section pages (fallback) + Bing `site:thedailystar.net` | sitemap flaky (truncated reads lose the tail); sections cover the gap | live |
| Dhaka Tribune | Bing `site:dhakatribune.com` (direct 403/404 everywhere) | Bing fresh | live via Bing |
| New Age | Bing `site:newagebd.net` (direct 403) | 12 items, latest 08:32 UTC | live via Bing |
| The Financial Express | Bing `site:thefinancialexpress.com.bd` (sitemap IncompleteRead) | Bing fresh | live via Bing |
| The Business Standard | sitemap index → fresh children + Bing `site:tbsnews.net` | children fresh | live |
| bdnews24 | news sitemap `/news_sitemap.xml` + Bing `site:bdnews24.com` | sitemap 124 items, latest 17:09 UTC; Bing 11 items, fresh | live |
| Bangla Tribune | Bing `site:banglatribune.com` (direct 403/404/closed) | 12 items, latest 09:05 UTC | live via Bing |
| Jago News 24 | Bing `site:jagonews24.com` (direct 403) | 6 items, latest 09:05 UTC | live via Bing |

## Level 2 — wired 2026-12-09 (enrichment)

Probe-verified 2026-12-09 (bodies + robots checked for the direct
routes; Bing freshness checked for the site: routes). Wired in
`step1_collect.py` the same day; routes in `tools/check_routes.py`.

| Paper | Method (wired) | Freshness evidence (2026-12-09 probe) | Status |
|---|---|---|---|
| Daily Bangladesh | news sitemap `/news-sitemap.xml` | 100 items, latest 21:51 UTC; bodies fetch, robots allows | live |
| Ajker Patrika | news sitemap `/news-sitemap.xml` (+ RSS `/feed`, 20 items) | 801 items, latest 23:21 +06 | live |
| Amar Desh | news sitemap `/news-sitemap.xml` (+ RSS `/feed`, 20 items) | 535 items, latest 23:10 +06 | live |
| The Bangladesh Today | RSS `/feed` | 10 items, latest 16:13 UTC | live |
| Daily Azadi | RSS `/feed` | 10 items, latest 16:53 UTC | live |
| Sonali Sangbad | RSS `/feed` | 10 items, latest 17:10 UTC | live |
| Dhaka Post | Bing `site:dhakapost.com` | 13 items, fresh | live via Bing |
| Daily Sun | Bing `site:daily-sun.com` | 13 items, fresh | live via Bing |
| RTV Online | Bing `site:rtvonline.com` | 13 items, fresh | live via Bing |
| Sarabangla | Bing `site:sarabangla.net` | 13 items, fresh | live via Bing |
| NewsBangla24 | Bing `site:newsbangla24.com` | 13 items, fresh | live via Bing |
| Bangladesh Post | Bing `site:bangladeshpost.net` | 13 items, fresh | live via Bing |
| The Asian Age | Bing `site:dailyasianage.com` | 13 items, fresh | live via Bing |
| Naya Diganta | Bing `site:dailynayadiganta.com` | 13 items, fresh | live via Bing |
| Inqilab | Bing `site:dailyinqilab.com` | 13 items, fresh | live via Bing |
| Desh Rupantor | Bing `site:deshrupantor.com` | 13 items, fresh | live via Bing |
| Kalbela | Bing `site:kalbela.com` | 13 items, fresh | live via Bing |
| Shomoyer Alo | Bing `site:shomoyeralo.com` | 13 items, fresh | live via Bing |
| The Daily Observer | Bing `site:observerbd.com` | 13 items, fresh | live via Bing |
| Ittefaq English | Bing `site:en.ittefaq.com.bd` (separate English edition; `ittefaq.com.bd` already wired) | 13 items, fresh | live via Bing |

NOT wired from the same probe (checks pending — do not wire until
done): Channel 24 (Bing borderline — latest 7 Dec, re-probe first);
Amar Sangbad (news sitemap fresh but no article-body / robots check
done); Amader Shomoy (plain sitemap fresh, no body check); Manab
Zamin (post-sitemap 5,004 items but needs a real article-body check;
never wire its `/news-sitemap.xml` — it leaks PHP source); Daily
Sangram and Barta24 (robots.txt checks pending).

## Level 1 — blocked from this VM (recorded, not wired)

| Paper | What was tried (2026-11-15) | Exact failure |
|---|---|---|
| Bangladesh Pratidin | RSS, /feed, /sitemap.xml, /news_sitemap.xml, /news-sitemap.xml; Bing `site:bd-pratidin.com` | HTTP 403 on every direct route; Bing returns 0 items |
| Kaler Kantho | RSS, /sitemap.xml; Bing `site:kalerkantho.com` | HTTP 403 direct; Bing items exist but latest is 31 Jul 2026 (stale) |
| Samakal | sitemap index + daily children | Index loads (2,513 daily children) but every daily child is HTTP 403 — Cloudflare "Just a moment..." challenge page (verified with curl as well as urllib) |
| Bonik Barta | /rss, /rss.xml, /sitemap.xml, /news_sitemap.xml, /sitemap_index.xml; Bing `site:bonikbarta.net` | HTTP 200 on every path but all return the same 61 KB SPA shell — no feed endpoints at conventional paths; Bing latest is 10 Sep 2024 (stale) |

## Agencies — verification-only (not news sources for the page)

| Agency | Method | Evidence |
|---|---|---|
| BSS | Bing `site:bssnews.net` (direct 403) | 11 items, latest 00:55 UTC, fresh. Tier 0 in main-picking (official source first). |
| UNB | Bing `site:unb.com.bd` (direct 404 on /rss, /feed, /sitemap.xml) | 12 items, latest 08:36 UTC, fresh. |

## Level 2 — extended coverage (remaining targets, NOT wired)

Wire only after a Level 1 gap is proven on a real dry-run. The cheap
first test for any of these is a Bing `site:` query; a direct route
needs the same RSS → sitemap → section probe as Level 1.
(Wired 2026-12-09 and removed from this list: আজকের পত্রিকা, আমার
দেশ, নয়া দিগন্ত, ইনকিলাব, দেশ রূপান্তর, কালবেলা, সময়ের আলো, Daily
Sun, The Daily Observer, Bangladesh Post, The Bangladesh Today, The
Asian Age, Dhaka Post, Sarabangla, NewsBangla24, Daily Bangladesh,
দৈনিক আজাদী, সোনালী সংবাদ.)

Bangla national: আমাদের সময়, জনকণ্ঠ, মানবজমিন, যায়যায়দিন,
দৈনিক বাংলা, দৈনিক সংবাদ, দৈনিক সংগ্রাম,
আলোকিত বাংলাদেশ, আমার সংবাদ, দৈনিক দিনকাল.
English: The Business Post.
Digital-first: Banglanews24, Risingbd, Barta24.

## Level 3 — regional and specialist (targets, NOT wired)

Regional: দৈনিক পূর্বকোণ (Chattogram),
দৈনিক করতোয়া (Bogura/north). (দৈনিক আজাদী and সোনালী সংবাদ were
wired 2026-12-09 — see Level 2 wired above.)
Specialist: শেয়ার বিজ (financial). Purpose: local developments,
agriculture, banking, industry, infrastructure, regional
administration — only when a Level 1/2 gap is proven.

## What changed 2026-11-15 (this wiring)

- **Wired direct:** Prothom Alo Bangla news sitemap (470 items),
  bdnews24 news sitemap (124 items).
- **Wired Bing:** Ittefaq, Bangla Tribune, Jago News 24, bdnews24,
  UNB, BSS, New Age (all fresh on the probe).
- **Recorded blocked:** Bangladesh Pratidin, Kaler Kantho, Samakal,
  Bonik Barta (see table above).
- The engine already read the English five + Prothom Alo Bangla
  + Jugantor; the Bangla gap is now narrowed to Pratidin,
  Kaler Kantho, Samakal and Bonik Barta — all four blocked from
  this VM, none reachable even via Bing with fresh items.

## What changed 2026-12-09 (this wiring)

- **Wired direct:** Daily Bangladesh, Ajker Patrika, Amar Desh news
  sitemaps; The Bangladesh Today, Daily Azadi, Sonali Sangbad RSS
  feeds (all probe-verified 2026-12-09).
- **Wired Bing:** Dhaka Post, Daily Sun, RTV Online, Sarabangla,
  NewsBangla24, Bangladesh Post, The Asian Age, Naya Diganta,
  Inqilab, Desh Rupantor, Kalbela, Shomoyer Alo, The Daily Observer,
  Ittefaq English (all fresh on the probe).
- **Deliberately NOT wired:** Channel 24 (Bing borderline, re-probe
  first); Amar Sangbad, Amader Shomoy, Manab Zamin, Daily Sangram,
  Barta24 (body / robots checks pending — see Level 2 wired section).
- Rights/permission for every new publisher is a separate decision
  (registry: 0 enabled) — this wiring does not settle it.

## Probe 2026-12-09 (Phase 3a probe; wiring followed the same day —
see "What changed 2026-12-09" above)

Browser-UA probe from this VM, 9 Dec 2026 ~23:00 +06. "Fresh" = newest
item within 2 days, same rule as above.

- **Blocked four — still blocked, no change:** Bangladesh Pratidin (403
  Cloudflare on every direct route; Bing site: latest 7 Sep 2010);
  Kaler Kantho (403 Cloudflare everywhere; Bing latest 31 Jul 2026);
  Samakal (sitemap index loads, 2,537 children, but daily children
  2026-12-08 and 2026-12-09 both 403; Bing latest 2 Dec 2026, stale);
  Bonik Barta (HTTP 200 on every path but same 61 KB SPA shell; Bing
  latest 10 Sep 2024).
- **Jugantor — sitemap still live, bodies still dead:** news sitemap
  returns a truncated read (IncompleteRead, 211,812 bytes) but the
  partial holds 388 items, latest 9 Dec 2026 23:04 +06 — fresh. Article
  bodies still unfetchable (connection closed / 403 on two sampled
  article URLs), confirming the 0/407 note in step1_collect.py.
- **BSS / UNB — direct still dead, Bing still fresh:** BSS 403
  Cloudflare on all direct routes; Bing 12 items, latest 9 Dec 00:50
  UTC. UNB homepage 200 but /rss, /feed, /sitemap.xml all 404; Bing
  10 items, latest 9 Dec 07:50 UTC. Both stay verification-only via Bing.
- **New fetchable direct routes found (11):** Daily Bangladesh
  (/feed RSS 10 items + /news-sitemap.xml 100 items, latest 21:51 UTC,
  bodies fetch, robots allows); The Bangladesh Today (/feed 10 items,
  latest 16:13 UTC); Ajker Patrika (/feed 20 items + /news-sitemap.xml
  801 items, latest 23:21 +06); Amar Desh (/feed 20 items +
  /news-sitemap.xml 535 items, latest 23:10 +06); Daily Azadi
  (/feed + /rss 10 items, latest 16:53 UTC); Sonali Sangbad (/feed +
  /rss 10 items, latest 17:10 UTC); Amader Shomoy (plain sitemap 302
  items, latest 23:13 +06, no RSS); Manab Zamin (post-sitemap.xml
  5,004 items, lastmod 2026-12-09, date-only; its /news-sitemap.xml
  leaks raw PHP source — dead); Daily Sangram (daily child
  /sitemap/2026-12-09.xml, 67 items, latest 14:59 UTC); Amar Sangbad
  (news-sitemap.xml child, 50 items, latest 16:02 +06); Barta24
  (daily child bangla-sitemap/sitemap-daily-2026-12-09.xml, 215 items,
  latest 16:47 UTC).
- **New fetchable via Bing site: (15):** Dhaka Post, Daily Sun,
  Channel 24 (borderline — latest 7 Dec), RTV Online, Sarabangla,
  NewsBangla24, Bangladesh Post, The Asian Age, Naya Diganta,
  Inqilab, Desh Rupantor, Kalbela, Shomoyer Alo, The Daily Observer,
  Ittefaq English (en.ittefaq.com.bd) — each 13 fresh items. Jago
  News 24 via Bing re-confirmed fresh (already wired).
- **Still dead (direct + Bing stale/empty):** TBS Bangla (a
  tbsnews.net section/tag, not a separate site; bangla.tbsnews.net
  closes the connection; Bing 1 item, no date), The Business Post,
  Somoy TV, Jaijaidin, Dainik Dinkal, Daily Purbokone, Daily Karatoa,
  Risingbd (Bing 0 items), Banglanews24 (Bing latest 1 Dec), Barta24
  via Bing (latest 11 Nov — direct daily sitemap works instead),
  Janakantha (Bing latest 29 Nov), Dainik Bangla (Bing latest 21 Jul),
  Daily Sangbad (empty feed, Bing 1 item), Alokito Bangladesh
  (sitemap 1,066 URLs but no dates at all; Bing latest 1 Sep),
  Share Biz (Bing latest 6 Dec). Full per-route table in
  `~/workspace/goals/sarangsho-plus-engine-and-reader/files/engine-enrichment-source-probes-2026-12-09.md`.

## Weekly health check

Run `python3 tools/check_routes.py` (stdlib only). It checks every
route in this registry (HTTP + freshness) and prints a per-source
alive/stale/blocked table with a summary line. Exit 1 if a route
that was live is now dead (a regression); a blocked route that
starts working prints `NEW — now works, consider wiring` (exit 0).
Update this file whenever the check reports a change.
