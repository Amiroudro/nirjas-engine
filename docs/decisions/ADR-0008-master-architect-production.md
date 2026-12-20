# ADR-0008 — Master Architect measured wins promoted (2026-12-20)

Decision: the shadow slice (docs/master-architect/) is promoted to
production in engine-v2/master_architect.py, live for the
2026-12-21 08:00 Asia/Dhaka edition alongside P1+P2, subject to the
Dec 17-20 replay bars in MASTER_ARCHITECT_PROOF.md. Every item has
an exact rollback flag; fallback tiers force incumbent selection +
feeder off (dedupe quarantine stays on in every tier). Gate stays
18 checks, never loosened; bn_sense hard stop unchanged; no human
rating anywhere (autonomous evaluation only).

## 1. Authority in P1 sorting — calibrated, NOT dominant
Rudro ordered authority as the primary weighting factor. That
variant was implemented and benchmarked first (blend
score'=(1-a)*score+a*authority, calibrate Dec 17-18, held-out
Dec 19-20, autonomous composite ADR-0003):
- a=0 (incumbent P1): cal 0.5275, held 0.5260, corroboration
  0.23/0.23, nodes 20/20, mean authority 0.683/0.697.
- a=0.50 dominant: cal 0.4884, held 0.4944, corroboration
  0.13/0.10 (halved), authority 0.853/0.860. a=0.65 similar.
  Dominant authority degrades composite by ~0.032 held-out: it
  demotes corroborated Bengali-source stories for single-source
  established ones. NOT shipped.
- a=0.15: cal 0.5281, held 0.5261, nodes 22/21, authority
  0.723/0.728. a=0.15+density 0.02: cal 0.5262, held 0.5289,
  nodes 22/22. Shipped: a=0.15 (strongest non-degrading),
  NIRJAS_AUTHORITY_WEIGHT, 0 = incumbent sorting exactly.
Wiring: p1_features.extract_features emits authority/tier/density;
p1_selection.select blends before duplicate_event/MMR;
p1_live records weight + mean page authority in run stats.

## 2. Dedupe + conflicting-figure quarantine
Fingerprint-first neighbours (rare/shared headline tokens), TF-IDF
cosine only for neighbours, in step7 build_page and again at
convert over page+replacement pool. Plain duplicate (cosine>=0.40,
no figure conflict): lower-ranked dropped, logged. Same-event
conflicting figures (cosine>=0.30 + same-metric headline figures
differ: killed/injured/arrested): whole group QUARANTINED —
excluded from edition and replacement pool, logged in run report
+ conversion report with both figures and sources, slot refilled
from pool. Never silent, never a published conflicting toll.
Threshold evidence Dec 17-20 published editions: Dec 17/18 zero
pairs; Dec 19 borderline police-arrest pair cosine 0.341, no
figure conflict -> advisory only (false positive avoided);
Dec 20 stipend duplicate 0.472 dropped; clash tolls 5/4/7
(0.356/0.373) quarantined as one group. Action-pair FP rate 0/3.
Rollback: NIRJAS_DEDUPE_QUARANTINE=0.

## 3. Power Word feeder into the existing word gate
step10 build_vocab: syllabus-noun candidates extracted from story
text (verbatim context sentence, >=8 words) re-rank within
difficulty tier. Gate UNCHANGED: exam_hits>0 keep, TOP_1500 kill,
TOP_3000 demote rules, family rule, reuse >=14d; non-bank
candidates (no curated meaning) can never be selected — nothing
invented. Gate-pass rate of top-200 candidates Dec 17-20:
12%/8%/14%/12.5%; syllabus nouns surfacing include constitution,
legislation, enforcement, transparency, sovereignty, remittance.
Rollback: NIRJAS_POWER_WORDS=0.

## 4. Density soft penalty
Node-relative (below own node's median, nodes with >=5 candidates),
cap 0.02 points, law/policy nodes (BD-CONST/BD-JUD/BD-GOV/
BD-ETHICS) and instrument headlines protected — the Dec 20
trafficking-law fixture (density 14.57) survives by construction
(unit-tested). Never a purge. Rollback: NIRJAS_DENSITY_PENALTY=0.
Benchmark: density alone degrades held-out (0.5212 at cap 0.03);
with authority 0.15 at cap 0.02 held-out improves to 0.5289.

## 5. SRS curve discarded, 7/30 maintained
The forgetting-curve schedule (1/3/7/16/35/75d) costs +41% review
load in simulation (564 vs 401 reviews, 100 cards/60d) with
retention benefit unproven without learner data. Decision: keep
the fixed 7/30 missed-card rule (7d, then 30d, then clears).
Revisit only with on-device learner data; no server, no sensitive
data. The shadow prototype stays in master_architect_shadow.py.

Rollback summary: NIRJAS_AUTHORITY_WEIGHT=0,
NIRJAS_DENSITY_PENALTY=0, NIRJAS_DEDUPE_QUARANTINE=0,
NIRJAS_POWER_WORDS=0, or NIRJAS_P1_SELECTION=0 (incumbent), or
revert this commit. Backup:
~/workspace/nirjas-backups/pre-master-prod-2026-12-20/.
