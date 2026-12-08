# GeoTrust: confidence calibration and review prioritisation for AI-assisted building mapping

GeoTrust is an independent student research project (B.Tech AI & DS, ₹0 budget, one MacBook Air M4). It asks a practical question about AI-assisted humanitarian mapping:

> When the HOT fAIr building model says it is "90 % confident", how often is it right? Can that confidence be corrected, can the correction be moved from one region to another, and can it tell human mappers which predictions to check first?

It uses HOT fAIr's public `dinov3s-buildings` model as is. **No model training, no changes to HOT/fAIr code, no paid services.**

> **Status (2026-12-08):** Milestones 2 and 3 are complete except for one human step. The Milestone 3 human audit (120 crops, single rater) is waiting for labels. Until it is done, criterion S3 is reported as *pending*. See [`REPORT_milestone3.md`](REPORT_milestone3.md) §5.

## Key findings

**Milestone 2: Khartoum, 60 SpaceNet chips.**
- The model's raw confidence is badly over-confident: ECE 0.53.
- Platt or isotonic recalibration fixes this within the region (ECE about 0.03).
- Lowest-confidence-first review finds errors faster than random review.

**Milestone 3: transfer across regions.** Pre-registered; Paris is confirmatory.

| Criterion | Result |
|---|---|
| P1: Khartoum's calibration improves Paris | **Pass** (ECE 0.472 → 0.074). Not robust at IoU 0.3. |
| P2: that transfer is enough on its own | **Fail**. Paris needs local data. |
| P3: ≤ 100 local labels fix it in every strip | **Fail** ("none" up to 200) |
| P4: an 11-feature model ranks errors better than raw confidence | **No evidence**. Significantly worse. |
| P5: lowest-confidence-first finds errors faster than random | **Pass** (simulation only) |
| S2: error types separable by confidence | Pass (exploratory) |
| S3: geometric error categories match a human's judgement | **Pending the human audit** |
| S4: Mozambique check | Weakens the HOT transfer conclusion |

**Unexpected finding.** In one HOT project (Peru), OSM labels are offset from the imagery by at least about 12 m. Pooled HOT calibration hides large per-project miscalibration.

**What GeoTrust does *not* claim.**
- That confidence-based review reduces real mapping workload.
- That any prediction can be accepted without review.
- That results generalise beyond this model and these four regions.

## Repository layout

```
README.md                  this file
REPRODUCE.md               step-by-step reproduction (verify-only or full)
REPORT_milestone2.md       Milestone 2 report (frozen)
REPORT_milestone3.md       Milestone 3 report (cross-region transfer)
notes/                     plan, pre-registration (frozen + SHA-256), Amendment 01 (frozen + SHA-256),
                           licence and data-independence checks, phase notes
src/hcal/                  library: inference wrapper, matching rules, spatial partitions, calibrators, metrics
scripts/                   download, inference, analysis, audit and reproduction scripts
tests/                     unit tests (matching rules, metrics, audit pipeline on synthetic data)
outputs/                   Milestone 2 outputs (top level, frozen) and Milestone 3 outputs (outputs/m3/)
  m3/experiments/          all result tables (JSON/CSV) and the separation check
  m3/figures/              reliability diagrams, few-shot curves, review curves, label-offset check
  m3/audit/                blind audit: LABEL_HERE.html, crops, protocol files
  m3/MANIFEST.sha256       hashes of every result file, checked by scripts/reproduce_m3.sh
data/, models/, upstream/  downloaded inputs (not redistributed; see REPRODUCE.md)
```

## Quick start

```bash
bash scripts/reproduce_m3.sh verify
```

This checks the frozen-record hashes, runs the tests, re-runs every Milestone 3 analysis from the stored per-polygon tables and checks each result file against `outputs/m3/MANIFEST.sha256`. It takes about 10–15 minutes on a MacBook Air M4. See [`REPRODUCE.md`](REPRODUCE.md) to rebuild everything from the public data.

## Research integrity

- **Pre-registration.** `notes/m3_preregistration.md` (SHA-256 `2bfc1e99…0432f0e4`) was frozen before any new data or inference.
- **Amendment 01.** `notes/m3_amendment_01.md` (SHA-256 `606dc2e5…3f031668f`) changed the spatial partition and was approved and frozen before any outcome analysis. The reason: the pre-registered partition left Paris with 0 calibration polygons. Both files are read-only and checked by the reproduction script.
- **Confirmatory vs exploratory.** Only P1–P5 (Paris) are confirmatory. Everything else is labelled exploratory or sensitivity.
- **Human audit.**
  - It is single-rater: a fallback declared by the project owner because no second rater was available. There is therefore no inter-rater reliability.
  - The labels are hashed before the answer key is opened, and the original file is kept read-only.
  - No AI labels any crop.
- **Recorded deviations.** All deviations, corrections and blindness details are recorded in the reports.

## Data, model and licences

Not redistributed here. Download instructions are in `REPRODUCE.md`; licence analysis is in `notes/licences_and_independence.md`.

| Component | Source | Licence | Attribution |
|---|---|---|---|
| SpaceNet 2 (Khartoum AOI_5, Paris AOI_3) imagery and labels | https://spacenet.ai/spacenet-buildings-dataset-v2/ | CC BY-SA 4.0 | "SpaceNet Partners". Van Etten, Lindenbaum & Bacastow (2018), arXiv:1807.01232. 16-bit imagery converted to 8-bit by a per-band 2–98 % stretch. |
| HOT VHR building segmentation (test projects 10655, 29145, 17127, 14859, 18622, 18515) | https://huggingface.co/datasets/hotosm/vhr-building-segmentation | Imagery: OpenAerialMap, CC BY 4.0. Labels: OpenStreetMap, ODbL | "OpenAerialMap contributors"; "© OpenStreetMap contributors" |
| `dinov3s_buildings.onnx` | https://huggingface.co/kshitijrajsharma/dinov3-hot-buildings | DINOv3 License (Meta) | Copy in `models/DINOv3_LICENSE.md` |
| fAIr-models / dinov3-hot code | github.com/hotosm/fAIr-models @ `93a233b`, github.com/kshitijrajsharma/dinov3-hot @ `dee030e` | AGPL-3.0 / no licence file | Imported from local clones at run time, never copied into this repository |

**Licence of the project's own code and text:** not yet chosen. This is the project owner's decision.

**Shared derivatives:**
- Figures and crops that show SpaceNet imagery are CC BY-SA 4.0.
- Crops and figures showing HOT imagery are CC BY 4.0 for the imagery, with OSM labels under ODbL.
- Model predictions derived from SpaceNet images are safest shared under CC BY-SA 4.0.

## Acknowledgements

- HOT and the fAIr team, for the public model and dataset.
- SpaceNet Partners.
- OpenAerialMap and OpenStreetMap contributors.
- Meta, for DINOv3.

Analysis was carried out with an AI assistant (Claude) under the project owner's direction. All human-judgement steps, including the audit labels, are done by the owner.
