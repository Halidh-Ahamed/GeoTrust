"""Milestone 3: inference + object-level evaluation for one region, using src/hcal.

  --region khartoum | paris     SpaceNet chips in data/<region>/images + labels
  --region hot | mozambique     HOT 4x4-tile block mosaics prepared by m3_prepare_hot.py

Outputs go to outputs/m3/<region>/ (Milestone 2 outputs are never touched):
  predictions/<unit>.geojson, predictions/<unit>_maps.npz, per_prediction.csv, units.csv,
  metrics.json, inference_log.json
"""

import argparse
import json
import resource
import sys
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from hcal import inference  # noqa: E402
from hcal.matching import THRESHOLDS, evaluate_unit, prf  # noqa: E402
from hcal.spatial import grid_cell  # noqa: E402


def spacenet_units(region):
    paths = sorted((ROOT / "data" / region / "images").glob("*.tif"), key=lambda p: int(p.stem[3:]))
    arrays = []
    for p in paths:
        with rasterio.open(p) as src:
            arrays.append(src.read([1, 2, 3]))
    limits = inference.stretch_limits(arrays)
    for p in paths:
        with rasterio.open(p) as src:
            img = inference.to_uint8(src.read([1, 2, 3]), limits)
            yield {"unit": p.stem, "img": img, "transform": src.transform, "crs": src.crs,
                   "shape": (src.height, src.width), "bounds": src.bounds,
                   "refs": gpd.read_file(ROOT / "data" / region / "labels" / f"{p.stem}.geojson"),
                   "stratum": region, "block_xy": None, "limits": limits.tolist()}


def hot_units(region):
    root = ROOT / "data" / "hot" / "blocks"
    index = pd.read_csv(root / "blocks_index.csv")
    index = index[index["set"] == region]
    for r in index.itertuples():
        p = root / r.block_path
        with rasterio.open(p) as src:
            img = src.read([1, 2, 3]).transpose(1, 2, 0).astype(np.uint8)
            yield {"unit": r.unit, "img": img, "transform": src.transform, "crs": src.crs,
                   "shape": (src.height, src.width), "bounds": src.bounds,
                   "refs": gpd.read_file(root / r.refs_path), "stratum": r.project,
                   "block_xy": (r.bx, r.by), "limits": None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", required=True, choices=["khartoum", "paris", "hot", "mozambique"])
    args = ap.parse_args()
    out = ROOT / "outputs" / "m3" / args.region
    (out / "predictions").mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    session = inference.load_session()
    load_s = time.perf_counter() - t0
    units = spacenet_units(args.region) if args.region in ("khartoum", "paris") else hot_units(args.region)

    rows, unit_rows, log = [], [], []
    counts = {t: {"tp": 0, "fp": 0, "fn": 0} for t in THRESHOLDS}
    pix_i = pix_u = 0
    matched_all = []
    limits = None
    for u in units:
        t1 = time.perf_counter()
        feats, mask_prob, labels = inference.predict(session, u["img"], u["transform"], u["crs"], u["unit"])
        t_inf = time.perf_counter() - t1
        (out / "predictions" / f"{u['unit']}.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": feats}))
        np.savez_compressed(out / "predictions" / f"{u['unit']}_maps.npz",
                            mask_prob=mask_prob.astype(np.float16), labels=labels.astype(np.int32))
        preds = gpd.GeoDataFrame.from_features(feats, crs=u["crs"]) if feats else gpd.GeoDataFrame(
            {"pred_id": []}, geometry=[], crs=u["crs"])
        refs = u["refs"]
        if refs.crs is None:
            refs = refs.set_crs(4326)
        refs = refs.to_crs(u["crs"]) if len(refs) else refs
        r_rows, c, matched = evaluate_unit(preds, refs)
        for t in THRESHOLDS:
            for k in counts[t]:
                counts[t][k] += c[t][k]
        matched_all += matched
        ref_mask = rasterize(((g, 1) for g in refs.geometry if g is not None and not g.is_empty),
                             out_shape=u["shape"], transform=u["transform"], fill=0, dtype="uint8") \
            if len(refs) else np.zeros(u["shape"], np.uint8)
        pm = mask_prob > inference.PARAMS["confidence_threshold"]
        pix_i += int((pm & (ref_mask > 0)).sum())
        pix_u += int((pm | (ref_mask > 0)).sum())

        # spatial cell of this unit
        b = u["bounds"]
        cen = gpd.GeoSeries.from_xy([(b.left + b.right) / 2], [(b.bottom + b.top) / 2], crs=u["crs"])
        if u["block_xy"] is None:
            cen_m = cen.to_crs(cen.estimate_utm_crs())
            gx, gy = grid_cell(cen_m.x.iloc[0], cen_m.y.iloc[0])
            cell = f"{args.region}_{gx}_{gy}"
        else:
            gx, gy = u["block_xy"]
            cell = f"{u['stratum']}_{gx}_{gy}"
        cen4326 = cen.to_crs(4326)
        unit_rows.append({"unit": u["unit"], "cell_id": cell, "gx": gx, "gy": gy, "stratum": u["stratum"],
                          "lon": cen4326.x.iloc[0], "lat": cen4326.y.iloc[0], "n_ref": len(refs),
                          "n_pred": len(feats), "tp50": c[0.5]["tp"]})
        for r in r_rows:
            r.update({"cell_id": cell, "stratum": u["stratum"], "region": args.region})
        rows += r_rows
        limits = u["limits"]
        log.append({"unit": u["unit"], "n_pred": len(feats), "infer_s": round(t_inf, 3)})
        print(f"{u['unit']}: {len(feats)} preds, {len(refs)} refs, tp {c[0.5]['tp']}, {t_inf:.2f}s", flush=True)

    df = pd.DataFrame(rows)
    df.to_csv(out / "per_prediction.csv", index=False)
    pd.DataFrame(unit_rows).to_csv(out / "units.csv", index=False)
    usable = df.dropna(subset=["prob_mean"]) if len(df) else df
    metrics = {
        "region": args.region, "n_units": len(unit_rows), "n_reference": int(sum(r["n_ref"] for r in unit_rows)),
        "n_predictions": len(df), "n_usable_for_calibration": len(usable),
        "n_excluded_no_instance_stats": int(len(df) - len(usable)),
        "object_level": {f"iou_{t}": prf(counts[t]) for t in THRESHOLDS},
        "mean_iou_of_matched_at_0.5": round(float(np.mean(matched_all)), 4) if matched_all else None,
        "pixel_iou": round(pix_i / max(pix_u, 1), 4),
        "category_counts": df["category"].value_counts().to_dict() if len(df) else {},
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (out / "inference_log.json").write_text(json.dumps({
        "session_load_s": round(load_s, 3), "mean_unit_infer_s": round(float(np.mean([r["infer_s"] for r in log])), 3),
        "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 1),
        "params": inference.PARAMS, "stretch_limits_uint16": limits, "per_unit": log}, indent=2))
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
