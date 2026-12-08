"""Milestone 3 E5: build the blind human-audit sheets (pre-registration §6 E5 as amended by
notes/m3_amendment_01.md §7 and §7a).

120 crops, all from the three action categories, balanced both ways:
               correct  fragment_or_merge  background   total
  Khartoum        14           13              13         40
  Paris           13           14              13         40
  HOT clean five  13           13              14         40
Sampling frame: all usable polygons (K/P: every polygon lies in an evaluation strip; HOT: all 33 blocks).
Within HOT each category's crops are split as evenly as possible over the 5 projects (extra crops to projects
chosen with seed 42; any shortfall filled from other projects in the same category and logged). Mozambique is
excluded. Simple random sampling, seed 42; display order shuffled with seed 42.

Each crop shows imagery + predicted outline only. Two identical sheets are written (R1, R2) so the raters label
independently, each with their own browser storage key and their own CSV file name.

Outputs (outputs/m3/audit/):
  audit_sheet_R1.html, audit_sheet_R2.html   one per rater
  crops/*.png                                the same crops as images
  audit_key.csv                              HIDDEN KEY; join only after labels are hashed (Amendment §7a)
  audit_composition.txt, audit_allocation_log.txt, raters.txt (to fill in), label_hashes.txt (to fill in)
Imagery: SpaceNet Partners (CC BY-SA 4.0); OpenAerialMap contributors (CC BY 4.0).
"""

import base64
import io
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
from rasterio.windows import from_bounds  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))
from hcal.inference import to_uint8  # noqa: E402
from m3_experiments import data  # noqa: E402

OUT = ROOT / "outputs" / "m3" / "audit"
CATS = {"correct": ["correct"], "fragment_or_merge": ["fragment", "merge"], "background": ["background"]}
REGION_CODES = {"K": "khartoum", "P": "paris", "H": "hot"}
ALLOC = {"K": {"correct": 14, "fragment_or_merge": 13, "background": 13},
         "P": {"correct": 13, "fragment_or_merge": 14, "background": 13},
         "H": {"correct": 13, "fragment_or_merge": 13, "background": 14}}
MARGIN_M = 12


def image_path(region, unit):
    if region in ("khartoum", "paris"):
        return ROOT / "data" / region / "images" / f"{unit}.tif"
    idx = pd.read_csv(ROOT / "data" / "hot" / "blocks" / "blocks_index.csv").set_index("unit")
    return ROOT / "data" / "hot" / "blocks" / idx.loc[unit, "block_path"]


def crop_png(region, row, geom, limits):
    path = image_path(region, row["chip"])
    with rasterio.open(path) as src:
        g = gpd.GeoSeries([geom], crs=src.crs)
        gm = g.to_crs(g.estimate_utm_crs())
        x0, y0, x1, y1 = gm.buffer(MARGIN_M, join_style=2).to_crs(src.crs).total_bounds
        win = from_bounds(x0, y0, x1, y1, src.transform).round_offsets().round_lengths()
        arr = src.read([1, 2, 3], window=win, boundless=True, fill_value=0)
        tr = src.window_transform(win)
    img = to_uint8(arr, np.array(limits)) if limits is not None else arr.transpose(1, 2, 0)
    h, w = img.shape[:2]
    fig, ax = plt.subplots(figsize=(3.2, 3.2 * h / max(w, 1)))
    ax.imshow(img, extent=(tr.c, tr.c + tr.a * w, tr.f + tr.e * h, tr.f))
    g.boundary.plot(ax=ax, color="cyan", lw=1.6)
    ax.set_axis_off()
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    return buf.getvalue()


def sheet_html(rater, cards):
    n = len(cards)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Milestone 3 blind audit ({rater})</title>
<style>body{{font-family:system-ui,sans-serif;margin:20px;max-width:1200px}}
.grid{{display:flex;flex-wrap:wrap;gap:14px}}.card{{border:1px solid #ccc;border-radius:8px;padding:8px;width:260px}}
.card img{{width:100%}}.id{{font-weight:600;margin-bottom:4px}}select,input{{width:100%;margin-top:6px;font-size:14px;box-sizing:border-box}}
#bar{{position:sticky;top:0;background:#fff;padding:10px 0;border-bottom:1px solid #ddd;margin-bottom:12px}}</style></head>
<body><div id="bar"><b>Blind audit, rater {rater}: {n} predicted buildings.</b> The cyan outline is the model's predicted
building. For each crop, choose what a mapper should do with that polygon, judging from the imagery only:
<b>accept</b>: it outlines one real building well enough to keep.
<b>edit</b>: it is on real building(s) but the shape is wrong (covers several buildings, or only part of one).
<b>delete</b>: there is no building under it.
<b>can't tell</b>: the imagery does not allow a decision (blur, cloud, shadow, occlusion). Do not use it for doubt
between accept and edit.
Work alone: do not discuss crops with the other rater and do not consult OSM or other maps.
Progress: <span id="prog">0</span>/{n}
<button onclick="dl()">Download answers (labels_{rater}.csv)</button></div><div class="grid">{''.join(cards)}</div>
<p style="font-size:12px;color:#666">Imagery: SpaceNet Partners (CC BY-SA 4.0); OpenAerialMap contributors (CC BY 4.0).
Predictions: fAIr dinov3s-buildings (DINOv3 License).</p>
<script>
const sels=[...document.querySelectorAll('select')];const coms=[...document.querySelectorAll('input[data-c]')];
const K='m3audit_{rater}';const saved=JSON.parse(localStorage.getItem(K)||'{{}}');
function save(){{localStorage.setItem(K,JSON.stringify(saved));upd();}}
sels.forEach(s=>{{if(saved[s.dataset.id])s.value=saved[s.dataset.id];s.onchange=()=>{{saved[s.dataset.id]=s.value;save();}}}});
coms.forEach(c=>{{if(saved['c_'+c.dataset.c])c.value=saved['c_'+c.dataset.c];c.oninput=()=>{{saved['c_'+c.dataset.c]=c.value;save();}}}});
function upd(){{document.getElementById('prog').textContent=sels.filter(s=>s.value).length;}}upd();
function dl(){{const rows=['crop_id,rater,action,comment'].concat(sels.map((s,i)=>[s.dataset.id,'{rater}',s.value,
JSON.stringify(coms[i].value)].join(',')));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.join('\\n')],{{type:'text/csv'}}));
a.download='labels_{rater}.csv';a.click();}}
</script></body></html>"""


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "crops").mkdir(exist_ok=True)
    rng = np.random.default_rng(42)
    picks, log = [], []
    for code, region in REGION_CODES.items():
        df, _ = data(code)
        for cat, members in CATS.items():
            cand = df[df.category.isin(members)]
            k = ALLOC[code][cat]
            if code != "H":
                sel = cand.iloc[rng.choice(len(cand), size=k, replace=False)]
            else:
                projects = sorted(cand.stratum.unique())
                quota = {p: k // len(projects) for p in projects}
                for p in rng.choice(projects, size=k % len(projects), replace=False):
                    quota[p] += 1
                parts, short = [], 0
                for p in projects:
                    cp = cand[cand.stratum == p]
                    take = min(quota[p], len(cp))
                    short += quota[p] - take
                    parts.append(cp.iloc[rng.choice(len(cp), size=take, replace=False)])
                    log.append(f"HOT {cat} project {p}: quota {quota[p]}, available>=quota {len(cp) >= quota[p]}")
                sel = pd.concat(parts)
                if short:
                    rest = cand.drop(sel.index)
                    sel = pd.concat([sel, rest.iloc[rng.choice(len(rest), size=short, replace=False)]])
                    log.append(f"HOT {cat}: shortfall {short} filled from other projects")
            for _, r in sel.iterrows():
                picks.append((region, cat, r))
    assert len(picks) == 120
    order = rng.permutation(len(picks))
    limits = {r: json.loads((ROOT / "outputs" / "m3" / r / "inference_log.json").read_text())["stretch_limits_uint16"]
              for r in REGION_CODES.values()}
    key, cards = [], []
    for i, j in enumerate(order, 1):
        region, cat, r = picks[j]
        preds = gpd.read_file(ROOT / "outputs" / "m3" / region / "predictions" / f"{r['chip']}.geojson")
        geom = preds.set_index("pred_id").loc[r["pred_id"], "geometry"]
        png = crop_png(region, r, geom, limits[region])
        cid = f"C{i:03d}"
        (OUT / "crops" / f"{cid}.png").write_bytes(png)
        key.append({"crop_id": cid, "region": region, "project": r["stratum"], "geometric_category": cat,
                    "fine_category": r["category"], "chip": r["chip"], "pred_id": r["pred_id"]})
        b64 = base64.b64encode(png).decode()
        cards.append(f"""<div class="card"><div class="id">{cid}</div><img src="data:image/png;base64,{b64}">
<select data-id="{cid}"><option value="">— choose —</option><option value="accept">accept</option>
<option value="edit">edit</option><option value="delete">delete</option><option value="cant_tell">can't tell</option>
</select><input data-c="{cid}" placeholder="comment (optional)"></div>""")
    pd.DataFrame(key).to_csv(OUT / "audit_key.csv", index=False)
    counts = pd.DataFrame(key).groupby(["geometric_category", "region"]).size().unstack(fill_value=0)
    (OUT / "audit_composition.txt").write_text(counts.to_string() + "\n")
    (OUT / "audit_allocation_log.txt").write_text("\n".join(log) + "\n")
    if not (OUT / "raters.txt").exists():
        (OUT / "raters.txt").write_text("R1: Halidh\nR2: <name of second rater, filled in before they start>\n"
                                        "Neither rater has seen audit_key.csv, reference outlines or category output.\n")
    if not (OUT / "label_hashes.txt").exists():
        (OUT / "label_hashes.txt").write_text("# SHA-256 of each returned label file, recorded BEFORE the key is "
                                              "joined (Amendment 01 §7a)\n")
    for rater in ("R1", "R2"):
        (OUT / f"audit_sheet_{rater}.html").write_text(sheet_html(rater, cards))
    print(counts)
    print("written", OUT / "audit_sheet_R1.html", OUT / "audit_sheet_R2.html")


if __name__ == "__main__":
    main()
