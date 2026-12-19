# Word difficulty-label correction — 2026-12-10

## What was wrong

The rebuilt Dec 10 word list (12 words, staged in `runs/2026-12-10/`, NOT live)
labelled six words **Basic** that the rebuild had graded that way in
`rules/vocab_bank.json`. Five of those labels lied against Rudro's own
standard:

- `dispute`, `integrity`, `alliance`, `negotiate` are Rudro's four KEEP
  words from his 2026-12-10 gate (scores 5/4/4/4, exam likelihood 4–5,
  not in TOP_1500/TOP_3000). The live Edition 34 list graded all four
  **Intermediate**; the rebuild downgraded them to Basic.
- `seize` is kept in its specific legal sense ("take possession by legal
  authority; confiscate"), zipf 3.8, not in TOP_1500/TOP_3000 — a
  Basic label puts a legal-term sense next to school words.

## What changed (2026-12-10 ~14:00 Dhaka)

Basic → **Intermediate** for those five words, in four files:

1. `rules/vocab_bank.json` (the live bank `step10_vocab.py` reads;
   its picker copies `diff` straight into `"Difficulty"` —
   `step10_vocab.py:889` — so the next run emits the corrected labels)
2. `runs/2026-12-10/vocab-2026-12-10.json`
3. `runs/2026-12-10/edition-2026-12-10.json`
4. `runs/2026-12-10/app-format/data-2026-12-10.json`

(BN file `bn-2026-12-10.json` carries no Difficulty — nothing to fix
there. The live `editions/data-2026-12-10.json` still holds the old
20-word list and was NOT touched.)

Result: the staged 12-word list is now 4 Advanced (liability,
relinquish, apathy, bemoan), 7 Intermediate (initiate, resolute +
the five above), 1 Basic (inactive). Bank totals move Basic 212 → 207,
Intermediate 49 → 54, Advanced 59 unchanged.

Backups: `*.bak-2026-12-10-diff-fix` next to each edited file.

## Deliberately left alone

- `inactive` stays **Basic**: it is transparently in- + active, a common
  word. Note the tension — under Rudro's family rule (a form of an
  easier word dies) it is a candidate for KILL, but his gate kept it
  (family_root null). That is his call, same class as the doctor/ally
  question already put to him on 2026-12-10 12:02 Dhaka.
- `rules/word-gate-2026-12-10.json` is left as the calibration snapshot:
  the picker uses it only for KEEP/DEMOTE/KILL outcomes
  (`step10_vocab.py:80,104`), never for `diff`, so the stale `diff`
  values there cannot re-break a run.
- The 5 revision words in the staged list (continue, present, effort,
  change, action) are still the old easy ones — all five are KILL by
  the gate. Revision words revisit earlier editions by design, so
  replacing them is a separate decision for Rudro, not a label fix.

## Verification

All four edited files re-parsed as JSON; field-level diff against the
backups shows exactly the five Difficulty strings changed and nothing
else. The gate's check 10 still fails the same way (12 words vs 20) —
unchanged by this fix — so the list still needs Rudro's check-10
decision before anything syncs.
