#!/usr/bin/env python3
"""Find clean, sentence-local collocation windows for the 2026-12-07
phrase batch. Windows are taken WITHIN a single sentence (headline,
fact quote, or body sentence) so no join-boundary artefacts appear.
Prints up to 8 distinct windows per phrase for hand-picking.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

DAYS = ["2026-12-04", "2026-12-05", "2026-12-06"]
PHRASES = [
    "police station", "bangladeshi workers", "charge framing",
    "cultural heritage", "primary school", "atomic bomb",
    "nuclear weapons", "professional development", "primary healthcare",
    "labour unrest", "electoral overhaul", "press secretary",
    "census data", "founding anniversary", "former prime minister",
]
_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")

def sentences(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    return [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]

def windows(phrase, texts, before=2, after=2, limit=8):
    pat = re.compile(r"\b" + re.escape(phrase.lower()) + r"\b")
    out, seen = [], set()
    for text in texts:
        for sent in sentences(text):
            low = sent.lower()
            for m in pat.finditer(low):
                left = low[:m.start()].split()
                right = low[m.end():].split()
                w = " ".join(left[-before:] + [low[m.start():m.end()]] + right[:after])
                w = re.sub(r"\s+", " ", w).strip(" .,;:\"'()[]")
                if not w or w in seen:
                    continue
                seen.add(w)
                out.append(w)
                if len(out) >= limit:
                    return out
    return out

def main():
    texts = []
    for d in DAYS:
        data = json.loads((HERE / "runs" / d / f"items-{d}.json").read_text(encoding="utf-8"))
        for it in data.get("items") or []:
            texts.append(it.get("headline", ""))
            for f in it.get("facts", []) or []:
                texts.append(f.get("quote", "") or "")
            texts.append(it.get("body_text", "") or "")
    for p in PHRASES:
        print(f"### {p}")
        for w in windows(p, texts):
            print(f"  - {w}")
        print()

if __name__ == "__main__":
    main()
