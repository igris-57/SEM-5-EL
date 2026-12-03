"""P3: verify the 356 rainfed Kharif sowing-window claims and build verified_sowing_claims.csv.

    python -m p3.verify_sowing

Inputs (repo root):
  verification_workbook.csv  356 rows from P1's p1_sowing_window_review_v2.csv (+ P3 split).
                             Only the input columns are read; the verified_* columns are rewritten.
  claims_rules/<state>/<plan>.jsonl   source quote of each claim (matched word for word in plan_text)
  plan_text/<state>/<plan>.json       PDF text layer + tables (crop = column header check)
  crop_names.csv                      plan crop name -> crop-data name

Outputs (repo root): verification_workbook.csv (verified columns), corrections_log.csv,
verified_sowing_claims.csv.

Dates follow verification_conversion_rules.md (week 4 = 22..month end, 2nd fortnight = 16..end,
mid = 15..21, exact days as written, month alone = whole month, Month + 1st..4th = week).
Cases that needed the page image are listed in IMAGE_CHECKED with what the image showed.
"""
import calendar
import csv
import datetime
import json
import re
from pathlib import Path

from p3.claims.checks import quote_match

ROOT = Path(__file__).resolve().parents[1]
MON = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}
LAST = {m: calendar.monthrange(2023, m)[1] for m in range(1, 13)}  # non-leap reference year
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
TOK = re.compile(r"""(?P<mon>(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?)
 |(?P<num>\d{1,2})\s*(?:st|nd|rd|th|h)?
 |(?P<rom>\b(?:iv|iii|ii|i)(?:st|nd|rd|th)?\b)
 |(?P<wk>\bwee?\d?a?k|\bwk)
 |(?P<fn>fort\s*night|\bfn\b)
 |(?P<mw>\bs?mw\b)
 |(?P<end>\bend\b|\blast\b)
 |(?P<mid>\bmid)
 |(?P<beg>\bbeginning|\bstart|\bearly)""", re.I | re.X)

# Page images looked at (PDF page rendered) because the text alone was unclear.
IMAGE_CHECKED = {
    "Karnataka/Davanagere#p8#r108": "Jowar cell reads 'June - June last week': taken as all of June.",
    "Karnataka/Bengaluru_Rural#p6#r41": "Redgram cell really reads '4th week of May to 1st week of January' "
                                        "(implausible for sowing; kept as written, flagged).",
    "Karnataka/Ramanagara#p7#r70": "Ragi cell reads '6th week of August' (no such week; irrigated row "
                                   "says 4th week). Both end on 31 Aug.",
    "Karnataka/Mysore#p7#r68": "Cotton 'April 2nd - May 2nd week': both halves are weeks.",
    "Telangana/Medak#p7#r57": "Maize 'June 2nd to July 2nd week': both halves are weeks.",
}
IMAGE_CHECKED["Maharashtra/Jalgaon#p7#r55"] = "Cotton cell reads '2rd week of June' (2nd or 3rd?); taken as 2nd week."
# Rule decisions asked for by P4 (2 Dec). Gondia's table writes Kharif cells as Month + 1st-4th and
# Rabi cells as day + month ("15th November"), so the Kharif ordinals are weeks; read as days, paddy
# would get a 4-day window. Jalgaon '2rd': the digit is kept (2nd week), flag ambiguous_phrase.
RULE_NOTES = {
    "Maharashtra/Gondia#p6#r42": "Month + 1st-4th read as weeks (Rabi cells on the same table use day + month).",
    "Maharashtra/Gondia#p6#r43": "Month + 1st-4th read as weeks (Rabi cells on the same table use day + month).",
}
# 2 Dec 2026: Claude looked at the sowing table image of every one of the 99 plans (100 pages): all
# 356 claims match (crop = column header, cell text, dates by the rules). This is an AI check, not a
# human one; human_check stays 'pending' until P1/P3/P4 return their checklist CSVs.
VISUAL_CHECK = "claude_page_image_2026-12-02"
FLAGS = {
    "Maharashtra/Jalgaon#p7#r55": "ambiguous_phrase",
    "Karnataka/Bengaluru_Rural#p6#r41": "implausible_window",
    "Karnataka/Ramanagara#p7#r70": "plan_typo",
    "Karnataka/Davanagere#p8#r108": "ambiguous_phrase",
}
CROP_FIX = {  # crop taken from the table column header (page text and image)
    "Rajasthan/Udaipur#p5#r70": "Maize",   # header 'Crop 1: Maize'
    "Rajasthan/Udaipur#p5#r71": "Urd",     # header '2: Urd'
}
# Kharif-rainfed windows on the same pages that the extractor missed (found in the page-image check).
# Kept out of the 356 (team decision); written to missed_sowing_windows.csv.
MISSED = [  # plan_id, page, crop, cell text as printed, text to convert (None = no fixed date), flag, note
    ("Karnataka/Dharwad", 9, "Paddy", "1 st week of May to 4 th week of 4 th week of June",
     "1st week of May to 4th week of June", "", "text layer repeats '4th week of'; image reads '...to 4th week of June'"),
    ("Karnataka/Dharwad", 9, "Soybean", "1 st week of June to I FN July", "1st week of June to I FN July", "", ""),
    ("Karnataka/Dharwad", 9, "Cotton", "st week of May to 2nd week of July", "1st week of May to 2nd week of July",
     "ambiguous_phrase", "leading '1' missing in the PDF; read as 1st week"),
    ("Karnataka/Gulbarga", 8, "Redgram", "June Ind FN to July IInd FN", "June I FN to July IInd FN",
     "ambiguous_phrase", "'Ind' read as I (1st fortnight)"),
    ("Karnataka/Yadgir", 5, "Redgram", "June Ist FN to July II nd FN", "June Ist FN to July IInd FN", "", ""),
    ("Maharashtra/Satara", 7, "Pearl millet", "2nd Fortnigh t of June to 1nd Fortnigh t of July",
     "2nd fortnight of June to 1st fortnight of July", "", "'1nd' read as 1st"),
    ("Maharashtra/Satara", 7, "Kharif Sorghum", "1st fortnigh t of June", "1st fortnight of June", "", ""),
    ("Maharashtra/Yavatmal", 6, "Black gram", "Last week of June", "Last week of June", "",
     "merged cell shared with Greengram"),
    ("Telangana/Adilabad", 6, "Redgram", "June 1st week to last", "June 1st week to June last week",
     "ambiguous_phrase", "cell cut off after 'to last'; read as last week of June"),
    # plans with no rainfed sowing claim at all (table layout the extractor did not read)
    ("Rajasthan/Bikaner", 5, "Bajra", "Bajra (1st July to 15th July)", "1st July to 15th July", "", "crop name inside cell"),
    ("Rajasthan/Bikaner", 5, "Mothbean", "Mothbean( 1st July-15th August)", "1st July-15th August", "", "crop name inside cell"),
    ("Rajasthan/Bikaner", 5, "Guar", "Guar (1st July to 15th July)", "1st July to 15th July", "", "header says Cluster bean"),
    ("Rajasthan/Churu", 5, "Bajra", "15th June - 15th July)", "15th June - 15th July", "", ""),
    ("Rajasthan/Churu", 5, "Moth bean", "1st July-21st July", "1st July-21st July", "", ""),
    ("Rajasthan/Churu", 5, "Guar", "1st July-30th July", "1st July-30th July", "", ""),
    ("Rajasthan/Jaisalmer", 5, "Bajra", "15th June - 15th July", "15th June - 15th July", "", ""),
    ("Rajasthan/Jaisalmer", 5, "Guar", "1st July - 30 th July", "1st July - 30th July", "", ""),
    ("Rajasthan/Jaisalmer", 5, "Moth", "1st July-15th August", "1st July-15th August", "", ""),
    ("Rajasthan/Pratapgarh", 5, "Maize", "3rd week of June to 2nd week of July", "3rd week of June to 2nd week of July",
     "", "table header (crop names) on page 4, rows on page 5"),
    ("Rajasthan/Pratapgarh", 5, "Soybean", "3rd week of June to 1st week of July", "3rd week of June to 1st week of July",
     "", "table header (crop names) on page 4, rows on page 5"),
    ("Telangana/Ranga_Reddy", 7, "Redgram", "June 1st to Upto July 2nd fortnight", "June 1st to July 2nd fortnight",
     "", "table header (crop names) on page 6, rows on page 7"),
    ("Telangana/Ranga_Reddy", 7, "Maize", "June 1st to July 1st fortnight", "June 1st to July 1st fortnight",
     "", "table header on page 6"),
    ("Telangana/Ranga_Reddy", 7, "Jowar", "May Last week to June last week", "May Last week to June last week",
     "", "table header on page 6"),
    ("Telangana/Ranga_Reddy", 7, "Cotton", "June 1st to July 2nd fortnight", "June 1st to July 2nd fortnight",
     "", "table header on page 6"),
    # Pali: rows are 'Kharif- Rainfed (Start)' and 'Kharif-Irrigated (End)': start/end of one window,
    # so whether the window is rainfed is unclear (extracted with water_regime empty)
    ("Rajasthan/Pali", 7, "Pearl millet", "2nd week of June", "2nd week of June to 1st week of July",
     "water_regime_unclear", "start row '2nd week of June', end row '1st week of July'"),
    ("Rajasthan/Pali", 7, "Green gram & Moth bean", "1st week of July", "1st week of July to 2nd week of July",
     "water_regime_unclear", "end row '2nd week of July'"),
    ("Rajasthan/Pali", 7, "Cluster bean", "2nd week of July", "2nd week of July", "water_regime_unclear",
     "start and end rows both '2nd week of July'"),
    ("Rajasthan/Pali", 7, "Sesame", "2nd week of July", "2nd week of July", "water_regime_unclear",
     "start and end rows both '2nd week of July'"),
    ("Rajasthan/Pali", 7, "Sorghum", "2nd week of June", "2nd week of June to 2nd week of July",
     "water_regime_unclear", "end row '2nd week of July'"),
    ("Rajasthan/Banswara", 6, "Soybean", "On set of monsoon up to 1st week of July", None, "onset_relative",
     "start = onset of monsoon (no fixed date); end 07-07"),
    ("Rajasthan/Banswara", 6, "Rice", "Upland on set of monsoon to 2nd week of July or transplanted - 3rd week of "
     "July To 4th week of July", None, "onset_relative", "two systems in one cell"),
    ("Rajasthan/Dungarpur", 6, "Paddy", "Upland: onset of monsoon to 2nd week of July or transplanted - 3rd week "
     "of July To 4th week of July", None, "onset_relative", "two systems in one cell"),
]
# Duplicate plans: Palghar's plan reproduces Thane's (same census district 517, same windows).
DUPLICATE_PLANS = {"Maharashtra/Palghar": "Maharashtra/Thane"}

# Standard crop name + crop-data name for names that crop_names.csv leaves unmatched or combined.
CROP_STD_EXTRA = {
    "Finger millets": ("Finger millet", "Ragi"),
    "Guar seeds": ("Clusterbean", "Guar Seed"),
    "Kh. Jowar (K.Sorghum)": ("Sorghum", "Jowar"),
    "Paddy Nursery": ("Rice (nursery)", "Rice"),
    "Maize": ("Maize", "Maize"),
    "Urd": ("Blackgram", "Urad"),
    "Coffee": ("Coffee", ""),
    "Pulses": ("Pulses (unspecified)", ""),
    "Greengram & Blackgram": ("Greengram/Blackgram", "Moong(Green Gram);Urad"),
    "Black gram / Green gram": ("Greengram/Blackgram", "Moong(Green Gram);Urad"),
    "Green gram / Black gram": ("Greengram/Blackgram", "Moong(Green Gram);Urad"),
    "Green gram/ Black gram": ("Greengram/Blackgram", "Moong(Green Gram);Urad"),
    "Greengram/ Blackgram": ("Greengram/Blackgram", "Moong(Green Gram);Urad"),
}
STD_FROM_DATA = {  # crop-data name -> plain English standard name
    "Bajra": "Pearl millet", "Urad": "Blackgram", "Castor Seed": "Castor", "Dry Chillies": "Chillies",
    "Guar Seed": "Clusterbean", "Cotton(Lint)": "Cotton", "Cowpea(Lobia)": "Cowpea",
    "Peas & Beans (Pulses)": "Field bean", "Ragi": "Finger millet", "Moong(Green Gram)": "Greengram",
    "Horse-Gram": "Horsegram", "Jowar": "Sorghum", "Rice": "Rice", "Moth": "Mothbean",
    "Niger Seed": "Niger", "Black Pepper": "Pepper", "Small Millets": "Proso millet",
    "Arhar/Tur": "Pigeonpea", "Sesamum": "Sesame", "Soyabean": "Soybean",
    "Other Vegetables": "Vegetables",
}


def convert(text):
    """Window text -> (start (m, d), end (m, d), end_year_offset, notes). None dates if unparseable."""
    notes = []
    text = re.sub(r"\biune\b", "June", text, flags=re.I)  # OCR 'Iune' (Tumkur)
    for word, num in (("first", "1st"), ("second", "2nd"), ("third", "3rd"), ("fourth", "4th")):
        text = re.sub(rf"\b{word}\b", num, text, flags=re.I)
    toks = []
    for m in TOK.finditer(text):
        k = m.lastgroup
        v = m.group(k)
        if k == "mon":
            toks.append(["M", MON[v[:3].lower()]])
        elif k == "num":
            toks.append(["N", int(m.group("num"))])
        elif k == "rom":
            toks.append(["N", ROMAN[re.match(r"(iv|iii|ii|i)", v, re.I).group(1).lower()]])
        else:
            toks.append([k.upper(), None])
    bare = [t[1] for i, t in enumerate(toks) if t[0] == "N"
            and not (i + 1 < len(toks) and toks[i + 1][0] in ("WK", "FN"))]
    # 'July 2nd - Aug 1st' (month first, only 1st..4th): weeks, as in the plans' own headers
    month_first_weeks = bool(bare) and max(bare) <= 4 and bool(toks) and toks[0][0] == "M"
    terms = []
    i = 0
    while i < len(toks):
        t, v = toks[i]
        nxt = toks[i + 1][0] if i + 1 < len(toks) else None
        if t == "N":
            if nxt == "WK":
                terms.append(["W", v, None, i]); i += 2; continue
            if nxt == "FN":
                terms.append(["F", v, None, i]); i += 2; continue
            if nxt == "MW" or (i and toks[i - 1][0] == "MW"):
                terms.append(["MW", v, None, i]); i += 1; continue
            if month_first_weeks and i and toks[i - 1][0] == "M":
                terms.append(["W", v, None, i]); notes.append("Month+ordinal read as week"); i += 1; continue
            terms.append(["D", v, None, i]); i += 1; continue
        if t == "END" and nxt == "WK":
            terms.append(["W", 4, None, i]); i += 2; continue
        if t in ("END", "MID", "BEG"):
            terms.append([t, None, None, i])
        i += 1
    mons = [(j, v) for j, (t, v) in enumerate(toks) if t == "M"]
    if not mons:
        return None, None, 0, notes + ["no month"]
    months_first = toks[0][0] == "M"
    used = set()
    for tm in terms:
        if tm[0] == "MW":
            continue
        before = [x for x in mons if x[0] < tm[3]]
        after = [x for x in mons if x[0] > tm[3]]
        if months_first:
            pick = before[-1] if before else after[0]
        else:
            pick = after[0] if after else before[-1]
        tm[2] = pick[1]
        used.add(pick[0])
    for j, v in mons:
        if j not in used:
            terms.append(["WHOLE", None, v, j])
            notes.append("month name alone = whole month")
    terms.sort(key=lambda x: x[3])

    def span(tm):
        k, n, mo, _ = tm
        if k == "D":
            return (mo, n), (mo, n)
        if k == "W":
            if n > 4:
                notes.append(f"week {n} does not exist; capped at month end")
            return ((mo, 22), (mo, LAST[mo])) if n >= 4 else ((mo, 7 * n - 6), (mo, 7 * n))
        if k == "F":
            return ((mo, 1), (mo, 15)) if n == 1 else ((mo, 16), (mo, LAST[mo]))
        if k == "END":
            return (mo, 22), (mo, LAST[mo])
        if k == "MID":
            return (mo, 15), (mo, 21)
        if k == "BEG":
            return (mo, 1), (mo, 7)
        if k == "WHOLE":
            return (mo, 1), (mo, LAST[mo])
        s = datetime.date(2023, 1, 1) + datetime.timedelta(days=7 * (n - 1))
        e = s + datetime.timedelta(days=6)
        return (s.month, s.day), (e.month, e.day)

    start, end = span(terms[0])[0], span(terms[-1])[1]
    offset = 1 if end < start else 0
    return start, end, offset, notes


def mmdd(md):
    return "%02d-%02d" % md


def doy(md):
    return datetime.date(2023, *md).timetuple().tm_yday


def load_claims(ids):
    out = {}
    for f in (ROOT / "claims_rules").glob("*/*.jsonl"):
        for line in f.open(encoding="utf-8"):
            if line.startswith("{"):
                c = json.loads(line)
                if c["claim_id"] in ids:
                    out[c["claim_id"]] = c
    return out


def latest_data_year(plan):
    """Latest year 2000-2015 printed on the plan's first 3 pages (data years): the plan is no older."""
    yrs = [int(y) for p in plan["pages"][:3] for y in re.findall(r"\b(20(?:0\d|1[0-5]))\b", p["text"])]
    return max(yrs) if yrs else ""


def is_ai(c):
    """Checklist done with AI help (file name or checker says so): never counted as a human check."""
    return "ai-assisted" in (c[0] + c[3]).lower() or "not_independent" in c[3].lower()


def human_checks():
    """Checklist CSVs sent back by people (DOCS/checklists/returned/*.csv; from p3/make_checklist.py).
    -> {claim_id: [(checker, status, note, file)]}. The double-check file is kept apart for agreement;
    AI-assisted files (is_ai) go to the ai_recheck column, not human_check."""
    out = {}
    for f in sorted((ROOT / "DOCS/checklists/returned").glob("*.csv")):
        for r in csv.DictReader(f.open(encoding="utf-8-sig")):
            if r.get("status"):
                out.setdefault(r["claim_id"], []).append((r["checker"] or f.stem, r["status"], r["note"], f.name))
    return out


def human_summary(checks):
    if not checks:
        return "pending"
    main = [c for c in checks if "double_check" not in c[3]] or checks
    st = {c[1] for c in main}
    s = "ok" if st == {"ok"} else "wrong" if "wrong" in st else "unclear"
    notes = "; ".join(f"{c[0]}: {c[2]}" for c in main if c[2])
    return f"{s} ({', '.join(sorted({c[0] for c in main}))})" + (f" - {notes}" if notes else "")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def header_crops(page, window):
    """Column headers of every Kharif-rainfed cell on the page whose text contains the window."""
    w, hdrs = norm(window), []
    for t in page["tables"]:
        lines = [[x.strip() for x in ln.strip().strip("|").split("|")] for ln in t.split("\n")]
        for li, cells in enumerate(lines):
            if any("kharif" in x.lower() and "rain" in x.lower() for x in cells):
                for j, x in enumerate(cells):
                    if w and w in norm(x):
                        hdrs.append(" / ".join(lines[k][j] for k in range(li)
                                               if j < len(lines[k]) and lines[k][j]))
    return hdrs


def missed_rows(crop_map, p2_check, hchecks):
    """The 24 dated rainfed Kharif windows the extractor missed (MISSED, without Pali's start/end rows
    and the onset-relative ones), as rows of verified_sowing_claims.csv. Used only with --with-missed."""
    out = []
    for plan_id, page, crop, text, conv, flag, note in MISSED:
        if not conv or flag in ("water_regime_unclear", "onset_relative"):
            continue
        plan = json.loads((ROOT / "plan_text" / f"{plan_id}.json").read_text(encoding="utf-8"))
        start, end, offset, notes = convert(conv)
        assert start, (plan_id, crop, conv)
        cid = f"{plan_id}#p{page}#missed_{norm(crop)}"
        data_name = CROP_STD_EXTRA.get(crop, (None, crop_map.get(crop, "")))[1]
        std = CROP_STD_EXTRA.get(crop, (STD_FROM_DATA.get(data_name, data_name or crop), None))[0]
        s_doy, e_doy = doy(start), doy(end) + 365 * offset
        out.append({
            "claim_id": cid, "plan_id": plan_id, "state": plan["state"], "district_name": plan["district"],
            "census_code_2011": plan["census_code_2011"], "crop_plan": crop, "crop_std": std,
            "crop_data_name": data_name,
            "crop_map_check": (p2_check.get(crop, "not_in_P2_file") if not (p2_check.get(crop) == "unresolved" and data_name)
                               else "P3_mapping (P2 file: no match)"),
            "season": "kharif", "water_regime": "rainfed",
            "window_text": text, "start_mmdd": mmdd(start), "end_mmdd": mmdd(end),
            "end_year_offset": offset, "start_doy": s_doy, "end_doy": e_doy, "window_days": e_doy - s_doy + 1,
            "page": page, "plan_year": plan["plan_year"] or "unknown",
            "plan_year_source": "pdf_filename" if plan["plan_year"] else "not_stated",
            "latest_data_year_in_plan": latest_data_year(plan), "plan_source_url": plan["source_url"],
            "verification_method": "page_image (missed by extractor, added by P3)", "visual_check": VISUAL_CHECK,
            "ai_recheck": human_summary([x for x in hchecks.get(cid, []) if is_ai(x) and "NOT_independent" not in x[3]]),
            "human_check": human_summary([x for x in hchecks.get(cid, []) if not is_ai(x)]),
            "flag": flag, "duplicate_of": "",
            "notes": "; ".join(filter(None, ["missed by the extractor; " + note if note else "missed by the extractor",
                                             "; ".join(dict.fromkeys(notes))])),
        })
    return out


def main(with_missed=False, apply=False):
    """with_missed: add the 24 missed dated windows (356 -> 380). Without apply, the 380 files go to
    DOCS/preview_380/ and the release files stay at 356."""
    out_dir = ROOT if (apply or not with_missed) else ROOT / "DOCS/preview_380"
    out_dir.mkdir(parents=True, exist_ok=True)
    wb_path = ROOT / "verification_workbook.csv"
    rows = list(csv.DictReader(wb_path.open(encoding="utf-8")))
    claims = load_claims({r["claim_id"] for r in rows})
    # P2's check of crop_names.csv (2 Dec): verified / ambiguous / unresolved per plan crop name.
    p2_file = ROOT / "crop_names_checked_by_P2.csv"
    p2_check = ({r["plan_crop_name"]: r["checked_by_person2"].split(":")[0]
                 for r in csv.DictReader(p2_file.open(encoding="utf-8-sig"))} if p2_file.exists() else {})
    crop_map = {r["plan_crop_name"]: r["crop_data_name"]
                for r in csv.DictReader((ROOT / "crop_names.csv").open(encoding="utf-8"))}
    plans, log, out = {}, [], []
    hchecks = human_checks()
    for r in rows:
        cid = r["claim_id"]
        c = claims[cid]
        window = c["quote_parts"][1]
        if r["plan_id"] not in plans:
            plans[r["plan_id"]] = json.loads((ROOT / "plan_text" / f"{r['plan_id']}.json")
                                             .read_text(encoding="utf-8"))
        plan = plans[r["plan_id"]]
        page = plan["pages"][int(r["page"]) - 1]
        assert all(quote_match(p, page["text"]) == "exact" for p in c["quote_parts"]), cid  # quote on page

        crop_raw = c["crop"]
        crop = CROP_FIX.get(cid, crop_raw)
        hdrs = header_crops(page, window)
        crop_ok = any(norm(crop)[:4] in norm(h) for h in hdrs)
        assert crop_ok, (cid, crop, hdrs)
        if crop != crop_raw:
            log.append([cid, "crop", crop_raw, crop, f"table column header reads {hdrs[0]!r}", "extraction_error"])

        start, end, offset, notes = convert(window)
        assert start, (cid, window)
        cand = f"{r['candidate_start_mmdd']}..{r['candidate_end_mmdd']}"
        new = f"{mmdd(start)}..{mmdd(end)}"
        if cand != new:
            # extractor stored weeks; a different date is either lost precision or a real misreading
            ext_ok = (c["start_month"] == start[0] and c["end_month"] == end[0]
                      and c["start_week"] == min(4, (start[1] - 1) // 7 + 1)
                      and c["end_week"] == min(4, (end[1] - 1) // 7 + 1))
            kind = ("precision_only" if ext_ok else
                    "convention" if re.search(r"\bmid", window, re.I) else "date_error")
            log.append([cid, "window", cand, new, f"plan text {window!r}" + (f" ({'; '.join(notes)})" if notes else ""), kind])

        method = "text_layer+page_image" if cid in IMAGE_CHECKED else "text_layer"
        note = "; ".join(filter(None, [IMAGE_CHECKED.get(cid, ""), RULE_NOTES.get(cid, ""),
                                       "; ".join(dict.fromkeys(notes))]))
        s_doy, e_doy = doy(start), doy(end) + 365 * offset
        dup = DUPLICATE_PLANS.get(r["plan_id"], "")
        dup_id = cid.replace(r["plan_id"], dup) if dup else ""
        flag = FLAGS.get(cid, "duplicate_plan" if dup else "")
        if dup:
            note = "; ".join(filter(None, [note, f"Palghar plan (2016 re-issue for the district created in 2014) "
                                                 f"copies {dup}'s windows"]))

        r.update(crop=crop, verified_start_mmdd=mmdd(start), verified_end_mmdd=mmdd(end),
                 end_year_offset=offset, start_doy=s_doy, end_doy=e_doy, window_days=e_doy - s_doy + 1,
                 pdf_verified="text_checked", correction_reason="", review_notes=note)
        data_name = CROP_STD_EXTRA.get(crop, (None, crop_map.get(crop, "")))[1]
        std = CROP_STD_EXTRA.get(crop, (STD_FROM_DATA.get(data_name, data_name or crop), None))[0]
        out.append({
            "claim_id": cid, "plan_id": r["plan_id"], "state": c["state"], "district_name": c["district"],
            "census_code_2011": c["census_code_2011"], "crop_plan": crop, "crop_std": std,
            "crop_data_name": data_name,
            "crop_map_check": (p2_check.get(crop, "not_in_P2_file") if not (p2_check.get(crop) == "unresolved" and data_name)
                               else "P3_mapping (P2 file: no match)"),
            "season": c["season"], "water_regime": c["water_regime"],
            "window_text": window, "start_mmdd": mmdd(start), "end_mmdd": mmdd(end),
            "end_year_offset": offset, "start_doy": s_doy, "end_doy": e_doy, "window_days": e_doy - s_doy + 1,
            "page": r["page"], "plan_year": plan["plan_year"] or "unknown",
            "plan_year_source": "pdf_filename" if plan["plan_year"] else "not_stated",
            "latest_data_year_in_plan": latest_data_year(plan), "plan_source_url": plan["source_url"],
            "verification_method": method, "visual_check": VISUAL_CHECK,
            "ai_recheck": human_summary([x for x in hchecks.get(cid, []) if is_ai(x) and "NOT_independent" not in x[3]]),
            "human_check": human_summary([x for x in hchecks.get(cid, []) if not is_ai(x)]), "flag": flag, "duplicate_of": dup_id, "notes": note,
        })

    if with_missed:
        out += missed_rows(crop_map, p2_check, hchecks)
    with wb_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    with (out_dir / "corrections_log.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["claim_id", "field", "old_value", "new_value", "reason", "kind"])
        w.writerows(log)
    with (out_dir / "verified_sowing_claims.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader(); w.writerows(out)
    with (out_dir / "missed_sowing_windows.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["plan_id", "page", "crop", "window_text", "start_mmdd", "end_mmdd", "flag", "note"])
        for plan_id, page, crop, text, conv, flag, note in MISSED:
            if with_missed and conv and flag not in ("water_regime_unclear", "onset_relative"):
                continue  # now in the claims file
            s, e = (convert(conv)[:2] if conv else (None, None))
            w.writerow([plan_id, page, crop, text, mmdd(s) if s else "", mmdd(e) if e else "", flag, note])
    kinds = {}
    for x in log:
        kinds[x[5]] = kinds.get(x[5], 0) + 1
    print(f"-> {out_dir}")
    print(f"{len(out)} claims, {len(log)} corrections {kinds}, "
          f"flags {sum(bool(o['flag']) for o in out)}")
    done = [o for o in out if o["human_check"] != "pending"]
    print(f"human check: {len(done)}/{len(out)} done, "
          f"{sum(o['human_check'].startswith('ok') for o in done)} ok, "
          f"{sum(o['human_check'].startswith('wrong') for o in done)} wrong, "
          f"{sum(o['human_check'].startswith('unclear') for o in done)} unclear")
    ai = [o for o in out if o["ai_recheck"] != "pending"]
    print(f"AI-assisted re-check (not human): {len(ai)}/{len(out)} done, "
          f"{sum(o['ai_recheck'].startswith('ok') for o in ai)} ok, "
          f"{sum(o['ai_recheck'].startswith('wrong') for o in ai)} wrong, "
          f"{sum(o['ai_recheck'].startswith('unclear') for o in ai)} unclear")
    # double check: the same claim judged by two different checkers. Human-human pairs are the
    # number for the paper; pairs with an AI-assisted side are reported apart. NOT_independent
    # files (same checker as the first pass) are never used.
    dbl_ids = {r["claim_id"] for r in csv.DictReader(
        (ROOT / "DOCS/checklists/double_check_50_ids.csv").open(encoding="utf-8-sig"))}
    hh, ha = [], []
    for cid in dbl_ids:
        cs = [c for c in hchecks.get(cid, []) if "not_independent" not in c[3].lower()]
        hum = {c[0]: c[1] for c in cs if not is_ai(c)}
        ais = {c[0]: c[1] for c in cs if is_ai(c)}
        if len(hum) >= 2:
            hh.append(list(hum.values())[:2])
        elif hum and ais:
            ha.append([next(iter(hum.values())), next(iter(ais.values()))])
    for name, pairs in (("human-human", hh), ("human-vs-AI-assisted", ha)):
        if pairs:
            print(f"double check {name}: {len(pairs)}/{len(dbl_ids)} claims, agreement "
                  f"{sum(a == b for a, b in pairs)}/{len(pairs)}, both ok {sum(a == b == 'ok' for a, b in pairs)}")


if __name__ == "__main__":
    import sys
    main(with_missed="--with-missed" in sys.argv, apply="--apply" in sys.argv)
