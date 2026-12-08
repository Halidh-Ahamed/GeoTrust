# Architecture

GeoTrust is an evaluation harness around an unchanged third-party model. It has no service, database or UI; every
step is a Python script that reads files and writes files. Diagrams: `docs/diagrams/`.

## Layers

| Layer | Where | What it does |
|---|---|---|
| Upstream model (not ours) | `models/dinov3s_buildings.onnx` (downloaded, not in git) | fAIr `dinov3s-buildings`: DINOv3 ViT-S/16 encoder (frozen, LVD-1689M) + UperNet-style decoder → mask, boundary and distance maps |
| Upstream post-processing (not ours) | `upstream/dinov3-hot/` (your own clone at `dee030e`, not in git) | Sliding-window ONNX inference, watershed instance separation, vectorisation, per-polygon confidence |
| Inference adapter | `src/hcal/inference.py` | Imports the upstream functions at run time (stubbing training-only imports such as `torch`), applies the fAIr catalogue default parameters, adds per-instance statistics used as features |
| Matching and categories | `src/hcal/matching.py` | IoU matrix, Hungarian one-to-one matching (IoU 0.3 / 0.5 / 0.75), the five error categories |
| Spatial design | `src/hcal/spatial.py` | Grid cells, random-block partitions (pre-registration), balanced strips (Amendment 01), buffer verification |
| Calibrators | `src/hcal/calibrators.py` | Raw, Platt, isotonic, temperature, 11-feature logistic regression, local intercept update |
| Metrics | `src/hcal/metrics.py` | ECE (equal-width, equal-mass), Brier and reliability term, AUROC, paired cluster bootstrap (optionally stratified) |
| Region runs | `scripts/m3_run_region.py` | Inference + matching per region → `outputs/m3/<region>/per_prediction.csv`, `units.csv`, `metrics.json` |
| Experiments | `scripts/m3_experiments.py` | Stages `check`, `transfer` (E1, E2), `fewshot` (E3), `review` (E4), `categories` (E5) → `outputs/m3/experiments/` |
| Supplementary | `scripts/m3_supplementary.py` | IoU sensitivity, HOT leave-one-project-out, per-project breakdown, label-offset diagnostic |
| Human audit | `scripts/m3_audit_sheet.py` (run once; do not re-run), `m3_audit_labeler.py`, `m3_audit_finish.py`, `m3_audit_breakdown.py` | Crop sampling, blind labelling page, hash-then-unblind analysis, post hoc breakdown |
| Reproduction | `scripts/reproduce_m3.sh` | `verify` (hashes, tests, all stages, manifest) and `full` (also data + inference) |
| Documentation figures | `scripts/make_docs_figures.py` | Figures in `docs/figures/` from stored results |

Milestone 2 (Khartoum pilot) scripts are kept unchanged: `scripts/download_spacenet_sample.py`, `run_inference.py`,
`evaluate.py`, `analyze_confidence.py`, `make_overlay.py`, with outputs in the top level of `outputs/`.

## Data flow

```
public data ──download──▶ data/ (not in git)
                              │
model (ONNX) + upstream code ─┤  scripts/m3_run_region.py
                              ▼
            outputs/m3/<region>/per_prediction.csv   (one row per predicted polygon:
                              │                        confidence, 11 features, IoU, TP flags, category, cell)
                              ▼
            scripts/m3_experiments.py, m3_supplementary.py
                              ▼
            outputs/m3/experiments/*.json|csv  ──▶ REPORT_milestone3.md, paper/, docs/figures/
```

The per-polygon tables are committed, so every analysis can be re-run without the data, the model or the upstream
code. Only inference needs those.

## Design principles

- **Upstream untouched.** HOT code is imported from a pinned local clone, never copied or patched.
- **Determinism.** Fixed seeds (42 for sampling, 0 for bootstraps); re-runs are byte-identical and checked by a
  SHA-256 manifest (`outputs/m3/MANIFEST.sha256`).
- **Frozen protocol.** Analysis choices live in `notes/m3_preregistration.md` and `notes/m3_amendment_01.md`,
  both read-only with recorded hashes that `reproduce_m3.sh` checks.
- **Separation of calibration and ranking.** Every result table reports ECE and AUROC separately.
- **Laptop-scale.** CPU only (onnxruntime), about 1.6 s per 650×650 chip on an Apple M4; no GPU, cloud or paid API.
