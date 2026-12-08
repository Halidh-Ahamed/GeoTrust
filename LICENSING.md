# Licensing map

GeoTrust contains material under several licences. This file says which licence applies to which path.
Not legal advice. Background and source checks: `docs/DATA_AND_LICENSING.md`.

| Path | Licence | Notes |
|---|---|---|
| `src/`, `scripts/`, `tests/` | **MIT** (`LICENSE`) | Original GeoTrust code. Contains no copied upstream code; reproduces nine numeric fAIr default parameter values (facts) with a source comment. |
| `paper/`, `docs/` (text, diagrams, `docs/figures/`), `README.md`, `REPRODUCE.md`, `REPORT_milestone2.md`, `REPORT_milestone3.md`, `notes/`, `CITATION.cff`, `LICENSING.md` | **CC BY 4.0** (`LICENSES/CC-BY-4.0.txt`) | Original text and plots of our results. `docs/figures/` show no third-party imagery. |
| Our own plots in `outputs/figures/reliability_and_histogram.png`, `outputs/figures/review_order_curves.png`, `outputs/m3/figures/reliability_transfer.png`, `fewshot_ece.png`, `review_curves.png` | **CC BY 4.0** | Plots of our results; no imagery. |
| `outputs/figures/overlay_examples.png` | **CC BY-SA 4.0** | Shows SpaceNet 2 Khartoum imagery and labels (SpaceNet Partners). Share-alike applies. |
| `outputs/m3/figures/hot_peru_label_check.png` | **CC BY 4.0** (imagery) + **ODbL 1.0** (outlines) | Peru imagery: CONIDA via OpenAerialMap, CC BY 4.0. Outlines: © OpenStreetMap contributors, ODbL. |
| Per-prediction and per-unit result tables (listed below) | **No additional licence is granted by us** | Derived from third-party data; not covered by MIT or CC BY 4.0. Source attribution and obligations apply. |
| Other result files in `outputs/` (aggregate statistics: `metrics.json`, `outputs/m3/experiments/*`, `outputs/m3/audit/*` results, logs, `MANIFEST.sha256`) | **CC BY 4.0** | Our computed statistics and records. |
| `outputs/m3/audit/labels_R1*.csv` | **CC BY 4.0** | Human labels by the author. |
| `models/DINOv3_LICENSE.md` | Meta's DINOv3 License text, unmodified | Licence document only; the model itself is not included. |
| `LICENSES/CC-BY-4.0.txt` | Creative Commons legal code | Unmodified. |

**Result tables derived from third-party data.** These files are included because the Milestone 3 reproduction
(`scripts/reproduce_m3.sh verify`) or the Milestone 2 analysis re-runs from them:

| File | Contents | Derived from |
|---|---|---|
| `outputs/m3/khartoum/per_prediction.csv`, `outputs/m3/paris/per_prediction.csv` | Per predicted polygon: model scores, area, match results against reference buildings (no geometry) | SpaceNet 2 imagery and labels (CC BY-SA 4.0) |
| `outputs/m3/hot/per_prediction.csv`, `outputs/m3/mozambique/per_prediction.csv` | Same columns, matched against OSM outlines | OpenAerialMap imagery (CC BY 4.0; Tajikistan CC BY-SA 4.0) and OpenStreetMap labels (ODbL 1.0) |
| `outputs/eval/per_prediction.csv`, `outputs/analysis/per_prediction_scores.csv` (Milestone 2) | Per predicted polygon, Khartoum | SpaceNet 2 (CC BY-SA 4.0) |
| `outputs/m3/*/units.csv`, `outputs/eval/per_chip.csv`, `outputs/analysis/chip_spatial_groups.csv` | Per image or block: centre coordinates, counts of reference buildings and matches | SpaceNet 2 / OpenStreetMap |

**No additional licence is granted by us** for these files. Our MIT and CC BY 4.0 licences do not cover them. Anyone
reusing them must comply with the terms of the sources they were derived from, including attribution and any
share-alike obligations (CC BY-SA 4.0 for SpaceNet- and Tajikistan-derived values; ODbL 1.0 for values computed
against OpenStreetMap data). Whether these per-polygon statistics are adapted material or a derivative database
under those licences is legally uncertain, and whether CC BY-SA 4.0 and ODbL 1.0 obligations can both be met for
the HOT table is **not resolved**; we make no claim either way.

**Not included in this repository:** datasets, model weights, the 120 audit crops (withheld pending licence
review), the Milestone 2 prediction outlines (`outputs/khartoum_predictions.geojson`), the fAIr-models code
(AGPL-3.0) and the dinov3-hot code (its README states Apache-2.0; the repository has no LICENSE file (checked at `dee030e`). Licensing status not independently verified).

**Attribution required when reusing third-party-derived material:**

> SpaceNet 2 (AOI_5 Khartoum, AOI_3 Paris), SpaceNet Partners, https://spacenet.ai/spacenet-buildings-dataset-v2/,
> CC BY-SA 4.0 — Van Etten, Lindenbaum & Bacastow (2018), arXiv:1807.01232. Changes: 16-bit imagery converted to
> 8-bit by a per-band 2–98 % percentile stretch; predictions drawn.
>
> HOT building segmentation dataset (`hotosm/vhr-building-segmentation`), imagery via OpenAerialMap / Open Imagery
> Network contributors (per-image licences: CC BY 4.0, Tajikistan CC BY-SA 4.0); building labels © OpenStreetMap
> contributors, ODbL 1.0.
>
> Model: HOT fAIr `dinov3s-buildings`, using DINOv3 (Siméoni et al., 2025, arXiv:2508.10104) under the DINOv3
> License.
