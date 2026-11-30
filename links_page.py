"""Links and drivers page for CareGauge. Draws everything from outputs/links.json (built by analysis/links.py)."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

LINKS = Path(__file__).parent / "outputs" / "links.json"


def _load():
    return json.loads(LINKS.read_text(encoding="utf-8"))


def _foot(FOOTER):
    st.markdown(f'<div class="cg-foot">{FOOTER}</div>', unsafe_allow_html=True)


def _clear(flag):
    return "Yes" if flag else "No"


def _p(p):
    return "below 0.001" if p < 0.001 else f"{p:.3f}"


def render_links(show, card, note, FOOTER, colours):
    TEAL, AMBER, RED, GREY, INK = (colours.get(k) for k in ("TEAL", "AMBER", "RED", "GREY", "INK"))
    L = _load()
    A, B, C = L["A"], L["B"], L["C"]

    st.title("Links and drivers")
    note("The brief asks what drives capacity, recovery and efficient care, and how <b>spending</b>, "
         "<b>workforce pressure</b>, <b>waiting times</b> and <b>length of stay</b> are linked. This page tests those "
         f"links on the {A['n_countries']} countries, then asks what recovered countries and efficient countries have in "
         "common. With only 32 countries most links are weak, and every result here is an association, not proof of cause.")
    st.write("")

    # ------------------------------------------------------------ Part A
    st.subheader("1. The four links")
    cn = A["counts"]
    c1, c2, c3 = st.columns(3)
    with c1: card("Pairs tested", f"{cn['pairs']}", f"n = {A['n_countries']} countries")
    with c2: card("Clear between countries", f"{cn['between_clear']} of {cn['pairs']}", "rich against poor, high against low")
    with c3: card("Clear within a country over time", f"{cn['within_two_way_clear']} of {cn['pairs']}",
                  f"after removing the shared pandemic swing, {A['years'][0]} to {A['years'][1]}")
    st.write("")
    st.markdown("**How to read the numbers.** A correlation runs from -1 to +1. Near 0 means no pattern; +1 means "
                "the two always rise together; -1 means one always falls as the other rises. We call it "
                f"{L['settings']['strength_words']}. A link is *clear* when its 95% range (from {L['settings']['bootstrap_resamples']:,} "
                "resamples of the data) stays on one side of zero.")

    h = A["heatmap"]
    M = np.array(h["matrix"])
    fig = go.Figure(go.Heatmap(z=M, x=h["labels"], y=h["labels"], zmin=-1, zmax=1,
                               colorscale=[[0, RED], [0.5, "#F4F6F4"], [1, TEAL]],
                               text=[[f"{v:+.2f}" for v in row] for row in M], texttemplate="%{text}",
                               textfont=dict(size=13), hovertemplate="%{y} and %{x}: %{z:+.2f}<extra></extra>",
                               colorbar=dict(title="rank corr.", thickness=12)))
    fig.update_layout(title=f"Rank correlation between countries (Spearman, n = {A['n_countries']})")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(tickangle=-25)
    show(fig, 470)

    st.markdown("**Each link in one sentence.** *Between countries* compares the 32 whole-period country averages. "
                "*Within a country over time* follows each country year by year against its own average, so it is not "
                "about rich against poor. The pandemic pushed every country the same way in the same years, so we also "
                "show the over-time link with that shared swing removed.")
    for p in A["pairs"]:
        with st.container(border=True):
            st.markdown(f"**{p['title']}**")
            st.markdown(p["sentence"])

    tbl = pd.DataFrame([{
        "Link": p["title"],
        "Between countries": f"{p['between']['rho']:+.2f} ({p['between']['strength']})",
        "p": _p(p["between"]["p"]),
        "Clear?": _clear(p["between"]["sig"]),
        "Over time": f"{p['within']['r']:+.2f}",
        "Clear? ": _clear(p["within"]["sig"]),
        "Over time, pandemic swing removed": f"{p['within_two_way']['r']:+.2f}",
        "Clear?  ": _clear(p["within_two_way"]["sig"]),
    } for p in A["pairs"]]).set_index("Link")
    st.dataframe(tbl, width="stretch")
    _foot(FOOTER)

    if A["scatters"]:
        cols = st.columns(len(A["scatters"]))
        inc_col = {"High income": TEAL, "Upper middle income": "#3B6EA8", "Lower middle income": AMBER, "Low income": RED}
        for col, sc in zip(cols, A["scatters"]):
            with col:
                df = pd.DataFrame(sc["points"])
                fig = go.Figure()
                for g, d in df.groupby("income_group"):
                    fig.add_trace(go.Scatter(x=d.x, y=d.y, mode="markers", name=g, text=d.country,
                                             marker=dict(size=10, color=inc_col.get(g, GREY), line=dict(width=1, color="#fff")),
                                             hovertemplate="%{text}<br>%{x:,.1f}, %{y:.1f}<extra></extra>"))
                fig.update_layout(title=f"{sc['title']} (rank corr. {sc['rho']:+.2f})",
                                  xaxis_title=sc["x_label"], yaxis_title=sc["y_label"])
                if sc["log_x"]:
                    fig.update_xaxes(type="log")
                show(fig, 400)

    # ------------------------------------------------------------ Part B
    st.subheader("2. What goes with recovery")
    cnt = B["counts"]
    note("Recovery here means the wait for planned surgery coming back down. A country is <b>recovered</b> when its "
         "2023 to 2024 wait is within 10% of its pre-COVID wait, <b>partly recovered</b> within 40%, otherwise "
         f"<b>not recovered</b>. Recovered: {cnt['Recovered']} countries. Partly: {cnt['Partly recovered']}. "
         f"Not recovered: {cnt['Not recovered']}.")
    st.write("")
    for s in B["sentences"]:
        st.markdown(f"- {s}")

    g = pd.DataFrame([{"Factor": r["label"], **{k: r["medians"][k] for k in B["order"]},
                       "Groups differ? (p)": _p(r["p"])} for r in B["groups"]]).set_index("Factor")
    st.markdown("**Typical value (median) in each group.** The p value tests whether the three groups differ "
                "(Kruskal-Wallis test); below 0.05 is the usual bar.")
    st.dataframe(g.style.format({k: "{:,.1f}" for k in B["order"]}), width="stretch")
    _foot(FOOTER)

    a, b = st.columns(2)
    for col, key, name in [(a, "income_group", "Income group"), (b, "healthcare_model", "Healthcare model")]:
        with col:
            ct = B["categorical"][key]
            df = pd.DataFrame(ct["counts"], index=ct["rows"], columns=ct["cols"]).rename_axis(name)
            st.markdown(f"**{name}** (countries in each group). Does the remaining wait gap differ by {name.lower()}? "
                        f"p = {_p(B['categorical_p_on_gap'][key])}.")
            st.dataframe(df, width="stretch")
    _foot(FOOTER)

    m = B["model_gap"]
    fig = go.Figure(go.Bar(y=[c["label"] for c in m["coefs"]][::-1], x=[c["coef_per_sd"] for c in m["coefs"]][::-1],
                           orientation="h", marker_color=[TEAL if c["sig"] else GREY for c in m["coefs"]][::-1],
                           error_x=dict(type="data", symmetric=False,
                                        array=[c["ci"][1] - c["coef_per_sd"] for c in m["coefs"]][::-1],
                                        arrayminus=[c["coef_per_sd"] - c["ci"][0] for c in m["coefs"]][::-1],
                                        color="#55615B")))
    fig.update_layout(title="Small model: change in the remaining wait gap (% points) per typical rise in each factor",
                      xaxis_title="% points, with 95% range (teal = clear)")
    x1, x2 = st.columns([3, 2])
    with x1: show(fig, 340)
    with x2:
        card("Model fit on unseen countries", f"{max(m['r2_leave_one_out'], 0) * 100:.0f}%",
             f"leave-one-out; {m['r2_in_sample'] * 100:.0f}% on the data it was fitted to")
        st.write("")
        card("Without the shock size", f"{max(B['model_gap_without_shock']['r2_leave_one_out'], 0) * 100:.0f}%",
             "the other four factors alone, leave-one-out")
    st.caption("Leave-one-out: fit the model on 31 countries, predict the 32nd, repeat for each country. "
               "A typical rise is one standard deviation across the 32 countries.")

    # ------------------------------------------------------------ Part C
    st.subheader("3. What efficient countries have in common")
    note("Efficiency asks whether a country gets better care results than countries with similar spending, doctors and nurses: its "
         "average rank on results (emergency 4-hour, surgery waits, readmissions) minus the average for its resources third. "
         "We compare the "
         "top third (11 countries) with the bottom third (11 countries).")
    st.write("")
    for s in C["sentences"]:
        st.markdown(f"- {s}")
    g = pd.DataFrame([{"Factor": r["label"], **{k: r["medians"][k] for k in C["order"]},
                       "Groups differ? (p)": _p(r["p"])} for r in C["groups"]]).set_index("Factor")
    st.markdown("**Typical value (median), top third against bottom third** (Mann-Whitney test).")
    st.dataframe(g.style.format({k: "{:,.1f}" for k in C["order"]}), width="stretch")
    _foot(FOOTER)
    with st.expander("Which countries are in each third"):
        for k, v in C["members"].items():
            st.markdown(f"**{k}:** {', '.join(v)}")
    a, b = st.columns(2)
    for col, key, name in [(a, "income_group", "Income group"), (b, "healthcare_model", "Healthcare model")]:
        with col:
            ct = C["categorical"][key]
            df = pd.DataFrame(ct["counts"], index=ct["rows"], columns=ct["cols"]).rename_axis(name)
            st.markdown(f"**{name}** (countries in each third). Efficiency differs by {name.lower()}? "
                        f"p = {_p(C['categorical_p'][key])}.")
            st.dataframe(df, width="stretch")
    _foot(FOOTER)
    m = C["model"]
    fig = go.Figure(go.Bar(y=[c["label"] for c in m["coefs"]][::-1], x=[c["coef_per_sd"] for c in m["coefs"]][::-1],
                           orientation="h", marker_color=[TEAL if c["sig"] else GREY for c in m["coefs"]][::-1],
                           error_x=dict(type="data", symmetric=False,
                                        array=[c["ci"][1] - c["coef_per_sd"] for c in m["coefs"]][::-1],
                                        arrayminus=[c["coef_per_sd"] - c["ci"][0] for c in m["coefs"]][::-1],
                                        color="#55615B")))
    fig.update_layout(title="Small model: change in efficiency per typical rise in each factor",
                      xaxis_title="efficiency units (standard deviations of the outcome index), with 95% range")
    x1, x2 = st.columns([3, 2])
    with x1: show(fig, 340)
    with x2:
        card("Model fit on unseen countries", f"{max(m['r2_leave_one_out'], 0) * 100:.0f}%",
             f"leave-one-out; {m['r2_in_sample'] * 100:.0f}% on the data it was fitted to")

    # ------------------------------------------------------------ Method
    st.subheader("Method")
    st.markdown(f"""
**Data level.** Countries, n = {A['n_countries']}. Every country figure is a population-weighted average of its regions.
Regions are not modelled separately: the data dictionary says regions within a country carry no urban or rural gradient,
so they differ mostly by noise around the country level. The over-time checks use {A['n_country_years']} country-years
({A['years'][0]} to {A['years'][1]}).

**Measures.** Spending = health spending per person (log, so a doubling counts the same at any level). Workforce pressure
= staff burnout index and vacant posts. Waiting times = median wait for planned surgery. Length of stay = average days in
hospital. Between-country values are averages over 2018 to 2024.

**Tests.** Between countries: Spearman rank correlation (robust with few points and outliers), p value, and a 95% range from
{L['settings']['bootstrap_resamples']:,} bootstrap resamples. Over time: correlation of each country's yearly deviation from its own
average, then also with each year's shared average removed; ranges from a bootstrap that resamples whole countries.
Group comparisons: Kruskal-Wallis (three groups) and Mann-Whitney (two groups). Factor screens are corrected for testing
many factors at once (Benjamini-Hochberg). Models: linear regression on standardised factors, five factors chosen
before fitting, checked by leave-one-out. Fixed random seed ({L['settings']['seed']}).

**Caveats.** Association, not cause. Thirty-two countries give little power, so a missing link may still exist at a small
size. Recovery gap and shock size share the same pre-COVID wait, which builds in part of their link. Efficiency already
removes what spending and staff numbers predict, so those cannot explain it here. All performance, workforce and spending
figures are synthetic.
""")
    _foot(FOOTER)
