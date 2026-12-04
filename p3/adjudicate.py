"""P3: settle labelling disagreements and write the final labels for the 200 real claims (guide v0.3.1, s.7).

1. Disagreement sheet (one HTML page, works offline; shows both labels and notes, the data printout and
   the plan page; no system output):
       python -m p3.adjudicate sheet pilot labels_pilot_P1.csv labels_pilot_L2.csv
   -> DOCS/labelling/adjudicate_pilot.html. Choose the final label for each claim, Download CSV.

2. Final labels (all returned human sheets + all adjudication CSVs):
       python -m p3.adjudicate final labels_*.csv --adj adjudicated_pilot.csv adjudicated_main.csv
   -> data/processed/eval/final_labels_real.csv: eval_id, claim_id, claim_type, label, basis
   (agreed / adjudicated / single), n_labellers; once all 200 are in, also answer_key_300.csv (+ the 100 planted
   expected labels, column source = real / planted). Score the full prediction files with P4's script:
       python score_by_eval_id.py --key answer_key_300.csv --pred agents=eval_labels_agents.csv \n           --key-claim-col claim_id --pred-claim-col claim_ids
   P4 reports planted (source = planted) and real (source = real) claims separately.
   Stops if a disagreement has no adjudicated label. Claims nobody has labelled yet are reported, not written.
"""
import csv
import html
import json
import sys
from collections import defaultdict
from pathlib import Path

from p3.make_labelling import CSS, EVAL, LABELS, OUT, Evidence, img
from p3.score_labels import LABELS as LABEL_IDS, SHORT, load_key, read_rows

ROOT = Path(__file__).resolve().parents[1]
FINAL = EVAL / "final_labels_real.csv"
KEY300 = EVAL / "answer_key_300.csv"

JS = """const KEY="adj___NAME__";let st={};try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}};
function prog(){document.getElementById("prog").textContent=Object.values(st).filter(s=>s.label).length+" / __N__ decided"}
document.querySelectorAll(".item").forEach(it=>{const id=it.dataset.id;const s=st[id]||(st[id]={});const nt=it.querySelector("textarea");
 const paint=()=>it.querySelectorAll(".lb").forEach(b=>b.classList.toggle("on",b.dataset.v===s.label));nt.value=s.note||"";paint();
 it.querySelectorAll(".lb").forEach(b=>b.onclick=()=>{s.label=b.dataset.v;paint();save();prog()});nt.oninput=()=>{s.note=nt.value;save()}});
document.querySelectorAll(".item img").forEach(i=>i.onclick=()=>{const w=window.open();if(w)w.document.write('<img src="'+i.src+'" style="width:100%">')});
const q=v=>'"'+String(v??"").replace(/"/g,'""')+'"';
document.getElementById("dl").onclick=()=>{let o="eval_id,final_label,adjudication_note\\n";
 document.querySelectorAll(".item").forEach(it=>{const s=st[it.dataset.id]||{};o+=[it.dataset.id,s.label,s.note].map(q).join(",")+"\\n"});
 const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([o],{type:"text/csv"}));a.download="adjudicated___NAME__.csv";a.click()};prog();"""


def gather(paths, key):
    """eval_id -> list of (labeller, label, notes, pdf_mismatch, item_id) from human sheets."""
    got = defaultdict(list)
    for p in paths:
        for r in read_rows(p, key):
            if r["label"]:
                got[r["eval_id"]].append((r["labeller"] or Path(p).stem, r["label"], r.get("notes", ""),
                                          r.get("pdf_mismatch", ""), r["item_id"]))
    return got


def claims():
    return {c["eval_id"]: c for c in map(json.loads, (EVAL / "eval_claims_draft.jsonl").open(encoding="utf-8"))}


def sheet(name, paths):
    key = load_key()
    got = gather(paths, key)
    todo = sorted(e for e, v in got.items() if len({x[1] for x in v}) > 1)
    ticked = sorted(e for e, v in got.items() if any(x[3] for x in v) and e not in todo)
    print(f"{len(got)} claims labelled, {len(todo)} disagreements, {len(ticked)} more with a 'Claim != PDF' tick")
    if not todo and not ticked:
        return
    cs = claims()
    ev = Evidence({str(cs[e]["census_code_2011"]) for e in todo + ticked})
    cache, body = {}, []
    for e in todo + ticked:
        c, votes = cs[e], got[e]
        rows = "".join(f"<tr><td>{html.escape(w)} ({html.escape(i)})</td><td><b>{SHORT[l]}</b> {l.replace('_', ' ')}</td>"
                       f"<td>{'Claim ≠ PDF. ' if pm else ''}{html.escape(n)}</td></tr>" for w, l, n, pm, i in votes)
        why = "Labellers disagree" if e in todo else "Agreed, but someone ticked Claim ≠ PDF: check the page"
        body.append(
            f'<section class="item" data-id="{e}"><h2>{e} · {c["claim_type"].replace("_", " ")} · '
            f'{html.escape(c["plan_id"].replace("/", " / ").replace("_", " "))} · plan page {c["page"]} · {why}</h2>'
            f'<div class="stmt">{html.escape(c["statement"])}</div>'
            f'<table><tr><th>Labeller</th><th>Label</th><th>Note</th></tr>{rows}</table>'
            f'<div class="ev">{ev.printout(c)}</div>'
            f'<details><summary>Plan page {c["page"]} (PDF)</summary>'
            f'<img loading="lazy" alt="plan page {c["page"]}" src="{img(c["plan_id"], c["page"], cache)}"></details>'
            '<div class="ctl">' + "".join(f'<button class="lb" data-v="{v}">{t}</button>' for v, t in LABELS) +
            '<textarea placeholder="Reason for the final label (from the printout and the page)"></textarea></div></section>')
    help_ = ('<div class="help"><b>P3 adjudication.</b> For each claim choose the final label from the printout and '
             'the plan page only (no system output). The labels above are the labellers\' own; agreement is '
             'reported before adjudication. Click <b>Download CSV</b> when done.</div>')
    doc = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>Label Adjudication</title><style>{CSS}</style></head><body><header><h1>Adjudication — {html.escape(name)}'
           f' ({len(todo)} disagreements, {len(ticked)} page checks)</h1><span class="prog" id="prog"></span>'
           f'<button id="dl">Download CSV</button></header><main>{help_}{"".join(body)}</main>'
           f'<script>{JS.replace("__NAME__", name).replace("__N__", str(len(todo + ticked)))}</script></body></html>')
    out = OUT / f"adjudicate_{name}.html"
    out.write_text(doc, encoding="utf-8")
    print(f"{out.relative_to(ROOT)}: {len(todo + ticked)} items, {out.stat().st_size / 1e6:.1f} MB")


def final(paths, adj_paths):
    key = load_key()
    got = gather(paths, key)
    adj = {}
    for p in adj_paths:
        for r in csv.DictReader(open(p, encoding="utf-8-sig")):
            if r["final_label"]:
                if r["final_label"] not in LABEL_IDS:
                    raise SystemExit(f"{p}: unknown label {r['final_label']!r}")
                adj[r["eval_id"]] = r["final_label"]
    cs = claims()
    real = sorted({r["eval_id"] for r in key.values()})
    out, missing_adj = [], []
    for e in real:
        votes = got.get(e, [])
        if not votes:
            continue
        labels = {x[1] for x in votes}
        if e in adj:
            label, basis = adj[e], "adjudicated"
        elif len(labels) > 1:
            missing_adj.append(e)
            continue
        else:
            label, basis = labels.pop(), "agreed" if len(votes) > 1 else "single"
        out.append({"eval_id": e, "claim_id": cs[e]["claim_id"], "claim_type": cs[e]["claim_type"],
                    "label": label, "basis": basis, "n_labellers": len(votes)})
    if missing_adj:
        raise SystemExit(f"{len(missing_adj)} disagreements have no adjudicated label: {missing_adj[:10]} "
                         "(run 'python -m p3.adjudicate sheet ...' and pass its CSV with --adj)")
    with FINAL.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["eval_id", "claim_id", "claim_type", "label", "basis", "n_labellers"])
        w.writeheader()
        w.writerows(out)
    count = lambda k: {v: sum(1 for o in out if o[k] == v) for v in sorted({o[k] for o in out})}
    print(f"{FINAL}: {len(out)}/{len(real)} real claims; labels {count('label')}; basis {count('basis')}")
    if len(out) < len(real):
        print(f"not labelled yet: {len(real) - len(out)}; answer key for all 300 not written")
        return
    # all 300 = 200 human labels + 100 planted expected labels, for score_by_eval_id.py on the full prediction files
    planted = [r for r in csv.DictReader((EVAL / "eval_set_draft.csv").open(encoding="utf-8")) if r["source"] == "planted"]
    rows = [dict(o, source="real") for o in out] + [
        {"eval_id": r["eval_id"], "claim_id": r["claim_id"], "claim_type": r["claim_type"], "label": r["expected_label"],
         "basis": f"planted:{r['error_type']}", "n_labellers": 0, "source": "planted"} for r in planted]
    rows.sort(key=lambda r: r["eval_id"])
    assert len(rows) == 300 and len({r["eval_id"] for r in rows}) == 300
    with KEY300.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{KEY300}: 300 claims (200 human-labelled real + 100 planted)")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == "sheet":
        sheet(a[1], a[2:])
    elif len(a) >= 2 and a[0] == "final":
        cut = a.index("--adj") if "--adj" in a else len(a)
        final(a[1:cut], a[cut + 1:])
    else:
        raise SystemExit(__doc__)
