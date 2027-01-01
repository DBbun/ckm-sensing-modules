"""Module 1, daily steps and mortality: rerun of Saint-Maurice et al. (JAMA 2020) on NHANES 2005-2006, with checks 1-4.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5);
Uri Kartoun reviews. Public data only (CDC/NCHS). Output is aggregates only; counts below 11 are suppressed.

Evidence level: this is level 1 (reproducing the source) on the source's own survey, 2005-2006 half only. It is a
partial reproduction (see source_ir.json, known_differences_in_this_rerun). The fairness and consistency check
(check 5, Figure 4) is a separate step.

Run (after fetch.py and wear.py):
  python -I steps_mortality/run.py <data_dir>
Writes steps_mortality/results/rerun_2005_2006.json and .txt.
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cox  # noqa: E402

SUPPRESS = 11
CATS = [(-np.inf, 4000, "<4000"), (4000, 8000, "4000-7999"), (8000, 12000, "8000-11999"), (12000, np.inf, ">=12000")]


def read_xpt(d, name, cols=None):
    df = pd.read_sas(os.path.join(d, name + ".xpt"), format="xport")
    num = df.select_dtypes("number").columns
    df[num] = df[num].mask(df[num].abs() < 1e-30, 0.0)  # SAS xport zeros can be read as about 5.4e-79
    missing = [c for c in (cols or []) if c not in df.columns]
    if missing:
        raise SystemExit(f"{name}: expected columns not found: {missing}")
    return df[["SEQN"] + [c for c in cols if c != "SEQN"]] if cols else df


def read_mortality(d):
    """Public-use linked mortality file, fixed width (layout from the NCHS read-in programs)."""
    path = os.path.join(d, "NHANES_2005_2006_MORT_2019_PUBLIC.dat")
    spec = [("SEQN", 0, 6), ("ELIGSTAT", 14, 15), ("MORTSTAT", 15, 16), ("UCOD_LEADING", 16, 19),
            ("PERMTH_INT", 42, 45), ("PERMTH_EXM", 45, 48)]
    m = pd.read_fwf(path, colspecs=[(a, b) for _, a, b in spec], names=[n for n, _, _ in spec],
                    na_values=["."], dtype=str)
    for c in m.columns:
        m[c] = pd.to_numeric(m[c].str.strip(), errors="coerce")
    bad = set(m["ELIGSTAT"].dropna().unique()) - {1, 2, 3}
    if bad or not set(m["MORTSTAT"].dropna().unique()) <= {0, 1}:
        raise SystemExit(f"mortality layout check failed: ELIGSTAT extra {bad}")
    return m


def code_covariates(d, c="D", read=None):
    """c is the letter of the NHANES cycle in the file names; read can fetch files from more than one folder."""
    read_xpt_, cyc = read or read_xpt, c
    demo = read_xpt_(d, f"DEMO_{cyc}", ["RIDSTATR", "RIAGENDR", "RIDAGEYR", "RIDRETH1", "DMDEDUC2", "INDFMPIR",
                                  "RIDEXMON", "WTMEC2YR", "SDMVPSU", "SDMVSTRA"])
    bmx = read_xpt_(d, f"BMX_{cyc}", ["BMXBMI"])
    smq = read_xpt_(d, f"SMQ_{cyc}", ["SMQ020", "SMQ040"])
    alq = read_xpt_(d, f"ALQ_{cyc}", ["ALQ101", "ALQ110", "ALQ120Q"])
    diq = read_xpt_(d, f"DIQ_{cyc}", ["DIQ010"])
    mcq = read_xpt_(d, f"MCQ_{cyc}", ["MCQ160B", "MCQ160C", "MCQ160F", "MCQ160G", "MCQ160K", "MCQ170K", "MCQ220"])
    hsq = read_xpt_(d, f"HSQ_{cyc}", ["HSD010"])
    pfq = read_xpt_(d, f"PFQ_{cyc}", ["PFQ061B", "PFQ061C"])
    df = demo
    for t in (bmx, smq, alq, diq, mcq, hsq, pfq):
        df = df.merge(t, on="SEQN", how="left")

    c = pd.DataFrame({"SEQN": df["SEQN"]})
    c["age"] = df["RIDAGEYR"]
    c["female"] = (df["RIAGENDR"] == 2).astype(float)
    c["race"] = df["RIDRETH1"].map({3: "NH white", 4: "NH black", 1: "Mexican American", 2: "Other", 5: "Other"})
    c["educ"] = df["DMDEDUC2"].map({1: "<HS", 2: "<HS", 3: "HS", 4: ">HS", 5: ">HS"}).fillna("unknown")
    c["pir"] = df["INDFMPIR"]
    # alcohol: never (<12 drinks in lifetime), former (no drinks in past year), current, unknown
    never = (df["ALQ110"] == 2) | ((df["ALQ101"] == 2) & (df["ALQ110"] == 2))
    current = df["ALQ120Q"].between(1, 365)
    former = (~current) & ((df["ALQ101"] == 1) | (df["ALQ110"] == 1)) & (df["ALQ120Q"] == 0)
    c["alcohol"] = np.select([current, former, never], ["current", "former", "never"], "unknown")
    c["smoke"] = np.select([df["SMQ020"] == 2, df["SMQ040"] == 3, df["SMQ040"].isin([1, 2])],
                           ["never", "former", "current"], "unknown")
    bmi = df["BMXBMI"]
    c["bmi_cat"] = np.select([bmi < 25, bmi < 30, bmi >= 30], ["normal", "overweight", "obese"], "unknown")
    c["health"] = df["HSD010"].map({1: "excellent", 2: "very good", 3: "good", 4: "fair/poor", 5: "fair/poor"}
                                   ).fillna("unknown")
    walk = df[["PFQ061B", "PFQ061C"]]
    lim = walk.isin([2, 3, 4]).any(axis=1)
    asked_ok = walk.isin([1, 5]).any(axis=1) & ~lim
    c["mobility"] = np.select([lim, asked_ok, walk.isna().all(axis=1)], ["yes", "no", "no limitations"], "unknown")
    c["diabetes"] = df["DIQ010"].map({1: "yes", 2: "no", 3: "borderline"}).fillna("unknown")

    def yn(col):
        return df[col].map({1: "yes", 2: "no"}).fillna("unknown")

    c["stroke"], c["chd"], c["chf"] = yn("MCQ160F"), yn("MCQ160C"), yn("MCQ160B")
    c["emphysema"], c["cancer"] = yn("MCQ160G"), yn("MCQ220")
    c["bronchitis"] = np.select([(df["MCQ160K"] == 1) & (df["MCQ170K"] == 1), df["MCQ160K"] == 1,
                                 df["MCQ160K"] == 2], ["current", "former", "never"], "unknown")
    for k in ["RIDSTATR", "RIDEXMON", "WTMEC2YR", "SDMVPSU", "SDMVSTRA"]:
        c[k] = df[k]
    return c


CAT_COVS = {"race": "NH white", "educ": ">HS", "alcohol": "current", "smoke": "never", "bmi_cat": "normal",
            "health": "good", "mobility": "no limitations", "diabetes": "no", "stroke": "no", "chd": "no",
            "chf": "no", "emphysema": "no", "cancer": "no", "bronchitis": "never"}


MIN_LEVEL = 20  # an "unknown" level with fewer people than this is merged into the reference level (stated in output)
EXTRA_CONT = []  # extra continuous covariates (set by diet_sensitivity.py); empty in the main analysis


def design_matrix(df, knots, with_steps=True):
    """Steps enter in thousands per day (knots in thousands) so the model is numerically stable."""
    parts, names = [], []
    if with_steps:
        parts.append(cox.rcs_basis(df["steps"].to_numpy() / 1000.0, np.asarray(knots) / 1000.0))
        names += ["steps_lin", "steps_nl"]
    parts.append(df[["age", "female"] + EXTRA_CONT].to_numpy(float))
    names += ["age", "female"] + EXTRA_CONT
    for col, ref in CAT_COVS.items():
        levels = [v for v in sorted(df[col].unique()) if v != ref]
        for v in levels:
            if (df[col] == v).sum() == 0 or (v == "unknown" and (df[col] == v).sum() < MIN_LEVEL):
                continue
            parts.append((df[col] == v).to_numpy(float)[:, None])
            names.append(f"{col}={v}")
    X = np.column_stack(parts)
    keep = X.std(axis=0) > 0
    return X[:, keep], [n for n, k in zip(names, keep) if k]


def wmean(x, w):
    return float(np.sum(x * w) / np.sum(w))


def build(d, read=None, days=None, mort=None):
    """The public files in folder d; or, for synthetic people, the same tables handed over in memory (read, days, mort)."""
    days = pd.read_pickle(os.path.join(d, "pax_days_D.pkl")) if days is None else days
    full = days[days["minutes"] == 1440]
    valid = full[full["wear_min"] >= 600]
    per = valid.groupby("SEQN").agg(valid_days=("steps", "size"), steps=("steps", "median"),
                                    most_steps_in_a_day=("steps", "max"),
                                    wear_hours=("wear_min", lambda s: s.mean() / 60)).reset_index()
    cov = code_covariates(d, read=read)
    mort = read_mortality(d) if mort is None else mort
    base = cov[(cov["age"] >= 40) & (cov["RIDSTATR"] == 2)].copy()
    base["has_pax"] = base["SEQN"].isin(days["SEQN"].unique())
    base = base.merge(per, on="SEQN", how="left").merge(mort, on="SEQN", how="left")
    base["valid_ge1"] = base["valid_days"].fillna(0) >= 1
    base["mort_ok"] = base["ELIGSTAT"] == 1
    # approximate 2015-12-31 censoring: for people alive at 2019-12-31, PERMTH_INT is months from interview to
    # 2019-12-31, so months to 2015-12-31 is PERMTH_INT - 48. Deaths: use the median of the living in the same
    # six-month exam period (RIDEXMON). Error is a few months at most.
    alive = base["mort_ok"] & (base["MORTSTAT"] == 0)
    med = base[alive].groupby("RIDEXMON")["PERMTH_INT"].median()
    cut = np.where(alive, base["PERMTH_INT"] - 48, base["RIDEXMON"].map(med) - 48)
    base["cut2015"] = cut
    return base, len(cov[(cov["age"] >= 40) & (cov["RIDSTATR"] == 2)])


def analyze(base, follow="2015"):
    a = base[base["valid_ge1"] & base["mort_ok"] & base["PERMTH_INT"].notna() & (base["WTMEC2YR"] > 0)].copy()
    if follow == "2015":
        a["time"] = np.minimum(a["PERMTH_INT"], a["cut2015"])
        a["event"] = ((a["MORTSTAT"] == 1) & (a["PERMTH_INT"] <= a["cut2015"])).astype(float)
    else:
        a["time"] = a["PERMTH_INT"]
        a["event"] = (a["MORTSTAT"] == 1).astype(float)
    a = a[a["time"] > 0]
    w = a["WTMEC2YR"].to_numpy(float)
    w = w / w.mean()  # scaling weights by a constant changes neither the estimates nor the design variance
    knots = cox.weighted_quantile(a["steps"], w, [0.05, 0.50, 0.95])
    X, names = design_matrix(a, knots)
    t, e = a["time"].to_numpy(float), a["event"].to_numpy(float)
    h, u = a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy()
    fr = cox.fit_survey(t, e, X, w, h, u)
    kk = np.asarray(knots) / 1000.0
    b4 = cox.rcs_basis(np.array([4.0]), kk)[0]
    hrs = {}
    for v in (2000, 6000, 8000, 10000, 12000, 16000):
        hrs[str(v)] = cox.hr_between(fr, [0, 1], cox.rcs_basis(np.array([v / 1000.0]), kk)[0], b4)
    # C statistics: covariates only vs covariates + steps
    X0, _ = design_matrix(a, knots, with_steps=False)
    f0 = cox.fit_survey(t, e, X0, w, h, u)
    c0 = cox.harrell_c(t, e, X0 @ f0["beta"], w)
    c1 = cox.harrell_c(t, e, X @ fr["beta"], w)
    # categories, weighted rates per 1000 person-years
    cats = []
    py = t / 12.0
    for lo, hi, lab in CATS:
        m = (a["steps"] >= lo) & (a["steps"] < hi)
        mm = m.to_numpy()
        n, dth = int(mm.sum()), int(e[mm].sum())
        rate = 1000 * float(np.sum(w[mm] * e[mm]) / np.sum(w[mm] * py[mm])) if n else np.nan
        cats.append(dict(label=lab, n=n if n >= SUPPRESS else None, deaths=dth if dth >= SUPPRESS else None,
                         rate_per_1000py=round(rate, 1) if n >= SUPPRESS and dth >= SUPPRESS else None))
    return dict(
        follow=follow, n=int(len(a)), deaths=int(e.sum()), ddf=fr["ddf"],
        mean_age=round(wmean(a["age"], w), 1), pct_women=round(100 * wmean(a["female"], w), 1),
        mean_valid_days=round(wmean(a["valid_days"], w), 2), mean_wear_hours=round(wmean(a["wear_hours"], w), 2),
        pct_ge3_valid_days=round(100 * wmean((a["valid_days"] >= 3).astype(float), w), 1),
        mean_steps=round(wmean(a["steps"], w), 0), mean_followup_years=round(wmean(py, w), 2),
        knots=[float(round(k, 0)) for k in knots], covariates=names[2:],
        hr_vs_4000={k: {kk: round(vv, 3) for kk, vv in v.items() if kk in ("hr", "lo", "hi")} for k, v in hrs.items()},
        c_covariates=round(c0, 3), c_with_steps=round(c1, 3), categories=cats,
        extra_hr={n: _hr_per_unit(fr, names.index(n)) for n in EXTRA_CONT},
    )


def _hr_per_unit(fr, i):
    """Hazard ratio per one unit of covariate i, design-based 95% CI (t with the design df)."""
    from scipy import stats
    b, se = fr["beta"][i], float(np.sqrt(fr["cov"][i, i]))
    q = stats.t.ppf(0.975, fr["ddf"])
    return dict(hr=round(float(np.exp(b)), 3), lo=round(float(np.exp(b - q * se)), 3), hi=round(float(np.exp(b + q * se)), 3))


def ranges_ok(base, months=200):
    """Check 2. Since 2027-01-01 every valid day is looked at, not only the person's median, which hides one wrong day."""
    a = base[base["valid_ge1"]]
    return bool(a["steps"].between(0, 60000).all() and a["most_steps_in_a_day"].between(0, 60000).all()
                and a["wear_hours"].between(10, 24).all() and a["age"].between(40, 85).all() and (a["WTMEC2YR"] > 0).all()
                and base["PERMTH_INT"].dropna().between(0, months).all())


def checks(res, base, src):
    """Checks 1-4 of the module (check 1 = it ran; 2 = types and ranges; 3 = statistics vs source; 4 = claims)."""
    out = []
    out.append(("1 runs", "pass", "pipeline completed on public NHANES 2005-2006 data"))
    out.append(("2 types and ranges", "pass" if ranges_ok(base) else "FAIL",
                "steps 0-60000 on every valid day, wear 10-24 h on valid days, age 40-85, weights > 0, follow-up 0-200 months"))
    s = src["results"]

    def rel(ours, theirs, tol):
        ok = abs(ours - theirs) <= tol * abs(theirs)
        return "consistent" if ok else "differs"

    for key, tol in (("mean_age", 0.05), ("pct_women", 0.05), ("mean_valid_days", 0.10),
                     ("mean_wear_hours", 0.10), ("mean_steps", 0.10), ("mean_followup_years", 0.15)):
        out.append((f"3 {key}", rel(res[key], s[key]["value"], tol),
                    f"ours {res[key]} vs source {s[key]['value']} (tolerance {int(tol * 100)}%)"))
    for v in ("8000", "12000"):
        o, t = res["hr_vs_4000"][v], s[f"hr_{v}_vs_4000"]
        overlap = o["lo"] <= t["hi"] and t["lo"] <= o["hi"]
        inside = t["lo"] <= o["hr"] <= t["hi"]
        out.append((f"3 HR {v} vs 4000", "consistent" if overlap else "differs",
                    f"ours {o['hr']:.2f} ({o['lo']:.2f}-{o['hi']:.2f}) vs source {t['hr']} ({t['lo']}-{t['hi']}); "
                    "consistent = confidence intervals overlap; our point estimate is "
                    + ("inside" if inside else "outside") + " the source's interval"))
    h8, h12 = res["hr_vs_4000"]["8000"], res["hr_vs_4000"]["12000"]
    out.append(("4 claim: more steps, lower mortality", "pass" if h8["hi"] < 1 and h12["hi"] < 1 else "FAIL",
                "upper 95% limits below 1 for 8000 and 12000 vs 4000"))
    out.append(("4 claim: graded", "pass" if h12["hr"] < h8["hr"] else "FAIL", "HR(12000) < HR(8000)"))
    rates = [c["rate_per_1000py"] for c in res["categories"]]
    mono = all(r is not None for r in rates) and all(x > y for x, y in zip(rates, rates[1:]))
    out.append(("4 claim: rates fall across categories", "pass" if mono else "FAIL", f"weighted rates {rates}"))
    out.append(("4 claim: steps improve C", "pass" if res["c_with_steps"] > res["c_covariates"] else "FAIL",
                f"C {res['c_covariates']} -> {res['c_with_steps']} (source 0.787 -> 0.824)"))
    return out


def main(d):
    t0 = time.time()
    src = json.load(open(os.path.join(HERE, "source_ir.json"), encoding="utf-8"))
    base, n_exam40 = build(d)
    flow = dict(
        examined_age40=n_exam40,
        with_monitor_record=int(base["has_pax"].sum()),
        with_ge1_valid_day=int(base["valid_ge1"].sum()),
        mortality_eligible_and_valid=int((base["valid_ge1"] & base["mort_ok"]).sum()),
    )
    r15 = analyze(base, "2015")
    r19 = analyze(base, "2019")
    chk = checks(r15, base, src)
    out = dict(module="steps_mortality", version=src["version"], data="NHANES 2005-2006 (public), linked mortality "
               "public-use file through 2019-12-31", flow=flow, main_2015=r15, sensitivity_2019=r19,
               checks=[dict(check=a, result=b, detail=c) for a, b, c in chk],
               known_differences=src["known_differences_in_this_rerun"],
               note="Aggregates only; counts below 11 suppressed. Level 1 evidence (reproducing the source, partial).",
               seconds=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    jp = os.path.join(HERE, "results", "rerun_2005_2006.json")
    json.dump(out, open(jp, "w", encoding="utf-8"), indent=2, default=float)
    lines = [f"Module 1 (steps and mortality) rerun on NHANES 2005-2006; {time.strftime('%Y-%m-%d')}",
             f"Flow: {flow}"]
    for lab, r in (("Main (censored about 2015-12-31, as the source)", r15), ("Sensitivity (follow-up to 2019-12-31)", r19)):
        lines += ["", lab,
                  f"  n={r['n']} deaths={r['deaths']} mean age {r['mean_age']} women {r['pct_women']}% "
                  f"valid days {r['mean_valid_days']} wear h {r['mean_wear_hours']} steps {r['mean_steps']} "
                  f"follow-up {r['mean_followup_years']} y; design df {r['ddf']}; knots {r['knots']}",
                  "  HR vs 4000 steps/d: " + "; ".join(f"{k}: {v['hr']:.2f} ({v['lo']:.2f}-{v['hi']:.2f})"
                                                       for k, v in r["hr_vs_4000"].items()),
                  f"  C statistic: covariates {r['c_covariates']} -> with steps {r['c_with_steps']}",
                  "  Categories: " + "; ".join(f"{c['label']}: n={c['n']} deaths={c['deaths']} rate={c['rate_per_1000py']}"
                                               for c in r["categories"])]
    lines += ["", "Checks (main analysis):"] + [f"  [{b}] {a}: {c}" for a, b, c in chk]
    lines += ["", "Known differences from the source:"] + [f"  - {x}" for x in src["known_differences_in_this_rerun"]]
    txt = "\n".join(lines)
    open(os.path.join(HERE, "results", "rerun_2005_2006.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1])
