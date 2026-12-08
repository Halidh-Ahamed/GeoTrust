#!/usr/bin/env bash
# GeoTrust / Milestone 3: reproduce the results.
#
#   bash scripts/reproduce_m3.sh verify     (default, ~10 min on a MacBook Air M4)
#       Checks the frozen-record hashes, runs the unit tests, re-runs every analysis stage from the stored
#       per-polygon tables and compares each result file with outputs/m3/MANIFEST.sha256.
#
#   bash scripts/reproduce_m3.sh full       (~1 GB download, ~30-40 min)
#       Additionally downloads the public data and re-runs inference for every region first.
#       Requires the model and the upstream code at the pinned commits (see REPRODUCE.md, steps 1-3).
#
# Nothing here touches the frozen pre-registration, Amendment 01, Milestone 2 files or the audit labels.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
MODE="${1:-verify}"

echo "== 1. Frozen records"
check() { # file expected_sha
  got=$(shasum -a 256 "$1" | cut -d' ' -f1)
  if [ "$got" = "$2" ]; then echo "OK    $1"; else echo "FAIL  $1 ($got)"; exit 1; fi
}
check notes/m3_preregistration.md 2bfc1e99caf7ac0f0b965bd160b6833c283393d3278fbf4651ffd4db0432f0e4
check notes/m3_amendment_01.md   606dc2e52985f110dfa6e4b827fd0f68e137bb36c298acc14e1183b3f031668f
if [ -f models/dinov3s_buildings.onnx ]; then
  check models/dinov3s_buildings.onnx 9a28e28403accc06c70a3104aedb31eca50401ed23c8ba4314b26357c25e9043
fi

if [ "$MODE" = "full" ]; then
  echo "== 2. Data and inference (full mode)"
  [ -d data/khartoum ] || $PY scripts/download_spacenet_sample.py --n 60 --seed 42
  [ -d data/paris ]    || $PY scripts/m3_download_spacenet.py --aoi AOI_3_Paris --name paris --n 100 --seed 42
  [ -d data/hot/archives ] || $PY scripts/m3_download_hot.py
  [ -f data/hot/blocks/blocks_index.csv ] || $PY scripts/m3_prepare_hot.py
  for r in khartoum paris hot mozambique; do $PY -W ignore scripts/m3_run_region.py --region "$r"; done
fi

echo "== 3. Unit tests"
$PY -W ignore - <<'EOF'
import inspect, sys
sys.path.insert(0, "tests")
fails = 0
for mod in ("test_matching_rules", "test_audit_finish"):
    m = __import__(mod)
    for name, f in inspect.getmembers(m, inspect.isfunction):
        if name.startswith("test_"):
            try:
                f(); print("PASS", mod, name)
            except Exception as e:  # noqa: BLE001
                fails += 1; print("FAIL", mod, name, repr(e)[:300])
sys.exit(1 if fails else 0)
EOF

echo "== 4. Analyses"
for s in check transfer fewshot review categories; do
  echo "-- stage $s"; $PY -W ignore scripts/m3_experiments.py "$s" > "outputs/m3/logs/repro_$s.log" 2>&1
done
$PY -W ignore scripts/m3_partition_options.py > outputs/m3/logs/repro_partition_options.log 2>&1
if [ -d data/hot/blocks ] && [ -d outputs/m3/hot/predictions ]; then SUPP=all; else
  echo "   (HOT imagery/predictions not present: skipping the label-offset diagnostic; its stored result is still checked)"
  SUPP="iou"; fi
for st in $SUPP $( [ "$SUPP" = iou ] && echo lopo perproject ); do
  $PY -W ignore scripts/m3_supplementary.py "$st" > "outputs/m3/logs/repro_supplementary_$st.log" 2>&1
done

if [ -f outputs/m3/audit/labels_R1_original.csv ]; then
  echo "-- audit (single rater): re-analyse the preserved, read-only labels"
  $PY -W ignore scripts/m3_audit_finish.py outputs/m3/audit/labels_R1_original.csv > outputs/m3/logs/repro_audit.log 2>&1
  $PY -W ignore scripts/m3_audit_breakdown.py > /dev/null
fi

echo "== 5. Compare with manifest"
shasum -a 256 -c outputs/m3/MANIFEST.sha256
echo "All checks passed."
