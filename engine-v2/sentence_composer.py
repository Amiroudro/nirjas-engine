#!/usr/bin/env python3
"""Bilingual sentence composer (engine v2) — the sections fix, 2026-12-09.

The old generators built Bengali by word-substitution (glossary terms
swapped into English word order, verbs dropped) and built English by
gluing verbatim article fragments. The result was word salad in both
languages: "ঘাটতি corresponding period previous অর্থবছর, according:
১.০৩ বিলিয়ন", "deficit stood at in the corresponding period of the
previous fiscal year: ১.০৩ billion বিলিয়ন", "$2b" becoming "২ USD".

This module REPLACES that approach. Nothing is translated word by
word. Every sentence is COMPOSED from a story's verified structured
facts (value + unit + currency + date + status, all from Step 4) using
fixed sentence templates and fixed lexicons — one template set in
Bengali, one in English. The only words ever added are template glue
(verbs, postpositions, question words) from the fixed lexicons below;
every number, name and date comes from the story's own verified data,
never invented.

What it produces, per fact (a Step 4 fact dict + the story headline):
- fact_label_en / fact_label_bn: a short noun-phrase label, 1-6
  words ("current account deficit" / "চলতি হিসাবের ঘাটতি") — never
  a sentence fragment. The label is what the app's Remember cards
  turn into a question ("চলতি হিসাবের ঘাটতি কত?").
- en_value / bn_value: ONE value with ONE correct unit
  ("$2 billion" / "২ বিলিয়ন ডলার", "30%" / "৩০%") — never a
  duplicated unit, never a bare number with a wrong unit.
- compose_sentence_en / compose_sentence_bn: one complete,
  grammatical sentence per fact, in the fact's own tense/status
  (a forecast stays a forecast; a past event stays past).
- compose_headline_bn / compose_headline_en: a real headline in the
  target language — Bengali headlines are composed, never the
  English headline with digits swapped.

Design rules (hard):
- No mixed scripts: Bengali output contains no lowercase Latin
  prose (capitalised proper nouns only); English output contains no
  Bengali script. Checked by bn_clean / en_clean, which raise.
- Every composed sentence must contain a verb (BN_VERB_FORMS /
  EN verb presence) — a verbless digest is not a sentence.
- A fact with no usable value/direction/status produces NO
  sentence (the caller skips it) rather than a fragment.
- Deterministic, stdlib-only. No LLM, no network.
"""
import re

BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
LATIN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_BN_RE = re.compile(r"[\u0980-\u09FF]")

try:
    from rules_loader import load_rules
except Exception:  # pragma: no cover
    load_rules = None


def to_bn_digits(text):
    return str(text or "").translate(BN_DIGITS)


def to_latin_digits(text):
    return str(text or "").translate(LATIN_DIGITS)


# ---------------------------------------------------------------------------
# Lexicons (fixed; the only words the composer ever adds)
# ---------------------------------------------------------------------------

# English verb (longest phrase first at match time) -> direction.
# Direction drives the sentence template, not the wording: the verb
# itself is never copied into Bengali output.
DIRECTION_VERBS = [
    ("nearly doubled", "double"), ("almost doubled", "double"),
    ("doubled", "double"), ("doubles", "double"),
    ("more than doubled", "double"),
    ("widened", "up"), ("widens", "up"),
    ("narrowed", "down"), ("narrows", "down"),
    ("increased", "up"), ("increases", "up"), ("increase", "up"),
    ("decreased", "down"), ("decreases", "down"), ("decrease", "down"),
    ("rose", "up"), ("rises", "up"), ("rise", "up"),
    ("grew", "up"), ("grows", "up"), ("grow", "up"),
    ("climbed", "up"), ("jumped", "up"), ("surged", "up"),
    ("jump", "up"), ("jumps", "up"), ("surge", "up"),
    ("surges", "up"),
    ("expanded", "up"), ("raised", "up"), ("raises", "up"),
    ("fell", "down"), ("falls", "down"), ("fall", "down"),
    ("dropped", "down"), ("declined", "down"), ("declines", "down"),
    ("shrank", "down"), ("slumped", "down"),
    ("cut", "down"), ("cuts", "down"),
    ("stood", "level"), ("stands", "level"),
    ("reached", "level"), ("reaches", "level"),
    ("recorded", "level"), ("remained", "level"), ("remains", "level"),
    ("hit", "level"), ("was", "level"), ("is", "level"),
    ("were", "level"), ("are", "level"), ("totalled", "level"),
    ("totaled", "level"), ("amounted", "level"),
    ("account for", "share"), ("accounts for", "share"),
    ("approved", "approval"), ("approves", "approval"),
    ("approve", "approval"),
    ("announced", "announce"), ("announces", "announce"),
    ("unveiled", "announce"), ("unveils", "announce"),
    ("launched", "launch"), ("launches", "launch"),
    ("signed", "sign"), ("signs", "sign"),
    ("began", "start"), ("started", "start"), ("starts", "start"),
    ("held", "event"), ("took place", "event"),
    ("inaugurated", "event"), ("opened", "event"),
    ("decided", "decision"), ("decides", "decision"),
    ("set up", "decision"),
]

# Words that can never be a label: verbs, prepositions, fillers,
# attribution openers. Stripped from the tail of a label candidate.
_LABEL_TAIL_DROP = {
    "stood", "stands", "fell", "falls", "rose", "rises", "doubled",
    "doubles", "widened", "widens", "narrowed", "increased",
    "increases", "decreased", "decreases", "reached", "reaches",
    "was", "is", "are", "were", "has", "have", "had", "will",
    "would", "be", "been", "recorded", "remained", "hit", "cut",
    "raised",
    "grew", "grows", "climbed", "jumped", "surged", "dropped",
    "declined", "expanded", "nearly", "almost", "more", "than",
    "by", "to", "at", "in", "of", "for", "from", "on", "as", "per",
    "up", "down", "over", "under", "after", "before", "during",
    "with", "and", "but", "so", "then", "also", "just", "even",
    "about", "around", "nearly", "almost", "slightly", "sharply",
    # 2026-12-10 (Phase A, Dec 1 CA02): a label 'votes counted
    # according to' kept the attribution tail ('...counted,
    # according to the interior ministry'). A label ending in
    # 'according to' is a fragment, never a noun phrase.
    "according",
    "currently", "presently", "recently", "overall",
    "said", "told", "according", "reported", "announced",
    "overall",
    "approved", "launched", "signed", "began", "held",
    "costing", "plans", "plan", "issue", "another", "worth",
}
_LABEL_LEAD_DROP = {
    "in", "particular", "meanwhile", "however", "overall", "the",
    "a", "an", "according", "despite", "following", "amid", "among",
    "its", "his", "her", "their", "our", "your", "my",
    "with", "by", "through", "at", "to", "for", "from", "of", "on",
    "and", "every", "each",
}

# Bare generic nouns: a label of one such word alone is ambiguous
# ("ঘাটতি কত?" — which deficit?), so it is qualified with the
# headline's topic phrase when one exists.
_GENERIC_NOUNS = {
    "deficit", "surplus", "exports", "imports", "growth", "rate",
    "price", "prices", "revenue", "profit", "reserves", "inflation",
    "budget", "trade", "economy", "production", "sales", "loans",
    "deposits", "remittance", "remittances", "value", "total",
    "number", "figure", "level", "share", "shares", "index",
    "output", "income", "spending", "investment", "demand",
    "supply", "target", "collection", "allocation",
}

# English topic phrase -> natural Bengali. Longest phrase first at
# apply time. Only noun phrases — never verbs (verbs live in the
# sentence templates, never in a label).
BN_TOPIC = {
    "international monetary fund": "আন্তর্জাতিক মুদ্রা তহবিল",
    "world bank": "বিশ্বব্যাংক",
    "asian development bank": "এশীয় উন্নয়ন ব্যাংক",
    "brent crude": "ব্রেন্ট ক্রুড",
    "gdp growth": "জিডিপি প্রবৃদ্ধি",
    "bids": "বিআইডিএস",
    "imf": "আইএমএফ",
    "wb": "বিশ্বব্যাংক",
    "adb": "এডিবি",
    "usd": "ডলার",
    "us dollar": "ডলার",
    "us dollars": "ডলার",
    "exporting": "রপ্তানিকারক",
    "industrial groups": "শিল্পগোষ্ঠী",
    "industrial group": "শিল্পগোষ্ঠী",
    "exporting industrial groups": "রপ্তানিকারক শিল্পগোষ্ঠী",
    "teu": "টিইইউ",
    "teus": "টিইইউ",
    "twenty-foot equivalent units": "টিইইউ",
    "twenty-foot equivalent unit": "টিইইউ",
    "ctg": "চট্টগ্রাম",
    "chattogram": "চট্টগ্রাম",
    "chittagong": "চট্টগ্রাম",
    "mooring": "মুরিং",
    "terminal": "টার্মিনাল",
    "container terminal": "কনটেইনার টার্মিনাল",
    "new mooring container terminal": "নিউ মুরিং কনটেইনার টার্মিনাল",
    "weapons": "অস্ত্র",
    "research": "গবেষণা",
    "centre": "কেন্দ্র",
    "center": "কেন্দ্র",
    "industrial": "শিল্প",
    "groups": "গোষ্ঠী",
    "group": "গোষ্ঠী",
    "sarov": "সারভ",
    "shahjalal": "শাহজালাল",
    "coetze": "কোয়েটজে",
    "runner": "রানার",
    "automobiles": "অটোমোবাইলস",
    "rocket": "রকেট",
    "companies": "কোম্পানিজ",
    "company": "কোম্পানি",
    "credo": "ক্রেডো",
    "connectivity": "কানেক্টিভিটি",
    "technology": "প্রযুক্তি",
    "airport": "বিমানবন্দর",
    "passenger": "যাত্রী",
    "current account deficit": "চলতি হিসাবের ঘাটতি",
    "current account surplus": "চলতি হিসাবের উদ্বৃত্ত",
    "current account": "চলতি হিসাব",
    "trade deficit": "বাণিজ্য ঘাটতি",
    "trade surplus": "বাণিজ্য উদ্বৃত্ত",
    "capital machinery imports": "মূলধন যন্ত্রপাতির আমদানি",
    "capital machinery": "মূলধন যন্ত্রপাতি",
    "machinery imports": "যন্ত্রপাতির আমদানি",
    "machinery": "যন্ত্রপাতি",
    "fiscal year": "অর্থবছর",
    "previous fiscal year": "আগের অর্থবছর",
    "gross domestic product": "মোট দেশজ উৎপাদন",
    "foreign exchange reserves": "বৈদেশিক মুদ্রার রিজার্ভ",
    "foreign exchange": "বৈদেশিক মুদ্রা",
    "foreign reserves": "বৈদেশিক রিজার্ভ",
    "central bank": "কেন্দ্রীয় ব্যাংক",
    "bangladesh bank": "বাংলাদেশ ব্যাংক",
    "nrb bank": "এনআরবি ব্যাংক",
    "india": "ভারত",
    # 2026-12-10 (Phase A, Dec 1): 'United States' had no entry,
    # so a label 'imports from the United States' came back as
    # 'আমদানি United' (CA05); 'Delegates' came back Latin (CA11).
    "united states": "যুক্তরাষ্ট্র",
    "imports from the united states": "যুক্তরাষ্ট্র থেকে আমদানি",
    "delegates": "প্রতিনিধিরা", "delegate": "প্রতিনিধি",
    # 2026-12-10 (Phase A, Dec 2 CA14): 'Asif Nazrul' had no entry,
    # so the label 'interim government law adviser Asif Nazrul'
    # came back as 'সরকার আইন উপদেষ্টা Asif Nazrul' — Latin in a
    # Bengali label, hero and verified fact.
    "asif nazrul": "আসিফ নজরুল", "nazrul": "নজরুল",
    # 2026-12-10 (Phase A, Dec 2): 'countries' had no entry, so the
    # BN count frame was empty and the HDI story fell to 'দেশ ১৯৩
    # হয়েছে' (CA12); 'poverty'/'discrepancy'/'assemblies'/'rivers'
    # the same — each cost a story a real Bengali sentence or card
    # (CA02, CA11, CA14).
    "countries": "দেশ",
    "discrepancy": "অসঙ্গতি", "discrepancies": "অসঙ্গতি",
    "poverty": "দারিদ্র্য", "poverty rate": "দারিদ্র্যের হার",
    "fuel assemblies": "জ্বালানি অ্যাসেম্বলি",
    "fuel assembly": "জ্বালানি অ্যাসেম্বলি",
    "expatriate bangladeshi": "প্রবাসী বাংলাদেশি",
    "rivers": "নদী", "river": "নদী",
    "common rivers": "সাধারণ নদী",
    "joint": "যৌথ", "management": "ব্যবস্থাপনা",
    "joint management": "যৌথ ব্যবস্থাপনা",
    # 2026-12-10 (Phase A, Dec 1 CA10): 'assets' had no entry, so
    # every crore fact in the Kazi Zafarullah story composed to ''
    # and the story had no Bengali sentences at all.
    "assets": "সম্পদ", "asset": "সম্পদ",
    # 2026-12-10 (Phase A, Dec 1): more ordinary nouns with no
    # entry, each costing a story a real fact card — 'tea' (CA06,
    # 10,000-tonne quota), 'euros' (CA03), 'petitions' (CA04, 50
    # election petitions), 'water'/'temperature' (CA07). 'trees'
    # is deliberately NOT added: CA01's 20 trees sit in a
    # 'proposed site' sentence, so the 'proposed' frame would
    # wrongly say the trees themselves were proposed.
    "tea": "চা",
    "euros": "ইউরো", "euro": "ইউরো",
    "petitions": "আবেদন", "petition": "আবেদন",
    "water": "পানি",
    "temperatures": "তাপমাত্রা", "temperature": "তাপমাত্রা",
    # 2026-12-10 (Phase A, Dec 3 CA07): 'working days' had no entry,
    # so the BN headline dropped it ('...রেকর্ড ৪৩').
    "working days": "কার্যদিবস", "working day": "কার্যদিবস",
    # 2026-12-10 (Phase A, Dec 1 CA07): 'reduction' had no entry,
    # so the 70.4% share fact labelled itself 'মোট বৈশ্বিক'
    # (total global) with the reduction dropped.
    "reduction": "হ্রাস",
    # 2026-12-10 (Phase A, Dec 1 CA03): 'losses'/'grants' had no
    # entry — the $15.2bn losses fact labelled itself 'বার্ষিক
    # অর্থনৈতিক' (annual economic) and the $62.9mn grants fact
    # 'জলবায়ু' (climate).
    "losses": "ক্ষতি", "loss": "ক্ষতি",
    "grants": "অনুদান", "grant": "অনুদান",
    "flow": "প্রবাহ",
    "cusecs": "কিউসেক", "cusec": "কিউসেক",
    "prime minister": "প্রধানমন্ত্রী",
    "liberation war": "মুক্তিযুদ্ধ",
    "historical legacy": "ঐতিহাসিক উত্তরাধিকার",
    "present responsibilities": "বর্তমান দায়িত্ব",
    "future aspirations": "ভবিষ্যৎ আকাঙ্ক্ষা",
    "and": "ও",
    "turkey": "তুরস্ক", "initiatives": "উদ্যোগ",
    "initiative": "উদ্যোগ", "primary care": "প্রাথমিক স্বাস্থ্যসেবা",
    "complex": "কমপ্লেক্স", "expansion": "সম্প্রসারণ",
    "rural": "গ্রামীণ", "electrification": "বিদ্যুতায়ন",
    "board": "বোর্ড",
    "export promotion bureau": "রপ্তানি উন্নয়ন ব্যুরো",
    "push": "উদ্যোগ",
    "capital adequacy ratio": "মূলধন পর্যাপ্ততা অনুপাত",
    "subordinated": "অধীনস্থ",
    "destinations": "গন্তব্য", "destination": "গন্তব্য",
    "palli bidyut samities": "পল্লী বিদ্যুৎ সমিতি",
    "palli bidyut samiti": "পল্লী বিদ্যুৎ সমিতি",
    "palli bidyut": "পল্লী বিদ্যুৎ",
    "fault locator sets": "ফল্ট লোকেটর সেট",
    "fault locator set": "ফল্ট লোকেটর সেট",
    "fault locator": "ফল্ট লোকেটর",
    "exports to turkey": "তুরস্কে রপ্তানি",
    "export earnings from turkey": "তুরস্ক থেকে রপ্তানি আয়",
    "earnings from turkey": "তুরস্ক থেকে আয়",
    "health complex": "স্বাস্থ্য কমপ্লেক্স",
    "combined cost": "মোট ব্যয়",
    "by-election race": "উপনির্বাচনের লড়াই",
    "by-election": "উপনির্বাচন",
    "election race": "নির্বাচনের লড়াই",
    "race": "লড়াই",
    "two other parties": "আরও দুটি দল",
    "two other": "আরও দুটি",
    "four political parties": "চারটি রাজনৈতিক দল",
    "political parties": "রাজনৈতিক দল",
    "political party": "রাজনৈতিক দল",
     "three": "তিনটি", "four": "চারটি",
    "five": "পাঁচটি",
    "bnp": "বিএনপি",
    "bangladesh nationalist party": "বাংলাদেশ জাতীয়তাবাদী দল",
    "jamaat-e-islami": "জামায়াতে ইসলামী",
    "jamaat": "জামায়াত",
    "awami league": "আওয়ামী লীগ",
    "jatiya party": "জাতীয় পার্টি",
    "kishoreganj": "কিশোরগঞ্জ",
    "dhaka": "ঢাকা", "chattogram": "চট্টগ্রাম",
    "chittagong": "চট্টগ্রাম", "khulna": "খুলনা",
    "rajshahi": "রাজশাহী", "barishal": "বরিশাল",
    "sylhet": "সিলেট", "rangpur": "রংপুর",
    "mymensingh": "ময়মনসিংহ", "cumilla": "কুমিল্লা",
    "healthcare": "স্বাস্থ্যসেবা", "health": "স্বাস্থ্য",
    "project": "প্রকল্প", "projects": "প্রকল্প",
    "hospital": "হাসপাতাল", "hospitals": "হাসপাতাল",
    "exports": "রপ্তানি", "imports": "আমদানি",
    "loan": "ঋণ", "agreement": "চুক্তি", "bond": "বন্ড",
    "capital": "মূলধন", "shortfall": "ঘাটতি",
    "earnings": "আয়", "revenue": "রাজস্ব", "surplus": "উদ্বৃত্ত",
    "reserves": "রিজার্ভ", "growth": "প্রবৃদ্ধি", "rate": "হার",
    "price": "দাম", "prices": "দাম", "inflation": "মূল্যস্ফীতি",
    "budget": "বাজেট", "economy": "অর্থনীতি",
    "production": "উৎপাদন", "sales": "বিক্রি",
    "deposits": "আমানত", "remittance": "রেমিট্যান্স",
    "remittances": "রেমিট্যান্স", "value": "মূল্য",
    "total": "মোট", "figure": "পরিসংখ্যান", "level": "স্তর",
    "share": "অংশ", "shares": "শেয়ার", "index": "সূচক",
    "output": "উৎপাদন", "income": "আয়", "spending": "ব্যয়",
    "investment": "বিনিয়োগ", "demand": "চাহিদা",
    "supply": "সরবরাহ", "target": "লক্ষ্য",
    "collection": "আদায়", "allocation": "বরাদ্দ",
    "amount": "পরিমাণ", "amount raised": "সংগৃহীত অর্থ",
    "amount collected": "সংগৃহীত অর্থ",
    "seats": "আসন", "seat": "আসন", "parties": "দল",
    "party": "দল", "election": "নির্বাচন",
    "by-election": "উপ-নির্বাচন", "constituency": "আসন",
    "voters": "ভোটার", "votes": "ভোট",
    "power": "বিদ্যুৎ", "energy": "জ্বালানি",
    "distribution": "বিতরণ", "network": "নেটওয়ার্ক",
    "substations": "সাবস্টেশন", "capacity": "সক্ষমতা",
    "gas": "গ্যাস", "oil": "তেল", "fuel": "জ্বালানি",
    "food": "খাদ্য", "rice": "চাল", "wheat": "গম",
    "garment": "পোশাক", "garments": "পোশাক", "jute": "পাট",
    "agriculture": "কৃষি", "industry": "শিল্প",
    "industries": "শিল্প", "services": "সেবা",
    "transport": "পরিবহন", "railway": "রেল",
    "road": "সড়ক", "roads": "সড়ক", "bridge": "সেতু",
    "port": "বন্দর", "school": "বিদ্যালয়", "schools": "বিদ্যালয়",
    "college": "কলেজ", "university": "বিশ্ববিদ্যালয়",
    "student": "শিক্ষার্থী", "students": "শিক্ষার্থী",
    "teacher": "শিক্ষক", "teachers": "শিক্ষক",
    "doctor": "চিকিৎসক", "doctors": "চিকিৎসক",
    "patient": "রোগী", "patients": "রোগী", "disease": "রোগ",
    "flood": "বন্যা", "cyclone": "ঘূর্ণিঝড়", "climate": "জলবায়ু",
    "environment": "পরিবেশ", "river": "নদী",
    "common": "সাধারণ",
    "legislature": "আইনসভা", "legislatures": "আইনসভা",
    # 2026-12-10 (Phase A, Dec 3 CA09): 'Chip giant Nvidia' came
    # back as the Latin 'Chip Nvidia' in the Bengali label and card.
    "chip": "চিপ", "nvidia": "এনভিডিয়া", "giant": "জায়ান্ট",
    "chip giant nvidia": "চিপ জায়ান্ট এনভিডিয়া",
    "nasdaq": "ন্যাসড্যাক", "futures": "ফিউচার্স",
    "city": "শহর", "village": "গ্রাম", "district": "জেলা",
    "division": "বিভাগ", "upazila": "উপজেলা",
    "parliament": "সংসদ", "court": "আদালত", "police": "পুলিশ",
    "minister": "মন্ত্রী", "secretary": "সচিব",
    "trade": "বাণিজ্য", "commerce": "বাণিজ্য",
    "finance": "অর্থ", "foreign": "বৈদেশিক",
    "domestic": "দেশীয়", "national": "জাতীয়",
    "international": "আন্তর্জাতিক", "global": "বৈশ্বিক",
    "rural": "গ্রামীণ", "public": "সরকারি",
    "private": "বেসরকারি", "central": "কেন্দ্রীয়",
    "economic": "অর্থনৈতিক", "financial": "আর্থিক",
    "annual": "বার্ষিক", "monthly": "মাসিক",
    "current": "চলতি", "previous": "আগের", "last": "গত",
    "next": "পরের", "first": "প্রথম", "second": "দ্বিতীয়",
     "record": "রেকর্ড", "high": "উচ্চ",
    "low": "নিম্ন", "big": "বড়", "small": "ছোট",
    "major": "প্রধান", "main": "প্রধান",
    "key": "গুরুত্বপূর্ণ", "top": "শীর্ষ",
    "net": "নিট", "gross": "মোট",
    "chief adviser": "প্রধান উপদেষ্টা",
    "foreign minister": "পররাষ্ট্রমন্ত্রী",
    "finance minister": "অর্থমন্ত্রী",
    "supreme court": "সুপ্রিম কোর্ট",
    "high court": "হাইকোর্ট",
    "election commission": "নির্বাচন কমিশন",
    "interest rate": "সুদের হার",
    "policy rate": "নীতি সুদহার",
    "monetary policy": "মুদ্রানীতি",
    "economic growth": "অর্থনৈতিক প্রবৃদ্ধি",
    "per capita income": "মাথাপিছু আয়",
    "climate change": "জলবায়ু পরিবর্তন",
    "renewable energy": "নবায়নযোগ্য জ্বালানি",
    "world bank": "বিশ্বব্যাংক",
    "united nations": "জাতিসংঘ",
    "security council": "নিরাপত্তা পরিষদ",
    "government": "সরকার",
    "parliament": "সংসদ",
    "constitution": "সংবিধান",
    "cabinet": "মন্ত্রিসভা",
    "ministry": "মন্ত্রণালয়",
    "minister": "মন্ত্রী",
    "adviser": "উপদেষ্টা",
    "president": "রাষ্ট্রপতি",
    "court": "আদালত",
    "reserves": "রিজার্ভ",
    "reserve": "রিজার্ভ",
    "budget": "বাজেট",
    "inflation": "মূল্যস্ফীতি",
    "remittance": "রেমিট্যান্স",
    "remittances": "রেমিট্যান্স",
    "exports": "রপ্তানি",
    "export": "রপ্তানি",
    "imports": "আমদানি",
    "import": "আমদানি",
    "economy": "অর্থনীতি",
    "growth": "প্রবৃদ্ধি",
    "tranche": "কিস্তি",
    "loan": "ঋণ",
    "loans": "ঋণ",
    "board": "বোর্ড",
    "approval": "অনুমোদন",
    "meeting": "বৈঠক",
    "decision": "সিদ্ধান্ত",
    "programme": "কর্মসূচি",
    "program": "কর্মসূচি",
    "bangladesh": "বাংলাদেশ",
    "country": "দেশ",
    "month": "মাস",
    "year": "বছর",
    "crore": "কোটি",
    "lakh": "লাখ",
    "thousand": "হাজার",
    "deficit": "ঘাটতি",
    "surplus": "উদ্বৃত্ত",
    "crisis": "সংকট",
    "reform": "সংস্কার",
    "reforms": "সংস্কার",
    "election": "নির্বাচন",
    "vote": "ভোট",
    "deal": "চুক্তি",
    "agreement": "চুক্তি",
    "treaty": "চুক্তি",
    "summit": "সম্মেলন",
    "energy": "জ্বালানি",
    "fuel": "জ্বালানি",
    "power": "বিদ্যুৎ",
    "market": "বাজার",
    "price": "দাম",
    "prices": "দাম",
    "share": "শেয়ার",
    "company": "কোম্পানি",
    "trade": "বাণিজ্য",
    "bank": "ব্যাংক",
    "banks": "ব্যাংকগুলো",
    "rate": "হার",
    "rates": "হার",
    "revenue": "রাজস্ব",
    "profit": "মুনাফা",
    "bond": "বন্ড",
    "bonds": "বন্ড",
    "tax": "কর",
    "gdp": "জিডিপি",
    "imf": "আইএমএফ",
    "adb": "এডিবি",
    "nrb": "এনআরবি",
    "ucb": "ইউসিবি",
    "women": "নারী", "woman": "নারী", "members": "সদস্য",
    "microfinance": "ক্ষুদ্রঋণ", "active": "সক্রিয়",
    "branch": "শাখা", "branches": "শাখা",
    "european countries": "ইউরোপীয় দেশ",
    "european country": "ইউরোপীয় দেশ", "european": "ইউরোপীয়",
    "people": "মানুষ",
    "investors": "বিনিয়োগকারী", "investor": "বিনিয়োগকারী",
    "factories": "কারখানা", "factory": "কারখানা",
    "dollars": "ডলার", "dollar": "ডলার",
    "daily": "দৈনিক", "average": "গড়", "match": "মিল",
    "traffic": "যানবাহন",
    "cop31": "কপ৩১", "cop30": "কপ৩০", "cop29": "কপ২৯",
    "cop28": "কপ২৮",
    "unit supplied": "বিদ্যুৎ সরবরাহ",
    "ukrainian": "ইউক্রেনীয়", "drones": "ড্রোন", "drone": "ড্রোন",
    "russia": "রাশিয়া",
    "russia's defence ministry": "রাশিয়ার প্রতিরক্ষা মন্ত্রণালয়",
    "defence ministry": "প্রতিরক্ষা মন্ত্রণালয়",
}

# Sections-fix additions (2026-12-10 readthrough): lexicon the
# readthrough proved missing. These override the entries above.
BN_TOPIC.update({
    "megawatts": "মেগাওয়াট", "megawatt": "মেগাওয়াট",
    "unit": "ইউনিট", "ratio": "অনুপাত",
    "banks": "ব্যাংক",
    "lc": "এলসি", "lcs": "এলসি", "commercial": "বাণিজ্যিক",
    "bolivia": "বলিভিয়া", "norm": "স্বাভাবিক",
    "november": "নভেম্বর",
    "structural": "কাঠামোগত",
    "west murshidabad": "পশ্চিম মুর্শিদাবাদ",
    "murshidabad": "মুর্শিদাবাদ", "west bengal": "পশ্চিমবঙ্গ",
    "credit": "ঋণ", "credit facility": "ঋণ সুবিধা",
    "credit growth": "ঋণ প্রবৃদ্ধি",
    "sold": "বিক্রি",
    "disabilities": "প্রতিবন্ধিতা",
    "persons with disabilities": "প্রতিবন্ধী ব্যক্তি",
    "women and girls with disabilities": "প্রতিবন্ধী নারী ও মেয়ে",
    "girls": "মেয়ে", "girl": "মেয়ে",
    "agricultural": "কৃষি", "agricultural loans": "কৃষিঋণ",
    "loan products": "ঋণ পণ্য", "products": "পণ্য", "product": "পণ্য",
    "wounded": "আহত", "injured": "আহত",
    "minimum monthly wage": "সর্বনিম্ন মাসিক মজুরি",
    "minimum wage": "সর্বনিম্ন মজুরি", "monthly wage": "মাসিক মজুরি",
    "wage": "মজুরি", "workers": "শ্রমিক", "worker": "শ্রমিক",
    "garment workers": "পোশাকশ্রমিক",
    "digitisation": "ডিজিটালাইজেশন", "digitalisation": "ডিজিটালাইজেশন",
    "digitise": "ডিজিটালাইজ করা",
    "family cards": "ফ্যামিলি কার্ড", "family card": "ফ্যামিলি কার্ড",
    "expatriate bangladeshis": "প্রবাসী বাংলাদেশিরা",
    "bangladeshis": "বাংলাদেশি",
    "growth projection": "প্রবৃদ্ধির পূর্বাভাস",
    "growth forecast": "প্রবৃদ্ধির পূর্বাভাস",
    "high-value": "উচ্চমূল্যের",
    "marchand": "মার্শাঁ", "douglass": "ডগলাস",
    "sulphur": "সালফার", "urea": "ইউরিয়া",
    "limited": "লিমিটেড", "dry dock": "ড্রাই ডক",
    "nominations": "মনোনয়ন", "nomination": "মনোনয়ন",
    "goods": "পণ্য",
    "upazilas": "উপজেলা",
    "containers": "কনটেইনার", "container": "কনটেইনার",
    "exporters": "রপ্তানিকারক", "exporter": "রপ্তানিকারক",
    "priority recommendations": "অগ্রাধিকার সুপারিশ",
    "recommendations": "সুপারিশ", "recommendation": "সুপারিশ",
    "priority": "অগ্রাধিকার",
    "nationally determined contribution": "জাতীয়ভাবে নির্ধারিত অবদান",
    "ndc": "এনডিসি",
    "youth entrepreneurs": "তরুণ উদ্যোক্তা",
    "entrepreneurs": "উদ্যোক্তা", "entrepreneur": "উদ্যোক্তা",
    "youth": "তরুণ",
    "collateral-free loans": "জামানতবিহীন ঋণ",
    "collateral-free": "জামানতবিহীন",
    "farmers": "কৃষক", "farmer": "কৃষক",
    "professors": "অধ্যাপক", "professor": "অধ্যাপক",
    "principles": "নীতি", "principle": "নীতি",
    "holding records": "হোল্ডিং রেকর্ড",
    "records": "রেকর্ড", "record": "রেকর্ড",
    "land records": "ভূমি রেকর্ড",
    "khatian": "খতিয়ান",
    "fertiliser": "সার", "fertilizer": "সার",
    "total banking system loans": "মোট ব্যাংকিং ব্যবস্থার ঋণ",
    "banking system": "ব্যাংকিং ব্যবস্থা",
    "arabian light crude": "অ্যারাবিয়ান লাইট ক্রুড",
    "crude": "অপরিশোধিত",
    "eastern refinery": "ইস্টার্ন রিফাইনারি", "refinery": "রিফাইনারি",
    "financing package": "অর্থায়ন প্যাকেজ",
    "financing": "অর্থায়ন", "package": "প্যাকেজ",
    "results-based loan": "ফলাফলভিত্তিক ঋণ",
    "results-based": "ফলাফলভিত্তিক",
    "preference shares": "অগ্রাধিকার শেয়ার",
    "preference share": "অগ্রাধিকার শেয়ার",
    "preference share issue": "অগ্রাধিকার শেয়ার ইস্যু",
    "issue": "ইস্যু",
    "secondary education": "মাধ্যমিক শিক্ষা",
    "secondary education completion rate": "মাধ্যমিক শিক্ষা সমাপনীর হার",
    "completion rate": "সমাপনীর হার",
    "supported enterprises": "সহায়তাপ্রাপ্ত উদ্যোগ",
    "enterprises": "উদ্যোগ", "enterprise": "উদ্যোগ",
    "supported": "সহায়তাপ্রাপ্ত",
    "el niño": "এল নিনো", "el nino": "এল নিনো",
    "amount supplied": "সরবরাহকৃত পরিমাণ",
    "supplied": "সরবরাহকৃত",
    "bangladesh's": "বাংলাদেশের", "india's": "ভারতের",
    "china's": "চীনের",
    "hdi score": "এইচডিআই স্কোর", "hdi": "এইচডিআই",
    "score": "স্কোর",
    "solutions": "সমাধান", "provider": "প্রদানকারী",
    "five-time": "পাঁচবারের",
    "olympic medallist": "অলিম্পিক পদকজয়ী",
    "olympic medalist": "অলিম্পিক পদকজয়ী",
    "medallist": "পদকজয়ী", "medalist": "পদকজয়ী",
    "regions": "অঞ্চল", "region": "অঞ্চল",
    "municipalities": "পৌরসভা", "municipality": "পৌরসভা",
    "wards": "ওয়ার্ড", "ward": "ওয়ার্ড",
    "wars": "যুদ্ধ", "war": "যুদ্ধ",
    "mills": "কল", "mill": "কল",
    "closed": "বন্ধ",
    "dollar rate": "ডলারের দর",
    "rmg": "আরএমজি",
    # 2026-12-19 (story-count repair): proper nouns that survived
    # translate_phrase_en_to_bn as Latin and tripped bn_sense R1
    # mixed-script, dropping whole stories (Oman a030, Shipbreaking
    # a530, Border Guard a183, Kazi Nazrul Islam a157/a164, Bengal
    # Media Corporation a157). Transliteration is the honest BN
    # rendering of a name; leaving Latin in Bengali prose is not.
    "oman": "ওমান", "shipbreaking": "জাহাজ ভাঙা",
    "border guard": "বর্ডার গার্ড", "kazi": "কাজী",
    "islam": "ইসলাম", "bengal": "বেঙ্গল", "media": "মিডিয়া",
    "corporation": "কর্পোরেশন", "phone": "ফোন",
    "cairo": "কায়রো", "embassy": "দূতাবাস",
    "netherlands": "নেদারল্যান্ডস", "undp": "ইউএনডিপি",
    "leapmotor": "লিপমোটর", "suvs": "এসইউভি", "suv": "এসইউভি",
    "ev": "ইভি", "acc": "দুদক", "bspmr": "বিএসপিএমআর",
    "sust": "শাবিপ্রবি", "rti": "তথ্য অধিকার",
    "sources": "উৎস", "source": "উৎস",
    "tariff lines": "শুল্ক লাইন", "tariff": "শুল্ক",
    "vehicles": "যানবাহন", "vehicle": "যানবাহন",
    "member states": "সদস্য দেশ", "member state": "সদস্য দেশ",
    "trade deal": "বাণিজ্য চুক্তি", "trade": "বাণিজ্য",
    "gazette": "গেজেট", "notification": "বিজ্ঞপ্তি",
    "courts": "আদালত", "court": "আদালত",
    "committee": "কমিটি", "president": "সভাপতি",
    "victory day": "বিজয় দিবস", 
    "admission": "ভর্তি", "applications": "আবেদন",
    "application": "আবেদন", "tests": "পরীক্ষা", "test": "পরীক্ষা",
    "fellowship": "ফেলোশিপ", "photographers": "আলোকচিত্রী",
    "women": "নারী", "woman": "নারী",
    "submarines": "সাবমেরিন", "submarine": "সাবমেরিন",
    "nuclear": "পারমাণবিক", "investment": "বিনিয়োগ",
    "senate": "সিনেট", "consensus": "ঐকমত্য",
    "files": "নথি", "bill": "বিল", "veto": "ভেটো",
    "discussions": "আলোচনা", "visit": "সফর",
    "water": "পানি", "sharing": "বণ্টন",
    "cancer": "ক্যানসার", "treatment": "চিকিৎসা",
    "cadre": "ক্যাডার", "controversy": "বিতর্ক",
    "democracy": "গণতন্ত্র", "history": "ইতিহাস",
    "skills": "দক্ষতা", "habit": "অভ্যাস", "learning": "শেখা",
    "competition": "প্রতিযোগিতা", "workplaces": "কর্মক্ষেত্র",
    "roommate": "রুমমেট", "flat": "ফ্ল্যাট",
    "dead body": "মরদেহ", "body": "মরদেহ",
    "terminal": "টার্মিনাল", "aviation": "বিমান চলাচল",
    "cooperation": "সহযোগিতা", "chapter": "অধ্যায়",
    "graduation": "উত্তরণ", "partner": "অংশীদার",
    "law": "আইন", 
    "information": "তথ্য", "commissioner": "কমিশনার",
    "chief": "প্রধান", "chief information commissioner":
        "প্রধান তথ্য কমিশনার",
    "market": "বাজার", 
    "global": "বিশ্ব", "automaker": "গাড়ি নির্মাতা",
    "european union": "ইউরোপীয় ইউনিয়ন", "eu": "ইইউ",
    "india-eu": "ভারত-ইইউ",
    "meeting": "বৈঠক", "crisis": "সংকট",
    "middle east": "মধ্যপ্রাচ্য", "berlin": "বার্লিন",
    "türkiye": "তুরস্ক", "turkiye": "তুরস্ক",
    "pakistan": "পাকিস্তান", "egypt": "মিসর",
    "saudi arabia": "সৌদি আরব", "south korean": "দক্ষিণ কোরিয়ার",
    "south korea": "দক্ষিণ কোরিয়া", "wartime": "যুদ্ধকালীন",
    "control": "নিয়ন্ত্রণ", "progress": "অগ্রগতি",
    "uk": "যুক্তরাজ্য", "king": "রাজা", "intervention": "হস্তক্ষেপ",
     "separate": "পৃথক", 
    "establishment": "স্থাপন", 
    "govt": "সরকার", "government": "সরকার",
    
    
    
     "ngos": "এনজিও",
    "ngo": "এনজিও", "citizens": "নাগরিক",
    "survey": "জরিপ", "people": "মানুষ",
    "injured": "আহত", "police": "পুলিশ",
    "activists": "কর্মী", "clash": "সংঘর্ষ",
    "embezzlement": "আত্মসাৎ", "parliament": "সংসদ",
    "repair": "মেরামত", "project": "প্রকল্প",
    
    "lounge": "লাউঞ্জ", "prayer": "নামাজ", "room": "কক্ষ",
    "expatriate": "প্রবাসী", "airport": "বিমানবন্দর",
    "returnee": "প্রত্যাবর্তনকারী", "minister": "মন্ত্রী",
    "workers": "শ্রমিক", "worker": "শ্রমিক",
    "highway": "মহাসড়ক", "blockade": "অবরোধ",
    "wage": "মজুরি", "delayed": "বিলম্বিত",
    "platoons": "প্লাটুন", "platoon": "প্লাটুন",
    "security": "নিরাপত্তা", "districts": "জেলা",
    "district": "জেলা", "deployed": "মোতায়েন",
    "bgb": "বর্ডার গার্ড বাংলাদেশ", "statement": "বিবৃতি",
    "bail": "জামিন", "bond": "বন্ড", "judiciary": "বিচার বিভাগ",
    "corruption": "দুর্নীতি", "e-bail": "ই-জামিন",
    "injured": "আহত", "killed": "নিহত", "arrested": "গ্রেপ্তার",
    "election": "নির্বাচন", "polls": "নির্বাচন", "poll": "নির্বাচন",
    "loan": "ঋণ", "programme": "কর্মসূচি", "program": "কর্মসূচি",
    "mission": "মিশন", "talks": "আলোচনা", "discussion": "আলোচনা",
    "admission": "ভর্তি", "applications": "আবেদন",
    "fellowship": "ফেলোশিপ", "photographers": "আলোকচিত্রী",
    "basis": "বেসিস", "official": "কর্মকর্তা",
    "lakh": "লাখ", "crore": "কোটি",
    
})

# Unit word -> Bengali (single unit, never duplicated).
BN_UNIT = {
    "billion": "বিলিয়ন", "million": "মিলিয়ন",
    "trillion": "ট্রিলিয়ন", "crore": "কোটি", "lakh": "লাখ",
    "thousand": "হাজার", "percent": "শতাংশ", "%": "%",
    "tonnes": "টন", "tonne": "টন", "tons": "টন", "ton": "টন",
    "kilometres": "কিলোমিটার", "km": "কিলোমিটার",
    "megawatt": "মেগাওয়াট", "MW": "মেগাওয়াট", "GW": "গিগাওয়াট",
    "dollar": "ডলার", "dollars": "ডলার", "USD": "ডলার",
    "taka": "টাকা", "bpd": "ব্যারেল",
    "°C": "ডিগ্রি সেলসিয়াস",
    # 2026-12-10 (Phase A, Dec 1 CA07): the spelled-out unit from
    # '40 degrees Celsius' (Step 4 UNITS_AFTER).
    "degrees Celsius": "ডিগ্রি সেলসিয়াস",
    "Celsius": "সেলসিয়াস",
}
BN_CURRENCY = {"USD": "ডলার", "GBP": "পাউন্ড", "EUR": "ইউরো",
               "Tk": "টাকা", "BDT": "টাকা", "টাকা": "টাকা"}

# Bengali verb forms a composed sentence must contain at least one
# of (checked as substrings — the forms below are stems/endings).
BN_VERB_FORMS = (
    "উঠলে", "পারে", "পারেন", "কমতে পারে", "থাকতে পারে",
    "হতে পারে", "হতে পারত", "বাড়তে পারে", "কমতে পারত",
    "হয়েছে", "হয়েছিল", "হবে", "হচ্ছে", "ছিল", "ছিলেন", "আছে",
    "দাঁড়িয়েছে", "দাঁড়িয়েছিল", "বেড়েছে", "বেড়েছিল", "কমেছে",
    "কমেছিল", "করেছে", "করেছিলেন", "করা হয়েছে", "করা হয়",
    "পেয়েছে", "ঘোষণা করেছে", "অনুষ্ঠিত হয়েছে", "শুরু হয়েছে",
    "দেওয়া হয়েছে", "নেওয়া হয়েছে", "বলা হয়েছে", "জানানো হয়েছে",
    "রয়েছে", "গিয়েছে", "এসেছে", "চলছে", "হয়",
    "দিয়েছে", "দিয়েছেন", "দিল", "দিলেন", "করবেন", "করবে", "নিয়েছে", "নিয়েছেন",
    "হয়েছেন", "করেছেন", "বলেছেন", "জানিয়েছে", "জানিয়েছেন",
    "পেয়েছেন", "যায়নি", "যাবে", "যায়", "যান", "যাই", "যাচ্ছে",
    "যাচ্ছেন", "বলেন", "শুরু করেছেন",
    "বললেন", "বলল", "করলেন", "করল", "করে", "করেন",
    "করছে", "কিনবে", "কিনেছে", "খুলবে", "খুলেছে", "গড়লেন",
    "গড়েছে", "গেছে", "ছাড়িয়েছে", "জিতেছে", "দেবে", "নেমেছে",
    "পড়বে", "পড়েছে", "পাঠাবে", "পাঠিয়েছে", "পাবে", "পৌঁছেছে",
    "ভেঙেছে", "খাচ্ছে", "খোলে", "উঠেছে", "উঠলে", "চলবে", "চলছে",
)

# Period phrases in the quote -> Bengali time phrase (first match
# wins, longest pattern first). A comparison period is marked so
# the sentence uses the "আগের ..." frame.
BN_PERIODS = [
    (r"first four months of the current fiscal year",
     "চলতি অর্থবছরের প্রথম চার মাসে", False),
    (r"first four months of this fiscal year",
     "চলতি অর্থবছরের প্রথম চার মাসে", False),
    (r"in the first four months", "প্রথম চার মাসে", False),
    (r"first four months", "প্রথম চার মাসে", False),
    (r"in four months", "চার মাসে", False),
    (r"four months", "চার মাসে", False),
    (r"in the corresponding period of the previous fiscal year",
     "আগের অর্থবছরের একই সময়ে", True),
    (r"corresponding period of the previous fiscal year",
     "আগের অর্থবছরের একই সময়ে", True),
    (r"a year earlier", "এক বছর আগে", True),
    (r"same period last year", "গত বছরের একই সময়ে", True),
    (r"same period a year ago", "গত বছরের একই সময়ে", True),
    (r"during july-october", "জুলাই-অক্টোবরে", False),
    (r"in july-october", "জুলাই-অক্টোবরে", False),
    (r"july-october", "জুলাই-অক্টোবরে", False),
    (r"in the first quarter", "প্রথম প্রান্তিকে", False),
    (r"first quarter", "প্রথম প্রান্তিকে", False),
    (r"in the first half", "প্রথমার্ধে", False),
    (r"yesterday", "গতকাল", False),
    (r"today", "আজ", False),
]
# Month grid: every 'July-Nov' range and every single month
# ('in November') is a period phrase. Locative: a consonant-final
# month takes 'ে' (নভেম্বরে), a vowel-final one 'য়ে'/'তে'
# (জুলাইয়ে, জানুয়ারিতে).
_BN_MONTH_LOC = {
    "january": "জানুয়ারিতে", "february": "ফেব্রুয়ারিতে",
    "march": "মার্চে", "april": "এপ্রিলে", "may": "মে মাসে",
    "june": "জুনে", "july": "জুলাইয়ে", "august": "আগস্টে",
    "september": "সেপ্টেম্বরে", "october": "অক্টোবরে",
    "november": "নভেম্বরে", "december": "ডিসেম্বরে",
}
_BN_MONTH_NAME = {
    "january": "জানুয়ারি", "february": "ফেব্রুয়ারি",
    "march": "মার্চ", "april": "এপ্রিল", "may": "মে",
    "june": "জুন", "july": "জুলাই", "august": "আগস্ট",
    "september": "সেপ্টেম্বর", "october": "অক্টোবর",
    "november": "নভেম্বর", "december": "ডিসেম্বর",
}
_MONTH_ABBR = {
    "jan": "january", "feb": "february", "mar": "march",
    "apr": "april", "jun": "june", "jul": "july", "aug": "august",
    "sep": "september", "sept": "september", "oct": "october",
    "nov": "november", "dec": "december",
}
for _m1 in _BN_MONTH_NAME:
    for _m2 in _BN_MONTH_NAME:
        if _m1 == _m2:
            continue
        _vars1 = [_m1] + [_s for _s, _f in _MONTH_ABBR.items()
                          if _f == _m1]
        _vars2 = [_m2] + [_s for _s, _f in _MONTH_ABBR.items()
                          if _f == _m2]
        for _a1 in _vars1:
            for _a2 in _vars2:
                _pat = (r"\b" + _a1 + r"[-\u2013\u2014]" + _a2 +
                        r"\b")
                _bn = (_BN_MONTH_NAME[_m1] + "-" +
                       _BN_MONTH_LOC[_m2])
                BN_PERIODS.append((_pat, _bn, False))
for _m, _loc in _BN_MONTH_LOC.items():
    BN_PERIODS.append((r"\bin " + _m + r"\b", _loc, False))
    BN_PERIODS.append((r"\b" + _m + r"\b", _loc, False))
    for _s, _f in _MONTH_ABBR.items():
        if _f == _m:
            BN_PERIODS.append((r"\bin " + _s + r"\b", _loc, False))
            BN_PERIODS.append((r"\b" + _s + r"\b", _loc, False))


EN_PERIODS = [
    (r"first four months of the current fiscal year",
     "in the first four months of the current fiscal year", False),
    (r"in the first four months",
     "in the first four months", False),
    (r"first four months", "in the first four months", False),
    (r"in four months", "in four months", False),
    (r"in the corresponding period of the previous fiscal year",
     "in the corresponding period of the previous fiscal year", True),
    (r"a year earlier", "a year earlier", True),
    (r"same period last year", "in the same period last year", True),
    (r"during july-october", "during July-October", False),
    (r"july-october", "during July-October", False),
    (r"in the first quarter", "in the first quarter", False),
    (r"yesterday", "yesterday", False),
    (r"today", "today", False),
]

# Comparison markers (the fact compares with an earlier period).
_COMPARISON_RES = [
    r"corresponding period", r"a year earlier", r"previous fiscal year",
    r"same period", r"year ago", r"year earlier",
]

# Known actors (English quote start / headline) -> Bengali.
BN_ACTORS = {
    "government": "সরকার", "govt": "সরকার", "the government": "সরকার",
    "bangladesh bank": "বাংলাদেশ ব্যাংক",
    "nrb bank": "এনআরবি ব্যাংক",
    "cabinet": "মন্ত্রিসভা", "parliament": "সংসদ",
    "imf": "আইএমএফ", "adb": "এডিবি", "ecnec": "একনেক",
    "world bank": "বিশ্বব্যাংক",
    "supreme court": "সুপ্রিম কোর্ট",
    "election commission": "নির্বাচন কমিশন",
    "eastern refinery": "ইস্টার্ন রিফাইনারি",
    "ministry of land": "ভূমি মন্ত্রণালয়",
    "undp": "ইউএনডিপি",
}



# --- Verb classes for the label/sentence logic (2026-12-09 rewrite) ---
# OBJECT_VERBS: the thing measured is the OBJECT after the verb
# ("doubles the deficit", "approves three projects", "lends $200m").
# SUBJECT_VERBS: the thing measured is the SUBJECT before the verb
# ("exports surged 30%", "the deficit widened to $10b").
# AMBIGUOUS_VERBS: "increased rates by 5%" (object) vs "exports
# increased 30%" (subject) — decided by what follows the verb.
_OBJECT_VERBS = {
    "project", "projects", "projected", "projecting",
    "doubles", "double", "triples", "triple", "approves", "approved",
    "approve", "allocates", "allocated", "lends", "lent", "signs",
    "signed", "issues", "issued", "grants", "granted", "provide",
    "provides", "provided", "offers", "offered", "raises", "raised",
    "collects",
    "collected", "earns", "earned", "spends", "spent", "costs",
    "cost", "pays", "paid", "invests", "invested", "disburses",
    "disbursed", "releases", "released", "sanctions", "sanctioned",
    "borrows", "borrowed", "announces", "announced", "reported",
    "reports", "said", "says", "stated", "states", "noted", "notes",
    "revealed", "reveals", "found", "finds", "told", "issue", "plans",
    "plan", "unveils",
    "unveiled", "proposes", "proposed", "cuts", "cut", "lifts",
    "lifted", "boosts", "boosted", "greenlights", "greenlit",
    "clears", "cleared", "endorses", "endorsed", "passes", "passed",
    "lower", "lowers", "lowered",
    "decides", "decided", "sets", "set", "begins", "began",
    "starts", "started", "launches", "launched", "holds", "held",
    "opens", "opened", "inaugurates", "inaugurated",
    "exported", "imported",
    "greenlighted", "greenlight", "greenlights",
    "laid", "lay", "lays",
    "developed", "develop", "develops",
    "access", "accesses", "accessed",
    "disburses", "disburse", "disbursed",
    # 2026-12-10 (Phase A, Dec 2 Rooppur): 'the remaining two
    # shipments carried 48 fuel assemblies' labelled itself
    # 'remaining two shipments carried' — 'carried' was not a
    # label verb, so the verb rode into the label. It takes its
    # object as the label ('fuel assemblies'), not its subject.
    "carried", "carry", "carries",
    # 2026-12-10 (Phase A, Dec 1 CA03): 'suffers annual economic
    # losses' carried the verb 'suffers' into the label, so the
    # sentence read 'The suffers annual economic losses rose to
    # $15.2 billion.' 'Suffers' takes its object as the label
    # ('annual economic losses'), not its subject.
    "suffers", "suffer", "suffered",
    # 2026-12-10 (Phase A, Dec 2 CA02): 'He pointed to a
    # discrepancy of nearly $10 billion' labelled itself 'he
    # pointed to a discrepancy' — 'pointed' was not a label verb,
    # so the verb rode into the label. It takes its object as the
    # label ('discrepancy'), not its subject.
    "pointed", "point", "points",
    # 2026-12-10 (Phase A, Dec 2 CA05): 'will see its legislature
    # expand to 605 members' labelled itself 'see its legislature'
    # — 'see' was not a label verb. It takes its object as the
    # label ('its legislature'), not its subject.
    "see", "sees", "saw",
    "sells", "sell", "sold", "buys", "buy", "bought",
    "ships", "ship", "shipped", "produces", "produce",
    "produced", "supplies", "supply", "supplied",
    "manufactures", "manufacture", "manufactured",
}
_SUBJECT_VERBS = {
    "account", "accounts",
    "rose", "rises", "rise", "fell", "falls", "fall", "surged",
    "surges", "surge", "jumped", "jumps", "jump", "dropped", "drops",
    "drop", "declined", "declines", "decline", "climbed", "climbs",
    "exceeded", "exceeds", "exceed",
    "climb", "widened", "widens", "widen", "narrowed", "narrows",
    "narrow", "soared", "soars", "soar", "plunged", "plunges",
    "plunge", "shrank", "shrinks", "shrink", "slumped", "slumps",
    "slump", "stood", "stands", "stand", "reached", "reaches",
    "reach", "recorded", "records", "record", "remained", "remains",
    "remain", "hit", "hits", "totalled",
    "totaled", "amounted", "amounts", "amount",
    "showed", "shows", "show", "rising", "falling", "increasing",
    "decreasing", "growing", "surging", "jumping", "dropping",
    "declining", "climbing", "widening", "narrowing", "soaring",
    "plunging", "shrinking", "slumping", "expanding",
    "upgrading", "including", "covering", "supporting",
    "receives", "receive", "received", "gets", "get", "got",
    "participated", "participate", "participates",
    "traded", "clocked", "clock",
    # 2026-12-10 (Phase A, Dec 1 CA08): 'reflected' ends a noun
    # phrase in _label_after_number — 'receiving $1 billion in
    # remittances reflected the collective efforts' labelled itself
    # 'remittances reflected collective'.
    "reflected", "reflect", "reflects",
    # 2026-12-10 (Phase A, Dec 1 CA11): 'Delegates called for at
    # least 40%' labelled itself 'delegates called for at least' —
    # the phrasal verb 'called for' was not a label verb, so the
    # label carried it into the card question and the sentence.
    "called", "calls",
}
# Extra fragment verbs for the label-verb check only (not
# used by the subject/object derivation): a label carrying one
# of these is a sentence fragment, not a noun phrase.
_LABEL_VERB_EXTRA = {
    "crippled", "disrupted", "halted", "suspended", "delayed",
    "damaged", "destroyed", "blocked", "slashed", "fuelled",
    "fueled", "drove", "led", "caused", "forced", "prompted",
    "triggered", "sparked", "witnessed", "faced", "affected",
    "produced", "manufactured", "shipped", "sold", "bought",
    "generated", "created", "built", "constructed", "installed",
    "continued", "became", "turned", "saw",
    "smash", "smashes", "smashed", "surpass", "surpasses",
    "surpassed", "secure", "secures", "secured", "securing",
    "lower", "lowers", "lowered", "break", "breaks", "broke",
    "breaking", "follow", "follows", "followed", "shatter",
    "shatters", "shattered", "record", "records", "recorded",
    "win", "wins", "won", "winning", "lose", "loses", "lost",
    "occurring", "happening", "occur", "occurs", "occurred",
    "execute", "benefit", "raise", "accounted",
    "honours", "honors", "overtook", "overtake",
    "gained", "gain", "puts", "comprises", "comprise",
    "intercepted", "intercept", "outlined", "conducted",
    "planned", "handed", "sent", "send", "sends", "lend",
}


# Copula verbs: the label is the predicate after the verb
# ('the initiatives are the Upazila Health Complex Expansion
# Project' -> the project, not 'the initiatives').
_COPULA_VERBS = {"is", "are", "was", "were"}
_AMBIGUOUS_VERBS = {
    "increased", "increases", "increase", "decreased", "decreases",
    "decrease", "grew", "grows", "grow", "expanded", "expands",
    "expand", "doubled", "tripled",
}
_LABEL_VERB_CLASS = {}
for _v in _OBJECT_VERBS:
    _LABEL_VERB_CLASS[_v] = "object"
for _v in _SUBJECT_VERBS:
    _LABEL_VERB_CLASS[_v] = "subject"
for _v in _AMBIGUOUS_VERBS:
    _LABEL_VERB_CLASS[_v] = "ambiguous"
for _v in _COPULA_VERBS:
    _LABEL_VERB_CLASS[_v] = "object"
# Verb-looking words that are nouns when followed by 'of' ('a
# combined cost of Tk...' — 'cost' is the noun, not a verb).
_NOUN_LIKE_VERBS = {
    "cost", "costs", "total", "totals", "amount", "amounts",
    "value", "values", "level", "levels", "number", "numbers",
    "rate", "rates", "figure", "figures",
}

# A clause part that only introduces the value ('costing Tk...',
# 'worth Tk...') names nothing — the label lives in the previous
# comma-part.
_VALUE_INTRODUCERS = {
    "costing", "worth", "valued", "amounting", "totalling",
    "totaling", "allocation",
}

# A verb-object rest that is only a determiner ('plans to issue
# another Tk1,000cr bond') names nothing — the noun after the
# number is the label.
_DETERMINERS = {
    "another", "a", "an", "the", "more", "additional", "further",
    "new", "one",
}

# Phrases in search order (longest first) for the label verb scan.
_LABEL_VERB_ORDER = sorted(_LABEL_VERB_CLASS, key=len, reverse=True)

# The verb's object is the amount itself ('lends $200m'): name the
# thing lent / signed / issued instead of the actor.
_NOMINALISE = {
    "lends": "loan", "lent": "loan", "signs": "agreement",
    "signed": "agreement", "issues": "bond", "issued": "bond",
    "approves": "approval", "approved": "approval",
    "allocates": "allocation", "allocated": "allocation",
    "raises": "amount raised", "raised": "amount raised",
    "collects": "amount collected", "collected": "amount collected",
    "earns": "earnings", "earned": "earnings",
    "spends": "spending", "spent": "spending",
    "grants": "grant", "granted": "grant",
    "provides": "assistance", "provided": "assistance",
    "announces": "announcement", "announced": "announcement",
    "sells": "dollars sold", "sell": "dollars sold",
    "sold": "dollars sold",
    "disburses": "loans", "disburse": "loans",
    "disbursed": "loans",
    "buys": "amount bought", "buy": "amount bought",
    "bought": "amount bought",
    "ships": "amount shipped", "ship": "amount shipped",
    "shipped": "amount shipped",
    "produces": "amount produced", "produce": "amount produced",
    "produced": "amount produced",
    "supplies": "amount supplied", "supply": "amount supplied",
    "supplied": "amount supplied",
    "manufactures": "amount manufactured",
    "manufacture": "amount manufactured",
    "manufactured": "amount manufactured",
    "proposes": "proposal", "proposed": "proposal",
    "plans": "plan", "planned": "plan",
}

# A label that is only an organisation suffix is not the thing
# measured ('PLC', 'Bank', 'Ltd') — the noun after the number is.
_ORG_ONLY_LABELS = {
    "plc", "ltd", "bank", "company", "corporation", "group",
    "government", "govt", "authority", "ministry", "division",
    "department", "board", "commission",
}

# Trailing adverbial phrases that are not part of a label.
_LABEL_PP_DROP = (
    "on a solo basis", "on a consolidated basis", "on average",
    "in real terms", "at current prices", "on a yearly basis",
    "year-on-year", "year on year",
)
# Number words at the start of a label ('three healthcare projects').
_NUMBER_WORDS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight",
    "nine", "ten", "eleven", "twelve",
}
# Unit words: never a label.
_UNIT_WORDS = {
    "crore", "crores", "billion", "million", "trillion", "lakh",
    "thousand", "percent", "per cent", "cent", "cents", "%", "taka",
    "dollar",
    "dollars", "usd", "tonne", "tonnes", "ton", "tons", "km", "mw",
    "gw", "bpd", "bn", "mn", "cr", "b", "t", "m", "k",
}
# Months: a value followed by one is a DATE, not a quantity.
_MONTHS = {
    "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep",
    "sept", "oct", "nov", "dec",
}

# Direction phrases with their direction and verb class. 'action':
# the value is the AMOUNT of the action, not a change ('raised
# Tk775cr' -> level frame). 'state': a level. The actor frames
# are approval / announce / launch / sign / start / event /
# decision.
_DIRECTION_CLASS = [
    ("nearly doubled", "double"), ("almost doubled", "double"),
    ("more than doubled", "double"), ("doubled", "double"),
    ("doubles", "double"), ("tripled", "double"), ("triples", "double"),
    ("widened", "up"), ("widens", "up"),
    ("narrowed", "down"), ("narrows", "down"),
    ("increased", "up"), ("increases", "up"), ("increase", "up"),
    ("decreased", "down"), ("decreases", "down"), ("decrease", "down"),
    ("rose", "up"), ("rises", "up"), ("rise", "up"),
    ("rising", "up"),
    ("grew", "up"), ("grows", "up"), ("grow", "up"),
    ("growing", "up"),
    ("climbed", "up"), ("jumped", "up"), ("surged", "up"),
    ("jump", "up"), ("jumps", "up"),
    ("surge", "up"), ("surging", "up"),
    ("expanded", "up"), ("soared", "up"), ("soaring", "up"),
    ("fell", "down"), ("falls", "down"), ("fall", "down"),
    ("falling", "down"),
    ("exceeded", "exceed"), ("exceeds", "exceed"),
    ("exceed", "exceed"),
    ("dropped", "down"), ("declined", "down"), ("declines", "down"),
    ("declining", "down"),
    ("shrank", "down"), ("slumped", "down"), ("plunged", "down"),
    ("plunging", "down"),
    ("cut", "down"), ("cuts", "down"),
    ("raised", "level"), ("raises", "level"),
    ("sells", "level"), ("sell", "level"), ("sold", "level"),
    ("buys", "level"), ("buy", "level"), ("bought", "level"),
    ("ships", "level"), ("ship", "level"), ("shipped", "level"),
    ("produces", "level"), ("produce", "level"),
    ("produced", "level"),
    ("supplies", "level"), ("supply", "level"),
    ("supplied", "level"),
    ("manufactures", "level"), ("manufacture", "level"),
    ("manufactured", "level"),
    ("collected", "level"), ("earned", "level"), ("spent", "level"),
    ("allocated", "level"), ("lent", "level"), ("lends", "level"),
    ("granted", "level"), ("provided", "level"),
    ("provides", "level"), ("provide", "level"),
    ("create", "level"), ("creates", "level"), ("created", "level"),
    ("sent", "send"), ("send", "send"), ("sends", "send"),
    ("receives", "level"), ("receive", "level"), ("received", "level"),
    ("gained", "up"), ("gain", "up"),
    ("offered", "level"), ("cost", "level"), ("paid", "level"),
    ("invested", "level"), ("disbursed", "level"),
    ("released", "level"), ("sanctioned", "level"),
    ("borrowed", "level"), ("issued", "level"), ("issues", "level"),
    ("disburses", "level"), ("disburse", "level"),
    ("stood", "level"), ("stands", "level"),
    ("reached", "level"), ("reaches", "level"),
    ("recorded", "level"), ("remained", "level"),
    ("remains", "level"), ("hit", "level"),
    ("was", "level"), ("is", "level"), ("were", "level"),
    ("are", "level"), ("totalled", "level"), ("totaled", "level"),
    ("amounted", "level"),
    ("approved", "approval"), ("approves", "approval"),
    ("approve", "approval"), ("greenlights", "approval"),
    ("greenlighted", "approval"), ("greenlight", "approval"),
    ("greenlighting", "approval"),
    ("greenlit", "approval"), ("cleared", "approval"),
    ("endorsed", "approval"), ("passed", "approval"),
    ("account for", "share"), ("accounts for", "share"),
    ("announced", "announce"), ("announces", "announce"),
    ("unveiled", "announce"), ("unveils", "announce"),
    ("launched", "launch"), ("launches", "launch"),
    ("signed", "sign"), ("signs", "sign"),
    ("began", "start"), ("started", "start"), ("starts", "start"),
    ("held", "event"), ("took place", "event"),
    ("inaugurated", "event"), ("opened", "event"),
    ("decided", "decision"), ("decides", "decision"),
    ("set up", "decision"),
    # A demand ('Delegates called for at least 40% ...') is a
    # demand, never a level ('Delegates became 40%'). Bare
    # 'demand'/'demands' are left out on purpose: as nouns ('the
    # demand rose', 'workers' demands') they would steal the
    # direction from the real change verb. (2026-12-10, Phase A
    # Dec 1 CA11.)
    ("called for", "demand"), ("calls for", "demand"),
    ("demanded", "demand"),
    # A 'send' is never a level ('The expatriate Bangladeshis
    # stood at $3.75 billion' — they SENT it). An overstatement
    # is never a level either ('The GDP growth stood at 1.13
    # percent' — it was OVERSTATED BY 1.13 points).
    # (2026-12-10, Phase A Dec 2 CA03/CA02.)
    ("overstated by", "overstate"), ("understated by", "understate"),
]
_DIRECTION_VERB_CLASS = {}
for _p, _d in _DIRECTION_CLASS:
    if _d in ("approval", "announce", "launch", "sign", "start",
              "event", "decision", "demand", "send", "overstate",
              "understate"):
        _DIRECTION_VERB_CLASS[_p] = _d
    elif _d == "level" and _p in (
            "raised", "raises", "collected", "earned", "spent",
            "allocated", "lent", "lends", "granted", "provided",
            "provides", "provide", "sent", "send", "sends",
            "receives", "receive", "received",
            "offered", "cost", "paid", "invested", "disbursed",
            "released", "sanctioned", "borrowed", "issued", "issues",
            "disburses", "disburse", "disbursed",
            "sells", "sell", "sold", "buys", "buy", "bought",
            "ships", "ship", "shipped", "produces", "produce",
            "produced", "supplies", "supply", "supplied",
            "manufactures", "manufacture", "manufactured"):
        _DIRECTION_VERB_CLASS[_p] = "action"
    elif _d == "level":
        _DIRECTION_VERB_CLASS[_p] = "state"
    else:
        _DIRECTION_VERB_CLASS[_p] = "change"

# Common English words: a leftover Latin token that is one of these
# is untranslated prose, never a proper noun — drop it from Bengali
# text (even when capitalised by position). Proper nouns (China,
# Turkey, UCB, ADB) are not in this list.
_EN_COMMON_WORDS = set("""the a an in on at to of for by with from as is are
was were has have had will would can could be been it its this that these
those he she they we you i and or but so then than more most other some any
each when while who whom which what how why after before over under into
about not no nor only own same too very just also exports export imports
chip
import trade deficit surplus growth rate rates price prices revenue profit
profits reserves inflation budget economy production sales loans loan
deposits remittance value total number figure level share shares index
output income spending investment demand supply target collection
allocation government bank banks central fiscal year month day week quarter
annual current previous first second third new record high higher highest
low lower lowest big small major main key top net gross per cent rose fell
increased decreased grew surged jumped dropped declined climbed widened
narrowed stood reached recorded remained hit approved announced launched
signed began held decided set plans plan project projects scheme programme
program meeting decision report data showed show said says told according
following amid among between through during under over despite versus vs
via etc eg ie up down out off back forward today yesterday tomorrow now
still already even really much many few several all both every one two
three four five six seven eight nine ten amount raised collected earned
spent allocated lent granted provided offered cost paid invested disbursed
released sanctioned borrowed issued agreement bond approval assistance
announcement proposal capital shortfall earnings healthcare hospital
hospitals school schools college university student students teacher
teachers doctor doctors patient patients disease virus flood cyclone
drought rain temperature climate environment forest river sea ocean
mountain city village district division upazila union ward parliament
court police army navy minister secretary chairman director governor
president adviser ambassador power energy distribution network capacity
lines gas oil fuel food rice wheat cotton garment garments textile jute tea
fish agriculture industry industries manufacturing services tourism
transport railway road roads bridge port airport""".split())


def is_bn_text(text):
    """True when the text carries more Bengali-script chars than
    Latin ones — a Bengali-source quote or headline."""
    t = str(text or "")
    bn = sum(1 for ch in t if "\u0980" <= ch <= "\u09ff")
    lat = sum(1 for ch in t if ch.isascii() and ch.isalpha())
    return bn > lat and bn > 0


def fact_is_date_value(quote, value):
    """True when the value's number is a calendar date in the quote
    ('15 November', '29 October 2006', '10 January') — a date is
    not a quantity and must never be composed as a level or a
    change."""
    q = to_latin_digits(_clean(quote))
    v = to_latin_digits(str(value).strip().replace(",", ""))
    if not re.fullmatch(r"\d{1,2}", v):
        return False
    # The second year of a year range ('established in 1946-47',
    # 'the 2026-27 fiscal year'): a year fragment, never a count.
    if re.search(r"(?:19|20)\d\d\s*[\-\u2013\u2014]\s*" +
                 re.escape(v) + r"\b", q):
        return True
    months = "|".join(sorted(_MONTHS, key=len, reverse=True))
    if re.search(
        r"(?<![\d])" + re.escape(v) + r"(?:st|nd|rd|th)?\b"
        r"(?:\s+\w+){0,2}\s+(?:" + months + r")\b", q, re.I):
        return True
    # Month-first order ('December 3', 'Dec 12'): the month
    # precedes the day number.
    return bool(re.search(
        r"(?:^|[\s(,])(?:" + months + r")\s+" +
        re.escape(v) + r"(?:st|nd|rd|th)?\b", q, re.I))


def _clean_label_phrase(text):
    text = re.sub(r"(?i)^\s*(as much as|as much|up to|at least|"
                  r"more than|less than|around|about|nearly|almost)\s+",
                  "", text or "").strip()
    """A noun phrase cleaned into a label: strip leading/trailing
    function words, trailing adverbial phrases, leading number
    words and possessives."""
    t = _clean(text)
    if ";" in t:
        t = t.split(";")[-1].strip()
    for _wd in ("monday", "tuesday", "wednesday", "thursday",
                "friday", "saturday", "sunday"):
        _m = re.search(r"\b" + _wd + r"\b", t.lower())
        if _m:
            t = t[_m.end():].strip(" ,;:")
    for pp in _LABEL_PP_DROP:
        if t.lower().endswith(pp):
            t = t[:len(t) - len(pp)].strip(" ,;:")
    words = t.split()
    while words and words[-1].strip(",;:").lower() in _LABEL_TAIL_DROP:
        words.pop()
    while words and words[0].strip(",;:").lower() in _LABEL_LEAD_DROP:
        words.pop(0)
    while words and words[0].strip(",;:").lower() in _NUMBER_WORDS:
        words.pop(0)
    if len(words) > 2 and words[0].lower().endswith(("'s", "s'")):
        words = words[1:]
    out = " ".join(words).strip(" ,;:(").rstrip(".")
    for _pp in (" between ", " among ", " against ", " versus ",
                " vs ", " as part of "):
        if _pp in " " + out.lower() + " ":
            _i = (" " + out.lower() + " ").find(_pp)
            out = out[:_i].strip()
            break
    if "," in out:
        out = out.split(",")[0].strip()
    _months = {"jan", "feb", "mar", "apr", "may", "jun", "jul",
               "aug", "sep", "sept", "oct", "nov", "dec"}
    out = " ".join(
        w for w in out.split()
        if w.strip(",;:").lower() not in _months).strip(" ,;:")
    # A bare dash token is punctuation, never part of a label
    # ('Twelve people -- 10 men...' gave the label 'people --').
    # (2026-12-10, Phase A Dec 3 CA05.)
    out = " ".join(
        w for w in out.split()
        if w.strip(",;:") not in ("--", "—", "–")).strip(" ,;:")
    return out


_MONTH_WORDS = {
    "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december",
    "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept",
    "oct", "nov", "dec",
}


_PERIOD_PHRASES = {
    "corresponding period", "same period", "previous period",
    "previous fiscal year", "same period last year",
    "corresponding period of the previous fiscal year",
    "previous year", "last year", "a year earlier",
    "same time last year", "year ago", "year earlier",
}


def _is_period_label(word):
    """A period phrase ('corresponding period', 'same period') is
    when the number happened, never what it measures."""
    w = (word or "").strip(",;:.").lower()
    if w in _PERIOD_PHRASES:
        return True
    return any(w.startswith(x) for x in (
        "corresponding period", "same period", "previous period",
        "previous fiscal year"))


def _is_month_label(word):
    """A month or month-range word ('November', 'July-Nov',
    'Nov') is a period, never the thing a number measures."""
    w = (word or "").strip(",;:.").lower()
    if w in _MONTH_WORDS:
        return True
    parts = re.split(r"[-\u2013\u2014/]", w)
    return len(parts) == 2 and all(x in _MONTH_WORDS for x in parts)


# Change verbs: never a noun in the phrase after the number.
_CHANGE_VERBS = {
    "begins", "began", "begin", "starts", "started", "start",
    "rises", "rose", "rise", "falls", "fell", "fall",
    "doubles", "doubled", "double", "increases", "increased",
    "increase", "decreases", "decreased", "decrease",
    "grows", "grew", "grow", "reaches", "reached", "reach",
    "hits", "hit", "cuts", "cut", "raises", "raised", "raise",
    "climbs", "climbed", "climb", "jumps", "jumped", "jump",
    "surges", "surged", "surge", "drops", "dropped", "drop",
    "declines", "declined", "decline", "expands", "expanded",
    "expand", "widens", "widened", "widen", "narrows", "narrowed",
    "narrow", "remains", "remained", "remain",
}


def _label_after_number(after):
    """The noun phrase right after the value's number ('Tk61,671cr
    health push' -> 'health push'; '$200m loan agreement' ->
    'loan agreement'; '900 fault locator sets' -> 'fault locator
    sets'). Unit words and articles are skipped; a verb, a
    preposition, a digit, an opening bracket, or a list boundary
    (',' / ';') ends the phrase. At most 3 words — a proper name
    ('Palli Bidyut Samities') needs all three. A trailing unit
    word with punctuation ('crore.') is a unit, never the label."""
    # 'through the issuance of' is a preamble, never the noun
    # ('Tk250cr through the issuance of preference shares' ->
    # 'preference shares').
    after = re.sub(r"(?i)\bthrough the issuance of\b", "", after)
    words = after.split()
    out = []
    for _wi, w in enumerate(words):
        lw = w.strip(",;:().").lower()
        if not lw:
            continue
        if not out and lw == "per" and \
                _wi + 1 < len(words) and \
                words[_wi + 1].strip(",;:.").lower() in ("cent", "cents"):
            continue  # 'per cent' is the unit %, not the label
        if lw in ("go", "goes", "went", "come", "comes", "came"):
            break  # a verb ends the noun phrase
        if lw in _UNIT_WORDS or lw in ("the", "a", "an") or \
                lw in ("nd", "st", "rd", "th"):
            # A unit word that closes a list item ('crore; the
            # Construction...') ends the phrase: the noun after
            # the ';' belongs to the next item.
            if w.rstrip().endswith((";", ",")):
                break
            continue
        if lw in _LABEL_TAIL_DROP or lw in ("to", "for", "in", "on",
                                            "at", "with", "by", "from",
                                            "of", "and", "through",
                                            "including", "between",
                                            "among", "against", "versus",
                                            "vs", "east", "west", "north",
                                            "south", "northeast",
                                            "northwest", "southeast",
                                            "southwest", "compared",
                                            "expected", "after", "each",
                                            "across", "over", "under",
                                            "or", "nor", "but"):
            if lw in ("of", "in") and not out:
                continue  # '% of women' / '10 lakh in loans' / '62
                # per cent of the group's exports': the label
                # follows the preposition.
            break
        if lw in ("account", "accounts") and \
                _wi + 1 < len(words) and \
                words[_wi + 1].strip(",;:.").lower() == "for":
            break  # 'account for' is the share verb, not a noun
        # A verb ends the phrase — unless it is a plural noun that
        # merely looks like a verb ('fault locator sets': 'sets'
        # after two nouns is the noun, not the verb), or a
        # participial adjective before its noun ('10 exporting
        # industrial groups': 'exporting' modifies 'groups').
        if lw in _LABEL_VERB_CLASS and (
                not out or lw.endswith(("ed", "ing")) or lw in (
                    "rose", "fell", "stood", "was", "is", "are",
                    "will", "would", "has", "have", "had", "doubles",
                    "double")):
            if lw.endswith("ing") and not out:
                _nx = words[_wi + 1].strip(",;:.").lower() \
                    if _wi + 1 < len(words) else ""
                if _nx and _nx not in _LABEL_VERB_CLASS and \
                        _nx not in ("to", "for", "in", "on", "at",
                                    "with", "by", "from", "of", "and",
                                    "through", "including", "between",
                                    "among", "against", "versus", "vs"):
                    out.append(w.strip(",;:").rstrip("."))
                    continue
            break
        if out and lw in _CHANGE_VERBS:
            break  # 'land records begins' -> 'land records'
        if w.startswith("("):
            break
        if re.search(r"\d", w):
            break
        # A new proper name starts a new phrase ('upazilas
        # Eastern Bank' -> 'upazilas', never 'upazilas Eastern').
        if out and w[:1].isupper() and out[-1][:1].islower():
            break
        out.append(w.strip(",;:()").rstrip("."))
        if len(out) >= 3:
            break
        if w.rstrip().endswith((";", ",")):
            break
    return " ".join(out)


def _is_bn_decimal_fragment(quote, value):
    """True when the value is the first part of a Bengali decimal
    ('৭ দশমিক ১' is 7.1, not 7; '৪ দশমিক ৪' is 4.4, not 4) —
    the fact's number is wrong and must never be composed."""
    q = _norm_bn_text(_clean(quote))
    v = to_bn_digits(str(value).strip().replace(",", ""))
    idx = q.find(v)
    if idx < 0:
        return False
    after = q[idx + len(v):][:16]
    return _norm_bn_text("দশমিক") in after


def _bn_label_after_number(quote, value):
    """The Bengali noun right after the number ('৯৫ আসনে' ->
    'আসন', '৪টি আসন' -> 'আসন', '৭১ শতাংশের' -> 'শতাংশ').
    Bengali numbers are followed by their noun, not preceded."""
    q = _clean(quote)
    v_bn = to_bn_digits(str(value).strip().replace(",", ""))
    idx = q.find(v_bn)
    if idx < 0:
        return ""
    rest = q[idx + len(v_bn):].strip()
    words = rest.split()
    if not words:
        return ""
    w = words[0].strip(",;:।")
    if w in ("থেকে", "পর্যন্ত", "পর", "আগে", "পরে", "মধ্যে",
             "জন্য", "দিকে", "সঙ্গে", "ছাড়া", "পর্যন্ত", "হতে",
             "দশমিক"):
        return ""
    # Strip case/number suffixes: আসনে -> আসন, অঞ্চলে -> অঞ্চল,
    # শতাংশের -> শতাংশ, টি/টা counts are skipped to the next word.
    if w in ("টি", "টা", "জন", "খানা"):
        if len(words) > 1:
            w = words[1].strip(",;:।")
        else:
            return ""
    # A known label noun is never suffix-stripped: 'ইটভাটা' (brick
    # kiln) ends in টা but is not 'ইটভা' + counter, and
    # 'বিশ্ববিদ্যালয়' ends in য় but is the noun itself. The label
    # map is defined later in the module; resolved at call time.
    if _norm_bn_text(w) not in _BN_LABEL_EN_NORM:
        for suf in ("গুলোর", "গুলো", "দের", "ের", "ে", "য়",
                    "টি", "টা"):
            if _norm_bn_text(w).endswith(_norm_bn_text(suf)) \
                    and len(w) > len(suf):
                w = _norm_bn_text(w)[:len(_norm_bn_text(w))
                                      - len(_norm_bn_text(suf))]
                break
    if not w or not re.search(r"[\u0980-\u09ff]", w):
        return ""
    return w


def _relator(quote, value):
    """'by'/'to'/'' — the preposition between the change verb and
    the value's number in the fact's own clause. 'Exports rose
    30%' has none (a % change is a change BY that amount);
    'the deficit widened to $10.30b' has 'to'. A 'to' before the
    verb ('exports to Turkey surged') is not the relator."""
    clause = _fact_clause(quote, value) if value else _clean(quote)
    idx = clause.find(str(value))
    if idx < 0:
        idx = clause.find(str(value).replace(",", ""))
    before = clause[:idx] if idx >= 0 else clause
    low = before.lower()
    verb_at = -1
    for phrase in _LABEL_VERB_ORDER:
        m = re.search(r"\b" + re.escape(phrase) + r"\b", low)
        if m and (verb_at < 0 or m.start() < verb_at):
            verb_at = m.end()
    tail = low[verb_at:] if verb_at >= 0 else low
    m = re.findall(r"\b(by|to)\b", tail)
    return m[-1] if m else ""


def _bn_locative(val_bn):
    """The value with the locative suffix for 'দাঁড়িয়েছে':
    'টাকা' -> 'টাকায়', 'ডলার' -> 'ডলারে', a bare number ->
    '২০-এ', '%' -> '%-এ'. (The old code appended 'ে' blindly,
    producing 'টাকাে'.)"""
    v = _clean(val_bn)
    for suf, rep in (("টাকা", "টাকায়"), ("ডলার", "ডলারে"),
                     ("শতাংশ", "শতাংশে"), ("বিলিয়ন", "বিলিয়নে"),
                     ("মিলিয়ন", "মিলিয়নে"), ("ট্রিলিয়ন", "ট্রিলিয়নে"),
                     ("কোটি", "কোটিতে"), ("লাখ", "লাখে"),
                     ("হাজার", "হাজারে"), ("টন", "টনে"),
                     ("মেগাওয়াট", "মেগাওয়াটে"), ("ইউরো", "ইউরোতে"),
                     ("পাউন্ড", "পাউন্ডে"), ("কিলোমিটার", "কিলোমিটারে"),
                     ("ব্যারেল", "ব্যারেলে")):
        if v.endswith(suf):
            return v[:len(v) - len(suf)] + rep
    if v.endswith("%"):
        return v + "-এ"
    if v and v[-1].isdigit():
        return v + "-এ"
    return v
def _clean(text):
    t = str(text or "")
    for _zw in ("\u200b", "\u200c", "\u200d", "\ufeff"):
        t = t.replace(_zw, "")
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------------------
# Script hygiene — never ship mixed scripts
# ---------------------------------------------------------------------------

def bn_clean(text, story_id=""):
    """Raise ValueError if Bengali text carries lowercase Latin prose.

    Capitalised Latin runs are proper nouns and are allowed; a
    lowercase Latin word is untranslated English and must never
    reach the app. (Mirrors the old one-liner salad test, extended
    to every Bengali field.)"""
    s = _clean(text)
    latin = re.findall(r"[A-Za-z]+", s)
    lower = [w for w in latin
             if len(w) > 1 and w.islower()
             and w not in ("of", "and", "the", "for", "in", "on", "at",
                           "to", "by", "with", "from", "per", "vs",
                           "a", "an")]
    if lower:
        raise ValueError(
            f"{story_id}: Bengali text carries untranslated English "
            f"({lower[:4]}): {s[:100]}")
    return s


def bn_salad_check(text, story_id=""):
    """Raise ValueError if Bengali text carries lowercase Latin
    prose — the word-salad signature. Capitalised Latin runs are
    proper nouns (people, places, publications) and are allowed:
    the BN overlay contract keeps those in Latin. A single stray
    lowercase letter (the 'b' left over from '$2b') also fails."""
    t = _clean(text)
    runs = re.findall(r"[A-Za-z]+", t)
    bad = [r for r in runs if r.islower()]
    if bad:
        raise ValueError(
            f"{story_id}: Bengali text carries English salad "
            f"({bad[:3]}): {t[:100]}")
    return t


def en_clean(text, story_id=""):
    """Raise ValueError if English text carries Bengali script."""
    s = _clean(text)
    if _BN_RE.search(s):
        raise ValueError(
            f"{story_id}: English text carries Bengali script: {s[:100]}")
    return s


def _has_bn_verb(text):
    # Normalise both sides: the verb list and the text may spell য়
    # differently (U+09DF vs YA+nukta) while looking identical.
    t = _norm_bn_text(text)
    return any(_norm_bn_text(v) in t for v in BN_VERB_FORMS)


def has_bn_verb(text):
    """Public: does the Bengali text carry a Bengali verb form?"""
    return _has_bn_verb(text)


_EN_VERB_RE = re.compile(
    r"\b(is|are|was|were|has|have|had|will|would|can|could|"
    r"may|might|must|should|shall|be|been|being|"
    r"stood|fell|rose|doubled|widened|increased|decreased|"
    r"reached|approved|announced|launched|signed|began|held|"
    r"recorded|remained|reported|decided|cut|raised|grew|"
    r"jumped|surged|declined|dropped|climbed|expanded|"
    r"unveiled|expects|plans|begins|begun|took|made|gave|"
    r"wins|alleges|records|sweeps|slaps|urges|seeks|calls|breaks|serves|"
    r"falls|rises|doubles|exceeds|fall|rise|"
    r"faces|needs|remains|becomes|carries|shows|leads|follows|"
    r"brings|puts|keeps|goes|comes|happens|says|tells|asks|"
    r"warns|vows|pledges|hails|backs|rejects|claims|insists|"
    r"rules|orders|bans|opens|closes|starts|ends|marks|takes|"
    r"gives|sees|gets|sets|finds|leaves|meets|"
    r"links|ties|connects|blames|credits|accuses|slams|"
    r"criticises|criticizes|condemns|demands|proposes|suggests|"
    r"reveals|confirms|denies|admits|argues|contends|maintains|"
    r"believes|supports|opposes|welcomes|questions|challenges|"
    r"defends|attacks|breaks|break|serves|serve|"
    r"[a-z]+ed|[a-z]+ing)\b", re.I)


def has_en_verb(text):
    """Public: does the English text carry a verb?"""
    return bool(_EN_VERB_RE.search(_clean(text)))


def _drop_latin_lower(text):
    """Drop every token carrying a lowercase Latin run from Bengali
    text (proper nouns in Capitals survive). Last-resort cleaner
    for rendered Bengali lines — a token that survives the lexicon
    untranslated must not reach the app as salad. A single stray
    lowercase letter ('a' from 'a gazette', 'b' from '$2b', 't'
    from '$1.16t') is dropped too: it is always residue, never a
    word."""
    out = []
    for tok in str(text or "").split():
        runs = re.findall(r"[A-Za-z]+", tok)
        if any(r.islower() for r in runs):
            continue
        out.append(tok)
    return " ".join(out)

def _glossary_en_to_bn():
    """English-lower -> Bengali from RULES.md glossary, plus the
    composer's own topic lexicon (composer entries win on clash)."""
    rev = {}
    if load_rules is not None:
        try:
            raw = load_rules().get("glossary", {}) or {}
        except Exception:
            raw = {}
        pairs = {}
        for bn, eng_full in raw.items():
            chunks = [c.strip() for c in str(eng_full).split(";")
                      if c.strip()]
            if not chunks:
                continue
            pairs[bn.strip()] = chunks[0]
            for chunk in chunks[1:]:
                if "=" in chunk:
                    b2, e2 = chunk.split("=", 1)
                    if b2.strip() and e2.strip():
                        pairs[b2.strip()] = e2.strip()
        for bn, eng in pairs.items():
            for alt in re.split(r"[/;]", eng):
                alt = alt.strip().lower()
                if alt:
                    rev.setdefault(alt, bn)
    out = dict(rev)
    out.update(BN_TOPIC)
    return out


_EN_TO_BN = None


def en_to_bn_map():
    global _EN_TO_BN
    if _EN_TO_BN is None:
        _EN_TO_BN = _glossary_en_to_bn()
    return _EN_TO_BN


def translate_phrase_en_to_bn(text):
    """Longest-phrase-first translation of an English noun phrase
    into Bengali. Untranslated lowercase Latin tokens are dropped,
    never left in place (they would be salad); a leftover Latin
    token that is a common English word is dropped too — it is
    prose, not a name ('Exports' capitalised by position is not a
    proper noun). Capitalised tokens that are NOT common words
    survive as proper nouns (people, places, publications)."""
    t = _clean(text)
    mapping = en_to_bn_map()
    # 'X for Y' -> 'Y-এর/দের X' when Y is a known phrase ('minimum
    # monthly wage for garment workers' -> 'পোশাকশ্রমিকদের
    # সর্বনিম্ন মাসিক মজুরি'; 'growth projection for Bangladesh' ->
    # 'বাংলাদেশের প্রবৃদ্ধির পূর্বাভাস').
    _mf = re.match(r"^(.*)\s+for\s+(.+)$", t.strip(), re.I)
    if _mf:
        _x, _y = _mf.group(1).strip(), _mf.group(2).strip()
        _ybn = mapping.get(_y.lower(), "")
        if _ybn and _x:
            _suf = "দের" if _y.lower().endswith("s") and not \
                _y.lower().endswith(("ss", "us")) else "ের"
            t = f"{_ybn}{_suf} {_x}"
    for eng in sorted(mapping, key=len, reverse=True):
        if not eng:
            continue
        t = re.sub(r"\b" + re.escape(eng) + r"\b", mapping[eng], t,
                   flags=re.I)
    # 'X for <country>' -> '<country>ের X' ('growth projection for
    # Bangladesh' -> 'বাংলাদেশের প্রবৃদ্ধির পূর্বাভাস').
    _m = re.match(
        r"^(.*)\s+for\s+(বাংলাদেশ|ভারত|চীন|পাকিস্তান|নেপাল|"
        r"শ্রীলঙ্কা|মিয়ানমার|থাইল্যান্ড|মালয়েশিয়া|ইন্দোনেশিয়া|"
        r"ভিয়েতনাম|জাপান|তুরস্ক|ইরান|ইরাক|রাশিয়া|ইউক্রেন|ভুটান)"
        r"\s*$", t)
    if _m and _m.group(1).strip():
        t = f"{_m.group(2)}ের {_m.group(1).strip()}"
    _m = re.match(r"^চুক্তি\s+(.+?)\s+করা$", t.strip())
    if _m:
        t = f"{_m.group(1)} করার চুক্তি"
    out = []
    for tok in t.split():
        runs = re.findall(r"[A-Za-z]+", tok)
        if not runs:
            out.append(tok)
            continue
        # A token with any lowercase Latin run is untranslated prose.
        if any(r.islower() for r in runs):
            continue
        # Capitalised, but a common English word: prose, not a name.
        core = tok.strip(".,;:!?()\"'\u2019")
        if core.lower() in _EN_COMMON_WORDS:
            continue
        out.append(tok)
    t = re.sub(r"\s+", " ", " ".join(out)).strip(" ,;:")
    return t

def _demand_near(quote, value):
    """A demand ('called for X') only governs a number close to
    the demand verb: 'Delegates called for at least 40%' (2 words)
    is a demand; 'called for revising the treaty ... and all 54
    common rivers' (24 words) is not — the 54 is the rivers, not
    the thing demanded. (2026-12-10, Phase A Dec 2 CA14.)"""
    if not value:
        return False
    q = _clean(quote or "")
    m = re.search(r"\b(called for|calls for|demanded|demands)\b",
                  q, re.I)
    if not m:
        return False
    vi = q.find(str(value).replace(",", ""))
    if vi < 0:
        vi = q.find(str(value))
    if vi < 0 or vi < m.end():
        return False
    return len(q[m.end():vi].split()) <= 8


def fact_direction(quote, value="", unit=""):
    """(direction, verb, verb_class) from the quote's main verb in
    the fact's own clause. 'change': the value is the change or
    the level reached ('rose 30%', 'widened to $10b'). 'action':
    the value is the AMOUNT of the action, not a change ('raised
    Tk775cr', 'earned $214m') — the level frame, never up/down.
    'state': a level ('stood at', 'reached'). The actor frames
    are 'approval'/'announce'/'launch'/'sign'/'start'/'event'/
    'decision'. 'other' when no verb is found."""
    clause = _fact_clause(quote, value) if value else _clean(quote)
    q = clause.lower()
    if re.search(r"\b(did not|do not|does not|didn\u2019t|never|"
                 r"not\s+(?:personally\s+)?(?:use|used|receive|"
                 r"received|get|got))\b", q):
        return "other", "", "other"
    # The MAIN verb is the earliest one in the clause, not the
    # first in the table: 'Ecnec approved five projects ... with
    # a combined cost of Tk72,745cr' is an approval (the verb is
    # 'approved'), not a level ('cost' comes later).
    # The fact's own verb is the one BEFORE its number when one
    # exists ('will provide a $100m loan ... and increase rural
    # employment' — 'provide' governs the $100m, not 'increase');
    # a verb after the number is a subordinate-clause verb.
    _vidx = q.find(str(value).replace(",", "")) if value else -1
    if _vidx < 0 and value:
        _vidx = q.find(str(value))
    _matches = []
    for phrase, direction in _DIRECTION_CLASS:
        m = re.search(r"\b" + re.escape(phrase) + r"\b", q)
        if not m:
            continue
        _prev = q[:m.start()].rstrip().split()
        _prev_w = _prev[-1].lower() if _prev else ""
        _prev2 = [_w.lower() for _w in _prev[-2:]]
        # 'agricultural produce' is a noun, not the verb 'produce';
        # 'restore supply' / 'restore electricity supply' /
        # 'secure supplies' is a noun object.
        if phrase == "produce" and _prev_w in (
                "agricultural", "local", "fresh", "organic"):
            continue
        # A change word after a determiner or possessive is a noun,
        # not a verb ('the rise in carbon emissions' is not a rise
        # that happened — the direction must not come from it).
        # (2026-12-10, Phase A Dec 1 CA03: 'the rise in carbon
        # emissions' made the $15.2bn LOSSES 'rise to' $15.2bn.)
        if phrase in ("rise", "fall", "increase", "decrease",
                      "drop", "climb", "surge", "jump", "decline",
                      "gain", "gains", "growth") and _prev_w in (
                "the", "a", "an", "its", "their", "this", "that",
                "his", "her", "our"):
            continue
        if phrase in ("supply", "supplies") and any(
                _w in ("restore", "secure", "ensure", "maintain",
                       "resume", "cut", "disrupt", "affect", "boost",
                       "increase", "improve") for _w in _prev2):
            continue
        # '18 nominations held by Barbie' is possession, not an event.
        if phrase == "held" and "held by" in q:
            continue
        _matches.append((m.start(), phrase, direction))
    if not _matches:
        return "other", "", "other"
    _before = [t for t in _matches if _vidx < 0 or t[0] < _vidx]
    _at, phrase, direction = min(_before) if _before else min(_matches)
    vclass = _DIRECTION_VERB_CLASS.get(phrase, "change")
    # 'raised by Tk 4,500' is a change, not an amount raised —
    # the relator 'by' decides, whatever the unit is.
    if phrase in ("raised", "raises") and vclass == "action":
        if _relator(quote, value) == "by" or \
                (re.search(r"\bby\b", q) and str(unit).strip() == "%"):
            return "up", phrase, "change"
    return direction, phrase, vclass


def _fact_clause(quote, value):
    """The quote with clauses that belong to a DIFFERENT number
    removed. A comparison/period phrase only describes this fact
    when it sits in the fact's own clause: 'widened to $10.30b
    during July-October, up from $7.55b a year earlier' — the
    '$10.30b' fact is July-October, NOT 'a year earlier' (that
    belongs to $7.55b). Date numbers (7 December, 2026) do not
    taint a clause — only other fact numbers do."""
    q = _clean(quote)
    if not value:
        return q
    val = str(value).replace(",", "")
    # Split on commas that are NOT inside a number ('61,671' must
    # not be torn into '61' and '671' — both halves would then
    # look like different numbers and taint the fact's own clause).
    parts = re.split(r",(?![\d])", q)
    kept = []
    for part in parts:
        nums = re.findall(r"\d[\d,]*(?:\.\d+)?", part)
        # The clause carrying the value is the fact's own clause:
        # it is never tainted, even when another number sits in
        # it ('hit a record $1.16t as exports rose 30.2%' — the
        # 30.2% clause is the fact's, the $1.16t is just there).
        if any(n.replace(",", "") == val for n in nums):
            kept.append(part)
            continue
        tainted = False
        for n in nums:
            if n.replace(",", "") == val:
                continue
            # Date numbers: a 1-2 digit day next to a month name,
            # or a year. A decimal fact number ('11.47') in a part
            # that merely mentions a month still taints it — the
            # month belongs to that other number's period ('in the
            # first four months (July-October)'), not to this fact.
            if re.fullmatch(r"\d{4}", n):
                continue
            if re.fullmatch(r"\d{1,2}", n) and re.search(
                    r"\b(?:january|february|march|april|may|june|"
                    r"july|august|september|october|november|"
                    r"december|jan|feb|mar|apr|jun|jul|aug|sep|"
                    r"sept|oct|nov|dec)\b", part, re.I):
                continue
            tainted = True
            break
        if not tainted:
            kept.append(part)
    return ",".join(kept)


def fact_is_comparison(quote, value=""):
    q = _clean(_fact_clause(quote, value)).lower()
    return any(re.search(p, q) for p in _COMPARISON_RES)


def fact_period(quote, value="", status=""):
    """(bengali period phrase or '', english period phrase or '',
    is_comparison) from the quote — searched only in the fact's
    own clause (see _fact_clause). For a forecast, a bare month
    ('made in July', 'this October') is when the forecast was
    made, not the forecast period — it is dropped, never stated
    as when the forecast happens."""
    q = _clean(_fact_clause(quote, value)).lower()
    q0 = _clean(_fact_clause(quote, value))
    bn_p, en_p, comp = "", "", False
    for pat, bn, is_comp in BN_PERIODS:
        if status == "forecast" and bn in _BN_MONTH_LOC.values():
            continue
        # 'may' the modal verb ('inflation may hit 10.9%') is not
        # the month May: the month is capitalised in the source,
        # the modal is not. (fact_period lowercases the quote, so
        # the bare \bmay\b pattern would match the modal.)
        if bn == "মে মাসে" and not re.search(r"\bMay\b", q0):
            continue
        if re.search(pat, q):
            bn_p, comp = bn, is_comp
            break
    for pat, en, is_comp in EN_PERIODS:
        if re.search(pat, q):
            en_p = en
            comp = comp or is_comp
            break
    if fact_is_comparison(quote, value):
        comp = True
    return bn_p, en_p, comp


def detect_currency(quote, value):
    """'USD' / 'Tk' / '' — from the currency sign glued to the value
    number in the quote ('$2b', 'Tk 355bn', '৳1,000')."""
    if not value:
        return ""
    q = _clean(quote or "")
    idx = q.find(str(value))
    if idx < 0:
        # value with commas: try the comma-less form
        idx = q.find(str(value).replace(",", ""))
    if idx < 0:
        return ""
    before = q[max(0, idx - 3):idx]
    if before.rstrip().endswith("$"):
        return "USD"
    if before.rstrip().endswith(("Tk", "৳")):
        return "Tk"
    if "£" in before:
        return "GBP"
    if "€" in before:
        return "EUR"
    return ""


# ---------------------------------------------------------------------------
# Values: ONE value with ONE correct unit
# ---------------------------------------------------------------------------

def en_value(value, unit="", currency=""):
    """English display value: '$2 billion', '30%', 'Tk 355 crore',
    '1.03 billion'. ASCII digits only, never Bengali."""
    v = _clean(value)
    if not v:
        return ""
    u = _clean(unit)
    if u == "%":
        return v + "%"
    if u.lower() == "percent":
        return v + " percent"
    if u and u.lower() in ("usd", "dollar", "dollars"):
        return "$" + v
    cur = ""
    if currency == "USD":
        cur = "$"
    elif currency == "Tk":
        cur = "Tk "
    elif currency == "GBP":
        cur = "£"
    elif currency == "EUR":
        cur = "€"
    if u:
        # The unit must not repeat the currency ('Tk 124.49 Tk'):
        # the BN side already dedupes this; the EN side did not.
        # (2026-12-10, Phase A Dec 3 CA03.)
        _cur_word = {"Tk": "tk", "USD": "usd", "GBP": "gbp",
                     "EUR": "eur"}.get(currency, "")
        if _cur_word and u.lower() in (_cur_word, "taka", "pounds",
                                       "euros", "dollars"):
            return f"{cur}{v}".strip()
        return f"{cur}{v} {u}".strip()
    return f"{cur}{v}".strip()


def bn_value(value, unit="", currency=""):
    """Bengali display value: '২ বিলিয়ন ডলার', '৩০%', '৩৫৫ কোটি
    টাকা', '১.০৩ বিলিয়ন'. Bengali digits, one unit, never
    duplicated ('১.০৩ billion বিলিয়ন' is impossible here: the
    unit is translated once and the currency word is added only
    when the unit does not already carry it)."""
    v = to_bn_digits(_clean(value))
    if not v:
        return ""
    u = _clean(unit)
    if u == "%":
        return v + "%"
    if u.lower() == "percent":
        return v + " শতাংশ"
    bn_u = BN_UNIT.get(u, BN_UNIT.get(u.lower(), ""))
    cur_bn = BN_CURRENCY.get(currency, "")
    if u and u.lower() in ("usd", "dollar", "dollars"):
        return v + " ডলার"
    if bn_u and cur_bn and bn_u != cur_bn:
        return f"{v} {bn_u} {cur_bn}"
    if bn_u:
        return f"{v} {bn_u}"
    if cur_bn:
        return f"{v} {cur_bn}"
    return v


# Past forms for the action frames ('Bangladesh Bank sold $144
# million.', 'বাংলাদেশ ব্যাংক ১৪৪ মিলিয়ন ডলার বিক্রি করেছে।').
_ACTION_PAST_EN = {
    "sells": "sold", "sell": "sold", "sold": "sold",
    "buys": "bought", "buy": "bought", "bought": "bought",
    "ships": "shipped", "ship": "shipped", "shipped": "shipped",
    "produces": "produced", "produce": "produced",
    "produced": "produced",
    "supplies": "supplied", "supply": "supplied",
    "supplied": "supplied",
    "manufactures": "manufactured", "manufacture": "manufactured",
    "manufactured": "manufactured",
    "disburses": "disbursed", "disburse": "disbursed",
    "disbursed": "disbursed",
    "provides": "provided", "provide": "provided",
    "provided": "provided",
    "sends": "sent", "send": "sent", "sent": "sent",
    "receives": "received", "receive": "received",
    "received": "received",
    "lends": "lent", "lend": "lent", "lent": "lent",
}
_ACTION_PAST_BN = {
    "sells": "বিক্রি করেছে", "sell": "বিক্রি করেছে",
    "sold": "বিক্রি করেছে",
    "buys": "কিনেছে", "buy": "কিনেছে", "bought": "কিনেছে",
    "ships": "পাঠিয়েছে", "ship": "পাঠিয়েছে",
    "shipped": "পাঠিয়েছে",
    "produces": "উৎপাদন করেছে", "produce": "উৎপাদন করেছে",
    "produced": "উৎপাদন করেছে",
    "supplies": "সরবরাহ করেছে", "supply": "সরবরাহ করেছে",
    "supplied": "সরবরাহ করেছে",
    "manufactures": "তৈরি করেছে", "manufacture": "তৈরি করেছে",
    "manufactured": "তৈরি করেছে",
    "disburses": "বিতরণ করেছে", "disburse": "বিতরণ করেছে",
    "disbursed": "বিতরণ করেছে",
    "provides": "দিয়েছে", "provide": "দিয়েছে",
    "provided": "দিয়েছে",
    "sends": "পাঠিয়েছে", "send": "পাঠিয়েছে", "sent": "পাঠিয়েছে",
    "receives": "পেয়েছে", "receive": "পেয়েছে",
    "received": "পেয়েছে",
    "lends": "ধার দিয়েছে", "lend": "ধার দিয়েছে",
    "lent": "ধার দিয়েছে",
}


# ---------------------------------------------------------------------------
# Labels: short noun phrases, never sentence fragments
# ---------------------------------------------------------------------------

# Gerunds whose subject is an actor, not the thing measured
# ('upgrading distribution infrastructure across 13 samities' —
# the label is the noun after the number, not the project). A
# change gerund ('earnings rising 30%') measures its subject, so
# it is NOT in this set.
_TRANSITIVE_GERUNDS = {
    "upgrading", "including", "covering", "supporting", "involving",
    "providing", "offering", "creating", "building", "constructing",
    "installing", "adding", "opening", "launching", "comprising",
    "using", "selecting", "choosing", "containing", "dropping",
    # 2026-12-10 (Phase A, Dec 1): 'receiving $1 billion in
    # remittances' (CA08) and 'a provision reserving 2% of seats'
    # (CA12) carried the gerund itself as the label ('The receiving
    # stood at $1 billion.', 'The court today stayed a provision
    # reserving stood at 2% today.'). A transitive gerund measures
    # the thing after the number, not the actor before it.
    "receiving", "reserving",
}


def fact_label_en(quote, value="", unit="", headline=""):
    """Short English noun-phrase label for a fact (1-6 words).

    The noun phrase the value MEASURES, taken from the sub-clause
    nearest the value's number, around the verb nearest the
    number: the subject of an intransitive change verb ('exports
    rose 30%' -> 'exports to Turkey'), the object of a transitive
    verb ('doubles the deficit' -> 'current account deficit'),
    or the noun after the number ('Tk61,671cr health push' ->
    'health push'). A clause about another number ('hit a record
    $1.16t as exports rose 30.2%') uses the verb by the value
    ('rose' -> 'exports'), not the first verb in the sentence.
    Verbs, prepositions, dates and other numbers never survive
    into a label. Returns '' when the fact has no value, when
    the value is a date, or when no noun phrase can be found —
    the caller skips such a fact rather than labelling it
    'fact'."""
    q = _clean(quote)
    if not value:
        return ""
    if fact_is_date_value(q, value):
        return ""
    # The clause carrying the value (a comparison/period phrase in
    # another clause belongs to another number).
    clause = _fact_clause(q, value)
    idx = clause.find(str(value))
    if idx < 0:
        idx = clause.find(str(value).replace(",", ""))
    if is_photo_caption(q):
        return ""
    if _is_age_fact(q, value) or _is_index_version_fact(q, value) or \
            _is_distance_fact(q, value):
        return ""
    # A bare 4-digit year ('1895') is a year, never a quantity —
    # unless a count noun follows it ('2000 students').
    if re.fullmatch(r"\d{4}", str(value).strip()) and \
            1000 <= int(str(value).strip()) <= 2100:
        _aw = (clause[idx + len(str(value)):] if idx >= 0 else "").split()
        _fw = _aw[0].strip(",;:.").lower() if _aw else ""
        if not _fw or _fw in ("will", "would", "was", "were", "is",
                              "are", "has", "had", ",", ".", ";") or \
                _fw in _LABEL_VERB_CLASS:
            return ""
    before = clause[:idx] if idx >= 0 else clause
    if _is_range_fact(q, value) or _is_dream_fact(q, value) or \
            _is_ordinal_fact(q, value):
        return ""
    # A casualty headcount ('wounded 16', 'injured 27 others'):
    # the label is the people, never the attribution after the
    # comma ('regional head Nataliia'). Only a bare integer.
    if not unit:
        _cv = _verb_before_value(q, value)
        if _cv in _CASUALTY_VERBS:
            return "people " + _CASUALTY_VERBS[_cv][0]
    after = clause[idx + len(str(value)):] if idx >= 0 else ""
    # A duration after a BARE number ('2 years after', '43 working
    # days', '25 years') is a time span, never a label. A period
    # phrase after a measured amount ('$2b in the first four
    # months') is the period, not the label — the unit decides.
    _al0 = _label_after_number(after)
    # The curly apostrophe counts too ('2 years’ worth' — the
    # straight-quote rstrip missed it, so the duration slipped
    # through and the fact labelled itself with the headline).
    # (2026-12-10, Phase A Dec 2 CA11; the same fix was made in
    # _count_frame for the Rooppur fact earlier the same day.)
    if not unit and _al0 and any(w.strip(",;:").lower().rstrip("'’") in (
            "year", "years", "month", "months", "day", "days",
            "week", "weeks", "hour", "hours", "minute", "minutes")
            for w in _al0.split()):
        return ""
    # Strip a leading "According to X," attribution clause.
    m = re.match(r"(?i)according to [^,]+,\s*", before)
    if m:
        before = before[m.end():]
    before = re.sub(r"(?i)^(in particular|meanwhile|however|overall|"
                    r"in addition|at the same time|for example)\s*,?\s*",
                    "", before)
    # Parentheticals are asides, not the label ("capital adequacy
    # ratio (CRAR)" -> "capital adequacy ratio").
    before = re.sub(r"\([^)]*\)", " ", before)
    after = re.sub(r"\([^)]*\)", " ", after)
    # Drop tokens carrying a digit or a currency sign: another
    # number's text ('$1.16t' before a 30.2% value) is never the
    # label.
    def _drop_num_tokens(text):
        out = []
        for tok in text.split():
            if re.search(r"\d", tok) or tok.strip(",;:") in (
                    "$", "Tk", "\u09f3", "\u00a3", "\u20ac", "US$",
                    "USD", "usd"):
                continue
            out.append(tok)
        return " ".join(out)
    before = _drop_num_tokens(before)
    # The sub-clause nearest the number: the last comma-part.
    # Walk back when it cleans to empty or is a list item ('by',
    # 'and mung beans', 'such as tomatoes') — the label lives in
    # the last substantial part ('production of high-value crops').
    # A ';' separates independent clauses just as a comma does
    # ('RMG exports see slight decline amid unrest; overall Nov
    # exports rise 3%' — the 3% belongs to 'overall Nov exports',
    # not to 'RMG exports'). (2026-12-10, Phase A Dec 2 CA01.)
    parts = [pp for pp in re.split(r",(?![\d])|;", before)
             if pp.strip()]
    part = parts[-1] if parts else before
    _in_such_as = any("such as" in _p.lower() for _p in parts)
    _pi = len(parts) - 1
    while _pi >= 0:
        _cand = parts[_pi]
        _cc = _clean_label_phrase(_cand)
        _clow = _cand.strip().lower()
        if not _cc:
            _pi -= 1
            continue
        if _clow.startswith(("and ", "or ", "such as ")):
            _pi -= 1
            continue
        if _in_such_as and len(_cc.split()) == 1:
            _pi -= 1
            continue
        part = _cand
        break
    else:
        part = parts[-1] if parts else before
    # A part ending in 'of' ('Digitisation of 3.62m land records')
    # or in '(' ('Manikganj (7 upazilas)') names nothing — the
    # noun after the number is the label.
    _pt = part.rstrip().rstrip(",").split()
    while _pt and _pt[-1].strip(",;:").lower() in (
            "around", "about", "approximately", "nearly", "over",
            "more", "than"):
        _pt.pop()
    if _pt and _pt[-1].strip(",;:").lower() == "of":
        _al = _label_after_number(after)
        if _al and not _is_month_label(_al) and \
                not _is_period_label(_al):
            return _al
        _bw = [w.strip(",;:") for w in part.split()[:-1]]
        _nb = []
        for _w in reversed(_bw):
            _lw = _w.lower()
            if _lw in _LABEL_VERB_CLASS or _lw in _LABEL_VERB_EXTRA or \
                    _lw in ("with", "the", "a", "an", "to", "for",
                            "in", "on", "at", "by", "from", "of",
                            "and", "or") or _w.strip() in (
                                "\u2014", "\u2013", "-") or \
                    re.search(r"\d", _w):
                break
            _nb.append(_w)
            if len(_nb) >= 3:
                break
        if _nb:
            return " ".join(reversed(_nb))
    if part.rstrip().endswith("("):
        _al = _label_after_number(after)
        if _al and not _is_month_label(_al) and \
                not _is_period_label(_al):
            return _al
    # A rate ('Tk124.49 per dollar') is a dollar rate.
    _pm = re.search(r"\bper (dollar|euro|pound)\b", q, re.I)
    if _pm:
        return f"{_pm.group(1).lower()} rate"
    words = part.split()
    # A part that only introduces the value ('costing Tk...',
    # 'worth Tk...') names nothing — the label is the noun phrase
    # in the previous comma-part ('The three initiatives are the
    # Upazila Health Complex Expansion Project, costing Tk...').
    _intro = [w.strip(",;:").lower() for w in words]
    if _intro and all(w in _VALUE_INTRODUCERS or
                      w in ("of", "at", "a", "an", "the", "with",
                            "combined") for w in _intro) and \
            len(parts) >= 2:
        part = parts[-2]
        words = part.split()
    low = [w.strip(",;:").lower() for w in words]
    # The verb NEAREST the number (the last verb in the part).
    verb_at, verb, vclass = -1, "", ""
    for phrase in _LABEL_VERB_ORDER:
        parts_ph = phrase.split()
        for i in range(len(low) - len(parts_ph) + 1):
            if low[i:i + len(parts_ph)] == parts_ph:
                # A 'verb' followed at once by another verb is a
                # noun ('Import surge doubles' — 'surge' is the
                # subject, 'doubles' is the verb) — unless that
                # following verb sits right before the number, in
                # which case IT is the noun ('surge record 69%' —
                # 'record' is the record rise, 'surge' the verb).
                nxt = low[i + len(parts_ph):i + len(parts_ph) + 1]
                if nxt and nxt[0] in _LABEL_VERB_CLASS and \
                        i + len(parts_ph) + 1 < len(low):
                    continue
                # 'account' is a verb only in 'account for'
                # ('women account for 90.5%'); in 'current account
                # deficit' it is a noun and must never be the verb
                # nearest the number.
                if phrase in ("account", "accounts") and \
                        nxt != ["for"]:
                    continue
                # A noun-like verb that is the last word before
                # the number and follows a verb or an article is a
                # noun ('hits record $1.16t', 'a record 30%').
                if phrase in _NOUN_LIKE_VERBS and \
                        i + len(parts_ph) >= len(low) and i > 0 and \
                        (low[i - 1] in _LABEL_VERB_CLASS or
                         low[i - 1] in ("a", "an", "the")):
                    continue
                # A noun-like verb followed by 'of' is a noun ('a
                # combined cost of Tk...' — 'cost' is the noun).
                if phrase in _NOUN_LIKE_VERBS and nxt == ["of"]:
                    continue
                if i > verb_at:
                    verb_at, verb = i, phrase
                    vclass = _LABEL_VERB_CLASS.get(phrase, "subject")
    label = ""
    if verb_at >= 0:
        if vclass == "object":
            rest = words[verb_at + len(verb.split()):]
            label = _clean_label_phrase(" ".join(rest))
            if not label and verb_at > 0 and \
                    low[verb_at - 1] in ("was", "were", "been"):
                # Passive ('the wage was raised by Tk 4,500'):
                # the subject is the thing measured.
                label = _subject_before_verb(words, verb_at)
            if not label or label.lower() in _DETERMINERS:
                # The verb's object is the amount itself ('plans
                # to issue another Tk1,000cr bond') or the rest is
                # empty: the noun after the number is the label.
                after_label = _label_after_number(after)
                if after_label and not _is_month_label(after_label) \
                        and not _is_period_label(after_label):
                    label = after_label
        elif vclass == "ambiguous":
            # 'increased rates by 5%' -> object ('rates');
            # 'the shortfall would have increased to ...' -> subject.
            rest = words[verb_at + len(verb.split()):]
            rest_clean = _clean_label_phrase(" ".join(rest))
            if rest_clean:
                label = rest_clean
            else:
                label = _subject_before_verb(words, verb_at)
        else:
            label = _subject_before_verb(words, verb_at)
            if verb in _LABEL_VERB_EXTRA:
                # A cause verb ('crippled', 'disrupted'): the
                # subject is the cause — the thing measured is
                # the noun after the number ('900 factories').
                # A month/period word never is ('record 69.43%
                # in July-Nov' -> 'exports to Turkey').
                after_label = _label_after_number(after)
                if after_label and not _is_month_label(after_label) \
                        and not _is_period_label(after_label):
                    label = after_label
    else:
        _plow = [w.strip(",;:").lower() for w in part.split()]
        if _plow and _plow[-1] in ("has", "have"):
            # Possession ('university has 9,400 students'): the
            # noun after the number is the label.
            _al = _label_after_number(after)
            if _al and not _is_month_label(_al) and \
                    not _is_period_label(_al):
                label = _al
            else:
                label = _clean_label_phrase(part)
        else:
            label = _clean_label_phrase(part)
    # A transitive gerund ('upgrading distribution infrastructure')
    # measures the thing after the number, not the actor before it.
    # A change gerund ('earnings rising 30%') measures its subject
    # — the label stays.
    if verb_at >= 0 and verb in _TRANSITIVE_GERUNDS:
        after_label = _label_after_number(after)
        if after_label and not _is_month_label(after_label) and \
                not _is_period_label(after_label):
            label = after_label
    # A label that still carries a verb ('project will upgrade',
    # 'structures and switching stations and installing') is not
    # a noun phrase — the noun after the number is the label.
    # A label that still carries a verb ('project will upgrade',
    # 'structures and switching stations and installing') is not
    # a noun phrase — the noun after the number is the label.
    # 'account' counts only in 'account for' (a verb); inside a
    # compound noun ('current account deficit') it is a noun.
    _lw = [w.strip(",;:").lower() for w in label.split()] if label \
        else []
    # 'States' in 'United States' is a proper noun, never the verb
    # 'states' — a label 'imports from the United States' must not
    # be cut to 'imports from the United'. (2026-12-10, Phase A
    # Dec 1 CA05.)
    # 2026-12-10 (Phase A, Dec 1 CA10): 'has assets' kept the
    # auxiliary 'has' in the label ('The has assets stood at Tk
    # 12.20 crore'). An auxiliary is a verb here, never part of
    # the noun phrase.
    def _is_label_verb(_i, _w):
        if _w == "states" and _i > 0 and _lw[_i - 1] == "united":
            return False
        return (_w in _LABEL_VERB_CLASS and
                not (_w in ("account", "accounts") and
                     _lw[_i + 1:_i + 2] != ["for"])) or \
            _w in _COUNT_ACTION_VERBS or _w in _COUNT_GERUND or \
            _w in _COUNT_PAST or _w in _TRANSITIVE_GERUNDS or \
            _w in _LABEL_VERB_EXTRA or \
            _w in ("will", "would", "shall", "can", "could",
                   "has", "have", "had")
    _has_verb = any(_is_label_verb(_i, _w)
                    for _i, _w in enumerate(_lw))
    # A nominalised label ('amount raised') is complete — the
    # verb inside it is not a fragment to cut.
    _is_nominal = label and label.lower() in set(_NOMINALISE.values())
    if label and _has_verb and not _is_nominal:
        # A cause verb or transitive gerund in the label ('recent
        # labour unrest ... crippled production', 'packages for
        # gas oil containing') measures the noun AFTER the number,
        # not the cause — prefer it. Other verbs cut the label at
        # the verb ('exports to Turkey surge' -> 'exports to
        # Turkey'). A verb at position 0 is dropped ('puts
        # Bangladesh's HDI score' -> 'Bangladesh's HDI score').
        _vpos = next((_i for _i, _w in enumerate(_lw)
                      if _is_label_verb(_i, _w)), None)
        _vw = _lw[_vpos] if _vpos is not None else ""
        _prefer_after = _vw in _LABEL_VERB_EXTRA or \
            _vw in _TRANSITIVE_GERUNDS or \
            (_vw == "held" and "held by" in q.lower())
        _al_v = _label_after_number(after)
        _al_ok = bool(_al_v) and not _is_month_label(_al_v) and \
            not _is_period_label(_al_v) and not (
                len(_al_v.split()) == 1 and _al_v.lower() in (
                    "total", "all", "whole", "entire", "full"))
        if _prefer_after and _vpos and _al_ok:
            label = _al_v
        elif _vpos == 0 and (_vw in _LABEL_VERB_EXTRA or
                             _vw in _TRANSITIVE_GERUNDS or
                             # 2026-12-10 (Phase A, Dec 1 CA10): a
                             # position-0 auxiliary ('has assets')
                             # is dropped and the rest is the label
                             # — the cut below returns '' for
                             # _vpos == 0, so the label kept 'has'.
                             _vw in ("has", "have", "had", "will",
                                     "would", "shall", "can",
                                     "could")):
            _rest = _clean_label_phrase(
                " ".join(label.split()[1:]))
            label = _rest or (_al_v if _al_ok else label)
        else:
            _cut = _clean_label_phrase(
                " ".join(label.split()[:_vpos])) if _vpos else ""
            if _cut:
                label = _cut
            elif _al_ok:
                label = _al_v
    if label and len(label.split()) == 1 and (
            label.lower() in _GENERIC_NOUNS or
            label.lower() in ("top", "first", "highest", "lowest",
                              "best", "worst", "main", "key", "total",
                              "major")):
        # 'Among the top 20 export destinations' — 'top' alone is
        # not the label; the noun after the number is. An adjective
        # ('top') is kept in front of it. A month/period word is
        # never the replacement ('exports' -> 'November').
        after_label = _label_after_number(after)
        if after_label and not _is_month_label(after_label) and \
                not _is_period_label(after_label):
            if label.lower() in ("top", "first", "highest", "lowest",
                                 "best", "worst", "main", "key",
                                 "total", "major"):
                label = label + " " + after_label
            else:
                label = after_label
    if not label:
        # The noun follows the number ('Tk61,671cr health push').
        # A month/period word never does ('rose 30.2% in November'
        # -> 'exports', never 'November').
        _al = _label_after_number(after)
        if _al and not _is_month_label(_al) and \
                not _is_period_label(_al):
            label = _al
    if not label and verb_at >= 0 and vclass == "object":
        # The verb's object is the amount itself ('lends $200m'):
        # name the thing lent/signed/issued.
        label = _NOMINALISE.get(verb, "")
    if label and label.lower().split()[:2] in (["based", "on"],):
        after_label = _label_after_number(after)
        if after_label and not _is_month_label(after_label) and \
                not _is_period_label(after_label):
            label = after_label
    if label and (label.lower() in _ORG_ONLY_LABELS or
                  (len(label) <= 5 and label.isupper())):
        after_label = _label_after_number(after)
        if after_label and not _is_month_label(after_label) and \
                not _is_period_label(after_label):
            label = after_label
    if not label:
        label = headline_topic_phrase(headline, "")
    label = re.sub(r"^(?:\u2014|\u2013|-)\s*", "", label)
    label = " ".join(label.split())
    if len(label.split()) > 6:
        label = " ".join(label.split()[-6:])
    # The cap can reintroduce a leading article ('the Upazila
    # Health Complex Expansion Project') — or a leading
    # preposition / trailing function word ('with the president's
    # approval under Sections', 'with disabilities as part of
    # the'): strip both.
    label = re.sub(r"(?i)^(the|a|an)\s+", "", label).strip()
    _lw = label.split()
    while _lw and (_lw[0].strip(",;:").lower() in _LABEL_LEAD_DROP or
                   _lw[0].strip(",;:").lower() in _MONTHS):
        _lw = _lw[1:]
    _is_nominal = " ".join(_lw).lower() in set(_NOMINALISE.values())
    if not _is_nominal:
        while _lw and _lw[-1].strip(",;:").lower() in _LABEL_TAIL_DROP or \
                (_lw and _lw[-1].strip(",;:").lower() in
                 ("the", "a", "an")):
            _lw = _lw[:-1]
    label = " ".join(_lw).strip(" ,;:")
    if not label:
        return ""
    if len(label.split()) == 1 and label.strip().lower() in (
            "or", "and", "but", "nor", "of", "to", "for", "in", "on",
            "at", "with", "by", "from", "as", "the", "a", "an",
            "its", "his", "her", "their", "our", "your", "my"):
        return ""
    if label.strip().lower() in ("least", "only"):
        # 'At least 190,000 farmers' — the noun after the number
        # is the label, not the adverb.
        _al = _label_after_number(after)
        if _al and not _is_month_label(_al) and \
                not _is_period_label(_al):
            label = _al
        else:
            return ""
    if label.strip().lower() in ("also", "just", "even",
                                 "still", "already", "now", "today"):
        return ""
    # A pronoun or demonstrative is never a label ('that', 'it',
    # 'they' from 'reported that 55%...'): no label at all, so the
    # caller falls back to the noun after the number.
    if label.strip().lower() in ("that", "this", "it", "they", "he",
                                 "she", "we", "you", "there", "here",
                                 "those", "these"):
        _al = _label_after_number(after)
        if _al and not _is_month_label(_al) and \
                not _is_period_label(_al):
            label = _al
        else:
            label = ""
        if not label:
            return ""
    # A bare generic noun is ambiguous — qualify from the headline.
    # But only when the headline's topic is the fact's own subject:
    # a two-clause headline ('RMG exports see slight decline;
    # overall Nov exports rise 3%') has two subjects, and the
    # headline's topic ('RMG exports') is the WRONG one for the
    # second clause's number. (2026-12-10, Phase A Dec 2 CA01:
    # the 3% rise was attributed to RMG, which declined.)
    if len(label.split()) == 1 and label.lower() in _GENERIC_NOUNS:
        topic = headline_topic_phrase(headline, label.lower())
        if topic and topic.lower() in part.lower():
            label = topic
    # Cut at a negation ('women did not' -> 'women'); drop a
    # trailing participle ('loan products analysed' -> 'loan
    # products'). Neither is part of what a value measures.
    _lw = [w.strip(",;:").lower() for w in label.split()]
    for _i, _w in enumerate(_lw):
        if _w in ("not", "never", "didn't", "didnt", "did", "do",
                  "does"):
            label = " ".join(label.split()[:_i]).strip()
            break
    for _part in ("analysed", "analyzed", "surveyed", "covered",
                  "examined", "reviewed", "handled", "managed",
                  "overstated", "understated", "inflated"):
        if label.lower().endswith(" " + _part):
            label = label[: -len(_part)].strip()
            break
    # A sentence-initial capital is not part of the label
    # ('Credit growth' -> 'credit growth'); a proper noun stays
    # capitalised ('Bangladesh Bank', 'Runner Automobiles').
    # A capitalised later word marks a proper-name phrase ('Rocket
    # Companies', 'Community Bank') — the first word keeps its
    # capital too, never 'rocket Companies'. (2026-12-10, Phase A
    # Dec 3 CA09.)
    _is_name_phrase = any(
        w[:1].isupper() and not w.isupper()
        for w in label.split()[1:]) if label else False
    _fw0 = label.split()[0].strip(",;:") if label else ""
    if label and label[:1].isupper() and not _fw0.isupper() and \
            not (len(_fw0) >= 3 and _fw0[:-1].isupper() and
                 _fw0[-1] == "s") and not _is_name_phrase:
        _fw = label.split()[0].lower().strip(",;:")
        if _fw not in _EN_NO_ARTICLE and _fw not in (
                "bangladesh", "india", "china", "russia", "ukraine",
                "nepal", "bhutan", "pakistan", "myanmar", "thailand",
                "malaysia", "indonesia", "vietnam", "japan", "turkey",
                "iran", "iraq", "adb", "imf", "ucb", "nrb", "bsec",
                "hsbc", "ecnec", "coetze") and not _fw.endswith(
                ("'s", "s'")) and (_fw in _EN_COMMON_WORDS or
                _fw in BN_TOPIC):
            label = label[:1].lower() + label[1:]
    # A label that is only an adjective or a direction ('higher',
    # 'east') names nothing — the thing is in another sentence.
    if label and len(label.split()) == 1 and label.lower() in (
            "higher", "lower", "bigger", "smaller", "greater",
            "less", "more", "fewer", "better", "worse", "stronger",
            "weaker", "larger", "higher", "remaining",
            "east", "west", "north", "south", "northeast",
            "northwest", "southeast", "southwest"):
        return ""
    # A % value's label is the noun after 'of' ('54.74% of persons
    # with disabilities' -> 'persons with disabilities'), unless
    # the quote is a share fact with a clean subject ('women
    # account for 90.5% of ...' -> 'women').
    if str(unit).strip() in ("%", "percent"):
        _m = re.match(r"\s*(?:%|percent|per\s+cent)\s+of\s+",
                      after, re.I)
        if _m:
            _of = []
            for _w in after[_m.end():].split():
                _lw = _w.strip(",;:.").lower()
                if _lw in ("aged", "had", "has", "have", "who",
                           "that", "which", "in", "for", "at",
                           "from", "by", "on", "as", "and", ",", ";",
                           "will", "would", "shall", "can", "could",
                           "is", "are", "was", "were", "be", "been",
                           "do", "does", "did", "the", "a", "an",
                           "go", "goes", "went", "come", "comes",
                           # 2026-12-10 (Phase A, Dec 1 CA02): the
                           # attribution tail '...counted, according
                           # to the interior ministry' leaked into
                           # the label ('votes counted according
                           # to'). 'According to' is an attribution,
                           # never part of the noun after 'of'.
                           "to", "according",
                           "came") or \
                        re.search(r"\d", _w):
                    break
                _of.append(_w.strip(",;:."))
                if len(_of) >= 4:
                    break
            if len(_of) >= 2:
                _clean_lab = label and not any(
                    _w in _LABEL_VERB_CLASS or
                    _w in _LABEL_VERB_EXTRA or
                    _w in _COUNT_ACTION_VERBS or
                    _w in _COUNT_GERUND or _w in _COUNT_PAST or
                    _w in _TRANSITIVE_GERUNDS
                    for _w in [w.strip(",;:").lower()
                               for w in label.split()])
                _is_share = "account for" in q.lower() or \
                    "accounts for" in q.lower() or \
                    "accounted for" in q.lower()
                _is_prefix = " ".join(_of).lower().startswith(
                    label.lower() + " ") or \
                    " ".join(_of).lower() == label.lower()
                if not (_is_share and _clean_lab and
                        len(label.split()) <= 3 and not _is_prefix):
                    label = " ".join(_of)
    # A label ending in a relative pronoun ('warned that') is a
    # clause fragment, never a noun phrase.
    if label.strip() and label.strip().rstrip(".,;:").split()[-1].lower() in (
            "that", "which", "who", "whom", "where", "when"):
        return ""
    # A bare possessive ('2 years’ worth' -> 'years’') is a
    # fragment, never a noun phrase — the thing measured is the
    # noun after 'worth of', which the label machinery does not
    # reach. No label at all, so the fact composes no sentence
    # (the headline already states the 2-year stock).
    # (2026-12-10, Phase A Dec 2 Rooppur.)
    _last = label.strip().rstrip(".,;:").split()[-1].lower() \
        if label.strip() else ""
    if _last.endswith(("'", "’", "'s", "’s")):
        return ""
    return label


def _subject_before_verb(words, verb_at):
    """The noun phrase immediately before a verb: the words before
    it, cut after the last verb or conjunction inside them
    ("China's trade surplus hit a record $1.16t as exports" ->
    'exports'; "Bangladesh's exports to Turkey" stays whole —
    'to Turkey' is part of the noun phrase)."""
    head = words[:verb_at]
    low = [w.strip(",;:").lower() for w in head]
    cut = -1
    for i, w in enumerate(low[:-1]):
        if w in ("account", "accounts") and \
                low[i + 1:i + 2] != ["for"]:
            continue  # a noun inside a compound ('account deficit')
        if w in _LABEL_VERB_CLASS or w in (
                "as", "and", "that", "while", "when", "but", "so",
                "if"):
            cut = i
    if cut >= 0:
        head = head[cut + 1:]
    return _clean_label_phrase(" ".join(head))


def headline_topic_phrase(headline, noun=""):
    """The headline's topic noun phrase: for a given noun, the
    longest phrase in the headline containing it ('current account
    deficit' for 'deficit'); without a noun, the headline's
    subject/object phrase before its verb."""
    h = _clean(headline)
    if not h:
        return ""
    words = h.split()
    if noun:
        low = [w.lower().strip(",;:") for w in words]
        if noun in low:
            i = low.index(noun)
            # Walk back over plain noun/adjective words only — never
            # over a number, a currency sign, or a conjunction /
            # preposition ('$1.16t as exports' is not a topic).
            start = i
            while start - 1 >= 0 and start - 1 >= i - 2:
                w = words[start - 1].lower().strip(",;:")
                if re.search(r"\d", w) or w in (
                        "the", "a", "an", "to", "of", "in", "on", "for",
                        "as", "and", "with", "by", "at", "from",
                        "lakh", "crore", "million", "billion",
                        "trillion", "percent", "per", "cent", "tk",
                        "usd", "dollars", "dollar", "taka", "bdt"):
                    break
                start -= 1
            return " ".join(words[start:i + 1]).strip(",;:")
        return ""
    # No noun: the phrase before the headline's main verb.
    for phrase, _d in DIRECTION_VERBS:
        m = re.search(r"\b" + re.escape(phrase) + r"\b", h.lower())
        if m:
            head = h[:m.start()].strip(" ,;:")
            hw = head.split()
            if len(hw) > 6:
                hw = hw[-6:]
            # A question word is not a topic ('What is ...' ->
            # 'What' would label a fact 'The What stood at ...').
            if hw and hw[0].lower().strip(",;:") in (
                    "what", "who", "where", "when", "why", "how",
                    "which"):
                return ""
            return " ".join(hw)
    # No verb to anchor a topic phrase: return '' rather than the
    # first six words, which is a fragment, not a topic ('China's
    # trade surplus hits record $1.16t'). The caller falls back to
    # a translated headline or skips the fact.
    return ""


def fact_label_bn(label_en, quote="", value=""):
    """Bengali label from the English label: phrase translation,
    leftover Latin dropped. Returns '' when nothing translates —
    the caller skips such a fact (never 'তথ্য', which is not a
    label). For a Bengali-source fact the label is the Bengali
    noun right after the number ('৯৫ আসনে' -> 'আসন')."""
    if quote and is_bn_text(quote) and value:
        bn_lab = _bn_label_after_number(quote, value)
        if bn_lab:
            return bn_lab
        # The noun sits before the number ('প্রবৃদ্ধি হতে পারে
        # ৪.৪%'): take the nearest known label word before it.
        _q = _norm_bn_text(_clean(quote))
        _v = to_bn_digits(_clean(value).replace(",", ""))
        _idx = _q.find(_v)
        if _idx >= 0:
            _before = _q[:_idx]
            _best, _lab = -1, ""
            for _lb in _BN_LABEL_EN:
                _i = _before.rfind(_norm_bn_text(_lb))
                if _i > _best:
                    _best, _lab = _i, _lb
            if _lab:
                return _lab
    if not label_en:
        return ""
    return to_bn_digits(translate_phrase_en_to_bn(label_en))

def _bn_level_verb(value_bn):
    """'দাঁড়িয়েছে' for money/measure values, 'হয়েছে' otherwise
    (a % or bare number takes 'হয়েছে')."""
    if value_bn.endswith(("ডলার", "টাকা", "বিলিয়ন", "মিলিয়ন",
                          "কোটি", "লাখ", "টন", "কিলোমিটার",
                          "মেগাওয়াট", "পাউন্ড", "ইউরো")):
        return "দাঁড়িয়েছে"
    return "হয়েছে"


def _is_negated(quote, value=""):
    """True when the fact's own clause is negated ('did not use',
    'never', 'not ...') — a negated number is not a level, a rise
    or a fall, so no composed sentence may state it as one."""
    clause = _fact_clause(quote, value) if value else _clean(quote)
    q = clause.lower()
    return bool(re.search(r"\b(did not|do not|does not|didn\u2019t|"
                          r"never|not\s+(?:personally\s+)?(?:use|used|"
                          r"receive|received|get|got))\b", q))


def _scenario_sentence_en(quote, value):
    _q = _clean(_fact_clause(quote, value) or quote)
    _q = strip_attribution_en(_q)
    if not _q:
        return ""
    _q = re.split(r",\s+which\b|,\s+who\b|;\s*", _q, maxsplit=1)[0]
    _m = re.search(r"\.\s+(?=[A-Z])", _q)
    if _m:
        _q = _q[:_m.start() + 1]
    _q = _q.strip()
    if not _q.endswith((".", "?", "!")):
        _q += "."
    return _q if len(_q.split()) >= 5 else ""


def _scenario_sentence_bn(quote, value):
    # Same direct cut as the EN side: first_clause_en rejects
    # sentences starting with 'if'.
    _en = _scenario_sentence_en(quote, value)
    if not _en:
        return ""
    _bn = translate_headline_en_to_bn(_en)
    if _bn and has_bn_verb(_bn):
        return _bn if _bn.endswith(("।", "?", "!")) else _bn + "।"
    return ""


def compose_sentence_bn(fact, headline=""):
    """One complete Bengali sentence for a fact, or '' when the
    fact cannot make one (no value/direction, no usable label —
    the caller skips it, never ships a fragment). Status is
    honoured: a forecast stays a forecast, a proposal stays a
    proposal. A Bengali-source fact returns its own verbatim
    sentence — real Bengali, never composed from English."""
    quote = _clean(fact.get("quote") or "")
    value = _clean(fact.get("value") or "")
    unit = _clean(fact.get("unit") or "")
    currency = _clean(fact.get("currency") or "") or \
        detect_currency(quote, value)
    status = _clean(fact.get("status") or "happened")
    if _is_if_scenario(quote, value):
        return _scenario_sentence_bn(quote, value)
    if fact_label_en(quote, value, unit, headline).strip().lower() \
            in ("year", "years", "month", "months", "day", "days",
                "week", "weeks"):
        return ""
    # A temperature ('Bolivia was 2.8C warmer than its November
    # norm'): the label machinery reads 'C warmer' as a noun, so
    # the frame is built from the quote directly.
    _tm = re.search(rf"{re.escape(value)}\s*C\s+(warmer|colder)\b",
                    quote, re.I)
    if _tm and re.fullmatch(r"\d+\.\d+", value or ""):
        _sm = re.search(r"(?i)([A-Z][\w\-']*)\s+was\s+", quote)
        _subj_en = _sm.group(1) if _sm else ""
        _subj_bn = BN_TOPIC.get(_subj_en.lower(), "") \
            if _subj_en else ""
        if _subj_bn:
            _vbn = to_bn_digits(value.replace(",", ""))
            if _tm.group(1).lower() == "warmer":
                return f"{_subj_bn} {_vbn} ডিগ্রি সেলসিয়াস বেশি গরম ছিল।"
            return f"{_subj_bn} {_vbn} ডিগ্রি সেলসিয়াস ঠান্ডা ছিল।"
        return ""
    if is_bn_text(quote) and _is_bn_decimal_fragment(quote, value):
        return ""
    if is_bn_text(quote):
        # The quote IS a Bengali sentence: use it verbatim when it
        # is complete (ends with a terminator, carries a verb).
        s = quote.strip()
        if (len(s.split()) >= 5 and s[-1:] in ("\u0964", ".", "!", "?")
                and has_bn_verb(s)):
            return s
        # Otherwise (a headline, e.g. 'চলতি অর্থবছরে প্রবৃদ্ধি হতে
        # পারে ৪.৪%, মূল্যস্ফীতি প্রায় ৭.১%: বিআইডিএস'): compose
        # from the fact — fall through to the composition path
        # below, which uses fact_label_bn's before-number
        # fallback. The label is derived from the Bengali quote;
        # fact_label_en returns '' for Bengali text, which is
        # fine (fact_label_bn handles it).
    if is_photo_caption(quote) or _is_age_fact(quote, value) or \
            _is_index_version_fact(quote, value) or \
            _is_distance_fact(quote, value):
        return ""
    label = fact_label_bn(fact_label_en(quote, value, unit, headline),
                          quote, value)
    val_bn = bn_value(value, unit, currency)
    if not label or not val_bn:
        # A valueless fact can still make an event/launch sentence
        # when it has a label ('the fair was held'); otherwise skip.
        if not label:
            _rf = _range_frame(quote, value)
            if _rf:
                _rlab, _rlow, _rhigh, _runit = _rf
                _rlab_bn = translate_phrase_en_to_bn(_rlab) or _rlab
                _runit_bn = translate_phrase_en_to_bn(_runit) if _runit else ""
                _rlow_bn = to_bn_digits(_rlow)
                _rhigh_bn = to_bn_digits(_rhigh)
                if _runit_bn:
                    if _runit_bn == "%":
                        return (f"{_rlab_bn} {_rlow_bn} থেকে "
                                f"{_rhigh_bn}% এর মধ্যে রয়েছে।")
                    return (f"{_rlab_bn} {_rlow_bn} থেকে {_rhigh_bn} "
                            f"{_runit_bn}ের মধ্যে রয়েছে।")
                return (f"{_rlab_bn} {_rlow_bn} থেকে {_rhigh_bn}ের মধ্যে "
                        f"রয়েছে।")
            # No label — but an action fact makes its own sentence
            # from actor + value + verb ('বাংলাদেশ ব্যাংক ১৪৪
            # মিলিয়ন ডলার বিক্রি করেছে।'), and a bare-integer
            # count derives its own noun ('comprising 25 European
            # countries').
            _dir, _vb, _vc = fact_direction(quote, value, unit)
            if _vc == "action" and _vb in _ACTION_PAST_BN and \
                    not fact_is_date_value(quote, value) and \
                    not _is_ordinal_fact(quote, value) and \
                    not _is_range_fact(quote, value) and \
                    not _is_dream_fact(quote, value):
                _actor = _actor_bn(quote, headline)
                if _actor != "সংশ্লিষ্ট কর্তৃপক্ষ" and val_bn:
                    return f"{_actor} {val_bn} {_ACTION_PAST_BN[_vb]}।"
            # A negated fact ('did not receive ... 8 WARS') is
            # refused here too — the count frame must not state it.
            if _is_negated(quote, value):
                return ""
            _cf_en, _cf_bn = _count_frame(fact, headline)
            if _cf_bn:
                return _cf_bn
            return ""
        if status not in ("scheduled",) and \
                fact_direction(quote, value, unit)[0] not in (
                    "launch", "start", "event"):
            return ""
    if _is_ordinal_fact(quote, value) or \
            _is_range_fact(quote, value) or _is_dream_fact(quote, value):
        # A range frame ('ইউনিট ৩০০ থেকে ৩২০ মেগাওয়াটের মধ্যে
        # রয়েছে।') drops the date, the grid and the duration —
        # prefer the hand-verified clause translation when the
        # clause map covers the quote's first clause.
        # (2026-12-10, Phase A Dec 3 CA13.)
        _ce = first_clause_en(quote)
        if _ce:
            _qb = clause_headline_bn(_ce)
            if _qb:
                return _qb if _qb.endswith("।") else _qb + "।"
        _rf = _range_frame(quote, value)
        if _rf:
            _rlab, _rlow, _rhigh, _runit = _rf
            _rlab_bn = translate_phrase_en_to_bn(_rlab) or _rlab
            _runit_bn = translate_phrase_en_to_bn(_runit) if _runit else ""
            _rlow_bn = to_bn_digits(_rlow.replace(",", ""))
            _rhigh_bn = to_bn_digits(_rhigh.replace(",", ""))
            if _runit_bn:
                if _runit_bn == "%":
                    return (f"{_rlab_bn} {_rlow_bn} থেকে "
                            f"{_rhigh_bn}% এর মধ্যে রয়েছে।")
                return (f"{_rlab_bn} {_rlow_bn} থেকে {_rhigh_bn} "
                        f"{_runit_bn}ের মধ্যে রয়েছে।")
            return (f"{_rlab_bn} {_rlow_bn} থেকে {_rhigh_bn}ের মধ্যে "
                    f"রয়েছে।")
        return ""
    if fact_is_date_value(quote, value):
        return ""
    direction, _verb, _vc = fact_direction(quote, value, unit)
    if _is_negated(quote, value):
        return ""
    # A cost noun is not the thing approved ('combined cost of
    # Tk72,745cr'): the level frame states it cleanly.
    if direction == "approval" and label in (
            "মোট ব্যয়", "মোট খরচ", "ব্যয়", "মোট"):
        direction = "level"
    bn_period, _en_period, is_comp = fact_period(quote, value, status)
    # Bengali word order: the time phrase comes FIRST, then the
    # topic ("চলতি অর্থবছরের প্রথম চার মাসে চলতি হিসাবের ঘাটতি
    # দ্বিগুণ হয়ে ২ বিলিয়ন ডলার হয়েছে।").
    period = (bn_period + " ") if bn_period else ""
    # A rate ('Tk124.49 per dollar') is a level, never an action.
    if re.search(r"\bper (dollar|euro|pound)\b", quote, re.I):
        direction, _vc = "level", "state"
    # "by" vs "to": "fell BY more than 30%" is a fall OF 30%
    # ("৩০ শতাংশের বেশি কমেছে"), "fell TO 30%" is a fall TO 30%
    # ("৩০%-এ নেমেছে"). Confusing them states the wrong fact.
    # The relator is the preposition between the verb and the
    # value; with none, a % is a change BY that amount, money is
    # a level reached.
    relator = _relator(quote, value)
    by_more = bool(re.search(r"by\s+more\s+than", quote, re.I))
    unit_is_pct = str(unit).strip() in ("%", "percent")

    if status == "forecast":
        if val_bn:
            # The forecast template ('পূর্বাভাস অনুযায়ী, আসন ১১৬
            # হবে।') drops the subject — prefer the hand-verified
            # clause translation when the clause map covers the
            # quote's first clause. (2026-12-10, Phase A Dec 1 CA02.)
            _ce = first_clause_en(quote)
            if _ce:
                _qb = clause_headline_bn(_ce)
                if _qb:
                    return _qb if _qb.endswith("।") else _qb + "।"
            _nq = _norm_bn_text(quote)
            if _norm_bn_text("হতে পারে") in _nq:
                _around = "প্রায় " if re.search(
                    _norm_bn_text("প্রায়") + r"\s*" +
                    re.escape(to_bn_digits(str(value).replace(",", ""))),
                    _nq) else ""
                return (f"{period}{label} {_around}{val_bn} "
                        f"হতে পারে।")
            return (f"পূর্বাভাস অনুযায়ী, {period}{label} {val_bn} "
                    f"হবে।")
        return ""
    if status == "proposed":
        if val_bn:
            # The proposed template ('যৌথ ব্যবস্থাপনা ৫৪ের প্রস্তাব
            # করা হয়েছে।') drops the noun the number counts —
            # prefer the clause translation when available.
            # (2026-12-10, Phase A Dec 2 CA14.)
            _ce = first_clause_en(quote)
            if _ce:
                _qb = clause_headline_bn(_ce)
                if _qb:
                    return _qb if _qb.endswith("।") else _qb + "।"
            suffix = "র" if val_bn.endswith("টাকা") else "ের"
            return f"{label} {val_bn}{suffix} প্রস্তাব করা হয়েছে।"
        return ""
    if status == "scheduled":
        if val_bn:
            _cf_en, _cf_bn = _count_frame(fact, headline)
            if _cf_bn:
                return _cf_bn
            return f"{period}{label} {val_bn} হবে।"
        return f"{period}{label} অনুষ্ঠিত হবে।"
    # happened
    # A casualty headcount ('wounded 16' -> '১৬ জন আহত হয়েছেন।'),
    # never a level and never the attribution after the comma.
    if not unit:
        _cv = _verb_before_value(quote, value)
        if _cv in _CASUALTY_VERBS:
            if _cv == "died":
                return f"{to_bn_digits(value)} জন মারা গেছেন।"
            return (f"{to_bn_digits(value)} জন "
                    f"{_CASUALTY_VERBS[_cv][1]} হয়েছেন।")
    # 'around 55 percent of people have access to shelters' ->
    # 'প্রায় ৫৫% মানুষের সুযোগ রয়েছে।' A share of people with
    # access, never 'the people stood at 55 percent'.
    if unit_is_pct and "have access" in quote.lower() and \
            len(label.split()) <= 3:
        _about = "প্রায় " if "around" in quote.lower() else ""
        return f"{_about}{val_bn} {label}ের সুযোগ রয়েছে।"
    # A target ('aims to increase ... by 10%') is planned, never done.
    if _is_target_fact(quote):
        # The target frame ('মার্চে বাংলাদেশ ৫,০০০ মেগাওয়াটের
        # লক্ষ্য রয়েছে।') drops the what and the when — prefer the
        # hand-verified clause translation when the clause map
        # covers the quote's first clause.
        # (2026-12-10, Phase A Dec 1 CA11.)
        _ce = first_clause_en(quote)
        if _ce:
            _qb = clause_headline_bn(_ce)
            if _qb:
                return _qb if _qb.endswith("।") else _qb + "।"
        _per = _bn_comp_prefix(bn_period) if is_comp else period
        if direction == "up":
            return f"{_per}{label} {val_bn} বাড়ানোর পরিকল্পনা রয়েছে।"
        if direction == "down":
            return f"{_per}{label} {val_bn} কমানোর পরিকল্পনা রয়েছে।"
        # A target with no rise/fall direction ('Bangladesh targets
        # 5,000MW ... by March 2027') is a target held, never a
        # level reached. (2026-12-10, Phase A Dec 1 CA11.)
        return f"{_per}{label} {val_bn}ের লক্ষ্য রয়েছে।"
    # A future creation ('will be created') is not a level reached.
    _created = _is_creation_fact(quote)
    if _created:
        if val_bn:
            _vb = {"created": "তৈরি করা হবে",
                   "established": "প্রতিষ্ঠা করা হবে",
                   "set up": "স্থাপন করা হবে",
                   "launched": "চালু করা হবে"}.get(
                       _created, "তৈরি করা হবে")
            _suf = "র" if val_bn.endswith("টাকা") else "ের"
            return f"{val_bn}{_suf} {label} {_vb}।"
        return ""
    if is_comp and direction not in ("up", "down", "double", "exceed"):
        if not val_bn:
            return ""
        return f"{bn_period or 'আগের সময়ে'} {label} ছিল {val_bn}।"
    if direction == "double":
        if not val_bn:
            return ""
        _per = _bn_comp_prefix(bn_period) if is_comp else period
        return f"{_per}{label} দ্বিগুণ হয়ে {val_bn} হয়েছে।"
    if direction == "up":
        if not val_bn:
            return ""
        _per = _bn_comp_prefix(bn_period) if is_comp else period
        if _is_conditional(quote, value):
            return f"{_per}{label} বেড়ে {val_bn} হতো।"
        if by_more:
            return f"{_per}{label} {_bn_more_than(val_bn)} বেড়েছে।"
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{_per}{label} {val_bn} বেড়েছে।"
        return f"{_per}{label} বেড়ে {val_bn} হয়েছে।"
    if direction == "down":
        if not val_bn:
            return ""
        _per = _bn_comp_prefix(bn_period) if is_comp else period
        if _is_conditional(quote, value):
            return f"{_per}{label} কমে {val_bn} হতো।"
        # 'declined from 31.5% in 2010 to 24.3% in 2016' — the value
        # is the level it fell FROM, never 'কমেছে' (it fell by 7.2
        # points). (2026-12-10, Phase A Dec 2 CA02.)
        # But the template drops the endpoint ('দারিদ্র্যের হার
        # ৩১.৫% থেকে কমেছে।' — to 24.3% in 2016 is gone). When the
        # quote carries a 'to <number>' endpoint, prefer the clause
        # translation when available. (2026-12-10, Phase A Dec 2 CA02.)
        if re.search(r"\bto\s+\d", quote):
            _ce = first_clause_en(quote)
            if _ce:
                _qb = clause_headline_bn(_ce)
                if _qb:
                    return _qb if _qb.endswith("।") else _qb + "।"
        if re.search(r"\bfrom\s+" + re.escape(
                str(value).replace(",", "")), quote, re.I):
            return f"{_per}{label} {val_bn} থেকে কমেছে।"
        if by_more:
            return f"{_per}{label} {_bn_more_than(val_bn)} কমেছে।"
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{_per}{label} {val_bn} কমেছে।"
        return f"{_per}{label} {val_bn}-এ নেমেছে।"
    if direction == "exceed":
        if not val_bn:
            return ""
        _per = _bn_comp_prefix(bn_period) if is_comp else period
        return f"{_per}{label} {val_bn} ছাড়িয়েছে।"
    if direction == "approval" and not unit_is_pct:
        actor = _actor_bn(quote, headline)
        if val_bn:
            return f"{actor} {label} {val_bn} অনুমোদন করেছে।"
        return f"{actor} {label} অনুমোদন করেছে।"
    if direction == "announce":
        actor = _actor_bn(quote, headline)
        if val_bn:
            return f"{actor} {val_bn}ের {label} ঘোষণা করেছে।"
        return f"{actor} {label} ঘোষণা করেছে।"
    if direction in ("launch", "start"):
        return f"{period}{label} শুরু হয়েছে।"
    if direction == "event":
        return f"{period}{label} অনুষ্ঠিত হয়েছে।"
    if direction == "sign":
        actor = _actor_bn(quote, headline)
        if val_bn:
            if " to " in (" " + fact_label_en(
                    quote, value, unit, headline) + " ") and label:
                _al = _label_after_number(_after_text(quote, value))
                _alb = translate_phrase_en_to_bn(_al) if _al else ""
                if _alb:
                    return (f"{actor} {val_bn} {_alb} {label} "
                            f"স্বাক্ষর করেছে।")
            return f"{actor} {val_bn}ের {label} স্বাক্ষর করেছে।"
        return f"{actor} {label} স্বাক্ষর করেছে।"
    if direction == "decision":
        actor = _actor_bn(quote, headline)
        if val_bn:
            return f"{actor} {val_bn}ের {label} নিয়ে সিদ্ধান্ত নিয়েছে।"
        return f"{actor} {label} নিয়ে সিদ্ধান্ত নিয়েছে।"
    if direction == "demand" and _demand_near(quote, value):
        # 'Delegates called for at least 40% ...' — a demand, never
        # a level ('Delegates became 40%'). The label is the actor.
        # (2026-12-10, Phase A Dec 1 CA11.)
        # The demand frame drops what was demanded — prefer the
        # hand-verified clause translation when the clause map
        # covers the quote's first clause.
        # (2026-12-10, Phase A Dec 1 CA11.)
        _ce = first_clause_en(quote)
        if _ce:
            _qb = clause_headline_bn(_ce)
            if _qb:
                return _qb if _qb.endswith("।") else _qb + "।"
        if not val_bn:
            return ""
        _atleast = "কমপক্ষে " if re.search(r"\bat least\b", quote, re.I) else ""
        _suf = "র" if val_bn.endswith("টাকা") else "ের"
        return f"{period}{label} {_atleast}{val_bn}{_suf} দাবি জানিয়েছে।"
    if direction == "send":
        # 'Expatriate Bangladeshis sent $3.75 billion' — the amount
        # was SENT, never a level ('The expatriate Bangladeshis
        # stood at $3.75 billion'). The label is the actor.
        # (2026-12-10, Phase A Dec 2 CA03.)
        if not val_bn:
            return ""
        _rec = "রেকর্ড " if re.search(
            r"\ba record\s+\D{0,4}" +
            re.escape(str(value).replace(",", "")), quote, re.I) \
            else ""
        _v = "পাঠাবে" if re.search(r"\bwill\s+send\b", quote, re.I) \
            else "পাঠিয়েছে"
        return f"{period}{label} {_rec}{val_bn} {_v}।"
    if direction in ("overstate", "understate"):
        # 'GDP growth overstated by up to 1.13 percentage points' —
        # the amount BY WHICH it was overstated, never a level
        # ('The GDP growth stood at 1.13 percent').
        # (2026-12-10, Phase A Dec 2 CA02.)
        if not val_bn:
            return ""
        _w = "বেশি দেখানো হয়েছিল" if direction == "overstate" \
            else "কম দেখানো হয়েছিল"
        _pj = " পর্যন্ত" if re.search(r"\bup to\b", quote, re.I) \
            else ""
        return f"{period}{label} {val_bn}{_pj} {_w}।"
    if _vc == "action" and _verb in _ACTION_PAST_BN:
        actor = _action_actor_bn(quote, headline)
        if actor != "সংশ্লিষ্ট কর্তৃপক্ষ" and val_bn:
            _of = ""
            # The label must be the OBJECT ('the project'), never
            # the verb or the unit restated: 'dollars sold' ->
            # 'ডলার বিক্রি' would double both ('... ডলার ডলার
            # বিক্রি বিক্রি করেছে।'). Skip it when every word of
            # the label is the verb stem or a unit word.
            # (2026-12-10, Phase A Dec 3 CA03.)
            _vstem = _ACTION_PAST_BN[_verb].split()[0]
            _unit_words = set(BN_UNIT.values())
            if len(label.split()) >= 2 and \
                    label.lower() not in set(_NOMINALISE.values()) and \
                    not all(w == _vstem or w in _unit_words
                            for w in label.split()):
                _of = f" {label}"
            if _is_future_action(quote, value):
                return f"{actor} {val_bn}{_of} " \
                    f"{_ACTION_FUTURE_BN[_verb]}।"
            return f"{actor} {val_bn}{_of} {_ACTION_PAST_BN[_verb]}।"
    if direction == "share" and unit_is_pct:
        # 'women account for 90.5% of active microfinance members'
        # -> 'সক্রিয় ক্ষুদ্রঋণ সদস্যদের ৯০.৫% নারী।' (Bengali
        # equative: the genitive phrase + value + label, copula
        # understood). Only when the 'of ...' phrase translates
        # cleanly and ends in a plural noun; otherwise no sentence.
        if not val_bn:
            return ""
        _m = re.search(r"\bof\s+(.+)", quote, re.I)
        if not _m:
            return ""
        _words = []
        for _w in _m.group(1).split():
            _lw = _w.strip(",;:.").lower()
            if _lw in ("but", "and", "with", "for", "to", "in", "of",
                       "that", "which", "who", "as") or len(_words) >= 4:
                break
            _words.append(_w)
        if not _words:
            return ""
        _of = translate_phrase_en_to_bn(" ".join(_words))
        if not _of or re.search(r"[A-Za-z]", _of):
            return ""
        _last = _of.split()[-1].lower()
        if _last not in ("সদস্য", "সদস্যদের", "মানুষ", "শিক্ষার্থী",
                         "শ্রমিক", "নারী", "কর্মী", "ভোটার"):
            return ""
        if _of.endswith("দের"):
            _gen = _of
        else:
            _gen = _of + "দের"
        return f"{_gen} {val_bn} {label}।"
    # 'El Niño is 6 times more likely' — a multiplier, never a level.
    if re.search(r"\btimes\s+more\s+likely\b", quote, re.I):
        # The multiplier frame ('এল নিনো ৬ গুণ বেশি সম্ভাব্য হতে
        # পারে।') drops the cause — prefer the hand-verified clause
        # translation when the clause map covers the quote's first
        # clause. (2026-12-10, Phase A Dec 3 CA08.)
        _ce = first_clause_en(quote)
        if _ce:
            _qb = clause_headline_bn(_ce)
            if _qb:
                return _qb if _qb.endswith("।") else _qb + "।"
        _v = to_bn_digits(str(value).replace(",", ""))
        _mlab = translate_phrase_en_to_bn(
            _multiplier_label(quote, value, label)) or label
        return f"{_mlab} {_v} গুণ বেশি সম্ভাব্য হতে পারে।"
    # 'clocked 22.69 seconds' — a timed performance.
    if _verb_before_value(quote, value) in ("clocked", "clock") and \
            "second" in quote.lower():
        _v = val_bn if "সেকেন্ড" in val_bn else \
            f"{to_bn_digits(str(value).replace(',', ''))} সেকেন্ড"
        return f"{label} {_v} সময় নিয়েছে।"
    # level / other with a value: a bare-integer count first, then
    # the level frame.
    _cf_en, cf_bn = _count_frame(fact, headline)
    if cf_bn:
        return cf_bn
    if _is_conditional(quote, value):
        if val_bn:
            return f"{period}{label} {val_bn} হতো।"
        return ""
    # 'could receive ... if ...' is a conditional future, never a
    # present level — refuse the sentence outright. The 'হতো' form
    # above fits a 'would have' hypothetical, not a 'could ... if'
    # grant. (2026-12-10, Phase A Dec 1 CA03.)
    if _is_could_if(quote, value):
        return ""
    # A bare level is not a sentence in Bengali either ('আজ আসন ২%
    # হয়েছে।' says nothing about the court staying the provision).
    # Prefer the hand-verified whole-clause translation when the
    # clause map covers the quote's first clause — the same rule the
    # converter uses for orphan quotes. Clause-map only, never the
    # word-level path. (2026-12-10, Phase A Dec 1 CA12.)
    _ce = first_clause_en(quote)
    if _ce:
        _qb = clause_headline_bn(_ce)
        if _qb:
            return _qb if _qb.endswith("।") else _qb + "।"
    if val_bn:
        verb = _bn_level_verb(val_bn)
        if verb == "দাঁড়িয়েছে":
            v = _bn_locative(val_bn)
            return f"{period}{label} {v} দাঁড়িয়েছে।"
        return f"{period}{label} {val_bn} হয়েছে।"
    return ""


def _bn_more_than(val_bn):
    """'more than X' in Bengali: '৩০ শতাংশের বেশি' for a %,
    '৫ বিলিয়ন ডলারের বেশি' for money."""
    if val_bn.endswith("%"):
        return to_bn_digits(val_bn[:-1]) + " শতাংশের বেশি"
    return val_bn + "র বেশি"


def _actor_bn(quote, headline):
    """The FIRST actor mentioned in the quote (see _actor_en)."""
    q = (_clean(quote) + " " + _clean(headline)).lower()
    best, best_at = None, None
    for eng, bn in BN_ACTORS.items():
        m = re.search(r"\b" + re.escape(eng) + r"\b", q)
        if m and (best_at is None or m.start() < best_at):
            best, best_at = bn, m.start()
    if best:
        return best
    # First 1-2 words of the quote when they are a known actor word.
    words = _clean(quote).split()
    if words and words[0].lower().strip(",") in (
            "government", "govt", "cabinet", "parliament"):
        return "সরকার"
    return "সংশ্লিষ্ট কর্তৃপক্ষ"


# Proper-noun labels that take no article in English
# ('India stood at 40,000', never 'The India stood at 40,000').
_EN_NO_ARTICLE = {
    "india", "bangladesh", "nepal", "bhutan", "sri lanka",
    "pakistan", "china", "russia", "ukraine", "myanmar",
    "thailand", "malaysia", "indonesia", "vietnam", "japan",
    "south korea", "north korea", "australia", "canada",
    "france", "germany", "italy", "spain", "turkey",
    "saudi arabia", "iran", "iraq", "afghanistan",
    "bangladesh bank", "nrb bank", "adb", "imf", "world bank",
}


# Base forms and Bengali futures for the action verbs ('will buy',
# not 'bought', when the quote is future).
_ACTION_BASE_EN = {
    "sells": "sell", "sell": "sell", "sold": "sell",
    "buys": "buy", "buy": "buy", "bought": "buy",
    "ships": "ship", "ship": "ship", "shipped": "ship",
    "produces": "produce", "produce": "produce", "produced": "produce",
    "supplies": "supply", "supply": "supply", "supplied": "supply",
    "manufactures": "manufacture", "manufacture": "manufacture",
    "manufactured": "manufacture",
    "disburses": "disburse", "disburse": "disburse",
    "disbursed": "disburse",
    "provides": "provide", "provide": "provide", "provided": "provide",
    "sends": "send", "send": "send", "sent": "send",
    "receives": "receive", "receive": "receive", "received": "receive",
    "lends": "lend", "lend": "lend", "lent": "lend",
}
_ACTION_FUTURE_BN = {
    "sells": "বিক্রি করবে", "sell": "বিক্রি করবে", "sold": "বিক্রি করবে",
    "buys": "কিনবে", "buy": "কিনবে", "bought": "কিনবে",
    "ships": "পাঠাবে", "ship": "পাঠাবে", "shipped": "পাঠাবে",
    "produces": "উৎপাদন করবে", "produce": "উৎপাদন করবে",
    "produced": "উৎপাদন করবে",
    "supplies": "সরবরাহ করবে", "supply": "সরবরাহ করবে",
    "supplied": "সরবরাহ করবে",
    "manufactures": "তৈরি করবে", "manufacture": "তৈরি করবে",
    "manufactured": "তৈরি করবে",
    "disburses": "বিতরণ করবে", "disburse": "বিতরণ করবে",
    "disbursed": "বিতরণ করবে",
    "provides": "দেবে", "provide": "দেবে", "provided": "দেবে",
    "sends": "পাঠাবে", "send": "পাঠাবে", "sent": "পাঠাবে",
    "receives": "পাবে", "receive": "পাবে", "received": "পাবে",
    "lends": "ধার দেবে", "lend": "ধার দেবে", "lent": "ধার দেবে",
}


def _action_actor_en(quote, headline):
    """The actor of an ACTION fact comes from the fact's own quote
    ('Eastern Refinery will buy ...'), never the headline ('Govt
    approves ...' would wrongly give 'The government'). The
    headline actor is only the fallback when the quote names none."""
    _q = _actor_en(quote, "")
    if _q != "The authorities":
        return _q
    return _actor_en(quote, headline)


def _action_actor_bn(quote, headline):
    _q = _actor_bn(quote, "")
    if _q != "সংশ্লিষ্ট কর্তৃপক্ষ":
        return _q
    return _actor_bn(quote, headline)


def _is_future_action(quote, value):
    """'will buy 700,000 tonnes' — the action is future, not past."""
    q = _clean(quote or "")
    _i = q.find(str(value))
    if _i < 0:
        return False
    return bool(re.search(r"\bwill\b", q[:_i].lower()))


def _multiplier_label(quote, value, label):
    """The subject of a 'N times more likely' fact: the last 1-2
    words before the number, after dropping trailing verbs and
    hyphenated adjectives ('Climate change makes record-breaking
    El Niño 6 times ...' -> 'El Niño', never 'climate change
    makes record-breaking El Niño')."""
    q = _clean(quote or "")
    _i = q.find(str(value))
    if _i < 0:
        return label
    _words = q[:_i].strip().split()
    while _words:
        _lw = _words[-1].strip(",;:").lower()
        if _lw in _LABEL_VERB_CLASS or _lw in _LABEL_VERB_EXTRA or \
                _lw.endswith("ing") or "-" in _words[-1]:
            _words.pop()
        else:
            break
    if not _words:
        return label
    _tail = [_words[-1].strip(",;:")]
    if len(_words) >= 2 and _words[-2][:1].isupper():
        _tail.insert(0, _words[-2].strip(",;:"))
    return " ".join(_tail)


def _en_the(label):
    """'The ' before a label — '' for a no-article proper noun
    and for a possessive-led label ('Bangladesh's HDI score',
    never 'The Bangladesh's HDI score')."""
    _l = (label or "").strip()
    if _l.lower() in _EN_NO_ARTICLE:
        return ""
    if _l[:1].isupper() and re.match(r"^\S+'s\b", _l):
        return ""
    return "The "


def _is_possessive_label(label):
    _l = (label or "").strip()
    return bool(_l[:1].isupper() and re.match(r"^\S+'s\b", _l))


def _bn_comp_prefix(bn_period):
    """'compared with a year earlier' as a Bengali prefix:
    'আগের বছরের তুলনায়', 'গত বছরের একই সময়ের তুলনায়'."""
    if not bn_period:
        return "আগের বছরের তুলনায় "
    if bn_period == "এক বছর আগে":
        return "আগের বছরের তুলনায় "
    if bn_period.endswith("সময়ে"):
        return bn_period[:-len("সময়ে")] + "সময়ের তুলনায় "
    return bn_period + " "


def _is_age_fact(quote, value):
    """'a woman aged 16' — the number is an age, never a quantity."""
    q = _clean(quote or "")
    _i = q.find(str(value))
    if _i < 0:
        return False
    _b = [w.strip(",;:").lower() for w in q[:_i].split()]
    while _b and _b[-1] in ("over", "under", "above", "below",
                            "more", "than"):
        _b.pop()
    if bool(_b) and _b[-1] == "aged":
        return True
    # An appositive age ('Siegmund, 36, a former air freshener
    # salesman'): a name, then the number between commas, then
    # an article + a role noun.
    return bool(re.search(r"[A-Z][\w.'-]*,\s*" + re.escape(str(value)) +
                          r",\s*(?:a|an|the)\b", q))


def _is_index_version_fact(quote, value):
    """'Nasdaq 100' (an index name) and 'NDC 3.0' (a version
    number) — the number is a name, never a quantity."""
    q = _clean(quote or "")
    _i = q.find(str(value))
    if _i < 0:
        return False
    _b = [w.strip(",;:()").lower() for w in q[:_i].split()]
    _raw = [w.strip(",;:()") for w in q[:_i].split()]
    if _b and _b[-1] in ("nasdaq", "dow", "ftse", "nikkei",
                         "sensex", "nifty", "s&p"):
        return True
    if re.fullmatch(r"\d+\.\d+", str(value).strip()) and _raw and \
            re.fullmatch(r"[A-Z]{2,}", _raw[-1]) and _raw[-1].isupper():
        return True
    return False


def _is_distance_fact(quote, value):
    """'100m backstroke' / '400 metres individual medley' — a
    sport distance, never a quantity."""
    q = _clean(quote or "")
    _i = q.find(str(value))
    if _i < 0:
        return False
    _w = q[_i + len(str(value)):].split()
    if not _w:
        return False
    _first = _w[0].strip(",;:.").lower()
    if _first not in ("m", "metres", "meters", "metre", "meter",
                      "km", "kilometres", "kilometers", "miles",
                      "mile"):
        return False
    _sport = ("medley", "freestyle", "backstroke", "butterfly",
              "breaststroke", "race", "sprint", "relay", "final",
              "event", "swimming", "athletics", "run", "walk")
    _second = _w[1].strip(",;:.").lower() if len(_w) > 1 else ""
    _third = _w[2].strip(",;:.").lower() if len(_w) > 2 else ""
    return _second in _sport or _third in _sport


def _is_target_fact(quote):
    """'aims to increase ... by 10%' — a target, never a done rise.
    'Bangladesh targets 5,000MW ... by March 2027' is the same
    class: the verb 'targets' takes the number directly, with no
    'to' after it. (2026-12-10, Phase A Dec 1 CA11: the target
    was rendered as a reached level — 'বাংলাদেশ ৫,০০০
    মেগাওয়াটে দাঁড়িয়েছে।'.)"""
    _q = _clean(quote or "")
    return bool(re.search(
        r"\b(aims?|plans?|seeks?|targets?|intends?)\s+to\b",
        _q, re.I) or re.search(r"\btargets?\s+[\d$,]", _q, re.I))


def _is_creation_fact(quote):
    """'will be created / established' — a future creation."""
    m = re.search(r"\bwill be (created|established|set up|launched)\b",
                  _clean(quote or ""), re.I)
    return m.group(1).lower() if m else ""


def _after_text(quote, value):
    """The quote's text after the value's number."""
    q = _clean(quote or "")
    _i = q.find(str(value))
    if _i < 0:
        return ""
    return q[_i + len(str(value)):]


def compose_sentence_en(fact, headline=""):
    """One complete English sentence for a fact (used when no
    English sentence exists in the run data — Bengali-source
    stories). Same templates, English lexicon. Returns '' when
    the fact cannot make one — including for Bengali-source
    facts, whose quotes are Bengali, not English."""
    quote = _clean(fact.get("quote") or "")
    value = _clean(fact.get("value") or "")
    unit = _clean(fact.get("unit") or "")
    currency = _clean(fact.get("currency") or "") or \
        detect_currency(quote, value)
    status = _clean(fact.get("status") or "happened")
    if is_bn_text(quote):
        return ""
    if _is_if_scenario(quote, value):
        return _scenario_sentence_en(quote, value)
    label = fact_label_en(quote, value, unit, headline)
    if label.strip().lower() in ("year", "years", "month", "months",
                                 "day", "days", "week", "weeks"):
        return ""
    if is_photo_caption(quote) or _is_age_fact(quote, value) or \
            _is_index_version_fact(quote, value) or \
            _is_distance_fact(quote, value):
        return ""
    label = re.sub(r"(?i)^the\s+", "", label).strip()
    val_en = en_value(value, unit, currency)
    if not label or not val_en:
        if not label:
            _eq = strip_attribution_en(quote)
            if is_complete_sentence_en(_eq):
                return _eq
            _rf = _range_frame(quote, value)
            if _rf:
                _rlab, _rlow, _rhigh, _runit = _rf
                _rsuf = (f" {_runit}" if _runit and
                         _runit != "%" else "%" if _runit == "%"
                         else "")
                return (f"The {_rlab} is between {_rlow} and "
                        f"{_rhigh}{_rsuf}.")
            _cf_en, _cf_bn = _count_frame(fact, headline)
            if _cf_en:
                return _cf_en
            return ""
        if status not in ("scheduled",) and \
                fact_direction(quote, value, unit)[0] not in (
                    "launch", "start", "event"):
            return ""
    if _is_ordinal_fact(quote, value) or \
            _is_range_fact(quote, value) or _is_dream_fact(quote, value):
        # A range template ('The unit is between 300 and 320
        # megawatts.') drops the date, the grid and the duration —
        # the article's own sentence carries them ('On 23 November,
        # Unit 1 supplied 300-320 megawatts to the national grid
        # for 31 hours...'). Prefer the verbatim quote when it is a
        # complete sentence. (2026-12-10, Phase A Dec 3 CA13.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            return _eq
        _rf = _range_frame(quote, value)
        if _rf:
            _rlab, _rlow, _rhigh, _runit = _rf
            _rsuf = (f" {_runit}" if _runit and _runit != "%"
                     else "%" if _runit == "%" else "")
            return f"The {_rlab} is between {_rlow} and {_rhigh}{_rsuf}."
        return ""
    direction, _verb, _vc = fact_direction(quote, value, unit)
    if _is_negated(quote, value):
        return ""
    # A cost noun is not the thing approved ('combined cost of
    # Tk72,745cr'): the level frame states it cleanly.
    if direction == "approval" and label.lower() in (
            "combined cost", "total cost", "cost", "amount"):
        direction = "level"
    _bn_period, en_period, is_comp = fact_period(quote, value, status)
    period = (" " + en_period) if en_period else ""
    relator = _relator(quote, value)
    unit_is_pct = str(unit).strip() in ("%", "percent")
    # A rate ('Tk124.49 per dollar') is a level, never an action
    # ('Bangladesh Bank sold Tk 124.49').
    if re.search(r"\bper (dollar|euro|pound)\b", quote, re.I):
        direction, _vc = "level", "state"

    if status == "forecast":
        if val_en:
            # A forecast template ('The seats are forecast at 116.')
            # drops the subject and the verb — the article's own
            # sentence says it properly ('The ruling Socialists were
            # projected to win 116 seats.'). Prefer the verbatim
            # quote when it is a complete sentence.
            # (2026-12-10, Phase A Dec 1 CA02.)
            _eq = strip_attribution_en(quote)
            if is_complete_sentence_en(_eq):
                return _eq
            # Plural labels take 'are' ('exports are forecast').
            _pl = label.lower().endswith("s") and not \
                label.lower().endswith(("ss", "us", "is"))
            _be = "are" if _pl else "is"
            return f"{_en_the(label)}{label} {_be} forecast at {val_en}."
        return ""
    if status == "proposed":
        if val_en:
            # A proposed template ('The joint management of 54 has
            # been proposed.') drops the noun the number counts —
            # the article's own sentence says it properly ('...he
            # proposed joint management of the 54 common rivers...').
            # Prefer the verbatim quote when it is a complete
            # sentence. (2026-12-10, Phase A Dec 2 CA14.)
            _eq = strip_attribution_en(quote)
            if is_complete_sentence_en(_eq):
                return _eq
            _pl = label.lower().endswith("s") and not \
                label.lower().endswith(("ss", "us", "is"))
            _have = "have" if _pl else "has"
            return (f"{_en_the(label)}{label} of {val_en} {_have} "
                    f"been proposed.")
        return ""
    if status == "scheduled":
        if val_en:
            _cf_en, _cf_bn = _count_frame(fact, headline)
            if _cf_en:
                return _cf_en
            return f"{_en_the(label)}{label} of {val_en} is scheduled."
        return f"{_en_the(label)}{label} is scheduled."
    # A target ('aims to increase ... by 10%') is planned, never done.
    if _is_target_fact(quote):
        # A target template ('Bangladesh has a target of 5,000
        # MW.') drops the what and the when — the article's own
        # sentence carries them ('Bangladesh aims to add 5,000MW of
        # solar electricity to the national grid by March 2027...').
        # Prefer the verbatim quote when it is a complete sentence.
        # (2026-12-10, Phase A Dec 1 CA11.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            return _eq
        if direction == "up":
            return (f"{_en_the(label)}{label} is planned to rise by "
                    f"{val_en}{period}.")
        if direction == "down":
            return (f"{_en_the(label)}{label} is planned to fall by "
                    f"{val_en}{period}.")
        # A target with no rise/fall direction ('Bangladesh targets
        # 5,000MW ... by March 2027'): a target held, never a level
        # reached. The label may carry the verb itself ('Bangladesh
        # targets') — strip it, or the sentence reads 'The Bangladesh
        # targets has a target of ...'. (2026-12-10, Phase A Dec 1
        # CA11.)
        _tl = re.sub(r"\s+targets?$", "", label, flags=re.I).strip() \
            or label
        return (f"{_en_the(_tl)}{_tl} has a target of "
                f"{val_en}{period}.")
    # A future creation ('will be created') is not a level reached.
    _created = _is_creation_fact(quote)
    if _created:
        if val_en:
            _pl = label.lower().endswith("s") and not \
                label.lower().endswith(("ss", "us", "is"))
            if _pl:
                return f"{val_en} {label} will be {_created}."
            _art = "An" if label[:1].lower() in "aeiou" else "A"
            return f"{_art} {val_en} {label} will be {_created}."
        return ""
    if is_comp and direction not in ("up", "down", "double", "exceed"):
        if not val_en:
            return ""
        open_phrase = en_period or "a year earlier"
        open_phrase = open_phrase[:1].upper() + open_phrase[1:]
        _be = "were" if label.lower().rstrip().endswith("s") or \
            label.lower() in ("people", "men", "women", "children") \
            else "was"
        _the = "" if _is_possessive_label(label) or \
            label.lower().strip() in _EN_NO_ARTICLE else "the "
        return f"{open_phrase}, {_the}{label} {_be} {val_en}."
    if direction == "double":
        if not val_en:
            return ""
        _suf = f" from {en_period or 'a year earlier'}" \
            if is_comp else period
        return (f"{_en_the(label)}{label} nearly doubled to "
                f"{val_en}{_suf}.")
    if direction == "up":
        if not val_en:
            return ""
        _suf = f" from {en_period or 'a year earlier'}" \
            if is_comp else period
        if _is_conditional(quote, value):
            return (f"{_en_the(label)}{label} would have risen to "
                    f"{val_en}{_suf}.")
        if re.search(r"by\s+more\s+than", quote, re.I):
            return (f"{_en_the(label)}{label} rose by more than "
                    f"{val_en}{_suf}.")
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{_en_the(label)}{label} rose by {val_en}{_suf}."
        return f"{_en_the(label)}{label} rose to {val_en}{_suf}."
    if direction == "down":
        if not val_en:
            return ""
        _suf = f" from {en_period or 'a year earlier'}" \
            if is_comp else period
        if _is_conditional(quote, value):
            return (f"{_en_the(label)}{label} would have fallen to "
                    f"{val_en}{_suf}.")
        # 'declined from 31.5% in 2010 to 24.3% in 2016' — the value
        # is the level it fell FROM, never 'fell by 31.5%' (it fell
        # by 7.2 points). (2026-12-10, Phase A Dec 2 CA02.)
        # But the template drops the endpoint ('The poverty rate fell
        # from 31.5%.' — to 24.3% in 2016 is gone). When the quote
        # carries a 'to <number>' endpoint, prefer the verbatim
        # quote. (2026-12-10, Phase A Dec 2 CA02.)
        if re.search(r"\bto\s+\d", quote):
            _eq = strip_attribution_en(quote)
            if is_complete_sentence_en(_eq):
                return _eq
        if re.search(r"\bfrom\s+" + re.escape(
                str(value).replace(",", "")), quote, re.I):
            return f"{_en_the(label)}{label} fell from {val_en}{_suf}."
        if re.search(r"by\s+more\s+than", quote, re.I):
            return (f"{_en_the(label)}{label} fell by more than "
                    f"{val_en}{_suf}.")
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{_en_the(label)}{label} fell by {val_en}{_suf}."
        return f"{_en_the(label)}{label} fell to {val_en}{_suf}."
    if direction == "exceed":
        if not val_en:
            return ""
        _suf = f" from {en_period or 'a year earlier'}" \
            if is_comp else period
        return f"{_en_the(label)}{label} exceeded {val_en}{_suf}."
    if direction == "approval" and not unit_is_pct:
        actor = _actor_en(quote, headline)
        if val_en:
            return f"{actor} approved {val_en} for the {label}."
        return f"{actor} approved the {label}."
    if direction == "announce":
        actor = _actor_en(quote, headline)
        if val_en:
            return f"{actor} announced the {label} of {val_en}."
        return f"{actor} announced the {label}."
    if direction in ("launch", "start"):
        return f"{_en_the(label)}{label} began{period}."
    if direction == "event":
        return f"{_en_the(label)}{label} was held{period}."
    if direction == "sign":
        actor = _actor_en(quote, headline)
        if val_en:
            _al = _label_after_number(_after_text(quote, value))
            if " to " in (" " + label.lower() + " ") and _al:
                return f"{actor} signed the {label} {val_en} {_al}."
            return f"{actor} signed the {label} of {val_en}."
        return f"{actor} signed the {label}."
    if direction == "decision":
        actor = _actor_en(quote, headline)
        if val_en:
            return f"{actor} decided on the {label} of {val_en}."
        return f"{actor} decided on the {label}."
    if direction == "demand" and _demand_near(quote, value):
        # 'Delegates called for at least 40% ...' — a demand, never
        # a level ('The delegates called for at least stood at
        # 40%'). The label is the actor. (2026-12-10, Phase A Dec 1
        # CA11; the BN frame exists, the EN one was missing.)
        # The template drops what was demanded — the article's own
        # sentence carries it. Prefer the verbatim quote when it is
        # a complete sentence. (2026-12-10, Phase A Dec 1 CA11.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            return _eq
        if not val_en:
            return ""
        _lab = label
        for _ in range(3):
            _n = re.sub(
                r"(?i)\s+(called for|calls for|demanded|demands|"
                r"at least)$", "", _lab).strip()
            if _n == _lab:
                break
            _lab = _n
        if not _lab:
            _lab = label
        _atleast = "at least " if re.search(
            r"\bat least\b", quote, re.I) else ""
        if re.search(r"\bdemanded\b", quote, re.I):
            _verb = "demanded"
        elif re.search(r"\bcalled for\b", quote, re.I) or \
                re.search(r"\bcalls? for\b", quote, re.I):
            _verb = "called for"
        else:
            _verb = "demanded"
        return (f"{_en_the(_lab)}{_lab} {_verb} "
                f"{_atleast}{val_en}{period}.")
    if direction == "send":
        # 'Expatriate Bangladeshis sent $3.75 billion' — the amount
        # was SENT, never a level ('The expatriate Bangladeshis
        # stood at $3.75 billion'). The label is the actor.
        # (2026-12-10, Phase A Dec 2 CA03.)
        # The template drops the period ('In March', 'throughout
        # FY26') — the article's own sentence carries it. Prefer
        # the verbatim quote when it is a complete sentence.
        # (2026-12-10, Phase A Dec 2 CA03.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            return _eq
        if not val_en:
            return ""
        _rec = "a record " if re.search(
            r"\ba record\s+\D{0,4}" +
            re.escape(str(value).replace(",", "")), quote, re.I) \
            else ""
        if re.search(r"\bwill\s+send\b", quote, re.I):
            _v = "will send"
        elif re.search(r"\bsends\b", quote, re.I):
            _v = "sends"
        else:
            _v = "sent"
        return (f"{_en_the(label)}{label} {_v} {_rec}"
                f"{val_en}{period}.")
    if direction in ("overstate", "understate"):
        # 'GDP growth overstated by up to 1.13 percentage points' —
        # the amount BY WHICH it was overstated, never a level
        # ('The GDP growth stood at 1.13 percent').
        # (2026-12-10, Phase A Dec 2 CA02.)
        if not val_en:
            return ""
        _w = "overstated" if direction == "overstate" \
            else "understated"
        _up = "up to " if re.search(r"\bup to\b", quote, re.I) \
            else ""
        return (f"{_en_the(label)}{label} was {_w} by {_up}"
                f"{val_en}{period}.")
    if _vc == "action" and _verb in _ACTION_PAST_EN:
        actor = _action_actor_en(quote, headline)
        if actor != "The authorities" and val_en:
            # A real multi-word noun rides along ('will buy 700,000
            # tonnes of Arabian Light crude'); a nominalised label
            # ('dollars sold') or a bare word ('loan') does not.
            _of = ""
            if len(label.split()) >= 2 and \
                    label.lower() not in set(_NOMINALISE.values()):
                _of = f" of {label}"
            if _is_future_action(quote, value):
                return (f"{actor} will {_ACTION_BASE_EN[_verb]} "
                        f"{val_en}{_of}.")
            return f"{actor} {_ACTION_PAST_EN[_verb]} {val_en}{_of}."
    if direction == "share" and unit_is_pct:
        # 'women account for 90.5% of ...' — a share, never a level
        # ('the women account stood at 90.5%' is nonsense). A bare
        # count ('Top 10 industrial groups') falls through to the
        # count frame instead.
        if not val_en:
            return ""
        _lab = re.sub(r"(?i)\s+accounts?$", "", label).strip()
        _pl = (_lab.lower() in ("women", "men", "children",
                                "people")
                 or (_lab.lower().endswith("s") and not
                     _lab.lower().endswith(("ss", "us", "is"))))
        _verb = "account" if _pl else "accounts"
        cap = _lab[:1].upper() + _lab[1:]
        return f"{cap} {_verb} for {val_en}."
    # A casualty headcount ('wounded 16' -> '16 people were
    # wounded.'), never a level.
    if not unit:
        _cv = _verb_before_value(quote, value)
        if _cv in _CASUALTY_VERBS:
            if _cv == "died":
                return f"{value} people died."
            return f"{value} people were {_CASUALTY_VERBS[_cv][0]}."
    # 'around 55 percent of people have access to shelters' ->
    # 'About 55 percent of people have access.'
    if unit_is_pct and "have access" in quote.lower() and \
            len(label.split()) <= 3:
        _about = "About " if "around" in quote.lower() else ""
        return f"{_about}{val_en} of {label} have access."
    # 'El Niño is 6 times more likely' — a multiplier, never a level.
    if re.search(r"\btimes\s+more\s+likely\b", quote, re.I):
        # The multiplier template ('El Nino is 6 times more
        # likely.') drops the cause — the article's own sentence
        # names it ('Climate change makes record-breaking El Nino 6
        # times more likely'). Prefer the verbatim quote when it is
        # a complete sentence. (2026-12-10, Phase A Dec 3 CA08.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            return _eq
        _mlab = _multiplier_label(quote, value, label)
        _all_cap = all(w[:1].isupper() for w in _mlab.split())
        _the = "" if _all_cap else _en_the(_mlab)
        return f"{_the}{_mlab} is {value} times more likely."
    # 'clocked 22.69 seconds' — a timed performance.
    if _verb_before_value(quote, value) in ("clocked", "clock") and \
            "second" in quote.lower():
        _all_cap = all(w[:1].isupper() for w in label.split())
        _the = "" if _all_cap else _en_the(label)
        _v = val_en if val_en.endswith("seconds") else f"{value} seconds"
        return f"{_the}{label} clocked {_v}."
    # A bare integer followed by its noun is a COUNT, not a level
    # ('will upgrade 52 substations', '13 Palli Bidyut Samities'
    # — never 'stood at 52').
    cf_en, _cf_bn = _count_frame(fact, headline)
    if cf_en:
        return cf_en
    # A temperature ('Bolivia was 2.8C warmer than its November
    # norm'): the level frame reads 'C warmer' as a noun ('The C
    # warmer stood at 2.8'). The verbatim first clause is the
    # sentence.
    if re.fullmatch(r"\d+\.\d+", str(value or "")) and re.search(
            rf"{re.escape(str(value))}\s*C\s+(warmer|colder)\b",
            quote, re.I):
        _ce = first_clause_en(quote)
        if _ce and is_complete_sentence_en(_ce):
            return _ce
        return ""
    if _is_conditional(quote, value):
        if val_en:
            return (f"{_en_the(label)}{label} would have stood at "
                    f"{val_en}{period}.")
        return ""
    # An intention is not a level: 'the objective of diverting
    # stood at 40,000 cusecs' states the wrong fact — the amount
    # was the diversion, not the objective.
    if re.search(r"\b(objective|purpose)\b", label, re.I):
        return ""
    # 'could receive ... if ...' is a conditional future, never a
    # present level. (2026-12-10, Phase A Dec 1 CA03.)
    if _is_could_if(quote, value):
        return ""
    if val_en:
        # A bare level is not a sentence: the article's own sentence
        # says the same fact properly ('Bangladesh will also receive
        # a grant of 30 million euros...', never 'The euros stood at
        # 30 million.'). Prefer the verbatim quote when it is a
        # complete sentence; only a headline fragment or a caption
        # falls back to the level frame. (2026-12-10, Phase A.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            return _eq
        return f"{_en_the(label)}{label} stood at {val_en}{period}."
    return ""


# ---------------------------------------------------------------------------
# Counts, conditionals, and no-quantity fallbacks
# ---------------------------------------------------------------------------

_AUX_WORDS = {"will", "would", "shall", "can", "could", "is", "are",
              "was", "were", "has", "have", "had"}

_COUNT_ACTION_VERBS = {
    "upgrade", "install", "construct", "build", "add", "open",
    "launch", "create", "establish", "deploy", "intercept",
}
_COUNT_GERUND = {
    "upgrading": "upgrade", "installing": "install",
    "constructing": "construct", "building": "build",
    "adding": "add", "opening": "open", "launching": "launch",
    "creating": "create", "establishing": "establish",
    "deploying": "deploy",
}
_COUNT_PAST = {
    "upgraded": "upgrade", "installed": "install",
    "constructed": "construct", "built": "build",
    "added": "add", "opened": "open", "launched": "launch",
    "created": "create", "established": "establish",
    "deployed": "deploy", "intercepted": "intercept",
}
_COUNT_EN_PAST = {
    "upgrade": "upgraded", "install": "installed",
    "construct": "constructed", "build": "built", "add": "added",
    "open": "opened", "launch": "launched", "create": "created",
    "establish": "established", "deploy": "deployed",
    "intercept": "intercepted",
}
_COUNT_EN_PRESENT = {
    "upgrade": "upgrades", "install": "installs",
    "construct": "constructs", "build": "builds", "add": "adds",
    "open": "opens", "launch": "launches", "create": "creates",
    "establish": "establishes", "deploy": "deploys",
    "intercept": "intercepts",
}
_COUNT_BN_FUTURE = {
    "upgrade": "উন্নত করবে", "install": "স্থাপন করবে",
    "construct": "নির্মাণ করবে", "build": "তৈরি করবে",
    "add": "যোগ করবে", "open": "খুলবে", "launch": "চালু করবে",
    "create": "তৈরি করবে", "establish": "স্থাপন করবে",
    "deploy": "মোতায়েন করবে", "intercept": "প্রতিহত করবে",
}
_COUNT_BN_PAST = {
    "upgrade": "উন্নত করেছে", "install": "স্থাপন করেছে",
    "construct": "নির্মাণ করেছে", "build": "তৈরি করেছে",
    "add": "যোগ করেছে", "open": "খুলেছে", "launch": "চালু করেছে",
    "create": "তৈরি করেছে", "establish": "স্থাপন করেছে",
    "deploy": "মোতায়েন করেছে", "intercept": "প্রতিহত করেছে",
}
_COUNT_BN_PRESENT = {
    "upgrade": "উন্নত করে", "install": "স্থাপন করে",
    "construct": "নির্মাণ করে", "build": "তৈরি করে",
    "add": "যোগ করে", "open": "খোলে", "launch": "চালু করে",
    "create": "তৈরি করে", "establish": "স্থাপন করে",
    "deploy": "মোতায়েন করে", "intercept": "প্রতিহত করে",
}


# Casualty headcounts: the verb before the value is killed /
# wounded / injured / died. English participle, Bengali
# participle; 'died' takes its own frame ('5 people died').
_CASUALTY_VERBS = {
    "killed": ("killed", "নিহত"),
    "wounded": ("wounded", "আহত"),
    "injured": ("injured", "আহত"),
    "died": ("died", "মারা গেছেন"),
}


def _verb_before_value(quote, value):
    """The last verb-like word before the value's number in the
    value's own clause ('wounded 16' -> 'wounded', 'injured 27
    others' -> 'injured'). Returns '' when none is found."""
    clause = _fact_clause(quote, value)
    idx = clause.find(str(value))
    if idx < 0:
        idx = clause.find(str(value).replace(",", ""))
    if idx < 0:
        return ""
    _verbs = set(_LABEL_VERB_CLASS) | set(_DIRECTION_CLASS) | \
        set(_COUNT_PAST) | set(_COUNT_ACTION_VERBS) | \
        set(_COUNT_GERUND) | set(_CASUALTY_VERBS) | {
            "have", "has", "had", "reported", "said", "told",
            "announced", "showed", "recorded", "is", "was", "were",
            "will", "would", "account", "accounts",
        }
    _found = ""
    for _w in clause[:idx].split():
        _lw = _w.strip(",;:").lower()
        if _lw in _verbs:
            _found = _lw
    return _found


_ORDINAL_SUFFIXES = ("nd", "st", "rd", "th")


def _is_ordinal_fact(quote, value):
    """The value is immediately followed by an ordinal suffix
    ('2nd mpox case', '3rd title'): a rank, never a count or a
    level ('The mpox case stood at 2' is wrong)."""
    if not value:
        return False
    _q = _clean(quote)
    _i = _q.find(str(value))
    if _i < 0:
        return False
    _after = _q[_i + len(str(value)):].split()
    return bool(_after) and _after[0].strip(",;:.").lower() in \
        _ORDINAL_SUFFIXES


def _range_frame(quote, value):
    """(label, low, high, unit) for a range fact, or None. Handles
    'between X and Y <unit>' ('between 3.5% and 4.4%') and hyphen
    ranges ('300-320 megawatts', '7-8%') — a year range
    ('2026-27') is never a quantity range. The label is the noun
    before the range ('When the flow is between 70,000 and
    75,000 cusecs' -> 'flow'; 'IREN dropping between 3.5% and
    4.4%' -> 'IREN', never the verb 'dropping')."""
    q = _clean(quote)
    m = re.search(
        r"between\s+([\d,]+(?:\.\d+)?)\s*%?\s+and\s+"
        r"([\d,]+(?:\.\d+)?)\s*([A-Za-z%]+)?", q, re.I)
    if not m:
        m = re.search(
            r"([\d,]+(?:\.\d+)?)\s*-\s*"
            r"([\d,]+(?:\.\d+)?)\s*([A-Za-z%]+)?", q)
    if not m:
        return None
    low, high = m.group(1), m.group(2)
    if str(value).replace(",", "") not in (low.replace(",", ""),
                                           high.replace(",", "")):
        return None
    # A year range ('2026-27', '2026-2027') is a date, not a
    # quantity.
    if re.fullmatch(r"\d{4}", low) or \
            (re.fullmatch(r"\d{4}", low) and
             re.fullmatch(r"\d{2}", high)):
        return None
    unit = (m.group(3) or "").strip()
    if unit.lower() in _MONTHS:
        return None  # 'between 29 and 30 December' is a date range
    before = q[:m.start()].strip()
    words = re.findall(r"[A-Za-z]+", before)
    label = ""
    for _raw in reversed(words):
        w = _raw.lower()
        if w in ("the", "a", "an", "is", "was", "were", "when",
                 "if", "while", "as", "and", "but", "so", "at",
                 "in", "on", "of", "for", "to", "with", "by",
                 "from", "around", "about", "approximately",
                 "nearly", "almost", "over", "under", "currently",
                 "presently", "recently", "just", "also"):
            continue
        if w.endswith("ing") or w in _LABEL_VERB_CLASS or \
                w in _LABEL_VERB_EXTRA:
            continue  # a verb is never the label
        # An acronym stays capitalised ('IREN'); a common noun is
        # lowercased ('unit', 'ratio').
        label = _raw if _raw.isupper() and len(_raw) >= 2 else w
        break
    if not label:
        # The unit after the range can be the label ('300-320
        # megawatts' -> 'megawatts').
        if unit and unit.lower() not in ("%", "percent"):
            label = unit.lower()
        else:
            return None
    return label, low, high, unit


def _is_range_fact(quote, value):
    """The value is one end of a range ('7-8%', '7 to 8%'): the
    number alone is not the fact."""
    if not value:
        return False
    _q = _clean(quote)
    _i = _q.find(str(value))
    if _i < 0:
        return False
    _after = _q[_i + len(str(value)):].lstrip()
    if _after[:1] in ("-", "\u2013", "\u2014"):
        return True
    _w = _after.split()
    if bool(_w) and _w[0].lower() == "to" and len(_w) > 1 and \
            _w[1][:1].isdigit():
        return True
    # 'between 70,000 and 75,000': the value is one end.
    if bool(_w) and _w[0].lower() == "and" and len(_w) > 1 and \
            _w[1][:1].isdigit() and "between" in _q[:_i].lower():
        return True
    if _after[:1] == "%" and "between" in _q[:_i].lower():
        _rest = _after[1:].lstrip().split()
        if len(_rest) >= 2 and _rest[0].lower() == "and" and \
                _rest[1][:1].isdigit():
            return True
    return False


def _is_dream_fact(quote, value):
    """The value is a hypothetical target ('raising it above 20%
    is a distant dream'): not a level that happened."""
    _c = _fact_clause(quote, value)
    return "dream" in _c.lower() or \
        _norm_bn_text("স্বপ্ন") in _norm_bn_text(_c)


def _is_conditional(quote, value):
    """'would have increased to Tk5,975cr' is a hypothetical, not a
    rise that happened — the sentence must carry 'would have'."""
    return "would have" in _clean(_fact_clause(quote, value)).lower()


def _is_could_if(quote, value):
    """'could receive a further 20 million euros ... if it
    successfully implements ...' — a conditional future, never a
    present level. (2026-12-10, Phase A Dec 1 CA03: it became
    'Bangladesh stood at 20 million.' / 'বাংলাদেশ ২০ মিলিয়নে
    দাঁড়িয়েছে।'.)"""
    _c = _clean(_fact_clause(quote, value)).lower()
    return bool(re.search(r"\bcould\b", _c) and re.search(r"\bif\b", _c))


def _is_if_scenario(quote, value):
    """'If Brent crude rises to $112...' is a scenario, not a
    happened fact — it must never be rendered as 'rose to $112'."""
    return _clean(_fact_clause(quote, value)).lower().startswith("if ")


def _count_frame(fact, headline=""):
    """(english sentence, bengali sentence) for a bare-integer
    COUNT fact, or ('', '') when the fact is not a count. A number
    with a unit ('Tk61,671cr', '30%') is a measured amount, never
    a count; a number followed at once by a month ('15 November')
    or a year is a date, never a count; a magnitude word between
    the number and its noun ('61,671cr health push') is a measured
    amount too. When an action verb governs the number ('will
    upgrade 52 substations', 'installing 900 fault locator sets')
    the sentence uses it; otherwise the plain count frame ('There
    are 13 Palli Bidyut Samities.')."""
    quote = _clean(fact.get("quote") or "")
    value = _clean(fact.get("value") or "")
    unit = _clean(fact.get("unit") or "")
    if unit or not value or is_bn_text(quote):
        return "", ""
    if _is_age_fact(quote, value) or \
            _is_index_version_fact(quote, value) or \
            _is_distance_fact(quote, value):
        return "", ""
    v = value.replace(",", "")
    if not v.isdigit() or int(v) > 100000000:
        return "", ""
    if re.fullmatch(r"(?:19|20)\d\d", v):
        return "", ""
    clause = _fact_clause(quote, value)
    idx = clause.find(str(value))
    if idx < 0:
        idx = clause.find(v)
    if idx < 0:
        return "", ""
    after = clause[idx + len(str(value)):]
    first = after.split()
    if not first:
        return "", ""
    if first[0].strip(",;:.").lower() == "each":
        return "", ""  # 'Tk59 each' is a price, never a count
    if first[0].strip(",;:.").lower() in _UNIT_WORDS:
        return "", ""
    if first[0].strip(",;:.()").lower() in _MONTHS:
        return "", ""
    if _is_ordinal_fact(quote, value):
        return "", ""  # a rank ('2nd case'), never a count
    noun_en = _label_after_number(after)
    if not noun_en:
        return "", ""
    if any(w.strip(",;:").lower().rstrip("'’") in (
            "year", "years", "month", "months", "day", "days",
            "week", "weeks", "hour", "hours", "minute", "minutes")
            for w in noun_en.split()):
        return "", ""  # a duration ('43 working days'), never a count
    for _part in ("analysed", "analyzed", "surveyed", "covered",
                  "examined", "reviewed", "handled", "managed",
                  "notched", "recorded", "registered", "posted",
                  "record", "demonstrated", "shared"):
        if noun_en.lower().endswith(" " + _part):
            noun_en = noun_en[: -len(_part)].strip()
            break
    # A leading 'total' in the noun is not part of the count
    # ('total students' -> 'students'; BN 'মোট' drops with it).
    if noun_en.lower().startswith("total "):
        noun_en = noun_en[6:]
    label_en = fact_label_en(quote, value, unit, headline)
    noun_phrase_en = label_en if label_en and noun_en in label_en \
        else noun_en
    # The label can carry the same trailing verbs the noun had
    # ('countries notched record'): strip them from the final
    # phrase too, repeatedly, so the count sentence names a noun,
    # never a verb phrase.
    _changed = True
    while _changed:
        _changed = False
        for _part in ("analysed", "analyzed", "surveyed", "covered",
                      "examined", "reviewed", "handled", "managed",
                      "notched", "recorded", "registered", "posted",
                      "record", "demonstrated", "shared"):
            if noun_phrase_en.lower().endswith(" " + _part):
                noun_phrase_en = noun_phrase_en[: -len(_part)].strip()
                _changed = True
                break
    noun_bn = translate_phrase_en_to_bn(noun_phrase_en)
    before = clause[:idx]
    bwords = before.split()
    blow = [w.strip(",;:").lower() for w in bwords]
    if blow and blow[-1].strip(",;:.()").lower() in _MONTHS:
        return "", ""  # a month-first date ('December 3'), never a count
    verb_base, tense = "", ""
    if blow:
        last = blow[-1]
        if last in _COUNT_GERUND:
            verb_base = _COUNT_GERUND[last]
            tense = "future" if "will" in blow else "past"
        elif last in _COUNT_ACTION_VERBS:
            verb_base = last
            if "will" in blow or "would" in blow:
                tense = "future"
            else:
                tense = "present"
        elif last in _COUNT_PAST:
            verb_base = _COUNT_PAST[last]
            tense = "past"
    en, bn = "", ""
    if verb_base:
        # Cut at the first AUXILIARY word first ('will'/'has'),
        # else at the first verb-class word: 'project' is a verb
        # in the tables, so cutting on verb-class first gives
        # the actor 'The' for 'The project will upgrade 52 ...'.
        cut = len(bwords)
        for i, w in enumerate(blow):
            if w in _AUX_WORDS:
                cut = i
                break
        else:
            for i, w in enumerate(blow):
                if w in _LABEL_VERB_CLASS or \
                        w in _COUNT_ACTION_VERBS or w in _COUNT_GERUND or \
                        w in _COUNT_PAST:
                    cut = i
                    break
        actor = " ".join(
            w for w in bwords[:cut]
            if w.strip(",;:").lower() not in (
                "meanwhile", "however", "overall",
                "in", "particular")).strip(" ,;:")
        if actor:
            actor = actor[:1].upper() + actor[1:]
            if tense == "future":
                aux = "will " if "will" in blow else "would "
                en_verb = verb_base
                bn_verb = _COUNT_BN_FUTURE[verb_base]
            elif tense == "past":
                aux = ""
                en_verb = _COUNT_EN_PAST[verb_base]
                bn_verb = _COUNT_BN_PAST[verb_base]
            else:
                aux = ""
                en_verb = _COUNT_EN_PRESENT[verb_base]
                bn_verb = _COUNT_BN_PRESENT[verb_base]
            en = f"{actor} {aux}{en_verb} {value} {noun_phrase_en}."
            actor_bn = translate_phrase_en_to_bn(
                re.sub(r"(?i)^(the|a|an)\s+", "", actor))
            if actor_bn and noun_bn:
                bn = (f"{actor_bn} {to_bn_digits(value)}টি "
                      f"{noun_bn} {bn_verb}।")
    if not en:
        # A bare count is not a sentence: the article's own sentence
        # says the same fact properly ('At least 35,000 secondary
        # education teachers ... will undergo training.', never
        # 'There are 35,000 secondary education teachers.'). Prefer
        # the verbatim quote when it is a complete sentence.
        # (2026-12-10, Phase A.)
        _eq = strip_attribution_en(quote)
        if is_complete_sentence_en(_eq):
            en = _eq
        else:
            # Verb/noun agree with the value ('There is 1 seat.',
            # 'There are 9 districts.'); an already-plural source
            # phrase ('35,000 secondary education teachers') is
            # unchanged. Helper defined with the BN label map.
            en = _there_count_sentence(value, noun_phrase_en)
    if not bn:
        # A bare count is not a sentence in Bengali either ('১৯৩টি দেশ
        # রয়েছে।' says nothing about the HDI slip). Prefer the
        # hand-verified whole-clause translation when the clause map
        # covers the quote's first clause. Clause-map only, never the
        # word-level path. (2026-12-10, Phase A Dec 2 CA12.)
        _ce = first_clause_en(quote)
        if _ce:
            _qb = clause_headline_bn(_ce)
            if _qb:
                bn = _qb if _qb.endswith("।") else _qb + "।"
    if not bn and noun_bn:
        if noun_bn.startswith("মোট "):
            noun_bn = noun_bn[4:]
        _people = ("মানুষ", "বিনিয়োগকারী", "শিক্ষার্থী", "শ্রমিক",
                   "নারী", "কর্মী", "ভোটার", "সদস্য", "রোগী", "শিশু",
                   "ব্যক্তি", "জনগণ", "নাগরিক", "শিক্ষক", "ছাত্র",
                   # 2026-12-10 (Phase A, Dec 1 CA11): 'delegates'
                   # is a people noun — '৩৩৭ জন প্রতিনিধি', never
                   # '৩৩৭টি প্রতিনিধিরা'.
                   "প্রতিনিধি", "প্রতিনিধিরা")
        _last = noun_bn.split()[-1]
        _cnt = "জন" if _last in _people or _last[:-2] in _people \
            else "টি"
        _sp = " " if _cnt == "জন" else ""
        # A counter takes the singular ('৩৩৭ জন প্রতিনিধি', never
        # '৩৩৭ জন প্রতিনিধিরা').
        _noun = noun_bn
        if _cnt == "জন" and _last.endswith("রা") and \
                _last[:-2] in _people:
            _noun = noun_bn[:len(noun_bn) - len(_last)] + _last[:-2]
        bn = f"{to_bn_digits(value)}{_sp}{_cnt} {_noun} রয়েছে।"
    return en, bn


_BN_MONTHS = {
    "january": "জানুয়ারি", "february": "ফেব্রুয়ারি",
    "march": "মার্চ", "april": "এপ্রিল", "may": "মে",
    "june": "জুন", "july": "জুলাই", "august": "আগস্ট",
    "september": "সেপ্টেম্বর", "october": "অক্টোবর",
    "november": "নভেম্বর", "december": "ডিসেম্বর",
}

_PARTY_BN = {
    "bangladesh nationalist party": "বাংলাদেশ জাতীয়তাবাদী দল",
    "jamaat-e-islami": "জামায়াতে ইসলামী",
    "awami league": "আওয়ামী লীগ",
    "jatiya party": "জাতীয় পার্টি",
    "islami andolan": "ইসলামী আন্দোলন",
    "bnp": "বিএনপি",
    "jamaat": "জামায়াত",
}

_DISTRICT_BN = {
    "kishoreganj": "কিশোরগঞ্জ", "dhaka": "ঢাকা",
    "chattogram": "চট্টগ্রাম", "chittagong": "চট্টগ্রাম",
    "khulna": "খুলনা", "rajshahi": "রাজশাহী",
    "barishal": "বরিশাল", "sylhet": "সিলেট",
    "rangpur": "রংপুর", "mymensingh": "ময়মনসিংহ",
    "cumilla": "কুমিল্লা",
}

_COUNT_WORD_BN = {
    "one": "একটি",  "three": "তিনটি",
    "four": "চারটি", "five": "পাঁচটি", "six": "ছয়টি",
    "seven": "সাতটি", "eight": "আটটি",
}


# English headline clause -> Bengali clause (with verb). Used by
# translate_headline_en_to_bn before the word-level translation,
# for stories whose Bengali headline cannot be composed from a
# quantity fact (no-value stories: by-election picks, visits,
# appointments, deadlocks). Values verified against each story's
# own article body.
_EN_HEADLINE_PHRASE_BN = {
    # 2026-12-11 backfill page headlines (archive build): whole-headline
    # hand translations verified against each body.
    "Ganges water treaty expires tomorrow; uncertainty looms over renewal":
        "গঙ্গা পানিবণ্টন চুক্তির মেয়াদ শেষ হচ্ছে আগামীকাল; নবায়ন নিয়ে অনিশ্চয়তা",
    "NSU Celebrates 20 Years of Confucius Institute":
        "কনফুসিয়াস ইনস্টিটিউটের ২০ বছর পূর্তি উদযাপন করল এনএসইউ",
    "Career diplomat Pavan Kapoor named India's next foreign secretary, to succeed Vikram Misri":
        "বিক্রম মিসরির উত্তরসূরি হিসেবে ভারতের পরবর্তী পররাষ্ট্র সচিব হচ্ছেন পেশাদার কূটনীতিক পবন কাপুর",
    "Bangladesh must use 3-year LDC graduation extension to boost productivity: Khosru":
        "উৎপাদনশীলতা বাড়াতে এলডিসি উত্তরণের তিন বছরের বর্ধিত সময় কাজে লাগাতে হবে বাংলাদেশকে: খসরু",
    # 2026-12-12 backfill page headlines, verified against bodies.
    "UK probes passport data breach after flaws expose Harry and Meghan records":
        "ত্রুটির কারণে হ্যারি ও মেগানের তথ্য উন্মুক্ত হওয়ার পর পাসপোর্ট তথ্য ফাঁসের তদন্ত করছে যুক্তরাজ্য",
    "Who are new Israel PM Gadi Eisenkot's cabinet members?":
        "ইসরাইলের নতুন প্রধানমন্ত্রী গাদি আইজেনকটের মন্ত্রিসভার সদস্যদের পরিচয় জানা গেছে",
    "Ganges water treaty expires with no renewal talks underway":
        "নবায়নের আলোচনা ছাড়াই মেয়াদ শেষ হচ্ছে গঙ্গা পানিবণ্টন চুক্তির",
    "US Senate poised to pass spending bill to avert government shutdown":
        "সরকারি কার্যক্রম বন্ধ এড়াতে ব্যয় বিল পাসের উদ্যোগ নিয়েছে মার্কিন সিনেট",
    "Under its '1-3-5 Sustainable Padakhep Vision 2030', the organisation aims to become the employer of choice in Bangladesh's development sector.":
        "পদক্ষেপের টেকসই ভিশন ২০৩০-এর অধীনে সংস্থাটি বাংলাদেশের উন্নয়ন খাতে পছন্দের নিয়োগদাতা হতে চাওয়ার কথা জানিয়েছে।",
    "Under its ' -3-5 Sustainable Padakhep Vision 2030', the organisation aims to become the":
        "পদক্ষেপের টেকসই ভিশন ২০৩০-এর অধীনে সংস্থাটি পছন্দের নিয়োগদাতা হতে চায়",
    "Under its '1-3-5 Sustainable Padakhep Vision 2030'":
        "পদক্ষেপের টেকসই ভিশন ২০৩০-এর অধীনে সংস্থাটি পছন্দের নিয়োগদাতা হতে চায়",
    "Lack of Ganges treaty extension could foment increased ill-will during dry season: Crisis Group":
        "চুক্তি না বাড়ালে শুষ্ক মৌসুমে বিরূপ মনোভাব বাড়তে পারে বলে জানিয়েছে ক্রাইসিস গ্রুপ",
    "Epstein files: NYT identifies missing FBI records, Trump-related documents":
        "এপস্টেইন নথিতে নিখোঁজ এফবিআই নথি ও ট্রাম্প-সংক্রান্ত কাগজ চিহ্নিত করেছে নিউইয়র্ক টাইমস",
    "Bangladesh, Malaysia agree to extend 2021 MoU on worker recruitment":
        "শ্রমিক নিয়োগে ২০২১ সালের সমঝোতা স্মারক বাড়াতে সম্মত হয়েছে বাংলাদেশ ও মালয়েশিয়া",
    "Samina Luthfa, Mohammad Nur Khan receive Canada’s 2026 Human Rights Defender Award":
        "কানাডার ২০২৬ সালের মানবাধিকার রক্ষাকর্মী পুরস্কার পেয়েছেন সামিনা লুৎফা ও মোহাম্মদ নূর খান",
    "Samina Luthfa, Mohammad Nur Khan receive Canada's 2026 Human Rights Defender Award":
        "কানাডার ২০২৬ সালের মানবাধিকার রক্ষাকর্মী পুরস্কার পেয়েছেন সামিনা লুৎফা ও মোহাম্মদ নূর খান",
    # 2026-12-13 backfill headlines, verified against bodies.
    "Ganges treaty expires: What happens now?":
        "মেয়াদ শেষ হয়েছে গঙ্গা চুক্তির; এখন কী হবে তা জানা গেছে",
    "Jamaat to hold rallies at 6 border land ports from 15-24 December":
        "১৫ থেকে ২৪ ডিসেম্বর সীমান্তের ছয়টি স্থলবন্দরে সমাবেশ করবে জামায়াত",
    "Ganges Water Sharing Treaty expires today; uncertainty over water supply in upcoming dry season":
        "আজ মেয়াদ শেষ হচ্ছে গঙ্গা পানিবণ্টন চুক্তির; আসন্ন শুষ্ক মৌসুমে পানি সরবরাহ নিয়ে অনিশ্চয়তা রয়েছে",
    "IMF clears $1.2b for Pakistan":
        "পাকিস্তানের জন্য ১.২ বিলিয়ন ডলার ছাড় করেছে আইএমএফ",
    "Veteran actor Faiyaz Ahmed Bobby passes away at 71":
        "৭১ বছর বয়সে মারা গেছেন প্রবীণ অভিনেতা ফয়েজ আহমেদ ববি",
    "Govt takes measures to establish discipline on roads to curb accidents: Rabiul":
        "দুর্ঘটনা কমাতে সড়কে শৃঙ্খলা প্রতিষ্ঠায় পদক্ষেপ নিয়েছে সরকার: রবিউল",
    "Egypt gains access to $2.3b after IMF completes final reviews":
        "আইএমএফের চূড়ান্ত পর্যালোচনা শেষে ২.৩ বিলিয়ন ডলার পাওয়ার সুযোগ পেয়েছে মিসর",
    # 2026-12-14 backfill headlines, verified against bodies.
    "Top non-RMG export earners of Bangladesh in Jul-Nov FY27":
        "চলতি অর্থবছরের জুলাই-নভেম্বরে তৈরি পোশাকের বাইরে বাংলাদেশের শীর্ষ রপ্তানি আয়ের খাতগুলো জানা গেছে",
    "Nizam Hazari back in spotlight over allegation he became MP without serving full sentence":
        "পুরো সাজা না খেটে সংসদ সদস্য হওয়ার অভিযোগে আবার আলোচনায় এসেছেন নিজাম হাজারী",
    "Bangladesh faces $4.5b annual climate adaptation funding gap":
        "জলবায়ু অভিযোজনে বাংলাদেশের বার্ষিক অর্থায়নের ঘাটতি দাঁড়িয়েছে ৪.৫ বিলিয়ন ডলারে",
    "Trump, on eve of G20 summit, urges Zelenskiy to agree to peace deal":
        "জি-২০ সম্মেলনের প্রাক্কালে শান্তি চুক্তিতে সম্মত হতে জেলেনস্কিকে আহ্বান জানিয়েছেন ট্রাম্প",
    "DSE recommends three IPOs worth Tk512.65cr, defers Scandex":
        "৫১২.৬৫ কোটি টাকার তিনটি আইপিওর সুপারিশ করেছে ডিএসই, স্ক্যানডেক্সের সিদ্ধান্ত স্থগিত রেখেছে",
    "HIV testing facilities to be introduced in all 64 districts: Muhit":
        "সব ৬৪ জেলায় এইচআইভি পরীক্ষার সুবিধা চালু করা হবে বলে জানিয়েছেন মুহিত",
    "PM launches Family, Farmers' Cards distribution in Ctg":
        "চট্টগ্রামে ফ্যামিলি কার্ড ও কৃষক কার্ড বিতরণের উদ্বোধন করেছেন প্রধানমন্ত্রী",
    "Bangladesh, Maldives likely to sign MoUs on shipping, defence cooperation":
        "নৌ-যোগাযোগ ও প্রতিরক্ষা সহযোগিতায় সমঝোতা স্মারক সই করতে পারে বাংলাদেশ ও মালদ্বীপ",
    "Migrant workers' high debt burden, low savings undermine long-term stability, finds DataSense":
        "অভিবাসী শ্রমিকদের বেশি ঋণের বোঝা ও কম সঞ্চয় দীর্ঘমেয়াদি স্থিতিশীলতা নষ্ট করছে বলে জানিয়েছে ডেটাসেন্স",
    "Mobile courts fine 4 medical centres Tk 450,000 for irregularities in health checks of Malaysia-bound workers":
        "মালয়েশিয়াগামী শ্রমিকদের স্বাস্থ্য পরীক্ষায় অনিয়মের দায়ে চারটি চিকিৎসা কেন্দ্রকে ৪,৫০,০০০ টাকা জরিমানা করেছে ভ্রাম্যমাণ আদালত",
    "Protection gaps persist as women's migration share declines to 5.5% in 2025, study finds":
        "নারীদের অভিবাসনের অংশ ২০২৫ সালে ৫.৫ শতাংশে নামলেও সুরক্ষার ঘাটতি রয়ে গেছে বলে জানিয়েছে গবেষণা",
    "Govt urged to track whether migrant-focused financial products deliver real benefits: Study":
        "অভিবাসীকেন্দ্রিক আর্থিক পণ্য সত্যিই উপকার দিচ্ছে কি না, তা পর্যবেক্ষণ করতে সরকারকে আহ্বান জানিয়েছে গবেষণা",
    "Delay in renewing Ganges water-sharing treaty: Which country will face what pressure?":
        "গঙ্গা পানিবণ্টন চুক্তি নবায়নে দেরি হলে কোন দেশ কী চাপের মুখে পড়বে তা বিশ্লেষণ করা হয়েছে",
    # 2026-12-15 backfill headlines, verified against bodies.
    "Poverty rate fell to 62% among 20,000 hill tracts households in EU-funded project":
        "ইইউ-অর্থায়িত প্রকল্পে পার্বত্য অঞ্চলের ২০,০০০ পরিবারে দারিদ্র্যের হার কমে ৬২ শতাংশে নেমেছে",
    "Galliani takes charge of troubled Italian football":
        "সংকটে থাকা ইতালীয় ফুটবলের দায়িত্ব নিয়েছেন গাল্লিয়ানি",
    "Govt Plans to Boost Aviation Investment to Build a Trillion-Dollar Economy":
        "ট্রিলিয়ন ডলারের অর্থনীতি গড়তে বিমান খাতে বিনিয়োগ বাড়ানোর পরিকল্পনা করেছে সরকার",
    "Bangladesh plans to expand HIV services to all 64 districts":
        "সব ৬৪ জেলায় এইচআইভি সেবা সম্প্রসারণের পরিকল্পনা করেছে বাংলাদেশ",
    "India Recalculates Ganga Water Sharing Strategy Ahead of Tuesday Meeting in Delhi":
        "দিল্লিতে মঙ্গলবারের বৈঠকের আগে গঙ্গার পানি বণ্টন কৌশল নতুন করে হিসাব করছে ভারত",
    "HC questions legality of removing elected district council representatives, appointing administrators":
        "নির্বাচিত জেলা পরিষদ প্রতিনিধিদের সরিয়ে প্রশাসক নিয়োগের বৈধতা নিয়ে প্রশ্ন তুলেছে হাইকোর্ট",
    "Graft case: Court defers charge hearing against ex-home minister Kamal, family to 14 Jan":
        "দুর্নীতির মামলায় সাবেক স্বরাষ্ট্রমন্ত্রী কামাল ও তাঁর পরিবারের বিরুদ্ধে অভিযোগ গঠনের শুনানি ১৪ জানুয়ারি পর্যন্ত পিছিয়ে দিয়েছে আদালত",
    "ACC files case against journalist Farzana Rupa for failing to submit wealth statement":
        "সম্পদের বিবরণী জমা না দেওয়ার অভিযোগে সাংবাদিক ফারজানা রুপার বিরুদ্ধে মামলা করেছে দুদক",
    "EU adopts sanctions against Iran over French supermarket cyber attack":
        "ফরাসি সুপারমার্কেটে সাইবার আক্রমণের ঘটনায় ইরানের বিরুদ্ধে নিষেধাজ্ঞা গ্রহণ করেছে ইউরোপীয় ইউনিয়ন",
    "Ansar-VDP to prepare proposal for new Tejgaon headquarters after land dispute resolved":
        "জমি নিয়ে বিরোধ মেটার পর তেজগাঁওয়ে নতুন সদর দপ্তরের প্রস্তাব তৈরি করবে আনসার-ভিডিপি",
    "Israeli PM Eisenkot to launch independent probe into October 7 attacks":
        "৭ অক্টোবরের হামলা নিয়ে স্বাধীন তদন্ত শুরু করবেন ইসরাইলের প্রধানমন্ত্রী আইজেনকট",
    "Baira members demand 1 Jan election, protest repeated postponements":
        "১ জানুয়ারি নির্বাচনের দাবি জানিয়ে বারবার স্থগিতকরণের প্রতিবাদ করেছেন বায়রা সদস্যরা",
    "KDS Accessories holds 35th AGM, approves 10% cash dividend":
        "৩৫তম বার্ষিক সাধারণ সভায় ১০ শতাংশ নগদ লভ্যাংশ অনুমোদন করেছে কেডিএস অ্যাক্সেসরিজ",
    "No room for terrorism, violence in Bangladesh: Humaiun Kobir":
        "বাংলাদেশে সন্ত্রাস ও সহিংসতার কোনো স্থান নেই বলে জানিয়েছেন হুমায়ুন কবির",
    "Bangladesh’s solar boom must come with a waste management plan":
        "বাংলাদেশের সৌরবিদ্যুতের প্রসারের সঙ্গে বর্জ্য ব্যবস্থাপনার পরিকল্পনা থাকতে হবে বলে মত দেওয়া হয়েছে",
    "Bangladesh's solar boom must come with a waste management plan":
        "বাংলাদেশের সৌরবিদ্যুতের প্রসারের সঙ্গে বর্জ্য ব্যবস্থাপনার পরিকল্পনা থাকতে হবে বলে মত দেওয়া হয়েছে",
    # 2026-12-17 (daily run): three page headlines the composer
    # could not render in Bengali — convert dropped the stories
    # loudly; hand translations verified against each body:
    # a360 TBS (Trump: deal worth at least $500b incl. Boeing
    # purchases), a345 TBS (banks propose converting ~Tk10,500cr
    # GPH loans into bonds — possibility kept, not stated as
    # done), a187 Bangladesh Post (Mashiur Rahman embarked on a
    # 1,010km Teknaf–Tentulia run for peace/harmony).
    "US, India announce trade deal; Delhi to buy $500b worth of US goods, including Boeing aircraft":
        "যুক্তরাষ্ট্র ও ভারতের বাণিজ্য চুক্তি ঘোষণা; বোয়িং বিমানসহ ৫০০ বিলিয়ন ডলারের মার্কিন পণ্য কিনবে দিল্লি",
    "Details emerge about how GPH Ispat's Tk10,500cr loans can be turned into bonds":
        "জিপিএইচ ইস্পাতের ১০,৫০০ কোটি টাকার ঋণ কীভাবে বন্ডে রূপান্তর করা যায়, তার বিস্তারিত জানা গেছে",
    "Ultra-runner takes 1,010km run to spread message of peace, harmony":
        "শান্তি ও সম্প্রীতির বার্তা ছড়াতে আলট্রা-রানারের ১,০১০ কিলোমিটার দৌড়",
    # 2026-12-17 lead-fact clauses: BN summaries composed from
    # these quotes leaked English salad (a345 'representatives'),
    # stated a plan as fact (a625 'দাঁড়িয়েছে'), or mislabelled
    # the figure (a360 two-way trade as 'সেবা'). Whole-clause
    # hand translations, hedges preserved.
    "A committee formed by the Bangladesh Bank, comprising representatives of banks exposed to GPH, presented the proposal to Governor Md Mostaqur Rahman on 24 November.":
        "জিপিএইচ-এর কাছে ঋণ থাকা ব্যাংকগুলোর প্রতিনিধিদের নিয়ে গঠিত বাংলাদেশ ব্যাংকের একটি কমিটি ২৪ নভেম্বর গভর্নর মো. মোস্তাকুর রহমানের কাছে প্রস্তাবটি উপস্থাপন করেছে।",
    "US President Donald Trump signed a trade deal with India yesterday (14 December) that he said was worth \"at least $500 billion\", including Indian purchases of new Boeing aircraft, although final tariff rates for Indian goods were not announced.":
        "মার্কিন প্রেসিডেন্ট ডোনাল্ড ট্রাম্প গতকাল (১৪ ডিসেম্বর) ভারতের সঙ্গে একটি বাণিজ্য চুক্তি সই করেছেন, যার মূল্য তাঁর ভাষায় 'কমপক্ষে ৫০০ বিলিয়ন ডলার'; এর মধ্যে ভারতের নতুন বোয়িং বিমান কেনাও রয়েছে, যদিও ভারতীয় পণ্যের চূড়ান্ত শুল্কহার ঘোষণা করা হয়নি।",
    "Two-way US-India trade in goods and services totalled $239.8 billion in 2025, with a US goods trade deficit of $58.4 billion and a services deficit of $4.7 billion, according to the Office of the US Trade Representative.":
        "মার্কিন বাণিজ্য প্রতিনিধির কার্যালয়ের তথ্য অনুযায়ী, ২০২৫ সালে পণ্য ও সেবায় যুক্তরাষ্ট্র-ভারত দ্বিপক্ষীয় বাণিজ্য ছিল ২৩৯.৮ বিলিয়ন ডলার, যেখানে পণ্য বাণিজ্যে যুক্তরাষ্ট্রের ঘাটতি ছিল ৫৮.৪ বিলিয়ন ডলার ও সেবা খাতে ঘাটতি ছিল ৪.৭ বিলিয়ন ডলার।",
    "City Bank, Prime Bank plan to raise Tk1,500cr by issuing bonds":
        "বন্ড ছেড়ে ১,৫০০ কোটি টাকা তোলার পরিকল্পনা করেছে সিটি ব্যাংক ও প্রাইম ব্যাংক",
    "City Bank, Prime Bank to raise Tk1,500cr by issuing bonds":
        "বন্ড ছেড়ে ১,৫০০ কোটি টাকা তোলার পরিকল্পনা করেছে সিটি ব্যাংক ও প্রাইম ব্যাংক",
    "He currently serves as a coach of Team Wild Racer and race director of Wild 70.3.":
        "তিনি বর্তমানে টিম ওয়াইল্ড রেসারের কোচ ও ওয়াইল্ড ৭০.৩-এর রেস পরিচালক হিসেবে দায়িত্ব পালন করছেন।",
    "The initiative followed a September meeting at the Bangladesh Bank with representatives of around 15-16 major lenders to explore solutions to GPH's financial crisis.":
        "জিপিএইচের আর্থিক সংকটের সমাধান খুঁজতে সেপ্টেম্বরে বাংলাদেশ ব্যাংকে প্রায় ১৫-১৬টি বড় ঋণদাতা প্রতিষ্ঠানের প্রতিনিধিদের সঙ্গে বৈঠকের পর এই উদ্যোগ নেওয়া হয়।",
    "Under the proposal, the listed steelmaker would issue three-year zero-coupon bonds against its existing bank liabilities, which around 36 lending banks would purchase.":
        "প্রস্তাব অনুযায়ী, তালিকাভুক্ত ইস্পাত প্রস্তুতকারক প্রতিষ্ঠানটি তার বিদ্যমান ব্যাংকদায়ের বিপরীতে তিন বছর মেয়াদি জিরো-কুপন বন্ড ছাড়বে, যা প্রায় ৩৬টি ঋণদাতা ব্যাংক কিনবে।",
    "In 2016, the Securities and Exchange Board of India (SEBI) introduced guidelines allowing lenders to convert distressed debt into equity to reduce bad loans on their balance sheets.":
        "২০১৬ সালে ভারতের সিকিউরিটিজ অ্যান্ড এক্সচেঞ্জ বোর্ড অব ইন্ডিয়া (সেবি) ঋণদাতাদের ব্যালান্স শিটে খেলাপি ঋণ কমাতে দুর্দশাগ্রস্ত ঋণকে ইকুইটিতে রূপান্তরের অনুমতি দিয়ে নির্দেশনা জারি করে।",
    # 2026-12-17 page headlines whose composed BN headline was a
    # fragment ('Hanoi ২০%', 'মানুষ ২ বিলিয়ন') — whole-headline
    # hand translations verified against the lead facts.
    "Three basic categories drive 66% of Bangladesh apparel exports as high-value share slips":
        "উচ্চমূল্যের পোশাকের অংশ কমলেও বাংলাদেশের পোশাক রপ্তানির ৬৬% আসে তিনটি মৌলিক ক্যাটাগরি থেকে",
    "Remittances through Islamic banks fall 31%, conventional lenders gain ground":
        "ইসলামী ব্যাংকের মাধ্যমে রেমিট্যান্স কমেছে ৩১%, এগিয়ে যাচ্ছে প্রচলিত ব্যাংকগুলো",
    "What the India and Vietnam G20 deals mean for Bangladesh":
        "ভারত ও ভিয়েতনামের জি-২০ চুক্তি বাংলাদেশের জন্য কী অর্থ বহন করে",
    "Mother Of All Trade Deals: Is Europe Becoming The Next Battleground For India, Pakistan And Bangladesh?":
        "‘মাদার অব অল ট্রেড ডিলস’: ভারত, পাকিস্তান ও বাংলাদেশের পরবর্তী প্রতিদ্বন্দ্বিতার ক্ষেত্র কি ইউরোপ?",
    "EU and India sign free trade agreement":
        "মুক্ত বাণিজ্য চুক্তি সই করেছে ইউরোপীয় ইউনিয়ন ও ভারত",
    # 2026-12-17 lead-fact clauses (a522 template BN was
    # 'Hanoi ২০% হয়েছে'; a634 template stated an expected 54%
    # export rise as already happened).
    "Washington had said Hanoi would be capped at 20% with a deal and would face 35% without one.":
        "ওয়াশিংটন বলেছিল, চুক্তি হলে হ্যানয়ের ওপর শুল্ক সর্বোচ্চ ২০% হবে, আর চুক্তি না হলে তা হবে ৩৫%।",
    "Under India's interim agreement, eligible Indian goods would face a 17% US tariff, and roughly $16 billion of exports across more than 1,850 product categories would be spared the additional duties.":
        "ভারতের অন্তর্বর্তী চুক্তির আওতায় যোগ্য ভারতীয় পণ্যের ওপর ১৭% মার্কিন শুল্ক বসবে, আর ১,৮৫০টির বেশি পণ্য ক্যাটাগরিতে প্রায় ১৬ বিলিয়ন ডলারের রপ্তানি অতিরিক্ত শুল্ক থেকে রেহাই পাবে।",
    "The European Union and India signed a free trade agreement on Wednesday to liberalise a market of nearly 2 billion people and reduce each partner's dependence on China and a less reliable United States.":
        "প্রায় ২ বিলিয়ন মানুষের বাজার উন্মুক্ত করতে এবং চীন ও কম নির্ভরযোগ্য যুক্তরাষ্ট্রের ওপর পরস্পরের নির্ভরতা কমাতে বুধবার মুক্ত বাণিজ্য চুক্তি সই করেছে ইউরোপীয় ইউনিয়ন ও ভারত।",
    "The European Commission, which oversees EU trade policy, said it expected \u2060EU exports to India to increase by 54% by 2037.":
        "ইইউর বাণিজ্য নীতি দেখভাল করা ইউরোপীয় কমিশন বলেছে, ২০৩৭ সালের মধ্যে ভারতে ইইউর রপ্তানি ৫৪% বাড়বে বলে তারা আশা করছে।",
    # 2026-12-17 a009: BN summary dropped the EN summary's
    # 29 / 24 / 2029 (LDC graduation preparatory period extended
    # by the UN General Assembly; context from the preceding
    # body sentence).
    "On October 29, the General Assembly extended its preparatory period by three years, moving the date to November 24, 2029.":
        "২৯ অক্টোবর জাতিসংঘের সাধারণ পরিষদ বাংলাদেশের প্রস্তুতিমূলক সময় তিন বছর বাড়িয়ে উত্তরণের তারিখ ২৪ নভেম্বর ২০২৯-এ নিয়ে গেছে।",
    # 2026-12-17 editorial slot (Dhaka Tribune op-ed): BN
    # headline fell through to the generic 'মতামত'.
    "Merely tolerance is not harmony":
        "শুধু সহনশীলতাই সম্প্রীতি নয়",
    # 2026-12-16 (daily run): lead story headline uncovered by the
    # lexicon -- convert failed closed; hand translation verified
    # against the story's lead fact (Tk60,000 crore reallocated from
    # the ADP to finance subsidies).
    "Tk60,000cr to be shifted from ADP to subsidies":
        "এডিপি থেকে ভর্তুকিতে সরানো হবে ৬০,০০০ কোটি টাকা",
    "Bangladesh hopes to sign new Ganges Water Sharing Treaty with India: Anee":
        "ভারতের সঙ্গে নতুন গঙ্গা পানিবণ্টন চুক্তি সই হবে বলে আশা বাংলাদেশের: এ্যানী",
    "US, India Sign Trade Deal on G20 Summit Sidelines":
        "জি-২০ সম্মেলনের ফাঁকে বাণিজ্য চুক্তি সই করল যুক্তরাষ্ট্র ও ভারত",
    "Nigeria Records Over 15,000 Conflict Deaths, Only Ukraine More":
        "সংঘাতে নাইজেরিয়ায় ১৫,০০০-এর বেশি মানুষ মারা গেছেন, এগিয়ে শুধু ইউক্রেন",
    "PM to launch free textbook distribution on 24 Dec, disbursement of teachers' dues on 26 Dec: Milon":
        "২৪ ডিসেম্বর বিনামূল্যে পাঠ্যবই বিতরণ ও ২৬ ডিসেম্বর শিক্ষকদের বকেয়া পরিশোধ কার্যক্রমের উদ্বোধন করবেন প্রধানমন্ত্রী: মিলন",
    "Vietnam unveils $26b in aviation deals ahead of US trade pact":
        "যুক্তরাষ্ট্রের সঙ্গে বাণিজ্য চুক্তির আগে ২৬ বিলিয়ন ডলারের বিমান খাতের চুক্তি ঘোষণা করেছে ভিয়েতনাম",
    "HC orders authorities to produce missing Miraj Sheikh or submit report by 14 January":
        "নিখোঁজ মিরাজ শেখকে হাজির করতে বা ১৪ জানুয়ারির মধ্যে প্রতিবেদন দিতে কর্তৃপক্ষকে নির্দেশ দিয়েছে হাইকোর্ট",
    "More than just a game? Ukrainian brings defence of Kyiv's skies to computer screens":
        "শুধু খেলা নয়? কিয়েভের আকাশ প্রতিরক্ষাকে কম্পিউটারের পর্দায় আনলেন ইউক্রেনীয় যুবক",
    "Venezuela's acting president pardons over 1,000 people amid pressure to free political detainees":
        "রাজনৈতিক বন্দিদের মুক্তির চাপের মধ্যে ১,০০০-এর বেশি মানুষকে ক্ষমা করলেন ভেনেজুয়েলার ভারপ্রাপ্ত প্রেসিডেন্ট",
    "Rajuk director fined Tk5,000 for failure to provide info under RTI Act":
        "তথ্য অধিকার আইনে তথ্য না দেওয়ায় রাজউক পরিচালককে ৫,০০০ টাকা জরিমানা করা হয়েছে",
    "Anisul Huq, Salman F Rahman indicted in forex act case":
        "বৈদেশিক মুদ্রা আইনের মামলায় আনিসুল হক ও সালমান এফ রহমানের বিরুদ্ধে অভিযোগ গঠন করেছেন আদালত",
    "Averroes Lalmatia sports competition draws around 2,500 students":
        "অ্যাভেরোস লালমাটিয়ার ক্রীড়া প্রতিযোগিতায় অংশ নিয়েছে প্রায় ২,৫০০ শিক্ষার্থী",
    # 2026-12-16 lead-quote clauses so BN summaries carry the same
    # numbers as EN (convert self-check 'BN summary numbers').
    "Water Resources Minister Shahiduddin Chowdhury Anee today (14 December) expressed optimism that India would sign a new Ganges Water Sharing Treaty with Bangladesh through friendly negotiations, respecting the country's interests and rights.":
        "পানিসম্পদমন্ত্রী শহীদউদ্দিন চৌধুরী এ্যানী আজ (১৪ ডিসেম্বর) আশা প্রকাশ করেছেন, বাংলাদেশের স্বার্থ ও অধিকারকে সম্মান জানিয়ে বন্ধুত্বপূর্ণ আলোচনার মাধ্যমে ভারত বাংলাদেশের সঙ্গে নতুন গঙ্গা পানিবণ্টন চুক্তি সই করবে।",
    "Nigeria recorded more than 15,400 conflict-related deaths in the 12 months through November, the global conflict monitor Armed Conflict Location and Event Data (ACLED) said on Monday.":
        "বৈশ্বিক সংঘাত পর্যবেক্ষক আর্মড কনফ্লিক্ট লোকেশন অ্যান্ড ইভেন্ট ডেটা (এসিএলইডি) সোমবার জানিয়েছে, নভেম্বর পর্যন্ত ১২ মাসে নাইজেরিয়ায় সংঘাত-সম্পর্কিত মৃত্যু হয়েছে ১৫,৪০০-এর বেশি।",
    "A Dhaka court today (14 December) framed charges against former law minister Anisul Huq and Salman F Rahman, former adviser to ousted prime minister Sheikh Hasina, in a case filed under the Foreign Exchange Regulation Act, formally initiating their trial.":
        "ঢাকার একটি আদালত আজ (১৪ ডিসেম্বর) বৈদেশিক মুদ্রা নিয়ন্ত্রণ আইনে করা মামলায় সাবেক আইনমন্ত্রী আনিসুল হক ও সাবেক প্রধানমন্ত্রী শেখ হাসিনার সাবেক উপদেষ্টা সালমান এফ রহমানের বিরুদ্ধে অভিযোগ গঠন করেছেন, যার মাধ্যমে আনুষ্ঠানিকভাবে তাঁদের বিচার শুরু হয়েছে।",
    # 2026-12-10 (Phase A, Dec 1-3): hand-verified Bengali headlines
    # for stories whose composed BN headline was truncated or wrong
    # (HIV lead-fact mix-up, 'working days' dropped, El Nino
    # multiplier lost, ADB subject dropped, import-sources headline
    # mistranslated as a rise).
    "Ctg records 108 new HIV cases in a year":
        "চট্টগ্রামে এক বছরে নতুন ১০৮টি এইচআইভি শনাক্ত",
    "National University publishes honours first-year results in record 43 working days":
        "জাতীয় বিশ্ববিদ্যালয় রেকর্ড ৪৩ কার্যদিবসে অনার্স প্রথম বর্ষের ফল প্রকাশ করেছে",
    "Climate change makes record-breaking El Nino 6 times more likely: study":
        "জলবায়ু পরিবর্তন রেকর্ড-ভাঙা এল নিনো ৬ গুণ বেশি সম্ভাব্য করেছে: গবেষণা",
    "ADB approves $350 million financing package to modernise education":
        "শিক্ষা আধুনিকায়নে ৩৫০ মিলিয়ন ডলারের অর্থায়ন প্যাকেজ অনুমোদন করল এডিবি",
    "Bangladesh's biggest merchandise import sources in FY26":
        "২০২৫-২৬ অর্থবছরে বাংলাদেশের সবচেয়ে বড় পণ্য আমদানির উৎস",
    # 2026-12-10 (Phase A, Dec 1 CA12): the whole stay sentence — the
    # BN level frame ('আজ আসন ২% হয়েছে।') said nothing about the
    # court staying the provision, and the EN summary now carries
    # '30 November', which the BN summary must preserve.
    "The High Court today (30 November) stayed a provision reserving 2% of seats in government secondary school admissions for the children of officials and employees of the Ministry of Education and its subordinate offices and agencies":
        "হাইকোর্ট আজ (৩০ নভেম্বর) শিক্ষা মন্ত্রণালয় ও এর অধীন দপ্তরগুলোর কর্মকর্তা-কর্মচারীদের সন্তানদের জন্য সরকারি মাধ্যমিক বিদ্যালয়ে ভর্তিতে সংরক্ষিত ২% আসনের বিধান স্থগিত করেছে",
    # 2026-12-10 (Phase A, Dec 2 CA12): the HDI story's BN summary
    # was four bare level frames ('আজ এইচডিআই স্কোর ০.৬৮১ হয়েছে।',
    # '১৯৩টি দেশ রয়েছে।', ...) that lost 2026 / 0.003 / 0.678 /
    # 2024 — the convert numbers check failed on them.
    "The Human Development Report 2026, titled Thriving Together: Advancing Human Development on a Shared Path for People and Nature, released today (1 December), puts Bangladesh's HDI score at 0.681, up 0.003 points from 0.678 in 2024":
        "আজ (১ ডিসেম্বর) প্রকাশিত ‘থ্রাইভিং টুগেদার’ শীর্ষক মানব উন্নয়ন প্রতিবেদন ২০২৬ অনুযায়ী বাংলাদেশের এইচডিআই স্কোর ০.৬৮১, ২০২৪ সালের ০.৬৭৮ থেকে ০.০০৩ পয়েন্ট বেশি",
    "Bangladesh and India had recorded identical HDI scores of 0.651 in 2019, after Bangladesh had trailed its neighbour since 1990":
        "২০১৯ সালে বাংলাদেশ ও ভারতের এইচডিআই স্কোর একই ছিল—০.৬৫১; এর আগে ১৯৯০ সাল থেকে বাংলাদেশ প্রতিবেশী ভারতের পেছনে ছিল",
    "India overtook Bangladesh again in 2022, recording 0.676 against Bangladesh's 0.674":
        "২০২২ সালে ভারত আবার বাংলাদেশকে ছাড়িয়ে যায়—ভারতের স্কোর ০.৬৭৬, বাংলাদেশের ০.৬৭৪",
    "Bangladesh's Human Development Index (HDI) score improved in 2025, but the country slipped one place to 134th among 193 countries and territories, remaining in the medium human development category, according to the latest United Nations Development Programme (UNDP) report":
        "২০২৫ সালে বাংলাদেশের মানব উন্নয়ন সূচকের (এইচডিআই) স্কোর বেড়েছে, তবে ১৯৩টি দেশ ও অঞ্চলের মধ্যে এক ধাপ পিছিয়ে ১৩৪তম হয়েছে দেশটি; জাতিসংঘ উন্নয়ন কর্মসূচির (ইউএনডিপি) সর্বশেষ প্রতিবেদন অনুযায়ী বাংলাদেশ এখনো মাঝারি মানব উন্নয়ন শ্রেণিতে রয়েছে",
    # 2026-12-10 (Phase A, Dec 1 editorial CA15): the whole headline
    # is one clause (':' is not a split point), and the word-level
    # path cannot translate 'fiscal strain' / 'austerity'.
    "Rising fiscal strain: Time for austerity":
        "বাড়তে থাকা রাজস্ব চাপ: কঠোরতার সময়",
    "Living costs to stay high in Bangladesh as ADB projects 9.5% inflation in FY27":
        "এডিবির পূর্বাভাসে ২০২৭ অর্থবছরে মূল্যস্ফীতি ৯.৫%, জীবনযাত্রার ব্যয় বেশি থাকবে",
    "President Fakhrul to inaugurate Dhaka airport 3rd terminal on 16 Dec":
        "ঢাকা বিমানবন্দরের তৃতীয় টার্মিনাল ১৬ ডিসেম্বর উদ্বোধন করবেন প্রেসিডেন্ট ফখরুল",
    "Ganges water-sharing treaty expires in 3 days, renewal uncertain":
        "গঙ্গা পানি বণ্টন চুক্তির মেয়াদ ১২ ডিসেম্বর শেষ হচ্ছে, নবায়ন অনিশ্চিত",
    "Govt okays procurement of 105,000 tonnes of fertiliser, 8,000 tonnes of sugar":
        "১,০৫,০০০ টন সার ও ৮,০০০ টন চিনি কেনার অনুমোদন দিল সরকার",
    "Import LC payments jump 41% in November on costly fuel":
        "জ্বালানির বাড়তি দামে নভেম্বরে আমদানি এলসি পরিশোধ ৪১% বেড়েছে",
    "Record November temps hit one billion people: AFP analysis of Copernicus data":
        "নভেম্বরের রেকর্ড তাপমাত্রায় ক্ষতিগ্রস্ত এক বিলিয়ন মানুষ",
    "The India-Bangladesh Ganga dispute is not about water – it has always been about politics":
        "ভারত-বাংলাদেশ গঙ্গা বিরোধ পানি নিয়ে নয়, সবসময়ই রাজনীতি নিয়ে",
    "Government receives 21 youth-led recommendations for low-carbon future":
        "নিম্ন-কার্বন ভবিষ্যতের জন্য তরুণদের ২১ সুপারিশ পেল সরকার",
    "Germany's AfD takes control of regional government for first time since Second World War":
        "দ্বিতীয় বিশ্বযুদ্ধের পর প্রথমবারের মতো আঞ্চলিক সরকারের নিয়ন্ত্রণ নিল জার্মানির এএফডি",
    "Structural issues holding back private-sector credit growth":
        "বেসরকারি খাতে ঋণ প্রবৃদ্ধি আটকে থাকার কাঠামোগত সমস্যা",
    "Private-sector credit growth, according to a report based on the latest Bangladesh Bank (BB) data, edged up to 4.48 per cent in October from 4.09 per cent in November last on a year-on-year basis.":
        "বাংলাদেশ ব্যাংকের সর্বশেষ তথ্যের ভিত্তিতে এক প্রতিবেদন অনুযায়ী, বেসরকারি খাতে ঋণ প্রবৃদ্ধি অক্টোবরে ৪.৪৮ শতাংশে উঠেছে, গত বছরের নভেম্বরে ছিল ৪.০৯ শতাংশ।",
    "Its resolution in 1996 was aided by a convergence of political interests in Delhi, Dhaka and Kolkata.":
        "১৯৯৬ সালে দিল্লি, ঢাকা ও কলকাতায় রাজনৈতিক স্বার্থের সমন্বয়ে এর সমাধান হয়েছিল।",
    "On December 12, the 30-year Ganges Water Sharing Treaty between India and Bangladesh comes to an end.":
        "১২ ডিসেম্বর ভারত ও বাংলাদেশের মধ্যে ৩০ বছরের গঙ্গা পানি বণ্টন চুক্তির মেয়াদ শেষ হচ্ছে।",
    "Coetze breaks 48s barrier in 100m backstroke record": "১০০ মিটার ব্যাকস্ট্রোকে ৪৮ সেকেন্ডের বাধা ভেঙে বিশ্বরেকর্ড গড়লেন কোয়েটজে",
    "Consultant appointed 2 years after Tk8,556cr Chattogram-Cox\u2019s Bazar highway dev project approval": "৮,৫৫৬ কোটি টাকার চট্টগ্রাম-কক্সবাজার মহাসড়ক প্রকল্পে ২ বছর পর পরামর্শক নিয়োগ দেওয়া হয়েছে",
    "Consultant appointed 2 years after Tk8,556cr Ctg-Cox\u2019s Bazar Highway dev project approval": "৮,৫৫৬ কোটি টাকার চট্টগ্রাম-কক্সবাজার মহাসড়ক প্রকল্পে ২ বছর পর পরামর্শক নিয়োগ দেওয়া হয়েছে",
    "Former FE editor Shah Husain Imam laid to rest": "সাবেক এফই সম্পাদক শাহ হোসেন ইমামকে আজিমপুরে দাফন করা হয়েছে",
    "SUB holds annual research exposition with 84 presentations": "বার্ষিক গবেষণা প্রদর্শনী করল স্টেট ইউনিভার্সিটি, ৮৪ উপস্থাপনা",
    "YDSB calls for inclusion of local communities in CHT climate adaptation plans": "সিএইচটির জলবায়ু অভিযোজন পরিকল্পনায় স্থানীয় সম্প্রদায়কে অন্তর্ভুক্ত করার দাবি জানাল ওয়াইডিএসবি",
    "Postal voting registration for Kishoreganj-3 by-polls open till 14 December": "কিশোরগঞ্জ-৩ উপনির্বাচনে ডাক ভোটের নিবন্ধন ১৪ ডিসেম্বর পর্যন্ত চলবে",
    "The 2025 laureate, Venezuelan opposition leader Maria Corina Machado, gave her Nobel Peace Prize gold medal to Trump in January this year as she sought US support for her efforts in Venezuela.": "২০২৫ সালের বিজয়ী, ভেনেজুয়েলার বিরোধীদলীয় নেতা মারিয়া কোরিনা মাচাদো, ভেনেজুয়েলায় তাঁর প্রচেষ্টার জন্য যুক্তরাষ্ট্রের সমর্থন চেয়ে চলতি বছরের জানুয়ারিতে ট্রাম্পকে তাঁর নোবেল শান্তি পুরস্কারের স্বর্ণপদক দিয়েছিলেন।",
    "BIDS projects 4.4% GDP growth in FY27, above IMF, WB, ADB forecasts but below govt target": "২০২৭ অর্থবছরে প্রবৃদ্ধি ৪.৪% হতে পারে: বিআইডিএস",
    "Bangladesh Bank sells $144m from reserves to restrain rising dollar rate": "ডলারের দর ঠেকাতে রিজার্ভ থেকে ১৪৪ মিলিয়ন ডলার বিক্রি করেছে বাংলাদেশ ব্যাংক",
    "'The Odyssey' breaks Critics Choice Awards record with 19 nominations": "১৯ মনোনয়ন পেয়ে ক্রিটিকস চয়েস অ্যাওয়ার্ডসের রেকর্ড ভেঙেছে 'দ্য ওডিসি'",
    "Marchand smashes 400m medley world record, Douglass breaks 50m freestyle record twice": "৪০০ মিটার মেডলিতে বিশ্বরেকর্ড ভেঙেছেন মার্শাঁ, ৫০ মিটার ফ্রিস্টাইলে দুবার রেকর্ড ভেঙেছেন ডগলাস",
    "Global buyers offer 5-point plan to boost exports": "রপ্তানি বাড়াতে ৫ দফা পরিকল্পনা দিয়েছেন বৈশ্বিক ক্রেতারা",
    "Top 10 industrial groups account for 12pc of exports": "রপ্তানির ১২ শতাংশ শীর্ষ ১০ শিল্পগোষ্ঠীর",
    "Govt hopeful of achieving targeted 6.5pc GDP growth": "৬.৫ শতাংশ প্রবৃদ্ধির লক্ষ্য অর্জনে আশাবাদী সরকার",
    "Ctg Port's New Mooring terminal sets new record with 5,963 TEUs handled in 24hrs": "২৪ ঘণ্টায় ৫,৯৬৩ টিইইউ পরিচালনা করে নতুন রেকর্ড গড়েছে চট্টগ্রাম বন্দরের নিউ মুরিং টার্মিনাল",
    "If Brent crude rises to $112 per barrel from $92, growth could weaken slightly and inflationary pressure persists for another year": "ব্রেন্ট ক্রুড ব্যারেলপ্রতি ৯২ ডলার থেকে ১১২ ডলারে উঠলে প্রবৃদ্ধি কিছুটা কমতে পারে এবং মূল্যস্ফীতির চাপ আরও এক বছর ধরে থাকতে পারে।",
    "If Brent crude rises to $112 per barrel from $92, growth could weaken slightly and inflationary pressure persists for another year.": "ব্রেন্ট ক্রুড ব্যারেলপ্রতি ৯২ ডলার থেকে ১১২ ডলারে উঠলে প্রবৃদ্ধি কিছুটা কমতে পারে এবং মূল্যস্ফীতির চাপ আরও এক বছর ধরে থাকতে পারে।",
    "BNP picks Sumon for Kishoreganj-3 by-election":
        "কিশোরগঞ্জ-৩ উপনির্বাচনে সুমনকে মনোনয়ন দিয়েছে বিএনপি",
    "BNP picks Saiful Islam for Kishoreganj-3 by-polls":
        "কিশোরগঞ্জ-৩ উপনির্বাচনে সাইফুল ইসলামকে মনোনয়ন দিয়েছে বিএনপি",
    "PM to visit Bogura, Gaibandha today":
        "প্রধানমন্ত্রী আজ বগুড়া ও গাইবান্ধা সফর করবেন",
    "PM leaves for Bogura, Gaibandha on daylong visit":
        "একদিনের সফরে বগুড়া ও গাইবান্ধার উদ্দেশে রওনা হয়েছেন প্রধানমন্ত্রী",
    "Gagan Narang takes charge as India\u2019s Olympic chief":
        "ভারতের অলিম্পিক প্রধান হিসেবে দায়িত্ব নিয়েছেন গগন নারাং",
    "Cuet deadlock deepens as teachers, staff launch indefinite work stoppage over VC appointment":
        "উপাচার্য নিয়োগ নিয়ে শিক্ষক ও কর্মচারীদের অনির্দিষ্টকালের কর্মবিরতিতে চুয়েটের অচলাবস্থা আরও গভীর হয়েছে",
    "Cuet students agree to talks with UGC but refuse to call off protest":
        "ইউজিসির সঙ্গে আলোচনায় রাজি হয়েছে চুয়েটের শিক্ষার্থীরা, তবে আন্দোলন প্রত্যাহার করতে অস্বীকৃতি জানিয়েছে",
    "teachers' association skips meeting":
        "শিক্ষক সমিতি বৈঠকে যায়নি",
    "Ex-BRU VC Kalimullah secures bail in July Uprising case":
        "জুলাই অভ্যুত্থান মামলায় জামিন পেয়েছেন বেগম রোকেয়া বিশ্ববিদ্যালয়ের সাবেক উপাচার্য কালিমুল্লাহ",
    "MRA, AFI call for gender-inclusive microfinance products to empower women":
        "নারীদের ক্ষমতায়নে লিঙ্গ-সংবেদনশীল ক্ষুদ্রঋণ পণ্য চালুর আহ্বান জানিয়েছে এমআরএ ও এএফআই",
    "Ganges Water Sharing Treaty: What happens to Bangladesh and India if they fail to renew the deal?":
        "গঙ্গা পানি বণ্টন চুক্তি: নবায়ন না হলে বাংলাদেশ ও ভারতের কী হবে?",
    "Ganges Treaty: What happens to Bangladesh and India if they fail to renew the deal?":
        "গঙ্গা পানি বণ্টন চুক্তি: নবায়ন না হলে বাংলাদেশ ও ভারতের কী হবে?",
    "Zelenskyy urges US to put more pressure on Russia amid aid uncertainty":
        "সহায়তা নিয়ে অনিশ্চয়তার মধ্যে রাশিয়ার ওপর চাপ বাড়াতে যুক্তরাষ্ট্রের প্রতি আহ্বান জানিয়েছেন জেলেনস্কি",
    # No-quantity stories: the EN summary is a verbatim quote, so
    # the BN summary must be the same quote translated as a whole
    # clause — never word-substituted. Both verified against the
    # article bodies (CA09 Cuet, CA10 Ganges, Edition 33).
    "The Cuet Teachers' Association, Officers' Association and Staff Association announced the programme in a joint statement today (7 December), saying appointing a VC from among the university's senior teachers was essential to restoring administrative stability and normal academic activities.":
        "চুয়েট শিক্ষক সমিতি, কর্মকর্তা সমিতি ও কর্মচারী সমিতি আজ (৭ ডিসেম্বর) যৌথ বিবৃতিতে কর্মসূচি ঘোষণা করেছে; বিশ্ববিদ্যালয়ের জ্যেষ্ঠ শিক্ষকদের মধ্য থেকে উপাচার্য নিয়োগ প্রশাসনিক স্থিতিশীলতা ও স্বাভাবিক শিক্ষা কার্যক্রম ফেরাতে অপরিহার্য বলে তারা জানিয়েছে।",
    "With the 30-year water-sharing agreement set to expire on 12 December, Bangladesh faces uncertainty over dry-season water security, agricultural production, and the Sundarbans.":
        "৩০ বছরের পানি বণ্টন চুক্তির মেয়াদ ১২ ডিসেম্বর শেষ হচ্ছে; নবায়ন না হলে বাংলাদেশ শুষ্ক মৌসুমের পানি নিরাপত্তা, কৃষি উৎপাদন ও সুন্দরবন নিয়ে অনিশ্চয়তায় পড়বে।",
    "Bangladesh records 2nd mpox case as another Saudi returnee tests positive":
        "সৌদি ফেরত আরেক ব্যক্তির এমপক্স শনাক্ত হয়েছে, বাংলাদেশে ২য় রোগী পাওয়া গেছে",
    "Bangladesh has detected its second monkeypox (mpox) case in a man who returned from Saudi Arabia's Jeddah on 6 December, with the infection unrelated to the country's first reported case.":
        "সৌদি আরবের জেদ্দা থেকে ৬ ডিসেম্বর ফেরা এক ব্যক্তির শরীরে বাংলাদেশে দ্বিতীয় এমপক্স রোগী শনাক্ত হয়েছে; প্রথম রোগীর সঙ্গে এর কোনো সম্পর্ক নেই।",
    "Bangladesh slips to 134th on UN Human Development Index":
        "জাতিসংঘের মানব উন্নয়ন সূচকে বাংলাদেশ ১৩৪তম স্থানে নেমেছে",
    "Expertise, coordination vital for trade, tariff management: Commerce secretary":
        "বাণিজ্য ও শুল্ক ব্যবস্থাপনায় দক্ষতা ও সমন্বয় জরুরি: বাণিজ্যসচিব",
    "Rooppur gets final uranium shipment, secures 2 years' fuel for both units":
        "রূপপুরে চূড়ান্ত ইউরেনিয়াম চালান পৌঁছেছে, দুই ইউনিটের দুই বছরের জ্বালানি নিশ্চিত হয়েছে",
    "The 30-year Ganges Water Sharing Treaty (GWT) is set to expire on December 12 this year.":
        "৩০ বছরের গঙ্গা পানিবণ্টন চুক্তির (জিডব্লিউটি) মেয়াদ এ বছর ১২ ডিসেম্বর শেষ হচ্ছে।",
    "Bangladesh should rethink its approach to sharing river water with India":
        "ভারতের সঙ্গে নদীর পানি ভাগাভাগির পদ্ধতি নতুন করে ভাবা উচিত বাংলাদেশের",
    # 2026-12-10 (Phase A, Dec 3 CA15 editorial, Dhaka Tribune):
    # the slot has no saved body, only a truncated source summary —
    # the BN headline and both lead clauses come from these entries.
    "Putting Bangladesh trade interests first":
        "বাংলাদেশের বাণিজ্য স্বার্থ সবার আগে",
    "It is safe to say that the present trade scenario with the US is less than ideal for Bangladesh.":
        "এটা নিরাপদে বলা যায়, যুক্তরাষ্ট্রের সঙ্গে বর্তমান বাণিজ্য পরিস্থিতি বাংলাদেশের জন্য আদর্শের চেয়ে কম।",
    "Despite surging imports from the United States by over 32% in the last fiscal year":
        "গত অর্থবছরে যুক্তরাষ্ট্র থেকে আমদানি ৩২% এর বেশি বেড়েছে।",
    # 2026-12-10 (Phase A, Dec 3 CA09): the BN headline was the
    # bare Latin 'Nasdaq' — neither 'nasdaq' nor 'futures' had a
    # lexicon entry, so the headline translation returned ''.
    "Nasdaq futures fall as AI rebound loses steam":
        "এআই প্রত্যাবর্তন গতি হারানোয় নাসড্যাক ফিউচার্স কমেছে",
    "BBA plans independent survey after expressway toll-count allegations":
        "এক্সপ্রেসওয়ে টোল গণনায় অভিযোগের পর স্বতন্ত্র জরিপের পরিকল্পনা করছে বাংলাদেশ সেতু কর্তৃপক্ষ",
    "What is Russia's Sarov nuclear weapons research centre, where five staff were killed?":
        "রাশিয়ার সারভ পারমাণবিক অস্ত্র গবেষণা কেন্দ্র কী, যেখানে পাঁচ কর্মী নিহত হয়েছেন?",
    "Trump links Nobel chair's ouster to his prize snub":
        "নোবেল পুরস্কার না পাওয়ার সঙ্গে নোবেল চেয়ারের অপসারণকে যুক্ত করলেন ট্রাম্প",
    "Trump says Nobel chair's ouster shows Peace Prize 'politically controlled'":
        "নোবেল চেয়ারের অপসারণ প্রমাণ করে শান্তি পুরস্কার রাজনৈতিকভাবে নিয়ন্ত্রিত, বললেন ট্রাম্প",
    "COP31: Global deadlock, Bangladesh's growing climate diplomacy and the road ahead":
        "কপ৩১: বৈশ্বিক অচলাবস্থা, বাংলাদেশের জলবায়ু কূটনীতি ও সামনের পথ",
    "SUST struggles to build industry links even after 3 decades":
        "তিন দশক পরও শিল্পের সঙ্গে সম্পর্ক গড়তে হিমশিম খাচ্ছে শাবিপ্রবি",
    "He left his official residence for Tejgaon Airport at 8:30 am and boarded a Bangladesh Air Force aircraft for Bogura at 9:02 am.":
        "তিনি সকাল ৮:৩০ মিনিটে সরকারি বাসভবন থেকে তেজগাঁও বিমানবন্দরের উদ্দেশে রওনা হন এবং সকাল ৯:০২ মিনিটে বগুড়ার উদ্দেশে বাংলাদেশ বিমান বাহিনীর একটি বিমানে ওঠেন।",
    "He left his official residence for Tejgaon Airport at 8:30 am and boarded a Bangladesh Air Force aircraft for Bogura at 9:02 am, Additional Press Secretary Atikur Rahman Rumon said.":
        "তিনি সকাল ৮:৩০ মিনিটে সরকারি বাসভবন থেকে তেজগাঁও বিমানবন্দরের উদ্দেশে রওনা হন এবং সকাল ৯:০২ মিনিটে বগুড়ার উদ্দেশে বাংলাদেশ বিমান বাহিনীর একটি বিমানে ওঠেন বলে জানান অতিরিক্ত প্রেস সচিব আতিকুর রহমান রুমন।",
    "Keeping the momentum in Mongla":
        "মোংলার গতি ধরে রাখা",
    "NRB Bank disburses Tk1.02 crore in agricultural loans to 35 farmers in Rajshahi":
        "রাজশাহীতে ৩৫ কৃষককে ১.০২ কোটি টাকা কৃষিঋণ বিতরণ করেছে এনআরবি ব্যাংক",
    "The students said they will decide on their next course of action based on the outcome of the talks, while the Cuet Teachers' Association skipped a scheduled meeting with the UGC committee this morning (6 December).":
        "ছাত্ররা জানিয়েছে, আলোচনার ফলাফলের ভিত্তিতে তারা পরবর্তী পদক্ষেপ নির্ধারণ করবে; এদিকে চুয়েট শিক্ষক সমিতি আজ (৬ ডিসেম্বর) সকালে ইউজিসি কমিটির সঙ্গে নির্ধারিত বৈঠকে যায়নি।",
    "Moody's slaps 'Very Weak+' macro rating on Bangladesh as economic woes weigh on banks":
        "বাংলাদেশের সামষ্টিক অর্থনৈতিক প্রোফাইল 'খুবই দুর্বল+': মুডি'স",
    "Chamber Justice Md Rezaul Haque passed a \"no order\" on a state petition seeking a stay on the bail order today (7 December).":
        "চেম্বার বিচারপতি মো. রেজাউল হক আজ (৭ ডিসেম্বর) জামিনের আদেশের ওপর স্থগিতাদেশ চেয়ে রাষ্ট্রপক্ষের আবেদনে 'কোনো আদেশ নয়' বলে আদেশ দিয়েছেন।",
    "Consensual sex followed by failure to marry is not a crime: High Court":
        "সম্মতিতে যৌন সম্পর্কের পর বিয়ে না হলে তা অপরাধ নয়: হাইকোর্ট",
    "Bangladesh Bank to work selecting 640 youth entrepreneurs to offer up to Tk 10 lakh collateral-free loans":
        "৬৪০ তরুণ উদ্যোক্তাকে ১০ লাখ টাকা পর্যন্ত জামানতবিহীন ঋণ দিতে কাজ করছে বাংলাদেশ ব্যাংক",
    "He was also India's chef de mission at the 2024 Paris Olympics.":
        "তিনি ২০২৪ সালের প্যারিস অলিম্পিকে ভারতের শেফ দ্য মিশনও ছিলেন।",
    "We are pleasantly surprised by the numbers mentioned by the Mongla Port Authority with regard to its revenue, net profit, and cargo handling for FY 26.":
        "মোংলা বন্দর কর্তৃপক্ষের রাজস্ব, নিট মুনাফা ও পণ্য পরিচালনার ২০২৫-২৬ অর্থবছরের সংখ্যায় আমরা আনন্দিতভাবে অবাক হয়েছি।",
    "Formerly known as Arzamas-16, the secretive facility developed the Soviet Union's first atomic bomb and remains one of Russia's two principal nuclear weapons laboratories.":
        "আগে আরজামাস-১৬ নামে পরিচিত এই গোপন কেন্দ্রটি সোভিয়েত ইউনিয়নের প্রথম পারমাণবিক বোমা তৈরি করেছিল এবং এখনও রাশিয়ার দুটি প্রধান পারমাণবিক অস্ত্র গবেষণাগারের একটি।",
    "The Norwegian parliament's decision to deny the leader of the Nobel Peace Prize committee a new term proves that the award is politically controlled, and not independently decided, US President Donald Trump said today (3 December).":
        "নরওয়ের সংসদ নোবেল শান্তি পুরস্কার কমিটির প্রধানের নতুন মেয়াদ না দেওয়ার সিদ্ধান্ত প্রমাণ করে পুরস্কারটি রাজনৈতিকভাবে নিয়ন্ত্রিত, স্বাধীনভাবে নির্ধারিত নয়, আজ (৩ ডিসেম্বর) বলেছেন মার্কিন প্রেসিডেন্ট ডোনাল্ড ট্রাম্প।",
    "Govt offices to run 9am-5pm from Tuesday; Cabinet approves speedy trial ordinance amendment":
        "মঙ্গলবার থেকে সরকারি অফিস চলবে সকাল ৯টা থেকে বিকেল ৫টা পর্যন্ত; মন্ত্রিসভা দ্রুত বিচার অধ্যাদেশ সংশোধনের অনুমোদন দিয়েছে",
    "The Cabinet also gave final approval to the draft of the “Speedy Trial Tribunal (Amendment) Ordinance, 2026” to expedite the disposal of cases involving murder, extortion, robbery and dacoity.":
        "মন্ত্রিসভা খুন, চাঁদাবাজি, ডাকাতি ও দস্যুতার মামলা দ্রুত নিষ্পত্তির জন্য দ্রুত বিচার ট্রাইব্যুনাল (সংশোধন) অধ্যাদেশ, ২০২৬-এর খসড়ার চূড়ান্ত অনুমোদন দিয়েছে।",
    "The proposed amendment to the Speedy Trial Tribunal Act, 2002, aims to ensure speedy and effective trials of such offences, as delays in disposing of the cases hamper crime-control efforts and pose risks to public safety.":
        "দ্রুত বিচার ট্রাইব্যুনাল আইন, ২০০২-এর প্রস্তাবিত সংশোধনীর লক্ষ্য এসব অপরাধের দ্রুত ও কার্যকর বিচার নিশ্চিত করা, কারণ মামলা নিষ্পত্তিতে বিলম্ব অপরাধ দমনে বাধা দেয় এবং জননিরাপত্তার জন্য ঝুঁকি তৈরি করে।",
    "The Cabinet also approved a proposal to revise income tax rates for textile manufacturing industries, firms and associations of persons for the 2026-2027 tax year, as well as for several agricultural and farming sectors.":
        "মন্ত্রিসভা ২০২৬-২০২৭ করবর্ষের জন্য বস্ত্র উৎপাদন শিল্প, প্রতিষ্ঠান ও ব্যক্তিসংঘের আয়কর হার সংশোধনের প্রস্তাব অনুমোদন করেছে, পাশাপাশি কয়েকটি কৃষি ও খামার খাতের জন্যও।",
    "According to the decision, the Power Division had requested the Ministry of Environment, Forest and Climate Change on September 8 to allow the use of the forestland in Kabirpur mouza of Savar for the project.":
        "সিদ্ধান্ত অনুযায়ী, বিদ্যুৎ বিভাগ ৮ সেপ্টেম্বর পরিবেশ, বন ও জলবায়ু পরিবর্তন মন্ত্রণালয়কে সাভারের কবিরপুর মৌজায় প্রকল্পের জন্য বনভূমি ব্যবহারের অনুমতি চেয়েছিল।",
    "A report from the Forest Department found that the proposed site is gazetted forestland containing 20 trees of eucalyptus and akashmoni species, with an estimated value of Tk 33,442.":
        "বন বিভাগের এক প্রতিবেদনে দেখা গেছে, প্রস্তাবিত স্থানটি গেজেটভুক্ত বনভূমি, যেখানে ইউক্যালিপটাস ও আকাশমণি প্রজাতির ২০টি গাছ রয়েছে, যার আনুমানিক মূল্য ৩৩,৪৪২ টাকা।",
    "Spain's conservatives win election, expected to rule with far right":
        "স্পেনের নির্বাচনে রক্ষণশীলদের জয়, কট্টর ডানপন্থীদের সঙ্গে সরকার গড়ার সম্ভাবনা",
    "The centre-right People's Party won Spain's election on Sunday and is expected to form a majority coalition with hard-right Vox, bringing the far right into central government for the first time since 20th-century dictator Francisco Franco.":
        "মধ্য-ডানপন্থী পিপলস পার্টি রোববার স্পেনের নির্বাচনে জিতেছে এবং কট্টর ডানপন্থী ভক্সের সঙ্গে সংখ্যাগরিষ্ঠ জোট সরকার গড়বে বলে আশা করা হচ্ছে, যার ফলে বিংশ শতাব্দীর স্বৈরশাসক ফ্রান্সিসকো ফ্রাঙ্কোর পর প্রথমবারের মতো কট্টর ডানপন্থীরা কেন্দ্রীয় সরকারে আসছে।",
    "With 99.7 per cent of votes counted, the People's Party was projected to win 134 seats with Vox winning 52, according to the interior ministry.":
        "স্বরাষ্ট্র মন্ত্রণালয়ের তথ্য অনুযায়ী, ৯৯.৭ শতাংশ ভোট গণনা শেষে পিপলস পার্টি ১৩৪টি আসন এবং ভক্স ৫২টি আসন পাবে বলে পূর্বাভাস দেওয়া হয়েছে।",
    "The ruling Socialists were projected to win 116 seats.":
        "ক্ষমতাসীন সমাজতন্ত্রীরা ১১৬টি আসন পাবে বলে পূর্বাভাস দেওয়া হয়েছে।",
    "No one will be elected without votes, vows EC's Sanaullah":
        "ভোট ছাড়া কেউ নির্বাচিত হবে না, নির্বাচন কমিশনার সানাউল্লাহর প্রতিশ্রুতি",
    "The commission will show no leniency towards electoral malpractice or partisan conduct.":
        "কমিশন নির্বাচনী অনিয়ম বা পক্ষপাতমূলক আচরণের প্রতি কোনো নমনীয়তা দেখাবে না বলে আজ (৩০ নভেম্বর) ঢাকার আগারগাঁওয়ে নির্বাচন কমিশন ভবনে রাজনৈতিক দলগুলোর সঙ্গে বৈঠকে তিনি বলেন।",
    "Election Commissioner Brigadier General (retd) Abul Fazal Md Sanaullah has pledged that no candidate will be allowed to win an election without votes, assuring political parties that the Election Commission (EC) will take all necessary measures to prevent electoral irregularities and bias.":
        "নির্বাচন কমিশনার ব্রিগেডিয়ার জেনারেল (অব.) আবুল ফজল মো. সানাউল্লাহ প্রতিশ্রুতি দিয়েছেন, ভোট ছাড়া কোনো প্রার্থীকে নির্বাচনে জিততে দেওয়া হবে না এবং নির্বাচনী অনিয়ম ও পক্ষপাত রোধে নির্বাচন কমিশন সব প্রয়োজনীয় ব্যবস্থা নেবে বলে রাজনৈতিক দলগুলোকে আশ্বস্ত করেছেন।",
    "Bangladesh signs 5-year trade deal with Pakistan to import rice, onions, potatoes, oil":
        "চাল, পেঁয়াজ, আলু ও তেল আমদানিতে পাকিস্তানের সঙ্গে ৫ বছরের বাণিজ্য চুক্তি করল বাংলাদেশ",
    "A five-year MoU is signed between the TCB and the Trading Corporation of Pakistan at the Bangladesh Secretariat in Dhaka on 29 November 2026 Courtesy of the Ministry of Commerce.":
        "২০২৬ সালের ২৯ নভেম্বর ঢাকার বাংলাদেশ সচিবালয়ে টিসিবি ও পাকিস্তান ট্রেডিং করপোরেশনের মধ্যে পাঁচ বছরের এমওইউ স্বাক্ষরিত হয়।",
    "It has also retained a duty-free quota allowing the annual import of 10,000 tonnes of tea from Bangladesh.":
        "পাকিস্তান বাংলাদেশ থেকে বছরে ১০,০০০ টন চা শুল্কমুক্তভাবে আমদানির কোটা বহাল রেখেছে।",
    "A new avenue for government-to-government (G2G) trade cooperation with Pakistan has opened up, aimed at strengthening the supply of essential commodities, ensuring food security and diversifying sources of imports.":
        "পাকিস্তানের সঙ্গে সরকার-টু-সরকার (জিটুজি) বাণিজ্য সহযোগিতার নতুন পথ খুলেছে, যার লক্ষ্য নিত্যপণ্যের সরবরাহ জোরদার করা, খাদ্য নিরাপত্তা নিশ্চিত করা এবং আমদানির উৎস বৈচিত্র্যময় করা।",
    "To this end, a five-year memorandum of understanding (MoU) has been signed between the Trading Corporation of Bangladesh (TCB) and the Trading Corporation of Pakistan (TCP).":
        "এ লক্ষ্যে বাংলাদেশ ট্রেডিং করপোরেশন (টিসিবি) ও পাকিস্তান ট্রেডিং করপোরেশনের (টিসিপি) মধ্যে পাঁচ বছরের সমঝোতা স্মারক (এমওইউ) স্বাক্ষরিত হয়েছে।",
    "HC issues rule over protection of Shaheed Dhirendranath Datta's ancestral home":
        "শহীদ ধীরেন্দ্রনাথ দত্তের পৈতৃক বাড়ি রক্ষায় রুল জারি করল হাইকোর্ট",
    "The rule was issued today (30 November) following the preliminary hearing of a writ petition filed by his granddaughter, Aroma Datta.":
        "২০২৬ সালের ৩০ নভেম্বর তাঁর নাতনি আরোমা দত্তের করা রিট আবেদনের প্রাথমিক শুনানি শেষে রুল জারি করা হয়।",
    "Meanwhile, on 9 November, the regional office of the Department of Archaeology treated the house as an 'abandoned property' and formed a team to inspect it as an antiquity without the owner's permission.":
        "এদিকে ২০২৬ সালের ৯ নভেম্বর প্রত্নতত্ত্ব অধিদপ্তরের আঞ্চলিক কার্যালয় বাড়িটিকে 'পরিত্যক্ত সম্পত্তি' হিসেবে গণ্য করে মালিকের অনুমতি ছাড়াই পুরাকীর্তি হিসেবে পরিদর্শনের জন্য একটি দল গঠন করে।",
    "Bangladesh hosts 72-member military delegation in Maldives to strengthen defence ties":
        "প্রতিরক্ষা সম্পর্ক জোরদার করতে মালদ্বীপে ৭২ সদস্যের সামরিক প্রতিনিধিদলকে আতিথ্য দিল বাংলাদেশ",
    "The delegation, the largest from Bangladesh to visit the Maldives in the history of bilateral defence relations, is on a study tour from 28 November to 3 December.":
        "দ্বিপাক্ষিক প্রতিরক্ষা সম্পর্কের ইতিহাসে মালদ্বীপ সফরে আসা বাংলাদেশের সবচেয়ে বড় এই প্রতিনিধিদলটি ২৮ নভেম্বর থেকে ৩ ডিসেম্বর পর্যন্ত অধ্যয়ন সফরে রয়েছে।",
    "The Bangladesh High Commission in the Maldives has hosted a reception for a 72-member Bangladeshi defence and military delegation, highlighting military diplomacy as a tool to strengthen bilateral relations and regional security cooperation.":
        "মালদ্বীপে বাংলাদেশ হাইকমিশন ৭২ সদস্যের বাংলাদেশি প্রতিরক্ষা ও সামরিক প্রতিনিধিদলের জন্য একটি সংবর্ধনার আয়োজন করেছে, যেখানে সামরিক কূটনীতিকে দ্বিপাক্ষিক সম্পর্ক ও আঞ্চলিক নিরাপত্তা সহযোগিতা জোরদারের হাতিয়ার হিসেবে তুলে ধরা হয়েছে।",
    "According to a press release issued by the High Commission today (30 November), the visit marks the largest Bangladeshi defence and military delegation to the Maldives in the history of defence relations between the two countries.":
        "হাইকমিশনের আজ (৩০ নভেম্বর) প্রকাশিত এক সংবাদ বিজ্ঞপ্তি অনুযায়ী, দুই দেশের মধ্যে প্রতিরক্ষা সম্পর্কের ইতিহাসে মালদ্বীপে আসা বাংলাদেশের সবচেয়ে বড় প্রতিরক্ষা ও সামরিক প্রতিনিধিদল এই সফরে এসেছে।",
    "Court orders freezing of Tk55cr assets linked to Kazi Zafarullah, family":
        "কাজী জাফরুল্লাহ ও পরিবারের সঙ্গে যুক্ত ৫৫ কোটি টাকার সম্পদ জব্দের নির্দেশ দিল আদালত",
    "Bangladesh targets 5,000MW solar power by March 2027: Energy minister":
        "২০২৭ সালের মার্চের মধ্যে ৫,০০০ মেগাওয়াট সৌরবিদ্যুৎ উৎপাদনের লক্ষ্য বাংলাদেশের: জ্বালানিমন্ত্রী",
    "Record heatwaves trigger unprecedented drop in global river, reservoir levels: Study":
        "রেকর্ড তাপপ্রবাহে বিশ্বজুড়ে নদী ও জলাধারের পানির স্তরে নজিরবিহীন পতন: গবেষণা",
    "Bangladesh secures $62.9mn COP31 climate grants":
        "সিওপি৩১-এ জলবায়ু অনুদান হিসেবে ৬২.৯ মিলিয়ন ডলারের প্রতিশ্রুতি পেল বাংলাদেশ",
    "UCB receives $1bn in remittances in first 11 months of 2026":
        "২০২৬ সালের প্রথম ১১ মাসে ১ বিলিয়ন ডলার রেমিট্যান্স পেয়েছে ইউসিবি",
    "HC stays 2% quota for education ministry employees' children in govt school admissions":
        "সরকারি বিদ্যালয়ে ভর্তিতে শিক্ষা মন্ত্রণালয়ের কর্মচারীদের সন্তানদের জন্য ২% কোটা স্থগিত করল হাইকোর্ট",
    "Mongla Port sets record in cargo handling, profits Tk100.75cr":
        "পণ্য পরিবহনে রেকর্ড গড়ল মোংলা বন্দর, মুনাফা ১০০.৭৫ কোটি টাকা",
    "The 76th founding anniversary and Port Day of Mongla Port were celebrated today (1 December) with various programmes.":
        "মোংলা বন্দরের ৭৬তম প্রতিষ্ঠাবার্ষিকী ও বন্দর দিবস আজ (১ ডিসেম্বর) বিভিন্ন কর্মসূচির মধ্য দিয়ে উদযাপিত হয়েছে।",
    "Established on 1 December 1950, as the then Chalna Port, the port began its journey 76 years ago.":
        "১৯৫০ সালের ১ ডিসেম্বর তৎকালীন চালনা বন্দর হিসেবে প্রতিষ্ঠিত হয়ে ৭৬ বছর আগে যাত্রা শুরু করে বন্দরটি।",
    "Mongla Port sets record in cargo handling, profits Tk100.75cr.":
        "মোংলা বন্দরের নিট মুনাফা ১০০.৭৫ কোটি টাকায় দাঁড়িয়েছে।",
    "Against a target of Taka 347.87 crore, the authority earned Taka 407.06 crore, exceeding the target by Taka 59.19 crore or 17.01%.":
        "৩৪৭.৮৭ কোটি টাকার লক্ষ্যের বিপরীতে কর্তৃপক্ষ ৪০৭.০৬ কোটি টাকা আয় করেছে।",
    "Rooppur power plant: Final shipment arrives; 2 years’ worth of nuclear fuel in stock":
        "রূপপুর বিদ্যুৎকেন্দ্র: চূড়ান্ত চালান পৌঁছেছে; ২ বছরের পারমাণবিক জ্বালানি মজুত আছে",
    "At 3:16 pm on 17 November, electricity was supplied to the grid for the first time.":
        "১৭ নভেম্বর বিকেল ৩টা ১৬ মিনিটে প্রথমবারের মতো গ্রিডে বিদ্যুৎ সরবরাহ করা হয়।",
    "The remaining two shipments carried 48 fuel assemblies.":
        "বাকি দুটি চালানে ৪৮টি জ্বালানি অ্যাসেম্বলি আনা হয়েছে, যা ইউনিট ১-এর প্রথম জ্বালানি পুনর্ভরণে ব্যবহার করা হবে।",
    "Earlier, after the first shipment of nuclear fuel arrived at the project site in October 2023, the Rooppur power plant was recognised as a nuclear installation.":
        "২০২৩ সালের অক্টোবরে প্রথম চালান আসার পর রূপপুর বিদ্যুৎকেন্দ্র পারমাণবিক স্থাপনা হিসেবে স্বীকৃতি পায়।",
    "Alongside the fuel imports, trial electricity supply from Unit 1 to the national grid is also progressing.":
        "জ্বালানি আমদানির পাশাপাশি ইউনিট ১ থেকে জাতীয় গ্রিডে পরীক্ষামূলক বিদ্যুৎ সরবরাহও এগিয়ে চলেছে।",
    "Ganges treaty must be revised to include guarantee clause: Asif Nazrul":
        "গঙ্গা চুক্তি সংশোধন করে গ্যারান্টি ধারা যুক্ত করতে হবে: আসিফ নজরুল",
    "Nazrul made the remarks at a seminar organised by Purbapor at Dhaka University today (1 December).":
        "আজ (১ ডিসেম্বর) ঢাকা বিশ্ববিদ্যালয়ে পূর্বাপর আয়োজিত এক সেমিনারে তিনি এসব কথা বলেন।",
    "Speaking at a seminar at Dhaka University, he proposed joint management of the 54 common rivers, including upstream water storage in Nepal, to address dry-season shortages and protect river ecosystems.":
        "ঢাকা বিশ্ববিদ্যালয়ে এক সেমিনারে বক্তব্য রাখতে গিয়ে তিনি শুষ্ক মৌসুমের ঘাটতি মোকাবিলা ও নদীর বাস্তুতন্ত্র রক্ষায় নেপালে উজানে পানি সংরক্ষণসহ ৫৪টি অভিন্ন নদীর যৌথ ব্যবস্থাপনার প্রস্তাব দেন।",
    "Former interim government law adviser Asif Nazrul has called for revising the Ganges water-sharing treaty to guarantee Bangladesh a minimum flow during dry periods, or negotiating a new agreement covering the entire river basin and all 54 common rivers shared by the two countries.":
        "সাবেক অন্তর্বর্তী সরকারের আইন উপদেষ্টা আসিফ নজরুল শুষ্ক মৌসুমে বাংলাদেশের জন্য ন্যূনতম প্রবাহের নিশ্চয়তা দিতে গঙ্গা পানিবণ্টন চুক্তি সংশোধনের আহ্বান জানিয়েছেন।",
    "Pakistan first protested against water diversion in 1956 and formally lodged a protest in 1961.":
        "তিনি বলেন, পানি প্রত্যাহারের বিরুদ্ধে পাকিস্তান প্রথম ১৯৫৬ সালে প্রতিবাদ করে এবং ১৯৬১ সালে আনুষ্ঠানিকভাবে প্রতিবাদ জানায়।",
    "He said the 1977 treaty, signed under President Ziaur Rahman, included a guarantee clause following international diplomatic efforts and a study by prominent international river and water experts.":
        "তিনি বলেন, রাষ্ট্রপতি জিয়াউর রহমানের সময়ে স্বাক্ষরিত ১৯৭৭ সালের চুক্তিতে গ্যারান্টি ধারা ছিল।",
    "RMG exports see slight decline amid unrest; overall Nov exports rise 3%":
        "অস্থিরতার মধ্যে আরএমজি রপ্তানি সামান্য কমেছে; নভেম্বরে সামগ্রিক রপ্তানি ৩% বেড়েছে",
    "GDP growth overstated by up to 1.13 percentage points annually under AL rule: Titumir":
        "আওয়ামী লীগ আমলে জিডিপি প্রবৃদ্ধি বছরে ১.১৩ শতাংশ পর্যন্ত বেশি দেখানো হয়েছে: তিতুমীর",
    "Remittances edge up 1.8% to $2.94b in November":
        "নভেম্বরে রেমিট্যান্স ১.৮% বেড়ে ২.৯৪ বিলিয়ন ডলার",
    "Indian parliament's lower house approves bill to expand legislatures in win for Modi":
        "আইনসভা সম্প্রসারণের বিল অনুমোদন করল ভারতের সংসদের নিম্নকক্ষ, মোদির জয়",
    "Bangladesh slips one place to 134th on UN Human Development Index":
        "জাতিসংঘের মানব উন্নয়ন সূচকে এক ধাপ পিছিয়ে ১৩৪তম স্থানে বাংলাদেশ",
    # --- Phase A round 4 (2026-12-10): Dec 1-3 clause entries ---
    "According to World Bank estimates, Bangladesh, one of the countries that has contributed least to the rise in carbon emissions driving global warming, suffers annual economic losses of about $15.2 billion from climate impacts.":
        "বিশ্বব্যাংকের হিসাব অনুযায়ী, বৈশ্বিক উষ্ণায়নের জন্য কার্বন নিঃসরণ বৃদ্ধিতে সবচেয়ে কম অবদান রাখা দেশগুলোর একটি হয়েও বাংলাদেশ জলবায়ুজনিত প্রভাবে বছরে প্রায় ১৫.২ বিলিয়ন ডলারের অর্থনৈতিক ক্ষতির মুখে পড়ে।",
    "Bangladesh will also receive a grant of 30 million euros ($32.9 million) from the Global Shield against Climate Risks.":
        "বাংলাদেশ গ্লোবাল শিল্ড অ্যাগেইনস্ট ক্লাইমেট রিস্কস থেকে ৩০ মিলিয়ন ইউরো (৩২.৯ মিলিয়ন ডলার) অনুদানও পাবে।",
    "UCB said receiving $1 billion in remittances reflected the collective efforts of its employees, the contributions of its global remittance partners and the continued trust of Bangladeshi expatriates.":
        "ইউসিবি জানিয়েছে, ১ বিলিয়ন ডলার রেমিট্যান্স পাওয়া তাদের কর্মীদের সম্মিলিত প্রচেষ্টা, বিশ্বজুড়ে রেমিট্যান্স অংশীদারদের অবদান এবং প্রবাসী বাংলাদেশিদের অব্যাহত আস্থার প্রতিফলন।",
    "It also highlighted the role of remittances in supporting foreign exchange inflows, strengthening foreign exchange reserves and maintaining financial ties between expatriate Bangladeshis and their families.":
        "এটি রেমিট্যান্সের ভূমিকাও তুলে ধরেছে — বৈদেশিক মুদ্রা প্রবাহে সহায়তা, বৈদেশিক মুদ্রার রিজার্ভ শক্তিশালী করা এবং প্রবাসী বাংলাদেশি ও তাদের পরিবারের মধ্যে আর্থিক সম্পর্ক বজায় রাখা।",
    "According to the ACC's findings, assets worth Tk12.03 crore were found in accounts held by Kazi Zafarullah at the corporate branch of Community Bank and the Banani branch of Standard Bank.":
        "দুদকের তথ্য অনুযায়ী, কাজী জাফরউল্লাহর নামে কমিউনিটি ব্যাংকের করপোরেট শাখা ও স্ট্যান্ডার্ড ব্যাংকের বনানী শাখায় রাখা হিসাবগুলোতে ১২.০৩ কোটি টাকার সম্পদ পাওয়া গেছে।",
    "Their eldest son, Kazi Omar Zafar, has assets worth Tk12.20 crore, while their younger son, Kazi Raihan Zafar, holds Tk12.44 crore.":
        "তাদের বড় ছেলে কাজী ওমর জাফরের ১২.২০ কোটি টাকার সম্পদ রয়েছে, আর ছোট ছেলে কাজী রায়হান জাফরের রয়েছে ১২.৪৪ কোটি টাকা।",
    "Hasan Mehedi, member secretary of the Bangladesh Working Group on Ecology and Development (BWGED), presented the declaration on behalf of 337 delegates at the closing session in Dhaka on Monday (30 November).":
        "বাংলাদেশ ওয়ার্কিং গ্রুপ অন ইকোলজি অ্যান্ড ডেভেলপমেন্টের (বিডব্লিউজিইডি) সদস্য সচিব হাসান মেহেদী সোমবার (৩০ নভেম্বর) ঢাকায় সমাপনী অধিবেশনে ৩৩৭ জন প্রতিনিধির পক্ষে ঘোষণাপত্রটি উপস্থাপন করেন।",
    "Hasan Mehedi said financing even 25% of that target through public funds would require an annual allocation of at least Tk6,500 crore.":
        "হাসান মেহেদী বলেন, সরকারি তহবিল থেকে ওই লক্ষ্যের মাত্র ২৫% অর্থায়ন করতেও বছরে কমপক্ষে ৬,৫০০ কোটি টাকা বরাদ্দ লাগবে।",
    "Bangladesh aims to add 5,000MW of solar electricity to the national grid by March 2027, Power, Energy and Mineral Resources Minister Iqbal Hasan Mahmud said at the closing session of the fourth Bangladesh Energy Conference 2026.":
        "বিদ্যুৎ, জ্বালানি ও খনিজ সম্পদমন্ত্রী ইকবাল হাসান মাহমুদ চতুর্থ বাংলাদেশ এনার্জি কনফারেন্স ২০২৬-এর সমাপনী অধিবেশনে বলেন, ২০২৭ সালের মার্চের মধ্যে বাংলাদেশ জাতীয় গ্রিডে ৫,০০০ মেগাওয়াট সৌরবিদ্যুৎ যোগ করার লক্ষ্য নিয়েছে।",
    "Delegates called for at least 40% of the upcoming energy budget to be directed towards renewables and for a Tk5,000 crore revolving fund for advance financing to be established at Bangladesh Bank.":
        "প্রতিনিধিরা আগামী জ্বালানি বাজেটের কমপক্ষে ৪০% নবায়নযোগ্য জ্বালানিতে বরাদ্দের দাবি জানিয়েছেন, পাশাপাশি অগ্রিম অর্থায়নের জন্য বাংলাদেশ ব্যাংকে ৫,০০০ কোটি টাকার একটি ঘূর্ণায়মান তহবিল গঠনের দাবি জানিয়েছেন।",
    "Referring to election-related legal disputes, Sanaullah said around 50 petitions had been filed with the courts over the election, 27 of them by the ruling party.":
        "নির্বাচন-সংক্রান্ত আইনি বিরোধের প্রসঙ্গে সানাউল্লাহ বলেন, নির্বাচন নিয়ে আদালতে প্রায় ৫০টি আবেদন জমা পড়েছে, যার মধ্যে ২৭টি ক্ষমতাসীন দলের।",
    "He said around 98 countries allowed expatriates to vote in national elections, while only 23 extended the facility to local government polls.":
        "তিনি বলেন, প্রায় ৯৮টি দেশ প্রবাসীদের জাতীয় নির্বাচনে ভোট দেওয়ার সুযোগ দেয়, আর মাত্র ২৩টি দেশ স্থানীয় সরকার নির্বাচনে এই সুবিধা দেয়।",
    "The study found that South America alone accounted for 70.4% of the total global reduction in river streamflow.":
        "গবেষণায় দেখা গেছে, নদীর প্রবাহের মোট বৈশ্বিক হ্রাসের ৭০.৪%-ই দক্ষিণ আমেরিকার একার।",
    "Mahmud Hasan Khan, president of the Bangladesh Garment Manufacturers and Exporters Association (BGMEA), told The Business Standard, \"The recent labour unrest in the industry crippled production at almost 900 factories for 1-28 days in November.":
        "বিজিএমইএ সভাপতি মাহমুদ হাসান খান দ্য বিজনেস স্ট্যান্ডার্ডকে বলেন, নভেম্বরে সাম্প্রতিক শ্রম অসন্তোষে শিল্পের প্রায় ৯০০টি কারখানায় ১ থেকে ২৮ দিন উৎপাদন ব্যাহত হয়েছে।",
    "According to the EPB, Bangladesh exported garment products worth $3.13 billion to the global market in November, compared with $3.14 billion in the same month last year.":
        "ইপিবির তথ্য অনুযায়ী, নভেম্বরে বাংলাদেশ বিশ্ববাজারে ৩.১৩ বিলিয়ন ডলারের পোশাক পণ্য রপ্তানি করেছে, যা গত বছরের একই মাসে ছিল ৩.১৪ বিলিয়ন ডলার।",
    "According to the Bangladesh Bureau of Statistics (BBS), the poverty rate declined from 31.5% in 2010 to 24.3% in 2016, but the pace of reduction slowed in subsequent years.":
        "বাংলাদেশ পরিসংখ্যান ব্যুরোর (বিবিএস) তথ্য অনুযায়ী, দারিদ্র্যের হার ২০১০ সালের ৩১.৫% থেকে ২০১৬ সালে ২৪.৩%-এ নেমেছে, তবে পরের বছরগুলোতে কমার গতি ধীর হয়েছে।",
    "The bill would increase the size of the parliament to nearly 850 seats and pave the way for women to hold a third of seats":
        "বিলটি সংসদের আকার প্রায় ৮৫০ আসনে বাড়াবে এবং নারীদের এক-তৃতীয়াংশ আসন পাওয়ার পথ খুলে দেবে।",
    "Uttar Pradesh, the country's most populous state, will see its legislature expand to 605 members from 403.":
        "দেশের সবচেয়ে জনবহুল রাজ্য উত্তর প্রদেশের আইনসভা ৪০৩ থেকে বেড়ে ৬০৫ সদস্যের হবে।",
    "Chattogram has recorded a sharp rise in HIV diagnoses, with 108 people testing positive in the year to October, compared with 75 in the previous 12 months.":
        "চট্টগ্রামে এইচআইভি শনাক্তের সংখ্যা দ্রুত বেড়েছে — অক্টোবর পর্যন্ত এক বছরে ১০৮ জন পজিটিভ হয়েছেন, আগের ১২ মাসে যা ছিল ৭৫ জন।",
    "The Anti-Retroviral Therapy Centre at Chattogram Medical College Hospital tested 3,032 people between November 2025 and October 2026.":
        "চট্টগ্রাম মেডিকেল কলেজ হাসপাতালের অ্যান্টি-রেট্রোভাইরাল থেরাপি কেন্দ্র ২০২৫ সালের নভেম্বর থেকে ২০২৬ সালের অক্টোবরের মধ্যে ৩,০৩২ জনকে পরীক্ষা করেছে।",
    "Twelve people -- 10 men and two women -- died from HIV-related causes in Chattogram over the year.":
        "বছরটিতে চট্টগ্রামে এইচআইভি-জনিত কারণে ১২ জন মারা গেছেন — ১০ জন পুরুষ ও ২ জন নারী।",
    "Thirteen of the 15 women diagnosed had contracted the virus from an infected partner.":
        "শনাক্ত হওয়া ১৫ জন নারীর মধ্যে ১৩ জন সংক্রমিত সঙ্গীর কাছ থেকে ভাইরাসটি পেয়েছিলেন।",
    "A total of 4,20,164 students, including regular, irregular and improvement examinees from 877 colleges, participated in the examinations at 343 centres across the country.":
        "দেশের ৩৪৩টি কেন্দ্রে ৮৭৭টি কলেজের নিয়মিত, অনিয়মিত ও মানোন্নয়ন পরীক্ষার্থীসহ মোট ৪,২০,১৬৪ জন শিক্ষার্থী পরীক্ষায় অংশ নিয়েছে।",
    "The programme will also modernise teaching practices and upgrade the skills of 8.52 lakh teachers, education leaders and managers nationwide, according to an ADB statement today (2 December).":
        "এডিবির আজ (২ ডিসেম্বর) দেওয়া এক বিবৃতি অনুযায়ী, এই কর্মসূচি সারা দেশে ৮.৫২ লাখ শিক্ষক, শিক্ষা নেতা ও ব্যবস্থাপকের শিক্ষাদান পদ্ধতি আধুনিকায়ন ও দক্ষতা উন্নয়ন করবে।",
    "The package comprises a $300 million results-based loan and a $50 million grant from the Global Partnership for Education.":
        "এই প্যাকেজে রয়েছে ৩০০ মিলিয়ন ডলারের ফলাফলভিত্তিক ঋণ এবং গ্লোবাল পার্টনারশিপ ফর এডুকেশনের ৫০ মিলিয়ন ডলার অনুদান।",
    "At least 35,000 secondary education teachers and 60,000 government primary school teachers will undergo blended professional development training.":
        "কমপক্ষে ৩৫,০০০ জন মাধ্যমিক শিক্ষা শিক্ষক ও ৬০,০০০ জন সরকারি প্রাথমিক বিদ্যালয়ের শিক্ষক মিশ্র পেশাগত উন্নয়ন প্রশিক্ষণ নেবেন।",
    "The court also laid down 10 principles to ensure the proper interpretation and application of Section 9B, covering the nature of the sexual act, the promise of marriage, the existence of a relationship of trust, repeated sexual acts and the burden of proof.":
        "ধারা ৯বি-এর সঠিক ব্যাখ্যা ও প্রয়োগ নিশ্চিত করতে আদালত ১০টি নীতি নির্ধারণ করেছে।",
    "On 23 November, Unit 1 supplied 300-320 megawatts to the national grid for 31 hours, starting at 10:20am.":
        "২৩ নভেম্বর ইউনিট ১ সকাল ১০টা ২০ মিনিট থেকে ৩১ ঘণ্টা ধরে জাতীয় গ্রিডে ৩০০-৩২০ মেগাওয়াট বিদ্যুৎ সরবরাহ করে।",
    "Earlier, on 17 November, the unit supplied 350MW to the national grid for the first time.":
        "এর আগে ১৭ নভেম্বর ইউনিটটি প্রথমবারের মতো জাতীয় গ্রিডে ৩৫০ মেগাওয়াট বিদ্যুৎ সরবরাহ করে।",
    "Dr Razzaque said the studies, based on the opinions of more than 300 investors, focused on protecting small and medium enterprises (SMEs) and identifying strategies to boost export-oriented investment.":
        "ড. রাজ্জাক বলেন, ৩০০ জনের বেশি বিনিয়োগকারীর মতামতের ভিত্তিতে করা গবেষণায় ক্ষুদ্র ও মাঝারি উদ্যোগ (এসএমই) রক্ষা ও রপ্তানিমুখী বিনিয়োগ বাড়ানোর কৌশল চিহ্নিত করার ওপর জোর দেওয়া হয়েছে।",
    "Highlighting the country's low tax-to-GDP ratio, the commerce secretary said Bangladesh's ratio currently stands at around 7-8%, compared to more than 40% in countries like Denmark.":
        "দেশের নিম্ন কর-জিডিপি অনুপাতের দিকে ইঙ্গিত করে বাণিজ্য সচিব বলেন, বাংলাদেশের অনুপাত বর্তমানে প্রায় ৭-৮%, যেখানে ডেনমার্কের মতো দেশে তা ৪০%-এর বেশি।",
    "The government approved two packages for gas oil containing 0.005 percent sulphur and Jet A-1.":
        "সরকার ০.০০৫ শতাংশ সালফারযুক্ত গ্যাস অয়েল ও জেট এ-১-এর দুটি প্যাকেজ অনুমোদন করেছে।",
}


def clause_headline_bn(headline):
    """The hand-verified clause-map Bengali headline for an exact
    English headline, or '' — never the word-level path."""
    _norm_ap = lambda t: t.replace("\u2019", "'").replace("\u2018",
                                                          "'")
    _ph = {_norm_ap(k): v for k, v in _EN_HEADLINE_PHRASE_BN.items()}
    _h = _norm_ap(headline or "")
    if _h in _ph:
        return _norm_bn_text(_ph[_h])
    if _h.rstrip(".") in _ph:
        return _norm_bn_text(_ph[_h.rstrip(".")])
    return ""


def translate_headline_en_to_bn(headline):
    # Also try the attribution-stripped form: callers strip a
    # trailing ', X said.' before lookup, so a clause-map key
    # carrying the attribution would never match.
    _stripped = strip_attribution_en(headline) \
        if headline else headline
    if _stripped and _stripped != headline:
        _r = _translate_headline_en_to_bn_inner(_stripped)
        if _r:
            return _r
    return _translate_headline_en_to_bn_inner(headline)


def _translate_headline_en_to_bn_inner(headline):
    """A full English headline translated into Bengali — the
    fallback for stories with no quantity fact ('BNP, Jamaat, two
    other parties in Kishoreganj-3 by-election race'). Parties,
    districts and election terms are in the lexicon. Returns ''
    when the result still carries Latin letters or has fewer than
    3 Bengali words — never a half-translated headline."""
    # Clause-level first: a whole headline (or its clauses) that
    # the lexicon covers translates as a clause, with its verb —
    # the word-level path below cannot reorder English SVO into
    # Bengali SOV and must never be used for a headline.
    # Apostrophes are normalised (teachers' / teachers' / teachers')
    # on both sides before lookup.
    _norm_ap = lambda t: t.replace("\u2019", "'").replace("\u2018", "'")
    _ph = {_norm_ap(k): v for k, v in _EN_HEADLINE_PHRASE_BN.items()}
    headline = _norm_ap(headline)
    if headline in _ph:
        return _norm_bn_text(_ph[headline])
    if headline.rstrip(".") in _ph:
        return _norm_bn_text(_ph[headline.rstrip(".")])
    for _sep in (";", ","):
        if _sep in headline:
            _parts = [p.strip() for p in headline.split(_sep) if p.strip()]
            if _parts and all(p in _ph for p in _parts):
                return _norm_bn_text(
                    ("; " if _sep == ";" else ", ").join(
                        _ph[p] for p in _parts))
    t = translate_phrase_en_to_bn(headline)
    if not t:
        return ""
    t = to_bn_digits(t)
    if len(t.split()) < 3:
        return ""
    if re.search(r"[A-Za-z]", t):
        return ""
    return t


# --- Bengali -> English (Bengali-source stories) -------------------
# A Bengali-source article has a Bengali headline and Bengali quotes,
# so the English side cannot be composed from English text — it must
# be translated from the Bengali. This is a BOUNDED translation: a
# clause-level phrase lexicon for headlines and a small label/verb
# lexicon for fact sentences. Anything not covered returns '' (fail
# closed — never a half-translated headline, never a guessed
# sentence). The lexicon covers the Bengali-source headlines in
# Editions 28-33 (5 distinct stories); a future uncovered headline
# stops the convert loudly so the lexicon can be extended, instead
# of silently shipping Bengali in the English file (the old defect).

_BN_HEADLINE_PHRASE_EN = {
    "জয়েন্ট লিস্ট নেতা | আমার দেশ": "Joint List leader",
    "আরব নাগরিকদের ঐতিহাসিক ভোটেই ইসরাইলের পরিবর্তন সম্ভব হয়েছে: জয়েন্ট লিস্ট নেতা | আমার দেশ": "Change in Israel was possible only through Arab citizens' historic vote: Joint List leader",
    "দক্ষিণ কোরিয়ার ইতিহাসে প্রথম, অভিশংসনের মুখে প্রধান বিচারপতি | আমার দেশ": "First in South Korea's history, chief justice faces impeachment",
    # 2026-12-11 backfill Bengali-source page headlines, verified
    # against each body (Amar Desh / Prothom Alo Bangla).
    "আরব নাগরিকদের ঐতিহাসিক ভোটেই ইসরাইলের পরিবর্তন সম্ভব হয়েছে": "Change in Israel was possible only through Arab citizens' historic vote",
    "জয়েন্ট লিস্ট নেতা": "Joint List leader",
    "দক্ষিণ কোরিয়ার ইতিহাসে প্রথম, অভিশংসনের মুখে প্রধান বিচারপতি": "First in South Korea's history, chief justice faces impeachment",
    "আস্থা ভোটে জয়ী আইজেনকট, হলেন ইসরায়েলের প্রধানমন্ত্রী": "Eisenkot wins confidence vote, becomes Israel's prime minister",
    # 2026-12-12 backfill Bengali-source headlines.
    "প্রথম মন্ত্রিসভা বৈঠক করলেন ইসরাইলের নতুন প্রধানমন্ত্রী | আমার দেশ": "Israel's new prime minister holds first cabinet meeting",
    "প্রথম মন্ত্রিসভা বৈঠক করলেন ইসরাইলের নতুন প্রধানমন্ত্রী": "Israel's new prime minister holds first cabinet meeting",
    "পুনেতে ১৩৭ বছরের মধ্যে ডিসেম্বরে সর্বোচ্চ তাপমাত্রার রেকর্ড, পারদ উঠল ৩৫.১ ডিগ্রিতে": "Pune records highest December temperature in 137 years as mercury rises to 35.1 degrees",
    # 2026-12-13 backfill Bengali-source headlines.
    "গবাদিপশুর টিকার ৮৫ শতাংশই আমদানি, দেশে নতুন প্ল্যান্ট করছে সরকার | আমার দেশ": "85 per cent of livestock vaccines are imported, government is setting up a new plant at home",
    "গবাদিপশুর টিকার ৮৫ শতাংশই আমদানি, দেশে নতুন প্ল্যান্ট করছে সরকার": "85 per cent of livestock vaccines are imported, government is setting up a new plant at home",
    "মানসিক স্বাস্থ্যসেবা: মনস্তত্ত্ববিদদের অন্তর্ভুক্তি ছাড়া লক্ষ্যপূরণ সম্ভব নয়": "Mental health care: goals cannot be met without including psychologists",
    "মানসিক স্বাস্থ্যসেবা": "Mental health care",
    "মনস্তত্ত্ববিদদের অন্তর্ভুক্তি ছাড়া লক্ষ্যপূরণ সম্ভব নয়": "goals cannot be met without including psychologists",
    # 2026-12-14 backfill Bengali-source headlines.
    "দেশে ফেরেনি রপ্তানি আয়ের সাড়ে ১১ হাজার কোটি টাকা  | আমার দেশ": "Tk11,500 crore in export earnings has not returned to the country",
    "দেশে ফেরেনি রপ্তানি আয়ের সাড়ে ১১ হাজার কোটি টাকা | আমার দেশ": "Tk11,500 crore in export earnings has not returned to the country",
    "দেশে ফেরেনি রপ্তানি আয়ের সাড়ে ১১ হাজার কোটি টাকা": "Tk11,500 crore in export earnings has not returned to the country",
    "লুইজিয়ানায় প্রতিনিধি পরিষদের দুই আসনেই দ্বিতীয় দফার ভোটে জয় রিপাবলিকানদের": "Republicans win both Louisiana House seats in runoff elections",
    "বিএনপি সরকার গঠনের পর প্রথম রাষ্ট্রপ্রধান হিসেবে ঢাকায় মালদ্বীপের প্রেসিডেন্ট": "Maldives president arrives in Dhaka as first head of state since BNP formed government",
    # 2026-12-15 backfill Bengali-source headline.
    "ডিসেম্বরের ১৩ দিনে রেমিট্যান্স কমল ১৫ শতাংশ | আমার দেশ": "Remittances fell 15 per cent in first 13 days of December",
    "ডিসেম্বরের ১৩ দিনে রেমিট্যান্স কমল ১৫ শতাংশ": "Remittances fell 15 per cent in first 13 days of December",
    # 2026-12-16 (daily run): Bengali-source remittance story.
    "ডিসেম্বরের ১৪ দিনে রেমিট্যান্স কমল ২০ শতাংশ":
        "Remittances fell 20% in first 14 days of December",
    # 2026-12-17 (daily run): Ajker Patrika Betna river story
    # (a1568). Verified against the article body: ~30km of the
    # river in Maheshpur, Jhenaidah encroached, turned into ponds
    # recorded in individuals' names; no land record in the
    # river's name. Headline split at ':' — topic clause +
    # predicate clause, each translated whole.
    "ঝিনাইদহের বেতনা নদী": "Jhenaidah's Betna river",
    "নদীকে পুকুর বানিয়ে ব্যক্তির নামে রেকর্ড":
        "turned into a pond, recorded in an individual's name",
    # 2026-12-17 (daily run): Ajker Patrika fusion story (a1917).
    # Verified against the body: Energy Singularity ran stable
    # plasma 19,835 seconds, breaking Japan's 2003 record of
    # 18,974 seconds (23 years old).
    "ফিউশন প্রযুক্তিতে জাপানের ২৩ বছরের রেকর্ড ভাঙল চীন":
        "China breaks Japan's 23-year fusion technology record",
    "লাদাখে পার্বত্য পরিষদের ভোটে কংগ্রেসের জয়জয়কার":
        "Congress sweeps Ladakh hill council polls",
    "বিজেপি পর্যুদস্ত": "BJP routed",
    "ত্রিপুরার পৌর নির্বাচনে বিজেপির বড় জয়":
        "BJP wins big in Tripura municipal polls",
    "সন্ত্রাসের অভিযোগ কংগ্রেসের": "Congress alleges violence",
    "কর-জিডিপি অনুপাত ২০ শতাংশের ওপরে নেওয়া স্বপ্নের মতো":
        "Raising the tax-GDP ratio above 20% is like a dream",
    "বাণিজ্যসচিব": "commerce secretary",
    "চলতি অর্থবছরে প্রবৃদ্ধি হতে পারে ৪.৪%, মূল্যস্ফীতি প্রায় ৭.১%":
        "Growth may be 4.4% this fiscal year, inflation around 7.1%",
    "বিআইডিএস": "BIDS",
    "নিউজিল্যান্ডে ভোট পুনর্গণনাতেও জয় লেবার পার্টির":
        "Labour wins New Zealand vote recount too",
    "চাপে ক্ষমতাসীন ন্যাশনাল পার্টি":
        "ruling National Party under pressure",
    "তাইওয়ানে স্থানীয় নির্বাচনে ক্ষমতাসীন দলের জয়জয়কার": "Ruling party sweeps Taiwan local elections",
    "চীনের হুমকি": "China's threat",
}

# Bengali fact label -> English (for key_facts labels and EN sentences).
_BN_LABEL_EN = {
    "আসন": "seats", "অঞ্চল": "regions", "পৌরসভা": "municipalities",
    "ওয়ার্ড": "wards", "শতাংশ": "percent", "প্রবৃদ্ধি": "growth",
    "মূল্যস্ফীতি": "inflation", "কর-জিডিপি অনুপাত": "tax-GDP ratio",
    "ভোট": "votes", "পার্বত্য পরিষদ": "hill councils",
    "দল": "parties", "নির্বাচন": "election",
    # 2026-12-19 (story-count repair): Bengali-source stories were
    # dropped whole when the exact-clause headline lexicon missed,
    # although their Bengali body/summary composed fine. These
    # ordinary news nouns let compose_headline_en_from_bn build an
    # honest English headline from the lead fact (label + direction
    # verb + value, all read off the Bengali quote).
    "রপ্তানি": "exports", "আমদানি": "imports",
    "পোশাক": "garment", "সোনা": "gold", "বিদ্যুৎ": "power",
    "টন": "tonnes", "ইউনিট": "unit", "বন্দর": "port",
    "বাজার": "market", "গ্রিড": "grid", "স্ত্রী": "wife",
    "স্বামী": "husband", "পুলিশ": "police", "হেফাজত": "custody",
    "মৃত্যু": "death", "বিয়ে": "marriage", "প্রস্তুতি": "preparations",
    "রেমিট্যান্স": "remittances", "আয়": "earnings",
    "টাকা": "taka", "কোটি": "crore", "লাখ": "lakh",
    "হাজার": "thousand", "মিলিয়ন": "million", "বিলিয়ন": "billion",
    "ডলার": "dollars", "মানুষ": "people", "জন": "people",
    "শ্রমিক": "workers", "কৃষক": "farmers", "শিক্ষার্থী": "students",
    "নারী": "women", "শিশু": "children", "রোগী": "patients",
    "হাসপাতাল": "hospital", "বিশ্ববিদ্যালয়": "university",
    "স্কুল": "school", "কলেজ": "college", "সড়ক": "road",
    "সেতু": "bridge", "নদী": "river", "জেলা": "district",
    "উপজেলা": "upazila", "গ্রাম": "village", "শহর": "city",
    "সরকার": "government", "মন্ত্রী": "minister",
    "প্রধানমন্ত্রী": "prime minister", "রাষ্ট্রপতি": "president",
    "সংসদ": "parliament", "আদালত": "court", "আইন": "law",
    "দাম": "price", "মূল্য": "price", "খরচ": "cost",
    "ব্যয়": "expenditure", "বাজেট": "budget", "ঋণ": "loan",
    "ব্যাংক": "bank", "সুদ": "interest", "কর": "tax",
    "রাজস্ব": "revenue", "ঘাটতি": "deficit", "উদ্বৃত্ত": "surplus",
    "রিজার্ভ": "reserves", "উৎপাদন": "production",
    "ফসল": "crop", "ধান": "paddy", "চাল": "rice",
    "গম": "wheat", "তেল": "oil", "গ্যাস": "gas",
    "কয়লা": "coal", "পানি": "water", "বৃষ্টি": "rain",
    "বন্যা": "flood", "ঝড়": "storm", "ভূমিকম্প": "earthquake",
    "আগুন": "fire", "দুর্ঘটনা": "accident", "আহত": "injured",
    "নিহত": "killed", "গ্রেপ্তার": "arrested", "মামলা": "case",
    "কারখানা": "factory", "শিল্প": "industry",
    "ব্যবসা": "business", "বাণিজ্য": "trade", "চুক্তি": "agreement",
    "প্রকল্প": "project", "নির্মাণ": "construction",
    "উদ্বোধন": "inauguration", "সভা": "meeting",
    "সম্মেলন": "conference", "সফর": "visit", "বৈঠক": "meeting",
    "ঘোষণা": "announcement", "সিদ্ধান্ত": "decision",
    "পরিকল্পনা": "plan", "লক্ষ্য": "target", "হার": "rate",
    "সংখ্যা": "number", "পরিমাণ": "amount", "অংশ": "share",
    "মাস": "months", "বছর": "years", "দিন": "days",
    "সপ্তাহ": "weeks", "ঘণ্টা": "hours", "মিনিট": "minutes",
    "কিলোমিটার": "kilometres", "মিটার": "metres",
    "মেগাওয়াট": "megawatts", "একর": "acres", "হেক্টর": "hectares",
    "ওয়াফল-ওয়েফার": "waffle-wafer", "ওয়েফার": "wafer",
    "নিষেধাজ্ঞা": "sanctions", "ইরান": "Iran", "ইউরোপ": "Europe",
    "চট্টগ্রাম": "Chattogram", "ঢাকা": "Dhaka",
    "বাংলাদেশ": "Bangladesh", "ভারত": "India", "চীন": "China",
    "জাতীয়": "national", "প্রথম": "first", "দ্বিতীয়": "second",
    "নতুন": "new", "বড়": "big", "ছোট": "small",
    "ট্রফি": "trophy", "বিজয়": "victory", "জামায়াত": "Jamaat",
    "নেতা": "leader", "দলীয়": "party", "প্রার্থী": "candidate",
    "রূপপুর": "Rooppur", "পারমাণবিক": "nuclear",
    "কেন্দ্র": "plant", "চুল্লি": "reactor",
    # 2026-12-20 (P2 slice A): unambiguous news nouns from the
    # dropped-headline logs (pool174u convert.log) and common
    # governing subjects the direction/range frames need.
    "ইটভাটা": "brick kilns", "নিয়োগ": "appointment",
    "অবস্থান": "sit-in", "শৈত্যপ্রবাহ": "cold wave",
    "তাপমাত্রা": "temperature", "ইউনিয়ন পরিষদ": "union parishad",
    "ইউনিয়ন": "union", "নির্দেশনা": "directive",
    "মৃত্যুদণ্ড": "death sentence", "ন্যায়বিচার": "justice",
    "প্রধান বিচারপতি": "chief justice", "বিচারক": "judge",
    "প্রবাসী": "expatriates", "সীমান্ত": "border",
    "ড্রোন": "drone", "পদক": "medal", "চাকরি": "job",
    "আবেদন": "application", "বেতন": "salary",
    "গেজেট": "gazette", "সংকট": "crisis", "জ্বালানি": "fuel",
    "আলোচনা": "discussion", "সাক্ষাৎ": "meeting",
    "কমিটি": "committee", "পরিষদ": "council",
    "প্রশাসক": "administrator", "পর্ষদ": "board",
    "কার্ড": "card", "নিরাপত্তা": "security",
    "দূতাবাস": "embassy", "মন্ত্রণালয়": "ministry",
    "রাষ্ট্রদূত": "ambassador", "শিক্ষক": "teacher",
    "ছাত্র": "student", "প্রতিষ্ঠান": "institution",
    "জনসংখ্যা": "population", "মাত্রা": "magnitude",
    "শেয়ারবাজার": "stock market", "সুদের হার": "interest rate",
    "মুক্তবাণিজ্য": "free trade", "ওষুধ": "medicine",
    "নোটিশ": "notice", "আইনমন্ত্রী": "law minister",
    "শিক্ষামন্ত্রী": "education minister",
    "পররাষ্ট্রমন্ত্রী": "foreign minister",
    "অর্থমন্ত্রী": "finance minister", "স্পিকার": "speaker",
    "চেয়ারম্যান": "chairman", "পরিচালক": "director",
    "প্রকৌশলী": "engineer", "কর্মী": "worker",
    "ভোটার": "voter", "সদস্য": "member", "নাগরিক": "citizen",
    "শিক্ষা": "education", "কৃষি": "agriculture",
    "অভিযান": "operation", "পণ্য": "goods",
    "কর্মসূচি": "programme", "দাবি": "demand",
    "প্রশাসন": "administration",
}

# Bengali actor name -> English (for the 'won' frame).
_BN_ACTOR_EN = {
    "ন্যাশনাল কনফেরেন্স": "National Conference",
    "বিজেপি": "BJP", "কংগ্রেস": "Congress",
    "লেবার পার্টি": "Labour Party", "ন্যাশনাল পার্টি": "National Party",
    "বিআইডিএস": "BIDS", "বাণিজ্যসচিব": "the commerce secretary",
}


def _norm_bn_text(text):
    """Canonicalise Bengali nukta spellings: 'য়' is written two
    ways — U+09DF (YYA, one char) and U+09AF+U+09BC (YA + nukta) —
    which look identical but never match as strings. Articles use
    both, so every Bengali literal in this module is compared after
    this mapping (same for ড় U+09DC and ঢ় U+09DD). Without it a
    headline lookup silently misses ('জয়জয়কার' != 'জয়জয়কার')."""
    t = str(text or "")
    t = t.replace("\u09af\u09bc", "\u09df")
    t = t.replace("\u09a1\u09bc", "\u09dc")
    t = t.replace("\u09a2\u09bc", "\u09dd")
    return t


# Normalised-key label map: article spelling (য় as one char) and
# the map's typed spelling (য + nukta) must meet ('বিশ্ববিদ্যালয়'
# looked up normalised missed the unnormalised key and abstained).
_BN_LABEL_EN_NORM = {_norm_bn_text(k): v
                     for k, v in _BN_LABEL_EN.items()}


def bn_label_to_en(label_bn):
    """A Bengali fact label in English ('আসন' -> 'seats'), or ''."""
    return _BN_LABEL_EN_NORM.get(
        _norm_bn_text((label_bn or "").strip()), "")


# --- P2 slice A (2026-12-20): English-from-Bengali agreement and
# governing-subject helpers. Reproduced defects: 'There are 9
# district', 'There are 1 seats', 'The Farmers is currently around
# 6 to 7', 'Bangladesh falls 75', 'Water rises 54%' (oil rose).
_EN_UNCOUNTABLE = frozenset((
    "people", "police", "news", "information", "water", "oil",
    "gold", "rice", "paddy", "power", "gas", "trade", "production",
    "construction", "rain", "inflation", "growth", "percent",
    "custody", "justice", "security", "education", "agriculture",
    # Participles as count nouns: '9 injured', never 'injureds'.
    "injured", "killed", "arrested", "dead", "missing",
    "fuel", "medicine", "goods", "population", "temperature",
    "magnitude", "administration", "expenditure", "revenue",
    "interest"))
_EN_IRREGULAR_SINGULAR = {
    "people": "person", "women": "woman", "children": "child",
    "men": "man", "feet": "foot", "teeth": "tooth",
}
_EN_ALREADY_PLURAL = frozenset((
    "people", "women", "children", "men", "police"))


def _pluralize_en_label(label):
    """Plural form of an English label's last word: district ->
    districts, university -> universities, business -> businesses;
    already-plural (seats, farmers), irregular (people, women,
    children, police) and uncountable labels are unchanged."""
    words = str(label or "").split()
    if not words:
        return label
    last = words[-1]
    low = last.lower()
    if low in _EN_ALREADY_PLURAL or low in _EN_UNCOUNTABLE:
        return label
    if re.search(r"(ss|x|z|ch|sh)$", low):
        plural = last + "es"
    elif re.search(r"[^aeiou]y$", low):
        plural = last[:-1] + "ies"
    elif low.endswith("s") and not low.endswith(("us", "is")):
        return label  # already plural: seats, exports, days
    else:
        plural = last + "s"
    return " ".join(words[:-1] + [plural])


def _singularize_en_label(label):
    """Singular form of an English label's last word: seats ->
    seat, universities -> university, women -> woman; uncountable
    and collective labels (police, news) are unchanged."""
    words = str(label or "").split()
    if not words:
        return label
    last = words[-1]
    low = last.lower()
    if low in _EN_IRREGULAR_SINGULAR:
        sing = _EN_IRREGULAR_SINGULAR[low]
        if last[:1].isupper():
            sing = sing[:1].upper() + sing[1:]
    elif low in _EN_UNCOUNTABLE or low in ("police",):
        return label
    elif re.search(r"[^aeiou]ies$", low):
        sing = last[:-3] + "y"
    elif re.search(r"(sses|xes|zes|ches|shes)$", low):
        sing = last[:-2]
    elif low.endswith("s") and not low.endswith(("ss", "us", "is")):
        sing = last[:-1]
    else:
        return label
    return " ".join(words[:-1] + [sing])


def _is_one_value(val):
    try:
        return float(str(val).replace(",", "")) == 1.0
    except (TypeError, ValueError):
        return False


def _there_count_sentence(val, label_en):
    """'There is 1 seat.' / 'There are 9 districts.' — verb and
    noun agree with the value, numerals verbatim."""
    if _is_one_value(val):
        return f"There is {val} {_singularize_en_label(label_en)}."
    return f"There are {val} {_pluralize_en_label(label_en)}."


def _en_label_is_plural(label_en):
    last = str(label_en or "").split()[-1].lower() \
        if str(label_en or "").split() else ""
    if last in _EN_ALREADY_PLURAL:
        return True
    if last in _EN_UNCOUNTABLE:
        return False
    return last.endswith("s") and not last.endswith(("ss", "us", "is"))


# Labels that can never be the subject of a direction verb
# (falls/rises/exceeds): generic counters, units, time, places and
# proper nouns, adjectives, institutional actors, and nouns whose
# movement is not what the value measures (earthquake, district).
_DIRECTION_SKIP_EN = frozenset((
    "number", "amount", "rate", "percent", "months", "years",
    "days", "weeks", "hours", "minutes", "tonnes", "crore",
    "lakh", "thousand", "million", "billion", "taka", "dollars",
    "people", "acres", "hectares", "kilometres", "metres",
    "megawatts", "first", "second", "new", "big", "small",
    "national", "nuclear", "Bangladesh", "India", "China",
    "Dhaka", "Chattogram", "Iran", "Europe", "Rooppur", "Jamaat",
    "district", "upazila", "village", "city", "earthquake",
    "wife", "husband", "police", "custody", "plant", "reactor",
    "government", "parliament", "court", "bank", "injured",
    "killed", "arrested", "minister", "prime minister",
    "president", "leader", "candidate", "law minister",
    "education minister", "foreign minister", "finance minister",
    "speaker", "chairman", "administrator", "ambassador",
    "chief justice", "commerce secretary", "unit", "wafer",
    "waffle-wafer", "trophy", "victory", "cold wave"))
# Countable aggregate subjects pluralise under a % change
# ('মৃত্যু বেড়েছে ২৫ শতাংশ' -> 'Deaths rise 25%', never 'Death
# rises'); mass/measure subjects keep their label form.
_DIRECTION_PLURALIZE_EN = frozenset((
    "death", "accident", "case", "marriage", "flood", "storm",
    "fire", "teacher", "student", "worker", "member", "voter",
    "citizen", "judge", "engineer", "director", "appointment",
    "directive", "medal", "job", "application", "drone", "card",
    "committee", "council", "board", "embassy", "ministry",
    "border", "union", "institution", "hospital", "university",
    "school", "college", "conference", "meeting", "election",
    "project", "agreement", "announcement", "decision", "plan",
    "target", "sit-in", "death sentence", "operation",
    "programme", "demand", "discussion", "notice", "gazette",
    "crisis", "salary", "budget", "loan", "deficit", "surplus"))
# A modifier-head noun ('তেলের দাম' oil price, 'রপ্তানি আয়' export
# earnings, 'মূল্যস্ফীতির হার' inflation rate): the thing that moved
# is the adjacent modifier, not the bare head.
_DIRECTION_HEAD_EN = frozenset((
    "price", "earnings", "cost", "rate", "amount", "number",
    "share", "magnitude"))
# Rate/percent-like measurables: the only subjects a range frame
# ('currently around 7 to 8%') may state.
_MEASURABLE_EN = frozenset((
    "growth", "inflation", "tax-GDP ratio", "rate", "share",
    "interest rate", "price", "cost", "reserves"))

_BN_NOUN_SUFFIXES = tuple(_norm_bn_text(s) for s in (
    "গুলোর", "গুলো", "দের", "েরা", "ের", "রা", "তে", "কে",
    "য়", "ে", "টি", "টা", "খানা", "জন", "র", "ও"))


def _bn_noun_occurrences(text, lab_map):
    """Known-noun occurrences in normalised Bengali text with word
    boundaries: 'হার' inside 'ব্যবহার' and 'তেল' inside 'হোটেল'
    are not occurrences; inflected forms ('রপ্তানিতে', 'তেলের',
    'জেলায়', 'কৃষকেরা') are, with the suffix recorded. Returns
    (start, noun_end, full_end, bn, en, suffix) tuples."""
    out = []
    for bn_word, en_word in lab_map.items():
        if len(bn_word) < 2:
            continue
        start = 0
        while True:
            i = text.find(bn_word, start)
            if i < 0:
                break
            start = i + 1
            if i > 0 and re.match(r"[\u0980-\u09ff]", text[i - 1]):
                continue  # glued to a preceding Bengali letter
            end = i + len(bn_word)
            rest, suffix = text[end:], ""
            for _ in range(3):
                hit = next((s for s in _BN_NOUN_SUFFIXES
                            if rest.startswith(s)), "")
                if not hit:
                    break
                suffix += hit
                rest = rest[len(hit):]
            if rest and re.match(r"[\u0980-\u09ff]", rest):
                continue  # a longer different word, not this noun
            out.append((i, end, len(text) - len(rest),
                        bn_word, en_word, suffix))
    return out


def _governing_label_en(text, verb_start, lab_map):
    """The English subject governing a direction verb at
    verb_start in normalised Bengali text, or ''. The subject is
    the nearest known noun before the verb in the same clause —
    never the longest noun anywhere in the quote/headline, which
    picked 'Bangladesh'/'Number'/'District'/'Water' for values
    those nouns did not govern. Generic/place/unit labels abstain;
    a modifier-head ('তেলের দাম') resolves to its modifier."""
    occ = [o for o in _bn_noun_occurrences(text[:verb_start], lab_map)
           if o[4] not in _DIRECTION_SKIP_EN
           and not re.search(r"[।;]", text[o[2]:verb_start])]
    if not occ:
        return ""
    # Nearest to the verb wins; ties go to the longer Bengali noun
    # ('সুদের হার' interest rate over 'হার' rate at the same end).
    occ.sort(key=lambda o: (o[1], len(o[3])))
    nearest = occ[-1]
    if nearest[4] in _DIRECTION_HEAD_EN:
        prev = [o for o in occ[:-1]
                if o[2] <= nearest[0]
                and not text[o[2]:nearest[0]].strip()
                and o[5] not in (_norm_bn_text("ে"),
                                 _norm_bn_text("য়"),
                                 _norm_bn_text("তে"))]
        if prev:
            return prev[-1][4]
        if nearest[4] in ("rate", "amount", "number"):
            return ""  # a bare generic head governs nothing
    return nearest[4]


def _direction_subject_en(label_en):
    if label_en in _DIRECTION_PLURALIZE_EN:
        return _pluralize_en_label(label_en)
    return label_en


def translate_headline_bn_to_en(headline):
    """A Bengali headline translated into English — for
    Bengali-source stories, which have no English headline at all.
    Clause-level phrase mappings (see _BN_HEADLINE_PHRASE_EN);
    returns '' when any clause is uncovered — never a
    half-translated headline."""
    t = _norm_bn_text(_clean(headline))
    if not t or not is_bn_text(t):
        return ""
    _ph = {_norm_bn_text(k): v for k, v in _BN_HEADLINE_PHRASE_EN.items()}
    # Attribution after ':' is its own clause ('...: বাণিজ্যসচিব').
    if ":" in t:
        main, attr = t.split(":", 1)
        main_en = translate_headline_bn_to_en(main)
        attr_en = _ph.get(attr.strip(), "")
        if not main_en or not attr_en:
            return ""
        return main_en + ": " + attr_en
    # Exact clause first, else split on ',' and translate each part.
    if t in _ph:
        return _ph[t]
    out = []
    for part in t.split(","):
        p = part.strip()
        if not p:
            continue
        eng = _ph.get(p)
        if not eng:
            return ""
        out.append(eng)
    res = ", ".join(out)
    res = to_latin_digits(res)
    if re.search(r"[\u0980-\u09FF]", res):
        return ""
    if len(res.split()) < 3:
        return ""
    return res


_BN_DIRECTION_EN = [
    # (Bengali verb stems in the quote, English headline verb)
    (("কমেছে", "কমল", "কমে গেছে", "হ্রাস পেয়েছে", "নেমেছে"),
     "falls"),
    (("বেড়েছে", "বাড়ল", "বৃদ্ধি পেয়েছে", "উঠেছে"), "rises"),
    (("দ্বিগুণ হয়েছে", "দ্বিগুণ হয়ে"), "doubles"),
    (("ছাড়িয়েছে", "ছাড়িয়ে গেছে"), "exceeds"),
]


def _bn_direction_verb(text):
    """(english verb, start index) of the first direction verb in
    normalised Bengali text, or ('', -1). First in the text, not
    first in the stem table: a quote carrying both কমেছে and
    বেড়েছে is governed by the verb in the value's own clause."""
    best, best_at = "", -1
    for stems, en_verb in _BN_DIRECTION_EN:
        for s in stems:
            i = text.find(_norm_bn_text(s))
            if i >= 0 and (best_at < 0 or i < best_at):
                best, best_at = en_verb, i
    return best, best_at


def compose_headline_en_from_bn(facts, headline_bn=""):
    """An honest English headline for a Bengali-source story whose
    headline the exact-clause lexicon does not cover (2026-12-19
    story-count repair). Built only from material in the story's
    own Bengali facts/headline: a translatable noun label, the
    direction verb the Bengali quote actually carries, and the
    fact's value. Returns '' when no fact yields a label — the
    caller then drops the story loudly, never invents a headline.
    The Bengali side of such a story is unaffected: it already has
    its real Bengali headline and summary.

    P2 slice A (2026-12-20): a direction headline now requires
    (a) a governing subject — the nearest known noun before the
    direction verb in the same clause, never the longest noun
    anywhere ('Bangladesh falls 75', 'Number rises 200',
    'Earthquake rises 8', 'Water rises 54%' for oil), generic
    number/amount/bare-rate and place nouns abstain — and (b) a %
    (শতাংশ/% after the value) or an explicit unit after the
    value; a bare number after a direction verb abstains
    ('Inflation falls 5', 'Preparations rise 130')."""
    _lab_map = {_norm_bn_text(k): v for k, v in _BN_LABEL_EN.items()}
    _skip_labels = ("months", "years", "days", "weeks", "hours",
                    "minutes", "percent", "tonnes", "crore", "lakh",
                    "thousand", "million", "billion", "taka",
                    "dollars", "people", "first", "second", "new",
                    "big", "small", "national", "number", "amount",
                    "rate")
    _unit_bn = {"টন": "tonnes", "কোটি": "crore",
                "লাখ": "lakh", "হাজার": "thousand",
                "শতাংশ": "%", "মেগাওয়াট": "MW",
                "কিলোমিটার": "km", "একর": "acres",
                "বিলিয়ন": "billion", "মিলিয়ন": "million",
                "ডলার": "dollars", "টাকা": "taka"}
    # Headline parse first: the Bengali headline itself often
    # carries direction verb + number + শতাংশ while fact extraction
    # kept only the time value ('১০ মাসে পোশাক রপ্তানি কমেছে ৯.২৫
    # শতাংশ' — facts held 10, the news is 9.25%).
    _hl = _norm_bn_text(_clean(headline_bn or ""))
    if _hl:
        _verb, _verb_at = _bn_direction_verb(_hl)
        _m = re.search(r"([০-৯]+(?:\.[০-৯]+)?)\s*শতাংশ", _hl)
        if _verb and _m and not re.search(
                r"[।;]", _hl[min(_verb_at, _m.start()):
                              max(_verb_at, _m.start())]):
            _label = _governing_label_en(_hl, _verb_at, _lab_map)
            if _label:
                _label = _direction_subject_en(_label)
                _val = to_latin_digits(_m.group(1))
                if _en_label_is_plural(_label) and _verb.endswith("s"):
                    _verb = _verb[:-1]
                return (f"{_label[:1].upper() + _label[1:]} "
                        f"{_verb} {_val}%")
    # Direction-verb facts first ('exports fall 9.25%'), level
    # facts second; a time-unit value ('২০ মাসে' = in 20 months)
    # is never the headline number.
    _ordered = sorted(
        facts or [],
        key=lambda f: 0 if any(
            _norm_bn_text(s) in _norm_bn_text(
                _clean(f.get("quote") or ""))
            for stems, _v in _BN_DIRECTION_EN for s in stems) else 1)
    for fact in _ordered:
        quote = _clean(fact.get("quote") or "")
        value = _clean(fact.get("value") or "")
        unit = _clean(fact.get("unit") or "")
        if not value or not is_bn_text(quote):
            continue
        if _is_bn_decimal_fragment(quote, value) or \
                _is_ordinal_fact(quote, value):
            continue
        if unit.lower() in ("month", "months", "year", "years",
                            "day", "days", "week", "weeks"):
            continue
        _vbn = to_bn_digits(value.replace(",", ""))
        if re.search(re.escape(_vbn) +
                     r"\s*(মাস|বছর|দিন|সপ্তাহ|ঘণ্টা)", quote):
            continue
        # An age in parentheses after a name ('ফুয়ারা খাতুন (৪০)')
        # is never the headline number.
        if re.search(r"\(\s*" + re.escape(_vbn) + r"\s*\)", quote):
            continue
        if _is_age_fact(quote, value):
            continue
        # The direction verb must be in the fact's own quote: a
        # verb borrowed from the headline governed a different
        # value ('Water rises 54%' when the summary said oil).
        _q = _norm_bn_text(quote)
        verb, verb_at = _bn_direction_verb(_q)
        currency = detect_currency(quote, value)
        val_en = en_value(value, unit, currency)
        if not val_en:
            continue
        if verb:
            _vidx = _q.find(_vbn)
            if _vidx < 0 or re.search(
                    r"[।;]", _q[min(verb_at, _vidx):
                                max(verb_at, _vidx)]):
                continue
            label_en = _governing_label_en(_q, verb_at, _lab_map)
            if not label_en:
                continue
            # % or an explicit unit must follow the value (or be
            # the fact's unit): a bare number abstains.
            _after = _q[_vidx + len(_vbn):]
            _um = re.match(r"\s*(" + "|".join(
                _norm_bn_text(u) for u in _unit_bn) + r"|%)", _after)
            if not _um and not unit and not currency:
                continue
            if _um and not unit:
                _u = "%" if _um.group(1) == "%" else _unit_bn[
                    next(k for k in _unit_bn
                         if _norm_bn_text(k) == _um.group(1))]
                if _u == "%":
                    if "%" not in val_en and "percent" not in val_en:
                        val_en += "%"
                elif _u not in val_en:
                    val_en += " " + _u
            label_en = _direction_subject_en(label_en)
            if _en_label_is_plural(label_en) and verb.endswith("s"):
                verb = verb[:-1]
            cap = label_en[:1].upper() + label_en[1:]
            return f"{cap} {verb} {val_en}"
        # Level headline: label adjacent after the number only
        # ('Sanctions at 200' / 'Preparations at 300' were junk
        # from searching the whole headline), with a unit.
        label_en = ""
        bn_lab = _bn_label_after_number(quote, value)
        if bn_lab:
            _cand = _lab_map.get(_norm_bn_text(bn_lab), "")
            if not _cand:
                for w in bn_lab.split():
                    _cand = _lab_map.get(_norm_bn_text(w), "")
                    if _cand:
                        break
            if _cand and _cand not in _skip_labels:
                label_en = _cand
        if not label_en:
            continue
        # A bare level with no unit is not a headline ('Gold at
        # 65' says nothing). A Bengali unit word right after the
        # number in the quote counts.
        if not unit and not currency:
            _m = re.search(re.escape(_vbn) + r"\s*(" +
                           "|".join(_unit_bn) + r")", quote)
            if not _m:
                continue
            _u = _unit_bn[_m.group(1)]
            val_en = val_en + ("" if _u == "%" else " ") + _u \
                if _u != "%" else val_en + "%"
        cap = label_en[:1].upper() + label_en[1:]
        return f"{cap} at {val_en}"
    return ""


def compose_sentence_en_from_bn(fact, headline_bn=""):
    """One complete English sentence for a Bengali-source fact, or
    '' when the fact cannot make one safely. Only frames whose verb
    the Bengali quote actually carries are used, and only when the
    fact's value IS the number the verb governs — a value that is a
    denominator ('51 wards, 49 won'), a range ('7 to 8%') or a
    fragment of a compound number ('৭ দশমিক ১' is 7.1, not 7;
    '১৬ হাজার ২২৩' is 16,223, not 16 thousand) never makes a
    sentence. Uncovered facts return '' — the story's English
    summary then rests on its translated headline alone, which is
    still a complete, true sentence."""
    quote = _norm_bn_text(_clean(fact.get("quote") or ""))
    value = _clean(fact.get("value") or "")
    unit = _clean(fact.get("unit") or "")
    status = _clean(fact.get("status") or "happened")
    if not is_bn_text(quote) or not value:
        return ""
    v_bn = to_bn_digits(value.replace(",", ""))
    idx = quote.find(v_bn)
    if idx < 0:
        return ""
    after = quote[idx + len(v_bn):]
    # '৭ দশমিক ১' is 7.1 — the value 7 is a fragment of it.
    # (Bengali literals go through _norm_bn_text: the code's typed
    # spelling and the article's may differ in the nukta encoding
    # of য়/ড়/ঢ় while looking identical.)
    if _norm_bn_text("দশমিক") in after[:16]:
        return ""
    # '১৬ হাজার ২২৩' is 16,223 — the value 16 is a fragment.
    if _norm_bn_text("হাজার") in after[:16]:
        _tail = after.split(_norm_bn_text("হাজার"), 1)[1][:16]
        if re.search(r"[০-৯]", _tail):
            return ""
    if fact_is_date_value(quote, value):
        return ""
    label_bn = fact_label_bn("", quote, value)
    if not label_bn:
        # A % fact's noun sits BEFORE its number ('প্রবৃদ্ধি হতে
        # পারে ৪.৪%') — _bn_label_after_number finds only '%'
        # after it. Take the nearest known label word before the
        # value instead.
        _before = quote[:idx]
        _best = -1
        for _lb in _BN_LABEL_EN:
            _i = _before.rfind(_norm_bn_text(_lb))
            if _i > _best:
                _best, label_bn = _i, _lb
    label_en = bn_label_to_en(label_bn)
    if label_en in ("percent", "months", "years", "days", "tonnes",
                    "crore", "lakh", "taka", "dollars"):
        # Unit word after the number is not the subject; take the
        # nearest known noun before the value ('রপ্তানি আয় কমেছে
        # ৯.২৫ শতাংশ' -> exports).
        _before = quote[:idx]
        _best = -1
        for _lb, _le in _BN_LABEL_EN.items():
            if _le in ("percent", "months", "years", "days",
                        "tonnes", "crore", "lakh", "taka",
                        "dollars", "people", "first", "second"):
                continue
            _i = _before.rfind(_norm_bn_text(_lb))
            if _i > _best:
                _best, label_bn, label_en = _i, _lb, _le
    val = to_latin_digits(value.replace(",", ""))
    pct = unit.strip() in ("%", "percent") or "শতাংশ" in quote
    # The % must belong to THIS value (শতাংশ/% right after it, or
    # the fact's unit) — a শতাংশ elsewhere in the quote does not
    # make this number a percent.
    pct_adjacent = unit.strip() in ("%", "percent") or bool(
        re.match(r"\s*(" + _norm_bn_text("শতাংশ") + r"|%)", after))
    # A locative label after the number ('৯ জেলায়' = in 9
    # districts, '৫৩৯ হাসপাতালে' = in 539 hospitals) states where,
    # not that they exist — bare-count frames must not fire.
    _lab_norm = _norm_bn_text(label_bn or "")
    _lab_at = after.find(_lab_norm) if _lab_norm else -1
    _label_locative = _lab_at >= 0 and bool(re.match(
        _norm_bn_text(r"(য়|ে|তে)(\s|,|।|;|$)"),
        after[_lab_at + len(_lab_norm):]))
    # A range ('৭ থেকে ৮ শতাংশ') — the range itself is the fact:
    # 'The tax-GDP ratio is currently around 7 to 8%.' The single
    # value is one end and must never be composed alone. P2 slice
    # A: only a rate/percent-like measurable with % context may
    # state a range; any other label ('The District/Farmers/
    # Death/Days is currently around ...') abstains outright.
    _rm = re.match(r"\s*" + _norm_bn_text("থেকে") +
                   r"\s*([০-৯]+(?:\.[০-৯]+)?)", after)
    if _rm:
        _after_hi = after[_rm.end():]
        _pct_ctx = unit.strip() in ("%", "percent") or bool(
            re.match(r"\s*(" + _norm_bn_text("শতাংশ") + r"|%)",
                     _after_hi))
        _label_governs = bool(label_bn) and (
            _norm_bn_text(label_bn) in quote[:idx]
            or _norm_bn_text(label_bn) in _after_hi[:40])
        if label_en not in _MEASURABLE_EN or not _pct_ctx \
                or not _label_governs:
            return ""
        _hi = to_latin_digits(_rm.group(1))
        _cap = label_en[:1].upper() + label_en[1:]
        _be = "are" if _en_label_is_plural(label_en) else "is"
        return f"The {_cap} {_be} currently around {val} to {_hi}%."
    if not label_en:
        return ""
    # Forecast % (BIDS: growth / inflation 'may be').
    if status == "forecast" and pct and label_bn in ("প্রবৃদ্ধি",
                                                     "মূল্যস্ফীতি"):
        around = ("around " if re.search(_norm_bn_text("প্রায়") + r"\s*" + re.escape(v_bn),
                    quote) else "")
        period = " this fiscal year" if _norm_bn_text("চলতি অর্থবছরে") in quote else ""
        cap = label_en[:1].upper() + label_en[1:]
        return f"{cap} may be {around}{val}%{period}."
    # Won: 'জিতেছে <value>টি <label>' — the value right after the
    # verb, with the actor named just before it.
    m = re.search(_norm_bn_text("জিতেছে") + r"\s*" + re.escape(v_bn) + r"(?:টি|টা)?\s*",
                  quote)
    if m:
        actor = ""
        _best = -1
        for bn_a, en_a in _BN_ACTOR_EN.items():
            _i = quote.find(bn_a)
            if 0 <= _i < m.start() and _i > _best:
                _best, actor = _i, en_a
        if actor and label_en in ("seats", "wards"):
            _lab = _singularize_en_label(label_en) \
                if _is_one_value(val) else label_en
            return f"{actor} won {val} {_lab}."
    # Votes cast: '<value> শতাংশের বেশি ভোট পড়েছে'.
    if _norm_bn_text("ভোট পড়েছে") in quote and pct:
        more = "More than " if _norm_bn_text("বেশি") in quote else ""
        return f"{more}{val}% of votes were cast."
    # Held: 'ভোট হয়েছিল ... <value> <label>' / 'নির্বাচন অনুষ্ঠিত'.
    if (_norm_bn_text("ভোট হয়েছিল") in quote or _norm_bn_text("নির্বাচন অনুষ্ঠিত") in quote) and \
            label_en in ("seats", "wards", "municipalities", "regions"):
        _lab = _singularize_en_label(label_en) \
            if _is_one_value(val) else label_en
        return f"Voting was held in {val} {_lab}."
    # Level % (happened).
    if status == "happened" and pct and label_bn in ("প্রবৃদ্ধি",
                                                     "মূল্যস্ফীতি"):
        around = ("around " if re.search(_norm_bn_text("প্রায়") + r"\s*" + re.escape(v_bn),
                    quote) else "")
        cap = label_en[:1].upper() + label_en[1:]
        return f"{cap} was {around}{val}%."
    # Bare count of things (never a % value: 'আসন কমেছে ৫ শতাংশ'
    # is a change, not 'There are 5 seats.').
    if label_en in ("seats", "wards", "municipalities", "regions",
                    "hill councils") and not pct_adjacent \
            and not _label_locative:
        return _there_count_sentence(val, label_en)
    # Direction % (2026-12-19 story-count repair; P2 slice A
    # governing-subject root-fix): the quote carries কমেছে/বেড়েছে
    # and this value is its % — 'Exports fell 9.25%.' The subject
    # is the noun governing the verb (nearest known noun before
    # it, same clause), never the nearest noun before the value
    # anywhere in the quote ('Market fell 10%' when exports fell,
    # 'Water rose 54%' when oil did). A bare number after a
    # direction verb, a generic number/amount/bare-rate subject,
    # and a place/unit/time subject all abstain.
    _verb, _verb_at = _bn_direction_verb(quote)
    _verb_governs = _verb and not re.search(
        r"[।;]", quote[min(_verb_at, idx):max(_verb_at, idx)])
    if _verb_governs and _verb in ("falls", "rises"):
        if not pct_adjacent:
            return ""
        _lab_map = {_norm_bn_text(k): v
                    for k, v in _BN_LABEL_EN.items()}
        _subject = _governing_label_en(quote, _verb_at, _lab_map)
        if not _subject:
            return ""
        _subject = _direction_subject_en(_subject)
        _cap = _subject[:1].upper() + _subject[1:]
        _past = "fell" if _verb == "falls" else "rose"
        return f"{_cap} {_past} {val}%."
    if pct_adjacent:
        # Level %: only a measurable subject that actually sits
        # with the value ('The tax-GDP ratio was 7%.'); any other
        # label was a subject/value mismatch ('Dhaka was 95%').
        if status == "happened" and label_en in _MEASURABLE_EN \
                and label_bn and (
                    _norm_bn_text(label_bn) in quote[:idx]
                    or _norm_bn_text(label_bn) in after[:40]):
            _cap = label_en[:1].upper() + label_en[1:]
            return f"{_cap} was {val}%."
        return ""
    # Bare count with the noun right after the number
    # ('৬৫ টন সোনা' label সোনা is not adjacent; '২০০টি প্রতিষ্ঠান'
    # label প্রতিষ্ঠান is) — never an age, a date, a unit/time/
    # generic/place label, or an uncountable ('There are 5
    # water'). Verb and noun agree with the value: 'There are 9
    # districts.', 'There is 1 seat.'
    _bare_skip = ("months", "years", "days", "weeks", "hours",
                  "minutes", "percent", "tonnes", "crore", "lakh",
                  "thousand", "million", "billion", "taka",
                  "dollars", "acres", "hectares", "kilometres",
                  "metres", "megawatts", "number", "amount",
                  "rate", "first", "second", "new", "big",
                  "small", "national", "nuclear", "Bangladesh",
                  "India", "China", "Dhaka", "Chattogram", "Iran",
                  "Europe", "Rooppur", "Jamaat", "unit")
    if val.isdigit() and not _is_age_fact(quote, value) and \
            not _label_locative and \
            label_en not in _bare_skip and \
            label_en not in (_EN_UNCOUNTABLE - {"people"}) and \
            label_bn and _norm_bn_text(label_bn) in after[:24]:
        return _there_count_sentence(val, label_en)
    return ""



def contest_sentence_bn(quote, headline=""):
    """A by-election contest with no quantity fact: 'Four political
    parties, including the Bangladesh Nationalist Party (BNP) and
    Jamaat-e-Islami, are contesting the Kishoreganj-3 by-election'
    -> 'বিএনপি, জামায়াতে ইসলামীসহ চারটি দল কিশোরগঞ্জ-৩ আসনের
    উপনির্বাচনে প্রতিদ্বন্দ্বিতা করছে।' Every element comes from the
    story's own quote/headline; returns '' when the pattern does
    not match."""
    q = _clean(quote or "")
    if "contest" not in q.lower():
        return ""
    if "by-election" not in (_clean(headline or "").lower() + " " +
                             q.lower()):
        return ""
    m = re.search(r"(?i)\b(one|two|three|four|five|six|seven|eight)\b"
                  r"\s+political parties", q)
    if not m:
        return ""
    count_bn = _COUNT_WORD_BN[m.group(1).lower()]
    found = []
    for eng, bn in _PARTY_BN.items():
        mm = re.search(r"\b" + re.escape(eng) + r"\b", q, re.I)
        if mm:
            found.append((mm.start(), mm.end(), bn))
    # Longest match wins when names overlap ('Jamaat-e-Islami'
    # contains 'Jamaat').
    found.sort(key=lambda t: (t[1] - t[0]), reverse=True)
    names, spans = [], []
    for s, e, bn in found:
        if any(s < oe and e > os for os, oe in spans):
            continue
        spans.append((s, e))
        names.append((s, bn))
    names.sort()
    bn_names = [bn for _, bn in names]
    # The full name and its acronym are the same party — keep the
    # acronym ('the Bangladesh Nationalist Party (BNP)' -> বিএনপি).
    if "বিএনপি" in bn_names and "বাংলাদেশ জাতীয়তাবাদী দল" in bn_names:
        bn_names.remove("বাংলাদেশ জাতীয়তাবাদী দল")
    hm = re.search(r"([A-Za-z]+)-(\d+)", headline or "")
    const = ""
    if hm and hm.group(1).lower() in _DISTRICT_BN:
        const = _DISTRICT_BN[hm.group(1).lower()] + "-" + \
            to_bn_digits(hm.group(2))
    if not bn_names or not const:
        return ""
    party_part = ", ".join(bn_names) + "সহ"
    return (f"{party_part} {count_bn} দল {const} আসনের "
            f"উপনির্বাচনে প্রতিদ্বন্দ্বিতা করছে।")


def schedule_sentence_bn(quote):
    """'On 25 November, the Election Commission announced the
    election schedule ...' -> 'নির্বাচন কমিশন ২৫ নভেম্বর নির্বাচনের
    তফসিল ঘোষণা করেছে।' Returns '' when the pattern does not
    match."""
    q = _clean(quote or "")
    m = re.search(
        r"(?i)on\s+(\d{1,2})\s+(january|february|march|april|may|"
        r"june|july|august|september|october|november|december)\b"
        r".{0,80}?election commission announced the election schedule",
        q)
    if not m:
        return ""
    bn_mon = _BN_MONTHS.get(m.group(2).lower(), "")
    if not bn_mon:
        return ""
    return (f"নির্বাচন কমিশন {to_bn_digits(m.group(1))} {bn_mon} "
            f"নির্বাচনের তফসিল ঘোষণা করেছে।")


def is_photo_caption(quote):
    """True when the quote is a photo caption, not a news sentence:
    it describes the picture ('participates in a ceremony',
    'is pictured', 'FILE PHOTO'), never the event itself."""
    q = _clean(quote or "").lower()
    if q.startswith("file photo") or "file photo:" in q:
        return True
    if "is pictured" in q or "in this photo" in q or \
            "in the photo" in q or "pictured" in q:
        return True
    if re.search(r"\bparticipates in\b", q):
        return True
    # 'in action during the Men's 200m Butterfly Final' is a
    # caption, never a news sentence.
    if "in action during" in q:
        return True
    # A dash-separated event/location/date caption ('Milano
    # Cortina 2026 Olympics - Figure Skating - ... - Feb 15,
    # 2026.'): several ' - ' segments with a month-day-year
    # anywhere in it (the credit line follows the date).
    if q.count(" - ") >= 2 and re.search(
            r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)"
            r"\s+\d{1,2},\s+\d{4}", q):
        return True
    return False


def first_clause_en(quote):
    """The first complete sentence (or clause) of a verbatim quote:
    cut at ', which' / ', who' / ';' and keep it when it is a
    complete English sentence. Used for the EN one-liner/summary
    of stories with no quantity fact."""
    q = _clean(quote or "")
    if not q:
        return ""
    q = strip_attribution_en(q)
    if not q:
        return ""
    cut = re.split(r",\s+which\b|,\s+who\b|;\s*", q, maxsplit=1)[0]
    # The first sentence only: cut at the first '. ' followed by
    # a capital (a second sentence belongs to the summary, not
    # the one-liner).
    _m = re.search(r"\.\s+(?=[A-Z])", cut)
    if _m:
        cut = cut[:_m.start() + 1]
    s = close_sentence_en(cut)
    return s if is_complete_sentence_en(s) else ""


_ACTOR_EN = (
    ("government", "The government"), ("govt", "The government"),
    ("bangladesh bank", "Bangladesh Bank"),
    ("nrb bank", "NRB Bank"),
    ("cabinet", "The cabinet"), ("parliament", "Parliament"),
    ("imf", "The IMF"), ("adb", "The ADB"),
    ("ecnec", "Ecnec"),
    ("world bank", "The World Bank"),
    ("supreme court", "The Supreme Court"),
    ("election commission", "The Election Commission"),
    ("eastern refinery", "Eastern Refinery"),
    ("ministry of land", "The Ministry of Land"),
    ("undp", "UNDP"),
)


def _actor_en(quote, headline):
    """The FIRST actor mentioned in the quote — the subject that
    acts, not any actor mentioned later ('ADB has signed a $200m
    loan agreement with the government' -> The ADB, not the
    government)."""
    q = (_clean(quote) + " " + _clean(headline)).lower()
    best, best_at = None, None
    for eng, name in _ACTOR_EN:
        m = re.search(r"\b" + re.escape(eng) + r"\b", q)
        if m and (best_at is None or m.start() < best_at):
            best, best_at = name, m.start()
    if best:
        return best
    words = _clean(quote).split()
    if words and words[0].lower().strip(",") in (
            "government", "govt", "cabinet", "parliament"):
        return "The government"
    return "The authorities"


# ---------------------------------------------------------------------------
# Headlines — composed, never digit-swapped English
# ---------------------------------------------------------------------------

def compose_headline_bn(fact, headline=""):
    """A real Bengali headline for the lead fact: topic + change +
    value, headline style (no trailing verb needed — Bengali
    headlines are noun phrases; the one-liner carries the full
    sentence). Never the English headline with digits swapped.
    Returns '' when the fact cannot make one (no value, no
    usable label, Bengali-source — the caller falls back)."""
    if _is_ordinal_fact(fact.get("quote") or "", fact.get("value") or ""):
        return ""
    quote = _clean(fact.get("quote") or "")
    value = _clean(fact.get("value") or "")
    unit = _clean(fact.get("unit") or "")
    currency = _clean(fact.get("currency") or "") or \
        detect_currency(quote, value)
    status = _clean(fact.get("status") or "happened")
    if is_bn_text(quote) or not value:
        return ""
    label = fact_label_bn(fact_label_en(quote, value, unit, headline),
                          quote, value)
    if not label:
        return ""
    val_bn = bn_value(value, unit, currency)
    direction, _verb, _vc = fact_direction(quote, value, unit)
    bn_period, _en, is_comp = fact_period(quote, value)
    period = (" " + bn_period) if bn_period else ""
    relator = _relator(quote, value)
    unit_is_pct = str(unit).strip() in ("%", "percent")
    if status == "forecast":
        return f"{label}{period} {val_bn} হবে বলে পূর্বাভাস" if val_bn \
            else label
    if is_comp:
        return f"{label} {val_bn}" if val_bn else label
    if direction == "double":
        return f"{period.strip() + ' ' if period else ''}{label} দ্বিগুণ হয়ে {val_bn}" if val_bn else label
    if direction == "up":
        if not val_bn:
            return label
        if re.search(r"by\s+more\s+than", quote, re.I):
            return f"{label} {_bn_more_than(val_bn)} বেড়েছে"
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{label} {val_bn} বেড়েছে"
        return f"{label} বেড়ে {val_bn}"
    if direction == "down":
        if not val_bn:
            return label
        if re.search(r"by\s+more\s+than", quote, re.I):
            return f"{label} {_bn_more_than(val_bn)} কমেছে"
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{label} {val_bn} কমেছে"
        return f"{label} {val_bn}-এ নেমেছে"
    if direction == "approval":
        return f"{label} {val_bn} অনুমোদন" if val_bn else f"{label} অনুমোদন"
    if direction == "announce":
        return f"{label} ঘোষণা"
    if val_bn:
        return f"{label} {val_bn}"
    return label


def compose_headline_en(fact, headline=""):
    """An English headline for the lead fact — used ONLY when no
    English headline exists (Bengali-source stories). English-source
    stories keep their real article headline. Returns '' when the
    fact cannot make one."""
    if _is_ordinal_fact(fact.get("quote") or "", fact.get("value") or ""):
        return ""
    quote = _clean(fact.get("quote") or "")
    value = _clean(fact.get("value") or "")
    unit = _clean(fact.get("unit") or "")
    currency = _clean(fact.get("currency") or "") or \
        detect_currency(quote, value)
    if is_bn_text(quote):
        return ""
    label = fact_label_en(quote, value, unit, headline)
    if not label:
        return ""
    val_en = en_value(value, unit, currency)
    direction, _verb, _vc = fact_direction(quote, value, unit)
    _bn, en_period, _c = fact_period(quote, value)
    period = (" " + en_period) if en_period else ""
    relator = _relator(quote, value)
    unit_is_pct = str(unit).strip() in ("%", "percent")
    cap = label[:1].upper() + label[1:] if label else label
    if direction == "double":
        return f"{cap} nearly doubles to {val_en}{period}" if val_en else cap
    if direction == "up":
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{cap} rises by {val_en}{period}" if val_en else cap
        return f"{cap} rises to {val_en}{period}" if val_en else cap
    if direction == "down":
        if relator == "by" or (relator == "" and unit_is_pct):
            return f"{cap} falls by {val_en}{period}" if val_en else cap
        return f"{cap} falls to {val_en}{period}" if val_en else cap
    if direction == "approval":
        return f"{cap} approved {val_en}" if val_en else f"{cap} approved"
    if val_en:
        return f"{cap} at {val_en}{period}"
    return cap


# A sentence ending that dangles: a trailing comma/quote, a
# conjunction or preposition, or a bare attribution verb.
_DANGLING_END_RE = re.compile(
    r"(,\s*\"?\s*$|\b(and|but|or|so|to|of|in|on|at|for|with|by|from|"
    r"according to|said|told)\s*\.?\s*$)", re.I)

# A trailing attribution ('... low," he told The Business
# Standard.' / '..., Asma Khan said.') — removed so the sentence
# stands on its own. A named attribution is 1-3 capitalised words
# before told/said; a lowercase role ('the minister said') is not
# one — it is part of the sentence.
_ATTRIBUTION_RE = re.compile(
    r"(?:,\s*\"?\s*|\s+\"\s*)(?:he|she|they|it|"
    r"[A-Z][\w.]*(?:\s+[A-Z][\w.]*){0,5})\s+(?:told|said)\b[^.]*\.?\s*$")


def strip_attribution_en(quote):
    """Remove a trailing dangling attribution ('... low," he told
    The Business Standard.') so the sentence stands on its own.
    Returns the cleaned sentence (terminal period ensured) or ''."""
    q = _clean(quote)
    # A photo credit is not part of the sentence ('... on 29
    # November 2026 Courtesy of the Ministry of Commerce.' — a
    # caption tail that rode into the quote). Strip it, keeping
    # the news. (2026-12-10, Phase A Dec 1 CA06.)
    q = re.sub(r"(?i)\s+courtesy of [^.]*\.?\s*$", ".", q).strip()
    q = re.sub(r"(?i)\s+photo(?:\s+by)?\s*[:\-][^.]*\.?\s*$", ".",
               q).strip()
    q = q.rstrip(",").strip()
    if q and q[-1:] not in ".?!":
        q += "."
    _stripped = _ATTRIBUTION_RE.sub("", q).strip().rstrip(",").strip()
    if _stripped and _stripped[-1:] not in ".?!":
        _stripped += "."
    # Keep the strip only when it leaves a sentence that stands on
    # its own. When the ', X said' is the sentence's main verb
    # ('Referring to election-related legal disputes, Sanaullah
    # said around 50 petitions had been filed...'), stripping eats
    # the main clause and leaves a participial fragment — keep the
    # whole quote instead. (2026-12-10, Phase A Dec 1 CA04.)
    if _stripped and _stripped != q and \
            not is_complete_sentence_en(_stripped) and \
            is_complete_sentence_en(q):
        return q
    return _stripped if _stripped else q


def close_sentence_en(text):
    """A headline or phrase closed as a sentence: cleaned, terminal
    period ensured, trailing attribution stripped."""
    s = strip_attribution_en(text)
    if s and s[-1:] not in ".?!":
        s += "."
    return s


def is_complete_sentence_en(text):
    """A verbatim English quote usable as a summary sentence:
    starts capitalised, ends with terminal punctuation, has a
    verb, is not a fragment or a dangling attribution."""
    s = _clean(text)
    if len(s.split()) < 5:
        return False
    if not s[:1].isupper():
        return False
    if s[-1:] not in ".?!":
        return False
    if _DANGLING_END_RE.search(s):
        return False
    low = s.lower()
    if re.search(r",\"\s*(he|she|they)\s+(told|said)\b", low):
        return False
    # A verb must be present (auxiliary / common verb / -ed form).
    if not re.search(
            r"\b(is|are|was|were|has|have|had|will|would|can|could|"
            r"stood|fell|rose|doubled|widened|increased|decreased|"
            r"reached|approved|announced|launched|signed|began|held|"
            r"recorded|remained|reported|decided|cut|raised|grew|"
            r"jumped|surged|declined|dropped|climbed|expanded|"
            r"unveiled|expects|plans|begins|begun|took|made|gave|"
            r"wins|alleges|records|sweeps|slaps|urges|seeks|calls|breaks|serves|"
    r"falls|rises|doubles|exceeds|fall|rise|"
            r"faces|needs|remains|becomes|carries|shows|leads|follows|"
            r"brings|puts|keeps|goes|comes|happens|says|tells|asks|"
            r"warns|vows|pledges|hails|backs|rejects|claims|insists|"
            r"rules|orders|bans|opens|closes|starts|ends|marks|takes|"
            r"gives|sees|gets|sets|puts|keeps|finds|leaves|meets|"
            r"sent|sold|won|lost|paid|bought|brought|caught|taught|"
            r"thought|built|spent|lent|told|kept|left|met|hit|led|"
            r"read|drove|rode|wrote|chose|broke|spoke|woke|froze|"
            r"stole|wore|tore|bore|shut|split|swore|meant|dealt|"
            r"felt|slept|swept|said|"
            r"[a-z]+ed|[a-z]+ing)\b", low):
        return False
    # A leading participial phrase ('Referring to ...,', 'Speaking
    # at ...,') is not a sentence on its own — the verb must be in
    # the main clause after the comma. A noun that merely ends in
    # -ing ('Morning trading saw gains.') is not a participle.
    # (2026-12-10, Phase A Dec 1 CA04.)
    _first_w = s.split()[0].lower().strip(",;:") if s.split() else ""
    if _first_w.endswith("ing") and _first_w not in (
            "morning", "evening", "building", "ceiling", "feeling",
            "meaning", "during", "spring", "king", "ring", "thing",
            "something", "anything", "nothing"):
        _after = s.split(",", 1)[1] if "," in s else ""
        if not re.search(
                r"\b(is|are|was|were|has|have|had|will|would|can|"
                r"could|said|told|sent|sold|won|lost|paid|bought|"
                r"brought|caught|taught|thought|built|spent|lent|"
                r"kept|left|met|hit|led|read|drove|rode|wrote|"
                r"chose|broke|spoke|woke|froze|stole|wore|tore|"
                r"bore|shut|split|swore|meant|dealt|felt|slept|"
                r"swept|[a-z]+ed|[a-z]+s)\b", _after.lower()):
            return False
    # Never start mid-thought on a conjunction / relative pronoun.
    if re.match(r"(?i)^(and|but|while|which|who|whom|where|when|"
                r"although|though|despite|because|if|then|so)\b", s):
        return False
    return True


def headline_sentence_en(headline):
    """An English headline as a complete sentence (terminal period
    added). Headlines are complete statements; the period makes
    them sentences. Returns '' for an empty headline."""
    h = _clean(headline)
    if not h:
        return ""
    if h[-1:] not in ".?!":
        h += "."
    return h




# ---------------------------------------------------------------------------
# Fact cards: first line is a question, middle big words are the answer
# (Rudro 2026-12-09). The labels stored in the data ARE the questions,
# in the card's own language; the value carries its qualifier
# ('More than 30%' / '৩০% এর বেশি') — a bound is never stated as an
# exact number. Returns '' when no clean question can be formed: the
# caller skips such a fact rather than shipping a nonsense card.
# ---------------------------------------------------------------------------

# Plural nouns with no trailing 's' (for the English article rule).
_PLURAL_NO_S = {
    "people", "women", "children", "men", "police", "staff", "data",
    "cattle", "youth",
}

# A word ending in 's' that is NOT plural: 'trade surplus' is one
# surplus, 'business' is one business.
_SINGULAR_S_END = {
    "surplus", "status", "business", "news", "economics", "physics",
    "mathematics", "gas", "class", "crisis", "analysis", "basis",
    "focus", "glass", "boss", "loss", "cross", "access", "process",
    "progress", "success", "address", "interest", "stress", "chaos",
    "bias", "canvas", "virus", "alias",
}

# English people-words (a plural people label with a % value asks
# 'What percentage are women?').
_EN_PEOPLE = {
    "women", "men", "people", "children", "girls", "boys", "students",
    "teachers", "farmers", "workers", "members", "persons", "patients",
    "voters", "youth", "elderly", "girls", "babies", "officials",
    "employees", "residents", "citizens", "passengers", "travellers",
}

# Bengali person-nouns: a count of these asks 'কতজন?', anything else
# countable asks 'কতটি?'.
_BN_PEOPLE = {
    "মানুষ", "নারী", "শিশু", "শিক্ষার্থী", "শিক্ষক", "অধ্যাপক",
    "কর্মী", "শ্রমিক", "ডাক্তার", "চিকিৎসক", "রোগী", "ভোটার",
    "সদস্য", "বিনিয়োগকারী", "কর্মকর্তা", "কর্মচারী", "ছাত্র",
    "ছাত্রী", "মহিলা", "পুরুষ", "ব্যক্তি", "নাগরিক", "অভিনেতা",
    "খেলোয়াড়", "সাংবাদিক", "পুলিশ", "সেনা", "জেলে", "কৃষক",
    "মজুর", "প্রার্থী", "নেতা", "মন্ত্রী", "সাংসদ", "বিচারক",
    "আইনজীবী", "নার্স", "শিক্ষিকা", "জনগণ", "শ্রোতা", "দর্শক",
    "ক্রেতা", "বিক্রেতা", "উদ্যোক্তা", "গবেষক", "বিজ্ঞানী",
    "যাত্রী", "অতিথি", "দর্শনার্থী", "পর্যটক", "অভিবাসী",
    "শরণার্থী", "বন্দি", "আসামি", "সাক্ষী", "গ্রাহক",
    "আবেদনকারী", "ভোক্তা",
}

# Bengali uncountable nouns: 'পরিমাণ কত?' not 'পরিমাণ কতটি?'.
_BN_UNCOUNTABLE = {
    "পরিমাণ", "হার", "অর্থ", "টাকা", "মূল্য", "দাম", "অনুপাত",
    "গড়", "শতাংশ", "মাত্রা", "পরিমাপ", "সক্ষমতা", "ক্ষমতা",
    "ধারণক্ষমতা", "দূরত্ব", "উচ্চতা", "দৈর্ঘ্য", "প্রস্থ",
    "আয়তন", "ওজন",
}

# A scaled number on a money noun is money, not a count
# ('annual sales of USD 1 billion' is not 1 sale).
_EN_MONEY_NOUNS = {
    "sales", "revenue", "exports", "imports", "profit", "earnings",
    "income", "loans", "deposits", "reserves", "budget", "deficit",
    "surplus", "wage", "price", "value", "cost", "spending",
    "investment", "turnover", "remittance", "remittances",
    "collection", "allocation", "fund", "funds", "capital",
    "assets", "liabilities", "debt", "grant", "aid", "donation",
    "fee", "fees", "tax", "taxes", "tariff", "duty", "salary",
    "pay", "pension", "allowance", "subsidy", "compensation",
    "fine", "penalty", "rent", "interest", "dividend", "bond",
    "share", "shares", "stock", "equity", "premium",
}

_BN_MONEY_NOUNS = {
    "বিক্রি", "রাজস্ব", "রপ্তানি", "আমদানি", "মুনাফা", "আয়",
    "ঋণ", "আমানত", "রিজার্ভ", "বাজেট", "ঘাটতি", "উদ্বৃত্ত",
    "মজুরি", "দাম", "মূল্য", "ব্যয়", "বিনিয়োগ", "মূলধন",
    "সম্পদ", "দায়", "অনুদান", "কর", "ভাতা", "ভাড়া", "সুদ",
    "লভ্যাংশ", "বন্ড", "শেয়ার", "প্রিমিয়াম",
}

# Bengali names of the publications the engine reads (for BN records
# such as the opinion card, whose value is the publication name).
PUB_BN = {
    "The Business Standard": "দ্য বিজনেস স্ট্যান্ডার্ড",
    "The Daily Star": "দ্য ডেইলি স্টার",
    "Dhaka Tribune": "ঢাকা ট্রিবিউন",
    "The Financial Express": "দ্য ফাইন্যান্সিয়াল এক্সপ্রেস",
    "Prothom Alo Bangla": "প্রথম আলো",
    "Prothom Alo English": "প্রথম আলো (ইংরেজি)",
    "Prothom Alo": "প্রথম আলো",
    "The New Age": "নিউ এজ",
    "Jugantor": "যুগান্তর",
    "Ittefaq": "ইত্তেফাক",
    "bdnews24": "বিডিনিউজ টোয়েন্টিফোর",
    "Bangla Tribune": "বাংলা ট্রিবিউন",
    "Jago News 24": "জাগো নিউজ ২৪",
    "UNB": "ইউএনবি",
    "BSS": "বিএসএস",
}


def pub_bn(name):
    """Bengali name of a publication; '' when unknown (never guess)."""
    return PUB_BN.get(_clean(name or ""), "")


def _is_plural_word(word):
    w = (word or "").lower().rstrip("'")
    if not w:
        return False
    if w in _PLURAL_NO_S:
        return True
    if w in _SINGULAR_S_END:
        return False
    # A word ending in 'ss' is never plural (plurals of 'ss'
    # words end in 'es': 'classes', 'losses'). 'us'/'is'/'ics'
    # are NOT used as suffix rules: 'TEUs' is plural, 'surplus'
    # is singular — the set above carries the known singulars.
    if w.endswith("ss"):
        return False
    return w.endswith("s")


def _is_plural_label(label):
    lab = _clean(label or "")
    if not lab:
        return False
    # 'minimum monthly wage for garment workers' is singular
    # ('wage'), not plural ('workers'): the head noun is the
    # part before ' for ' / ' of '.
    for _sep in (" for ", " of "):
        if _sep in lab.lower():
            head = lab.lower().split(_sep)[0].strip()
            if head:
                return _is_plural_word(head.split()[-1])
    return _is_plural_word(lab.split()[-1])


def _is_name_label(label):
    """A proper-name label ('Chittagong Dry Dock Limited', 'new
    Mooring Container Terminal', 'India') — not a countable
    subject, so a count question must come from the noun after
    the number in the quote, not from the label."""
    words = _clean(label or "").split()
    if not words:
        return False
    if len(words) == 1:
        return words[0][0].isupper() and words[0][1:].islower() \
            if len(words[0]) > 1 else False
    return any(w and w[0].isupper() and not w.isupper()
               for w in words[1:])


def _pluralize_en(word):
    w = _clean(word or "")
    if not w or _is_plural_word(w):
        return w
    if w.endswith(("s", "x", "z", "ch", "sh")):
        return w + "es"
    if len(w) > 1 and w.endswith("y") and w[-2] not in "aeiou":
        return w[:-1] + "ies"
    return w + "s"


def _art_en(label):
    """'the <label>' unless the label is plural, a proper name, or a
    possessive — 'the current account deficit', 'capital machinery
    imports', 'India', \"Bangladesh's reserves\"."""
    lab = _clean(label or "")
    if not lab:
        return lab
    words = lab.split()
    first = words[0]
    if first.lower() == "the":
        return lab
    if first.endswith(("'s", "’s")):
        return lab
    if _is_plural_label(lab):
        return lab
    if len(first) > 1 and first[0].isupper() and first[1:].islower():
        return lab
    return "the " + lab


def _poss_en(label):
    """Possessive of a label: \"Coetze's\", \"India's\",
    \"the five-time Olympic medallist's\"."""
    art = _art_en(label)
    if not art:
        return art
    if art.endswith(("'s", "’s")):
        return art
    if art.endswith("s"):
        return art + "'"
    return art + "'s"


def _gen_bn(label):
    """Bengali genitive suffix: 'ভারতের', 'কোয়েটজের', 'ঘাটতির' —
    'র' after a vowel, 'ের' after a consonant."""
    lab = _clean(label or "")
    if not lab:
        return lab
    _vowels = set("অআইঈউঊঋএঐওঔািীুূৃেৈোৌয়")
    if lab[-1] in _vowels:
        return lab + "র"
    return lab + "ের"


def fact_qualifier(quote, value):
    """The qualifier on a fact's number, from the words immediately
    before the number in the fact's own clause: 'fell by more than
    30%' -> 'more than'; 'rose nearly 50%' -> 'nearly'. A qualifier
    on another word is NOT taken: 'nearly doubled to $2b' has no
    qualifier on the $2b (the 'nearly' is on 'doubled'). Returns
    one of 'more than' / 'over' / 'nearly' / 'around' / 'at least' /
    'up to' / 'less than' / ''."""
    if not quote or not value:
        return ""
    clause = _fact_clause(quote, value)
    val = str(value).replace(",", "")
    idx = clause.find(val)
    if idx < 0:
        idx = clause.find(str(value))
    if idx < 0:
        return ""
    before = clause[max(0, idx - 28):idx].lower()
    before = re.sub(r"[^a-z ]", " ", before)
    words = before.split()
    tail = " ".join(words[-3:])
    if tail.endswith("more than"):
        return "more than"
    if tail.endswith("less than"):
        return "less than"
    if tail.endswith("at least"):
        return "at least"
    if tail.endswith("up to"):
        return "up to"
    if words and words[-1] in ("nearly", "almost"):
        return "nearly"
    if words and words[-1] in ("around", "approximately", "about"):
        return "around"
    if words and words[-1] == "over":
        return "over"
    return ""


def qualify_value_en(value, qual):
    """'30%' + 'more than' -> 'More than 30%'."""
    v = _clean(value or "")
    if not v or not qual:
        return v
    return {"more than": "More than ", "over": "Over ",
            "nearly": "Nearly ", "around": "Around ",
            "at least": "At least ", "up to": "Up to ",
            "less than": "Less than "}.get(qual, "") + v


def qualify_value_bn(value, qual):
    """'৩০%' + 'more than' -> '৩০% এর বেশি'; '২ বিলিয়ন ডলার' +
    'more than' -> '২ বিলিয়ন ডলারের বেশি'."""
    v = _clean(value or "")
    if not v or not qual:
        return v
    if qual in ("more than", "over"):
        if v.endswith("%"):
            return v + " এর বেশি"
        if v and v[-1].isdigit():
            return v + "-এর বেশি"
        return _gen_suffix_bn(v, "বেশি")
    if qual == "less than":
        if v.endswith("%"):
            return v + " এর কম"
        if v and v[-1].isdigit():
            return v + "-এর কম"
        return _gen_suffix_bn(v, "কম")
    if qual in ("nearly", "around"):
        return "প্রায় " + v
    if qual == "at least":
        return "কমপক্ষে " + v
    if qual == "up to":
        return "সর্বোচ্চ " + v
    return v


def _gen_suffix_bn(value, word):
    """'<value>' + genitive + ' <word>': '২ বিলিয়ন ডলারের বেশি'."""
    v = _clean(value or "")
    if not v:
        return v
    _vowels = set("অআইঈউঊঋএঐওঔািীুূৃেৈোৌয়")
    if v[-1] in _vowels:
        return v + "র " + word
    return v + "ের " + word


def unit_is_fragment(unit, quote):
    """True when a unit is only the head of a longer word in the
    quote ('second' in 'secondary education teachers' — the fact
    counts teachers, it is not measured in seconds). A standalone
    unit ('seconds' in 'clocked 47.89 seconds') is not a fragment."""
    u = _clean(unit or "").lower()
    if not u or len(u) < 3:
        return False
    words = re.findall(r"[A-Za-z]+", _clean(quote or ""))
    lowered = [w.lower() for w in words]
    if u in lowered:
        return False
    return any(w.startswith(u) and len(w) > len(u) + 1 for w in lowered)


def recover_unit(value, quote):
    """Unit the fact extraction dropped, read back off the quote:
    a bare number followed at once by '%' ('71%') or ' percent',
    or preceded at once by 'Tk'/'$'. Returns '%' / 'Tk' / 'USD' /
    '' — only when the quote shows it next to this number."""
    if not quote or not value:
        return ""
    v = re.escape(str(value).replace(",", ""))
    q = _clean(quote)
    if re.search(rf"{v}\s*%", q) or re.search(
            rf"{v}\s+percent\b", q, re.I):
        return "%"
    # A temperature ('Bolivia was 2.8C warmer'): the number is
    # followed at once by C (Celsius), not by a word starting
    # with C — the word boundary after C is what keeps '2 C' in
    # '2 Companies' from matching.
    if re.search(rf"{v}\s*C\b", q):
        return "°C"
    idx = q.find(str(value))
    if idx < 0:
        idx = q.find(str(value).replace(",", ""))
    if idx > 0:
        before = q[max(0, idx - 4):idx]
        if before.rstrip().endswith("Tk"):
            return "Tk"
        if before.rstrip().endswith("$"):
            return "USD"
    return ""


def _bn_is_people(label_bn):
    lab = _clean(label_bn or "")
    if not lab:
        return False
    words = lab.split()
    if any(w in _BN_PEOPLE for w in words):
        return True
    return lab.endswith(("কারী", "কর্মী", "জীবী", "দার"))


def _en_is_people(label):
    words = [w.lower().strip("'") for w in _clean(label or "").split()]
    return any(w in _EN_PEOPLE for w in words)


# Words after a number that are NOT the counted noun: units, time
# words, prepositions, verbs.
_NOUN_AFTER_STOP = {
    "percent", "per", "in", "on", "at", "by", "for", "from", "to",
    "of", "with", "as", "during", "after", "before", "up", "down",
    "more", "less", "than", "a", "an", "and", "the", "was", "were", "is",
    "are", "has", "have", "had", "will", "would", "equivalent",
    "across", "throughout", "within", "among", "between", "around",
    "over", "under", "near", "along", "behind", "beyond", "through",
    "into", "onto", "upon", "via", "amid", "despite", "towards",
    "toward",
    "years", "year", "months", "month", "days", "day", "weeks",
    "week", "hours", "hour", "minutes", "minute", "seconds", "second",
    "tonnes", "tonne", "kg", "km", "metres", "meters", "crore",
    "billion", "million", "lakh", "thousand", "times",
}

# Scale words after a number are skipped, not taken as the noun
# ('12 million passengers' -> 'passengers').
_SCALE_WORDS = {"million", "billion", "thousand", "lakh", "crore",
                "trillion"}

# Uncountable nouns: 'How much traffic?' not 'How many traffics?'.
_EN_UNCOUNTABLE = {
    "traffic", "information", "equipment", "furniture", "research",
    "money", "water", "electricity", "power", "news", "advice",
    "knowledge", "progress", "work", "pollution", "corruption",
    "weather", "evidence", "feedback", "luggage", "homework",
}

# A label ending in one of these is a level, never a count
# ('tax-GDP ratio' is 7%, not 7 ratios).
_LEVEL_WORDS = {
    "ratio", "rate", "index", "average", "proportion", "percentage",
    "share",
}


def _noun_after_number(quote, value):
    """The counted noun right after a number in the quote:
    'handled 3,366 containers' -> 'containers'; 'top 10 exporting
    industrial groups' -> 'exporting industrial groups'. Returns
    '' when the word after the number is a unit, a time word, or a
    preposition."""
    q = _clean(quote or "")
    _m = None
    for _v in (str(value), str(value).replace(",", "")):
        _m = re.search(rf"{re.escape(_v)}\s+", q)
        if _m:
            break
    if not _m:
        return ""
    rest = q[_m.end():]
    words = []
    for tok in re.split(r"\s+", rest):
        w = tok.strip(".,;:!?()\"'’")
        if not w:
            break
        if w.lower() in _SCALE_WORDS:
            continue
        if w.lower() in _NOUN_AFTER_STOP or not w[0].isalpha():
            break
        if w[0].isupper() and words:
            break
        # Acronyms keep their case ('TEUs'); ordinary words are
        # lowercased ('Containers' -> 'containers').
        _core = w[:-1] if w.endswith("s") and len(w) > 1 else w
        if _core.isupper() and len(_core) > 1:
            words.append(w)
        else:
            words.append(w[0].lower() + w[1:] if w[0].isupper() else w)
        if len(words) >= 3:
            break
        if tok != w:
            break
    if not words:
        return ""
    phrase = " ".join(words)
    if words[0] in _NOUN_AFTER_STOP:
        return ""
    # A trailing participle is a relative clause, not part of the
    # counted noun ('54 common rivers shared' -> 'common rivers',
    # never 'common rivers shareds'). (2026-12-10, Phase A Dec 2
    # CA14.)
    while len(words) > 1 and (words[-1].lower() in (
            "analysed", "analyzed", "surveyed", "covered",
            "examined", "reviewed", "handled", "managed",
            "notched", "recorded", "registered", "posted",
            "record", "demonstrated", "shared", "diagnosed",
            "counted", "tested", "confirmed", "killed", "injured",
            "wounded", "displaced", "affected", "arrested",
            "detained", "hospitalised", "hospitalized",
            "vaccinated", "enrolled", "employed", "selected",
            "elected", "appointed", "reported") or
            words[-1].lower().endswith("ed")):
        words = words[:-1]
    return _pluralize_en(words[-1]) if len(words) == 1 else \
        " ".join(words[:-1] + [_pluralize_en(words[-1])])


_BN_VERBS = (
    "রয়েছে", "রয়েছেন", "আছে", "হয়েছে", "হয়েছিল", "হয়েছেন",
    "ছিল", "ছিলেন", "করেছে", "করেছিল", "দাঁড়িয়েছে", "গেছে",
    "এসেছে", "পড়েছে", "বেড়েছে", "কমেছে", "উঠেছে", "নেমেছে",
    "দিয়েছে", "দিয়েছিল", "নিয়েছে", "পেয়েছে", "চালু", "ভাগ",
    "বিভক্ত", "প্রতিহত", "ধ্বংস", "আটক", "গ্রেপ্তার", "নিহত",
    "আহত",
)


def _bn_phrase_before_verb(rest):
    """A noun phrase cut at the first verb: 'কনটেইনার রয়েছে' ->
    'কনটেইনার'; 'ইউক্রেনীয় ড্রোন প্রতিহত করা হয়েছে' ->
    'ইউক্রেনীয় ড্রোন'; 'যাত্রী সামলাতে পারবে' -> 'যাত্রী'."""
    _pat = r"\s+(?:" + "|".join(_BN_VERBS) + r")(?=\s|$|[।,;])"
    _head = re.split(_pat, _clean(rest or ""))[0].strip()
    _head = _head.rstrip("।,; ").strip()
    _words = _head.split()
    if not _words:
        return ""
    # An inflected first word ('অঞ্চলে ভাগ করে' — 'in regions')
    # means the sentence counts something else: fall back to the
    # label rather than shipping a case-marked fragment.
    if _words[0].endswith(("ে", "কে", "তে", "রে")):
        return ""
    # Cut at the first infinitive / future / progressive verb
    # after the first word ('যাত্রী সামলাতে পারবে' -> 'যাত্রী').
    _cut = len(_words)
    for _i in range(1, len(_words)):
        if _words[_i].endswith(("তে", "বে", "বেন", "ছে", "ছেন",
                                "চ্ছে", "চ্ছেন")):
            _cut = _i
            break
    return " ".join(_words[:min(_cut, 3)])


def _bn_noun_after_number(bn_sentence, value):
    """The counted noun after a Bengali number: '৫,৮৫০টি টিইইউ
    রয়েছে।' -> ('টিইইউ', 'টি'); '১০ জন নারী রয়েছে।' ->
    ('নারী', 'জন'); '১০টি রপ্তানিকারক শিল্পগোষ্ঠী রয়েছে।' ->
    ('রপ্তানিকারক শিল্পগোষ্ঠী', 'টি'); '১২ মিলিয়ন যাত্রী' ->
    ('যাত্রী', 'জন'). Returns ('', '') when the sentence does
    not carry a classifier or scale word + noun."""
    s = _clean(bn_sentence or "")
    for _bv in (to_bn_digits(str(value)),
                to_bn_digits(str(value).replace(",", ""))):
        _m = re.search(rf"{re.escape(_bv)}\s*(টি|জন)\s+([^।]+)", s)
        if _m:
            _phrase = _bn_phrase_before_verb(_m.group(2))
            if _phrase:
                return _phrase, _m.group(1)
            return "", ""
        _m = re.search(rf"{re.escape(_bv)}\s*(?:মিলিয়ন|বিলিয়ন|"
                       rf"হাজার|লাখ|কোটি|ট্রিলিয়ন)\s+([^।]+)", s)
        if _m:
            _phrase = _bn_phrase_before_verb(_m.group(1))
            if _phrase:
                _cls = "জন" if _bn_is_people(_phrase) else "টি"
                return _phrase, _cls
            return "", ""
    return "", ""


def _is_time_value(quote, value):
    """A bare integer that is a time span ('2 years after',
    '25 years'), not a count."""
    q = _clean(quote or "")
    idx = q.find(str(value))
    after = q[idx + len(str(value)):idx + len(str(value)) + 16].lower() \
        if idx >= 0 else ""
    return any(w in after for w in ("year", "month", "day", "week",
                                    "hour", "minute"))


_MEASURE_UNITS = {
    "tonnes", "tonne", "metres", "meters", "metre", "meter",
    "cusecs", "kg", "kilometres", "kilometers", "kilometre",
    "kilometer",
}
_DISTANCE_UNITS = {"km", "kilometres", "kilometers", "kilometre",
                   "kilometer", "miles", "mile"}

_PARTICIPLES = {
    "sold", "raised", "collected", "spent", "invested", "imported",
    "exported", "lent", "borrowed", "disbursed", "allocated",
    "earned", "paid", "issued", "signed", "approved", "announced",
    "bought", "purchased", "recovered", "seized", "distributed",
    "supplied", "delivered",
    # 2026-12-10 (Phase A): 'votes counted', 'women diagnosed',
    # 'cases confirmed' and friends — without these the participle
    # branch below never fires for them.
    "counted", "diagnosed", "tested", "confirmed", "killed",
    "injured", "wounded", "displaced", "affected", "arrested",
    "detained", "hospitalised", "hospitalized", "vaccinated",
    "enrolled", "employed", "selected", "elected", "appointed",
    "recorded", "reported", "covered",
}


def _count_question_en(lab, quote, v):
    """'How many seats?' — the count question for a label. Prefers
    the noun after the number in the quote ('handled 3,366
    containers' -> 'How many containers?'); a proper-name label
    uses its own words when the noun is only its first word
    ('13 Palli Bidyut Samities'). Returns '' when no clean count
    question can be formed."""
    low = lab.lower()
    plural = _is_plural_label(lab)
    noun = _noun_after_number(quote or "", v)
    if _is_name_label(lab) or low.startswith(
            ("list of ", "number of ", "total of ")):
        if noun:
            _nw = noun.split()
            _nw_sing = [w[:-1] if w.endswith("s") and not
                        w.endswith("ss") else w for w in _nw]
            _lw = [w.lower() for w in lab.split()]
            if _lw[:len(_nw)] == _nw_sing:
                return "How many " + lab + "?"
            return "How many " + noun + "?"
        return ""
    if noun and not plural:
        return "How many " + noun + "?"
    if plural:
        return "How many " + lab + "?"
    return "How many " + " ".join(
        lab.split()[:-1] + [_pluralize_en(lab.split()[-1])]) + "?"


def _singular_en(word):
    """'passengers' -> 'passenger'; 'TEUs' stays an acronym."""
    w = (word or "").strip()
    if not w or w.isupper():
        return w
    low = w.lower()
    if low in _SINGULAR_S_END:
        return w
    if low.endswith("ies") and len(low) > 3:
        return w[:-3] + "y"
    if low.endswith(("ses", "xes", "zes", "ches", "shes")):
        return w[:-2]
    if low.endswith("s") and not low.endswith("ss"):
        return w[:-1]
    return w


def _translate_en_noun_bn(noun):
    """An English counted noun into Bengali via the topic
    glossary: 'passengers' -> 'যাত্রী'. Returns '' when any word
    has no Bengali form (the caller falls back to the label)."""
    words = [w for w in re.split(r"[\s\-]+", (noun or "").strip())
             if w]
    if not words:
        return ""
    out = []
    for i, w in enumerate(words):
        if w.isupper():
            # An acronym with a Bengali form takes it ('LC' ->
            # 'এলসি'); one without returns '' from the whole noun
            # rather than leaking Latin into a Bengali question.
            bn_ac = BN_TOPIC.get(w.lower())
            if bn_ac:
                out.append(bn_ac)
                continue
            return ""
        cand = w if i < len(words) - 1 else _singular_en(w)
        bn = BN_TOPIC.get(cand.lower())
        if not bn:
            return ""
        out.append(bn)
    return " ".join(out)


def en_count_noun(question):
    """The counted noun out of an EN count question: 'How many
    passengers a year?' -> 'passengers'; 'How many TEUs?' ->
    'TEUs'. Returns '' for non-count questions."""
    q = _clean(question or "")
    m = re.match(r"(?i)^how many\s+(.+?)\s*(?:a year)?\s*\?$", q)
    if not m:
        return ""
    return m.group(1).strip()


def _count_question_bn(lab, bn_sentence, v, en_noun=""):
    """'আসন কতটি?' — the Bengali count question. Prefers the noun
    the sentence counts ('৫,৮৫০টি টিইইউ' -> 'কতটি টিইইউ?').
    When the Bengali sentence gives no noun (a broken sentence
    like 'Designed ১২ মিলিয়নে দাঁড়িয়েছে।'), the English counted
    noun is translated instead ('passengers' -> 'কতজন যাত্রী?')."""
    phrase, cls = _bn_noun_after_number(bn_sentence or "", v)
    if phrase:
        # People take 'জন' even when the sentence used 'টি'
        # ('৯৫টি অধ্যাপক' still asks 'কতজন অধ্যাপক?').
        if _bn_is_people(phrase) or _bn_is_people(lab):
            return "কতজন " + phrase + "?"
        return ("কতজন " if cls == "জন" else "কতটি ") + phrase + "?"
    if en_noun:
        bn_noun = _translate_en_noun_bn(en_noun)
        if bn_noun:
            if _bn_is_people(bn_noun) or _bn_is_people(lab):
                return "কতজন " + bn_noun + "?"
            return "কতটি " + bn_noun + "?"
    if _bn_is_people(lab):
        return lab + " কতজন?"
    if lab.split()[-1] in _BN_UNCOUNTABLE:
        return lab + " কত?"
    return lab + " কতটি?"


def fact_question_en(label, quote, value, unit, status="",
                     currency=""):
    """The fact-card question for an English label: first line of
    the card. 'What is the current account deficit?' -> '$2
    billion'; 'By how much did capital machinery imports fall?' ->
    'More than 30%'; 'How many seats?' -> '95'. Returns '' when no
    clean question can be formed (degenerate label or value) — the
    caller skips that fact."""
    lab = _clean(label or "")
    if not lab:
        return ""
    low = lab.lower()
    if low in ("date",):
        return "When was this published?"
    if low in ("opinion",):
        return "Where was this opinion published?"
    if low in ("percent", "percentage", "%"):
        # 'More than 71% of votes were cast.' -> 'What percentage
        # of votes were cast?'
        q = _clean(quote or "")
        m = re.search(r"(?i)\d[\d,]*\.?\d*\s*%\s+of\s+(.+?)\s*\.?\s*$",
                      q)
        if m:
            rest = re.sub(r"\s+", " ", m.group(1)).strip()
            rest = re.sub(r"^(were|was|is|are)\s+", "", rest)
            if rest:
                return "What percentage of " + rest + "?"
        return ""
    if not value:
        return ""
    v = str(value).strip()
    u = _clean(unit or "")
    direction, verb, _vc = fact_direction(quote or "", v, u)
    _bn_p, en_p, comp = fact_period(quote or "", v, status or "")
    art = _art_en(lab)
    plural = _is_plural_label(lab)
    # A verb-led label ('Designed to handle') is not a subject:
    # take the noun after the number in the quote instead.
    if re.match(r"(?i)^(designed|built|meant|aimed|set|made|planned)\b",
                lab):
        noun = _noun_after_number(quote or "", v)
        if noun:
            return "How many " + noun + " a year?" \
                if "a year" in (quote or "").lower() \
                else "How many " + noun + "?"
        return ""
    # A multiplier ('6 times more likely').
    if re.search(rf"{re.escape(v)}\s+times?\s+more\s+likely\b",
                 quote or "", re.I):
        m = re.match(r"(?i)^(.+?)\s+makes?\s+(.+)$", lab)
        if m:
            return ("How many times more likely does " +
                    m.group(1).strip() + " make " +
                    m.group(2).strip() + "?")
        return "How many times?"
    # A bare integer is a count — unless it is a time span, a
    # level ('tax-GDP ratio'), or an uncountable noun ('traffic').
    # A number with a scale word and no currency is also a count
    # ('8.52 lakh teachers' -> 'How many teachers?').
    _is_bare_count = re.fullmatch(r"\d[\d,]*", v) and not u
    _is_scaled_count = u.lower() in _SCALE_WORDS and not currency \
        and re.fullmatch(r"[\d,]+(?:\.\d+)?", v) \
        and lab.split()[-1].lower().rstrip("'") not in _EN_MONEY_NOUNS
    if _is_bare_count or _is_scaled_count:
        if _is_time_value(quote or "", v):
            return ""
        if lab.split()[-1].lower().rstrip("'") in _LEVEL_WORDS:
            pass
        elif lab.split()[-1].lower().rstrip("'") in _EN_UNCOUNTABLE:
            return "How much " + lab + "?"
        else:
            return _count_question_en(lab, quote or "", v)
    # A send ('Expatriate Bangladeshis sent $3.75 billion') — the
    # card asks how much was sent, never 'What are the senders?'.
    # A demand ('Delegates called for at least 40%') — the card
    # asks what was called for, never 'What are the delegates?'.
    # A target ('Bangladesh targets 5,000MW') — the card asks what
    # the target is, never 'What are Bangladesh targets?'.
    # (2026-12-10, Phase A Dec 2 CA03/CA13/CA11.)
    if direction == "send":
        _th = "the " if _en_the(lab) else ""
        return "How much did " + _th + art + " send?"
    if direction == "demand" and _demand_near(quote or "", v):
        _th = "the " if _en_the(lab) else ""
        return "What did " + _th + art + " call for?"
    if _is_target_fact(quote or ""):
        _tl = re.sub(r"(?i)\s+(targets?|aims?|plans?|seeks?|intends?)$",
                     "", lab).strip()
        if _tl:
            return "What is " + _poss_en(_tl) + " target?"
        return "What is the target?"
    if direction in ("overstate", "understate"):
        _w = "overstated" if direction == "overstate" \
            else "understated"
        return "By how much was " + art + " " + _w + "?"
    # A time ('47.89 seconds').
    if u.lower() in ("seconds", "second", "minutes", "minute",
                     "hours", "hour"):
        return "What was " + _poss_en(lab) + " time?"
    # A temperature ('Bolivia was 2.8C warmer than its November
    # norm'): not a score. Ask how much warmer/colder the place
    # was. Returns '' when the subject cannot be read off the
    # quote — the caller skips the fact rather than shipping a
    # 'C warmer's score' card.
    _tm = re.search(rf"{re.escape(v)}\s*C\s+(warmer|colder)\b",
                    quote or "", re.I)
    if _tm and re.fullmatch(r"\d+\.\d+", v):
        _sm = re.search(r"(?i)([A-Z][\w\-']*)\s+was\s+", quote or "")
        _subj = _sm.group(1) if _sm else ""
        if _subj:
            return (f"By how much was {_subj} "
                    f"{_tm.group(1).lower()}?")
        return ""
    # A bare decimal with no unit is a score ('0.676') — unless
    # the label already says 'score' ('What was the HDI score?').
    if re.fullmatch(r"\d+\.\d+", v) and not u:
        if "score" in low:
            if plural:
                return "What were " + lab + "?"
            return "What was " + art + "?"
        return "What was " + _poss_en(lab) + " score?"
    # '<noun> <participle>' ('dollars sold', 'amount raised') asks
    # its own question before the percent fallback ('99.7% of votes
    # counted' -> 'How many votes were counted?', never 'What is the
    # votes counted?'). (2026-12-10, Phase A Dec 1 CA02.)
    m = re.match(r"(?i)^(.+?)\s+([a-z]+)$", lab)
    if m and m.group(2).lower() in _PARTICIPLES:
        noun, part = m.group(1).strip(), m.group(2).lower()
        if noun.lower() == "amount":
            return "How much was " + part + "?"
        if _is_plural_word(noun.split()[-1]):
            return "How many " + noun + " were " + part + "?"
        return "How much " + noun + " was " + part + "?"
    # A percent.
    if u in ("%", "percent"):
        if low in ("match", "agreement"):
            return "How close was the " + lab + "?"
        if direction == "down":
            if re.search(r"\bfrom\s+" + re.escape(v),
                         quote or "", re.I):
                return "From what did " + art + " fall?"
            return "By how much did " + art + " fall?"
        if direction == "up":
            return "By how much did " + art + " rise?"
        if plural and _en_is_people(lab):
            return "What percentage are " + lab + "?"
        if plural:
            return "What are " + lab + "?"
        if comp:
            return "What was " + art + "?"
        return "What is " + art + "?"
    # A distance ('400 km east of Moscow').
    if u.lower() in _DISTANCE_UNITS:
        return "How far is " + art + "?"
    # A measured amount.
    if u.lower() in _MEASURE_UNITS:
        if _is_name_label(lab):
            _base = {"receives": "receive", "gets": "get",
                     "imports": "import", "exports": "export",
                     "produces": "produce", "uses": "use",
                     "consumes": "consume", "earns": "earn",
                     "sells": "sell", "buys": "buy"}.get(verb or "",
                                                          "get")
            return "How much does " + lab + " " + _base + "?"
        if plural:
            return "How much were " + lab + "?"
        return "How much " + lab + "?"
    # Money / measured amounts.
    if direction in ("down", "up") and _relator(quote or "", v) == "by":
        return ("By how much did " + art +
                (" fall?" if direction == "down" else " rise?"))
    if direction == "share":
        return "What share does " + art + " account for?"
    if plural:
        if comp:
            return "What were " + lab + "?"
        return "What are " + lab + "?"
    if comp:
        return "What was " + art + "?"
    return "What is " + art + "?"


def fact_question_bn(label_bn, bn_sentence, value, unit,
                     label_en="", currency="", en_noun="", quote=""):
    """The fact-card question for a Bengali label: 'চলতি হিসাবের
    ঘাটতি কত?' -> '২ বিলিয়ন ডলার'; 'মূলধন যন্ত্রপাতির আমদানি কত
    কমেছে?' -> '৩০% এর বেশি'. Returns '' when no clean question
    can be formed. `en_noun` is the counted noun from the English
    question ('passengers'), used only when the Bengali sentence
    gives no noun to count."""
    lab = _clean(label_bn or "")
    if not lab:
        return ""
    if lab in ("তারিখ",):
        return "এটি কবে প্রকাশিত হয়েছে?"
    if lab in ("মতামত",):
        return "মতামতটি কোথায় প্রকাশিত হয়েছে?"
    if lab in ("শতাংশ",):
        s = _clean(bn_sentence or "")
        m = re.search(r"\d[\d,]*\.?\d*\s*শতাংশ(?:ের বেশি)?\s+(.+)",
                      s)
        if m:
            after = re.split(r"[—–।]", m.group(1))[0].strip()
            after = re.sub(r"\s+", " ", after)
            if after:
                return "কত শতাংশ " + after + "?"
        return ""
    if not value:
        return ""
    v = str(value).strip()
    u = _clean(unit or "")
    s = _clean(bn_sentence or "")
    # A multiplier ('6 times more likely').
    if re.search(rf"{re.escape(v)}\s+times?\s+more\s+likely\b",
                 _clean(label_en or ""), re.I) or \
            re.match(r"(?i)^(.+?)\s+makes?\s+(.+)$",
                     _clean(label_en or "")):
        if re.match(r"(?i)^(.+?)\s+makes?\s+(.+)$",
                    _clean(label_en or "")):
            return lab + "কে কত গুণ বেশি সম্ভাব্য করে?"
        return ""
    # A bare integer is a count: prefer the noun the sentence
    # counts ('৫,৮৫০টি টিইইউ' -> 'কতটি টিইইউ?'). A number with a
    # scale word and no currency is also a count ('৮.৫২ লাখ শিক্ষক'
    # -> 'কতজন শিক্ষক?').
    _is_bare_count = re.fullmatch(r"\d[\d,]*", v) and not u
    _is_scaled_count = u.lower() in _SCALE_WORDS and not currency \
        and re.fullmatch(r"[\d,]+(?:\.\d+)?", v) \
        and lab.split()[-1] not in _BN_MONEY_NOUNS
    if _is_bare_count or _is_scaled_count:
        return _count_question_bn(lab, s, v, en_noun=en_noun)
    _dir = fact_direction(quote or "", v, u)[0] if quote else ""
    # A send / demand / target, as in the English builder.
    # (2026-12-10, Phase A Dec 2 CA03/CA13/CA11.)
    if _dir == "send":
        return lab + " কত পাঠিয়েছে?"
    if _dir == "demand" and _demand_near(quote or "", v):
        return lab + " কী দাবি জানিয়েছে?"
    if _is_target_fact(quote or ""):
        return _gen_bn(lab) + " লক্ষ্য কত?"
    if _dir in ("overstate", "understate"):
        return lab + (" কত বেশি দেখানো হয়েছিল?"
                      if _dir == "overstate"
                      else " কত কম দেখানো হয়েছিল?")
    if u in ("%", "percent", "শতাংশ"):
        if _bn_is_people(lab):
            return lab + " কত শতাংশ?"
        if "থেকে কমেছে" in s:
            return lab + " কত থেকে কমেছে?"
        if "কমেছে" in s or "কমে গেছে" in s:
            return lab + " কত কমেছে?"
        if "বেড়েছে" in s or "বেড়ে গেছে" in s:
            return lab + " কত বেড়েছে?"
        return lab + " কত?"
    if u.lower() in _DISTANCE_UNITS or u in ("কিলোমিটার",):
        return lab + " কত দূরে?"
    if u in ("seconds", "second", "minutes", "minute", "hours",
             "hour", "সেকেন্ড", "মিনিট", "ঘণ্টা"):
        return _gen_bn(lab) + " সময় কত?"
    # A temperature ('Bolivia was 2.8C warmer than its November
    # norm'): not a score. The subject is read off the English
    # quote and transliterated; '' when it has no Bengali form.
    _tm = re.search(rf"{re.escape(v)}\s*C\s+(warmer|colder)\b",
                    quote or "", re.I)
    if _tm and re.fullmatch(r"\d+\.\d+", v):
        _sm = re.search(r"(?i)([A-Z][\w\-']*)\s+was\s+", quote or "")
        _subj_en = _sm.group(1) if _sm else ""
        _subj_bn = BN_TOPIC.get(_subj_en.lower(), "") \
            if _subj_en else ""
        if _subj_bn:
            if _tm.group(1).lower() == "warmer":
                return _subj_bn + " কত ডিগ্রি বেশি গরম ছিল?"
            return _subj_bn + " কত ডিগ্রি ঠান্ডা ছিল?"
        return ""
    if re.fullmatch(r"\d+\.\d+", v) and not u:
        if "স্কোর" in lab:
            return lab + " কত?"
        return _gen_bn(lab) + " স্কোর কত?"
    if lab in ("শীর্ষ", "প্রধান", "বৃহত্তম", "প্রথম", "মোট", "নতুন"):
        return ""
    return lab + " কত?"


def disambiguate_question_en(question, quote, value, status=""):
    """A repeat question inside one story gets its period: 'What
    is the current account deficit?' (lead) vs 'What was the
    current account deficit in the corresponding period of the
    previous fiscal year?' (comparison)."""
    q = _clean(question or "")
    if not q:
        return q
    _bn_p, en_p, comp = fact_period(quote or "", value or "",
                                    status or "")
    if not en_p:
        return q
    base = q[:-1] if q.endswith("?") else q
    if base.startswith("What is "):
        base = "What was " + base[len("What is "):]
    return base + " " + en_p + "?"


def disambiguate_question_bn(question, quote, value, status=""):
    """'চলতি হিসাবের ঘাটতি কত?' (lead) vs 'আগের অর্থবছরের একই
    সময়ে চলতি হিসাবের ঘাটতি কত ছিল?' (comparison)."""
    q = _clean(question or "")
    if not q:
        return q
    bn_p, _en_p, comp = fact_period(quote or "", value or "",
                                    status or "")
    if not bn_p:
        return q
    base = q[:-1] if q.endswith("?") else q
    if comp:
        _done = False
        for tail, past in (
                (" কত শতাংশ", " কত শতাংশ ছিল"),
                (" কত দূরে", " কত দূরে ছিল"),
                (" কতজন", " কতজন ছিল"),
                (" কতটি", " কতটি ছিল"),
                (" কত", " কত ছিল"),
                (" কী", " কী ছিল")):
            if base.endswith(tail):
                base = base[:-len(tail)] + past
                _done = True
                break
        if not _done and not base.endswith(
                ("কমেছে", "বেড়েছে", "পড়েছে", "হয়েছে", "ছিল",
                 "করেছে", "দাঁড়িয়েছে", "গেছে")):
            base = base + " ছিল"
    return bn_p + " " + base + "?"


def question_to_noun_bn(question):
    """A question back to its short noun label (for the hero):
    'চলতি হিসাবের ঘাটতি কত?' -> 'চলতি হিসাবের ঘাটতি';
    'কতটি কনটেইনার?' -> 'কনটেইনার'."""
    q = _clean(question or "")
    if not q:
        return ""
    q = q[:-1] if q.endswith("?") else q
    if q.startswith("কতটি "):
        return q[len("কতটি "):].strip()
    if q.startswith("কতজন "):
        return q[len("কতজন "):].strip()
    if q.startswith("কত শতাংশ "):
        return q[len("কত শতাংশ "):].strip()
    for tail in ("কে কত গুণ বেশি সম্ভাব্য করে",
                 " কত ডিগ্রি বেশি গরম ছিল", " কত ডিগ্রি ঠান্ডা ছিল",
                 " কত শতাংশ ছিল", " কত দূরে ছিল", " কত শতাংশ",
                 " কত দূরে", " কত ছিল", " কতজন ছিল",
                 " কতটি ছিল", " কী ছিল", " কত কমেছে",
                 " কত বেড়েছে", " কতজন", " কতটি", " কত", " কী"):
        if q.endswith(tail):
            q = q[:-len(tail)]
            break
    if q.endswith("কে"):
        q = q[:-1]
    for _p, bn_p, _c in BN_PERIODS:
        if q.startswith(bn_p + " "):
            q = q[len(bn_p) + 1:]
            break
    if q.startswith("এটি কবে "):
        return ""
    return q.strip()


# ---------------------------------------------------------------------------
# Duplicate-question disambiguation (second pass, in convert)
# ---------------------------------------------------------------------------

_SUBJ_VERBS = {
    "won": "win", "received": "receive", "got": "get",
    "secured": "secure", "claimed": "claim", "earned": "earn",
    "handled": "handle", "set": "set", "built": "build",
    "produced": "produce", "sold": "sell", "bought": "buy",
    "recorded": "record", "reported": "report",
}


def disambiguate_subject_en(question, quote, value, noun):
    """A count question that still duplicates an earlier card on
    the same story gets its subject: 'How many seats?'
    (National Conference won 4 seats) -> 'How many seats did
    National Conference win?'. Returns '' when the quote carries
    no subject + verb for the number — the caller drops the card
    rather than shipping two identical questions."""
    q = _clean(question or "")
    if not q or not q.startswith("How many "):
        return ""
    _v = str(value).replace(",", "")
    _verbs = "|".join(_SUBJ_VERBS)
    m = re.search(rf"([A-Z][A-Za-z'’\- ]{{2,60}}?)\s+({_verbs})\s+"
                  rf"{re.escape(_v)}\b", _clean(quote or ""))
    if not m:
        return ""
    subj = m.group(1).strip().strip(",")
    if not subj or len(subj.split()) > 5:
        return ""
    if subj.lower().startswith(("the film", "the previous", "it ")):
        return ""
    _verb = _SUBJ_VERBS[m.group(2).lower()]
    return f"How many {noun} did {subj} {_verb}?"


def disambiguate_subject_bn(question, bn_sentence, value, label_bn=""):
    """A Bengali count question that still duplicates an earlier
    card gets its subject: 'কতটি টিইইউ?' (চট্টগ্রাম ড্রাই ডক
    লিমিটেড ৫,৮৫০টি টিইইউ) -> 'চট্টগ্রাম ড্রাই ডক লিমিটেড কতটি
    টিইইউ?'; 'কতটি আসন?' (ন্যাশনাল কনফারেন্স ৪টি আসন জিতেছে)
    -> 'ন্যাশনাল কনফারেন্স কতটি আসন?'. Returns '' when no
    subject can be found — the caller drops the card."""
    q = _clean(question or "")
    if not q:
        return ""
    _cls = None
    if q.startswith("কতটি "):
        _cls = "কতটি"
    elif q.startswith("কতজন "):
        _cls = "কতজন"
    if not _cls:
        return ""
    _noun = q[len(_cls) + 1:].rstrip("?").strip()
    if not _noun:
        return ""
    s = _clean(bn_sentence or "")
    bv = to_bn_digits(str(value).replace(",", ""))
    _idx = s.find(bv)
    if _idx > 0:
        _subj = s[:_idx].strip().rstrip("।,; ")
        _subj = re.sub(r"^\d{1,2}\s+\S+\s+\d{4}\s+", "", _subj)
        _words = _subj.split()
        if 0 < len(_words) <= 5 and not _words[-1].endswith(
                ("েছে", "ছে", "ছেন", "বে", "বেন", "তে")):
            return f"{_subj} {_cls} {_noun}?"
    # No subject in the sentence: the label itself may be the
    # subject ('চট্টগ্রাম ড্রাই ডক লিমিটেড').
    _lab = _clean(label_bn or "")
    if _lab and _lab != _noun and len(_lab.split()) >= 2:
        return f"{_lab} {_cls} {_noun}?"
    return ""
