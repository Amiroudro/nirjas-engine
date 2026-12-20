# Primary sources — probe 2026-12-20 (P1 slice C)

Checked 2026-12-20 (Asia/Dhaka run date). One polite fetch per route, honest `Nirjas-Collector` UA via common.fetch, robots.txt checked first, crawl-delay honoured, no UA spoofing / CAPTCHA / proxy / bypass. **Not wired into live collection** — `collect_primary()` is disabled by default; coordinator decides.

Counts: {'dead': 4, 'stale': 2, 'live': 7, 'blocked': 2} of 15 routes. Stale = reachable but 0 items parsed, or newest visible date >180 days old. Listing routes parse anchor text; a missing visible date stays empty, never invented.

| Source | Route | Kind | Status | HTTP | Items | Newest | Robots | Evidence |
|---|---|---|---|---|---|---|---|---|
| Press Information Department (PID) | https://pid.gov.bd/ | listing | **dead** | None | 0 | None | fetch_failed_fail_open (delay 0.0s) | RemoteDisconnected: Remote end closed connection without response |
| Ministry of Finance | https://mof.gov.bd/ | listing | **stale** | 200 | 145 | 2024-12-09 | fetch_failed_fail_open (delay 0.0s) | জনাব মোঃ আব্দুর রাজ্জাক জাতীয় বেতনস্কেল, ২০২৬ এর ৯ম গ্রেডে (৯ম গ্রেড, ৪৪০০০-১০৫৯০০) উচ্চতর গ্রেড প্রদান সংক্রান্ত প্রজ্ঞ; হিসাব মহানিয়ন্ত্রক এর কার্যালয়ের রাজস |
| Ministry of Foreign Affairs | https://mofa.gov.bd/ | listing | **live** | 200 | 57 | None | fetch_failed_fail_open (delay 0.0s) | Foreign Minister of the Maldives meets with State Minister for Foreign Affairs Mr. Humaiun Kobir on the sidelines of the; Federal Minister of Pakistan meets wit |
| Bangladesh Bank (circulars) | https://www.bb.org.bd/en/index.php/mediaroom/circular | listing | **live** | 200 | 200 | 2026-12-01 | allowed (delay 0.0s) | Exchange Rates FX Reference Rate FX Auction Result ACU Payment Export Development Fund (EDF) FC Clearing Foreign Exchang; Call Money Contact --> G-Sec Investmen |
| Bangladesh Gazette (BG Press) | https://bgpress.gov.bd/ | listing | **dead** | None | 0 | None | fetch_failed_fail_open (delay 0.0s) | RemoteDisconnected: Remote end closed connection without response |
| Dept. of Printing & Publications (DPP) | https://dpp.gov.bd/ | listing | **stale** | 200 | 46 | 2023-10-23 | fetch_failed_fail_open (delay 0.0s) | "বর্তমান ওয়েবসাইটে প্রবেশ করতে ক্লিক করুন (Click to enter the current website)"; ইতঃপূর্বে বাস্তবায়িত উদ্ভাবনী ধারণা, সহজিকৃত ও ডিজিটাইজকৃত সেবার ডাটাবেজ; ত্রৈম |
| UN Digital Library | https://digitallibrary.un.org/search?ln=en&p=Bangladesh&f=&action_search=Search&rm=wrd&sf=year&so=d&rg=10&of=xm | listing | **blocked** | None | 0 | None | disallowed (delay 5.0s) | robots.txt disallows route |
| IMF (news RSS) | https://www.imf.org/en/News/RSS | rss | **blocked** | 403 | 0 | None | fetch_failed_fail_open (delay 0.0s) | HTTPError: HTTP Error 403: Forbidden |
| World Bank (documents API) | https://search.worldbank.org/api/v3/wds?format=json&qterm=Bangladesh&rows=10&os=0&fl=docdt,display_title,url&srt=docdt&order=desc | json-api | **live** | 200 | 10 | 2026-12-18 | fetch_failed_fail_open (delay 0.0s) | Disclosable Version of the ISR - BD Rural Water Sanitation and Hygiene for Human Capital Development  Project - P169342 ; Bangladesh - SOUTH ASIA- P508058- Bang |
| Asian Development Bank (Bangladesh news) | https://www.adb.org/countries/bangladesh | listing | **live** | 200 | 123 | None | allowed (delay 0.0s) | 10 Dec 2026 / Papers and Briefs How Does Gender Matter for Education Technology? Evidence from Randomized Access to Tech; Land Leasing: A Versatile Instrument t |
| WHO Bangladesh | https://www.who.int/bangladesh/news | listing | **live** | 200 | 33 | 2026-12-17 | allowed (delay 0.0s) | 4 November 2026 First on the scene: How community volunteers are helping crash victims on Bangladesh’s highways Khokon i; 24 August 2026 Breaking the silence: B |
| Supreme Court of Bangladesh | https://supremecourt.gov.bd/ | listing | **live** | 200 | 40 | None | allowed (delay 0.0s) | সুপ্রীম কোর্ট কর্মকর্তা-কর্মচারী কল্যাণ ট্রাস্ট; Computer Requisition from Subordinate Courts; Death Ref. Cause List (March/2022 Vacation) |
| Bangladesh Bureau of Statistics (BBS) | https://bbs.gov.bd/ | listing | **dead** | None | 0 | None | fetch_failed_fail_open (delay 0.0s) | RemoteDisconnected: Remote end closed connection without response |
| Dhaka Stock Exchange (DSE) | https://www.dsebd.org/ | listing | **live** | 200 | 200 | None | allowed (delay 0.0s) | BERGERPBL 1,517.60 ▲ + 2.10 + 0.14 % ·; EASTRNLUB 1,418.70 ▼ − 1.00 − 0.07 % ·; ACIFORMULA 134.00 ▼ − 1.30 − 0.96 % · |
| Chittagong Stock Exchange (CSE) | https://www.cse.com.bd/ | listing | **dead** | None | 0 | None | fetch_failed_fail_open (delay 0.0s) | RemoteDisconnected: Remote end closed connection without response |

## Content / taxonomy

- **Press Information Department (PID)** (https://pid.gov.bd): ministry press releases (BN/EN); taxonomy bangladesh/government, bangladesh/policy (provisional labels). Note: server closed connection (https+http) 2026-12-20; no bypass attempted.
- **Ministry of Finance** (https://mof.gov.bd): finance ministry press releases / notices; taxonomy bangladesh/economy, bangladesh/budget (provisional labels). Note: press_release listing path 404 on 2026-12-20; homepage listing used.
- **Ministry of Foreign Affairs** (https://mofa.gov.bd): foreign ministry press releases; taxonomy bangladesh/foreign-affairs, world/diplomacy (provisional labels). Note: press_release listing path 404 on 2026-12-20; homepage listing used.
- **Bangladesh Bank (circulars)** (https://www.bb.org.bd): central bank circulars / monetary policy; taxonomy bangladesh/banking, bangladesh/economy (provisional labels).
- **Bangladesh Gazette (BG Press)** (https://bgpress.gov.bd): gazette notifications (laws, SROs, appointments); taxonomy bangladesh/law, bangladesh/government (provisional labels). Note: server closed connection (https+http) 2026-12-20; no bypass attempted.
- **Dept. of Printing & Publications (DPP)** (https://dpp.gov.bd): gazette / government forms & publications; taxonomy bangladesh/law, bangladesh/government (provisional labels).
- **UN Digital Library** (https://digitallibrary.un.org): UN documents/resolutions mentioning Bangladesh; taxonomy world/un, bangladesh/foreign-affairs (provisional labels). Note: robots.txt disallows /search for our UA; route not fetched.
- **IMF (news RSS)** (https://www.imf.org): IMF news / country & Article IV releases; taxonomy world/economy, bangladesh/economy (provisional labels). Note: 403 to honest UA 2026-12-20; blocked honestly, no bypass.
- **World Bank (documents API)** (https://www.worldbank.org): World Bank documents/reports on Bangladesh; taxonomy world/economy, bangladesh/development (provisional labels).
- **Asian Development Bank (Bangladesh news)** (https://www.adb.org): ADB Bangladesh project/news releases; taxonomy world/economy, bangladesh/development (provisional labels). Note: /countries/bangladesh/news 404 on 2026-12-20; country page used.
- **WHO Bangladesh** (https://www.who.int): WHO country news / health releases; taxonomy bangladesh/health, world/health (provisional labels).
- **Supreme Court of Bangladesh** (https://supremecourt.gov.bd): cause lists / judgments / court notices; taxonomy bangladesh/law, bangladesh/judiciary (provisional labels).
- **Bangladesh Bureau of Statistics (BBS)** (https://bbs.gov.bd): official statistics releases (CPI, GDP, labour); taxonomy bangladesh/economy, bangladesh/statistics (provisional labels). Note: server closed connection (https+http) 2026-12-20; no bypass attempted.
- **Dhaka Stock Exchange (DSE)** (https://www.dsebd.org): exchange notices / market data; taxonomy bangladesh/markets, bangladesh/economy (provisional labels).
- **Chittagong Stock Exchange (CSE)** (https://www.cse.com.bd): exchange notices / market data; taxonomy bangladesh/markets, bangladesh/economy (provisional labels). Note: server closed connection (https+http) 2026-12-20; no bypass attempted.

Machine-readable: `engine-v2/rules/primary_sources.json`. Regenerate: `python3 engine-v2/p1_primary_sources.py --probe`.
