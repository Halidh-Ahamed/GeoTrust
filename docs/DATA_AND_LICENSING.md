# Data and licensing

Not legal advice. This records what each component is, its licence, and what this repository does with it.
Source checks: `notes/licences_and_independence.md`.

## 1. Third-party components

| Component | Licence | In this repository? | How it is used |
|---|---|---|---|
| SpaceNet 2 imagery and labels (Khartoum AOI_5, Paris AOI_3) | CC BY-SA 4.0, © SpaceNet Partners | **No** (`data/` is gitignored) | Downloaded by `scripts/m3_download_spacenet.py` |
| HOT `vhr-building-segmentation` imagery (OpenAerialMap) | CC BY 4.0 | **No** | Downloaded by `scripts/m3_download_hot.py` |
| HOT reference labels (OpenStreetMap) | ODbL 1.0, © OpenStreetMap contributors | **No** | Downloaded with the HOT archives |
| `dinov3s_buildings.onnx` (DINOv3 encoder + HOT decoder) | DINOv3 License (Meta) | **No** (`models/*.onnx` gitignored) | Downloaded by the user, who must accept the DINOv3 License |
| DINOv3 License text | Meta's licence document | Yes, unmodified: `models/DINOv3_LICENSE.md` | Kept intact for reference |
| fAIr-models (`hotosm/fAIr-models`) | AGPL-3.0 | **No** | Only the catalogue default parameter values are reproduced (facts, with a source comment); no code is copied or imported |
| dinov3-hot (`kshitijrajsharma/dinov3-hot`) | **No licence file** at `dee030e` (the fAIr README describes it as Apache-2.0) | **No** (`upstream/` gitignored) | Imported at run time from the user's own clone; never copied |
| Python libraries | Various permissive licences | No (installed from `requirements-lock.txt`) | Dependencies |

## 2. Material in this repository derived from third-party data

| Material | Derived from | Licence that applies to it | Notes |
|---|---|---|---|
| `outputs/m3/audit/crops/*.png` (120) | SpaceNet imagery (K, P) and OpenAerialMap imagery (HOT) + our predicted outline | K/P crops: **CC BY-SA 4.0** (share-alike); HOT crops: **CC BY 4.0** | Needed to re-audit; attribution in `outputs/m3/audit/crops/ATTRIBUTION.md` |
| `outputs/figures/overlay_examples.png` (Milestone 2) | SpaceNet imagery and labels | **CC BY-SA 4.0** | Historical record, unchanged |
| `outputs/m3/figures/hot_peru_label_check.png` | OpenAerialMap imagery + OSM outlines | Imagery **CC BY 4.0**; outlines **ODbL**, © OpenStreetMap contributors | Diagnostic figure |
| `outputs/khartoum_predictions.geojson`, `outputs/m3/*/per_prediction.csv` | Model predictions on SpaceNet / HOT imagery, matched to reference labels | Safest reading: **CC BY-SA 4.0** for SpaceNet-derived rows; ODbL attribution for HOT-derived match results | Predictions from CC BY-SA imagery are a grey area; release them under CC BY-SA 4.0 to be safe |
| Result numbers (ECE, AUROC, tables), report and paper text, `docs/figures/*` | Our analysis | Not adapted third-party material (facts and our own text/plots) | `docs/figures` show no imagery |

**Required attribution text** (wherever the material above is shared):

> Imagery and labels for Khartoum and Paris: SpaceNet 2 (AOI_5 Khartoum, AOI_3 Paris), SpaceNet Partners,
> https://spacenet.ai/spacenet-buildings-dataset-v2/, CC BY-SA 4.0. Changes: 16-bit imagery converted to 8-bit by a
> per-band 2–98 % percentile stretch; cropped; predicted outlines drawn. Citation: Van Etten, Lindenbaum & Bacastow
> (2018), arXiv:1807.01232.
>
> HOT imagery: OpenAerialMap contributors via `hotosm/vhr-building-segmentation`, CC BY 4.0. Building labels:
> © OpenStreetMap contributors, ODbL 1.0.
>
> Model: HOT fAIr `dinov3s-buildings`, which uses DINOv3 (Siméoni et al., 2025, arXiv:2508.10104) under the
> DINOv3 License.

## 3. Can our own code be licensed independently? (checked)

- **What we wrote:** `src/hcal/*`, `scripts/*`, `tests/*`. These contain our own code only.
- **fAIr-models (AGPL-3.0):** not copied, not imported. We reproduce nine numeric default parameter values with a
  source comment. Parameter values are facts, not copyrightable expression, so AGPL obligations do not attach.
- **dinov3-hot (no licence file):** imported at run time from a separate clone the user makes; no file or function
  body is copied into this repository. Importing an unlicensed package does not make our source a copy of it.
- **Model weights:** not distributed; the user downloads them and accepts the DINOv3 License.

**Conclusion:** our original code can be released under a licence of our choosing. **Remaining risk:** anyone who
*runs inference* needs a clone of dinov3-hot, which has no licence file, so their right to use it is unclear. That
affects users, not our licence choice. The remedy is to ask the dinov3-hot author to add the licence that the fAIr
README mentions (a human action; not done). Re-running the analyses from the committed per-polygon tables does not
need dinov3-hot at all.

## 4. Licence recommendation for our code (not yet applied)

| | MIT | Apache-2.0 |
|---|---|---|
| Length / simplicity | Very short, widely understood | Longer |
| Patent grant | None explicit | Explicit patent licence and patent-retaliation clause |
| Notice requirements | Keep copyright + licence text | Keep licence, NOTICE file, state significant changes |
| Fit with research code | Common for academic code | Common for larger or corporate-adjacent projects |
| Compatibility with GPL/AGPL projects | Compatible | Compatible with GPLv3/AGPLv3 |
| Matches dinov3-hot's stated intent | – | Yes (if Apache-2.0 is confirmed upstream) |

**Recommendation: MIT** for the code (`src/`, `scripts/`, `tests/`), because this is small single-author research
code with no patentable technique, and MIT is the simplest for students and researchers to reuse. Apache-2.0 is a
reasonable alternative if you want an explicit patent grant or to match the Apache-2.0 intent of dinov3-hot.

**Separately, for non-code material** (recommended, also not applied):
- Paper, reports and `docs/` text and figures: **CC BY 4.0**.
- Data-derived files listed in §2 keep their upstream terms (CC BY-SA 4.0 for SpaceNet-derived; CC BY 4.0 / ODbL
  attribution for HOT-derived). A top-level licence file must say that it does **not** cover them.

**Decision needed from Halidh:** MIT or Apache-2.0 for code, and whether to adopt CC BY 4.0 for text. Nothing has
been applied.
