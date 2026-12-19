"""Optional, attributed exam context. The publication gates remain independent."""
from collections import Counter
import re
import unicodedata
from urllib.parse import urlsplit

import cross_source

# Each prompt is general knowledge, not evidence for the news event.
# Match a subject in a headline, never a tangential mention in a long body.
LESSONS = (
    (r"\bUN (?:chief|secretary.general)|জাতিসংঘ(?:ের)? মহাসচিব",
     "UN Charter • Article 97", "https://www.un.org/en/about-us/un-charter/chapter-15",
     "জাতিসংঘের মহাসচিব নিয়োগে কোন দুটি সংস্থার ভূমিকা আছে?",
     "নিরাপত্তা পরিষদ সুপারিশ করে। সেই সুপারিশের ভিত্তিতে সাধারণ পরিষদ মহাসচিব নিয়োগ করে।",
     "সুপারিশ ও নিয়োগের দায়িত্ব আলাদা। সনদের ৯৭ অনুচ্ছেদটি মনে রাখুন।",
     "Which two UN bodies take part in appointing the Secretary-General?",
     "The Security Council recommends a candidate and the General Assembly makes the appointment.",
     "Distinguish recommendation from appointment under Article 97."),
    (r"\bUN peacekeep|জাতিসংঘ(?:ের)? শান্তিরক্ষ",
     "UN Peacekeeping", "https://peacekeeping.un.org/en/principles-of-peacekeeping",
     "জাতিসংঘ শান্তিরক্ষার তিনটি মূলনীতি কী?",
     "প্রধান পক্ষগুলোর সম্মতি, নিরপেক্ষতা এবং আত্মরক্ষা বা ম্যান্ডেট রক্ষা ছাড়া বলপ্রয়োগ থেকে বিরত থাকা।",
     "নিরপেক্ষতার অর্থ ম্যান্ডেট লঙ্ঘন দেখেও নিষ্ক্রিয় থাকা নয়।",
     "What are the three principles of UN peacekeeping?",
     "Consent of the main parties, impartiality and no force except in self-defence or defence of the mandate.",
     "Impartiality does not require ignoring violations of the mandate."),
    (r"\bICJ\b|international court of justice|আন্তর্জাতিক বিচার আদালত|আইসিজে",
     "International Court of Justice", "https://www.icj-cij.org/court",
     "আন্তর্জাতিক বিচার আদালত কী ধরনের প্রশ্নের নিষ্পত্তি করে?",
     "আদালত রাষ্ট্রগুলোর মধ্যে আইনি বিরোধ নিষ্পত্তি করে এবং অনুমোদিত সংস্থার আইনি প্রশ্নে পরামর্শমূলক মতামত দেয়।",
     "প্রথমে দেখুন প্রশ্নটি রাষ্ট্রের বিরোধ নিয়ে, নাকি কোনো সংস্থার চাওয়া মতামত নিয়ে।",
     "What are the two roles of the International Court of Justice?",
     "It settles legal disputes between states and gives advisory opinions on legal questions from authorized bodies.",
     "Identify whether the question concerns a dispute or a request for advice."),
    (r"^(?=.*(?:\b(?-i:US)\b|\bU\.S\.|\bUnited States\b))(?=.*\b(?:Congress|Senate|president|presidential|bill)\b)(?=.*\bveto\b)|মার্কিন.*(?:প্রেসিডেন্ট|কংগ্রেস).*ভেটো",
     "US Senate", "https://www.senate.gov/about/research-tools/glossary.htm",
     "মার্কিন প্রেসিডেন্টের সাধারণ ভেটো অতিক্রম করতে কত ভোট লাগে?",
     "প্রতিনিধি পরিষদ ও সিনেট উভয় কক্ষে আলাদাভাবে দুই-তৃতীয়াংশ ভোট লাগে।",
     "দুই কক্ষের ভোট যোগ করে একসঙ্গে অনুপাত হিসাব করা যায় না।",
     "How can Congress override a regular presidential veto?",
     "The House and the Senate must each reach a two-thirds vote.",
     "The threshold applies separately to each chamber."),
    (r"house of (?:lords|commons)|হাউস অব (?:লর্ডস|কমন্স)|\bUK\b.*upper chamber",
     "UK Parliament", "https://www.parliament.uk/about/how/role/system/",
     "যুক্তরাজ্যের সংসদের দুই কক্ষের নাম কী?",
     "হাউস অব কমন্স ও হাউস অব লর্ডস। উভয় কক্ষই প্রস্তাবিত আইন পর্যালোচনা করে।",
     "সরকারের জন্য অর্থ মঞ্জুর করার বিশেষ দায়িত্ব কমন্সের।",
     "What are the two houses of the UK Parliament?",
     "The House of Commons and the House of Lords both examine proposed laws.",
     "The Commons has special responsibility for granting money to the government."),
    (r"(?-i:\bWHO\b)|বিশ্ব স্বাস্থ্য সংস্থা|World Health Organization",
     "WHO", "https://www.who.int/about/governance/constitution/",
     "বিশ্ব স্বাস্থ্য সংস্থার সংবিধান কবে গৃহীত ও কার্যকর হয়?",
     "১৯৪৬ সালের ২২ জুলাই গৃহীত হয়। কার্যকর হয় ১৯৪৮ সালের ৭ এপ্রিল।",
     "তারিখের প্রশ্নে ‘গৃহীত’ ও ‘কার্যকর’ শব্দ দুটি খেয়াল করুন।",
     "When was the WHO Constitution adopted and when did it take effect?",
     "It was adopted on 22 July 1946 and entered into force on 7 April 1948.",
     "Check whether the question asks for adoption or entry into force."),
    (r"\bADB\b|Asian Development Bank|এশীয় উন্নয়ন ব্যাংক|এডিবি",
     "Asian Development Bank", "https://www.adb.org/what-we-do",
     "এডিবি কীভাবে উন্নয়ন প্রকল্পে সহায়তা করে?",
     "এডিবি সরকারি ও বেসরকারি খাতের প্রকল্পে কাজ করে। পরামর্শ ও জ্ঞানভিত্তিক সহায়তাও দেয়।",
     "প্রকল্পের আর্থিক অঙ্কের পাশাপাশি সহায়তার ধরন আলাদা করে লিখুন।",
     "How does ADB support development projects?",
     "ADB works with the public and private sectors and provides advice and knowledge support.",
     "Distinguish the amount of financing from the kind of assistance."),
    (r"\b(?:tariffs?|import dut(?:y|ies)|trade deals?|free trade)\b|আমদানি শুল্ক|বাণিজ্য চুক্তি|মুক্ত বাণিজ্য",
     "WTO", "https://www.wto.org/english/tratop_e/tariffs_e/tariffs_e.htm",
     "পণ্য আমদানির ক্ষেত্রে ট্যারিফ কী?",
     "আমদানি করা পণ্যের ওপর আরোপিত সীমান্ত শুল্ককে ট্যারিফ বলে।",
     "শুল্কের হার আর কত ধরনের পণ্য শুল্ক ছাড় পাচ্ছে, দুটো আলাদা পরিমাপ।",
     "What is an import tariff?",
     "It is a customs duty charged on goods entering a country.",
     "A tariff rate and the share of products eligible for a tariff cut measure different things."),
    (r"\b(?:bank rate|policy rate|interest rates?)\b|নীতিসুদ|নীতি সুদ|সুদের হার",
     "Bank of England", "https://www.bankofengland.co.uk/faq/inflation-and-interest-rates",
     "নীতিসুদ বাড়লে ঋণ ও সঞ্চয়ে কী প্রভাব পড়তে পারে?",
     "ঋণের খরচ বাড়তে পারে। সঞ্চয়ে বেশি সুদ পাওয়া গেলে মানুষ ব্যয় কমাতেও পারে।",
     "এটি সম্ভাব্য প্রভাব। নীতিসুদ আর গ্রাহকের ঋণের সুদ এক হার নয়।",
     "How can a policy rate increase affect borrowers and savers?",
     "Loans may cost more and higher savings rates can encourage households to spend less.",
     "A policy rate and a customer's borrowing rate are different."),
    (r"\b(?:issuing bonds?|bond issu(?:e|ance)|treasury bonds?)\b|বন্ড ছেড়ে|বন্ড ইস্যু",
     "Investor.gov", "https://www.investor.gov/introduction-investing/investing-basics/investment-products/bonds-or-fixed-income-products/bonds",
     "বন্ড কেনার সময় কে কাকে ঋণ দেয়?",
     "বিনিয়োগকারী বন্ড ইস্যুকারীকে অর্থ ধার দেন। চুক্তিতে মূলধন ফেরতের সময় নির্ধারিত থাকে।",
     "ইস্যুকারী ঋণগ্রহীতা। বন্ড কিনলে কোম্পানির মালিকানা পাওয়া যায় না।",
     "Who lends to whom when a bond is issued?",
     "The investor lends to the issuer. The terms set when the principal is due.",
     "The issuer is the borrower. A bond does not confer ownership."),
    (r"(?=.*(?:climate|fund|COP\d+))(?=.*loss and damage)|জলবায়ু.*ক্ষয়ক্ষতি তহবিল",
     "UNFCCC", "https://unfccc.int/news/cop27-reaches-breakthrough-agreement-on-new-loss-and-damage-fund-for-vulnerable-countries",
     "জলবায়ুজনিত ক্ষয়ক্ষতির জন্য আলাদা তহবিল গঠনের সিদ্ধান্ত কোন সম্মেলনে হয়?",
     "কপ২৭ সম্মেলনে ঝুঁকিপূর্ণ উন্নয়নশীল দেশগুলোর ক্ষয়ক্ষতি মোকাবিলায় এই তহবিল গঠনের সিদ্ধান্ত হয়।",
     "তহবিল গঠনের সিদ্ধান্ত আর প্রথম অর্থ বিতরণ আলাদা ঘটনা।",
     "Which conference agreed to establish a dedicated climate loss and damage fund?",
     "COP27 agreed to establish a fund to help vulnerable developing countries address climate losses.",
     "A decision to establish a fund and a first payment are distinct events."),
)


def lesson_for(title):
    title = unicodedata.normalize("NFC", title or "")
    for pattern, name, url, *lines in LESSONS:
        if re.search(unicodedata.normalize("NFC", pattern), title, re.IGNORECASE):
            return {"publisher": name, "url": url, **{
                lang: dict(zip(("question", "answer", "distinction"), lines[i:i + 3]))
                for lang, i in (("bn", 0), ("en", 3))}}
    return None


def _safe_url(url):
    try:
        parts = urlsplit(url)
        return (parts.scheme == "https" and parts.hostname == parts.netloc
                and bool(re.fullmatch(r"(?:[a-z0-9-]+\.)+[a-z]{2,}", parts.netloc))
                and not re.search(r"[\s\\]", url) and len(url) <= 2048)
    except (TypeError, ValueError):
        return False


def attach(stories, items, articles):
    """Recheck final replacements, never join stale pre-conversion CA numbers."""
    counts = Counter()
    index = cross_source.index_evidence(articles)
    for story in stories:
        story.pop("study_brief", None)
    for story, item in zip(stories, items):
        own = {s.get("url") for s in story.get("sources", []) if s.get("url")}
        raw = {s.get("url") for s in item.get("sources", []) if s.get("url")}
        if not own.intersection(raw) or not any(cross_source.host_family(u) for u in own):
            counts["unlinked"] += 1
            continue
        title = story.get("headline") or ""
        facts = item.get("facts_en") or [{}]
        record = cross_source.check_story(title, [
            ("headline", title), ("lead", facts[0].get("quote", ""))], own | raw, index)
        refs = [{"url": row["url"], "reason": row["reason"], "anchor": row["anchor"]}
                for row in record["evidence"] if _safe_url(row.get("url"))]
        status = record["status"]
        if status in ("corroborated", "conflict") and not refs:
            status = "unconfirmed"
        brief = {"version": 1, "status": status, "reports": refs}
        lesson = lesson_for(title) or lesson_for(item.get("headline"))
        if lesson:
            brief["lesson"] = lesson
            counts["lessons"] += 1
        story["study_brief"] = brief
        counts[status] += 1
    return dict(counts)
