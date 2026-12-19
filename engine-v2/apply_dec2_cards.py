"""Phase A Dec 2 card fixes — applied to the LIVE engine first.
Run: python3 apply_dec2_cards.py  (from ~/workspace/nirjas-engine-next/engine-v2/)
"""
import sys

def apply(path, edits):
    src = open(path, encoding="utf-8").read()
    for old, new, tag in edits:
        assert src.count(old) == 1, f"{path} {tag}: anchor found {src.count(old)} times"
        src = src.replace(old, new)
    open(path, "w", encoding="utf-8").write(src)
    print(f"applied {len(edits)} edits to {path}")

apply("sentence_composer.py", [
    # Q1. EN card questions: send / demand / target (after the
    # bare-count block, so a bare-integer count still asks 'How
    # many ...?' first — the 54 rivers are a count, not a demand).
    ('''        else:
            return _count_question_en(lab, quote or "", v)
    # A time ('47.89 seconds').
''',
     '''        else:
            return _count_question_en(lab, quote or "", v)
    # A send ('Expatriate Bangladeshis sent $3.75 billion') — the
    # card asks how much was sent, never 'What are the senders?'.
    # A demand ('Delegates called for at least 40%') — the card
    # asks what was called for, never 'What are the delegates?'.
    # A target ('Bangladesh targets 5,000MW') — the card asks what
    # the target is, never 'What are Bangladesh targets?'.
    # (2026-12-10, Phase A Dec 2 CA03/CA13/CA11.)
    if direction == "send":
        return "How much did " + art + " send?"
    if direction == "demand" and _demand_near(quote or "", v):
        return "What did " + art + " call for?"
    if _is_target_fact(quote or ""):
        _tl = re.sub(r"(?i)\\s+(targets?|aims?|plans?|seeks?|intends?)$",
                     "", lab).strip()
        if _tl:
            return "What is " + _poss_en(_tl) + " target?"
        return "What is the target?"
    # A time ('47.89 seconds').
''', "Q1 EN send/demand/target"),
    # Q2. EN percent + down: 'fell from X' (the poverty rate fell
    # FROM 31.5%, it did not fall BY 31.5%).
    ('''        if direction == "down":
            return "By how much did " + art + " fall?"
        if direction == "up":
            return "By how much did " + art + " rise?"
''',
     '''        if direction == "down":
            if re.search(r"\\bfrom\\s+" + re.escape(v),
                         quote or "", re.I):
                return "From what did " + art + " fall?"
            return "By how much did " + art + " fall?"
        if direction == "up":
            return "By how much did " + art + " rise?"
''', "Q2 EN fell from"),
    # Q3. BN card questions: send / demand / target (after the
    # bare-count block, same order as the English builder).
    ('''    if _is_bare_count or _is_scaled_count:
        return _count_question_bn(lab, s, v, en_noun=en_noun)
    if u in ("%", "percent", "শতাংশ"):
''',
     '''    if _is_bare_count or _is_scaled_count:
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
    if u in ("%", "percent", "শতাংশ"):
''', "Q3 BN send/demand/target"),
    # Q4. BN percent: 'থেকে কমেছে' (fell FROM X).
    ('''    if u in ("%", "percent", "শতাংশ"):
        if _bn_is_people(lab):
            return lab + " কত শতাংশ?"
        if "কমেছে" in s or "কমে গেছে" in s:
            return lab + " কত কমেছে?"
''',
     '''    if u in ("%", "percent", "শতাংশ"):
        if _bn_is_people(lab):
            return lab + " কত শতাংশ?"
        if "থেকে কমেছে" in s:
            return lab + " কত থেকে কমেছে?"
        if "কমেছে" in s or "কমে গেছে" in s:
            return lab + " কত কমেছে?"
''', "Q4 BN fell from"),
])

apply("convert_to_app.py", [
    # C1. A fact the summary dedupe already dropped (same number
    # told twice with different verbs — 'size of the parliament' /
    # 'size of parliament', both 850) must not get a second card.
    # (2026-12-10, Phase A Dec 2 CA05.)
    ('''    for fi in order:
        if len(key_facts) >= 4:
            break
        le, lb = lab_en.get(fi, ""), lab_bn.get(fi, "")
''',
     '''    for fi in order:
        if len(key_facts) >= 4:
            break
        # A fact the summary dedupe already dropped (same number
        # told twice with different verbs) must not get a second
        # card. A fact with no label or value cannot be carded
        # anyway, so only a labelled, valued, dropped fact skips.
        # (2026-12-10, Phase A Dec 2 CA05: two 850 cards.)
        if fi not in _keep_lv and lab_en.get(fi) and val_en.get(fi):
            continue
        le, lb = lab_en.get(fi, ""), lab_bn.get(fi, "")
''', "C1 card dedupe"),
])
print("done")
