#!/usr/bin/env python3
"""Master Architect production slice (ADR-0008, 2026-12-20).

Promoted from master_architect_shadow.py after Dec 17-20 replay:
1. Source-authority tiers, blended into P1 sorting at the strongest
   non-degrading weight (benchmark: dominant authority degrades the
   autonomous composite and halves corroboration; see ADR-0008).
2. Fingerprint-first + TF-IDF within-day dedupe with a conflicting-
   figure QUARANTINE state: same-event stories whose headlines carry
   different figures for the same metric (killed/injured/...) are all
   excluded from the edition and logged with both figures/sources;
   the next pool story replaces them. Never a silent drop, never a
   published conflicting toll.
3. Power Word candidate feeder for Step 10: syllabus nouns extracted
   from story text, fed into the existing word gate UNCHANGED
   (exam_hits>0 keep / TOP_1500 kill / TOP_3000 demote rules /
   family rule / example >= 8 real words / reuse >= 14d). The feeder
   only re-ranks gate-passing bank words; it invents no meanings, so
   a candidate with no bank entry (no curated BN meaning/definition)
   can never be selected.
4. Information-density soft penalty, node-relative, law/policy
   protected. Never a purge gate.
5. SRS: fixed 7/30 missed-card rule maintained; the forgetting-curve
   schedule is discarded (ADR-0008: +41% review load, benefit
   unproven without learner data).

Stdlib only, deterministic, no network. Rollback flags (all read at
call time): NIRJAS_AUTHORITY_WEIGHT (default 0.15, 0 = incumbent),
NIRJAS_DENSITY_PENALTY (default 0.02, 0 = off),
NIRJAS_DEDUPE_QUARANTINE (default 1, 0 = off),
NIRJAS_POWER_WORDS (default 1, 0 = off).
"""
import math
import os
import re
import unicodedata
from collections import Counter, defaultdict

# --- flags ---------------------------------------------------------------
DEFAULT_AUTHORITY_WEIGHT = 0.15
DEFAULT_DENSITY_PENALTY = 0.02


def _float_flag(name, default):
    try:
        return float(os.environ.get(name, str(default)))
    except ValueError:
        return default


def authority_weight():
    return max(0.0, min(1.0, _float_flag(
        "NIRJAS_AUTHORITY_WEIGHT", DEFAULT_AUTHORITY_WEIGHT)))


def density_penalty():
    return max(0.0, min(0.10, _float_flag(
        "NIRJAS_DENSITY_PENALTY", DEFAULT_DENSITY_PENALTY)))


def dedupe_enabled():
    return os.environ.get("NIRJAS_DEDUPE_QUARANTINE", "1") != "0"


def power_words_enabled():
    return os.environ.get("NIRJAS_POWER_WORDS", "1") != "0"


# --- 1. Authority tiers (values from the shadow measurement) -------------
OFFICIAL = ("gov.bd", "bb.org.bd", "bpsc", "bangladesh bank", "gazette",
            "world bank", "imf", "adb", "who", "united nations", "un.org",
            "supreme court", "dse", "ministry")
ESTABLISHED = ("prothom alo", "daily star", "business standard", "tbs",
               "dhaka tribune", "bdnews24", "new age", "financial express",
               "unb", "bss", "ittefaq", "samakal", "bonik barta")
AGGREGATOR = ("bing", "google news", "news.google")


def authority_tier(source_name="", url=""):
    s = ((source_name or "") + " " + (url or "")).lower()
    if any(k in s for k in AGGREGATOR):
        return ("aggregator", 0.40)
    if any(k in s for k in OFFICIAL):
        return ("official", 1.00)
    if any(k in s for k in ESTABLISHED):
        return ("established", 0.85)
    return ("other", 0.65)


def article_authority(article):
    """(tier, value) for an article/item dict. Max over sources."""
    vals = []
    if article.get("source") or article.get("url"):
        vals.append(authority_tier(article.get("source", ""),
                                   article.get("url", "")))
    for src in article.get("sources", []) or []:
        vals.append(authority_tier(
            src.get("publication") or src.get("name", ""),
            src.get("url", "")))
    if not vals:
        return ("aggregator", 0.40)
    return max(vals, key=lambda t: t[1])


def blend_authority(score, authority, weight=None):
    """P1 sort score with authority as a strong-but-calibrated term.

    weight=0 returns the incumbent score exactly (rollback identity).
    Dominant weights (>=0.5, authority the primary factor) were
    benchmarked and degrade held-out composite/corroboration; the
    shipped default is the strongest non-degrading weight.
    """
    w = authority_weight() if weight is None else weight
    if w <= 0:
        return score
    return (1.0 - w) * score + w * authority


# --- 4. Information density ----------------------------------------------
CLICKBAIT = ("shocking", "you won't believe", "secret", "amazing",
             "viral", "must see", "dead snake")
# Law/policy nodes are number-poor by nature and high BCS value
# (Dec 20 trafficking-law story, density 14.57): never penalised.
PROTECTED_NODES = frozenset(
    {"BD-CONST", "BD-JUD", "BD-GOV", "BD-ETHICS"})
_INSTRUMENT_RE = re.compile(
    r"\b(law|ordinance|policy|constitution|legislation|act|bill)\b"
    r"|আইন|অধ্যাদেশ|নীতি|সংবিধান|বিল", re.IGNORECASE)


def density_score(story):
    text = (story.get("headline") or story.get("title") or "") + " " \
        + (story.get("summary") or "")
    words = max(len(text.split()), 1)
    numbers = len(re.findall(r"\d[\d,\.]*%?", text))
    entities = len(re.findall(
        r"\b[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,})*", text))
    facts = len(story.get("key_facts") or []) \
        + (1 if story.get("exam_facts") else 0)
    click = sum(1 for c in CLICKBAIT if c in text.lower())
    raw = (numbers * 2 + entities + facts * 2) / words * 100
    return round(raw - click * 3, 2)


def apply_density_penalty(candidates, penalty=None):
    """Node-relative soft penalty, in place on candidate dicts.

    Each candidate needs score/node_id/density/title. Only candidates
    below their own node's median density (nodes with >=5 candidates)
    lose up to `penalty` points, scaled by relative shortfall.
    Protected law/policy nodes and instrument headlines never lose
    points. penalty=0 is an exact no-op (rollback identity).
    Returns {article_id: penalty_applied} for the run report.
    """
    cap = density_penalty() if penalty is None else penalty
    applied = {}
    if cap <= 0:
        return applied
    by_node = defaultdict(list)
    for cand in candidates:
        if not cand.get("hard_rejects") and cand.get("node_id"):
            by_node[cand["node_id"]].append(cand.get("density", 0.0))
    medians = {}
    for node, vals in by_node.items():
        if len(vals) >= 5:
            svals = sorted(vals)
            mid = len(svals) // 2
            medians[node] = (svals[mid] if len(svals) % 2
                             else (svals[mid - 1] + svals[mid]) / 2.0)
    for cand in candidates:
        if cand.get("hard_rejects"):
            continue
        node = cand.get("node_id")
        if node in PROTECTED_NODES:
            continue
        if _INSTRUMENT_RE.search(cand.get("title") or ""):
            continue
        median = medians.get(node)
        density = cand.get("density", 0.0)
        if not median or density >= median:
            continue
        cut = cap * min(1.0, (median - density) / median)
        cand["score"] = max(0.0, cand["score"] - cut)
        cand["density_penalty"] = round(cut, 6)
        applied[cand.get("article_id", "")] = round(cut, 6)
    return applied


# --- 2. Dedupe + conflicting-figure quarantine ---------------------------
STOP = frozenset(
    "the a an and or of to in on for with as at by from is are was were "
    "be been it its this that after over amid says said will has have "
    "had not but".split())
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

# Thresholds justified on Dec 17-20 (ADR-0008): the one borderline
# false-positive pair (Dec 19 police-arrest stories, cosine 0.309)
# carries no same-metric figure conflict and sits below the duplicate
# threshold, so it is untouched; the Dec 20 stipend duplicate (0.438)
# clears the duplicate threshold; the Dec 20 clash tolls (0.346 /
# 0.319, killed 5 vs 7 vs 4) clear the conflict threshold with a
# same-metric figure conflict.
CONFLICT_COSINE = 0.30
DUPLICATE_COSINE = 0.40

_METRICS = (
    ("killed", ("killed", "dead", "death toll", "deaths", "নিহত")),
    ("injured", ("injured", "hurt", "wounded", "আহত")),
    ("arrested", ("arrested", "detained", "গ্রেপ্তার", "আটক")),
)


def _norm(text):
    return unicodedata.normalize("NFC", text or "").translate(
        _BN_DIGITS).lower()


def _tokens(text):
    return [t for t in re.findall(r"[a-z]{3,}|[\u0980-\u09ff]{3,}",
                                  _norm(text)) if t not in STOP]


def metric_figures(headline):
    """{metric: value} from a headline: number adjacent to a metric
    word (either order, within 4 tokens). Headline only — body text
    legitimately carries several figures for one metric."""
    text = _norm(headline)
    out = {}
    for metric, words in _METRICS:
        for word in words:
            for m in re.finditer(re.escape(word), text):
                best = None
                for nm in re.finditer(r"\d[\d,]*", text):
                    raw = nm.group(0).replace(",", "")
                    if re.fullmatch(r"(?:19|20)\d\d", raw):
                        continue
                    dist = min(abs(nm.start() - m.end()),
                               abs(m.start() - nm.end()))
                    if dist <= 30 and (best is None
                                       or dist < best[0]):
                        best = (dist, int(raw))
                if best is not None:
                    out.setdefault(metric, best[1])
                    break
            if metric in out:
                break
    return out


def _tfidf_vectors(docs):
    n = len(docs)
    df = Counter()
    tfs = []
    for doc in docs:
        counts = Counter(_tokens(doc))
        tfs.append(counts)
        for term in counts:
            df[term] += 1
    vecs = []
    for counts in tfs:
        vec = {t: (1 + math.log(f)) * (1.0 + math.log((n + 1) / (df[t] + 1)))
               for t, f in counts.items()}
        norm = math.sqrt(sum(x * x for x in vec.values())) or 1.0
        vecs.append({t: x / norm for t, x in vec.items()})
    return vecs, df


def _cosine(a, b):
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())


def _item_text(item):
    parts = [item.get("headline") or item.get("title") or "",
             item.get("summary") or ""]
    for fact in item.get("facts_en", []) or []:
        parts.append(fact.get("quote", ""))
    for fact in item.get("facts", []) or []:
        if isinstance(fact, dict):
            parts.append(fact.get("quote", ""))
    return " ".join(p for p in parts if p)


def _item_source(item):
    if item.get("source"):
        return item["source"]
    sources = item.get("sources") or []
    if sources:
        return sources[0].get("name") or sources[0].get(
            "publication", "")
    return ""


def analyse_duplicates(items):
    """Fingerprint-first neighbour dedupe over ranked candidate items.

    Items are in rank order (best first). Fingerprint neighbours share
    a rare headline token (df<=3) or >=2 distinctive headline tokens;
    TF-IDF cosine is computed only for neighbours. Returns:
      quarantine: [{ids, metric, figures:{id:value}, sources, pairs}]
                  same-event conflicting figures — ALL excluded.
      duplicates: [{id, duplicate_of, cosine}] lower-ranked duplicate
                  of a kept story (no figure conflict).
      pairs: every neighbour pair at/above the conflict threshold,
             with its disposition (audit trail / FP measurement).
    """
    n = len(items)
    if n < 2:
        return {"quarantine": [], "duplicates": [], "pairs": []}
    headlines = [it.get("headline") or it.get("title") or ""
                 for it in items]
    vecs, _df = _tfidf_vectors([_item_text(it) for it in items])
    head_tokens = [set(_tokens(h)) for h in headlines]
    token_df = Counter()
    for toks in head_tokens:
        for tok in toks:
            token_df[tok] += 1
    figures = [metric_figures(h) for h in headlines]

    pairs = []
    conflict_edges = []
    duplicate_of = {}
    for i in range(n):
        for j in range(i + 1, n):
            shared = head_tokens[i] & head_tokens[j]
            rare = [t for t in shared if token_df[t] <= 3]
            if not rare and len(shared) < 2:
                continue            # not fingerprint neighbours
            cosine = _cosine(vecs[i], vecs[j])
            if cosine < CONFLICT_COSINE:
                continue
            conflicts = {}
            for metric in set(figures[i]) & set(figures[j]):
                if figures[i][metric] != figures[j][metric]:
                    conflicts[metric] = (figures[i][metric],
                                         figures[j][metric])
            record = {
                "a": items[i].get("id"), "b": items[j].get("id"),
                "cosine": round(cosine, 3),
                "shared_tokens": sorted(shared)[:8],
                "conflicts": {k: list(v) for k, v in conflicts.items()},
                "a_headline": headlines[i][:100],
                "b_headline": headlines[j][:100],
            }
            if conflicts:
                record["disposition"] = "quarantine"
                conflict_edges.append((i, j, conflicts))
            elif cosine >= DUPLICATE_COSINE:
                record["disposition"] = "duplicate"
                duplicate_of.setdefault(j, i)
            else:
                record["disposition"] = "advisory"
            pairs.append(record)

    # Quarantine groups: union-find over conflict edges, so a third
    # story conflicting with either member (Dec 20 toll 4 vs 5/7)
    # is quarantined with the group, never published alone.
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j, _c in conflict_edges:
        parent[find(i)] = find(j)
    groups = defaultdict(list)
    for i, j, _c in conflict_edges:
        for x in (i, j):
            if x not in groups[find(x)]:
                groups[find(x)].append(x)
    quarantine = []
    quarantined_idx = set()
    for members in groups.values():
        members = sorted(members)
        quarantined_idx.update(members)
        metrics = {}
        for i, j, conflicts in conflict_edges:
            if i in members:
                for metric, (va, vb) in conflicts.items():
                    metrics.setdefault(metric, {})[
                        items[i].get("id")] = va
                    metrics[metric][items[j].get("id")] = vb
        quarantine.append({
            "ids": [items[m].get("id") for m in members],
            "state": "QUARANTINE",
            "reason": "same-event conflicting figures",
            "figures": metrics,
            "sources": {items[m].get("id"): _item_source(items[m])
                        for m in members},
            "headlines": {items[m].get("id"): headlines[m][:100]
                          for m in members},
        })
    duplicates = [{
        "id": items[j].get("id"),
        "duplicate_of": items[i].get("id"),
        "cosine": next((p["cosine"] for p in pairs
                        if p["a"] == items[i].get("id")
                        and p["b"] == items[j].get("id")), None),
        "headline": headlines[j][:100],
        "source": _item_source(items[j]),
    } for j, i in sorted(duplicate_of.items())
        if j not in quarantined_idx and i not in quarantined_idx]
    return {"quarantine": quarantine, "duplicates": duplicates,
            "pairs": pairs}


def quarantined_ids(analysis):
    out = set()
    for group in analysis.get("quarantine", []):
        out.update(group["ids"])
    return out


# --- 3. Power Word feeder -------------------------------------------------
PRO_SUFFIX = ("tion", "sion", "ment", "ness", "ity", "ance", "ence",
              "ship", "cracy", "nomy")
PROPER = frozenset(
    "bangladesh dhaka india pakistan america china russia europe asia "
    "december november january february october september august".split())
# Syllabus-noun stems the extractor must surface when present in story
# text (BCS/Bank governance/law/economy vocabulary). Prioritisation
# only; the word gate still decides KEEP/DEMOTE/KILL.
SYLLABUS_NOUNS = frozenset(
    "constitution encroachment legislation enforcement misinformation "
    "ordinance tribunal verdict jurisdiction amendment ratification "
    "sovereignty accountability transparency corruption inflation "
    "remittance disbursement allocation procurement infrastructure "
    "urbanisation malnutrition immunisation literacy enrolment "
    "deforestation salinity embankment irrigation fertiliser "
    "monetary fiscal deficit revenue expenditure subsidy tariff "
    "embargo sanction diplomacy mediation arbitration litigation "
    "prosecution conviction acquittal detention surveillance "
    "censorship referendum manifesto coalition opposition incumbent "
    "bureaucracy nepotism patronage decentralisation devolution".split())


def power_word_candidates(items, bank_words=(), gate_outcomes=None,
                          exam_hits=None, limit=60):
    """Ranked Power Word candidates from story text (verbatim context).

    A candidate is only *feedable* when it already has a curated bank
    entry (meaning/definition exist — never invented here) and the
    existing gate does not block it. `gate_pass` records that verdict
    for measurement; build_vocab re-applies the full gate unchanged.
    """
    gate_outcomes = gate_outcomes or {}
    exam_hits = exam_hits or {}
    bank = {w.lower() for w in bank_words}
    freq = Counter()
    cap = Counter()
    ctx = {}
    for item in items:
        text = item.get("body_text") or ""
        quotes = " ".join(
            f.get("quote", "") for f in item.get("facts", []) or []
            if isinstance(f, dict))
        for sent in re.split(r"(?<=[.!?])\s+", quotes + " " + text):
            sent = " ".join(sent.split())
            if len(sent.split()) < 8:
                continue            # example floor: >=8 real words
            for raw in re.findall(r"[A-Za-z]{7,}", sent):
                word = raw.lower()
                if raw[0].isupper():
                    cap[word] += 1
                if word in STOP or word in PROPER:
                    continue
                freq[word] += 1
                ctx.setdefault(word, (sent, item.get("headline", ""),
                                      _item_source(item)))
    out = []
    for word, count in freq.items():
        if cap[word] >= count:
            continue                # proper-noun dominated
        sent, headline, source = ctx[word]
        syllabus = word in SYLLABUS_NOUNS
        score = count + (3 if syllabus else 0) \
            + (2 if word.endswith(PRO_SUFFIX) else 0) \
            + (2 if exam_hits.get(word, 0) > 0 else 0) \
            + min(len(word), 12) / 12.0
        outcome = gate_outcomes.get(word)
        gate_pass = word in bank and outcome not in ("DEMOTE", "KILL")
        out.append({
            "word": word, "score": round(score, 2), "freq": count,
            "syllabus_noun": syllabus,
            "exam_hits": exam_hits.get(word, 0),
            "in_bank": word in bank, "gate_outcome": outcome,
            "gate_pass": gate_pass,
            "source_sentence": sent, "source_headline": headline,
            "source_publication": source,
        })
    out.sort(key=lambda c: (-c["score"], c["word"]))
    return out[:limit]
