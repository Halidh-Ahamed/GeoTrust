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
| Commit e-mail | GitHub noreply address before first push | Needs the exact noreply address; history rewrite prepared |
| Citation name | Given names "Halidh Ahamed", family name "M" | Applied in `CITATION.cff`, paper, `LICENSE`, README |
| Audit crops | Not public until licence findings are approved | Removed from the tracked files; kept locally; will be absent from rewritten history |
| Visibility | Public | Prepared |

## History rewrite (to run once the noreply address is known)

All four commits and both tags are rewritten so that the public history:
- uses `Halidh Ahamed M <noreply address>` as author, committer and tagger;
- contains no audit crop image in any commit;
- contains no local home-directory path in any old log file.

File contents of every commit otherwise stay identical. The original history is kept locally (a git bundle and
`refs/original-history/*` refs) and is never pushed. Only `main` and the two rewritten tags are pushed.
