# Audit crops: licence and attribution

**The 120 crop images are not in the public repository.** They are kept by the author and withheld until their
release is approved (licence review: `docs/DATA_AND_LICENSING.md` §5). The audit labels, answer key and results
that refer to them are public.

If the crops are released, each one keeps the licence of its source imagery (it shows a cut-out of the imagery
with one predicted building outline drawn on it). The source of every crop is in `../audit_key.csv`.

| Crops | Imagery | Licence |
|---|---|---|
| 40 Khartoum, 40 Paris | SpaceNet 2 (AOI_5 Khartoum, AOI_3 Paris), SpaceNet Partners, https://spacenet.ai/spacenet-buildings-dataset-v2/ | CC BY-SA 4.0 |
| 8 Tajikistan (HOT project 10655) | FAZO Institute, via OpenAerialMap / Open Imagery Network | CC BY-SA 4.0 |
| 9 Eswatini (17127), 8 Peru (29145), 8 Japan (14859), 7 Philippines (18622) | National Disaster Management Agency Eswatini; CONIDA; CrisisMappersJapan / DRONEBIRD; Help.NGO — via OpenAerialMap / Open Imagery Network | CC BY 4.0 |

Changes made: SpaceNet 16-bit imagery converted to 8-bit by a per-band 2–98 % percentile stretch; all imagery
cropped; predicted outline from the fAIr `dinov3s-buildings` model drawn. SpaceNet citation: Van Etten,
Lindenbaum & Bacastow (2018), arXiv:1807.01232. Licences: https://creativecommons.org/licenses/by-sa/4.0/ and
https://creativecommons.org/licenses/by/4.0/. GeoTrust's MIT and CC BY 4.0 grants do not apply to these images.
