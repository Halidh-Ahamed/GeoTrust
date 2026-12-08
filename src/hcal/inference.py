"""Inference with fAIr's dinov3s-buildings ONNX model via the unchanged upstream serving code path.

Logic is identical to Milestone 2's scripts/run_inference.py (verified by the Khartoum regression check);
it is refactored into functions so SpaceNet chips and HOT tile mosaics share one code path.
"""

import sys
import types
from pathlib import Path

import numpy as np
from rasterio.transform import rowcol
from shapely.geometry import mapping

ROOT = Path(__file__).resolve().parents[2]
MODEL_PATH = ROOT / "models" / "dinov3s_buildings.onnx"
sys.path.insert(0, str(ROOT / "upstream" / "dinov3-hot" / "src"))

import scipy.stats  # noqa: E402,F401  (import real deps before placeholders exist)
import skimage.feature  # noqa: E402,F401

_STUBS = ("torch", "huggingface_hub", "omegaconf", "dinov3_hot.config", "dinov3_hot.data", "dinov3_hot.model")


def _stub(name: str) -> None:
    mod = types.ModuleType(name)
    mod.__getattr__ = lambda attr: None  # type: ignore[attr-defined]
    sys.modules[name] = mod


for _n in _STUBS:
    _stub(_n)
from dinov3_hot.infer import instance_separate  # noqa: E402
from dinov3_hot.postprocess import vectorize_binary_mask  # noqa: E402
from dinov3_hot.serve import HOT_MEAN, HOT_STD, add_scores, sliding_window_onnx  # noqa: E402

for _n in _STUBS:
    sys.modules.pop(_n, None)

# fAIr catalog defaults (hotosm/fAIr-models models/dinov3s_buildings/pipeline.py)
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


def load_session():
    import onnxruntime as ort

    return ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])


def stretch_limits(arrays_chw, lo: float = 2, hi: float = 98) -> np.ndarray:
    """Per-band pooled percentiles over non-zero pixels (subsampled ::4 like Milestone 2)."""
    pooled = np.concatenate([a[:, ::4, ::4].reshape(3, -1) for a in arrays_chw], axis=1)
    pooled = pooled[:, (pooled > 0).all(axis=0)]
    return np.stack([np.percentile(pooled, lo, axis=1), np.percentile(pooled, hi, axis=1)], axis=1)


def to_uint8(chw16: np.ndarray, limits: np.ndarray) -> np.ndarray:
    lo, hi = limits[:, 0].reshape(3, 1, 1), limits[:, 1].reshape(3, 1, 1)
    scaled = np.clip((chw16.astype(np.float32) - lo) / (hi - lo), 0, 1) * 255
    return scaled.round().astype(np.uint8).transpose(1, 2, 0)


def _instance_stats(labels, mask_prob, boundary, distance):
    stats = {}
    for lab in np.unique(labels):
        if lab == 0:
            continue
        m = labels == lab
        p = mask_prob[m]
        stats[int(lab)] = {
            "px": int(m.sum()), "prob_mean": float(p.mean()), "prob_std": float(p.std()),
            "prob_min": float(p.min()), "prob_p10": float(np.percentile(p, 10)),
            "frac_prob_gt_0_9": float((p > 0.9).mean()), "boundary_mean": float(boundary[m].mean()),
            "distance_max": float(distance[m].max()), "distance_mean": float(distance[m].mean()),
        }
    return stats


def predict(session, img_hwc_uint8: np.ndarray, transform, crs, unit_id: str):
    """Returns (list of GeoJSON features in the image CRS, mask_prob, labels)."""
    mask_prob, boundary, distance = sliding_window_onnx(
        session, img_hwc_uint8, mean=HOT_MEAN, std=HOT_STD, stride=PARAMS["sliding_stride"])
    labels = instance_separate(
        mask_prob, distance, mask_threshold=PARAMS["confidence_threshold"],
        seed_min_distance=PARAMS["seed_min_distance"], large_blob_area_px=PARAMS["large_blob_area_px"],
        h_maxima_depth=PARAMS["h_maxima_depth"])
    gdf = vectorize_binary_mask(
        labels, transform, crs, min_area_m2=PARAMS["min_area_m2"], simplify_m=PARAMS["simplify_m"],
        regularize_area_threshold=PARAMS["regularize_area_threshold"],
        regularize_overlap_tol_m2=PARAMS["regularize_overlap_tol_m2"])
    feats = []
    if len(gdf):
        gdf = add_scores(gdf, labels, mask_prob, transform, crs)
        stats = _instance_stats(labels, mask_prob, boundary, distance)
        area_m2 = gdf.to_crs(gdf.estimate_utm_crs()).area.values
        for k, (geom, score) in enumerate(zip(gdf.geometry, gdf["score"], strict=True)):
            if geom.is_empty:
                continue
            r, c = rowcol(transform, *geom.representative_point().coords[0])
            lab = int(labels[r, c]) if 0 <= r < labels.shape[0] and 0 <= c < labels.shape[1] else 0
            props = {"chip": unit_id, "pred_id": f"{unit_id}_{k}", "class": 1,
                     "confidence": round(float(score), 4), "area_m2": float(area_m2[k]),
                     "n_vertices": len(geom.exterior.coords) - 1, "instance_label": lab}
            props.update(stats.get(lab, {}))
            feats.append({"type": "Feature", "properties": props, "geometry": mapping(geom)})
    return feats, mask_prob, labels
