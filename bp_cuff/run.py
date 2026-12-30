"""Module 7: automated upper-arm cuff vs mercury sphygmomanometer (Ostchega et al. 2022; NCHS report 2021).

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Data: NHANES 2017-2018 public files (no registration). Aggregates only leave this script; group counts
below 11 are suppressed.

Run:       python -I bp_cuff/run.py <nhanes_2017_dir>
Self-test: python -I bp_cuff/run.py --synthetic      (synthetic data; checks the pipeline, not the source)
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bp  # noqa: E402

SUPPRESS = 11
MIN_N_LABEL = 30          # labeling rule: fewer than 30 people -> "insufficient evidence"
MARGIN_MMHG = 2.0         # check 5 margin for the difference between a group and everybody else; 2 mm Hg of usual systolic pressure is
                          # about 7% in vascular death rates (twofold per 20 mm Hg; Lewington et al., 2002)
FILES = ["DEMO_J", "BPX_J", "BPXO_J", "BPQ_J", "BMX_J", "DIQ_J", "GHB_J", "HUQ_J"]


# ---------------------------------------------------------------- data
def read_xpt(path):
    df = pd.read_sas(path, format="xport")
    num = df.select_dtypes("number").columns
    df[num] = df[num].mask(df[num].abs() < 1e-10, 0.0)      # SAS xport zeros come back as ~5e-79
    return df


def build(d):
    return from_tables({f: read_xpt(os.path.join(d, f + ".xpt")) for f in FILES})


def from_tables(t):
    """The survey files (or synthetic people written in the same layout, companion.py) -> one row per adult."""
    df = t["DEMO_J"]
    for f in FILES[1:]:
        df = df.merge(t[f], on="SEQN", how="left")
    df = df[(df["RIDSTATR"] == 2) & (df["RIDAGEYR"] >= 18) & (df["WTMEC2YR"] > 0)].copy()

    ap_s, ap_d, ap_n = bp.mean_reading(df[[f"BPXSY{i}" for i in range(1, 5)]].values,
                                       df[[f"BPXDI{i}" for i in range(1, 5)]].values)
    op_s, op_d, op_n = bp.mean_reading(df[[f"BPXOSY{i}" for i in range(1, 4)]].values,
                                       df[[f"BPXODI{i}" for i in range(1, 4)]].values)
    out = pd.DataFrame({
        "w": df["WTMEC2YR"].values, "strata": df["SDMVSTRA"].values, "psu": df["SDMVPSU"].values,
        "age": df["RIDAGEYR"].values, "female": (df["RIAGENDR"] == 2).values,
        "eth": df["RIDRETH3"].values, "pir": df["INDFMPIR"].values, "educ": df["DMDEDUC2"].values,
        "visits": df["HUQ051"].values, "bmi": df["BMXBMI"].values, "cuff": df["BPACSZ"].values,
        "cuff_auto": df["BPAOCSZ"].values, "arm": df["BMXARMC"].values,      # the automated device's own cuff; upper-arm circumference, cm
        "diab": ((df["DIQ010"] == 1) | (df["LBXGH"] >= 6.5)).values,
        "diab_known": (df["DIQ010"].isin([1, 2, 3]) | df["LBXGH"].notna()).values,
        "meds": (df["BPQ050A"] == 1).values,
        "ap_sbp": ap_s, "ap_dbp": ap_d, "ap_n": ap_n, "op_sbp": op_s, "op_dbp": op_d, "op_n": op_n,
        "pregnant": (df["RIDEXPRG"] == 1).values,
        "ap_complete3": complete3(df, "BPXSY", "BPXDI", 4), "op_complete3": complete3(df, "BPXOSY", "BPXODI", 3),
    })
    return add_groups(out)


def complete3(df, sy, di, k):
    """At least 3 systolic and 3 non-zero diastolic readings (the companion report's 'complete' protocol)."""
    s = df[[f"{sy}{i}" for i in range(1, k + 1)]].notna().sum(axis=1)
    d = df[[f"{di}{i}" for i in range(1, k + 1)]].replace(0, np.nan).notna().sum(axis=1)
    return ((s >= 3) & (d >= 3)).values


def add_groups(x):
    x["age_grp"] = pd.cut(x["age"], [17, 39, 59, 200], labels=["18-39", "40-59", "60+"]).astype(str)
    x["sex"] = np.where(x["female"], "Women", "Men")
    x["race"] = x["eth"].map({1: "Hispanic", 2: "Hispanic", 3: "Non-Hispanic White", 4: "Non-Hispanic Black",
                              6: "Non-Hispanic Asian", 7: "Other or multiracial"})
    x["pir_grp"] = pd.cut(x["pir"], [-1, 1.2999, 3.4999, 99], labels=["PIR <1.3", "PIR 1.3-<3.5", "PIR 3.5+"]).astype(str)
    x["educ_grp"] = x["educ"].map({1: "High school or less", 2: "High school or less", 3: "High school or less",
                                   4: "Some college", 5: "College graduate"})
    x["visit_grp"] = x["visits"].map({0: "Visits 0-1", 1: "Visits 0-1", 2: "Visits 2-3", 3: "Visits 4+", 4: "Visits 4+",
                                      5: "Visits 4+", 6: "Visits 4+", 7: "Visits 4+", 8: "Visits 4+"})
    x["bmi_grp"] = pd.cut(x["bmi"], [0, 24.999, 29.999, 200], labels=["BMI under 25", "BMI 25-29.9", "BMI 30+"]).astype(str)
    x["diab_grp"] = np.where(~x["diab_known"], None, np.where(x["diab"], "Diabetes yes", "Diabetes no"))
    x["cuff_grp"] = x["cuff"].map({2: "Cuff adult", 3: "Cuff adult", 4: "Cuff large", 5: "Cuff extra-large"})      # mercury cuff, as in the source
    x["cuff_auto_grp"] = x["cuff_auto"].map({2: "Cuff small", 3: "Cuff regular", 4: "Cuff large", 5: "Cuff extra-large"})
    for p in ("ap", "op"):
        h, s2, s1 = bp.categories(x[f"{p}_sbp"], x[f"{p}_dbp"], x["meds"])
        x[f"{p}_htn"], x[f"{p}_st2"], x[f"{p}_st1"] = h, s2, s1
    return x


GROUPINGS = [("Sex", "sex"), ("Age", "age_grp"), ("Race and Hispanic origin", "race"),
             ("Income-to-poverty ratio", "pir_grp"), ("Education (20+)", "educ_grp"),
             ("Healthcare visits, past year", "visit_grp"), ("Body mass index", "bmi_grp"),
             ("Diabetes", "diab_grp"), ("Cuff size (mercury)", "cuff_grp")]


# ---------------------------------------------------------------- statistics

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


def against_others(D, y, g, o):
    """The group's mean minus everybody else's (g, o: who is in each), with its 95% CI, unrounded."""
    if min(g.sum(), o.sum()) < MIN_N_LABEL:
        return None, None, None
    return raw_ci(D, lambda w: float(np.sum(w * g * y) / np.sum(w * g) - np.sum(w * o * y) / np.sum(w * o)), g | o)


def others_in(col, g):
    """Everybody else with a known value in the same grouping."""
    return (col.notna() & (col.astype(str) != "nan")).to_numpy() & ~g


def rounded_difference(t):
    return None if t[0] is None else dict(zip(("est", "lo", "hi"), (round(v, 1) for v in t)))


def reference_label(n, lo, hi, margin, min_n=30):
    """Second label: is the average error itself close to zero? Added 2026-12-23, after the first results were
    known, so not a rule set in advance (reference_label_protocol.md). Same margin as check 5, around zero."""
    return {"consistent": "close to the reference", "gap stated": "off the reference"}.get(
        equivalence_label(n, lo, hi, 0.0, margin, min_n=min_n), "insufficient evidence")


def show_n(n):
    return int(n) if n >= SUPPRESS else "<11"


def est_ci(D, fn, mask=None, digits=1, scale=1.0):
    e, se = D.estimate(fn, mask)
    lo, hi = D.ci(e, se)
    r = lambda v: round(v * scale, digits)
    return dict(est=r(e), lo=r(lo), hi=r(hi), se=round(se * scale, digits + 2))


def raw_ci(D, fn, mask=None):
    """Unrounded estimate and 95% CI. Labels use these: a label must not depend on rounding for display."""
    e, se = D.estimate(fn, mask)
    return (e,) + D.ci(e, se)


def prevalence(D, y, n, fn=None, mask=None):
    fn = fn or bp.w_mean(y)
    e, se = D.estimate(fn, mask)
    lo, hi = bp.korn_graubard(e, se, n, D.df)
    return dict(est=round(100 * e, 1), lo=round(100 * lo, 1), hi=round(100 * hi, 1))


def ratio(D, f_num, f_den, mask=None):
    lr = lambda w: float(np.log(f_num(w) / f_den(w)))
    e, se = D.estimate(lr, mask)
    lo, hi = D.ci(e, se)
    return dict(est=round(float(np.exp(e)), 2), lo=round(float(np.exp(lo)), 2), hi=round(float(np.exp(hi)), 2))


def agreement(D, x, mask, ref, test):
    sens, spec, kap = bp.kappa_stats(x[ref].values, x[test].values)
    return dict(sens=est_ci(D, sens, mask, 1, 100)["est"], spec=est_ci(D, spec, mask, 1, 100)["est"],
                kappa=est_ci(D, kap, mask, 2))


def overlaps(a_lo, a_hi, b_lo, b_hi):
    return a_lo <= b_hi and b_lo <= a_hi


# ---------------------------------------------------------------- analysis
def analyze(x, src, margin=MARGIN_MMHG):
    t0 = time.time()
    both = x[(x["ap_n"] >= 1) & (x["op_n"] >= 1)].reset_index(drop=True)      # primary sample (n = 4,689)
    # companion sample (n = 4,477): no pregnancy, 3 complete readings in both protocols
    three = both[~both["pregnant"] & both["ap_complete3"] & both["op_complete3"]].reset_index(drop=True)
    flow = dict(adults_examined=int(len(x)), with_both_protocols=int(len(both)), with_3_readings_both=int(len(three)),
                ap_only=int(((x["ap_n"] >= 1) & (x["op_n"] == 0)).sum()),
                op_only=int(((x["ap_n"] == 0) & (x["op_n"] >= 1)).sum()), neither=int(((x["ap_n"] == 0) & (x["op_n"] == 0)).sum()))

    # --- prevalence, age adjusted (primary sample); the ratio uses the same replicate weights for both protocols
    D = bp.Design(both["w"].values, both["strata"].values, both["psu"].values)
    n = len(both)
    prev = {}
    for k, lab in (("htn", "hypertension"), ("st2", "stage2")):
        f_ap, f_op = bp.age_adjusted(both[f"ap_{k}"], both["age_grp"]), bp.age_adjusted(both[f"op_{k}"], both["age_grp"])
        prev[lab] = dict(AP=prevalence(D, None, n, f_ap), OP=prevalence(D, None, n, f_op), ratio_OP_AP=ratio(D, f_op, f_ap))
    m60 = (both["age_grp"] == "60+").values
    f_ap, f_op = bp.w_mean(both["ap_st2"]), bp.w_mean(both["op_st2"])
    prev["stage2_age60plus"] = dict(AP=prevalence(D, None, int(m60.sum()), f_ap, m60),
                                    OP=prevalence(D, None, int(m60.sum()), f_op, m60), ratio_OP_AP=ratio(D, f_op, f_ap, m60))

    # --- person-level agreement (primary Table 3)
    s3 = src["results"]["agreement_table3"]["value"]
    agr = {"Total": dict(n=show_n(n), htn=agreement(D, both, None, "ap_htn", "op_htn"),
                         st2=agreement(D, both, None, "ap_st2", "op_st2"))}
    for title, col in GROUPINGS:
        for lev in sorted(both[col].dropna().unique()):
            m = (both[col] == lev).values
            if m.sum() < SUPPRESS:
                agr[lev] = dict(grouping=title, n="<11")
                continue
            agr[lev] = dict(grouping=title, n=show_n(m.sum()), htn=agreement(D, both, m, "ap_htn", "op_htn"),
                            st2=agreement(D, both, m, "ap_st2", "op_st2"))
    for lev, a in agr.items():
        if lev in s3 and "htn" in a:
            for j, k in enumerate(("htn", "st2")):
                sv = s3[lev][j]
                a[k]["source_kappa"] = sv[2:]
                a[k]["consistent_with_source"] = overlaps(a[k]["kappa"]["lo"], a[k]["kappa"]["hi"], sv[3], sv[4])

    # --- mean differences AP - OP (companion sample, 3 readings in both)
    D3 = bp.Design(three["w"].values, three["strata"].values, three["psu"].values)
    dsbp = (three["ap_sbp"] - three["op_sbp"]).values
    ddbp = (three["ap_dbp"] - three["op_dbp"]).values
    okd = ~np.isnan(ddbp)
    md = {"Overall": dict(n=show_n(len(three)), sbp=est_ci(D3, bp.w_mean(dsbp)),
                          dbp=est_ci(D3, bp.w_mean(np.nan_to_num(ddbp)), okd),
                          means=dict(AP_sbp=est_ci(D3, bp.w_mean(three["ap_sbp"]))["est"], OP_sbp=est_ci(D3, bp.w_mean(three["op_sbp"]))["est"],
                                     AP_dbp=est_ci(D3, bp.w_mean(np.nan_to_num(three["ap_dbp"])), okd)["est"],
                                     OP_dbp=est_ci(D3, bp.w_mean(np.nan_to_num(three["op_dbp"])), okd)["est"]))}
    o3 = dict(zip(("est", "lo", "hi"), raw_ci(D3, bp.w_mean(dsbp))))
    md["Overall"]["reference_label"] = reference_label(len(three), o3["lo"], o3["hi"], margin, min_n=MIN_N_LABEL)
    group_md = []
    over = o3["est"]
    for title, col in GROUPINGS:
        for lev in sorted(three[col].dropna().unique()):
            m = (three[col] == lev).values
            nn = int(m.sum())
            row = dict(grouping=title, group=lev, n=show_n(nn))
            if nn < SUPPRESS:
                row.update(label="insufficient evidence", label_before_correction="insufficient evidence", reference_label="insufficient evidence", note="fewer than 11 people; estimates suppressed")
            else:
                row["sbp"] = est_ci(D3, bp.w_mean(dsbp), m)
                row["dbp"] = est_ci(D3, bp.w_mean(np.nan_to_num(ddbp)), m & okd)
                s = dict(zip(("est", "lo", "hi"), raw_ci(D3, bp.w_mean(dsbp), m)))
                o = others_in(three[col], m)
                t = against_others(D3, dsbp, m, o)
                row["difference_from_others"] = rounded_difference(t)
                row["label"] = difference_label(nn, int(o.sum()), t[1], t[2], margin)
                row["label_before_correction"] = equivalence_label(nn, s["lo"], s["hi"], over, margin, min_n=MIN_N_LABEL)
                row["reference_label"] = reference_label(nn, s["lo"], s["hi"], margin, min_n=MIN_N_LABEL)
            group_md.append(row)

    # --- checks 1-4
    sr = src["results"]
    chk = [("1 runs", "pass", "pipeline completed on NHANES 2017-2018 public files")]
    for k, target in (("with_both_protocols", 4689), ("with_3_readings_both", 4477)):
        ok = abs(flow[k] - target) / target <= 0.01
        chk.append((f"1 sample size {k}", "pass" if ok else "differs", f"ours {flow[k]} vs source {target} (pass within 1%)"))
    n_out = int((~both[["ap_sbp", "op_sbp"]].stack().between(60, 270)).sum()
                + (~both[["ap_dbp", "op_dbp"]].stack().dropna().between(10, 160)).sum())
    logic_ok = (both["ap_htn"] >= both["ap_st2"]).all() and (both["op_htn"] >= both["op_st2"]).all() \
        and abs(sum(bp.AGE_STD.values()) - 1) < 1e-6
    res = "FAIL" if not logic_ok or n_out > 0.001 * len(both) else ("pass" if n_out == 0 else f"pass, {n_out} flagged")
    chk.append(("2 types and ranges", res,
                f"SBP 60-270, DBP 10-160 mm Hg ({n_out} person-means outside, kept as in the source; FAIL above 0.1%); "
                "every stage 2 case is also hypertension; age weights sum to 1"))
    for lab, sk in (("hypertension", "hypertension_age_adjusted"), ("stage2", "stage2_age_adjusted")):
        for p in ("AP", "OP"):
            o, s = prev[lab][p], sr[sk]["value"][p]
            chk.append((f"3 age-adjusted {lab} prevalence, {p}", "consistent" if overlaps(o["lo"], o["hi"], s[1], s[2]) else "differs",
                        f"ours {o['est']}% ({o['lo']}-{o['hi']}) vs source {s[0]}% ({s[1]}-{s[2]})"))
        o, s = prev[lab]["ratio_OP_AP"], sr[sk]["value"]["ratio_OP_AP"]
        chk.append((f"3 {lab} prevalence ratio OP/AP", "consistent" if overlaps(o["lo"], o["hi"], s[1], s[2]) else "differs",
                    f"ours {o['est']} ({o['lo']}-{o['hi']}) vs source {s[0]} ({s[1]}-{s[2]})"))
    o, s = prev["stage2_age60plus"]["ratio_OP_AP"], sr["stage2_age60plus"]["value"]["ratio_OP_AP"]
    chk.append(("3 stage 2 ratio, age 60+", "consistent" if overlaps(o["lo"], o["hi"], s[1], s[2]) else "differs",
                f"ours {o['est']} ({o['lo']}-{o['hi']}) vs source {s[0]} ({s[1]}-{s[2]})"))
    n_k = sum(1 for a in agr.values() for k in ("htn", "st2") if "source_kappa" in a.get(k, {}))
    n_kc = sum(1 for a in agr.values() for k in ("htn", "st2") if a.get(k, {}).get("consistent_with_source"))
    chk.append(("3 kappa by group (source Table 3)", "consistent" if n_kc == n_k else f"{n_kc} of {n_k} consistent",
                "consistent = our 95% CI overlaps the source's"))
    for k in ("sbp", "dbp"):
        o = md["Overall"][k]
        s, se = sr["mean_difference_AP_minus_OP"][k]["Overall"]
        chk.append((f"3 mean difference AP - OP, {k.upper()}", "consistent" if overlaps(o["lo"], o["hi"], s - 1.96 * se, s + 1.96 * se) else "differs",
                    f"ours {o['est']} ({o['lo']} to {o['hi']}) vs source {s} (SE {se}) mm Hg"))
    r = prev["hypertension"]["ratio_OP_AP"]
    chk.append(("4 claim: no change in hypertension prevalence", "pass" if r["lo"] <= 1 <= r["hi"] else "FAIL",
                f"ratio {r['est']} ({r['lo']}-{r['hi']}); pass if the CI includes 1"))
    r = prev["stage2_age60plus"]["ratio_OP_AP"]
    chk.append(("4 claim: lower stage 2 prevalence at 60+ with the automated cuff", "pass" if r["hi"] < 1 else "not reproduced",
                f"ratio {r['est']} ({r['lo']}-{r['hi']}); pass if the whole CI is below 1"))
    race_k = {lev: agr[lev]["htn"]["kappa"]["est"] for lev in ("Non-Hispanic White", "Non-Hispanic Black", "Non-Hispanic Asian", "Hispanic") if "htn" in agr.get(lev, {})}
    chk.append(("4 claim: good agreement (kappa >= 0.60) in every race and Hispanic-origin group",
                "pass" if race_k and min(race_k.values()) >= 0.60 else "FAIL", f"hypertension kappa: {race_k}"))
    cuffs = {g["group"]: g["sbp"]["est"] for g in group_md if g["grouping"].startswith("Cuff") and "sbp" in g}
    ok4 = md["Overall"]["sbp"]["est"] > 0 and md["Overall"]["dbp"]["est"] < 0 and cuffs and max(cuffs, key=lambda k: abs(cuffs[k])) == "Cuff extra-large"
    chk.append(("4 claim: automated cuff reads SBP lower and DBP higher; largest gap with the extra-large cuff",
                "pass" if ok4 else "FAIL", f"AP - OP SBP {md['Overall']['sbp']['est']}, DBP {md['Overall']['dbp']['est']}; SBP by cuff {cuffs}"))

    return dict(module="bp_cuff", version=src["version"], data="NHANES 2017-2018 public files (CDC/NCHS)",
                flow=flow, prevalence=prev, agreement=agr, mean_difference=md, checks=[dict(check=a, result=b, detail=c) for a, b, c in chk],
                check5=group_md, check5_statistic="mean SBP difference, mercury minus automated cuff (mm Hg); label (corrected 2026-12-29): 95% CI of the difference between the group and everybody else, margin 2 mm Hg; consistent = inside, gap stated = entirely outside, insufficient evidence = crosses a margin limit, or fewer than 30 people on one side",
                reference_label_statistic="second label (added 2026-12-23, after the first results): close to the reference = group 95% CI inside +/- 2 mm Hg around zero, off the reference = entirely outside, otherwise insufficient evidence",
                known_differences=src["known_differences_in_this_rerun"],
                note="Aggregates only; groups with fewer than 11 people suppressed. Level 0 (reproduction on the source's own public data).",
                seconds=round(time.time() - t0, 1))


def others_text(g):
    t = g.get("difference_from_others")
    return f"{t['est']:+.1f} ({t['lo']:+.1f} to {t['hi']:+.1f})" if t else "too few people"


def report(out, src):
    L = [f"Module 7 (automated cuff vs mercury) reproduction; {time.strftime('%Y-%m-%d')}", f"Flow: {out['flow']}", ""]
    for k, v in out["prevalence"].items():
        L.append(f"{k}: AP {v['AP']['est']}% ({v['AP']['lo']}-{v['AP']['hi']}); OP {v['OP']['est']}% ({v['OP']['lo']}-{v['OP']['hi']}); "
                 f"ratio OP/AP {v['ratio_OP_AP']['est']} ({v['ratio_OP_AP']['lo']}-{v['ratio_OP_AP']['hi']})")
    o = out["mean_difference"]["Overall"]
    L.append(f"Mean AP - OP: SBP {o['sbp']['est']} ({o['sbp']['lo']} to {o['sbp']['hi']}); DBP {o['dbp']['est']} ({o['dbp']['lo']} to {o['dbp']['hi']}); means {o['means']}")
    L += ["", "Agreement, hypertension and stage 2 (kappa, ours vs source):"]
    for lev, a in out["agreement"].items():
        if "htn" not in a:
            L.append(f"  {lev}: n={a['n']} (suppressed)")
            continue
        parts = []
        for k in ("htn", "st2"):
            kk = a[k]["kappa"]
            srcs = f" src {a[k]['source_kappa'][0]}" if "source_kappa" in a[k] else ""
            parts.append(f"{k} sens {a[k]['sens']} spec {a[k]['spec']} kappa {kk['est']} ({kk['lo']}-{kk['hi']}){srcs}")
        L.append(f"  {lev} (n={a['n']}): " + "; ".join(parts))
    L += ["", "Checks:"] + [f"  [{c['result']}] {c['check']}: {c['detail']}" for c in out["checks"]]
    L += ["", "Check 5 (" + out["check5_statistic"] + "):", "  " + out["reference_label_statistic"],
          f"  Overall: {out['mean_difference']['Overall']['reference_label']}"]
    for g in out["check5"]:
        if "sbp" in g:
            s, d = g["sbp"], g["dbp"]
            L.append(f"  {g['grouping']} / {g['group']}: n={g['n']} SBP {s['est']:+.1f} ({s['lo']:+.1f} to {s['hi']:+.1f}); "
                     f"DBP {d['est']:+.1f}; against the others {others_text(g)} -> {g['label']}; {g['reference_label']}")
        else:
            L.append(f"  {g['grouping']} / {g['group']}: n={g['n']} -> {g['label']}; {g['reference_label']}")
    L += ["", "Known differences:"] + [f"  - {k}" for k in out["known_differences"]]
    return "\n".join(L)


def synthetic(n=4000, seed=3):
    """Synthetic people with a known device offset (SBP 1.5 lower, DBP 1.3 higher on the automated cuff)."""
    rng = np.random.default_rng(seed)
    age = rng.integers(18, 85, n)
    true_s = 105 + 0.45 * age + rng.normal(0, 14, n)
    true_d = 72 + rng.normal(0, 10, n)
    x = pd.DataFrame(dict(w=rng.uniform(5e3, 5e4, n), strata=rng.integers(134, 149, n), psu=rng.integers(1, 3, n), age=age,
                          female=rng.random(n) < 0.5, eth=rng.choice([1, 2, 3, 4, 6, 7], n), pir=rng.uniform(0, 5, n),
                          educ=rng.choice([1, 2, 3, 4, 5], n), visits=rng.choice(range(9), n), bmi=rng.normal(29, 6, n),
                          cuff=rng.choice([2, 3, 4, 5], n), cuff_auto=rng.choice([3, 4, 5], n), arm=np.nan, diab=rng.random(n) < 0.14, diab_known=True, meds=rng.random(n) < 0.2,
                          ap_sbp=true_s + rng.normal(0, 5, n), ap_dbp=true_d + rng.normal(0, 5, n),
                          op_sbp=true_s - 1.5 + rng.normal(0, 5, n), op_dbp=true_d + 1.3 + rng.normal(0, 5, n),
                          ap_n=3, op_n=3, pregnant=False, ap_complete3=True, op_complete3=True))
    return add_groups(x)


def main(argv):
    src = json.load(open(os.path.join(HERE, "source_ir.json"), encoding="utf-8"))
    if argv[0] == "--synthetic":
        out = analyze(synthetic(), src)
        o = out["mean_difference"]["Overall"]
        assert abs(o["sbp"]["est"] - 1.5) < 0.6 and abs(o["dbp"]["est"] + 1.3) < 0.6, o
        assert out["prevalence"]["hypertension"]["ratio_OP_AP"]["lo"] > 0
        print("run.py synthetic pipeline test passed (synthetic data, not evidence)")
        return
    out = analyze(build(argv[0]), src)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "reproduction.json"), "w", encoding="utf-8"), indent=2, default=str)
    txt = report(out, src)
    open(os.path.join(HERE, "results", "reproduction.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main(sys.argv[1:])
