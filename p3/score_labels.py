"""P3: agreement on returned labelling sheets (labelling guide v0.3.1, section 7).

    python -m p3.score_labels labels_pilot_A.csv labels_pilot_B.csv
    python -m p3.score_labels labels_main_P1.csv labels_main_L2.csv      # the 16 overlap claims

Two CSVs exported from the sheets (item_id,label,pdf_mismatch,labeller,labeller_type,...). Items are
matched by eval_id through labelling_key_P3_only.csv, so the main sheets (different item ids for the
same overlap claim) compare correctly. Prints raw agreement, Cohen's kappa, Gwet's AC1, the confusion
table, agreement by claim type, the claims P3 must adjudicate, and the 'Claim != PDF' ticks.
AI-assisted sheets are refused (guide: reported separately, never in kappa).
"""
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KEY = ROOT / "data/processed/eval/labelling_key_P3_only.csv"
LABELS = ["supported", "contradicted", "not_enough_evidence"]
SHORT = {"supported": "S", "contradicted": "C", "not_enough_evidence": "N"}


def load_key():
    return {r["item_id"]: r for r in csv.DictReader(open(KEY, encoding="utf-8"))}


def read_rows(path, key=None):
    """Rows of one returned sheet, checked: human only, known labels, item ids in the key."""
    key = key or load_key()
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    if any(r["labeller_type"] == "ai_assisted" for r in rows):
        raise SystemExit(f"{path}: AI-assisted labels; report separately, not used for agreement")
    bad = {r["label"] for r in rows if r["label"] and r["label"] not in LABELS}
    if bad:
        raise SystemExit(f"{path}: unknown labels {bad}")
    unknown = [r["item_id"] for r in rows if r["item_id"] not in key]
    if unknown:
        raise SystemExit(f"{path}: items not in the key: {unknown[:5]}")
    for r in rows:
        r["eval_id"] = key[r["item_id"]]["eval_id"]
    return rows


def read(path, key=None):
    """{eval_id: label}, {eval_ids ticked Claim != PDF}, {eval_id: item_id}, labeller name."""
    rows = read_rows(path, key)
    return ({r["eval_id"]: r["label"] for r in rows},
            {r["eval_id"] for r in rows if r.get("pdf_mismatch")},
            {r["eval_id"]: r["item_id"] for r in rows},
            rows[0]["labeller"] if rows else "?")


def kappa_ac1(pairs, labels=LABELS):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in labels) / n ** 2
    pi = {k: (ca[k] + cb[k]) / (2 * n) for k in labels}
    pe_g = sum(p * (1 - p) for p in pi.values()) / (len(labels) - 1)
    kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
    ac1 = (po - pe_g) / (1 - pe_g)
    return po, kappa, ac1


def main(a_path, b_path):
    key = load_key()
    ctype = {r["eval_id"]: r["claim_type"] for r in key.values()}
    (a, pa, ia, na), (b, pb, ib, nb) = read(a_path, key), read(b_path, key)
    both = sorted(e for e in a if e in b and a[e] and b[e])
    print(f"{na} vs {nb}: {len(both)} claims labelled by both; "
          f"blank: {na} {sum(1 for e in a if not a[e])}, {nb} {sum(1 for e in b if not b[e])}")
    if not both:
        return
    po, k, ac1 = kappa_ac1([(a[e], b[e]) for e in both])
    print(f"raw agreement {po:.1%}, Cohen's kappa {k:.2f}, Gwet's AC1 {ac1:.2f}"
          f"  (target kappa >= 0.70, or AC1 >= 0.80 with no systematic split)")
    print(f"confusion ({na} rows x {nb} cols):\n     " + "  ".join(SHORT[y] for y in LABELS))
    for x in LABELS:
        print(f"  {SHORT[x]}  " + "  ".join(f"{sum(1 for e in both if a[e] == x and b[e] == y):>1}" for y in LABELS))
    by_type = {}
    for e in both:
        by_type.setdefault(ctype[e], []).append(a[e] == b[e])
    print("agreement by type: " + ", ".join(f"{t} {sum(v)}/{len(v)}" for t, v in sorted(by_type.items())))
    print("disagreements (P3 adjudicates: python -m p3.adjudicate sheet ...): " +
          (", ".join(f"{e} ({ia[e]}/{ib[e]}) {SHORT[a[e]]}/{SHORT[b[e]]}" for e in both if a[e] != b[e]) or "none"))
    pm = sorted(pa | pb)
    if pm:
        print("'Claim != PDF' ticked (P3 checks the claim against the page): " +
              ", ".join(f"{e} ({'both' if e in pa and e in pb else na if e in pa else nb})" for e in pm))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
