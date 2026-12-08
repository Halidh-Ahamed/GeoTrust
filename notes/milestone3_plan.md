# Milestone 3 — Revised execution plan (draft for approval, 2026-12-08)

**Research question.** Does a calibration of fAIr's per-polygon building confidence, fitted in one region, remain valid in another? If it does not, how many locally reviewed polygons, taken from a geographically separate area, does a new region need?

**Status.** This plan only. Nothing has been downloaded or installed, and no code has been changed. All checks below used metadata queries and small metadata files (under 1 MB, kept in the session scratchpad, not in the project).

Tags: **[A]** verified · **[C]** my interpretation or design choice · **[D]** hypothesis.

---

## 1. Final dataset choices

| Role | Region | Source | Labels | Sample | Download |
|---|---|---|---|---|---|
| Baseline | **Khartoum** (SpaceNet 2 AOI_5) | WorldView-3, 0.3 m | Independent SpaceNet annotation | Existing 60 chips | 0 (already on disk) |
| **Primary** destination | **Paris** (SpaceNet 2 AOI_3) | WorldView-3, 0.3 m | Independent SpaceNet annotation | **100 chips**, random, seed 42 | ~254 MB |
| Secondary, exploratory | **HOT test split**, 5 projects | OpenAerialMap drone/aerial, zoom 19 | OSM, ≥95 % validated | Contiguous 4×4-tile blocks, up to 8 blocks per project | ~102 MB of archives |
| Sensitivity only | HOT Mozambique (project 18515) | OAM | OSM | Same block scheme | ~31 MB |

- **[C] Paris uses 100 chips rather than 60.** The few-shot experiment needs a calibration pool and a separate evaluation pool, each with enough spatial cells. Khartoum's 60 chips gave ~3,300 polygons; Paris buildings are larger and fewer per chip, so I expect ~1,500–2,500 polygons from 100 chips. This is an estimate, not yet measured.

### Better access route for HOT tiles than Parquet (needs your decision)
I checked the access options as you asked:

- **[A] Parquet (option a).** Two test files of 305 MB and 299 MB. The server supports HTTP range requests (`Accept-Ranges: bytes`), and the Parquet footer is 21 KB. Rows are stored contiguously by project (for example, Tajikistan is rows 0–790). Reading only selected rows is possible, but the image column is stored inside row groups, so how much has to be fetched depends on row-group size. I could not measure that without installing **pyarrow** (~110 MB). The Hugging Face rows API also serves images, but only as **re-encoded JPEGs**, which is lossy, so I rejected it.
- **[A] Option (c), recommended.** The dataset repo also has a `raw/` folder with one archive per project: `raw/project_<id>/data.tar.gz`. Each holds the **original georeferenced GeoTIFF chips** and per-tile label GeoJSONs, plus **`osm-result.geojson`**, the full unclipped OSM buildings for the project area. Small metadata files sit next to them (`metadata.json`, `tiles.geojson`, `aoi.geojson`).
  - Project 18622's `metadata.json` reports 70 valid pairs, matching exactly the 70 Philippines rows in the HF test split.
  - The six test-project archives total **~132 MB**.
- **Why (c) is better:**
  - Lossless original tiles with georeferencing, which (a) also gives but the rows API does not.
  - **Unclipped** OSM polygons, so whole buildings can be matched across tile edges.
  - No new install.
  - Fewer bytes than the full Parquet files, and a predictable size up front.
  - **Cost:** we download each test project's whole archive (~132 MB) rather than only the sampled rows, and we use about 25 % of the tiles.

### Licences
- **[A] SpaceNet** (Khartoum, Paris): CC BY-SA 4.0, unchanged from Milestone 2.
- **[A] HOT dataset card:** imagery CC BY 4.0 (attribute "contributors of Open Imagery Network"; copyright stays with the imagery provider); labels ODbL 1.0 (attribute "© OpenStreetMap contributors"; share-alike for derivative *databases*).
- **[C]** If we publish OSM-derived files, such as evaluation tables containing OSM geometries, they must stay under ODbL. Metrics and code are not affected.

## 2. Justification for each region

- **Khartoum (baseline).** An independent sensor and independent labels, with Milestone 2 results already in hand. It anchors every comparison.
- **Paris (primary).**
  - **[A]** Its labels are independent of OSM.
  - **[A]** No training, validation or test tile of the model lies within the Paris box (2.0–2.7 E, 48.6–49.1 N), and no tile is in France.
  - **[C]** It shares Khartoum's sensor, resolution and annotation convention but has very different architecture (dense mid-rise blocks and courtyards versus low compounds). So K↔P transfer isolates *geography and building style* while holding sensor and label convention roughly fixed. That is a strength for interpretation, and also a limitation (§10).
- **HOT test split (secondary, exploratory).**
  - **[C]** This is closest to fAIr's real use: OAM drone and aerial imagery with OSM-style labels. It varies imagery source and mapping environment.
  - **[C]** It is not reliable ground truth. OSM can be incomplete, which inflates false alarms. OSM conventions are also what the model was trained to imitate, which can make the model look better here than on independent labels. Results are reported separately from Paris and are not used for the primary success criteria.

## 3. Training-data overlap checks

All checks were run against the 72,363 tiles of `hotosm/vhr-building-segmentation` using the Hugging Face datasets-server filter API. Positive controls confirmed the filter works: the Tajikistan bbox returned 791 tiles, and `country='Myanmar'` returned 43,879.

| Check | Result |
|---|---|
| Paris box: train / val / test tiles | **0 / 0 / 0** [A] |
| `country = 'France'` in any split | **0** [A] |
| Khartoum (from Milestone 2) | 0 tiles within ~1,000 km [A] |
| Each HOT test project: train/val tiles sharing its OAM imagery ID | **0 for all six** [A] |
| Each HOT test project: train/val tiles within ~5 km of its bbox | **0** for Tajikistan, Peru, Eswatini, Japan, Philippines. **Mozambique: 418 training tiles within 5 km** [A] |
| Mozambique detail | No training tile intersects the project bbox, even with a ~2 km buffer. The 418 nearby tiles belong to **project 18517, a sibling project of the same Maputo urban-planning campaign** using different imagery, ~4–8 km away [A] |
| Label source | All HOT labels are OSM, the same source *type* as training labels. They are not the same polygons, because the split is by project [A] |

**[C] Decisions:**
- The five clean HOT projects form the exploratory set.
- Mozambique is a near-domain case (same city and campaign, similar buildings and mappers). It is reported **only as a sensitivity analysis**.
- After download, I'll also verify that every sampled tile ID appears in the HF **test** split and in no other split.

## 4. Exact experimental design

### 4.1 Common pipeline (identical for all regions)
1. Run inference with the unchanged upstream fAIr code path and catalogue defaults, as in Milestone 2.
2. Input handling:
   - SpaceNet 16-bit → 8-bit using a per-region pooled 2–98 % stretch, ignoring no-data. This uses no labels.
   - HOT tiles are already 8-bit. They are mosaicked into 4×4-tile blocks (1024×1024 px) before inference, like fAIr's own chip merge.
3. Matching: Hungarian, one-to-one, in local UTM, with TP at IoU ≥ 0.5 (primary) and 0.3 / 0.75 (sensitivity).
   - References are clipped to the inference footprint.
   - For HOT, references come from `osm-result.geojson` clipped to the block, not from the per-tile clipped labels, so buildings on tile edges aren't split.
4. Per polygon: the 11 features from Milestone 2, the binary event *y* (TP at IoU 0.5), and the three-way category (§4.4).

### 4.2 Scores compared
- **Raw:** fAIr's `confidence`.
- **Platt:** logistic regression on logit(raw).
- **Isotonic** regression on raw.
- **Feature model:** L2-regularised logistic regression on the 11 features, standardised using source statistics only.
- **Temperature scaling** is dropped as a primary method. Milestone 2 showed it cannot shift the base rate. It appears in one table row for completeness.

### 4.3 Cross-region transfer (your six directions)
Directions: K→P, P→K, K→H, P→H, H→K, H→P.

- **Fit:** every calibrator is fitted on **all source-region polygons only**. Destination labels are never used for fitting, scaling, threshold choice or model selection.
- **Evaluate:** on the destination's **fixed evaluation cells** (§5). These are the same cells used for the within-region and few-shot baselines, so all numbers are comparable.
- **Within-region baseline:** grouped cross-validation over the destination's own cells, with buffer cells excluded from training. This is the "full local calibration" reference.
- **Raw baseline:** destination raw confidence with no calibration.
- **Reporting:**
  - Calibration quality and ranking quality are reported in **separate tables**. Calibration: ECE (10 equal-width bins, plus 10 equal-mass bins as a robustness check), Brier score, Brier reliability term, and reliability diagrams. Ranking: AUROC.
  - **Calibration quality** asks whether a score of 0.3 really means 30 % correct.
  - **Ranking quality** asks whether correct polygons get higher scores than incorrect ones.
  - Monotone calibrators (Platt, isotonic) can change the first but not the second.
- **Uncertainty:** 95 % CIs by **cluster bootstrap over destination evaluation cells** (2,000 resamples). Polygons in the same cell are correlated, so resampling individual polygons would overstate certainty.

### 4.4 Three-category outcome (objective geometric rules)
For each prediction P, with the references R in metric UTM:

| Category | Rule (applied in this order) | Mapper action it is meant to represent |
|---|---|---|
| **1. Correct** | Hungarian TP at IoU ≥ 0.5 | Accept, after a quick look |
| **2a. Merge** | Not TP, and ≥ 2 references each have ≥ 50 % of their own area inside P | Split |
| **2b. Fragment** | Not TP, not merge, and ≥ 50 % of P's area lies inside reference buildings | Merge with neighbours or redraw |
| **3. Background false alarm** | Not TP, and < 20 % of P's area lies inside any reference | Delete |
| **Ambiguous** | Everything else (20–50 % inside, or poor outline overlapping one building) | Reported separately, never forced into a class |

Categories 2a and 2b are reported both together ("fragment or merge") and apart.

**Reliability of the categories:**
- **Threshold sensitivity:** recompute the category shares with the 50 % / 20 % cut-offs at 40/60 % and 10/30 %. Report how many polygons change category.
- **Human audit (optional, needs you, Halidh).**
  - I generate an audit sheet of 120 image crops, 30 per category (including ambiguous), shown in random order **without** their geometric label.
  - You record the mapper action you would take: accept / edit (merge, split or redraw) / delete / can't tell.
  - I then compute agreement with the geometric category (Cohen's κ, with a bootstrap CI).
  - **[C]** One rater gives agreement with the rules, not inter-rater reliability. A second student rater would make it much stronger.
- **Score analysis:** among non-correct polygons, can the scores separate "fragment/merge" from "background false alarm"? Measured by AUROC with a cluster-bootstrap CI.

### 4.5 Review prioritisation (retained, no workload claim)
- Review orders: random (1,000 shuffles), lowest raw first, lowest calibrated first, lowest feature-model first, and an oracle bound.
- Metrics: errors found after N reviews, at N = 5 %, 10 %, 25 % and 50 % of the queue, and the ratio to random.
- These are **simulated reviews against reference labels**. No statement about human workload or time will be made.

## 5. Spatial separation methodology

- **Spatial cells:**
  - **SpaceNet:** each region is divided into a regular grid of **1 km × 1 km cells** (about 5 × 5 SpaceNet chips). Every sampled chip, and every polygon in it, belongs to the cell containing the chip centre.
  - **HOT:** a cell is one 4×4-tile block (~300 m). Blocks are chosen with at least one empty tile row or column between them.
  - Milestone 2 used k-means groups, which are kept unchanged for Milestone 2. Milestone 3 uses grid cells in every region, so the method is identical across regions.
- **Buffer rule:**
  - A calibration cell and an evaluation cell must not touch, not even diagonally. In grid terms, their Chebyshev distance must be at least 2.
  - Cells that would violate this are dropped from the calibration pool in that repetition, never from the evaluation set.
- **Evaluation / calibration partition:**
  - **Primary partition:** for each destination, about 50 % of cells are fixed as the **evaluation set**, chosen by a seeded random draw. The rest, minus buffer cells, form the **calibration pool**.
  - **Robustness check:** 5 different seeded partitions.
- **Edge-crossing buildings:** SpaceNet chips do not overlap, but a building cut by a chip edge appears in two chips. The buffer rule keeps those two chips out of opposite pools.

## 6. Few-shot recalibration design

**Destinations:**
- **Paris (primary):** source Khartoum.
- **Khartoum:** source Paris.
- **HOT, exploratory:** source Khartoum or Paris.

**Local sample sizes:** n ∈ {25, 50, 100, 200} reviewed polygons, all drawn from the **calibration pool**.

**How the n polygons are drawn:** a simulated reviewer works area by area. Draw calibration-pool cells in random order and take all polygons in each cell, in random order, until n polygons are collected. This is a **clustered sample**, more realistic and more conservative than picking scattered polygons, because nearby polygons carry less independent information.

**Methods compared for each n:**

| Label | What it is |
|---|---|
| No local recalibration (raw) | Destination raw confidence |
| Full source calibration | Source Platt and source feature model, transferred unchanged (§4.3) |
| Few-shot **local Platt** | Platt fitted on the n local polygons only |
| Few-shot **source + local intercept** | Keep the source Platt slope and re-estimate only the intercept on the n local polygons. This corrects the base rate (for example 22 % correct in Khartoum versus a different rate in Paris) with one parameter, so it should be stable even at n = 25. |
| Few-shot **source feature model + local intercept** | Same idea for the 11-feature model |
| Few-shot **local isotonic** | Only for n ≥ 100, because it is unstable below that |
| Full local calibration (reference) | Fitted on the whole calibration pool. Upper reference, not a few-shot method |

- **Repetitions:** 5 evaluation/pool partitions × 40 random draw seeds = **200 repetitions per n**.
- **Reported per n:** median ECE, Brier and AUROC with **2.5–97.5 percentile intervals** across repetitions, plus the probability that ECE ≤ 0.05.
- **Leakage controls:**
  - Evaluation cells are never sampled for calibration.
  - The buffer rule is applied.
  - Destination labels are used only through the n sampled polygons.
  - Standardisation statistics for the feature model come from the source, so destination features are not used either.

## 7. Estimated storage, memory and time

| Item | Estimate |
|---|---|
| Paris: 100 chips + labels | ~255 MB [A: 2.54 MB per chip] |
| HOT: 6 project archives | ~132 MB [A], plus extracted sampled tiles ~50–150 MB [estimate] |
| Outputs (predictions, maps, tables, figures) | ~150 MB [estimate] |
| **Total new disk** | **~0.6–0.7 GB** (108 GB free). No new installs. |
| Peak RAM | ~1.5 GB (Milestone 2 measured 1.26 GB; 1024² HOT mosaics add ~100 MB) |
| Inference time | Paris ~3 min (100 × 1.6 s). HOT ~3–4 min (~1,000 windows × 0.17 s) |
| Few-shot experiments | 4 sizes × ~6 methods × 200 reps × several directions, all small scikit-learn fits: ~5–15 min on CPU |

## 8. Required code modifications

Milestone 2 scripts and outputs are **not modified**. New code sits alongside them.

| New file | Purpose |
|---|---|
| `src/hcal/regions.py` | Region configs: paths, stretch, cell size, source of references |
| `src/hcal/inference.py` | Milestone 2 inference logic as a reusable function. Adds HOT mosaicking and per-region stretch |
| `src/hcal/matching.py` | Hungarian matching, the three-way categories, clipping references to the footprint |
| `src/hcal/spatial.py` | Grid cells, buffer rule, evaluation/pool partitions |
| `src/hcal/calibrators.py` | Platt, isotonic, feature model, intercept-only update, temperature |
| `src/hcal/metrics.py` | ECE (equal-width and equal-mass), Brier and its decomposition, AUROC, cluster bootstrap |
| `scripts/m3_download_spacenet.py` | `--aoi Paris --n 100 --seed 42`, the same logic as the Milestone 2 downloader |
| `scripts/m3_download_hot.py` | Downloads the 6 project archives, verifies tile IDs against the HF test split, extracts only the sampled blocks and `osm-result.geojson` |
| `scripts/m3_run_region.py` | Inference + evaluation for one region → `outputs/m3/<region>/` |
| `scripts/m3_transfer.py` | The six transfer directions and within-region baselines |
| `scripts/m3_fewshot.py` | The few-shot experiment |
| `scripts/m3_categories.py` | Category shares, threshold sensitivity, audit-sheet generator |
| `scripts/m3_report_figures.py` | Reliability diagrams, review curves, few-shot curves |
| `tests/test_matching_rules.py` | Small synthetic-geometry tests for matching and category rules, run with plain `python` |

- **Regression check:** before any new region is run, Khartoum is re-run through the new code. It must reproduce the Milestone 2 numbers exactly (F1@0.5 = 0.2811, 3,333 predictions, raw AUROC 0.7581). If it doesn't, I stop and report.

## 9. Pre-registered success criteria (draft)

I will freeze these in `notes/m3_preregistration.md` **before** any Paris or HOT inference. I'll post its SHA-256 hash in this thread, so any later edit is visible.

**Primary (Paris, independent labels):**
1. **P1 — Transfer improves calibration:** the K→P transferred Platt calibrator has lower destination ECE than raw, with the 95 % CI of the difference excluding 0.
2. **P2 — Transfer is sufficient:** K→P transferred ECE ≤ 0.05 *and* within 0.03 of the within-region baseline. If this fails, the conclusion is "local recalibration data is needed".
3. **P3 — Few-shot efficiency:** the smallest n ∈ {25, 50, 100, 200} at which the **source + local-intercept** method reaches median ECE ≤ 0.05 with a 97.5th percentile ≤ 0.08. **Success = n ≤ 100.** Reported whatever the result, including "none".
4. **P4 — Feature model ranking:** the feature model is called better than raw confidence **only if** the K→P AUROC difference has a 95 % CI excluding 0. Otherwise: "no evidence of improvement".
5. **P5 — Review order:** lowest-calibrated-first finds more errors than the random 97.5th percentile at N = 10 % and N = 25 % of the Paris queue. This is reported as simulated error discovery only.

**Secondary (exploratory, no confirmatory claims):**
- **S1:** the same quantities for P→K and for transfers into and out of HOT.
- **S2:** among errors, scores separate fragment/merge from background false alarms with AUROC whose 95 % CI lower bound is > 0.5.
- **S3:** categories are "reliable enough to stand for mapper actions" only if the human audit gives κ ≥ 0.6 (lower CI ≥ 0.4) **and** < 15 % of polygons change category under the threshold sensitivity.
- **S4:** the Mozambique sensitivity analysis changes no HOT-level conclusion.

**Multiple comparisons:** only P1–P5 count as confirmatory. Everything else is labelled exploratory, and no p-value fishing across thresholds will be done.

## 10. Known limitations

1. **Three regions** is a small number for a claim about transfer across regions.
2. **Sensor and geography are confounded:** K and P share a sensor and annotation convention, while HOT differs in sensor *and* label source. A failure to transfer into HOT cannot be pinned on one cause.
3. **HOT labels are OSM:** they may be incomplete (unmapped buildings become false alarms). They follow the convention the model was trained on (flattering the model), and the imagery and OSM edits may be from different dates.
4. **Mozambique** is near a training project from the same campaign, so it is treated as a sensitivity analysis only.
5. **Annotation conventions differ.** SpaceNet and OSM outline compounds differently, so "correct" partly measures agreement with a convention.
6. **Correlated polygons:** polygons inside a cell are not independent. Cluster bootstrap reduces this problem but does not remove it.
7. **Simulated reviewers:** every review is assumed to cost the same, with perfect reference labels and no human timing. **No workload-reduction claim.**
8. **One model, default post-processing:** no fine-tuning, no re-tuning of post-processing, no large model.
9. **Preprocessing choices** (8-bit stretch for SpaceNet, 4×4 mosaics for HOT) affect predictions and are fixed in advance.
10. **Human audit:** one rater, and only if you choose to do it. Without it, S3 cannot be assessed and the categories stay "geometrically defined, not validated as mapper actions".

## 11. Decisions needed from Halidh

1. **HOT access:** option **(c)** per-project archives (~132 MB, lossless, unclipped OSM, no install). Recommended over (a) Parquet row reads, which need pyarrow and have an unknown row-group cost.
2. **Paris sample size:** 100 chips (~255 MB), recommended, or 60 to match Khartoum.
3. **Human audit (S3):** will you label ~120 crops (about 20–30 minutes)?
4. **Approval** of the design and the success criteria above, or edits to them.
