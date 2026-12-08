# Milestone 2 — Local feasibility experiment: building confidence calibration and review prioritisation

**Date:** 2026-12-08 · **Machine:** Halidh's MacBook Air M4 (16 GB) · **Cost:** ₹0

Tags used throughout: **[A]** verified fact (I ran it or read it in code or docs) · **[C]** my interpretation · **[D]** hypothesis that still needs testing.

---

## TL;DR

- **[A] Local inference works.** fAIr's `dinov3s-buildings` ONNX model ran on 60 SpaceNet Khartoum chips on the M4 CPU. Each chip took about 1.6 s (9 windows of 256×256), and peak memory was 1.26 GB. No Docker, PyTorch or GPU was needed.
- **[A] Accuracy is low out of region, as expected.** Object F1 at IoU 0.5 is **0.281** (precision 0.220, recall 0.389), while pixel IoU is 0.594. Most false positives (1,754 of 2,599) are *fragments*: pieces lying inside real buildings. The watershed step over-splits Khartoum's large compounds.
- **[A] fAIr's `confidence` ranks well but is badly calibrated.** It separates correct from incorrect polygons fairly well (AUROC 0.758; Spearman ρ = 0.58 against IoU). As a probability it is far off: the mean score is 0.75, but only 22 % of polygons are correct (ECE 0.527).
- **[A] Calibration is feasible with a small amount of local reference data.** Out of fold, isotonic regression brings ECE from 0.527 to 0.034, Platt scaling to 0.027, and a small 11-feature logistic model to 0.022. Plain temperature scaling **does not work** here (ECE 0.284), and the reason is explained below.
- **[A] Reviewing the lowest-confidence polygons first finds errors much faster than random order.** In the first 1,000 reviews it finds 955 errors against 778 for random (random 95 % range 755–799). Because 78 % of polygons are wrong, random order already finds errors quickly, so the headroom is small.
- **[C] Calibration changes the numbers but not the review order.** Isotonic and Platt are monotone, so they cannot reorder polygons. The learned feature model improved AUROC by only +0.018, and its 95 % CI (−0.008 to +0.040) includes zero. The project's value is in **trustworthy probabilities** (for example "this batch is about 20 % correct, review it all") and in **better ranking features**, not in calibration alone.

---

## 1. Environment report

| Item | Finding |
|---|---|
| OS / CPU | **[A]** macOS 27.2.1, arm64, Apple M4 |
| Memory / disk | **[A]** 16 GB RAM. 109 GB free before the experiment; the project now uses about 1.3 GB in total. |
| Python | **[A]** 3.14.6 (Anaconda base). The project uses its own `.venv` built from it. |
| Git / Docker | **[A]** Git 2.54 is installed. **Docker is not installed and was not needed.** |
| Inference runtime | **[A]** onnxruntime 1.32.0 on the CPU. The CoreML provider is available but was not used, so results stay comparable with fAIr's CPU reference. |
| Geo stack | **[A]** rasterio 1.5.2 (bundles GDAL), geopandas 1.2.1, shapely 2.2.0, pyproj 3.8.0, scikit-image, scipy and scikit-learn, all native Apple Silicon wheels. Exact versions are in `requirements-lock.txt`. |
| Disk used | **[A]** `.venv` 682 MB and pip cache 159 MB. This is more than my estimate of about 350 MB, because I installed scipy, scikit-learn, matplotlib and pandas into the venv rather than reusing Anaconda's copies. Also: model 224 MB, data 189 MB, outputs 49 MB, upstream clones 25 MB. |

## 2. Model report — `dinov3s-buildings`

- **Why this model:** it is the building model in fAIr's catalogue, the small one is CPU-friendly, and it already emits a per-polygon `confidence`. The large ViT-L variant (1.4 GB ONNX) was not needed for a feasibility test.
- **[A] Architecture:** frozen DINOv3 ViT-S/16 encoder (pretrained on LVD-1689M), UperNet decoder, and a 3-channel head (mask, boundary, signed distance). About 51 M parameters.
- **[A] Weights:** `huggingface.co/kshitijrajsharma/dinov3-hot-buildings/resolve/main/dinov3s_buildings.onnx`, 219,574,600 bytes, SHA-256 `9a28e284…c25e9043`.
- **[A] Licence:** DINOv3 License. A copy is saved as `models/DINOv3_LICENSE.md`; details are in `notes/licences_and_independence.md`.
- **[A] Training data:** `hotosm/vhr-building-segmentation`. Imagery is OpenAerialMap; labels are OSM.
- **[A] Input / output:** uint8 RGB in 256×256 windows, normalised with the HOT mean and std. Output is GeoJSON polygons with `class` and `confidence`.
- **[A] What `confidence` really is.** In `dinov3_hot/serve.py` (function `add_scores`), each polygon's confidence is the *mean of the pixel mask probabilities across its watershed instance*.
  - It is a segmentation-strength score, not the probability that the polygon is a correct building.
  - Every pixel in an instance is above `confidence_threshold` (0.4371), so the score has a floor. The observed range is **0.444–0.982**.
- **[A] Extra signals are available for free.** The serving code also computes per-pixel *boundary probability* and *signed distance* maps, then discards them. My script keeps per-polygon statistics from them.
- **How I ran it.** The upstream fAIr code path is **imported unchanged** from a local clone of `kshitijrajsharma/dinov3-hot` @ `dee030e`: `sliding_window_onnx` → `instance_separate` → `vectorize_binary_mask` → `add_scores`. It uses the fAIr catalogue defaults from `fAIr-models/models/dinov3s_buildings/pipeline.py`.
  - One upstream module imports PyTorch at the top of the file even though the functions I use never call it. I registered empty placeholder modules during import, which avoided a roughly 1 GB PyTorch install.
  - My first attempt failed: scipy saw the fake `torch` module and crashed. I fixed it by removing the placeholders straight after import. This is recorded in §8.

## 3. Dataset report — SpaceNet 2 Buildings, AOI_5 Khartoum

- **[A] Source:** public `spacenet-dataset` S3 bucket, files fetched individually over anonymous HTTPS.
- **[A] Licence:** CC BY-SA 4.0, © SpaceNet Partners. Cite Van Etten et al. 2018, arXiv:1807.01232.
- **[A] Imagery:** WorldView-3 pan-sharpened RGB at about 0.30 m. Chips are 650×650 px, uint16, EPSG:4326.
- **[A] Labels:** hand-drawn building polygons (GeoJSON), not OSM.
- **[A] Sample:** 60 of 1,012 chips, drawn at random with seed 42. They contain 1,889 reference buildings. The chip IDs are listed in `data/khartoum/sample_manifest.json`.
- **[A] Independence:** none of the model's 72,363 train, validation or test tiles lies within about 1,000 km of Khartoum. The query results and positive controls are in `notes/licences_and_independence.md`.
- **[C] Preprocessing choice that affects results:** the 16-bit imagery was stretched to 8-bit using one shared per-band 2–98 % percentile stretch, pooled over the sample and ignoring zero no-data pixels.
  - My first run accidentally included the no-data zeros in the percentiles. That produced 2,819 polygons; the corrected run produced 3,333. The input stretch clearly matters (§8).
- **[C] Label caveat:** SpaceNet includes buildings cut by the chip edge (`partialBuilding`). Small cut-off slivers count as references, which slightly lowers recall.

## 4. Inference results

| Metric | Value |
|---|---|
| Chips processed | 60 / 60 |
| Polygons predicted | 3,333 |
| ONNX session load | 0.19 s |
| Mean time per 650×650 chip (9 windows) | 1.65 s total, 1.52 s forward pass. That is about 0.17 s per window. fAIr's single-thread Intel benchmark reports 1.2 s per window; onnxruntime here used all M4 cores. |
| Peak process memory (RSS) | 1,258 MB |

Outputs are saved as `outputs/predictions/img*.geojson` (EPSG:4326, with `confidence` plus extra per-polygon statistics) and merged into `outputs/khartoum_predictions.geojson`. The timing log is `outputs/inference_log.json`. `outputs/figures/overlay_examples.png` is a visual check that predictions line up with the reference outlines, so there are no georeferencing errors.

## 5. Evaluation results

**Matching method [A]**
- For each chip, compute IoU = area(∩) / area(∪) for every pair of intersecting prediction and reference polygons, in a local UTM projection so areas are in m².
- Assign one-to-one with the **Hungarian algorithm**, maximising total IoU. A pair is a true positive only if its IoU ≥ threshold.
- Each reference can be claimed by at most one prediction. Extra predictions on the same building are false positives, and unmatched references are false negatives.

| IoU threshold | TP | FP | FN | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| 0.30 | 1,147 | 2,186 | 742 | 0.344 | 0.607 | 0.439 |
| **0.50 (headline)** | **734** | **2,599** | **1,155** | **0.220** | **0.389** | **0.281** |
| 0.75 | 149 | 3,184 | 1,740 | 0.045 | 0.079 | 0.057 |

- Mean IoU of matched pairs at 0.5: **0.656**.
- **Pixel IoU: 0.594.**
- These are in line with fAIr's own published zero-shot results: Banepa F1 0.300, global test F1 0.204.

**Where the 2,599 false positives at IoU 0.5 come from [A]**
- 437 do not touch any reference building at all.
- **1,754 have at least half their area inside a real building.** These are fragments or partial outlines of buildings that do exist.
- 0 are exact duplicates of an already-matched building, because fragments are too small to reach IoU 0.5.
- 587 lie mostly (over 80 % of their area) outside every reference building.

**[C]** The main failure mode is **over-segmentation**: there are 3,333 predictions for 1,889 buildings. Pixel IoU (0.594) is decent, so the model *finds building pixels*, but the watershed splits large Khartoum compounds into pieces.

## 6. Confidence analysis

**Questions 1–3: what confidence exists, at what level, and is there an object-level score? [A]**
- Per-pixel: mask, boundary and distance maps.
- Per-polygon: fAIr's mean-probability score.
- I also extracted 11 object-level features: confidence, log area, vertex count, probability std/min/p10, fraction of pixels above 0.9, mean boundary probability, max and mean distance, and log pixel count.

**Question 5: the event to calibrate [A]**
- *y = 1 if the polygon is a TP at IoU ≥ 0.5 (Hungarian), else 0.* It is objective and reproducible.
- 3,307 polygons were usable: 733 correct and 2,574 incorrect. I dropped 26 whose representative point fell outside its watershed instance after regularisation, so their instance statistics could not be read.

**Validation design [A]**
- The 60 chips were grouped into 8 spatial clusters (k-means on chip centres).
- Every calibrated score is produced out of fold: the model is fitted on 7 clusters and scored on the 8th. No polygon is scored by a model that saw it, and neighbouring chips don't leak between training and testing.

**Question 4 and the calibration results (out of fold)**

| Score | Mean score | AUROC (correct vs. incorrect) | ECE (10 bins) | Brier |
|---|---|---|---|---|
| fAIr raw `confidence` | 0.749 | 0.758 | **0.527** | 0.429 |
| Temperature scaling | 0.506 | 0.758 | 0.284 | 0.252 |
| Platt (logistic on logit) | 0.227 | 0.743 | 0.027 | 0.150 |
| Isotonic regression | 0.227 | 0.731 | 0.034 | 0.150 |
| 11-feature logistic model | 0.225 | **0.776** | **0.022** | **0.143** |

- Base rate: 0.222 of polygons are correct. Spearman ρ between raw confidence and best IoU is 0.576 (p ≈ 1e-291).
- AUROC is fairly stable across IoU thresholds: 0.746 at IoU 0.3 and 0.790 at IoU 0.75.

**[C] What this means**
1. **Raw confidence is a useful ranking signal but not a probability.** It overstates correctness by about 0.53 on average. The reliability curve sits far below the diagonal (`outputs/figures/reliability_and_histogram.png`).
2. **Temperature scaling is the wrong tool here.** It divides the logit by T but has no shift term. Every fold drove T to the upper bound (50), pushing all scores towards 0.5. That is the closest it can get to a 22 % base rate without a bias term. Platt scaling adds that bias term and works.
3. **Isotonic and Platt fix calibration but cannot improve ranking**, because both are monotone. Isotonic is a step function, so it creates ties, which lowered AUROC slightly.
4. **The learned feature model** is the only score that improves both calibration and ranking. Its AUROC gain over raw (+0.018) has a 95 % bootstrap CI over spatial clusters of **[−0.008, +0.040]**, so it is **not yet significant**.
   - The largest standardised coefficients are raw confidence (+0.83), pixel count (+0.48), vertex count (−0.41), boundary probability (−0.37) and area (+0.32).
   - In plain words: small, jagged polygons with strong internal edges tend to be fragments.
5. **[D] Calibration fitted in Khartoum probably won't transfer to other cities.** The base rate (22 % correct) depends on the region. That has to be tested with a second region.

## 7. Review-prioritisation analysis

Setting: a reviewer checks the 3,307 polygons one at a time. Measure: the number of incorrect polygons found within the first N reviews. Random order is averaged over 1,000 shuffles. Figure: `outputs/figures/review_order_curves.png`.

| Reviews N | Random (95 % range) | Lowest raw first | Lowest isotonic first | Lowest feature-score first | Oracle |
|---|---|---|---|---|---|
| 100 | 77.8 (69–86) | 100 | 100 | 100 | 100 |
| 250 | 194.6 (181–207) | 250 | 249 | 250 | 250 |
| 500 | 388.6 (371–406) | 498 | 497 | 491 | 500 |
| 1,000 | 777.6 (755–799) | 955 | 949 | 956 | 1,000 |

The opposite end of the queue: fraction of polygons that are actually correct among the highest-scored, against a base rate of 0.222.

| | Top 100 | Top 250 | Top 500 |
|---|---|---|---|
| Raw | 0.78 | 0.60 | 0.50 |
| Isotonic | 0.74 | 0.53 | 0.42 |
| Feature model | 0.74 | 0.64 | 0.54 |

**[C] Interpretation**
- **Yes, review strategies can be compared rigorously** with this setup, and low-confidence-first clearly beats random. The first 1,000 reviews find 955 errors against 778.
- **That is not yet evidence of reduced humanitarian workload.** Here 78 % of polygons are wrong, so random order already finds errors at 78 per 100. In this out-of-region setting the honest message is "most of this output needs review". The gain would matter far more for a model that is mostly right, such as after fAIr's per-area fine-tuning.
- **High-confidence polygons must not be auto-accepted.** Even the top 100 raw scores are 22 % wrong.
- **Calibration does not change review order.** Monotone calibration leaves the ranking as it is. Any improvement in prioritisation has to come from better object-level features, a better event definition, or a more useful unit of review.

## 8. Limitations, errors and unsuccessful attempts

- **Unsuccessful attempts:**
  - First inference run: crashed because scipy saw my placeholder `torch` module. Fixed by removing the placeholders after import.
  - Second run: the stretch included no-data zeros, producing 2,819 polygons instead of 3,333. Fixed; all reported numbers come from the corrected run.
- **One region, one sensor, 60 chips.** Results reflect Khartoum and WorldView-3 only; no claims are made for other regions. 60 chips from 1,012 is small, although 3,307 polygons is enough for calibration statistics.
- **Imagery domain shift:** satellite rather than drone or aerial imagery, plus my 16→8-bit stretch. A different stretch would change the numbers.
- **Reference ambiguity:** SpaceNet's convention for compounds (outlining roofed structures versus whole walled plots) differs from OSM's. Some "fragments" may be reasonable separate structures that SpaceNet merged.
- **The binary event is harsh:** a fragment counts as fully wrong even though it marks a real building location. A mapper might treat it as "needs editing" rather than "false".
- **Simulated reviewer:** reference labels stand in for a human reviewer, so review time and effort per polygon are not modelled. Every review counts as equal cost.
- **Not done:** CoreML/ANE acceleration, the larger ViT-L model, fAIr's per-area fine-tuning, and any second evaluation region.

## 9. Next steps — proposed Milestone 3

**Goal:** turn "feasible in one city" into "measured across regions" by testing whether object-level confidence and calibration transfer.

1. **Add a second and third domain.**
   - The `hotosm/vhr-building-segmentation` **test split** gives in-distribution OAM imagery with OSM labels. Use a few hundred chips and note that OSM labels can be incomplete.
   - Add a second SpaceNet city (Paris or Shanghai) for the same sensor in a different place.
2. **Cross-region calibration test.** Fit Platt, isotonic and the feature model on region A and evaluate on region B. Report ECE, Brier and AUROC with spatial-cluster bootstrap CIs. This answers the key open question **[D]**: does calibration need local data every time?
3. **Richer, better-defined events.** Add a three-way outcome (correct / fragment-or-merge / background false alarm) and test whether the features can tell *fragments* from *background false alarms*. These need different mapper actions (merge versus delete).
4. **Unit of review.** Compare reviewing individual polygons with reviewing per-chip or per-task-square batches, using predicted batch precision from calibrated scores. That is closer to how HOT Tasking Manager and MapSwipe validation work.
5. **Pre-register the success criteria.** For example: the feature model beats raw AUROC with a CI excluding 0 on a held-out region, and calibrated ECE stays below 0.05 cross-region.

---

## Files created or modified

All files are inside `~/    Humanitarian-AI-Mapping.`. Nothing outside the folder was modified, apart from Claude's own memory note in `~/.claude/projects/…/memory/`.

| Path | Purpose |
|---|---|
| `REPORT_milestone2.md` | This report |
| `notes/phase1-3_findings.md` | Environment, model and dataset investigation notes |
| `notes/licences_and_independence.md` | Licence details (DINOv3, SpaceNet CC BY-SA, AGPL code) and the training-data overlap check |
| `scripts/download_spacenet_sample.py` | Reproducible download of N random Khartoum chips and labels (seed 42) |
| `scripts/run_inference.py` | ONNX inference through the unchanged upstream fAIr code path; writes GeoJSON, maps and timing/memory log |
| `scripts/evaluate.py` | Hungarian IoU matching, P/R/F1 at IoU 0.3/0.5/0.75, pixel IoU, false-positive breakdown |
| `scripts/analyze_confidence.py` | Spatially grouped out-of-fold calibration (temperature, Platt, isotonic, feature LR), ECE, Brier, AUROC, bootstrap CI, review-order simulation, figures |
| `scripts/make_overlay.py` | Visual sanity-check figure |
| `requirements-lock.txt` | Exact package versions in `.venv` |
| `.venv/`, `.pip-cache/` | Project-only Python environment and pip download cache |
| `models/dinov3s_buildings.onnx`, `models/DINOv3_LICENSE.md` | Model weights (DINOv3 License) and the licence copy |
| `data/khartoum/images/*.tif`, `labels/*.geojson`, `sample_manifest.json` | 60 SpaceNet chips, their labels, and the sample record (CC BY-SA 4.0) |
| `outputs/predictions/img*.geojson`, `img*_maps.npz` | Per-chip predictions, plus the probability map and instance labels |
| `outputs/khartoum_predictions.geojson`, `outputs/inference_log.json` | Merged predictions, and timing/memory figures |
| `outputs/eval/metrics.json`, `per_prediction.csv`, `per_chip.csv` | Evaluation results |
| `outputs/analysis/confidence_analysis.json`, `per_prediction_scores.csv`, `chip_spatial_groups.csv` | Calibration and review results |
| `outputs/figures/*.png` | Reliability diagram and histogram, review curves, overlays (imagery figures are CC BY-SA 4.0) |
| `upstream/fAIr-models`, `upstream/dinov3-hot` | Read-only clones of the upstream code (not modified) |

## Reproduce

```bash
cd "~/    Humanitarian-AI-Mapping."
.venv/bin/python scripts/download_spacenet_sample.py --n 60 --seed 42
.venv/bin/python scripts/run_inference.py
.venv/bin/python scripts/evaluate.py
.venv/bin/python scripts/analyze_confidence.py
.venv/bin/python scripts/make_overlay.py img1276 img1437
```

## Attribution

- Imagery and building labels: SpaceNet Partners, SpaceNet 2 Buildings (AOI_5 Khartoum), CC BY-SA 4.0. Changes made: 16→8-bit percentile stretch.
- Model: HOT fAIr `dinov3s-buildings`, which uses DINOv3 (Siméoni et al., 2025, arXiv:2508.10104) under the DINOv3 License.
- Decoder and post-processing recipe: kshitijrajsharma/dinov3-hot.
