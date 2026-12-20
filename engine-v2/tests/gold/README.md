# Gold EN/BN pairs (P2 slice C, 2026-12-20)

Approved English/Bengali story text used as a regression baseline:
`tests/test_p2_gold.py` asserts bn_sense, numeral preservation and
entity recording against it, and measures composer divergence from it.

## Files

- `gold_pairs_v1.json` — 68 pairs + 17 recorded exclusions + metadata.
- `extract_gold.py` — builds a new version from edition files; refuses
  to overwrite an existing version.
- `gold_common.py` — numeral/entity/skeleton/fact helpers shared by the
  extractor, the TM probe and the test. One definition, three users.
- `tm_probe.py` — headline-skeleton translation-memory assessment.

## Provenance (v1)

Source: the hand-repaired Dec 17–20 2026 editions in `editions/`
(`data-YYYY-MM-DD.json` = English app format, `bn-YYYY-MM-DD.json` =
Bengali overlay keyed by story id). These editions were hand-repaired
and eye-read before publish (Dec 17 garble repair, Dec 19 30-story
rebuild, Dec 20 25-story edition), so their text is the approved
reference — not template output. 85 stories seen (15+15+30+25).

Filter, in order (see `extract_gold.py`):

1. EN and BN headline+summary all non-empty — 0 excluded.
2. BN story bn_sense **0 severe** (`bn_sense_gate.check_bn_story`) —
   0 excluded.
3. Digit-normalised numeral multisets of EN headline+summary ==
   BN headline+summary **exactly** — 17 excluded, each recorded in the
   file's `excluded` list with the differing numerals.

68 pairs kept (Dec 17: 9, 18: 13, 19: 25, 20: 21), under the 120 cap.
Each pair carries date, story id, category, source publication/host/
URL, EN+BN headline+summary, per-field numeral lists, recorded Latin
entities, composer-shaped BN facts (from BN `key_facts`), and the
bn_sense counts. Some stories repeat across days with slightly
different summaries; they are kept as separate provenance records.

### The numeral rule is deliberately strict

Unit conversions (Tk418.79 billion = ৪১,৮৭৯ কোটি), spelled-out numbers
("Fifty-five" = ৫৫, "3 countries" = তিন দেশের, "8th" = অষ্টম),
roman numerals (Tier-II = টিয়ার-২), "H1" = ছয় মাসে, and headline-only
figures all count as mismatches and exclude the story. Most of the 17
exclusions are good translations; they are out because gold must be
assertable without exceptions. If a future version wants them in, the
numeral normaliser grows a documented equivalence (and the version
number bumps) — the pairs are never quietly edited in.

### Headlines are aligned, not literal translations

The BN headline is often the source paper's own framing and the EN
headline a different one (Dec 20 CA01: BN headline has no figure, EN
headline leads with "fall about 5%"). Summaries are close
translations. Anything scoring headline translation quality against
gold must remember this: divergence is expected, wrong facts are not.

### Entities

352 Latin proper-noun/acronym instances recorded across gold; exactly
1 is kept in Latin form in the BN text, 351 are transliterated into
Bengali script (US → যুক্তরাষ্ট্র, EU → ইইউ, Bangladesh Bank →
বাংলাদেশ ব্যাংক). So the test records `in_bn_latin` per entity and
asserts the recording recomputes — it never asserts Latin presence,
which would fail correct Bengali.

## Composer baseline (2026-12-20, gold v1)

Measured by `test_p2_gold.py`, printed every run, not asserted except
for defect ratchets:

- Headlines composed from BN facts/headline: **8/68 (11.8%)** at last
  measurement (12/68 earlier the same day — composer fixes landing in
  parallel dropped wrong-subject headlines rather than adding
  coverage), 1 exact match to gold, mean token F1 vs gold headline
  **0.24**. No composed headline invents a numeral absent from gold.
- Sentences composed: **15/111 facts (13.5%)** at last measurement
  (29/111 earlier the same day; parallel fixes suppressed bad
  sentences — coverage fell, quality rose), covering 12/68 pairs;
  skipped facts counted, not hidden.
- Zero Bengali-script leak, zero "There are 1 …" — asserted.
- Known defects, ratcheted at measured counts (test fails if they
  grow; lower the ceiling in `test_p2_gold.py` when a fix lands):
  over-pluralised participles ×4 ("There are 15 injureds.",
  "7 killeds."). Plural-subject "was" ("Exports was 66%", ×8 at
  first measurement) and singular countable ("There are 5 worker.")
  were fixed in parallel the same day; their ceilings are now 0.
- Wrong-subject headlines still present (divergence, not
  pattern-detectable): "Inflation falls 7.9%" (story: no political
  appointments), "Kilometres at 30 km" ×3 (unit as subject),
  "Share was 60.14%" (share level without its subject). (Earlier
  the same day the composer also produced "Bangladesh falls 66%",
  "Population falls 0.15%", "Women falls 2", "Preparations rise
  130", "Agreement was 20%", "India was 45%", "Tax fell 0.15%" —
  fixed/suppressed in parallel; the baseline printout is the live
  record.)

## Translation memory: SKIP (measured)

`tm_probe.py` builds a headline-skeleton TM from gold (BN headline,
numerals masked to `<NUM>`, 62 unique skeletons from 68 pairs) and
scores the BN headlines convert dropped with "no English translation"
in the Dec 19/20 pool174u logs (205 drop lines, 170 unique headlines):

| match level | coverage |
|---|---|
| exact skeleton | **0 / 205 (0%)** |
| token Jaccard ≥ 0.8 | 0 |
| token Jaccard ≥ 0.6 | 3 (1.5%) |
| token Jaccard ≥ 0.5 | 7 (3.4%) |

The fuzzy hits are same-event headlines from other papers whose
numbers differ from gold (dropped "১৩২ প্লাটুন বিজিবি" vs gold
"134 BGB platoons"; dropped ১৩৬ প্লাটুন likewise) — reusing the gold
EN headline would publish wrong figures. A skeleton TM at this gold
size rescues nothing safely. The lever is composer clause/lexicon
coverage. Revisit only when gold grows by an order of magnitude; the
test asserts exact == 0 for v1 so the decision is revisited on
evidence, not by drift.

## Adding v2

Gold is **never regenerated in place**. New editions, a changed
filter, or a smarter numeral normaliser ⇒ new version:

```
python3 extract_gold.py --version 2 \
  --dates 2026-12-17,2026-12-18,2026-12-19,2026-12-20,2026-12-21 \
  --created <today>
```

Only use editions whose text was hand-repaired/eye-read or otherwise
approved — template output in gold would bless the garble class this
exists to catch. Then point `test_p2_gold.py` at the new file,
re-measure the composer baseline, reset ratchet ceilings to the new
measured counts (record old → new here), and re-run `tm_probe.py`
before repeating the TM verdict. Keep v1 on disk; tests and reports
cite the version they measured.
