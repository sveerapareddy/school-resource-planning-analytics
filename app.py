"""Streamlit front end for the public panel and hypothetical budget simulator."""

from base64 import b64encode
from dataclasses import asdict
from html import escape
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from budget import Assumptions, LAKH, SCENARIOS, paths, scenarios
from charts import annual, cohort_chart, cost_chart, errors, projection
from export import printable, resource_table
from planning import METHOD, REGIONS, SOURCE, fingerprints

REPO = "https://github.com/sveerapareddy/school-resource-planning-analytics"
st.set_page_config(page_title="School resource planning · India", page_icon="🏫", layout="wide")
st.html("""
<style>
[data-testid="stMainBlockContainer"]{max-width:1170px;padding:4rem 2.3rem 2rem}
[data-testid="stVerticalBlock"]{gap:.87rem}
[data-testid="stVerticalBlockBorderWrapper"]{box-shadow:none}
[data-testid="stButtonGroup"] button{min-height:40px}
[data-testid="stButtonGroup"] button p,[data-testid="stWidgetLabel"] p{font-weight:600}
[data-testid="stHeading"] h2{font-size:1.36rem;letter-spacing:-.35px;padding:.3rem 0}
[data-testid="stHeading"] h3{font-size:1.075rem;padding:.1rem 0}
.rp-mast{display:flex;align-items:center;gap:11px;padding-bottom:13px;border-bottom:1px solid #d6e1df;font-weight:670}
.rp-mast small{font-weight:500;color:#456069;margin-left:auto;font-size:.84rem}
.rp-title h1{font:600 clamp(2.05rem,4.1vw,3.12rem)/1.12 Georgia,serif;letter-spacing:-1.3px;color:#123347;margin:10px 0 8px;padding:0}
.rp-title p{font-size:1.05rem;color:#495e68;margin-bottom:5px}
.rp-strip{display:grid;grid-template-columns:repeat(4,1fr);background:#13374A;border-radius:14px;padding:20px 0;color:white;font-variant-numeric:tabular-nums}
.rp-strip div{border-left:1px solid #406072;padding:0 23px}
.rp-strip div:first-child{border-left:none}
.rp-strip b{display:block;font-size:clamp(1.35rem,2.5vw,1.9rem);letter-spacing:-.65px;line-height:1.24}
.rp-strip div:last-child b{color:#FFCD71}
.rp-strip span{display:block;font-size:.87rem;color:#d8e8ee;margin-bottom:4px}
.rp-note{background:#E8F3EF;border-left:4px solid #08786B;color:#164D46;padding:15px 19px;border-radius:0 10px 10px 0;line-height:1.5}
.rp-nudge{font-weight:650;color:#08786B;letter-spacing:.75px;font-size:.8rem;text-transform:uppercase}
@media(max-width:720px){
[data-testid="stMainBlockContainer"]{padding:3.7rem 1rem 1.4rem}
[data-testid="stButtonGroup"] button{padding:5px 8px}
.rp-strip{grid-template-columns:repeat(2,1fr);gap:17px 0}
.rp-strip div{padding:0 11px}.rp-strip div:nth-child(3){border-left:none}
.rp-strip span{font-size:.78rem}.rp-mast small{font-size:.73rem}
.rp-title p{font-size:1rem}
}
</style>""")

try:
    panel = json.loads(Path(__file__).with_name("results.json").read_text(encoding="utf-8"))
    current = fingerprints()
    if any(panel[r]["sources"] != current for r in REGIONS):
        raise ValueError("Source files changed")
except (OSError, KeyError, ValueError):
    st.error("The data and analysis snapshot could not be verified. Rebuild with python planning.py.")
    st.stop()


def plot(fig):
    st.plotly_chart(fig, theme=None, config={"displayModeBar":False, "scrollZoom":False})


def metrics(pairs):
    cells = "".join(f"<div><span>{escape(k)}</span><b>{escape(str(v))}</b></div>" for k,v in pairs)
    st.html(f'<section class="rp-strip">{cells}</section>')


def note(text):
    st.html(f'<div class="rp-note">{escape(text)}</div>')


def table(df):
    st.dataframe(df,hide_index=True,width="stretch")


def download(label, df, slug):
    st.download_button(label,df.to_csv(index=False).encode("utf-8-sig"),slug+".csv","text/csv")


def lakh(amount):
    return f"₹{amount/LAKH:,.2f}L"


def overview(series):
    records = series["history"]
    end = records[-1]
    metrics([("Enrollment · 2024–25",f'{end["enrollment"]:,}'), ("Government schools",f'{end["schools"]:,}'),
             ("Learners per school",f'{end["learners_per_school"]:.1f}'), ("Enrollment change · 1 yr",f'{end["growth"]:+.1%}')])
    left,right=st.columns(2, gap="medium")
    with left.container(border=True):
        st.subheader("Enrollment over time")
        st.caption("Government schools · All reported learners")
        plot(annual(records,"enrollment"))
    with right.container(border=True):
        st.subheader("School network")
        st.caption("Number of government schools · Expanded vertical scale")
        plot(annual(records,"schools"))
    prev = records[-2]
    note(f'From 2023–24 to 2024–25, enrollment changed by {end["enrollment"]-prev["enrollment"]:+,} '
         f'while the number of schools changed by {end["schools"]-prev["schools"]:+,}. '
         'A statewide or national average can hide local capacity constraints.')
    st.caption(f'Years show the start of each school year. Gold lines mark the [2022–23 reporting change]({METHOD}). '
               'Enrollment changes across that boundary can reflect changes in counting.')
    with st.expander("Enrollment and school counts by year"):
        history=pd.DataFrame(records)
        table(history[["year","enrollment","girls","boys","schools","learners_per_school"]].round(1))
        st.caption("Learners per school is an aggregate ratio. The denominator counts institutions. Class sizes are unknown.")
        download("Download history",history,"school-history")
    if "districts" in series:
        with st.expander("Andhra Pradesh · 26 district comparisons"):
            districts = pd.DataFrame(series["districts"]).sort_values("growth")
            st.caption("Both district totals reconcile to the state counts. Two years cannot support district forecasts.")
            table(districts.style.format({"growth":"{:+.1%}"}))
            download("Download district counts",districts,"districts")


def evaluation(series):
    name = st.selectbox("Explore a model",[s["model"] for s in series["scores"]],
                        index=[s["model"] for s in series["scores"]].index(series["selected"]))
    score=next(r for r in series["scores"] if r["model"]==name)
    metrics([("Validation MAE",f'{score["mae"]:,.0f}'), ("Validation RMSE",f'{score["rmse"]:,.0f}'),
             ("Validation sMAPE",f'{score["smape"]:.2%}'), ("2024–25 error",f'{score["holdout_error"]:+,.0f}')])
    a,b=st.columns(2, gap="medium")
    with a.container(border=True):
        st.subheader("Three-year projection")
        st.caption("Teal shows recorded totals. Dashes show the selected projection.")
        plot(projection(series,name))
    with b.container(border=True):
        st.subheader("Mean absolute error")
        st.caption("One-year forecasts · Five checks · Lowest error in teal")
        plot(errors(series))
    note(f'{series["selected"]} had the lowest validation MAE in {series["region"]}. '
         'The budget always uses that model. Exploring another line here leaves the budget unchanged.')
    st.subheader("Can the model generalize?")
    st.write(f'The 2024–25 forecast from {name.lower()} was {score["holdout_prediction"]:,.0f}, '
             f'against {series["holdout_actual"]:,} recorded enrollments. A positive error means overestimation.')
    st.caption("Five one-year checks select the model. The final observation tests it once. "
               "The three-year projection has no three-year validation score or probability interval.")
    scores=pd.DataFrame(series["scores"])
    table(scores.style.format({"mae":"{:,.0f}","rmse":"{:,.0f}","smape":"{:.2%}",
                               "holdout_prediction":"{:,.0f}","holdout_error":"{:+,.0f}"}))
    download("Download validation metrics",scores,"forecast-errors")
    with st.expander("Inspect the five validation years and all projected paths"):
        folds=pd.DataFrame(series["validation"])
        table(folds.round(0))
        future=pd.DataFrame({"year":series["future"],**series["projections"]})
        table(future.round(0))
        download("Download rolling forecasts",folds,"rolling-validation")
        download("Download projected paths",future,"enrollment-projections")


def inputs(series):
    # Keep applied settings across navigation without storing user identities.
    defaults = st.session_state.get("settings", asdict(Assumptions()))
    a,b,c = st.columns(3)
    cohort = a.number_input("Baseline learners",100,100000,defaults["cohort"],step=100)
    horizon=b.selectbox("Planning year",[1,2,3],index=defaults["horizon"]-1,
                        format_func=lambda n:series["future"][n-1])
    cap=c.number_input("Annual budget · ₹ lakh",0,20000,defaults["cap"]//LAKH,step=5)
    settings = dict(cohort=cohort,horizon=horizon,cap=cap*LAKH)
    with st.expander("Adjust capacity, unit costs and growth assumptions"):
        st.caption("Existing rooms and teachers are already funded. Money inputs below are rupees per unit.")
        fields = [("spread_pct","Annual spread · %",1,15,1),
                  ("existing_rooms","Existing classrooms",0,10000,1),
                  ("existing_teachers","Existing teachers",0,10000,1),
                  ("room_size","Learners per room",1,100,1),
                  ("teacher_load","Learners per teacher",1,100,1),
                  ("books_each","Textbooks per learner",1,20,1),
                  ("room_cost","Extra room · ₹ / year",1000,5000000,10000),
                  ("teacher_cost","Extra teacher · ₹ / year",1000,5000000,10000),
                  ("book_cost","Textbook · ₹",1,5000,10),
                  ("kit_cost","Materials kit · ₹",1,10000,50)]
        for i,(key,label,lo,hi,step) in enumerate(fields):
            if i%2==0:
                columns=st.columns(2)
            settings[key]=columns[i%2].number_input(label,lo,hi,defaults[key],step=step)
    st.session_state.settings=settings
    return Assumptions(**settings)


def planner(series):
    st.caption(f'Hypothetical cohort · {series["region"]} trend · {series["selected"]} · 1 lakh = ₹100,000. '
               'All prices, starting capacity and ratios are examples.')
    a = inputs(series)
    cases = scenarios(series,a)
    choice = st.radio("Inspect a scenario",SCENARIOS,index=1,horizontal=True)
    row=next(r for r in cases if r["scenario"]==choice)
    required, funded = row["required"],row["funded"]
    metrics([("Learners projected",f'{required["learners"]:,}'), ("Full annual cost",lakh(required["total_inr"])),
             ("Complete packages",f'{funded["learners"]:,}'), ("Funding gap",lakh(row["shortfall_inr"]))])
    x,y=st.columns(2,gap="medium")
    with x.container(border=True):
        st.subheader("Demand paths")
        st.caption(f'Conservative in teal · Expected in navy · High growth in gold · ±{a.spread_pct}% compounded')
        plot(cohort_chart(paths(series,a)))
    with y.container(border=True):
        st.subheader(f'Full cost in {row["year"]}')
        st.caption(f'₹ lakh · Dotted line marks the {lakh(a.cap)} annual cap.')
        plot(cost_chart(cases,a.cap))
    note(f'{choice} · The model can cover {funded["learners"]:,} of {required["learners"]:,} complete packages '
         f'for ₹{funded["total_inr"]:,}. Unused funds total ₹{row["balance_inr"]:,}. '
         'A whole room or teaching position can cost more than the balance.')
    st.subheader("What would the package include?")
    costs=[]
    for label,key,price in [("Classrooms","rooms","rooms_inr"),("Teachers","teachers","teaching_inr"),
                            ("Textbooks","textbooks","books_inr"),("Materials kits","kits","kits_inr")]:
        new = "new_"+key if "new_"+key in required else key
        costs.append({"Resource":label,"Total needed":required[key],"To add":required[new],
                      "Funded additions":funded[new],"Spend · ₹":funded[price]})
    table(pd.DataFrame(costs))
    st.caption("One complete package provides classroom and teaching capacity, textbooks and one kit. "
               "Existing capacity is pooled. No person or school is selected by this calculation.")
    st.subheader("Compare the three scenarios")
    result = resource_table(cases)
    table(result[["scenario","required_learners","funded_learners","uncovered","required_total_inr","shortfall_inr"]]
          .set_axis(["Scenario","Demand","Covered","Uncovered","Full cost · ₹","Gap · ₹"],axis=1))
    p,q=st.columns(2)
    p.download_button("Download planning brief",printable(series,a,cases).encode("utf-8"),
                      "planning-brief.html","text/html",type="primary")
    with q:
        download("Download resource table", result, "resource-scenarios")
    st.caption("The brief is a standalone HTML report with settings, evidence and all three outcomes. "
               "Open it in a browser to print or save as PDF.")


def methods(series):
    st.subheader("What the numbers represent")
    st.markdown(f"""The Ministry of Education's [reply to Lok Sabha question 1405]({SOURCE}) supplies ten school years of government-school totals. The Indian total includes Andhra Pradesh. School counts describe the institutional network. Neither classroom stock nor local vacancies are measured.

**Source checks.** Girls and boys reconcile to the published totals. All 26 [district rows]({SOURCE}#page=8) reconcile to the Andhra Pradesh totals for the last two years. [Reporting changed in 2022–23]({METHOD}) from school totals to individual reporting. We use published aggregates only.

**Forecast selection.** Each one-year validation step uses only records from earlier years, starting with four observations. MAE averages absolute misses, RMSE gives larger misses more weight, and sMAPE scales misses by the average magnitude of actual and predicted enrollment. The lowest MAE wins. The final year is reserved before refitting for three planning horizons.

**Scenario design.** Expected demand equals the baseline cohort multiplied by projected regional enrollment divided by recorded 2024–25 enrollment. The lower and higher cases apply a negative or positive annual spread compounded from the baseline. These sensitivity checks carry no probability estimates.

**Budget design.** SciPy maximizes the number of complete packages under classroom, teaching and cost constraints. Each additional room and teacher is a whole unit. Remaining funds may fall short of the next resource step. The calculation covers one year and omits existing payroll, logistics, inflation and differences between schools.""")
    st.subheader("How to use the results")
    note("Validate local rosters, room condition and approved unit prices before comparing plans. "
         "Do not use this demonstration to make staffing or student eligibility decisions.")
    st.markdown(f"[Executive report]({REPO}/blob/main/REPORT.md) · [Source audit]({REPO}/blob/main/DATA.md) · "
                f"[Notebook]({REPO}/blob/main/Study.ipynb)")
    region = series["region"]
    filename = region.lower().replace(" ", "-") + "-analysis.json"
    st.download_button(f"Download regional analysis · {region}", json.dumps(series, indent=2),
                       filename, "application/json", key=f"analysis_{region}", on_click="ignore")


logo = b64encode(b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 36 34">
<path fill="#08786B" d="M1 14L18 4l17 10v3H1zM3 28h30v4H3z"/>
<path stroke="#16384D" stroke-width="5" d="M7 19v7m11-7v7m11-7v7"/>
<circle cx="18" cy="12" r="2.5" fill="#FFD16D"/></svg>""").decode("ascii")
st.html(f"""<header class="rp-mast">
<img width="34" height="32" alt="" src="data:image/svg+xml;base64,{logo}">
School planning lab <small>India &nbsp; / &nbsp; Government schools</small></header>
<div class="rp-title"><h1>School resource planning</h1>
<p>Explore enrollment, compare forecasts and test what a fixed budget could cover.</p></div>""")
views = {"Overview":overview,"Forecast":evaluation,"Budget":planner,"Methods":methods}
nav,select=st.columns([2,1])
view=nav.segmented_control("Section",list(views),key="view",default="Overview",required=True,
                           width="stretch",label_visibility="collapsed")
region=select.selectbox("Reference region",REGIONS,key="region",label_visibility="collapsed")
views[view](panel[region])
st.divider()
st.caption(f'Independent prototype · [Official tables]({SOURCE}) · [Sravani Veerapareddy]({REPO}) · '
           'AI-assisted development · No private records')
