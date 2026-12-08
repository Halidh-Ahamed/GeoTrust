"""Calibrators (pre-registration §4). Each has fit(df) and predict(df) -> P(correct)."""

import numpy as np
from scipy.optimize import minimize_scalar
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["confidence", "log_area", "n_vertices", "prob_std", "prob_min", "prob_p10",
            "frac_prob_gt_0_9", "boundary_mean", "distance_max", "distance_mean", "log_px"]
EPS = 1e-6


def logit(p):
    p = np.clip(np.asarray(p, dtype=float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def sigmoid(z):
    return 1 / (1 + np.exp(-z))


class Raw:
    name = "raw"

    def fit(self, df):
        return self

    def predict(self, df):
        return df["confidence"].to_numpy(dtype=float)

    def logit(self, df):
        return logit(self.predict(df))


class _Degenerate:
    """Constant (k+1)/(n+2) for single-class samples."""

    def __init__(self, y):
        self.p = (y.sum() + 1) / (len(y) + 2)


class Platt:
    name = "platt"

    def fit(self, df):
        y = df["y"].to_numpy()
        self.deg = _Degenerate(y) if len(np.unique(y)) < 2 else None
        if self.deg is None:
            self.m = LogisticRegression(C=1e6).fit(logit(df["confidence"])[:, None], y)
        return self

    def logit(self, df):
        if self.deg is not None:
            return np.full(len(df), logit(self.deg.p))
        return self.m.decision_function(logit(df["confidence"])[:, None])

    def predict(self, df):
        return sigmoid(self.logit(df))


class Isotonic:
    name = "isotonic"

    def fit(self, df):
        y = df["y"].to_numpy()
        self.deg = _Degenerate(y) if len(np.unique(y)) < 2 else None
        if self.deg is None:
            self.m = IsotonicRegression(out_of_bounds="clip", y_min=0, y_max=1).fit(df["confidence"], y)
        return self

    def predict(self, df):
        if self.deg is not None:
            return np.full(len(df), self.deg.p)
        return self.m.predict(df["confidence"])


class FeatureLR:
    name = "features"

    def fit(self, df):
        y = df["y"].to_numpy()
        self.deg = _Degenerate(y) if len(np.unique(y)) < 2 else None
        if self.deg is None:
            self.m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(
                df[FEATURES].to_numpy(), y)
        return self

    def logit(self, df):
        if self.deg is not None:
            return np.full(len(df), logit(self.deg.p))
        return self.m.decision_function(df[FEATURES].to_numpy())

    def predict(self, df):
        return sigmoid(self.logit(df))


class Temperature:
    name = "temperature"

    def fit(self, df):
        z, y = logit(df["confidence"]), df["y"].to_numpy()

        def nll(t):
            p = np.clip(sigmoid(z / t), EPS, 1 - EPS)
            return -np.mean(y * np.log(p) + (1 - y) * np.log(1 - p))

        self.t = minimize_scalar(nll, bounds=(0.05, 50), method="bounded").x
        return self

    def predict(self, df):
        return sigmoid(logit(df["confidence"]) / self.t)


class InterceptUpdate:
    """Keep a fitted source model's logit as a fixed offset; fit only an additive shift b on local data
    by maximum likelihood, bounded to [-10, 10]."""

    def __init__(self, source):
        self.source = source
        self.name = f"{source.name}+local_intercept"

    def fit(self, df):
        z, y = self.source.logit(df), df["y"].to_numpy()

        def nll(b):
            p = np.clip(sigmoid(z + b), EPS, 1 - EPS)
            return -np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))

        self.b = minimize_scalar(nll, bounds=(-10, 10), method="bounded").x
        return self

    def predict(self, df):
        return sigmoid(self.source.logit(df) + self.b)
