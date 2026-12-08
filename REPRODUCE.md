# Reproducing GeoTrust

Everything runs on a laptop CPU. The tested machine was a MacBook Air M4 (16 GB, macOS, arm64) with Python 3.14.6. Nothing needs a GPU, a paid API or a cloud account.

## Option A: verify the stored results (about 10–15 min)

Needs only step 1 below (the Python environment). The per-polygon tables it starts from are in git. The model (step 3) is optional: if present, its hash is checked too. The HOT label-offset diagnostic needs the HOT data (step 4) and is skipped without it.

```bash
bash scripts/reproduce_m3.sh verify
```

It runs these steps and stops at the first failure:

1. Checks that the frozen pre-registration and Amendment 01 have their recorded SHA-256 hashes, plus the model's hash if it is present.
2. Runs the unit tests: 14 tests, including the audit pipeline on synthetic data.
3. Re-runs every Milestone 3 analysis stage from the per-polygon tables in `outputs/m3/<region>/per_prediction.csv`.
4. Checks every result file against `outputs/m3/MANIFEST.sha256`.

Last verified 2026-12-08: all result files byte-identical.

## Option B: rebuild everything from public data (about 1 GB download, 30–40 min)

### 1. Python environment (about 680 MB)

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
```

### 2. Upstream code (read-only, pinned)

```bash
mkdir -p upstream
git clone https://github.com/kshitijrajsharma/dinov3-hot.git upstream/dinov3-hot
git -C upstream/dinov3-hot checkout dee030eec385aca489be152eea2a96ddf255a2ef
git clone https://github.com/hotosm/fAIr-models.git upstream/fAIr-models
git -C upstream/fAIr-models checkout 93a233bfe4f3d9c86cf37c11036ec6e4ce9f4bdb
```

GeoTrust imports the upstream serving code and never modifies it. `dinov3-hot`'s README states Apache-2.0, but the repository has no LICENSE file; it is used from your own clone and not copied here. Check its terms yourself before use.

### 3. Model (220 MB, DINOv3 License)

Read the DINOv3 License first. Downloading the weights means accepting it.

```bash
mkdir -p models
curl -L -o models/dinov3s_buildings.onnx \
  https://huggingface.co/kshitijrajsharma/dinov3-hot-buildings/resolve/main/dinov3s_buildings.onnx
shasum -a 256 models/dinov3s_buildings.onnx   # expect 9a28e28403accc06c70a3104aedb31eca50401ed23c8ba4314b26357c25e9043
```

### 4. Data and inference

```bash
bash scripts/reproduce_m3.sh full
```

`full` mode runs these steps in order:

1. **Downloads:**
   - 60 Khartoum chips (seed 42) and 100 Paris chips (seed 42) from the public SpaceNet S3 bucket.
   - Six HOT project archives from Hugging Face.
2. **HOT blocks:** builds the HOT 4×4-tile blocks, following the pre-registered block rule.
3. **Inference:** runs inference and matching for Khartoum, Paris, HOT and Mozambique.
4. **Option A checks:** runs everything Option A does.

Inference is deterministic. Re-running Paris on 2026-12-08 reproduced `per_prediction.csv`, `units.csv`, `metrics.json`, all 100 prediction GeoJSONs and all 100 probability maps byte for byte. Only the timing fields in `inference_log.json` differ. Khartoum also reproduces Milestone 2 exactly (`outputs/m3/khartoum/regression_check.txt`).

### 5. Individual stages

```bash
.venv/bin/python scripts/m3_experiments.py check       # separation check (counts only; must pass first)
.venv/bin/python scripts/m3_experiments.py transfer    # E1, E2
.venv/bin/python scripts/m3_experiments.py fewshot     # E3 (~6 min)
.venv/bin/python scripts/m3_experiments.py review      # E4
.venv/bin/python scripts/m3_experiments.py categories  # E5
.venv/bin/python scripts/m3_supplementary.py all       # IoU sensitivity, HOT leave-one-project-out,
                                                        # per-project breakdown, label-offset diagnostic
```

## Human audit (single rater): completed 2026-12-08

The preserved labels (`labels_R1_original.csv`, read-only, SHA-256 `16c47daa…dc0bb`) are re-analysed by `reproduce_m3.sh` on every run, and the results are checked against the manifest. The steps below are how it was originally done.

The audit crops were drawn once with seed 42, and `scripts/m3_audit_sheet.py` must **not** be re-run, because that would regenerate them.

1. **Rater labels the crops.** The rater opens `outputs/m3/audit/LABEL_HERE.html` (not in git; rebuild it from the crops with `scripts/m3_audit_labeler.py`; the crop images are not in the public repository), labels the 120 crops (keys 1–4) and saves `labels_R1.csv`.
2. **Finish script runs.** `scripts/m3_audit_finish.py`:
   - Validates the file.
   - Stores a read-only copy of the original and records its SHA-256 in `label_hashes.txt`. Only then does it open `audit_key.csv`.
   - Computes Cohen's κ with a stratified bootstrap CI, a worst-case sensitivity check, and the S3 verdict.
   - Writes `audit_results.json` and `audit_results.md`, and updates `REPORT_milestone3.md` §5.

```bash
.venv/bin/python scripts/m3_audit_finish.py             # finds labels_R1.csv in outputs/m3/audit/ or ~/Downloads/
```

## Documentation figures

```bash
.venv/bin/python scripts/make_docs_figures.py   # writes docs/figures/fig1…fig8 from the stored results
```

These figures are drawn from the stored result files and per-polygon tables only; they add no analysis.
