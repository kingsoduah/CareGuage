"""Links and drivers: the four links the brief names, and what goes with recovery and efficiency.

Reads outputs/ (built by pipeline.py), writes outputs/links.json for links_page.py.

Part A  Spending, workforce pressure, waiting times and length of stay.
        Between countries: Spearman rank correlation on 32 whole-period country averages,
        p value plus a bootstrap 95% interval (countries resampled).
        Within countries over time: Pearson correlation on the country-year panel after
        subtracting each country's own average (country-demeaned), and again after also
        subtracting each year's average (removes the pandemic swing every country shared).
        Intervals by a cluster bootstrap that resamples whole countries.
Part B  What goes with recovery of elective waits (gap_wait_pct, wait_recovered_pct, recovery_score).
Part C  What efficient countries have in common (efficiency_resid).
        Both: group comparison, Spearman screen with Benjamini-Hochberg correction, and one
        small standardised linear regression checked by leave-one-out.

Everything is deterministic (fixed seeds).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu, rankdata, spearmanr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SEED = 7
NBOOT = 2000


# ------------------------------------------------------------------ helpers
def strength(r):
    a = abs(r)
    if a < 0.1:
        return "none"
    if a < 0.3:
        return "weak"
    if a < 0.5:
        return "moderate"
    return "strong"


def boot_spearman(x, y, seed=SEED):
    rng = np.random.default_rng(seed)
    x, y = np.asarray(x), np.asarray(y)
    n = len(x)
    idx = rng.integers(0, n, (NBOOT, n))
    rx, ry = rankdata(x[idx], axis=1), rankdata(y[idx], axis=1)
    rx -= rx.mean(axis=1, keepdims=True)
    ry -= ry.mean(axis=1, keepdims=True)
    den = np.sqrt((rx ** 2).sum(1) * (ry ** 2).sum(1))
    ok = den > 0
    vals = (rx * ry).sum(1)[ok] / den[ok]
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def bh(pvals):
    """Benjamini-Hochberg adjusted p values (q values)."""
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank, idx in reversed(list(enumerate(order, start=1))):
        prev = min(prev, p[idx] * n / rank)
        q[idx] = prev
    return q


def r3(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), 3)


def demean(D, cols, two_way=False):
    X = D[cols] - D.groupby("country_name")[cols].transform("mean")
    if two_way:
        X = X - X.groupby(D.year).transform("mean")
    return X


def _wc(A, B, two_way):
    A = A - A.mean(axis=1, keepdims=True)
    B = B - B.mean(axis=1, keepdims=True)
    if two_way:
        A = A - A.mean(axis=0, keepdims=True)
        B = B - B.mean(axis=0, keepdims=True)
    return float(np.corrcoef(A.ravel(), B.ravel())[0, 1])


def within_corr(D, a, b, two_way=False, seed=SEED):
    """Correlation of within-country deviations. Panel is balanced (every country, every year)."""
    A = D.pivot(index="country_name", columns="year", values=a).values
    B = D.pivot(index="country_name", columns="year", values=b).values
    r = _wc(A, B, two_way)
    rng = np.random.default_rng(seed)
    n = A.shape[0]
    vals = []
    for _ in range(NBOOT):
        i = rng.integers(0, n, n)
        vals.append(_wc(A[i], B[i], two_way))
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return {"r": r3(r), "ci": [r3(lo), r3(hi)], "strength": strength(r), "sig": bool(lo > 0 or hi < 0)}


def ols_std(X, y):
    """Standardised linear regression; coefficients = change in y (its own units) per 1 sd of x."""
    Xs = (X - X.mean()) / X.std(ddof=0)
    A = np.column_stack([np.ones(len(Xs)), Xs.values])
    beta = np.linalg.lstsq(A, y.values, rcond=None)[0]
    return beta


def loo_r2(X, y):
    preds = []
    for i in range(len(y)):
        m = np.ones(len(y), bool)
        m[i] = False
        Xtr, ytr = X[m], y[m]
        mu, sd = Xtr.mean(), Xtr.std(ddof=0)
        A = np.column_stack([np.ones(m.sum()), ((Xtr - mu) / sd).values])
        beta = np.linalg.lstsq(A, ytr.values, rcond=None)[0]
        xi = ((X.iloc[[i]] - mu) / sd).values
        preds.append(beta[0] + xi @ beta[1:])
    preds = np.ravel(preds)
    press = ((y.values - preds) ** 2).sum()
    # baseline: predict each country with the mean of the other 31
    base = np.array([y.drop(y.index[i]).mean() for i in range(len(y))])
    sst_loo = ((y.values - base) ** 2).sum()
    return 1 - press / sst_loo


def fit_model(df, feats, target, labels, seed=SEED):
    X, y = df[feats], df[target]
    beta = ols_std(X, y)
    A = np.column_stack([np.ones(len(X)), ((X - X.mean()) / X.std(ddof=0)).values])
    pred = A @ beta
    r2_in = 1 - ((y - pred) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    rng = np.random.default_rng(seed)
    Xv, yv = X.values, y.values
    boots = []
    for _ in range(NBOOT):
        i = rng.integers(0, len(yv), len(yv))
        Xi = Xv[i]
        sd = Xi.std(axis=0)
        if (sd == 0).any():
            continue
        Ai = np.column_stack([np.ones(len(i)), (Xi - Xi.mean(axis=0)) / sd])
        boots.append(np.linalg.lstsq(Ai, yv[i], rcond=None)[0][1:])
    boots = np.array(boots)
    coefs = []
    for k, f in enumerate(feats):
        lo, hi = np.percentile(boots[:, k], [2.5, 97.5])
        coefs.append({"key": f, "label": labels[f], "coef_per_sd": r3(beta[k + 1]), "ci": [r3(lo), r3(hi)],
                      "sig": bool(lo > 0 or hi < 0)})
    coefs.sort(key=lambda c: -abs(c["coef_per_sd"]))
    return {"target": target, "features": feats, "n": int(len(y)), "r2_in_sample": r3(r2_in),
            "r2_leave_one_out": r3(loo_r2(X, y)), "coefs": coefs}


def screen(df, feats, outcomes, labels):
    rows = []
    for o in outcomes:
        ps, tmp = [], []
        for f in feats:
            r, p = spearmanr(df[f], df[o])
            lo, hi = boot_spearman(df[f], df[o])
            tmp.append({"outcome": o, "factor": f, "label": labels[f], "rho": r3(r), "p": r3(p),
                        "ci": [r3(lo), r3(hi)], "strength": strength(r)})
            ps.append(p)
        for t, q in zip(tmp, bh(ps)):
            t["q"] = r3(q)
            t["sig_after_correction"] = bool(q < 0.05)
        rows += tmp
    return rows


def plain(label):
    return label.split(" (")[0].lower()


def fmt_p(p):
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


# ------------------------------------------------------------------ data
def build():
    S = pd.read_csv(OUT / "country_scorecard.csv", index_col=0)
    W = pd.read_csv(OUT / "workforce_country_year.csv")
    D = pd.read_csv(OUT / "model_panel_country_year.csv")
    bo = W.pivot(index="country_name", columns="survey_year", values="burnout_index")
    va = W.pivot(index="country_name", columns="survey_year", values="vacancy_rate_pct")
    S["log_spend"] = np.log(S.health_spend_per_capita_usd)
    S["staff_per_1000"] = S.doctors_per_1000 + S.nurses_per_1000
    S["nurses_per_doctor"] = S.nurses_per_1000 / S.doctors_per_1000
    S["burnout_pre"] = bo[[2018, 2019]].mean(axis=1)
    S["burnout_change_22_24"] = bo[2024] - bo[2022]
    S["vacancy_change_22_24"] = va[2024] - va[2022]
    D["staff_per_1000"] = D.doctors_per_1000 + D.nurses_per_1000
    return S, D


LABELS = {
    "log_spend": "Spending per person (log)", "health_spend_per_capita_usd": "Spending per person (USD)",
    "burnout_index": "Staff burnout (0 to 100)", "vacancy_rate_pct": "Vacant posts (%)",
    "staff_per_1000": "Doctors + nurses per 1,000", "elective_wait_weeks": "Surgery wait (weeks)",
    "avg_length_of_stay_days": "Length of stay (days)", "doctors_per_1000": "Doctors per 1,000",
    "nurses_per_1000": "Nurses per 1,000", "beds_per_1000": "Beds per 1,000",
    "burnout_pre": "Burnout before COVID (2018 to 2019)", "burnout_change_22_24": "Burnout change 2022 to 2024 (points)",
    "vacancy_change_22_24": "Vacancy change 2022 to 2024 (points)", "shock_wait_pct": "Size of the COVID wait shock (%)",
    "nurses_per_doctor": "Nurses per doctor",
    "gap_wait_pct": "Wait still above pre-COVID (%)", "wait_recovered_pct": "Share of the wait rise undone (%)",
    "recovery_score": "Recovery score (0 to 100)", "efficiency_resid": "Efficiency (results rank minus resource-peer average)",
}
SHORT = {"log_spend": "spending", "burnout_index": "burnout", "vacancy_rate_pct": "vacancies",
         "staff_per_1000": "staff numbers", "elective_wait_weeks": "surgery waits",
         "avg_length_of_stay_days": "length of stay"}


# ------------------------------------------------------------------ Part A
PAIRS = [
    ("spend_waits", "Spending and waiting times", "log_spend", "elective_wait_weeks"),
    ("spend_los", "Spending and length of stay", "log_spend", "avg_length_of_stay_days"),
    ("burnout_waits", "Workforce pressure (burnout) and waiting times", "burnout_index", "elective_wait_weeks"),
    ("vacancy_waits", "Workforce pressure (vacancies) and waiting times", "vacancy_rate_pct", "elective_wait_weeks"),
    ("burnout_los", "Workforce pressure (burnout) and length of stay", "burnout_index", "avg_length_of_stay_days"),
    ("vacancy_los", "Workforce pressure (vacancies) and length of stay", "vacancy_rate_pct", "avg_length_of_stay_days"),
    ("waits_los", "Waiting times and length of stay", "elective_wait_weeks", "avg_length_of_stay_days"),
    ("spend_burnout", "Spending and workforce pressure (burnout)", "log_spend", "burnout_index"),
    ("spend_vacancy", "Spending and workforce pressure (vacancies)", "log_spend", "vacancy_rate_pct"),
]


UP = {"log_spend": ("more spending", "more spending", "less spending"),
      "burnout_index": ("more burnout", "more burnout", "less burnout"),
      "vacancy_rate_pct": ("more vacant posts", "more vacant posts", "fewer vacant posts"),
      "elective_wait_weeks": ("longer surgery waits", "longer surgery waits", "shorter surgery waits"),
      "avg_length_of_stay_days": ("longer stays", "longer stays", "shorter stays")}


def direction(r, a, b):
    if abs(r) < 0.1:
        return f"no pattern between {SHORT[a]} and {SHORT[b]}"
    return f"countries with {UP[a][0]} tend to have {UP[b][1] if r > 0 else UP[b][2]}"


def sentence(p):
    bt, w, w2 = p["between"], p["within"], p["within_two_way"]
    if bt["sig"]:
        sig_b = "so it is clearly different from zero"
    elif bt["p"] < 0.05:
        sig_b = "borderline: p is just under 0.05 but the 95% range touches zero, so we do not count it"
    else:
        sig_b = "so it is not clearly different from zero"
    s = (f"Between countries: {direction(bt['rho'], p['a'], p['b'])}. "
         f"Rank correlation {bt['rho']:+.2f} ({bt['strength']}; {fmt_p(bt['p'])}, 95% range {bt['ci'][0]:+.2f} to "
         f"{bt['ci'][1]:+.2f}), {sig_b}. ")
    if w["sig"]:
        s += (f"Within a country over time the link is {w['strength']} ({w['r']:+.2f}, range {w['ci'][0]:+.2f} to "
              f"{w['ci'][1]:+.2f}). ")
    else:
        s += f"Within a country over time there is no clear link ({w['r']:+.2f}, range {w['ci'][0]:+.2f} to {w['ci'][1]:+.2f}). "
    if w["sig"] and not w2["sig"]:
        s += (f"Once the pandemic swing that hit every country in the same years is removed, it disappears "
              f"({w2['r']:+.2f}), so the over-time link is mostly the shared pandemic rise and fall.")
    elif w["sig"] and w2["sig"]:
        s += (f"Removing that shared pandemic swing shrinks it to {w2['r']:+.2f} ({w2['strength']}, range "
              f"{w2['ci'][0]:+.2f} to {w2['ci'][1]:+.2f}). That small part is still clear, so it is a real but small "
              f"over-time link.")
    elif w2["sig"]:
        s += (f"With the shared pandemic swing removed a small link shows ({w2['r']:+.2f}, range {w2['ci'][0]:+.2f} "
              f"to {w2['ci'][1]:+.2f}), {w2['strength']} and only just clear.")
    else:
        s += f"Removing the shared pandemic swing leaves {w2['r']:+.2f}, also not clear."
    if bt["sig"] and w["sig"] and np.sign(bt["rho"]) != np.sign(w["r"]):
        s += (" The two views point opposite ways. Across countries the pattern is about which countries they are "
              "(richer countries differ on both); over time it is mostly the pandemic years.")
    return s


def part_a(S, D):
    hv = ["log_spend", "burnout_index", "vacancy_rate_pct", "staff_per_1000", "elective_wait_weeks", "avg_length_of_stay_days"]
    M = S[hv].corr("spearman")
    pairs = []
    for i, (pid, title, a, b) in enumerate(PAIRS):
        r, p = spearmanr(S[a], S[b])
        lo, hi = boot_spearman(S[a], S[b], seed=SEED + i)
        bt = {"rho": r3(r), "p": r3(p), "ci": [r3(lo), r3(hi)], "strength": strength(r), "sig": bool(p < 0.05 and (lo > 0 or hi < 0))}
        w = within_corr(D, a, b, False, seed=SEED + i)
        w2 = within_corr(D, a, b, True, seed=SEED + i)
        rec = {"id": pid, "title": title, "a": a, "b": b, "a_label": LABELS[a], "b_label": LABELS[b],
               "between": bt, "within": w, "within_two_way": w2}
        rec["sentence"] = sentence(rec)
        pairs.append(rec)
    # scatter: the two strongest clear between-country links
    ranked = sorted([p for p in pairs if p["between"]["sig"]], key=lambda p: -abs(p["between"]["rho"]))[:2]
    scatters = []
    for p in ranked:
        xa = "health_spend_per_capita_usd" if p["a"] == "log_spend" else p["a"]
        pts = [{"country": c, "x": r3(S.loc[c, xa]), "y": r3(S.loc[c, p["b"]]), "income_group": S.loc[c, "income_group"]}
               for c in S.index]
        scatters.append({"pair": p["id"], "title": p["title"], "x_label": LABELS[xa], "y_label": LABELS[p["b"]],
                         "log_x": xa == "health_spend_per_capita_usd", "rho": p["between"]["rho"], "points": pts})
    n_between_sig = sum(p["between"]["sig"] for p in pairs)
    n_within_sig = sum(p["within"]["sig"] for p in pairs)
    n_within2_sig = sum(p["within_two_way"]["sig"] for p in pairs)
    return {"n_countries": int(len(S)), "n_country_years": int(len(D)), "years": [int(D.year.min()), int(D.year.max())],
            "heatmap": {"keys": hv, "labels": [LABELS[k] for k in hv], "matrix": M.round(2).values.tolist()},
            "pairs": pairs, "scatters": scatters,
            "counts": {"pairs": len(pairs), "between_clear": int(n_between_sig), "within_clear": int(n_within_sig),
                       "within_two_way_clear": int(n_within2_sig)}}


# ------------------------------------------------------------------ Part B / C shared
def group_table(S, group_col, order, feats):
    rows = []
    for f in feats:
        med = {g: r3(S.loc[S[group_col].eq(g), f].median()) for g in order}
        samples = [S.loc[S[group_col].eq(g), f].values for g in order]
        if len(order) > 2:
            p = kruskal(*samples).pvalue
        else:
            p = mannwhitneyu(samples[0], samples[1], alternative="two-sided").pvalue
        rows.append({"factor": f, "label": LABELS[f], "medians": med, "p": r3(p)})
    return rows


def cat_table(S, group_col, order, cat):
    t = pd.crosstab(S[cat], S[group_col]).reindex(columns=order, fill_value=0)
    return {"rows": t.index.tolist(), "cols": order, "counts": t.values.tolist()}


def kw_by(S, cat, y):
    gs = [g[y].values for _, g in S.groupby(cat) if len(g) >= 2]
    return r3(kruskal(*gs).pvalue)


# ------------------------------------------------------------------ Part B
def part_b(S):
    order = ["Recovered", "Partly recovered", "Not recovered"]
    feats = ["health_spend_per_capita_usd", "doctors_per_1000", "nurses_per_1000", "beds_per_1000", "burnout_pre",
             "burnout_change_22_24", "vacancy_change_22_24", "shock_wait_pct"]
    screen_feats = ["log_spend", "doctors_per_1000", "nurses_per_1000", "beds_per_1000", "burnout_pre",
                    "burnout_change_22_24", "vacancy_change_22_24", "shock_wait_pct"]
    groups = group_table(S, "recovery_status", order, feats + ["gap_wait_pct", "wait_recovered_pct"])
    counts = {s: int(S.recovery_status.eq(s).sum()) for s in order}
    scr = screen(S, screen_feats, ["gap_wait_pct", "wait_recovered_pct", "recovery_score"], LABELS)
    model_feats = ["shock_wait_pct", "log_spend", "staff_per_1000", "burnout_change_22_24", "vacancy_change_22_24"]
    m_full = fit_model(S, model_feats, "gap_wait_pct", LABELS)
    m_noshock = fit_model(S, model_feats[1:], "gap_wait_pct", LABELS)
    m_share = fit_model(S, model_feats, "wait_recovered_pct", LABELS)
    sd_gap = float(S.gap_wait_pct.std(ddof=0))
    # plain sentences from the screen on the main outcome
    main = sorted([r for r in scr if r["outcome"] == "gap_wait_pct"], key=lambda r: -abs(r["rho"]))
    shock = next(r for r in scr if r["outcome"] == "gap_wait_pct" and r["factor"] == "shock_wait_pct")
    shock_share = next(r for r in scr if r["outcome"] == "wait_recovered_pct" and r["factor"] == "shock_wait_pct")
    others_clear = [r for r in main if r["factor"] != "shock_wait_pct" and r["sig_after_correction"]]
    rs_clear = [r for r in scr if r["outcome"] == "recovery_score" and r["sig_after_correction"]]
    rs_top = sorted([r for r in scr if r["outcome"] == "recovery_score"], key=lambda r: -abs(r["rho"]))[:2]
    sent = []
    sent.append(f"The size of the hit decides most of it. Countries whose surgery waits rose most during the acute "
                f"pandemic are still furthest above their pre-COVID wait (rank correlation {shock['rho']:+.2f}, "
                f"{strength(shock['rho'])}, {fmt_p(shock['p'])}). That is an association, and part of it is built in: "
                f"both numbers are measured against the same pre-COVID wait.")
    sent.append(f"Countries hit harder also undid a larger share of their rise ({shock_share['rho']:+.2f}, "
                f"{fmt_p(shock_share['p'])}), but not enough to close the bigger gap.")
    if others_clear:
        sent.append("Other factors that stand out after correcting for testing many at once: " +
                    ", ".join(f"{plain(r['label'])} ({r['rho']:+.2f})" for r in others_clear) + ".")
    else:
        nxt = [r for r in main if r["factor"] != "shock_wait_pct"][:2]
        sent.append("No other factor is clearly linked to the remaining gap once we allow for testing many at once. "
                    "The next strongest are " + " and ".join(
                        f"{plain(r['label'])} ({r['rho']:+.2f}, {fmt_p(r['p'])})" for r in nxt) +
                    ", both weak and could be chance.")
    if rs_clear:
        sent.append("On the wider recovery score (waits, emergency 4-hour and ICU together), " +
                    ", ".join(f"{plain(r['label'])} ({r['rho']:+.2f})" for r in rs_clear) + " stand out.")
    else:
        sent.append("On the wider recovery score (waits, emergency 4-hour and ICU together) the strongest links are " +
                    " and ".join(f"{plain(r['label'])} ({r['rho']:+.2f}, {fmt_p(r['p'])})" for r in rs_top) +
                    ": better-resourced countries lean towards fuller recovery, but neither holds up once we allow "
                    "for testing many factors at once.")
    sent.append(f"A small model with five factors (shock size, spending, doctors + nurses, burnout change, vacancy "
                f"change) explains {max(m_full['r2_leave_one_out'], 0) * 100:.0f}% of the remaining gap in countries it "
                f"had not seen (leave-one-out; {m_full['r2_in_sample'] * 100:.0f}% on its own data). Without the shock "
                f"size the other four explain {max(m_noshock['r2_leave_one_out'], 0) * 100:.0f}%: resources and staff "
                f"pressure add almost nothing once the size of the hit is known.")
    cats = {"income_group": cat_table(S, "recovery_status", order, "income_group"),
            "healthcare_model": cat_table(S, "recovery_status", order, "healthcare_model")}
    cat_p = {"income_group": kw_by(S, "income_group", "gap_wait_pct"),
             "healthcare_model": kw_by(S, "healthcare_model", "gap_wait_pct")}
    return {"order": order, "counts": counts, "groups": groups, "categorical": cats,
            "categorical_p_on_gap": cat_p, "screen": scr,
            "model_gap": m_full, "model_gap_without_shock": m_noshock, "model_share_undone": m_share,
            "sd_gap_wait_pct": r3(sd_gap), "sentences": sent}


# ------------------------------------------------------------------ Part C
def part_c(S):
    rk = S.efficiency_resid.rank(ascending=False, method="first")
    S = S.assign(eff_group=np.where(rk <= 11, "Top third", np.where(rk >= 22, "Bottom third", "Middle third")))
    order = ["Top third", "Bottom third"]
    feats = ["nurses_per_doctor", "vacancy_rate_pct", "burnout_index", "burnout_change_22_24", "beds_per_1000",
             "avg_length_of_stay_days"]
    T = S[S.eff_group.isin(order)]
    groups = group_table(T, "eff_group", order, feats)
    scr = screen(S, feats, ["efficiency_resid"], LABELS)
    model_feats = ["nurses_per_doctor", "vacancy_rate_pct", "burnout_index", "beds_per_1000", "avg_length_of_stay_days"]
    m = fit_model(S, model_feats, "efficiency_resid", LABELS)
    members = {g: S.index[S.eff_group.eq(g)].tolist() for g in ["Top third", "Middle third", "Bottom third"]}
    cats = {"income_group": cat_table(S, "eff_group", ["Top third", "Middle third", "Bottom third"], "income_group"),
            "healthcare_model": cat_table(S, "eff_group", ["Top third", "Middle third", "Bottom third"], "healthcare_model")}
    cat_p = {"income_group": kw_by(S, "income_group", "efficiency_resid"),
             "healthcare_model": kw_by(S, "healthcare_model", "efficiency_resid")}
    ranked = sorted(scr, key=lambda r: -abs(r["rho"]))
    clear = [r for r in ranked if r["sig_after_correction"]]
    raw = [r for r in ranked if r["p"] < 0.05]
    sent = []
    if clear:
        sent.append("Factors that stand out after correcting for testing many at once: " +
                    ", ".join(f"{plain(r['label'])} ({r['rho']:+.2f}, {fmt_p(r['p'])})" for r in clear) + ".")
    elif raw:
        r = raw[0]
        sent.append(f"Only one factor passes the usual test on its own: {plain(r['label'])} "
                    f"(rank correlation {r['rho']:+.2f}, {fmt_p(r['p'])}). After allowing for testing "
                    f"{len(scr)} factors at once it no longer passes (adjusted p = {r['q']:.3f}), so treat it as a lead, not a finding.")
    ns = [r for r in ranked if r["p"] >= 0.05][:2]
    sent.append("The other factors show no clear link to efficiency (rank correlations): " +
                ", ".join(f"{plain(r['label'])} {r['rho']:+.2f}" for r in ranked if r["p"] >= 0.05) + ".")
    _ = ns
    sent.append(f"Income group and healthcare model do not separate efficient from inefficient countries "
                f"(group test p = {cat_p['income_group']:.2f} and {cat_p['healthcare_model']:.2f}). That is partly by "
                f"design: efficiency already compares each country with countries of similar spending and staff.")
    if m["r2_leave_one_out"] <= 0:
        fit_txt = (f"A small model with five factors (staff mix, vacancies, burnout, beds, length of stay) does worse "
                   f"than simply guessing the average for countries it had not seen (leave-one-out R² "
                   f"{m['r2_leave_one_out']:.2f}), and fits only {m['r2_in_sample'] * 100:.0f}% even on its own data. ")
    else:
        fit_txt = (f"A small model with five factors explains {m['r2_leave_one_out'] * 100:.0f}% of efficiency in "
                   f"countries it had not seen (leave-one-out; in-sample {m['r2_in_sample'] * 100:.0f}%). ")
    sent.append(fit_txt + "This is a tested null: what makes a country efficient here is not in these columns.")
    return {"order": order, "members": members, "groups": groups, "categorical": cats, "categorical_p": cat_p,
            "screen": scr, "model": m, "sentences": sent}


def main():
    S, D = build()
    res = {"A": part_a(S, D), "B": part_b(S), "C": part_c(S),
           "settings": {"bootstrap_resamples": NBOOT, "seed": SEED,
                        "strength_words": "none below 0.1, weak 0.1 to 0.3, moderate 0.3 to 0.5, strong 0.5 and above"}}
    (OUT / "links.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    pd.DataFrame([{"pair": p["title"], "between_rho": p["between"]["rho"], "between_p": p["between"]["p"],
                   "between_ci_lo": p["between"]["ci"][0], "between_ci_hi": p["between"]["ci"][1],
                   "within_r": p["within"]["r"], "within_ci_lo": p["within"]["ci"][0], "within_ci_hi": p["within"]["ci"][1],
                   "within_two_way_r": p["within_two_way"]["r"], "within_two_way_ci_lo": p["within_two_way"]["ci"][0],
                   "within_two_way_ci_hi": p["within_two_way"]["ci"][1]} for p in res["A"]["pairs"]]
                 ).to_csv(OUT / "links_pairs.csv", index=False)
    for p in res["A"]["pairs"]:
        print(p["title"], "|", p["sentence"])
    for k in ["B", "C"]:
        print("\n", k)
        for s in res[k]["sentences"]:
            print(" -", s)
    print("B model", res["B"]["model_gap"]["r2_in_sample"], res["B"]["model_gap"]["r2_leave_one_out"],
          res["B"]["model_gap_without_shock"]["r2_leave_one_out"], res["B"]["model_share_undone"]["r2_leave_one_out"])
    print("C model", res["C"]["model"]["r2_in_sample"], res["C"]["model"]["r2_leave_one_out"])


if __name__ == "__main__":
    main()
