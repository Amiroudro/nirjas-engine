#!/usr/bin/env python3
"""Signal Board engine step — Nirjas / Nirjas (2026-11-27).

Reads the daily engine's collected-article files
``engine/runs/<date>/articles-<date>.json`` across recent run dates,
applies DETERMINISTIC, countable rules, and writes ``signals.json``
(bundled in the app at ``app/assets/signals.json``).

Run it manually (it is NOT wired into run_daily.py / any cron)::

    python3 engine/build_signals.py
    python3 engine/build_signals.py --out app/assets/signals.json

Options: ``--runs-dir`` (default: runs/ next to this script),
``--out`` (default: ../app/assets/signals.json, i.e. the bundled
asset), ``--latest`` (YYYY-MM-DD; default: newest articles file),
``--baseline-days`` (default: 7 previous run dates).

How it would be wired into the daily run later: call this script
from run_daily.py AFTER the collect step (it only reads
articles-*.json and the published edition file) and BEFORE the
publish/sync step, then let push_editions.py carry signals.json
next to ui-config.json. Until then it runs standalone; nothing in
the daily pipeline is touched.

THE FOUR COUNTABLE SIGNALS (each carries its rule in plain words,
its numbers, its dates, its evidence and its story links; a signal
without evidence is never emitted):

1. sudden_emergence — a topic appearing suddenly across many
   independent sources: >= 5 articles from >= 3 independent sources
   on the latest run date, up from a baseline of <= 1 article per
   run day (and >= 5x the baseline when the baseline is above 0).
2. coverage_surge — a sharp rise in coverage of a topic: >= 8
   articles from >= 4 independent sources on the latest run date,
   at least 2x the baseline per-day rate, and at least 5 more
   articles than the baseline rate.
3. repeated_reference — repeated references to the same document or
   institution: an entity named in >= 8 articles from >= 4
   independent sources on the latest run date.
4. narrow_coverage — a story receiving unusually narrow coverage:
   a story the published edition chose to run, whose topic has
   <= 2 articles from <= 2 independent sources in the latest run.
   Flagged as UNDERCOVERAGE, never as importance — the edition
   chose it, the sources did not follow.

CERTAINTY: 'certain' only when the signal rests on >= 8 articles
from >= 4 independent sources; anything thinner is 'uncertain'.
Narrow-coverage signals are uncertain by construction (they rest
on 1–2 articles) and say so.

TOPICS: articles carry no topic field, so topics are assigned by
ordered, word-boundary keyword matching on title + summary (first
match wins). The keyword lists are printed in the output
``method`` block so the rule is auditable, not hidden.

STORY LINKS: an evidence article links to a published story when
its title shares >= 2 content words (length >= 4, stopwords
removed) with the story headline; narrow-coverage signals link
directly to the story they are about. A link is never invented —
no shared words, no link.

DESIGNED, NOT BUILT (in the output under ``designed_not_built``,
never as signals — see the Dart model stubs in
app/lib/data/signals.dart for the data models):

* officials_language_change — detecting a change in officials'
  language needs a STATEMENT ARCHIVE: dated, attributed
  statements (speaker, office, exact wording, source) kept over
  time, so the same speaker on the same topic can be compared
  across dates. Rule (designed): same speaker + same topic, wording
  shifts on a tracked phrase set (e.g. "will" -> "may", a figure
  revised, a deadline moved) in >= 2 statements, with both
  statements quoted as evidence. No such archive exists yet, so
  nothing is emitted.
* spread_vs_corroboration — a claim spreading faster than it is
  corroborated needs CLAIM TRACKING: each distinct claim recorded
  once with a first-seen date, a spread count (articles repeating
  it) and a corroboration count (independent sources confirming it
  with primary evidence). Rule (designed): spread count >= 5 while
  corroboration count is 0, sustained over >= 2 run days, with the
  claim text and the repeating articles as evidence. No claim
  tracker exists yet, so nothing is emitted.
"""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

# ---------------------------------------------------------------------------
# Topic + entity keyword tables (auditable; echoed into the output).
# Word-boundary matching on title + summary, first topic match wins.
# ---------------------------------------------------------------------------

TOPICS = [
    ("US tariffs", ["tariff"]),
    ("Garment minimum wage", ["minimum wage", "garment wage", "wage board",
                              "rmg wage", "garment worker", "wage hike",
                              "wage rise", "wage increase", "wage set",
                              "wage decision", "wage announcement",
                              "wage talks", "proposed wage", "rmg",
                              "garment"]),
    ("COP31 climate summit", ["cop31", "cop 31"]),
    ("LDC graduation", ["ldc graduation", "ldc", "least developed countr"]),
    ("ADP implementation", ["adp implementation", "adp"]),
    ("Rooppur nuclear plant", ["rooppur"]),
    ("GDP growth", ["gdp growth", "gdp"]),
    ("Awami League & Hasina", ["awami league", "hasina"]),
    ("Bangladesh Bank & banking", ["bangladesh bank", "central bank",
                                   "reserve heist"]),
    ("Remittance", ["remittance"]),
    ("Ganges water treaty", ["ganges"]),
    ("BCS exams & PSC", ["51st bcs", "psc", "bcs exam", "bcs preliminary"]),
    ("Stock market", ["stock market", "stock exchange", "dse",
                      "share market", "stocks surge"]),
    ("Energy & power", ["power grid", "electricity", "power plant",
                        "energy"]),
]

# Documents / institutions whose repeated mention is itself a signal.
ENTITIES = [
    "Bangladesh Bank",
    "IMF",
    "World Bank",
    "USTR",
    "Wage Board",
    "Election Commission",
    "Supreme Court",
    "Public Service Commission",
]

STOPWORDS = {
    "bangladesh", "bangladeshs", "after", "before", "between", "during",
    "first", "second", "third", "fourth", "fifth", "major", "major",
    "india", "world", "daily", "news", "says", "said", "over", "into",
    "with", "from", "that", "this", "what", "when", "their", "about",
    "amid", "amidst", "among", "more", "than", "will", "says",
}

# ---------------------------------------------------------------------------
# Thresholds (deterministic; echoed into the output).
# ---------------------------------------------------------------------------

SUDDEN_MIN_ARTICLES = 5
SUDDEN_MIN_SOURCES = 3
SUDDEN_MAX_BASELINE_PER_DAY = 1.0
SUDDEN_MIN_RATIO = 5.0

SURGE_MIN_ARTICLES = 8
SURGE_MIN_SOURCES = 4
SURGE_MIN_RATIO = 2.0
SURGE_MIN_INCREASE = 5

REPEATED_MIN_ARTICLES = 8
REPEATED_MIN_SOURCES = 4

NARROW_MAX_ARTICLES = 2
NARROW_MAX_SOURCES = 2

CERTAIN_MIN_ARTICLES = 8
CERTAIN_MIN_SOURCES = 4


def _word_re(keyword):
    # Prefix match after a word boundary (no trailing boundary):
    # 'tariff' must also match 'tariffs', 'countr' must match
    # 'countries'. A strict trailing \b silently missed every plural
    # and dropped the whole US-tariffs story from the first run.
    return re.compile(r"\b" + re.escape(keyword) + r"\w*", re.IGNORECASE)


TOPIC_RES = [(label, [_word_re(k) for k in kws]) for label, kws in TOPICS]
ENTITY_RES = [(name, _word_re(name)) for name in ENTITIES]


def topic_of(text):
    """First matching topic label for ``text``, else None."""
    for label, res in TOPIC_RES:
        if any(r.search(text) for r in res):
            return label
    return None


def entities_in(text):
    return [name for name, r in ENTITY_RES if r.search(text)]


def _text(article):
    return (article.get("title", "") + " " + article.get("summary", "")).strip()


def _article_id(run_date, index):
    return "%s#%d" % (run_date, index + 1)


def _content_words(text):
    words = re.findall(r"[A-Za-z]{4,}", text.lower())
    return {w for w in words if w not in STOPWORDS}


def load_run(run_dir, date):
    """Return the article list for one run date (empty on any problem)."""
    path = run_dir / date / ("articles-%s.json" % date)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    articles = data.get("articles") if isinstance(data, dict) else None
    return articles if isinstance(articles, list) else []


def load_published_stories(run_dir, date):
    """Return [{id, headline}] for the published edition, else []."""
    path = run_dir / date / ("published-%s.json" % date)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    stories = data.get("stories") if isinstance(data, dict) else None
    if not isinstance(stories, list):
        return []
    out = []
    for s in stories:
        if isinstance(s, dict) and s.get("id") and s.get("headline"):
            out.append({"id": s["id"], "headline": s["headline"]})
    return out


def match_stories(article, stories):
    """Story links for one article: >= 2 shared content words."""
    words = _content_words(article.get("title", ""))
    links = []
    for story in stories:
        shared = words & _content_words(story["headline"])
        if len(shared) >= 2:
            links.append(story)
    return links


def evidence_for(articles, run_date, stories):
    """Evidence entries + deduped story links for a set of articles."""
    evidence = []
    links = {}
    for index, article in articles:
        evidence.append({
            "article_id": _article_id(run_date, index),
            "title": article.get("title", ""),
            "source": article.get("source", ""),
            "url": article.get("url", ""),
        })
        for story in match_stories(article, stories):
            links[story["id"]] = story
    return evidence, [
        {"edition_date": run_date, "story_id": s["id"],
         "headline": s["headline"]}
        for s in links.values()
    ]


def certainty(article_count, source_count):
    if article_count >= CERTAIN_MIN_ARTICLES and \
            source_count >= CERTAIN_MIN_SOURCES:
        return "certain"
    return "uncertain"


def build(run_dir, latest_date=None, baseline_days=7):
    run_dir = Path(run_dir)
    dates = sorted(
        p.name for p in run_dir.iterdir()
        if p.is_dir() and (p / ("articles-%s.json" % p.name)).exists()
    )
    if not dates:
        raise SystemExit("no articles-*.json files found under %s" % run_dir)
    latest = latest_date or dates[-1]
    if latest not in dates:
        raise SystemExit("no articles file for latest date %s" % latest)
    baseline_dates = [d for d in dates if d < latest][-baseline_days:]
    if not baseline_dates:
        raise SystemExit("no earlier run dates for a baseline")

    latest_articles = load_run(run_dir, latest)
    baseline_articles = []
    for d in baseline_dates:
        baseline_articles.extend(load_run(run_dir, d))
    stories = load_published_stories(run_dir, latest)

    # --- Per-topic counts: latest day vs baseline per run day. ---
    def topic_counts(articles):
        counts = defaultdict(list)
        for i, a in enumerate(articles):
            t = topic_of(_text(a))
            if t:
                counts[t].append((i, a))
        return counts

    latest_by_topic = topic_counts(latest_articles)
    baseline_by_topic = topic_counts(baseline_articles)
    n_baseline = len(baseline_dates)

    # --- Per-entity counts on the latest day. ---
    latest_by_entity = defaultdict(list)
    for i, a in enumerate(latest_articles):
        for name in entities_in(_text(a)):
            latest_by_entity[name].append((i, a))

    signals = []

    def add_signal(sig_type, topic, title, rule, numbers, articles,
                   story_links_override=None):
        articles_sorted = sorted(articles, key=lambda p: p[0])
        evidence, links = evidence_for(articles_sorted, latest, stories)
        if not evidence:
            return  # transparency rule: no evidence, no signal
        if story_links_override is not None:
            links = story_links_override
        source_count = len({a.get("source", "") for _, a in articles_sorted})
        signals.append({
            "id": "SIG-%02d" % (len(signals) + 1),
            "type": sig_type,
            "topic": topic,
            "title": title,
            "rule": rule,
            "numbers": numbers,
            "dates": {
                "latest_date": latest,
                "baseline_start": baseline_dates[0],
                "baseline_end": baseline_dates[-1],
                "baseline_run_days": n_baseline,
            },
            "evidence": evidence,
            "story_links": links,
            "certainty": certainty(len(articles_sorted), source_count),
        })

    # 1. Sudden emergence.
    for topic, arts in sorted(latest_by_topic.items()):
        base_total = len(baseline_by_topic.get(topic, []))
        base_per_day = base_total / n_baseline
        count = len(arts)
        sources = len({a.get("source", "") for _, a in arts})
        ratio = (count / base_per_day) if base_per_day > 0 else float("inf")
        if count >= SUDDEN_MIN_ARTICLES and sources >= SUDDEN_MIN_SOURCES \
                and base_per_day <= SUDDEN_MAX_BASELINE_PER_DAY \
                and ratio >= SUDDEN_MIN_RATIO:
            base_word = ("no articles at all" if base_total == 0 else
                         "%.1f articles per day" % base_per_day)
            add_signal(
                "sudden_emergence", topic,
                "%s suddenly in the news" % topic,
                "A topic with almost no coverage suddenly appears across "
                "many independent sources in one day.",
                {"article_count": count, "source_count": sources,
                 "baseline_per_day": round(base_per_day, 2),
                 "baseline_total": base_total,
                 "window": "24 hours (%s)" % latest,
                 "ratio_vs_baseline": (round(ratio, 1)
                                       if ratio != float("inf") else None)},
                arts)
    # 2. Coverage surge (a topic that was already present, now much more).
    for topic, arts in sorted(latest_by_topic.items()):
        if any(s["type"] == "sudden_emergence" and s["topic"] == topic
               for s in signals):
            continue  # emergence already says it, louder and cleaner
        base_total = len(baseline_by_topic.get(topic, []))
        base_per_day = base_total / n_baseline
        count = len(arts)
        sources = len({a.get("source", "") for _, a in arts})
        if base_per_day <= 0:
            continue
        if count >= SURGE_MIN_ARTICLES and sources >= SURGE_MIN_SOURCES \
                and count >= SURGE_MIN_RATIO * base_per_day \
                and (count - base_per_day) >= SURGE_MIN_INCREASE:
            add_signal(
                "coverage_surge", topic,
                "Coverage of %s surges" % topic,
                "Coverage of a topic already in the news jumps sharply "
                "against its recent baseline.",
                {"article_count": count, "source_count": sources,
                 "baseline_per_day": round(base_per_day, 2),
                 "baseline_total": base_total,
                 "window": "24 hours (%s)" % latest,
                 "ratio_vs_baseline": round(count / base_per_day, 1)},
                arts)
    # 3. Repeated references to the same document / institution.
    for name, arts in sorted(latest_by_entity.items()):
        count = len(arts)
        sources = len({a.get("source", "") for _, a in arts})
        if count >= REPEATED_MIN_ARTICLES and sources >= REPEATED_MIN_SOURCES:
            add_signal(
                "repeated_reference", name,
                "%s mentioned again and again" % name,
                "The same institution or document is referred to across "
                "many articles from independent sources in one day.",
                {"article_count": count, "source_count": sources,
                 "baseline_per_day": None,
                 "baseline_total": None,
                 "window": "24 hours (%s)" % latest,
                 "ratio_vs_baseline": None},
                arts)
    # 4. Narrow coverage: an edition story whose topic barely got covered.
    for story in stories:
        topic = topic_of(story["headline"])
        if not topic:
            continue
        arts = latest_by_topic.get(topic, [])
        count = len(arts)
        sources = len({a.get("source", "") for _, a in arts})
        if count <= NARROW_MAX_ARTICLES and sources <= NARROW_MAX_SOURCES:
            link = [{"edition_date": latest, "story_id": story["id"],
                     "headline": story["headline"]}]
            # Evidence is the thin set itself; when there are no
            # matching collected articles at all, the story link is
            # the evidence that the edition ran it — but the rule
            # forbids a signal without article evidence, so skip.
            if not arts:
                continue
            add_signal(
                "narrow_coverage", topic,
                "%s: important story, narrow coverage" % topic,
                "The published edition ran this story, but very few "
                "independent sources covered the topic — flagging it as "
                "undercoverage to watch, not as proof it matters less.",
                {"article_count": count, "source_count": sources,
                 "baseline_per_day": round(
                     len(baseline_by_topic.get(topic, [])) / n_baseline, 2),
                 "baseline_total": len(baseline_by_topic.get(topic, [])),
                 "window": "24 hours (%s)" % latest,
                 "ratio_vs_baseline": None},
                arts, story_links_override=link)

    # Deterministic order: type order, then article count descending.
    type_order = {"sudden_emergence": 0, "coverage_surge": 1,
                  "repeated_reference": 2, "narrow_coverage": 3}
    signals.sort(key=lambda s: (type_order[s["type"]],
                                -s["numbers"]["article_count"],
                                s["topic"]))
    for i, s in enumerate(signals):
        s["id"] = "SIG-%02d" % (i + 1)

    # Plain-words "why" sentence per signal (numbers filled in).
    for s in signals:
        n = s["numbers"]
        base = ("up from %.1f per day" % n["baseline_per_day"]
                if n.get("baseline_per_day") is not None
                else "with no baseline comparison")
        if s["type"] == "sudden_emergence":
            why = ("%d articles from %d independent sources in 24 hours "
                   "(%s), %s." % (n["article_count"], n["source_count"],
                                   s["dates"]["latest_date"], base))
        elif s["type"] == "coverage_surge":
            why = ("%d articles from %d independent sources in 24 hours "
                   "(%s), %s — about %.1fx the usual rate."
                   % (n["article_count"], n["source_count"],
                      s["dates"]["latest_date"], base,
                      n["ratio_vs_baseline"] or 0))
        elif s["type"] == "repeated_reference":
            why = ("%s is named in %d articles from %d independent "
                   "sources in 24 hours (%s)."
                   % (s["topic"], n["article_count"], n["source_count"],
                      s["dates"]["latest_date"]))
        else:  # narrow_coverage
            why = ("Only %d article%s from %d independent source%s covered "
                   "this topic in 24 hours (%s), yet the %s edition ran it "
                   "as a story — thin coverage, flagged for watching."
                   % (n["article_count"],
                      "" if n["article_count"] == 1 else "s",
                      n["source_count"],
                      "" if n["source_count"] == 1 else "s",
                      s["dates"]["latest_date"], s["dates"]["latest_date"]))
        s["why"] = why

    output = {
        "schema_version": 1,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "latest_date": latest,
        "window": {
            "latest_date": latest,
            "baseline_dates": baseline_dates,
            "baseline_run_days": n_baseline,
            "note": "Baseline is the previous %d run dates with an "
                    "articles file, not calendar days — runs are not "
                    "daily." % n_baseline,
        },
        "method": {
            "topics": {label: kws for label, kws in TOPICS},
            "entities": ENTITIES,
            "thresholds": {
                "sudden_emergence": {
                    "min_articles": SUDDEN_MIN_ARTICLES,
                    "min_sources": SUDDEN_MIN_SOURCES,
                    "max_baseline_per_day": SUDDEN_MAX_BASELINE_PER_DAY,
                    "min_ratio_vs_baseline": SUDDEN_MIN_RATIO},
                "coverage_surge": {
                    "min_articles": SURGE_MIN_ARTICLES,
                    "min_sources": SURGE_MIN_SOURCES,
                    "min_ratio_vs_baseline": SURGE_MIN_RATIO,
                    "min_increase_over_baseline": SURGE_MIN_INCREASE},
                "repeated_reference": {
                    "min_articles": REPEATED_MIN_ARTICLES,
                    "min_sources": REPEATED_MIN_SOURCES},
                "narrow_coverage": {
                    "max_articles": NARROW_MAX_ARTICLES,
                    "max_sources": NARROW_MAX_SOURCES},
                "certain_requires": {
                    "min_articles": CERTAIN_MIN_ARTICLES,
                    "min_sources": CERTAIN_MIN_SOURCES},
            },
            "inputs": {
                "articles_files_read": len(dates),
                "latest_articles": len(latest_articles),
                "baseline_articles": len(baseline_articles),
                "published_stories_latest": len(stories),
            },
        },
        "signals": signals,
        "designed_not_built": [
            {
                "type": "officials_language_change",
                "status": "designed_not_built",
                "summary": "Detect when officials change their language "
                           "on a topic (a figure revised, a deadline "
                           "moved, 'will' softening to 'may').",
                "needs_archive": "statement_archive.json — dated, "
                                 "attributed statements: speaker, office, "
                                 "exact wording, source, date, topic.",
                "rule": "Same speaker + same topic, wording shifts on a "
                        "tracked phrase set in >= 2 statements, both "
                        "statements quoted as evidence.",
                "why_not_built": "No statement archive exists yet; "
                                 "without dated statements there is "
                                 "nothing to compare.",
            },
            {
                "type": "spread_vs_corroboration",
                "status": "designed_not_built",
                "summary": "Flag a claim spreading faster than it is "
                           "corroborated.",
                "needs_archive": "claim_tracker.json — each distinct "
                                 "claim recorded once with first-seen "
                                 "date, spread count (articles repeating "
                                 "it) and corroboration count "
                                 "(independent sources confirming it with "
                                 "primary evidence).",
                "rule": "Spread count >= 5 while corroboration count is "
                        "0, sustained over >= 2 run days, with the claim "
                        "text and the repeating articles as evidence.",
                "why_not_built": "No claim tracker exists yet; without "
                                 "it a spread count cannot be measured.",
            },
        ],
    }
    return output, {
        "dates_read": dates,
        "latest": latest,
        "baseline_dates": baseline_dates,
        "latest_articles": len(latest_articles),
        "baseline_articles": len(baseline_articles),
        "signals": len(signals),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", default=None,
                        help="engine/runs directory (default: runs/ next "
                             "to this script)")
    parser.add_argument("--out", default=None,
                        help="output signals.json (default: "
                             "../app/assets/signals.json)")
    parser.add_argument("--latest", default=None,
                        help="latest run date YYYY-MM-DD "
                             "(default: newest articles file)")
    parser.add_argument("--baseline-days", type=int, default=7)
    args = parser.parse_args(argv)

    here = Path(__file__).resolve().parent
    run_dir = Path(args.runs_dir) if args.runs_dir else here / "runs"
    out = Path(args.out) if args.out else here.parent / "app" / "assets" \
        / "signals.json"
    output, stats = build(run_dir, args.latest, args.baseline_days)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(output, indent=2, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    counts = Counter(s["type"] for s in output["signals"])
    print("read %d articles files (%s .. %s); latest %s: %d articles; "
          "baseline %d run days, %d articles"
          % (len(stats["dates_read"]), stats["dates_read"][0],
             stats["dates_read"][-1], stats["latest"],
             stats["latest_articles"], len(stats["baseline_dates"]),
             stats["baseline_articles"]))
    for t in ("sudden_emergence", "coverage_surge", "repeated_reference",
              "narrow_coverage"):
        print("  %-18s %d" % (t, counts.get(t, 0)))
    print("wrote %s (%d signals)" % (out, stats["signals"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
