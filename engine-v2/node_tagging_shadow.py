#!/usr/bin/env python3
"""SHADOW ONLY: syllabus node_ids[] tagging + knowledge_map emission.

Flag: NIRJAS_NODE_TAGGING_SHADOW (default OFF). Nothing in the live
path imports this module. It exists to prove, on cached editions,
that stories/MCQs can carry taxonomy node_ids[] and an honest
knowledge_map before any promotion decision (ADR-0007).

Tagging: deterministic keyword evidence against
docs/taxonomy/{bcs,bank}.json, reusing p1_features term patterns
(EN word-boundary, BN start-boundary). Headline hits weigh 3,
lead/summary hits 1. A node is emitted only with a headline hit or
>=3 lead hits (same anchoring rule as P1 NodeMatcher.assign), so a
passing mention cannot claim a story. Weak evidence abstains:
node_ids stays empty rather than forcing a tag. Crime/trivia hard
negatives abstain unless an instrument/institution term is present.

knowledge_map: built ONLY from material already in the edition —
learning_module extra_knowledge terms, institutions, topic_gk
distinctions/tables, study_brief lesson. Every node carries its
source string; edges are related_term unless the data itself says
more (distinctions). Fewer than 3 sourced nodes -> abstain (None),
never decoration. Shape matches app KnowledgeMap.fromJson:
{nodes:[{id,label_bn,label_en,kind,detail_bn,source}],
 edges:[{from,to,label_bn,kind}]}.
"""
import os
import re
import unicodedata

import p1_features

FLAG = "NIRJAS_NODE_TAGGING_SHADOW"
SCHEMA = "node-tagging-shadow/1"
MAX_NODES = 3
MIN_SECONDARY_RATIO = 0.5

_CRIME = p1_features._CRIME
_INSTRUMENT = p1_features._INSTRUMENT

# Shadow-only lexicon adjustments. Taxonomy files are NOT edited:
# P1 live selection reads them, and changing them the night before
# rollout would need its own proof. Promotion merges these into
# taxonomy with a re-run of P1 benchmark + convert proof.
GENERIC_STOP = {  # node -> terms too generic to claim a story
    "BD-GEO": {"district", "জেলা", "upazila", "উপজেলা", "river",
               "নদী"},
    "SPORT": {"record", "রেকর্ড"},
    "PEOPLE": {"died", "মৃত্যু", "মারা গেছেন", "death toll"},
    "BD-ENV": {"death toll"},
    "SCI-LIFE": {"solar"},
}
SUPPLEMENT = {  # node -> extra evidence terms (EN + BN)
    "BD-TRADE": ["trade deal", "trade deals", "বাণিজ্য চুক্তি"],
    "BNK-MARKET": ["issuing bonds", "bond issue", "বন্ড ইস্যু"],
    "BD-BANK": ["bank deposits", "bank deposit", "ব্যাংক আমানত",
                "school banking"],
    "BD-NATL": ["liberation war", "মুক্তিযুদ্ধ", "victory day",
                "বিজয় দিবস"],
    "BD-ETHICS": ["human rights", "মানবাধিকার", "prison conditions",
                  "কারাগার"],
    "INT-ORG": ["veto", "ভেটো", "peacekeepers", "শান্তিরক্ষী",
                "un peacekeeping"],
    "BD-AGRI": ["pesticide", "কীটনাশক"],
    "BD-EDU": ["stipend", "stipends", "উপবৃত্তি", "students",
               "শিক্ষার্থী"],
    "BD-JUD": ["human trafficking", "মানব পাচার", "new law",
               "নতুন আইন"],
    "BD-ELECT": ["local elections", "স্থানীয় নির্বাচন"],
    "ICT-DIGITAL": ["electric vehicle", "ev market", "বৈদ্যুতিক যান"],
    "BD-ENV": ["air pollution", "বায়ুদূষণ", "poison in the air"],
    "INT-REL": ["immigration", "অভিবাসন"],
}


def enabled(env=None):
    return (env or os.environ).get(FLAG, "0") == "1"


def _norm(text):
    return p1_features._norm(text or "")


def _evidence(field, text, terms):
    """Distinct term hits with spans in the normalised field text."""
    norm_text = _norm(text)
    hits = []
    for term in terms:
        t = _norm(term)
        if not t:
            continue
        m = p1_features._term_pattern(t).search(norm_text)
        if m:
            hits.append({"field": field, "term": term,
                         "span": [m.start(), m.end()]})
    return hits


class NodeTagger:
    """Multi-node tagger over one taxonomy profile."""

    def __init__(self, profile="bcs", nodes=None):
        self.profile = profile
        self.nodes = nodes or p1_features.load_taxonomy(profile)

    def tag_text(self, headline, lead=""):
        """Return list of {id, confidence, score, evidence} (<=3),
        best first; [] when evidence is weak (abstain)."""
        scored = []
        for node in self.nodes:
            kw = node.get("keywords", {}) or {}
            stop = GENERIC_STOP.get(node["id"], set())
            terms = [t for t in list(kw.get("en", [])) +
                     list(kw.get("bn", [])) +
                     SUPPLEMENT.get(node["id"], [])
                     if _norm(t) not in {_norm(s) for s in stop}]
            head = _evidence("headline", headline, terms)
            body = _evidence("lead", lead, terms)
            if not head and len(body) < 3:
                continue
            score = 3.0 * len(head) + min(len(body), 4)
            scored.append((score, node, head + body[:4]))
        if not scored:
            return []
        # Hard negative: crime/accident with no instrument/institution
        # is not syllabus material; abstain rather than tag BD-JUD etc.
        text = _norm((headline or "") + " " + (lead or ""))
        if p1_features._hits(text, _CRIME) and \
                not p1_features._hits(text, _INSTRUMENT):
            return []
        scored.sort(key=lambda x: -x[0])
        top = scored[0][0]
        out = []
        for score, node, ev in scored[:MAX_NODES]:
            if out and score < max(3.0, MIN_SECONDARY_RATIO * top):
                break
            out.append({
                "id": node["id"],
                "confidence": round(score / (score + 3.0), 3),
                "score": score,
                "evidence": ev,
            })
        return out

    def tag_story(self, story, bn_story=None):
        lead = " ".join(filter(None, [
            story.get("summary"), story.get("one_liner"),
            story.get("exam_relevance")]))
        headline = story.get("headline") or ""
        if bn_story and bn_story.get("headline"):
            headline = headline + " " + bn_story["headline"]
            lead = lead + " " + (bn_story.get("summary") or "")
        return self.tag_text(headline, lead)

    def tag_mcq(self, mcq, story_tags_by_id):
        """CA MCQs inherit their source story's tags (evidence:
        source). Vocabulary/Phrase MCQs abstain: the taxonomy is
        news-servable nodes only, language has no node — inventing
        one would break stable IDs. Others match on stem+answer."""
        src = mcq.get("source")
        if mcq.get("section") == "Current Affairs" and \
                src in story_tags_by_id:
            return [dict(t, evidence=[{"field": "source_story",
                                        "term": src}])
                    for t in story_tags_by_id[src]]
        if mcq.get("section") in ("Vocabulary", "Phrases"):
            return []
        opts = mcq.get("options") or {}
        answer = opts.get(mcq.get("correct"), "") \
            if isinstance(opts, dict) else ""
        return self.tag_text(mcq.get("question") or "", answer)


def _slug(text, i):
    s = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize(
        "NFC", text or "").lower()).strip("-")
    return s[:40] or "node-%d" % i


def build_knowledge_map(story, bn_story=None):
    """Honest knowledge_map from edition material only, or None.

    Nodes: extra_knowledge terms (concept), institutions
    (institution), topic_gk distinction pair (concept x2).
    Centre node: the story itself (BN headline when available).
    Edges: centre->node related_term; distinction pair edge
    labelled পার্থক্য. Every node keeps its source string.
    """
    lm = story.get("learning_module") or {}
    tg = lm.get("topic_gk") if isinstance(lm.get("topic_gk"), dict) \
        else {}
    nodes, edges, seen = [], [], set()

    centre_label = (bn_story or {}).get("headline") or \
        story.get("headline") or ""
    centre = {"id": "story", "label_bn": centre_label,
              "label_en": story.get("headline") or "",
              "kind": "event", "detail_bn": (bn_story or {}).get(
                  "summary") or story.get("one_liner") or ""}
    nodes.append(centre)

    def add(label, kind, detail, source, label_en=None):
        key = _norm(label)
        if not label or key in seen or len(label) > 80:
            return None
        seen.add(key)
        nid = _slug(label_en or label, len(nodes))
        while any(n["id"] == nid for n in nodes):
            nid += "-x"
        node = {"id": nid, "label_bn": label, "kind": kind,
                "detail_bn": detail or "", "source": source or ""}
        if label_en:
            node["label_en"] = label_en
        nodes.append(node)
        edges.append({"from": "story", "to": nid,
                      "label_bn": "সম্পর্কিত", "kind": "related_term"})
        return nid

    for term in lm.get("extra_knowledge") or []:
        if isinstance(term, dict):
            add(term.get("term"), "concept", term.get("meaning"),
                term.get("source"), label_en=term.get("full_name"))
    for inst in lm.get("institutions") or []:
        if isinstance(inst, dict):
            add(inst.get("name"), "institution", inst.get("role"),
                inst.get("source"), label_en=inst.get("full_name"))
    for dist in tg.get("distinctions") or []:
        if isinstance(dist, dict):
            a = add(dist.get("a"), "concept",
                    " ".join(dist.get("points") or [])[:300],
                    (tg.get("sources") or [{}])[0].get("name", ""))
            b = add(dist.get("b"), "concept", "",
                    (tg.get("sources") or [{}])[0].get("name", ""))
            if a and b:
                edges.append({"from": a, "to": b,
                              "label_bn": "পার্থক্য",
                              "kind": "related_term"})
    brief = story.get("study_brief") or {}
    lesson = brief.get("lesson") or {}
    if lesson.get("publisher"):
        add(lesson["publisher"], "institution",
            (lesson.get("bn") or {}).get("answer", ""),
            lesson.get("url", ""), label_en=lesson["publisher"])

    if len(nodes) < 4:  # centre + <3 sourced nodes: abstain
        return None
    return {"nodes": nodes[:9], "edges": edges[:12]}


def shadow_annotate(edition, bn_edition=None, profile="bcs"):
    """Return (annotated copy counts) without mutating input."""
    import copy
    ed = copy.deepcopy(edition)
    bn_by_id = {}
    if bn_edition:
        raw = bn_edition.get("stories") or {}
        if isinstance(raw, dict):
            bn_by_id = raw
        else:
            bn_by_id = {s.get("id"): s for s in raw}
    tagger = NodeTagger(profile)
    story_tags = {}
    km = 0
    for story in ed.get("stories", []):
        bn = bn_by_id.get(story.get("id"))
        tags = tagger.tag_story(story, bn)
        story_tags[story.get("id")] = tags
        story["node_ids"] = [t["id"] for t in tags]
        story["node_tags"] = tags
        kmap = build_knowledge_map(story, bn)
        if kmap:
            story["knowledge_map"] = kmap
            km += 1
    for mcq in ed.get("mcqs", []):
        tags = tagger.tag_mcq(mcq, story_tags)
        mcq["node_ids"] = [t["id"] for t in tags]
        mcq["node_tags"] = tags
    return ed, {"knowledge_map": km}
