# Person 3: status and hand-over (updated 3 Dec 2026)

Person 3 owns the claim extractor, the plan figures and the planted claims (work split p.3),
plus the report's Introduction and Related Work. Full history: `p3/WORKLOG.md`.

## Phase 3 (Dec 2026): sowing-window dataset, evaluation labels

| Task | State | Where |
|---|---|---|
| Sowing-window dataset v2.1 | Done: 380 rainfed Kharif windows (376 unique), 104 plans, 103 districts; 356 extracted + 24 missed windows added (team vote, 3 Dec) | `p3/verify_sowing.py` → `verified_sowing_claims.csv` (Drive) |
| Hand check against the PDF pages | 356/356 ok (P1 99, P3 257); the 24 added: pending (P1) | `DOCS/checklists/` |
| 50-claim human–human double check | 33/50 done (P1, 33/33 agree); 17 RJ/TS still need a second person | `check_double_check_33_Maharashtra_Karnataka.html` |
| Datasheet, Data section (Section 3) | Done for v2.1; TODOs for the two pending checks | `DOCS/dataset/DATASHEET.md`, `p3/report/data_section.tex` |
| Evaluation set (300 = 200 real + 100 planted) | Done (10 Nov) | `data/processed/eval/` (Drive) |
| Labelling guide and sheets | Guide v0.3.1 (P1 + L2 label, P3 adjudicates); pilot 40, main 88 + 88 | `labelling_guide_v0.3.1.md`, `p3/make_labelling.py` |
| Agreement, adjudication, final labels | Tools ready; waiting for the labels | `python -m p3.score_labels`, `python -m p3.adjudicate` |
| Eval-set and labelling text for the paper | Draft; agreement numbers to fill in | `p3/report/eval_set_section.tex` |
| P2 analysis on v2.1 | Rerun by P3 with P2's code (reproduces P2's 356 outputs exactly first) | `DOCS/P2_v2.1_380_2026-12-03.zip` |
| Release | Folder ready, upload after the pending checks | `DOCS/release_v2.1_draft/` |

Tests: `python -m pytest p3/tests` (92 pass).

## Phase 2 (Nov 2026)

## Done

| Task (work split) | Result | Where |
|---|---|---|
| Page text for all 105 plans | 3,321 pages, PyMuPDF, no OCR needed | `plan_text/` (Drive) |
| Claim extractor + format check + exact-quote check | Rule-based parser over the plan tables: 16,506 claims, each with page and word-for-word quote | `p3/claims/rules.py` → `claims_rules/` (Drive) |
| Pilot review, then spot-check | 30 plans not used during development, 300 claims: precision 93.0%, recall 89.7% (30 pages). Scored on the version before the fixes it led to, so those 30 plans are no longer held out. Labels made with AI assistance, not by hand | `review/claim_review_v2.xlsx` (Drive) |
| Plan figures | Every number a plan states about its district | `plan_figures.csv` (Drive) |
| Planted claims for all 105 | 595 planted errors with answer key, all catchable under decision rules v2; all 595 re-extracted from the planted copies | `planted_text/`, `claims_rules_planted/` (Drive) |
| crop_names.csv | 1,224 plan crop names mapped to crop-data names | `crop_names.csv` (Drive) |
| Report: Introduction and Related Work | LaTeX, IEEE template | `p3/report/` |
| LLM comparison | 9 held-out pages, rules vs Gemini 3.5 Flash (free tier) | `p3/compare_llm.py` → `review/llm_comparison.csv` |
| Hand-off to P4/P5 | Claims per district code with decision-rule tags, answer key with claim ids, draft 300-claim evaluation set (blind input for the agents + answer key for P5) | `p3/export.py`, `p3/evalset.py` → `data/processed/` (Drive) |

Tests: `python -m pytest p3/tests` (41 pass). Re-running the extractor from scratch gives byte-identical claims.

## What was planned but done differently

**The extractor does not use an LLM.** The work split planned one LLM call per page. That code
exists (`p3/claims/gemini.py`, `prompt.py`, `extract.py`) but was not used for the dataset:

- Free Gemini allowed about 20 requests a day; 3,321 pages would take about 166 days.
- The free lighter model skipped table rows. On the 9-page comparison, Gemini gave the same values
  as the rules wherever both found a fact, but returned only 3 of 33 rows on two drought tables
  and left the dates empty on a third page.
- No paid API was available to Person 3.

The rule-based parser is free, copies quotes exactly and cannot invent numbers. The paper says so.

**Spot-check labels are AI-assisted, not by hand.** The paper says "labelled with AI assistance".

## Independent check (8 Nov)

A separate AI reviewer with no access to this work's history re-checked the outputs.

- 40 random claims checked against the plan pages and images: 39 correct.
- Every number in this file, `data/processed/README.md` and the paper section recomputed: all
  matched the data at the time.
- Fixed after the review (full rebuild, all tests pass):
  - about 50 wrong sowing windows: "May 2nd – May 3rd" read as days instead of weeks (Hassan,
    Gondia, Mysore, Medak), "1-3rd week of Nov." read as week 3 only (Kota, Baran, Bundi),
    "to15th" with no space (Bagalkot, Ahmednagar, Latur), "15h June" (Amravati),
    "1st Nov. 20 th Nov" (Beed), Sangli's two sugarcane windows in one cell, Pali's
    "(Start)/(End)" rows read as four water regimes
  - 217 delayed-onset claims got the start date they were missing (Roman weeks "June IV week",
    "August -2nd week", "3rd week of` August")
  - Tumkur p12: rows labelled "Normal onset followed by 15-20 days dry spell ... Delay by 2
    weeks" are now dry-spell claims, and "dibbling Cowpea seeds" is no longer a crop change
  - measures no longer keep list numbers ("3.Resow")
  - answer key: 2 errors pointed at claims that were never changed (same value by chance); the
    matcher now ignores claims whose text equals the real plan's
  - Pali's split windows are no longer used for planted errors (683 -> 681)
- 10 Nov, decision rules v2 (P4): planted errors re-made so all are catchable (crops grown in the
  same state from 2010-11 on, kharif windows only): 681 -> 595. Claims get `check_status`
  (checkable 3,872 / nee_by_rule 951 / not_checkable 11,683), the answer key `expected_reason`.
  - evaluation set: shuffled so the eval id does not reveal planted claims, a blind file for the
    agents, no claim in both versions, planted items follow the same rule filter as real ones
  - paper: "an earlier version of the extractor reached 93.0% ...", crop statistics years
    corrected to 2000-2011, "nearly all from 2011-2012", "first" claim softened

## Not done

| Item | Why | Who / what is needed |
|---|---|---|
| LLM extraction of all plans | No free LLM with enough capacity | Someone with a GPU (Ollama, ~7B model) or a paid API. `extract.py` would need an Ollama client next to `gemini.py`; the checks and quote matching can be reused. Optional: the rule-based claims are complete without it |
| Sections 2.1.2 (irrigated) and 2.2 onward | Time | Parse the same way as 2.1.1 in `rules.py`. Mostly measures, which have no decision rule yet |
| Units the plans themselves get wrong: 82 production figures above 2,000 '000 t (e.g. Gulbarga sorghum 195,764), Haveri mango in ha labelled '000 ha; vegetable tables without units | Plan-side errors | Stated as limitations; P5's check 1 needs a sanity filter |
| 147 delayed-onset claims without a date | Jaipur and Dausa plans give none | Nothing to extract |
| `ref_year` keeps only the first year of a range ("2003 to 2008" -> 2003) | Small parser gap | Fix in `rules.py` if a check needs the full range |
| Tumkur p12 "Irrigated farming" / "Agrostology" rows inside the rainfed drought table | The plan puts them there; claims keep the farming situation | Filter by `farming_situation` if needed |
| A fresh accuracy review of the fixed extractor | The 30 review plans were used for fixing | Hand-check a new sample (ideally by a person) |
| crop_names.csv checked by Person 2 | Waiting on P2 | P2 |
| Fixes from Person 5's check 1 | No problems reported yet | P5 |
| Headline result in the Introduction | Waiting on P5's final numbers | P5, then one sentence in `p3/report/intro_related.tex` |
| Final evaluation set | Built for decision rules v2 (draft, 300 claims); the 200 real claims still need hand labels | Two people label them (team to decide who), then freeze |

## Decision rules

P3 raised the open questions (claims with no rule, rules ignoring the plan's own number, rabi
windows, crops with no recent data). P4 settled them in decision rules v2 on 10 Nov; the claim
files, answer key and evaluation set follow v2. Details: `data/processed/README.md`. Also there:
Gulbarga's plan covers Gulbarga + Yadgir, and Palghar repeats Thane.

## Rebuild everything

```
python -m p3.claims.rules --all && python -m p3.planted --all && python -m p3.claims.rules --planted --all
python -m p3.planted --verify && python -m p3.figures && python -m p3.crops
python -m p3.export --all && python -m p3.evalset
```
