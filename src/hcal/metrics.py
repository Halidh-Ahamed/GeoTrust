"""Calibration and ranking metrics, and the paired cluster bootstrap (pre-registration §5)."""

import numpy as np
from sklearn.metrics import roc_auc_score


def ece_width(y, p, n_bins=10):
    """Equal-width ECE: sum_b (n_b/N) |mean(y_b) - mean(p_b)|."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    b = np.minimum((p * n_bins).astype(int), n_bins - 1)
    return float(sum((b == k).mean() * abs(y[b == k].mean() - p[b == k].mean())
                     for k in range(n_bins) if (b == k).any()))


def ece_mass(y, p, n_bins=10):
    """Equal-mass ECE: bins hold (as close as possible) equal numbers of predictions."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    order = np.argsort(p, kind="stable")
    total = 0.0
    for idx in np.array_split(order, n_bins):
        if len(idx):
            total += len(idx) / len(p) * abs(y[idx].mean() - p[idx].mean())
    return float(total)


def brier(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    return float(np.mean((p - y) ** 2))


def brier_reliability(y, p, n_bins=10):
    """Reliability term of the Murphy decomposition (binned): sum_b (n_b/N)(mean p_b - mean y_b)^2."""
    y, p = np.asarray(y, float), np.asarray(p, float)
    b = np.minimum((p * n_bins).astype(int), n_bins - 1)
    return float(sum((b == k).mean() * (p[b == k].mean() - y[b == k].mean()) ** 2
                     for k in range(n_bins) if (b == k).any()))


def auroc(y, p):
    y = np.asarray(y)
    return float(roc_auc_score(y, p)) if len(np.unique(y)) == 2 else float("nan")


METRICS = {"ece": ece_width, "ece_mass": ece_mass, "brier": brier, "brier_rel": brier_reliability,
           "auroc": auroc}


def all_metrics(y, p):
    return {k: f(y, p) for k, f in METRICS.items()}


def cluster_bootstrap(cells, fn, n_boot=2000, seed=0, strata=None):
    """Paired cluster bootstrap. `fn(idx)` returns a number (or dict of numbers) computed on row indices idx.
    If `strata` (one label per row, constant within a cell) is given, cells are resampled within each stratum
    (Amendment 01 §5: HOT blocks resampled within project). strata=None reproduces the original behaviour.
    Returns array (n_boot,) or dict of arrays."""
    cells = np.asarray(cells)
    uc = np.unique(cells)
    rows = {c: np.where(cells == c)[0] for c in uc}
    if strata is None:
        groups = [uc]
    else:
        strata = np.asarray(strata)
        st_of = {c: strata[rows[c][0]] for c in uc}
        groups = [np.array([c for c in uc if st_of[c] == s]) for s in sorted(set(st_of.values()))]
    rng = np.random.default_rng(seed)
    out = []
    for _ in range(n_boot):
        if strata is None:
            pick = rng.choice(uc, len(uc), replace=True)
        else:
            pick = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        idx = np.concatenate([rows[c] for c in pick])
        out.append(fn(idx))
    if isinstance(out[0], dict):
        return {k: np.array([o[k] for o in out]) for k in out[0]}
    return np.array(out)


def ci(a):
    a = np.asarray(a, float)
    a = a[~np.isnan(a)]
    return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))] if len(a) else [None, None]


def ece_width_many(y, P, n_bins=10):
    """Equal-width ECE for many score vectors at once (rows of P, shape (S, N)) against the same labels y.
    Numerically identical to [ece_width(y, p) for p in P]; used for the Amendment 01 §4 evaluation-sample
    bootstrap of the seed-median ECE."""
    y = np.asarray(y, float)
    P = np.atleast_2d(np.asarray(P, float))
    S, N = P.shape
    b = np.minimum((P * n_bins).astype(int), n_bins - 1) + n_bins * np.arange(S)[:, None]
    cnt = np.bincount(b.ravel(), minlength=S * n_bins).reshape(S, n_bins)
    sp = np.bincount(b.ravel(), weights=P.ravel(), minlength=S * n_bins).reshape(S, n_bins)
    sy = np.bincount(b.ravel(), weights=np.broadcast_to(y, P.shape).ravel(), minlength=S * n_bins).reshape(S, n_bins)
    return np.abs(sy - sp).sum(1) / N
