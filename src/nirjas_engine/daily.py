"""Build the mobile digest solely from published, aligned Nirjas material.

Current third-party text stays in memory and can contribute only a comparison
signal and a source link. It never supplies a published sentence or answer.
"""

import argparse
import hashlib
import json
import os
import re
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

BN = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
EN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
NUMBER = re.compile(r"(?<![\w.,])\d+(?:,\d{3})*(?:\.\d+)?(?=টি|টা|জন|তম|বছর|(?!\w|[.,]\d))")
IGNORE = set("will from this said that were with after about their through over been also more have country news reports into while next under against they than proposes".split())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clean(text):
    require(isinstance(text, str) and 0 < len(text.strip()) <= 6000, "invalid text")
    return " ".join(text.split())


def pair(bn, en):
    return {"bn": clean(bn), "en": clean(en)}


def citation(name, url):
    host = urlsplit(url)
    require(host.scheme == "https" and host.hostname and "." in host.hostname
            and host.netloc == host.hostname and not re.search(r"[\s\\]", url), "invalid citation")
    return {"name": clean(name), "url": url}


def compact(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":"))


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def envelope(doc):
    for key in ("stories", "words", "quiz"):
        require(1 <= len(doc[key]) <= 150, "invalid mobile count for " + key)
    for story in doc["stories"]:
        require(1 <= len(story["sources"]) <= 150, "invalid mobile citation count")
    payload = compact(doc)
    require(len(payload.encode()) < 1_000_000, "oversize daily")
    raw = compact({"payload": payload, "sha256": digest(payload)})
    require(len(raw.encode()) <= 1_500_000, "oversize mobile envelope")
    return raw


def tokens(text):
    text = unicodedata.normalize("NFC", text.casefold().translate(EN))
    return {t for t in re.findall(r"[a-z]+|[\u0980-\u09e3\u09f0-\u09ff]+", text)
            if len(t) >= 4 and t not in IGNORE}


def figures(text):
    return {m.group().replace(",", "") for m in NUMBER.finditer(text.translate(EN))}


def family(url):
    host = urlsplit(url).hostname
    return host.removeprefix("www.").removeprefix("en.").removeprefix("bn.")


def check_claims(story, evidence):
    """Exact figure/negation checks only after substantial lexical alignment."""
    original = {family(x["url"]) for x in story["sources"]}
    matches = {}
    conflicts = {}
    for language in ("en", "bn"):
        claim = story["brief"][language]
        anchors = tokens(claim)
        if len(anchors) < 5:
            continue
        for source, sentences in evidence:
            domain = family(source["url"])
            if domain in original:
                continue
            for sentence, terms in sentences:
                overlap = len(anchors & terms)
                if overlap < 5 or overlap / max(len(anchors), len(terms)) < 0.65:
                    continue
                # Skip verbatim syndication. A distinct host alone is not confirmation.
                if " ".join(sentence.casefold().split()) == claim.casefold():
                    continue
                left, right = figures(claim), figures(sentence)
                negative = r"(?:\b(?:no|not|never|denied|without)\b|(?:^|\s)(?:না|নয়|নয়|নেই)(?:\s|[।.]|$))"
                negated = bool(re.search(negative, claim.lower())) != bool(re.search(negative, sentence.lower()))
                if negated or (left - right and right - left):
                    conflicts[domain] = source
                elif left == right:
                    matches[domain] = source
    if conflicts:
        return "conflict", list(conflicts.values())[:3]
    if matches:
        return "overlap", list(matches.values())[:3]
    return ("single" if len(original) == 1 else "unconfirmed"), []


def index_evidence(articles):
    indexed = []
    seen = set()
    for url, (name, body) in sorted(articles.items()):
        content = digest(" ".join(body.casefold().split()))
        if content in seen:
            continue
        seen.add(content)
        segments = re.split(r"(?<=[.!?।])\s+", body[:20000])
        indexed.append((citation(name, url), [(s, tokens(s)) for s in segments[:60] if 30 <= len(s) <= 600]))
    return indexed


def statements(row):
    # Select a whole statement, preserving qualifications, attribution and figures.
    lines = [clean(x) for x in row.get("what_happened", []) if x and x.strip()]
    if not lines:
        lines = [clean(row.get("one_liner") or row["summary"])]
    return lines


def summarize_pair(en, bn):
    """Keep the English lead and align the Bangla statement to its figures and position."""
    lines = statements(en)
    title = tokens(en["headline"])
    def relevance(candidate):
        i, line = candidate
        return (3 if i == 0 else 0) + len(tokens(line) & title) + bool(figures(line)) - (len(line) > 400)
    position, lead = max(enumerate(lines), key=relevance)
    anchors = figures(lead)
    def alignment(candidate):
        index, line = candidate
        numbers = figures(line)
        return (bool(anchors) and anchors == numbers, len(anchors & numbers),
                index == position, -abs(index - position))
    _, translation = max(enumerate(statements(bn)), key=alignment)
    return pair(translation, lead)


def terms(en):
    result, known = [], set()
    for section, group in (("words", "Vocabulary"), ("phrases", "Phrases"), ("revision_words", "Revision")):
        for item in en.get(section, []):
            phrase = section == "phrases"
            term = clean(item["Phrase" if phrase else "Headword / phrase"])
            if term.casefold() in known:
                continue
            known.add(term.casefold())
            result.append({
                "word": term, "group": group,
                "meaning": pair(item["Bangla meaning"], item["English explanation" if phrase else "English definition"]),
                "example": clean(item["Original example 1" if phrase else "Original example"]),
            })
    return result


def mix(seed, options, answer):
    order = sorted(options, key=lambda option: digest(seed + compact(option)))
    return {"options": order, "correct": order.index(answer)}


def vocabulary_quiz(words, day):
    for index, word in enumerate(words):
        if word["group"] == "Revision":
            continue
        term = word["word"]
        options = [word["meaning"]]
        for other in words[index + 1:] + words[:index]:
            possible = other["meaning"]
            if all(possible["bn"] != x["bn"] and possible["en"] != x["en"] for x in options):
                options.append(possible)
            if len(options) == 4:
                break
        if len(options) != 4:
            continue
        answer = options[0]
        yield {"prompt": pair(f"‘{term}’ শব্দটি বা বাক্যাংশটির অর্থ কী?", f"What does “{term}” mean?"),
               "explanation": pair(f"{term} — {answer['bn']}। {word['example']}",
                                   f"{term} — {answer['en']}. {word['example']}"),
               **mix(day + term, options, answer)}


def fact_quiz(stories, day):
    for story in stories:
        if story["check"] == "conflict":
            continue
        fields = story["brief"]
        bn = fields["bn"].translate(EN)
        for match in NUMBER.finditer(fields["en"]):
            answer = match.group()
            if "." in answer or "," in answer or not 2 <= int(answer) <= 9999:
                continue
            bn_match = next((x for x in NUMBER.finditer(bn) if x.group() == answer), None)
            if not bn_match:
                continue
            english = fields["en"][:match.start()] + "____" + fields["en"][match.end():]
            bangla = fields["bn"][:bn_match.start()] + "____" + fields["bn"][bn_match.end():]
            if answer in figures(english) | figures(bangla):
                continue
            value = int(answer)
            choices = [pair(answer.translate(BN), answer)]
            for delta in (-1, 1, -2, 2, 3, 4, 5, 6):
                number = str(value + delta)
                if int(number) > 0 and number not in figures(english) | figures(bangla):
                    choices.append(pair(number.translate(BN), number))
                if len(choices) == 4:
                    break
            if len(choices) == 4:
                source = story["sources"][0]["name"]
                yield {"prompt": pair(bangla, english),
                       "explanation": pair(f"{source} · {fields['bn']}", f"{source} · {fields['en']}"),
                       **mix(day + english, choices, choices[0])}
                break


def build(index, en, bn, *, today, articles=None):
    entries = [r for r in index["editions"] if r["status"] == "published" and date.fromisoformat(r["edition_date"]) <= today]
    require(entries, "no published edition")
    record = max(entries, key=lambda x: x["edition_date"])
    day = record["edition_date"]
    require(sum(x["edition_date"] == day for x in entries) == 1, "ambiguous index")
    require(record["file"] == f"data-{day}.json" and en["contract_version"] == 1, "index version mismatch")
    require(en.get("approved_by") and bn["language"] == "bn", "approval or language missing")
    for doc in (en, bn):
        require(doc["edition_date"] == day and doc["status"] == "published", "wrong date or status")
    require(set(bn["stories"]) == {s["id"] for s in en["stories"]}, "overlay mismatch")
    require(len(bn["stories"]) == len(en["stories"]) == record["stories"] > 0, "incomplete stories")
    for key in ("words", "phrases", "revision_words", "mcqs"):
        require(len(en[key]) == en["counts"][key] == record[key], "incomplete " + key)
    evidence = index_evidence(articles or {})
    stories = []
    for row in en["stories"]:
        other = bn["stories"][row["id"]]
        refs = [citation(r["publication"], r["url"]) for r in row["sources"]]
        require(refs, "missing sources")
        item = {"id": row["id"], "title": pair(other["headline"], row["headline"]),
                "brief": summarize_pair(row, other),
                "detail": pair(other["summary"], row["summary"]), "sources": refs}
        require(re.search("[অ-হ]", item["brief"]["bn"]) and re.search("[a-zA-Z]", item["brief"]["en"]),
                "missing translated briefing")
        item["check"], item["comparisons"] = check_claims(item, evidence)
        stories.append(item)
    words = terms(en)
    require(len(words) >= 4, "too few terms")
    corpus = " ".join(r["summary"] + " " + r["headline"] for r in en["stories"]).casefold()
    words.sort(key=lambda t: (t["group"] != "Vocabulary", t["word"].casefold() not in corpus))
    quiz = list(fact_quiz(stories, day)) + list(vocabulary_quiz(words, day))
    require(quiz, "no valid quiz")
    return {"schema": "nirjas.daily.v1", "status": "published", "date": day,
            "stories": stories, "words": words, "quiz": quiz}


def extract_vocabulary(stories, glossary, known, limit=6):
    """Mine terms in today's English stories using previously published definitions."""
    cards = []
    seen = {x["word"].casefold() for x in known}
    for row in glossary:
        word = row.get("Headword / phrase", "").strip()
        if len(word) < 4 or word.casefold() in seen:
            continue
        pattern = re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)", re.I)
        context = next((s["detail"]["en"] for s in stories if pattern.search(s["detail"]["en"])), None)
        if not context or not row.get("Bangla meaning") or not row.get("English definition"):
            continue
        cards.append({"word": word, "meaning": pair(row["Bangla meaning"], row["English definition"]),
                      "group": "In the news", "example": context})
        seen.add(word.casefold())
        if len(cards) >= limit:
            break
    return cards


def project(root, today, articles=None):
    def read(name):
        return json.loads((root / name).read_text(encoding="utf-8"))
    index = read("index.json")
    latest = max(date.fromisoformat(x["edition_date"]) for x in index["editions"]
                 if x["status"] == "published" and date.fromisoformat(x["edition_date"]) <= today)
    # Prior Nirjas editions are secondary leads only. Keep citations attached
    # and never treat another edition or translation as a new publisher.
    comparisons = dict(articles or {})
    history = sorted({date.fromisoformat(x["edition_date"]) for x in index["editions"]
                      if x["status"] == "published" and date.fromisoformat(x["edition_date"]) < latest},
                     reverse=True)
    glossary = []
    for day in history[:14]:
        path = root / f"data-{day}.json"
        if path.is_file():
            past = read(path.name)
            if past.get("status") == "published" and past.get("edition_date") == str(day):
                glossary.extend(past.get("words", []))
                if latest - day <= timedelta(days=2):
                    for story in past.get("stories", []):
                        references = story.get("sources", [])
                        if len(references) != 1:
                            continue
                        source = references[0]
                        if not source.get("url", "").startswith("https://"):
                            continue
                        comparisons.setdefault(source["url"], (source["publication"], story["summary"]))
    doc = build(index, read(f"data-{latest}.json"), read(f"bn-{latest}.json"),
                today=today, articles=comparisons)
    doc["words"].extend(extract_vocabulary(doc["stories"], glossary, doc["words"]))
    return doc


def publisher_files(directory, registry, policy, today):
    """Read partner-supplied files locally when the web route is unavailable."""
    from .connector import MAX_BYTES, endpoint
    from .engine_peak import NirjasEnginePeak
    from .publishers import CollectionPolicy
    from .quality import publication_time
    hosts = {row["source_id"]: row for row in json.loads(registry.read_text(encoding="utf-8"))
             if row.get("host") and not row.get("disabled")}
    permissions = CollectionPolicy(policy, {key: row["host"] for key, row in hosts.items()})
    gate = NirjasEnginePeak([], permissions=permissions)
    corpus = {}
    require(directory.is_dir(), "invalid partner directory")
    for path in sorted(directory.glob("*.json")):
        require(not path.is_symlink() and path.stat().st_size <= MAX_BYTES, "invalid partner file")
        item = json.loads(path.read_text(encoding="utf-8"))
        key, url = item["source_id"], item["url"]
        require(key in hosts and endpoint(url)[0] == hosts[key]["host"], "unregistered source")
        gate.authorize(key, datetime.now(ZoneInfo("UTC")))
        published = publication_time(item["published_at"])
        require(published and timedelta(0) <= today - published.astimezone(ZoneInfo("Asia/Dhaka")).date()
                <= timedelta(days=2), "invalid partner date")
        require(isinstance(item["body"], str) and len(item["body"].strip()) >= 200,
                "missing partner text")
        require(url not in corpus, "duplicate partner URL")
        corpus[url] = (hosts[key]["name"], item["body"])
    return corpus


def coverage_summary(doc, report):
    """Report only counts. Never include article text or partner metadata."""
    sources = report["sources"]
    failures = [s for s in sources if s["status"] == "failed"]
    denied = sum("http_403" in [s.get("reason"), *s.get("errors", [])] for s in failures)
    checks = Counter(s["check"] for s in doc["stories"])
    return (
        f"## Mobile edition for {doc['date']}\n\n"
        f"{len(doc['stories'])} stories · {len(doc['words'])} cards · {len(doc['quiz'])} questions\n\n"
        f"Web collection reached {report['sources_collected']} of {report['eligible']} eligible entries. "
        f"{report['disabled']} disabled, {denied} denied with HTTP 403, "
        f"{len(failures) - denied} other failures. See the job log for each source.\n\n"
        f"Single source {checks['single']} · Unconfirmed {checks['unconfirmed']} · "
        f"Overlap {checks['overlap']} · Conflicts {checks['conflict']}\n\n"
        "Overlap is a review signal. It does not establish factual accuracy.\n"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("editions", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--compare", action="store_true")
    parser.add_argument("--partner-dir", type=Path)
    parser.add_argument("--require-today", action="store_true")
    args = parser.parse_args()
    today = datetime.now(ZoneInfo("Asia/Dhaka")).date()
    doc = project(args.editions, today)
    if args.require_today:
        require(doc["date"] == today.isoformat(), "today's upstream edition is not published")
    articles = {}
    if args.partner_dir:
        articles = publisher_files(args.partner_dir, Path("publishers/bangladesh.json"),
                                   Path("publishers/collection-policy.json"), today)
        doc = project(args.editions, today, articles)
    if args.compare:
        from .publishers import run
        report = run(Path("publishers/bangladesh.json"), Path("publishers/collection-policy.json"),
                     collect=True, limit=3, evidence=articles)
        print("Live comparison pool:", report["sources_collected"], "publishers,", len(articles), "articles")
        for item in report["sources"]:
            print(item["source_id"], item["status"], item.get("collected", 0),
                  item.get("reason", ""), ",".join(item.get("errors", [])))
        doc = project(args.editions, today, articles)
    print(doc["date"], {k: len(doc[k]) for k in ("stories", "words", "quiz")},
          "matched reports", sum(bool(s["comparisons"]) for s in doc["stories"]))
    tmp = args.output.with_suffix(".tmp")
    tmp.write_text(envelope(doc), encoding="utf-8")
    tmp.replace(args.output)
    if args.compare and os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as output:
            output.write(coverage_summary(doc, report))


if __name__ == "__main__":
    main()
