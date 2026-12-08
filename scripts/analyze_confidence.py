"""Phases 6 and 7: is fAIr's per-polygon confidence calibrated, can it be calibrated, and does it help
order human review?

Event being predicted (the "calibration target"):
    y = 1  if the predicted polygon is a true positive at IoU >= 0.5 (Hungarian one-to-one matching,
           see evaluate.py), else 0 (background false alarm, fragment of a real building, poor outline).

Scores compared:
    raw        fAIr's own `confidence` (mean mask probability over the polygon's watershed instance)
    temp       temperature scaling of raw: sigmoid(logit(raw) / T), 1 parameter
    platt      logistic regression on logit(raw), 2 parameters (slope + bias)
    isotonic   isotonic regression on raw (monotone, non-parametric)
    features   logistic regression on 11 per-polygon features already produced by the model's
               mask / boundary / distance maps plus polygon geometry (a learned object-level confidence)

All calibrated scores are *out-of-fold*: chips are grouped into spatial clusters (k-means on chip
centroids) and each cluster is scored by a model fitted on the other clusters, so no score is fitted
on the polygons it is evaluated on, and neighbouring chips do not leak between train and test.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.optimize import minimize_scalar  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402
from sklearn.cluster import KMeans  # noqa: E402
from sklearn.isotonic import IsotonicRegression  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score  # noqa: E402
from sklearn.pipeline import make_pipeline  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs" / "analysis"
FIG = ROOT / "outputs" / "figures"
N_GROUPS = 8
SEED = 0
FEATURES = ["confidence", "log_area", "n_vertices", "prob_std", "prob_min", "prob_p10",
            "frac_prob_gt_0_9", "boundary_mean", "distance_max", "distance_mean", "log_px"]
EPS = 1e-6


def logit(p):
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p))


def ece(y, p, n_bins=10):
    """Expected Calibration Error, equal-width bins: sum_b (n_b / N) * |mean(y_b) - mean(p_b)|."""
    bins = np.minimum((p * n_bins).astype(int), n_bins - 1)
    total = 0.0
    for b in range(n_bins):
        m = bins == b
        if m.any():
            total += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(total)


def spatial_groups(df: pd.DataFrame) -> np.ndarray:
    import rasterio

    cents = {}
    for f in (ROOT / "data" / "khartoum" / "images").glob("*.tif"):
        with rasterio.open(f) as src:
            b = src.bounds
            cents[f.stem] = ((b.left + b.right) / 2, (b.top + b.bottom) / 2)
    chips = sorted(cents)
    km = KMeans(N_GROUPS, n_init=10, random_state=SEED).fit(np.array([cents[c] for c in chips]))
    lut = dict(zip(chips, km.labels_, strict=True))
    pd.DataFrame({"chip": chips, "group": km.labels_,
                  "lon": [cents[c][0] for c in chips], "lat": [cents[c][1] for c in chips]}).to_csv(
        OUT / "chip_spatial_groups.csv", index=False)
    return df["chip"].map(lut).to_numpy()


def fit_temperature(z, y):
    def nll(t):
        p = 1 / (1 + np.exp(-z / t))
        p = np.clip(p, EPS, 1 - EPS)
        return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))
    return minimize_scalar(nll, bounds=(0.05, 50), method="bounded").x


def out_of_fold(df, groups):
    y = df["y"].to_numpy()
    z = logit(df["confidence"].to_numpy())
    X = df[FEATURES].to_numpy()
    oof = {k: np.zeros(len(df)) for k in ("temp", "platt", "isotonic", "features")}
    temps = []
    for g in np.unique(groups):
        te, tr = groups == g, groups != g
        t = fit_temperature(z[tr], y[tr])
        temps.append(t)
        oof["temp"][te] = 1 / (1 + np.exp(-z[te] / t))
        platt = LogisticRegression(C=1e6).fit(z[tr, None], y[tr])
        oof["platt"][te] = platt.predict_proba(z[te, None])[:, 1]
        iso = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(df["confidence"][tr], y[tr])
        oof["isotonic"][te] = iso.predict(df["confidence"][te])
        lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(X[tr], y[tr])
        oof["features"][te] = lr.predict_proba(X[te])[:, 1]
    full_lr = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(X, y)
    coefs = dict(zip(FEATURES, np.round(full_lr[-1].coef_[0], 3).tolist(), strict=True))
    return oof, temps, coefs


def review_curve(order_scores, is_error, rng=None):
    """Cumulative number of errors found when reviewing in ascending order of score (lowest first).
    Ties are broken randomly."""
    rng = rng or np.random.default_rng(SEED)
    tiebreak = rng.random(len(order_scores))
    idx = np.lexsort((tiebreak, order_scores))
    return np.cumsum(is_error[idx])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / "outputs" / "eval" / "per_prediction.csv")
    df = df.dropna(subset=["prob_mean"]).reset_index(drop=True)
    df["y"] = df["tp_iou50"].astype(int)
    df["log_area"] = np.log(df["area_m2"])
    df["log_px"] = np.log(df["px"])
    y = df["y"].to_numpy()
    groups = spatial_groups(df)
    oof, temps, coefs = out_of_fold(df, groups)
    scores = {"raw": df["confidence"].to_numpy(), **oof}

    # ---- Phase 6: discrimination + calibration ------------------------------------------------
    calib = {}
    for name, p in scores.items():
        calib[name] = {
            "mean_score": round(float(p.mean()), 4),
            "auroc_correct_vs_incorrect": round(float(roc_auc_score(y, p)), 4),
            "ece_10bin": round(ece(y, p), 4),
            "brier": round(float(brier_score_loss(y, p)), 4),
            "avg_precision_finding_errors_lowest_first": round(
                float(average_precision_score(1 - y, -p)), 4),
        }
    rho, pval = spearmanr(df["confidence"], df["best_iou"])

    # Spatial-cluster bootstrap for the AUROC gain of the feature model over raw confidence
    rng = np.random.default_rng(SEED)
    ug = np.unique(groups)
    diffs = []
    for _ in range(2000):
        pick = rng.choice(ug, len(ug), replace=True)
        idx = np.concatenate([np.where(groups == g)[0] for g in pick])
        if len(np.unique(y[idx])) < 2:
            continue
        diffs.append(roc_auc_score(y[idx], scores["features"][idx]) - roc_auc_score(y[idx], scores["raw"][idx]))
    diffs = np.array(diffs)

    # Reliability diagram
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    edges = np.linspace(0, 1, 11)
    for name, style in [("raw", "o-"), ("temp", "^-"), ("isotonic", "s-"), ("features", "d-")]:
        p = scores[name]
        b = np.minimum((p * 10).astype(int), 9)
        xs = [p[b == k].mean() for k in range(10) if (b == k).sum() >= 10]
        ys = [y[b == k].mean() for k in range(10) if (b == k).sum() >= 10]
        axes[0].plot(xs, ys, style, label=f"{name} (ECE {calib[name]['ece_10bin']:.3f})")
    axes[0].plot([0, 1], [0, 1], "k--", lw=1, label="perfect calibration")
    axes[0].set(xlabel="predicted probability polygon is correct", ylabel="observed fraction correct (IoU≥0.5)",
                title="Reliability diagram (out-of-fold, bins with ≥10 polygons)", xlim=(0, 1), ylim=(0, 1))
    axes[0].legend(fontsize=8)
    axes[1].hist([df.confidence[y == 1], df.confidence[y == 0]], bins=edges[4:].tolist(),
                 label=["correct (TP)", "incorrect (FP)"], color=["tab:green", "tab:red"])
    axes[1].set(xlabel="fAIr raw confidence", ylabel="number of polygons",
                title="Raw confidence by outcome (note floor ≈ 0.44)")
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(FIG / "reliability_and_histogram.png", dpi=150)
    plt.close(fig)

    # ---- Phase 7: review ordering -------------------------------------------------------------
    is_err = 1 - y
    n = len(y)
    n_err = int(is_err.sum())
    budgets = [100, 250, 500, 1000]
    rand_curves = np.array([np.cumsum(is_err[np.random.default_rng(s).permutation(n)]) for s in range(1000)])
    curves = {
        "random (mean of 1000 shuffles)": rand_curves.mean(0),
        "lowest raw confidence first": review_curve(scores["raw"], is_err),
        "lowest isotonic-calibrated first": review_curve(scores["isotonic"], is_err),
        "lowest feature-model score first": review_curve(scores["features"], is_err),
        "oracle (all errors first)": np.minimum(np.arange(1, n + 1), n_err).astype(float),
    }
    review = {"n_predictions": n, "n_errors": n_err, "error_rate": round(n_err / n, 4), "budgets": {}}
    for N in budgets:
        review["budgets"][N] = {k: round(float(v[N - 1]), 1) for k, v in curves.items()}
        lo, hi = np.percentile(rand_curves[:, N - 1], [2.5, 97.5])
        review["budgets"][N]["random_95pct_range"] = [float(lo), float(hi)]
    # The complementary question: how pure are the HIGHEST-scored polygons? (not auto-acceptance,
    # but an estimate of how much a "quick confirm" queue would still contain errors)
    top = {}
    for name in ("raw", "isotonic", "features"):
        idx = np.argsort(-scores[name], kind="stable")
        top[name] = {f"top_{k}": round(float(y[idx[:k]].mean()), 3) for k in (100, 250, 500)}
    review["fraction_correct_among_highest_scored"] = top
    review["fraction_correct_overall"] = round(float(y.mean()), 4)

    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    xs = np.arange(1, n + 1)
    for k, v in curves.items():
        ax.plot(xs, v, label=k, lw=1.6 if "random" not in k else 2.2,
                ls="--" if "oracle" in k else "-")
    ax.set(xlabel="number of polygons reviewed", ylabel="incorrect polygons found",
           title="Review order: errors discovered vs. reviews done", xlim=(0, 1200), ylim=(0, 1200))
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "review_order_curves.png", dpi=150)
    plt.close(fig)

    result = {
        "event": "predicted polygon matches a SpaceNet reference at IoU>=0.5 (Hungarian one-to-one)",
        "n_polygons": n, "n_correct": int(y.sum()), "n_spatial_groups": N_GROUPS,
        "spearman_raw_confidence_vs_best_iou": {"rho": round(float(rho), 4), "p": float(pval)},
        "calibration_out_of_fold": calib,
        "temperature_per_fold": [round(float(t), 3) for t in temps],
        "feature_model_standardised_coefficients": coefs,
        "auroc_gain_features_minus_raw": {
            "point": round(calib["features"]["auroc_correct_vs_incorrect"]
                           - calib["raw"]["auroc_correct_vs_incorrect"], 4),
            "bootstrap_95ci_over_spatial_groups": [round(float(np.percentile(diffs, 2.5)), 4),
                                                   round(float(np.percentile(diffs, 97.5)), 4)],
        },
        "review": review,
    }
    (OUT / "confidence_analysis.json").write_text(json.dumps(result, indent=2))
    df.assign(group=groups, **{f"score_{k}": v for k, v in scores.items()}).to_csv(
        OUT / "per_prediction_scores.csv", index=False)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
