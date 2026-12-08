"""Download a reproducible random sample of SpaceNet 2 Khartoum chips + building labels.

Data: SpaceNet 2 Buildings, AOI_5_Khartoum, (c) SpaceNet Partners, CC BY-SA 4.0
https://spacenet.ai/spacenet-buildings-dataset-v2/
Files are fetched anonymously over HTTPS from the public `spacenet-dataset` S3 bucket.

Usage: python scripts/download_spacenet_sample.py --n 60 --seed 42
"""

import argparse
import json
import random
import re
import urllib.request
from pathlib import Path

BUCKET = "https://spacenet-dataset.s3.amazonaws.com"
PREFIX = "spacenet/SN2_buildings/train/AOI_5_Khartoum"
ROOT = Path(__file__).resolve().parent.parent / "data" / "khartoum"


def list_keys(prefix: str) -> list[str]:
    keys, token = [], None
    while True:
        url = f"{BUCKET}/?list-type=2&prefix={prefix}&max-keys=1000"
        if token:
            url += "&continuation-token=" + urllib.request.quote(token, safe="")
        text = urllib.request.urlopen(url, timeout=60).read().decode()
        keys += re.findall(r"<Key>(.*?)</Key>", text)
        m = re.search(r"<NextContinuationToken>(.*?)</NextContinuationToken>", text)
        if not m:
            return keys
        token = m.group(1)


def fetch(key: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(f"{BUCKET}/{key}", dest)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=60)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    img_keys = [k for k in list_keys(f"{PREFIX}/PS-RGB/") if k.endswith(".tif")]
    ids = sorted(int(re.search(r"_img(\d+)\.tif$", k).group(1)) for k in img_keys)
    sample = sorted(random.Random(args.seed).sample(ids, args.n))
    print(f"{len(ids)} chips available; sampling {args.n} with seed {args.seed}")

    for i in sample:
        fetch(f"{PREFIX}/PS-RGB/SN2_buildings_train_AOI_5_Khartoum_PS-RGB_img{i}.tif",
              ROOT / "images" / f"img{i}.tif")
        fetch(f"{PREFIX}/geojson_buildings/SN2_buildings_train_AOI_5_Khartoum_geojson_buildings_img{i}.geojson",
              ROOT / "labels" / f"img{i}.geojson")
    (ROOT / "sample_manifest.json").write_text(json.dumps(
        {"source": f"{BUCKET}/{PREFIX}", "licence": "CC BY-SA 4.0, SpaceNet Partners",
         "n_available": len(ids), "seed": args.seed, "image_ids": sample}, indent=2))
    print("done:", sample)


if __name__ == "__main__":
    main()
