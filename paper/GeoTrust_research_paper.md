# GeoTrust: Evaluating Cross-Regional Confidence Calibration and Human Review Prioritisation for AI-Assisted Building Mapping

**Author:** Halidh Ahamed M (B.Tech Artificial Intelligence and Data Science). Analysis code and drafting were executed with an AI assistant (Claude) under the author's direction; all human audit labels were produced by the author.

**Status:** research report, not peer reviewed. Version of 2026-12-08, repository tag `m3-complete`.

**Licence:** this paper is licensed under CC BY 4.0. Code: MIT. Third-party data and data-derived result tables keep their source terms; no additional licence is granted by us for them (see `LICENSING.md`).

**Pre-registration:** `notes/m3_preregistration.md` (SHA-256 `2bfc1e99…0432f0e4`) and Amendment 01 `notes/m3_amendment_01.md` (SHA-256 `606dc2e5…3f031668f`), both frozen before any outcome analysis and unchanged since.

---

## Abstract

AI-assisted building mapping tools such as HOT's fAIr attach a confidence score to every predicted building polygon. Whether that score can be read as a probability, and whether a calibration learned in one region carries over to another, matters for how mappers are asked to review predictions. We evaluated the fAIr `dinov3s-buildings` model (a frozen DINOv3 ViT-S/16 encoder with a UperNet-style decoder), unchanged, on four regions: Khartoum and Paris (SpaceNet 2), five HOT test projects (OpenStreetMap labels) and a Mozambique sensitivity region. A polygon counted as correct when it matched a reference building at IoU ≥ 0.5. The analysis plan, including five confirmatory criteria on Paris, was pre-registered; a spatial-partition amendment was approved and frozen before outcomes were computed.

Raw confidence was strongly over-confident in every region (expected calibration error, ECE, 0.34–0.53). Platt scaling fitted on Khartoum reduced Paris ECE from 0.472 to 0.074 (difference −0.398, 95 % CI [−0.447, −0.347]; P1 pass), but did not reach the pre-registered sufficiency level (ECE ≤ 0.05 and within 0.03 of local recalibration, which reached 0.031; P2 fail). Few-shot local recalibration did not meet the pre-registered worst-strip rule at any sample size up to 200 polygons (P3 fail). An 11-feature model ranked errors significantly *worse* than raw confidence (ΔAUROC −0.023 [−0.036, −0.006]; P4, no evidence of improvement). Reviewing lowest-confidence polygons first found more errors than random order in a simulation on reference labels (P5 pass), but because 75 % of Paris predictions were incorrect, random review is already productive. Exploratory analyses showed that transfer is direction-dependent, that good pooled calibration on HOT hides within-project ECE of 0.10–0.35, and that one HOT project's labels appear offset from the imagery by at least about 12 m. In a single-rater human audit of 120 crops, agreement between the geometric error categories and the human's recommended action was κ = 0.4445 (95 % CI [0.3201, 0.56]), below the pre-registered 0.6 (S3 fail). No inter-rater κ exists. We conclude that, for this model and these regions, region-transferred calibration reduces but does not remove over-confidence, local labelled data remains necessary, and confidence scores, calibrated or not, do not justify accepting any prediction without human review. We make no claim about reductions in mapping workload.

---

## 1. Introduction

Humanitarian mapping increasingly uses machine-learning models to propose building footprints that volunteers then accept, correct or delete. HOT's fAIr platform does this with locally fine-tuned segmentation models, and each predicted polygon carries a `confidence` value. Two practical questions follow from that design.

1. **Is the confidence a probability?** If a polygon says 0.8, are about 80 % of such polygons correct? If not, can it be recalibrated, and does a calibration learned in one region hold in another?
2. **Can confidence decide what a human looks at first?** If low-confidence polygons are more often wrong, a review queue ordered by confidence should surface errors earlier.

These are different questions. Calibration is about whether the numbers mean what they say; ranking is about whether they order polygons usefully. A monotone recalibration (such as Platt scaling) can fix the first without changing the second at all. This study keeps the two apart throughout.

A pilot on Khartoum (Milestone 2 of this project) found that fAIr confidence ranked errors reasonably (AUROC 0.758) but was badly over-confident (ECE 0.527), and that recalibration with local labels brought ECE to about 0.03. The present study asks whether that recalibration transfers across regions, how much local data it needs, whether additional polygon features improve ranking, and whether simple geometric error categories match what a human mapper would do.

**Scope.** We evaluate one model, with its catalogue default parameters, on four regions. We do not modify the model or any HOT software, and we do not measure mapper time or workload.

## 2. Background and related work

**Calibration of classifiers.** A classifier is calibrated when, among cases assigned probability *p*, a fraction *p* are positive. Platt scaling fits a logistic function to the classifier score (Platt, 1999); isotonic regression fits a monotone step function (Zadrozny & Elkan, 2002); both were compared across learning algorithms by Niculescu-Mizil and Caruana (2005). Guo et al. (2017) showed that modern neural networks are often over-confident and popularised temperature scaling and the expected calibration error (ECE). ECE with binning is widely used but sensitive to the binning scheme (Naeini et al., 2015); we therefore report equal-width and equal-mass ECE and the Brier score (Brier, 1950) with its reliability component.

**Calibration under distribution shift.** Ovadia et al. (2019) found that calibration typically degrades under dataset shift and that post-hoc calibration fitted on in-distribution data does not protect against it. A new geographic region is a form of shift (different buildings, imagery, sensors and labelling practice).

**Spatial validation.** Random train/test splits of spatially autocorrelated data overstate predictive performance; blocked or spatially separated validation is recommended (Roberts et al., 2017; Ploton et al., 2020). Our design separates calibration and evaluation data by a spatial buffer.

**Building extraction data and models.** SpaceNet provides satellite imagery with expert-drawn building footprints for several cities (Van Etten et al., 2018). The fAIr model studied here uses a DINOv3 self-supervised vision backbone (Siméoni et al., 2025) with a UperNet-style decoder (Xiao et al., 2018), trained on HOT's OpenAerialMap imagery with OpenStreetMap labels.

**Agreement statistics.** Cohen's κ (Cohen, 1960) measures agreement between two categorical labellings beyond chance. Here it measures agreement between a geometric rule and one human, not between two humans.

## 3. Research gap

We found no published evaluation, for fAIr or comparable humanitarian building-mapping tools, that (a) tests whether per-polygon confidence is calibrated, (b) tests whether a calibration transfers between regions under spatially separated evaluation, (c) quantifies how much local data recalibration needs, and (d) separates calibration from review ranking, with criteria fixed before results were seen. This is a statement about what we found, not a systematic review; a broader literature search may reveal related work.

## 4. Research questions and hypotheses

**RQ1.** Does a calibration map fitted on one region improve calibration in another region? Is it sufficient?
**RQ2.** How many local labelled polygons does recalibration need?
**RQ3.** Do additional polygon features rank errors better than raw confidence?
**RQ4.** Does lowest-confidence-first review find errors faster than random order (in simulation)?
**RQ5.** Do simple geometric error categories correspond to the action a human mapper would take?

**Confirmatory criteria** (Paris only; primary pair Khartoum → Paris; fixed in the pre-registration, P3 as tightened by Amendment 01):

| | Criterion |
|---|---|
| P1 | ECE(Platt K→P) < ECE(raw), with the 95 % CI of the difference excluding 0 |
| P2 | ECE(Platt K→P) ≤ 0.05 **and** ECE(Platt K→P) − ECE(local Platt) ≤ 0.03 |
| P3 | Smallest n ∈ {25, 50, 100, 200} at which source Platt + local intercept has median ECE ≤ 0.05 and 97.5th percentile ≤ 0.08 over 40 draws **in each** of the 3 west→east Paris strips; success if n ≤ 100 |
| P4 | AUROC(feature model K→P) − AUROC(raw) > 0 with 95 % CI excluding 0; otherwise "no evidence of improvement" |
| P5 | Lowest-raw-confidence-first finds more errors at 10 % and 25 % of the queue than the 97.5th percentile of random order |

**Exploratory criteria:** S1 (other transfer directions, HOT), S2 (raw confidence separates fragment-or-merge from background errors: AUROC lower CI > 0.5), S3 (geometric categories stand for mapper actions: κ ≥ 0.6 with lower CI ≥ 0.4, and < 15 % of polygons change category under threshold variants), S4 (Mozambique compared with HOT; any reversal flagged).

Only P1–P5 are confirmatory. Everything else is exploratory, and analyses added after results were seen are labelled post hoc.

## 5. Model architecture

The model is fAIr's `dinov3s-buildings`, distributed as a single ONNX file (`dinov3s_buildings.onnx`, SHA-256 `9a28e284…c25e9043`).

- **Encoder:** DINOv3 ViT-S/16 pretrained on the LVD-1689M web-image corpus, frozen.
- **Decoder:** UperNet-style, trained by HOT on `hotosm/vhr-building-segmentation` (OpenAerialMap imagery, OSM labels), with three output maps: building mask probability, boundary and distance.
- **Post-processing (upstream `dinov3-hot` code, imported unchanged):** sliding-window inference (stride 256), watershed instance separation on the distance map, vectorisation, simplification and regularisation, with the fAIr catalogue defaults (e.g. confidence threshold 0.4371, minimum area 2.65 m²).
- **Confidence:** the mean mask probability inside each watershed instance.
- **Features** (for the feature model): confidence, log area, number of vertices, standard deviation, minimum and 10th percentile of mask probability, share of pixels above 0.9, mean boundary score, maximum and mean distance score, log pixel count.

Inference ran on a laptop CPU (Apple M4) with onnxruntime. See `docs/diagrams/02_fair_inference.mmd`.

## 6. Datasets and regions

| Region | Source | Spatial units | Usable polygons (excluded) | Share correct at IoU 0.5 | Role |
|---|---|---|---|---|---|
| Khartoum (K) | SpaceNet 2 AOI_5, 60 chips | 42 cells of 1 km | 3,307 (26) | 0.222 | Source; exploratory destination |
| Paris (P) | SpaceNet 2 AOI_3, 100 chips, 1,566 references | 48 cells of 1 km | 2,187 (6) | 0.249 | **Confirmatory destination** |
| HOT clean five (H) | fAIr HOT test split: Tajikistan, Peru, Eswatini, Japan, Philippines | 33 blocks of 4×4 tiles | 2,805 (10) | 0.240 | Exploratory |
| Mozambique (M) | HOT project 18515 | 8 blocks | 958 (8) | 0.525 | Sensitivity only |

Khartoum is geographically independent of the model's training data: queries against all 72,363 training, validation and test tiles found none within roughly 1,000 km. The HOT projects are from the model's own *test* split, so they are held out from training but come from the same labelling programme. Mozambique lies about 4–8 km from a project used in training, which is consistent with its much higher accuracy; it is therefore used only as a sensitivity check. Polygons were excluded only when their instance statistics could not be read.

Detection accuracy (descriptive) was low out of region: object F1 at IoU 0.5 was 0.281 (Khartoum), 0.289 (Paris), 0.231 (HOT) and 0.562 (Mozambique).

## 7. Experimental methodology

- **Event.** y = 1 if a predicted polygon is matched to a reference building by Hungarian one-to-one assignment at IoU ≥ 0.5; else 0. IoU 0.3 and 0.75 were pre-registered as sensitivity analyses only.
- **E1, within-region baseline.** Calibrators fitted on spatially separated local data (cross-fitted over strips for K and P; partition 0 for H and M).
- **E2, transfer.** Calibrators fitted on all polygons of the source region and evaluated on the destination. Destination labels were never used for fitting or model selection. Directions: K→P (confirmatory), P→K, K→H, P→H, H→K, H→P; transfers involving M as sensitivity.
- **E3, few-shot.** Cell-clustered local samples of n ∈ {25, 50, 100, 200} polygons, 40 draws per strip and n; methods: local Platt, source Platt + local intercept, source feature model + local intercept, local isotonic.
- **E4, review order.** Simulated review queues ordered by raw confidence, Platt score, feature-model score, random order (1,000 shuffles) and an oracle; errors found at 5, 10, 25 and 50 % of the queue.
- **E5, error categories.** Each prediction is classed, in order, as correct (TP at IoU 0.5), merge (≥ 2 references each ≥ 50 % inside it), fragment (≥ 50 % of its area inside references), background (< 20 % inside references) or ambiguous, with four threshold variants as sensitivity.

A Khartoum regression check reproduced the pilot results exactly before any new region was run.

## 8. Spatial validation

The pre-registered partition drew 50 % of cells at random for evaluation and discarded every calibration cell touching an evaluation cell (Chebyshev distance < 2). The pre-run check showed this left **0 calibration polygons in Paris** in all five partitions. Rather than weaken the buffer, Amendment 01 replaced the partition for Khartoum and Paris with **three balanced strips** (contiguous groups of grid columns with near-equal polygon counts). Each strip in turn is evaluated; its calibration pool is the other strips minus every cell within distance 1. West→east is primary; south→north is a robustness check never pooled with it. HOT and Mozambique keep the pre-registered random-block partitions, with partition 0 as the analysis set and partitions 1–4 only as few-shot sensitivity.

The amendment was approved by the author and frozen (SHA-256 recorded) before any calibration or outcome metric was computed. Amendment 01 §6 records exactly what Paris information existed and was seen at that point. A counts-only separation check then confirmed that all 22 partitions satisfy the buffer, independently confirmed by brute-force distance computation. See `docs/diagrams/04_spatial_evaluation.mmd`.

Because three strips give only three geographic replicates, few-shot uncertainty is reported at each level of the nested design (strip → draw) and no confidence interval is computed from three strips.

## 9. Calibration methods and metrics

| Method | Definition |
|---|---|
| Raw | fAIr confidence |
| Platt | Logistic regression (C = 10⁶) on logit(confidence) |
| Isotonic | Isotonic regression on confidence, clipped to [0, 1] |
| Temperature | One-parameter logit scaling, no bias term (reported, not used in criteria) |
| Feature model | Standardised 11 features + logistic regression (C = 1) |
| Local intercept | Source model's logit kept as offset; only an additive intercept fitted on local data |

**Calibration** is measured by ECE with 10 equal-width bins (primary), ECE with 10 equal-mass bins, and the Brier score with its reliability term. **Ranking** is measured by AUROC (correct vs incorrect). Confidence intervals are 95 % paired cluster-bootstrap intervals over spatial units (2,000 resamples, seed 0; stratified by project for HOT). They capture evaluation-sample uncertainty and treat fitted calibrators as fixed.

## 10. Human audit methodology

The pre-registered audit (120 crops across four categories) was revised in Amendment 01 §7 to 120 crops drawn only from the three categories that map to a mapper action, balanced 40 per category and 40 per dataset (Khartoum, Paris, HOT): correct → accept, fragment-or-merge → edit, background → delete. Crops showed imagery and the predicted outline only; the category and reference outlines were stored in a separate answer key.

The protocol (Amendment 01 §7a) specified two independent raters with consensus. No second rater was available, so the author declared the pre-specified **single-rater fallback** on 2026-12-08 at 10:04 UTC before labelling. The author labelled every crop as accept, edit, delete or can't tell, using an offline page built only from the crop images. The completed label file was hashed (SHA-256 `16c47daa…83dc0bb`) and stored read-only **before** the answer key was read. The AI assistant did not label any crop. One deviation from strict key isolation is recorded: the key file's header line (column names only, no rows) was printed once while testing the analysis script.

S3 is evaluated with κ(geometric category → action, human label), excluding "can't tell", with a stratified bootstrap CI, and a worst-case sensitivity analysis counting "can't tell" as disagreement. S3 would be "not assessable" if more than 20 % of crops were "can't tell". **With one rater, no inter-rater reliability can be estimated, and disagreement between rule and human cannot be attributed to the rule, to reference-label errors or to the rater.** See `docs/diagrams/06_human_audit.mmd`.

## 11. Results

### 11.1 Confirmatory results (Paris)

| Criterion | Result | Verdict |
|---|---|---|
| P1 | Platt K→P ECE 0.074 vs raw 0.472; difference −0.398 [−0.447, −0.347] | **Pass** |
| P2 | Platt K→P ECE 0.074 [0.050, 0.099]; local cross-fitted Platt 0.031; gap 0.043 | **Fail** |
| P3 | No n ≤ 200 meets the rule in every strip. At n = 100 all strip medians are ≤ 0.05 (0.045, 0.041, 0.041) but the 97.5th percentiles are 0.112, 0.102, 0.105; at n = 200 only one strip passes | **Fail ("none")** |
| P4 | ΔAUROC (features − raw) −0.023 [−0.036, −0.006] | **No evidence of improvement** (significantly worse) |
| P5 | Errors found at 10 %: 218 vs random 97.5th percentile 176; at 25 %: 535 vs 430 | **Pass** (simulation only) |

Raw confidence on Paris averaged about 0.75 while about 25 % of polygons were correct (Figure 1, `docs/figures/fig1_reliability_paris.png`). Khartoum-fitted Platt removed most of this over-confidence but under-stated accuracy for scores between 0.3 and 0.5; its ECE per west→east strip was 0.056, 0.096 and 0.075. Secondary metrics agreed: Brier score 0.382 (raw) vs 0.164 (Platt K→P), reliability term 0.225 vs 0.009.

In the few-shot experiment (Figure 3), a local intercept update fixed the typical draw by n = 100, but some cell-clustered samples of 100–200 polygons from atypical parts of the city still calibrated poorly. The south→north robustness orientation also gave "none". In the smallest Paris pool, n = 200 draws overlapped substantially (mean Jaccard 0.34), so the spread of draws understates the variability of a genuinely new sample.

Platt is monotone, so it cannot change ranking: Kendall τ between raw and Platt orders was 1.000 and review curves were identical. The feature model calibrated comparably (ECE 0.067) but ranked worse (Figure 8). For review order (Figure 4), the first 10 % of the lowest-confidence queue found 218 of a maximum possible 219 errors; by 50 % of the queue the gap to the oracle was large (979 vs 1,094).

**IoU sensitivity (pre-registered, not part of any verdict).** At IoU 0.3, about 48 % of Paris polygons count as correct and Khartoum-fitted Platt reduced ECE only from 0.241 to 0.202, with a difference CI of [−0.101, +0.019] that includes 0. **P1 is therefore not robust to a looser match definition.** At IoU 0.75 only 1.3 % are correct and ECE is uninformative.

### 11.2 Exploratory results

**Transfer in all directions (S1; Figures 2 and 6).**

| Direction | Raw | Platt | Feature model | Local Platt (destination) | ΔAUROC features − raw |
|---|---|---|---|---|---|
| K→P (confirmatory) | 0.472 | 0.074 | 0.067 | 0.031 | −0.023 [−0.036, −0.006] |
| P→K | 0.527 | 0.094 [0.054, 0.133] | 0.069 | 0.040 | −0.014 [−0.022, −0.005] |
| K→H | 0.531 | 0.034 [0.018, 0.100] | 0.059 | 0.041 | −0.087 [−0.126, −0.059] |
| P→H | 0.531 | 0.148 [0.082, 0.217] | 0.093 | 0.041 | +0.010 [−0.020, 0.034] |
| H→K | 0.527 | 0.037 [0.013, 0.085] | 0.087 | 0.040 | −0.046 [−0.063, −0.029] |
| H→P | 0.472 | 0.104 [0.078, 0.129] | 0.094 | 0.031 | −0.023 [−0.044, −0.001] |

Transfer was asymmetric and direction-dependent. The feature model never ranked reliably better than raw confidence (significantly worse in 5 of 6 directions). Temperature scaling stayed poor (ECE 0.24–0.31) because it has no bias term.

**Few-shot outside Paris.** In P→K, one Khartoum strip stayed near ECE 0.15 for every n and method, and even its own full local Platt gave 0.144: a geographic outlier, not a sample-size problem. For K→H and P→H, few-shot ECE (0.17–0.24) was far worse than transferring the full source calibration, because clustered draws of 25–200 polygons covered only 1–2 of the 5 HOT projects.

**HOT per project (Figure 7).** The pooled K→H ECE of 0.034 hid within-project ECE of 0.099–0.346, because over- and under-confident projects cancel when pooled. Project accuracy ranged from 1.8 % (Peru) to 63 % (Tajikistan). In leave-one-project-out recalibration (pre-declared in Amendment 01 §5), held-out-project Platt ECE ranged from 0.057 to 0.415. *The per-project breakdown of transfer ECE was added during verification and is post hoc.*

**HOT label offset (post hoc diagnostic).** Peru's very low accuracy prompted a check: shifting the rasterised OSM references by up to ±40 px against the predictions found every Peru block's best shift at the edge of the search window, implying an offset of at least about 12 m, and about 4 m in half of the Eswatini blocks. We interpret this as a likely label–imagery misregistration (a hypothesis, not proven). It was not corrected in any analysis, because that would be an unregistered change.

**Error categories (S2).** Raw confidence separated fragment-or-merge from background errors: AUROC 0.745 [0.688, 0.801] (Paris), 0.759 [0.723, 0.787] (Khartoum), 0.629 [0.605, 0.647] (HOT); S2 passes, weakly on HOT. Category assignment changed for at most 13.0 % of polygons under threshold variants.

**Mozambique (S4).** Raw ECE was lower (0.339) with a base rate near 0.5. K→M Platt ECE was 0.087 and H→M 0.150, which weakens the impression of good transfer into HOT; this is flagged.

### 11.3 Human audit (S3, single rater)

| Quantity | Value |
|---|---|
| Crops | 120 (40 per category, 40 per dataset) |
| "Can't tell" | 14 (11.7 %); S3 assessable |
| **Primary κ (geometry → action vs human)** | **0.4445, 95 % CI [0.3201, 0.56]** on 106 crops; raw agreement 63.2 % |
| Worst case ("can't tell" = disagreement) | κ 0.374 [0.267, 0.478] |
| Per dataset (descriptive) | Khartoum 0.548, Paris 0.323, HOT 0.483 |
| Threshold stability | max 13.0 % of polygons change category (< 15 %) |
| **S3 verdict** | **Fail** (κ < 0.6 and lower CI < 0.4) |
| **Inter-rater κ** | **Does not exist (single rater)** |

Confusion matrix (rows: geometric category → action; columns: human label; Figure 5):

| | accept | edit | delete | can't tell |
|---|---|---|---|---|
| correct → accept | 34 | 3 | 0 | 3 |
| fragment/merge → edit | 14 | 18 | 3 | 5 |
| background → delete | 3 | 16 | 15 | 6 |

Post hoc breakdown: "correct" was confirmed for 34 of 37 judgeable crops (92 %). "Background" was the weakest category: only 15 of 34 judgeable crops were labelled delete, and 16 were labelled edit, i.e. the human saw a real building poorly covered by the outline (most marked in Paris). Of 35 judgeable fragment-or-merge crops, 14 were labelled accept (10 fragments, 4 merges), suggesting the IoU < 0.5 rule is stricter than a mapper's sense of "good enough". All 8 Peru crops were marked "can't tell". These patterns are post hoc and, with one rater, cannot be separated from rater error.

## 12. Discussion

**Calibration transfers partly, but not enough.** A calibration map from another city removes most of the gross over-confidence in this model's scores (P1), but leaves a residual error well above what local data achieves (P2), and the improvement disappears under a looser IoU definition. A practical reading is that scores from this model, in a new region, should not be presented to mappers as probabilities without local reference data.

**Local data needs more than a typical draw suggests.** A few hundred locally labelled polygons fixed the typical case, but the worst strip did not reach the target by n = 200 (P3). Geographic heterogeneity within a city, and between HOT projects, is the main obstacle, not sample size alone.

**Calibration is not ranking.** Platt scaling, the method that passes P1, cannot change which polygon is reviewed first. The feature model, the method that could change ranking, made it worse (P4). Raw confidence already contains useful ranking signal (P5), especially at the very low end of the queue.

**Why high-confidence predictions still need review.** Even after recalibration, a high score means "more often correct than a low score", not "correct". In Paris, the highest raw-confidence bin was still wrong about a third of the time (Figure 1); pooled calibration on HOT hid projects where calibrated scores were off by up to 0.35; and the audit showed that the geometric definition of "correct" and a human's judgement disagree on a substantial share of polygons. Calibrated scores can inform *how much* review a batch needs; they do not license automatic acceptance. Nothing in this study supports accepting any prediction without human review.

**Error categories are a partial proxy.** "Correct" matched the human well, but "background" often hid a real, badly outlined building. The categories should not stand in for mapper actions on their own (S3 fail).

**What this does not show.** Review curves are simulations on reference labels; they do not measure time, effort or the quality of human edits, and we make no claim of reduced humanitarian mapping workload.

## 13. Limitations

- **One model, four regions.** Results apply to `dinov3s-buildings` with catalogue defaults on these regions and may not hold for other models, fine-tuned local models or production thresholds.
- **Few geographic replicates.** Three strips per orientation and five HOT projects; between-area variability is large and poorly estimated.
- **Single rater.** No inter-rater reliability; rule error, reference-label error and rater error are confounded. The rater is also the study author.
- **Reference-label quality.** HOT OSM labels include an apparent misregistration (Peru, partly Eswatini) that inflates errors; it was not corrected.
- **IoU dependence.** P1 does not hold at IoU 0.3.
- **Bootstrap scope.** CIs treat calibrators as fixed and cover evaluation-sample uncertainty only; HOT CIs are conditional on the five projects.
- **Design change.** The spatial partition was amended after a pre-run feasibility check; the amendment was frozen before outcomes, and the exact information available at the time is documented, but readers should weigh it.
- **Blindness.** Paris accuracy metrics were computed (not displayed) before the amendment was frozen, and three chip-level TP counts were seen while drafting it. The audit key's header line was printed once.
- **Small Paris sample.** 100 chips; Khartoum 60 chips.
- **Detection accuracy is low out of region**, so calibration is studied on a predominantly incorrect population (75–78 % errors).

## 14. Ethics

- **Human oversight.** The study is framed to support, not replace, human review. We explicitly do not recommend auto-accepting high-confidence predictions.
- **No workload claims.** We do not claim time or effort savings for humanitarian mappers.
- **Human labels.** All audit labels were produced by the author; none were generated or altered by an AI system. The labels were hashed before the answer key was read and are preserved read-only.
- **Data and licences.** We used openly licensed data (SpaceNet, CC BY-SA 4.0; HOT/OpenAerialMap imagery, CC BY 4.0; OSM labels, ODbL) and the model under the DINOv3 License. Datasets and model weights are not redistributed. No personal data were collected.
- **Upstream respect.** No HOT repository was modified; upstream code is imported at run time from local clones.
- **Cost.** The study ran on a personal laptop at zero monetary cost, which limits scale but shows the evaluation is reproducible without special infrastructure.

## 15. Conclusion

For the fAIr `dinov3s-buildings` model evaluated in Khartoum, Paris and five HOT test projects, raw per-polygon confidence is strongly over-confident. Calibration learned in another region reduces this substantially but not sufficiently, the improvement is not robust to the match definition, and few-shot local recalibration did not meet our pre-registered worst-case target with up to 200 polygons. Raw confidence carries useful ranking signal that a richer feature model did not improve. Simple geometric error categories agree only moderately with one human's recommended actions. These results argue for local reference data, for reporting calibration and ranking separately, and for keeping every prediction, including high-confidence ones, under human review.

## 16. Reproducibility

All analyses are deterministic. `bash scripts/reproduce_m3.sh verify` re-checks the frozen hashes, runs 14 unit tests, re-runs every analysis stage and the audit analysis, and compares 30 result files against `outputs/m3/MANIFEST.sha256`. Datasets and model weights are downloaded by scripts and are not in the repository. See `REPRODUCE.md`.

## References

Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly Weather Review*, 78(1), 1–3.

Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37–46.

Guo, C., Pleiss, G., Sun, Y., & Weinberger, K. Q. (2017). On calibration of modern neural networks. In *Proceedings of the 34th International Conference on Machine Learning (ICML)*, PMLR 70, 1321–1330.

Naeini, M. P., Cooper, G. F., & Hauskrecht, M. (2015). Obtaining well calibrated probabilities using Bayesian binning. In *Proceedings of the AAAI Conference on Artificial Intelligence*, 29(1). https://doi.org/10.1609/aaai.v29i1.9602

Niculescu-Mizil, A., & Caruana, R. (2005). Predicting good probabilities with supervised learning. In *Proceedings of the 22nd International Conference on Machine Learning (ICML)*, 625–632.

Ovadia, Y., Fertig, E., Ren, J., Nado, Z., Sculley, D., Nowozin, S., Dillon, J., Lakshminarayanan, B., & Snoek, J. (2019). Can you trust your model's uncertainty? Evaluating predictive uncertainty under dataset shift. In *Advances in Neural Information Processing Systems 32 (NeurIPS)*. arXiv:1906.02530.

Platt, J. C. (1999). Probabilistic outputs for support vector machines and comparisons to regularized likelihood methods. In A. Smola, P. Bartlett, B. Schölkopf, & D. Schuurmans (Eds.), *Advances in Large Margin Classifiers* (pp. 61–74). MIT Press.

Ploton, P., Mortier, F., Réjou-Méchain, M., et al. (2020). Spatial validation reveals poor predictive performance of large-scale ecological mapping models. *Nature Communications*, 11, 4540. https://doi.org/10.1038/s41467-020-18321-y

Roberts, D. R., Bahn, V., Ciuti, S., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929. https://doi.org/10.1111/ecog.02881

Siméoni, O., et al. (2025). DINOv3. arXiv:2508.10104.

Van Etten, A., Lindenbaum, D., & Bacastow, T. M. (2018). SpaceNet: A remote sensing dataset and challenge series. arXiv:1807.01232.

Xiao, T., Liu, Y., Zhou, B., Jiang, Y., & Sun, J. (2018). Unified perceptual parsing for scene understanding. In *Proceedings of the European Conference on Computer Vision (ECCV)*, 418–434. arXiv:1807.10221.

Zadrozny, B., & Elkan, C. (2002). Transforming classifier scores into accurate multiclass probability estimates. In *Proceedings of the 8th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining*, 694–699.

**Software and data sources (not peer-reviewed literature)**

- HOT fAIr models: https://github.com/hotosm/fAIr-models (AGPL-3.0), commit `93a233b`.
- dinov3-hot recipe code: https://github.com/kshitijrajsharma/dinov3-hot, commit `dee030e` (README states Apache-2.0; no LICENSE file in the repository).
- Model weights: https://huggingface.co/kshitijrajsharma/dinov3-hot-buildings (DINOv3 License).
- HOT training/test data: https://huggingface.co/datasets/hotosm/vhr-building-segmentation (imagery CC BY 4.0 via OpenAerialMap; labels ODbL, © OpenStreetMap contributors).
- SpaceNet 2: https://spacenet.ai/spacenet-buildings-dataset-v2/ (CC BY-SA 4.0).
