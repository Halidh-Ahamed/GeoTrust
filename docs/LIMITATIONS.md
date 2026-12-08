# Limitations

Read these before using any GeoTrust result.

## Scope
- **One model.** fAIr `dinov3s-buildings` with catalogue default parameters. Fine-tuned local fAIr models,
  other architectures or other thresholds may behave differently.
- **Four regions.** Khartoum and Paris (60 and 100 SpaceNet chips), five HOT test projects, one Mozambique project.
  Nothing here is a claim about other cities, countries or HOT projects in general.
- **Low detection accuracy.** 75–78 % of predictions are incorrect at IoU 0.5 in K, P and H, so calibration is
  studied on a mostly-wrong population.

## Statistical
- **Few geographic replicates:** three strips per orientation; five HOT projects. Between-area variability is
  large and poorly estimated.
- **Bootstrap scope:** CIs cover evaluation-sample uncertainty and treat fitted calibrators as fixed. HOT CIs are
  conditional on the five projects.
- **ECE bias:** ECE is biased upward in small samples; small-set values should be read with care.
- **Overlapping few-shot draws:** in the smallest Paris pool, n = 200 draws overlap (mean Jaccard 0.34), so draw
  spread understates the variability of a new sample.
- **IoU dependence:** P1 does not hold at IoU 0.3.
- **Multiplicity:** only P1–P5 are confirmatory; the many exploratory analyses are not corrected for multiple
  comparisons and should be read as descriptive.

## Labels
- **HOT reference labels** include an apparent label–imagery offset (Peru ≥ ~12 m, Eswatini ~4 m). It was found
  post hoc and not corrected; it inflates HOT errors.
- **SpaceNet labels** follow SpaceNet's guide, which may differ from OSM mapping practice.

## Human audit
- **Single rater, who is also the author.** No inter-rater κ exists. Disagreement cannot be split between the
  geometric rule, reference-label errors and the rater.
- **Design-balanced κ** (40 per category and dataset), not weighted to how common each category is.
- **Crop size:** all 8 Peru crops were "can't tell"; some imagery is hard to judge at this crop size.

## Process
- **Design change:** the spatial partition was amended after a pre-run feasibility check, before outcomes, and
  the information available at that time is documented in Amendment 01 §6.
- **Blindness deviations:** Paris accuracy metrics existed (not displayed) before the amendment; three chip-level
  TP counts were seen while drafting it; the audit key's header line (column names only) was printed once.
- **AI assistance:** analysis code and text were executed and drafted by an AI assistant under the author's
  direction and review. All human labels are the author's.

## What GeoTrust does not show
- **No workload reduction.** Review curves are simulations on reference labels; mapper time and effort were not
  measured.
- **No automatic acceptance.** High (even calibrated) confidence does not mean a prediction is correct; every
  prediction still needs human review.
- **No generalisation** beyond the evaluated model and regions.
