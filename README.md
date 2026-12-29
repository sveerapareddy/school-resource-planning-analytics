# School Resource Planning & Forecasting System

**Sravani Veerapareddy · Business analytics portfolio · Andhra Pradesh and India**

[Interactive dashboard](https://sravani-school-planning.streamlit.app/) · [Companion budget simulator](https://sveerapareddy.github.io/school-resource-planning-analytics/) · [Executive report](REPORT.md) · [Reproducible notebook](Study.ipynb)

How far would a fixed budget go if enrollment changed? This Streamlit application combines ten years of public government-school counts with a hypothetical resource plan. It compares forecasting methods and calculates how many learners could receive classroom capacity, teaching time, textbooks and a materials kit together.

![Andhra Pradesh enrollment and government school trends](screenshots/overview.png)

## Try a decision

1. Open **Overview** and compare government-school enrollment with the number of schools. Switch between Andhra Pradesh and India. Expand the state district table to examine two years of local totals.
2. Open **Forecast**. The last observed count had the lowest Andhra Pradesh validation MAE, **289,051 learners**. It overestimated 2024–25 enrollment by **407,033**. Exploring a different method here leaves the selected budget model unchanged.
3. Open **Budget** with the Andhra Pradesh reference. The default **₹45 lakh** covers 980 of 1,000 hypothetical learners. Type **46** in the budget field and press Enter. Coverage rises to 990, where teaching capacity becomes the next constraint. Compare all three growth assumptions.
4. Download a printable HTML brief or a detailed CSV. The brief lists assumptions, the selected forecast's error and all three cost comparisons. **Methods** also provides the regional analysis in JSON.

| Model comparison | Resource simulator |
|---|---|
| ![Forecast method and validation error comparison](screenshots/forecast.png) | ![Projected demand and costs against a budget cap](screenshots/budget.png) |

[Mobile overview](screenshots/mobile.png) · [Design brief](SCOPE.md) · [Data dictionary and sources](DATA.md) · [Interview guide](INTERVIEW.md)

## What is measured?

The [Ministry of Education annexure](https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf) supplies government-school enrollment and institution counts for 2015–16 to 2024–25. The national count includes the state. The analysis fixes the historical cutoff at 2024–25 and treats subsequent years as projections from that point. A [change in reporting](https://www.education.gov.in/sites/upload_files/mhrd/files/document-reports/MoE_AR_En.pdf#page=35) in 2022–23 limits comparisons.

The analysis compares last value, three-year mean, ordinary least squares and simple exponential smoothing using five expanding-window forecasts. It reserves the final observation for a separate check. The selected projection scales a hypothetical local cohort. Price, staffing, classroom and growth assumptions are editable examples. Scenarios have no probability interpretation. See the [report](REPORT.md) for the complete score table, cost equations and decision limits.

## Architecture

```mermaid
flowchart TD
    A["Ministry tables"] --> B["Two attributed CSV extracts"]
    B --> C["Pandas checks and SQLite views"]
    C --> D["Regional history and district comparisons"]
    C --> E["Rolling validation and holdout"]
    E --> F["Refitted projections"]
    D --> G["Verified results.json snapshot"]
    F --> G
    G --> H["Streamlit and Plotly"]
    G --> I["Scenario demand"]
    J["User assumptions"] --> I
    I --> K["SciPy integer optimization"]
    K --> H
    H --> L["HTML brief and data downloads"]
```

[planning.py](planning.py) builds an in-memory database with [planning.sql](planning.sql) and runs NumPy, scikit-learn and statsmodels calculations. The dashboard checks source fingerprints against the snapshot. [budget.py](budget.py) recomputes capacity and spending on demand. [charts.py](charts.py) and [export.py](export.py) present and export the results. The standalone [companion page](docs/index.html) provides a smaller budget exercise without a Python server.

## Run locally

Use Python 3.12 with SQLite 3.37 or newer. From a terminal on macOS or Linux, run

```bash
git clone https://github.com/sveerapareddy/school-resource-planning-analytics.git
cd school-resource-planning-analytics
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m unittest discover -v
python -m streamlit run app.py
```

Open the local URL shown in the terminal. The application includes the snapshot and needs no API key or external database. On Windows, use `py -3.12 -m venv .venv` and activate with `.venv\Scripts\Activate.ps1` in PowerShell.

### Rebuild and audit

The [data register](DATA.md) records the manual PDF extraction. Everything after that step runs from the checked-in CSV files.

```bash
mkdir -p outputs
python planning.py --db outputs/review.sqlite --out outputs/review.json
python -m unittest discover -v
```

Use a new SQLite filename for each run. The command refuses to replace an existing database. Running `python planning.py` with no arguments updates the app's `results.json`. Review source and result changes together. To run the notebook interactively, install `jupyterlab` and `ipykernel` in the activated environment and run `jupyter lab Study.ipynb`.

Tests cover malformed inputs, reconciliation, SQL constraints, forecast timing, the published snapshot, integer solutions against exhaustive search, downloads and app navigation. The GitHub Actions workflow also executes the notebook and runs [Chromium checks](browser_check.py) against the app and companion page.

## Deployment

For Streamlit Community Cloud, connect a public fork, select branch `main`, set the entry point to `app.py` and choose Python 3.12. Include the two CSVs and matching snapshot in the deployment. No secrets are required. For the companion tool, publish the `docs` directory using GitHub Pages and adjust application links for your fork. Check both pages after release and verify that a downloaded brief reflects a changed budget.

## Responsible use and authorship

This independent portfolio prototype uses public aggregates and illustrative costs. It contains no individual records or confidential government information. It cannot identify which learners or employees should receive resources. Local facilities, access, equity and approved prices require separate assessment. The project carries no government endorsement.

AI assistance supported source research, extraction, design, coding, tests and documentation. The notebook, reported errors, input evidence and cost checks are available for independent review.
