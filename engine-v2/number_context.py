"""Whole-number evidence for both digit scripts. Preserve source spans."""
import re

_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
NUMBER = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?")
_COMPOSITE = re.compile(
    r"\d+(?:,\d+)*(?:\.\d+)?\s+(?:হাজার|লাখ|লক্ষ|কোটি|শত|দশমিক|"
    r"thousand|lakh|crore|million|billion|hundred|point)\s+\d+(?:,\d+)*(?:\.\d+)?",
    re.I)


def numbers(text):
    return [m.group().translate(_DIGITS).replace(",", "")
            for m in NUMBER.finditer(str(text or ""))]


def fragment(text, value):
    """Neither half of '১ হাজার ৫১৩ কোটি' is the reported amount."""
    target = numbers(value)
    return len(target) == 1 and any(
        target[0] in numbers(m.group()) for m in _COMPOSITE.finditer(text or ""))


def supporting_line(value, *lines):
    target = numbers(value)
    for line in lines:
        if not line or fragment(line, value):
            continue
        if target and set(target).issubset(numbers(line)):
            return line
        if not target and value and value in line:
            return line
    return ""


def recall_card(sentence, preferred):
    """Blank a unique, complete numeric token, keeping units in context."""
    candidates = list(NUMBER.finditer(sentence))
    preferred_numbers = numbers(preferred)
    if preferred_numbers:
        candidates = [m for m in candidates if numbers(m.group()) == preferred_numbers]
    for m in candidates:
        answer = m.group()
        if (numbers(sentence).count(numbers(answer)[0]) != 1 or fragment(sentence, answer)
                or sentence[max(0, m.start() - 1):m.start()] in ('-', '–', '—')
                or sentence[m.end():m.end()+1] in ('-', '–', '—')):
            continue
        return {"cloze": sentence[:m.start()] + "______" + sentence[m.end():],
                "answer": answer}
    return None
