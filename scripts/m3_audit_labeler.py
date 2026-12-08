"""Build a one-crop-at-a-time labelling page for the single-rater audit (Amendment 01 §7a, fallback declared
2026-12-08 10:04 UTC).

It uses ONLY the already-generated crop images outputs/m3/audit/crops/C001.png ... C120.png, in that order (the
seed-42 display order). It never reads audit_key.csv, so the page cannot leak the geometric category.

Output: outputs/m3/audit/LABEL_HERE.html. Open it by double-clicking. Press 1 / 2 / 3 / 4 (or click) for
accept / edit / delete / can't tell; it moves to the next crop and saves progress in the browser automatically.
When all 120 are done it offers one button that saves labels_R1.csv.
"""

import base64
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIT = ROOT / "outputs" / "m3" / "audit"


def main():
    crops = [AUDIT / "crops" / f"C{i:03d}.png" for i in range(1, 121)]
    missing = [c.name for c in crops if not c.exists()]
    if missing:
        raise SystemExit(f"missing crops: {missing}")
    items = ",".join(f'["{c.stem}","data:image/png;base64,{base64.b64encode(c.read_bytes()).decode()}"]'
                     for c in crops)
    html = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>Building audit (R1)</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#f4f4f4;color:#222}
.wrap{max-width:760px;margin:0 auto;padding:16px}
h1{font-size:20px;margin:6px 0}
.help{font-size:14px;line-height:1.45;background:#fff;border:1px solid #ddd;border-radius:8px;padding:10px 14px}
.stage{background:#fff;border:1px solid #ddd;border-radius:8px;padding:12px;margin-top:12px;text-align:center}
.stage img{max-width:100%;max-height:480px;image-rendering:auto}
.btns{display:flex;gap:8px;margin-top:12px}
.btns button{flex:1;font-size:17px;padding:14px 6px;border-radius:8px;border:2px solid #888;background:#fff;cursor:pointer}
.btns button.on{border-color:#0a6;background:#e6f7ef;font-weight:600}
.nav{display:flex;justify-content:space-between;align-items:center;margin-top:10px;font-size:14px}
.nav button{font-size:14px;padding:6px 12px}
.bar{height:8px;background:#ddd;border-radius:4px;overflow:hidden;margin-top:8px}.bar div{height:100%;background:#0a6}
#done{display:none;background:#fff;border:2px solid #0a6;border-radius:8px;padding:14px;margin-top:12px;font-size:15px}
#done button{font-size:18px;padding:12px 18px;margin-top:8px}
</style></head><body><div class="wrap">
<h1>Building audit: 120 crops</h1>
<div class="help">The <b style="color:#0aa">cyan outline</b> is what the model thinks is a building.
Decide what a mapper should do with <b>that outline</b>, using the picture only:<br>
<b>1 Accept</b>: it outlines one real building well enough to keep.<br>
<b>2 Edit</b>: it is on real building(s) but the shape is wrong (covers several buildings, or only part of one).<br>
<b>3 Delete</b>: there is no building under it.<br>
<b>4 Can't tell</b>: the picture is too blurry, cloudy, shadowed or blocked to decide. Do <i>not</i> use this just
because you are unsure between Accept and Edit.<br>
Black areas are just the edge of the image. Your answers save automatically; you can close the page and come back.
Don't look at maps or OSM while labelling.</div>
<div class="stage"><div id="cid" style="font-weight:600"></div><img id="img" alt="crop">
<div class="btns"><button data-a="accept">1 Accept</button><button data-a="edit">2 Edit</button>
<button data-a="delete">3 Delete</button><button data-a="cant_tell">4 Can't tell</button></div>
<div class="nav"><button id="prev">&larr; Back</button><span id="prog"></span>
<button id="next">Skip &rarr;</button></div><div class="bar"><div id="fill"></div></div></div>
<div id="done"><b>All 120 crops are labelled. Thank you!</b><br>
Click the button below. It saves a file called <b>labels_R1.csv</b> (usually into your Downloads folder).
Then tell Claude "audit done".<br><button id="save">Save labels_R1.csv</button></div>
</div><script>
const ITEMS=[""" + items + """];
const KEY='m3audit_R1_single';const ans=JSON.parse(localStorage.getItem(KEY)||'{}');
let i=ITEMS.findIndex(x=>!ans[x[0]]);if(i<0)i=0;
const btns=[...document.querySelectorAll('.btns button')];
function n(){return ITEMS.filter(x=>ans[x[0]]).length}
function show(){const [id,src]=ITEMS[i];document.getElementById('img').src=src;
document.getElementById('cid').textContent=id+'  ('+(i+1)+' of '+ITEMS.length+')';
btns.forEach(b=>b.classList.toggle('on',ans[id]===b.dataset.a));
document.getElementById('prog').textContent=n()+' / '+ITEMS.length+' labelled';
document.getElementById('fill').style.width=(100*n()/ITEMS.length)+'%';
document.getElementById('done').style.display=n()===ITEMS.length?'block':'none';}
function pick(a){ans[ITEMS[i][0]]=a;localStorage.setItem(KEY,JSON.stringify(ans));
const nx=ITEMS.findIndex((x,k)=>k>i&&!ans[x[0]]);const any=ITEMS.findIndex(x=>!ans[x[0]]);
i=nx>=0?nx:(any>=0?any:i);show();}
btns.forEach(b=>b.onclick=()=>pick(b.dataset.a));
document.getElementById('prev').onclick=()=>{i=Math.max(0,i-1);show()};
document.getElementById('next').onclick=()=>{i=Math.min(ITEMS.length-1,i+1);show()};
document.addEventListener('keydown',e=>{const m={'1':'accept','2':'edit','3':'delete','4':'cant_tell'}[e.key];
if(m)pick(m);if(e.key==='ArrowLeft'){i=Math.max(0,i-1);show()}if(e.key==='ArrowRight'){i=Math.min(ITEMS.length-1,i+1);show()}});
document.getElementById('save').onclick=()=>{const rows=['crop_id,rater,action'].concat(ITEMS.map(x=>x[0]+',R1,'+ans[x[0]]));
const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([rows.join('\\n')+'\\n'],{type:'text/csv'}));
a.download='labels_R1.csv';a.click();};
show();
</script></body></html>"""
    (AUDIT / "LABEL_HERE.html").write_text(html)
    print("written", AUDIT / "LABEL_HERE.html")


if __name__ == "__main__":
    main()
