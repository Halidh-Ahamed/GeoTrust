"""Object-level matching of predicted vs reference polygons, and the three-way outcome categories.

Matching (identical to Milestone 2 scripts/evaluate.py):
  * IoU for every intersecting pred/ref pair, in a local metric UTM CRS.
  * Hungarian one-to-one assignment maximising total IoU; TP if IoU >= threshold.
Categories (pre-registered, notes/m3_preregistration.md §6 E5), applied in order:
  1 correct     TP at IoU >= 0.5
  2 merge       >= 2 references each have >= `major` of their own area inside P
  3 fragment    >= `major` of P's area lies inside the union of references
  4 background  < `minor` of P's area lies inside the union of references
  5 ambiguous   anything else
with (major, minor) = (0.5, 0.2) as primary values.
"""

import geopandas as gpd
import numpy as np
from scipy.optimize import linear_sum_assignment

THRESHOLDS = (0.3, 0.5, 0.75)


def clean(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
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
            union = pg.union(rg).area
            m[i, j] = pg.intersection(rg).area / union if union > 0 else 0.0
    return m


def hungarian(ious: np.ndarray, threshold: float) -> dict[int, tuple[int, float]]:
    out = {}
    if ious.size:
        r_idx, c_idx = linear_sum_assignment(-ious)
        for r, c in zip(r_idx, c_idx, strict=True):
            if ious[r, c] >= threshold:
                out[int(r)] = (int(c), float(ious[r, c]))
    return out


def categorize(tp: bool, frac_inside: float, n_refs_majority_inside: int,
               major: float = 0.5, minor: float = 0.2) -> str:
    """`n_refs_majority_inside` must have been computed with the same `major` threshold."""
    if tp:
        return "correct"
    if n_refs_majority_inside >= 2:
        return "merge"
    if frac_inside >= major:
        return "fragment"
    if frac_inside < minor:
        return "background"
    return "ambiguous"


def evaluate_unit(preds: gpd.GeoDataFrame, refs: gpd.GeoDataFrame):
    """Match one inference unit (chip or block). Returns (rows, counts, matched_ious_at_0.5)."""
    preds, refs = clean(preds), clean(refs)
    if len(refs) or len(preds):
        utm = (refs if len(refs) else preds).estimate_utm_crs()
        refs_m, preds_m = refs.to_crs(utm), preds.to_crs(utm)
    else:
        refs_m, preds_m = refs, preds
    ious = iou_matrix(preds_m.geometry, refs_m.geometry)
    per_t = {t: hungarian(ious, t) for t in THRESHOLDS}
    counts = {t: {"tp": len(per_t[t]), "fp": len(preds) - len(per_t[t]), "fn": len(refs) - len(per_t[t])}
              for t in THRESHOLDS}

    ref_union = refs_m.geometry.union_all() if len(refs_m) else None
    ref_areas = refs_m.geometry.area.to_numpy() if len(refs_m) else np.array([])
    tree = refs_m.sindex if len(refs_m) else None
    rows = []
    for i, g in enumerate(preds_m.geometry):
        frac_inside = float(g.intersection(ref_union).area / g.area) if ref_union is not None and g.area > 0 else 0.0
        own_frac = []  # fraction of each intersecting reference's own area inside P
        if tree is not None:
            for j in tree.query(g, predicate="intersects"):
                if ref_areas[j] > 0:
                    own_frac.append(refs_m.geometry.iloc[j].intersection(g).area / ref_areas[j])
        own_frac = np.array(own_frac)
        best = float(ious[i].max()) if ious.shape[1] else 0.0
        best_ref = int(ious[i].argmax()) if ious.shape[1] else -1
        dup = best >= 0.5 and i not in per_t[0.5] and any(v[0] == best_ref for v in per_t[0.5].values())
        row = preds.drop(columns="geometry").iloc[i].to_dict()
        row.update({
            "best_iou": best, "tp_iou30": int(i in per_t[0.3]), "tp_iou50": int(i in per_t[0.5]),
            "tp_iou75": int(i in per_t[0.75]), "duplicate": int(dup), "no_overlap": int(best == 0.0),
            "frac_inside_ref": frac_inside,
            # stored so categories can be recomputed at other thresholds without re-matching
            "n_refs_own_ge_40": int((own_frac >= 0.4).sum()), "n_refs_own_ge_50": int((own_frac >= 0.5).sum()),
            "n_refs_own_ge_60": int((own_frac >= 0.6).sum()),
        })
        row["category"] = categorize(bool(row["tp_iou50"]), frac_inside, row["n_refs_own_ge_50"])
        rows.append(row)
    matched = [v[1] for v in per_t[0.5].values()]
    return rows, counts, matched


def prf(c: dict) -> dict:
    p = c["tp"] / max(c["tp"] + c["fp"], 1)
    r = c["tp"] / max(c["tp"] + c["fn"], 1)
    return {**c, "precision": round(p, 4), "recall": round(r, 4), "f1": round(2 * p * r / max(p + r, 1e-9), 4)}
