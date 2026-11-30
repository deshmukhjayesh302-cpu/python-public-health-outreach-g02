# Public Health Outreach Trend Analysis

**Python PG Group Project | Group G02 | Project P4**
Repository name: `python-public-health-outreach-g02`

| Member | Roll No. | Suggested part |
|---|---|---|
| Member A | FM1125 (Sohel Pathan) | Dataset generator, regex cleaning, data structures |
| Member B | FM1217 (Jayesh Deshmukh) | NumPy/Pandas analysis, visualizations |

Both members: README, slides, testing, and commits from their own GitHub accounts. (Edit the split to match who actually committed what.)

## 1. Problem statement
Public health teams run vaccination drives, awareness sessions, maternal care camps, nutrition programs and screening camps, and need to know how many people were reached, where the gaps are and which activities give the best value. This project cleans a messy outreach dataset and analyses reach, coverage and cost trends by month, district, area type (Urban/Rural/Tribal) and campaign.

## 2. Dataset
`data/health_outreach_raw.csv` is **synthetic data** produced by `src/generate_data.py` (fixed seed 42). It is **not official health department data**, so the findings describe the simulated data only.
The generator adds realistic mess: 3 date formats, currency symbols in the budget (`Rs. 14,500`, `14500/-`), phone numbers in odd formats, malformed record IDs, wrong text case/extra spaces, missing values, duplicates and impossible values.

## 3. Project structure
```
python-public-health-outreach-g02/
|-- data/          health_outreach_raw.csv, health_outreach_clean.csv
|-- src/           generate_data.py, cleaning.py, analysis.py, visuals.py
|-- outputs/       charts/ (6 PNG), metrics.json, summary_by_*.csv, run_log.txt
|-- screenshots/   screenshot1_cleaning_run.png, screenshot2_analysis_charts.png
|-- main.py        runs the whole project
|-- requirements.txt
|-- README.md
```

## 4. How to run
```bash
pip install -r requirements.txt
python main.py
```
`main.py` creates the dataset if it is missing, cleans it, runs the analysis and saves the charts. Nothing else is needed.

## 5. What the code uses
- **Regular expressions** (`src/cleaning.py`): record-ID validation `^OUT\d{5}$`; Indian mobile validation `^(?:\+?91)?0?([6-9]\d{9})$`; currency stripping (`Rs.`, INR, rupee sign, `/-`); three date-format detectors; extracting "N people reached" from free-text notes (used to recover missing values); whitespace collapsing.
- **Data structures:** list (numeric column names, chart names), tuple (valid areas, chart functions), dict (metrics, cleaning counts), set (valid districts, unknown labels).
- **Functions and a class:** one function per cleaning step; `CleaningReport` dataclass (bonus).
- **NumPy:** `polyfit` for the monthly trend and sessions fit, `corrcoef` for correlation, `median`/`mean`.
- **Pandas:** `groupby`, `pivot_table`, `transform`, datetime handling.
- **Matplotlib/Seaborn:** 6 charts.

## 6. Cleaning summary
| Step | Result |
|---|---|
| Raw rows | 990 |
| Record IDs repaired (regex) | 42 |
| Duplicates removed | 28 |
| Budget values with currency symbols stripped | 770 |
| Invalid phone numbers flagged | 77 |
| Impossible reach values flagged | 5 |
| Reach recovered from notes (regex) | 33 |
| Remaining missing numbers filled with campaign median | 38 |
| **Clean rows** | **962** |

## 7. Key findings (synthetic data)
- 373,063 people reached, 87,812 vaccinations, total spend about INR 2.63 crore.
- Monthly reach rises by about 236 people per month; 2025 is 14.0% above 2024. Peak month: Dec 2025.
- **Immunization Drive** reaches the most people and is the cheapest per person; **Screening Camp** costs the most per person.
- Coverage gap: Urban 87.6%, Rural 77.2%, Tribal 71.2% of target (16.4 points between urban and tribal).
- Districts are similar in coverage (76.6% to 80.7%).
- More sessions go with more people reached (r = 0.58); correlation is not proof of cause.

## 8. Charts (`outputs/charts/`)
![trend](outputs/charts/1_monthly_trend.png)
![campaign](outputs/charts/2_reach_by_campaign.png)
![district](outputs/charts/3_district_comparison.png)
![season](outputs/charts/4_seasonality_heatmap.png)
![area](outputs/charts/5_coverage_by_area.png)
![sessions](outputs/charts/6_sessions_vs_reach.png)

## 9. Execution screenshots
![run 1](screenshots/screenshot1_cleaning_run.png)
![run 2](screenshots/screenshot2_analysis_charts.png)

## 10. Resume bullet
> Built a modular Python pipeline (pandas, NumPy, regex, Matplotlib/Seaborn) that cleaned 990 messy synthetic outreach records into 962 using 6 regex rules, and produced 6 charts showing a 16-point urban-vs-tribal coverage gap (87.6% vs 71.2%).

## 11. Limitations
Synthetic data: seasonality, growth and the urban-tribal gap were built into the generator, so results show the method works, not real-world facts. Median imputation reduces variability; targets are simulated, not census values.
"# python-public-health-outreach-g02" 
