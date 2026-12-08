# Milestone 3 — Pre-registration (frozen before any Paris or HOT inference)

- **Project:** Humanitarian AI Mapping — calibration and review prioritisation of fAIr building-polygon confidence
- **Author:** Halidh, with Claude as the executing assistant
- **Frozen:** 2026-12-08, before any Paris or HOT data is downloaded or any new inference is run
- **Plan this implements:** `notes/milestone3_plan.md`, as approved by Halidh on 2026-12-08 with the clarifications in §7
- **Integrity:** this file's SHA-256 is posted in the project thread at freeze time. Any later change appears in the "Amendments" section at the end, with a date and reason. The frozen text above that section is never edited.

---

## 1. Data and regions (fixed)

| Code | Region | Data | Sample rule |
|---|---|---|---|
| K | Khartoum | SpaceNet 2 AOI_5, 60 chips (seed 42), from Milestone 2 | Unchanged |
| P | Paris | SpaceNet 2 AOI_3 PS-RGB + geojson_buildings, train folder | 100 chips, `random.Random(42).sample` of the sorted image IDs |
| H | HOT clean five | `hotosm/vhr-building-segmentation` `raw/project_<id>/data.tar.gz` for test projects 10655 (Tajikistan), 29145 (Peru), 17127 (Eswatini), 14859 (Japan), 18622 (Philippines) | Block rule below |
| M | Mozambique (sensitivity only) | Test project 18515 | Same block rule; **never pooled with H** |

**HOT block rule:**
- Tiles are grouped into aligned 4×4 blocks with key (x // 4, y // 4) at zoom 19.
- Only blocks with all 16 tiles present and at least one OSM building are eligible.
- Shuffle the eligible blocks with `random.Random(42)`. Greedily accept a block if its Chebyshev distance in the block grid to every already-accepted block of the same project is ≥ 2, until 8 blocks are accepted or none remain.
- Each block is mosaicked to 1024×1024 px for inference.
- References come from the project's `osm-result.geojson`, clipped to the block footprint.
- Every sampled tile ID must exist in the HF **test** split. Any tile that does not is dropped and reported.

## 2. Fixed pipeline

- **Model:** `models/dinov3s_buildings.onnx` (SHA-256 `9a28e28403accc06c70a3104aedb31eca50401ed23c8ba4314b26357c25e9043`), onnxruntime CPU, the upstream dinov3-hot code at dee030e, and the fAIr catalogue default parameters. Same as Milestone 2.
- **SpaceNet input:** 16-bit → 8-bit by a per-region pooled per-band 2–98 % stretch over non-zero pixels.
- **HOT input:** HOT tiles are already 8-bit and are used as they are.
- **Matching:**
  - Hungarian one-to-one assignment in the local UTM CRS.
  - **TP if IoU ≥ 0.5 (primary)**; 0.3 and 0.75 are reported as sensitivity analyses only.
  - HOT references are clipped to the block footprint. SpaceNet references are used as distributed (already per chip), as in Milestone 2.
- **Event:** y = 1 if TP at IoU ≥ 0.5, else 0.
- **Polygons excluded:** those whose instance statistics cannot be read (representative point outside its watershed instance, as in Milestone 2). The count is reported per region.
- **11 features:** confidence, log area, n_vertices, prob_std, prob_min, prob_p10, frac_prob_gt_0_9, boundary_mean, distance_max, distance_mean, log pixel count.

## 3. Spatial cells and separation

- **Cells:**
  - **K and P:** a 1 km × 1 km grid in the region's UTM zone, origin at (0, 0). A chip belongs to the cell containing its centre.
  - **H and M:** one cell per 4×4 block.
- **Buffer rule:** a calibration cell and an evaluation cell must be at Chebyshev distance ≥ 2 in the grid (they don't touch, even diagonally).
  - HOT blocks satisfy this by construction.
  - HOT blocks in different projects are always separated.
- **Evaluation/pool partition:**
  - For each destination, 50 % of cells (rounded down, at least 2) are drawn as **evaluation cells** with seed s ∈ {0, 1, 2, 3, 4}. For H, the draw is stratified by project.
  - The **calibration pool** is the remaining cells minus any cell that touches an evaluation cell.
  - **Partition s = 0 is primary.** Partitions 1–4 are for robustness and for the few-shot repetitions.
- **Pre-run check, before any few-shot experiment:** report the number of cells and polygons in each pool and evaluation set, and confirm in code that no pool cell is within Chebyshev distance 1 of an evaluation cell.

## 4. Scores and calibrators

| Name | Definition |
|---|---|
| raw | fAIr `confidence` |
| Platt | `LogisticRegression(C=1e6)` on logit(raw) |
| isotonic | `IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1)` on raw |
| feature model | `StandardScaler` (fitted on the fitting data only) + `LogisticRegression(C=1.0, max_iter=2000)` on the 11 features |
| temperature | 1-parameter logit scaling. Reported in one table row only, not used in any criterion |
| intercept update | Keep the source model's logit as a fixed offset and fit only an additive intercept by maximum likelihood on the local sample. The shift is bounded to [−10, 10] |

**Degenerate local samples** (all one class):
- Local Platt and local isotonic output the constant (k + 1)/(n + 2).
- The intercept update uses the bounded maximum-likelihood fit.
- The frequency of degenerate samples is reported for every n.

## 5. Metrics and uncertainty

- **Calibration** (reported separately from ranking):
  - ECE with 10 equal-width bins. This is primary.
  - ECE with 10 equal-mass bins, as a robustness check.
  - Brier score and its reliability term.
  - Reliability diagrams.
- **Ranking:** AUROC (y = 1 vs 0).
- **Confidence intervals:** 95 % CIs from a **paired cluster bootstrap over evaluation cells**, 2,000 resamples, seed 0. Differences use the same resamples for both scores.
- **Note:** ECE is biased upward in small samples, so absolute ECE values in small evaluation sets are interpreted with care.

## 6. Experiments

**E1 — Within-region "full local" baseline.** Fit on the destination calibration pool (partition 0) and evaluate on its evaluation cells.

**E2 — Cross-region transfer.**
- Directions: K→P, P→K, K→H, P→H, H→K, H→P.
- Each calibrator is fitted on **all** source polygons (for H, all five clean projects) and evaluated on the destination evaluation cells of partition 0.
- Destination labels are never used for fitting, scaling or model selection.
- Also run, as a sensitivity analysis: transfers into and out of M, reported separately.

**E3 — Few-shot recalibration.**
- Pairs: K→P (**primary**); P→K; K→H and P→H (exploratory).
- n ∈ {25, 50, 100, 200}.
- **Sampling:** shuffle the pool cells and take all polygons of each cell, in shuffled order, until n polygons are collected (a clustered sample).
- **Repetitions:** 5 partitions × 40 seeds = 200 per n.
- **Methods:** raw (no local recalibration); full source calibration (Platt and feature model transferred); local Platt; source Platt + local intercept; source feature model + local intercept; local isotonic (n ≥ 100 only); full local calibration (E1) as the upper reference.
- **Reported per n:** median and 2.5–97.5 percentile of ECE, Brier and AUROC, and P(ECE ≤ 0.05).
- If a pool has fewer than n polygons, that n is reported as infeasible for that region and partition.

**E4 — Review prioritisation** (on the destination evaluation cells, partition 0).
- **Orders:**
  - random (1,000 shuffles);
  - lowest raw first;
  - lowest Platt-calibrated first (transferred);
  - lowest feature model first (transferred);
  - oracle.
- **Raw vs Platt:**
  - Platt is a monotone (increasing) function of raw, so **its ordering is identical to raw up to ties**. This is reported and verified (Kendall τ between the two orderings should be 1).
  - **No claim will be made that Platt improves review prioritisation.**
- **Metric:** number of incorrect polygons found after N reviews, at N = 5 %, 10 %, 25 % and 50 % of the queue.
- **Feature model vs raw:** the difference in errors found at each N, with a paired cluster-bootstrap CI.
- These are simulated reviews against reference labels. **No human-workload claim.**

**E5 — Three categories.** Rules applied in order to each prediction P:
1. **correct:** TP at IoU ≥ 0.5.
2. **merge:** ≥ 2 references each have ≥ 50 % of their own area inside P.
3. **fragment:** ≥ 50 % of P's area lies inside the union of references.
4. **background false alarm:** < 20 % of P's area lies inside the union of references.
5. **ambiguous:** everything else.

- **Threshold sensitivity:** recompute with the (50 %, 20 %) thresholds changed to (40 %, 10 %), (60 %, 30 %), (40 %, 30 %) and (60 %, 10 %). Report the share of polygons that change category.
- **Score separation:** among non-correct, non-ambiguous polygons, the AUROC of each score for fragment-or-merge vs background.
- **Human audit:**
  - 120 crops: 30 per category (correct, fragment-or-merge, background, ambiguous), drawn with seed 42 from the evaluation cells of all regions, stratified by region where possible.
  - Shown in random order, with the geometric label hidden.
  - Halidh records: accept / edit (merge, split or redraw) / delete / can't tell.
  - **Agreement:** Cohen's κ between the geometric category, mapped to actions (correct→accept, fragment-or-merge→edit, background→delete), and Halidh's label, over crops not marked "can't tell", with a bootstrap 95 % CI. Ambiguous crops are reported descriptively.
  - The audit sheet is generated only after the category rules pass their unit tests.

## 7. Success criteria

### Confirmatory — Paris (P) only. Primary pair K→P, partition 0.
- **P1 — Transfer improves calibration:** ECE(Platt K→P) < ECE(raw) on Paris evaluation cells, with the 95 % CI of the difference excluding 0.
- **P2 — Transfer is sufficient:** ECE(Platt K→P) ≤ 0.05 **and** ECE(Platt K→P) − ECE(full local Platt, E1) ≤ 0.03. If P2 fails, the conclusion is "local recalibration data is needed".
- **P3 — Few-shot efficiency:** the smallest n ∈ {25, 50, 100, 200} at which **source Platt + local intercept** reaches a median ECE ≤ 0.05 with a 97.5th percentile ≤ 0.08 across the 200 repetitions. **Success if n ≤ 100.** The result is reported whatever it is, including "none".
- **P4 — Feature model ranking:** the K→P feature model is called "better than raw confidence at ranking" only if AUROC(feature model) − AUROC(raw) has a 95 % CI excluding 0 and is positive. Otherwise the result is reported as "no evidence of improvement".
- **P5 — Review order beats random:** for the lowest-raw-first order (identical to Platt), errors found at N = 10 % and N = 25 % of the Paris queue exceed the 97.5th percentile of the random baseline. This is reported as simulated error discovery only.

### Exploratory — no confirmatory claims
- **S1:** P→K, and the E2/E3 results for transfers into and out of HOT.
- **S2:** fragment-or-merge vs background separation, AUROC with 95 % CI lower bound > 0.5.
- **S3:** the categories are called "reliable enough to stand for mapper actions" only if κ ≥ 0.6 with a lower CI ≥ 0.4 **and** < 15 % of polygons change category in every threshold-sensitivity setting.
- **S4:** Mozambique (M) results compared with H. Any HOT conclusion that M would reverse is flagged.

**Multiple comparisons:** only P1–P5 are confirmatory. All other analyses are labelled exploratory. The IoU threshold, bin count and calibrator settings fixed above are not changed after seeing results. Any deviation is recorded as an amendment with its reason.

## 8. Stop rules

- **Khartoum regression check:** before any new region is run, the new code must reproduce Milestone 2 exactly: 3,333 predictions, F1@0.5 = 0.2811, raw AUROC = 0.7581 on 3,307 polygons. If it does not, work stops and the cause is investigated and reported. The pipeline is not silently changed.
- **Spatial-separation check (§3):** if it fails, the few-shot experiment is not run until the cause is fixed.
- **Milestone 2 files** (`scripts/*.py` from Milestone 2, `outputs/` top-level files and folders, `REPORT_milestone2.md`) are not modified. All Milestone 3 output goes to `outputs/m3/<region>/`.

---

## Amendments
(none)
