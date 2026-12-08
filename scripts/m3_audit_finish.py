"""Finish the human audit (Amendment 01 §7a, SINGLE-RATER fallback declared by Halidh 2026-12-08 10:04 UTC).

Order of operations (fixed; the key is opened only at step 3):
  1. Find and validate labels_R1.csv: exactly C001..C120, each with accept / edit / delete / cant_tell.
  2. Preserve the original: copy byte-for-byte to labels_R1_original.csv (read-only) and append its SHA-256 to
     label_hashes.txt. If a different labels file was already recorded, stop (never overwrite original labels).
  3. Only now read audit_key.csv and compute the permitted statistics:
       - primary S3 kappa: Cohen's kappa(geometric category -> action, R1 label) over crops R1 did not mark
         "can't tell"; 95 % CI from 2,000 bootstrap resamples of crops stratified by dataset x category, seed 0;
       - worst-case sensitivity: "can't tell" counted as disagreement;
       - per-dataset kappa (descriptive), confusion matrix, can't-tell counts by dataset x category;
       - inter-rater kappa: NOT ESTIMABLE (single rater);
       - S3 verdict: kappa >= 0.6 AND lower CI >= 0.4 AND < 15 % category change in every threshold setting;
         "not assessable" if > 20 % of crops are "can't tell"; datasets with > 30 % "can't tell" are flagged.
  4. Write audit_results.json / audit_results.md and replace the audit block in REPORT_milestone3.md.

Usage: python scripts/m3_audit_finish.py [path/to/labels_R1.csv]
   (default: outputs/m3/audit/labels_R1.csv, else the newest ~/Downloads/labels_R1*.csv; read only)
Testing: --audit-dir DIR --report PATH run the same code on a throw-away copy (used by tests only).
"""

import argparse
import datetime as dt
import hashlib
import json
import shutil
import stat
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score, confusion_matrix

ROOT = Path(__file__).resolve().parent.parent
ACTIONS = ["accept", "edit", "delete"]
VALID = set(ACTIONS) | {"cant_tell"}
GEOM_TO_ACTION = {"correct": "accept", "fragment_or_merge": "edit", "background": "delete"}
CROP_IDS = [f"C{i:03d}" for i in range(1, 121)]
START, END = "<!-- AUDIT_RESULTS_START -->", "<!-- AUDIT_RESULTS_END -->"


def find_labels(audit_dir: Path, given: str | None) -> Path:
    if given:
        return Path(given).expanduser()
    local = audit_dir / "labels_R1.csv"
    if local.exists():
        return local
    dl = sorted((Path.home() / "Downloads").glob("labels_R1*.csv"), key=lambda p: p.stat().st_mtime)
    if dl:
        return dl[-1]
    raise SystemExit("No labels_R1.csv found in outputs/m3/audit/ or ~/Downloads/. Save it from LABEL_HERE.html.")


def validate(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str).fillna("")
    if not {"crop_id", "action"} <= set(df.columns):
        raise SystemExit(f"{path.name}: needs columns crop_id and action")
    df["action"] = df.action.str.strip().str.lower().replace({"can't tell": "cant_tell", "cant tell": "cant_tell"})
    dup = df.crop_id[df.crop_id.duplicated()].tolist()
    missing = sorted(set(CROP_IDS) - set(df.crop_id))
    extra = sorted(set(df.crop_id) - set(CROP_IDS))
    blank = df.crop_id[df.action == ""].tolist()
    bad = df.crop_id[~df.action.isin(VALID) & (df.action != "")].tolist()
    problems = {k: v for k, v in {"duplicate": dup, "missing": missing, "unknown_crop": extra,
                                  "unlabelled": blank, "invalid_action": bad}.items() if v}
    if problems:
        raise SystemExit(f"Labels file not complete or not valid, nothing was analysed: {problems}")
    return df.set_index("crop_id").loc[CROP_IDS].reset_index()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preserve(src: Path, audit_dir: Path) -> str:
    h = sha256(src)
    orig = audit_dir / "labels_R1_original.csv"
    if orig.exists():
        if sha256(orig) != h:
            raise SystemExit("A DIFFERENT labels_R1_original.csv is already preserved. Not overwriting it. "
                             "If the new file is a deliberate replacement, that is a protocol deviation and "
                             "must be decided by Halidh and recorded.")
    else:
        shutil.copyfile(src, orig)
        orig.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    hashes = audit_dir / "label_hashes.txt"
    text = hashes.read_text() if hashes.exists() else ""
    if h not in text:
        with hashes.open("a") as f:
            f.write(f"labels_R1.csv  sha256={h}  source={src.name}  recorded={dt.datetime.now(dt.UTC).isoformat(timespec='seconds')}"
                    f"  (hashed before audit_key.csv was opened)\n")
    return h


def kappa(a, b):
    a, b = list(a), list(b)
    if len(a) < 2 or len(set(a) | set(b)) < 2:
        return float("nan")
    return float(cohen_kappa_score(a, b, labels=sorted(set(a) | set(b))))


def boot_kappa(df, col_r, n_boot=2000, seed=0, worst_case=False):
    rng = np.random.default_rng(seed)
    groups = [g.index.to_numpy() for _, g in df.groupby(["region", "geometric_category"])]
    out = []
    for _ in range(n_boot):
        idx = np.concatenate([rng.choice(g, len(g), replace=True) for g in groups])
        s = df.loc[idx]
        if not worst_case:
            s = s[s[col_r] != "cant_tell"]
        out.append(kappa(s.geom_action, s[col_r]))
    a = np.array(out)
    a = a[~np.isnan(a)]
    return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))] if len(a) else [None, None]


def analyse(labels: pd.DataFrame, key: pd.DataFrame, categories: dict) -> dict:
    df = key.merge(labels[["crop_id", "action"]], on="crop_id", how="inner", validate="one_to_one")
    assert len(df) == 120
    df["geom_action"] = df.geometric_category.map(GEOM_TO_ACTION)
    df = df.reset_index(drop=True)
    ct = df.action == "cant_tell"
    used = df[~ct]
    k = kappa(used.geom_action, used.action)
    k_ci = boot_kappa(df, "action")
    k_wc = kappa(df.geom_action, df.action)
    k_wc_ci = boot_kappa(df, "action", worst_case=True)
    per_ds = {}
    for r, g in df.groupby("region"):
        gu = g[g.action != "cant_tell"]
        per_ds[r] = {"n": len(g), "n_cant_tell": int((g.action == "cant_tell").sum()),
                     "share_cant_tell": round(float((g.action == "cant_tell").mean()), 4),
                     "kappa": round(kappa(gu.geom_action, gu.action), 4),
                     "agreement": round(float((gu.geom_action == gu.action).mean()), 4) if len(gu) else None}
    cm = confusion_matrix(df.geom_action, df.action, labels=ACTIONS + ["cant_tell"])
    cm = pd.DataFrame(cm[:3], index=[f"geometry:{a}" for a in ACTIONS], columns=[f"R1:{a}" for a in ACTIONS + ["cant_tell"]])
    ct_tab = df.assign(ct=ct).groupby(["region", "geometric_category"]).ct.sum().unstack(fill_value=0)
    share_ct = float(ct.mean())
    regions_checked = [r for r in ("K", "P", "H", "M") if r in categories]
    max_change = max(categories[r]["max_fraction_changing"] for r in regions_checked)
    stability_ok = max_change < 0.15
    if share_ct > 0.20:
        verdict = "NOT ASSESSABLE (more than 20 % of crops are can't tell)"
    elif k >= 0.6 and k_ci[0] is not None and k_ci[0] >= 0.4 and stability_ok:
        verdict = "PASS (single rater)"
    else:
        verdict = "FAIL (single rater)"
    return {
        "design": "single-rater fallback (Amendment 01 §7a); inter-rater reliability not estimable",
        "n_crops": 120, "n_cant_tell": int(ct.sum()), "share_cant_tell": round(share_ct, 4),
        "n_used_for_kappa": int((~ct).sum()),
        "primary_kappa_geometry_vs_R1": {"kappa": round(k, 4), "ci95": [round(x, 4) for x in k_ci],
                                         "raw_agreement": round(float((used.geom_action == used.action).mean()), 4)},
        "sensitivity_cant_tell_as_disagreement": {"kappa": round(k_wc, 4), "ci95": [round(x, 4) for x in k_wc_ci]},
        "inter_rater_kappa": "not estimable: single-rater fallback, no second rater",
        "per_dataset_descriptive": per_ds,
        "datasets_flagged_over_30pct_cant_tell": [r for r, v in per_ds.items() if v["share_cant_tell"] > 0.30],
        "confusion_matrix": cm.to_dict(orient="index"),
        "cant_tell_by_dataset_and_category": ct_tab.to_dict(orient="index"),
        "threshold_stability": {"max_fraction_changing_any_region": max_change, "below_15pct": stability_ok},
        "S3_verdict": verdict,
        "note": "kappa is design-balanced (40 crops per category and per dataset), not population-weighted.",
    }


def to_markdown(res: dict, h: str) -> str:
    p = res["primary_kappa_geometry_vs_R1"]
    w = res["sensitivity_cant_tell_as_disagreement"]
    names = {"khartoum": "Khartoum", "paris": "Paris", "hot": "HOT clean five"}
    rows = "\n".join(f"| {names.get(r, r)} | {v['n']} | {v['n_cant_tell']} | {v['kappa']} | {v['agreement']} |"
                     for r, v in res["per_dataset_descriptive"].items())
    cm = res["confusion_matrix"]
    cmrows = "\n".join(f"| {r} | " + " | ".join(str(v) for v in c.values()) + " |" for r, c in cm.items())
    cmhead = "| | " + " | ".join(next(iter(cm.values())).keys()) + " |\n|---" * 1 + "|---" * len(next(iter(cm.values()))) + "|"
    return f"""{START}
**Status: completed (single rater).** Labels file SHA-256 `{h}` was recorded in `outputs/m3/audit/label_hashes.txt`
before the answer key was opened. The original file is kept read-only as `labels_R1_original.csv`.

- Design: single-rater fallback (declared by Halidh 2026-12-08 10:04 UTC). **No inter-rater κ exists.**
- "Can't tell": {res['n_cant_tell']} of 120 ({res['share_cant_tell']:.1%}). κ uses the other {res['n_used_for_kappa']}.
- **Primary S3 κ (geometric category → action vs Halidh): {p['kappa']}**, 95 % CI {p['ci95']}. Raw agreement {p['raw_agreement']:.1%}.
- Sensitivity ("can't tell" counted as disagreement): κ {w['kappa']}, CI {w['ci95']}.
- Threshold stability: max {res['threshold_stability']['max_fraction_changing_any_region']:.1%} of polygons change category (< 15 %: {res['threshold_stability']['below_15pct']}).
- **S3 verdict: {res['S3_verdict']}.**
- Datasets flagged for > 30 % "can't tell": {res['datasets_flagged_over_30pct_cant_tell'] or 'none'}.

| Dataset | Crops | Can't tell | κ (descriptive) | Agreement |
|---|---|---|---|---|
{rows}

Confusion matrix (rows = geometric category mapped to an action; columns = Halidh's label):

{cmhead}
{cmrows}

κ here is design-balanced (40 crops per category and per dataset), not weighted to how common each category
is. With a single rater, disagreement can come from the geometric rule, from OSM/SpaceNet label errors, or from
the rater; these cannot be separated.
{END}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("labels", nargs="?")
    ap.add_argument("--audit-dir", default=str(ROOT / "outputs" / "m3" / "audit"))
    ap.add_argument("--report", default=str(ROOT / "REPORT_milestone3.md"))
    ap.add_argument("--categories", default=str(ROOT / "outputs" / "m3" / "experiments" / "categories.json"))
    a = ap.parse_args()
    audit_dir = Path(a.audit_dir)
    src = find_labels(audit_dir, a.labels)
    labels = validate(src)                      # step 1
    h = preserve(src, audit_dir)                # step 2 (before the key is read)
    key = pd.read_csv(audit_dir / "audit_key.csv")   # step 3
    res = analyse(labels, key, json.loads(Path(a.categories).read_text()))
    res["labels_sha256"] = h
    (audit_dir / "audit_results.json").write_text(json.dumps(res, indent=2, default=float))
    md = to_markdown(res, h)
    (audit_dir / "audit_results.md").write_text(md + "\n")
    rep = Path(a.report)
    text = rep.read_text()
    if START in text and END in text:
        text = text[:text.index(START)] + md + text[text.index(END) + len(END):]
        rep.write_text(text)
    print(md)


if __name__ == "__main__":
    main()
