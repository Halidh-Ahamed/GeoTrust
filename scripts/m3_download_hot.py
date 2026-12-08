"""Milestone 3: download HOT vhr-building-segmentation per-project archives for the test-split projects.

Files: https://huggingface.co/datasets/hotosm/vhr-building-segmentation/tree/main/raw/project_<id>/
Imagery CC BY 4.0 (contributors of Open Imagery Network); labels ODbL 1.0 (© OpenStreetMap contributors).
Archives are kept under data/hot/archives/; extraction of sampled blocks is done by m3_prepare_hot.py.
"""

import hashlib
import json
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://huggingface.co/datasets/hotosm/vhr-building-segmentation/resolve/main/raw"
PROJECTS = {10655: "Tajikistan", 29145: "Peru", 17127: "Eswatini", 14859: "Japan", 18622: "Philippines",
            18515: "Mozambique"}
FILES = ("metadata.json", "aoi.geojson", "tiles.geojson", "data.tar.gz")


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
        except Exception:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"failed: {url}")


def main() -> None:
    out = ROOT / "data" / "hot" / "archives"
    manifest = {}
    for pid, country in PROJECTS.items():
        for f in FILES:
            fetch(f"{BASE}/project_{pid}/{f}", out / f"project_{pid}" / f)
        tar = out / f"project_{pid}" / "data.tar.gz"
        manifest[pid] = {"country": country, "bytes": tar.stat().st_size,
                         "sha256": hashlib.sha256(tar.read_bytes()).hexdigest()}
        print(pid, country, manifest[pid]["bytes"], flush=True)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
