"""Standalone printable report for one scenario comparison, free of external scripts."""
from dataclasses import asdict
from html import escape
import pandas as pd

from planning import SOURCE, METHOD


def resource_table(cases):
    lines = []
    for row in cases:
        info = dict(scenario=row["scenario"], year=row["year"], uncovered=row["uncovered"],
                    unspent_inr=row["balance_inr"], shortfall_inr=row["shortfall_inr"])
        for key in ("required","funded"):
            info.update({f"{key}_{k}": v for k,v in row[key].items()})
        lines.append(info)
    return pd.DataFrame(lines)


def printable(series, a, cases):
    name = escape(series["region"])
    model = escape(series["selected"])
    win = next(s for s in series["scores"] if s["model"] == series["selected"])
    year = escape(cases[0]["year"])
    table = resource_table(cases)
    budget = table[["scenario", "required_learners", "funded_learners", "required_total_inr",
                    "funded_total_inr", "shortfall_inr"]].copy()
    budget.columns = ["Scenario", "Demand", "Covered", "Full cost", "Spend", "Gap"]
    mix = table[["scenario","required_rooms","required_new_rooms","required_teachers",
                 "required_new_teachers","required_textbooks","required_kits"]].copy()
    mix.columns = ["Scenario", "Rooms", "Extra", "Teachers", "Extra staff", "Books", "Kits"]
    own = table[["scenario","funded_new_rooms","funded_new_teachers","funded_textbooks",
                 "funded_kits","uncovered","unspent_inr"]].copy()
    own.columns = ["Scenario", "Extra rooms", "Extra staff", "Books", "Kits", "Uncovered", "Balance"]
    fields = " · ".join(f"{key.replace('_',' ')} {val:,}" for key,val in asdict(a).items())
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>School planning | {name} | {year}</title>
<style>body{{font:16px/1.5 system-ui;color:#15334a;margin:4% auto;padding:0 16px;max-width:960px}}
h1{{font-family:Georgia,serif}}h2,a{{color:#087467}}h2{{font-size:18px;margin:25px 0 6px}}
table{{font-size:14px;border-collapse:collapse;width:100%}}td,th{{text-align:right;padding:7px;border-bottom:1px solid #ddd}}
td:first-child,th:first-child{{text-align:left}}section{{overflow:auto}}small{{color:#47596b}}
@media print{{body{{font-size:12px}}table{{font-size:11px}}section{{overflow:visible}}}}</style>
<small>INDEPENDENT PROTOTYPE · ONE-YEAR COSTS IN INDIAN RUPEES</small>
<h1>Resource plan for {year}</h1>
<p>{name} reference series · {a.cohort:,} hypothetical learners in 2024–25 · annual cap ₹{a.cap:,}</p>
<p>Expected demand follows the regional {model.lower()} projection. Lower and higher paths apply
an annual ±{a.spread_pct}% adjustment to that central path. The exercise assumes existing capacity is already funded.</p>
<h2>Cost and coverage</h2><section>{budget.to_html(index=False,border=0)}</section>
<h2>Resources for full demand</h2><section>{mix.to_html(index=False,border=0)}</section>
<h2>Additional resources affordable under the cap</h2><section>{own.to_html(index=False,border=0)}</section>
<h2>Inputs</h2><p>{escape(fields)}</p>
<p>Room and teaching costs apply per additional unit for one year. Each covered learner receives
the specified number of books and one materials kit. Capacity is pooled. The integer program
maximizes complete packages. It cannot identify who should receive them.</p>
<h2>Forecast evidence</h2><p>{model} had a one-year mean absolute error of {win['mae']:,.0f}
enrollments across five rolling validation years. For 2024–25, forecast minus observed was
{win['holdout_error']:+,.0f}. These errors apply to the regional totals, not the hypothetical cohort.</p>
<p>Reporting changed in 2022–23. The series has ten observations and no reliable probability interval.
The spread is a planning assumption. Costs, staffing ratios and local demand are illustrative.
This is not a government budget or a recommendation about employees or students.</p>
<p><a href="{SOURCE}">Ministry of Education · Lok Sabha 1405</a> ·
<a href="{METHOD}">Reporting change</a> · Sravani Veerapareddy · AI-assisted analysis</p></html>"""
