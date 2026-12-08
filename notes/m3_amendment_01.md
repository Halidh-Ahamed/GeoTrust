# Milestone 3: Amendment 01 (FROZEN)

- **Amends:** `notes/m3_preregistration.md` (SHA-256 `2bfc1e99caf7ac0f0b965bd160b6833c283393d3278fbf4651ffd4db0432f0e4`). That file stays unchanged.
- **Date:** 2026-12-08 (revision 2, answering Halidh's four review points).
- **Status:** approved by Halidh on 2026-12-08 at 09:28 UTC and frozen. This file is read-only. Its SHA-256 is in `notes/m3_amendment_01.sha256`.

Anything not mentioned here stays exactly as pre-registered. That covers the cells, the buffer rule (Chebyshev ≥ 2, which is **not weakened**), the event definition, matching, calibrators, metrics, bin counts, the 2,000-resample bootstrap with seed 0, the thresholds in P1–P5 and S1–S4, and the stop rules.

---

## 1. Why an amendment is needed

The pre-run separation check (pre-registration §3) found that the pre-registered partition makes the few-shot experiment impossible. That partition uses 50 % random evaluation cells, and every pool cell that touches an evaluation cell is discarded.

- **Paris:** 0 calibration polygons in all 5 partitions.
- **Khartoum:** 18–150 calibration polygons.

Scattered evaluation cells touch almost every other cell in a compact city. The alternatives were compared on counts only. See `outputs/m3/experiments/partition_options.md`, and §6 for exactly what was and was not looked at.

## 2. New partition for Khartoum and Paris: balanced strips, k = 3

- **Strips.** Cells are sorted by their grid column (west→east) and cut into 3 contiguous strips with near-equal predicted-polygon counts. Each strip in turn is the evaluation set. Its calibration pool is the other two strips minus every cell within Chebyshev distance 1 of the evaluation strip.
- **Orientations.**
  - **West→east is the primary analysis.**
  - **South→north, by grid row, is a pre-declared robustness check.** It uses the same polygons cut differently, so it is **never pooled** with west→east and never counted as extra evidence.
- **Availability** (counts only, min / median over strips):

| Region | Orientation | Eval polygons | Pool polygons |
|---|---|---|---|
| Paris | west→east | 660 / 674 | 435 / 587 |
| Paris | south→north | 632 / 693 | 536 / 802 |
| Khartoum | west→east | 1,069 / 1,083 | 905 / 1,886 |
| Khartoum | south→north | 946 / 1,174 | 1,566 / 1,567 |

- **HOT (H) and Mozambique (M)** keep the original pre-registered scheme. Pre-registered blocks are already non-adjacent and projects are far apart, so 0 blocks are discarded. See §5 for how the repeated HOT partitions are treated.

## 3. E1, E2 and E4 with strips (point 1, part a)

- **E2 (transfer, includes K→P).** The source calibrator is fitted on all source polygons and does not depend on the strips. It is evaluated on **all destination polygons** (all 48 Paris cells).
- **E1 (full local baseline).** It is **cross-fitted**: each polygon is scored by the calibrator fitted on its own strip's pool, so every polygon is scored exactly once by a calibrator that never saw its cell or any neighbouring cell. Metrics are computed once over all polygons.
- **E4 (review)** uses the same all-polygon queue, with the random baseline and the oracle kept.
- **CIs.**
  - CIs come from the pre-registered paired cluster bootstrap, with cells as clusters.
  - This captures **evaluation-sample** uncertainty only. It treats the fitted calibrators as fixed, so it does not include uncertainty from the calibrator fit. The report will say so.
  - For E1, between-strip differences are also shown by reporting ECE separately for each of the 3 strips.
- **P1, P2, P4 and P5** are evaluated on Paris, west→east, all polygons. South→north is shown next to them and cannot change a confirmatory verdict.

## 4. Few-shot uncertainty (point 1, part b)

The 40 seeds are **not** 40 independent geographic experiments. The design is nested:

```
region → orientation (2, not independent) → strip (3 per orientation) → seed (40 per strip and n)
```

| Source of variability | What varies | How it is reported |
|---|---|---|
| **Calibration-sample (random sampling)** | Which n pool polygons are drawn, with the evaluation strip fixed | For each strip and n: the median and the 2.5–97.5 percentile range of ECE over the 40 seeds. |
| **Evaluation-sample** | Which cells happen to be in the evaluation strip | For each strip and n: a cluster bootstrap over that strip's evaluation cells (2,000 resamples, seed 0). In each resample, ECE is recomputed for all 40 already-fitted seeds and their median is taken, giving a 95 % CI for the seed median. |
| **Geographic** | Which part of the city is evaluated and which part supplies calibration data | Only **3 replicates** per orientation (the 3 strips). The 3 strip medians and their range are shown, and **no CI is computed from 3 points**, because it would be meaningless. The decision rule below requires success in every strip instead. |

**Rules that follow from this:**

- Draws are never pooled across strips, orientations or partitions into one big sample. A pooled 120-draw summary may be shown descriptively, labelled "not an independent sample".
- **P3 (amended).** The smallest n ∈ {25, 50, 100, 200} at which source Platt + local intercept reaches **median ECE ≤ 0.05 and 97.5th percentile ≤ 0.08 over the 40 seeds in *each* of the 3 west→east Paris strips**. This is the worst-strip rule.
  - Success if that n ≤ 100. The thresholds are unchanged.
  - The rule is stricter than the pre-registered pooled rule, not looser.
  - South→north is reported the same way as robustness.
- **Overlapping draws.** Seeds within a strip draw from the same finite pool. When a pool has fewer than about 2n polygons, draws share many polygons, so the seed range understates how much a truly new calibration sample could vary. The report will give, for each strip and n, the mean pairwise overlap between draws.
- Draws remain cell-clustered (`clustered_sample`), as implemented.

## 5. HOT partitions and dependence (point 4)

The 5 pre-registered HOT partitions draw evaluation blocks from the same 33 blocks, so they overlap (mean Jaccard 0.354). They are therefore **not independent observations**.

- **E1, E2 and E4 for H (and M):** **partition 0 only**, as already pre-registered. Partitions 1–4 are not used for these.
- **E3 for H (and M):** partition 0 is the reported result. Partitions 1–4 are shown separately as "sensitivity to partition choice", each with its own per-seed range.
  - They are **never pooled** into one sample and never used to narrow an interval.
  - Across partitions, only the range of the 5 medians is reported.
  - The pre-registered "5 × 40 = 200 pooled" summary is dropped for H and M.
- **Bootstrap for H:** a block-level cluster bootstrap, **stratified by project**. Blocks are resampled within each project, so every replicate keeps the 5-project mix.
  - With only 5 projects, project-to-project variability is **not** captured. HOT CIs are conditional on these 5 projects and are **not** a claim about HOT projects in general.
  - Where a project has only 1 evaluation block (Philippines has 1 block in total), its contribution has no resampling variance. This is stated.
- **Leave-one-project-out (exploratory, H only):** 5 folds, each reported separately. There is no pooled CI. It describes how results differ by project.
- **All H results remain exploratory (S1).** Mozambique remains sensitivity-only (S4).

## 6. Paris blindness: exactly what exists (point 3)

My earlier message said I "didn't look at any labels, scores or Paris accuracy numbers". That was imprecise. Here is the exact record.

**Generated by the approved Paris run** (`scripts/m3_run_region.py --region paris`, outputs in `outputs/m3/paris/`, log in `outputs/m3/logs/run_paris.log`):

- `predictions/`: 100 GeoJSON prediction files and 100 `*_maps.npz` probability maps.
- `per_prediction.csv`: for each of the 2,193 polygons, the confidence and 11 features. It also has the **matching outcomes**: best IoU, TP flags at IoU 0.3/0.5/0.75, duplicate, no-overlap, fraction inside the reference, reference-overlap counts, and the **geometric category**.
- `metrics.json`: **computed** Paris accuracy metrics: TP/FP/FN, precision, recall and F1 at IoU 0.3/0.5/0.75; mean matched IoU; pixel IoU; and category counts.
- `units.csv` (cell and stratum per chip) and `inference_log.json` (timings, stretch limits, per-chip counts).
- `run_paris.log` (143 lines): per-chip prediction, reference and **TP counts**, plus a copy of the metrics JSON.

**Not generated for Paris:** no ECE, Brier or AUROC, no calibrator fitted on or applied to Paris polygons, and no transfer, few-shot, review or category-agreement result.

**What was displayed to me, and so to this thread:**

- The counts 100 chips, 1,566 references, 2,193 predictions and 2,187 usable.
- Partition availability counts.
- `True`/`False` checks of audit-crop availability (at least 10 per category). These checks read the `category` column but printed no counts.
- The last line of `run_paris.log` (`}`).
- While preparing this amendment, the first 3 lines of `run_paris.log`, which show TP counts for 3 chips (0, 2 and 7).
- The field names of `metrics.json`, without values.

**What was used for decisions:** only polygon and cell counts, plus `prob_mean` (read only to drop the 6 polygons with no instance statistics). None of the computed accuracy or category values influenced the partition or audit choices.

**Precise claim for the report:** "Paris accuracy metrics were computed during the approved evaluation step but were not displayed or used before this amendment was frozen. No Paris calibration or outcome metric was computed before freezing."

## 7. Audit sample: 120 crops (point 2)

**Clarification of the earlier arithmetic.** The pre-registration says 30 per category for 4 categories, including *ambiguous* (4 × 30 = 120). My code drew 10 per category per dataset (3 datasets × 4 categories × 10 = 120). Both total 120. Pre-registered κ, however, uses only the 3 action categories, so 30 of the 120 crops (the ambiguous ones) could never enter κ.

**Amended design: 120 crops, all from the 3 action categories, balanced in both directions.**

| | Correct (accept) | Fragment-or-merge (edit) | Background (delete) | Total |
|---|---|---|---|---|
| Khartoum | 14 | 13 | 13 | **40** |
| Paris | 13 | 14 | 13 | **40** |
| HOT clean five | 13 | 13 | 14 | **40** |
| **Total** | **40** | **40** | **40** | **120** |

- **Rotating extra crop.** 40 ÷ 3 is not whole, so the one extra crop rotates. Every category gets 40 and every dataset gets 40.
- **Within HOT:** each category's 13 or 14 crops are split as evenly as possible across the 5 projects (2–3 each). Which projects get the extra crop is decided by seed 42. If a project–category cell runs short, the shortfall is filled at random from the other projects in the same category and logged. A check printing `True`/`False` only shows every HOT project–category has at least 3 polygons, so no shortfall is expected.
- **Sampling frame:**
  - **Khartoum and Paris:** all usable polygons, since under the strip design every polygon is in an evaluation strip.
  - **HOT:** all usable polygons in the 33 blocks. This is a change from "evaluation cells". It is justified because the audit checks label geometry and uses no calibrator, so separation is irrelevant to it.
  - **Mozambique is excluded.**
- **Draw and blinding:**
  - Simple random sampling within each dataset–category cell, seed 42.
  - Display order is shuffled with seed 42.
  - Crops show imagery and the prediction outline only. The category and reference outlines stay hidden in `audit_key.csv`.
- **Ambiguous** polygons are no longer audited. Their share is still reported from the geometry, and the threshold-sensitivity analysis is unchanged.
- **Analysis** (raters, consensus and "can't tell" handling are defined in §7a, which takes precedence):
  - Primary κ is over all 120 crops (minus "can't tell") with a bootstrap 95 % CI resampling crops, stratified by dataset × category. Because every cell is fixed in size, this is a **design-balanced** κ, not a population-weighted one. The report will say so.
  - κ per dataset (n ≈ 40, wide CIs) is shown as descriptive only.
  - The S3 thresholds are unchanged.

## 7a. Human audit protocol (two raters)

**Raters**
- **R1:** Halidh.
- **R2:** a second person, named in `outputs/m3/audit/raters.txt` before they start.
- Neither rater may have seen `audit_key.csv`, the reference outlines or any per-polygon category output for the audited polygons.
- R2 receives only the same blind sheet and the written instructions below.
- I (Claude) am **not** a rater and do not label crops.

**Materials**
- Both raters get the same offline HTML sheet: 120 crops, in the seed-42 order.
- Each crop shows the imagery and the predicted outline only.
- Each rater gets their own copy, `audit_sheet_R1.html` / `audit_sheet_R2.html`, with identical crops and order.

**Instructions to raters, written into the sheet.** For each crop, choose what a mapper should do with the outlined polygon:
- **accept:** it outlines one real building well enough to keep.
- **edit:** it is on real building(s) but the shape is wrong, for example it covers several buildings or only part of one.
- **delete:** there is no building under it.
- **can't tell:** the imagery does not allow a decision. Use this only for image limits such as blur, cloud, shadow or occlusion, not for uncertainty between edit and accept.

An optional free-text comment is allowed.

**Independent annotation**
- Raters label alone, without discussing crops, and without OSM or other maps.
- Each exports their own CSV (`labels_R1.csv`, `labels_R2.csv`).
- When a file is returned, its SHA-256 is recorded in `outputs/m3/audit/label_hashes.txt` **before** any other file is opened or the key is joined.
- Labels are never edited after hashing.

**Disagreements**
- After both files are hashed, every crop where R1 ≠ R2 is listed.
- R1 and R2 meet, still **without** the key, and agree a **consensus label**. Each discussion is recorded with a one-line reason in `labels_consensus.csv`.
- If they cannot agree, the consensus label is **can't tell**.
- The original independent labels are kept and reported alongside.

**Agreement statistics.** All use Cohen's κ on the 3 action labels (accept/edit/delete), with a 95 % CI from 2,000 bootstrap resamples of crops, stratified by dataset × category, seed 0.
- **Inter-rater reliability:** κ(R1, R2), on crops that **both** raters labelled with an action.
- **Primary S3 κ:** κ(geometric category → action, consensus label), on crops whose consensus is an action. This is the value tested against S3 (κ ≥ 0.6, lower CI ≥ 0.4).
- **Secondary:** κ(geometry, R1) and κ(geometry, R2) separately, to show whether one rater drives the result.

**"Can't tell" responses**
- They are excluded from each κ for that pair only. The number excluded is reported per rater and for the consensus, by dataset and category.
- **Sensitivity check:** each κ is recomputed treating "can't tell" as disagreement (worst case).
- If more than 20 % of crops end as consensus "can't tell", S3 is reported as "not assessable" rather than pass or fail.
- If either rater uses "can't tell" for more than 30 % of a dataset, that dataset's imagery is flagged as limiting.

**Fallback.** If no second rater is available, the audit runs with R1 only and is labelled **single-rater**: inter-rater reliability is not estimable, and the primary S3 κ uses R1's labels. The report must state this. The R1 protocol is unchanged.

**Unblinding.** `audit_key.csv` is joined only after the consensus file is hashed, or after R1's file is hashed in the fallback case.

## 8. Other recorded corrections (not analysis changes)

- **HOT tile format.** The per-project archive chips are the original OpenAerialMap tiles as served, which are **JPEG-compressed** GeoTIFFs, not lossless as the plan said. Block mosaics are saved losslessly (deflate) with no further loss.
- **HOT block count.** The Philippines project has only 1 eligible 4×4 block, so H has 33 blocks, not 40.
- **Code status.** `scripts/m3_experiments.py` still uses the original partition. It and `scripts/m3_audit_sheet.py` will be updated to this amendment only after approval. The separation check will then be re-run on the new partitions before any outcome analysis.
