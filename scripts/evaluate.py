"""Phase 5: object-level evaluation of predicted building polygons against SpaceNet reference footprints.

Matching method (per chip, in a local metric UTM CRS):
  * IoU(pred, ref) = area(pred ∩ ref) / area(pred ∪ ref) for every pred/ref pair that intersects.
  * One-to-one assignment with the Hungarian algorithm (scipy.optimize.linear_sum_assignment),
    maximising total IoU. A pair counts as a true positive (TP) only if its IoU >= threshold.
  * Each reference can match at most one prediction and vice versa, so a second prediction on an
    already-matched building is a false positive ("duplicate"), not a second TP.
  * Unmatched predictions = false positives (FP). Unmatched references = false negatives (FN).
  * Precision = TP/(TP+FP), Recall = TP/(TP+FN), F1 = harmonic mean.
Also reports pixel IoU (rasterised reference vs. thresholded mask probability).

Outputs:
  outputs/eval/per_prediction.csv  one row per prediction with its best IoU, match flag and features
  outputs/eval/metrics.json        aggregate metrics at IoU 0.5 (headline) and 0.3 / 0.75 (sensitivity)
"""

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parent.parent
PRED_DIR = ROOT / "outputs" / "predictions"
LABEL_DIR = ROOT / "data" / "khartoum" / "labels"
IMG_DIR = ROOT / "data" / "khartoum" / "images"
OUT = ROOT / "outputs" / "eval"
THRESHOLDS = (0.3, 0.5, 0.75)
MASK_THRESHOLD = 0.4371


def load(path: Path) -> gpd.GeoDataFrame:
    gdf = gpd.read_file(path)
    if gdf.crs is None:
        gdf = gdf.set_crs(4326)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty].copy()
    gdf["geometry"] = gdf.geometry.force_2d().make_valid()
    return gdf.reset_index(drop=True)


def iou_matrix(preds: gpd.GeoSeries, refs: gpd.GeoSeries) -> np.ndarray:
    m = np.zeros((len(preds), len(refs)))
    if not len(preds) or not len(refs):
        return m
    tree = refs.sindex
    for i, pg in enumerate(preds):
        for j in tree.query(pg, predicate="intersects"):
            rg = refs.iloc[j]
            inter = pg.intersection(rg).area
            union = pg.union(rg).area
            m[i, j] = inter / union if union > 0 else 0.0
    return m


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows, chip_rows = [], []
    counts = {t: {"tp": 0, "fp": 0, "fn": 0} for t in THRESHOLDS}
    pix_inter = pix_union = 0
    matched_ious = []

    for img in sorted(IMG_DIR.glob("*.tif"), key=lambda p: int(p.stem[3:])):
        chip = img.stem
        refs = load(LABEL_DIR / f"{chip}.geojson")
        pred_path = PRED_DIR / f"{chip}.geojson"
        preds = load(pred_path) if pred_path.stat().st_size > 60 else gpd.GeoDataFrame(
            geometry=[], crs=4326)
        utm = (refs if len(refs) else preds).estimate_utm_crs() if (len(refs) or len(preds)) else None
        if utm is not None:
            refs_m, preds_m = refs.to_crs(utm), preds.to_crs(utm)
        else:
            refs_m, preds_m = refs, preds
        ious = iou_matrix(preds_m.geometry, refs_m.geometry)
        ref_union = refs_m.geometry.union_all() if len(refs_m) else None
        frac_inside = [float(g.intersection(ref_union).area / g.area) if ref_union is not None and g.area > 0
                       else 0.0 for g in preds_m.geometry]

        # pixel IoU
        with rasterio.open(img) as src:
            shape, transform = (src.height, src.width), src.transform
        ref_mask = rasterize(((g, 1) for g in refs.geometry), out_shape=shape, transform=transform,
                             fill=0, dtype="uint8") if len(refs) else np.zeros(shape, np.uint8)
        maps = np.load(PRED_DIR / f"{chip}_maps.npz")
        pred_mask = maps["mask_prob"].astype(np.float32) > MASK_THRESHOLD
        pix_inter += int((pred_mask & (ref_mask > 0)).sum())
        pix_union += int((pred_mask | (ref_mask > 0)).sum())

        per_t = {}
        for t in THRESHOLDS:
            matched_pred, matched_ref = {}, set()
            if ious.size:
                r_idx, c_idx = linear_sum_assignment(-ious)
                for r, c in zip(r_idx, c_idx, strict=True):
                    if ious[r, c] >= t:
                        matched_pred[r] = (c, ious[r, c])
                        matched_ref.add(c)
            tp = len(matched_pred)
            counts[t]["tp"] += tp
            counts[t]["fp"] += len(preds) - tp
            counts[t]["fn"] += len(refs) - tp
            per_t[t] = matched_pred
            if t == 0.5:
                matched_ious += [v[1] for v in matched_pred.values()]
                chip_rows.append({"chip": chip, "n_ref": len(refs), "n_pred": len(preds), "tp": tp})

        for i in range(len(preds)):
            best = float(ious[i].max()) if ious.shape[1] else 0.0
            # "duplicate": overlaps (IoU>=0.5) a reference that a different prediction already won
            best_ref = int(ious[i].argmax()) if ious.shape[1] else -1
            dup = (best >= 0.5 and i not in per_t[0.5]
                   and any(v[0] == best_ref for v in per_t[0.5].values()))
            row = preds.drop(columns="geometry").iloc[i].to_dict()
            row.update({"best_iou": best, "tp_iou30": int(i in per_t[0.3]), "tp_iou50": int(i in per_t[0.5]),
                        "tp_iou75": int(i in per_t[0.75]), "duplicate": int(dup),
                        "no_overlap": int(best == 0.0), "frac_inside_ref": frac_inside[i]})
            rows.append(row)

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "per_prediction.csv", index=False)
    pd.DataFrame(chip_rows).to_csv(OUT / "per_chip.csv", index=False)

    def prf(c):
        p = c["tp"] / max(c["tp"] + c["fp"], 1)
        r = c["tp"] / max(c["tp"] + c["fn"], 1)
        return {**c, "precision": round(p, 4), "recall": round(r, 4),
                "f1": round(2 * p * r / max(p + r, 1e-9), 4)}

    fp_df = df[df.tp_iou50 == 0]
    metrics = {
        "n_chips": len(chip_rows), "n_reference": int(sum(r["n_ref"] for r in chip_rows)),
        "n_predictions": len(df),
        "object_level": {f"iou_{t}": prf(counts[t]) for t in THRESHOLDS},
        "mean_iou_of_matched_at_0.5": round(float(np.mean(matched_ious)), 4) if matched_ious else None,
        "pixel_iou": round(pix_inter / max(pix_union, 1), 4),
        "fp_breakdown_at_0.5": {
            "no_overlap_with_any_reference": int(fp_df.no_overlap.sum()),
            "duplicate_of_matched_building": int(fp_df.duplicate.sum()),
            "overlaps_but_iou_below_0.5": int(((fp_df.no_overlap == 0) & (fp_df.duplicate == 0)).sum()),
            "of_which_mostly_inside_a_reference_(>=50%_area)_i.e._fragment_or_partial": int(
                ((fp_df.no_overlap == 0) & (fp_df.frac_inside_ref >= 0.5)).sum()),
            "mostly_background_(<20%_area_inside_any_reference)": int((fp_df.frac_inside_ref < 0.2).sum()),
        },

    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
