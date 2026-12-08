# Methodology

This is a readable summary. The binding versions are the frozen pre-registration (`notes/m3_preregistration.md`)
and Amendment 01 (`notes/m3_amendment_01.md`). Where this summary and those files differ, those files win.

## 1. Question

Is the per-polygon `confidence` of fAIr's `dinov3s-buildings` model calibrated; does a calibration learned in one
region transfer to another; how much local data does recalibration need; and can confidence order a review queue?

## 2. Regions

- **Khartoum (K)** and **Paris (P)**: SpaceNet 2, 60 and 100 chips (seed 42), 1 km grid cells.
- **HOT clean five (H)**: five projects from the model's own test split (Tajikistan, Peru, Eswatini, Japan,
  Philippines), 4×4-tile blocks, 33 blocks.
- **Mozambique (M)**: one HOT test project close to training data; sensitivity only, never pooled with H.

Paris is the only confirmatory destination. HOT is exploratory; Mozambique is a sensitivity check.

## 3. Outcome

A predicted polygon is **correct** (y = 1) if Hungarian one-to-one matching pairs it with a reference building at
IoU ≥ 0.5. IoU 0.3 and 0.75 are sensitivity analyses only.

## 4. Spatial separation

Calibration data and evaluation data never touch: a calibration cell must be at Chebyshev distance ≥ 2 from every
evaluation cell.

- **K and P (Amendment 01):** three contiguous strips with balanced polygon counts. West→east primary; south→north
  robustness, never pooled. Local baselines are cross-fitted over strips.
- **H and M (pre-registered):** five random block partitions; partition 0 is the analysis set, partitions 1–4 only
  few-shot sensitivity.
- A counts-only separation check must pass before any outcome is computed (all 22 partitions pass).

## 5. Calibrators

Raw; Platt (logistic regression on logit confidence, C = 10⁶); isotonic; temperature (no bias term; descriptive
only); an 11-feature logistic regression; and a local intercept update on top of a source model. Transfer fits
use only source-region labels.

## 6. Metrics and uncertainty

- **Calibration:** ECE, 10 equal-width bins (primary); ECE, 10 equal-mass bins; Brier score and reliability term.
- **Ranking:** AUROC (correct vs incorrect).
- **CIs:** paired cluster bootstrap over spatial units, 2,000 resamples, seed 0; stratified by project for HOT.
  CIs treat fitted calibrators as fixed.
- **Few-shot:** nested design (orientation → strip → 40 draws). Reported per strip: median and 2.5–97.5 % of draws,
  plus an evaluation-cell bootstrap for the median. No CI is computed from three strips.

## 7. Experiments

| | Experiment | Key output |
|---|---|---|
| E1 | Within-region local baseline (cross-fitted / partition 0) | Local Platt ECE |
| E2 | Transfer in six directions (+ Mozambique sensitivity) | ECE, AUROC per method |
| E3 | Few-shot, n ∈ {25, 50, 100, 200} | Per-strip median and 97.5th percentile ECE |
| E4 | Simulated review order | Errors found at 5/10/25/50 % of the queue |
| E5 | Error categories + human audit | Category shares, S2 AUROC, S3 κ |

## 8. Criteria

Confirmatory (Paris, K→P): P1 transfer improves calibration; P2 transfer is sufficient; P3 few-shot efficiency
(worst-strip rule); P4 feature model ranks better; P5 review order beats random. Exploratory: S1–S4.
Exact thresholds: `paper/GeoTrust_research_paper.md` §4 and the pre-registration §7.

## 9. Human audit

120 crops (40 per action category × 40 per dataset), imagery and predicted outline only. Single-rater fallback
declared before labelling (Amendment 01 §7a). Labels hashed and stored read-only before the answer key was read.
S3: κ(geometric category → action, human) ≥ 0.6 with lower CI ≥ 0.4, "can't tell" excluded; worst-case sensitivity
counts "can't tell" as disagreement. No inter-rater κ can exist with one rater.

## 10. Labels used in every document

- **Confirmatory:** P1–P5, fixed before data were seen.
- **Exploratory:** S1–S4 and analyses pre-declared as exploratory (e.g. HOT leave-one-project-out).
- **Sensitivity:** pre-registered robustness checks (IoU 0.3/0.75, south→north, equal-mass ECE, Mozambique,
  HOT partitions 1–4).
- **Post hoc:** added after results were seen (HOT per-project transfer breakdown, HOT label-offset diagnostic,
  audit disagreement breakdown). These cannot support confirmatory claims.
