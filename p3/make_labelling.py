"""P3: labelling sheets for the 200 real eval claims (labelling guide v0.3).

    python -m p3.make_labelling

Question (team methodology, P5 section): "Is this plan statement still valid given the data and
the plan text?" -> supported / contradicted / not_enough_evidence. Each item shows the claim, an
evidence printout (rainfall / onset / crop-area numbers, the same measures the systems' tools
return) and the plan page. No system output, no rule threshold.

Evidence sources (same definitions as the systems' tools, checked against their values):
  onset          P1's onset A rule (first day from 1 June with >= 20 mm over 3 days) on the daily series below
  rainfall       IMD daily rainfall (data_94_districts/daily_rainfall.csv, P4's copy of P2's series):
                 SW = Jun-Sep, NE = Oct-Dec, winter = Jan-Feb, summer = Mar-May; rainy day >= 2.5 mm
  crop area      data_94_districts/crop_records.csv (ha); crop names = the claim's rule_crops;
                 Kharif = Kharif + Whole Year rows, Total = all seasons (as the tools read it)
Checked against the tool values in verdicts_agents.jsonl: rainfall 65/65, onset per-year 67/67, crop
means 114/114 exact; onset medians 58/65 exact, the rest within 1 day except Chikkaballapur (old median).

Writes DOCS/labelling/label_pilot.html (40 = 8 per type, both labellers), label_main_L2.html and
label_main_P1.html (72 own + 16 overlap each), and data/processed/eval/labelling_key_P3_only.csv.
Seed fixed (SEED); re-running gives the same sample.
"""
import base64
import csv
import datetime as dt
import html
import json
import random
import statistics as st
from collections import defaultdict
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "data/processed/eval"
PDFS = ROOT / "DOCS/data/Main EL/data/plans"
DATA = ROOT / "DOCS/from_P4_2026-12-03/for_P5/data_94_districts"
OUT = ROOT / "DOCS/labelling"
SEED = 20261204
TYPES = ["monsoon_onset", "sowing_window", "rainfall_normal", "crop_area", "contingency_crop_change"]
CROP_ALIAS = {"Korra": "Small Millets"}  # as the tools read it (Korra = foxtail millet)
SEASON_MONTHS = {"sw_monsoon": (6, 7, 8, 9), "ne_monsoon": (10, 11, 12), "winter": (1, 2),
                 "summer": (3, 4, 5), "annual": tuple(range(1, 13))}
SEASON_NAME = {"sw_monsoon": "SW monsoon (Jun-Sep)", "ne_monsoon": "NE monsoon (Oct-Dec)",
               "winter": "Winter (Jan-Feb)", "summer": "Summer (Mar-May)", "annual": "Annual"}
OLD, RECENT = (1981, 2010), (2011, 2025)
_doc = {}


def pdf(plan_id):
    if plan_id not in _doc:
        _doc[plan_id] = pymupdf.open(PDFS / f"{plan_id}.pdf")
    return _doc[plan_id]


# ---------------- evidence ----------------
class Evidence:
    def __init__(self, codes):
        self.rain = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))  # code -> year -> month -> [mm]
        with (DATA / "daily_rainfall.csv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["census_code_2011"] in codes:
                    d = r["log_date"]
                    self.rain[r["census_code_2011"]][int(d[:4])][int(d[5:7])].append(float(r["rainfall_mm"]))
        self.crop = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))  # key -> (crop, season) -> year -> ha
        with (DATA / "crop_records.csv").open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["district_name"][1:] in codes and r["area"]:
                    y = int(r["crop_year"][:4])
                    self.crop[r["district_name"]][(r["crop_name"], r["season"])][y] += float(r["area"])
        # 'Total' = the data's own Total row for that year if it has one, else the sum of the seasons
        for d in self.crop.values():
            tot = defaultdict(lambda: defaultdict(float))
            for (crop, season), ys in list(d.items()):
                if season != "Total":
                    for y, a in ys.items():
                        tot[crop][y] += a
            for crop, ys in tot.items():
                d[(crop, "Total")] = defaultdict(float, {**ys, **d.get((crop, "Total"), {})})
            # 'Kharif' as the tools read it: Kharif + Whole Year (+ Autumn) rows
            kh = defaultdict(lambda: defaultdict(float))
            for (crop, season), ys in list(d.items()):
                if season in ("Kharif", "Whole Year", "Autumn"):
                    for y, a in ys.items():
                        kh[crop][y] += a
            for crop, ys in kh.items():
                d[(crop, "Kharif")] = ys
        # onset from the same daily series (P1's onset A rule): first day from 1 June (to 30 Sep)
        # with >= 20 mm over that day and the next two
        self.onset = {}
        for code, years in self.rain.items():
            out = {}
            for y, months in years.items():
                days = [mm for m in range(6, 11) for mm in months.get(m, [])]  # Jun 1 .. Oct 31
                for i in range(122):  # start days 1 Jun .. 30 Sep
                    if sum(days[i:i + 3]) >= 20:
                        out[y] = dt.date(y, 6, 1) + dt.timedelta(days=i)
                        break
            self.onset[code] = out

    # ---- pieces ----
    def onset_table(self, plan_id, code):
        name = plan_id.split("/")[1]
        ys = self.onset.get(code)
        if not ys:
            return "<p><b>No onset data for this district.</b></p>"
        doy = {y: d.timetuple().tm_yday for y, d in ys.items()}
        def med(a, b):
            v = [doy[y] for y in range(a, b + 1) if y in doy]
            if not v:
                return "–"
            m = st.median(v)
            return (dt.date(2023, 1, 1) + dt.timedelta(days=round(m) - 1)).strftime("%d %b")
        cells = "".join(f"<span>{y}<br><b>{ys[y].strftime('%d %b')}</b></span>" if y in ys else f"<span>{y}<br>–</span>"
                        for y in range(1981, 2026))
        return (f"<p>Observed monsoon onset in {html.escape(name.replace('_', ' '))} each year "
                "(first day from 1 June with at least 20 mm of rain over 3 days; IMD gridded rainfall). "
                "The search runs from 1 June to 30 September, so onset is never before 1 June; \"–\" means no such 3-day spell by 30 September (that year is left out of the medians).</p>"
                f"<p>Median 1981–2010: <b>{med(*OLD)}</b> · Median 2011–2025: <b>{med(*RECENT)}</b></p>"
                f'<div class="grid">{cells}</div>')

    def rain_table(self, code, season, metric):
        months = SEASON_MONTHS.get(season)
        if not months or code not in self.rain:
            return "<p><b>No rainfall series for this season/district.</b></p>"
        rain = self.rain[code]
        def val(y):
            v = [mm for m in months for mm in rain[y][m]]
            return sum(v) if metric == "rainfall_mm" else sum(1 for x in v if x >= 2.5)
        per = {y: val(y) for y in range(1981, 2026) if y in rain}
        def mean(a, b):
            return st.mean(per[y] for y in range(a, b + 1) if y in per)
        unit = "mm" if metric == "rainfall_mm" else "rainy days (≥ 2.5 mm)"
        cells = "".join(f"<span>{y}<br><b>{per[y]:.0f}</b></span>" for y in sorted(per))
        return (f"<p>{SEASON_NAME[season]} {unit}, each year (IMD gridded daily rainfall, district average).</p>"
                f"<p>Mean 1981–2010: <b>{mean(*OLD):.1f}</b> · Mean 2011–2025: <b>{mean(*RECENT):.1f}</b></p>"
                f'<div class="grid">{cells}</div>')

    def crop_rows(self, code, crops, seasons):
        """One row per crop: mean area around the plan (2010-12) and recently (2020-22) for each season
        group ('Kharif' = Kharif + Whole Year, 'Total' = all seasons), plus the years it is recorded."""
        key = f"C{code}"
        def series(crop, season):
            ys = self.crop[key].get((crop, season)) or self.crop[key].get((CROP_ALIAS.get(crop, crop), season), {})
            return {y: a for y, a in ys.items() if a > 0}
        head = "".join(f"<th>{'Kharif' if s == 'Kharif' else 'All seasons'} 2010–12</th>"
                       f"<th>{'Kharif' if s == 'Kharif' else 'All seasons'} 2020–22</th>" for s in seasons)
        rows = []
        for crop in crops:
            label = f"{crop} (data: {CROP_ALIAS[crop]})" if crop in CROP_ALIAS else crop
            tot = series(crop, "Total")
            if not tot:
                rows.append(f"<tr><th>{html.escape(label)}</th><td colspan='{2 * len(seasons) + 1}'>not recorded "
                            "in this district in any season, 1997–2022</td></tr>")
                continue
            cells = ""
            for s in seasons:
                ys = series(crop, s)
                for a, b in ((2010, 2012), (2020, 2022)):
                    cells += f"<td>{st.mean([ys.get(y, 0.0) for y in range(a, b + 1)]):,.0f}</td>"
            last = max(tot)
            by_year = ", ".join(f"{y}: {tot[y]:,.0f}" for y in sorted(tot))
            rows.append(f"<tr><th>{html.escape(label)}</th>{cells}<td>{len(tot)} yrs, last {last}–{(last + 1) % 100:02d}"
                        f"<details><summary>by year (all seasons)</summary><small>{by_year}</small></details></td></tr>")
        return (f"<table><tr><th>Crop (data name)</th>{head}<th>Years recorded</th></tr>" + "".join(rows) +
                "</table><p><small>Mean area in ha; a year with no record counts as 0.</small></p>")

    def top_crops(self, code, season):
        key = f"C{code}"
        area = {c: st.mean([ys.get(y, 0.0) for y in (2020, 2021, 2022)])
                for (c, s), ys in self.crop[key].items() if s == season}
        top = sorted(((a, c) for c, a in area.items() if a > 0), reverse=True)[:10]
        return ("<p>Largest crops 2020–22 (" + season + ", ha): " +
                ", ".join(f"{i}. {html.escape(c)} {a:,.0f}" for i, (a, c) in enumerate(top, 1)) + "</p>")

    def printout(self, c):
        t, code = c["claim_type"], str(c["census_code_2011"])
        if t in ("monsoon_onset", "sowing_window"):
            return self.onset_table(c["plan_id"], code)
        if t == "rainfall_normal":
            return self.rain_table(code, c["season"], c["metric"])
        crops = c.get("rule_crops") or []
        if t == "crop_area":
            return ("<p>Crop area from district crop statistics (all seasons added; ha). The plan uses '000 ha "
                    "(1 '000 ha = 1,000 ha).</p>" + self.crop_rows(code, crops, ("Total",)) + self.top_crops(code, "Total"))
        if t == "contingency_crop_change":
            return ("<p>Area of the recommended crops in this district (district crop statistics, ha). "
                    "'Kharif' includes whole-year crops; 'All seasons' adds rabi and summer.</p>"
                    + (self.crop_rows(code, crops, ("Kharif", "Total")) if crops else
                       "<p><b>No recommended crop could be matched to the crop statistics.</b></p>")
                    + self.top_crops(code, "Kharif"))
        return ""


# ---------------- HTML ----------------
CSS = """:root{--bg:#f7f7f5;--card:#fff;--ink:#1d1d1b;--mute:#666;--line:#ddd;--acc:#2456a6;--S:#1a7f37;--C:#c62828;--N:#b26a00}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#161616;--card:#202020;--ink:#eee;--mute:#aaa;--line:#3a3a3a;--acc:#7aa7ff;--S:#4caf50;--C:#ef5350;--N:#ffb74d}}
:root[data-theme="dark"]{--bg:#161616;--card:#202020;--ink:#eee;--mute:#aaa;--line:#3a3a3a;--acc:#7aa7ff;--S:#4caf50;--C:#ef5350;--N:#ffb74d}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;flex-wrap:wrap;gap:10px;align-items:center}
header h1{font-size:17px;margin:0 12px 0 0}input,select,textarea{padding:6px 8px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--ink);font:inherit}
button{cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:6px;padding:6px 12px;font:inherit}
.prog{color:var(--mute)}main{max-width:1100px;margin:0 auto;padding:16px}
.help,.item{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin-bottom:18px}
.help li{margin:3px 0}.item h2{font-size:14px;margin:0 0 6px;color:var(--mute);font-weight:500}
.stmt{font-size:17px;font-weight:600;margin:4px 0 10px}.ev{border-left:3px solid var(--acc);padding:2px 12px;margin:8px 0}
.ev p{margin:4px 0}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(64px,1fr));gap:4px;font-variant-numeric:tabular-nums}
.grid span{display:block;border:1px solid var(--line);border-radius:4px;padding:2px 4px;font-size:12px;text-align:center}
table{border-collapse:collapse;width:100%;font-size:13px;margin:6px 0}th,td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
.item img{width:100%;display:block;border:1px solid var(--line);cursor:zoom-in}
details{margin:6px 0}summary{cursor:pointer;color:var(--acc)}.ctl{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:10px}
.ctl textarea{flex:1 1 100%;min-height:34px}
.lb.on[data-v=supported]{background:var(--S);color:#fff;border-color:var(--S)}.lb.on[data-v=contradicted]{background:var(--C);color:#fff;border-color:var(--C)}
.lb.on[data-v=not_enough_evidence]{background:var(--N);color:#fff;border-color:var(--N)}
@media (max-width:600px){header{position:static}}"""

HELP = """<div class="help"><b>Is this plan statement still valid, given the data and the plan text?</b>
Use only what is on this page: the claim, the data printout under it and the plan page. Do not use AI tools,
code, or any system output or label. If you do use AI help, tick the box at the top.
<ul><li><b>Supported</b>: the data broadly agrees with the statement, in the past and today.</li>
<li><b>Contradicted</b>: the data clearly disagrees with the statement (now, or already when the plan was written). Write what the data shows.</li>
<li><b>Not enough evidence</b>: the printout does not let you decide: no data, the crop is not in the statistics, the data is mixed, or you are unsure. Write why.</li></ul>
Use your own judgement: there is no fixed cut-off. Compare like with like (same season, same units: the plan
uses '000 ha, the data ha). If the statement does not match its plan page, tick <b>Claim ≠ PDF</b> and say how;
still label it against the data.
Ticks are saved in this browser. When done, click <b>Download CSV</b> and send it to P3.</div>"""

JS = """const KEY="label3___NAME__",N=__N__;let st={};try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};
const who=document.getElementById("who"),ai=document.getElementById("ai");who.value=st._who||"";ai.checked=!!st._ai;
who.oninput=()=>{st._who=who.value;save()};ai.onchange=()=>{st._ai=ai.checked;save()};let last=Date.now();
function prog(){const n=Object.keys(st).filter(k=>!k.startsWith("_")&&st[k].label).length;document.getElementById("prog").textContent=n+" / "+N+" labelled"}
document.querySelectorAll(".item").forEach(it=>{const id=it.dataset.id;const s=st[id]||(st[id]={});
 const nt=it.querySelector("textarea"),cf=it.querySelector("select"),tm=it.querySelector("input.t"),pm=it.querySelector("input.pm");
 const paint=()=>it.querySelectorAll(".lb").forEach(b=>b.classList.toggle("on",b.dataset.v===s.label));
 nt.value=s.notes||"";cf.value=s.conf||"";tm.value=s.time||"";pm.checked=!!s.pdf;paint();
 it.querySelectorAll(".lb").forEach(b=>b.onclick=()=>{s.label=b.dataset.v;if(!s.time){s.time=Math.min(1800,Math.round((Date.now()-last)/1000));tm.value=s.time}last=Date.now();paint();save();prog()});
 nt.oninput=()=>{s.notes=nt.value;save()};cf.onchange=()=>{s.conf=cf.value;save()};tm.oninput=()=>{s.time=tm.value;save()};pm.onchange=()=>{s.pdf=pm.checked;save()};});
document.querySelectorAll(".item img").forEach(i=>i.onclick=()=>{const w=window.open();if(w)w.document.write('<img src="'+i.src+'" style="width:100%">')});
const q=v=>'"'+String(v??"").replace(/"/g,'""')+'"';
document.getElementById("dl").onclick=()=>{const miss=[...document.querySelectorAll(".item")].filter(it=>{const s=st[it.dataset.id]||{};return s.label&&s.label!=="supported"&&!(s.notes||"").trim()});
 if(miss.length&&!confirm(miss.length+" contradicted / not-enough-evidence labels have no note. Download anyway?"))return;
 let o="item_id,label,pdf_mismatch,labeller,labeller_type,notes,confidence,time_seconds\\n";
 document.querySelectorAll(".item").forEach(it=>{const s=st[it.dataset.id]||{};o+=[it.dataset.id,s.label,s.pdf?"yes":"",who.value,ai.checked?"ai_assisted":"human",s.notes,s.conf,s.time].map(q).join(",")+"\\n"});
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([o],{type:"text/csv"}));a.download="labels___NAME___"+(who.value||"noname").replace(/\\W+/g,"_")+".csv";a.click()};prog();"""

LABELS = [("supported", "Supported"), ("contradicted", "Contradicted"), ("not_enough_evidence", "Not enough evidence")]


def img(plan_id, page, cache):
    k = (plan_id, page)
    if k not in cache:
        jpg = pdf(plan_id)[page - 1].get_pixmap(dpi=95).tobytes("jpeg", jpg_quality=55)
        cache[k] = "data:image/jpeg;base64," + base64.b64encode(jpg).decode()
    return cache[k]


def build(name, title, items, ev, cache):
    body = []
    for item_id, c in items:
        body.append(
            f'<section class="item" data-id="{item_id}"><h2>{item_id} · {html.escape(c["plan_id"].replace("/", " / ").replace("_", " "))}'
            f' · plan page {c["page"]}</h2><div class="stmt">{html.escape(c["statement"])}</div>'
            f'<div class="ev">{ev.printout(c)}</div>'
            f'<details><summary>Plan page {c["page"]} (PDF)</summary>'
            f'<img loading="lazy" alt="plan page {c["page"]}" src="{img(c["plan_id"], c["page"], cache)}"></details>'
            '<div class="ctl">' + "".join(f'<button class="lb" data-v="{v}">{t}</button>' for v, t in LABELS) +
            '<label><input type="checkbox" class="pm"> Claim ≠ PDF</label>'
            '<select><option value="">confidence</option><option>high</option><option>medium</option><option>low</option></select>'
            '<label>seconds <input class="t" size="4"></label>'
            '<textarea placeholder="Contradicted: what the data shows. Not enough evidence: why. Claim ≠ PDF: how."></textarea></div></section>')
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>Claim Labelling</title><style>{CSS}</style></head><body><header><h1>{html.escape(title)}</h1>'
           '<label>Labeller <input id="who" placeholder="your name" size="10"></label>'
           '<label><input type="checkbox" id="ai"> I used AI help</label><span class="prog" id="prog"></span>'
           f'<button id="dl">Download CSV</button></header><main>{HELP}{"".join(body)}</main>'
           f'<script>{JS.replace("__NAME__", name).replace("__N__", str(len(items)))}</script></body></html>')
    out = OUT / f"label_{name}.html"
    out.write_text(doc, encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(items)} items, {out.stat().st_size / 1e6:.1f} MB")


def main():
    rng = random.Random(SEED)
    key = {r["eval_id"]: r for r in csv.DictReader((EVAL / "eval_set_draft.csv").open(encoding="utf-8"))}
    claims = [json.loads(l) for l in (EVAL / "eval_claims_draft.jsonl").open(encoding="utf-8")]
    real = [c for c in claims if key[c["eval_id"]]["source"] == "real"]
    assert len(real) == 200 and all(key[c["eval_id"]]["claim_id"] == c["claim_id"] for c in claims)
    by_type = defaultdict(list)
    for c in sorted(real, key=lambda c: c["eval_id"]):
        by_type[c["claim_type"]].append(c)
    pilot, overlap, rest = [], [], []
    for i, t in enumerate(TYPES):
        cs = by_type[t][:]
        rng.shuffle(cs)
        k = 4 if i == 0 else 3  # 16 overlap = 4 + 3 + 3 + 3 + 3
        pilot += cs[:8]
        overlap += cs[8:8 + k]
        rest += cs[8 + k:]
    own = {"L2": rest[0::2], "P1": rest[1::2]}
    assert len(pilot) == 40 and len(overlap) == 16 and len(own["L2"]) == len(own["P1"]) == 72

    rows, sheets = [], {}
    rng.shuffle(pilot)
    sheets["pilot"] = [(f"P{n:02d}", c) for n, c in enumerate(pilot, 1)]
    rows += [{"item_id": i, "sheet": "pilot", "labellers": "L2;P1", "kind": "pilot", "eval_id": c["eval_id"],
              "claim_id": c["claim_id"], "claim_type": c["claim_type"]} for i, c in sheets["pilot"]]
    for who in ("L2", "P1"):
        items = [("overlap", c) for c in overlap] + [("own", c) for c in own[who]]
        rng.shuffle(items)
        sheets[f"main_{who}"] = [(f"M{who[1]}{n:02d}", c) for n, (_, c) in enumerate(items, 1)]
        rows += [{"item_id": f"M{who[1]}{n:02d}", "sheet": f"main_{who}",
                  "labellers": "L2;P1" if kind == "overlap" else who, "kind": kind, "eval_id": c["eval_id"],
                  "claim_id": c["claim_id"], "claim_type": c["claim_type"]} for n, (kind, c) in enumerate(items, 1)]
    once = [r["eval_id"] for r in rows if r["kind"] in ("pilot", "own")] + sorted({r["eval_id"] for r in rows if r["kind"] == "overlap"})
    assert len(once) == len(set(once)) == 200

    with (EVAL / "labelling_key_P3_only.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    ev = Evidence({str(c["census_code_2011"]) for c in real})
    OUT.mkdir(parents=True, exist_ok=True)
    cache = {}
    build("pilot", "Labelling pilot — 40 claims (two labellers, separately)", sheets["pilot"], ev, cache)
    build("main_L2", "Labelling — second labeller (88 claims)", sheets["main_L2"], ev, cache)
    build("main_P1", "Labelling — P1 (88 claims)", sheets["main_P1"], ev, cache)


if __name__ == "__main__":
    main()
