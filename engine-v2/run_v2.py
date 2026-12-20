#!/usr/bin/env python3
"""run_v2 — full v2 pipeline dry run (Steps 1-10) for one edition date.

Reads the Step 1 batch for <date> (or collects fresh with --fresh),
then runs every step in order and writes the edition JSON + per-step
outputs to engine-v2/runs/<date>/.

Pipeline (Phase 3):
  Step 1 articles -> Step 2 prefilter -> Step 1b fetch FULL BODIES
  for every cluster main (threaded; a main with no fetchable body is
  rejected, never headline-scored) -> re-pick cluster mains by body
  (fullest body, most authoritative source) -> Step 3 decide (cluster
  mains ONLY, four-dimension scoring on the body) -> Step 4 extract
  facts from the already-fetched bodies (no re-fetch) -> Step 5
  check (drop/mark) -> Step 6 Bangla lines -> Step 7 daily page
  (score order + max-3-per-topic balance) -> Step 8 questions
  (incl. data-reasoning MCQs) -> Step 9 SRS cards -> Step 10
  vocabulary.

Nothing is published. v1 is never touched. Run:
  python3 run_v2.py --date 2026-11-14 [--fresh]
"""
import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from step2_prefilter import prefilter_batch, write_log
from step3_decide import decide_batch, score_editorial
from step1_collect import (fetch_bodies_for_kept, fetch_bodies_for_mains,
                           pick_main, pick_main_with_bodies,
                           resolve_slug_titles)
import common  # noqa: E402  (parse_pubdate for editorial tie-breaks)
from step4_facts import extract_facts, render_facts_en
from step5_check import check as step5_check
from step6_style import render_bangla
from step7_page import build_page
from step8_questions import (questions_for_item, analytical_for_items,
                               reasoning_for_items, bank2026_for_items)
from banking_knowledge import load_kb, banking_questions
from step9_study import build_cards
from step10_vocab import build_vocab

# One static GK fact for the footer (style-guide device). The app
# should rotate this per edition; the engine only needs one true,
# evergreen fact here.
GK_FACT = ("বাংলাদেশের জাতীয় সংগীত 'আমার সোনার বাংলা' — "
           "রচয়িতা রবীন্দ্রনাথ ঠাকুর।")


def _load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _save_json(path, data):
    # Atomic (P0): tmp + os.replace; crash never tears state/index.
    import os as _os, tempfile as _tf
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = _tf.mkstemp(dir=str(path.parent), prefix=".tmp-",
                          suffix=".part")
    try:
        with _os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
            fh.flush(); _os.fsync(fh.fileno())
        _os.replace(tmp, path)
    except BaseException:
        try: _os.unlink(tmp)
        except OSError: pass
        raise
    return path


def _item_status(facts):
    """Item status from its facts: the first non-happened status wins,
    else happened (the script: every kept item gets exactly one label)."""
    for f in facts:
        if f.get("status") and f["status"] != "happened":
            return f["status"]
    return "happened"


# A forecast/proposal number must not ride in an unhedged headline
# (Edition 20 GDP lesson; 2026-12-17 a625 "City Bank, Prime Bank to
# raise Tk1,500cr by issuing bonds" — the source body says the banks
# "plan to raise" it, subject to approvals). Bounded rewrite: only
# when a forecast/proposed/scheduled fact carries the headline's
# number AND its quote hedges the same infinitive the headline uses
# ("plan to raise" in the quote, "to raise" in the headline) is the
# quote's own hedge word inserted before that infinitive. Anything
# else is left untouched for the content gate to fail loudly —
# never a guessed hedge, never a loosened gate.
_HEDGE_INF_RE = re.compile(
    r"\b(plan|plans|aim|aims|seek|seeks|expected|set)\s+to\s+([a-z]+)\b",
    re.IGNORECASE)
_HEADLINE_HEDGED_RE = re.compile(
    r"\b(plans?|planned|aims?|seeks?|expected|forecast|projected|"
    r"proposed|scheduled|will|set to|due to|likely|may|could)\b",
    re.IGNORECASE)


def _hedge_headline(headline, facts):
    """Insert the source's own hedge into an unhedged forecast
    headline, or return the headline unchanged (see above)."""
    if not headline or re.search(r"[ঀ-৿]", headline):
        return headline
    if not re.search(r"\d", headline):
        return headline
    if _HEADLINE_HEDGED_RE.search(headline):
        return headline
    hnums = {n.replace(",", "")
             for n in re.findall(r"\d[\d,]*(?:\.\d+)?", headline)}
    for f in facts or []:
        if (f.get("status") or "") not in ("forecast", "proposed",
                                           "scheduled"):
            continue
        val = str(f.get("value") or "").replace(",", "").strip()
        if not val or val not in hnums:
            continue
        m = _HEDGE_INF_RE.search(f.get("quote") or "")
        if not m:
            continue
        hedge, verb = m.group(1).lower(), m.group(2).lower()
        pat = re.compile(r"\bto\s+" + re.escape(verb) + r"\b",
                         re.IGNORECASE)
        if pat.search(headline):
            return pat.sub(f"{hedge} to {verb}", headline, count=1)
    return headline


def _pub_date(raw):
    """Article date as YYYY-MM-DD from any pub-date format.

    The old code sliced the first 10 characters, which is only
    correct for ISO dates — an RFC-2822 date ("Sat, 14 Nov 2026
    02:00:00 GMT", as The Financial Express publishes) came out as
    "Sat, 14 No" and leaked into page dates, at-a-glance lines and
    focus paragraphs. Parse properly; "" when unparseable.
    """
    dt = common.parse_pubdate(raw or "")
    return dt.strftime("%Y-%m-%d") if dt is not None else ""


def pick_editorial(editorial_articles, date):
    """Best editorial of the day for the মতামত slot (Decision 2):
    scored with the news rubric except the opinion-reject does not
    apply; needs score >= 2. Highest score wins; ties go to the
    earliest published. Returns {"item": {...}|None, "empty_reason"}.
    The item carries headline/source/url/summary only — never full
    opinion text."""
    if not editorial_articles:
        return {"item": None,
                "empty_reason": "আজ কোনো সম্পাদকীয় পাওয়া যায়নি।"}
    scored = []
    for art in editorial_articles:
        dec = score_editorial(art)
        if dec["decision"] != "keep" or dec["score"] < 2:
            continue
        pub = common.parse_pubdate(art.get("published") or "")
        scored.append((dec, art, pub))
    if not scored:
        return {"item": None,
                "empty_reason":
                    "আজ কোনো সম্পাদকীয় নির্ধারিত মান পূরণ করেনি।"}
    # Highest score first; earliest published breaks ties (undated last).
    scored.sort(key=lambda t: (-t[0]["score"],
                               t[2] or datetime_max()))
    dec, art, _ = scored[0]
    return {"item": {"headline": (art.get("title") or "").strip(),
                     "source": art.get("source", ""),
                     "url": art.get("url", ""),
                     "summary": (art.get("summary") or "").strip(),
                     "score": dec["score"],
                     "topic_primary": dec["topic_primary"]},
            "empty_reason": ""}


def datetime_max():
    from datetime import datetime, timezone
    return datetime.max.replace(tzinfo=timezone.utc)


def run(date, fresh=False, collect_attempts=3,
        collect_delays=(30, 60), engine_label="v2", fallback=None):
    """Full pipeline for one date. Main path: engine_label "v2".

    Step 1 collects with retries: a transient collection failure (or
    a thin batch < 10 articles, below the gate floor) is retried
    `collect_attempts` times with `collect_delays` seconds between
    attempts. Every attempt is recorded in stats["collect_attempts"]
    and the stale sources in stats["stale_sources"], so the run
    report can say honestly how fresh the batch is. If every attempt
    fails (or stays thin), RuntimeError is raised -- the orchestrator
    (nirjas-run.py) then runs the explicit fallback path instead of
    publishing nothing or silently falling back.
    """
    outdir = HERE / "runs" / date
    outdir.mkdir(parents=True, exist_ok=True)
    stats = {}

    # ---- Step 1 ------------------------------------------------------
    articles_path = outdir / f"articles-{date}.json"
    fresh_clusters = None
    if fresh or not articles_path.exists():
        from step1_collect import collect as step1_collect
        attempts = []
        kept, report = [], {}
        for attempt in range(max(1, collect_attempts)):
            try:
                kept, report, fresh_clusters, meta = step1_collect(
                    date, bodies=False)
                attempts.append({"attempt": attempt + 1,
                                 "collected": len(kept), "ok": True,
                                 "error": ""})
                print(f"[run] step1 collect attempt {attempt + 1}: "
                      f"{len(kept)} articles")
                if len(kept) >= 10:
                    break
                print(f"[run] step1: only {len(kept)} articles "
                      f"(gate floor is 10) -- retrying")
            except Exception as exc:  # noqa: BLE001 - retry, then raise
                attempts.append({"attempt": attempt + 1, "collected": 0,
                                 "ok": False, "error": str(exc)})
                print(f"[run] step1 collect attempt {attempt + 1} "
                      f"failed: {exc}")
                kept, report, fresh_clusters = [], {}, None
            if attempt + 1 < max(1, collect_attempts):
                delay = collect_delays[attempt] \
                    if attempt < len(collect_delays) else collect_delays[-1]
                print(f"[run] step1: waiting {delay}s before retry")
                time.sleep(delay)
        stats["collect_attempts"] = attempts
        if len(kept) < 10:
            raise RuntimeError(
                f"collection failed: {len(kept)} articles after "
                f"{len(attempts)} attempt(s) (gate floor is 10); "
                f"attempts={attempts}")
        _save_json(articles_path, {"date": date, "collected": len(kept),
                                   "articles": kept})
        _save_json(outdir / f"clusters-{date}.json",
                   {"date": date, "clusters": fresh_clusters})
        _save_json(outdir / f"sources-{date}.json",
                   {"date": date, "sources": report})
        print(f"[run] step1 fresh collect: {len(kept)} articles")
        stats["stale_sources"] = sorted(
            name for name, rec in (report or {}).items()
            if isinstance(rec, dict) and not rec.get("fresh"))
        # Structured route-health + stop-origin snapshot from the
        # collector (2026-12-19); advisory reporting, never a gate.
        try:
            stats["route_health"] = (meta or {}).get("route_health", {})
            stats["host_health"] = (meta or {}).get("host_health", {})
        except Exception:
            stats["route_health"] = {}
            stats["host_health"] = {}
    data = _load_json(articles_path)
    articles = data["articles"]
    stats["collected"] = len(articles)
    clusters = None
    clusters_path = outdir / f"clusters-{date}.json"
    if fresh_clusters is not None:
        clusters = fresh_clusters
    elif clusters_path.exists():
        clusters = _load_json(clusters_path)["clusters"]
    return run_from_articles(date, articles, clusters, outdir, stats,
                             engine_label=engine_label, fallback=fallback)


def run_from_articles(date, articles, clusters, outdir, stats=None,
                      engine_label="v2", fallback=None):
    """Steps 2-10 + edition file, from an already-collected batch.

    This is the ONE pipeline body: the main path (run()) and the
    explicit fallback (nirjas_fallback.py, v1-collected articles)
    both run through it, so a fallback edition is built by the same
    steps, the same gate inputs, and the same validators -- never by
    a second engine. `engine_label` is written to the edition file
    ("v2" for the main path, "nirjas-fallback" for the fallback);
    `fallback` (a dict with at least "reason") is recorded on the
    edition file when present, so a fallback is visible in the
    edition, the review notes and the tracker row, never silent.
    `clusters` may be None (every article becomes its own cluster).
    """
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stats = dict(stats or {})
    stats["collected"] = len(articles)

    # ---- Editorial split (Decision 2) --------------------------------
    # Opinion/editorial items never enter the news flow: they are
    # scored separately for the মতামত slot and excluded from
    # clusters, prefilter and Step 3.
    editorial_articles = [a for a in articles
                          if (a.get("section") or "").lower() == "editorial"
                          or a.get("found_via") == "editorial"]
    editorial_ids = {a["id"] for a in editorial_articles}
    articles = [a for a in articles if a["id"] not in editorial_ids]
    stats["editorial_collected"] = len(editorial_articles)

    # Clusters: prefer the batch Step 1 wrote (or the fallback's);
    # else every article is its own main.
    if clusters is None:
        clusters = [{"members": [a["id"]], "main_id": a["id"], "size": 1}
                    for a in articles]
    # Filter clusters to news members only (an editorial member must
    # never become a Step 3 main); re-pick the main where the old
    # main was editorial.
    by_id = {a["id"]: a for a in articles}
    news_clusters = []
    for c in clusters:
        members = [m for m in c.get("members", [])
                   if m not in editorial_ids and m in by_id]
        if not members:
            continue
        main_id = c.get("main_id")
        if main_id not in members:
            main_id = pick_main([by_id[m] for m in members])["id"]
        news_clusters.append({"members": members, "main_id": main_id,
                              "size": len(members),
                              # P1 corroboration sizes (benchmark parity)
                              "members_detail":
                                  c.get("members_detail", [])})
    clusters = news_clusters
    mains = {c["main_id"] for c in clusters}
    stats["clusters"] = len(clusters)
    main_articles = [by_id[m] for m in sorted(mains) if m in by_id]
    # Safety net: a re-picked main (the old main was editorial) may
    # still carry a slug title — resolve it now, before Step 3
    # decides. Normally a no-op: collect() already resolved every
    # main, so this fetches nothing.
    _r_res, _r_fail, _r_secs = resolve_slug_titles(main_articles, clusters)
    if _r_res or _r_fail:
        print(f"[run] title safety net: {_r_res} resolved, "
              f"{_r_fail} kept slug ({_r_secs:.1f}s)")
    print(f"[run] step1: {len(articles)} news articles in "
          f"{len(clusters)} clusters; "
          f"{len(editorial_articles)} editorial articles set aside")

    # ---- Step 1b (Phase 3): FULL BODY before any decision -----------
    # Fetch the full body for every cluster main, threaded. A main
    # with no fetchable body is rejected by Step 3 with the reason
    # recorded — never scored on a headline alone. Then re-pick each
    # cluster's main by body (fullest body, most authoritative
    # source): a same-event duplicate with a fuller body wins over
    # the collection-order main.
    import time as _time
    _bf_t0 = _time.time()
    # Phase 4 — bodies cache: a previous Step 1b for this date
    # persisted every fetched body (and every recorded failure) to
    # bodies-cache-<date>.json. Restore it first, so a Step 3
    # re-run does not re-fetch ~10 minutes of bodies to reach the
    # same verdict. Only same-URL entries are applied (see
    # load_bodies_cache); anything uncached is fetched live.
    from step1_collect import load_bodies_cache, save_bodies_cache
    _cache_path = outdir / f"bodies-cache-{date}.json"
    _c_body, _c_err = load_bodies_cache(main_articles, _cache_path)
    if _c_body or _c_err:
        print(f"[run] step1b: bodies cache restored {_c_body} bodies, "
              f"{_c_err} recorded failures (no re-fetch)")
    _bf_ok, _bf_tried, _bf_errs = fetch_bodies_for_mains(main_articles)
    _n_cached = save_bodies_cache(main_articles, _cache_path)
    stats["body_fetch"] = {"ok": _bf_ok, "tried": _bf_tried,
                           "seconds": round(_time.time() - _bf_t0, 1),
                           "errors": _bf_errs,
                           "from_cache": _c_body + _c_err,
                           "cached_articles": _n_cached}
    print(f"[run] step1b: bodies fetched {_bf_ok}/{_bf_tried} mains "
          f"in {stats['body_fetch']['seconds']}s; "
          f"failures: {_bf_errs}")
    cluster_records = []
    new_clusters = []
    repicked = 0
    for c in clusters:
        members = [by_id[m] for m in c["members"]]
        old_main = c["main_id"]
        new_main = pick_main_with_bodies(members)["id"]
        if new_main != old_main:
            repicked += 1
            c = dict(c)
            c["main_id"] = new_main
        new_clusters.append(c)
        cluster_records.append({
            "members": c["members"], "main_id": c["main_id"],
            "size": len(c["members"]),
            "winner_reason": (
                "re-picked: fullest fetched body wins"
                if new_main != old_main else
                "collection main kept (best tier/direct/earliest)"),
            "dropped_members": [m for m in c["members"]
                                if m != c["main_id"]]})
    clusters = new_clusters
    stats["clusters_repicked"] = repicked
    mains = {c["main_id"] for c in clusters}
    main_articles = [by_id[m] for m in sorted(mains) if m in by_id]
    _save_json(outdir / f"bodies-{date}.json",
               {"date": date,
                "ok": _bf_ok, "tried": _bf_tried,
                "seconds": stats["body_fetch"]["seconds"],
                "errors": _bf_errs,
                "mains": [{"id": a["id"], "source": a.get("source", ""),
                           "body_chars": len(a.get("body_text") or ""),
                           "body_error": a.get("body_error", "")}
                          for a in main_articles]})
    print(f"[run] step1b: {repicked} cluster mains re-picked by body")

    # ---- Step 2 ------------------------------------------------------
    prefiltered, log = prefilter_batch(articles)
    _save_json(outdir / f"prefiltered-{date}.json",
               {"date": date, "articles": prefiltered,
                "deprioritised": len(log)})
    write_log(log, date, outdir)
    stats["deprioritised"] = len(log)
    print(f"[run] step2: {len(log)} deprioritised (logged, none deleted)")

    # ---- Step 3 (cluster mains only) ---------------------------------
    decisions = decide_batch(main_articles)
    _save_json(outdir / f"decisions-{date}.json",
               {"date": date, "decided": len(decisions),
                "decisions": decisions,
                "clusters": cluster_records,
                "body_fetch": stats["body_fetch"]})
    dist = Counter(d["decision"] for d in decisions)
    stats["decisions"] = dict(dist)
    stats["decisions_no_body"] = sum(
        1 for d in decisions
        if "no fetchable full body" in (d.get("reason") or ""))
    stats["decisions_body_scored"] = sum(
        1 for d in decisions
        if d.get("scoring") == "four-dimension (body)")
    stats["decisions_headline_fallback"] = sum(
        1 for d in decisions
        if d.get("scoring") == "headline-only (fallback)")
    _totals = [d.get("total_score") for d in decisions
               if isinstance(d.get("total_score"), int)]
    stats["decisions_total_score_avg"] = (
        round(sum(_totals) / len(_totals), 2) if _totals else None)
    print(f"[run] step3: decided {len(decisions)} mains -> {dict(dist)} "
          f"({stats['decisions_no_body']} no-body rejects, "
          f"{stats['decisions_body_scored']} body-scored)")
    kept = [d for d in decisions if d["decision"] == "keep"]
    maybe = [d for d in decisions if d["decision"] == "maybe"]
    print(f"[run] step3: keep={len(kept)} maybe={len(maybe)} "
          f"reject={dist.get('reject', 0)}")

    # ---- P1 selection (ADR-0004; rollback NIRJAS_P1_SELECTION=0) ----
    # P1 ranked pool replaces keep+maybe as the convert pool source.
    # Step 4/5/6, page, questions, vocab, convert and gate below are
    # unchanged. maybe=[] so incumbent maybe-promotion never mixes
    # incumbent picks into the P1 replacement pool.
    from p1_live import p1_enabled, p1_kept_decisions
    stats["p1_selection"] = {"enabled": p1_enabled()}
    if p1_enabled():
        kept, _p1_stats = p1_kept_decisions(
            articles, clusters, decisions, date)
        maybe = []
        stats["p1_selection"].update(_p1_stats)
        print(f"[run] p1 selection: pool {len(kept)} "
              f"(eligible {_p1_stats['eligible']}, "
              f"tiers {_p1_stats['tier_counts']})")

    # ---- Step 4 (facts from the already-fetched bodies) ------------
    # Phase 3: kept mains already carry their Step 1b bodies — no
    # re-fetch. Only a kept article that somehow lacks a body is
    # fetched here (Step 4 path, 25 s + retry).
    kept_articles = [dict(by_id[d["id"]]) for d in kept]
    _already = sum(1 for a in kept_articles if a.get("body_text"))
    _need = [a for a in kept_articles if not a.get("body_text")]
    ok, tried = fetch_bodies_for_kept(_need) if _need else (0, 0)
    stats["bodies"] = {"ok": _already + ok, "tried": len(kept_articles),
                       "refetched": tried}
    print(f"[run] step4: bodies fetched {ok}/{tried} kept articles")
    items = []
    no_body = 0
    for dec, art in zip(kept, kept_articles):
        if not art.get("body_text"):
            no_body += 1
            continue
        art = dict(art)
        art["topic_primary"] = dec["topic_primary"]
        extracted = extract_facts(art)
        items.append({"id": dec["id"], "headline": art["title"],
                      "score": dec["score"],
                      "topic_primary": dec["topic_primary"],
                      "topic_secondary": dec.get("topic_secondary", ""),
                      "decision": dec, "article": art,
                      "facts_raw": extracted["facts"],
                      "why_important": extracted["why_important"]})
    stats["no_body_dropped"] = no_body
    print(f"[run] step4: {len(items)} items with facts "
          f"({no_body} kept items dropped: no body text)")

    # ---- Step 5 (check) + Step 6 (Bangla) ----------------------------
    final_items = []
    step5_records = []
    dropped_few_facts = 0
    marked_verify = 0
    for it in items:
        res = step5_check({"id": it["id"], "facts": it["facts_raw"]},
                          it["article"]["body_text"])
        if res["action"] == "drop":
            step5_records.append({"item_id": it["id"], "action": "drop",
                                  "failures": res["failures"],
                                  "facts_kept": res["facts_kept"]})
            dropped_few_facts += 1
            continue
        if res["action"] == "verify":
            marked_verify += 1
        kept_facts = it["facts_raw"][:res["facts_kept"]] \
            if res["facts_kept"] < len(it["facts_raw"]) else it["facts_raw"]
        # The checker drops specific failed facts (by index in failures),
        # not necessarily trailing ones — rebuild the kept set exactly.
        # Drop by fact_index, never by the truncated "fact" label: a
        # fact longer than 80 chars would never match its own label.
        dropped_idx = {f["fact_index"] for f in res["failures"]
                       if f.get("fact_index") is not None}
        kept_facts = [f for i, f in enumerate(it["facts_raw"])
                      if i not in dropped_idx]
        if len(kept_facts) < 2:
            step5_records.append({"item_id": it["id"], "action": "drop",
                                  "failures": res["failures"],
                                  "facts_kept": len(kept_facts)})
            dropped_few_facts += 1
            continue
        rendered = render_bangla(kept_facts, it["topic_primary"])
        final_items.append({
            "id": it["id"],
            # Forecast/proposal headlines carry the source's own
            # hedge ("plan to raise"), never a bare infinitive
            # stating a plan as fact (see _hedge_headline).
            "headline": _hedge_headline(it["headline"], kept_facts),
            "score": it["score"],
            "total_score": it["decision"].get("total_score"),
            "verifiable_facts": it["decision"].get("verifiable_facts"),
            "dimensions": it["decision"].get("dimensions"),
            "topic_primary": it["topic_primary"],
            "topic_secondary": it["topic_secondary"],
            "status": _item_status(kept_facts),
            "facts": kept_facts,
            # Proposal 8: English fact list for every story — same
            # verified facts, rendered in English (glossary-based for
            # Bangla-language articles), quote-checked the same way.
            "facts_en": render_facts_en(kept_facts,
                                         it["article"]["body_text"]),
            "fact_lines": rendered["bangla_lines"],
            "why_important": it["why_important"],
            "why_important_bn": rendered["why_important_bn"],
            "sources": [{"name": it["article"]["source"],
                         "url": it["article"]["url"]}],
            "url": it["article"]["url"],
            "source": it["article"]["source"],
            # Lead image URL (og:image) captured by Step 1 for
            # fetched cluster mains; "" for feed-titled mains (never
            # fetched) and for pages with no og:image. URL only —
            # never a downloaded file.
            "image_url": it["article"].get("image_url", "") or "",
            "date": _pub_date(it["article"].get("published", "")),
            "published": it["article"].get("published", ""),
            "body_text": it["article"]["body_text"],
            "check": res["action"],
        })
        step5_records.append({"item_id": it["id"], "action": res["action"],
                              "failures": res["failures"],
                              "facts_kept": len(kept_facts)})
    # Persisted Step 5 evidence (v2 publish gate check 3 reads this
    # file; a missing file is a FAIL). Re-running Step 5 from
    # re-fetched bodies is not a substitute — it would check
    # different text than the edition was built from.
    _save_json(outdir / f"step5-{date}.json",
               {"date": date, "items": step5_records})
    stats["step5_dropped"] = dropped_few_facts
    stats["step5_verify"] = marked_verify
    stats["final_items"] = len(final_items)
    print(f"[run] step5: {dropped_few_facts} dropped (<2 facts), "
          f"{marked_verify} marked যাচাই করুন, {len(final_items)} items kept")
    print(f"[run] step6: Bangla lines rendered for {len(final_items)} items")

    # ---- Maybe-pool promotion (2026-12-19 story-count repair) ----
    # Convert drops roughly two of three pool items on Bengali
    # composition, so a 55-item keep pool cannot fill a 29-news
    # page (2026-12-19 published 13 stories). When the pool is
    # below 2x the news target, top maybe items (score desc,
    # Bengali-headline first — convertibility preference) go
    # through the same Step 4/5/6 pipeline and join the pool.
    # Page rank keeps keep items first; promoted items fill the
    # page tail and the convert replacement pool. Same checks,
    # no padding.
    import story_config as _sc_pool
    _pool_target = 6 * _sc_pool.news_target(editorial_filled=True)
    if len(final_items) < _pool_target and maybe:
        from maybe_promotion import promote_maybe
        _promoted, _promo_records, _promo_tried = promote_maybe(
            maybe, by_id, _pool_target - len(final_items),
            _hedge_headline, _pub_date,
            exclude_ids={it["id"] for it in final_items})
        final_items.extend(_promoted)
        step5_records.extend(_promo_records)
        _save_json(outdir / f"step5-{date}.json",
                   {"date": date, "items": step5_records})
        stats["maybe_promoted"] = len(_promoted)
        stats["maybe_promotion_tried"] = _promo_tried
        stats["final_items"] = len(final_items)
        print(f"[run] maybe promotion: pool below {_pool_target}, "
              f"promoted {len(_promoted)} maybe items "
              f"({_promo_tried} tried) -> {len(final_items)} items")

    # ---- Editorial slot (Decision 2) ---------------------------------
    editorial_slot = pick_editorial(editorial_articles, date)
    stats["editorial"] = {
        "filled": editorial_slot["item"] is not None,
        "headline": (editorial_slot["item"] or {}).get("headline", ""),
        "reason": editorial_slot["empty_reason"],
    }
    print(f"[run] editorial slot: "
          f"{'filled: ' + stats['editorial']['headline'] if stats['editorial']['filled'] else 'empty (' + stats['editorial']['reason'] + ')'}")

    # ---- Step 7 (daily page; story target from story_config) --------
    # 2026-12-19 expansion: target 30 total stories (29 news + 1
    # editorial), up to 50, floor 12, topic cap scaled. Selection
    # quality is unchanged -- only keep items that survived Step 5,
    # rank order, topic cap, cross-language dedupe. If the pool
    # cannot fill the target the page is simply smaller (honest
    # shortfall in stats, never padding); below the floor the gate
    # fails exactly as before and nirjas-run retries standard.
    import story_config as _sc
    _cfg = _sc.describe()
    _news_target = _sc.news_target(
        editorial_filled=editorial_slot["item"] is not None)
    _topic_cap = _sc.topic_cap(_news_target)
    stats["story_config"] = {**_cfg, "news_target": _news_target,
                             "topic_cap_applied": _topic_cap}
    maybe_items = [{"title": by_id[d["id"]]["title"],
                    "url": by_id[d["id"]]["url"],
                    "source": by_id[d["id"]]["source"]} for d in maybe]
    page = build_page(date, final_items, maybe_items, gk_fact=GK_FACT,
                      editorial=editorial_slot,
                      max_per_topic_n=_topic_cap,
                      max_items=_news_target)
    _save_json(outdir / f"page-{date}.json", page)
    stats["page_items"] = sum(len(v) for v in page["sections"].values())
    stats["page_maybe"] = len(page.get("maybe_items", []))
    stats["page_balance"] = page.get("balance", {})
    stats["page_order"] = [s["id"] for s in
                           page.get("selection_order", [])]
    stats["cross_language_deduped"] = page.get("cross_language_deduped",
                                               [])
    stats["distinct_events"] = page.get("distinct_events",
                                        stats["page_items"])
    # ADR-0008 run-report record: quarantined conflicting-figure
    # groups (figures + sources) and dropped duplicates.
    stats["dedupe_quarantine"] = page.get("dedupe_quarantine", [])
    stats["dedupe_duplicates"] = page.get("dedupe_duplicates", [])
    stats["story_shortfall"] = max(
        0, _news_target - stats["page_items"])
    print(f"[run] step7: page has {stats['page_items']} full items "
          f"(news target {_news_target}, topic cap {_topic_cap}, "
          f"shortfall {stats['story_shortfall']}), "
          f"{stats['page_maybe']} maybe items")

    # ---- Step 8 (questions) ------------------------------------------
    all_qa, all_mcq = [], []
    for it in final_items:
        q = questions_for_item({**it, "checked": True,
                                "source_text": it["body_text"]})
        all_qa.extend(q.get("qa", []))
        all_mcq.extend(q.get("mcq", []))
    # Proposal 9: analytical questions, max 2 per edition, only from
    # score-3 items ON THE PAGE, in page order (selection_order —
    # score desc, then newest first). The gate (check 14) requires
    # analyticals from score-3 PAGE items, and every MCQ must trace
    # to a story in the same edition: drawing from all kept items
    # built a122-aq1 / a070-aq1 in replay 3 from score-3 items the
    # balance cap had deferred off the page. They are NOT SRS cards.
    _page_ids = [s["id"] for s in page.get("selection_order", [])]
    _by_id = {it["id"]: it for it in final_items}
    ranked_items = [_by_id[i] for i in _page_ids if i in _by_id]
    all_analytical = analytical_for_items(ranked_items)
    # Phase 3: data-reasoning MCQs (Bank 2026 first honest step) —
    # same score-3 discipline as analytical, max 2 per edition,
    # never SRS cards, never part of the converted 25 recall MCQs.
    all_reasoning = reasoning_for_items(ranked_items)
    # Phase 4: Bank 2026 Analytical Skill generators (data
    # sufficiency + data interpretation, max 2/edition — built only
    # from a page story's own verified numbers) and Banking
    # Knowledge MCQs (max 2/edition, from the curated base in
    # rules/banking_knowledge.json — real 2026 bank-paper questions).
    # Same discipline: never SRS cards, never part of the converted
    # 25 recall MCQs; the content gate checks both groups (check 16).
    all_bank2026 = bank2026_for_items(ranked_items)
    all_banking = banking_questions(load_kb(), date=date)
    _save_json(outdir / f"questions-{date}.json",
               {"date": date, "qa": all_qa, "mcq": all_mcq,
                "analytical": all_analytical,
                "reasoning": all_reasoning,
                "bank2026": all_bank2026,
                "banking": all_banking})
    stats["qa"] = len(all_qa)
    stats["mcq"] = len(all_mcq)
    stats["analytical"] = len(all_analytical)
    stats["reasoning"] = len(all_reasoning)
    stats["bank2026"] = len(all_bank2026)
    stats["banking"] = len(all_banking)
    stats["facts_en_items"] = sum(
        1 for sec in page["sections"].values() for it in sec
        if it.get("facts_en"))
    print(f"[run] step8: {len(all_qa)} Q&A, {len(all_mcq)} MCQ, "
          f"{len(all_analytical)} analytical, "
          f"{len(all_reasoning)} reasoning, "
          f"{len(all_bank2026)} bank2026, {len(all_banking)} banking; "
          f"facts_en on {stats['facts_en_items']}/{stats['page_items']} "
          f"page items")

    # ---- Step 9 (SRS cards) ------------------------------------------
    # The returned QA/MCQ dicts already carry "checked": true (Step 8
    # sets it only when the source quote is verified verbatim).
    cards = build_cards(all_qa + all_mcq, date)
    _save_json(outdir / f"srs-{date}.json", cards)
    stats["srs_cards"] = len(cards.get("cards", []))
    print(f"[run] step9: {stats['srs_cards']} SRS cards")

    # ---- Step 10 (vocabulary) ----------------------------------------
    # Deterministic extraction from the kept articles' fact lists;
    # revision words come from the previous editions' word lists
    # (last v2 dry-run vocab, else the v1 editions dir).
    # Phase 3: prefer page stories as the word/phrase source, so
    # the words attach to a story's vocabulary section (see
    # build_vocab's page_ids — non-page hits stay as backfill).
    _page_ids = [e["id"] for e in page.get("selection_order", [])]
    vocab = build_vocab(final_items, date, runs_dir=HERE / "runs",
                        editions_dir=HERE.parent / "editions",
                        page_ids=_page_ids)
    _save_json(outdir / f"vocab-{date}.json", vocab)
    stats["vocab"] = vocab["stats"]
    print(f"[run] step10: {len(vocab['words'])} words, "
          f"{len(vocab['phrases'])} phrases, "
          f"{len(vocab['revision_words'])} revision words"
          + (" (SHORT: %s)" % vocab["stats"] if vocab["stats"]["short_words"]
             or vocab["stats"]["short_phrases"]
             or vocab["stats"]["short_revision"] else ""))

    # ---- Persist final items (2026-11-15, converter support) ------------
    # convert_to_app.py reads this file for Bangla structured facts,
    # why_important_bn and body text (e.g. a second phrase-example
    # sentence). The converter works without it (fallbacks), but the
    # 15 Nov run predates this line, so that run has no items file.
    _save_json(outdir / f"items-{date}.json",
               {"date": date, "items": final_items})
    print(f"[run] final items written: {outdir}/items-{date}.json "
          f"({len(final_items)} items)")

    # ---- Content gate (Phase 3) --------------------------------------
    # Checks every number/date/claim in the page stories and every
    # MCQ against the quoted source lines (Edition 20 GDP
    # regression). Written here so publish_v2.py check 16 can read
    # it; a failure does NOT stop the pipeline — it stops the
    # edition at the human gate (check 16 fails, no auto-publish).
    from content_gate import check_edition as _content_gate
    _cg = _content_gate(outdir, date)
    stats["content_gate"] = {
        "passed": _cg["passed"],
        "items_checked": _cg["items_checked"],
        "mcqs_checked": _cg["mcqs_checked"],
        "failures": len(_cg["failures"]),
    }
    print(f"[run] content gate: {_cg['items_checked']} items, "
          f"{_cg['mcqs_checked']} MCQs, {len(_cg['failures'])} failures"
          + (" (see content-gate-%s.json)" % date
             if _cg["failures"] else " — passed"))

    # ---- Cross-source advisory (2026-12-19, adopt-list #1) ----------
    # Advisory only: per-story corroborated/conflict/single-source
    # against the day's collected batch. Never blocks, never
    # changes a gate verdict; failure here is recorded, not fatal.
    try:
        import cross_source as _cs
        _page_items = [_by_id[i] for i in stats.get("page_order", [])
                       if i in _by_id]
        _evidence = list(by_id.values()) + editorial_articles
        _xs = _cs.check_edition(_page_items, _evidence)
        _xs["date"] = date
        _save_json(outdir / f"cross-source-{date}.json", _xs)
        stats["cross_source"] = _xs["summary"]
        print(f"[run] cross-source advisory: {_xs['summary']} "
              "(advisory only, never blocks)")
    except Exception as exc:  # advisory must never break the edition
        stats["cross_source"] = {"error": str(exc)}
        print(f"[run] cross-source advisory failed (non-fatal): {exc}")

    # ---- Learning loop (Phase 4) -------------------------------------
    # Re-verify every seeded correction against the current code:
    # each correction names its regression test, and the loop runs
    # it and records pass/fail in the run dir. A correction whose
    # test goes red is reported in stats (and in the proof), never
    # silently dropped. The loop never changes a decision on its
    # own — it only verifies that past corrections still hold.
    try:
        from learning_loop import verify_all as _ll_verify
        _ll = _ll_verify(outdir)
        stats["learning_loop"] = _ll
        print(f"[run] learning loop: {_ll['passed']}/{_ll['checked']} "
              f"corrections re-verified"
              + ("" if not _ll["failed"] else
                 " — FAILED: " + ", ".join(_ll["failed"])))
    except Exception as exc:  # noqa: BLE001 - a loop failure is
        # reported, never fatal to the edition: the corrections
        # themselves are still on record in learning_corrections.json.
        stats["learning_loop"] = {"checked": 0, "passed": 0,
                                  "failed": [], "error": str(exc)}
        print(f"[run] learning loop: could not run ({exc})")

    # ---- Route-health persistence (P0 check 18) -------------------------
    # Fresh collect sets stats.route_health from collector meta; cached
    # and fallback paths never did (report showed None). Derive from
    # sources-<date>.json when absent and always write the file the
    # gate checks, so presence is a real signal, not a path accident.
    try:
        if not stats.get("route_health"):
            _src_doc = _load_json(outdir / f"sources-{date}.json")
            from step1_collect import _route_health_summary as _rhs
            stats["route_health"] = _rhs(_src_doc.get("sources", {}))
        _rh = stats.get("route_health") or {}
        _save_json(outdir / f"route-health-{date}.json",
                   {"date": date, "summary": _rh,
                    "records": _rh.get("records", [])
                    if isinstance(_rh, dict) else []})
    except Exception as exc:  # recorded, gate check 18 will judge
        stats.setdefault("route_health", {"error": str(exc)})

    # ---- Edition file --------------------------------------------------
    edition = {"date": date, "engine": engine_label,
               "contract_version": 1,
               "stats": stats,
               "page": page, "qa": all_qa, "mcq": all_mcq,
               "analytical": all_analytical,
               "reasoning": all_reasoning,
               "bank2026": all_bank2026,
               "banking": all_banking,
               "srs_cards": stats["srs_cards"], "vocab": vocab}
    if fallback:
        edition["fallback"] = dict(fallback)
    _save_json(outdir / f"edition-{date}.json", edition)
    print(f"[run] edition written: {outdir}/edition-{date}.json")
    return stats


def main():
    ap = argparse.ArgumentParser(description="Nirjas engine v2 dry run")
    ap.add_argument("--date", required=True, help="edition date YYYY-MM-DD")
    ap.add_argument("--fresh", action="store_true",
                    help="re-collect Step 1 instead of reusing the batch")
    ap.add_argument("--collect-attempts", type=int, default=3,
                    help="collection retries on transient failure (default 3)")
    ap.add_argument("--story-target", type=int, default=None,
                    help="total stories incl. editorial (default: "
                         "story_config, 30; 15 = pre-expansion shape)")
    ap.add_argument("--outdir", default="",
                    help="run dir (default runs/<date>); a scratch "
                         "dir for replay/proof runs. With --outdir "
                         "and no --fresh, articles/clusters/bodies "
                         "cache are read from that dir.")
    args = ap.parse_args()
    if args.story_target is not None:
        os.environ["NIRJAS_STORY_TARGET"] = str(args.story_target)
    if args.outdir:
        outdir = Path(args.outdir)
        outdir.mkdir(parents=True, exist_ok=True)
        if args.fresh:
            raise SystemExit("--outdir with --fresh is not supported: "
                             "fresh collection writes runs/<date>; "
                             "copy articles/clusters/bodies-cache "
                             "into the scratch dir and replay")
        articles = _load_json(
            outdir / f"articles-{args.date}.json")["articles"]
        clusters_path = outdir / f"clusters-{args.date}.json"
        clusters = (_load_json(clusters_path)["clusters"]
                    if clusters_path.exists() else None)
        stats = run_from_articles(args.date, articles, clusters, outdir)
    else:
        stats = run(args.date, fresh=args.fresh,
                    collect_attempts=args.collect_attempts)
    print(json.dumps(stats, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
