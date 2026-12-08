# Data and licensing

Not legal advice. This records what each component is, its licence, and what this repository does with it.
Source checks: `notes/licences_and_independence.md`.

## 1. Third-party components

| Component | Licence | In this repository? | How it is used |
|---|---|---|---|
| SpaceNet 2 imagery and labels (Khartoum AOI_5, Paris AOI_3) | CC BY-SA 4.0, © SpaceNet Partners | **No** (`data/` is gitignored) | Downloaded by `scripts/m3_download_spacenet.py` |
| HOT `vhr-building-segmentation` imagery (OpenAerialMap) | Dataset card: CC BY 4.0 (+ ODbL for labels). **Per-image OAM licences (checked 2026-12-08): Peru, Eswatini, Japan, Philippines, Mozambique CC BY 4.0; Tajikistan CC BY-SA 4.0** | **No** | Downloaded by `scripts/m3_download_hot.py` |
| HOT reference labels (OpenStreetMap) | ODbL 1.0, © OpenStreetMap contributors | **No** | Downloaded with the HOT archives |
| `dinov3s_buildings.onnx` (DINOv3 encoder + HOT decoder) | DINOv3 License (Meta) | **No** (`models/*.onnx` gitignored) | Downloaded by the user, who must accept the DINOv3 License |
| DINOv3 License text | Meta's licence document | Yes, unmodified: `models/DINOv3_LICENSE.md` | Kept intact for reference |
| fAIr-models (`hotosm/fAIr-models`) | AGPL-3.0 | **No** | Only the catalogue default parameter values are reproduced (facts, with a source comment); no code is copied or imported |
| dinov3-hot (`kshitijrajsharma/dinov3-hot`) | Its README states **Apache-2.0**, but the repository contains **no LICENSE file** (checked at `dee030e`, still the latest commit); GitHub detects no licence. fAIr's model README credits the recipe to `dinov3-hot-ablation` under Apache-2.0. Not independently verified | **No** (`upstream/` gitignored) | Imported at run time from the user's own clone; never copied |
| Python libraries | Various permissive licences | No (installed from `requirements-lock.txt`) | Dependencies |

## 2. Material in this repository derived from third-party data

| Material | Derived from | Licence that applies to it | Notes |
|---|---|---|---|
| `outputs/m3/audit/crops/*.png` (120) | SpaceNet imagery (K, P) and OpenAerialMap imagery (HOT) + our predicted outline | K/P and Tajikistan crops: **CC BY-SA 4.0**; other HOT crops: **CC BY 4.0** | **Withheld from the public repository** pending Halidh's decision (§5); kept locally, gitignored |
| `outputs/figures/overlay_examples.png` (Milestone 2) | SpaceNet imagery and labels | **CC BY-SA 4.0** | Historical record, unchanged |
| `outputs/m3/figures/hot_peru_label_check.png` | OpenAerialMap imagery (Peru, CONIDA) + OSM outlines | Imagery **CC BY 4.0** (per-image licence checked); outlines **ODbL**, © OpenStreetMap contributors | Diagnostic figure |
| `outputs/m3/*/per_prediction.csv`, Milestone 2 per-prediction tables, `units.csv` files | Model outputs on SpaceNet / HOT imagery, matched to reference labels (no geometry) | **No additional licence is granted by us**; source terms apply (see `LICENSING.md`) | Kept for reproducibility; legal status uncertain and not resolved |
| `outputs/khartoum_predictions.geojson` | Predicted outlines on SpaceNet imagery | Would be CC BY-SA 4.0 | **Not in the public repository** (kept locally) |
| Result numbers (ECE, AUROC, tables), report and paper text, `docs/figures/*` | Our analysis | Not adapted third-party material (facts and our own text/plots) | `docs/figures` show no imagery |

**Required attribution text** (wherever the material above is shared):

> Imagery and labels for Khartoum and Paris: SpaceNet 2 (AOI_5 Khartoum, AOI_3 Paris), SpaceNet Partners,
> https://spacenet.ai/spacenet-buildings-dataset-v2/, CC BY-SA 4.0. Changes: 16-bit imagery converted to 8-bit by a
> per-band 2–98 % percentile stretch; cropped; predicted outlines drawn. Citation: Van Etten, Lindenbaum & Bacastow
> (2018), arXiv:1807.01232.
>
> HOT imagery: Open Imagery Network / OpenAerialMap contributors via `hotosm/vhr-building-segmentation`; per-image
> licences CC BY 4.0 (Tajikistan: CC BY-SA 4.0). Building labels: © OpenStreetMap contributors, ODbL 1.0.
>
> Model: HOT fAIr `dinov3s-buildings`, which uses DINOv3 (Siméoni et al., 2025, arXiv:2508.10104) under the
> DINOv3 License.

## 3. Can our own code be licensed independently? (checked)

- **What we wrote:** `src/hcal/*`, `scripts/*`, `tests/*`. These contain our own code only.
- **fAIr-models (AGPL-3.0):** not copied, not imported. We reproduce nine numeric default parameter values with a
  source comment. Parameter values are facts, not copyrightable expression, so AGPL obligations do not attach.
- **dinov3-hot (README states Apache-2.0; no LICENSE file):** imported at run time from a separate clone the user makes; no file or function
  body is copied into this repository. Importing an unlicensed package does not make our source a copy of it.
- **Model weights:** not distributed; the user downloads them and accepts the DINOv3 License.

**Conclusion:** our original code can be released under a licence of our choosing. **Remaining risk:** anyone who
*runs inference* needs a clone of dinov3-hot. Its README states Apache-2.0 but the repository has no LICENSE file, so users rely on
the author's README statement; we have not independently verified its licensing. That affects users, not our
licence choice. The remedy is to ask the dinov3-hot author to add a LICENSE file (a human action; not done). Re-running the analyses from the committed per-polygon tables does not
need dinov3-hot at all.

## 4. Licences applied (2026-12-08, Halidh's decision)

- **Code** (`src/`, `scripts/`, `tests/`): **MIT** — `LICENSE`. Checked before applying: an automated comparison of
  every line of our code against the upstream clones found only trivial idioms (e.g. `if __name__ == "__main__":`),
  the nine fAIr parameter values, and calls to the imported upstream functions. No upstream code is copied.
- **Paper, docs, reports, notes, our own plots:** **CC BY 4.0** — `LICENSES/CC-BY-4.0.txt`. None of these contain
  third-party imagery or text.
- **Everything else keeps its own licence**; see the path-by-path map in `LICENSING.md`. Upstream fAIr code,
  dinov3-hot, the model and the datasets are not relicensed and are not included.

**Remaining uncertainty (flagged, not blocking the code licence):** whether per-polygon result tables computed from
SpaceNet imagery or against OSM labels count as adapted material / a derivative database, and whether CC BY-SA 4.0
and ODbL obligations can both be met for the HOT table. This is not resolved. We grant no additional licence for
these tables; reusers must follow the source terms (`LICENSING.md`).

## 5. Audit crops: licence verification (2026-12-08)

The 120 crops are cut-outs of third-party imagery with one predicted outline drawn on them (no OSM or SpaceNet
reference outlines). What was checked:

| Source of crops | Licence found | Where checked | Redistribution of adapted crops |
|---|---|---|---|
| Khartoum, Paris (80 crops) | CC BY-SA 4.0, SpaceNet Partners | spacenet.ai SpaceNet 2 page (recorded in `notes/licences_and_independence.md`); SpaceNet paper (arXiv:1807.01232) | Permitted with attribution, notice of changes, link to licence, and **share-alike**: the crops must be shared under CC BY-SA 4.0 (not CC BY 4.0, not MIT). The AWS Open Data registry lists SpaceNet's licence as "Various", pointing to per-dataset terms; the SpaceNet 2 terms are CC BY-SA 4.0. |
| HOT Peru, Eswatini, Japan, Philippines (32 crops) | CC BY 4.0 | OpenAerialMap per-image metadata (`api.openaerialmap.org/meta`, image `_meta.json`) | Permitted with attribution ("Open Imagery Network / OpenAerialMap contributors" and the provider), link to licence, notice of changes. |
| HOT Tajikistan (8 crops) | **CC BY-SA 4.0** | OpenAerialMap image metadata (provider: FAZO Institute) | Permitted with attribution and **share-alike** (CC BY-SA 4.0). This contradicts the earlier assumption that all HOT imagery is CC BY 4.0; corrected here. |

Other facts:
- OpenAerialMap's terms: copyright stays with the original source; contributors grant OAM the right to license
  the imagery (stated platform default CC BY 4.0), and **per-image metadata governs**. OAM gives no warranty that
  an uploader held the rights.
- The HOT dataset card lists `cc-by-4.0` and `odbl`.
- No crop shows OSM geometry, so ODbL does not attach to the crops themselves.
- CC BY and CC BY-SA allow sharing adapted material without asking permission; neither has a non-commercial or
  no-derivatives restriction for these images.

**Finding:** redistributing the crops publicly appears permitted, provided they are released under **CC BY-SA 4.0**
(K, P and Tajikistan crops) or **CC BY 4.0** (other HOT crops), with the attribution in
`outputs/m3/audit/crops/ATTRIBUTION.md`, and kept outside the MIT/CC BY grants. Residual risks: reliance on
upstream licence statements (no warranty from OAM or SpaceNet), and per-crop licence tracking (the source project of every crop is recorded in `audit_key.csv`).
**They stay out of the public repository until Halidh approves.**
