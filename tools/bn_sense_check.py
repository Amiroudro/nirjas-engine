#!/usr/bin/env python3
"""Nirjas Bengali-sense quality check.

Wired into the NEW-edition gate 2026-12-19 via
engine-v2/bn_sense_gate.py (convert drop-and-replace loop +
publish_v2 check 12 hard stop on the staged edition only, never
archive-wide; threshold 0 SEVERE flags, R1-in-learning_module
and editorial-stub advisory). Still runnable standalone:

Run:
  python3 tools/bn_sense_check.py <bn-YYYY-MM-DD.json> [data-YYYY-MM-DD.json ...]
  python3 tools/bn_sense_check.py <directory>          # bn-*.json + data-*.json in it
  python3 tools/bn_sense_check.py --json <paths...>    # machine-readable output
  python3 tools/bn_sense_check.py --allowlist extra.txt <paths...>

Exit code: 0 = no flags, 1 = flags found, 2 = usage / unreadable input.

Why: the 2026-12-17 edition passed the 16/16 gate while its Bengali
summaries were template-stitched nonsense, e.g. CA02
"ডিসেম্বরে বাংলাদেশ Petroleum Corporation ৫,০০০ কোটি টাকায় দাঁড়িয়েছে।"
This checker scans the Bengali story text (headline, summary, one_liner,
why_it_matters, key_facts label/original, what_happened, recall cloze,
detail/exam_facts, and Bengali strings inside data-*.json learning_module)
and flags, per story, with the offending text quoted:

  R1 mixed-script      Latin word(s) embedded in a Bengali sentence,
                       beyond allowlisted acronyms / proper nouns.
                       Parenthetical glosses like (RMG), (gross) are allowed.
  R2 template-stitch   meaningless figure predicates ("<noun> ৬৬% হয়েছে",
                       "<org/place/count> <amount>এ দাঁড়িয়েছে"), stub figure
                       sentences, "N জন/টি ... রয়েছে" list stitching,
                       repeated clause fragments / sentence skeletons within
                       a summary, duplicated number phrases, editorial stub
                       summaries. (Cloze blank+suffix, e.g. "______ে
                       দাঁড়িয়েছে", is intentional cloze typography and is
                       NOT flagged -- calibration on Dec 8-10 showed it is
                       the normal form.)
  R3 fragment          summary sentence with no finite verb, dangling
                       non-finite ending, missing terminal punctuation, or
                       unbalanced quote. Headlines/labels/clozes are exempt
                       (headline style legitimately has no verb).
  R4 repeated-sentence identical sentence repeated within a summary or
                       across stories (known boilerplate excluded).
  R5 encoding          U+FFFD replacement character in story text.

Deliberately NOT checked: exam_qa (English cloze template by design),
keywords, figures, image_url, MCQ/word/phrase banks, and the English text
of data-*.json (its "stood at" template is the same class of problem but
out of scope for a Bengali checker). Sentences duplicated across fields
(summary == exam_facts == detail, one_liner/what_happened/key_facts
subsets) are de-duplicated per story so one bad sentence counts once.

Stdlib only. Does not modify any file. Gate wiring/classification
lives in engine-v2/bn_sense_gate.py; rules live here only.
"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

# ---------------------------------------------------------------- allowlist
# Latin tokens that may legitimately appear inside Bengali news text:
# acronyms and proper nouns with no settled Bengali-script form in the app.
# Everything else Latin mid-sentence is flagged (Islamic, Petroleum,
# Corporation, Bangladeshi, Indian, Vietnam, Airlines, Rajdhani, ... --
# those all have normal Bengali forms: ইসলামী, পেট্রোলিয়াম, করপোরেশন,
# বাংলাদেশি, ভারতীয়, ভিয়েতনাম, এয়ারলাইন্স, রাজধানী).
ALLOWLIST = {
    # acronyms (all-caps tokens of 2-6 chars are also auto-allowed)
    "EU", "US", "UK", "UN", "IMF", "GDP", "ADP", "RMG", "BoP", "BPM6",
    "BIDS", "EPB", "NBR", "LDC", "G20", "AI", "IT", "D",  # D only via stub rule anyway
    # proper nouns kept in Latin in Bangladeshi papers
    "Boeing", "Airbus", "Google", "Facebook", "YouTube", "WhatsApp",
    "Prime", "City", "Dhaka", "Tribune", "Statistics", "Act", "Election",
    "Commission", "Secretariat", "Terminals", "Online", "The", "Am", "Cwa",
    "Mbps", "Kbps", "Gbps", "MB", "GB", "KB", "Daily", "Star", "Financial", "Express", "Business", "Standard",
    "ChatGPT", "COVID", "Covid",
}
ALLOWLIST.discard("D")  # a lone "D" in "৩টি D রয়েছে" is garble, not a noun

BN = r"[\u0980-\u09FF]"
BN_RE = re.compile(BN)
LATIN_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z]+)*")
PAREN_RE = re.compile(r"\([^)]*\)")
SENT_SPLIT_RE = re.compile(r"(?<=[।?!])\s+|\n+")
# Bengali or ASCII number, optionally with , . % and a unit phrase
NUM = r"[০-৯0-9][০-৯0-9,\.]*%?"
UNIT = r"(?:কোটি টাকা|লাখ টাকা|টাকা|বিলিয়ন ডলার|মিলিয়ন ডলার|ডলার|বিলিয়ন ইউরো|ইউরো|শতাংশ|%)"
AMOUNT_RE = re.compile(rf"({NUM}\s*{UNIT})")
FIGURE_RE = re.compile(rf"{NUM}\s*{UNIT}|{NUM}%")

# Subjects that can legitimately "stand at" / "become" an amount.
AMOUNT_NOUNS = {
    "আয়", "ঘাটতি", "উদ্বৃত্ত", "রিজার্ভ", "ঋণ", "ব্যয়", "খরচ", "আমদানি",
    "রপ্তানি", "এলসি", "মূল্য", "সম্পদ", "প্রবৃদ্ধি", "মূল্যস্ফীতি", "হার",
    "অনুপাত", "শেয়ার", "অংশ", "বাজেট", "বরাদ্দ", "ভর্তুকি", "রেমিট্যান্স",
    "আমানত", "বিনিয়োগ", "উৎপাদন", "বিক্রি", "লাভ", "ক্ষতি", "মজুত",
    "অর্থ", "বাণিজ্য", "টাকা", "ডলার", "সম্পত্তি", "দায়", "পুঁজি", "মূলধন",
}
# Subjects that cannot "stand at Tk X" -- orgs, places, count nouns, people.
BAD_STAND_SUBJECTS = {
    "ব্যাংক", "করপোরেশন", "কর্পোরেশন", "কোম্পানি", "ভারত", "বাংলাদেশ",
    "চীন", "যুক্তরাষ্ট্র", "পাকিস্তান", "চারটি", "তিনটি", "দুটি", "একটি",
    "মানুষ", "ব্যক্তি", "শিক্ষার্থী", "কর্তৃপক্ষ", "সরকার", "মন্ত্রী",
    "প্রেসিডেন্ট", "বিমান", "এয়ারলাইন্স",
}
CHANGE_WORDS = {"বেড়ে", "কমে", "উঠে", "নেমে", "হয়ে", "দ্বিগুণ", "বৃদ্ধি",
                "হ্রাস", "ছাড়িয়ে", "পৌঁছে", "দাঁড়িয়ে"}
# Finite-verb endings / forms (Bengali). A summary sentence with none of
# these anywhere is a fragment.
FINITE_RE = re.compile(
    r"(য়েছে|়েছে|েেছে|েছে|ছেন|ছিলেন|ছিল|আছে|রয়েছে|হয়েছে|গেছে|এসেছে|দিয়েছে|"
    r"নিয়েছে|করেছে|করেছেন|বলেছেন|জানিয়েছে|জানিয়েছেন|হবে|হবেন|করবে|"
    r"করবেন|যাবে|আসবে|থাকবে|পারবে|দেবে|নেবে|হয়|করেন|বলেন|জানান|"
    r"দেন|নেন|চান|পারেন|থাকে|যায়|আসে|করে|বলে|দেয়|নেয়|হলো|হল|করল|"
    r"করলেন|বললেন|দিল|দিলেন|নিল|গেল|গেলেন|এল|এলেন|ছাড়ল|ভাঙল|"
    r"কমল|বাড়ল|উঠল|নামল|পড়ল|থাকল|রইল|চলছে|হচ্ছে|করছে|যাচ্ছে|"
    r"আসছে|বলছে|দিচ্ছে|নিচ্ছে|পাচ্ছে|চাইছে|লাগবে|হতো|করত|যেত|"
    r"পারে|পারত|ড়বে|রবে|লবে|আনে|জানে|মানে|নয়|নন|নই|আছেন|রয়েছেন|হয়েছেন|গেছেন|এসেছেন)$")
DANGLING_END = {"এবং", "কিন্তু", "যে", "হলে", "হয়ে", "থেকে",
                "জন্য", "মাধ্যমে", "অনুযায়ী", "কারণে", "ফলে", "তবে",
                "অথবা", "বা", "ও", "আর", "যদি", "যখন", "যাতে"}
BOILERPLATE_RE = re.compile(
    r"সম্পাদকীয়টি.*লেখা হয়েছে|এই তথ্য.*প্রশ্নের ভিত্তি|"
    r"অংশের জন্য গুরুত্বপূর্ণ|মূল তথ্যগুলো সংক্ষেপে লেখো|"
    r"সঠিক উত্তর — উৎসের উদ্ধৃতিতে")
EDITORIAL_STUB_RE = re.compile(r"^এই সম্পাদকীয়টি .+ নিয়ে লেখা হয়েছে।?$")
ROYECHE_LIST_RE = re.compile(rf"^{NUM}\s*(?:টি|জন|খানা)?\s+.{{0,30}}রয়েছে।?$")
CLOZE_GLUED_RE = re.compile(r"_{3,}(?!টি|জন|খানা)" + BN)


def norm(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("\u09df", "\u09af\u09bc").replace("\u09dc", "\u09a1\u09bc")
    return re.sub(r"\s+", " ", s.strip().strip("•·- "))


def sentences(text):
    return [norm(p) for p in SENT_SPLIT_RE.split(text or "") if norm(p)]


def tokens(s):
    return [t.strip("।,;:!?()[]'‘’\"“”•") for t in s.split() if t.strip("।,;:!?()[]'‘’\"“”•")]


def has_finite_verb(toks):
    for t in toks:
        if FINITE_RE.search(t):
            return True
        if re.search(r"(বে|বেন)$", t) and t not in ("কবে", "তবে", "সবে", "ভাবে"):
            return True
        if re.search(r"(ালেন|়লেন|লেন|াল)$", t) and len(t) >= 4:
            return True
        if t in ("হয়", "হয়", "নয়", "নয়"):
            return True
    return False


def is_bengali_majority(s, loose=False):
    # loose=True when checking a sentence from a Bengali field: it stays
    # in scope even when Latin outweighs Bengali -- that is exactly the
    # worst mixed-script garble ("নভেম্বরে Vietnam Airlines Airbus ২০০
    # হয়েছে।"). Harvesting data-*.json uses the strict form so English
    # fields with a stray Bengali word stay out.
    bn = len(BN_RE.findall(s))
    lat = len(re.findall(r"[A-Za-z]", s))
    return bn >= 4 and (lat <= bn * 3 if loose else bn >= lat)


# ------------------------------------------------------------ field harvest
def harvest_bn_story(story):
    """Yield (kind, field, text). kind: headline|prose|label|cloze"""
    for f in ("headline",):
        if story.get(f):
            yield "headline", f, story[f]
    for f in ("summary", "one_liner", "why_it_matters", "exam_facts", "detail"):
        if story.get(f):
            yield "prose", f, story[f]
    for i, kf in enumerate(story.get("key_facts") or []):
        if kf.get("label"):
            yield "label", f"key_facts[{i}].label", kf["label"]
        if kf.get("original"):
            yield "prose", f"key_facts[{i}].original", kf["original"]
    for i, w in enumerate(story.get("what_happened") or []):
        yield "prose", f"what_happened[{i}]", w
    for i, rc in enumerate(story.get("recall_cards") or []):
        if rc.get("cloze"):
            yield "cloze", f"recall_cards[{i}].cloze", rc["cloze"]


def harvest_data_story(story):
    """Bengali strings anywhere in a data-*.json story (incl. learning_module)."""
    seen_fields = set()

    def walk(obj, path):
        if isinstance(obj, str):
            if is_bengali_majority(obj) and "url" not in path:
                kind = "headline" if path.endswith("headline") else "prose"
                if "label" in path or path.endswith("/q"):
                    kind = "label"
                yield kind, path, obj
        elif isinstance(obj, dict):
            for k, v in obj.items():
                yield from walk(v, f"{path}/{k}")
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                yield from walk(v, f"{path}[{i}]")

    for kind, field, text in walk(story, ""):
        if field not in seen_fields:
            seen_fields.add(field)
            yield kind, field.lstrip("/"), text


def load_stories(path):
    """Return {story_id: [(kind, field, text), ...]} for a bn- or data- file."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    stories = data.get("stories")
    out = {}
    if isinstance(stories, dict):            # bn-*.json overlay
        for sid, story in stories.items():
            out[sid] = list(harvest_bn_story(story))
    elif isinstance(stories, list):          # data-*.json edition
        for story in stories:
            sid = story.get("id") or "?"
            out[sid] = list(harvest_data_story(story))
    else:
        raise ValueError(f"{path}: no stories dict/list found")
    return data.get("edition_date", "?"), out


# ------------------------------------------------------------------- checks
class Flag:
    def __init__(self, story, rule, field, quote, detail):
        self.story, self.rule, self.field = story, rule, field
        self.quote, self.detail = quote, detail

    def key(self):
        return (self.story, self.rule, norm(self.quote))

    def as_dict(self):
        return {"story": self.story, "rule": self.rule, "field": self.field,
                "quote": self.quote, "detail": self.detail}


def check_sentence(sid, kind, field, sent, allowlist, allowed_counter):
    flags = []
    toks = tokens(sent)
    if not is_bengali_majority(sent, loose=True):
        return flags

    # R5 encoding damage
    if "\ufffd" in sent:
        flags.append(Flag(sid, "R5-encoding", field, sent,
                          "U+FFFD replacement character"))

    # R1 mixed script (parenthetical glosses allowed)
    stripped = re.sub(r"[A-Za-z][A-Za-z0-9\-]* এন্ট্রি", " ", PAREN_RE.sub(" ", sent))
    stripped = re.sub(r"'[A-Za-z]'|[A-Z]–[A-Z]|[A-Z]=[০-৯]+", " ", stripped)
    bad_latin = []
    if len(tokens(stripped)) == 1 and PAREN_RE.search(sent) \
            and LATIN_RE.fullmatch(tokens(stripped)[0]):
        allowed_counter[tokens(stripped)[0]] += 1
        stripped = ""
    for w in LATIN_RE.findall(stripped):
        if w in allowlist or (w.isupper() and 2 <= len(w) <= 6):
            allowed_counter[w] += 1
        else:
            bad_latin.append(w)
    if bad_latin:
        flags.append(Flag(sid, "R1-mixed-script", field, sent,
                          "Latin mid-Bengali: " + ", ".join(sorted(set(bad_latin)))))

    if kind in ("label", "cloze"):
        return flags

    summary_class = field.split("[")[0] in (
        "summary", "one_liner", "exam_facts", "detail", "what_happened",
        "key_facts", "learning_module/news_summary/text")
    if kind == "prose" and not summary_class:
        return flags
    has_figure = bool(FIGURE_RE.search(sent))
    last = toks[-1] if toks else ""

    # R2a "<subject> <figure> হয়েছে" with no change verb / becoming word
    if kind == "prose" and last == "হয়েছে":
        before = toks[:-1]
        if not (set(before) & CHANGE_WORDS) and \
                not any(t in ("করা", "লেখা", "দেওয়া", "নেওয়া", "হয়ে") for t in before):
            # figure immediately before হয়েছে, or bare stub
            rate_subject = any(t in ("হার", "অনুপাত", "প্রবৃদ্ধি",
                                     "মূল্যস্ফীতি") for t in before[-3:])
            bare_number = bool(before) and bool(
                re.fullmatch(r"[০-৯0-9][০-৯0-9,\.]*%?", before[-1]))
            if not rate_subject and (FIGURE_RE.search(" ".join(before[-4:]))
                                     or (bare_number and len(toks) <= 6)):
                flags.append(Flag(sid, "R2-figure-hoyeche", field, sent,
                                  "figure + হয়েছে with no change/becoming verb"))

    # R2b "<subject> <amount>এ/য় দাঁড়িয়েছে" with a non-amount subject
    if kind == "prose" and last == "দাঁড়িয়েছে" and has_figure:
        m = AMOUNT_RE.search(sent)
        subj = tokens(sent[:m.start()]) if m else toks[:-1]
        subj_clean = [t for t in subj if t not in CHANGE_WORDS]
        bad = subj_clean and (subj_clean[-1] in BAD_STAND_SUBJECTS
                              or LATIN_RE.fullmatch(subj_clean[-1]))
        has_amount_noun = any(t in AMOUNT_NOUNS for t in subj_clean)
        if bad or (len(toks) <= 7 and not has_amount_noun):
            flags.append(Flag(sid, "R2-figure-dariyeche", field, sent,
                              "দাঁড়িয়েছে with non-amount subject: "
                              + " ".join(subj_clean[-4:])))

    # R2c stub figure sentence: short, figure, template predicate only
    if kind == "prose" and len(toks) <= 5 and has_figure and \
            last in ("হয়েছে", "দাঁড়িয়েছে", "রয়েছে") and \
            not any(t in ("হার", "অনুপাত", "প্রবৃদ্ধি", "মূল্যস্ফীতি")
                    for t in toks) and \
            not any(f.rule.startswith("R2-figure") for f in flags):
        flags.append(Flag(sid, "R2-stub-figure", field, sent,
                          f"{len(toks)}-token figure stub ending {last}"))

    # R2d repeated bigram inside one sentence ("প্রথম চার মাসে প্রথম চারটি")
    if kind == "prose" and 6 <= len(toks) <= 12:
        stems = [re.sub(r"(টি|টা|খানা|টির)$", "", t) for t in toks]
        bigrams = Counter(zip(stems, stems[1:]))
        unitish = {"কোটি", "লাখ", "টাকা", "ডলার", "ইউরো", "বিলিয়ন",
                   "মিলিয়ন", "শতাংশ", "নভেম্বর", "ডিসেম্বর", "অক্টোবর",
                   "সেপ্টেম্বর", "জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল",
                   "মে", "জুন", "জুলাই", "আগস্ট"}
        rep = [b for b, c in bigrams.items() if c >= 2
               and not any(t in unitish or FIGURE_RE.fullmatch(t) for t in b)
               and not all(t in DANGLING_END for t in b)]
        if rep:
            flags.append(Flag(sid, "R2-repeated-fragment", field, sent,
                              "repeated fragment: "
                              + "; ".join(" ".join(b) for b in rep)))

    # R3 fragment: no finite verb anywhere (prose only; headlines exempt)
    if kind == "prose" and len(toks) >= 4 and \
            not field.startswith("one_liner"):
        if not has_finite_verb(toks):
            flags.append(Flag(sid, "R3-fragment", field, sent,
                              "no finite verb"))
        elif last in DANGLING_END or sent.endswith((",", ";", "，")):
            flags.append(Flag(sid, "R3-fragment", field, sent,
                              f"dangling ending: {last}"))
        if sent.count("‘") > sent.count("’"):
            flags.append(Flag(sid, "R3-fragment", field, sent,
                              "unbalanced quote ‘"))
    return flags


def check_summary_block(sid, field, text):
    """Whole-summary rules: repetition, রয়েছে-list, duplicated figures, stub."""
    flags = []
    sents = sentences(text)
    if not sents:
        return flags
    if len(sents) == 1 and EDITORIAL_STUB_RE.match(sents[0]):
        flags.append(Flag(sid, "R2-editorial-stub", field, sents[0],
                          "whole summary is the editorial placeholder"))
        return flags

    # R4 duplicate identical sentence inside the summary
    for sent, c in Counter(sents).items():
        if c >= 2 and len(sent) >= 12 and not BOILERPLATE_RE.search(sent):
            flags.append(Flag(sid, "R4-duplicate-in-summary", field, sent,
                              f"identical sentence x{c} in one summary"))

    # R2 repeated sentence skeleton (numbers blanked) -- template stitching
    skeletons = Counter()
    examples = {}
    for sent in sents:
        skel = re.sub(r"[০-৯0-9][০-৯0-9,\.]*%?", "#", sent)
        if "#" in skel and len(tokens(sent)) <= 9 and tokens(sent) and \
                tokens(sent)[-1] in ("রয়েছে", "হবে", "হয়েছে", "দাঁড়িয়েছে"):
            skeletons[skel] += 1
            examples.setdefault(skel, []).append(sent)
    for skel, c in skeletons.items():
        if c >= 2 and len(set(examples[skel])) >= 2:
            flags.append(Flag(sid, "R2-repeated-skeleton", field,
                              " | ".join(examples[skel][:3]),
                              f"same sentence template x{c}, only figure changes"))

    # R2 রয়েছে-list stitching
    royeche = [s for s in sents if ROYECHE_LIST_RE.match(s)]
    if len(royeche) >= 2:
        flags.append(Flag(sid, "R2-royeche-list", field,
                          " | ".join(royeche[:4]),
                          f"{len(royeche)} 'N ... রয়েছে' stub sentences"))

    # R2 duplicated number phrase in one summary (years excluded)
    phrases = Counter()
    for sent in sents:
        if len(tokens(sent)) > 12:
            continue  # figure restated in long prose is normal reporting
        for m in AMOUNT_RE.finditer(sent):
            phrases[norm(m.group(1))] += 1
    for phrase, c in phrases.items():
        if c >= 2:
            flags.append(Flag(sid, "R2-duplicated-figure", field,
                              " | ".join(s for s in sents if phrase in s)[:300],
                              f"figure phrase '{phrase}' x{c} in one summary"))
    return flags


def check_edition(stories_by_id, allowlist):
    flags, allowed = [], Counter()
    summary_sentences = defaultdict(list)   # sentence -> [story ids]
    for sid in sorted(stories_by_id):
        seen_sentences = set()              # dedupe across duplicated fields
        summary_text = None
        for kind, field, text in stories_by_id[sid]:
            if field in ("summary", "learning_module/news_summary/text") \
                    and summary_text is None:
                summary_text = text
            for sent in sentences(text):
                key = (kind, norm(sent))
                if key in seen_sentences:
                    continue
                seen_sentences.add(key)
                flags.extend(check_sentence(sid, kind, field, sent,
                                            allowlist, allowed))
                if kind == "prose" and field in (
                        "summary", "learning_module/news_summary/text") \
                        and len(sent) >= 20 and not BOILERPLATE_RE.search(sent):
                    summary_sentences[norm(sent)].append(sid)
            # terminal punctuation on the summary field itself
            if field == "summary" and text.strip() and \
                    not text.strip().endswith(("।", "?", "!", "’", '"')):
                flags.append(Flag(sid, "R3-fragment", field,
                                  norm(text)[-120:],
                                  "summary ends without terminal punctuation"))
        if summary_text:
            flags.extend(check_summary_block(sid, "summary", summary_text))

    # R4 identical summary sentence across stories
    for sent, sids in summary_sentences.items():
        uniq = sorted(set(sids))
        if len(uniq) >= 2:
            flags.append(Flag("+".join(uniq), "R4-repeated-across-stories",
                              "summary", sent,
                              f"identical sentence in {len(uniq)} stories"))

    # de-duplicate identical flags (bn + data file describing same story)
    uniq, seen = [], set()
    for f in flags:
        if f.key() not in seen:
            seen.add(f.key())
            uniq.append(f)
    return uniq, allowed


# ---------------------------------------------------------------------- main
def expand_paths(paths):
    files = []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            files += sorted(p.glob("bn-*.json")) + sorted(p.glob("data-*.json"))
        elif p.is_file():
            files.append(p)
        else:
            raise SystemExit(f"bn_sense_check: no such path: {p}")
    if not files:
        raise SystemExit("bn_sense_check: no bn-*.json / data-*.json files given")
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="bn-/data- JSON files or a directory")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    ap.add_argument("--allowlist", help="file with extra allowed Latin tokens, one per line")
    args = ap.parse_args(argv)

    allowlist = set(ALLOWLIST)
    if args.allowlist:
        allowlist |= {ln.strip() for ln in
                      Path(args.allowlist).read_text(encoding="utf-8").splitlines()
                      if ln.strip() and not ln.startswith("#")}

    # Group files by edition date so a bn+data pair is checked as one edition.
    editions = {}
    try:
        for path in expand_paths(args.paths):
            date, stories = load_stories(path)
            merged = editions.setdefault(date, {"files": [], "stories": {}})
            merged["files"].append(str(path))
            for sid, fields in stories.items():
                merged["stories"].setdefault(sid, []).extend(fields)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"bn_sense_check: {e}", file=sys.stderr)
        return 2

    total_flags = 0
    report = {}
    for date in sorted(editions):
        ed = editions[date]
        flags, allowed = check_edition(ed["stories"], allowlist)
        total_flags += len(flags)
        by_story = defaultdict(list)
        for f in flags:
            by_story[f.story].append(f)
        report[date] = {
            "files": ed["files"], "stories_checked": len(ed["stories"]),
            "flag_count": len(flags),
            "flags_by_rule": dict(Counter(f.rule for f in flags)),
            "flags_by_story": {s: len(v) for s, v in sorted(by_story.items())},
            "allowed_latin": dict(allowed),
            "flags": [f.as_dict() for f in flags],
        }
        if not args.json:
            print(f"== {date}  ({len(ed['stories'])} stories, "
                  f"{', '.join(Path(f).name for f in ed['files'])})")
            for sid in sorted(by_story):
                for f in by_story[sid]:
                    print(f"  [{sid}] {f.rule} ({f.field}): {f.detail}")
                    print(f"      \"{f.quote}\"")
            print(f"  -- {len(flags)} flag(s) in {len(by_story)} stor"
                  f"{'y' if len(by_story) == 1 else 'ies'}; by rule: "
                  f"{dict(Counter(f.rule for f in flags)) or '{}'}")
            if allowed:
                print(f"  -- allowed Latin (not flagged): {dict(allowed)}")
            print()

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    elif total_flags:
        print(f"FAIL: {total_flags} Bengali-sense flag(s)")
    else:
        print("PASS: no Bengali-sense flags")
    return 1 if total_flags else 0


if __name__ == "__main__":
    sys.exit(main())
