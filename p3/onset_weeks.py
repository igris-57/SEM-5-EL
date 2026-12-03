"""P3: normal SW-monsoon onset week stated in each plan -> normal_onset_weeks.csv (one row per plan).

    python -m p3.onset_weeks

Source: the plan's 'monsoon_onset' claim for the SW monsoon (claims_rules), quote matched on the page;
Udaipur has no such claim (its profile table says '25th Week, June'), added by hand from page 1.
Dates follow verification_conversion_rules.md. Precedence when a cell gives more than one form:
exact days ('June 11-17', '1-8 July') > meteorological week number ('24th MW', 'MW 23', '(26 week)')
> week phrase ('2nd week of June'). If the week phrase and the MW number point to different weeks,
`conflict` says so (P1 asked for this) and the MW dates are used.
"""
import csv
import datetime
import json
import re
from pathlib import Path

from p3.claims.checks import quote_match
from p3.verify_sowing import convert, mmdd

ROOT = Path(__file__).resolve().parents[1]
UDAIPUR = {"plan_id": "Rajasthan/Udaipur", "state": "Rajasthan", "district": "Udaipur",
           "census_code_2011": "130", "page": 1, "label": "SW monsoon (June-Sep)", "text": "25th Week, June"}
MON = r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
EXACT = [re.compile(rf"(\d{{1,2}})\s*(?:st|nd|rd|th)?\s*(?:-|to)\s*(\d{{1,2}})\s*(?:st|nd|rd|th)?\s*({MON})", re.I),
         re.compile(rf"({MON})\s*(\d{{1,2}})\s*(?:st|nd|rd|th)?\s*-\s*(\d{{1,2}})", re.I)]
MW = re.compile(r"(?:\b(?:s?mw|mh)\s*(\d{2})\b|\b(\d{2})\s*(?:st|nd|rd|th)?\s*(?:s?mw|met\.?\s*week|meteorological\s+week|"
                r"standard\s+week|week)\b|\((?:week\s*)?(\d{2})\s*(?:week)?\)|\b(\d{2})mw\b)", re.I)


def mw_dates(n):
    s = datetime.date(2023, 1, 1) + datetime.timedelta(days=7 * (n - 1))
    return (s.month, s.day), ((s + datetime.timedelta(days=6)).month, (s + datetime.timedelta(days=6)).day)


def onset_dates(text):
    """-> start (m, d), end (m, d), basis, conflict note."""
    for i, rx in enumerate(EXACT):
        m = rx.search(text)
        if m:
            if i == 0:
                d1, d2, mon = int(m[1]), int(m[2]), m[3]
            else:
                mon, d1, d2 = m[1], int(m[2]), int(m[3])
            mo = datetime.datetime.strptime(mon[:3].title(), "%b").month
            return (mo, d1), (mo, d2), "exact_days", ""
    m = MW.search(text)
    phrase = MW.sub(" ", text)
    ps, pe, _, _ = convert(phrase) if re.search(MON, phrase, re.I) else (None, None, 0, [])
    if m:
        n = int(next(g for g in m.groups() if g))
        s, e = mw_dates(n)
        conflict = ""
        mid = datetime.date(2023, *s) + datetime.timedelta(days=3)
        if ps and not (ps <= (mid.month, mid.day) <= pe):  # MW week's middle day outside the stated week
            conflict = f"text says {mmdd(ps)}..{mmdd(pe)}, MW {n} = {mmdd(s)}..{mmdd(e)}; MW used"
        return s, e, f"mw_{n}", conflict
    return ps, pe, "phrase", ""


def main():
    rows = []
    for f in sorted((ROOT / "claims_rules").glob("*/*.jsonl")):
        for line in f.open(encoding="utf-8"):
            if line.startswith("{"):
                c = json.loads(line)
                if c["claim_type"] == "monsoon_onset" and c["season"] == "sw_monsoon":
                    rows.append({"plan_id": c["plan_id"], "state": c["state"], "district": c["district"],
                                 "census_code_2011": c["census_code_2011"], "page": c["page"],
                                 "label": c["quote_parts"][0], "text": c["quote_parts"][1], "claim_id": c["claim_id"]})
    assert not any(r["plan_id"] == UDAIPUR["plan_id"] for r in rows)
    rows.append(dict(UDAIPUR, claim_id=""))
    rows.sort(key=lambda r: r["plan_id"])
    assert len(rows) == len({r["plan_id"] for r in rows}) == 105, len(rows)

    out = []
    for r in rows:
        plan = json.loads((ROOT / "plan_text" / f"{r['plan_id']}.json").read_text(encoding="utf-8"))
        page_text = plan["pages"][r["page"] - 1]["text"]
        assert quote_match(r["text"], page_text), r["plan_id"]
        s, e, basis, conflict = onset_dates(r["text"])
        assert s and e, r
        mid = datetime.date(2023, *s) + (datetime.date(2023, *e) - datetime.date(2023, *s)) / 2
        out.append({
            "plan_id": r["plan_id"], "state": r["state"], "district": r["district"],
            "census_code_2011": r["census_code_2011"], "onset_text": r["text"], "row_label": r["label"],
            "onset_start_mmdd": mmdd(s), "onset_end_mmdd": mmdd(e),
            "onset_start_doy": datetime.date(2023, *s).timetuple().tm_yday,
            "onset_end_doy": datetime.date(2023, *e).timetuple().tm_yday,
            "onset_mid_doy": mid.timetuple().tm_yday, "date_basis": basis, "conflict": conflict,
            "page": r["page"], "claim_id": r["claim_id"],
            "notes": "; ".join(filter(None, [
                "no onset claim extracted; added from page 1" if not r["claim_id"] else "",
                "census 517 shared with Thane: join on plan_id" if r["plan_id"] == "Maharashtra/Palghar" else "",
                "census 517 shared with Palghar: join on plan_id" if r["plan_id"] == "Maharashtra/Thane" else "",
                "July onset as printed (rest of Karnataka: June)" if r["plan_id"] in
                ("Karnataka/Chikkaballapur", "Karnataka/Kolar") else "",
                "row labelled 'Kharif' not 'SW monsoon'" if r["label"].lower().startswith("kharif") else "",
            ])),
        })
    with (ROOT / "normal_onset_weeks.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f"{len(out)} plans; bases: " + ", ".join(
        f"{b} {sum(o['date_basis'].startswith(b) for o in out)}" for b in ("exact_days", "mw_", "phrase"))
          + f"; conflicts {sum(bool(o['conflict']) for o in out)}")


if __name__ == "__main__":
    main()
