"""Milestone 3 supplementary analyses that the pre-registration / Amendment 01 call for but that the main stages
did not produce. All are EXPLORATORY or SENSITIVITY analyses; none changes a confirmatory verdict (P1-P5).

  iou        pre-registration §2: matching at IoU 0.3 and 0.75 "reported as sensitivity analyses only".
             The event y is redefined at that threshold and every calibrator is refitted on SOURCE labels at that
             threshold (destination labels never used for fitting). Same evaluation sets as the primary analysis.
  lopo       Amendment 01 §5: HOT leave-one-project-out (exploratory). Fit on the other four clean projects,
             evaluate on all polygons of the held-out project. One row per project, no pooled CI.
  perproject Per-project breakdown of the E2 transfers into HOT (partition-0 evaluation blocks), descriptive.
  labelshift Diagnostic found during verification (not pre-registered): for every HOT/Mozambique block, shift the
             rasterised OSM references by up to +/-40 px (step 2) and record the shift that maximises pixel
             overlap with the predictions. A large consistent shift suggests label-imagery misregistration.
             Writes hot_label_shift_diagnostic.csv and figures/hot_peru_label_check.png. Changes no analysis.

Usage: python scripts/m3_supplementary.py [iou|lopo|perproject|labelshift|all]
Writes outputs/m3/experiments/supplementary.json
"""

import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from hcal.metrics import all_metrics, ci, cluster_bootstrap, ece_width  # noqa: E402
from m3_experiments import (DIRECTIONS, OUT, REGIONS, boot_strata, crossfit, data, eval_set, fit_all,  # noqa: E402
                            require_check)

SCORES = ("raw", "platt", "isotonic", "features")


def rnd(d):
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()}


def with_threshold(df, col):
    out = df.copy()
    out["y"] = out[col].astype(int)
    return out


def stage_iou():
    res = {"note": "Sensitivity only. y = TP at the stated IoU; calibrators refitted on source labels at that "
                   "IoU. K/P evaluated on all polygons (E1 cross-fitted, primary west->east strips); H on "
                   "partition-0 evaluation blocks. Point estimates plus a cluster-bootstrap CI for "
                   "ECE(Platt) - ECE(raw) on K->P only."}
    for col in ("tp_iou30", "tp_iou50", "tp_iou75"):
        block = {"E1_full_local": {}, "E2_transfer": {}}
        for code in ("K", "P", "H"):
            orig = data(code)[0]  # cached frame; y is swapped in place and restored below
            try:
                data(code)[0]["y"] = orig[col].astype(int)  # crossfit reads labels through data()
                test, preds, _ = crossfit(code, fit_all)
                y = test.y.to_numpy()
                block["E1_full_local"][code] = {"base_rate": round(float(y.mean()), 4),
                                                **{k: rnd(all_metrics(y, preds[k])) for k in SCORES}}
            finally:
                data(code)[0]["y"] = orig["tp_iou50"].astype(int)
        for s, d in DIRECTIONS:
            src = with_threshold(data(s)[0], col)
            test = with_threshold(eval_set(d), col)
            models = fit_all(src)
            y = test.y.to_numpy()
            preds = {k: models[k].predict(test) for k in SCORES}
            row = {"source_base_rate": round(float(src.y.mean()), 4), "dest_base_rate": round(float(y.mean()), 4),
                   **{k: rnd(all_metrics(y, preds[k])) for k in SCORES}}
            if (s, d) == ("K", "P"):
                bs = cluster_bootstrap(test.cell_id.to_numpy(),
                                       lambda idx: ece_width(y[idx], preds["platt"][idx]) - ece_width(y[idx], preds["raw"][idx]),
                                       n_boot=2000, seed=0)
                row["ece_platt_minus_raw_ci"] = ci(bs)
            block["E2_transfer"][f"{s}->{d}"] = row
        res[col] = block
        print(col, "done", flush=True)
    return res


def stage_lopo():
    df, _ = data("H")
    out = {"note": "Exploratory. Fit on the other four clean HOT projects (all polygons); evaluate on every "
                   "polygon of the held-out project. Projects are tens to thousands of km apart, so separation "
                   "holds. Block-cluster bootstrap CIs within the held-out project."}
    for p in sorted(df.stratum.unique()):
        train, test = df[df.stratum != p], df[df.stratum == p]
        models = fit_all(train)
        y = test.y.to_numpy()
        preds = {k: models[k].predict(test) for k in SCORES}
        row = {"n_eval": len(test), "n_blocks": int(test.cell_id.nunique()), "base_rate": round(float(y.mean()), 4),
               "train_base_rate": round(float(train.y.mean()), 4),
               **{k: rnd(all_metrics(y, preds[k])) for k in SCORES}}
        if test.cell_id.nunique() >= 2:
            bs = cluster_bootstrap(test.cell_id.to_numpy(), lambda idx: ece_width(y[idx], preds["platt"][idx]),
                                   n_boot=2000, seed=0)
            row["platt_ece_ci"] = ci(bs)
        else:
            row["platt_ece_ci"] = "not estimable (1 block)"
        out[p] = row
    return out


def stage_perproject():
    out = {}
    for s in ("K", "P", "M"):
        src = data(s)[0]
        test = eval_set("H")
        models = fit_all(src)
        rows = {}
        for p, g in test.groupby("stratum"):
            y = g.y.to_numpy()
            rows[p] = {"n_eval": len(g), "n_blocks": int(g.cell_id.nunique()), "base_rate": round(float(y.mean()), 4),
                       **{k: round(ece_width(y, models[k].predict(g)), 4) for k in ("raw", "platt", "features")}}
        out[f"{s}->H"] = rows
    return {"note": "Descriptive ECE per HOT project on the partition-0 evaluation blocks (small n per project).",
            **out}


def stage_labelshift(max_shift=40, step=2):
    import geopandas as gpd
    import matplotlib
    import numpy as np
    import pandas as pd
    import rasterio
    from rasterio.features import rasterize

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    idx = pd.read_csv(ROOT / "data" / "hot" / "blocks" / "blocks_index.csv")
    rows = []
    for _, u in idx.iterrows():
        region = "mozambique" if u.project.startswith("18515") else "hot"
        with rasterio.open(ROOT / "data" / "hot" / "blocks" / u.block_path) as s:
            h, w, tr, crs = s.height, s.width, s.transform, s.crs
        refs = gpd.read_file(ROOT / "data" / "hot" / "blocks" / u.refs_path).to_crs(crs)
        pr = gpd.read_file(ROOT / "outputs" / "m3" / region / "predictions" / f"{u.unit}.geojson").to_crs(crs)
        if len(refs) == 0 or len(pr) == 0:
            continue
        R = rasterize([(g, 1) for g in refs.geometry], (h, w), transform=tr).astype(float)
        P = rasterize([(g, 1) for g in pr.geometry], (h, w), transform=tr).astype(float)
        m = max_shift
        best = (-1.0, 0, 0)
        for dy in range(-m, m + 1, step):
            for dx in range(-m, m + 1, step):
                Rs = np.roll(np.roll(R, dy, 0), dx, 1)
                inter = (Rs * P)[m:-m, m:-m].sum()
                uni = ((Rs + P) > 0)[m:-m, m:-m].sum()
                iou = inter / uni if uni else 0.0
                if iou > best[0]:
                    best = (iou, dy, dx)
        inter = (R * P)[m:-m, m:-m].sum()
        uni = ((R + P) > 0)[m:-m, m:-m].sum()
        px_m = abs(tr.a) * 111320 * np.cos(np.radians(tr.f)) if crs.is_geographic else abs(tr.a)
        rows.append(dict(project=u.project, unit=u.unit, iou0=inter / uni, best_iou=best[0], dy=best[1], dx=best[2],
                         at_search_edge=bool(max(abs(best[1]), abs(best[2])) >= m),
                         shift_m=round(float(np.hypot(best[1], best[2]) * px_m), 1)))
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "hot_label_shift_diagnostic.csv", index=False)
    peru = idx[idx.project == "29145_Peru"].sort_values("n_osm_refs")
    fig, axs = plt.subplots(1, 2, figsize=(14, 7))
    for ax, (_, u) in zip(axs, [peru.iloc[-1:].iterrows().__next__(), peru.iloc[[len(peru) // 2]].iterrows().__next__()],
                          strict=True):
        with rasterio.open(ROOT / "data" / "hot" / "blocks" / u.block_path) as s:
            img = s.read([1, 2, 3]).transpose(1, 2, 0)
            b, crs = s.bounds, s.crs
        ax.imshow(img, extent=(b.left, b.right, b.bottom, b.top))
        gpd.read_file(ROOT / "data" / "hot" / "blocks" / u.refs_path).to_crs(crs).boundary.plot(ax=ax, color="yellow", lw=0.8)
        gpd.read_file(ROOT / "outputs" / "m3" / "hot" / "predictions" / f"{u.unit}.geojson").to_crs(crs).boundary.plot(
            ax=ax, color="cyan", lw=0.8)
        ax.set_title(f"{u.unit}: yellow = OSM reference, cyan = prediction")
        ax.set_axis_off()
    fig.text(0.01, 0.01, "Imagery: OpenAerialMap contributors (CC BY 4.0). Labels: OpenStreetMap contributors (ODbL).",
             fontsize=8)
    fig.tight_layout()
    fig.savefig(ROOT / "outputs" / "m3" / "figures" / "hot_peru_label_check.png", dpi=110)
    plt.close(fig)
    g = d.groupby("project").agg(blocks=("unit", "size"), pixel_iou_as_is=("iou0", "median"),
                                 pixel_iou_best_shift=("best_iou", "median"), median_shift_m=("shift_m", "median"),
                                 blocks_at_search_edge=("at_search_edge", "sum"))
    return {"note": "Diagnostic only (not pre-registered, found during verification). No analysis was changed.",
            "max_shift_px": max_shift, "per_project": g.round(3).to_dict(orient="index")}


if __name__ == "__main__":
    require_check()
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    f = OUT / "supplementary.json"
    res = json.loads(f.read_text()) if f.exists() else {}
    if which in ("iou", "all"):
        res["iou_sensitivity"] = stage_iou()
    if which in ("lopo", "all"):
        res["hot_leave_one_project_out"] = stage_lopo()
    if which in ("perproject", "all"):
        res["hot_per_project_transfer"] = stage_perproject()
    if which in ("labelshift", "all"):
        res["hot_label_shift"] = stage_labelshift()
    f.write_text(json.dumps(res, indent=2, default=float))
    print("written", f, "regions:", {k: REGIONS[k] for k in REGIONS})
