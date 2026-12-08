"""Milestone 3: download a reproducible random sample of SpaceNet 2 chips + building labels for one AOI.

Same sampling logic as Milestone 2's download_spacenet_sample.py (sorted IDs, random.Random(seed).sample),
generalised to any SN2 AOI. Data: SpaceNet Partners, CC BY-SA 4.0.

Usage: python scripts/m3_download_spacenet.py --aoi AOI_3_Paris --name paris --n 100 --seed 42
"""

import argparse
import json
import random
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

BUCKET = "https://spacenet-dataset.s3.amazonaws.com"
ROOT = Path(__file__).resolve().parent.parent


def list_keys(prefix: str) -> list[str]:
    keys, token = [], None
    while True:
        url = f"{BUCKET}/?list-type=2&prefix={prefix}&max-keys=1000"
        if token:
            url += "&continuation-token=" + urllib.parse.quote(token, safe="")
        text = urllib.request.urlopen(url, timeout=60).read().decode()
        keys += re.findall(r"<Key>(.*?)</Key>", text)
        m = re.search(r"<NextContinuationToken>(.*?)</NextContinuationToken>", text)
        if not m:
            return keys
        token = m.group(1)


def fetch(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(5):
        try:
            tmp = dest.with_suffix(dest.suffix + ".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.rename(dest)
            return
        except Exception:  # network hiccup: retry with backoff
            time.sleep(2 ** attempt)
    raise RuntimeError(f"failed to download {url}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aoi", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    prefix = f"spacenet/SN2_buildings/train/{args.aoi}"
    out = ROOT / "data" / args.name
    img_keys = [k for k in list_keys(f"{prefix}/PS-RGB/") if k.endswith(".tif")]
    ids = sorted(int(re.search(r"_img(\d+)\.tif$", k).group(1)) for k in img_keys)
    sample = sorted(random.Random(args.seed).sample(ids, args.n))
    print(f"{len(ids)} chips available; sampling {args.n} with seed {args.seed}", flush=True)
    for i in sample:
        fetch(f"{BUCKET}/{prefix}/PS-RGB/SN2_buildings_train_{args.aoi}_PS-RGB_img{i}.tif",
              out / "images" / f"img{i}.tif")
        fetch(f"{BUCKET}/{prefix}/geojson_buildings/SN2_buildings_train_{args.aoi}_geojson_buildings_img{i}.geojson",
              out / "labels" / f"img{i}.geojson")
    (out / "sample_manifest.json").write_text(json.dumps(
        {"source": f"{BUCKET}/{prefix}", "licence": "CC BY-SA 4.0, SpaceNet Partners",
         "n_available": len(ids), "seed": args.seed, "image_ids": sample}, indent=2))
    print("done", flush=True)


if __name__ == "__main__":
    main()
