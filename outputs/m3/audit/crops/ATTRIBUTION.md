# Attribution and licence for the audit crops

Each crop shows a cut-out of third-party imagery with one predicted building outline (from the fAIr
`dinov3s-buildings` model) drawn on it. The crops keep the licence of the imagery they come from.

- **Khartoum and Paris crops:** SpaceNet 2 (AOI_5 Khartoum, AOI_3 Paris), SpaceNet Partners,
  https://spacenet.ai/spacenet-buildings-dataset-v2/, licensed **CC BY-SA 4.0**
  (https://creativecommons.org/licenses/by-sa/4.0/). Changes: 16-bit imagery converted to 8-bit by a per-band
  2–98 % percentile stretch, cropped, predicted outline drawn. Citation: Van Etten, Lindenbaum & Bacastow (2018),
  arXiv:1807.01232. Under share-alike, these crops are shared under CC BY-SA 4.0.
- **HOT crops:** OpenAerialMap imagery via `hotosm/vhr-building-segmentation`, licensed **CC BY 4.0**
  (https://creativecommons.org/licenses/by/4.0/). Changes: cropped, predicted outline drawn.

Which dataset each crop comes from is recorded in `../audit_key.csv`. The repository's code licence does not
apply to these images.
