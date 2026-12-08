# Publication checklist and release text

Nothing here has been published. Every step below needs Halidh's explicit go-ahead.

## Repository description (GitHub "About", ≤ 350 characters)

> Pre-registered evaluation of confidence calibration, cross-region transfer and human review prioritisation for
> HOT fAIr's building-mapping model (Khartoum, Paris, HOT projects). Includes negative results and a single-rater
> human audit. Student research, not peer reviewed.

## Suggested topics

`calibration` `building-extraction` `humanitarian-mapping` `openstreetmap` `remote-sensing` `geoai`
`spatial-cross-validation` `human-in-the-loop` `preregistration` `reproducible-research`

## Release notes draft (tag `m3-complete`, or a new tag after the release commit)

**GeoTrust — Milestone 3 research release**

- Pre-registered study (frozen pre-registration + Amendment 01, hashes in `notes/`).
- Paris (confirmatory): Khartoum-fitted Platt scaling reduces ECE 0.472 → 0.074 (P1 pass) but is not sufficient
  (P2 fail); few-shot target not met up to 200 polygons (P3 fail); feature model ranks worse (P4); lowest-confidence
  review beats random in simulation (P5 pass).
- Single-rater audit: κ 0.4445 [0.3201, 0.56], S3 fail. No inter-rater κ.
- No workload-reduction claim; no recommendation to auto-accept predictions.
- Reproduce: `bash scripts/reproduce_m3.sh verify`.
- Datasets and model weights are not included; see `REPRODUCE.md` and `docs/DATA_AND_LICENSING.md`.

## Before pushing (decisions for Halidh)

1. **Licence.** Choose MIT or Apache-2.0 for code (and optionally CC BY 4.0 for text). See
   `docs/DATA_AND_LICENSING.md` §4. Then add `LICENSE` and the `license:` field in `CITATION.cff`.
2. **Commit e-mail.** All commits carry the author's personal Gmail address. GitHub shows it publicly. To hide it,
   rewrite the author e-mail to a GitHub `…@users.noreply.github.com` address before the first push (rewrites
   commit IDs; tags must be re-pointed). Not done.
3. **Author name in `CITATION.cff`.** Confirm the given/family name split.
4. **Third-party imagery in the repo.** 120 audit crops and two older figures show SpaceNet (CC BY-SA 4.0) and
   OpenAerialMap (CC BY 4.0) imagery, with attribution files. Keep (recommended: needed for re-auditing) or remove
   before publishing.
5. **Visibility.** Public or private repository.

## Checks already done

- No API keys, tokens, passwords or `.env` files in tracked files.
- No local home-directory paths in tracked files (four logs redacted).
- `data/`, `models/*.onnx`, `upstream/`, raw prediction maps and the 14 MB labelling page are gitignored.
- Tracked content ≈ 28 MB; `.git` ≈ 18 MB; largest file 2.6 MB. No Git LFS needed.
