"""Phase A Dec 2 batch fixes — applied to the LIVE engine first.
Each edit is an exact replacement with an assertion; a mismatch
fails loudly instead of silently editing the wrong place.
Run: python3 apply_dec2_fixes.py  (from ~/workspace/nirjas-engine-next/engine-v2/)
"""
import sys

PATH = "sentence_composer.py"
src = open(PATH, encoding="utf-8").read()
orig = src

def rep(old, new, tag):
    global src
    assert src.count(old) == 1, f"{tag}: anchor found {src.count(old)} times"
    src = src.replace(old, new)

# E1. Lexicon: countries / discrepancy / poverty / fuel assemblies /
# expatriate Bangladeshis / rivers (Dec 2 CA12/CA02/CA11/CA14).
rep('''    "asif nazrul": "আসিফ নজরুল", "nazrul": "নজরুল",
''',
'''    "asif nazrul": "আসিফ নজরুল", "nazrul": "নজরুল",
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
    "expatriate bangladeshis": "প্রবাসী বাংলাদেশিরা",
    "expatriate bangladeshi": "প্রবাসী বাংলাদেশি",
    "rivers": "নদী", "river": "নদী",
    "common rivers": "সাধারণ নদী",
''', "E1 lexicon")

# E2. _NOUN_AFTER_STOP: 'and' (Dec 2 CA05: '850 seats and pave the
# way' gave the card 'How many seats and paves?').
rep('''    "more", "less", "than", "a", "an", "the", "was", "were", "is",''',
'''    "more", "less", "than", "a", "an", "and", "the", "was", "were", "is",''',
    "E2 noun_after_stop")

# E3. _noun_after_number: strip a trailing participle (Dec 2 CA14:
# '54 common rivers shared' -> 'common rivers', never 'shareds').
rep('''    if not words:
        return ""
    phrase = " ".join(words)
    if words[0] in _NOUN_AFTER_STOP:
        return ""
    return _pluralize_en(words[-1]) if len(words) == 1 else \\
        " ".join(words[:-1] + [_pluralize_en(words[-1])])
''',
'''    if not words:
        return ""
    phrase = " ".join(words)
    if words[0] in _NOUN_AFTER_STOP:
        return ""
    # A trailing participle is a relative clause, not part of the
    # counted noun ('54 common rivers shared' -> 'common rivers',
    # never 'common rivers shareds'). (2026-12-10, Phase A Dec 2
    # CA14.)
    while len(words) > 1 and words[-1].lower() in (
            "analysed", "analyzed", "surveyed", "covered",
            "examined", "reviewed", "handled", "managed",
            "notched", "recorded", "registered", "posted",
            "record", "demonstrated", "shared"):
        words = words[:-1]
    return _pluralize_en(words[-1]) if len(words) == 1 else \\
        " ".join(words[:-1] + [_pluralize_en(words[-1])])
''', "E3 noun_after_number")

# E4. _OBJECT_VERBS: 'pointed' (Dec 2 CA02: 'He pointed to a
# discrepancy of nearly $10 billion' labelled itself 'he pointed
# to a discrepancy').
rep('''    "suffers", "suffer", "suffered",
''',
'''    "suffers", "suffer", "suffered",
    # 2026-12-10 (Phase A, Dec 2 CA02): 'He pointed to a
    # discrepancy of nearly $10 billion' labelled itself 'he
    # pointed to a discrepancy' — 'pointed' was not a label verb,
    # so the verb rode into the label. It takes its object as the
    # label ('discrepancy'), not its subject.
    "pointed", "point", "points",
''', "E4 object_verbs")

# E5. fact_label_en trailing-participle strip: 'overstated' /
# 'understated' (Dec 2 CA02: 'GDP growth overstated' -> 'GDP growth').
rep('''    for _part in ("analysed", "analyzed", "surveyed", "covered",
                  "examined", "reviewed", "handled", "managed"):
        if label.lower().endswith(" " + _part):
''',
'''    for _part in ("analysed", "analyzed", "surveyed", "covered",
                  "examined", "reviewed", "handled", "managed",
                  "overstated", "understated", "inflated"):
        if label.lower().endswith(" " + _part):
''', "E5 participle strip")

# E6. _DIRECTION_CLASS: 'sent' is a send, never a level.
rep('''    ("sent", "level"), ("send", "level"), ("sends", "level"),
''',
'''    ("sent", "send"), ("send", "send"), ("sends", "send"),
''', "E6 sent direction")

# E7. _DIRECTION_CLASS: overstate / understate directions.
rep('''    ("called for", "demand"), ("calls for", "demand"),
    ("demanded", "demand"),
]
''',
'''    ("called for", "demand"), ("calls for", "demand"),
    ("demanded", "demand"),
    # A 'send' is never a level ('The expatriate Bangladeshis
    # stood at $3.75 billion' — they SENT it). An overstatement
    # is never a level either ('The GDP growth stood at 1.13
    # percent' — it was OVERSTATED BY 1.13 points).
    # (2026-12-10, Phase A Dec 2 CA03/CA02.)
    ("overstated by", "overstate"), ("understated by", "understate"),
]
''', "E7 overstate direction")

# E8. _DIRECTION_VERB_CLASS: send / overstate / understate are
# actor-class directions (like demand).
rep('''    if _d in ("approval", "announce", "launch", "sign", "start",
              "event", "decision", "demand"):
''',
'''    if _d in ("approval", "announce", "launch", "sign", "start",
              "event", "decision", "demand", "send", "overstate",
              "understate"):
''', "E8 verb class")

# E9. _demand_near helper (Dec 2 CA14: the 54 rivers are not the
# thing demanded — the demand verb is 24 words away).
rep('''def fact_direction(quote, value="", unit=""):
''',
'''def _demand_near(quote, value):
    """A demand ('called for X') only governs a number close to
    the demand verb: 'Delegates called for at least 40%' (2 words)
    is a demand; 'called for revising the treaty ... and all 54
    common rivers' (24 words) is not — the 54 is the rivers, not
    the thing demanded. (2026-12-10, Phase A Dec 2 CA14.)"""
    if not value:
        return False
    q = _clean(quote or "")
    m = re.search(r"\\b(called for|calls for|demanded|demands)\\b",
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
''', "E9 demand_near")

# E10. BN demand branch: proximity guard.
rep('''    if direction == "demand":
        # 'Delegates called for at least 40% ...' — a demand, never
        # a level ('Delegates became 40%'). The label is the actor.
        # (2026-12-10, Phase A Dec 1 CA11.)
        if not val_bn:
            return ""
''',
'''    if direction == "demand" and _demand_near(quote, value):
        # 'Delegates called for at least 40% ...' — a demand, never
        # a level ('Delegates became 40%'). The label is the actor.
        # (2026-12-10, Phase A Dec 1 CA11.)
        if not val_bn:
            return ""
''', "E10 BN demand guard")

# E11. EN demand branch: proximity guard.
rep('''    if direction == "demand":
        # 'Delegates called for at least 40% ...' — a demand, never
        # a level ('The delegates called for at least stood at
        # 40%'). The label is the actor. (2026-12-10, Phase A Dec 1
        # CA11; the BN frame exists, the EN one was missing.)
        if not val_en:
            return ""
''',
'''    if direction == "demand" and _demand_near(quote, value):
        # 'Delegates called for at least 40% ...' — a demand, never
        # a level ('The delegates called for at least stood at
        # 40%'). The label is the actor. (2026-12-10, Phase A Dec 1
        # CA11; the BN frame exists, the EN one was missing.)
        if not val_en:
            return ""
''', "E11 EN demand guard")

# E12. BN send + overstate frames (after the BN demand branch).
rep('''        return f"{period}{label} {_atleast}{val_bn}{_suf} দাবি জানিয়েছে।"
    if _vc == "action" and _verb in _ACTION_PAST_BN:
''',
'''        return f"{period}{label} {_atleast}{val_bn}{_suf} দাবি জানিয়েছে।"
    if direction == "send":
        # 'Expatriate Bangladeshis sent $3.75 billion' — the amount
        # was SENT, never a level ('The expatriate Bangladeshis
        # stood at $3.75 billion'). The label is the actor.
        # (2026-12-10, Phase A Dec 2 CA03.)
        if not val_bn:
            return ""
        _rec = "রেকর্ড " if re.search(
            r"\\ba record\\s+\\D{0,4}" +
            re.escape(str(value).replace(",", "")), quote, re.I) \\
            else ""
        _v = "পাঠাবে" if re.search(r"\\bwill\\s+send\\b", quote, re.I) \\
            else "পাঠিয়েছে"
        return f"{period}{label} {_rec}{val_bn} {_v}।"
    if direction in ("overstate", "understate"):
        # 'GDP growth overstated by up to 1.13 percentage points' —
        # the amount BY WHICH it was overstated, never a level
        # ('The GDP growth stood at 1.13 percent').
        # (2026-12-10, Phase A Dec 2 CA02.)
        if not val_bn:
            return ""
        _w = "বেশি দেখানো হয়েছিল" if direction == "overstate" \\
            else "কম দেখানো হয়েছিল"
        _pj = " পর্যন্ত" if re.search(r"\\bup to\\b", quote, re.I) \\
            else ""
        return f"{period}{label} {val_bn}{_pj} {_w}।"
    if _vc == "action" and _verb in _ACTION_PAST_BN:
''', "E12 BN send/overstate")

# E13. EN send + overstate frames (after the EN demand branch).
rep('''        return (f"{_en_the(_lab)}{_lab} {_verb} "
                f"{_atleast}{val_en}{period}.")
    if _vc == "action" and _verb in _ACTION_PAST_EN:
''',
'''        return (f"{_en_the(_lab)}{_lab} {_verb} "
                f"{_atleast}{val_en}{period}.")
    if direction == "send":
        # 'Expatriate Bangladeshis sent $3.75 billion' — the amount
        # was SENT, never a level ('The expatriate Bangladeshis
        # stood at $3.75 billion'). The label is the actor.
        # (2026-12-10, Phase A Dec 2 CA03.)
        if not val_en:
            return ""
        _rec = "a record " if re.search(
            r"\\ba record\\s+\\D{0,4}" +
            re.escape(str(value).replace(",", "")), quote, re.I) \\
            else ""
        if re.search(r"\\bwill\\s+send\\b", quote, re.I):
            _v = "will send"
        elif re.search(r"\\bsends\\b", quote, re.I):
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
        _w = "overstated" if direction == "overstate" \\
            else "understated"
        _up = "up to " if re.search(r"\\bup to\\b", quote, re.I) \\
            else ""
        return (f"{_en_the(label)}{label} was {_w} by {_up}"
                f"{val_en}{period}.")
    if _vc == "action" and _verb in _ACTION_PAST_EN:
''', "E13 EN send/overstate")

# E14. EN down frame: 'fell from X' (Dec 2 CA02: the poverty rate
# declined FROM 31.5% in 2010, it did not fall BY 31.5%).
rep('''        if _is_conditional(quote, value):
            return (f"{_en_the(label)}{label} would have fallen to "
                    f"{val_en}{_suf}.")
        if re.search(r"by\\s+more\\s+than", quote, re.I):
''',
'''        if _is_conditional(quote, value):
            return (f"{_en_the(label)}{label} would have fallen to "
                    f"{val_en}{_suf}.")
        # 'declined from 31.5% in 2010 to 24.3% in 2016' — the value
        # is the level it fell FROM, never 'fell by 31.5%' (it fell
        # by 7.2 points). (2026-12-10, Phase A Dec 2 CA02.)
        if re.search(r"\\bfrom\\s+" + re.escape(
                str(value).replace(",", "")), quote, re.I):
            return f"{_en_the(label)}{label} fell from {val_en}{_suf}."
        if re.search(r"by\\s+more\\s+than", quote, re.I):
''', "E14 EN fell from")

# E15. BN down frame: 'X থেকে কমেছে'.
rep('''        if _is_conditional(quote, value):
            return f"{_per}{label} কমে {val_bn} হতো।"
        if by_more:
''',
'''        if _is_conditional(quote, value):
            return f"{_per}{label} কমে {val_bn} হতো।"
        # 'declined from 31.5% in 2010 to 24.3% in 2016' — the value
        # is the level it fell FROM, never 'কমেছে' (it fell by 7.2
        # points). (2026-12-10, Phase A Dec 2 CA02.)
        if re.search(r"\\bfrom\\s+" + re.escape(
                str(value).replace(",", "")), quote, re.I):
            return f"{_per}{label} {val_bn} থেকে কমেছে।"
        if by_more:
''', "E15 BN fell from")

open(PATH, "w", encoding="utf-8").write(src)
print(f"applied 15 edits to {PATH} ({len(orig)} -> {len(src)} chars)")
