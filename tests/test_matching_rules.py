"""Synthetic-geometry tests for Hungarian matching and the pre-registered category rules.
Run: .venv/bin/python tests/test_matching_rules.py
"""

import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
from shapely.geometry import box

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hcal.matching import categorize, evaluate_unit, hungarian  # noqa: E402

CRS = 32636  # UTM 36N metres; evaluate_unit re-projects to its own estimated UTM (same zone)
X0, Y0 = 450000, 1720000  # near Khartoum


def sq(x, y, w, h=None):
    return box(X0 + x, Y0 + y, X0 + x + w, Y0 + y + (h if h is not None else w))


def run(preds, refs):
    p = gpd.GeoDataFrame({"pred_id": [f"p{i}" for i in range(len(preds))]}, geometry=preds, crs=CRS)
    r = gpd.GeoDataFrame(geometry=refs, crs=CRS)
    rows, counts, _ = evaluate_unit(p, r)
    return rows, counts


def test_identical_is_correct():
    rows, c = run([sq(0, 0, 10)], [sq(0, 0, 10)])
    assert rows[0]["category"] == "correct" and c[0.5]["tp"] == 1 and c[0.5]["fn"] == 0


def test_duplicate_is_not_second_tp():
    # p0 IoU 0.9 with ref; p1 shifted, IoU ~0.6 with the same ref -> only one TP
    rows, c = run([sq(0, 0, 10, 9), sq(0, 2.5, 10, 10)], [sq(0, 0, 10)])
    assert c[0.5]["tp"] == 1 and c[0.5]["fp"] == 1
    assert rows[0]["tp_iou50"] == 1 and rows[1]["tp_iou50"] == 0
    assert rows[1]["duplicate"] == 1
    assert rows[1]["category"] == "fragment"  # 75 % of its area lies inside the reference


def test_merge():
    rows, _ = run([sq(0, 0, 30, 10)], [sq(0, 0, 10), sq(20, 0, 10)])
    assert rows[0]["category"] == "merge", rows[0]


def test_fragment():
    rows, _ = run([sq(0, 0, 5)], [sq(0, 0, 10)])  # IoU 0.25, fully inside
    assert rows[0]["category"] == "fragment"


def test_background():
    rows, c = run([sq(100, 100, 10)], [sq(0, 0, 10)])
    assert rows[0]["category"] == "background" and rows[0]["no_overlap"] == 1 and c[0.5]["fn"] == 1


def test_ambiguous():
    rows, _ = run([sq(7, 0, 10)], [sq(0, 0, 10)])  # 30 % of pred inside ref, IoU ~0.18
    assert rows[0]["category"] == "ambiguous", rows[0]


def test_hungarian_optimal_not_greedy():
    # greedy by pred order would give p0->r0 (0.6) and leave p1 with r0 only; optimal is p0->r1, p1->r0
    ious = np.array([[0.6, 0.55], [0.7, 0.0]])
    m = hungarian(ious, 0.5)
    assert m == {0: (1, 0.55), 1: (0, 0.7)}


def test_threshold_inclusive():
    assert hungarian(np.array([[0.5]]), 0.5) == {0: (0, 0.5)}


def test_categorize_order():
    assert categorize(True, 0.0, 3) == "correct"
    assert categorize(False, 0.9, 2) == "merge"
    assert categorize(False, 0.5, 1) == "fragment"
    assert categorize(False, 0.19, 0) == "background"
    assert categorize(False, 0.2, 0) == "ambiguous"


if __name__ == "__main__":
    fns = [v for k, v in dict(globals()).items() if k.startswith("test_")]
    for f in fns:
        f()
        print("PASS", f.__name__)
    print(f"{len(fns)} tests passed")


def test_ece_width_many_matches_scalar():
    import numpy as np

    from hcal.metrics import ece_width, ece_width_many
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 500)
    P = rng.random((7, 500))
    P[0, :10] = 1.0  # edge of last bin
    assert np.allclose(ece_width_many(y, P), [ece_width(y, p) for p in P])


def test_stratified_bootstrap_keeps_strata():
    import numpy as np

    from hcal.metrics import cluster_bootstrap
    cells = np.array([1, 1, 2, 3, 3, 4])
    strata = np.array(["a", "a", "a", "b", "b", "b"])
    out = cluster_bootstrap(cells, lambda idx: float((strata[idx] == "a").sum()), n_boot=200, seed=0,
                            strata=strata)
    # stratum a has cells 1 (2 rows) and 2 (1 row): two draws give 2..4 rows of "a"; stratum b never leaks in
    assert out.min() >= 2 and out.max() <= 4
