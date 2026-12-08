# Milestone 3: Does confidence calibration transfer across regions?

**Status (2026-12-08): Milestone 3 is complete.** All pre-registered analyses are done, including the single-rater human audit (S3), which Halidh labelled on 2026-12-08.

- **Model:** HOT fAIr `dinov3s-buildings`, ONNX on CPU, with the catalogue default parameters. Independent of fAIr, with no upstream changes. Model SHA-256 re-verified: `9a28e284…9e043`.
- **Pre-registration:** `notes/m3_preregistration.md`, SHA-256 `2bfc1e99c…0432f0e4`. Re-verified, unchanged.
- **Amendment 01:** `notes/m3_amendment_01.md`, SHA-256 `606dc2e52985f110dfa6e4b827fd0f68e137bb36c298acc14e1183b3f031668f`. Re-verified, unchanged, read-only. It was frozen before any outcome analysis.
- **Milestone 2:** files untouched (their modification times predate Milestone 3). The Khartoum regression check reproduced Milestone 2 exactly (`outputs/m3/khartoum/regression_check.txt`).

> **How to read this report.**
> - **Paris (P)** is the only **confirmatory** region. Criteria P1–P5 were fixed in advance.
> - **HOT (H)** results are **exploratory**: OSM labels are less reliable, and §4.6 shows a label offset in one project.
> - **Mozambique (M)** is a **sensitivity check only**.
> - A prediction counts as "correct" when it matches a reference building at IoU ≥ 0.5.
> - **ECE** (10 equal-width bins) measures how far stated confidence is from the observed accuracy. Lower is better.
> - **AUROC** measures **ranking**: does lower confidence point at wrong polygons? Higher is better.
> - Calibration and ranking are different properties and are reported separately.
> - Review curves are simulations on existing labels. **Nothing here measures or claims a reduction in real humanitarian mapping workload.**
> - **High-confidence predictions must still be reviewed**; nothing here supports accepting them automatically.

---

## 0. Criteria at a glance

| Criterion | Type | Result |
|---|---|---|
| P1: transfer K→P improves calibration | Confirmatory | **Pass** |
| P2: transfer K→P is sufficient | Confirmatory | **Fail**. Local recalibration data is needed. |
| P3: few-shot efficiency (worst-strip rule) | Confirmatory | **Fail** ("none" up to n = 200) |
| P4: feature model ranks better than raw | Confirmatory | **No evidence of improvement**. It ranked significantly *worse*. |
| P5: lowest-confidence-first beats random | Confirmatory | **Pass** (simulated error discovery only) |
| S1: other transfers and HOT | Exploratory, descriptive | See §4.1–4.2. Strongly direction- and project-dependent. |
| S2: fragment-or-merge vs background separation | Exploratory | **Pass**. All CI lower bounds > 0.5; weak on HOT. |
| S3: categories reliable enough to stand for mapper actions | Exploratory, single rater | **Fail**. κ 0.44 [0.32, 0.56] is below 0.6. Threshold stability was met (13.0 % < 15 %). |
| S4: Mozambique vs HOT | Exploratory | **Flagged**. Mozambique weakens the HOT transfer conclusion. |

## 1. Data

| Region | Source | Units | Predicted polygons (usable / excluded) | Base rate correct |
|---|---|---|---|---|
| Khartoum (K) | SpaceNet AOI_5, 60 chips, seed 42 | 42 cells of 1 km | 3,307 / 26 | 0.222 |
| Paris (P) | SpaceNet AOI_3, 100 chips, seed 42; 1,566 references | 48 cells of 1 km | 2,187 / 6 | 0.249 |
| HOT clean five (H) | fAIr HOT test split: Tajikistan, Peru, Eswatini, Japan, Philippines; 3,010 references | 33 blocks of 4×4 tiles | 2,805 / 10 | 0.240 |
| Mozambique (M) | HOT project 18515; 835 references | 8 blocks | 958 / 8 | 0.525 |

- **Licences** were checked before download (`notes/licences_and_independence.md`).
- **HOT tiles** match the Hugging Face test split exactly. No sampled tile was missing (`data/hot/blocks/prepare_report.json`).
- **Philippines** has only one eligible block, so H has 33 blocks, not 40.
- **Mozambique** sits about 4–8 km from a project used in training. Its high accuracy is consistent with that.

**Detection accuracy** (descriptive; not a Milestone 3 criterion):

| Region | F1 @ IoU 0.3 | F1 @ IoU 0.5 | F1 @ IoU 0.75 | Pixel IoU |
|---|---|---|---|---|
| Khartoum | (M2) | 0.281 | (M2) | 0.594 |
| Paris | 0.559 | 0.289 (P 0.248, R 0.347) | 0.015 | 0.487 |
| HOT clean five | (in `outputs/m3/hot/metrics.json`) | 0.231 | (in `outputs/m3/hot/metrics.json`) | 0.396 |
| Mozambique | (in `outputs/m3/mozambique/metrics.json`) | 0.562 | (in `outputs/m3/mozambique/metrics.json`) | 0.741 |

## 2. Spatial design (Amendment 01)

**Khartoum and Paris** use 3 balanced strips.
- West→east is primary. South→north is a robustness check that is never pooled with it.
- A calibration cell must be at least 2 cells (Chebyshev distance) from every evaluation cell.

**HOT and Mozambique** use the pre-registered random-block partitions.
- Partition 0 is the analysis set.
- Partitions 1–4 are used only as few-shot sensitivity checks and are never pooled.
- The bootstrap resamples blocks within each project.

**Separation check** (`outputs/m3/experiments/separation_check.md`, counts only): **all 22 partitions pass.**
- An independent brute-force distance check agrees.
- In each orientation the Khartoum and Paris evaluation strips are disjoint and cover every cell exactly once.
- Every pool holds at least 435 polygons.

## 3. Confirmatory results: Paris, primary pair Khartoum → Paris

| Criterion | Test | Result | Verdict |
|---|---|---|---|
| **P1** | ECE(Platt K→P) < ECE(raw), CI of the difference excluding 0 | 0.074 vs 0.472. Difference −0.398 [−0.447, −0.347] | **Pass** |
| **P2** | ECE(Platt K→P) ≤ 0.05 **and** gap to full local ≤ 0.03 | ECE 0.074 [0.050, 0.099]. Full local (cross-fitted) 0.031. Gap 0.043 | **Fail** |
| **P3** | Smallest n where every west→east strip has seed-median ECE ≤ 0.05 and 97.5th percentile ≤ 0.08 | No n ≤ 200 qualifies. At n = 100 every strip median is ≤ 0.05 (0.045, 0.041, 0.041), but the 97.5th percentiles are 0.112, 0.102 and 0.105. At n = 200 only strip EW0 passes. | **Fail** ("none") |
| **P4** | AUROC(features K→P) − AUROC(raw), CI > 0 | −0.023 [−0.036, −0.006] | **No evidence of improvement**. Significantly worse. |
| **P5** | Lowest-raw-first errors found at 10 % and 25 % > random 97.5th percentile | 10 %: 218 vs 176 (random mean 164). 25 %: 535 vs 430 (random mean 411). | **Pass** (simulation only) |

**Secondary calibration metrics, K→P** (raw / Platt / isotonic / features):

| Metric | Raw | Platt | Isotonic | Features |
|---|---|---|---|---|
| Equal-mass ECE | 0.472 | 0.082 | 0.074 | 0.068 |
| Brier score | 0.382 | 0.164 | 0.165 | 0.166 |
| Brier reliability term | 0.225 | 0.009 | 0.009 | 0.006 |

These agree with the primary ECE.

**Context for each verdict.**

- **P1 vs P2.** Khartoum's calibration map removes most of the gross over-confidence on Paris. Raw scores say about 0.75 when about 25 % are correct. A clear residual remains, however.
  - Per west→east strip, Platt K→P ECE is 0.056, 0.096 and 0.075.
  - Paris is *more* accurate than the transferred map predicts in the 0.3–0.5 range (`outputs/m3/figures/reliability_transfer.png`).
- **P3.** A local intercept update fixes the *typical* draw by n = 100. But some 100–200-polygon cell-clustered samples still calibrate poorly, because they come from atypical parts of the city.
  - South→north robustness also gives "none". Its n = 200 97.5th percentiles are 0.100, 0.092 and 0.087.
  - In the smallest Paris pool, n = 200 draws overlap (mean Jaccard 0.34). The seed range therefore understates how much a truly new sample could vary.
- **Platt and ranking.** Platt is monotone. Kendall τ between raw and Platt = 1.000, and the review orders are identical in every direction. **Platt does not improve prioritisation.**
- **P5 caveat.** The Paris error rate is 75 %, so random review already finds an error 3 times out of 4. The useful signal is at the low-confidence end: the first 10 % of the raw order finds 218 of an oracle maximum of 219. By 50 % of the queue the gap to the oracle is large (979 vs 1,094).
- **E1 within Paris.** Cross-fitted full-local Platt ECE per strip is 0.033, 0.050 and 0.061. Calibration varies within the city too.

### 3.1 Sensitivity to the IoU threshold (pre-registered sensitivity; not part of any verdict)

`outputs/m3/experiments/supplementary.json` → `iou_sensitivity`. The event and the calibrators are redefined at each threshold, and calibrators are refitted on source labels only.

- **IoU 0.3:**
  - About 48 % of Paris polygons count as correct.
  - K→P Platt only reduces ECE from 0.241 to 0.202. The difference CI is [−0.101, +0.019], which **includes 0**.
  - Full local Platt reaches 0.041.
  - So **P1's conclusion depends on the IoU threshold**. At a looser match definition, Khartoum's map does not reliably help Paris.
- **IoU 0.75:**
  - Only 1.3 % of Paris polygons are correct, so every calibrator gives near-zero ECE. This threshold is uninformative for calibration.
- **Ranking:** the AUROC of raw confidence on Paris is 0.835 at IoU 0.3, 0.771 at 0.5 and 0.787 at 0.75.

## 4. Exploratory results

### 4.1 Transfer in all directions (E2; S1)

ECE; the bracket is the 95 % cluster-bootstrap CI.

| Direction | Raw | Platt | Isotonic | Features | Full local Platt (dest.) | AUROC features − raw |
|---|---|---|---|---|---|---|
| K→P *(confirmatory)* | 0.472 | 0.074 | 0.075 | 0.067 | 0.031 | −0.023 [−0.036, −0.006] |
| P→K | 0.527 | 0.094 [0.054, 0.133] | 0.085 | 0.069 | 0.040 | −0.014 [−0.022, −0.005] |
| K→H | 0.531 | 0.034 [0.018, 0.100] | 0.042 | 0.059 | 0.041 | −0.087 [−0.126, −0.059] |
| P→H | 0.531 | 0.148 [0.082, 0.217] | 0.135 | 0.093 | 0.041 | +0.010 [−0.020, 0.034] |
| H→K | 0.527 | 0.037 [0.013, 0.085] | 0.042 | 0.087 | 0.040 | −0.046 [−0.063, −0.029] |
| H→P | 0.472 | 0.104 [0.078, 0.129] | 0.109 | 0.094 | 0.031 | −0.023 [−0.044, −0.001] |

- **Raw confidence is badly over-confident everywhere** (ECE 0.47–0.53), as in Milestone 2.
- **Transfer is asymmetric.** K↔H looks good when pooled, but see §4.5. Transfers into and out of Paris are worse (0.07–0.15).
- **The feature model never ranks reliably better than raw confidence.** In 5 of 6 directions it is significantly worse; in P→H the CI includes 0. It sometimes calibrates better.
- **Temperature scaling stays poor** (0.24–0.31): it has no bias term.

### 4.2 Few-shot (E3)

Tables: `fewshot_summary.csv`, `fewshot_geographic_range.csv`, `fewshot_draw_overlap.csv`. Figure: `figures/fewshot_ece.png`.

- **P→K:** Khartoum strip EW1 stays at about 0.15 ECE for every n and every method. Even its own full local Platt gives 0.144. That strip is a geographic outlier, not a sampling problem.
- **K→H and P→H (unexpected):** the seed-median ECE is 0.17–0.24 at every n, far worse than the full source Platt (0.034).
  - Cell-clustered draws take whole blocks of about 54 polygons, so a draw of 25–200 polygons covers only 1.1–2.4 of the 5 projects.
  - At n = 50, 22.5 % of draws were single-class.
  - **A small local sample from one or two projects cannot recalibrate a five-project mix.** Given §4.5, the mix itself is the problem.
- **Partition sensitivity (HOT):** full local Platt on partitions 1–4 ranges 0.026–0.138, so results depend strongly on which blocks are evaluated.

**How uncertainty is shown (Amendment 01 §4).**
- The seed band is calibration-sample variability.
- `ece_median_evalboot_ci` is evaluation-cell uncertainty for the seed median. It sits slightly above the point estimate, because ECE is biased upward on resampled data.
- Strip-to-strip variability is shown unit by unit, with no CI computed from 3 strips.

### 4.3 Review prioritisation (E4)

`review.json`, `figures/review_curves.png`.

- **Lowest-confidence-first beats the random 97.5th percentile** at 5, 10, 25 and 50 % in every direction, including Mozambique.
- **Raw and Platt orders are identical** (τ = 1).
- **Feature model vs raw:**
  - Worse in K→H (−47 errors at 50 %, CI [−56, −38]), H→K and H→P.
  - Slightly better only in P→H at 50 % (+13, CI [1, 33]).

### 4.4 Error categories (E5; S2, S3 stability part)

| Region | Correct | Fragment | Merge | Background | Ambiguous | Max share changing under threshold variants |
|---|---|---|---|---|---|---|
| K | 22.2 % | 51.6 % | 1.8 % | 17.5 % | 6.9 % | 6.4 % |
| P | 24.9 % | 22.1 % | 4.9 % | 29.6 % | 18.5 % | 13.0 % |
| H | 24.0 % | 32.3 % | 5.3 % | 25.0 % | 13.5 % | 10.8 % |
| M | 52.5 % | 26.7 % | 1.8 % | 15.7 % | 3.3 % | 2.6 % |

- **Threshold stability** is below 15 % everywhere.
- **S2:** raw confidence separates fragment-or-merge from background. AUROC is 0.745 [0.688, 0.801] on Paris, 0.759 [0.723, 0.787] on Khartoum and 0.629 [0.605, 0.647] on HOT. **All lower bounds are above 0.5, so S2 passes.**
- **Caveat for HOT:** on HOT, a label offset (§4.6) turns many real buildings into "fragment" or "background" errors, so the categories there partly reflect label misregistration.

### 4.5 HOT per project and leave-one-project-out (Amendment 01 §5, exploratory)

`supplementary.json` → `hot_per_project_transfer` and `hot_leave_one_project_out`.

**The good pooled K→H ECE (0.034) hides large miscalibration inside every project.**

| HOT project (partition-0 eval) | n | Base rate | ECE raw | ECE Platt K→H | ECE Platt P→H |
|---|---|---|---|---|---|
| Tajikistan | 187 | 0.631 | 0.157 | 0.346 | 0.247 |
| Japan | 137 | 0.307 | 0.514 | 0.099 | 0.212 |
| Eswatini | 93 | 0.194 | 0.634 | 0.171 | 0.299 |
| Philippines | 367 (1 block) | 0.613 | 0.250 | 0.194 | 0.079 |
| Peru | 773 | **0.018** | 0.745 | 0.207 | 0.303 |

- Accuracy ranges from 1.8 % (Peru) to 63 % (Tajikistan). The pooled calibration looks good only because over- and under-confident projects cancel out.
- **Leave-one-project-out** (fit on the other four HOT projects): Platt ECE on the held-out project is 0.057 for Japan, 0.149 for Eswatini, 0.325 for Philippines, 0.350 for Peru and 0.415 for Tajikistan.
- **Conclusion:** a calibration map does not transfer reliably between HOT projects. Pooled HOT numbers should not be read as "HOT is well calibrated".

### 4.6 HOT label–imagery offset (diagnostic, found during verification)

`scripts/m3_supplementary.py labelshift` → `outputs/m3/experiments/hot_label_shift_diagnostic.csv`, `figures/hot_peru_label_check.png`.

Peru's 1.8 % accuracy prompted a check. For each block I shifted the rasterised OSM references by up to ±40 px and measured pixel overlap with the predictions.

- **Peru:**
  - Every block's best shift is at the edge of the search window. That means an offset of **at least about 12 m**.
  - Overlap rises from a median of 0.24 to 0.37.
  - The overlay shows OSM outlines systematically displaced from the buildings.
- **Eswatini:** about 4 m in 4 of 8 blocks. Median overlap rises from 0.42 to 0.61.
- **Other projects and Mozambique:** no offset.

**Interpretation (hypothesis, not proven):** Peru's OSM labels, and partly Eswatini's, are misregistered with this imagery. Peru's low "accuracy" is then mostly a **label artefact, not a model failure**.

This was **not** corrected in any analysis, because that would be an unregistered change. It strengthens the decision to treat HOT as exploratory, and it explains much of §4.5.

### 4.7 Mozambique sensitivity (S4)

- Raw confidence is less over-confident in Mozambique (base rate 0.50, raw ECE 0.34).
- **Flag:** K→H looks well calibrated pooled (0.034), but K→M is 0.087 and H→M is 0.150. The HOT transfer conclusion is weakened, consistent with §4.5.
- Temperature scaling looks excellent on M (0.006) only because its single parameter happens to suit a base rate near 0.5. This is not evidence for temperature scaling.

## 5. Human audit (single-rater fallback): completed

**Protocol (Amendment 01 §7a).** Halidh declared the single-rater fallback on 2026-12-08 at 10:04 UTC (`outputs/m3/audit/raters.txt`).
- **There is no second rater, so no inter-rater κ will be reported.**
- S3 uses κ(geometric category → action, Halidh's label), with "can't tell" excluded and a worst-case sensitivity check.
- S3 would be "not assessable" if more than 20 % of crops were "can't tell". The actual figure is 11.7 %, so S3 is assessable.

**Sample:** 120 crops: 40 per action category, 40 per dataset (Khartoum, Paris, HOT), with HOT spread over its 5 projects.

**Labelling page:** `outputs/m3/audit/LABEL_HERE.html`.
- One crop at a time, keys 1–4, progress saved automatically.
- It is built only from the crop images and cannot reveal the answer key.
- It was tested in a browser, and the test answers were deleted afterwards.

**Afterwards:** `scripts/m3_audit_finish.py` will:
1. Validate the file.
2. Store a read-only copy of the original labels and record its SHA-256 **before** opening the key.
3. Compute κ with a stratified bootstrap CI.
4. Replace the block below.

It was tested only on synthetic data in a temporary folder (`tests/test_audit_finish.py`).

**Key-blindness record.** `audit_key.csv` was written by the sheet generator and has not been opened. The one exception: its header line (column names only, no rows) was printed once to check the finish script's column names. No crop's category has been seen. The generator printed only the planned 40/40/40 composition table.

<!-- AUDIT_RESULTS_START -->
**Status: completed (single rater).** Labels file SHA-256 `16c47daa57d260b3b880238843ee8e8a865a3e78938e37708e9be12d683dc0bb` was recorded in `outputs/m3/audit/label_hashes.txt`
before the answer key was opened. The original file is kept read-only as `labels_R1_original.csv`.

- Design: single-rater fallback (declared by Halidh 2026-12-08 10:04 UTC). **No inter-rater κ exists.**
- "Can't tell": 14 of 120 (11.7%). κ uses the other 106.
- **Primary S3 κ (geometric category → action vs Halidh): 0.4445**, 95 % CI [0.3201, 0.56]. Raw agreement 63.2%.
- Sensitivity ("can't tell" counted as disagreement): κ 0.374, CI [0.2674, 0.4777].
- Threshold stability: max 13.0% of polygons change category (< 15 %: True).
- **S3 verdict: FAIL (single rater).**
- Datasets flagged for > 30 % "can't tell": none.

| Dataset | Crops | Can't tell | κ (descriptive) | Agreement |
|---|---|---|---|---|
| HOT clean five | 40 | 11 | 0.4831 | 0.6552 |
| Khartoum | 40 | 3 | 0.5478 | 0.7027 |
| Paris | 40 | 0 | 0.3233 | 0.55 |

Confusion matrix (rows = geometric category mapped to an action; columns = Halidh's label):

| | R1:accept | R1:edit | R1:delete | R1:cant_tell |
|---|---|---|---|---|
| geometry:accept | 34 | 3 | 0 | 3 |
| geometry:edit | 14 | 18 | 3 | 5 |
| geometry:delete | 3 | 16 | 15 | 6 |

κ here is design-balanced (40 crops per category and per dataset), not weighted to how common each category
is. With a single rater, disagreement can come from the geometric rule, from OSM/SpaceNet label errors, or from
the rater; these cannot be separated.
<!-- AUDIT_RESULTS_END -->

### 5.1 What the audit shows

The disagreement patterns below are exploratory and post hoc (`scripts/m3_audit_breakdown.py` → `outputs/m3/audit/audit_breakdown.md`).

- **"Correct" holds up well.** Of 37 crops the geometry called correct and Halidh could judge, 34 were labelled *accept* (92 %).
- **"Background" is the weakest category.** Of 34 judgeable crops the geometry called background (false alarm), Halidh labelled only 15 *delete*. Another 16 were labelled *edit*: Halidh saw a real building that the outline covered badly.
  - This is most marked in Paris (8 of 13).
  - The likely cause is that the < 20 %-overlap rule also catches badly drawn predictions on real buildings, and buildings missing from the reference labels.
  - This is a hypothesis; with one rater it cannot be separated from rater error.
- **"Fragment" is often acceptable to a human.** Of 35 judgeable crops the geometry called fragment or merge, 14 were labelled *accept*. These were 10 of the 30 judgeable fragments and 4 of the 5 judgeable merges. The IoU < 0.5 rule is stricter than a mapper's sense of "good enough".
- **HOT Peru:** Halidh marked all 8 Peru crops "can't tell". These account for most of HOT's 11 "can't tell". Peru is also the project with the large label offset (§4.6). The audit therefore does not test the offset hypothesis; it shows Peru's imagery is also hard for a human to judge at this crop size.
- **Bottom line for S3:** the three geometric categories are **not reliable enough to stand in for mapper actions** on their own (κ 0.44, single rater). "Correct" is trustworthy; "background" should not be read as "delete" without a human look.

## 6. Verification and reproducibility

- **Hashes:** the pre-registration, Amendment 01 and model hashes all match their recorded values.
- **Unit tests:** 14/14 pass. They cover matching rules, the vectorised ECE, the stratified bootstrap, and the audit-finish script on synthetic data.
- **Re-run:** all five analysis stages (check, transfer, few-shot, review, categories) were run a second time from the current code. **All 13 result files came out byte-for-byte identical** (`transfer.json`, `fewshot_records.csv`, `review.json`, `categories.json`, the separation check and the others). The results are deterministic and reproducible.
- **Consistency:** the IoU 0.5 rows of the supplementary analysis reproduce the main transfer results exactly.
- **Inference:** Paris inference was re-run end to end. `per_prediction.csv`, `units.csv`, `metrics.json`, all 100 prediction GeoJSONs and all 100 probability maps were byte-identical. Only the timings differed, and the original timing log was kept. Khartoum reproduces Milestone 2 exactly.
- **One command:** `bash scripts/reproduce_m3.sh verify` re-checks the frozen hashes, runs the tests, re-runs every analysis and re-analyses the preserved audit labels and checks all 30 result files against `outputs/m3/MANIFEST.sha256`. `full` mode also rebuilds data and inference. See `REPRODUCE.md`.

## 7. Limitations and honest notes

- **Single rater.** Disagreement between the geometric rule and Halidh cannot be split between rule error, reference-label error and rater error.
- **Blindness record (Amendment 01 §6).** Paris accuracy metrics were computed during the approved evaluation step. They were not displayed or used before the amendment was frozen. Three chip-level TP counts were seen while drafting the amendment.
- **Design change.** The pre-registered random-cell partition failed (Paris had 0 calibration polygons). It was replaced by an approved amendment before any outcomes were computed. The separation rule was not weakened.
- **Bootstrap scope.** CIs treat fitted calibrators as fixed. They cover evaluation-cell uncertainty, not calibrator-fit uncertainty.
- **Cross-fitted pooling.** For Khartoum, pooling three strip calibrators lowers the pooled AUROC (0.726 vs raw 0.758), because each strip gets its own monotone map. E1 AUROC is therefore not a ranking result.
- **Few geographic replicates.** There are 3 strips per orientation and 5 HOT projects. Between-area variability is large and poorly estimated.
- **Generalisation.** One model, 4 regions, 100 Paris chips. The results don't generalise to other models or to fAIr's production thresholds.
- **IoU dependence.** P1 is not robust to IoU 0.3 (§3.1).
- **HOT labels.** HOT labels include misregistered projects (§4.6).
- **Engineering notes.**
  - A pandas warning about shuffling cell IDs was investigated: 0 corrupted shuffles in 2,000 tests per region. The code now uses a plain array, tested to give the identical order.
  - The audit's old grid-style sheets were moved to `outputs/m3/audit/unused_grid_sheets/`.
  - `scripts/m3_audit_sheet.py` must not be re-run, because it would regenerate the crops.

## 8. Decisions that need Halidh's judgement

1. **Done:** the 120 audit crops were labelled by Halidh (single rater) on 2026-12-08.
2. **Optional:** whether to add a dated Amendment 02 for a *pre-declared* HOT sensitivity analysis (for example, excluding Peru, or correcting its offset).
   - Without it, Peru stays in, as registered.
   - Any such analysis would be clearly labelled post hoc, because the offset was found after results were seen.

## 9. Files created or modified in Milestone 3

**Created**
- **Notes:**
  - `notes/milestone3_plan.md`
  - `notes/m3_preregistration.md` + `.sha256`
  - `notes/m3_amendment_01.md` + `.sha256`
- **Code:**
  - `src/hcal/*`
  - `tests/test_matching_rules.py`
  - `tests/test_audit_finish.py`
- **Scripts:**
  - `scripts/m3_download_spacenet.py`
  - `scripts/m3_download_hot.py`
  - `scripts/m3_prepare_hot.py`
  - `scripts/m3_run_region.py`
  - `scripts/m3_partition_options.py`
  - `scripts/m3_experiments.py`
  - `scripts/m3_supplementary.py`
  - `scripts/m3_audit_sheet.py`
  - `scripts/m3_audit_labeler.py`
  - `scripts/m3_audit_finish.py`
  - `scripts/m3_audit_breakdown.py`
  - `scripts/reproduce_m3.sh`
- **Data:**
  - `data/paris/`
  - `data/hot/`
- **Outputs:**
  - `outputs/m3/{khartoum,paris,hot,mozambique}/`
  - `outputs/m3/experiments/` (separation check, transfer, few-shot, review, categories, supplementary, HOT shift diagnostic, partition options, pre-amendment script copy)
  - `outputs/m3/figures/`
  - `outputs/m3/audit/` (`LABEL_HERE.html`, `README_AUDIT.txt`, crops, key, raters, hashes, `labels_R1_original.csv` (read-only), `audit_results.json/.md`, `audit_breakdown.md`)
  - `outputs/m3/logs/`
- `REPORT_milestone3.md`
- **Release:**
  - `README.md`
  - `REPRODUCE.md`
  - `.gitignore`
  - `outputs/m3/MANIFEST.sha256`

**Modified:** none of the Milestone 2 files. The frozen pre-registration and Amendment 01 are unchanged.
