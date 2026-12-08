"""Milestone 3 experiments E1-E5: notes/m3_preregistration.md as amended by notes/m3_amendment_01.md.

Partitions (Amendment 01 §2, §5):
  K, P   balanced strips, k = 3. "EW" (cut west->east) is PRIMARY; "NS" (south->north) is robustness only and is
         never pooled with EW. Each strip in turn is the evaluation set; pool = other strips minus buffer cells.
  H, M   original pre-registered random-block partitions 0-4. Partition 0 is the analysis set for E1, E2, E4,
         E5; partitions 1-4 are E3 sensitivity only, never pooled. Bootstrap resamples blocks within project.

Stages (run in order; each writes to outputs/m3/experiments/):
  check      partition availability + calibration/evaluation separation check. Counts only: reads no labels.
  transfer   E1 cross-fitted full-local baseline + E2 cross-region transfer (+ Mozambique sensitivity)
  fewshot    E3 few-shot recalibration, reported per strip / partition (nested uncertainty, Amendment §4)
  review     E4 review prioritisation (raw vs Platt equivalence, feature model vs raw, random, oracle)
  categories E5 category shares, threshold sensitivity, fragment-vs-background score separation
Usage: python scripts/m3_experiments.py check|transfer|fewshot|review|categories
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from hcal.calibrators import FeatureLR, InterceptUpdate, Isotonic, Platt, Raw, Temperature  # noqa: E402
from hcal.matching import categorize  # noqa: E402
from hcal.metrics import all_metrics, auroc, ci, cluster_bootstrap, ece_width, ece_width_many  # noqa: E402
from hcal.spatial import partition, strip_partitions, verify_separation  # noqa: E402

OUT = ROOT / "outputs" / "m3" / "experiments"
REGIONS = {"K": "khartoum", "P": "paris", "H": "hot", "M": "mozambique"}
STRATA = {"K": None, "P": None, "H": "stratum", "M": None}
BOOT_STRATA = {"K": None, "P": None, "H": "stratum", "M": "stratum"}  # bootstrap: blocks within project
STRIP_REGIONS = ("K", "P")
ORIENTATIONS = ("EW", "NS")  # EW primary
PRIMARY = "EW"
K_STRIPS = 3
PARTITIONS = [0, 1, 2, 3, 4]
SEEDS = list(range(40))
NS = [25, 50, 100, 200]
N_BOOT = 2000
DIRECTIONS = [("K", "P"), ("P", "K"), ("K", "H"), ("P", "H"), ("H", "K"), ("H", "P")]
SENSITIVITY_DIRECTIONS = [("K", "M"), ("P", "M"), ("H", "M"), ("M", "K"), ("M", "P"), ("M", "H")]


def load(code, outcomes=True):
    d = ROOT / "outputs" / "m3" / REGIONS[code]
    if outcomes:
        df = pd.read_csv(d / "per_prediction.csv")
    else:  # counts-only view used by the separation check: no labels, matching outcomes or categories
        df = pd.read_csv(d / "per_prediction.csv", usecols=["pred_id", "chip", "cell_id", "prob_mean"])
    df = df.dropna(subset=["prob_mean"]).reset_index(drop=True)
    if outcomes:
        df["y"] = df["tp_iou50"].astype(int)
        df["log_area"] = np.log(df["area_m2"])
        df["log_px"] = np.log(df["px"])
    units = pd.read_csv(d / "units.csv")
    cells = units.groupby("cell_id").agg(gx=("gx", "first"), gy=("gy", "first"),
                                         stratum=("stratum", "first")).reset_index()
    df["stratum"] = df.cell_id.map(cells.set_index("cell_id").stratum)
    return df, cells


DATA = {}


def data(code, outcomes=True):
    key = (code, outcomes)
    if key not in DATA:
        DATA[key] = load(code, outcomes)
    return DATA[key]


def units_for(code, orientation=None):
    """List of (unit_label, eval_ids, pool_ids, dropped_ids) for a region.
    K/P: the 3 strips of the given orientation (default primary). H/M: partitions 0-4."""
    df, cells = data(code, outcomes=False)
    if code in STRIP_REGIONS:
        o = orientation or PRIMARY
        n_poly = df.groupby("cell_id").size().reindex(cells.cell_id).fillna(0).to_numpy()
        return [(f"{o}{i}", *p) for i, p in enumerate(strip_partitions(cells, n_poly, K_STRIPS, o))]
    return [(f"part{s}", *partition(cells, seed=s, strata=STRATA[code])) for s in PARTITIONS]


def rows(code, ids):
    df, _ = data(code)
    return df[df.cell_id.isin(set(ids))]


def boot_strata(test, code):
    col = BOOT_STRATA[code]
    return None if col is None else test[col].to_numpy()


def crossfit(code, fit_fn, orientation=None):
    """Amendment §3. K/P: every polygon scored by a calibrator fitted on its own strip's pool (cross-fitting).
    H/M: partition-0 evaluation blocks scored by a calibrator fitted on the partition-0 pool.
    fit_fn(pool_df) -> dict name -> fitted model. Returns (test_df with 'unit', dict name -> scores, n_fit list)."""
    us = units_for(code, orientation) if code in STRIP_REGIONS else units_for(code)[:1]
    parts, scores, nfit = [], {}, []
    for label, ev, po, _ in us:
        test, pool = rows(code, ev), rows(code, po)
        models = fit_fn(pool)
        parts.append(test.assign(unit=label))
        nfit.append(len(pool))
        for k, m in models.items():
            scores.setdefault(k, []).append(m.predict(test))
    return pd.concat(parts), {k: np.concatenate(v) for k, v in scores.items()}, nfit


def eval_set(code):
    """Destination evaluation set for E2/E4/E5. K/P: all polygons (each lies in exactly one primary strip),
    labelled with their primary strip. H/M: partition-0 evaluation blocks."""
    us = units_for(code) if code in STRIP_REGIONS else units_for(code)[:1]
    return pd.concat([rows(code, ev).assign(unit=label) for label, ev, _, _ in us])


def fit_all(train):
    return {"raw": Raw().fit(train), "platt": Platt().fit(train), "isotonic": Isotonic().fit(train),
            "features": FeatureLR().fit(train), "temperature": Temperature().fit(train)}


def boot_metrics(test, preds: dict, extra_pairs=(), code=None):
    """Point metrics + cluster-bootstrap CIs for each score, and paired differences in extra_pairs
    (list of (metric, a, b)) giving a - b."""
    y = test["y"].to_numpy()
    point = {k: all_metrics(y, p) for k, p in preds.items()}

    def fn(idx):
        out = {}
        for k, p in preds.items():
            out[f"{k}|ece"] = ece_width(y[idx], p[idx])
            out[f"{k}|auroc"] = auroc(y[idx], p[idx])
        return out

    bs = cluster_bootstrap(test["cell_id"].to_numpy(), fn, n_boot=N_BOOT, seed=0, strata=boot_strata(test, code))
    units = test["unit"].to_numpy()
    res = {k: {**{m: round(v, 4) for m, v in point[k].items()},
               "ece_ci": ci(bs[f"{k}|ece"]), "auroc_ci": ci(bs[f"{k}|auroc"]),
               "ece_per_unit": {u: round(ece_width(y[units == u], p[units == u]), 4) for u in np.unique(units)}}
           for k, p in preds.items()}
    diffs = {}
    for metric, a, b in extra_pairs:
        d = bs[f"{a}|{metric}"] - bs[f"{b}|{metric}"]
        diffs[f"{metric}:{a}-{b}"] = {"point": round(point[a][metric] - point[b][metric], 4), "ci": ci(d)}
    return res, diffs


# ------------------------------------------------------------------ check
def stage_check():
    """Counts only (Amendment §6): loads pred_id/chip/cell_id/prob_mean, never labels or categories."""
    report, ok = {"amendment": "notes/m3_amendment_01.md", "reads_outcomes": False}, True
    for code in ["K", "P", "H", "M"]:
        df, cells = data(code, outcomes=False)
        n_of = df.groupby("cell_id").size().reindex(cells.cell_id).fillna(0).astype(int)
        n_of.index = cells.cell_id
        schemes = {o: units_for(code, o) for o in ORIENTATIONS} if code in STRIP_REGIONS else {"original": units_for(code)}
        report[code] = {"n_cells": len(cells), "n_polygons": len(df), "schemes": {}}
        for name, us in schemes.items():
            rows_ = []
            for label, ev, po, dr in us:
                sep = verify_separation(cells, ev, po, strata=STRATA[code])
                ok &= sep
                rows_.append({"unit": label, "eval_cells": len(ev), "pool_cells": len(po), "buffer_cells": len(dr),
                              "eval_polygons": int(n_of[ev].sum()), "pool_polygons": int(n_of[po].sum()),
                              "buffer_polygons": int(n_of[dr].sum()), "separation_verified": bool(sep),
                              "few_shot_feasible_n": [n for n in NS if n_of[po].sum() >= n]})
            evsets = [set(u[1]) for u in us]
            jac = [len(x & y) / len(x | y) for i, x in enumerate(evsets) for y in evsets[i + 1:]]
            info = {"units": rows_, "eval_sets_disjoint": all(j == 0 for j in jac),
                    "mean_jaccard_eval_sets": round(float(np.mean(jac)), 3)}
            if code in STRIP_REGIONS:  # every polygon evaluated exactly once per orientation
                covered = sorted(c for x in evsets for c in x)
                info["eval_strips_cover_all_cells_once"] = covered == sorted(cells.cell_id)
                ok &= info["eval_strips_cover_all_cells_once"] and info["eval_sets_disjoint"]
            report[code]["schemes"][name] = info
    report["all_separation_checks_pass"] = bool(ok)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "separation_check.json").write_text(json.dumps(report, indent=2))
    lines = ["# Separation check (Amendment 01)", "", "Counts only; no labels read.", "",
             "| Region | Scheme | Unit | Eval cells | Pool cells | Buffer cells | Eval polygons | Pool polygons | Separation | Feasible n |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for code in ["K", "P", "H", "M"]:
        for name, info in report[code]["schemes"].items():
            for r in info["units"]:
                lines.append(f"| {REGIONS[code]} | {name} | {r['unit']} | {r['eval_cells']} | {r['pool_cells']} | "
                             f"{r['buffer_cells']} | {r['eval_polygons']} | {r['pool_polygons']} | "
                             f"{'PASS' if r['separation_verified'] else 'FAIL'} | {r['few_shot_feasible_n']} |")
    lines += ["", f"**All checks pass: {report['all_separation_checks_pass']}**"]
    (OUT / "separation_check.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if not ok:
        raise SystemExit("SEPARATION CHECK FAILED: stop (pre-registration §8)")


def require_check():
    f = OUT / "separation_check.json"
    if not f.exists() or not json.loads(f.read_text()).get("all_separation_checks_pass"):
        raise SystemExit("Run and pass `check` first (Amendment 01).")


# ------------------------------------------------------------------ transfer
def stage_transfer():
    require_check()
    res = {"E1_within_region_full_local": {}, "E1_robustness_NS": {}, "E2_transfer": {},
           "E2_sensitivity_mozambique": {},
           "notes": "K/P: E1 cross-fitted over all polygons (primary EW strips); E2 evaluated on all destination "
                    "polygons. H/M: partition 0. CIs: cell/block cluster bootstrap (H/M within project); fitted "
                    "calibrators treated as fixed (evaluation-sample uncertainty only)."}
    for code in ["K", "P", "H", "M"]:
        orients = [PRIMARY, "NS"] if code in STRIP_REGIONS else [None]
        for o in orients:
            test, preds, nfit = crossfit(code, fit_all, o)
            r, _ = boot_metrics(test, preds, code=code)
            key = "E1_robustness_NS" if o == "NS" else "E1_within_region_full_local"
            res[key][code] = {"n_fit_per_unit": nfit, "n_eval": len(test),
                              "eval_base_rate": round(float(test.y.mean()), 4), **r}
    for key, dirs in (("E2_transfer", DIRECTIONS), ("E2_sensitivity_mozambique", SENSITIVITY_DIRECTIONS)):
        for s, d in dirs:
            src, _ = data(s)
            test = eval_set(d)
            models = fit_all(src)
            preds = {k: m.predict(test) for k, m in models.items()}
            r, diffs = boot_metrics(test, preds, code=d,
                                    extra_pairs=[("ece", "platt", "raw"), ("ece", "isotonic", "raw"),
                                                 ("ece", "features", "raw"), ("auroc", "features", "raw"),
                                                 ("auroc", "platt", "raw")])
            local = res["E1_within_region_full_local"][d]
            gap = {k: round(r[k]["ece"] - local[k]["ece"], 4) for k in ("platt", "isotonic", "features")}
            res[key][f"{s}->{d}"] = {"n_fit": len(src), "n_eval": len(test),
                                     "source_base_rate": round(float(src.y.mean()), 4),
                                     "dest_eval_base_rate": round(float(test.y.mean()), 4),
                                     "scores": r, "paired_differences": diffs,
                                     "ece_gap_vs_full_local": gap}
            print(s, "->", d, "done", flush=True)
    (OUT / "transfer.json").write_text(json.dumps(res, indent=2))
    plot_reliability()


def plot_reliability():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    for ax, (s, d) in zip(axes.ravel(), DIRECTIONS, strict=True):
        src, _ = data(s)
        test = eval_set(d)
        models = fit_all(src)
        lt, lp, _ = crossfit(d, lambda pool: {"platt": Platt().fit(pool)})
        y = test.y.to_numpy()
        series = {"raw": (y, models["raw"].predict(test)), f"Platt {s}→{d}": (y, models["platt"].predict(test)),
                  f"isotonic {s}→{d}": (y, models["isotonic"].predict(test)),
                  f"features {s}→{d}": (y, models["features"].predict(test)),
                  f"full local Platt ({d}, {'cross-fitted' if d in STRIP_REGIONS else 'partition 0'})": (lt.y.to_numpy(), lp["platt"])}
        for (name, (yy, p)), st in zip(series.items(), ["o-", "^-", "s-", "d-", "x--"], strict=True):
            b = np.minimum((p * 10).astype(int), 9)
            xs = [p[b == k].mean() for k in range(10) if (b == k).sum() >= 10]
            ys = [yy[b == k].mean() for k in range(10) if (b == k).sum() >= 10]
            ax.plot(xs, ys, st, ms=4, label=f"{name} (ECE {ece_width(yy, p):.3f})")
        ax.plot([0, 1], [0, 1], "k:", lw=1)
        where = "all polygons" if d in STRIP_REGIONS else "partition-0 eval blocks"
        ax.set(xlim=(0, 1), ylim=(0, 1), title=f"{REGIONS[s]} → {REGIONS[d]} ({where})",
               xlabel="predicted P(correct)", ylabel="observed fraction correct")
        ax.legend(fontsize=7)
    fig.tight_layout()
    (ROOT / "outputs" / "m3" / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(ROOT / "outputs" / "m3" / "figures" / "reliability_transfer.png", dpi=140)
    plt.close(fig)


# ------------------------------------------------------------------ few-shot
def clustered_sample(pool, n, rng):
    cells = np.asarray(pool.cell_id.unique(), dtype=object)  # plain array: same order as before, no warning
    rng.shuffle(cells)
    taken = []
    for c in cells:
        part = pool[pool.cell_id == c]
        taken.append(part.iloc[rng.permutation(len(part))])
        if sum(len(t) for t in taken) >= n:
            break
    return pd.concat(taken).iloc[:n]


UNIT_RNG_KEY = {"EW0": 0, "EW1": 1, "EW2": 2, "NS0": 10, "NS1": 11, "NS2": 12,
                "part0": 20, "part1": 21, "part2": 22, "part3": 23, "part4": 24}
FEWSHOT_METHODS = ["local Platt", "source Platt + local intercept", "source features + local intercept",
                   "local isotonic"]


def stage_fewshot():
    """Amendment §4: nested design region -> orientation -> strip -> seed. Draws depend only on the destination
    unit and seed (same draws for every source). Nothing is pooled across strips, orientations or partitions."""
    require_check()
    pairs = [("K", "P"), ("P", "K"), ("K", "H"), ("P", "H")]
    records, summ, overlap = [], [], []
    for s, d in pairs:
        src, _ = data(s)
        src_platt, src_feat = Platt().fit(src), FeatureLR().fit(src)
        schemes = [(o, units_for(d, o)) for o in ORIENTATIONS] if d in STRIP_REGIONS else [("original", units_for(d))]
        for scheme, us in schemes:
            for label, ev, po, _ in us:
                test, pool = rows(d, ev), rows(d, po)
                y = test.y.to_numpy()
                cells, strata = test.cell_id.to_numpy(), boot_strata(test, d)
                base = dict(pair=f"{s}->{d}", scheme=scheme, unit=label,
                            primary=bool(scheme == PRIMARY or label == "part0"))
                for method, p in [("raw (no local recalibration)", Raw().predict(test)),
                                  ("full source Platt", src_platt.predict(test)),
                                  ("full source features", src_feat.predict(test)),
                                  ("full local Platt (reference)", Platt().fit(pool).predict(test))]:
                    records.append({**base, "n": 0 if "local Platt (ref" not in method else len(pool), "seed": -1,
                                    "method": method, "degenerate": False, **all_metrics(y, p)})
                for n in NS:
                    if len(pool) < n:
                        records.append({**base, "n": n, "seed": -1, "method": "INFEASIBLE (pool too small)",
                                        "degenerate": False})
                        continue
                    P = {m: [] for m in FEWSHOT_METHODS}
                    ids, degs = [], []
                    for seed in SEEDS:
                        rng = np.random.default_rng(10_000 * UNIT_RNG_KEY[label] + 100 * n + seed)
                        sample = clustered_sample(pool, n, rng)
                        ids.append(set(sample.pred_id.astype(str) + "@" + sample.chip.astype(str)))
                        deg = sample.y.nunique() < 2
                        degs.append(deg)
                        fits = {"local Platt": Platt().fit(sample),
                                "source Platt + local intercept": InterceptUpdate(src_platt).fit(sample),
                                "source features + local intercept": InterceptUpdate(src_feat).fit(sample)}
                        if n >= 100:
                            fits["local isotonic"] = Isotonic().fit(sample)
                        for m, f in fits.items():
                            p = f.predict(test)
                            P[m].append(p)
                            records.append({**base, "n": n, "seed": seed, "method": m, "degenerate": deg,
                                            **all_metrics(y, p)})
                    jac = [len(a & b) / len(a | b) for i, a in enumerate(ids) for b in ids[i + 1:]]
                    overlap.append({**base, "n": n, "pool_polygons": len(pool),
                                    "mean_pairwise_jaccard_of_draws": round(float(np.mean(jac)), 4)})
                    # evaluation-sample uncertainty of the seed-median ECE (cluster bootstrap over eval cells)
                    mats = {m: np.vstack(v) for m, v in P.items() if v}
                    bs = cluster_bootstrap(cells, lambda idx: {m: float(np.median(ece_width_many(y[idx], M[:, idx])))
                                                               for m, M in mats.items()},
                                           n_boot=N_BOOT, seed=0, strata=strata)
                    for m, M in mats.items():
                        e = ece_width_many(y, M)
                        summ.append({**base, "method": m, "n": n, "pool_polygons": len(pool), "n_eval": len(test),
                                     "reps": len(e), "ece_median": float(np.median(e)),
                                     "ece_p2.5": float(np.percentile(e, 2.5)),
                                     "ece_p97.5": float(np.percentile(e, 97.5)),
                                     "ece_median_evalboot_ci": ci(bs[m]),
                                     "p_ece_le_0.05": float((e <= 0.05).mean()),
                                     "degenerate_rate": float(np.mean(degs))})
                print(s, "->", d, scheme, label, "done", flush=True)
    df = pd.DataFrame(records)
    df.to_csv(OUT / "fewshot_records.csv", index=False)
    summ = pd.DataFrame(summ)
    # descriptive AUROC/Brier medians per unit
    agg = (df[df.seed >= 0].groupby(["pair", "scheme", "unit", "method", "n"])
           .agg(brier_median=("brier", "median"), auroc_median=("auroc", "median"),
                auroc_p2_5=("auroc", lambda a: a.quantile(0.025)), auroc_p97_5=("auroc", lambda a: a.quantile(0.975)))
           .reset_index())
    summ = summ.merge(agg, on=["pair", "scheme", "unit", "method", "n"], how="left")
    summ.to_csv(OUT / "fewshot_summary.csv", index=False)
    pd.DataFrame(overlap).to_csv(OUT / "fewshot_draw_overlap.csv", index=False)
    # geographic variability: range of per-unit seed medians (no CI from 3 or 5 units)
    geo = (summ.groupby(["pair", "scheme", "method", "n"]).ece_median
           .agg(units="count", min_of_unit_medians="min", max_of_unit_medians="max").reset_index())
    geo.to_csv(OUT / "fewshot_geographic_range.csv", index=False)
    infeasible = df[df.method == "INFEASIBLE (pool too small)"][["pair", "scheme", "unit", "n"]].to_dict("records")

    def worst_strip(pair, scheme):
        g = summ[(summ.pair == pair) & (summ.scheme == scheme) & (summ.method == "source Platt + local intercept")]
        units = sorted(u for u in g.unit.unique())
        per_n = {}
        for n in NS:
            h = g[g.n == n]
            ok = {u: bool(len(h[h.unit == u]) and (h[h.unit == u].ece_median.iloc[0] <= 0.05)
                          and (h[h.unit == u]["ece_p97.5"].iloc[0] <= 0.08)) for u in units}
            per_n[n] = {"every_strip_passes": bool(len(h) == len(units) and all(ok.values())), "per_strip": ok}
        hit = [n for n in NS if per_n[n]["every_strip_passes"]]
        return {"smallest_n_every_strip": hit[0] if hit else None,
                "success_n_le_100": bool(hit and hit[0] <= 100), "by_n": per_n}

    p3 = {"rule": "Amendment 01 §4: smallest n with median ECE <= 0.05 and 97.5th pct <= 0.08 over 40 seeds "
                  "in EACH of the 3 west->east Paris strips; success if n <= 100",
          "P3_confirmatory_K->P_EW": worst_strip("K->P", "EW"),
          "robustness_K->P_NS": worst_strip("K->P", "NS")}
    (OUT / "fewshot_P3.json").write_text(json.dumps({"P3": p3, "infeasible": infeasible}, indent=2, default=float))
    plot_fewshot(summ)


def plot_fewshot(summ):
    import matplotlib
    import matplotlib.ticker

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    pairs = summ.pair.unique()
    fig, axes = plt.subplots(1, len(pairs), figsize=(5 * len(pairs), 4.4), squeeze=False)
    for ax, pair in zip(axes[0], pairs, strict=True):
        g = summ[(summ.pair == pair) & (summ.scheme.isin([PRIMARY, "original"]))]
        g = g[(g.scheme == PRIMARY) | (g.unit == "part0")]
        for method, color in zip(["local Platt", "source Platt + local intercept"], ["C0", "C1"], strict=True):
            for u, h in g[g.method == method].groupby("unit"):
                h = h.sort_values("n")
                ax.plot(h.n, h.ece_median, "o-", color=color, alpha=0.8,
                        label=f"{method}" if u in ("EW0", "part0") else None)
                ax.fill_between(h.n, h["ece_p2.5"], h["ece_p97.5"], color=color, alpha=0.08)
        ax.axhline(0.05, color="red", lw=0.8)
        unit_note = "one line per west→east strip" if pair[-1] in STRIP_REGIONS else "HOT partition 0"
        ax.set(xscale="log", xticks=NS, xticklabels=NS, title=f"few-shot {pair} ({unit_note})",
               xlabel="local reviewed polygons n", ylabel="ECE (seed median, 2.5–97.5 % seed band)", ylim=(0, None))
        ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(ROOT / "outputs" / "m3" / "figures" / "fewshot_ece.png", dpi=140)
    plt.close(fig)


# ------------------------------------------------------------------ review
def errors_found(order_scores, is_err, tiebreak, fracs):
    idx = np.lexsort((tiebreak, order_scores))
    cum = np.cumsum(is_err[idx])
    n = len(is_err)
    return {f: float(cum[max(int(round(f * n)), 1) - 1]) for f in fracs}, cum


def stage_review():
    require_check()
    fracs = [0.05, 0.10, 0.25, 0.50]
    res = {}
    curves_for_plot = {}
    for s, d in DIRECTIONS + [("K", "M")]:
        src, _ = data(s)
        test = eval_set(d)
        is_err = 1 - test.y.to_numpy()
        n = len(is_err)
        tb = np.random.default_rng(0).random(n)
        raw = Raw().predict(test)
        platt = Platt().fit(src).predict(test)
        feat = FeatureLR().fit(src).predict(test)
        tau = kendalltau(raw, platt).statistic
        same_order = bool(np.array_equal(np.lexsort((tb, raw)), np.lexsort((tb, platt))))
        e_raw, c_raw = errors_found(raw, is_err, tb, fracs)
        e_platt, _ = errors_found(platt, is_err, tb, fracs)
        e_feat, c_feat = errors_found(feat, is_err, tb, fracs)
        rand = np.array([np.cumsum(is_err[np.random.default_rng(k).permutation(n)]) for k in range(1000)])
        rand_at = {f: {"mean": float(rand[:, max(int(round(f * n)), 1) - 1].mean()),
                       "p97.5": float(np.percentile(rand[:, max(int(round(f * n)), 1) - 1], 97.5))} for f in fracs}
        oracle = {f: float(min(max(int(round(f * n)), 1), is_err.sum())) for f in fracs}

        def fn(idx):
            ie, tbb = is_err[idx], tb[idx]
            a, _ = errors_found(raw[idx], ie, tbb, fracs)
            b, _ = errors_found(feat[idx], ie, tbb, fracs)
            return {str(f): b[f] - a[f] for f in fracs}

        bs = cluster_bootstrap(test.cell_id.to_numpy(), fn, n_boot=N_BOOT, seed=0, strata=boot_strata(test, d))
        res[f"{s}->{d}"] = {
            "queue": "all polygons" if d in STRIP_REGIONS else "partition-0 evaluation blocks",
            "n_queue": n, "n_errors": int(is_err.sum()), "error_rate": round(float(is_err.mean()), 4),
            "raw_vs_platt": {"kendall_tau": round(float(tau), 6), "identical_order_with_shared_tiebreak": same_order,
                             "note": "Platt is a monotone increasing map of raw confidence, so it cannot change "
                                     "the review order; it is reported only for completeness."},
            "errors_found": {str(f): {"raw": e_raw[f], "platt": e_platt[f], "features": e_feat[f],
                                      "random_mean": rand_at[f]["mean"], "random_p97.5": rand_at[f]["p97.5"],
                                      "oracle": oracle[f],
                                      "raw_beats_random_p97.5": e_raw[f] > rand_at[f]["p97.5"],
                                      "features_minus_raw": {"point": e_feat[f] - e_raw[f], "ci": ci(bs[str(f)])}}
                             for f in fracs},
        }
        curves_for_plot[f"{s}->{d}"] = (c_raw, c_feat, rand.mean(0), np.minimum(np.arange(1, n + 1), is_err.sum()))
        print(s, "->", d, "done", flush=True)
    (OUT / "review.json").write_text(json.dumps(res, indent=2, default=float))
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5))
    for ax, key in zip(axes, ["K->P", "P->K", "K->H"], strict=True):
        c_raw, c_feat, c_rand, c_or = curves_for_plot[key]
        x = np.arange(1, len(c_raw) + 1)
        ax.plot(x, c_rand, lw=2, label="random (mean of 1000)")
        ax.plot(x, c_raw, label="lowest raw first (= lowest Platt first)")
        ax.plot(x, c_feat, label=f"lowest feature-model first ({key.split('->')[0]}-trained)")
        ax.plot(x, c_or, "--", label="oracle")
        ax.set(title=f"Review order on {REGIONS[key.split('->')[1]]} ({res[key]['queue']})",
               xlabel="polygons reviewed", ylabel="incorrect polygons found")
        ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(ROOT / "outputs" / "m3" / "figures" / "review_curves.png", dpi=140)
    plt.close(fig)


# ------------------------------------------------------------------ categories
def stage_categories():
    require_check()
    variants = {"primary (50,20)": (0.5, 0.2), "(40,10)": (0.4, 0.1), "(60,30)": (0.6, 0.3),
                "(40,30)": (0.4, 0.3), "(60,10)": (0.6, 0.1)}
    col = {0.4: "n_refs_own_ge_40", 0.5: "n_refs_own_ge_50", 0.6: "n_refs_own_ge_60"}
    res = {}
    for code in ["K", "P", "H", "M"]:
        df, _ = data(code)
        cats = {}
        for name, (major, minor) in variants.items():
            cats[name] = df.apply(lambda r: categorize(bool(r.tp_iou50), r.frac_inside_ref, r[col[major]],
                                                       major, minor), axis=1)
        prim = cats["primary (50,20)"]
        assert (prim == df.category).all(), "category column disagrees with categorize()"
        res[code] = {"shares_primary": prim.value_counts(normalize=True).round(4).to_dict(),
                     "counts_primary": prim.value_counts().to_dict(),
                     "fraction_changing_category": {k: round(float((v != prim).mean()), 4)
                                                    for k, v in cats.items() if k != "primary (50,20)"}}
        res[code]["max_fraction_changing"] = max(res[code]["fraction_changing_category"].values())
    sep = {}
    for s, d in [("K", "P"), ("P", "K"), ("K", "H"), ("P", "H")]:
        src, _ = data(s)
        test = eval_set(d)
        mask = test.category.isin(["fragment", "merge", "background"]).to_numpy()
        t = test[mask]
        lab = t.category.isin(["fragment", "merge"]).astype(int).to_numpy()  # 1 = fragment/merge (edit)
        scores = {"raw": Raw().predict(t), "features(P(correct))": FeatureLR().fit(src).predict(t)}
        out = {"n": int(mask.sum()), "n_fragment_or_merge": int(lab.sum())}
        for k, p in scores.items():
            bs = cluster_bootstrap(t.cell_id.to_numpy(), lambda idx, p=p: auroc(lab[idx], p[idx]), N_BOOT, 0,
                                   strata=boot_strata(t, d))
            out[k] = {"auroc": round(auroc(lab, p), 4), "ci": ci(bs)}
        sep[f"{s}->{d}"] = out
    res["fragment_vs_background_separation"] = sep
    (OUT / "categories.json").write_text(json.dumps(res, indent=2, default=float))


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "check"
    OUT.mkdir(parents=True, exist_ok=True)
    stages = {"check": stage_check, "transfer": stage_transfer, "fewshot": stage_fewshot,
              "review": stage_review, "categories": stage_categories}
    for name in (stages if stage == "all" else [stage]):
        print(f"=== {name} ===", flush=True)
        stages[name]()
