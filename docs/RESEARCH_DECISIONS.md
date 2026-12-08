# Research decisions log

Decisions that shaped the results, why they were made, and when. All dates 2026-12-08 unless stated. Who: H =
Halidh (author, decision-maker); C = Claude (AI assistant, executed and proposed).

| # | Decision | Why | Who | Effect on results |
|---|---|---|---|---|
| 1 | Use fAIr `dinov3s-buildings` unchanged with catalogue defaults | Evaluate the tool as mappers meet it; CPU-feasible; emits per-polygon confidence | H approved | Results are specific to this model and these settings |
| 2 | Khartoum as the independent pilot (Milestone 2) | No training tile within ~1,000 km; SpaceNet labels | H approved | Showed raw ECE 0.527 and that local recalibration works in-region |
| 3 | Paris as the only confirmatory destination; HOT exploratory; Mozambique sensitivity | Paris has expert labels and is far from training data; HOT uses OSM labels; Mozambique is near training projects | H approved, pre-registered | Only P1–P5 support confirmatory claims |
| 4 | Pre-register before downloading Paris/HOT | Prevent outcome-driven choices | H approved | Frozen file, hash checked on every run |
| 5 | IoU ≥ 0.5 as the event; 0.3 / 0.75 as sensitivity | Standard object-detection threshold | Pre-registered | P1 turned out not to be robust at 0.3 (reported) |
| 6 | Replace random-cell partition with balanced strips (Amendment 01) | Pre-run check: Paris had 0 calibration polygons; buffer not weakened | C proposed, H reviewed in four points and approved 09:28 UTC | Made E1/E3 feasible; only 3 geographic replicates |
| 7 | Tighten P3 to a worst-strip rule | 40 draws are not independent geographic experiments | H review point, Amendment 01 §4 | Stricter than pre-registered; P3 failed |
| 8 | HOT bootstrap stratified by project; partitions 1–4 never pooled | Partitions overlap (Jaccard 0.354) | Amendment 01 §5 | Honest, wider uncertainty |
| 9 | Audit 120 crops from the three action categories only, 40 × 40 balanced | Ambiguous crops could never enter κ | H review point, Amendment 01 §7 | κ is design-balanced, not population-weighted |
| 10 | Two-rater protocol with consensus, plus single-rater fallback | Inter-rater reliability needs two people | H requested, Amendment 01 §7a | — |
| 11 | Declare single-rater fallback (10:04 UTC) | No second rater available | H | No inter-rater κ exists; stated everywhere |
| 12 | Hash labels before reading the answer key | Guarantee labels cannot be influenced by the key | Protocol | Hash `16c47daa…83dc0bb` recorded first |
| 13 | Do not correct the HOT Peru label offset | Found post hoc; correcting would be an unregistered change | C proposed, kept as registered | Peru stays in; HOT remains exploratory. Optional future Amendment 02 (labelled post hoc) |
| 14 | Never claim workload reduction; never recommend auto-accepting high-confidence predictions | Review curves are simulations; calibration does not imply correctness | H standing rule | Stated in every document |
| 15 | Do not modify upstream HOT code; import at run time | Respect upstream and licences | H standing rule | Users need their own dinov3-hot clone |
| 16 | Keep datasets and model weights out of git | Licences and size | H standing rule | Reproduction downloads them |
| 17 | ₹0 budget, laptop CPU only | Project constraint | H | Limits sample sizes |
| 18 | Redact the local home-directory path in four committed log files before release | Privacy; logs are not frozen records or manifest files | C, during release preparation | No result changed |

## Deviations from protocol (all disclosed)

- Paris accuracy metrics were computed (not displayed) before Amendment 01 was frozen; three chip-level TP counts
  were seen while drafting it (Amendment 01 §6).
- The audit answer key's header line (column names only, no rows) was printed once before labelling, while testing
  the analysis script.
- Analyses added after results were seen are labelled post hoc: HOT per-project transfer breakdown, HOT
  label-offset diagnostic, audit disagreement breakdown.
