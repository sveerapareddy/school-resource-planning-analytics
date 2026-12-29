"""Clean government-school aggregates and replay expanding-window forecasts."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

ROOT = Path(__file__).resolve().parent
SOURCE = "https://www.education.gov.in/sites/upload_files/mhrd/files/parliament_annexure_en/LSUQ_1405_en.pdf"
METHOD = "https://www.education.gov.in/sites/upload_files/mhrd/files/document-reports/MoE_AR_En.pdf#page=35"
REGIONS = ("Andhra Pradesh", "India")
MODELS = ("Last value", "Three-year mean", "Linear trend", "Exponential smoothing")
FIELDS = "region year schools girls boys enrollment school_page enrollment_page".split()


def years(start, count):
    return [f"{i}-{(i+1)%100:02d}" for i in range(start, start+count)]


def normalize(frame, fields, numeric):
    if list(frame.columns) != fields or frame.isna().any().any():
        raise ValueError("Unexpected fields or missing cells")
    result = frame.copy()
    for field in fields:
        series = result[field].astype(str).str.strip()
        if field in numeric:
            if not series.str.fullmatch(r"[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+").all():
                raise ValueError(f"Invalid count in {field}")
            series = series.str.replace(",", "", regex=False).astype("int64")
            if (series <= 0).any():
                raise ValueError(f"Nonpositive count in {field}")
        elif series.eq("").any():
            raise ValueError(f"Blank label in {field}")
        result[field] = series
    return result


def clean(annual, districts):
    a = normalize(annual, FIELDS, FIELDS[2:]).sort_values(["region", "year"])
    expected = [(r,y) for r in REGIONS for y in years(2015, 10)]
    if list(zip(a.region, a.year)) != expected:
        raise ValueError("Need one record per region and academic year")
    if not (a.girls+a.boys == a.enrollment).all():
        raise ValueError("Enrollment does not equal the published subtotals")
    offset = a.year.str[:4].astype(int) - 2015
    if not ((a.school_page == 1+offset//5) & (a.enrollment_page == 3+offset//2)).all():
        raise ValueError("Source page and year disagree")
    indexed = a.set_index(["region", "year"])[FIELDS[2:6]]
    if (indexed.loc[REGIONS[0]] > indexed.loc[REGIONS[1]]).any().any():
        raise ValueError("State count exceeds the national total")
    periods = years(2023, 2)
    d = normalize(districts, ["district", *periods], periods)
    if len(d) != 26 or d.district.str.casefold().duplicated().any():
        raise ValueError("Expected 26 distinct districts")
    for year in periods:
        if d[year].sum() != indexed.loc[(REGIONS[0], year), "enrollment"]:
            raise ValueError(f"District and state totals disagree for {year}")
    return a.reset_index(drop=True), d.sort_values("district").reset_index(drop=True)


def build_db():
    a, d = clean(pd.read_csv(ROOT/"government_schools.csv", dtype=str),
                 pd.read_csv(ROOT/"ap_districts.csv", dtype=str))
    db = sqlite3.connect(":memory:")
    try:
        db.executescript((ROOT/"planning.sql").read_text(encoding="utf-8"))
        a.to_sql("annual", db, if_exists="append", index=False)
        d.to_sql("district", db, if_exists="append", index=False)
        return db
    except Exception:
        db.close()
        raise


def forecast(values, horizon=1):
    """All horizons use only values already supplied. Never append actuals."""
    y = np.asarray(values, dtype=float)
    if y.ndim != 1 or len(y) < 4 or not np.all(np.isfinite(y) & (y > 0)):
        raise ValueError("Supply at least four positive annual observations")
    if type(horizon) is not int or horizon not in (1, 2, 3):
        raise ValueError("Use a horizon of one to three years")
    x = np.arange(len(y))[:, None]
    trend = LinearRegression().fit(x, y)
    from statsmodels.tsa.holtwinters import SimpleExpSmoothing
    smoothing = SimpleExpSmoothing(y, initialization_method="known", initial_level=y[0])
    fitted = smoothing.fit(smoothing_level=0.5, optimized=False)
    return {
        MODELS[0]: [float(y[-1])]*horizon,
        MODELS[1]: [float(np.mean(y[-3:]))]*horizon,
        MODELS[2]: trend.predict(np.arange(len(y), len(y)+horizon)[:,None]).tolist(),
        MODELS[3]: fitted.forecast(horizon).tolist(),
    }


def evaluate(history):
    """Choose using five validation years. Score the last year separately."""
    y = history.enrollment.to_numpy()
    folds = []
    for end in range(4, len(y)-1):
        guesses = forecast(y[:end])
        folds.append({"year": history.year.iloc[end], "actual": int(y[end]),
                      **{key: estimates[0] for key, estimates in guesses.items()}})
    review = pd.DataFrame(folds)
    scores = []
    for key in MODELS:
        actual, pred = review.actual, review[key]
        scores.append(dict(model=key, mae=float(mean_absolute_error(actual, pred)),
                           rmse=float(root_mean_squared_error(actual, pred)),
                           smape=float((2*(pred-actual).abs()/(pred.abs()+actual.abs())).mean())))
    winner = min(scores, key=lambda r: r["mae"])["model"]
    test = forecast(y[:-1])
    for row in scores:
        row["holdout_prediction"] = test[row["model"]][0]
        row["holdout_error"] = row["holdout_prediction"]-int(y[-1])
    projections = forecast(y, 3)
    return dict(selected=winner, scores=scores, validation=folds, projections=projections,
                future=years(2025, 3), holdout_actual=int(y[-1]))


def records(table):
    return json.loads(table.to_json(orient="records", double_precision=12))


def fingerprints():
    return {name: sha256((ROOT/name).read_bytes()).hexdigest()
            for name in ("government_schools.csv","ap_districts.csv")}


def study(db_path=None):
    """Build the public panel. Optionally save SQLite to a new path."""
    panel = {}
    with closing(build_db()) as db:
        for region in REGIONS:
            history = pd.read_sql_query("SELECT * FROM history WHERE region=? ORDER BY year",
                                        db, params=(region,))
            panel[region] = dict(region=region, sources=fingerprints(), history=records(history), **evaluate(history))
        panel[REGIONS[0]]["districts"] = records(pd.read_sql_query(
            "SELECT * FROM district_changes ORDER BY district", db))
        if db_path is not None:
            target = Path(db_path)
            target.touch(exist_ok=False)
            with closing(sqlite3.connect(target)) as output:
                db.backup(output)
    return panel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="New SQLite database path")
    parser.add_argument("--out", type=Path, default=ROOT/"results.json")
    args = parser.parse_args()
    panel = study(args.db)
    args.out.write_text(json.dumps(panel, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    for name, series in panel.items():
        print(f"{name} · {series['selected']}")
