# Experiments and results index

Every number below is copied from a stored result file; the file is named in each row. Full narrative:
`REPORT_milestone3.md`; paper: `paper/GeoTrust_research_paper.md`.

## Confirmatory (Paris, Khartoum → Paris)

| Criterion | Result | Verdict | Source |
|---|---|---|---|
| P1 | Platt ECE 0.074 vs raw 0.472; diff −0.398 [−0.447, −0.347] | Pass | `outputs/m3/experiments/transfer.json` |
| P2 | Platt 0.074 [0.050, 0.099]; local 0.031; gap 0.043 | Fail | `transfer.json` |
| P3 | No n ≤ 200 passes in every strip | Fail ("none") | `fewshot_P3.json`, `fewshot_summary.csv` |
| P4 | ΔAUROC −0.023 [−0.036, −0.006] | No evidence of improvement (worse) | `transfer.json` |
| P5 | 218 vs 176 at 10 %; 535 vs 430 at 25 % | Pass (simulation) | `review.json` |

## Exploratory and sensitivity

| Analysis | Status | Headline | Source |
|---|---|---|---|
| Transfer, 6 directions (S1) | Exploratory | Platt ECE 0.034–0.148; direction-dependent | `transfer.json` |
| South→north strips | Sensitivity | P3 also "none" | `fewshot_summary.csv`, `transfer.json` (`E1_robustness_NS`) |
| IoU 0.3 / 0.75 | Sensitivity | P1 not robust at IoU 0.3 (CI includes 0) | `supplementary.json` → `iou_sensitivity` |
| Few-shot P→K, K→H, P→H | Exploratory | HOT few-shot worse than full transfer | `fewshot_summary.csv` |
| HOT partitions 1–4 | Sensitivity | Local Platt 0.026–0.138 | `fewshot_summary.csv` |
| HOT leave-one-project-out | Exploratory (pre-declared) | Held-out ECE 0.057–0.415 | `supplementary.json` → `hot_leave_one_project_out` |
| HOT per-project transfer | Post hoc | K→H per project 0.099–0.346 | `supplementary.json` → `hot_per_project_transfer` |
| HOT label offset | Post hoc diagnostic | Peru ≥ ~12 m, Eswatini ~4 m | `hot_label_shift_diagnostic.csv` |
| Review order, all directions | Exploratory | Beats random everywhere; raw = Platt order | `review.json` |
| Categories, S2 | Exploratory | AUROC P 0.745, K 0.759, H 0.629; pass | `categories.json` |
| Mozambique, S4 | Sensitivity | K→M 0.087, H→M 0.150; flagged | `transfer.json` |
| Human audit, S3 | Exploratory, single rater | κ 0.4445 [0.3201, 0.56]; fail | `outputs/m3/audit/audit_results.json` |
| Audit breakdown | Post hoc | "Background" weakest category | `outputs/m3/audit/audit_breakdown.md` |

## Negative findings (kept, not hidden)

- P2 failed: transferred calibration is not sufficient.
- P3 failed: no sample size up to 200 met the worst-strip rule.
- P4: the feature model ranked significantly worse than raw confidence, in 5 of 6 directions.
- P1 is not robust at IoU 0.3.
- Few-shot recalibration on HOT was worse than no local data.
- Pooled HOT calibration hides poor within-project calibration.
- S3 failed: geometric categories do not reliably stand for mapper actions.
- Temperature scaling did not work (ECE 0.24–0.31).

## Run log

| Date (2026-12-08) | Event |
|---|---|
| Pre-registration frozen | Before any Paris/HOT data or inference |
| Separation check failed (Paris 0 pool polygons) | Counts only |
| Amendment 01 approved and frozen, 09:28 UTC | Before any outcome analysis |
| Separation check passed (22 partitions) | Counts only |
| Stages transfer, fewshot, review, categories, supplementary run | Results stored |
| Single-rater fallback declared, 10:04 UTC | Before labelling |
| Audit labels received, hashed, then key read | `label_hashes.txt` |
| `reproduce_m3.sh verify` | All result files match the manifest |
