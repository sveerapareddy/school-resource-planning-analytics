"""Responsive Plotly figures. All information is also available in tables."""

import plotly.graph_objects as go

TEAL = "#08786B"
NAVY = "#183951"
GOLD = "#DC9A24"
RED = "#AC4C2A"


def finish(fig, height=275):
    fig.update_layout(template="none", height=height, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", margin=dict(l=12,r=16,t=18,b=10),
                      font=dict(family="Arial, sans-serif", color=NAVY, size=13),
                      hoverlabel=dict(bgcolor=NAVY, font_color="white"),
                      showlegend=False, hovermode="closest")
    fig.update_xaxes(automargin=True, showgrid=False, fixedrange=True, zeroline=False)
    fig.update_yaxes(automargin=True, gridcolor="#E0E9E7", fixedrange=True, zeroline=False)
    return fig


def annual(rows, field, expanded=False):
    x = list(range(len(rows)))
    y = [row[field] for row in rows]
    year = [r["year"] for r in rows]
    colors = dict(enrollment=TEAL, schools=NAVY, learners_per_school=RED)
    color = colors[field]
    hover = "%{customdata}<br>" + ("%{y:.1f}" if field=="learners_per_school" else "%{y:,.0f}") + "<extra></extra>"
    fig = go.Figure(go.Scatter(x=x,y=y,customdata=year,hovertemplate=hover,mode="lines+markers",
        line=dict(width=3,color=color),marker=dict(size=9,color=color,line=dict(color="white",width=1.5))))
    fig.add_vline(x=6.5, line_dash="dot", line_width=1.6, line_color=GOLD)
    low = min(y)*.98 if expanded else min(y)-(max(y)-min(y))*.25
    high = max(y)+(max(y)-min(y))*.25
    fig.update_yaxes(range=[low,high],nticks=6,
                     tickformat=",.0f" if field=="schools" else "~s" if field=="enrollment" else ".1f")
    ticks = [0,3,6,9]
    fig.update_xaxes(tickvals=ticks,ticktext=[year[i][:4] for i in ticks],range=[-.6,9.6])
    return finish(fig)


def projection(data, name):
    rows = data["history"]
    values = [r["enrollment"] for r in rows]
    fig=go.Figure()
    fig.add_scatter(x=list(range(10)), y=values, customdata=[r["year"] for r in rows],
                    mode="lines+markers",line=dict(color=TEAL,width=3),
                    hovertemplate="%{customdata}<br>Recorded %{y:,.0f}<extra></extra>")
    fig.add_scatter(x=[9,10,11,12], y=[values[-1], *data["projections"][name]],
                    customdata=[rows[-1]["year"], *data["future"]], mode="lines+markers",
                    line=dict(color=RED,dash="dash",width=3),marker=dict(symbol="diamond",size=9),
                    hovertemplate="%{customdata}<br>%{y:,.0f}<extra></extra>")
    fig.add_vrect(x0=9.1,x1=12.4,line_width=0,fillcolor="rgba(230,170,70,0.12)",layer="below")
    fig.update_xaxes(range=[-.5,12.6], tickvals=[0,3,6,9,12],
                     ticktext=["2015","2018","2021","2024","2027"])
    fig.update_yaxes(tickformat="~s",nticks=5)
    return finish(fig)


def errors(data):
    rows = sorted(data["scores"],key=lambda r:r["mae"],reverse=True)
    names = {"Last value":"Last value","Linear trend":"Trend","Three-year mean":"3-yr mean",
             "Exponential smoothing":"Smoothing"}
    values=[r["mae"] for r in rows]
    fig=go.Figure(go.Bar(y=[names[r["model"]] for r in rows], x=values,orientation="h",
                 marker_color=[TEAL if r["model"]==data["selected"] else "#8BA8B6" for r in rows],
                 text=[f'{v/1e6:.2f}M' if v>1e6 else f'{v/1e3:,.0f}K' for v in values],
                 textposition="outside",textfont_size=13,customdata=[r["model"] for r in rows],
                 hovertemplate="%{customdata}<br>MAE %{x:,.1f}<extra></extra>"))
    fig.update_xaxes(range=[0,max(values)*1.44],visible=False)
    fig.update_layout(bargap=.5)
    return finish(fig).update_yaxes(showgrid=False)


def cost_chart(result, cap):
    labels = ["Lower", "Expected", "Higher"]
    costs = [r["required"]["total_inr"]/100000 for r in result]
    fig = go.Figure(go.Bar(x=labels, y=costs, text=[f"{c:,.2f}" for c in costs],
                    marker_color=[TEAL,NAVY,GOLD],textposition="outside",
                    hovertemplate="%{x}<br>₹%{y:,.2f} lakh<extra></extra>"))
    fig.add_hline(y=cap/100000, line_dash="dot",line_color=RED,line_width=2)
    fig.update_yaxes(range=[0,1.25*max([cap/100000,*costs])])
    fig.update_layout(bargap=.4)
    return finish(fig,260)


def cohort_chart(paths):
    fig=go.Figure()
    for key,color,symbol in (("High growth",GOLD,"triangle-up"),("Expected",NAVY,"circle"),
                             ("Conservative",TEAL,"triangle-down")):
        fig.add_scatter(x=[p["year"] for p in paths],y=[p[key] for p in paths],
                        mode="lines+markers",marker=dict(symbol=symbol,size=10),
                        line=dict(color=color,width=2.5),name=key,
                        hovertemplate=key+"<br>%{x} · %{y:,.0f}<extra></extra>")
    fig.update_yaxes(tickformat=",.0f",nticks=5)
    return finish(fig,260)
