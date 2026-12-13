# Job Board Applications Analysis (Jul–Sep 2026)

Reproducible analysis of `job-board-applications.csv` answering three planning questions on acquisition sources, application step completion, and paid vs. unpaid employer responsiveness.

## Deliverables

- [`analyze.py`](analyze.py) — Standalone Python script that cleans the raw CSV, computes all metrics, exports summary tables, and builds the chart.
- [`chart_q1_source_hires.png`](chart_q1_source_hires.png) — Two-panel chart answering Question 1 (overall hires per 100 applications by source, and breakdown by role category).
- [`manager_note.docx`](manager_note.docx) — ~225-word first-person Word note for the planning meeting.
- [`cleaned_applications.csv`](cleaned_applications.csv) — Cleaned 1,200-row dataset produced by `analyze.py`.
- [`analysis_summary.xlsx`](analysis_summary.xlsx) — Multi-tab Excel workbook containing the cleaning log and all summary tables.

## How to Re-run

Requires Python 3.10+ with `pandas`, `numpy`, `matplotlib`, and `openpyxl`.

```bash
python analyze.py
```

Running `analyze.py` in the repository directory reads `job-board-applications.csv` and deterministically regenerates `cleaned_applications.csv`, `analysis_summary.xlsx`, and `chart_q1_source_hires.png`.

## Data Cleaning Log

Raw file: **1,206 rows**.

1. **Exact duplicate rows (6 dropped):** `application_id` values `A100227`, `A100274`, `A100497`, `A100972`, `A101102`, and `A101161` each appeared twice with identical fields. Dropping exact duplicates leaves **1,200 unique applications** (`A100000`–`A101199`).
2. **Inconsistent `work_mode` formatting (9 standardized):** Standardized `On-site` (4), `Hybrid` (3), and `Remote` (2) to lowercase underscore format (`on_site`, `hybrid`, `remote`).
3. **Blank `source` values (15 relabeled):** Replaced empty strings (`""`) with `unknown` instead of dropping rows, keeping total application counts consistent across analyses (these 15 rows had 3 shortlists and 0 hires).
4. **Blank `days_to_first_reply` (234 preserved as `NaN`):** Left blank values missing rather than imputing `0`, since blank means no reply yet.
5. **Validated remaining fields:** Confirmed all `applied_on` dates fall within `2026-07-01` to `2026-09-30`, `steps_done` is in `0..4`, `stipend_inr_month` is non-negative (`0..40000`), and funnel stages (`shortlisted` -> `interviewed` -> `hired`) have zero logical inversions.

## Data Caveats

- **Small role × source subgroups:** Within individual `role_category` × `source` cells, counts range from 8 to 146 applications and 0 to 7 hires (Finance has 1 hire total across 103 applications), so category-level winners should be treated cautiously.
- **`steps_done` vs. funnel integrity:** 74 applications with `steps_done < 4` were shortlisted (including 11 with `steps_done = 0`, 9 interviewed, and 3 hired). Either step-completion telemetry drops events or some candidates bypass steps off-platform.
- **Right-censoring check on `days_to_first_reply`:** Maximum observed reply date (`applied_on + days_to_first_reply`) is `2026-10-16` (57 replies logged after `2026-09-30`), indicating the export occurred mid-October. Month-by-month checks confirm the paid vs. unpaid no-reply gap is consistent across July (11.5% vs. 27.0%), August (15.3% vs. 34.1%), and September (12.8% vs. 27.2%).

## Tool Disclosure

An AI coding assistant was used to write the initial exploratory scripts, structure `analyze.py`, and format the chart and documentation; all cleaning rules, statistical checks, chart design choices, and final prose were reviewed, verified against raw row counts, and edited before submission.
