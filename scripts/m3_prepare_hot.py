"""Milestone 3: select HOT 4x4-tile blocks (pre-registration §1 block rule), verify tile IDs against the HF
test split, mosaic each block, and clip the project's full OSM buildings to the block footprint.

Outputs: data/hot/blocks/<project>/<unit>.tif (lossless deflate mosaic), <unit>_refs.geojson,
         data/hot/blocks/blocks_index.csv, data/hot/blocks/prepare_report.json
Imagery CC BY 4.0 (contributors of Open Imagery Network); labels ODbL 1.0 (© OpenStreetMap contributors).
"""

import json
import random
import re
import tarfile
import time
import urllib.parse
import urllib.request
from pathlib import Path

import geopandas as gpd
import pandas as pd
import rasterio
from rasterio.merge import merge
from shapely.geometry import box

ROOT = Path(__file__).resolve().parent.parent
ARCH = ROOT / "data" / "hot" / "archives"
OUT = ROOT / "data" / "hot" / "blocks"
PROJECTS = {10655: ("hot", "Tajikistan"), 29145: ("hot", "Peru"), 17127: ("hot", "Eswatini"),
            14859: ("hot", "Japan"), 18622: ("hot", "Philippines"), 18515: ("mozambique", "Mozambique")}
MAX_BLOCKS = 8
TILE_RE = re.compile(r"chips/(OAM-(\d+)-(\d+)-19)\.tif$")


def hf_test_tile_ids(project_id: int) -> set[str]:
    base = "https://datasets-server.huggingface.co/filter"
    ids, offset = set(), 0
    while True:
        q = urllib.parse.urlencode({"dataset": "hotosm/vhr-building-segmentation", "config": "default",
                                    "split": "test", "where": f'"project_id"={project_id}',
                                    "offset": offset, "length": 100})
        for attempt in range(8):
            try:
                d = json.load(urllib.request.urlopen(f"{base}?{q}", timeout=60))
                break
            except Exception:
                time.sleep(2 * (attempt + 1))
        else:
            raise RuntimeError("HF filter API unavailable")
        ids |= {r["row"]["tile_id"] for r in d["rows"]}
        offset += 100
        if offset >= d["num_rows_total"]:
            return ids


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    index, report = [], {}
    for pid, (set_name, country) in PROJECTS.items():
        tar_path = ARCH / f"project_{pid}" / "data.tar.gz"
        with tarfile.open(tar_path) as tf:
            members = {m.name: m for m in tf.getmembers()}
            tiles = {}
            for name in members:
                m = TILE_RE.search(name)
                if m:
                    tiles[(int(m.group(2)), int(m.group(3)))] = m.group(1)
            osm_member = next(n for n in members if n.endswith("labels/osm-result.geojson"))
            osm = gpd.read_file(tf.extractfile(osm_member))
            if osm.crs is None:
                osm = osm.set_crs(4326)
            osm = osm[osm.geometry.notna() & ~osm.geometry.is_empty]
            osm = osm[osm.geom_type.isin(["Polygon", "MultiPolygon"])]

            hf_ids = hf_test_tile_ids(pid)
            arch_ids = set(tiles.values())
            # candidate blocks
            blocks = {}
            for (x, y), tid in tiles.items():
                blocks.setdefault((x // 4, y // 4), []).append((x, y))
            full = {k: v for k, v in blocks.items() if len(v) == 16}

            def block_bounds(bx, by):
                # bounds from member tiles' georeferencing (read lazily below); use tile math for screening
                import math
                n = 2 ** 19
                lon = lambda x: x / n * 360 - 180  # noqa: E731
                lat = lambda y: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / n))))  # noqa: E731
                return lon(bx * 4), lat(by * 4 + 4), lon(bx * 4 + 4), lat(by * 4)

            sindex = osm.sindex
            eligible = [k for k in sorted(full) if len(sindex.query(box(*block_bounds(*k)), predicate="intersects"))]
            order = eligible[:]
            random.Random(42).shuffle(order)
            chosen = []
            for k in order:
                if all(max(abs(k[0] - c[0]), abs(k[1] - c[1])) >= 2 for c in chosen):
                    chosen.append(k)
                if len(chosen) == MAX_BLOCKS:
                    break

            proj_dir = OUT / f"project_{pid}"
            proj_dir.mkdir(exist_ok=True)
            not_in_hf = []
            for bx, by in chosen:
                unit = f"p{pid}_b{bx}_{by}"
                srcs = []
                tmp_dir = proj_dir / "_tiles"
                tmp_dir.mkdir(exist_ok=True)
                for x, y in sorted(full[(bx, by)]):
                    tid = tiles[(x, y)]
                    if tid not in hf_ids:
                        not_in_hf.append(tid)
                    for suffix in (".tif", ".tif.aux.xml"):
                        name = next(n for n in members if n.endswith(f"chips/{tid}{suffix}"))
                        (tmp_dir / f"{tid}{suffix}").write_bytes(tf.extractfile(members[name]).read())
                    srcs.append(rasterio.open(tmp_dir / f"{tid}.tif"))
                mosaic, transform = merge(srcs, indexes=[1, 2, 3])
                crs = srcs[0].crs
                for s in srcs:
                    s.close()
                profile = {"driver": "GTiff", "dtype": "uint8", "count": 3, "height": mosaic.shape[1],
                           "width": mosaic.shape[2], "crs": crs, "transform": transform, "compress": "deflate"}
                with rasterio.open(proj_dir / f"{unit}.tif", "w", **profile) as dst:
                    dst.write(mosaic)
                    footprint = box(*dst.bounds)
                for f in tmp_dir.iterdir():
                    f.unlink()
                tmp_dir.rmdir()
                refs = osm.to_crs(crs) if osm.crs != crs else osm
                refs = gpd.clip(refs[["geometry"]], footprint)
                refs = refs[refs.geom_type.isin(["Polygon", "MultiPolygon"]) & (refs.area > 0)]
                refs = refs.explode(index_parts=False).reset_index(drop=True)
                refs.to_file(proj_dir / f"{unit}_refs.geojson", driver="GeoJSON")
                index.append({"set": set_name, "unit": unit, "project": f"{pid}_{country}", "bx": bx, "by": by,
                              "block_path": f"project_{pid}/{unit}.tif",
                              "refs_path": f"project_{pid}/{unit}_refs.geojson", "n_osm_refs": len(refs)})
            report[pid] = {"country": country, "set": set_name, "archive_tiles": len(arch_ids),
                           "hf_test_tiles": len(hf_ids), "archive_tiles_not_in_hf_test": len(arch_ids - hf_ids),
                           "hf_test_tiles_not_in_archive": len(hf_ids - arch_ids),
                           "full_4x4_blocks": len(full), "eligible_blocks": len(eligible),
                           "chosen_blocks": len(chosen), "sampled_tiles_not_in_hf_test": not_in_hf,
                           "osm_buildings_in_project": len(osm)}
            print(pid, report[pid], flush=True)
    pd.DataFrame(index).to_csv(OUT / "blocks_index.csv", index=False)
    (OUT / "prepare_report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
