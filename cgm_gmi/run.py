"""Module 5 rerun: CGM time in range and GMI (Bergenstal 2018; Battelino 2019) on open CGM data.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Data: BIG IDEAs v1.1.3 and CGMacros v1.0.0 (PhysioNet, open access). Aggregates only leave this script;
group counts below 11 are suppressed.

Run:  python -I cgm_gmi/run.py <big_ideas_dir> <cgmacros_dir>
"""
import glob
import json
import os
import sys
import time

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cgm  # noqa: E402

SUPPRESS = 11
MIN_N_LABEL = 30          # labeling rule: fewer than 30 people -> "insufficient evidence"
MARGIN_POINTS = 0.5       # check 5 margin for the difference in GMI - A1C bias between a group and everybody else: the source's own discordance threshold
                          # (Bergenstal et al., 2018: share of people whose GMI and A1C differ by 0.5 points or more)
READINGS = (39, 501)       # mg/dL: what the two sensors can report (40 to 400, and up to 500)
A1C_RANGE = (2, 20)        # %: public NHANES files of 2005-2023 hold real values from 2.0 to 17.8; a value in mmol/mol is above 20 (until version 0.1: 4 to 15)
MIN_DAYS = 7              # main analysis; the source asks for at least 10 (reported as a sensitivity)


# ---------------------------------------------------------------- data
def load_big_ideas(d):
    demo = pd.read_csv(os.path.join(d, "Demographics.csv"), encoding="utf-8-sig")
    demo["pid"] = demo["ID"].map(lambda i: f"BIG-{int(i):03d}")
    people = []
    for f in sorted(glob.glob(os.path.join(d, "Dexcom_*.csv"))):
        pid = "BIG-" + os.path.basename(f)[7:10]
        x = pd.read_csv(f, low_memory=False)
        x = x[x["Event Type"] == "EGV"]
        r = pd.DataFrame({"time": pd.to_datetime(x["Timestamp (YYYY-MM-DDThh:mm:ss)"]),
                          "glucose": pd.to_numeric(x["Glucose Value (mg/dL)"], errors="coerce")})
        people.append((pid, "Dexcom G6", r, None))
    info = demo.set_index("pid")
    rows = []
    for pid, sensor, r, interval in people:
        m = cgm.metrics(r, interval)
        rows.append(dict(pid=pid, dataset="BIG IDEAs", sensor=sensor, a1c=float(info.loc[pid, "HbA1c"]),
                         sex="female" if info.loc[pid, "Gender"].strip().upper().startswith("F") else "male",
                         age=np.nan, race="not reported", interpolated=False, **m))
    return rows


RACE_MAP = {"Hispanic/Latino": "Hispanic or Latino", "White": "White",
            "African American": "Black", "Black, African American": "Black"}


def load_cgmacros(d):
    bio = pd.read_csv(os.path.join(d, "bio.csv"))
    bio.columns = [c.strip() for c in bio.columns]
    bio["pid"] = bio["subject"].map(lambda i: f"CGM-{int(i):03d}")
    info = bio.set_index("pid")
    rows = []
    for f in sorted(glob.glob(os.path.join(d, "CGMacros-0*.csv"))):
        pid = "CGM-" + os.path.basename(f)[9:12]
        x = pd.read_csv(f, usecols=["Timestamp", "Libre GL", "Dexcom GL"])
        t = pd.to_datetime(x["Timestamp"])
        for col, sensor in (("Dexcom GL", "Dexcom G6"), ("Libre GL", "Abbott Libre Pro")):
            r = pd.DataFrame({"time": t, "glucose": x[col]})
            m = cgm.metrics(r, interval=1.0)     # values are given every minute (interpolated by the dataset)
            m["active_pct"] = np.nan            # data loss cannot be measured after interpolation
            rows.append(dict(pid=pid, dataset="CGMacros", sensor=sensor, a1c=float(info.loc[pid, "A1c PDL (Lab)"]),
                             sex="female" if str(info.loc[pid, "Gender"]).strip().upper().startswith("F") else "male",
                             age=float(info.loc[pid, "Age"]),
                             race=RACE_MAP.get(str(info.loc[pid, "Self-identify"]).strip(), "other"),
                             interpolated=True, **m))
    return rows


def a1c_group(v):
    return "<5.7%" if v < 5.7 else ("5.7-6.4%" if v < 6.5 else ">=6.5%")


def age_group(v):
    if np.isnan(v):
        return "not reported"
    return "<45" if v < 45 else ("45-59" if v < 60 else "60+")


# ---------------------------------------------------------------- statistics
def mean_ci(x):
    x = np.asarray(x, float)
    n = x.size
    if n < 2:
        return dict(n=n, mean=np.nan, lo=np.nan, hi=np.nan)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    q = stats.t.ppf(0.975, n - 1)
    return dict(n=n, mean=float(m), lo=float(m - q * se), hi=float(m + q * se))


def slope_ci(xv, yv):
    r = stats.linregress(xv, yv)
    q = stats.t.ppf(0.975, len(xv) - 2)
    return dict(intercept=float(r.intercept), slope=float(r.slope),
                lo=float(r.slope - q * r.stderr), hi=float(r.slope + q * r.stderr), r=float(r.rvalue))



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
    """Check 5 label since 2026-12-29: the CI of the difference between the group and everybody else,
    against the margin around zero; at least 30 people on both sides. The earlier label (the group's own CI against the margin around the
    overall value, as if that value were exact) is kept in the results as label_before_correction."""
    return equivalence_label(min(n, others), lo, hi, 0.0, margin, min_n=MIN_N_LABEL)


def against_others(a, b):
    """Mean of a minus mean of b with its 95% CI (Welch, two separate sets of people), unrounded."""
    if min(len(a), len(b)) < MIN_N_LABEL:
        return None, None, None
    u, v = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
    q = stats.t.ppf(0.975, (u + v) ** 2 / (u ** 2 / (len(a) - 1) + v ** 2 / (len(b) - 1))) * (u + v) ** 0.5
    d = float(a.mean() - b.mean())
    return d, d - q, d + q


def rounded_difference(t):
    return None if t[0] is None else dict(zip(("est", "lo", "hi"), (round(v, 2) for v in t)))


def reference_label(n, lo, hi, margin, min_n=30):
    """Second label: is the average error itself close to zero? Added 2026-12-23, after the first results were
    known, so not a rule set in advance (reference_label_protocol.md). Same margin as check 5, around zero."""
    return {"consistent": "close to the reference", "gap stated": "off the reference"}.get(
        equivalence_label(n, lo, hi, 0.0, margin, min_n=min_n), "insufficient evidence")


def show_n(n):
    return n if n >= SUPPRESS else "<11"


def describe(df):
    q = lambda s: [round(float(v), 1) for v in np.nanpercentile(s, [25, 50, 75])] if len(s) else None
    return dict(n=show_n(len(df)), pct_women=round(100 * (df["sex"] == "female").mean(), 1),
                a1c_mean=round(df["a1c"].mean(), 2), a1c_range=[float(df["a1c"].min()), float(df["a1c"].max())],
                days_worn_q=q(df["days_worn"]), mean_glucose_q=q(df["mean_glucose"]), gmi_q=q(df["gmi"]),
                tir_q=q(df["tir_pct"]), tbr70_q=q(df["tbr70_pct"]), tar180_q=q(df["tar180_pct"]), cv_q=q(df["cv_pct"]),
                pct_ge10_days=round(100 * (df["days_worn"] >= 10).mean(), 1),
                pct_ge14_days=round(100 * (df["days_worn"] >= 14).mean(), 1))


def agreement_table(df, rounded=False):
    if len(df) < SUPPRESS:
        return {"suppressed": f"fewer than 11 people (n={show_n(len(df))})"}
    tab = cgm.agreement(df["gmi"], df["a1c"], rounded)
    out = {}
    for k, (cnt, n, pct) in tab.items():
        lo, hi = cgm.wilson(cnt, n)
        out[k] = dict(count=show_n(cnt) if cnt else 0, n=n, pct=round(pct, 1), lo=round(lo, 1), hi=round(hi, 1))
    return out


def group_rows(df, overall_bias):
    """Check 5: GMI minus A1c by group, labeled by the labeling rule against everybody else in the grouping."""
    specs = [("Dataset", "dataset"), ("Sex", "sex"), ("HbA1c group", "a1c_grp"),
             ("Race and ethnicity (CGMacros only)", "race"), ("Age (CGMacros only)", "age_grp")]
    rows = []
    for title, col in specs:
        for lev, g in df.groupby(col):
            if lev == "not reported":
                continue
            n = len(g)
            row = dict(grouping=title, group=str(lev), n=show_n(n))
            if n < SUPPRESS:
                row.update(label="insufficient evidence", label_before_correction="insufficient evidence", reference_label="insufficient evidence", note="fewer than 11 people; estimates suppressed")
            else:
                b = mean_ci(g["gmi"] - g["a1c"])
                d05, was = (int((cgm.differences(g["gmi"], g["a1c"], q) >= 0.5 - 1e-9).sum()) for q in (False, True))
                lo, hi = cgm.wilson(d05, n)
                row.update(bias=round(b["mean"], 2), bias_lo=round(b["lo"], 2), bias_hi=round(b["hi"], 2),
                           pct_diff_ge05=round(100 * d05 / n, 1), pct_diff_ge05_before_correction=round(100 * was / n, 1), pct_lo=round(lo, 1), pct_hi=round(hi, 1))
                rest = df[(df[col] != lev) & (df[col] != "not reported")]
                t = against_others(g["gmi"] - g["a1c"], rest["gmi"] - rest["a1c"])
                row["difference_from_others"] = rounded_difference(t)
                row["label"] = difference_label(n, len(rest), t[1], t[2], MARGIN_POINTS)
                row["label_before_correction"] = equivalence_label(n, b["lo"], b["hi"], overall_bias, MARGIN_POINTS, min_n=MIN_N_LABEL)
                row["reference_label"] = reference_label(n, b["lo"], b["hi"], MARGIN_POINTS, min_n=MIN_N_LABEL)
            rows.append(row)
    return rows


def ranges_ok(t):
    """Check 2 on one row per person and sensor. Since version 0.2 every reading is looked at, not only the person's average, which hides one impossible reading."""
    return bool(t["lowest"].ge(READINGS[0]).all() and t["highest"].le(READINGS[1]).all() and t["a1c"].between(*A1C_RANGE).all()
                and (t["days_worn"] > 0).all() and t[["tir_pct", "tbr70_pct", "tar180_pct"]].sum(axis=1).between(99.9, 100.1).all())


def by_glucose(df):
    """Is GMI minus HbA1c different at low and at high glucose? Sorted by glucose, not by HbA1c: sorting by HbA1c makes a pattern by itself
    (complete_module_protocol.md, section 5; added in version 0.2)."""
    d, g = df["gmi"] - df["a1c"], df["mean_glucose"]
    s = slope_ci(g, d)
    third = pd.qcut(g.rank(method="first"), 3, labels=["lower", "middle", "upper"])
    k = int((np.abs(d - d.mean()) >= 0.5 - 1e-9).sum())
    lo, hi = cgm.wilson(k, len(d))
    return dict(slope_per_mg_dl={q: round(s[q], 5) for q in ("slope", "lo", "hi")}, sd_around_the_average=round(float(d.std(ddof=1)), 3),
                thirds_of_mean_glucose={t: dict(n=show_n(int(m.sum())), glucose_mean=round(float(g[m].mean()), 1), **{q: round(mean_ci(d[m])[q], 2) for q in ("mean", "lo", "hi")}) for t in ("lower", "middle", "upper") for m in [third == t]},
                share_ge_05_after_taking_the_average_away=dict(pct=round(100 * k / len(d), 1), lo=round(lo, 1), hi=round(hi, 1)))


# ---------------------------------------------------------------- main
def main(big_dir, cgm_dir):
    t0 = time.time()
    src = json.load(open(os.path.join(HERE, "source_ir.json"), encoding="utf-8"))
    allp = pd.DataFrame(load_big_ideas(big_dir) + load_cgmacros(cgm_dir))
    allp["a1c_grp"] = allp["a1c"].map(a1c_group)
    allp["age_grp"] = allp["age"].map(age_group)

    dex = allp[allp["sensor"] == "Dexcom G6"]
    main_set = dex[dex["days_worn"] >= MIN_DAYS].copy()
    flow = dict(people=int(dex["pid"].nunique()), with_ge7_days=int(len(main_set)),
                with_ge10_days=int((dex["days_worn"] >= 10).sum()), with_ge14_days=int((dex["days_worn"] >= 14).sum()))

    desc = {k: describe(g) for k, g in main_set.groupby("dataset")}
    desc["pooled"] = describe(main_set)
    agr = agreement_table(main_set)
    agr10 = agreement_table(main_set[main_set["days_worn"] >= 10])
    bias = mean_ci(main_set["gmi"] - main_set["a1c"])
    reg = slope_ci(main_set["mean_glucose"], main_set["a1c"])
    corr = stats.pearsonr(main_set["mean_glucose"], main_set["a1c"])

    # sensors in the same people (CGMacros)
    cg = allp[(allp["dataset"] == "CGMacros") & (allp["days_worn"] >= MIN_DAYS)]
    wide = cg.pivot(index="pid", columns="sensor", values="gmi").dropna()
    sens = mean_ci(wide["Abbott Libre Pro"] - wide["Dexcom G6"])
    libre = cg[cg["sensor"] == "Abbott Libre Pro"]
    sens_bias = {"Dexcom G6": mean_ci(cg[cg.sensor == "Dexcom G6"]["gmi"] - cg[cg.sensor == "Dexcom G6"]["a1c"]),
                 "Abbott Libre Pro": mean_ci(libre["gmi"] - libre["a1c"])}
    agr_libre = agreement_table(libre)

    # checks 1-4
    s = src["results"]["abs_diff_gmi_a1c"]["value"]
    chk = [("1 runs", "pass", "pipeline completed on open BIG IDEAs and CGMacros data")]
    tab_ok = all(abs(round(float(cgm.gmi(float(k))), 1) - v) < 1e-9 for k, v in src["results"]["gmi_table1"]["value"].items())
    chk.append(("2 formula reproduces source Table 1", "pass" if tab_ok else "FAIL", "GMI for 100-350 mg/dL matches to 0.1"))
    chk.append(("2 types and ranges", "pass" if ranges_ok(allp) else "FAIL",
                f"every reading {READINGS[0]}-{READINGS[1]} mg/dL, HbA1c {A1C_RANGE[0]}-{A1C_RANGE[1]}%, days worn > 0, TBR + TIR + TAR = 100%"))
    for k in (">=0.3", ">=0.5", ">=1.0"):
        o, (est, lo, hi) = agr[k], s[k]
        ok = o["lo"] <= hi and lo <= o["hi"]
        chk.append((f"3 share with |GMI - A1C| {k}", "consistent" if ok else "differs",
                    f"ours {o['pct']}% ({o['lo']}-{o['hi']}) vs source {est}% ({lo}-{hi}); consistent = intervals overlap"))
    sl_ok = reg["lo"] <= 0.02392 <= reg["hi"]
    chk.append(("3 slope of A1C on mean glucose", "consistent" if sl_ok else "differs",
                f"ours {reg['slope']:.4f} ({reg['lo']:.4f}-{reg['hi']:.4f}) per mg/dL vs source GMI slope 0.02392"))
    per25 = [25 * reg[q] for q in ("slope", "lo", "hi")]
    chk.append(("4 claim: each 25 mg/dL adds about 0.6 points", "pass" if 0 < per25[1] <= 0.6 <= per25[2] else "FAIL",
                f"ours {per25[0]:.2f} ({per25[1]:.2f}-{per25[2]:.2f}) points of HbA1c for each 25 mg/dL"))
    c2 = agr[">=0.5"]
    chk.append(("4 claim: GMI and A1C often differ", "pass" if c2["lo"] >= 10 else "FAIL",
                f"{c2['pct']}% differ by 0.5 or more (lower 95% limit {c2['lo']}%; pass if at least 10%)"))
    chk.append(("4 claim: higher mean glucose, higher A1C", "pass" if corr.statistic > 0 and corr.pvalue < 0.05 else "FAIL",
                f"Pearson r = {corr.statistic:.2f}, p = {corr.pvalue:.3g}"))
    chk.append(("4 claim: formula may differ by sensor", "pass" if sens["lo"] > 0 or sens["hi"] < 0 else "FAIL",
                f"Libre minus Dexcom GMI in the same people: {sens['mean']:.2f} ({sens['lo']:.2f} to {sens['hi']:.2f}) points, n={show_n(sens['n'])}"))

    groups = group_rows(main_set, bias["mean"])
    # sensor as a check 5 grouping (same CGMacros people)
    for sname, b in sens_bias.items():
        n = b["n"]
        e = -1 if sname == "Dexcom G6" else 1                       # the same people wore both: the paired difference to the other sensor
        t = (e * sens["mean"], *sorted((e * sens["lo"], e * sens["hi"])))
        groups.append(dict(grouping="Sensor (CGMacros, same people)", group=sname, n=show_n(n), bias=round(b["mean"], 2),
                           bias_lo=round(b["lo"], 2), bias_hi=round(b["hi"], 2), difference_from_others=rounded_difference(t),
                           label=difference_label(sens["n"], sens["n"], t[1], t[2], MARGIN_POINTS),
                           label_before_correction=equivalence_label(n, b["lo"], b["hi"], bias["mean"], MARGIN_POINTS, min_n=MIN_N_LABEL),
                           reference_label=reference_label(n, b["lo"], b["hi"], MARGIN_POINTS, min_n=MIN_N_LABEL)))

    out = dict(module="cgm_gmi", version=src["version"],
               data="BIG IDEAs v1.1.3 and CGMacros v1.0.0 (PhysioNet, open access)",
               flow=flow, correction_2027_01_01="version 0.1 rounded each difference to 0.1 before counting; the source did not (see cgm.agreement). The earlier shares are kept as agreement_main_before_correction and pct_diff_ge05_before_correction.", main_set="Dexcom G6 readings, people with at least 7 days of data",
               describe=desc, agreement_main=agr, agreement_main_before_correction=agreement_table(main_set, True), agreement_ge10_days=agr10,
               bias_gmi_minus_a1c=bias, by_mean_glucose=by_glucose(main_set), regression_a1c_on_mean_glucose=reg,
               sensor_comparison=dict(libre_minus_dexcom_gmi=sens, bias_by_sensor=sens_bias, agreement_libre=agr_libre),
               checks=[dict(check=a, result=b, detail=c) for a, b, c in chk], check5=groups,
               overall_reference_label=reference_label(bias["n"], bias["lo"], bias["hi"], MARGIN_POINTS, min_n=MIN_N_LABEL),
               reference_label_statistic="second label (added 2026-12-23, after the first results): close to the reference = group 95% CI inside +/- 0.5 points around zero, off the reference = entirely outside, otherwise insufficient evidence",
               known_differences=src["known_differences_in_this_rerun"] + [
                   "CGMacros gives glucose every minute, interpolated from the sensors' 5- and 15-minute readings, so data "
                   "loss cannot be measured there; time-in-range shares are computed on the interpolated series.",
                   "HbA1c was measured once, at enrolment, not at the end of a 2-3 month CGM period as in the source."],
               note="Aggregates only; groups with fewer than 11 people suppressed. Level 1 evidence (rerun on open data "
                    "the module was not tuned on).",
               seconds=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "rerun.json"), "w", encoding="utf-8"), indent=2, default=float)

    L = [f"Module 5 (GMI from CGM) rerun; {time.strftime('%Y-%m-%d')}", f"Flow (Dexcom): {flow}", ""]
    for k, v in desc.items():
        L.append(f"{k}: n={v['n']} women {v['pct_women']}% HbA1c mean {v['a1c_mean']} range {v['a1c_range']}; "
                 f"days {v['days_worn_q']} (>=10 d {v['pct_ge10_days']}%, >=14 d {v['pct_ge14_days']}%); "
                 f"mean glucose {v['mean_glucose_q']}; GMI {v['gmi_q']}; TIR {v['tir_q']}; TBR<70 {v['tbr70_q']}; "
                 f"TAR>180 {v['tar180_q']}; CV {v['cv_q']} (quartiles)")
    L += ["", "Agreement |GMI - HbA1c| (main set) vs source Table 3; corrected 2027-01-01: differences are no longer rounded before counting (the earlier share in brackets):"]
    for k, o in agr.items():
        e = s[k]
        L.append(f"  {k:>9}: ours {o['pct']:5.1f}% ({o['lo']}-{o['hi']}) [{out['agreement_main_before_correction'][k]['pct']}%]   source {e[0]}% ({e[1]}-{e[2]})")
    L.append(f"  People with 10 or more days (source minimum): {agr10.get('suppressed', 'see rerun.json')}")
    for k, g in main_set.groupby("a1c_grp"):
        a = agreement_table(g)
        if "suppressed" not in a:
            L.append(f"  HbA1c {k}: |diff|>=0.5 {a['>=0.5']['pct']}% ({a['>=0.5']['lo']}-{a['>=0.5']['hi']}); "
                     f">=1.0 {a['>=1.0']['pct']}%; n={a['>=0.5']['n']}")
    L.append(f"GMI minus HbA1c: mean {bias['mean']:.2f} ({bias['lo']:.2f} to {bias['hi']:.2f}), n={bias['n']}")
    q = out["by_mean_glucose"]
    L.append("GMI minus HbA1c by thirds of mean glucose: " + "; ".join(f"{t} ({v['glucose_mean']} mg/dL, n={v['n']}) {v['mean']:+.2f} ({v['lo']:+.2f} to {v['hi']:+.2f})" for t, v in q["thirds_of_mean_glucose"].items())
             + f". Slope on glucose {q['slope_per_mg_dl']['slope']:+.4f} ({q['slope_per_mg_dl']['lo']:+.4f} to {q['slope_per_mg_dl']['hi']:+.4f}) per mg/dL")
    v = q["share_ge_05_after_taking_the_average_away"]
    L.append(f"|GMI - HbA1c| >= 0.5 after the average difference is taken away: {v['pct']}% ({v['lo']}-{v['hi']})")
    L.append(f"HbA1c on mean glucose: HbA1c = {reg['intercept']:.2f} + {reg['slope']:.4f} x glucose "
             f"(slope 95% CI {reg['lo']:.4f}-{reg['hi']:.4f}; r = {reg['r']:.2f}); source GMI = 3.31 + 0.02392 x glucose")
    L.append(f"Sensors (CGMacros): Libre minus Dexcom GMI {sens['mean']:.2f} ({sens['lo']:.2f} to {sens['hi']:.2f}); "
             + "; ".join(f"{k} GMI-A1c {v['mean']:.2f} ({v['lo']:.2f} to {v['hi']:.2f})" for k, v in sens_bias.items()))
    L += ["", "Checks:"] + [f"  [{b}] {a}: {c}" for a, b, c in chk]
    L += ["", "Check 5 (GMI minus HbA1c by group; overall %.2f; label, corrected 2026-12-29: 95%% CI of the difference between the group and everybody else, "
          "margin %.1f points; consistent = inside, gap stated = entirely outside, insufficient evidence = crosses a margin limit, or fewer than 30 people on one side):"
          % (bias["mean"], MARGIN_POINTS), "  " + out["reference_label_statistic"], f"  Overall: {out['overall_reference_label']}"]
    for g in groups:
        est = (f"{g['bias']:+.2f} ({g['bias_lo']:+.2f} to {g['bias_hi']:+.2f})" if "bias" in g else g.get("note", ""))
        extra = f"; |diff|>=0.5: {g['pct_diff_ge05']}%" if "pct_diff_ge05" in g else ""
        t = g.get("difference_from_others")
        against = f"; against the others {t['est']:+.2f} ({t['lo']:+.2f} to {t['hi']:+.2f})" if t else ""
        L.append(f"  {g['grouping']} / {g['group']}: n={g['n']} {est}{extra}{against} -> {g['label']}; {g['reference_label']}")
    L += ["", "Known differences:"] + [f"  - {x}" for x in out["known_differences"]]
    txt = "\n".join(L)
    open(os.path.join(HERE, "results", "rerun.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
