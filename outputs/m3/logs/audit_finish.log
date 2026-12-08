<!-- AUDIT_RESULTS_START -->
**Status: completed (single rater).** Labels file SHA-256 `16c47daa57d260b3b880238843ee8e8a865a3e78938e37708e9be12d683dc0bb` was recorded in `outputs/m3/audit/label_hashes.txt`
before the answer key was opened. The original file is kept read-only as `labels_R1_original.csv`.

- Design: single-rater fallback (declared by Halidh 2026-12-08 10:04 UTC). **No inter-rater κ exists.**
- "Can't tell": 14 of 120 (11.7%). κ uses the other 106.
- **Primary S3 κ (geometric category → action vs Halidh): 0.4445**, 95 % CI [0.3201, 0.56]. Raw agreement 63.2%.
- Sensitivity ("can't tell" counted as disagreement): κ 0.374, CI [0.2674, 0.4777].
- Threshold stability: max 13.0% of polygons change category (< 15 %: True).
- **S3 verdict: FAIL (single rater).**
- Datasets flagged for > 30 % "can't tell": none.

| Dataset | Crops | Can't tell | κ (descriptive) | Agreement |
|---|---|---|---|---|
| HOT clean five | 40 | 11 | 0.4831 | 0.6552 |
| Khartoum | 40 | 3 | 0.5478 | 0.7027 |
| Paris | 40 | 0 | 0.3233 | 0.55 |

Confusion matrix (rows = geometric category mapped to an action; columns = Halidh's label):

| | R1:accept | R1:edit | R1:delete | R1:cant_tell |
|---|---|---|---|---|
| geometry:accept | 34 | 3 | 0 | 3 |
| geometry:edit | 14 | 18 | 3 | 5 |
| geometry:delete | 3 | 16 | 15 | 6 |

κ here is design-balanced (40 crops per category and per dataset), not weighted to how common each category
is. With a single rater, disagreement can come from the geometric rule, from OSM/SpaceNet label errors, or from
the rater; these cannot be separated.
<!-- AUDIT_RESULTS_END -->
