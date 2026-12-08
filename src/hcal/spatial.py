"""Spatial cells, buffer rule and evaluation/calibration-pool partitions (pre-registration §3)."""

import numpy as np
import pandas as pd

CELL_M = 1000.0


def grid_cell(x_m: float, y_m: float, size: float = CELL_M) -> tuple[int, int]:
    return int(np.floor(x_m / size)), int(np.floor(y_m / size))


def chebyshev(a, b) -> int:
    return max(abs(a[0] - b[0]), abs(a[1] - b[1]))


def partition(cells: pd.DataFrame, seed: int, strata: str | None = None):
    """cells: one row per cell with columns cell_id, gx, gy (grid coords) and optionally a stratum column.
    Returns (eval_ids, pool_ids, dropped_buffer_ids)."""
    rng = np.random.default_rng(seed)
    groups = [cells] if strata is None else [g for _, g in cells.groupby(strata, sort=True)]
    eval_ids = []
    for g in groups:
        k = max(2, len(g) // 2) if len(g) >= 2 else len(g)
        eval_ids += list(rng.choice(g["cell_id"].to_numpy(), size=min(k, len(g)), replace=False))
    eval_set = set(eval_ids)
    ev = cells[cells.cell_id.isin(eval_set)]
    pool, dropped = [], []
    for _, r in cells[~cells.cell_id.isin(eval_set)].iterrows():
        same = ev if strata is None else ev[ev[strata] == r[strata]]
        near = any(chebyshev((r.gx, r.gy), (e.gx, e.gy)) <= 1 for e in same.itertuples())
        (dropped if near else pool).append(r.cell_id)
    return sorted(eval_set), sorted(pool), sorted(dropped)


def verify_separation(cells: pd.DataFrame, eval_ids, pool_ids, strata: str | None = None) -> bool:
    ev = cells[cells.cell_id.isin(eval_ids)]
    po = cells[cells.cell_id.isin(pool_ids)]
    if set(eval_ids) & set(pool_ids):
        return False
    for p in po.itertuples():
        same = ev if strata is None else ev[ev[strata] == getattr(p, strata)]
        if any(chebyshev((p.gx, p.gy), (e.gx, e.gy)) <= 1 for e in same.itertuples()):
            return False
    return True


# ---------------------------------------------------------------- Amendment 01 (2026-12-08)
ORIENTATION_ANGLE = {"EW": 0.0, "NS": 90.0}  # EW = strips cut west->east (primary); NS = south->north (robustness)


def buffer_split(cells: pd.DataFrame, eval_ids, strata: str | None = None):
    """Given evaluation cells, the pool is every other cell at Chebyshev distance >= 2 from all evaluation
    cells (same stratum only, if strata is given); the rest are discarded buffer cells."""
    eval_set = set(eval_ids)
    ev = cells[cells.cell_id.isin(eval_set)]
    pool, dropped = [], []
    for r in cells[~cells.cell_id.isin(eval_set)].itertuples():
        same = ev if strata is None else ev[ev[strata] == getattr(r, strata)]
        near = any(chebyshev((r.gx, r.gy), (e.gx, e.gy)) <= 1 for e in same.itertuples())
        (dropped if near else pool).append(r.cell_id)
    return sorted(eval_set), sorted(pool), sorted(dropped)


def strip_partitions(cells: pd.DataFrame, n_poly, k: int = 3, orientation: str = "EW"):
    """Amendment 01 §2: balanced strips. Cells are ordered by grid column (EW) or grid row (NS) and cut into
    k contiguous strips holding ~equal numbers of predicted polygons (n_poly: polygons per cell, aligned with
    `cells`). Each strip in turn is the evaluation set; its pool is the remaining cells minus the buffer.
    Returns a list of k (eval_ids, pool_ids, dropped_ids). Uses polygon counts only, never outcomes."""
    ang = np.radians(ORIENTATION_ANGLE[orientation])
    proj = cells[["gx", "gy"]].to_numpy(float) @ np.array([np.cos(ang), np.sin(ang)])
    order = np.argsort(proj, kind="stable")
    n_poly = np.asarray(n_poly, float)
    cum = np.cumsum(n_poly[order]) / n_poly.sum()
    lab = np.empty(len(cells), int)
    lab[order] = np.minimum((np.concatenate([[0], cum[:-1]]) * k).astype(int), k - 1)
    return [buffer_split(cells, cells.cell_id[lab == c].tolist()) for c in range(k)]
