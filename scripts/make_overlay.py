"""Visual sanity check: chip image + SpaceNet reference outlines + predictions coloured by outcome.

Imagery and labels: SpaceNet Partners, CC BY-SA 4.0 (figure is adapted material under the same licence).
Usage: python scripts/make_overlay.py img1276 img1437
"""

import json
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import rasterio  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def main(chips):
    limits = np.array(json.loads((ROOT / "outputs" / "inference_log.json").read_text())["stretch_limits_uint16"])
    scores = pd.read_csv(ROOT / "outputs" / "eval" / "per_prediction.csv").set_index("pred_id")
    fig, axes = plt.subplots(1, len(chips), figsize=(7 * len(chips), 7))
    for ax, chip in zip(np.atleast_1d(axes), chips, strict=True):
        with rasterio.open(ROOT / "data" / "khartoum" / "images" / f"{chip}.tif") as src:
            img = src.read([1, 2, 3]).astype(np.float32)
            b = src.bounds
        lo, hi = limits[:, 0].reshape(3, 1, 1), limits[:, 1].reshape(3, 1, 1)
        img = np.clip((img - lo) / (hi - lo), 0, 1).transpose(1, 2, 0)
        ax.imshow(img, extent=(b.left, b.right, b.bottom, b.top))
        ref = gpd.read_file(ROOT / "data" / "khartoum" / "labels" / f"{chip}.geojson")
        if len(ref):
            ref.boundary.plot(ax=ax, color="yellow", lw=1.4)
        pred = gpd.read_file(ROOT / "outputs" / "predictions" / f"{chip}.geojson")
        if len(pred):
            tp = pred["pred_id"].map(scores["tp_iou50"]).fillna(0).astype(int)
            pred[tp == 1].boundary.plot(ax=ax, color="lime", lw=1.2)
            pred[tp == 0].boundary.plot(ax=ax, color="red", lw=1.0)
        ax.set_title(chip)
        ax.set_axis_off()
    fig.suptitle("yellow = SpaceNet reference   green = prediction correct (IoU≥0.5)   red = prediction incorrect")
    fig.text(0.5, 0.01, "Imagery & labels: SpaceNet Partners, CC BY-SA 4.0. Predictions: fAIr dinov3s-buildings "
             "(DINOv3 License).", ha="center", fontsize=9)
    fig.tight_layout()
    out = ROOT / "outputs" / "figures" / "overlay_examples.png"
    fig.savefig(out, dpi=130)
    print(out)


if __name__ == "__main__":
    main(sys.argv[1:] or ["img1276", "img1437"])
