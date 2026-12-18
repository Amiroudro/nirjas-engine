import hashlib
import json
from datetime import date

import pytest

from nirjas_engine.daily import (
    build, check_claims, envelope, extract_vocabulary, index_evidence, pair, project,
)

DAY = "2026-12-18"
TODAY = date.fromisoformat(DAY)
EN = "The railway ministry opened 34 passenger stations across northern districts."
BN = "উত্তরাঞ্চলে রেলপথ মন্ত্রণালয় ৩৪টি যাত্রী স্টেশন চালু করেছে।"


def inputs():
    counts = {"stories": 1, "words": 4, "revision_words": 0, "phrases": 0, "mcqs": 0}
    meta = {"edition_date": DAY, "status": "published"}
    row = {"summary": EN, "headline": "Railway stations", "id": "CA01",
           "sources": [{"publication": "One", "url": "https://one.example/news/1"}]}
    en = {**meta, "contract_version": 1, "approved_by": "fixture", "counts": counts,
          "stories": [row], "phrases": [], "revision_words": [], "mcqs": [],
          "words": [{"Headword / phrase": f"term{i}", "English definition": f"meaning {i}",
                     "Bangla meaning": f"অর্থ {i}", "Original example": f"example {i}"} for i in range(4)]}
    bn = {**meta, "language": "bn",
          "stories": {"CA01": {"headline": "রেলস্টেশন", "summary": BN}}}
    return {"editions": [{**meta, **counts, "file": f"data-{DAY}.json"}]}, en, bn


def test_bilingual_projection_and_deterministic_questions():
    doc = build(*inputs(), today=TODAY)
    assert doc["stories"][0]["brief"] == pair(BN, EN)
    assert len(doc["quiz"]) == 5
    q = doc["quiz"][0]
    assert q["options"][q["correct"]] == pair("৩৪", "34")
    for lang in ("bn", "en"):
        assert "____" in q["prompt"][lang]
        assert q["options"][q["correct"]][lang] in q["explanation"][lang]
    result = json.loads(envelope(doc))
    assert result["sha256"] == hashlib.sha256(result["payload"].encode()).hexdigest()
    assert envelope(doc) == envelope(build(*inputs(), today=TODAY))


@pytest.mark.parametrize("field", ["draft", "date", "count", "url", "approval", "language", "index"])
def test_partial_or_unapproved_input_cannot_replace_edition(field):
    index, en, bn = inputs()
    if field == "draft":
        bn["status"] = "draft"
    if field == "date":
        en["edition_date"] = "2026-12-17"
    if field == "count":
        en["counts"]["words"] = 5
    if field == "url":
        en["stories"][0]["sources"][0]["url"] = "javascript:alert(1)"
    if field == "approval":
        en["approved_by"] = None
    if field == "language":
        bn["stories"]["CA01"]["summary"] = EN
    if field == "index":
        index["editions"] *= 2
    with pytest.raises(ValueError):
        build(index, en, bn, today=TODAY)


@pytest.mark.parametrize("line, expected", [
    (EN, "single"),
    (EN.replace("34", "39"), "conflict"),
    (EN.replace("opened", "did not open"), "conflict"),
    (EN.replace("opened", "inaugurated"), "overlap"),
    ("The budget forecast is 34 million for schools and rural hospitals.", "single"),
])
def test_check_only_matches_related_claims(line, expected):
    articles = {"https://two.example/news/1": ("Two", line)}
    doc = build(*inputs(), today=TODAY, articles=articles)
    assert doc["stories"][0]["check"] == expected
    if expected == "conflict":
        assert len(doc["quiz"]) == 4
        assert line not in envelope(doc)


def test_same_publisher_is_not_corroboration():
    story = build(*inputs(), today=TODAY)["stories"][0]
    evidence = index_evidence({"https://en.one.example/x": ("One", EN.replace("34", "99"))})
    assert check_claims(story, evidence) == ("single", [])


def test_whole_word_extraction_with_context():
    doc = build(*inputs(), today=TODAY)
    glossary = [{"Headword / phrase": w, "Bangla meaning": "মন্ত্রণালয়", "English definition": "department"}
                for w in ("rail", "ministry", "Ministry")]
    terms = extract_vocabulary(doc["stories"], glossary, doc["words"])
    assert len(terms) == 1 and terms[0]["word"] == "ministry" and terms[0]["example"] == EN


def test_future_entries_ignored(tmp_path):
    ix, en, bn = inputs()
    ix["editions"].append({"edition_date": "2027-01-01", "status": "published"})
    for name, data in [("index.json", ix), (f"data-{DAY}.json", en), (f"bn-{DAY}.json", bn)]:
        (tmp_path / name).write_text(json.dumps(data))
    assert project(tmp_path, TODAY)["date"] == DAY


def test_partner_files_reject_swapped_host_and_unknown_grant(tmp_path):
    from nirjas_engine.daily import publisher_files
    partner = tmp_path / "partner"
    partner.mkdir()
    registry, policy = tmp_path / "registry.json", tmp_path / "policy.json"
    registry.write_text(json.dumps([{"source_id": "source:demo", "name": "Demo", "host": "demo.example"}]))
    policy.write_text(json.dumps({"basis": "Fixture", "reviewed_at": "2020-01-01T00:00:00Z",
                                  "sources": {"source:demo": "demo.example"}}))
    row = {"source_id": "source:demo", "url": "https://other.example/story",
           "published_at": DAY + "T01:00:00Z", "body": EN * 5}
    path = partner / "article.json"
    path.write_text(json.dumps(row))
    with pytest.raises(ValueError):
        publisher_files(partner, registry, policy, TODAY)
    row["url"] = "https://demo.example/story"
    path.write_text(json.dumps(row))
    assert list(publisher_files(partner, registry, policy, TODAY)) == [row["url"]]
    policy.write_text("{}")
    with pytest.raises(ValueError):
        publisher_files(partner, registry, policy, TODAY)
