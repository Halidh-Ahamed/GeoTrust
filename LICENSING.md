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
| `outputs/khartoum_predictions.geojson` | **CC BY-SA 4.0** | Model predictions on SpaceNet imagery; share-alike applied as the safe reading. |
| Tabular results in `outputs/` (`*.csv`, `*.json`, `*.txt`, `*.md`, logs) | **Source terms apply; see below** | Derived from third-party data. Not covered by MIT or by our CC BY 4.0 grant. |
| `outputs/m3/audit/labels_R1*.csv` | **CC BY 4.0** | Human labels by the author. |
| `models/DINOv3_LICENSE.md` | Meta's DINOv3 License text, unmodified | Licence document only; the model itself is not included. |
| `LICENSES/CC-BY-4.0.txt` | Creative Commons legal code | Unmodified. |

**Tabular results derived from third-party data.** Files derived from SpaceNet (Khartoum, Paris) are offered
under CC BY-SA 4.0. Files whose values were computed against OpenStreetMap reference labels (HOT, Mozambique) are
offered under ODbL 1.0 (© OpenStreetMap contributors); values derived from the Tajikistan imagery also carry its
CC BY-SA 4.0 terms. Whether per-polygon statistics of this kind are "adapted material" or a "derivative database"
at all is legally uncertain; these terms are the conservative choice.

**Not included in this repository:** datasets, model weights, the 120 audit crops (withheld pending licence
review), the fAIr-models code (AGPL-3.0) and the dinov3-hot code (no licence file at `dee030e`).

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
