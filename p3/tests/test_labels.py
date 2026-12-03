"""Labelling tools: main-sheet overlap pairs by eval_id; final labels need every disagreement adjudicated."""
import csv

import pytest

from p3 import adjudicate, score_labels

HEAD = "item_id,label,pdf_mismatch,labeller,labeller_type,notes,confidence,time_seconds".split(",")


def sheet(tmp_path, name, rows, who, kind="human"):
    p = tmp_path / name
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        w.writerows([[i, lab, "", who, kind, "", "", ""] for i, lab in rows])
    return str(p)


@pytest.fixture
def key():
    return score_labels.load_key()


def test_overlap_pairs_by_eval_id(tmp_path, key):
    # the same overlap claim has different item ids on the two main sheets
    p1 = {r["eval_id"]: i for i, r in key.items() if r["sheet"] == "main_P1" and r["kind"] == "overlap"}
    l2 = {r["eval_id"]: i for i, r in key.items() if r["sheet"] == "main_L2" and r["kind"] == "overlap"}
    assert len(p1) == len(l2) == 16 and set(p1) == set(l2) and all(p1[e] != l2[e] for e in p1)
    a = sheet(tmp_path, "a.csv", [(p1[e], "supported") for e in p1], "P1")
    b = sheet(tmp_path, "b.csv", [(l2[e], "supported") for e in l2], "L2")
    (la, *_), (lb, *_) = score_labels.read(a, key), score_labels.read(b, key)
    assert set(la) & set(lb) == set(p1)


def test_ai_assisted_refused(tmp_path, key):
    item = next(iter(key))
    with pytest.raises(SystemExit):
        score_labels.read(sheet(tmp_path, "ai.csv", [(item, "supported")], "X", "ai_assisted"), key)


def test_final_needs_adjudication(tmp_path, key, monkeypatch):
    monkeypatch.setattr(adjudicate, "FINAL", tmp_path / "final.csv")
    monkeypatch.setattr(adjudicate, "KEY300", tmp_path / "key300.csv")
    pilot = sorted(i for i, r in key.items() if r["sheet"] == "pilot")
    a = sheet(tmp_path, "a.csv", [(i, "supported") for i in pilot], "P1")
    b = sheet(tmp_path, "b.csv", [(pilot[0], "contradicted")] + [(i, "supported") for i in pilot[1:]], "L2")
    with pytest.raises(SystemExit):
        adjudicate.final([a, b], [])
    adj = tmp_path / "adj.csv"
    adj.write_text(f"eval_id,final_label,adjudication_note\n{key[pilot[0]]['eval_id']},contradicted,x\n", encoding="utf-8")
    adjudicate.final([a, b], [str(adj)])
    rows = list(csv.DictReader((tmp_path / "final.csv").open(encoding="utf-8")))
    assert len(rows) == 40 and sum(r["basis"] == "adjudicated" for r in rows) == 1
    assert not (tmp_path / "key300.csv").exists()  # only written once all 200 are labelled
