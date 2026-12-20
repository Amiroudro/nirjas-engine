"""Master Architect shadow slice (2026-12-20). SHADOW ONLY, flag OFF.

Local, free, stdlib equivalents of the Master Architect brief:
1. source-authority tiers + TF-IDF cosine dedupe (no Pinecone)
2. Power Word extractor (exam+workplace English, source-grounded context)
3. information-density Noise-Killer score
4. user knowledge graph + forgetting-curve SRS prototype
Nothing here is imported by the live path. NIRJAS_MASTER_ARCHITECT=1
would be required for any future wiring; default off.
"""
import math, os, re
from collections import Counter, defaultdict

ENABLED = os.environ.get("NIRJAS_MASTER_ARCHITECT", "0") == "1"

# --- 1. Authority tiers -------------------------------------------------
OFFICIAL = ("gov.bd", "bb.org.bd", "bpsc", "bangladesh bank", "gazette",
            "world bank", "imf", "adb", "who", "united nations", "un.org",
            "supreme court", "dse", "ministry")
ESTABLISHED = ("prothom alo", "daily star", "business standard", "tbs",
               "dhaka tribune", "bdnews24", "new age", "financial express",
               "unb", "bss", "ittefaq", "samakal", "bonik barta")
AGGREGATOR = ("bing", "google news", "news.google")

def authority_tier(source_name="", url=""):
    s = (source_name + " " + url).lower()
    if any(k in s for k in AGGREGATOR): return ("aggregator", 0.40)
    if any(k in s for k in OFFICIAL): return ("official", 1.00)
    if any(k in s for k in ESTABLISHED): return ("established", 0.85)
    return ("other", 0.65)

def story_authority(story):
    vals = [authority_tier(x.get("publication") or x.get("name",""),
                            x.get("url",""))[1]
            for x in story.get("sources", [])]
    return max(vals) if vals else 0.40

# --- TF-IDF cosine dedupe ----------------------------------------------
STOP = set("the a an and or of to in on for with as at by from is are was were be been it its this that after over amid says said will has have had not but".split())
def tokens(text):
    return [t for t in re.findall(r"[a-z]{3,}", text.lower()) if t not in STOP]

def tfidf_vectors(docs):
    n = len(docs); df = Counter()
    tfs = []
    for d in docs:
        c = Counter(tokens(d)); tfs.append(c)
        for t in c: df[t] += 1
    vecs = []
    for c in tfs:
        v = {t: (1+math.log(f)) * math.log((n+1)/(df[t]+1)) + 0
             for t, f in c.items()}
        norm = math.sqrt(sum(x*x for x in v.values())) or 1.0
        vecs.append({t: x/norm for t, x in v.items()})
    return vecs

def cosine(a, b):
    if len(a) > len(b): a, b = b, a
    return sum(x * b.get(t, 0.0) for t, x in a.items())

def duplicate_pairs(stories, threshold=0.30):
    docs = [s.get("headline","") + " " + s.get("summary","") for s in stories]
    vecs = tfidf_vectors(docs); out = []
    for i in range(len(stories)):
        for j in range(i+1, len(stories)):
            c = cosine(vecs[i], vecs[j])
            if c >= threshold:
                out.append({"a": stories[i].get("id"), "b": stories[j].get("id"),
                            "cosine": round(c, 3),
                            "a_headline": stories[i].get("headline","")[:80],
                            "b_headline": stories[j].get("headline","")[:80]})
    return sorted(out, key=lambda x: -x["cosine"])

# --- 2. Power Words ------------------------------------------------------
PRO_SUFFIX = ("tion","sion","ment","ness","ity","ance","ence","ship","cracy","nomy")
PROPER = set("bangladesh dhaka india pakistan america china russia europe asia december november january february october september august".split())
def power_words(stories, top1500=(), top3000=(), limit=20):
    """Exam+workplace candidates from story text only. Context sentence is
    verbatim from a story summary; framing never invents usage."""
    freq = Counter(); ctx = {}; cap = Counter()
    for s in stories:
        for sent in re.split(r"(?<=[.!?])\s+", s.get("summary","")):
            for raw in re.findall(r"[A-Za-z]{7,}", sent):
                w = raw.lower()
                if raw[0].isupper(): cap[w] += 1
                if w in STOP or w in top1500 or w in PROPER: continue
                freq[w] += 1
                ctx.setdefault(w, (sent.strip(), s.get("headline","")))
    freq = Counter({w: f for w, f in freq.items() if cap[w] < f})
    scored = []
    for w, f in freq.items():
        score = f + (2 if w.endswith(PRO_SUFFIX) else 0) \
                  + (1 if w not in top3000 else 0) + min(len(w),12)/12
        sent, head = ctx[w]
        scored.append({"word": w, "score": round(score,2), "freq": f,
                       "in_top3000": w in top3000,
                       "source_sentence": sent, "source_headline": head,
                       "professional_context":
                         f"In an exam essay or viva, use '{w}' as the source does: \"{sent}\""})
    return sorted(scored, key=lambda x: -x["score"])[:limit]

# --- 3. Information density ---------------------------------------------
CLICKBAIT = ("shocking","you won't believe","secret","amazing","viral","must see","dead snake")
def density_score(story):
    text = story.get("headline","") + " " + story.get("summary","")
    words = max(len(text.split()), 1)
    numbers = len(re.findall(r"\d[\d,\.]*%?", text))
    entities = len(re.findall(r"\b[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,})*", text))
    facts = len(story.get("key_facts") or []) + (1 if story.get("exam_facts") else 0)
    click = sum(1 for c in CLICKBAIT if c in text.lower())
    raw = (numbers*2 + entities + facts*2) / words * 100
    return round(raw - click*3, 2)

# --- 4. Knowledge graph + SRS -------------------------------------------
def build_graph(node_tags_by_story, missed_cards=()):
    """Nodes: syllabus nodes + words; edges: story->node (tagged),
    word->node (co-occurrence in tagged story). Local dict, JSON-able."""
    nodes, edges = {}, []
    for sid, tags in node_tags_by_story.items():
        for t in tags:
            nid = t if isinstance(t, str) else t.get("node_id") or t.get("id")
            if not nid: continue
            nodes.setdefault(nid, {"kind":"syllabus","stories":[]})["stories"].append(sid)
            edges.append({"from": sid, "to": nid, "kind": "tagged"})
    weak = Counter(c.get("node_id") for c in missed_cards if c.get("node_id"))
    return {"nodes": nodes, "edges": edges,
            "weak_nodes": dict(weak.most_common())}

def srs_interval_days(stage, grade):
    """Forgetting-curve schedule vs current fixed 7/30 missed-card rule.
    grade: 0 again, 1 hard, 2 good, 3 easy. Returns days or None=cleared."""
    if grade == 0: return 1
    base = [1, 3, 7, 16, 35, 75]
    idx = min(stage + (1 if grade >= 2 else 0), len(base)-1)
    days = base[idx] * (0.7 if grade == 1 else 1.3 if grade == 3 else 1.0)
    return None if stage >= 5 and grade >= 2 else max(1, round(days))

def simulate_learner(days=60, cards=100, recall=0.85, seed=7):
    """Synthetic: reviews due under curve schedule vs fixed 7/30."""
    import random
    rng = random.Random(seed)
    def run(schedule):
        state = [(0, 0)] * cards  # (stage, due_day)
        state = [[0, rng.randint(0,6)] for _ in range(cards)]
        reviews = 0
        for day in range(days):
            for c in state:
                if c[1] == day:
                    reviews += 1
                    ok = rng.random() < recall
                    nxt = schedule(c[0], 2 if ok else 0)
                    if nxt is None: c[1] = 10**9
                    else:
                        c[0] = c[0]+1 if ok else 0
                        c[1] = day + nxt
        return reviews
    curve = run(srs_interval_days)
    fixed = run(lambda stage, grade: 1 if grade == 0 else (7 if stage == 0 else 30 if stage == 1 else None))
    return {"curve_reviews": curve, "fixed_7_30_reviews": fixed, "days": days, "cards": cards}
