"""Sowing-window conversion follows verification_conversion_rules.md.  python -m pytest p3/tests"""
import pytest

from p3.verify_sowing import convert, mmdd


@pytest.mark.parametrize("text,start,end,offset", [
    ("3 rd June to 1 st July", "06-03", "07-01", 0),            # exact days, day first
    ("14 th May to17 th June", "05-14", "06-17", 0),
    ("18 thJune-29thJuly", "06-18", "07-29", 0),               # no spaces
    ("20 June �10July", "06-20", "07-10", 0),              # broken dash
    ("May 15-July 15", "05-15", "07-15", 0),
    ("July 8-20", "07-08", "07-20", 0),
    ("15th - 30th June", "06-15", "06-30", 0),
    ("1 st week of June to 3rd week of August", "06-01", "08-21", 0),
    ("May 4th week-June 4th week", "05-22", "06-30", 0),         # week 4 = 22..month end
    ("Ist weak June to Ist week July", "06-01", "07-07", 0),     # roman, typo 'weak'
    ("2nd fortnight of May to 1st fortnight of July", "05-16", "07-15", 0),
    ("June IInd FN to July IInd FN", "06-16", "07-31", 0),
    ("June 2nd fort night", "06-16", "06-30", 0),
    ("Mid June to July end", "06-15", "07-31", 0),               # mid = 15..21
    ("15thJune to End of July", "06-15", "07-31", 0),
    ("June-July", "06-01", "07-31", 0),                          # month alone = whole month
    ("June - June last week", "06-01", "06-30", 0),
    ("May to July 15th", "05-01", "07-15", 0),
    ("July 2nd �Aug 1st", "07-08", "08-07", 0),             # Month + 1st..4th = week (Hassan)
    ("April 2nd � May 2nd week", "04-08", "05-14", 0),
    ("June 2nd to July 2nd week", "06-08", "07-14", 0),
    ("Iune 1st week to July end", "06-01", "07-31", 0),           # OCR 'Iune'
    ("1st week of july to 6th week of August", "07-01", "08-31", 0),
    ("4th week of May to 1st week ofJanuary", "05-22", "01-07", 1),
    ("Second week of June", "06-08", "06-14", 0),                # number words
])
def test_convert(text, start, end, offset):
    s, e, off, _ = convert(text)
    assert (mmdd(s), mmdd(e), off) == (start, end, offset)


@pytest.mark.parametrize("text,start,end,basis,conflict", [
    ("24th MW (June 11-17)", "06-11", "06-17", "exact_days", False),   # exact days win
    ("1-8 July (Meteorological week 27)", "07-01", "07-08", "exact_days", False),
    ("June 2nd week (MW 23)", "06-04", "06-10", "mw_23", True),         # MW 23 = 4-10 June, not week 2
    ("June 2nd week (MH 23 )", "06-04", "06-10", "mw_23", True),        # Beed typo
    ("1st week of June(24th MW)", "06-11", "06-17", "mw_24", True),
    ("25th Standard Week (3rd week of June)", "06-18", "06-24", "mw_25", False),
    ("4th week of June (26 week)", "06-25", "07-01", "mw_26", False),
    ("June 1st week (23MW)", "06-04", "06-10", "mw_23", False),
    ("25th Week, June", "06-18", "06-24", "mw_25", False),             # Udaipur
    ("First week of June", "06-01", "06-07", "phrase", False),
    ("1st to 2nd Week of June", "06-01", "06-14", "phrase", False),
    ("1st fortnight of June", "06-01", "06-15", "phrase", False),
    ("11th-20th June", "06-11", "06-20", "exact_days", False),
])
def test_onset(text, start, end, basis, conflict):
    from p3.onset_weeks import onset_dates
    s, e, b, c = onset_dates(text)
    assert (mmdd(s), mmdd(e), b, bool(c)) == (start, end, basis, conflict)


def test_kappa_ac1():
    from p3.score_labels import kappa_ac1
    S, C = "supported", "contradicted"
    assert kappa_ac1([(S, S)] * 9 + [(C, C)]) == (1.0, 1.0, 1.0)
    # a: 5 S + 5 C, b: 6 S + 4 C -> pe = (5*6 + 5*4)/100 = 0.5, po = 0.7, kappa = 0.4
    pairs = [(S, S)] * 4 + [(C, C)] * 3 + [(S, C)] * 1 + [(C, S)] * 2
    po, k, _ = kappa_ac1(pairs)
    assert round(po, 2) == 0.70 and round(k, 3) == 0.4
