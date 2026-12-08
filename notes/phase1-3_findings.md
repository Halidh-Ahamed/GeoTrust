# Milestone 2 – Phases 1–3 findings (2026-12-08)

Legend: [A] verified fact (checked in code/docs), [C] my observation, [D] hypothesis to test.

## Phase 1 – Environment (MacBook Air M4)
- [A] macOS 27.2.1, arm64, Apple M4, 16 GB RAM, ~109 GB free disk.
- [A] Python 3.14.6 (Anaconda base) and ~/.venv (3.14.7). Git 2.54. **No Docker.** Homebrew present. No GDAL CLI.
- [A] Already installed: numpy, pandas, scikit-learn, matplotlib, Pillow.
- [A] Missing: torch, onnxruntime, rasterio, geopandas, shapely, pyproj, scikit-image.
- [A] `pip --dry-run` confirms native Apple-Silicon wheels exist for Python 3.14: onnxruntime 1.32.0, rasterio 1.5.2 (bundles GDAL), shapely 2.2.0, pyproj 3.8.0, geopandas 1.2.1.
- [C] Docker is not needed: the model ships as a self-contained ONNX file, so onnxruntime (CPU) is enough. PyTorch is NOT needed for inference.

## Phase 2 – Model: `dinov3s-buildings` (fAIr-models, develop @ 93a233b, 2026-12-07)
- [A] Architecture: frozen DINOv3 ViT-S/16 encoder + UperNet decoder, ~51 M params. Head outputs 3 channels per pixel: mask logit, boundary logit, signed-distance (tanh).
- [A] Weights: `https://huggingface.co/kshitijrajsharma/dinov3-hot-buildings/resolve/main/dinov3s_buildings.onnx` (219.6 MB, ungated). A uint8-quantised variant is 76.6 MB.
- [A] Licence: weights under the **DINOv3 License** (Meta) – royalty-free, allows research use and derivatives; using the weights means accepting it; publications must acknowledge DINOv3; redistribution must include the licence. Pipeline code AGPL-3.0. The recipe repo `kshitijrajsharma/dinov3-hot` (moved from dinov3-hot-ablation) has **no LICENSE file**, although the fAIr README calls it Apache-2.0.
- [A] Training data: `hotosm/vhr-building-segmentation` – OpenAerialMap imagery (CC BY 4.0) + OSM building labels (ODbL), zoom 19 (~0.3 m), 256×256 chips, ~72k tiles, ~93 HOT Tasking Manager projects in ~21 countries (largest: Myanmar, Peru, Mozambique, Eswatini).
- [A] Input: 3-band RGB uint8, /255, normalised with HOT mean/std, 256×256 windows (sliding window, Gaussian-weighted stitching).
- [A] Output: GeoJSON polygons (EPSG:4326) with `class` and `confidence`.
- [A] **What `confidence` actually is** (dinov3_hot/serve.py `add_scores`): the *mean pixel mask probability over the polygon's watershed instance*. It is not a calibrated probability that the polygon is a correct building.
- [C] Because instance pixels are all above `confidence_threshold` (0.4371), the per-polygon score is bounded to roughly [0.44, 1.0] by construction – a compressed range.
- [C] The serving code also computes a boundary-probability map and a distance map, then discards them. These are free extra signals for an object-level confidence model (e.g. boundary sharpness, peak distance, prob. std-dev, polygon area/shape).
- [A] Published performance: HF global test F1@0.5 = 0.204 (precision 0.154!), Banepa zero-shot F1 = 0.300.
- [A] fAIr's reference CPU benchmark: ~1.2 s per 256×256 window, peak RAM ~591 MB (Intel i9, single thread).
- [C] Inference needs only: onnxruntime, numpy, scipy, scikit-image, rasterio, shapely, geopandas. `dinov3_hot.infer` imports torch at module top, so I will call the torch-free `postprocess.vectorize_binary_mask` and reuse `instance_separate` without importing torch.

## Phase 3 – Evaluation dataset candidates
| Dataset | Source | Location | GSD | Size of sample | Labels | Licence | Verdict |
|---|---|---|---|---|---|---|---|
| **SpaceNet 2 Buildings, AOI_5 Khartoum** | s3://spacenet-dataset (public HTTPS, no account needed for single files) | Khartoum, Sudan | 0.3 m pan-sharpened WorldView-3 | 1000+ chips, 650×650 px, **2.54 MB each** (uint16 RGB); labels ~19 KB GeoJSON per chip; 35,503 buildings in AOI | Hand-annotated building polygons (SpaceNet labelling guide), not OSM | CC BY-SA 4.0 | **Selected** |
| SpaceNet 2 Paris / Vegas / Shanghai | same | FR / US / CN | 0.3 m | same | same | CC BY-SA 4.0 | Less humanitarian-relevant |
| Inria Aerial Image Labeling | inria.fr | US/Austria | 0.3 m | ~20 GB all-or-nothing | raster masks | unclear research terms | Rejected (size, licence) |
| WHU Building | Wuhan Univ. | Christchurch NZ | 0.3 m | GBs, Baidu/Drive | masks | unclear | Rejected |
| Open Cities AI Challenge | Source Cooperative | African cities | drone 2–20 cm | large | OSM-derived, QA'd | CC BY 4.0 | Risk of overlap with OAM training imagery |
| hotosm/vhr-building-segmentation test split | HF | 6 projects | 0.3 m | small chips | OSM | CC BY 4.0 / ODbL | In-distribution, OSM labels – useful later as a second domain |

[C] Why Khartoum: independent sensor (WorldView-3 satellite, not OAM drone/aerial), independent labels (SpaceNet annotators, not OSM), Sudan not among the largest training countries, same 0.3 m GSD the model expects, and a humanitarian-relevant built environment (dense compound housing).
[C] Domain-shift caveat: chips are 16-bit; they must be stretched to 8-bit (per-band 2–98 % percentile). The choice of stretch will affect results and is documented.
[D] Sudan may or may not appear in the minor training countries – not fully confirmed.
