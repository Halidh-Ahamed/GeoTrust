# Licences and data-independence checks (2026-12-08)

Not legal advice. These are my readings of the licence texts and of the published metadata.

## 1. Is the Khartoum sample independent of the model's training data?

### Checks run (queries only, nothing downloaded)
I queried the Hugging Face datasets-server `/filter` API against all 72,363 tiles of `hotosm/vhr-building-segmentation`. That is the dataset the `dinov3s-buildings` decoder was trained, validated and tested on (train 57,890 / validation 7,237 / test 7,236). Each tile carries `bbox_*`, `country` and `imagery_url` fields.

| Query | train | validation | test |
|---|---|---|---|
| `country = 'Sudan'` | 0 | 0 | 0 |
| Tile bbox intersects a Khartoum box (31.5–33.5 E, 14.5–16.5 N) | 0 | 0 | 0 |
| Tile bbox intersects a box covering all of Sudan and its neighbours (21–39 E, 8–23 N) | 0 | 0 | 0 |
| Positive control: `country = 'Tajikistan'` (test split) | – | – | 791 |
| Positive control: Tajikistan bbox (67.5–69 E, 39–40 N), test split | – | – | 791 |
| Positive control: `country = 'Myanmar'` | 43,879 | – | – |

The positive controls show that the filter works, so the zeros are real.

### Conclusion
- **[A] Geography:** no training, validation or test tile lies within roughly 1,000 km of Khartoum.
- **[A] Imagery:** the training imagery is OpenAerialMap (all `imagery_url` values are tiles.openaerialmap.org). SpaceNet 2 Khartoum is 2015 WorldView-3 satellite imagery from DigitalGlobe/Maxar. With zero spatial overlap, the same pixels cannot appear in both.
- **[A] Labels:** the training labels are OSM. SpaceNet labels were drawn by SpaceNet's own annotators following the SpaceNet labelling guide.
- **[A] Backbone pretraining:** the encoder is DINOv3 ViT-S/16 pretrained on **LVD-1689M**, a web-image corpus. It is not the DINOv3 satellite variant (SAT-493M, Maxar imagery). The fAIr model card and `pipeline.py` both name the LVD1689M checkpoint.
- **[D] Residual uncertainty:** I cannot inspect LVD-1689M itself, so I can't fully rule out that some web image of Khartoum is in it. This is very unlikely to matter, because the backbone is frozen and generic.
- **[C] Inconsistency in upstream docs:** the HF model card says "~58k chips" and the fAIr README says "~37k train after drop-null". Both refer to the same dataset, so it doesn't change the result above.
- **[C] Consequence:** Khartoum is a true out-of-distribution test. That matters scientifically, but it means we should expect low accuracy, in line with the published 0.20 global-test F1.

## 2. SpaceNet 2 — CC BY-SA 4.0

Source: https://spacenet.ai/spacenet-buildings-dataset-v2/ says "The SpaceNet Dataset by SpaceNet Partners is licensed under a Creative Commons Attribution-ShareAlike 4.0 International License". Licence text: https://creativecommons.org/licenses/by-sa/4.0/

### Attribution (BY)
Wherever SpaceNet material appears (images, labels, figures that show imagery), give:
- the creator: "SpaceNet Partners";
- the dataset name and a link: SpaceNet 2 Buildings, AOI_5 Khartoum, https://spacenet.ai/spacenet-buildings-dataset-v2/;
- the licence name and link: CC BY-SA 4.0;
- a note of changes we made, e.g. "16-bit imagery converted to 8-bit by per-band 2–98 % percentile stretch";
- the requested citation: Van Etten, A., Lindenbaum, D., & Bacastow, T.M. (2018). SpaceNet: A Remote Sensing Dataset and Challenge Series. arXiv:1807.01232.

### Share-alike (SA)
Share-alike applies only to *adapted material that we share*.
- **Covered:** if we publish converted chips, cropped imagery, edited labels, or figures that reproduce SpaceNet imagery, those items must be released under CC BY-SA 4.0 (or a compatible licence), with no added restrictions.
- **Probably covered (grey area):** model predictions (GeoJSON) generated from SpaceNet images. The safe choice is to release them under CC BY-SA 4.0 too.
- **Not covered:** our own code, our report text, and numerical results such as metrics, ECE values and tables. Facts and independent code are not adapted material.

### Practical setup for a public GitHub repo
- Keep `data/` and `models/` out of git (`.gitignore`), and provide a download script instead.
- The code can use any licence you choose (e.g. MIT or Apache-2.0).
- Put the attribution block above in the README.
- Mark any figure that shows imagery with "Imagery and labels: SpaceNet Partners, CC BY-SA 4.0".

## 3. Model licences, documented separately

| Component | What it is | Licence | Source |
|---|---|---|---|
| DINOv3 ViT-S/16 encoder weights (LVD-1689M) | Meta's backbone, frozen inside the ONNX | **DINOv3 License** (Meta, 19 Aug 2025) | https://github.com/facebookresearch/dinov3/blob/main/LICENSE.md |
| `dinov3s_buildings.onnx` (HOT building model: encoder + HOT-trained decoder in one file) | The file we'd download | **DINOv3 License** – HF repo card `license: other / dinov3-license`; fAIr STAC item `license: other` linking to the DINOv3 License. fAIr README: "The model and every local model fine-tuned from it fall under that license." There is **no separate licence for the HOT decoder weights**. | https://huggingface.co/kshitijrajsharma/dinov3-hot-buildings |
| fAIr-models pipeline code | Model wrapper, STAC item | AGPL-3.0 | https://github.com/hotosm/fAIr-models |
| `dinov3-hot` recipe code (decoder, post-processing, watershed) | Code our inference imports | **No LICENSE file in the repo** (checked at commit dee030e); the fAIr README calls it Apache-2.0 | https://github.com/kshitijrajsharma/dinov3-hot |
| Model training data `hotosm/vhr-building-segmentation` | Not downloaded by us | Imagery CC BY 4.0 (OpenAerialMap), labels ODbL (OSM) | https://huggingface.co/datasets/hotosm/vhr-building-segmentation |

### Notes
- [C] The two licences that apply to the weights are the same licence. The HOT model adds no separate licence on top of DINOv3, so accepting the DINOv3 License covers the whole ONNX file.
- [C] Whether the ODbL on the OSM training labels carries over to the trained weights is legally unsettled. It doesn't affect evaluation use.
- [C] Because of the AGPL-3.0 and no-licence code, our repo should **import** that code from a local clone, not copy it, unless we're willing to make our repo AGPL-3.0.
- **DINOv3 credit line** for the README/report: "This work uses DINOv3 (Siméoni et al., 2025, arXiv:2508.10104) under the DINOv3 License, via the HOT fAIr `dinov3s-buildings` model."

### Correction (2026-12-08, release preparation)
The dinov3-hot repository's own README has a "License" section stating Apache-2.0; the repository still contains no LICENSE file (latest commit is `dee030e`) and GitHub detects no licence. Not independently verified. The table row above is kept as originally recorded.
