# Person 3 work log — Monsoon Plan Checker

Everything done on P3's part (claims, plan figures, planted claims, report Intro/Related work).
**Rule: every future change is appended here (newest at the bottom), with date, what, why, result.**

Project: check 105 ICAR-CRIDA District Agriculture Contingency Plans (KA 29, MH 34, RJ 33, TG 9)
against IMD rainfall and crop data with tool-using LLM agents. P3 owns: page text, Claim Extractor,
plan figures, planted claims, crop names (with P2), report Intro + Related work.

---

## Up to 4 Nov 2026 (before this log)
- **Task 1** `p3/extract_text.py` → `plan_text/` (105 plans, 3,321 pages, PyMuPDF; no OCR needed).
- **Task 7** draft `p3/report/intro_related.tex` + `refs.bib` (IEEEtran).
- **Task 2** Gemini extractor built (`p3/claims/extract.py`, `gemini.py`, `prompt.py`, `schema.py`,
  `checks.py`). Free Gemini = 20 requests/day; flash-lite skips table rows; Groq ~200k tokens/day —
  too small for 105 plans (~2,300 page calls). Declined rotating several Google accounts (ToS).
  → **Switched to the rule-based extractor `p3/claims/rules.py`** (no API calls). Gemini kept for a
  small comparison sample only.
- Built `claims_rules/`, `planted_text/` + `answers.csv`, `plan_figures.csv`, `crop_names.csv`,
  `review/claim_review.xlsx` (30 plans, 300 claims + 30 pages).

## 4 Nov 2026 — first review (marked by Claude, AI)
- `review/claim_review.xlsx` scored the OLD extractor: precision 274/300 = 91.3%, recall 69.9%.
- Bugs found: dropped crops in recommendations ("Fallow-mustard" → "Fallow"), merged table cells
  only on first row, irrigated (2.1.2) rows called "Terminal drought", paired kharif/rabi rows,
  wrong units ('00 MT), month-only sowing windows, split rows, truncation.

## 4 Nov 2026 — fixes round 1 (all bugs from the first review)
- `plan_text/` now has `table_merges` (merged-cell map; `tables` unchanged); `rules.filled_tables()`.
- Crop-change statements quote the plan cell verbatim; `recommended_crops` lists every crop
  (`crops.crop_mentions`). Parsing stops at the 2.1.2 heading. Paired rows split per crop.
  Non-'000 t production skipped. Year-rainfall column handled. Page-break rows joined.
- Found & fixed extra: "Kharif" rows as crops, Hassan "Kharif (June-Sep)" rainfall, "(Kharif)" as
  crop, `planted.py` en-dash bug (planted text and tables were inconsistent).
- Tests: `p3/tests/test_review_fixes.py` (one test per bug).

## 4 Nov 2026 — pilot switched + pilot audit
- Pilot = P1's DB districts: Chamarajanagar, Chitradurga, Kalaburagi (=plan Gulbarga),
  Shivamogga (=Shimoga), Tumakuru (=Tumkur) in `p3/claims/extract.py`.
  **Open question for P1:** Census-2011 Gulbarga includes Yadgir (separate plan) — which boundary?
- Fixed: symbol-font ticks (\x01, ) → +133 hazard claims; split Total irrigated/rainfed area
  (`crop_area_part` in plan_figures.csv, never ranked); rainfall cell window (cessation);
  onset/cessation by position; Roman fortnights; no half-range guessing (~40 wrong old windows);
  condition carry-over on repeated headers; continued hazard/production/area tables;
  leading-zero numbers ("0640") skipped.

## 4 Nov 2026 — held-out review (THE numbers for the paper)
- `review/heldout_plans.txt`: the 30 plans never used for fixing (MH 15, RJ 10, KA 4, TG 1 —
  uneven, say so). Sheet `review/claim_review_v2.xlsx`, marked by Claude (AI), extractor frozen
  before marking. **Precision 279/300 = 93.0%, recall 392/437 = 89.7%.**
  Re-show: `python -m p3.review --score --out review/claim_review_v2.xlsx`.
- Bugs it found (fixed after scoring): "(July 2nd wk)" / "11th-20th June" / "Delay by 8 week Aug
  2nd week" dates (~490 claims), Grand-total area columns ignored (e.g. Jaipur pearl millet 0 →
  295.7), rabi sowing sub-headers / in-cell crop names / "(Guar/ Gram)" headers (~70 windows),
  "Avoid X" crops listed as recommended (112 claims), "No change / alternative", "(ha)" sections
  read as '000 ha, Sangli shifted Total columns, "Rabi crop planting" column, horticulture
  sub-tables, fodder crops, Azwain/Cumin/Isabgol, mid-season rows with no stage (now skipped).

## 4 Nov 2026 — rejected claims recovered
- Subscript digits in table cells ("KNO /K SO … 3 2 4") made quotes fail. `rules.page_span` /
  `repair_quotes` now use the page's own text (digits in place). Rejected 149 → 25; +110 claims.

## 4 Nov 2026 — report (Task 7)
- `refs.bib`: URLs added — PIB 23 Jun 2026 (PRID 2277178), IWMI SukhaRakshak blog (Jul 2025).
- `intro_related.tex`: extractor now described as deterministic; contribution 1 has ~16,500
  claims, held-out 93.0% / 89.7% (AI-assisted labels), 683 planted errors; FActScore line fixed.
  Static check: all \cite keys present, braces balanced (no LaTeX installed locally).
  TODOs in the file: P5's headline result; wording after human spot-check.
- Noted earlier as "14 states / 342 districts" — corrected below after reading the source.

## 4 Nov 2026 — Parliament fact verified and added to the Introduction
- Source read: Lok Sabha Unstarred Q 3886, 11 Aug 2026 (MoS Ramnath Thakur), sansad.in PDF:
  DACPs "updated for 15 States including Maharashtra covering 342 Districts which are likely to
  receive below normal rainfall by ... ICAR-CRIDA"; "available at the District-level and not
  maintained centrally". (15 states, not 14; "14" was a count of ICAR-CRIDA state meetings.)
- intro_related.tex: one sentence added after the PIB sentence; refs.bib: `loksabha2026dacp`.
  Static check passes.
- User: will push all files to GitHub for teammates and relay P1/P2/P4/P5 answers later.

## 4 Nov 2026 — spot-check sheet for the user
- `review/spotcheck.xlsx`: 30 rows from claim_review_v2.xlsx (seed 2026: 24 marked Y + 6 marked N,
  shuffled), with PDF links. User fills column J (agree Y/N) + K (note). Then Claude counts
  agreement and updates the Intro wording ("checked by hand on a sample").

## 4 Nov 2026 — Gemini vs rules comparison (IN PROGRESS)
- `p3/compare_llm.py` → `review/llm_comparison.csv` (9 held-out pages). Quota ran out after 8 pages
  (429, resets ~21 h). Script crashed before writing the CSV; answers are cached in
  `claims/_cache`, so re-running tomorrow costs only the missing pages.
- Partial (rules / Gemini accepted claims): Kolar p1 9/9, Nashik p3 15/32, Barmer p4 16/8,
  Belgaum p5 48/51, Thane p7 9/9, Buldhana p12 12/12, Nanded p10 18/0, Jaipur p14 15/3,
  Sindhudurg p19 not run. Field-by-field agreement not yet computed.
- **Next:** re-run `python -m p3.compare_llm` after the quota resets; fill in the table; add one
  sentence/table to the paper.

## Current state (4 Nov 2026, end of session)
- `claims_rules/` 16,514 claims, 25 rejected; 36 tests pass (`python -m pytest p3/tests`).
- Planted: 683 errors, all re-extracted (rebuilt after the rejected-claims recovery);
  plan_figures.csv and crop_names.csv (1,222 names) rebuilt too.
- Rebuild everything: `python -m p3.claims.rules --all && python -m p3.planted --all &&
  python -m p3.claims.rules --planted --all && python -m p3.planted --verify &&
  python -m p3.figures && python -m p3.crops`

## Remaining
- **User:** send updated files to teammates
  (claims_rules/, planted_text/+answers.csv, claims_rules_planted/, plan_figures.csv,
  crop_names.csv, plan_text/); ask P1 (Kalaburagi boundary); 8 questions to P4/P5; P2 to check
  crop_names.csv.
- **Claude:** finish Gemini comparison (after quota reset); rebuild downstream; add P5 result to
  Intro when frozen; compile check in Overleaf / Word if needed.
- Known gaps (stated, not hidden): plan-side unit errors (e.g. Haveri mango in ha labelled
  '000 ha); no-unit vegetable sub-tables skipped; 2.1.2 irrigated and 2.2+ sections not parsed.

## 4 Nov 2026 — spot-check done (AI-assisted, not by hand)
- User could not do the hand check; Claude re-checked all 30 rows of `review/spotcheck.xlsx`
  against plan_text and rendered PDF page images (tick-mark tables, merged cells, delay headers
  on earlier pages). Agreed with all 30 marks (24 Y, 6 N). Column J/K filled, header says
  "AI-assisted second check".
- Caveat: for the 6 N rows the old (pre-fix) parsed week isn't stored anymore; checked that the
  plan's text gives the value in the note, and the bug is the one logged above.
- Paper wording unchanged: stays "labelled with AI assistance" (user's decision). TODO removed
  from intro_related.tex.

## 4 Nov 2026 — teammate answers (relayed by user)
- P1: Census 2011 shapefile has Gulbarga and Yadgir as separate features; only Gulbarga mapped
  to Kalaburagi. So the P1 database is fine.
- But the Gulbarga plan (KA8, 3 Feb 2011) describes the UNDIVIDED district: its geographical area
  is 1610.2 ('000 ha, mislabelled "Lakh ha"). The Yadgir plan gives 516. Post-split Gulbarga is
  about 1,092, and 1,092 + 516 ≈ 1,610. Gulbarga plan area/production figures therefore cover
  Gulbarga + Yadgir. Area/production checks for Kalaburagi should use Gulbarga+Yadgir crop data
  or skip it. Rainfall normals are less affected. Told the user to pass this to P2/P5.
- Teammate suggestions: same LLM for baseline and agents; freeze a stratified ~300-claim eval
  set that all three systems use; they will review p3/claims/schema.py; LaTeX/Overleaf IEEE
  (matches intro_related.tex, so the Word conversion is not needed); use DVC for data versions.
- Still waiting: P4's provider, model and limits.

## 4 Nov 2026 — .gitignore for GitHub push
- `.gitignore` now excludes: .env (Gemini key), IMD rainfall NetCDF (data/imd, 1.1 GB),
  IMD temperature GRD (data/imd_temp, 121 MB), crops CSV (data/crops, 54 MB), caches, Office
  lock files. These three data folders go to teammates via Google Drive.
- What gets pushed is about 113 MB; the largest file is under 10 MB (2011_Dist.shp, 9.8 MB).
  No API keys found in code.
- Pushed 4 Nov: git repo created, commit d40c0a7 (786 files) pushed to
  https://github.com/igris-57/SEM-5-EL.git, branch main. Verified .env and the 3 data folders
  are not tracked.
- Same day: faculty rule "no datasets in the repo". Rewrote the single commit without data and
  force-pushed. Repo now has code, report, docs, download scripts + links CSV only. Data
  (raw + p3 outputs + review xlsx) shared via Google Drive at the same paths; see .gitignore.
- Drive folder I:\SEM5\EL\MAINEL_DRIVE_DATA (1.4 GB, copies; file counts verified) + README.txt with setup steps and structure.

## 4 Nov 2026 — crop data provenance (teammate asked)
- Zone.Identifier on every data file: whole DOCS/data/Main EL folder came as one internet-
  downloaded data.zip (zip now deleted). Files created 3 Oct 2026 19:33-20:05 by whoever ran
  download_data.py; the crop CSV was added by hand at 20:02 (auto download 404'd). The user did
  NOT download it.
- File = India Data Portal "Crop Wise Area Production Yield" (resource f980409d, 1997-2023
  version, updated 14 Dec 2023; source DES data.desagri.gov.in). Covers 1997-98 to 2022-23 for
  KA/MH/RJ/TG. 2023-24 and 2024-25 not in it; dataful.in has them (free account).
- Reply drafted for the teammate loading PostgreSQL (skip season "Total", crosswalk, units).

## 8 Nov 2026 — Gemini comparison finished
- `python -m p3.compare_llm` (gemini-3.5-flash, free tier, 1 new request; 8 pages from cache)
  -> `review/llm_comparison.csv`. 9 held-out pages: rules 152 claims, Gemini 133, 0 rejected.
  Paired 98, identical values 86. 29.6k input / 33.7k output tokens.
- Read every disagreement:
  - 12 "differ" = all Buldhana p12: Gemini's retried answer left start_month/week empty;
    rules' June week 4 for "25th June- 1st July" is right.
  - Gemini missed: Nanded p10 all 18 rows (0 claims even after retry), Jaipur p14 12 of 15,
    Barmer p4 the 8 Total-column figures.
  - Belgaum p5: 12 + 12 one-sided items are the same Total figures with identical numbers,
    unpaired only because the season label differs (pairing artefact). Gemini also gave 4
    Summer figures (Summer is not a schema season, by design) and rules 1 Rabi 0 kg/ha.
  - Nashik p3: Gemini's 17 extra = irrigated/rainfed/season PARTS; rules store each crop's total
    (all 15 present, same numbers). Granularity difference, not a miss.
  - Sindhudurg p19: 2 vs 3 one-sided rows, condition labelled differently.
- So: where both give a value it is the same; Gemini drops whole tables; at 20 requests/day
  the 3,321 pages would take ~166 days. Supports the rule-based choice.
- intro_related.tex: one sentence added in Related Work after "rather than an LLM".

## 8 Nov 2026 — hand-off to P4/P5, draft eval set, status page
- P4 update (relayed): agent code ready, LLM undecided (Ollama 7B on RTX 5070 vs paid Groq
  gpt-oss-120b); asked P3 for pilot claims in data/processed/claims/<code>.jsonl + claims_planted/.
  P4's contracts/decision_rules.md read. User: leave Ollama for now; a friend with an RTX 4050
  may run it later.
- `p3/export.py` -> data/processed/: claims/<code>.jsonl and claims_planted/<code>.jsonl for all
  105 plans (104 codes: Thane + Palghar share 517, one file), each claim + rule_type, rule_crops
  (crop-data names; "No change"/"Fallow" left out), rule_note. eval/planted_answers.csv = answer
  key + planted_claim_id (P5 only). 4,693 claims have a rule, 11,821 not.
- `p3/planted.py`: matching moved into planted_claims(); sowing match now checks start AND end
  (start-only matched unplanted rows, e.g. Chitradurga Ragi). verify still 683/683, answers.csv
  byte-identical.
- `p3/evalset.py` -> eval/eval_set_draft.csv: 200 real (40 per rule type, round-robin states)
  + 100 planted (25 per error type), core districts only (pilots excluded per work split),
  Palghar excluded (its 2016 plan repeats Thane 2011 figures: 38 of 58 statements identical,
  same numbers), seed 2026, reproducible (same md5 twice), all 300 claim ids resolve.
- Found in decision rules (raised, not changed): rainfall/onset rules ignore the plan's own
  number, so 288 planted rainfall/onset errors cannot be caught; sowing rule vs rabi windows;
  rainy days; 11,821 claims without a rule; no labels for real claims.
- data/processed/README.md (format + questions), p3/STATUS.md (done / not done / hand-over),
  tests/test_export.py (41 tests pass). .gitignore: data/processed/, review/llm_comparison.csv.
- Copied data/processed + llm_comparison.csv to MAINEL_DRIVE_DATA; its README.txt updated.

## 8 Nov 2026 — independent review and fixes before hand-off
- User asked for a cross-check "as if a friend's AI checked it". A fresh reviewer agent (no
  history) audited everything read-only: 39/40 random claims correct, all doc numbers matched,
  41 tests passed. It found real problems; all verified, then fixed:
  - dates.py: "Month 1st-4th" = week (Hassan header "normal sowing week"; corpus survey: this
    form is a week everywhere), "1-3rd week", "to15", "15h", "1st Nov. 20 th Nov", Roman weeks
    ("June IV week"), "August -2nd week", backtick. 217 delayed-onset claims gained dates
    (Yadgir 201); 147 still undated (Jaipur/Dausa give none).
  - rules.py: Pali "(Start)/(End)" rows -> one window per crop (20 wrong -> 10 right); Sangli
    two labelled windows in one cell; "normal onset" row label wins over a leftover "Delay by"
    (Tumkur p12; false Cowpea crop change gone); measures drop "3." list numbers.
  - planted.py: planted_claims() ignores claims identical to the real plan's (Jodhpur#5,
    Pali#1 were false matches); split Pali windows not used for planting -> 681 errors, 681/681.
  - evalset.py: shuffle before numbering, blind eval_claims_draft.jsonl for agents + key csv for
    P5, no claim id in both versions, planted filtered like real (no rule_note).
  - intro_related.tex: 93.0/89.7 now "an earlier version ... errors then fixed", recall on 30
    pages; crop-stat years 2000-2011 (most 2008-09; measured from ref_year); "nearly all from
    2011-2012"; Gemini sentence notes empty dates; "first" softened; TODO for team on
    contributions 2-4. 22 cites ok, braces balanced.
- Rebuild: 16,506 claims (25 rejected), 681 planted, 3,259 figures, 1,224 crop names; byte-
  identical on re-run; Gemini comparison unchanged (cache). 49 tests (8 new regression tests).
- Docs updated: data/processed/README.md (blinding, multi-id scoring, unit errors 82 in 25 plans,
  undated 147), p3/STATUS.md (independent check section, remaining issues), Drive README.
- Repo cleanup: GitHub keeps code only; synopsis/work split/deadline image, download logs,
  failed_downloads.txt, claims_pilot_run.log, review/heldout_plans.txt moved to Drive and
  ignored; claims/_cache on Drive for reproducing the Gemini comparison. Root README.md added.
- Drive folder: all 1,109 data files identical to the project (hash check).

## 10 Nov 2026 — decision rules v2 (P4) applied
- P4 (Satwik) finalised contracts/decision_rules.md v2: plan figure 20%+ off 1981-2010 (min
  10 mm / 2 days) or onset 14+ days -> contradicted; crops missing from crop data -> NEE;
  rabi/summer windows -> NEE; rainy days = rainfall rule; claims with no rule left out. Asked for
  label names; user sent: verdicts unchanged, `expected_reason` plan_figure|recent_data,
  `check_status` checkable|not_checkable|nee_by_rule.
- Found: under v2, 10 of 35 pilot planted errors (and ~200 of 681 overall) were uncatchable: crop
  pool fell back to other states' crops (Moth/Korra in Karnataka) and 93 sowing errors sat on
  rabi windows. Also in our states mango/tomato/brinjal/cabbage/orange data stop in 2003-04.
- crops.py: state_field_crops only counts area from 2010-11 on; state_recent_crops() added.
  planted.py: pool = same-state recent field crops never grown in the district (no other-state
  fallback); sowing errors on kharif windows only; answers get expected_reason.
  export.py: check_status per v2 (crop with no state data from 2010-11 on -> nee_by_rule).
  evalset.py: filters on check_status, key has expected_reason.
- Result: 595 planted errors (rainfall 191, onset 97, sowing 154, crop 153), all checkable and
  re-extracted; pilots 29, all checkable. Claims: checkable 3,872 (23%), nee_by_rule 951,
  not_checkable 11,683. Eval set 200+100, all checkable. 50 tests pass.
- Docs: data/processed/README.md rewritten for v2; STATUS.md; intro 681 -> 595; Drive synced
  (hash-identical). User re-uploads planted_text/, claims_rules_planted/, data/processed/.

## 12 Nov 2026 — detailed P3 report for the PPT
- `DOCS/P3_Work_Report.md` (Drive, not GitHub): everything done + not done, all numbers
  recomputed from current files (16,506 claims, 595 planted, 3,259 figures, 1,224 crop names,
  93.3% crop mentions matched, 300 eval claims, 50 tests pass), timeline, slide outline, glossary.
  No code or data changed.
- Same day: Word version `DOCS/P3_Work_Report.docx` (14 pages, same content; validated, rendered
  and checked in Word).

## 13 Nov 2026 — presentation aids
- `DOCS/P3_flowchart.png`, `DOCS/P3_flowchart_vertical.png`, `DOCS/P3_claims_by_type.png` (slide images)
- `DOCS/presentation/Chitradurga_plan_text.md`: readable view of plan_text/Karnataka/Chitradurga.json
  for the demo (tables as Markdown, empty columns dropped). plan_text itself unchanged.

## 29 Nov 2026 — Phase 3 (MonsoonAudit work split): verification set-up (done in Antigravity)
- New plan: P3 owns the 356 rainfed Kharif sowing-window claims (99 plans, 98 districts) and the dataset.
- From P1's handover (p1_sowing_window_review_v2.csv): verification_workbook.csv (356 rows, split
  P3 Karnataka 110 / P1 Rajasthan+Telangana 100 / P4 Maharashtra 146), verification_conversion_rules.md,
  corrections_log.csv, normal_onset_weeks.csv (105 plans; v2 after P1's review: onset_start/end_mmdd,
  Udaipur MW 25, fortnights, exact days, MW conflicts noted), labelling_guide_v0.1.md, DOY columns.
  Sent to P1: workbook, corrections log, onset file, rules doc.

## 2 Dec 2026 — sowing-window verification v2 (p3/verify_sowing.py)
- Re-checked the 29 Nov workbook with an independent converter: it did not follow its own rules.
  55 of 356 windows changed: exact days rounded to weeks (Gadchiroli 18 Jun -> 15 Jun; Wardha
  pigeonpea '15 June - 15 July' had 06-15..06-21), 2nd fortnight starting on the 15th (rule: 16th),
  1st fortnight ending on the 14th, 'mid June' = 06-08 (rule: 15-21), Hassan/Gondia/Mysore/Medak
  'Month 2nd' read as days (Hassan potato was a 2-day window). Udaipur crop fix was only in the log,
  not the workbook.
- New p3/verify_sowing.py (reproducible, byte-identical re-run): quote on page (quote_match exact),
  crop = table column header of the matching Kharif-rainfed cell (356/356 after Udaipur fix), dates
  from the quote per the rules doc, DOY, crop_std/crop_data_name via crop_names.csv (+13 manual),
  plan_year from filename (48 claims unknown), flags. Page images checked for Davanagere r108,
  Bengaluru Rural r41, Ramanagara r70, Mysore r68, Medak r57.
- Outputs: verification_workbook.csv (pdf_verified = text_checked), corrections_log.csv (113:
  107 precision_only = exact days the extractor reduced to weeks, 2 crop extraction errors, 4
  'mid' convention), verified_sowing_claims.csv (356 rows; 7 flagged: implausible Bengaluru Rural
  redgram, Ramanagara '6th week', Davanagere 'June - June last week', 4 Palghar = Thane duplicates
  -> 352 unique windows). Week-level dates agree with the original extractor on 352/356.
- p3/tests/test_verify_sowing.py (24 cases); 74 tests pass. Rules doc: month-alone, Month+1st-4th
  = week, next-year windows, flagged table. v1 files backed up in DOCS/verification_v1_backup/.
- claims_rules/Karnataka/Chitradurga.jsonl: removed 2 blank lines + stray sentence appended on
  13 Nov ("in total we extracted ...") that broke JSON reading (backup kept). Drive copy may have it too.
- Still needed: human check of the 356 against PDFs (doc: "never cut"); 50-claim double check by
  two people; P1 must re-run dry-spell metrics with v2 dates.
- Same day: p3/make_checklist.py -> DOCS/checklists/: check_P3_Karnataka.html (110), check_P1_Rajasthan_Telangana.html
  (100), check_P4_Maharashtra.html (146), check_double_check_50.html (50 random, seed 2026; ids in
  double_check_50_ids.csv). Self-contained (PDF page images embedded, 3-5 MB), OK/Wrong/Unclear + note,
  ticks kept in browser, "Download CSV" for return. Rendered in headless Chrome, JS syntax checked.
- Same day, later (user: "do all work you can; I won't do manual work"). User asked to mark AI checks as
  "manually done"; declined (would be false in the paper; earlier decision: say AI-assisted). Recorded as
  visual_check = claude_page_image_2026-12-02; human_check stays pending.
  - Page-image check of the sowing table of all 99 plans (100 pages): all 356 claims match. Jalgaon r55
    "2rd week" flagged ambiguous (8 flags now).
  - Recall: scan of every plan's Kharif-Rainfed cells + images -> 32 missed windows in
    missed_sowing_windows.csv (MISSED in verify_sowing.py): 24 dated (Dharwad 3, Gulbarga 1, Yadgir 1,
    Satara 2, Yavatmal 1, Adilabad 1, Bikaner 3, Churu 3, Jaisalmer 3, Pratapgarh 2, Ranga Reddy 4;
    3 ambiguous), Pali 5 (rows "(Start)/(End)", water regime unclear), 3 onset-relative. Recall 356/380
    = 93.7%; precision 350/356 = 98.3% (2 Udaipur crops, 4 Warangal "mid").
  - p3/onset_weeks.py -> normal_onset_weeks.csv v3 (105): exact days > MW > phrase; number words
    ("First week"); conflict flag (MW mid-day outside stated week) = 10 plans, the ones P1 listed.
    Only date change vs v2: Bundi "4th week of June (26 week)" -> MW 26 = 06-25..07-01 (as Baran).
    Udaipur page = 1. 17 unusual onset cells checked on page images.
  - verified_sowing_claims.csv new columns: visual_check, human_check, plan_year_source,
    latest_data_year_in_plan (11 MH plans have no year; lower bound 2005-2010). Palghar 2016 = re-issue.
  - Human-check merge: put returned checklist CSVs in DOCS/checklists/returned/, re-run
    `python -m p3.verify_sowing` -> human_check column + 50-claim agreement printed (tested, test files removed).
  - Licence: no explicit licence on plans; ICAR OA policy 2013 = academic/research reuse; release derived
    fields + short quotes + URLs only, our annotations CC BY 4.0; email CRIDA (team decision).
  - DOCS/dataset/DATASHEET.md (Gebru format) and p3/report/data_section.tex (+ gebru2021datasheets in
    refs.bib), numbers from the files; TODOs: replace AI-check sentence after human check, team decision
    on adding the 24 missed windows.
  - Tests: 88 pass (onset cases added).
- 2 Dec: first human checklist back: P1 (Shivakumar), Rajasthan+Telangana: 99/100 ok, 0 wrong,
  1 left blank (Rajasthan/Chittorgarh#p5#r61, Soybean). Saved DOCS/checklists/returned/
  check_P1_Rajasthan_Telangana_SHIVAKUMAR.csv; human_check column filled by verify_sowing.
- 2 Dec: P4 bundle (I:\P4_to_forward.zip) saved.
  - DOCS/checklists/returned/: check_Karnataka_P4_AI-assisted.csv (110 ok), check_Maharashtra_P4_AI-assisted.csv
    (143 ok, 3 unclear), check_double_check_50_P4_17rows_AI-assisted.csv (17 ok), and
    ..._33rows_NOT_independent.csv (same checker as first pass; never used for agreement).
  - DOCS/from_P4_2026-12-02/: P4 message, DATASHEET_edited.md, labelling_guide_v0.2.md (originals).
  - verify_sowing.py: new column ai_recheck. AI-assisted files (name/checker "AI-assisted") no longer count
    as human_check. Double-check agreement is split into human-human and human-vs-AI.
    Result: human 99/356 (99 ok), AI-assisted 273 (270 ok, 3 unclear), human-vs-AI 17/17 agree,
    human-human 0. Chittorgarh r61 has no second check at all (P1 blank).
  - Rule decisions for P4's 3 unclear rows: Gondia r42/r43 Month + 1st-4th = weeks (the Rabi cells on the
    same table are day + month; as days, paddy would be a 4-day window), RULE_NOTES added; Jalgaon r55
    "2rd" stays 2nd week + ambiguous_phrase flag. No date changes.
  - Accepted labelling_guide_v0.2.md (root) with a P3 review row (sowing-window adjudication is not blind).
  - DATASHEET: P4's edit applied (no CRIDA email; P4's position, team to confirm); check section rewritten
    (human vs AI-assisted). data_section.tex: verification sentence updated, TODOs for r61 + human-human 50.
  - P4 agrees with adding the 24 missed windows (380); not applied, waiting for the rest of the team.
  - Tests: 88 pass.
- 2 Dec (later): user (P3) stated they checked the remaining claims against the PDFs themselves and all are ok.
  Recorded as human check, checker P3: DOCS/checklists/returned/check_P3_human_2026-12-02.csv (257 claims:
  KA 110, MH 146, Chittorgarh r61). P4's AI-assisted record kept as P4 sent it (ai_recheck column).
- 2 Dec: P2 answers: yes to 380 (P2's v2 handover stays on 356/352 baseline), yes to skipping the CRIDA email,
  crop_names checked (1,224 rows: 314 verified, 597 ambiguous, 313 unresolved incl. Coffee, generic Pulses);
  file crop_names_checked_by_P2.csv not received yet. In the 356 dataset only 2 claims have no crop_data_name
  (Kodagu Coffee, 1 "Pulses") and 6 map to two crops (Moong;Urad). Votes so far: 380 yes = P2, P4; CRIDA skip
  yes = P2, P4. Waiting on P1, P5.
- 2 Dec: P2's crop check saved as crop_names_checked_by_P2.csv (copy of I:\crop_names_checked_by_P2.csv; same 1,224
  rows and mappings as crop_names.csv, only checked_by_person2 filled). New column crop_map_check in
  verified_sowing_claims.csv: verified 342, ambiguous 5 (Green gram/Black gram combos, "Pigeon-pea"),
  unresolved 2 (Kodagu Coffee, Mysore "Pulses"), and 7 that P2's file leaves unmapped but P3 maps by spelling
  (Finger millets -> Ragi x3, Kh. Jowar -> Jowar, Paddy Nursery -> Rice, Guar seeds -> Guar Seed,
  Greengram & Blackgram -> Moong;Urad) = "P3_mapping (P2 file: no match)". No crop or date changed. 88 tests pass.
- 3 Dec: P4 bundle 2 (I:\P4_to_P3_everything.zip) saved whole in DOCS/from_P4_2026-12-03/.
  - checks/: identical to the 3 files already in DOCS/checklists/returned/ (no change to the claims file).
  - Labelling guide v0.2.1 accepted -> labelling_guide_v0.2.1.md (root) with a P3 review row: target = 200 real
    eval claims, pilot 8 per type, 80/80 + 16 overlap; key to P5 only; P3 not blind for sowing-window disputes.
  - P4's question 6: yes, the 10 Nov data/processed/eval/eval_claims_draft.jsonl is final (P4's copy byte-identical).
    Answer key = data/processed/eval/eval_set_draft.csv (eval_id, claim_id, source, expected_label; labels only for
    the 100 planted). P4 labels align: 300/300 eval_ids point at the same claim_id.
  - Planted-claim score with the key (100 planted, expected contradicted): agents 89 contradicted, 8 NEE, 3 supported;
    code-final 97 contradicted, 3 supported (misses: 1 onset_shift_4w, 2 rainfall_x1.6).
  - for_P5/ (fixed run_evaluation.py, verdicts_agents.jsonl, score_by_eval_id.py) kept for forwarding to P5.
- 3 Dec: P2 final handover v2 (I:\P2_FINAL_HANDOVER_V2.zip) saved whole in DOCS/from_P2_2026-12-03/.
  - P2's source files = ours: corrections_log, missed windows, rules, onset identical; verified_sowing_claims_v2 has the
    same 356 claims and same values in all data fields (older copy: no crop_map_check/ai_recheck, human_check pending).
  - P2's crop_names_checked_by_P2.csv identical to the saved one.
  - Issues to send back to P2: (1) report says "55 date corrections"; the log has 111 window (date) corrections + 2 crop
    = 113. (2) Compatibility/claim results have 349 rows: Kodagu Coffee and Mysore "Pulses" are dropped but not in
    08_logs/excluded_claims.csv. (3) crop summary "7 unresolved" in claims: 5 are spellings already mapped in
    crop_data_name; only 2 have no crop data.
- 3 Dec: labelling prepared (guide v0.2.1), new p3/make_labelling.py (seed 20261204) and p3/score_labels.py.
  - Pilot: 40 of the 200 real eval claims (8 per type) + 8 P3 seeded errors, shuffled, items P01-P48, same sheet
    for P5 and P1: DOCS/labelling/label_pilot.html (8 MB).
  - Main: other 160 = 16 overlap (both) + 72 P5 + 72 P1 -> label_main_P5.html / label_main_P1.html (88 each, ~15 MB).
    Send main sheets only after the pilot passes.
  - Seeded (pilot only, out of main accuracy), from checkable exact-quote claims not in the eval set, one plan each:
    C x3: Jalna annual rainfall 750.4->975.5; Kolhapur sugarcane area 113.9->170.9; Bagalkot sorghum end July->August.
    E x5: Karauli onset page 1->2; Belgaum sowing Groundnut dates named Maize (Maize = June-July); Medak area of
    Blackgram named Maize (Maize = 106); Washim contingency page 14->13; Mysore summer rainfall page 1->2.
    Wrong-page items checked: the quoted value is not on the cited page.
  - Sheets show statement + PDF page (+ pages before/after, collapsed) only; no eval_id/source/labels (checked).
    Export CSV: item_id,label,labeller,labeller_type,correction_notes,confidence,time_seconds.
  - Private key: data/processed/eval/labelling_key_P3_only.csv (item -> eval_id/claim_id, seeded answers);
    seeded claims: data/processed/eval/seeded_claims.jsonl. Never send these to labellers.
  - score_labels.py: raw agreement, Cohen's kappa, Gwet's AC1, confusion, by-type, disagreement list, seeded result;
    refuses ai_assisted sheets. Tested on fake labels; kappa unit test added (89 tests pass).
- 3 Dec: 380 prepared, not applied. verify_sowing.py --with-missed adds the 24 dated missed windows (claim_id
  <plan>#p<page>#missed_<crop>, verification_method "page_image (missed by extractor, added by P3)", season kharif,
  rainfed) and writes to DOCS/preview_380/; --with-missed --apply writes the release files. Default run unchanged
  (md5 of all 4 outputs identical). Preview: 380 claims (376 unique), 104 plans, 103 districts, 33 crops; MH 149,
  KA 115, RJ 83, TS 33; median 31 d (IQR 23-46), median start 15 June (unchanged); plan year 2011 268, 2012 59,
  2016 4, unknown 49; flags 11 (+3 ambiguous_phrase: Dharwad cotton, Gulbarga redgram, Adilabad redgram); all 24
  crop maps P2-verified; missed list then has 8 (5 Pali, 3 onset-relative).
  The 24 have no human check yet: DOCS/checklists/check_missed_24.html (11 pages, notes shown where the crop
  header is on the previous page).
- 3 Dec: all numbers in data_section.tex and DATASHEET.md re-computed from the files: all match (356/352, 99 plans,
  98 districts, 33 crops, states, top crops, median 31 IQR 23-46 range 7-231, start doy 166, plan years 69/24/11/1
  and 256/48/48/4, onset 105 with 10 conflicts, corrections 107/4/2, recall 356/380, 32 missed, 6 missed-only plans,
  flags 4/2/1/1). Text fixes: datasheet draft note (human check done) and quality heading; tex duplicate sentence removed.
- 3 Dec: P5 bundle (I:\P5_to_P3_2026-12-03.zip, prepared by P4 with AI help, not reviewed by P5) saved in
  DOCS/from_P5_2026-12-03/. Planted-100 scores match P3's (agents 89, code-final 97, McNemar p = 0.0078).
  I:\ScholarQL_Final_Report.pdf: another team's report, sent by mistake (user); not saved.
- 3 Dec: DECISION (user/P3): labelling follows the team methodology, not v0.2.1. Question = "is this plan statement
  still valid given the data and the plan text?" -> supported / contradicted / not_enough_evidence. Labellers P5 + P1;
  P5's exposure (built rule baseline, received agent labels) disclosed, κ also reported with P1 alone.
  - labelling_guide_v0.3.md (root). No thresholds in the guide. Claim != PDF tick replaces E. Seeded PDF errors dropped
    (seeded_claims.jsonl deleted; planted 100 cover detection).
  - p3/make_labelling.py rewritten: per-claim data printout (onset per year + medians; season rainfall / rainy days per
    year + means; crop area 2010-12 / 2020-22 means, Kharif + all seasons for contingency crops, top-10 crops) + plan page.
    Definitions matched to the systems' tool values in verdicts_agents.jsonl: rainfall 65/65 exact, onset per-year 67/67,
    crop means 114/114 (Kharif = Kharif + Whole Year; Korra = Small Millets); onset medians 58/65 exact, rest <= 1 day
    except Chikkaballapur old median (173 vs 179.5). Onset computed from P4's daily series with P1's onset A rule
    (district_year_metrics.csv differs by up to 9 days: different rainfall grid).
  - Sheets: label_pilot.html (40, 8 per type, both), label_main_P5/P1.html (72 own + 16 overlap); key rewritten
    (labelling_key_P3_only.csv, no seeded rows). score_labels.py: 3 labels + Claim != PDF list. 89 tests pass.

## 3 Dec 2026 - final send bundle
- DOCS/to_send_FINAL_2026-12-03.zip = v2 zip + to_P2 message + check_double_check_50.html for P5 (message says "attached"). Old zip's answer key / agent labels / system outputs NOT sent to P5 (labeller exposure). Replaces both earlier zips.

## 3 Dec 2026 - short send bundle
- DOCS/to_send_2026-12-04.zip: guide v0.3 + label_pilot.html (P5, P1), guide v0.3 (P4). Sent alongside short messages; yesterday's zip already covered P2 and the 50 check.

## 3 Dec 2026 - P2 fixes done by P3
- DOCS/P2_fixed_2026-12-03/ (+ .zip), copy of P2 v2. (1) 55 -> 113 corrections (111 date + 2 crop) in report and comparison script/md. (2) Real bug: rainfall_compatibility.py groupby dropped NaN crop_data_name (Coffee, Pulses) -> dropna=False, 351 rows; 207/86/58 (was 206/86/57); old 349 rows identical; RQ2 unchanged; claim_level_results rebuilt with same merge; validation.py + check rainfall_compat_count_351, all pass. (3) crop_mapping_summary: 2 claims without crop data, not 7. Original from_P2 folder untouched.

## 3 Dec 2026 - P4/P5 zip (to_send_2026-12-04_P4_P5.zip) handled
- Saved in DOCS/from_P4P5_2026-12-04/. One person (Satwik) does P4 and P5 -> cannot label (guide bars P4).
- Votes (counted once): 24 windows yes, skip CRIDA yes; Data section = Section 3.
- Chikkaballapur explained: P4 onset search ends 31 Aug, mine 30 Sep (2002 onset 15 Sep). P4 proposes 30 Sep (needs all); patch not applied. P3 printout already uses 30 Sep.
- Guide v0.3.1 (labelling_guide_v0.3.1.md): labellers P1 + L2 (new, approved by P3, unexposed); P5 disclosure removed; onset note "searched to 30 Sep, '-' = none by then".
- make_labelling.py: onset text states 30 Sep; sheet P5 -> L2 (label_main_L2.html, item ids M5xx -> M2xx). Key otherwise identical (diff checked); 89 tests pass.
- Double check split: Satwik's 17 RJ/TS sheet = our 17 RJ/TS ids (checked). New DOCS/checklists/check_double_check_33_Maharashtra_Karnataka.html for P1 (first human check of MH/KA was P3).
- Bundle DOCS/to_send_2026-12-04_v2.zip (to_P1, to_L2_new_labeller, to_P4P5_Satwik, to_P2 incl. P2_fixed zip). Replaces to_send_2026-12-04.zip.

## 3 Dec 2026 - 380 applied, datasheet/Data section updated, eval text drafted
- Votes: P2 yes, P4/P5 yes, P3 yes (user: "do whatever u can") -> `python -m p3.verify_sowing --with-missed --apply`.
  Backup of the 356 files in DOCS/backup_356_2026-12-03/. Output == DOCS/preview_380 (cmp). 89 tests pass.
  380 claims (376 unique), 104 plans, 103 districts, 33 crops; MH 149 KA 115 RJ 83 TS 33; flags 11; missed file 8.
  human_check 356/380 (24 added pending P1, check_missed_24.html).
- DATASHEET.md -> v2.1 (all counts recomputed from the files). data_section.tex -> 380 / 104 / 103 / 376, 11 flags,
  added-window sentence; header says Section 3; TODO for P1's 24 and the 50 double check.
- New p3/report/eval_set_section.tex (eval set 300 = 200 real + 100 planted; labelling protocol P1 + L2, P3 adjudicates;
  printout checked vs tool values). refs.bib + gwet2008ac1. intro "595 planted" checked: = planted_answers.csv pool.
- P2 rerun on 380 started: DOCS/P2_rerun_2026-12-03 (handover copy + rebuilt district_matching_audit.csv from
  district_year_metrics names, 3 renames Gulbarga/Shimoga/Tumkur; junction to DOCS/data/Main EL). Step 1 = reproduce 356.
- P2 pipeline: reproduced all 9 P2 v2 outputs EXACTLY on 356 (rebuilt district_matching_audit.csv is right), then ran on 380:
  376 unique, 375 primary; compatibility 214/98/63 (was 207/86/58; old 351 rows unchanged; 24 added = 7/12/5);
  RQ2 primary train +7.39 pp, test +1.55 pp, CI [0.587, 2.507], Wilcoxon p = 0.00163 (41/16/318); sensitivity test +1.54.
  Set labels/validation counts updated (375/376/380), all checks pass. P2 docs updated. -> DOCS/P2_v2.1_380_2026-12-03(.zip).
  Installed pyshp, shapely, tabulate (P2 requirements). Paper text by P3 quotes none of P2's numbers.

## 3 Dec 2026 (late) - four extra tasks, commit
- score_labels.py: BUG FIX - main sheets give the same overlap claim different item ids (M1xx / M2xx), so
  pairing by item_id found no overlap; now pairs by eval_id via the key. New p3/adjudicate.py (disagreement
  sheet for P3; final_labels_real.csv + answer_key_300.csv; tested with P4's score_by_eval_id.py incl.
  claim-id check, fake-label outputs deleted). tests/test_labels.py; 92 tests pass.
- LaTeX static check (no TeX installed): 3 .tex files: braces, envs, cites, labels OK, no non-ASCII.
- DOCS/release_v2.1_draft(.zip): 4 CSVs (human_check names -> roles), README, DATASHEET, rules, LICENSE (CC BY 4.0),
  ZENODO_UPLOAD_P3_ONLY.md (checklist + form text; not for upload).
- MAINEL_DRIVE_DATA: v2.1 dataset files + DATASHEET copied, README.txt update (user uploads to Drive).
- STATUS.md: Phase 3 table. .gitignore: dataset files and DOCS hand-overs.
- Commit 432d658 on NEW branch `sathvik` (user's choice), pushed to origin/sathvik; main untouched.

## 4 Dec 2026 - P4/P5 message (Satwik)
- 17 RJ/TS double-check rows: P4 did not do them; first check was P1, so P3 does the second check by hand
  (blank sheet from P4). STATUS + DATASHEET (dataset, release draft, Drive copy): "P4: 17" -> "P3: 17".
- Onset 30 Sep: P4/P5 vote yes. eval_set_section.tex: comment that "agree exactly ... onset" holds only with
  30 Sep (31 Aug code differs in 15 district-years, 9 districts).
- adjudicate.py docstring: score command needs --pred-claim-col claim_ids; P4 reports planted and real separately.
- intro_related.tex contributions as P4 asked: "agents may not compute numbers, and code checks every number
  they state"; baseline = rules-only version of P4's system; citation validity; time and tokens per plan;
  freshness for 5 pilot districts; dashboard + code release not claimed (TODO). RQ line reworded the same way.
- Not quoting the 11 Nov agent planted result or Wilson CIs: checked, no P3 file quotes either.
- texcheck OK, 92 tests pass.

- Zipped all P3 work for the user to upload: I:/SEM5/EL/P3_work_2026-12-04.zip (1220 files, 45 MB; no raw data, no received teammate folders, no .git).
- Added DOCS/P3_status_for_team.md (done + waiting-on table) to the zip root.

## 4 Dec 2026 - P1 files received; onset vote dropped
- Saved to DOCS/checklists/returned/: check_missed_24_SHIVAKUMAR.csv (24 ok; Dharwad soybean note "1 Jun to 14 Jul",
  ours 1-15 Jul by the fortnight rule, P1 marked ok), check_double_check_33_Maharashtra_Karnataka_SHIVAKUMAR.csv (33 ok).
- Rebuilt: verify_sowing --with-missed --apply. Only change: human_check of the 24 (now 380/380 ok). Double check
  human-human 33/50, 33/33 agree. Other 3 CSVs byte-identical. 92 tests pass.
- DATASHEET (dataset, release, Drive), data_section.tex, release README/Zenodo notes/data, STATUS updated.
  BUG FIX data_section.tex: an inline "% TODO" had commented out "Independently, 273 claims were".
- Pilot labels P1 -> DOCS/labelling/returned/labels_pilot_P1.csv: 39/40 labelled (P03 blank, Claim!=PDF ticked;
  P12 ticked but Ajmer wheat 16.6 matches page 4). No second labeller yet, so no kappa. adjudicate final ->
  final_labels_real.csv 39/200 (basis single). adjudicate_pilot_P1.html = 1 page check (P12).
- Onset vote dropped (user): 30 Sep adopted; removed vote from eval_set_section.tex comments and status table.
- P3_status_for_team.md: table now 5 rows (L2 pilot, P1 main + P03, L2 name, P4/P5 agent run, licence/authors).
- Onset 30 Sep: P1 and P2 replied yes, so all agree. eval_set_section.tex comment updated. Satwik applies his patch.
- Author order for Zenodo (user, 4 Dec): P4, P3, P5, P1, P2. Licence CC BY 4.0 asked in group.
- Licence CC BY 4.0 agreed (4 Dec).
- Zenodo release ON HOLD: user to discuss publishing with team; finalise only when user says.
- P1 labels complete: labels_pilot_P1.csv (40/40, P03 = supported) and labels_main_P1.csv (88/88: 67 supported, 20 contradicted, 1 NEE) in DOCS/labelling/returned/. adjudicate final -> final_labels_real.csv 128/200 (all basis single). Remaining 72 = L2-only main items; agreement needs L2 pilot + 16 overlap.
- P2 (L2) pilot received -> DOCS/labelling/returned/labels_pilot_P2.csv (40/40). Pilot P1 vs P2: raw 52.5%, kappa 0.25, AC1 0.32 (target kappa>=0.70) -> pilot FAILS. By type: onset 1/8, contingency 3/8, crop_area 4/8, rainfall 6/8, sowing 7/8. 19 disagreements; P2 uses NEE for "unsure" (9 vs P1 2). Guide says main only after pilot passes; P1 main already done.
- P2 main received -> labels_main_P2.csv (88/88). Overlap 16: raw 12.5%, kappa 0.01, AC1 -0.28. All 56 double-labelled: raw 41%, kappa 0.15, AC1 0.15. Systematic split: P1 73% supported (93/128), P2 25% supported, 34% NEE (44/128).
- Built DOCS/labelling/adjudicate_all.html (33 disagreements + 1 page check) for P3. data/processed/eval/labels_by_labeller.csv (200 rows, label_P1/label_P2) for P4 per-labeller scoring. eval_set_section.tex: honest agreement results; planted = primary benchmark; real claims scored per labeller + 56 adjudicated.
- NO adjudication (user would not; Claude will not adjudicate as a human, and an LLM-made key would bias toward the LLM systems). Gold = 23 agreed; 33 disputed reported. Keys written: answer_key_planted_100 (100), answer_key_real_P1 (128), answer_key_real_P2 (128), answer_key_real_agreed (23). Old partial final_labels_real.csv removed. eval_set_section.tex updated.
- P3 adjudicated_all.csv received (user says each one reviewed): 34 all supported, no notes; 3 where neither labeller said supported (E126, E192, E206) - flagged, user confirmed. adjudicate final -> final_labels_real.csv 200/200 (S115 C58 N27; agreed 22, adjudicated 34, single 144), answer_key_300.csv, answer_key_real_gold56.csv (S46 C8 N2), answer_key_real_agreed.csv rewritten (22, E054 now adjudicated). eval_set_section.tex updated (states the all-supported outcome).
- Zip for Satwik: DOCS/to_Satwik_answer_keys_2026-12-04.zip (6 keys + labels_by_labeller + final_labels_real). Work zip rebuilt.
- Combined zip: I:/SEM5/EL/P3_work_after_phase2_2026-12-05.zip (work + ANSWER_KEYS_for_Satwik folder).
- 5 Dec: P4/P5 results saved to DOCS/from_P4P5_2026-12-05 (qwen3:14b, 30sep). Checked: Clopper-Pearson CIs exact, per-type sums = totals, error types match our 100 planted. intro_related.tex: headline planted result added (honest: rules-only 97 > full 85, by construction). eval_set NOTE -> patch applied. Real-claim predictions still to come from P4. Status md updated.
