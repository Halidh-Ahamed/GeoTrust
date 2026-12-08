"""Milestone 3 amendment support: compare spatial partition schemes by data availability ONLY.

No outcome is computed or read here: no labels (y), no scores, no metrics. Counts are of predicted polygons
and spatial cells only, so choosing a scheme cannot be influenced by results.

Every scheme uses the pre-registered 1 km cells (K, P) / 4x4-tile blocks (H) and the pre-registered buffer
rule: a calibration (pool) cell must be at Chebyshev distance >= 2 from every evaluation cell (pool cells
violating this are discarded). Schemes:
  O  original pre-registered: random 50 % of cells as eval (seeds 0-4)
  A  two contiguous halves: cells split at the median of their projection on a direction; one half eval,
     other half pool minus buffer. Directions 0/45/90/135 deg x 2 sides = 8 (heavily overlapping) partitions
  B  spatial K-fold with buffer: cells grouped into k contiguous clusters (k-means on cell centres, k=4 and 5);
     each cluster in turn is the eval set (disjoint eval sets across folds), the rest is pool minus buffer
  S  balanced strips: cells cut into k contiguous strips (west-east or south-north) with ~equal polygon counts;
     each strip in turn is the eval set (disjoint eval sets), the rest is pool minus buffer
  C  fixed evaluation area: the B-cluster (k=4) whose centre is closest to the region centroid is the one eval
     area; the pool is everything else minus buffer (1 partition)
Output: outputs/m3/experiments/partition_options.json and .md
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from hcal.spatial import chebyshev, partition, verify_separation  # noqa: E402

REGIONS = {"K": "khartoum", "P": "paris", "H": "hot", "M": "mozambique"}
NS = [25, 50, 100, 200]
OUT = ROOT / "outputs" / "m3" / "experiments"


def load(code):
    d = ROOT / "outputs" / "m3" / REGIONS[code]
    df = pd.read_csv(d / "per_prediction.csv", usecols=["pred_id", "cell_id", "prob_mean"])
    df = df.dropna(subset=["prob_mean"])  # same usable set as the analyses (no outcome used)
    units = pd.read_csv(d / "units.csv")
    cells = units.groupby("cell_id").agg(gx=("gx", "first"), gy=("gy", "first"), stratum=("stratum", "first"))
    cells["n_poly"] = df.groupby("cell_id").size().reindex(cells.index).fillna(0).astype(int)
    return cells.reset_index()


def apply(cells, eval_ids, strata=None):
    ev = cells[cells.cell_id.isin(eval_ids)]
    pool, dropped = [], []
    for r in cells[~cells.cell_id.isin(eval_ids)].itertuples():
        same = ev if strata is None else ev[ev[strata] == getattr(r, strata)]
        (dropped if any(chebyshev((r.gx, r.gy), (e.gx, e.gy)) <= 1 for e in same.itertuples()) else pool).append(
            r.cell_id)
    assert verify_separation(cells, list(eval_ids), pool, strata)
    return list(eval_ids), pool, dropped


def summarise(cells, parts):
    rows = []
    n_of = cells.set_index("cell_id").n_poly
    for ev, pool, dropped in parts:
        rows.append({"eval_cells": len(ev), "pool_cells": len(pool), "buffer_cells": len(dropped),
                     "eval_polys": int(n_of[ev].sum()), "pool_polys": int(n_of[pool].sum()),
                     "buffer_polys": int(n_of[dropped].sum())})
    t = pd.DataFrame(rows)
    evsets = [set(p[0]) for p in parts]
    overlap = [len(a & b) / max(len(a | b), 1) for i, a in enumerate(evsets) for b in evsets[i + 1:]]
    return {
        "n_partitions": len(parts),
        "per_partition": rows,
        "pool_polys_min": int(t.pool_polys.min()), "pool_polys_median": float(t.pool_polys.median()),
        "eval_polys_min": int(t.eval_polys.min()), "eval_polys_median": float(t.eval_polys.median()),
        "buffer_cells_median": float(t.buffer_cells.median()),
        "feasible_n_in_all_partitions": [n for n in NS if (t.pool_polys >= n).all()],
        "feasible_n_in_some_partitions": [n for n in NS if (t.pool_polys >= n).any()],
        "mean_jaccard_overlap_of_eval_sets": round(float(np.mean(overlap)), 3) if overlap else None,
        "eval_sets_disjoint": bool(all(o == 0 for o in overlap)) if overlap else None,
    }


def scheme_O(cells, strata):
    return [partition(cells, seed=s, strata=strata) for s in range(5)]


def scheme_A(cells):
    xy = cells[["gx", "gy"]].to_numpy(float)
    parts = []
    for ang in (0, 45, 90, 135):
        v = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))])
        proj = xy @ v
        med = np.median(proj)
        for side in (0, 1):
            ev = cells.cell_id[(proj <= med) if side == 0 else (proj > med)].tolist()
            parts.append(apply(cells, ev))
    return parts


def kclusters(cells, k):
    km = KMeans(k, n_init=20, random_state=0).fit(cells[["gx", "gy"]].to_numpy(float))
    return km.labels_, km.cluster_centers_


def scheme_B(cells, k):
    lab, _ = kclusters(cells, k)
    return [apply(cells, cells.cell_id[lab == c].tolist()) for c in range(k)]


def scheme_S(cells, k, ang):
    """Balanced strips: cells ordered by projection on a direction and cut into k contiguous strips holding
    ~equal numbers of polygons; each strip in turn is the eval set (disjoint), rest is pool minus buffer."""
    v = np.array([np.cos(np.radians(ang)), np.sin(np.radians(ang))])
    proj = cells[["gx", "gy"]].to_numpy(float) @ v
    order = np.argsort(proj, kind="stable")
    cum = np.cumsum(cells.n_poly.to_numpy()[order]) / cells.n_poly.sum()
    lab = np.empty(len(cells), int)
    lab[order] = np.minimum((np.concatenate([[0], cum[:-1]]) * k).astype(int), k - 1)
    return [apply(cells, cells.cell_id[lab == c].tolist()) for c in range(k)]


def scheme_C(cells):
    lab, cen = kclusters(cells, 4)
    centroid = cells[["gx", "gy"]].to_numpy(float).mean(0)
    c = int(np.argmin(((cen - centroid) ** 2).sum(1)))
    return [apply(cells, cells.cell_id[lab == c].tolist())]


def scheme_H_leave_project_out(cells):
    return [apply(cells, cells.cell_id[cells.stratum == s].tolist(), strata=None) for s in sorted(cells.stratum.unique())]


def main():
    res = {}
    for code in ["K", "P", "H"]:
        cells = load(code)
        r = {"n_cells": len(cells), "n_polys": int(cells.n_poly.sum()),
             "grid_extent_cells": [int(cells.gx.max() - cells.gx.min() + 1), int(cells.gy.max() - cells.gy.min() + 1)]}
        if code == "H":
            r["O_original_stratified_random_blocks"] = summarise(cells, scheme_O(cells, "stratum"))
            r["B_leave_one_project_out"] = summarise(cells, scheme_H_leave_project_out(cells))
        else:
            r["O_original_random_cells"] = summarise(cells, scheme_O(cells, None))
            r["A_two_halves_4_directions"] = summarise(cells, scheme_A(cells))
            r["B_spatial_kfold_k4"] = summarise(cells, scheme_B(cells, 4))
            r["B_spatial_kfold_k5"] = summarise(cells, scheme_B(cells, 5))
            r["C_fixed_central_eval_area"] = summarise(cells, scheme_C(cells))
            for k in (3, 4):
                for ang in (0, 90):
                    r[f"S_balanced_strips_k{k}_{'EW' if ang == 0 else 'NS'}"] = summarise(cells, scheme_S(cells, k, ang))
        res[code] = r
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "partition_options.json").write_text(json.dumps(res, indent=2))
    lines = []
    for code, r in res.items():
        lines.append(f"## {REGIONS[code]}: {r['n_cells']} cells, {r['n_polys']} usable predicted polygons, "
                     f"grid extent {r['grid_extent_cells']} cells")
        lines.append("| scheme | partitions | eval polys (min/median) | pool polys (min/median) | buffer cells (median) "
                     "| n feasible in ALL partitions | eval sets disjoint? (mean Jaccard) |")
        lines.append("|---|---|---|---|---|---|---|")
        for k, v in r.items():
            if isinstance(v, dict):
                lines.append(f"| {k} | {v['n_partitions']} | {v['eval_polys_min']} / {v['eval_polys_median']:.0f} | "
                             f"{v['pool_polys_min']} / {v['pool_polys_median']:.0f} | {v['buffer_cells_median']:.0f} | "
                             f"{v['feasible_n_in_all_partitions']} | {v['eval_sets_disjoint']} "
                             f"({v['mean_jaccard_overlap_of_eval_sets']}) |")
        lines.append("")
    (OUT / "partition_options.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
