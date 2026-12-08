"""Tests for scripts/m3_audit_finish.py on SYNTHETIC data in a temporary folder.
Nothing here touches outputs/m3/audit or the real answer key; the labels are made up for testing only."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "m3_audit_finish.py"
IDS = [f"C{i:03d}" for i in range(1, 121)]
G2A = {"correct": "accept", "fragment_or_merge": "edit", "background": "delete"}


def make_env(tmp: Path, actions):
    audit = tmp / "audit"
    audit.mkdir()
    cats = ["correct", "fragment_or_merge", "background"] * 40
    regions = (["khartoum"] * 40) + (["paris"] * 40) + (["hot"] * 40)
    pd.DataFrame({"crop_id": IDS, "region": regions, "geometric_category": cats}).to_csv(audit / "audit_key.csv",
                                                                                        index=False)
    pd.DataFrame({"crop_id": IDS, "rater": "R1", "action": actions}).to_csv(tmp / "labels_R1.csv", index=False)
    (tmp / "categories.json").write_text(json.dumps({r: {"max_fraction_changing": 0.1} for r in "KPHM"}))
    (tmp / "report.md").write_text("before\n<!-- AUDIT_RESULTS_START -->\npending\n<!-- AUDIT_RESULTS_END -->\nafter\n")
    return audit


def run(tmp, audit, labels=None):
    return subprocess.run([sys.executable, str(SCRIPT), str(labels or tmp / "labels_R1.csv"), "--audit-dir", str(audit),
                           "--report", str(tmp / "report.md"), "--categories", str(tmp / "categories.json")],
                          capture_output=True, text=True)


def synthetic_actions(seed=0):
    rng = np.random.default_rng(seed)
    cats = ["correct", "fragment_or_merge", "background"] * 40
    acts = [G2A[c] if rng.random() < 0.8 else rng.choice(["accept", "edit", "delete", "cant_tell"]) for c in cats]
    return cats, acts


def test_full_run_matches_sklearn_and_preserves_original():
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        cats, acts = synthetic_actions()
        audit = make_env(tmp, acts)
        r = run(tmp, audit)
        assert r.returncode == 0, r.stderr
        res = json.loads((audit / "audit_results.json").read_text())
        keep = [i for i, a in enumerate(acts) if a != "cant_tell"]
        exp = cohen_kappa_score([G2A[cats[i]] for i in keep], [acts[i] for i in keep])
        assert abs(res["primary_kappa_geometry_vs_R1"]["kappa"] - round(exp, 4)) < 1e-4
        assert res["n_cant_tell"] == acts.count("cant_tell")
        assert res["inter_rater_kappa"].startswith("not estimable")
        orig = audit / "labels_R1_original.csv"
        assert orig.read_bytes() == (tmp / "labels_R1.csv").read_bytes()
        assert not (orig.stat().st_mode & 0o222)  # read-only
        assert "sha256=" in (audit / "label_hashes.txt").read_text()
        rep = (tmp / "report.md").read_text()
        assert "pending" not in rep and rep.startswith("before") and rep.rstrip().endswith("after")
        # re-running with the same file is idempotent; a different file is refused
        assert run(tmp, audit).returncode == 0
        assert (audit / "label_hashes.txt").read_text().count("sha256=") == 1
        acts2 = list(acts)
        acts2[0] = "delete" if acts2[0] != "delete" else "accept"
        pd.DataFrame({"crop_id": IDS, "rater": "R1", "action": acts2}).to_csv(tmp / "other.csv", index=False)
        r2 = run(tmp, audit, tmp / "other.csv")
        assert r2.returncode != 0 and "DIFFERENT" in (r2.stderr + r2.stdout)


def test_incomplete_file_is_rejected_before_anything_is_written():
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        _, acts = synthetic_actions()
        acts[5] = ""
        audit = make_env(tmp, acts)
        r = run(tmp, audit)
        assert r.returncode != 0 and "unlabelled" in (r.stderr + r.stdout)
        assert not (audit / "labels_R1_original.csv").exists()
        assert not (audit / "audit_results.json").exists()


def test_not_assessable_when_many_cant_tell():
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        cats = ["correct", "fragment_or_merge", "background"] * 40
        acts = ["cant_tell" if i % 4 == 0 else G2A[c] for i, c in enumerate(cats)]  # 25 % can't tell
        audit = make_env(tmp, acts)
        assert run(tmp, audit).returncode == 0
        res = json.loads((audit / "audit_results.json").read_text())
        assert res["S3_verdict"].startswith("NOT ASSESSABLE")
