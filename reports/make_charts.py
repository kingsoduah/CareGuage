"""Build CareGauge report charts from outputs/ and analysis/assumptions.json (read only)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
CH = ROOT / "reports" / "charts"
CH.mkdir(parents=True, exist_ok=True)
FOOTER = "Synthetic data: every performance, workforce and spending figure is simulated for the 10Alytics challenge."

TEAL, AMBER, RED, GREY, INK, NG = "#0f766e", "#d97706", "#b91c1c", "#9ca3af", "#1f2937", "#7c3aed"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#9ca3af", "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.grid": True,
    "grid.color": "#e5e7eb", "grid.linewidth": 0.7, "axes.axisbelow": True,
})

F = json.load(open(OUT / "findings.json", encoding="utf-8"))
A = json.load(open(ROOT / "analysis" / "assumptions.json", encoding="utf-8"))
L = json.load(open(OUT / "links.json", encoding="utf-8"))
S = pd.read_csv(OUT / "country_scorecard.csv")
W = pd.read_csv(OUT / "waste_capacity_lens.csv")
T = pd.read_csv(OUT / "what_to_do.csv")


def save(fig, name):
    fig.text(0.01, 0.008, FOOTER, fontsize=7.5, color="#6b7280", style="italic", ha="left", va="bottom")
    fig.savefig(CH / name, dpi=170, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def shade_phases(ax, labels):
    idx = {q: i for i, q in enumerate(labels)}
    ax.axvspan(idx["2020 Q2"] - .5, idx["2021 Q3"] + .5, color="#fee2e2", alpha=.6, lw=0)
    ax.axvspan(idx["2021 Q4"] - .5, idx["2022 Q4"] + .5, color="#fef3c7", alpha=.6, lw=0)
    y = ax.get_ylim()[1]
    ax.text(idx["2020 Q2"], y, "Acute", va="top", fontsize=8, color=RED)
    ax.text(idx["2021 Q4"], y, "Recovery", va="top", fontsize=8, color=AMBER)
    ticks = [i for i, q in enumerate(labels) if q.endswith("Q1")]
    ax.set_xticks(ticks, [labels[i][:4] for i in ticks])


# 1 ICU pre vs acute
icu = pd.read_csv(OUT / "a1_icu_pre_vs_acute.csv").sort_values("change_pts")
fig, ax = plt.subplots(figsize=(8, 7.2))
y = range(len(icu))
ax.hlines(y, icu["Pre-Pandemic"], icu["Acute Pandemic"], color=GREY, lw=2)
ax.scatter(icu["Pre-Pandemic"], y, color=GREY, s=28, label="Pre-pandemic (2018 Q1 to 2020 Q1)", zorder=3)
ax.scatter(icu["Acute Pandemic"], y, color=RED, s=28, label="Acute (2020 Q2 to 2021 Q3)", zorder=3)
ax.set_yticks(list(y), [f"{c}  +{d:.1f}" for c, d in zip(icu.country_name, icu.change_pts)])
for t in ax.get_yticklabels():
    if t.get_text().startswith("Nigeria"):
        t.set_color(NG); t.set_fontweight("bold")
ax.set_xlabel("ICU occupancy, % of beds (label = rise in points)")
ax.set_title("ICU occupancy rose in every country; most in Egypt, Nigeria, Ethiopia")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=False, fontsize=8)
save(fig, "01_icu_pre_vs_acute.png")

# 2 ED by quarter + 3 respiratory
ed = pd.read_csv(OUT / "a1_ed_by_quarter.csv")
rs = pd.read_csv(OUT / "a1_respiratory_by_quarter.csv")
pre = rs[rs.pandemic_phase == "Pre-Pandemic"].respiratory_illness_pct
band = pre.mean() + pre.std()
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.8))
x = range(len(ed))
a1.plot(x, ed.ed_4hr_pct, color=TEAL, lw=2.2, marker="o", ms=3)
a1.set_ylim(50, 85)
shade_phases(a1, list(ed.year_quarter))
i_low = ed.ed_4hr_pct.idxmin(); i_drop = ed.ed_4hr_pct.diff().idxmin()
a1.annotate(f"Lowest: {ed.year_quarter[i_low]}, {ed.ed_4hr_pct[i_low]:.1f}%", (i_low, ed.ed_4hr_pct[i_low]),
            xytext=(i_low + 1, 52), fontsize=8, arrowprops=dict(arrowstyle="-", color=INK))
a1.annotate(f"Biggest fall: {ed.year_quarter[i_drop]}, {ed.ed_4hr_pct.diff()[i_drop]:.1f} pts", (i_drop, ed.ed_4hr_pct[i_drop]),
            xytext=(1, 60), fontsize=8, arrowprops=dict(arrowstyle="-", color=INK))
a1.set_ylabel("% seen within 4 hours"); a1.set_title("Emergency 4-hour performance, all countries")
a2.plot(x, rs.respiratory_illness_pct, color=AMBER, lw=2.2, marker="o", ms=3)
a2.axhline(band, color=GREY, ls="--", lw=1)
a2.text(0, band + 0.05, f"Normal band top: pre mean + 1 sd = {band:.2f}%", fontsize=8, color="#4b5563")
a2.set_ylim(8.2, 11)
shade_phases(a2, list(rs.year_quarter))
a2.set_ylabel("% with a respiratory consultation"); a2.set_title("Recorded respiratory illness, back in band 2023 Q1")
fig.tight_layout()
save(fig, "02_ed_and_respiratory.png")

# 4 Elective 2019 vs 2021
el = pd.read_csv(OUT / "a2_elective_2019_vs_2021.csv").sort_values("pct_chg")
med = F["elective"]["median_pct_change"]
fig, ax = plt.subplots(figsize=(8, 7.2))
cols = [NG if c == "Nigeria" else (TEAL if abs(p - med) <= 10 else GREY) for c, p in zip(el.country_name, el.pct_chg)]
ax.barh(el.country_name, el.pct_chg, color=cols)
ax.axvline(med, color=INK, ls="--", lw=1)
ax.text(med + 3, 1, f"Median rise {med}%", fontsize=8)
ax.set_xlabel("% change in median elective wait, 2019 to 2021")
ax.set_title("Elective waits 2019 to 2021: teal = within 10 points of the median")
save(fig, "03_elective_2019_2021.png")

# 5 Nordics + Germany, UK vs EU waits
nd = pd.read_csv(OUT / "a2_nordic_de_quarterly.csv")
uk = pd.read_csv(OUT / "a2_uk_vs_eu_waits.csv")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.8))
pal = [TEAL, AMBER, RED, "#2563eb", NG]
for c, col in zip(["Denmark", "Finland", "Germany", "Norway", "Sweden"], pal):
    a1.plot(range(len(nd)), nd[c], label=c, color=col, lw=1.8)
ticks = [i for i, q in enumerate(nd.year_quarter) if q.endswith("Q1")]
a1.set_xticks(ticks, [nd.year_quarter[i][:4] for i in ticks])
a1.set_ylabel("Median wait, weeks"); a1.set_title("Nordics and Germany, 2021 Q1 to 2024 Q4")
a1.legend(frameon=False, fontsize=8, ncol=2)
a2.plot(uk.year, uk.uk_wait, color=RED, lw=2.2, marker="o", label="United Kingdom")
a2.plot(uk.year, uk.eu_wait, color=TEAL, lw=2.2, marker="o", label="EU members")
a2.axhline(uk.uk_wait[uk.year == 2019].iloc[0], color=GREY, ls="--", lw=1)
a2.text(2018, 8.3, "UK 2019 level", fontsize=8, color="#4b5563")
a2.set_ylabel("Median wait, weeks"); a2.set_title("UK against EU members, yearly")
a2.legend(frameon=False, fontsize=8)
fig.tight_layout()
save(fig, "04_waits_nordic_uk.png")

# 6 Recovery gap by country
s = S.sort_values("gap_wait_pct")
cmap = {"Recovered": TEAL, "Partly recovered": AMBER, "Not recovered": RED}
fig, ax = plt.subplots(figsize=(8, 7.2))
ax.barh(s.country_name, s.gap_wait_pct, color=[cmap[v] for v in s.recovery_status],
        edgecolor=[NG if c == "Nigeria" else "none" for c in s.country_name], linewidth=2)
ax.axvline(10, color=INK, ls=":", lw=1); ax.axvline(40, color=INK, ls=":", lw=1)
ax.text(10.5, 0, "10%", fontsize=8); ax.text(40.5, 0, "40%", fontsize=8)
for k, v in cmap.items():
    ax.barh([], [], color=v, label=f"{k} ({(S.recovery_status == k).sum()})")
ax.legend(frameon=False, fontsize=8, loc="lower right")
ax.set_xlabel("Gap % = (2023 to 2024 wait / pre-pandemic wait - 1) x 100")
ax.set_title("Who recovered: surgery wait against pre-pandemic level")
save(fig, "05_recovery_gap.png")

# 7 Spending UK vs EU
sp = pd.read_csv(OUT / "a3_uk_vs_eu_spend.csv")
fig, ax = plt.subplots(figsize=(8, 3.4))
w_ = 0.38
ax.bar(sp.year - w_ / 2, sp.uk, w_, color=RED, label="United Kingdom")
ax.bar(sp.year + w_ / 2, sp.eu, w_, color=TEAL, label="EU members")
for yr, u, g in zip(sp.year, sp.uk, sp.gap_pct):
    ax.text(yr, u + 120, f"{g:.1f}%", ha="center", fontsize=8)
ax.set_ylim(0, 6300); ax.set_ylabel("USD per person, annualised")
ax.set_title("Health spending per person: UK below the EU average every year (label = UK gap)")
ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
save(fig, "06_spending_uk_eu.png")

# 8 Workforce: by year + scatter
by = pd.read_csv(OUT / "a4_burnout_vacancy_by_year.csv")
pts = pd.read_csv(OUT / "a4_vacancy_vs_burnout_points.csv")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 3.9))
a1.plot(by.survey_year, by.burnout_index, color=RED, lw=2.2, marker="o", label="Burnout index (0 to 100)")
a1.set_ylabel("Burnout index"); a1.set_ylim(55, 76)
b = a1.twinx(); b.spines["top"].set_visible(False); b.grid(False)
b.plot(by.survey_year, by.vacancy_rate_pct, color=TEAL, lw=2.2, marker="s", label="Vacancy rate (%)")
b.set_ylabel("Vacant posts, %"); b.set_ylim(6, 16)
a1.annotate("Peak 2022: 73.5", (2022, 73.54), xytext=(2018.2, 73), fontsize=8, arrowprops=dict(arrowstyle="-"))
h1, l1 = a1.get_legend_handles_labels(); h2, l2 = b.get_legend_handles_labels()
a1.legend(h1 + h2, l1 + l2, frameon=False, fontsize=8, loc="lower right")
a1.set_title("Burnout and vacancies by survey year")
a2.scatter(pts.burnout_index, pts.vacancy_rate_pct, s=6, alpha=.35, color=TEAL, lw=0)
ng = pts[pts.country_name == "Nigeria"]
a2.scatter(ng.burnout_index, ng.vacancy_rate_pct, s=10, color=NG, lw=0, label="Nigeria regions")
a2.set_xlabel("Burnout index"); a2.set_ylabel("Vacant posts, %")
a2.set_title(f"Every region and year (n = {F['workforce']['n_region_years']:,}), r = {F['workforce']['vacancy_burnout_r']}")
a2.legend(frameon=False, fontsize=8)
fig.tight_layout()
save(fig, "07_workforce.png")

# 9 UK vs EU vacancies
wf = F["workforce"]
yrs = list(wf["uk_vacancy_by_year"])
fig, ax = plt.subplots(figsize=(8, 3.2))
ax.plot(yrs, list(wf["uk_vacancy_by_year"].values()), color=RED, lw=2.2, marker="o", label="United Kingdom")
ax.plot(yrs, list(wf["eu_vacancy_by_year"].values()), color=TEAL, lw=2.2, marker="o", label="EU members")
ax.set_ylabel("Vacant posts, %"); ax.set_title("Staff vacancies: UK against EU members")
ax.legend(frameon=False, fontsize=8)
save(fig, "08_vacancy_uk_eu.png")

# 10 Waste lens
fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2))
g = W[W.capacity_freed_pct > 0].sort_values("capacity_freed_pct")
a1.barh(g.country_name, g.capacity_freed_pct, color=TEAL)
a1.set_xlabel("% of bed capacity"); a1.set_title("Capacity freed if stays matched income-group median")
g = W[W.avoidable_readm_per_1000_discharges > 0].sort_values("avoidable_readm_per_1000_discharges")
a2.barh(g.country_name, g.avoidable_readm_per_1000_discharges, color=[NG if c == "Nigeria" else AMBER for c in g.country_name])
a2.set_xlabel("per 1,000 discharges"); a2.set_title("Avoidable emergency readmissions")
fig.tight_layout()
save(fig, "09_waste_lens.png")

# 11 Supply of capacity vs excess deaths
fig, axs = plt.subplots(1, 3, figsize=(11, 3.5), sharey=True)
for ax, (col, lab) in zip(axs, [("nurses_per_1000", "Nurses per 1,000"), ("beds_per_1000", "Beds per 1,000"),
                                ("shock_icu", "ICU rise, pre to acute (points)")]):
    rho = S[col].corr(S.shock_excess_mort, method="spearman")
    ax.scatter(S[col], S.shock_excess_mort, s=22, color=[NG if c == "Nigeria" else TEAL for c in S.country_name])
    ax.set_xlabel(lab); ax.set_title(f"rho = {rho:+.2f}", fontsize=10)
axs[0].set_ylabel("Acute excess deaths per 100k")
fig.suptitle("Countries with more nurses and beds, and a smaller ICU surge, had fewer acute excess deaths (association)",
             x=0.01, ha="left", fontsize=11, fontweight="bold")
fig.tight_layout()
save(fig, "10_supply_vs_excess_deaths.png")

# 12 Environmental impact: high income, stays above peer
occ = A["bed_occupancy_pct"][0]["value"] / 100
hw = A["hazardous_waste_kg_per_bed_day"][0]["value"]
en = A["energy_kwh_per_bed_day"][0]["value"]
co = A["carbon_kg_co2e_per_bed_day"][0]["value"]
su = A["supplies_usd_per_bed_day"][0]["value"]
env = W[(W.income_group == "High income") & (W.equiv_beds_freed > 0)].copy()
env["bed_days_m"] = env.equiv_beds_freed * occ * 365 / 1e6
env["carbon_kt"] = env.bed_days_m * 1e6 * co / 1e6
env["waste_t"] = env.bed_days_m * 1e6 * hw / 1e3
env["energy_gwh"] = env.bed_days_m * 1e6 * en / 1e6
env["supplies_musd"] = env.bed_days_m * 1e6 * su / 1e6
env = env.sort_values("carbon_kt")
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(env.country_name, env.carbon_kt, color=TEAL)
for yv, v in enumerate(env.carbon_kt):
    ax.text(v, yv, f" {v:,.0f}", va="center", fontsize=8)
ax.set_xlabel("thousand tonnes CO2e a year (derived)")
ax.set_title("Carbon tied to stays above the high-income median")
save(fig, "11_environment_high_income.png")

# 13 Disease trends
dz = pd.read_csv(OUT / "a5_cvd_diabetes_by_who_region.csv")
ca = pd.read_csv(OUT / "a5_cancer_hic_vs_lic.csv")
fig, axs = plt.subplots(1, 3, figsize=(11, 3.6))
pal6 = [TEAL, AMBER, RED, "#2563eb", NG, "#4b5563"]
for (r, gdf), col in zip(dz.groupby("who_region"), pal6):
    axs[0].plot(gdf.year, gdf.cardiovascular_prevalence_pct, color=col, lw=1.8, label=r.replace(" Region", ""))
    axs[1].plot(gdf.year, gdf.diabetes_prevalence_pct, color=col, lw=1.8)
axs[0].set_title("Recorded heart disease, %"); axs[1].set_title("Diabetes, adults 20 to 79, %")
fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.36, -0.06), ncol=6, frameon=False, fontsize=7.5)
for inc, col in [("High income", TEAL), ("Low income", RED)]:
    gdf = ca[ca.inc == inc]
    axs[2].plot(gdf.year, gdf.cancer_incidence_per_100k, color=col, lw=2, marker="o", ms=3, label=inc)
axs[2].set_yscale("log"); axs[2].set_title("Recorded new cancers per 100k (log)")
axs[2].legend(frameon=False, fontsize=8)
fig.tight_layout()
fig.subplots_adjust(bottom=0.2)
save(fig, "12_disease_trends.png")

# ---- derived numbers for the report
print("ENV high income, occupancy", occ)
print(env[["country_name", "equiv_beds_freed", "bed_days_m", "carbon_kt", "waste_t", "energy_gwh", "supplies_musd"]].round(2).to_string())
print("totals", env[["bed_days_m", "carbon_kt", "waste_t", "energy_gwh", "supplies_musd"]].sum().round(2).to_dict())
n = T[T.country_name == "Nigeria"].iloc[0]
occ_ng = A["bed_occupancy_pct"][1]["value"] / 100
dis = n.beds_total * occ_ng * 365 / n.los_post
readm = dis * n.gap_readm_pts / 100
bd = readm * n.los_post
cost = bd * A["cost_per_bed_day_intl_usd_2010"]["values"]["Nigeria"]
print("NG discharges", round(dis), "readm avoided", round(readm), "bed-days", round(bd), "cost I$", round(cost))
print("NG what_to_do", n.to_dict())
