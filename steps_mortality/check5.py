"""Check 5 for module 1 (steps and mortality): fairness and consistency across groups, under two wear rules.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5);
Uri Kartoun reviews. Public NHANES 2005-2006 data; aggregates only; counts below 11 suppressed.

Wear rules compared (decided 2026-12-19):
  standard    at least 4 valid days (10+ hours of wear), the common rule (Troiano et al., 2008); no reweighting.
  wear-aware  at least 1 valid day, as the source (Saint-Maurice et al., 2020), with survey weights divided by the
              modelled probability of having at least 1 valid day (logistic model on age group, sex, race and
              ethnicity, income group and education, among examined adults 40+ eligible for mortality linkage),
              so the people the device data leave out are represented by similar people who are in.

Panel a: survey-weighted share of examined adults 40+ each rule excludes, by group (design-based CI).
Panel b: HR for 8,000 vs 4,000 steps/day in each group under each rule, from one model per rule and grouping with
  group-specific spline terms (shared covariate effects), design-based variance. Labels (the labeling rule):
  an equivalence test on the 95% CI (Schuirmann, 1987); margin chosen 2026-12-20, after the first group results
  were known, and unchanged since: a ratio margin of
  0.80 to 1.25 (a group whose HR differs by more than about a quarter). Corrected 2026-12-29: the CI is that of the ratio
  between the group's HR and everybody else's in the grouping (their average, by weighted number of people), from the same model;
  before, it was the group's own CI against the margin around the overall HR.
  consistent             the 95% CI of the ratio lies inside 0.80 to 1.25
  gap stated             it lies entirely outside
  insufficient evidence  fewer than 30 people on one side, or the CI crosses a margin limit, so the data cannot decide

Groups: age (40-59, 60-69, 70+), sex, race and ethnicity (NHANES categories), family income-to-poverty ratio
(<1.30, 1.30-3.49, 3.50+, not reported), and, for the wear-aware rule only, wear level (1-3 vs 4-7 valid days).

Run:  python -I steps_mortality/check5.py <data_dir> <shared_src_dir>
Writes steps_mortality/results/check5.json and .txt.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cox  # noqa: E402
import run  # noqa: E402

MIN_N = 30
MARGIN_RATIO = 1.25   # check 5: ratio of the group's HR to everybody else's within 0.80 to 1.25
SUPPRESS = 11
GROUPINGS = {
    "Age": ("age_grp", ["40-59", "60-69", "70+"]),
    "Sex": ("sex", ["Men", "Women"]),
    "Race and ethnicity": ("race", ["NH white", "NH black", "Mexican American", "Other"]),
    "Income (PIR)": ("pir_grp", ["<1.30", "1.30-3.49", "3.50+", "not reported"]),
    "Wear level": ("wear_lvl", ["1-3 valid days", "4-7 valid days"]),
}


def add_groups(df):
    df = df.copy()
    df["age_grp"] = pd.cut(df["age"], [39, 59, 69, 200], labels=["40-59", "60-69", "70+"]).astype(str)
    df["sex"] = np.where(df["female"] == 1, "Women", "Men")
    df["pir_grp"] = np.select([df["pir"] < 1.30, df["pir"] < 3.50, df["pir"] >= 3.50],
                              ["<1.30", "1.30-3.49", "3.50+"], "not reported")
    vd = df["valid_days"].fillna(0)
    df["wear_lvl"] = np.where(vd >= 4, "4-7 valid days", np.where(vd >= 1, "1-3 valid days", "none"))
    return df


def logistic(X, y, w, iters=50):
    """Weighted logistic regression by Newton-Raphson; returns coefficients (first column of X is the intercept)."""
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(X @ b)))
        g = X.T @ (w * (y - p))
        H = (X * (w * p * (1 - p))[:, None]).T @ X
        step = np.linalg.solve(H, g)
        b += step
        if np.max(np.abs(step)) < 1e-9:
            break
    return b


def dummies(df, cols):
    parts = [np.ones((len(df), 1))]
    for c in cols:
        levels = sorted(df[c].astype(str).unique())[1:]
        parts += [(df[c].astype(str) == v).to_numpy(float)[:, None] for v in levels]
    return np.column_stack(parts)


def inclusion_weights(elig):
    """P(at least 1 valid day) given demographics, among examined 40+ eligible for linkage."""
    X = dummies(elig, ["age_grp", "sex", "race", "pir_grp", "educ"])
    y = (elig["valid_days"].fillna(0) >= 1).to_numpy(float)
    w = elig["WTMEC2YR"].to_numpy(float)
    b = logistic(X, y, w / w.mean())
    p = 1 / (1 + np.exp(-(X @ b)))
    return pd.Series(p, index=elig.index)


def cohort(base, rule):
    a = base[base["mort_ok"] & base["PERMTH_INT"].notna() & (base["WTMEC2YR"] > 0)].copy()
    need = 4 if rule == "standard" else 1
    a = a[a["valid_days"].fillna(0) >= need].copy()
    a["time"] = np.minimum(a["PERMTH_INT"], a["cut2015"])
    a["event"] = ((a["MORTSTAT"] == 1) & (a["PERMTH_INT"] <= a["cut2015"])).astype(float)
    a = a[a["time"] > 0]
    a["w"] = a["WTMEC2YR"] if rule == "standard" else a["WTMEC2YR"] / a["p_incl"]
    a["w"] = a["w"] / a["w"].mean()
    return a


def _dedupe(X):
    keep, seen = [], []
    for j in range(X.shape[1]):
        col = X[:, j]
        if col.std() == 0 or any(np.array_equal(col, s) for s in seen):
            continue
        keep.append(j)
        seen.append(col)
    return X[:, keep]


def overall_hr(a, knots):
    X, _ = run.design_matrix(a, knots)
    fr = cox.fit_survey(a["time"].to_numpy(float), a["event"].to_numpy(float), X, a["w"].to_numpy(float),
                        a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy())
    kk = np.asarray(knots) / 1000
    r = cox.hr_between(fr, [0, 1], cox.rcs_basis(np.array([8.0]), kk)[0], cox.rcs_basis(np.array([4.0]), kk)[0])
    return r, fr["ddf"]


def equivalence_label(n, lo, hi, ref, margin, ratio=False, min_n=30):
    """An equivalence test on a 95% CI (Schuirmann, 1987). Margin chosen 2026-12-20, after the first group results were known.
    consistent: the CI lies inside the margin around ref; gap stated: it lies entirely outside; insufficient evidence: fewer
    than min_n people, or the CI crosses a margin limit, so the data cannot decide."""
    if n is None or n < min_n or lo is None or hi is None:
        return "insufficient evidence"
    low, high = (ref / margin, ref * margin) if ratio else (ref - margin, ref + margin)
    if low <= lo and hi <= high:
        return "consistent"
    if hi < low or lo > high:
        return "gap stated"
    return "insufficient evidence"


def difference_label(n, others, lo, hi, margin):
    """Check 5 label since 2026-12-29: the CI of the ratio of the group's hazard ratio to everybody else's,
    against the margin around 1; at least 30 people on both sides. The earlier label (the group's own CI against the margin around the
    overall value, as if that value were exact) is kept in the results as label_before_correction."""
    return equivalence_label(min(n, others), lo, hi, 1.0, margin, ratio=True, min_n=MIN_N)


def against_others(fr, i, weight, v):
    """Ratio of group i's HR to the others' average (by weighted number of people), with its 95% CI, from the model that has a
    step curve for every group (the first 2 x groups coefficients)."""
    o = np.where(np.arange(len(weight)) == i, 0.0, weight)
    c = np.concatenate([(float(k == i) - o[k] / o.sum()) * v for k in range(len(weight))])
    d, se = float(c @ fr["beta"][:len(c)]), float(np.sqrt(c @ fr["cov"][:len(c), :len(c)] @ c))
    q = stats.t.ppf(0.975, fr["ddf"])
    return dict(zip(("est", "lo", "hi"), (float(np.exp(z)) for z in (d, d - q * se, d + q * se))))


def group_hrs(a, knots, col, levels, overall):
    kk = np.asarray(knots) / 1000
    B = cox.rcs_basis(a["steps"].to_numpy() / 1000, kk)
    present = [lv for lv in levels if (a[col] == lv).any()]
    inter = [B * (a[col] == lv).to_numpy(float)[:, None] for lv in present]
    Xc, _ = run.design_matrix(a, knots, with_steps=False)
    gd = np.column_stack([(a[col] == lv).to_numpy(float) for lv in present[1:]]) if len(present) > 1 else None
    rest = _dedupe(np.column_stack([Xc] + ([gd] if gd is not None else [])))
    X = np.column_stack(inter + [rest])
    fr = cox.fit_survey(a["time"].to_numpy(float), a["event"].to_numpy(float), X, a["w"].to_numpy(float),
                        a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy())
    b8, b4 = cox.rcs_basis(np.array([8.0]), kk)[0], cox.rcs_basis(np.array([4.0]), kk)[0]
    weight = np.array([a["w"].to_numpy(float)[(a[col] == lv).to_numpy()].sum() for lv in present])
    known, dead = a[col].isin(present).to_numpy(), a["event"].to_numpy() > 0
    out = []
    for i, lv in enumerate(levels):
        m = (a[col] == lv).to_numpy()
        others = known & ~m
        n, d = int(m.sum()), int(a["event"].to_numpy()[m].sum())
        row = dict(group=lv, n=n if n >= SUPPRESS else None, deaths=d if d >= SUPPRESS else None,
                   hr=None, lo=None, hi=None)
        if lv in present and n >= MIN_N:
            j = present.index(lv)
            r = cox.hr_between(fr, [2 * j, 2 * j + 1], b8, b4)
            row.update(hr=round(r["hr"], 3), lo=round(r["lo"], 3), hi=round(r["hi"], 3))
            row["label_before_correction"] = equivalence_label(n, r["lo"], r["hi"], overall["hr"], MARGIN_RATIO, ratio=True, min_n=MIN_N)
            t = against_others(fr, j, weight, b8 - b4) if others.sum() >= MIN_N and (m & dead).any() and (others & dead).any() else None
            row["ratio_to_others"] = t and {k: round(z, 3) for k, z in t.items()}
            row["label"] = difference_label(n, int(others.sum()), t["lo"], t["hi"], MARGIN_RATIO) if t else "insufficient evidence"
        else:
            row["label"] = row["label_before_correction"] = "insufficient evidence"
        if d < SUPPRESS and row["label"] != "insufficient evidence":
            row["note"] = "fewer than 11 deaths: estimate unstable"
        out.append(row)
    return out


def exclusion_shares(elig, shared):
    sys.path.insert(0, shared)
    from ckm_public_data.survey import proportion  # noqa: E402
    vd = elig["valid_days"].fillna(0)
    w, h, u = elig["WTMEC2YR"].to_numpy(float), elig["SDMVSTRA"].to_numpy(), elig["SDMVPSU"].to_numpy()
    rows = []
    for gname, (col, levels) in GROUPINGS.items():
        if col == "wear_lvl":
            continue
        for lv in ["All"] + levels if gname == "Age" else levels:
            dom = np.ones(len(elig), bool) if lv == "All" else (elig[col] == lv).to_numpy()
            r = {}
            for rule, need in (("standard", 4), ("wear-aware", 1)):
                p = proportion((vd < need).to_numpy(), w, h, u, dom)
                r[rule] = dict(pct=round(100 * p["p"], 1), lo=round(100 * p["ci_low"], 1),
                               hi=round(100 * p["ci_high"], 1), reliable=bool(p["reliable"]))
            n = int(dom.sum())
            rows.append(dict(grouping=gname if lv != "All" else "All", group=lv, n=n if n >= SUPPRESS else None, **r))
    return rows


def main(d, shared):
    t0 = time.time()
    base, _ = run.build(d)
    base = add_groups(base)
    elig = base[base["mort_ok"] & (base["WTMEC2YR"] > 0)].copy()
    base["p_incl"] = np.nan
    base.loc[elig.index, "p_incl"] = inclusion_weights(elig)
    panel_a = exclusion_shares(elig, shared)
    res = {}
    for rule in ("standard", "wear-aware"):
        a = cohort(base, rule)
        knots = cox.weighted_quantile(a["steps"], a["w"], [0.05, 0.50, 0.95])
        ov, ddf = overall_hr(a, knots)
        ovr = dict(n=int(len(a)), deaths=int(a["event"].sum()), hr=round(ov["hr"], 3), lo=round(ov["lo"], 3),
                   hi=round(ov["hi"], 3), ddf=ddf)
        groups = {}
        for gname, (col, levels) in GROUPINGS.items():
            if col == "wear_lvl" and rule == "standard":
                continue
            groups[gname] = group_hrs(a, knots, col, levels, ov)
        res[rule] = dict(overall=ovr, groups=groups)
    out = dict(module="steps_mortality", check="5 fairness and consistency", data="NHANES 2005-2006 (public)",
               rules={"standard": ">=4 valid days, survey weights", "wear-aware": ">=1 valid day, survey weights / "
                      "P(>=1 valid day | age group, sex, race and ethnicity, income group, education)"},
               panel_a_excluded=panel_a, panel_b=res, min_n=MIN_N,
               note="Aggregates only; counts below 11 suppressed. Real public data: this check is evidence level 3 "
                    "only in the sense that the data are real and open; the module was built from this survey.",
               seconds=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "check5.json"), "w", encoding="utf-8"), indent=2,
              default=float)
    L = [f"Check 5 (fairness and consistency), module 1, NHANES 2005-2006; {time.strftime('%Y-%m-%d')}", "",
         "Panel a: % of examined adults 40+ (linkage-eligible) excluded; standard (<4 valid days) vs wear-aware "
         "(<1 valid day)"]
    for r in panel_a:
        s, w_ = r["standard"], r["wear-aware"]
        L.append(f"  {r['grouping']:18s} {r['group']:16s} n={r['n']}: standard {s['pct']}% ({s['lo']}-{s['hi']})"
                 f"{'' if s['reliable'] else ' [unreliable]'}; wear-aware {w_['pct']}% ({w_['lo']}-{w_['hi']})"
                 f"{'' if w_['reliable'] else ' [unreliable]'}")
    for rule, r in res.items():
        o = r["overall"]
        L += ["", f"Panel b, {rule}: overall n={o['n']} deaths={o['deaths']} HR 8000 vs 4000 = {o['hr']:.2f} "
                  f"({o['lo']:.2f}-{o['hi']:.2f}), design df {o['ddf']}"]
        for gname, rows in r["groups"].items():
            for g in rows:
                est = f"{g['hr']:.2f} ({g['lo']:.2f}-{g['hi']:.2f})" if g["hr"] is not None else "-"
                t = g.get("ratio_to_others")
                est += f"; against the others x{t['est']:.2f} ({t['lo']:.2f}-{t['hi']:.2f})" if t else ""
                L.append(f"  {gname:18s} {g['group']:16s} n={g['n']} deaths={g['deaths']}: {est}  [{g['label']}]"
                         + (f" {g['note']}" if g.get("note") else ""))
    txt = "\n".join(L)
    open(os.path.join(HERE, "results", "check5.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
