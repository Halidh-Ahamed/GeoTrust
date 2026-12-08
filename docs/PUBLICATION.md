# Publication checklist and release text

Nothing has been pushed or published. The push happens only after Halidh's explicit final approval.

## Repository description (GitHub "About")

> Pre-registered evaluation of confidence calibration, cross-region transfer and human review prioritisation for
> HOT fAIr's building-mapping model (Khartoum, Paris, HOT projects). Includes negative results and a single-rater
> human audit. Student research, not peer reviewed.

## Suggested topics

`calibration` `building-extraction` `humanitarian-mapping` `openstreetmap` `remote-sensing` `geoai`
`spatial-cross-validation` `human-in-the-loop` `preregistration` `reproducible-research`

## Release notes draft

**GeoTrust — Milestone 3 research release**

- Pre-registered study (frozen pre-registration + Amendment 01, hashes in `notes/`).
- Paris (confirmatory): Khartoum-fitted Platt scaling reduces ECE 0.472 → 0.074 (P1 pass) but is not sufficient
  (P2 fail); few-shot target not met up to 200 polygons (P3 fail); feature model ranks worse (P4); lowest-confidence
  review beats random in simulation (P5 pass).
- Single-rater audit: κ 0.4445 [0.3201, 0.56], S3 fail. No inter-rater κ.
- No workload-reduction claim; no recommendation to auto-accept predictions.
- Reproduce: `bash scripts/reproduce_m3.sh verify`.
- Licences: code MIT; paper and docs CC BY 4.0; third-party-derived material under its own terms (`LICENSING.md`).
- Not included: datasets, model weights, the 120 audit crop images, the Milestone 2 prediction outlines (`outputs/khartoum_predictions.geojson`).
- Per-prediction result tables are included for reproducibility; no additional licence is granted by us for them.

## Decisions taken (Halidh, 2026-12-08)

| Item | Decision | Status |
|---|---|---|
| Code licence | MIT, only for our original code | Applied (`LICENSE`), after checking no upstream code is copied |
| Docs/paper licence | CC BY 4.0 where legally possible | Applied (`LICENSES/CC-BY-4.0.txt`, `LICENSING.md`) |
| Commit e-mail | GitHub noreply address before first push | Applied: all commits and tags rewritten to the noreply address |
| Citation name | Given names "Halidh Ahamed", family name "M" | Applied in `CITATION.cff`, paper, `LICENSE`, README |
| Audit crops | Not public until licence findings are approved | Removed from tracking and from every commit; kept locally |
| Result tables | Keep for reproducibility; no additional licence granted | Applied (`LICENSING.md`); `outputs/khartoum_predictions.geojson` withheld and removed from every commit |
| Visibility | Public | Prepared |

## History rewrite (done, 2026-12-08)

The history was rewritten so that every commit and tag:
- uses `Halidh Ahamed M <252462370+Halidh-Ahamed@users.noreply.github.com>` as author, committer and tagger;
- contains no audit crop image and no `outputs/khartoum_predictions.geojson`;
- contains no local home-directory path in any log file.

File contents otherwise stay identical. The pre-rewrite history is kept only locally (git bundles in `archive/`,
gitignored, and `refs/original-history/*`), and is never pushed. Push only `main` and the tags `m3-pre-audit` and
`m3-complete`.
