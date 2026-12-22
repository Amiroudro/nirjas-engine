#!/usr/bin/env python3
"""Question-quality validators (Phase 6, Nirjas engine v2).

Validators stay advisory (no verdict changes live selection/gate).
Two root-fix helpers were promoted individually 2026-12-21 per
ADR-0006 -- canonical distractor dedup and digit-script
normalisation -- wired in convert_to_app behind env flags that now
default ON; "=0" is the per-fix rollback (identity).  Explanation
check and shadow logging were not promoted and stay default OFF.

Autonomous evaluation only: every check is deterministic (verbatim /
whole-number support against the cited source text, canonical
option comparison, length/script/format cue signals, duplicate
detection). No human labelling, no LLM.

Per-item verdicts:
  release     no defect above info level
  hold        a risk signal (cueing, type-mismatched or implausible
              distractors, near-duplicate, unsupported explanation
              number/entity, unique-longest-correct, ...) -- prefer
              a replacement when the pool allows
  quarantine  a deterministic defect (answer not supported by the
              cited source, numeric answer ungrounded or a composite
              fragment, duplicate/also-correct option, garbled text,
              explanation stating a different key, exact duplicate
              or conflicting key, broken structure) -- never release

Item shape (canonical, built by extract_edition_items or by hand):
  {id, kind, lang, stem, options [str], correct_index int|None,
   answer str (cloze/QA), explanation, source_text, source_quote,
   section, answer_synonyms [str]}
``options`` empty means a cloze / Q&A item; ``answer`` then carries
the key. ``source_quote`` is the narrow cited sentence when known
(distractor-in-quote and composite-fragment checks use it);
``source_text`` is the wider story/record text the answer must
trace to.

Numeric grounding follows number_context: whole numbers only, both
digit scripts, and neither half of a composite amount
('১ হাজার ৫১৩ কোটি') counts as the reported figure.
"""
import os
import re
import unicodedata
from collections import Counter

try:
    import number_context
except ImportError:  # imported from another cwd
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import number_context

# ---------------------------------------------------------------------------
# Flags (dedup/digit-script promoted default ON 2026-12-21,
# rollback "=0"; explanation/shadow stay default OFF)
# ---------------------------------------------------------------------------
FLAGS = {
    # Canonical (digit-script / unit / spelling aware) distractor
    # dedup at generation time instead of plain norm() equality.
    "NIRJAS_QQ_DISTRACTOR_DEDUP": "1",
    # Render numeric distractors in the correct option's digit
    # script, so script alone does not cue the key.
    "NIRJAS_QQ_DIGIT_SCRIPT": "1",
    # Explanation-number gate: problems only when enabled.
    "NIRJAS_QQ_EXPLANATION_CHECK": "0",
    # Shadow audit logging hook for a future daily-run report.
    "NIRJAS_QQ_SHADOW": "0",
}


def flag_enabled(name, environ=None):
    env = os.environ if environ is None else environ
    return env.get(name, FLAGS.get(name, "0")) == "1"


# ---------------------------------------------------------------------------
# Normalisation / canonical option keys
# ---------------------------------------------------------------------------
_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_EN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
_ZERO_WIDTH = ("​", "‌", "‍", "﻿")

_UNIT_CANON = {
    "%": "percent", "শতাংশ": "percent", "percent": "percent",
    "per": "percent",  # 'per cent' collapses below via cent drop
    "কোটি": "crore", "crore": "crore",
    "লাখ": "lakh", "লক্ষ": "lakh", "lakh": "lakh",
    "হাজার": "thousand", "thousand": "thousand",
    "শত": "hundred", "hundred": "hundred",
    "মিলিয়ন": "million", "million": "million",
    "বিলিয়ন": "billion", "billion": "billion",
    "ট্রিলিয়ন": "trillion", "trillion": "trillion",
    "টাকা": "taka", "tk": "taka", "taka": "taka",
    "ডলার": "dollar", "dollar": "dollar", "dollars": "dollar",
    "কিলোমিটার": "kilometre", "kilometre": "kilometre",
    "kilometres": "kilometre", "kilometer": "kilometre",
    "kilometers": "kilometre", "km": "kilometre",
    "মেগাওয়াট": "megawatt", "megawatt": "megawatt", "mw": "megawatt",
}
_SPELLING = {
    "organised": "organized", "organisation": "organization",
    "organisations": "organizations", "behaviour": "behavior",
    "centre": "center", "licence": "license", "defence": "defense",
    "familiarise": "familiarize", "liberalise": "liberalize",
    "programme": "program", "tonnes": "tons", "tonne": "ton",
}
_DROP_TOKENS = {"cent"}  # second half of 'per cent'
_MONTH_CANON = {
    "জানুয়ারি": "january", "ফেব্রুয়ারি": "february", "মার্চ": "march",
    "এপ্রিল": "april", "মে": "may", "জুন": "june", "জুলাই": "july",
    "আগস্ট": "august", "সেপ্টেম্বর": "september", "অক্টোবর": "october",
    "নভেম্বর": "november", "ডিসেম্বর": "december",
}


def _num_canon(tok):
    tok = tok.replace(",", "")
    if "." in tok:
        tok = tok.rstrip("0").rstrip(".")
    if tok.startswith("0") and len(tok) > 1 and tok[1].isdigit():
        tok = tok.lstrip("0") or "0"
    return tok


def canonical(text):
    """Canonical comparison form: NFC, Bangla digits folded to Latin,
    case/punctuation folded, unit synonyms and common spelling
    variants unified, numbers normalised (1,400 == 1400 == ১৪০০,
    6.370 == 6.37). Leading article dropped so 'A standard...' and
    'standard...' compare equal."""
    t = unicodedata.normalize("NFC", str(text or ""))
    t = t.translate(_BN_DIGITS)
    for ch in _ZERO_WIDTH:
        t = t.replace(ch, "")
    t = t.lower().replace("$", " dollar ").replace("%", " percent ")
    t = re.sub(r"(?<=\d),(?=\d)", "", t)          # grouping commas
    # Punctuation -> space, but keep letters AND combining marks:
    # Python \w excludes Bengali vowel signs (Mc/Mn), so a \w-based
    # strip shatters বিলিয়ন into single consonants.
    t = "".join(c if (c.isalnum() or unicodedata.category(c).startswith("M")
                      or c == ".") else " " for c in t)
    out = []
    for tok in t.split():
        tok = tok.strip(".")
        if not tok or tok in _DROP_TOKENS:
            continue
        if re.fullmatch(r"\d+(?:\.\d+)?", tok):
            tok = _num_canon(tok)
        else:
            tok = _SPELLING.get(tok, _UNIT_CANON.get(
                tok, _MONTH_CANON.get(tok, tok)))
            if tok not in _UNIT_TOKENS:
                # Bengali unit + case suffix: হাজারে/হাজারের/কোটিতে
                for bn_unit, canon in _UNIT_CANON.items():
                    if tok.startswith(bn_unit) and \
                            tok[len(bn_unit):] in ("ে", "র", "তে", "টি",
                                                    "এর", "ের"):
                        tok = canon
                        break
        out.append(tok)
    if out and out[0] in ("a", "an", "the"):
        out = out[1:]
    return " ".join(out)


def canonical_option(text):
    return canonical(text)


def _tokens(text):
    return canonical(text).split()


def numbers_of(text):
    """Whole numbers in text, canonicalised, both digit scripts."""
    return [_num_canon(n) for n in number_context.numbers(text or "")]


def digit_script(text):
    t = str(text or "")
    bn = any("০" <= c <= "৯" for c in t)
    en = any("0" <= c <= "9" for c in t)
    if bn and en:
        return "mixed"
    if bn:
        return "bn"
    if en:
        return "en"
    return "none"


# ---------------------------------------------------------------------------
# Defect record / verdict
# ---------------------------------------------------------------------------
# severity: quarantine | hold | info
def _defect(code, severity, detail, confidence):
    return {"code": code, "severity": severity, "detail": detail,
            "confidence": confidence}


_FORBIDDEN = ("সবগুলো", "কোনোটিই নয়", "কোনোটিই না", "সবগুলোই",
              "all of the above", "none of the above")
# ছাড়া excluded: it is also the verb 'issued' (বন্ড ছাড়া হবে), so it
# false-positives on bond-issuance stems.
_NEG_STEM = re.compile(
    r"(?<![\w\u0980-\u09FF])(not|never|except|নয়|নেই|ব্যতীত)"
    r"(?![\w\u0980-\u09FF])", re.I)
# Story-scoped template stems repeated by design on every story;
# identical stems with different keys are not conflicting keys.
_GENERIC_STEMS = {
    "এই খবরটি কোন প্রকাশনায় ছাপা হয়েছে",
    "এই খবরটি কোন বিভাগের",
    "এই খবরটি কোন তারিখে প্রকাশিত হয়েছে",
    "এই খবরের শিরোনাম কী",
    "where was this opinion published",
    "মতামতটি কোথায় প্রকাশিত হয়েছে",
}
_NUMBER_WORDS = {
    "এক": "1", "দুই": "2", "তিন": "3", "চার": "4", "পাঁচ": "5",
    "ছয়": "6", "সাত": "7", "আট": "8", "নয়": "9", "দশ": "10",
    "one": "1", "two": "2", "three": "3", "four": "4", "five": "5",
    "six": "6", "seven": "7", "eight": "8", "nine": "9", "ten": "10",
}
_UNIT_TOKENS = set(_UNIT_CANON.values())


def _option_class(text):
    toks = _tokens(text)
    nums = [t for t in toks if re.fullmatch(r"\d+(?:\.\d+)?", t)]
    units = [t for t in toks if t in _UNIT_TOKENS]
    if not nums:
        return "text"
    if "percent" in units:
        return "percent"
    if units:
        return "number+" + "+".join(sorted(set(units)))
    if len(nums) == 1 and len(toks) == 1 and re.fullmatch(r"(19|20)\d\d", nums[0]):
        return "year"
    if len(toks) > len(nums) + 1:
        return "number+text"
    return "plain_number"


def answer_supported(answer, source_text, source_quote=""):
    """(supported, method, weak) -- verbatim canonical containment,
    or whole-number grounding plus every content token of the answer
    present in the source. ``weak`` = high token overlap only."""
    if not answer or not source_text:
        return False, "no_source", False
    ca, cs = canonical(answer), canonical(source_text)
    # Token-boundary containment: plain substring would ground
    # '38 crore' inside 'Tk48.38 crore'.
    if ca and (" " + ca + " ") in (" " + cs + " "):
        return True, "verbatim", False
    a_nums = numbers_of(answer)
    if a_nums:
        s_nums = numbers_of(source_text)
        # Spelled-out small numbers in the source ('এক হাজারের বেশি')
        # ground a digit answer ('১ হাজার').
        s_nums = s_nums + [_NUMBER_WORDS[t] for t in cs.split()
                           if t in _NUMBER_WORDS]
        if all(s_nums.count(n) >= a_nums.count(n) for n in set(a_nums)):
            a_toks = [t for t in ca.split()
                      if not re.fullmatch(r"\d+(?:\.\d+)?", t)]
            s_toks = set(cs.split())
            if all(t in s_toks for t in a_toks):
                return True, "numeric+tokens", False
            if not a_toks:
                return True, "numeric", False
    # Bengali case suffixes: answer 'ঢাকা ট্রিবিউন' / 'সাভার' is
    # supported by source 'ঢাকা ট্রিবিউনে' / 'সাভারে'.
    s_toks = cs.split()
    def _tok_match(tok):
        return any(st == tok or (st.startswith(tok) and
                                 st[len(tok):] in ("ে", "তে", "র", "এর",
                                                    "ের", "টি"))
                   for st in s_toks)
    if ca.split() and all(_tok_match(t) for t in ca.split()):
        return True, "token_suffix", False
    a_toks = set(ca.split())
    if len(a_toks) >= 4:
        overlap = len(a_toks & set(cs.split())) / len(a_toks)
        if overlap >= 0.85:
            return False, "token_overlap_%.2f" % overlap, True
    return False, "absent", False


def explanation_problems(item):
    """Numbers / stated key / entities in the explanation that the
    cited source, stem and options do not support. Pure check; the
    gate wrapper below is flag-gated."""
    problems = []
    expl = str(item.get("explanation") or "")
    if not expl:
        return problems
    answer = _answer_text(item)
    # Stated key runs to the danda / '. Source:' boundary; a plain
    # [^.] capture would truncate decimal keys ('6.37 %' -> '6').
    m = re.search(r"(?:Correct answer|সঠিক উত্তর)\s*[:：]?\s*(.+?)"
                  r"(?:।|\.\s|\.\s*$|$)",
                  expl, re.S)
    if m and answer:
        stated = m.group(1).strip()
        if stated.startswith(("—", "-")):
            stated = ""  # 'সঠিক উত্তর — উৎসের উদ্ধৃতিতে...' states no key
        if stated and canonical(stated) != canonical(answer):
            problems.append(_defect(
                "explanation_key_mismatch", "quarantine",
                "explanation states %r, key is %r" % (stated, answer),
                0.95))
    support = " ".join([str(item.get("source_text") or ""),
                        str(item.get("source_quote") or ""),
                        str(item.get("stem") or ""),
                        " ".join(item.get("options") or []),
                        answer])
    expl_nums, support_nums = numbers_of(expl), numbers_of(support)
    extra = sorted({n for n in expl_nums
                    if support_nums.count(n) < expl_nums.count(n)})
    if extra:
        problems.append(_defect(
            "explanation_unsupported_number", "hold",
            "explanation numbers not in source/stem/options: %s"
            % ", ".join(extra), 0.85))
    # Capitalised entity sequences not traceable to support text.
    support_c = canonical(support)
    entities = set()
    for m2 in re.finditer(r"\b(?:[A-Z][a-z]+)(?:\s+[A-Z][a-z]+)+\b", expl):
        ent = m2.group(0)
        if canonical(ent) not in support_c:
            entities.add(ent)
    if entities:
        problems.append(_defect(
            "explanation_unsupported_entity", "hold",
            "explanation entities not in source: %s"
            % ", ".join(sorted(entities)[:4]), 0.6))
    # Cited quote cut mid-number / mid-word at a fixed char cap
    # ('...wage at Tk22,00' for Tk22,000) corrupts the evidence.
    tail = expl.rstrip().rstrip("…").rstrip()
    if re.search(r"\d,\d{1,2}$", tail) or (
            len(expl) >= 200 and tail and tail[-1].isalnum()
            and not tail.endswith(("।", ".", "?", "!", '"', "'"))):
        problems.append(_defect(
            "explanation_quote_truncated", "hold",
            "explanation ends mid-token: ...%s" % tail[-30:], 0.85))
    return problems


def explanation_gate(item, enabled=None):
    """Flag-gated root fix: explanation problems only when
    NIRJAS_QQ_EXPLANATION_CHECK=1 (default off = no problems)."""
    if enabled is None:
        enabled = flag_enabled("NIRJAS_QQ_EXPLANATION_CHECK")
    return explanation_problems(item) if enabled else []


# ---------------------------------------------------------------------------
# Root-fix helpers (flag-gated, identity when off)
# ---------------------------------------------------------------------------
def dedupe_distractors(correct_text, candidates, enabled=None):
    """Drop distractors canonically equal to the key or to an
    earlier distractor (1,400 vs 1400 vs ১৪০০, '66 %' vs '66 percent',
    spelling variants). Identity unless the flag is on."""
    if enabled is None:
        enabled = flag_enabled("NIRJAS_QQ_DISTRACTOR_DEDUP")
    if not enabled:
        return list(candidates)
    seen = {canonical_option(correct_text)}
    out = []
    for cand in candidates:
        key = canonical_option(cand)
        if key in seen:
            continue
        seen.add(key)
        out.append(cand)
    return out


def normalise_digit_script(options, correct_index, enabled=None):
    """Render every numeric option in the correct option's digit
    script, removing the script cue. Identity unless flag is on or
    the key has no digits."""
    opts = list(options)
    if enabled is None:
        enabled = flag_enabled("NIRJAS_QQ_DIGIT_SCRIPT")
    if not enabled or not (0 <= correct_index < len(opts)):
        return opts
    script = digit_script(opts[correct_index])
    if script == "bn":
        return [str(o).translate(_EN_DIGITS) for o in opts]
    if script == "en":
        return [str(o).translate(_BN_DIGITS) for o in opts]
    return opts


# ---------------------------------------------------------------------------
# Per-item validation
# ---------------------------------------------------------------------------
def _answer_text(item):
    opts = item.get("options") or []
    idx = item.get("correct_index")
    if opts and isinstance(idx, int) and 0 <= idx < len(opts):
        return str(opts[idx])
    return str(item.get("answer") or "")


def _jaccard(a_toks, b_toks):
    a, b = set(a_toks), set(b_toks)
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def validate_item(item, prior=()):
    """Verdict for one canonical item. ``prior`` = earlier items
    (same kind preferred) for duplicate / near-duplicate checks."""
    defects = []
    stem = str(item.get("stem") or "")
    opts = [str(o) for o in (item.get("options") or [])]
    idx = item.get("correct_index")
    answer = _answer_text(item)
    source = str(item.get("source_text") or "")
    quote = str(item.get("source_quote") or "")
    kind = item.get("kind") or ("mcq" if opts else "cloze")

    # --- structure / garble -------------------------------------------
    if not stem.strip():
        defects.append(_defect("empty_stem", "quarantine", "stem empty", 0.99))
    if "�" in stem or "�" in answer:
        defects.append(_defect("garbled_text", "quarantine",
                               "U+FFFD in stem/answer", 0.99))
    elif any("�" in o for o in opts):
        bad = [o for o in opts if "�" in o]
        defects.append(_defect("garbled_text", "quarantine",
                               "U+FFFD in distractor %r" % bad[0][:40], 0.99))
    if opts:
        if len(opts) != 4:
            defects.append(_defect("option_count", "quarantine",
                                   "%d options" % len(opts), 0.99))
        if not isinstance(idx, int) or not (0 <= idx < len(opts)):
            defects.append(_defect("bad_correct_index", "quarantine",
                                   "correct_index=%r" % (idx,), 0.99))
        if any(not o.strip() for o in opts):
            defects.append(_defect("empty_option", "quarantine",
                                   "an option is empty", 0.99))
    elif not answer.strip():
        defects.append(_defect("empty_answer", "quarantine",
                               "cloze/QA answer empty", 0.99))
    blanks = stem.count("______")
    if kind in ("cloze",) or blanks:
        if blanks != 1 and kind == "cloze":
            defects.append(_defect("blank_count", "quarantine",
                                   "%d blanks in cloze stem" % blanks, 0.95))
    if _NEG_STEM.search(stem):
        # Incidental negation inside a quoted cloze sentence is
        # common; the gate rule bites on composed MCQ stems.
        defects.append(_defect(
            "negative_stem",
            "hold" if kind in ("mcq", "mcq_bn") else "info",
            "negative word in stem", 0.7))
    if any(f in stem.lower() or f in " ".join(opts).lower()
           for f in _FORBIDDEN):
        defects.append(_defect("forbidden_option", "quarantine",
                               "all/none-of-the-above option", 0.95))
    if stem.rstrip().endswith(("…", "...")):
        defects.append(_defect("stem_truncated", "hold",
                               "stem ends with ellipsis", 0.8))

    # --- answer support / numeric grounding ---------------------------
    if answer:
        if not source and not quote:
            defects.append(_defect("source_missing", "hold",
                                   "no source text supplied; answer "
                                   "support unverifiable", 0.5))
        else:
            ok, method, weak = answer_supported(answer, source or quote,
                                                quote)
            frag_scope = quote or source
            if numbers_of(answer) and number_context.fragment(
                    frag_scope, answer):
                defects.append(_defect(
                    "numeric_fragment", "quarantine" if quote else "hold",
                    "answer %r is one half of a composite amount in "
                    "the cited text" % answer, 0.9))
            elif not ok and weak:
                defects.append(_defect(
                    "answer_support_weak", "hold",
                    "answer only token-overlaps source (%s)" % method, 0.65))
            elif not ok:
                code = ("numeric_ungrounded" if numbers_of(answer)
                        else "answer_unsupported")
                # A vocab/phrase definition may be an editorial
                # expansion of the record's meaning; that is a
                # traceability hold, not a proven wrong key.
                sev = ("hold" if item.get("section") in
                       ("Vocabulary", "Phrases") else "quarantine")
                defects.append(_defect(
                    code, sev,
                    "answer %r not supported by cited source (%s)"
                    % (answer[:60], method), 0.9))
    # Cloze reconstruction: blank + key must rebuild cited text.
    def _dominant(t):
        return "bn" if len(re.findall(r"[\u0980-\u09FF]", t)) >= \
            len(re.findall(r"[A-Za-z]", t)) else "en"
    if blanks == 1 and answer and quote and \
            _dominant(stem) == _dominant(quote):
        core = re.split(r"\s*[—-]\s*(?:শূন্যস্থানে|Which number|কোন সংখ্যা)",
                        stem)[0].strip()
        # The stem often already carries the unit after the blank
        # ('______% ', 'Tk______ crore') while the option repeats
        # it ('66 %', '10,700 crore'); try key, unit-stripped key
        # and bare number before calling it a mismatch.
        variants = {answer,
                    " ".join(t for t in answer.split()
                             if canonical(t) not in _UNIT_TOKENS),
                    " ".join(numbers_of(answer))}
        quote_c = canonical(quote)
        if not any(canonical(core.replace("______", v)) in quote_c
                   or quote_c in canonical(core.replace("______", v))
                   for v in variants if v):
            # Formatting-only differences (66 % vs 66%) are already
            # folded by canonical(); a miss here is a real mismatch
            # of wording, but stems are sometimes edited quotes.
            defects.append(_defect(
                "cloze_reconstruction_mismatch", "hold",
                "stem+key does not rebuild the cited quote", 0.7))

    # --- options: dedup / also-correct / synonym risk ------------------
    if opts and isinstance(idx, int) and 0 <= idx < len(opts):
        canon = [canonical_option(o) for o in opts]
        for i, c in enumerate(canon):
            for j in range(i + 1, len(canon)):
                if c and c == canon[j]:
                    sev = "quarantine"
                    code = ("also_correct_option"
                            if idx in (i, j) else "duplicate_option")
                    defects.append(_defect(
                        code, sev,
                        "options %d and %d canonically equal: %r"
                        % (i, j, opts[i][:50]), 0.97))
        a_toks = set(canon[idx].split())
        synonyms = [canonical(s) for s in item.get("answer_synonyms") or []]
        for i, o in enumerate(opts):
            if i == idx:
                continue
            o_toks = set(canon[i].split())
            # Numeric same-unit distractors share unit tokens by
            # design; synonym risk is a text-option signal only.
            if len(a_toks) >= 2 and len(o_toks) >= 2 \
                    and not numbers_of(answer) and not numbers_of(o):
                contain = len(a_toks & o_toks) / min(len(a_toks), len(o_toks))
                if contain >= 0.85 and canon[i] != canon[idx]:
                    defects.append(_defect(
                        "synonym_risk", "hold",
                        "distractor %r near-contains the key" % o[:50],
                        0.65))
            if synonyms and canon[i] in synonyms:
                defects.append(_defect(
                    "also_correct_option", "quarantine",
                    "distractor %r is a listed synonym of the key"
                    % o[:50], 0.9))
            # Distractor also present in the cited sentence: for a
            # cloze it is a second number/term the sentence itself
            # supplies -- ambiguous signal, not proof of wrongness.
            if quote and blanks == 1:
                o_nums = numbers_of(o)
                # A distractor number already visible in the stem is
                # disambiguated by the stem itself; only a number
                # hidden in the cited sentence is an ambiguity signal.
                if o_nums and all(n in numbers_of(quote) for n in o_nums) \
                        and not any(n in numbers_of(stem) for n in o_nums) \
                        and canonical(o) != canon[idx]:
                    defects.append(_defect(
                        "distractor_also_in_source", "hold",
                        "distractor %r also occurs in cited sentence"
                        % o[:50], 0.6))
                elif not o_nums and canon[i] and canon[i] in canonical(quote):
                    defects.append(_defect(
                        "distractor_also_in_source", "hold",
                        "distractor %r verbatim in cited sentence"
                        % o[:50], 0.6))

        # --- length cue (existing rule: unique longest; ties counted)
        lengths = [len(o.strip()) for o in opts]
        longest = max(lengths)
        if lengths[idx] == longest:
            if lengths.count(longest) == 1:
                defects.append(_defect(
                    "longest_correct_unique", "hold",
                    "key is unique longest option (%d vs %s chars)"
                    % (longest, sorted(lengths, reverse=True)[1]), 0.95))
            else:
                defects.append(_defect(
                    "longest_correct_tied", "info",
                    "key tied for longest (%d chars, %d-way tie)"
                    % (longest, lengths.count(longest)), 0.95))
        if lengths[idx] == min(lengths) and lengths.count(min(lengths)) == 1 \
                and longest >= 3 * max(1, min(lengths)):
            defects.append(_defect(
                "shortest_correct_unique", "info",
                "key unique shortest by >=3x", 0.8))

        # --- digit-script / format cues -------------------------------
        scripts = [digit_script(o) for o in opts]
        if scripts[idx] in ("bn", "en", "mixed"):
            others = [s for i, s in enumerate(scripts)
                      if i != idx and s != "none"]
            if len(others) >= 2 and all(s != scripts[idx] for s in others):
                defects.append(_defect(
                    "cue_digit_script", "hold",
                    "key uniquely in %s digits, distractors %s"
                    % (scripts[idx], "/".join(sorted(set(others)))), 0.95))
        classes = [_option_class(o) for o in opts]
        stem_has_unit = bool(set(_tokens(stem)) & _UNIT_TOKENS) or \
            "%" in stem or "শতাংশ" in stem
        mismatched = [opts[i] for i in range(len(opts))
                      if i != idx and classes[i] != classes[idx]
                      and not (stem_has_unit and
                               {classes[i], classes[idx]} <=
                               {"percent", "plain_number"})]
        # Only call it a defect when the key is numeric and a
        # distractor is a different kind of thing entirely (text,
        # other unit family) -- eliminable without knowledge.
        hard_mismatch = [o for o in mismatched
                         if _option_class(o) == "text"
                         or (classes[idx] != "text"
                             and _option_class(o) != "plain_number"
                             and classes[idx] != "plain_number")]
        if classes[idx] != "text" and hard_mismatch:
            defects.append(_defect(
                "distractor_type_mismatch", "hold",
                "%d distractor(s) not same type as key %r: %s"
                % (len(hard_mismatch), answer[:40],
                   "; ".join(o[:30] for o in hard_mismatch[:3])), 0.8))
        a_nums = numbers_of(answer)
        if a_nums:
            try:
                a_val = float(a_nums[0])
            except ValueError:
                a_val = None
            if a_val:
                implausible = []
                for i, o in enumerate(opts):
                    if i == idx:
                        continue
                    o_nums = numbers_of(o)
                    if not o_nums:
                        continue
                    try:
                        ratio = float(o_nums[0]) / a_val
                    except (ValueError, ZeroDivisionError):
                        continue
                    if ratio >= 50 or ratio <= 0.02:
                        implausible.append(o)
                if implausible:
                    defects.append(_defect(
                        "implausible_distractor", "info",
                        "distractor magnitude >=50x from key: %s"
                        % "; ".join(o[:30] for o in implausible[:3]), 0.7))

    # --- cueing: answer verbatim / numeric in stem ---------------------
    if answer and stem:
        ca, cs = canonical(answer), canonical(stem)
        if ca and len(ca) >= 3 and ca in cs and blanks == 0:
            defects.append(_defect(
                "cue_answer_in_stem", "hold",
                "key %r appears verbatim in stem" % answer[:50], 0.9))
        elif numbers_of(answer) and blanks == 1:
            stem_nums = numbers_of(stem)
            if any(n in stem_nums for n in numbers_of(answer)):
                defects.append(_defect(
                    "cue_answer_in_stem", "hold",
                    "key number %s also appears elsewhere in stem"
                    % ",".join(numbers_of(answer)), 0.75))
    if re.search(r"[-–—]\s*______", stem):
        defects.append(_defect(
            "trivial_hyphen_blank", "hold",
            "blank is a name/model suffix (e.g. constituency or "
            "aircraft model number), low exam value", 0.8))
    # Mangled stem: Latin sentence cut mid-clause with a Bengali
    # 'কত?' tail and no blank ('...enact the কত?'), or a range
    # fragment left by blanking ('-35 unidentified people').
    latin = len(re.findall(r"[A-Za-z]", stem))
    if blanks == 0 and stem.rstrip().endswith("কত?") and latin >= 20:
        defects.append(_defect(
            "stem_mangled", "quarantine",
            "Latin stem truncated into a 'কত?' tail, no blank", 0.9))
    elif re.search(r"(?<![\w\u0980-\u09FF])-\d", stem):
        defects.append(_defect(
            "stem_mangled", "hold",
            "stem contains a range fragment ('-35 ...')", 0.85))
    # Answer in the wrong language for the item surface (e.g. a
    # Bengali recall card whose key is an English paragraph).
    if answer and len(answer) > 40:
        bn_chars = len(re.findall(r"[\u0980-\u09FF]", answer))
        en_chars = len(re.findall(r"[A-Za-z]", answer))
        if item.get("lang") == "bn" and en_chars > 3 * max(1, bn_chars):
            defects.append(_defect(
                "answer_language_mismatch", "hold",
                "Bengali item with English answer", 0.85))
        elif item.get("lang") == "en" and bn_chars > 3 * max(1, en_chars):
            defects.append(_defect(
                "answer_language_mismatch", "hold",
                "English item with Bengali answer", 0.85))

    # Stem language vs surface: a Bengali-overlay MCQ whose stem is
    # still English (or an English-edition MCQ in Bengali) is an
    # incomplete overlay, whatever the key's correctness.
    if kind in ("mcq", "mcq_bn") and stem:
        bn_chars = len(re.findall(r"[\u0980-\u09FF]", stem))
        en_chars = len(re.findall(r"[A-Za-z]", stem))
        if item.get("lang") == "bn" and en_chars > 3 * max(1, bn_chars) \
                and item.get("section") == "Current Affairs":
            defects.append(_defect(
                "stem_language_mismatch", "hold",
                "Bengali overlay stem is English", 0.9))
        elif item.get("lang") == "en" and bn_chars > 3 * max(1, en_chars):
            defects.append(_defect(
                "stem_language_mismatch", "hold",
                "English edition stem is Bengali", 0.9))

    # --- explanation ----------------------------------------------------
    defects.extend(explanation_problems(item))

    # --- duplicates vs prior -------------------------------------------
    stem_c = canonical(stem)
    generic = stem_c in _GENERIC_STEMS or len(stem_c.split()) <= 3
    # A short label cloze ('Inflation now: ______') is meaningful;
    # a blank-first fragment ('______ জন মানুষ রয়েছে',
    # 'There are ______ seats') is not, standalone in revision.
    if kind == "cloze" and stem_c not in _GENERIC_STEMS and (
            (stem.lstrip().startswith("______")
             and len(stem_c.split()) <= 4)
            or stem_c.split()[:2] == ["there", "are"]):
        defects.append(_defect(
            "generic_cloze_stem", "hold",
            "cloze stem too generic to stand alone: %r" % stem[:50], 0.8))
    if stem_c in _GENERIC_STEMS:
        defects.append(_defect(
            "generic_template_question", "info",
            "story-scoped template question (publication/category/"
            "date/headline), repeats by design", 0.95))
    for p in prior or ():
        if generic:
            break  # story-scoped; identical stems are by design
        p_stem = p.get("_stem_canon")
        if p_stem is None:
            p_stem = canonical(p.get("stem") or "")
            p["_stem_canon"] = p_stem
        if not p_stem or not stem_c:
            continue
        p_answer = _answer_text(p)
        if p_stem == stem_c:
            if canonical(p_answer) == canonical(answer):
                defects.append(_defect(
                    "duplicate_question", "quarantine",
                    "exact duplicate of %s (%s)"
                    % (p.get("id"), p.get("date") or "earlier"), 0.97))
            else:
                defects.append(_defect(
                    "conflicting_key", "quarantine",
                    "same stem as %s but key %r vs %r"
                    % (p.get("id"), p_answer[:40], answer[:40]), 0.97))
            break
        sim = _jaccard(stem_c.split(), p_stem.split())
        if sim >= 0.85 and canonical(p_answer) == canonical(answer):
            defects.append(_defect(
                "near_duplicate_question", "hold",
                "stem %.2f similar to %s (%s), same key"
                % (sim, p.get("id"), p.get("date") or "earlier"), 0.8))
            break

    severities = {d["severity"] for d in defects}
    if "quarantine" in severities:
        verdict = "quarantine"
    elif "hold" in severities:
        verdict = "hold"
    else:
        verdict = "release"
    if verdict == "release":
        confidence = 0.9 if (source or quote) else 0.5
    else:
        confidence = min(d["confidence"] for d in defects
                         if d["severity"] == verdict)
    return {"id": item.get("id"), "kind": kind, "lang": item.get("lang"),
            "section": item.get("section"), "date": item.get("date"),
            "verdict": verdict, "confidence": confidence,
            "defects": defects,
            "stem": stem[:160], "answer": answer[:80]}


# ---------------------------------------------------------------------------
# Edition extraction (data-*.json + bn-*.json shapes)
# ---------------------------------------------------------------------------
_MONTHS_EN = ["january", "february", "march", "april", "may", "june",
              "july", "august", "september", "october", "november",
              "december"]


def _expanded_date(iso):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(iso or ""))
    if not m:
        return ""
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= mo <= 12):
        return ""
    return "%s %d %s %d" % (iso, d, _MONTHS_EN[mo - 1], y)


def _story_text(story):
    parts = [story.get("headline", ""), story.get("summary", ""),
             story.get("detail", ""), story.get("one_liner", ""),
             story.get("why_it_matters", ""), story.get("exam_facts", ""),
             story.get("figures", ""), story.get("category", ""),
             _expanded_date(story.get("article_date")),
             _expanded_date(story.get("event_date"))]
    for kf in story.get("key_facts") or []:
        parts += [kf.get("label", ""), kf.get("value", ""),
                  kf.get("original", "")]
    for src in story.get("sources") or []:
        if isinstance(src, dict):
            parts += [src.get("publication", ""), src.get("headline", "")]
    return " ".join(str(p) for p in parts if p)


def _quote_from_explanation(expl):
    m = re.search(r"(?:Source:|উৎসের উদ্ধৃতি:)\s*(.+)$",
                  str(expl or ""), re.S)
    return m.group(1).strip().rstrip("…") if m else ""


def extract_edition_items(data, bn=None):
    """Canonical items for one edition: EN+BN MCQs, per-story
    mcq_practice, EN+BN recall cloze. exam_qa duplicates the recall
    labels/answers, so it is not double-counted."""
    date = data.get("edition_date")
    items = []
    stories = {s.get("id"): s for s in data.get("stories") or []}
    bn_stories = (bn or {}).get("stories") or {}
    words = {canonical(w.get("Headword / phrase", "")): w
             for w in data.get("words") or []}
    phrases = {canonical(p.get("Phrase", "")): p
               for p in data.get("phrases") or []}

    for m in data.get("mcqs") or []:
        opts = [m["options"][L] for L in "ABCD"]
        idx = "ABCD".index(m["correct"]) if m.get("correct") in "ABCD" else None
        story = stories.get(m.get("source")) or {}
        bn_story = bn_stories.get(m.get("source")) or {}
        quote = _quote_from_explanation(m.get("explanation"))
        synonyms = []
        if m.get("section") == "Vocabulary":
            head = re.search(r"'([^']+)'", m.get("question", ""))
            word = words.get(canonical(head.group(1))) if head else None
            source_text = " ".join(str(v) for v in (word or {}).values())
            if word:
                synonyms = [s.strip() for s in
                            str(word.get("Synonyms", "")).split(";")
                            if s.strip()]
        elif m.get("section") == "Phrases":
            head = re.search(r"'([^']+)'", m.get("question", ""))
            phrase = phrases.get(canonical(head.group(1))) if head else None
            source_text = " ".join(str(v) for v in (phrase or {}).values())
        else:
            source_text = " ".join([quote, _story_text(story),
                                    _story_text(bn_story)])
        items.append({
            "id": "%s-mcq-%s" % (date, m.get("no")), "kind": "mcq",
            "lang": "en", "date": date, "section": m.get("section"),
            "stem": m.get("question", ""), "options": opts,
            "correct_index": idx, "explanation": m.get("explanation", ""),
            "source_text": source_text, "source_quote": quote,
            "answer_synonyms": synonyms, "story": m.get("source")})
        bn_mcq = ((bn or {}).get("mcqs") or {}).get(str(m.get("no")))
        if bn_mcq:
            items.append({
                "id": "%s-mcqbn-%s" % (date, m.get("no")), "kind": "mcq_bn",
                "lang": "bn", "date": date, "section": m.get("section"),
                "stem": bn_mcq.get("question", ""),
                "options": [bn_mcq["options"][L] for L in "ABCD"],
                "correct_index": idx,
                "explanation": bn_mcq.get("explanation", ""),
                "source_text": source_text + " " + _story_text(bn_story),
                "source_quote": quote, "answer_synonyms": [],
                "story": m.get("source")})

    for s in data.get("stories") or []:
        sid = s.get("id")
        bn_s = bn_stories.get(sid) or {}
        source_text = " ".join([_story_text(s), _story_text(bn_s)])
        fact_by_label = {}
        for kf in (bn_s.get("key_facts") or []) + (s.get("key_facts") or []):
            fact_by_label[canonical(kf.get("label", ""))] = kf
        module = s.get("learning_module") or {}
        for i, p in enumerate(module.get("mcq_practice") or []):
            kf = fact_by_label.get(canonical(p.get("question", "")))
            # The explanation's cited quote is part of the evidence
            # the answer must trace to (it is often fuller than the
            # story summary); truncation of that quote is checked
            # separately in explanation_problems.
            quote = _quote_from_explanation(p.get("explanation")) or \
                (kf or {}).get("original", "")
            items.append({
                "id": "%s-%s-practice-%d" % (date, sid, i + 1),
                "kind": "practice", "lang": "bn", "date": date,
                "section": s.get("category"),
                "stem": p.get("question", ""),
                "options": list(p.get("options") or []),
                "correct_index": p.get("correct"),
                "explanation": p.get("explanation", ""),
                "source_text": source_text + " " + quote,
                "source_quote": quote,
                "story": sid})
        for lang, story in (("en", s), ("bn", bn_s)):
            for i, r in enumerate(story.get("recall_cards") or []):
                items.append({
                    "id": "%s-%s-recall%s-%d" % (date, sid, lang, i + 1),
                    "kind": "cloze", "lang": lang, "date": date,
                    "section": s.get("category"),
                    "stem": r.get("cloze", ""), "options": [],
                    "correct_index": None, "answer": r.get("answer", ""),
                    "explanation": "",
                    "source_text": _story_text(story) + " " + source_text,
                    "source_quote": "", "story": sid})
    return items


def audit_items(items, prior=()):
    """Validate sequentially; earlier items of the same kind join
    the prior pool so within-edition duplicates are caught too."""
    pool = list(prior)
    results = []
    for item in items:
        same_kind = [p for p in pool if p.get("kind") == item.get("kind")]
        results.append(validate_item(item, prior=same_kind))
        pool.append(item)
    # Edition-level: a distractor reused across many items becomes
    # eliminable by familiarity (the same longest vocab definitions
    # recur 7-9x in Dec 17-20). Info only; never changes verdict.
    reuse = Counter()
    for item in items:
        opts = item.get("options") or []
        for i, o in enumerate(opts):
            if i != item.get("correct_index"):
                reuse[(item.get("kind"), canonical_option(o))] += 1
    for item, result in zip(items, results):
        opts = item.get("options") or []
        worst = max([reuse[(item.get("kind"), canonical_option(o))]
                     for i, o in enumerate(opts)
                     if i != item.get("correct_index")] or [0])
        if worst >= 4:
            result["defects"].append(_defect(
                "distractor_reused", "info",
                "a distractor recurs %dx in this edition" % worst, 0.9))
    return results


def summarise(results):
    by_kind = {}
    for r in results:
        k = by_kind.setdefault(r["kind"], Counter())
        k["n"] += 1
        k[r["verdict"]] += 1
        for d in r["defects"]:
            k["defect:" + d["code"]] += 1
    total = Counter()
    total["n"] = len(results)
    for r in results:
        total[r["verdict"]] += 1
        for d in r["defects"]:
            total["defect:" + d["code"]] += 1
    return {"total": dict(total),
            "by_kind": {k: dict(v) for k, v in sorted(by_kind.items())}}


def longest_distribution(items):
    """Unique-longest / tied-longest key counts per MCQ kind --
    the distribution the longest-correct rule governs."""
    out = {}
    for item in items:
        opts = item.get("options") or []
        idx = item.get("correct_index")
        if len(opts) != 4 or not isinstance(idx, int):
            continue
        k = out.setdefault(item["kind"], Counter())
        lengths = [len(str(o).strip()) for o in opts]
        k["n"] += 1
        if lengths[idx] == max(lengths):
            k["unique_longest" if lengths.count(max(lengths)) == 1
              else "tied_longest"] += 1
        if lengths[idx] == min(lengths) and \
                lengths.count(min(lengths)) == 1:
            k["unique_shortest"] += 1
        k["correct_pos_%d" % idx] += 1
    return {k: dict(v) for k, v in sorted(out.items())}


def replacement_need(results, target, kind="mcq"):
    """Replacements / candidate pool needed to field ``target``
    release-grade items of ``kind`` at the observed rates."""
    rows = [r for r in results if r["kind"] == kind]
    n = len(rows)
    q = sum(1 for r in rows if r["verdict"] == "quarantine")
    h = sum(1 for r in rows if r["verdict"] == "hold")
    release = n - q - h
    pool_strict = None
    if release:
        import math
        pool_strict = math.ceil(target * n / release)
    pool_no_quarantine = None
    if n - q:
        import math
        pool_no_quarantine = math.ceil(target * n / (n - q))
    return {"kind": kind, "n": n, "quarantine": q, "hold": h,
            "release": release, "target": target,
            "replacements_must": q,
            "replacements_strict": q + h,
            "candidate_pool_no_quarantine": pool_no_quarantine,
            "candidate_pool_release_only": pool_strict}
