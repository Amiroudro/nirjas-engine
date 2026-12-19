# Enrichment additions — 30 Nov 2026 (applied)

## Why
Edition 24 (30 Nov) printed all 20 words with empty IPA, synonyms, antonyms,
word family and collocations — 0/20, where Editions 22–29 Nov all had 20/20.
Root cause: all 20 words came from the 30-word batch added 29 Nov, and none
of those 30 existed in rules/enrichment.json. Step 10 (step10_vocab.py)
enriches from enrichment.json first, then from earlier editions; these words
had never appeared in an earlier edition, so every field came back empty.
The converter already documents this as the fix location (convert_to_app.py,
"unmeetable": "Fix belongs in Step 10 (a synonym/antonym source) or in the
bank — not in the converter").

## What was added
- 30 word entries (the full 29 Nov batch): remain, development, limit,
  research, reach, security, finance, risk, investment, exchange, economic,
  annual, trade, responsible, financial, operation, industry, maintain,
  crisis, record + the 10 still unused: justice, growth, trial, draft,
  capital, negotiation, average, human, affect, fail.
- 8 phrase entries (collocations + usage): generation capacity,
  finance minister, solar project, electricity supply, planning minister,
  water resources, party alliance, import duties. (general election and
  food security were already enriched.)
- Format matches the existing file exactly (ipa, bangla_phonetic, synonyms,
  antonyms, word_family, collocations, provenance). Antonyms use the file's
  own "No direct antonym" convention where no clear antonym exists.
- enrichment.json: 281 words / 68 phrases -> 311 words / 76 phrases.
- Backup: enrichment.json.bak-2026-11-30 (pre-change copy).
- Additions kept as a separate reviewable file:
  enrichment-additions-2026-11-30.json.

## Verification (engine's own code, 30 Nov ~12:55 Dhaka)
- step10_vocab._word_enrichment for all 30 words: every field fills, none empty.
- step10_vocab._phrase_enrichment for all 10 Edition 24 phrases: collocations fill.
- If Edition 24 re-ran: synonym pool 20/20, antonym pool 12/20,
  collocation pool 20/20 (check_data #7/#8 needs >=15/20, >=10/20, >=15/20).

## Still open (not fixed here)
- `financial` example in Edition 24 is a copyright footer ("© 2026 - All
  Rights with The Financial Express"). The example picker needs a guard to
  skip footer/copyright lines. `remain`'s example is a 394-char article dump;
  the real sentence is in the supplement.
- Any brand-new word the 07:15 top-up adds tomorrow will need the same
  enrichment, or the same gap returns for that word. The top-up should add
  enrichment entries alongside new bank words.
- Published Edition 24 files / live site untouched. Rebuilding the pack is
  Rudro's call.
