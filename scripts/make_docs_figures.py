"""Publication figures for GeoTrust, drawn ONLY from stored Milestone 3 outputs (outputs/m3/...) and the
per-polygon tables. No new experiment, no new test: every number shown already exists in the result files
(or is recomputed deterministically from per_prediction.csv exactly as the analysis stages do).

Usage: python scripts/make_docs_figures.py      -> docs/figures/*.png
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from hcal.calibrators import FeatureLR, Platt, Raw  # noqa: E402
from m3_experiments import crossfit, data, eval_set  # noqa: E402

EXP = ROOT / "outputs" / "m3" / "experiments"
OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Reference categorical palette (fixed order) + neutral ink for "raw"/reference marks.
C = {"blue": "#257de0", "orange": "#f47230", "aqua": "#00b894", "violet": "#6a4ce2", "gray": "#7a7a7a",
     "ink": "#191919", "ink2": "#666666", "grid": "#e6e6e6"}
NAMES = {"K": "Khartoum", "P": "Paris", "H": "HOT (5 projects)", "M": "Mozambique"}

plt.rcParams.update({"font.size": 10, "axes.edgecolor": C["ink2"], "axes.labelcolor": C["ink"],
                     "xtick.color": C["ink2"], "ytick.color": C["ink2"], "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": C["grid"], "grid.linewidth": 0.6,
                     "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 160, "lines.linewidth": 2})

TRANSFER = json.loads((EXP / "transfer.json").read_text())
REVIEW = json.loads((EXP / "review.json").read_text())
SUPP = json.loads((EXP / "supplementary.json").read_text())
AUDIT = json.loads((ROOT / "outputs" / "m3" / "audit" / "audit_results.json").read_text())


def save(fig, name, note):
    fig.canvas.draw()
    bottom = fig.get_tightbbox(fig.canvas.get_renderer()).y0 / fig.get_figheight()  # below every artist
    fig.text(0.01, bottom - 0.015, note, fontsize=7, color=C["ink2"], ha="left", va="top", wrap=True)
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
    print("wrote", name)


def binned(y, p, n=10, min_count=10):
    b = np.minimum((p * n).astype(int), n - 1)
    xs, ys, cs = [], [], []
    for k in range(n):
        m = b == k
        if m.sum() >= min_count:
            xs.append(p[m].mean()), ys.append(y[m].mean()), cs.append(int(m.sum()))
    return np.array(xs), np.array(ys), np.array(cs)


def fig_reliability_paris():
    test = eval_set("P")
    y = test.y.to_numpy()
    src = data("K")[0]
    raw, platt = Raw().predict(test), Platt().fit(src).predict(test)
    lt, lp, _ = crossfit("P", lambda pool: {"platt": Platt().fit(pool)})
    s = TRANSFER["E2_transfer"]["K->P"]["scores"]
    loc = TRANSFER["E1_within_region_full_local"]["P"]["platt"]
    fig, (ax, axh) = plt.subplots(2, 1, figsize=(6.2, 7), gridspec_kw={"height_ratios": [3, 1]}, sharex=True)
    ax.plot([0, 1], [0, 1], ls=":", color=C["ink2"], lw=1, label="perfect calibration")
    for (lab, yy, p, col, mk) in [
        (f"raw fAIr confidence (ECE {s['raw']['ece']:.3f})", y, raw, C["gray"], "o"),
        (f"Platt fitted on Khartoum (ECE {s['platt']['ece']:.3f})", y, platt, C["blue"], "s"),
        (f"Platt fitted on Paris, cross-fitted (ECE {loc['ece']:.3f})", lt.y.to_numpy(), lp["platt"], C["orange"], "^")]:
        xs, ys, _ = binned(yy, p)
        ax.plot(xs, ys, marker=mk, ms=6, color=col, label=lab)
    ax.set(xlim=(0, 1), ylim=(0, 1), ylabel="observed fraction correct (IoU ≥ 0.5)",
           title="Paris: raw vs recalibrated confidence (2,187 polygons)")
    ax.legend(loc="upper left", fontsize=8)
    axh.hist(raw, bins=np.linspace(0, 1, 21), color=C["gray"], alpha=0.8, label="raw")
    axh.hist(platt, bins=np.linspace(0, 1, 21), color=C["blue"], alpha=0.6, label="Platt (Khartoum)")
    axh.set(xlabel="predicted probability of being correct", ylabel="polygons")
    axh.legend(fontsize=8)
    save(fig, "fig1_reliability_paris.png", "Bins with < 10 polygons hidden. Source: outputs/m3/experiments/transfer.json; "
         "per_prediction.csv.")


def fig_cross_region():
    dirs = ["K->P", "P->K", "K->H", "P->H", "H->K", "H->P"]
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    yk = np.arange(len(dirs))[::-1]
    for i, d in enumerate(dirs):
        s = TRANSFER["E2_transfer"][d]["scores"]
        dest = d.split("->")[1]
        loc = TRANSFER["E1_within_region_full_local"][dest]["platt"]
        for k, col, off, lab in [("raw", C["gray"], 0.22, "raw confidence"), ("platt", C["blue"], 0.0,
                                                                              "Platt fitted on source region"),
                                 ("features", C["violet"], -0.22, "11-feature model fitted on source")]:
            lo, hi = s[k]["ece_ci"]
            ax.errorbar(s[k]["ece"], yk[i] + off, xerr=[[s[k]["ece"] - lo], [hi - s[k]["ece"]]], fmt="o", ms=5,
                        color=col, capsize=2, lw=1.2, label=lab if i == 0 else None)
        ax.plot(loc["ece"], yk[i], marker="|", ms=16, mew=2.5, color=C["orange"],
                label="Platt fitted locally (destination, separated)" if i == 0 else None)
    ax.axvline(0.05, color=C["ink2"], lw=0.8, ls="--")
    ax.text(0.052, len(dirs) - 0.45, "P2 threshold 0.05", fontsize=7, color=C["ink2"])
    ax.set_yticks(yk, [f"{NAMES[d[0]]} → {NAMES[d[-1]]}" + ("  (confirmatory)" if d == "K->P" else "") for d in dirs])
    ax.set(xlabel="ECE on destination evaluation set (lower is better), 95 % cluster-bootstrap CI", xlim=(0, 0.62),
           title="Cross-region transfer of calibration")
    ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
    save(fig, "fig2_cross_region_ece.png", "K/P destinations: all polygons; HOT: partition-0 evaluation blocks. "
         "Source: transfer.json.")


def fig_transfer_matrix():
    regs = ["K", "P", "H", "M"]
    M = np.full((4, 4), np.nan)
    for i, s in enumerate(regs):
        for j, d in enumerate(regs):
            if s == d:
                M[i, j] = TRANSFER["E1_within_region_full_local"][d]["platt"]["ece"]
            else:
                key = f"{s}->{d}"
                blk = TRANSFER["E2_transfer"] if key in TRANSFER["E2_transfer"] else TRANSFER["E2_sensitivity_mozambique"]
                if key in blk:
                    M[i, j] = blk[key]["scores"]["platt"]["ece"]
    fig, ax = plt.subplots(figsize=(5.6, 4.8))
    im = ax.imshow(M, cmap="Blues", vmin=0, vmax=0.16)
    for i in range(4):
        for j in range(4):
            if not np.isnan(M[i, j]):
                ax.text(j, i, f"{M[i, j]:.3f}", ha="center", va="center", fontsize=9,
                        color="white" if M[i, j] > 0.10 else C["ink"], fontweight="bold" if i == j else None)
    ax.set_xticks(range(4), [NAMES[r] for r in regs], rotation=20)
    ax.set_yticks(range(4), [NAMES[r] for r in regs])
    ax.set(xlabel="destination (evaluated on)", ylabel="source (Platt fitted on)",
           title="Platt ECE by source and destination\n(diagonal = local, spatially separated)")
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, shrink=0.8)
    cb.set_label("ECE (lower is better)")
    save(fig, "fig6_transfer_matrix.png", "Mozambique rows/columns are sensitivity-only. Raw ECE is 0.34-0.53 "
         "everywhere. Source: transfer.json.")


def fig_fewshot():
    s = pd.read_csv(EXP / "fewshot_summary.csv")
    rec = pd.read_csv(EXP / "fewshot_records.csv")
    g = s[(s.pair == "K->P") & (s.scheme == "EW")]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for ax, u in zip(axes, ["EW0", "EW1", "EW2"], strict=True):
        for meth, col, lab in [("source Platt + local intercept", C["blue"], "Khartoum Platt + local intercept"),
                               ("local Platt", C["orange"], "Platt fitted on local sample only")]:
            h = g[(g.unit == u) & (g.method == meth)].sort_values("n")
            ax.plot(h.n, h.ece_median, marker="o", ms=5, color=col, label=lab)
            ax.fill_between(h.n, h["ece_p2.5"], h["ece_p97.5"], color=col, alpha=0.12)
        base = rec[(rec.pair == "K->P") & (rec.unit == u) & (rec.seed < 0)]
        fs = base[base.method == "full source Platt"].ece.iloc[0]
        ax.axhline(fs, color=C["gray"], lw=1.2, ls="-.", label="Khartoum Platt, no local data")
        ax.axhline(0.05, color=C["ink2"], lw=0.8, ls="--")
        ax.axhline(0.08, color=C["ink2"], lw=0.8, ls=":")
        ax.set_xscale("log")
        ax.set_xticks([25, 50, 100, 200], ["25", "50", "100", "200"])
        ax.minorticks_off()
        ax.set(title=f"Paris strip {u} (west→east)", xlabel="local labelled polygons n")
    axes[0].set_ylabel("ECE on the strip (median over 40 draws;\nband = 2.5-97.5 % of draws)")
    axes[0].legend(fontsize=7.5, loc="upper right")
    fig.suptitle("Few-shot recalibration in Paris (P3: median ≤ 0.05 [dashed] and 97.5th pct ≤ 0.08 [dotted] "
                 "in every strip) - not met for any n ≤ 200", fontsize=10)
    save(fig, "fig3_fewshot_paris.png", "Source: fewshot_summary.csv, fewshot_records.csv.")


def fig_review():
    test = eval_set("P")
    is_err = 1 - test.y.to_numpy()
    n = len(is_err)
    tb = np.random.default_rng(0).random(n)
    raw = Raw().predict(test)
    feat = FeatureLR().fit(data("K")[0]).predict(test)
    c_raw = np.cumsum(is_err[np.lexsort((tb, raw))])
    c_feat = np.cumsum(is_err[np.lexsort((tb, feat))])
    rand = np.array([np.cumsum(is_err[np.random.default_rng(k).permutation(n)]) for k in range(1000)])
    lo, mid, hi = np.percentile(rand, 2.5, 0), rand.mean(0), np.percentile(rand, 97.5, 0)
    oracle = np.minimum(np.arange(1, n + 1), is_err.sum())
    x = np.arange(1, n + 1) / n * 100
    r = REVIEW["K->P"]["errors_found"]
    assert c_raw[round(0.1 * n) - 1] == r["0.1"]["raw"]  # consistency with review.json
    fig, ax = plt.subplots(figsize=(7, 4.6))
    ax.fill_between(x, lo, hi, color=C["gray"], alpha=0.25, label="random order (95 % of 1,000 shuffles)")
    ax.plot(x, mid, color=C["gray"], lw=1.2)
    ax.plot(x, c_raw, color=C["blue"], label="lowest raw confidence first (= lowest Platt first)")
    ax.plot(x, c_feat, color=C["violet"], lw=1.4, label="lowest feature-model score first (Khartoum-trained)")
    ax.plot(x, oracle, color=C["ink"], ls="--", lw=1.2, label="oracle (all errors first)")
    for f in (10, 25):
        ax.axvline(f, color=C["ink2"], lw=0.6, ls=":")
    ax.set(xlim=(0, 100), ylim=(0, None), xlabel="share of the Paris queue reviewed (%)",
           ylabel="incorrect polygons found", title="Simulated review order on Paris (P5)")
    ax.legend(fontsize=8, loc="lower right")
    save(fig, "fig4_review_paris.png", f"{int(is_err.sum())} of {n} Paris polygons (75 %) are incorrect at IoU 0.5, so "
         "random review already finds 3 errors in 4. Simulation on reference labels; not a workload measurement.")


def fig_audit():
    cm = AUDIT["confusion_matrix"]
    rows = list(cm.keys())
    cols = list(next(iter(cm.values())).keys())
    M = np.array([[cm[r][c] for c in cols] for r in rows])
    fig, ax = plt.subplots(figsize=(6.4, 4))
    ax.imshow(M, cmap="Blues", vmin=0, vmax=M.max())
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, str(M[i, j]), ha="center", va="center", fontsize=11,
                    color="white" if M[i, j] > M.max() * 0.6 else C["ink"])
    ax.set_xticks(range(len(cols)), [c.replace("R1:", "").replace("cant_tell", "can't tell") for c in cols])
    ax.set_yticks(range(len(rows)), [{"accept": "correct → accept", "edit": "fragment/merge → edit",
                                      "delete": "background → delete"}[r.split(":")[1]] for r in rows])
    ax.set(xlabel="human label (single rater)", ylabel="geometric category → implied action")
    ax.grid(False)
    p = AUDIT["primary_kappa_geometry_vs_R1"]
    ax.set_title(f"Human audit, 120 crops: Cohen's κ = {p['kappa']:.4f}, 95 % CI [{p['ci95'][0]:.4f}, "
                 f"{p['ci95'][1]:.2f}]\nS3 requires κ ≥ 0.6 → FAIL. No inter-rater κ exists (single rater).",
                 fontsize=9.5)
    save(fig, "fig5_audit_confusion.png", "κ excludes the 14 'can't tell' crops. Source: outputs/m3/audit/audit_results.json.")


def fig_hot_projects():
    pp = SUPP["hot_per_project_transfer"]["K->H"]
    lopo = SUPP["hot_leave_one_project_out"]
    projs = [p for p in pp]
    lab = [f"{p.split('_')[1]}\n(acc. {pp[p]['base_rate']:.0%})" for p in projs]
    x = np.arange(len(projs))
    w = 0.26
    fig, ax = plt.subplots(figsize=(8, 4.3))
    for k, (vals, col, name) in enumerate([
        ([pp[p]["raw"] for p in projs], C["gray"], "raw confidence"),
        ([pp[p]["platt"] for p in projs], C["blue"], "Platt fitted on Khartoum"),
        ([lopo[p]["platt"]["ece"] for p in projs], C["aqua"], "Platt fitted on the other 4 HOT projects")]):
        ax.bar(x + (k - 1) * w, vals, width=w - 0.02, color=col, label=name)
    pooled = TRANSFER["E2_transfer"]["K->H"]["scores"]["platt"]["ece"]
    ax.axhline(pooled, color=C["blue"], ls="--", lw=1)
    ax.text(-0.45, pooled + 0.01, f"pooled K→HOT Platt ECE {pooled:.3f}", ha="left", fontsize=8,
            color=C["ink"])
    ax.set_xticks(x, lab)
    ax.set(ylabel="ECE within the project (lower is better)",
           title="HOT: good pooled calibration hides poor per-project calibration (exploratory)")
    ax.legend(fontsize=8, loc="upper left")
    save(fig, "fig7_hot_per_project.png", "Raw/Khartoum bars: partition-0 evaluation blocks; aqua: all polygons of the "
         "held-out project. Peru labels are offset ≥ ~12 m (diagnostic). Source: supplementary.json.")


def fig_calibration_vs_ranking():
    s = TRANSFER["E2_transfer"]["K->P"]["scores"]
    fig, ax = plt.subplots(figsize=(6, 4.3))
    for k, col, name in [("raw", C["gray"], "raw"), ("platt", C["blue"], "Platt"), ("isotonic", C["aqua"], "isotonic"),
                         ("features", C["violet"], "11-feature model"), ("temperature", C["orange"], "temperature")]:
        ax.errorbar(s[k]["ece"], s[k]["auroc"], xerr=[[s[k]["ece"] - s[k]["ece_ci"][0]], [s[k]["ece_ci"][1] - s[k]["ece"]]],
                    yerr=[[s[k]["auroc"] - s[k]["auroc_ci"][0]], [s[k]["auroc_ci"][1] - s[k]["auroc"]]],
                    fmt="o", ms=7, color=col, capsize=2, lw=1)
        ax.annotate(name, (s[k]["ece"], s[k]["auroc"]), textcoords="offset points", xytext=(6, 6), fontsize=8,
                    color=C["ink"])
    ax.set(xlabel="ECE: calibration error (lower is better)", ylabel="AUROC: ranking of errors (higher is better)",
           title="Khartoum → Paris: calibration and ranking are different properties")
    save(fig, "fig8_calibration_vs_ranking.png", "Platt, isotonic and temperature are monotone maps of raw confidence, "
         "so their ranking (AUROC) is unchanged up to ties. Source: transfer.json.")


if __name__ == "__main__":
    fig_reliability_paris()
    fig_cross_region()
    fig_fewshot()
    fig_review()
    fig_audit()
    fig_transfer_matrix()
    fig_hot_projects()
    fig_calibration_vs_ranking()
