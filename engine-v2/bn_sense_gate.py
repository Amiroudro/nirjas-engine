#!/usr/bin/env python3
"""Bengali-sense gate wiring (2026-12-19).

Wires tools/bn_sense_check.py into the NEW-edition path only:

  * convert_to_app.story_quality_problems() asks check_bn_story()
    per story; a story with SEVERE flags is dropped-and-replaced
    from the keep pool by the existing convert loop, exactly like
    the other per-story quality failures.
  * publish_v2 check 12 (BN overlay) asks check_edition_dicts()
    on the STAGED data+bn pair for the edition being gated and
    FAILS when severe flags remain. It never scans the archive:
    only the staged files for --date are read, so old editions
    (Nov 1-Dec 7 garble included) can never block a new edition.

Severity calibration (evidence 2026-12-19, see
BN_SENSE_GATE_2026-12-19.md):
  * Hand-repaired canonical Dec 8-17: 0 flags of any kind.
  * Hand-repaired canonical Dec 18: 11 flags, ALL R1-mixed-script
    inside learning_module (quoted English terms -- 'House of the
    Nation', 'Rules of Business' -- and MCQ answer names --
    "সঠিক উত্তর: World।"). That is legitimate quoted English in a
    study module, not garbled Bengali, so R1 inside learning_module
    is ADVISORY (reported, never blocking).
  * R2-editorial-stub is ADVISORY: the editorial slot has no
    replacement pool and its fallback sentence ("এই সম্পাদকীয়টি
    X নিয়ে লেখা হয়েছে।") is an honest placeholder, not garble;
    hard-stopping on it would miss the whole edition.
  * Everything else is SEVERE: R2 template-stitch, R3 fragment,
    R4 repetition, R5 encoding anywhere, and R1 mixed-script in
    the Bengali story fields themselves (the Dec 17 garble class:
    "ডিসেম্বরে বাংলাদেশ Petroleum Corporation ৫,০০০ কোটি টাকায়
    দাঁড়িয়েছে।").

Threshold: the gate passes only with ZERO severe flags. Clean
hand-repaired editions measure 0 severe; the garbled Dec 17
measured 27 flags. There is no observed clean edition with a
severe flag, so no non-zero allowance is justified.

Escape hatch: NIRJAS_BN_SENSE=advisory downgrades both the convert
drop loop and check 12 to report-only (operator decision, logged
loudly wherever it applies). Default (unset / "hard") is hard.
This exists so a checker defect discovered at 08:00 can never
miss an edition; it is never set by the engine itself.

Stdlib only. The checker itself stays in tools/ (single source of
truth for the rules); this module only loads and classifies it.
"""
import importlib.util
import os
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CHECKER_PATH = HERE.parent / "tools" / "bn_sense_check.py"

_checker = None


def load_checker():
    """Load tools/bn_sense_check.py as a module (cached)."""
    global _checker
    if _checker is None:
        spec = importlib.util.spec_from_file_location(
            "bn_sense_check", CHECKER_PATH)
        if spec is None or spec.loader is None:
            raise ImportError(f"cannot load checker at {CHECKER_PATH}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _checker = mod
    return _checker


def mode():
    """'hard' (default) or 'advisory' (NIRJAS_BN_SENSE=advisory)."""
    return ("advisory"
            if os.environ.get("NIRJAS_BN_SENSE", "").strip().lower()
            == "advisory" else "hard")


def is_severe(flag):
    """Classify one checker Flag (or flag dict). See module docstring."""
    rule = flag["rule"] if isinstance(flag, dict) else flag.rule
    field = flag["field"] if isinstance(flag, dict) else flag.field
    if rule == "R2-editorial-stub":
        return False
    if rule.startswith("R1") and field.startswith("learning_module"):
        return False
    return True


def _report(flags, stories_checked):
    severe = [f for f in flags if is_severe(f)]
    advisory = [f for f in flags if not is_severe(f)]
    return {
        "stories_checked": stories_checked,
        "flag_count": len(flags),
        "severe_count": len(severe),
        "advisory_count": len(advisory),
        "flags_by_rule": dict(Counter(f.rule for f in flags)),
        "severe_by_rule": dict(Counter(f.rule for f in severe)),
        "severe_by_story": dict(Counter(f.story for f in severe)),
        "severe": [f.as_dict() for f in severe],
        "advisory": [f.as_dict() for f in advisory],
        "passed": len(severe) == 0,
        "mode": mode(),
    }


def check_bn_story(bn_story, story_id="CA??"):
    """Severe/advisory flags for one Bengali story dict (bn overlay
    shape). Used by the convert drop-and-replace loop, before the
    learning module exists, so every flag here is story-field."""
    chk = load_checker()
    fields = list(chk.harvest_bn_story(bn_story or {}))
    flags, _allowed = chk.check_edition({story_id: fields},
                                        set(chk.ALLOWLIST))
    return _report(flags, 1)


def check_edition_dicts(data, bn):
    """Flags for a staged edition pair (data dict + bn dict).

    BN story fields are harvested first so a sentence duplicated
    into the learning module is attributed to the story field
    (severe), not to learning_module (advisory for R1) -- the
    checker de-duplicates identical sentences per story.
    """
    chk = load_checker()
    stories = {}
    bn_stories = (bn or {}).get("stories") or {}
    if isinstance(bn_stories, dict):
        for sid, story in bn_stories.items():
            stories.setdefault(sid, []).extend(
                chk.harvest_bn_story(story or {}))
    for story in (data or {}).get("stories") or []:
        sid = story.get("id") or "?"
        stories.setdefault(sid, []).extend(
            chk.harvest_data_story(story))
    flags, _allowed = chk.check_edition(stories, set(chk.ALLOWLIST))
    return _report(flags, len(stories))


_PROSE_FIELDS = ("summary", "exam_facts", "detail", "why_it_matters")


def repair_bn_story(en, bn, missing_numbers_fn=None, story_id="CA??"):
    """Sentence-level repair of a flagged BN story (2026-12-19).

    Drop-only was measured too destructive on the Dec 17 expanded
    dry-run: 23 stories / 60 severe -> 8 stories, pool exhausted,
    convert dead on MCQ count. Most flagged sentences are template
    extras appended to otherwise clean summaries, so repair first:

      * remove the flagged sentence from every BN prose field and
        what_happened (the same sentence is duplicated across them);
      * remove a flagged key_fact / recall_card (and its EN pair at
        the same index, keeping the two lists parallel);
      * replace a flagged one_liner with the first summary sentence;
      * refill an emptied exam_facts/detail/why_it_matters/
        what_happened from the surviving summary;
      * keep EN/BN summary number parity: if removing a BN sentence
        orphans a number in the EN summary, remove the EN summary
        sentence carrying it too (never the last EN sentence) --
        missing_numbers_fn(en_summary, bn_summary) -> set, supplied
        by convert (bn_summary_numbers_ok).

    Nothing is rewritten or invented: repair only deletes flagged
    material. A flagged headline, an emptied summary, or a quote
    that cannot be located is UNREPAIRABLE -- the caller drops and
    replaces the story. Mutates en/bn in place (fresh-built dicts).
    Returns (repaired: bool, actions: [str]).
    """
    import re as _re
    chk = load_checker()
    actions = []

    def sents(text):
        return chk.sentences(text or "")

    def remove_sentences(targets):
        """Remove sentences whose norm is in targets from BN prose."""
        removed = 0
        for field in _PROSE_FIELDS:
            cur = sents(bn.get(field))
            kept = [s for s in cur if chk.norm(s) not in targets]
            if len(kept) != len(cur):
                removed += len(cur) - len(kept)
                bn[field] = " ".join(kept)
        wh = bn.get("what_happened") or []
        kept_wh = []
        for item in wh:
            kept = [s for s in sents(item) if chk.norm(s) not in targets]
            removed += len(sents(item)) - len(kept)
            if kept:
                kept_wh.append(" ".join(kept))
        bn["what_happened"] = kept_wh
        return removed

    for _round in range(24):
        report = check_bn_story(bn, story_id)
        if not report["severe_count"]:
            return True, actions
        flag = report["severe"][0]
        rule, field, quote = flag["rule"], flag["field"], flag["quote"]
        if field == "headline":
            actions.append(f"unrepairable headline: {quote[:80]}")
            return False, actions
        m = _re.match(r"(key_facts|recall_cards)\[(\d+)\]", field)
        if m:
            kind, idx = m.group(1), int(m.group(2))
            lst = bn.get(kind) or []
            if idx >= len(lst):
                actions.append(f"unrepairable {field}: index gone")
                return False, actions
            lst.pop(idx)
            bn[kind] = lst
            en_lst = (en or {}).get(kind) or []
            if len(en_lst) == len(lst) + 1 and idx < len(en_lst):
                en_lst.pop(idx)
                en[kind] = en_lst
            actions.append(f"removed {kind}[{idx}] ({rule}): "
                           f"{quote[:70]}")
        elif field == "one_liner":
            # Promoted sentence must itself pass the one-liner
            # 45-word cap (2026-12-21 CA21: repair promoted a
            # 56-word summary chunk and convert self-check failed
            # after build-time validation had passed).
            cand = [s for s in sents(bn.get("summary"))
                    if chk.norm(s) != chk.norm(quote)
                    and len(s.split()) <= 45]
            if not cand:
                actions.append("unrepairable one_liner: no clean "
                               "summary sentence to promote")
                return False, actions
            bn["one_liner"] = cand[0]
            actions.append(f"one_liner replaced from summary "
                           f"({rule}): {quote[:70]}")
        else:
            parts = [p.strip() for p in quote.split(" | ") if p.strip()]
            if rule == "R4-duplicate-in-summary":
                cur = sents(bn.get("summary"))
                seen, kept = set(), []
                for s in cur:
                    if chk.norm(s) in seen:
                        continue
                    seen.add(chk.norm(s))
                    kept.append(s)
                bn["summary"] = " ".join(kept)
                actions.append(f"de-duplicated summary sentence: "
                               f"{quote[:70]}")
            elif rule in ("R2-duplicated-figure",
                          "R2-repeated-skeleton",
                          "R2-royeche-list") and len(parts) > 1:
                # Keep the first statement, drop the template
                # repeats. Deleting every part emptied summaries
                # whose only sentences shared a skeleton
                # (2026-12-19: a490/a183/a453 lost whole stories).
                targets = {chk.norm(p) for p in parts[1:]}
                if not remove_sentences(targets):
                    actions.append(f"unrepairable {rule}: quote not "
                                   f"found in prose")
                    return False, actions
                actions.append(f"removed duplicated-figure "
                               f"sentence(s): {parts[1][:70]}")
            else:
                targets = {chk.norm(p) for p in parts}
                if not remove_sentences(targets):
                    # R3 terminal-punctuation quote is a tail excerpt,
                    # not a sentence: close the summary instead.
                    summ = (bn.get("summary") or "").strip()
                    if rule == "R3-fragment" and summ and \
                            not summ.endswith(("।", "?", "!")):
                        bn["summary"] = summ + "।"
                        actions.append("closed summary terminal "
                                       "punctuation")
                    else:
                        actions.append(
                            f"unrepairable {rule} ({field}): quote "
                            f"not found in prose: {quote[:70]}")
                        return False, actions
                else:
                    actions.append(f"removed flagged sentence "
                                   f"({rule}, {field}): "
                                   f"{parts[0][:70]}")
        # Refill / parity / emptiness guards after every action.
        if not sents(bn.get("summary")):
            actions.append("unrepairable: summary emptied by repair")
            return False, actions
        first = sents(bn["summary"])[0]
        # ADR-0009: never refill why/exam_facts from the summary --
        # that is the duplicate-section defect. detail is the
        # container field and still refills. Rollback restores all.
        import os as _os
        _refill = ("detail",) if _os.environ.get(
            "NIRJAS_DEDUPE_SECTIONS", "1") != "0" else (
            "exam_facts", "detail", "why_it_matters")
        for field in _refill:
            if not (bn.get(field) or "").strip():
                bn[field] = bn["summary"]
        if not (bn.get("what_happened") or []):
            bn["what_happened"] = [first]
        # key_facts emptied by repair: refill ONE from the surviving
        # summary's own figure (derived, not invented -- label is
        # generic, value/original are the summary sentence itself).
        if not (bn.get("key_facts") or []):
            for s in sents(bn["summary"]):
                mfig = chk.FIGURE_RE.search(s) or _re.search(
                    r"[০-৯][০-৯,\.]*%?", s)
                if mfig:
                    bn["key_facts"] = [{
                        "label": "মূল সংখ্যাটি কত?",
                        "value": mfig.group(0),
                        "original": s}]
                    if en is not None and not (en.get("key_facts")
                                               or []):
                        en["key_facts"] = [{
                            "label": "What is the key figure?",
                            "value": mfig.group(0).translate(
                                str.maketrans("০১২৩৪৫৬৭৮৯",
                                              "0123456789")),
                            "original": (en.get("summary", "")
                                         .split(". ")[0].strip()
                                         + ".")}]
                    actions.append("key_facts refilled from surviving "
                                   f"summary figure {mfig.group(0)}")
                    break
        if missing_numbers_fn is not None and en is not None:
            missing = missing_numbers_fn(en.get("summary", ""),
                                         bn.get("summary", ""))
            if missing:
                # EN sentences split on ASCII terminators (the
                # checker's splitter is Bengali-danda based).
                en_sents = [s.strip() for s in _re.split(
                    r"(?<=[.!?])\s+", en.get("summary", "")) if s.strip()]
                kept = [s for s in en_sents
                        if not any(str(n) in s.translate(
                            str.maketrans("০১২৩৪৫৬৭৮৯",
                                          "0123456789"))
                            for n in missing)]
                if kept and len(kept) != len(en_sents):
                    en["summary"] = " ".join(kept)
                    actions.append(
                        f"removed EN summary sentence(s) orphaned "
                        f"by BN repair (numbers {sorted(missing)})")
    actions.append("unrepairable: repair rounds exhausted")
    return False, actions


def describe(report, limit=3):
    """One-line human summary for gate details / logs."""
    txt = (f"bn_sense: {report['severe_count']} severe / "
           f"{report['advisory_count']} advisory flag(s) in "
           f"{report['stories_checked']} stories "
           f"(by rule {report['flags_by_rule'] or '{}'}; "
           f"threshold 0 severe; mode {report['mode']})")
    for f in report["severe"][:limit]:
        txt += (f"; [{f['story']}] {f['rule']} ({f['field']}): "
                f"{f['detail']} -- \"{f['quote'][:90]}\"")
    if report["severe_count"] > limit:
        txt += f"; (+{report['severe_count'] - limit} more severe)"
    return txt
