# Engine ↔ App Contract (versioned)

Owner: Rudro. Phase 4 (2026-11-30). The engine's output format is
the app's input; this document is the single explicit statement of
that format, and `engine-v2/contract.py` is its executable form
(`validate_contract(data, bn)`). A converted edition that breaks
the contract FAILS the publish gate (check 15 runs the validator;
the breaking field is named) — a breaking change is visible
before it ships, never silently.

## Current version

**CONTRACT_VERSION = 1** — the shape the app already reads today.
Stamped on every converted edition (`data-<date>.json`,
`"contract_version": 1`) and on the run edition file
(`edition-<date>.json`). Editions published before Phase 4 carry
no `contract_version` field; the validator flags that as a
contract problem on any re-check, which is honest — those editions
predate the versioned contract.

## Versioning rules

- **Breaking change → bump CONTRACT_VERSION.** A field removed,
  renamed or retyped; the 11 learning-module keys reordered or
  changed; the MCQ count changed from 25; the BN overlay's
  `english_fallback_allowed` changed from `false`. A bump must
  ship WITH an app update that reads the new shape, and the bump
  is recorded here with the date and the reason.
- **Additive change → no bump, but documented the same day.** A
  new OPTIONAL top-level key that old app builds ignore (they read
  only the keys they know). Additive keys are listed below the
  day they ship.
- **A shape change the engine needs but the app does not read yet
  is a PROPOSAL, not a shipped change.** Proposals live at the
  bottom of this document until Rudro approves them.

## Fields the app reads — `data-<date>.json`

Top level (all required unless marked optional):

| Field | Type | Meaning |
|---|---|---|
| `contract_version` | int | Contract version (1). Missing = pre-contract edition. |
| `edition_date` | string `YYYY-MM-DD` | The edition's date. |
| `edition_day` | string | Weekday name, e.g. `Monday`. |
| `coverage` | string | `"<prev day> 7:47 AM to <date> 7:47 AM (Asia/Dhaka)"` — the collection window. |
| `status` | string | `"published"`. |
| `counts` | object | `{stories, words, phrases, mcqs, revision_words}` — each an int that must equal the matching list's length. |
| `stories` | array (15) | One per page story, in page (score) order; the 15th is the editorial. See story fields below. |
| `words` | array (20) | Vocabulary words (Step 10 shape: `Headword / phrase`, `IPA`, `Bangla meaning`, …). |
| `revision_words` | array (5) | Revision words, same shape as `words`. |
| `phrases` | array (10) | Phrases (Step 10 shape). |
| `mcqs` | array (25) | The converted MCQs. See MCQ fields below. |
| `sources` | array | Source publications for the edition. |
| `approved_by` | string | Approval record. |
| `approval_notes` | string | Approval notes (dry-run vs live). |
| `renovation_format` | string, optional | `"learning-module-v2"` when the 11-section learning modules are attached; absent otherwise. |
| `renovation_date` | string, optional | ISO date, present exactly when `renovation_format` is. |
| `bank2026` | object, optional | Bank 2026 practice questions (additive, Phase 4 — see below). Old app builds ignore it. |

Story fields (every story carries all of these):

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Story id (`CA01`…`CA15` in the converted file). |
| `headline` | string | Headline (English for news; the editorial's headline as published). |
| `category` | string | Section, e.g. `Bangladesh`, `Editorial & Opinion`. |
| `image_url` | string | Lead image URL (og:image, URL only, never hosted) or `""` — the app shows a typographic banner for `""`. Never null, never a local path or data URI. |
| `event_date`, `article_date` | string | Dates (`YYYY-MM-DD`). |
| `summary` | string | English summary. |
| `why_it_matters` | string | Why the story matters; `""` when no distinct source-supported context sentence exists (ADR-0009, section hides). |
| `exam_facts`, `key_facts` | arrays | Verified facts. |
| `exam_relevance` | string | Exam relevance note. |
| `key_people`, `figures` | arrays | People / figures in the story. |
| `sources` | array | `[{publication, headline, …}]` — the story's sources. |
| `one_liner` | string | One-line summary. |
| `what_happened` | string | What happened, in prose. |
| `exam_qa` | array (0-2) | Distinct short Q&A per story; Remember repeats omitted (ADR-0009). Exactly 2 on rollback editions. |
| `recall_cards` | array | SRS recall cards for the story. |
| `keywords` | array | Keywords. |
| `detail` | string | Longer detail text. |
| `learning_module` | object, optional | Present exactly when `renovation_format` is `learning-module-v2`. The 11 keys below, **in this order** — reordering is a breaking change. |

Learning-module keys, in order: `hero`, `news_summary`,
`verified_facts`, `topic_gk`, `institutions`, `extra_knowledge`,
`mcq_practice`, `written_prep`, `vocabulary`, `revision`,
`deep_prep`. `mcq_practice` is exactly 4 per story, with answers
+ explanations tracing to the story's own facts.
`topic_gk` / `institutions` / `extra_knowledge` carry either a
sourced GK entry (from `rules/gk_knowledge.json`) or the exact
marker string `যাচাই করা যায়নি — ফাঁকা রাখা হয়েছে` — never a
blank and never an unverified guess.

MCQ fields (`mcqs[i]`): `no` (1–25), `section`, `question`,
`options` (exactly `A`/`B`/`C`/`D`), `correct` (one of the
options), `explanation`. The engine outputs keys in canonical
order; the converter shuffles. Letter balance 5–8 per letter and
longest-correct ≤ 10/25 are gate checks 8–9, not contract fields.

## Fields the app reads — `bn-<date>.json` (Bengali overlay)

Top level: `edition_date` (must equal the EN file's),
`status` (`"published"`), `language` (`"bn"`),
`english_fallback_allowed` (exactly `false` — English fallback is
disabled), `note`, `stories` (object keyed by story id — the same
ids as the EN file), `mcqs` (object keyed by MCQ number `"1"`–`"25"`).
Bengali prose carries Bangla digits, no ASCII digits, no `Tk`, no
English month names (gate check 12).

## Additive field shipped in Phase 4 — `bank2026`

```json
{"bank2026": {"analytical_skill": [MCQ, ...],   // max 2
              "banking_knowledge": [MCQ, ...]}} // max 2
```

Each MCQ: `id`, `stem`, `options` (`ক`/`খ`/`গ`/`ঘ`, key at `ক`),
`key`, `source_quote`, `why_wrong`, `fact_id`, `kind`
(`"bank2026"` or `"banking"`), `is_analysis`, `checked`, `label`.
`analytical_skill` questions trace to a page story in the same
edition (data sufficiency / data interpretation from the story's
own verified numbers). `banking_knowledge` questions trace to the
curated base (`rules/banking_knowledge.json`, `kb_source` naming
the entry + paper). Neither group is part of the converted 25
recall MCQs and neither is an SRS card. The content gate checks
both groups (check 16). Old app builds ignore the key entirely.

## Proposals (NOT shipped — need Rudro's decision)

1. **Merge the three GK sections.** `topic_gk` /
   `institutions` / `extra_knowledge` are placeholders in most
   stories (the GK file has few entries). Proposal: merge them
   into one `background` section. This is a BREAKING change
   (the 11 keys become 9) — it needs Rudro's decision and an app
   update, and is not shipped. Phase 4 grew the GK file instead
   (1 → 5 entries) and left the merge as a proposal.
2. **Per-reader learning feed.** For the learning loop to learn
   from readers (which stories are finished, which words are
   bookmarked, which MCQs are missed), the app would report
   aggregate counts per edition/story/question id. No per-user
   identity, no free text. Until that feed exists, the loop learns
   only from corrections, the PYQ calibration and gate failures.
   See `learning_loop.py` PROPOSAL.
3. **Bank 2026 questions in the app UI.** The `bank2026` key
   ships in the converted file, but the app needs a surface for
   it (a Bank 2026 practice tab/section) before readers see it.
   Until then the questions exist in the edition file and the
   gate, not on screen.

## History

- **2026-11-30 (Phase 4):** contract versioned at 1; `contract_version`
  stamped on convert; `contract.py` validator added and wired into
  gate check 15; additive `bank2026` key shipped; GK merge + app
  learning feed + Bank 2026 UI recorded as proposals.
