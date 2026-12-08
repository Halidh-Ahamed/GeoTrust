"""Minimal local inference of fAIr's `dinov3s-buildings` ONNX model on SpaceNet 2 Khartoum chips.

What this does, per chip:
  1. Read the 16-bit pan-sharpened RGB chip and stretch it to 8-bit (the model expects uint8 RGB).
  2. Run the *upstream* fAIr serving code path (unchanged, imported from the local clone):
       sliding_window_onnx -> instance_separate (watershed) -> vectorize_binary_mask -> add_scores
     with the fAIr catalog default post-processing parameters.
  3. Keep fAIr's own per-polygon `confidence` (mean mask probability over the watershed instance),
     and also record extra per-instance statistics from the probability/boundary/distance maps,
     which the upstream code computes but throws away. These are candidate features for Phase 6.
  4. Write predictions as GeoJSON (EPSG:4326) and a timing/memory log.

Upstream code: kshitijrajsharma/dinov3-hot @ dee030e (imported, not copied).
Model: DINOv3 License (Meta). Data: SpaceNet Partners, CC BY-SA 4.0.
"""

import json
import resource
import sys
import time
import types
from pathlib import Path

import numpy as np
import onnxruntime as ort
import rasterio
from rasterio.transform import rowcol
from shapely.geometry import mapping

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "upstream" / "dinov3-hot" / "src"))


def _stub(name: str) -> None:
    """Register an empty placeholder module. `dinov3_hot.infer` imports torch / training-only modules at
    the top of the file, but the two functions we use (instance_separate, vectorize) never touch them.
    Stubbing avoids a ~1 GB PyTorch + Lightning + terratorch install for pure ONNX inference."""
    mod = types.ModuleType(name)
    mod.__getattr__ = lambda attr: None  # type: ignore[attr-defined]
    sys.modules[name] = mod


import scipy.stats  # noqa: E402,F401  (import real deps before the stubs exist)
import skimage.feature  # noqa: E402,F401

_STUBS = ("torch", "huggingface_hub", "omegaconf", "dinov3_hot.config", "dinov3_hot.data",
              "dinov3_hot.model")
for _name in _STUBS:
    _stub(_name)

from dinov3_hot.infer import instance_separate  # noqa: E402
from dinov3_hot.postprocess import vectorize_binary_mask  # noqa: E402
from dinov3_hot.serve import HOT_MEAN, HOT_STD, add_scores, sliding_window_onnx  # noqa: E402

# Remove the placeholders again: scipy inspects sys.modules["torch"] at call time.
for _name in _STUBS:
    sys.modules.pop(_name, None)

# fAIr catalog defaults: hotosm/fAIr-models models/dinov3s_buildings/pipeline.py DEFAULT_INFERENCE_PARAMS
PARAMS = {
    "confidence_threshold": 0.4371,
    "seed_min_distance": 6,
    "large_blob_area_px": 1500,
    "h_maxima_depth": 0.2,
    "simplify_m": 0.9626,
    "regularize_area_threshold": 0.4949,
    "regularize_overlap_tol_m2": 3.9251,
    "min_area_m2": 2.6465,
    "sliding_stride": 256,
}

IMG_DIR = ROOT / "data" / "khartoum" / "images"
OUT_DIR = ROOT / "outputs" / "predictions"


def global_stretch_limits(paths: list[Path], lo: float = 2, hi: float = 98) -> np.ndarray:
    """Per-band 2nd/98th percentiles pooled over all sample chips. One shared stretch keeps
    brightness consistent between chips (a per-chip stretch would change colours chip by chip)."""
    samples = []
    for p in paths:
        with rasterio.open(p) as src:
            samples.append(src.read([1, 2, 3])[:, ::4, ::4].reshape(3, -1))
    pooled = np.concatenate(samples, axis=1)
    pooled = pooled[:, (pooled > 0).all(axis=0)]  # ignore zero-filled no-data areas at AOI edges
    return np.stack([np.percentile(pooled, lo, axis=1), np.percentile(pooled, hi, axis=1)], axis=1)


def to_uint8(chw16: np.ndarray, limits: np.ndarray) -> np.ndarray:
    lo, hi = limits[:, 0].reshape(3, 1, 1), limits[:, 1].reshape(3, 1, 1)
    scaled = np.clip((chw16.astype(np.float32) - lo) / (hi - lo), 0, 1) * 255
    return scaled.round().astype(np.uint8).transpose(1, 2, 0)  # HWC


def instance_stats(labels, mask_prob, boundary, distance) -> dict[int, dict[str, float]]:
    stats = {}
    for lab in np.unique(labels):
        if lab == 0:
            continue
        m = labels == lab
        p = mask_prob[m]
        stats[int(lab)] = {
            "px": int(m.sum()),
            "prob_mean": float(p.mean()),
            "prob_std": float(p.std()),
            "prob_min": float(p.min()),
            "prob_p10": float(np.percentile(p, 10)),
            "frac_prob_gt_0_9": float((p > 0.9).mean()),
            "boundary_mean": float(boundary[m].mean()),
            "distance_max": float(distance[m].max()),
            "distance_mean": float(distance[m].mean()),
        }
    return stats


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    paths = sorted(IMG_DIR.glob("*.tif"), key=lambda p: int(p.stem[3:]))
    limits = global_stretch_limits(paths)

    t0 = time.perf_counter()
    session = ort.InferenceSession(str(ROOT / "models" / "dinov3s_buildings.onnx"),
                                   providers=["CPUExecutionProvider"])
    load_s = time.perf_counter() - t0

    all_features, log = [], []
    for p in paths:
        with rasterio.open(p) as src:
            img = to_uint8(src.read([1, 2, 3]), limits)
            transform, crs = src.transform, src.crs
        t1 = time.perf_counter()
        mask_prob, boundary, distance = sliding_window_onnx(
            session, img, mean=HOT_MEAN, std=HOT_STD, stride=PARAMS["sliding_stride"])
        t_fwd = time.perf_counter() - t1
        labels = instance_separate(
            mask_prob, distance, mask_threshold=PARAMS["confidence_threshold"],
            seed_min_distance=PARAMS["seed_min_distance"],
            large_blob_area_px=PARAMS["large_blob_area_px"], h_maxima_depth=PARAMS["h_maxima_depth"])
        gdf = vectorize_binary_mask(
            labels, transform, crs, min_area_m2=PARAMS["min_area_m2"], simplify_m=PARAMS["simplify_m"],
            regularize_area_threshold=PARAMS["regularize_area_threshold"],
            regularize_overlap_tol_m2=PARAMS["regularize_overlap_tol_m2"])
        feats = []
        if len(gdf):
            gdf = add_scores(gdf, labels, mask_prob, transform, crs)
            stats = instance_stats(labels, mask_prob, boundary, distance)
            area_m2 = gdf.to_crs(gdf.estimate_utm_crs()).area.values
            for k, (geom, score) in enumerate(zip(gdf.geometry, gdf["score"], strict=True)):
                if geom.is_empty:
                    continue
                r, c = rowcol(transform, *geom.representative_point().coords[0])
                lab = int(labels[r, c]) if 0 <= r < labels.shape[0] and 0 <= c < labels.shape[1] else 0
                props = {"chip": p.stem, "pred_id": f"{p.stem}_{k}", "class": 1,
                         "confidence": round(float(score), 4), "area_m2": float(area_m2[k]),
                         "n_vertices": len(geom.exterior.coords) - 1, "instance_label": lab}
                props.update(stats.get(lab, {}))
                feats.append({"type": "Feature", "properties": props, "geometry": mapping(geom)})
        t_total = time.perf_counter() - t1
        (OUT_DIR / f"{p.stem}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
        np.savez_compressed(OUT_DIR / f"{p.stem}_maps.npz", mask_prob=mask_prob.astype(np.float16),
                            labels=labels.astype(np.int32))
        all_features += feats
        log.append({"chip": p.stem, "n_pred": len(feats), "forward_s": round(t_fwd, 3),
                    "total_s": round(t_total, 3)})
        print(f"{p.stem}: {len(feats)} polygons, forward {t_fwd:.2f}s, total {t_total:.2f}s", flush=True)

    # ru_maxrss is in bytes on macOS
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    (OUT_DIR.parent / "khartoum_predictions.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": all_features}))
    summary = {
        "n_chips": len(paths), "n_predictions": len(all_features), "session_load_s": round(load_s, 3),
        "mean_chip_total_s": round(float(np.mean([r["total_s"] for r in log])), 3),
        "mean_chip_forward_s": round(float(np.mean([r["forward_s"] for r in log])), 3),
        "windows_per_chip": 9, "peak_rss_mb": round(peak_mb, 1), "onnxruntime": ort.__version__,
        "provider": "CPUExecutionProvider", "params": PARAMS, "stretch_limits_uint16": limits.tolist(),
        "per_chip": log,
    }
    (OUT_DIR.parent / "inference_log.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps({k: v for k, v in summary.items() if k != "per_chip"}, indent=2))


if __name__ == "__main__":
    main()
