"""P3: human-check pages for the 356 sowing-window claims (one HTML per checker + 50-claim double check).

    python -m p3.make_checklist

Reads verified_sowing_claims.csv and the plan PDFs; writes DOCS/checklists/*.html. Each page is
self-contained (PDF page images embedded), stores ticks in the browser, and exports a CSV.
"""
import base64
import csv
import html
import json
import random
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
PDFS = ROOT / "DOCS/data/Main EL/data/plans"
OUT = ROOT / "DOCS/checklists"
SHARES = {"P3_Karnataka": ("Karnataka",), "P1_Rajasthan_Telangana": ("Rajasthan", "Telangana"),
          "P4_Maharashtra": ("Maharashtra",)}
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sowing Window Check</title>
<style>
:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1b;--mute:#666;--line:#ddd;--ok:#1a7f37;--bad:#c62828;--unc:#b26a00;--acc:#2456a6}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#161616;--card:#202020;--ink:#eee;--mute:#aaa;--line:#3a3a3a;--ok:#4caf50;--bad:#ef5350;--unc:#ffb74d;--acc:#7aa7ff}}
:root[data-theme="dark"]{--bg:#161616;--card:#202020;--ink:#eee;--mute:#aaa;--line:#3a3a3a;--ok:#4caf50;--bad:#ef5350;--unc:#ffb74d;--acc:#7aa7ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
header h1{font-size:17px;margin:0 12px 0 0}header input{padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink)}
button{cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:6px;padding:6px 10px;font:inherit}
.prog{color:var(--mute)}main{max-width:1100px;margin:0 auto;padding:16px}
.help{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin-bottom:16px}
.help li{margin:3px 0}.plan{background:var(--card);border:1px solid var(--line);border-radius:8px;margin-bottom:20px;overflow:hidden}
.plan h2{font-size:16px;margin:0;padding:10px 16px;border-bottom:1px solid var(--line)}
.plan img{width:100%;display:block;cursor:zoom-in;border-bottom:1px solid var(--line)}
.row{display:grid;grid-template-columns:1fr auto;gap:8px 16px;padding:10px 16px;border-bottom:1px solid var(--line)}
.row:last-child{border-bottom:0}.crop{font-weight:600}.txt{color:var(--mute)}.dates{font-variant-numeric:tabular-nums}
.flag{color:var(--unc);font-size:13px}.btns{display:flex;gap:6px;align-items:start;flex-wrap:wrap}
.btns button.on[data-v=ok]{background:var(--ok);color:#fff;border-color:var(--ok)}
.btns button.on[data-v=wrong]{background:var(--bad);color:#fff;border-color:var(--bad)}
.btns button.on[data-v=unclear]{background:var(--unc);color:#fff;border-color:var(--unc)}
.row textarea{grid-column:1/-1;width:100%;min-height:34px;padding:6px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);font:inherit;display:none}
.row.need textarea{display:block}
@media (max-width:600px){.row{grid-template-columns:1fr}}
</style></head><body>
<header><h1>__TITLE__</h1><label>Checker <input id="who" placeholder="your name" size="12"></label>
<span class="prog" id="prog"></span><button id="dl">Download CSV</button></header>
<main><div class="help"><b>For each row, look at the PDF page above it and answer: is this right?</b><ul>
<li>The <b>crop</b> is the column header of the <b>Kharif-Rainfed</b> row.</li>
<li>The <b>text in quotes</b> is exactly what that cell says.</li>
<li>The <b>dates</b> follow our rules: week 1 = 1–7, 2 = 8–14, 3 = 15–21, 4/last = 22–month end; 1st fortnight = 1–15, 2nd = 16–end; mid = 15–21; exact days as written; month alone = whole month.</li>
<li><b>OK</b> = all three right. <b>Wrong</b> = write what is right. <b>Unclear</b> = say why. Don't guess.</li>
<li>Ticks are saved in this browser. When done, click <b>Download CSV</b> and send the file to P3. Click a page image to enlarge it.</li>
</ul></div>__BODY__</main>
<script>
const KEY="sowcheck___KEY__",N=__N__;let st={};try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};
const who=document.getElementById("who");who.value=st._who||"";who.oninput=()=>{st._who=who.value;save()};
function paint(){let d=0;document.querySelectorAll(".row").forEach(r=>{const s=st[r.dataset.id]||{};
r.querySelectorAll("button").forEach(b=>b.classList.toggle("on",b.dataset.v===s.v));
r.classList.toggle("need",s.v==="wrong"||s.v==="unclear");if(s.v)d++;});
document.getElementById("prog").textContent=d+" / "+N+" checked";}
document.querySelectorAll(".row").forEach(r=>{const id=r.dataset.id,t=r.querySelector("textarea");
t.value=(st[id]||{}).note||"";t.oninput=()=>{st[id]=Object.assign(st[id]||{},{note:t.value});save()};
r.querySelectorAll("button").forEach(b=>b.onclick=()=>{st[id]=Object.assign(st[id]||{},{v:b.dataset.v});save();paint()});});
document.querySelectorAll(".plan img").forEach(i=>i.onclick=()=>{const w=window.open();if(w)w.document.write('<img src="'+i.src+'" style="max-width:none">')});
document.getElementById("dl").onclick=()=>{const q=s=>'"'+String(s??"").replace(/"/g,'""')+'"';
let out="claim_id,checker,status,note\\n";document.querySelectorAll(".row").forEach(r=>{const s=st[r.dataset.id]||{};
out+=[r.dataset.id,st._who||"",s.v||"",s.note||""].map(q).join(",")+"\\n"});
const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([out],{type:"text/csv"}));
a.download="check___KEY___"+(st._who||"anon").replace(/\\W+/g,"_")+".csv";a.click();};
paint();
</script></body></html>"""


def nice(mmdd):
    m, d = mmdd.split("-")
    return f"{int(d)} {MON[int(m) - 1]}"


def page_img(plan_id, page, cache):
    key = (plan_id, page)
    if key not in cache:
        pg = pymupdf.open(PDFS / f"{plan_id}.pdf")[page - 1]
        jpg = pg.get_pixmap(dpi=110).tobytes("jpeg", jpg_quality=65)
        cache[key] = "data:image/jpeg;base64," + base64.b64encode(jpg).decode()
    return cache[key]


def build(name, title, rows, cache):
    body, groups = [], {}
    for r in rows:
        groups.setdefault((r["plan_id"], int(r["page"])), []).append(r)
    for (plan_id, page), rs in groups.items():
        body.append(f'<section class="plan"><h2>{html.escape(plan_id.replace("/", " / "))} — PDF page {page}</h2>'
                    f'<img loading="lazy" alt="PDF page {page}" src="{page_img(plan_id, page, cache)}">')
        for r in rs:
            flag = f'<div class="flag">Flag: {html.escape(r["flag"])}. {html.escape(r["notes"])}</div>' if r["flag"] else ""
            nxt = " (next year)" if r["end_year_offset"] == "1" else ""
            body.append(
                f'<div class="row" data-id="{html.escape(r["claim_id"])}"><div>'
                f'<span class="crop">{html.escape(r["crop_plan"])}</span> '
                f'<span class="txt">“{html.escape(r["window_text"])}”</span><br>'
                f'<span class="dates">→ {nice(r["start_mmdd"])} to {nice(r["end_mmdd"])}{nxt}</span>{flag}</div>'
                '<div class="btns"><button data-v="ok">OK</button><button data-v="wrong">Wrong</button>'
                '<button data-v="unclear">Unclear</button></div>'
                '<textarea placeholder="What is wrong / unclear?"></textarea></div>')
        body.append("</section>")
    page = (PAGE.replace("__TITLE__", html.escape(title)).replace("__BODY__", "\n".join(body))
            .replace("__KEY__", name).replace("__N__", json.dumps(len(rows))))
    out = OUT / f"check_{name}.html"
    out.write_text(page, encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(rows)} claims, {len(groups)} pages, {out.stat().st_size / 1e6:.1f} MB")


def main():
    rows = list(csv.DictReader((ROOT / "verified_sowing_claims.csv").open(encoding="utf-8")))
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    for name, states in SHARES.items():
        build(name, f"Sowing window check — {name.replace('_', ' ')}",
              [r for r in rows if r["state"] in states], cache)
    sample = sorted(random.Random(2026).sample(rows, 50), key=lambda r: r["claim_id"])
    with (OUT / "double_check_50_ids.csv").open("w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([["claim_id"]] + [[r["claim_id"]] for r in sample])
    build("double_check_50", "Double check — 50 random claims (two people, separately)", sample, cache)


if __name__ == "__main__":
    main()
