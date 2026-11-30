"""Health track analysis engine.

Loads the 10Alytics synthetic health dataset, builds country-level series,
answers every analysis area in the challenge brief, scores each country on
strain / shock / recovery / efficiency, estimates capacity recoverable from
length-of-stay and readmissions (the SDG 12 waste lens), fits the cluster and
driver models, and writes everything to outputs/ as CSV + JSON for the app
and the report.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import silhouette_score
from sklearn.model_selection import GroupKFold, cross_val_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

PERF_METRICS = [
    "beds_per_1000", "icu_occupancy_pct", "ed_4hr_pct", "elective_wait_weeks",
    "excess_mortality_per_100k", "mortality_per_1000", "readmission_30d_pct",
    "avg_length_of_stay_days", "cardiovascular_prevalence_pct",
    "diabetes_prevalence_pct", "cancer_incidence_per_100k",
    "respiratory_illness_pct", "health_spend_per_capita_usd",
]
WF_METRICS = ["doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct",
              "burnout_index", "international_recruit_pct"]
PHASES = ["Pre-Pandemic", "Acute Pandemic", "Recovery", "Post-Pandemic"]
NORDIC_DE = ["Sweden", "Norway", "Denmark", "Finland", "Germany"]
UK = "United Kingdom"


# ---------------------------------------------------------------- loading
def load():
    rd = lambda f: pd.read_csv(DATA / f, encoding="utf-8-sig")
    country, date, system = rd("country.csv"), rd("date.csv"), rd("health_system.csv")
    perf, wf = rd("fact_health_performance.csv"), rd("workforce.csv")
    for c in ("is_oecd_member", "is_eu_member"):
        country[c] = country[c].astype(str).str.upper().eq("TRUE")
    perf = (perf.merge(system[["system_id", "population_thousands", "hospitals_count", "area_type"]], on="system_id")
                .merge(date[["date_id", "year", "quarter", "year_quarter", "pandemic_phase"]], on="date_id")
                .merge(country[["country_id", "country_name"]], on="country_id"))
    wf = (wf.merge(system[["system_id", "population_thousands"]], on="system_id")
            .merge(country[["country_id", "country_name"]], on="country_id"))
    return country, date, system, perf, wf


def wmean(df, cols, by, w="population_thousands"):
    """Population-weighted mean of cols within groups."""
    g = df.groupby(by)
    out = {c: g.apply(lambda x, c=c: np.average(x[c], weights=x[w]), include_groups=False) for c in cols}
    return pd.DataFrame(out).reset_index()


# ---------------------------------------------------------------- brief areas
def brief_areas(country, perf, wf, cq, cy, wfy):
    eu = set(country.loc[country.is_eu_member, "country_name"])
    hic = set(country.loc[country.income_group.eq("High income"), "country_name"])
    lic = set(country.loc[country.income_group.eq("Low income"), "country_name"])
    who = country.set_index("country_name").who_region
    R = {}

    # 1. Pandemic shock in acute care -------------------------------------
    ph = wmean(perf, ["icu_occupancy_pct"], ["country_name", "pandemic_phase"])
    icu = ph.pivot(index="country_name", columns="pandemic_phase", values="icu_occupancy_pct")
    icu["change_pts"] = icu["Acute Pandemic"] - icu["Pre-Pandemic"]
    icu = icu.sort_values("change_pts", ascending=False)
    icu.round(2).to_csv(OUT / "a1_icu_pre_vs_acute.csv")
    allc_phase = wmean(perf, ["icu_occupancy_pct", "respiratory_illness_pct"], ["pandemic_phase"]).set_index("pandemic_phase").loc[PHASES]

    edq = wmean(perf, ["ed_4hr_pct"], ["date_id", "year_quarter"]).sort_values("date_id")
    edq.round(2).to_csv(OUT / "a1_ed_by_quarter.csv", index=False)
    worst = edq.loc[edq.ed_4hr_pct.idxmin()]
    pre_ed = edq.iloc[:9].ed_4hr_pct.mean()

    resq = wmean(perf, ["respiratory_illness_pct"], ["date_id", "year_quarter", "pandemic_phase"]).sort_values("date_id")
    resq.round(3).to_csv(OUT / "a1_respiratory_by_quarter.csv", index=False)
    pre_res = resq[resq.pandemic_phase.eq("Pre-Pandemic")].respiratory_illness_pct
    band = pre_res.mean() + pre_res.std()
    after = resq[resq.date_id > resq[resq.pandemic_phase.eq("Acute Pandemic")].date_id.min()]
    peak_q = resq.loc[resq.respiratory_illness_pct.idxmax()]
    back = after[(after.date_id > peak_q.date_id) & (after.respiratory_illness_pct <= band)]
    R["acute_shock"] = {
        "icu_pre_pct": round(allc_phase.loc["Pre-Pandemic", "icu_occupancy_pct"], 1),
        "icu_acute_pct": round(allc_phase.loc["Acute Pandemic", "icu_occupancy_pct"], 1),
        "icu_biggest_rise": icu.change_pts.head(3).round(1).to_dict(),
        "icu_smallest_rise": icu.change_pts.tail(3).round(1).to_dict(),
        "ed_pre_avg_pct": round(pre_ed, 1),
        "ed_worst_quarter": worst.year_quarter, "ed_worst_pct": round(worst.ed_4hr_pct, 1),
        "resp_pre_avg_pct": round(pre_res.mean(), 2),
        "resp_peak_quarter": peak_q.year_quarter, "resp_peak_pct": round(peak_q.respiratory_illness_pct, 2),
        "resp_back_to_pre_band_quarter": back.year_quarter.iloc[0] if len(back) else None,
        "resp_band_rule": "first quarter after the peak at or below pre-pandemic mean + 1 sd",
    }

    # 2. Elective backlog ----------------------------------------------------
    ew = cy.pivot(index="country_name", columns="year", values="elective_wait_weeks")
    ch = (ew[2021] - ew[2019]).rename("change_weeks").to_frame()
    ch["wait_2019"], ch["wait_2021"] = ew[2019], ew[2021]
    ch["pct_chg"] = (ch.change_weeks / ch.wait_2019 * 100)
    ch = ch.sort_values("change_weeks", ascending=False)
    ch.round(2).to_csv(OUT / "a2_elective_2019_vs_2021.csv")
    med = ch.pct_chg.median()
    similar = ch[(ch.pct_chg - med).abs() <= 10]
    allc = wmean(perf[perf.year.isin([2019, 2021])], ["elective_wait_weeks"], ["year"]).set_index("year").elective_wait_weeks
    nd = cq[cq.country_name.isin(NORDIC_DE) & (cq.year >= 2021)].pivot(index="year_quarter", columns="country_name", values="elective_wait_weeks")
    nd.round(2).to_csv(OUT / "a2_nordic_de_quarterly.csv")
    eu_y = wmean(perf[perf.country_name.isin(eu)], ["elective_wait_weeks", "health_spend_per_capita_usd"], ["year"]).set_index("year")
    uk_y = cy[cy.country_name.eq(UK)].set_index("year")
    ukw = pd.DataFrame({"uk_wait": uk_y.elective_wait_weeks, "eu_wait": eu_y.elective_wait_weeks})
    ukw["uk_vs_2019"] = ukw.uk_wait - ukw.uk_wait.loc[2019]
    ukw.round(2).to_csv(OUT / "a2_uk_vs_eu_waits.csv")
    R["elective"] = {
        "all_2019_weeks": round(allc[2019], 1), "all_2021_weeks": round(allc[2021], 1),
        "median_pct_change": round(med, 1),
        "countries_within_10pts_of_median": int(len(similar)), "similar_list": list(similar.index),
        "biggest_rise": ch.change_weeks.head(3).round(1).to_dict(),
        "smallest_rise": ch.change_weeks.tail(3).round(1).to_dict(),
        "nordic_de_2021q1_vs_2024q4": {c: [round(nd[c].iloc[0], 1), round(nd[c].iloc[-1], 1)] for c in nd.columns},
        "uk_by_year": ukw.round(1).to_dict(orient="index"),
    }

    # 3. Spending ----------------------------------------------------------
    sp = pd.DataFrame({"uk": uk_y.health_spend_per_capita_usd, "eu": eu_y.health_spend_per_capita_usd})
    sp["gap_pct"] = (sp.uk / sp.eu - 1) * 100
    sp.round(1).to_csv(OUT / "a3_uk_vs_eu_spend.csv")
    R["spending"] = {"uk_period_avg": round(sp.uk.mean()), "eu_period_avg": round(sp.eu.mean()),
                     "gap_pct_period": round((sp.uk.mean() / sp.eu.mean() - 1) * 100, 1),
                     "by_year": sp.round(0).to_dict(orient="index")}

    # 4. Workforce -----------------------------------------------------------
    by = wmean(wf, ["burnout_index", "vacancy_rate_pct"], ["survey_year"]).set_index("survey_year")
    by.round(2).to_csv(OUT / "a4_burnout_vacancy_by_year.csv")
    r = np.corrcoef(wf.vacancy_rate_pct, wf.burnout_index)[0, 1]
    slope = np.polyfit(wf.burnout_index, wf.vacancy_rate_pct, 1)[0]
    wf[["country_name", "survey_year", "system_id", "vacancy_rate_pct", "burnout_index"]].to_csv(OUT / "a4_vacancy_vs_burnout_points.csv", index=False)
    eu_v = wmean(wf[wf.country_name.isin(eu)], ["vacancy_rate_pct"], ["survey_year"]).set_index("survey_year").vacancy_rate_pct
    uk_wf = wfy[wfy.country_name.eq(UK)].set_index("survey_year")
    bo = wfy.pivot(index="country_name", columns="survey_year", values="burnout_index")
    bo_ch = (bo[2024] - bo[2022]).rename("burnout_change_2022_2024")
    other_hic = bo_ch[bo_ch.index.isin(hic - {UK})]
    R["workforce"] = {
        "burnout_by_year": by.burnout_index.round(1).to_dict(), "burnout_peak_year": int(by.burnout_index.idxmax()),
        "vacancy_by_year": by.vacancy_rate_pct.round(1).to_dict(),
        "vacancy_burnout_r": round(r, 2), "vacancy_pts_per_10_burnout": round(slope * 10, 2), "n_region_years": len(wf),
        "uk_vacancy_by_year": uk_wf.vacancy_rate_pct.round(1).to_dict(), "eu_vacancy_by_year": eu_v.round(1).to_dict(),
        "uk_burnout_change_2022_2024": round(bo_ch[UK], 1),
        "other_hic_burnout_change_mean": round(other_hic.mean(), 1),
        "other_hic_rank_of_uk": int((bo_ch[bo_ch.index.isin(hic)].rank()[UK])), "n_hic": len(hic),
    }

    # 5. Disease trends ----------------------------------------------------
    cy2 = cy.assign(who_region=cy.country_name.map(who))
    perf2 = perf.assign(who_region=perf.country_name.map(who))
    dz = wmean(perf2, ["cardiovascular_prevalence_pct", "diabetes_prevalence_pct"], ["who_region", "year"])
    dz.round(3).to_csv(OUT / "a5_cvd_diabetes_by_who_region.csv", index=False)
    trend = {}
    for reg, g in dz.groupby("who_region"):
        trend[reg] = {m: round(np.polyfit(g.year, g[m], 1)[0], 3) for m in ["cardiovascular_prevalence_pct", "diabetes_prevalence_pct"]}
    inc = perf2.assign(inc=np.where(perf2.country_name.isin(hic), "High income", np.where(perf2.country_name.isin(lic), "Low income", None)))
    ca = wmean(inc[inc.inc.notna()], ["cancer_incidence_per_100k"], ["inc", "year"])
    ca.round(1).to_csv(OUT / "a5_cancer_hic_vs_lic.csv", index=False)
    cap = ca.pivot(index="year", columns="inc", values="cancer_incidence_per_100k")
    R["disease"] = {"slope_per_year_by_who_region": trend,
                    "cancer_2018": cap.loc[2018].round(0).to_dict(), "cancer_2024": cap.loc[2024].round(0).to_dict(),
                    "cancer_hic_to_lic_ratio_2024": round(cap.loc[2024, "High income"] / cap.loc[2024, "Low income"], 1)}
    _ = cy2
    return R


# ---------------------------------------------------------------- scores
def zs(s, higher_is_worse=True):
    z = (s - s.mean()) / s.std()
    return z if higher_is_worse else -z


def to100(z):
    """Map a z-score series to 0-100 (min-max) for display."""
    return ((z - z.min()) / (z.max() - z.min()) * 100).round(0)


def scores(country, perf, wf):
    ph = wmean(perf, ["icu_occupancy_pct", "ed_4hr_pct", "elective_wait_weeks", "excess_mortality_per_100k"],
               ["country_name", "pandemic_phase"])
    P = {m: ph.pivot(index="country_name", columns="pandemic_phase", values=m) for m in
         ["icu_occupancy_pct", "ed_4hr_pct", "elective_wait_weeks", "excess_mortality_per_100k"]}
    pre, acu, post = "Pre-Pandemic", "Acute Pandemic", "Post-Pandemic"
    S = pd.DataFrame(index=P["icu_occupancy_pct"].index)

    # Strain now (post-pandemic level, 2023-24)
    S["post_icu"], S["post_ed"], S["post_wait"] = P["icu_occupancy_pct"][post], P["ed_4hr_pct"][post], P["elective_wait_weeks"][post]
    S["strain_z"] = (zs(S.post_icu) + zs(S.post_ed, False) + zs(S.post_wait)) / 3

    # Shock (pre -> acute deterioration)
    S["shock_icu"] = P["icu_occupancy_pct"][acu] - P["icu_occupancy_pct"][pre]
    S["shock_ed"] = P["ed_4hr_pct"][pre] - P["ed_4hr_pct"][acu]
    S["shock_wait_pct"] = (P["elective_wait_weeks"][acu] / P["elective_wait_weeks"][pre] - 1) * 100
    S["shock_excess_mort"] = P["excess_mortality_per_100k"][acu]
    S["shock_z"] = (zs(S.shock_icu) + zs(S.shock_ed) + zs(S.shock_wait_pct) + zs(S.shock_excess_mort)) / 4

    # Recovery: post level vs pre level (gap remaining), lower gap = better
    S["gap_icu"] = P["icu_occupancy_pct"][post] - P["icu_occupancy_pct"][pre]
    S["gap_ed"] = P["ed_4hr_pct"][pre] - P["ed_4hr_pct"][post]
    S["gap_wait_pct"] = (P["elective_wait_weeks"][post] / P["elective_wait_weeks"][pre] - 1) * 100
    S["recovery_gap_z"] = (zs(S.gap_icu) + zs(S.gap_ed) + zs(S.gap_wait_pct)) / 3
    # share of the acute deterioration recovered on elective waits
    S["wait_recovered_pct"] = ((P["elective_wait_weeks"][acu] - P["elective_wait_weeks"][post]) /
                               (P["elective_wait_weeks"][acu] - P["elective_wait_weeks"][pre]).replace(0, np.nan) * 100)

    # Recovery status is judged on the elective backlog (the brief's "who recovered" cut).
    # ED 4-hr is reported separately: it is below its pre-pandemic level almost everywhere.
    def recov_label(r):
        if r.gap_wait_pct <= 10:
            return "Recovered"
        if r.gap_wait_pct <= 40:
            return "Partly recovered"
        return "Not recovered"
    S["recovery_status"] = S.apply(recov_label, axis=1)

    # Efficiency: outcomes per resource, whole period
    out = wmean(perf, ["ed_4hr_pct", "elective_wait_weeks", "avg_length_of_stay_days", "readmission_30d_pct",
                       "health_spend_per_capita_usd", "beds_per_1000"], ["country_name"]).set_index("country_name")
    wfc = wmean(wf, ["doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct", "burnout_index"], ["country_name"]).set_index("country_name")
    E = out.join(wfc)
    z = lambda s: (s - s.mean()) / s.std()
    # Outcome index, higher = better care: high ED 4-hr, short waits, few readmissions
    E["outcome_z"] = (z(E.ed_4hr_pct) - z(E.elective_wait_weeks) - z(E.readmission_30d_pct)) / 3
    # Resource index, higher = more resources: log spend, doctors, nurses
    E["resource_z"] = (z(np.log(E.health_spend_per_capita_usd)) + z(E.doctors_per_1000) + z(E.nurses_per_1000)) / 3
    # Efficiency = outcome achieved beyond what resources predict (residual)
    lr = LinearRegression().fit(E[["resource_z"]], E.outcome_z)
    E["efficiency_resid"] = E.outcome_z - lr.predict(E[["resource_z"]])
    S = S.join(E)

    # Rank method (team choice, 29 Nov): rank the 32 countries on each measure (1 = worst
    # for strain/shock, 1 = best for recovery), average the ranks, then rank the averages.
    # *_score maps the average rank to 0-100 for bars: average rank 1 -> 100, 32 -> 0.
    n = len(S)
    rk = lambda s, worst_high=True: s.rank(ascending=not worst_high, method="average")
    # Strain: 1 = least overloaded (best), 32 = most overloaded (team choice, 29 Nov)
    S["strain_rank_icu"], S["strain_rank_ed"], S["strain_rank_wait"] = rk(S.post_icu, False), rk(S.post_ed), rk(S.post_wait, False)
    S["strain_avg_rank"] = S[["strain_rank_icu", "strain_rank_ed", "strain_rank_wait"]].mean(axis=1)
    S["shock_rank_icu"], S["shock_rank_ed"] = rk(S.shock_icu), rk(S.shock_ed)
    S["shock_rank_wait"], S["shock_rank_mort"] = rk(S.shock_wait_pct), rk(S.shock_excess_mort)
    S["shock_avg_rank"] = S[["shock_rank_icu", "shock_rank_ed", "shock_rank_wait", "shock_rank_mort"]].mean(axis=1)
    S["recovery_rank_icu"], S["recovery_rank_ed"], S["recovery_rank_wait"] = (
        rk(S.gap_icu, False), rk(S.gap_ed, False), rk(S.gap_wait_pct, False))
    # Recovery is judged on surgery waits only (team choice, 29 Nov): the brief's "who recovered" cut is the
    # elective backlog. ICU and ED gap ranks are kept for reference but not used.
    S["recovery_avg_rank"] = S["recovery_rank_wait"]
    for k in ("strain", "shock", "recovery"):
        S[f"{k}_rank"] = S[f"{k}_avg_rank"].rank(method="min").astype(int)
        S[f"{k}_score"] = ((n - S[f"{k}_avg_rank"]) / (n - 1) * 100).round(0)
    # strain_score keeps "higher = more overloaded" for charts: average rank 32 -> 100
    S["strain_score"] = ((S.strain_avg_rank - 1) / (n - 1) * 100).round(0)
    # Efficiency, rank method (team choice, 29 Nov). Ranks run 1..32 with 32 = most resources / best results.
    # input  = average rank of spending, doctors, nurses per 1,000 (most = 32)
    # output = average rank of ED 4-hr % (highest = 32), surgery wait (shortest = 32), readmissions (fewest = 32)
    # efficiency = output - input: positive = more care than its resources rank would suggest.
    # The earlier regression version is kept as efficiency_regression_resid for reference.
    S["efficiency_regression_resid"] = S.efficiency_resid
    up = lambda s: s.rank(ascending=True, method="average")      # largest value -> 32
    down = lambda s: s.rank(ascending=False, method="average")   # smallest value -> 32
    S["eff_in_rank_spend"], S["eff_in_rank_doctors"], S["eff_in_rank_nurses"] = (
        up(S.health_spend_per_capita_usd), up(S.doctors_per_1000), up(S.nurses_per_1000))
    S["eff_out_rank_ed"], S["eff_out_rank_wait"], S["eff_out_rank_readm"] = (
        up(S.ed_4hr_pct), down(S.elective_wait_weeks), down(S.readmission_30d_pct))
    S["eff_input_avg_rank"] = S[["eff_in_rank_spend", "eff_in_rank_doctors", "eff_in_rank_nurses"]].mean(axis=1)
    S["eff_output_avg_rank"] = S[["eff_out_rank_ed", "eff_out_rank_wait", "eff_out_rank_readm"]].mean(axis=1)
    # Peers by resources (30 Nov): the track asks for efficiency "relative to their spending and workforce", so a
    # country's results are compared with countries that have similar spending, doctors and nurses: the third of the
    # 32 countries it falls in on the resources average rank (low / middle / high resources, 10 to 11 countries each).
    S["eff_resource_group"] = pd.qcut(S.eff_input_avg_rank.rank(method="first"), 3,
                                      labels=["Low resources", "Middle resources", "High resources"]).astype(str)
    S["eff_peer_output_avg"] = S.groupby("eff_resource_group").eff_output_avg_rank.transform("mean")
    S["eff_peer_n"] = S.groupby("eff_resource_group").eff_output_avg_rank.transform("size")
    S["eff_output_minus_input"] = S.eff_output_avg_rank - S.eff_input_avg_rank
    S["efficiency_resid"] = S.eff_output_avg_rank - S.eff_peer_output_avg
    S["efficiency_score"] = to100(S.efficiency_resid)
    S["efficiency_rank"] = S.efficiency_resid.rank(ascending=False, method="min").astype(int)
    S = S.join(country.set_index("country_name")[["iso3", "who_region", "income_group", "is_eu_member", "healthcare_model", "population_millions"]])
    return S, lr.coef_[0]


# ---------------------------------------------------------------- waste lens
def waste(country, perf, S):
    """Capacity tied up by long stays and repeat admissions vs income-group benchmark.

    No supply, procurement or emissions columns exist in the dataset, so waste is
    measured through bed-days, the unit that drives supply and energy use.
    Benchmark = median of the country's income group (post-pandemic), so a
    country is only measured against a typical peer, not the best one.
    Freed capacity share = 1 - benchmark_LOS / LOS: the same beds treat that
    many more patients with no new beds bought.
    """
    post = perf[perf.pandemic_phase.eq("Post-Pandemic")]
    c = wmean(post, ["avg_length_of_stay_days", "readmission_30d_pct", "beds_per_1000"], ["country_name"]).set_index("country_name")
    c = c.join(country.set_index("country_name")[["income_group", "population_millions"]])
    c["los_bench"] = c.groupby("income_group").avg_length_of_stay_days.transform("median")
    c["readm_bench"] = c.groupby("income_group").readmission_30d_pct.transform("median")
    c["los_excess_days"] = (c.avg_length_of_stay_days - c.los_bench).clip(lower=0)
    c["capacity_freed_pct"] = (c.los_excess_days / c.avg_length_of_stay_days * 100)
    c["beds_total"] = c.beds_per_1000 * c.population_millions * 1000
    c["equiv_beds_freed"] = c.beds_total * c.capacity_freed_pct / 100
    c["readm_excess_pts"] = (c.readmission_30d_pct - c.readm_bench).clip(lower=0)
    c["avoidable_readm_per_1000_discharges"] = c.readm_excess_pts * 10
    c.round(2).to_csv(OUT / "waste_capacity_lens.csv")
    return c


# ---------------------------------------------------------------- models
def cluster_model(S):
    feats = ["shock_icu", "shock_ed", "shock_wait_pct", "shock_excess_mort", "gap_icu", "gap_ed", "gap_wait_pct", "strain_z"]
    X = StandardScaler().fit_transform(S[feats])
    best = None
    for k in range(2, 6):
        km = KMeans(n_clusters=k, n_init=50, random_state=7).fit(X)
        sil = silhouette_score(X, km.labels_)
        if best is None or sil > best[1]:
            best = (k, sil, km)
    k, sil, km = best
    S["cluster"] = km.labels_
    prof = S.groupby("cluster")[["shock_score", "recovery_score", "strain_score", "gap_wait_pct", "shock_wait_pct"]].mean()
    # name clusters by profile
    # Name clusters by rank of (recovery - shock): best placed first.
    order = (prof.recovery_score - prof.shock_score).sort_values(ascending=False).index
    labels = {2: ["Absorbed the shock", "Hit hard, still strained"],
              3: ["Absorbed the shock", "Hit hard, recovering", "Hit hardest, still strained"],
              4: ["Absorbed the shock", "Mild shock, slow recovery", "Hit hard, recovering", "Hit hardest, still strained"],
              5: ["Absorbed the shock", "Mild shock", "Mild shock, slow recovery", "Hit hard, recovering", "Hit hardest, still strained"]}[k]
    names = {cl: labels[i] for i, cl in enumerate(order)}
    if k == 3:
        # Name by profile (29 Nov): least-hit group (highest mean shock rank) absorbed the shock; of the other two,
        # the one with the smaller remaining surgery-wait gap partly recovered, the other still has a high backlog.
        g = S.groupby("cluster")[["shock_rank", "gap_wait_pct"]].mean()
        absorbed = g.shock_rank.idxmax()
        rest = g.drop(absorbed).sort_values("gap_wait_pct").index
        names = {absorbed: "Absorbed the shock", rest[0]: "Hit hard, partly recovered", rest[1]: "Hit hard, backlog still high"}
    S["cluster_name"] = S.cluster.map(names)
    return {"k": int(k), "silhouette": round(float(sil), 3), "features": feats,
            "profiles": prof.round(1).assign(name=prof.index.map(names)).to_dict(orient="index"),
            "members": S.groupby("cluster_name").apply(lambda g: list(g.index), include_groups=False).to_dict()}


def driver_model(perf, wf):
    """What drives waits, ED performance and length of stay? Country-year panel."""
    py = wmean(perf, ["elective_wait_weeks", "ed_4hr_pct", "avg_length_of_stay_days", "health_spend_per_capita_usd",
                      "beds_per_1000", "icu_occupancy_pct"], ["country_name", "year"])
    wy = wmean(wf.rename(columns={"survey_year": "year"}), WF_METRICS, ["country_name", "year"])
    D = py.merge(wy, on=["country_name", "year"])
    D["log_spend"] = np.log(D.health_spend_per_capita_usd)
    D["acute"] = D.year.isin([2020, 2021]).astype(int)
    feats = ["log_spend", "doctors_per_1000", "nurses_per_1000", "vacancy_rate_pct", "burnout_index", "beds_per_1000", "acute"]
    res = {}
    for target in ["elective_wait_weeks", "ed_4hr_pct", "avg_length_of_stay_days"]:
        X, y, groups = D[feats], D[target], D.country_name
        rf = RandomForestRegressor(n_estimators=400, min_samples_leaf=3, random_state=7)
        cv = cross_val_score(rf, X, y, groups=groups, cv=GroupKFold(n_splits=5), scoring="r2")
        rf.fit(X, y)
        pi = permutation_importance(rf, X, y, n_repeats=20, random_state=7)
        Xs = StandardScaler().fit_transform(X)
        ols = LinearRegression().fit(Xs, y)
        res[target] = {
            "cv_r2_unseen_countries": round(float(cv.mean()), 3),
            "importance": dict(sorted({f: round(float(v), 4) for f, v in zip(feats, pi.importances_mean)}.items(), key=lambda kv: -kv[1])),
            "direction_per_1sd": {f: round(float(c), 3) for f, c in zip(feats, ols.coef_)},
        }
    D.round(4).to_csv(OUT / "model_panel_country_year.csv", index=False)
    return res


# ---------------------------------------------------------------- what to do
def wait_burnout_model():
    """Within-country link between staff burnout and the surgery wait.

    Country-year panel (model_panel_country_year.csv). Both variables are demeaned
    within each country, so the slope reflects change over time inside a country,
    not rich vs poor countries. A two-way version (country and year demeaned)
    removes the shared pandemic swing and serves as a cautious lower figure.
    Standard errors are clustered by country.
    """
    D = pd.read_csv(OUT / "model_panel_country_year.csv")
    g = D.groupby("country_name")

    def fit(x, y):
        b = float((x * y).sum() / (x * x).sum())
        e = y - b * x
        r2 = float(1 - (e ** 2).sum() / (y ** 2).sum())
        num = sum(float((x[i.index] * e[i.index]).sum()) ** 2 for _, i in D.groupby("country_name"))
        se = float(np.sqrt(num) / (x * x).sum())
        return b, se, r2

    y1 = D.elective_wait_weeks - g.elective_wait_weeks.transform("mean")
    x1 = D.burnout_index - g.burnout_index.transform("mean")
    b1, se1, r21 = fit(x1, y1)
    gy = D.groupby("year")
    y2 = y1 - gy.elective_wait_weeks.transform("mean") + D.elective_wait_weeks.mean()
    x2 = x1 - gy.burnout_index.transform("mean") + D.burnout_index.mean()
    b2, se2, r22 = fit(x2, y2)
    res = {"n_country_years": int(len(D)), "n_countries": int(D.country_name.nunique()),
           "years": [int(D.year.min()), int(D.year.max())],
           "country_fe": {"weeks_per_burnout_point": round(b1, 3), "cluster_se": round(se1, 3), "within_r2": round(r21, 3)},
           "country_and_year_fe": {"weeks_per_burnout_point": round(b2, 3), "cluster_se": round(se2, 3), "within_r2": round(r22, 3)}}
    (OUT / "wait_burnout_model.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    return res


def what_to_do(perf, wfy, S, W):
    """Per-country gaps behind the 'What to do' page.

    Each gap compares the country with a reference: its own pre-COVID level
    (surgery wait, emergency 4-hour, burnout), the median of its income group
    (length of stay, readmissions, as in waste()), or the 32-country average
    (vacancies). Each gap is then ranked among the 32 countries, 1 = largest gap.
    """
    T = pd.DataFrame(index=S.index)
    T["income_group"] = S.income_group
    pre_w = S.post_wait / (1 + S.gap_wait_pct / 100)
    T["wait_pre"], T["wait_post"], T["gap_wait_pct"] = pre_w, S.post_wait, S.gap_wait_pct
    T["ed_pre"], T["ed_post"], T["gap_ed_pts"] = S.post_ed + S.gap_ed, S.post_ed, S.gap_ed
    T["los_post"], T["los_bench"] = W.avg_length_of_stay_days, W.los_bench
    T["gap_los_days"] = W.avg_length_of_stay_days - W.los_bench
    T["readm_post"], T["readm_bench"] = W.readmission_30d_pct, W.readm_bench
    T["gap_readm_pts"] = W.readmission_30d_pct - W.readm_bench
    T["beds_total"] = W.beds_total
    bo = wfy.pivot(index="country_name", columns="survey_year", values="burnout_index")
    va = wfy.pivot(index="country_name", columns="survey_year", values="vacancy_rate_pct")
    T["burnout_pre"], T["burnout_now"] = bo[[2018, 2019]].mean(axis=1), bo[2024]
    T["gap_burnout_pts"] = T.burnout_now - T.burnout_pre
    T["vacancy_now"] = va[2024]
    T["vacancy_avg32"] = va[2024].mean()
    T["gap_vacancy_pts"] = T.vacancy_now - T.vacancy_avg32
    T["efficiency_score"] = S.efficiency_score
    T["gap_efficiency"] = -S.efficiency_resid
    for c in ["gap_wait_pct", "gap_ed_pts", "gap_los_days", "gap_readm_pts", "gap_burnout_pts", "gap_vacancy_pts", "gap_efficiency"]:
        T["rank_" + c[4:]] = T[c].rank(ascending=False, method="min").astype(int)
    # Slider floors: the best level any of the 32 countries shows after the pandemic,
    # and for burnout the country's own pre-COVID level.
    T["los_floor"] = W.avg_length_of_stay_days.min()
    T["readm_floor"] = W.readmission_30d_pct.min()
    T.round(4).to_csv(OUT / "what_to_do.csv")
    return T


# ---------------------------------------------------------------- main
def main():
    country, date, system, perf, wf = load()
    cq = wmean(perf, PERF_METRICS, ["country_name", "date_id", "year", "year_quarter", "pandemic_phase"])
    cy = wmean(perf, PERF_METRICS, ["country_name", "year"])
    wfy = wmean(wf, WF_METRICS, ["country_name", "survey_year"])
    cq.round(3).to_csv(OUT / "country_quarter.csv", index=False)
    cy.round(3).to_csv(OUT / "country_year.csv", index=False)
    wfy.round(3).to_csv(OUT / "workforce_country_year.csv", index=False)

    R = brief_areas(country, perf, wf, cq, cy, wfy)
    S, eff_slope = scores(country, perf, wf)
    W = waste(country, perf, S)
    R["clusters"] = cluster_model(S)
    R["drivers"] = driver_model(perf, wf)
    S = S.join(W[["capacity_freed_pct", "equiv_beds_freed", "avoidable_readm_per_1000_discharges", "los_bench"]])
    S.round(3).to_csv(OUT / "country_scorecard.csv")
    R["waste_totals"] = {
        "equiv_beds_freed_all": int(W.equiv_beds_freed.sum()),
        "top_capacity_freed_pct": W.capacity_freed_pct.sort_values(ascending=False).head(5).round(1).to_dict(),
        "top_equiv_beds": W.equiv_beds_freed.sort_values(ascending=False).head(5).round(0).to_dict(),
    }
    R["efficiency_outcome_per_resource_slope"] = round(float(eff_slope), 3)
    wait_burnout_model()
    what_to_do(perf, wfy, S, W)
    (OUT / "findings.json").write_text(json.dumps(R, indent=2, default=str), encoding="utf-8")
    print(json.dumps(R, indent=1, default=str))


if __name__ == "__main__":
    main()
