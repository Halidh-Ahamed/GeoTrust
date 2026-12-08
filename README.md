# GeoTrust

**Evaluating cross-regional confidence calibration and human review prioritisation for AI-assisted building mapping**

GeoTrust is an independent student research project (B.Tech AI & DS; ₹0 budget; one laptop CPU). It tests whether
the per-polygon confidence of HOT fAIr's public `dinov3s-buildings` building model can be trusted as a probability,
whether a correction learned in one region carries over to another, and whether confidence can order what human
mappers check first. The model is used exactly as published: **no training, no changes to HOT/fAIr code, no paid
services.**

> **Status (2026-12-08):** Milestones 2 and 3 complete, including a single-rater human audit. Not peer reviewed.
> Paper: [`paper/GeoTrust_research_paper.md`](paper/GeoTrust_research_paper.md) ·
> Full report: [`REPORT_milestone3.md`](REPORT_milestone3.md)

## Research question

> When fAIr says a predicted building is "80 % confident", is it right about 80 % of the time? If not, can a
> correction fitted in one region be reused in another, how much local data does it need, and does confidence
> help decide which predictions a human should review first?

## Contributions

1. A **pre-registered**, spatially separated evaluation of confidence calibration for a humanitarian building
   mapping model across Khartoum, Paris, five HOT projects and a Mozambique sensitivity region.
2. A clear separation of **calibration** (do the numbers mean what they say?) from **ranking** (do they order
   errors usefully?), with evidence that the methods that fix one do not fix the other.
3. A few-shot analysis that reports uncertainty at each level of a nested spatial design instead of pooling
   dependent draws.
4. A blind, hash-before-unblinding **human audit** of geometric error categories (single rater).
5. Full **negative results**, deviations and a one-command deterministic reproduction.

## Architecture

```mermaid
flowchart LR
    D["Public imagery + reference outlines<br/>SpaceNet · HOT/OSM"] --> M["fAIr dinov3s-buildings<br/>(unchanged ONNX, CPU)"]
    M --> P["Polygons + confidence<br/>+ 10 features"]
    P --> X["Match to references<br/>IoU ≥ 0.5"]
    X --> S["Spatially separated<br/>calibration / evaluation"]
    S --> C["Calibrators<br/>Platt · isotonic · features"]
    C --> E["ECE · AUROC · review curves<br/>cluster bootstrap"]
    X --> A["Error categories<br/>→ human audit"]
```

More diagrams (inference, calibration, spatial design, review, audit): [`docs/diagrams/`](docs/diagrams/README.md).
Code layout: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Datasets and model

| Region | Source | Predicted polygons | Correct at IoU 0.5 | Role |
|---|---|---|---|---|
| Khartoum | SpaceNet 2 AOI_5, 60 chips | 3,307 | 22.2 % | Source / exploratory |
| Paris | SpaceNet 2 AOI_3, 100 chips | 2,187 | 24.9 % | **Confirmatory** |
| HOT clean five | fAIr HOT test split (Tajikistan, Peru, Eswatini, Japan, Philippines) | 2,805 | 24.0 % | Exploratory |
| Mozambique | HOT project 18515 | 958 | 52.5 % | Sensitivity only |

**Model:** fAIr `dinov3s-buildings` — frozen DINOv3 ViT-S/16 encoder (LVD-1689M) + UperNet-style decoder (mask,
boundary, distance), watershed instance separation; confidence = mean mask probability in the polygon. Catalogue
default parameters, onnxruntime on CPU.

## Main findings

Pre-registered criteria, Paris, calibration fitted on Khartoum:

| Criterion | Result |
|---|---|
| P1: transfer improves calibration | **Pass.** ECE 0.472 → 0.074 (difference −0.398 [−0.447, −0.347]) |
| P2: transfer is sufficient | **Fail.** Local recalibration reaches 0.031; gap 0.043 > 0.03 |
| P3: ≤ 100 local labels suffice in every strip | **Fail** ("none" up to 200) |
| P4: an 11-feature model ranks errors better | **No evidence.** Significantly worse (ΔAUROC −0.023 [−0.036, −0.006]) |
| P5: lowest-confidence-first beats random review | **Pass** — simulation on reference labels only |

![Reliability diagram, Paris](docs/figures/fig1_reliability_paris.png)

- Raw confidence is strongly over-confident everywhere (ECE 0.34–0.53).
- Platt scaling fixes calibration but **cannot change ranking** (it is monotone); review order is identical.
- Transfer is direction-dependent (Platt ECE 0.034–0.148 across six directions).

All figures with captions: [`docs/figures/`](docs/figures/README.md). Every result and its source file:
[`docs/EXPERIMENTS.md`](docs/EXPERIMENTS.md).

## Negative and unexpected findings

- Transferred calibration is **not sufficient** (P2), and P1 **does not hold at IoU 0.3**.
- **No sample size up to 200** met the few-shot target in every Paris strip (P3).
- The feature model **ranked worse** than raw confidence in 5 of 6 directions.
- On HOT, few-shot recalibration was **worse than no local data**, and good pooled calibration (ECE 0.034)
  **hides within-project ECE of 0.10–0.35**.
- One HOT project's (Peru) OSM labels appear **offset from the imagery by ≥ ~12 m** (post hoc diagnostic; not
  corrected).

## Human audit (single rater)

120 crops (40 per category, 40 per dataset), labelled blind by the author; labels hashed before the answer key was
read.

- **κ (geometric category → action vs human) = 0.4445, 95 % CI [0.3201, 0.56]**; S3 required ≥ 0.6 → **fail**.
- "Can't tell": 14 of 120. Worst case: κ 0.374 [0.267, 0.478].
- "Correct" held up (34 of 37 judgeable accepted); "background" often hid a real, badly outlined building.
- **There was one rater, so no inter-rater κ exists.**

## What GeoTrust does *not* claim

- That confidence-based review **reduces mapping workload** — review curves are simulations.
- That **any prediction can be accepted without review** — high confidence, calibrated or not, is not correctness.
- That results **generalise** beyond this model and these regions.

## Reproduce

```bash
bash scripts/reproduce_m3.sh verify
```

Checks the frozen-record hashes, runs 14 unit tests, re-runs every analysis from the committed per-polygon tables
and compares 30 result files with `outputs/m3/MANIFEST.sha256` (about 12 minutes on an Apple M4). Rebuilding from
public data (≈ 1 GB download): [`REPRODUCE.md`](REPRODUCE.md).

## Limitations

One model, four regions, few geographic replicates, a single human rater who is also the author, imperfect HOT
labels, and CIs that treat calibrators as fixed. Full list: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md).
Decisions and deviations: [`docs/RESEARCH_DECISIONS.md`](docs/RESEARCH_DECISIONS.md).

## Research integrity

- Pre-registration `notes/m3_preregistration.md` (SHA-256 `2bfc1e99…0432f0e4`), frozen before new data.
- Amendment 01 `notes/m3_amendment_01.md` (SHA-256 `606dc2e5…3f031668f`), frozen before any outcome analysis.
- Only P1–P5 are confirmatory; everything else is exploratory, sensitivity or post hoc, and labelled so.
- No AI system labelled any audit crop.

## Licences and data

Datasets and model weights are **not** in this repository; scripts download them.

| Component | Licence | Attribution |
|---|---|---|
| SpaceNet 2 imagery and labels | CC BY-SA 4.0 | SpaceNet Partners; Van Etten et al. (2018), arXiv:1807.01232 |
| HOT imagery (OpenAerialMap) | CC BY 4.0 | OpenAerialMap contributors |
| HOT labels (OpenStreetMap) | ODbL 1.0 | © OpenStreetMap contributors |
| `dinov3s_buildings.onnx` | DINOv3 License (Meta) | Siméoni et al. (2025), arXiv:2508.10104; text in `models/DINOv3_LICENSE.md` |
| fAIr-models | AGPL-3.0 | Not copied or imported; only default parameter values reproduced |
| dinov3-hot | README states Apache-2.0; the repository has no LICENSE file (checked at `dee030e`). Licensing status not independently verified | Imported at run time from your own clone; never copied |

**GeoTrust's licences:** original code (`src/`, `scripts/`, `tests/`) — **MIT** ([`LICENSE`](LICENSE)); paper,
docs, reports and our own plots — **CC BY 4.0** ([`LICENSES/CC-BY-4.0.txt`](LICENSES/CC-BY-4.0.txt)). Third-party
material keeps its own licence: two older figures show imagery (CC BY-SA 4.0 / CC BY 4.0 + ODbL). The per-prediction
result tables are derived from SpaceNet and OpenStreetMap data; our MIT and CC BY 4.0 licences do not cover them and
no additional licence is granted by us. Path-by-path map: [`LICENSING.md`](LICENSING.md).

The 120 audit crop images and the Milestone 2 prediction outlines (`outputs/khartoum_predictions.geojson`) are
**not included**; the audit labels, key and results are.

## Repository structure

```
paper/                     research paper
docs/                      architecture, methodology, experiments, limitations, licensing, decisions,
  diagrams/                editable Mermaid diagrams
  figures/                 publication figures + captions
REPORT_milestone2.md       Milestone 2 report (Khartoum pilot; frozen)
REPORT_milestone3.md       Milestone 3 report (cross-region study)
REPRODUCE.md               reproduction guide
notes/                     plan, pre-registration and Amendment 01 (frozen, with SHA-256), licence checks
src/hcal/                  library: inference adapter, matching, spatial design, calibrators, metrics
scripts/                   download, inference, experiments, audit, figures, reproduce_m3.sh
tests/                     unit tests
outputs/                   Milestone 2 outputs (top level) and Milestone 3 outputs (outputs/m3/)
```

## Citation

See [`CITATION.cff`](CITATION.cff).

```
Halidh Ahamed M (2026). GeoTrust: Evaluating Cross-Regional Confidence Calibration and Human Review
Prioritisation for AI-Assisted Building Mapping. Research report and code, version m3-complete.
```

## Acknowledgements

HOT and the fAIr team for the public model and dataset; SpaceNet Partners; OpenAerialMap and OpenStreetMap
contributors; Meta for DINOv3. Analysis was carried out with an AI assistant (Claude) under the author's direction;
all human-judgement steps, including the audit labels, were done by the author.
