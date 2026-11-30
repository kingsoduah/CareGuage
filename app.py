"""CareGauge: how health systems carry strain, absorb shocks, recover and use resources.

Built on the 10Alytics Global Hackathon 2026 Health Track dataset (synthetic).
Run `python analysis/pipeline.py` first to refresh outputs/, then `streamlit run app.py`.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parent
OUT, DATA = ROOT / "outputs", ROOT / "data"
FOOTER = "Synthetic data: every performance, workforce and spending figure is simulated for the 10Alytics challenge."
INK, TEAL, AMBER, RED, GREY = "#1D2622", "#0F6E6E", "#C98A1B", "#B4442F", "#8A948F"
PHASE_COL = {"Pre-Pandemic": "#E6EEE9", "Acute Pandemic": "#F6E3DC", "Recovery": "#F5ECD8", "Post-Pandemic": "#E3ECF1"}
STATUS_COL = {"Recovered": TEAL, "Partly recovered": AMBER, "Not recovered": RED}

st.set_page_config(page_title="CareGauge", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1200px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.cg-card {background:#fff; border:1px solid #DDE3DF; border-radius:10px; padding:16px 18px; height:100%;}
.cg-card .lab {font-size:0.82rem; color:#55615B; margin-bottom:4px;}
.cg-card .num {font-size:1.55rem; font-weight:650; color:#1D2622; line-height:1.1;}
.cg-card .sub {font-size:0.85rem; color:#55615B; margin-top:6px;}
.cg-note {background:#EEF1EE; border-radius:8px; padding:12px 16px; font-size:0.95rem; color:#2B3530;}
.cg-foot {font-size:0.75rem; color:#7A847F; margin-top:-8px; margin-bottom:18px;}
</style>""", unsafe_allow_html=True)


# ------------------------------------------------------------------ data
@st.cache_data
def load():
    S = pd.read_csv(OUT / "country_scorecard.csv", index_col=0)
    cq = pd.read_csv(OUT / "country_quarter.csv")
    d = pd.read_csv(DATA / "date.csv", encoding="utf-8-sig")[["date_id", "quarter_start_date"]]
    cq = cq.merge(d, on="date_id")
    cq["quarter_start_date"] = pd.to_datetime(cq.quarter_start_date)
    wfy = pd.read_csv(OUT / "workforce_country_year.csv")
    pts = pd.read_csv(OUT / "a4_vacancy_vs_burnout_points.csv")
    W = pd.read_csv(OUT / "waste_capacity_lens.csv", index_col=0)
    dz = pd.read_csv(OUT / "a5_cvd_diabetes_by_who_region.csv")
    ca = pd.read_csv(OUT / "a5_cancer_hic_vs_lic.csv")
    R = json.loads((OUT / "findings.json").read_text(encoding="utf-8"))
    return S, cq, wfy, pts, W, dz, ca, R


S, CQ, WFY, PTS, W, DZ, CA, R = load()
COUNTRIES = sorted(S.index)


# ------------------------------------------------------------------ helpers
def card(label, value, sub=""):
    st.markdown(f'<div class="cg-card"><div class="lab">{label}</div><div class="num">{value}</div>'
                f'<div class="sub">{sub}</div></div>', unsafe_allow_html=True)


def note(text):
    st.markdown(f'<div class="cg-note">{text}</div>', unsafe_allow_html=True)


def show(fig, height=380):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=40, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="#FFFFFF", font=dict(color=INK), legend=dict(orientation="h", y=-0.18),
                      colorway=[TEAL, AMBER, RED, "#3B6EA8", "#7A5BA6", GREY])
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="#EDF0EE")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    st.markdown(f'<div class="cg-foot">{FOOTER}</div>', unsafe_allow_html=True)


def shade_phases(fig):
    ph = CQ.drop_duplicates("date_id").sort_values("date_id")
    for name, g in ph.groupby("pandemic_phase", sort=False):
        x0 = g.quarter_start_date.min()
        x1 = g.quarter_start_date.max() + pd.offsets.QuarterEnd(0)
        fig.add_vrect(x0=x0, x1=x1, fillcolor=PHASE_COL[name], opacity=0.6, layer="below", line_width=0,
                      annotation_text=name, annotation_position="top left", annotation_font_size=10,
                      annotation_font_color="#55615B")
    return fig


def line_with_phases(df, y, title, ytitle, highlight=None):
    fig = go.Figure()
    fig = shade_phases(fig)
    if highlight:
        for c in highlight:
            g = df[df.country_name.eq(c)].sort_values("date_id")
            fig.add_trace(go.Scatter(x=g.quarter_start_date, y=g[y], name=c, mode="lines", line=dict(width=2.5)))
    else:
        g = df.groupby("quarter_start_date")[y].mean().reset_index()
        fig.add_trace(go.Scatter(x=g.quarter_start_date, y=g[y], name="All 32 countries", mode="lines",
                                 line=dict(color=TEAL, width=3)))
    fig.update_layout(title=title, yaxis_title=ytitle)
    return fig


def rank_of(col, c, ascending=False):
    return int(S[col].rank(ascending=ascending, method="min")[c])


# ------------------------------------------------------------------ pages
def page_home():
    st.title("CareGauge")
    st.markdown("#### How 32 health systems carried the pandemic, who recovered, and where capacity is being wasted")
    note("CareGauge is for people who run health systems: ministries, regional health boards, hospital managers. "
         "It answers four questions for every country, in numbers: <b>How overloaded are the hospitals now? "
         "How hard did COVID hit? Have they recovered? Do they get better results than countries with similar spending and staff?</b> "
         "It also estimates how many more patients the <i>same</i> beds could treat if patients did not stay longer "
         "than their peers or keep coming back, which is capacity gained without buying anything new.")
    st.write("")
    a, w, wk, sp = R["acute_shock"], R["elective"], R["workforce"], R["spending"]
    c1, c2, c3, c4 = st.columns(4)
    with c1: card("ICU beds occupied", f'{a["icu_pre_pct"]}% → {a["icu_acute_pct"]}%', "before COVID → acute phase")
    with c2: card("Emergency patients seen in 4 hours", f'{a["ed_worst_pct"]}%', f'lowest point, {a["ed_worst_quarter"]} (was {a["ed_pre_avg_pct"]}%)')
    with c3: card("Wait for planned surgery", f'{w["all_2019_weeks"]} → {w["all_2021_weeks"]} wks', "2019 → 2021")
    with c4: card("Staff burnout peak", f'{wk["burnout_by_year"][str(wk["burnout_peak_year"])]}', f'in {wk["burnout_peak_year"]}, on a 0 to 100 scale')
    st.write("")
    st.subheader("How CareGauge answers the Health Track")
    st.caption("SDG 12, responsible consumption and production: win capacity back from the beds, staff and supplies a "
               "system already has before buying more.")
    st.markdown("""
| The track asks | Where CareGauge answers it |
|---|---|
| Increase patient capacity | **Strain rank**; **What to do**: beds' worth freed and extra patients a year |
| Improve availability of essential supplies | Shorter stays and fewer readmissions free beds, staff time and consumables for the next patient (**What to do**, **Capacity and waste**) |
| Reduce wastage and unnecessary procurement | **Capacity and waste**: stays above peers and avoidable readmissions, the capacity to win back before procuring more |
| Reduce environmental impact | **What to do**: hazardous waste, energy and carbon per bed-day avoided, from published figures where they exist |
| Which systems are most under capacity strain | **Strain rank** (Overview, Country view) |
| Which have recovered | **Recovery rank** and label (surgery waits against pre-COVID) |
| Which use resources most efficiently relative to spending and workforce | **Efficiency rank** (results against countries with similar spending, doctors and nurses) |
| How well systems absorbed the pandemic shock | **Shock rank**, **Shock and recovery** page, pandemic profile model |
| Key factors and links between spending, workforce pressure, waits and length of stay | **What drives it**, **Links and drivers** |
""")
    st.write("")
    st.subheader("Where every country stands")
    st.caption("Each column is a rank from 1 to 32. Strain: 1 = least overloaded now, 32 = most overloaded. COVID shock: 1 = hit hardest. "
               "Recovery: 1 = closest to its pre-COVID level. Efficiency: 1 = best results compared with countries with similar spending and staff. "
               "Click a column to sort.")
    tbl = S[["who_region", "income_group", "strain_rank", "shock_rank", "recovery_rank", "efficiency_rank",
             "recovery_status", "cluster_name"]].rename(columns={
        "who_region": "WHO region", "income_group": "Income group", "strain_rank": "Strain rank",
        "shock_rank": "Shock rank", "recovery_rank": "Recovery rank", "efficiency_rank": "Efficiency rank",
        "recovery_status": "Surgery waits", "cluster_name": "Group"}).rename_axis("Country").sort_values("Strain rank", ascending=False)
    st.dataframe(tbl, width="stretch", height=420)
    st.markdown(f'<div class="cg-foot">{FOOTER}</div>', unsafe_allow_html=True)


def country_story(c):
    r = S.loc[c]
    peers = S[S.income_group.eq(r.income_group)]
    lines = []
    lines.append(f"**{c}** is a {r.income_group.lower()} country in the {r.who_region}, spending about "
                 f"**${r.health_spend_per_capita_usd:,.0f} per person** a year on health "
                 f"(its income group averages ${peers.health_spend_per_capita_usd.mean():,.0f}).")
    icu_pre, icu_acute = r.post_icu - r.gap_icu, r.post_icu - r.gap_icu + r.shock_icu
    if abs(r.shock_icu) < 2:
        icu_txt = (f"its ICU beds **barely changed**: {icu_pre:.1f}% full before COVID and {icu_acute:.1f}% during the "
                   f"acute phase ({r.shock_icu:+.1f} points)")
    else:
        icu_txt = (f"its ICU beds went from {icu_pre:.1f}% to {icu_acute:.1f}% full "
                   f"({r.shock_icu:+.1f} points)")
    wp = CQ[CQ.country_name.eq(c)].groupby("pandemic_phase").elective_wait_weeks.mean()
    w_pre, w_acu, w_rec, w_post = wp["Pre-Pandemic"], wp["Acute Pandemic"], wp["Recovery"], wp["Post-Pandemic"]
    lines.append(f"During the acute pandemic, {icu_txt}, and the wait for planned surgery rose from "
                 f"{w_pre:.1f} to {w_acu:.1f} weeks (**{r.shock_wait_pct:+.0f}%**). That shock ranks "
                 f"**{r.shock_rank} of 32** (1 = hit hardest).")
    peak = f" It peaked at {w_rec:.1f} weeks during recovery in 2022." if w_rec > max(w_acu, w_post) else ""
    verdict = {"Recovered": "**recovered**", "Partly recovered": "**partly recovered**",
               "Not recovered": "**not recovered**"}[r.recovery_status]
    lines.append(f"In 2023 to 2024 the wait averages **{w_post:.1f} weeks**, {abs(r.gap_wait_pct):.0f}% "
                 f"{'above' if r.gap_wait_pct >= 0 else 'below'} the {w_pre:.1f} weeks before COVID, so it has {verdict} "
                 f"(within 10% = recovered, within 40% = partly).{peak} "
                 f"{r.post_ed:.0f}% of emergency patients are now seen within 4 hours "
                 f"({'down' if r.gap_ed > 0 else 'up'} {abs(r.gap_ed):.0f} points on before COVID).")
    eff = "better" if r.efficiency_resid > 0 else "worse"
    lines.append(f"Compared with countries with similar spending, doctors and nurses ({r.eff_resource_group.lower()} third), "
                 f"its care results are **{eff}** "
                 f"(results rank {r.eff_output_avg_rank:.1f} against a peer average of {r.eff_peer_output_avg:.1f}): efficiency ranks "
                 f"**{r.efficiency_rank} of 32** (1 = best value).")
    if r.capacity_freed_pct > 0.5:
        lines.append(f"Patients stay {r.avg_length_of_stay_days:.1f} days on average against a typical "
                     f"{r.los_bench:.1f} for its income group. Matching that would free about "
                     f"**{r.capacity_freed_pct:.0f}% of bed capacity**, roughly {r.equiv_beds_freed:,.0f} beds' worth, "
                     f"with no new beds bought.")
    if r.avoidable_readm_per_1000_discharges > 0.5:
        lines.append(f"About **{r.avoidable_readm_per_1000_discharges:.1f} in every 1,000 discharged patients** come back as an "
                     f"emergency more often than at a typical peer: repeat care that uses beds, drugs and staff twice.")
    return lines


def page_country():
    st.title("Country view")
    c = st.selectbox("Pick a country", COUNTRIES, index=COUNTRIES.index("Nigeria"))
    r = S.loc[c]
    st.caption(f"{r.who_region} · {r.income_group} · {r.healthcare_model} · population {r.population_millions:,.1f} million · "
               f"group: {r.cluster_name}")
    c1, c2, c3, c4 = st.columns(4)
    with c1: card("Strain now", f"{r.strain_rank} of 32",
                  f"1 = least overloaded, 32 = most. Average rank {r.strain_avg_rank:.1f} (ICU {r.strain_rank_icu:g}, "
                  f"emergency {r.strain_rank_ed:g}, wait {r.strain_rank_wait:g})")
    with c2: card("COVID shock", f"{r.shock_rank} of 32",
                  f"1 = hit hardest. Average rank {r.shock_avg_rank:.1f} (ICU {r.shock_rank_icu:g}, emergency "
                  f"{r.shock_rank_ed:g}, wait {r.shock_rank_wait:g}, excess deaths {r.shock_rank_mort:g})")
    with c3: card("Recovery", f"{r.recovery_rank} of 32",
                  f"1 = surgery wait closest to pre-COVID. {r.recovery_status}: wait now "
                  f"{abs(r.gap_wait_pct):.0f}% {'above' if r.gap_wait_pct >= 0 else 'below'} its pre-COVID level")
    with c4: card("Efficiency", f"{r.efficiency_rank} of 32",
                  f"1 = best results for its spending and staff. Results rank {r.eff_output_avg_rank:.1f} vs "
                  f"{r.eff_resource_group.lower()} peers {r.eff_peer_output_avg:.1f} = {r.efficiency_resid:+.1f}")
    st.write("")
    st.subheader("What the numbers say")
    for ln in country_story(c):
        st.markdown(ln)
    st.subheader("Over time")
    compare = st.multiselect("Compare with", [x for x in COUNTRIES if x != c], default=[])
    sel = [c] + compare
    t1, t2, t3 = st.tabs(["Surgery waits", "Emergency 4-hour", "ICU occupancy"])
    with t1: show(line_with_phases(CQ, "elective_wait_weeks", "Median wait for planned surgery", "weeks", sel))
    with t2: show(line_with_phases(CQ, "ed_4hr_pct", "Emergency patients dealt with in 4 hours", "%", sel))
    with t3: show(line_with_phases(CQ, "icu_occupancy_pct", "ICU beds occupied", "%", sel))
    st.subheader("Staff")
    g = WFY[WFY.country_name.isin(sel)]
    a, b = st.columns(2)
    with a:
        show(px.line(g, x="survey_year", y="burnout_index", color="country_name", title="Staff burnout (0 to 100)",
                     labels={"survey_year": "", "burnout_index": "", "country_name": ""}), 320)
    with b:
        show(px.line(g, x="survey_year", y="vacancy_rate_pct", color="country_name", title="Clinical posts vacant (%)",
                     labels={"survey_year": "", "vacancy_rate_pct": "", "country_name": ""}), 320)


# ------------------------------------------------------------------ what to do
@st.cache_data
def load_todo():
    T = pd.read_csv(OUT / "what_to_do.csv", index_col=0)
    M = json.loads((OUT / "wait_burnout_model.json").read_text(encoding="utf-8"))
    A = json.loads((ROOT / "analysis" / "assumptions.json").read_text(encoding="utf-8"))
    return T, M, A


T_TODO, M_WAIT, ASSUME = load_todo()
EST = "Estimate: dataset figures × published averages."


def ordinal(n):
    n = int(n)
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suf}"


def big(x, unit=""):
    """Round a large number for a manager: 1,240 / 38,000 / 1.2 million / 3.4 billion."""
    u = f" {unit}" if unit else ""
    a = abs(x)
    if a < 0.05:
        return f"0{u}"
    if a >= 1e9:
        return f"{x / 1e9:,.1f} billion{u}"
    if a >= 1e6:
        return f"{x / 1e6:,.1f} million{u}"
    if a >= 1000:
        return f"{round(x, -2):,.0f}{u}"
    if a >= 10:
        return f"{x:,.0f}{u}"
    return f"{x:,.1f}{u}"


def factor(key, income):
    """Published per-bed-day factor for this income group, or None if no source covers it."""
    for f in ASSUME[key]:
        if income in f["applies_to"]:
            return f
    return None


def todo_issues(c):
    """Every candidate problem for a country: whether it counts, its rank among 32, and a plain sentence."""
    t, r = T_TODO.loc[c], S.loc[c]
    eff_rank = rank_of("efficiency_score", c)
    out = [
        dict(key="wait", ok=t.gap_wait_pct > 10, rank=t.rank_wait_pct,
             text=f"planned surgery waits average {t.wait_post:.1f} weeks in 2023 to 2024, {t.gap_wait_pct:.0f}% above "
                  f"the {t.wait_pre:.1f} weeks before COVID"),
        dict(key="ed", ok=t.gap_ed_pts > 0, rank=t.rank_ed_pts,
             text=f"{t.ed_post:.0f}% of emergency patients are dealt with within 4 hours, down {t.gap_ed_pts:.0f} points "
                  f"from {t.ed_pre:.0f}% before COVID"),
        dict(key="los", ok=t.gap_los_days > 0.05, rank=t.rank_los_days,
             text=f"patients stay {t.los_post:.1f} days on average, {t.gap_los_days:.1f} days longer than the typical "
                  f"{t.los_bench:.1f} days in its income group"),
        dict(key="readm", ok=t.gap_readm_pts > 0.05, rank=t.rank_readm_pts,
             text=f"{t.readm_post:.1f}% of discharged patients come back as an emergency within 30 days, against a "
                  f"typical {t.readm_bench:.1f}% in its income group"),
        dict(key="burnout", ok=t.gap_burnout_pts > 1, rank=t.rank_burnout_pts,
             text=f"staff burnout is {t.burnout_now:.0f} out of 100, up {t.gap_burnout_pts:.1f} points on before COVID"),
        dict(key="vacancy", ok=t.gap_vacancy_pts > 0, rank=t.rank_vacancy_pts,
             text=f"{t.vacancy_now:.1f}% of funded clinical posts are empty, against a 32-country average of "
                  f"{t.vacancy_avg32:.1f}%"),
        dict(key="eff", ok=eff_rank >= 22, rank=t.rank_efficiency,
             text=f"its care results trail countries with similar spending and staff: efficiency ranks {eff_rank} of 32 (1 = best value)"),
    ]
    return out


def todo_actions(c):
    t, r = T_TODO.loc[c], S.loc[c]
    b1 = M_WAIT["country_fe"]["weeks_per_burnout_point"]
    wk = R["workforce"]
    top_driver = next(iter(R["drivers"]["elective_wait_weeks"]["importance"]))
    acts = []
    if t.gap_wait_pct > 10:
        acts.append(dict(rank=t.rank_wait_pct, title="Clear the surgery backlog",
                         num=f"{t.wait_post:.1f} weeks",
                         sub=f"median wait in 2023 to 2024, {t.gap_wait_pct:.0f}% above the {t.wait_pre:.1f} weeks before COVID.",
                         gap=f"{ordinal(t.rank_wait_pct)} largest backlog gap of 32",
                         why=f"Within the same country, waits rose and fell with staff burnout: the data points to about "
                             f"{b1:.1f} more weeks of waiting for each extra point of burnout. That is an association, not proof of cause."))
    if t.gap_los_days > 0.05:
        acts.append(dict(rank=t.rank_los_days, title="Shorten hospital stays toward the income-group typical",
                         num=f"{t.los_post:.1f} days",
                         sub=f"average stay, against a typical {t.los_bench:.1f} days in its income group.",
                         gap=f"{ordinal(t.rank_los_days)} largest gap of 32",
                         why=f"Matching the typical stay would free about {r.capacity_freed_pct:.0f}% of bed capacity, roughly "
                             f"{big(r.equiv_beds_freed)} beds' worth, with no new beds bought."))
    if t.gap_readm_pts > 0.05:
        acts.append(dict(rank=t.rank_readm_pts, title="Cut avoidable 30-day readmissions",
                         num=f"{t.readm_post:.1f}%",
                         sub=f"of discharged patients readmitted as an emergency within 30 days, against a typical "
                             f"{t.readm_bench:.1f}%.",
                         gap=f"{ordinal(t.rank_readm_pts)} largest gap of 32",
                         why=f"That is about {t.gap_readm_pts * 10:.1f} extra emergency returns per 1,000 discharged patients. "
                             f"Each one uses a bed, staff time and supplies a second time."))
    if t.gap_burnout_pts > 1 or t.gap_vacancy_pts > 0:
        rk = min(t.rank_burnout_pts, t.rank_vacancy_pts)
        drv = ("In the driver model, burnout is the factor that goes together most with longer surgery waits. "
               if top_driver == "burnout_index" else "")
        acts.append(dict(rank=rk, title="Reduce staff burnout and fill vacancies",
                         num=f"{t.burnout_now:.0f} / 100",
                         sub=f"staff burnout in 2024, {t.gap_burnout_pts:+.1f} points on before COVID; {t.vacancy_now:.1f}% of posts "
                             f"vacant (32-country average {t.vacancy_avg32:.1f}%).",
                         gap=f"{ordinal(rk)} largest gap of 32",
                         why=drv + f"Where burnout is higher, vacancies are higher too: about {wk['vacancy_pts_per_10_burnout']} "
                                   f"more points of vacancies per 10 points of burnout."))
    return sorted(acts, key=lambda a: a["rank"])[:3]


def foot(estimate=False):
    extra = f" {EST}" if estimate else ""
    st.markdown(f'<div class="cg-foot" style="margin-top:12px">{FOOTER}{extra}</div>', unsafe_allow_html=True)


TODO_CSS = """
<style>
.td-lead {font-size:1.02rem; color:#55615B; margin:-6px 0 14px;}
.td-problem {background:#fff; border:1px solid #DDE3DF; border-left:4px solid #0F6E6E; border-radius:10px;
             padding:14px 18px; margin:6px 0 18px; font-size:1.02rem; line-height:1.55; color:#1D2622;}
.td-problem .k {display:block; font-size:0.78rem; font-weight:600; letter-spacing:0.04em; text-transform:uppercase;
                color:#0F6E6E; margin-bottom:4px;}
.td-act {display:grid; grid-template-columns:2.2rem 1fr auto; gap:4px 16px; align-items:center; background:#fff;
         border:1px solid #DDE3DF; border-radius:10px; padding:14px 18px; margin-top:10px;}
.td-act .n {width:2rem; height:2rem; border-radius:8px; background:#E6EEE9; color:#0F6E6E; font-weight:700;
            display:flex; align-items:center; justify-content:center;}
.td-act .t {font-weight:600; font-size:1.02rem; color:#1D2622;}
.td-act .s {font-size:0.88rem; color:#55615B; margin-top:2px;}
.td-act .v {text-align:right;}
.td-act .v .num {font-size:1.6rem; font-weight:650; color:#1D2622; line-height:1.1; white-space:nowrap;}
.td-act .v .g {font-size:0.8rem; color:#0F6E6E; margin-top:2px; white-space:nowrap;}
.td-grid {display:grid; gap:12px; grid-template-columns:repeat(2, minmax(0, 1fr)); margin:6px 0 4px;}
.td-c {background:#fff; border:1px solid #DDE3DF; border-radius:10px; padding:14px 16px;}
.td-c .lab {font-size:0.82rem; color:#55615B;}
.td-c .num {font-size:1.5rem; font-weight:650; color:#1D2622; line-height:1.2; margin-top:2px;}
.td-c .sub {font-size:0.82rem; color:#55615B; margin-top:4px;}
.td-h {font-weight:600; font-size:1rem; color:#1D2622; margin:4px 0 2px;}
.td-quiet {font-size:0.84rem; color:#7A847F; margin:8px 0 2px;}
.td-bd {font-size:0.92rem; color:#2B3530; margin:2px 0 6px;}
@media (max-width: 640px) {
  .td-act {grid-template-columns:2.2rem 1fr; align-items:start;}
  .td-act .v {grid-column:2; text-align:left;}
  .td-grid {grid-template-columns:1fr;}
}
</style>"""


def todo_card(lab, num, sub=""):
    return f'<div class="td-c"><div class="lab">{lab}</div><div class="num">{num}</div><div class="sub">{sub}</div></div>'


def todo_reset(c, vals):
    for k, v in vals.items():
        st.session_state[f"{k}_{c}"] = v


def page_todo():
    st.markdown(TODO_CSS, unsafe_allow_html=True)
    st.title("What to do")
    st.markdown('<div class="td-lead">A short to-do list for a health board or ministry, and a way to test what a change '
                'would give back.</div>', unsafe_allow_html=True)
    pick, _ = st.columns([1, 2])
    with pick:
        c = st.selectbox("Pick a country", COUNTRIES, index=COUNTRIES.index("Nigeria"), key="todo_country")
    t, r = T_TODO.loc[c], S.loc[c]
    inc = r.income_group

    # ---- main problem
    iss = sorted([i for i in todo_issues(c) if i["ok"]], key=lambda i: i["rank"])[:2]
    if iss:
        parts = [f"{i['text']} ({ordinal(i['rank'])} largest gap of the 32 countries)" for i in iss]
        body = f"In <b>{c}</b>, " + parts[0] + "."
        if len(parts) > 1:
            body += " Also, " + parts[1] + "."
        body = body[0].upper() + body[1:]
    else:
        body = f"{c} is at or better than its reference on every measure checked here."
    st.markdown(f'<div class="td-problem"><span class="k">Main problem</span>{body}</div>', unsafe_allow_html=True)

    tab_act, tab_test = st.tabs(["Actions", "Test a change"])

    # ---- actions
    with tab_act:
        st.caption("Each gap is placed 1 to 32 against the other countries (1 = largest gap). The action with the "
                   "largest gap comes first. An action is listed only where the country is worse than its reference.")
        acts = todo_actions(c)
        if acts:
            for i, a in enumerate(acts, 1):
                st.markdown(f'<div class="td-act"><div class="n">{i}</div>'
                            f'<div><div class="t">{a["title"]}</div><div class="s">{a["sub"]}</div></div>'
                            f'<div class="v"><div class="num">{a["num"]}</div><div class="g">{a["gap"]}</div></div></div>',
                            unsafe_allow_html=True)
                with st.expander("Why"):
                    st.markdown(a["why"])
        else:
            note("No action qualifies: this country is at or better than its reference on all four.")
        foot()

    # ---- what-if
    occ_f = factor("bed_occupancy_pct", inc)
    b1, b2 = M_WAIT["country_fe"]["weeks_per_burnout_point"], M_WAIT["country_and_year_fe"]["weeks_per_burnout_point"]
    max_bo = float(np.floor(max(t.gap_burnout_pts, 0)))
    max_los = float(np.floor(max(t.los_post - t.los_floor, 0) * 10) / 10)
    max_rd = float(np.floor(max(t.readm_post - t.readm_floor, 0) * 10) / 10)
    defaults = {"bo": min(2.0, max_bo), "los": min(0.5, max_los), "rd": min(1.0, max_rd)}
    with tab_test:
        left, right = st.columns([1, 2], gap="large")
        with left:
            with st.container(border=True):
                st.markdown('<div class="td-h">Your change</div>', unsafe_allow_html=True)
                if max_bo >= 1:
                    bo = st.slider("Cut staff burnout by", 0.0, max_bo, defaults["bo"], 1.0, format="%d points",
                                   key=f"bo_{c}")
                else:
                    bo = 0.0
                    st.caption("Burnout is already at its pre-COVID level, so there is nothing to test here.")
                if max_los >= 0.1:
                    los_cut = st.slider("Shorten average stay by", 0.0, max_los, defaults["los"], 0.1,
                                        format="%.1f days", key=f"los_{c}")
                else:
                    los_cut = 0.0
                    st.caption("Stays are already the shortest of the 32 countries.")
                if max_rd >= 0.1:
                    rd_cut = st.slider("Cut readmission rate by", 0.0, max_rd, defaults["rd"], 0.1,
                                       format="%.1f percentage points", key=f"rd_{c}")
                else:
                    rd_cut = 0.0
                    st.caption("Readmissions are already the lowest of the 32 countries.")
                st.button("Reset", type="tertiary", key=f"reset_{c}", on_click=todo_reset, args=(c, defaults))
            st.caption("Each slider stops at a level the data shows is reachable: burnout at the "
                       "country's own pre-COVID level, stays and readmissions at the lowest level any of the 32 countries "
                       "reached after the pandemic.")

        L, beds = t.los_post, t.beds_total
        occ = occ_f["value"] / 100
        disch = beds * occ * 365 / L
        beds_freed = beds * los_cut / L
        extra_pat = beds * occ * 365 * (1 / (L - los_cut) - 1 / L)
        readm_avoided = disch * rd_cut / 100
        wait_drop = b1 * bo
        new_wait = max(t.wait_post - wait_drop, t.wait_pre)
        bed_days = disch * los_cut + readm_avoided * (L - los_cut)

        with right:
            st.markdown('<div class="td-h">Patients and capacity</div>', unsafe_allow_html=True)
            st.markdown('<div class="td-grid">'
                        + todo_card("Beds' worth freed", big(beds_freed), f"of {big(beds)} beds, from {los_cut:.1f} fewer days per stay")
                        + todo_card("Extra patients a year", big(extra_pat), f"if freed beds are filled, at {occ_f['value']:.0f}% bed occupancy")
                        + todo_card("Readmissions avoided a year", big(readm_avoided), f"of about {big(disch)} discharges a year")
                        + todo_card("Surgery wait, shorter by", f"{wait_drop:.1f} weeks" if bo else "no change",
                                    f"{t.wait_post:.1f} → {new_wait:.1f} weeks")
                        + '</div>', unsafe_allow_html=True)

            st.markdown('<div class="td-h" style="margin-top:18px">Supplies, environment and money</div>',
                        unsafe_allow_html=True)
            st.markdown(f'<div class="td-bd">These follow from <b>{big(bed_days)} bed-days avoided a year</b>: shorter stays '
                        f'for the same patients, plus the stays that avoided readmissions would have used.</div>',
                        unsafe_allow_html=True)
            rows = [("hazardous_waste_kg_per_bed_day", "Hazardous clinical waste avoided", "hazardous clinical waste",
                     lambda v: big(v / 1000, "tonnes")),
                    ("energy_kwh_per_bed_day", "Energy saved", "energy", lambda v: big(v / 1000, "MWh")),
                    ("carbon_kg_co2e_per_bed_day", "Carbon avoided", "carbon", lambda v: big(v / 1000, "t CO2e")),
                    ("supplies_usd_per_bed_day", "Supplies and equipment spend", "supplies and equipment",
                     lambda v: "$" + big(v))]
            cards, missing = [], []
            for key, lab, short, fmt in rows:
                f = factor(key, inc)
                if f is None:
                    missing.append(short)
                else:
                    cards.append(todo_card(lab, fmt(bed_days * f["value"]),
                                           f"a year, at {f['value']:g} {f['short_unit']} per bed-day ({f['cite']}, {f['year']})"))
            cost = ASSUME["cost_per_bed_day_intl_usd_2010"]
            unit_cost = cost["values"].get(c)
            if unit_cost is not None:
                cards.append(todo_card("Value of bed-days released", "I$" + big(bed_days * unit_cost),
                                       f"a year, at I${unit_cost:,.0f} per bed-day"))
            if cards:
                st.markdown('<div class="td-grid">' + "".join(cards) + '</div>', unsafe_allow_html=True)
            if missing:
                st.markdown(f'<div class="td-quiet">No published per bed-day figure yet for {inc.lower()} countries: '
                            f'{", ".join(missing)}.</div>', unsafe_allow_html=True)
            if unit_cost is None:
                st.markdown('<div class="td-quiet">No published bed-day cost found for this country.</div>',
                            unsafe_allow_html=True)

            with st.expander("How these are calculated"):
                st.markdown(
                    "- A **bed-day** is one patient in one bed for one day: it is the unit that uses staff time, supplies, "
                    "power and money.\n"
                    f"- Bed occupancy is not in the dataset. We use {occ_f['value']:g}% for {inc.lower()} countries "
                    f"({occ_f['cite']}, {occ_f['year']}).\n"
                    f"- Surgery wait: estimate based on association; {b2 * bo:.1f} weeks if the shared pandemic swing is "
                    f"removed. The wait estimate never goes below the country's pre-COVID wait of {t.wait_pre:.1f} weeks.\n"
                    "- Filling freed beds with new patients (the extra-patients card) reuses the avoided bed-days instead, "
                    "so read the two as alternatives, not a sum.\n"
                    + (f"- Value of bed-days uses I${unit_cost:,.0f} per bed-day (WHO-CHOICE, 2010 international dollars, "
                       "drugs excluded).\n" if unit_cost is not None else "")
                    + "- The money figure values the bed time released. Staff and buildings are paid for either way in the "
                    "short run, so it is capacity worth that much, not cash that leaves the budget. Factors from a single "
                    "hospital or country are labelled on the Method page.")
        foot(estimate=True)


def page_shock():
    st.title("Pandemic shock and recovery")
    note("<b>How to read this page.</b> The shaded bands mark the four phases in the data: before COVID "
         "(2018 to early 2020), the acute pandemic (mid 2020 to late 2021), recovery (2022) and after (2023 to 2024). "
         "A health system <i>absorbed</i> the shock if its numbers moved little; it <i>recovered</i> if they came back.")
    a = R["acute_shock"]
    st.subheader("1. ICU beds filled up")
    icu = pd.read_csv(OUT / "a1_icu_pre_vs_acute.csv", index_col=0).sort_values("change_pts")
    fig = go.Figure(go.Bar(y=icu.index, x=icu.change_pts, orientation="h", marker_color=TEAL))
    fig.update_layout(title=f"Rise in ICU occupancy, before COVID → acute phase (percentage points). All countries: "
                            f"{a['icu_pre_pct']}% → {a['icu_acute_pct']}%", xaxis_title="points")
    show(fig, 640)
    st.subheader("2. Emergency care fell furthest after the peak, not during it")
    st.markdown(f"Before COVID, {a['ed_pre_avg_pct']}% of emergency patients were dealt with in 4 hours. "
                f"The lowest point was **{a['ed_worst_quarter']} at {a['ed_worst_pct']}%**, during recovery.")
    _ed = pd.read_csv(OUT / "a1_ed_by_quarter.csv").assign(change=lambda d: d.ed_4hr_pct.diff())
    _drop = _ed.loc[_ed.change.idxmin()]
    st.markdown(f"The **biggest fall in a single quarter** came in **{_drop.year_quarter}**: down "
                f"**{abs(_drop.change):.1f} points** in three months, to {_drop.ed_4hr_pct:.1f}%.")
    show(line_with_phases(CQ, "ed_4hr_pct", "Emergency patients dealt with in 4 hours, all 32 countries", "%"))
    st.subheader("3. Respiratory illness came back down")
    st.markdown(f"It peaked in **{a['resp_peak_quarter']} at {a['resp_peak_pct']}%** of people (before COVID: {a['resp_pre_avg_pct']}%), "
                f"and was back in its normal range by **{a['resp_back_to_pre_band_quarter']}**.")
    _rp = pd.read_csv(OUT / "a1_respiratory_by_quarter.csv").groupby("pandemic_phase", sort=False).respiratory_illness_pct.mean()
    st.markdown("Average by phase: " + ", ".join(f"{k} **{v:.2f}%**" for k, v in _rp.items()) + ".")
    show(line_with_phases(CQ, "respiratory_illness_pct", "People with a respiratory consultation in the quarter", "%"))
    st.subheader("4. The surgery backlog: who recovered")
    e = R["elective"]
    st.markdown(f"Across all countries the wait went from **{e['all_2019_weeks']} weeks in 2019 to {e['all_2021_weeks']} in 2021**. "
                f"The typical country's wait rose {e['median_pct_change']:.0f}%, and **{e['countries_within_10pts_of_median']} countries** "
                f"moved by a similar amount (within 10 points of that).")
    ch = pd.read_csv(OUT / "a2_elective_2019_vs_2021.csv", index_col=0).sort_values("change_weeks")
    fig = go.Figure(go.Bar(y=ch.index, x=ch.change_weeks, orientation="h", marker_color=AMBER))
    fig.update_layout(title="Extra weeks of waiting, 2021 vs 2019", xaxis_title="weeks")
    show(fig, 640)
    st.markdown("**Sweden, Norway, Denmark, Finland and Germany after 2021**")
    show(line_with_phases(CQ, "elective_wait_weeks", "Surgery waits, quarter by quarter", "weeks",
                          ["Sweden", "Norway", "Denmark", "Finland", "Germany"]))
    st.markdown("**United Kingdom against its 2019 level and the EU**")
    uk = pd.read_csv(OUT / "a2_uk_vs_eu_waits.csv", index_col=0)
    fig = go.Figure([go.Bar(x=uk.index, y=uk.uk_wait, name="United Kingdom", marker_color=RED),
                     go.Bar(x=uk.index, y=uk.eu_wait, name="EU members", marker_color=GREY)])
    fig.add_hline(y=uk.uk_wait.loc[2019], line_dash="dash", line_color=INK, annotation_text="UK 2019 level")
    fig.update_layout(barmode="group", title="Surgery wait, weeks", yaxis_title="weeks")
    show(fig)
    st.subheader("5. Health spending: United Kingdom against the EU")
    sp = R["spending"]
    st.markdown(f"Across 2018 to 2024 the UK spent **${sp['uk_period_avg']:,} per person** a year on health, against "
                f"**${sp['eu_period_avg']:,}** for the EU member countries (population-weighted): "
                f"**{abs(sp['gap_pct_period']):.1f}% {'less' if sp['gap_pct_period'] < 0 else 'more'}**.")
    spy = pd.read_csv(OUT / "a3_uk_vs_eu_spend.csv", index_col=0)
    fig = go.Figure([go.Bar(x=spy.index, y=spy.uk, name="United Kingdom", marker_color=RED),
                     go.Bar(x=spy.index, y=spy.eu, name="EU members", marker_color=GREY)])
    fig.update_layout(barmode="group", title="Health spending per person, USD a year", yaxis_title="USD")
    show(fig)
    st.dataframe(spy.rename(columns={"uk": "UK (USD)", "eu": "EU (USD)", "gap_pct": "UK vs EU (%)"}).round(1), width="stretch")
    st.subheader("6. Groups found by the model")
    note("We asked a clustering model to group the countries by how hard they were hit and how far they have come back, "
         f"using eight measures. It found {R['clusters']['k']} groups. The separation is moderate "
         f"(silhouette {R['clusters']['silhouette']}, where 1 is perfectly separate), so treat the groups as a guide.")
    fig = px.scatter(S.reset_index(), x="shock_score", y="recovery_score", color="cluster_name", text="country_name",
                     labels={"shock_score": "COVID shock (higher = hit harder)", "recovery_score": "Recovery (higher = closer to pre-COVID)",
                             "cluster_name": ""}, color_discrete_sequence=[TEAL, AMBER, RED])
    fig.update_traces(textposition="top center", textfont_size=10, marker_size=10)
    show(fig, 560)


def page_workforce():
    st.title("The workforce under strain")
    wk = R["workforce"]
    note(f"Burnout is a 0 to 100 survey score of how exhausted staff are. Vacancy is the share of funded clinical posts nobody fills. "
         f"Burnout peaked in <b>{wk['burnout_peak_year']}</b>. Where burnout is higher, vacancies are higher too: "
         f"every 10 points of burnout comes with about <b>{wk['vacancy_pts_per_10_burnout']} more points of vacancies</b> "
         f"(correlation {wk['vacancy_burnout_r']}, across {wk['n_region_years']:,} region-years). Correlation does not prove "
         f"one causes the other.")
    by = pd.read_csv(OUT / "a4_burnout_vacancy_by_year.csv")
    a, b = st.columns(2)
    with a:
        show(px.bar(by, x="survey_year", y="burnout_index", title="Average staff burnout by year",
                    labels={"survey_year": "", "burnout_index": ""}, color_discrete_sequence=[TEAL]), 320)
    with b:
        show(px.bar(by, x="survey_year", y="vacancy_rate_pct", title="Average vacancy rate by year (%)",
                    labels={"survey_year": "", "vacancy_rate_pct": ""}, color_discrete_sequence=[AMBER]), 320)
    fig = px.scatter(PTS, x="burnout_index", y="vacancy_rate_pct", opacity=0.35,
                     title="Every region, every survey year: burnout against vacancies",
                     labels={"burnout_index": "Burnout (0 to 100)", "vacancy_rate_pct": "Vacant posts (%)"},
                     color_discrete_sequence=[TEAL])
    m, k = np.polyfit(PTS.burnout_index, PTS.vacancy_rate_pct, 1)
    xs = np.array([PTS.burnout_index.min(), PTS.burnout_index.max()])
    fig.add_trace(go.Scatter(x=xs, y=m * xs + k, mode="lines", name="Trend", line=dict(color=INK, width=2)))
    show(fig, 460)
    st.subheader("United Kingdom against the EU")
    uv = pd.DataFrame({"United Kingdom": wk["uk_vacancy_by_year"], "EU members": wk["eu_vacancy_by_year"]})
    fig = go.Figure([go.Bar(x=uv.index, y=uv["United Kingdom"], name="United Kingdom", marker_color=RED),
                     go.Bar(x=uv.index, y=uv["EU members"], name="EU members", marker_color=GREY)])
    fig.update_layout(barmode="group", title="Vacant clinical posts (%)")
    show(fig, 340)
    st.markdown(f"After 2022, UK burnout fell **{abs(wk['uk_burnout_change_2022_2024'])} points**, against an average fall of "
                f"**{abs(wk['other_hic_burnout_change_mean'])} points** in the other high-income countries. "
                f"The UK's fall ranks {wk['other_hic_rank_of_uk']} of {wk['n_hic']}, the smallest.")


def page_waste():
    st.title("Capacity and waste (SDG 12)")
    note("<b>Why this page exists.</b> SDG 12 is about producing and consuming responsibly: getting more from what we already have. "
         "In a hospital, the unit that uses supplies, drugs, power and water is the <b>bed-day</b>: one patient in one bed for one day. "
         "The dataset has no stock, procurement or emissions columns, so we measure avoidable resource use through bed-days. "
         "<br><br><b>Two signals.</b> (1) Patients staying longer than at a typical peer country of the same income level: "
         "if stays matched the peer, the same beds would treat more patients. (2) Patients readmitted as an emergency within "
         "30 days more often than at a peer: care delivered twice. Both are estimates, labelled as such.")
    w = W.join(S[["iso3"]]).reset_index().rename(columns={"index": "country_name"})
    a, b = st.columns(2)
    with a:
        g = w.sort_values("capacity_freed_pct").tail(15)
        fig = go.Figure(go.Bar(y=g.country_name, x=g.capacity_freed_pct, orientation="h", marker_color=TEAL))
        fig.update_layout(title="Bed capacity freed if stays matched the income-group typical (%)", xaxis_title="%")
        show(fig, 520)
    with b:
        g = w.sort_values("avoidable_readm_per_1000_discharges").tail(15)
        fig = go.Figure(go.Bar(y=g.country_name, x=g.avoidable_readm_per_1000_discharges, orientation="h", marker_color=AMBER))
        fig.update_layout(title="Avoidable emergency readmissions per 1,000 discharges", xaxis_title="per 1,000")
        show(fig, 520)
    st.subheader("Full table")
    t = w[["country_name", "income_group", "avg_length_of_stay_days", "los_bench", "capacity_freed_pct", "equiv_beds_freed",
           "readmission_30d_pct", "readm_bench", "avoidable_readm_per_1000_discharges"]].rename(columns={
        "country_name": "Country", "income_group": "Income group", "avg_length_of_stay_days": "Avg stay (days)",
        "los_bench": "Peer typical stay", "capacity_freed_pct": "Capacity freed %", "equiv_beds_freed": "Beds' worth freed",
        "readmission_30d_pct": "Readmitted %", "readm_bench": "Peer typical %", "avoidable_readm_per_1000_discharges": "Avoidable per 1,000"})
    st.dataframe(t.round(1).sort_values("Capacity freed %", ascending=False), width="stretch", hide_index=True)
    st.markdown(f'<div class="cg-foot">{FOOTER}</div>', unsafe_allow_html=True)
    st.caption("Caveat: some systems keep long-term and rehabilitation patients in hospital beds, which lengthens average stays "
               "for reasons other than waste. The figure is the most capacity matching the peer could release, not a target.")


def page_drivers():
    st.title("What drives waits and stays")
    note("We trained a model on every country-year to see which factors move three outcomes: surgery waits, emergency 4-hour "
         "performance and length of stay. To be fair, we tested it on countries it had <b>not</b> seen during training. "
         "The bars show how much each factor matters; the table shows which way it pushes.")
    nice = {"burnout_index": "Staff burnout", "vacancy_rate_pct": "Vacant posts", "nurses_per_1000": "Nurses per 1,000",
            "doctors_per_1000": "Doctors per 1,000", "log_spend": "Spending per person", "beds_per_1000": "Beds per 1,000",
            "acute": "Acute pandemic year"}
    names = {"elective_wait_weeks": "Surgery wait (weeks)", "ed_4hr_pct": "Emergency seen in 4 hours (%)",
             "avg_length_of_stay_days": "Length of stay (days)"}
    for tgt, res in R["drivers"].items():
        st.subheader(names[tgt])
        imp = pd.Series(res["importance"]).rename(index=nice).sort_values()
        dirn = pd.Series(res["direction_per_1sd"]).rename(index=nice)
        a, b = st.columns([3, 2])
        with a:
            fig = go.Figure(go.Bar(y=imp.index, x=imp.values, orientation="h", marker_color=TEAL))
            fig.update_layout(title="How much each factor matters", xaxis_title="importance")
            show(fig, 300)
        with b:
            st.markdown(f"Explains **{res['cv_r2_unseen_countries'] * 100:.0f}%** of the variation in countries the model had not seen.")
            dd = pd.DataFrame({"Change when the factor rises by a typical amount": dirn.round(2)})
            st.dataframe(dd, width="stretch")


def page_disease():
    st.title("Long-running disease trends")
    d = R["disease"]
    note("These change slowly and are not driven by the pandemic. 'Recorded' matters: a disease only shows up in the data "
         "if someone is diagnosed. Countries with fewer doctors and tests record fewer cases, even when people are just as ill.")
    a, b = st.columns(2)
    with a:
        show(px.line(DZ, x="year", y="cardiovascular_prevalence_pct", color="who_region", title="Recorded heart disease (%)",
                     labels={"year": "", "cardiovascular_prevalence_pct": "", "who_region": ""}), 380)
    with b:
        show(px.line(DZ, x="year", y="diabetes_prevalence_pct", color="who_region", title="Recorded diabetes, adults 20 to 79 (%)",
                     labels={"year": "", "diabetes_prevalence_pct": "", "who_region": ""}), 380)
    show(px.line(CA, x="year", y="cancer_incidence_per_100k", color="inc", title="Recorded new cancers per 100,000",
                 labels={"year": "", "cancer_incidence_per_100k": "", "inc": ""}, color_discrete_sequence=[TEAL, RED]), 360)
    st.markdown(f"In 2024, high-income countries recorded **{d['cancer_hic_to_lic_ratio_2024']} times** as many new cancers per person "
                f"as low-income ones ({d['cancer_2024']['High income']:.0f} against {d['cancer_2024']['Low income']:.0f} per 100,000). "
                "Older populations explain part of that; fewer diagnoses in low-income countries explain the rest.")


def page_method():
    st.title("Method and data notes")
    st.markdown(f"""
**Data.** The 10Alytics Health Track dataset: 212 fictional regions in 32 countries, every quarter from 2018 Q1 to 2024 Q4,
with an annual staff survey. *{FOOTER}* Country facts (WHO region, income group, EU/OECD, population) are real.

**Averaging.** Country figures are averages of their regions weighted by population.

**Phases** (from the data's own `pandemic_phase` column): Pre-Pandemic 2018 Q1 to 2020 Q1, Acute 2020 Q2 to 2021 Q3,
Recovery 2021 Q4 to 2022 Q4, Post-Pandemic 2023 Q1 to 2024 Q4.

**Ranks (rank method).** For each measure the 32 countries are ranked 1 to 32. A country's ranks are averaged,
and the averages are ranked again to give its final position. Ties share the average rank.
- *Strain now* (1 = least overloaded, 32 = most overloaded): ranks on post-pandemic ICU occupancy (emptiest = 1),
  emergency 4-hour % (highest = 1) and surgery wait (shortest = 1). Staff burnout and vacancies are left out on purpose: the brief treats
  workforce pressure as a possible driver of capacity, so it is tested separately (What drives it, Links and drivers).
- *COVID shock* (1 = hit hardest): ranks on the rise from pre to acute in ICU occupancy, the drop in emergency 4-hour %,
  the % rise in surgery wait, and acute-phase excess deaths.
- *Recovery* (1 = closest to pre-COVID): rank on one measure, the surgery wait, because the brief's "who recovered"
  question is about the elective backlog. Gap = (2023 to 2024 wait ÷ pre-COVID wait − 1) × 100; smallest gap = 1.
  Emergency 4-hour performance is reported separately: it is still below its pre-COVID level almost everywhere.
- *Efficiency* (1 = best value): the track asks which systems use resources most efficiently relative to their
  spending and workforce. Resources: rank spending per person, doctors and nurses per 1,000 (most = 32) and average
  the three; the 32 countries are split into thirds on that average (low, middle, high resources; 10 or 11 each).
  Results: rank emergency 4-hour % (highest = 32), surgery wait (shortest = 32) and 30-day readmissions (fewest = 32)
  and average the three. Efficiency = results average − average results of its resource third; positive = better
  results than countries with similar spending and staff. Largest = rank 1. Whole period 2018 to 2024.
  Why peers: subtracting a resources rank directly favours poorer countries (a rich country's resources rank is near 32,
  so it can hardly score above it). Comparing within resource thirds removes that.
- Charts that need a 0 to 100 scale use (32 − average rank) ÷ 31 × 100.
- *Recovery status*: surgery wait in 2023 to 2024 within 10% of pre-pandemic = Recovered; within 40% = Partly; above = Not recovered.

**Capacity and waste.** Benchmark = median of the country's World Bank income group, post-pandemic.
Capacity freed % = (stay − benchmark) ÷ stay. Beds' worth = beds per 1,000 × population × capacity freed %.
Avoidable readmissions per 1,000 = (readmission % − benchmark) × 10.

**Models.** Clustering: k-means on eight standardised shock and recovery measures; k chosen by silhouette
(k = {R['clusters']['k']}, silhouette {R['clusters']['silhouette']}). Drivers: random forest per outcome on country-year data,
tested with 5-fold cross-validation grouped by country; importance by permutation; direction from a standardised linear model.

**Limits.** The data has no stock, procurement, waste or emissions columns, so supply and environmental effects are
inferred from bed-days and readmissions. Regions within a country differ mostly by noise, so findings are country-level.
Correlations do not show cause.
""")
    fe, fe2 = M_WAIT["country_fe"], M_WAIT["country_and_year_fe"]
    st.subheader("What to do page")
    st.markdown(f"""
**Gaps and references** (2023 to 2024 values unless stated; burnout and vacancies from the 2024 survey):
- *Surgery backlog*: % rise in median wait, 2023 to 2024 against pre-COVID. Counts as a problem above 10% (the recovered line).
- *Emergency 4-hour*: drop in points against pre-COVID.
- *Length of stay* and *readmissions*: excess over the median of the country's income group, the same benchmark as the Capacity and waste page.
- *Burnout*: 2024 index minus the country's own 2018 to 2019 average. Counts above 1 point.
- *Vacancies*: 2024 rate minus the 32-country 2024 average.
- *Efficiency*: counts as a problem when the efficiency rank is 22 or worse of 32.

**Ranking rule.** Each gap is ranked among the 32 countries, 1 = largest. The main problem box names the two counted
problems with the smallest rank number. Actions use the same rule: an action is listed only when its gap counts, and
actions are ordered by rank (for the burnout and vacancy action, the better placed of its two ranks). At most three are shown.

**Burnout and surgery wait.** Linear regression of elective wait (weeks) on burnout (0 to 100) across
{M_WAIT['n_country_years']} country-years ({M_WAIT['years'][0]} to {M_WAIT['years'][1]}), with both variables demeaned within
each country (country fixed effects), so it reflects change over time inside a country, not rich against poor.
Slope **{fe['weeks_per_burnout_point']} weeks per burnout point** (standard error {fe['cluster_se']}, clustered by country),
within-country R² {fe['within_r2']}. Removing year effects too (the pandemic swing shared by every country) leaves
{fe2['weeks_per_burnout_point']} weeks per point (standard error {fe2['cluster_se']}, R² {fe2['within_r2']}): most of the
link is the common pandemic rise and fall, so the page shows both. Estimated wait = 2023 to 2024 wait − slope × burnout cut,
never below the pre-COVID wait. The burnout slider stops at the country's pre-COVID burnout level.

**What-if formulas.** L = average stay 2023 to 2024 (days), B = beds (beds per 1,000 × population), occ = bed occupancy,
c = days cut, p = readmission points cut.
- Discharges a year = B × occ × 365 ÷ L
- Beds' worth freed = B × c ÷ L
- Extra patients a year (freed beds filled) = B × occ × 365 × (1 ÷ (L − c) − 1 ÷ L)
- Readmissions avoided a year = discharges × p ÷ 100
- Bed-days avoided a year (same patients) = discharges × c + readmissions avoided × (L − c)
- Waste, energy, carbon, supplies and value = bed-days avoided × the per bed-day factor below.

Extra patients and bed-days avoided are alternatives: freed beds either treat new patients or stand empty.
The length-of-stay slider stops at the shortest stay any country reached after the pandemic
({T_TODO.los_floor.iloc[0]:.1f} days), the readmission slider at the lowest rate ({T_TODO.readm_floor.iloc[0]:.1f}%).
""")
    st.markdown("**Outside figures.** The dataset has none of these. Each is applied only to the income groups shown; "
                "any other group shows 'no published figure found'.")
    lines = []
    for key, name in [("bed_occupancy_pct", "Bed occupancy"), ("hazardous_waste_kg_per_bed_day", "Hazardous waste"),
                      ("energy_kwh_per_bed_day", "Energy"), ("carbon_kg_co2e_per_bed_day", "Carbon"),
                      ("supplies_usd_per_bed_day", "Supplies and equipment")]:
        for f in ASSUME[key]:
            lines.append(f"- **{name}: {f['value']:g} {f['unit']}**, applied to {', '.join(f['applies_to']).lower()}. "
                         f"{f['covers']}. Source: [{f['source_title']}]({f['url']}), {f['publisher']}, {f['year']}.")
    cst = ASSUME["cost_per_bed_day_intl_usd_2010"]
    lines.append(f"- **Cost per bed-day: by country, {cst['unit']}** (Nigeria I\\${cst['values']['Nigeria']:g}, "
                 f"Germany I\\${cst['values']['Germany']:g}). {cst['covers']} Source: [{cst['source_title']}]({cst['url']}), "
                 f"{cst['publisher']}, {cst['year']}.")
    st.markdown("\n".join(lines))
    st.markdown("Exact quotes and table locations for every figure are kept in `analysis/assumptions.json`. Weak spots: "
                "energy, carbon and supplies come from one US hospital, so they are shown for high-income countries only; "
                "occupancy for lower-middle and low income comes from three Nigerian teaching hospitals; WHO gives no "
                "hazardous waste figure for middle-income countries; WHO-CHOICE costs are in 2010 international dollars.")


from links_page import render_links


def page_links():
    render_links(show, card, note, FOOTER, dict(TEAL=TEAL, AMBER=AMBER, RED=RED, GREY=GREY, INK=INK))


pg = st.navigation([
    st.Page(page_home, title="Overview", default=True),
    st.Page(page_country, title="Country view", url_path="country"),
    st.Page(page_todo, title="What to do", url_path="what-to-do"),
    st.Page(page_shock, title="Shock and recovery", url_path="shock"),
    st.Page(page_workforce, title="Workforce", url_path="workforce"),
    st.Page(page_waste, title="Capacity and waste", url_path="waste"),
    st.Page(page_drivers, title="What drives it", url_path="drivers"),
    st.Page(page_disease, title="Disease trends", url_path="disease"),
    st.Page(page_links, title="Links and drivers", url_path="links"),
    st.Page(page_method, title="Method", url_path="method"),
])
pg.run()
