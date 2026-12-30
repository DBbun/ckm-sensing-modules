"""Group labels from the interval of the difference itself (correction of check 5). Rules: protocol.md, part 1.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6);
Uri Kartoun reviews. Public data, aggregates only, counts under 11 suppressed. No model is called.

Run:  python -I -X utf8 label_audit/labels.py test                SYNTHETIC data only
      python -I -X utf8 label_audit/labels.py run <data_dir>   writes results/labels.json and .txt
"""
import importlib.util
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.dirname(HERE)
ENGINE = os.path.join(os.path.dirname(MODS), "Engine")
MIN_N, SUPPRESS = 30, 11
NEW = {"consistent": "consistent", "gap stated": "gap", "insufficient evidence": "unclear"}


def module(folder, name):
    """A module's own code, loaded under a name of its own (several modules have a run.py)."""
    p = os.path.join(MODS, folder)
    for k in ("run", "bp", "cgm", "cox", "check5"):
        sys.modules.pop(k, None)
    sys.path.insert(0, p)
    try:
        spec = importlib.util.spec_from_file_location(f"{folder}_{name}", os.path.join(p, name + ".py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    finally:
        sys.path.remove(p)


def load(*path):
    top = os.path.join(MODS, "engine_built") if os.path.isdir(os.path.join(MODS, "engine_built", path[0])) else MODS      # the public copy keeps them there
    with open(os.path.join(top, *path), encoding="utf-8") as f:
        return json.load(f)


def label(lo, hi, margin, ratio=False):
    a, b = (1 / margin, margin) if ratio else (-margin, margin)
    return "consistent" if a <= lo and hi <= b else "gap" if hi < a or lo > b else "unclear"


def row(grouping, group, n, rest, old, d=None, se=None, df=None, margin=None, ratio=False, **more):
    """d and se on the scale of the interval (log scale for ratios)."""
    r = dict(grouping=grouping, group=group, n=n if n >= SUPPRESS else "<11", others="hidden" if n < SUPPRESS else rest if rest >= SUPPRESS else "<11", old=NEW.get(old, old), **more)
    if min(n, rest) < MIN_N or d is None:
        return dict(r, new="unclear", why="too few people")
    q = stats.t.ppf(0.975, df)
    f = np.exp if ratio else float
    r.update(difference=float(f(d)), lo=float(f(d - q * se)), hi=float(f(d + q * se)), se=float(se), df=float(df), scale="ratio" if ratio else "difference")
    return dict(r, new=label(r["lo"], r["hi"], margin, ratio))


def widen(rows, margin, ratio=False):
    """Second label: intervals widened for the number of different comparisons with enough people. Two-group groupings count once."""
    by = {}
    for r in rows:
        if "se" in r:
            by.setdefault(r["grouping"], []).append(r)
    all_levels = pd.Series([r["grouping"] for r in rows]).value_counts()
    m = sum(1 if all_levels[g] == 2 else len(v) for g, v in by.items())
    for r in rows:
        if "se" in r:
            q = stats.t.ppf(1 - 0.025 / m, r["df"])
            d = np.log(r["difference"]) if ratio else r["difference"]
            f = np.exp if ratio else float
            w = label(float(f(d - q * r["se"])), float(f(d + q * r["se"])), margin, ratio)
            r["new_all_together"] = w if w == r["new"] else "unclear"      # never firmer than the first label
        else:
            r["new_all_together"] = "unclear"
    return m


def near(a, b, tol, what):
    if abs(a - b) > tol:
        raise SystemExit(f"STOP, {what}: {a} is not the published {b}")


# ---------- the three modules ----------
def cuff(data):
    run, auto = module("bp_cuff", "run"), None
    bp = run.bp
    x = run.build(os.path.join(data, "nhanes_2017"))
    both = x[(x["ap_n"] >= 1) & (x["op_n"] >= 1)]
    c = both[~both["pregnant"] & both["ap_complete3"] & both["op_complete3"]].reset_index(drop=True)
    D, y = bp.Design(c["w"].values, c["strata"].values, c["psu"].values), (c["ap_sbp"] - c["op_sbp"]).values
    pub = load("bp_cuff", "results", "reproduction.json")["check5"]
    auto = load("bp_cuff", "results", "automated_cuff.json")["by_automated_cuff"]

    def one(title, col, lev, old, p):
        known = c[col].notna().to_numpy() & (c[col].astype(str) != "nan").to_numpy()
        g = (c[col] == lev).to_numpy()
        o = known & ~g
        if min(g.sum(), o.sum()) < MIN_N:
            return row(title, lev, int(g.sum()), int(o.sum()), old)
        a, b = D.estimate(bp.w_mean(y), g), D.estimate(bp.w_mean(y), o)
        q = stats.t.ppf(0.975, D.df)
        for v, k in ((a[0], "est"), (a[0] - q * a[1], "lo"), (a[0] + q * a[1], "hi")):
            near(round(v, 1), p[k], 0.051, f"cuff {lev} {k}")
        d, se = D.estimate(lambda w: float(np.sum(w * g * y) / np.sum(w * g) - np.sum(w * o * y) / np.sum(w * o)), g | o)
        near(d, a[0] - b[0], 1e-9, f"cuff {lev} difference")
        return row(title, lev, int(g.sum()), int(o.sum()), old, d, se, D.df, run.MARGIN_MMHG, own=a[0])
    cols = dict(run.GROUPINGS)
    A = [one(r["grouping"], cols[r["grouping"]], r["group"], r["label_before_correction"], r["sbp"]) for r in pub]
    B = [one("Cuff size (automated device)", "cuff_auto_grp", k, v["label_before_correction"], v["sbp"]) for k, v in auto.items() if "sbp" in v]
    return A, B, run.MARGIN_MMHG


def gmi(data):
    run = module("cgm_gmi", "run")
    p = pd.DataFrame(run.load_big_ideas(os.path.join(data, "big_ideas_1.1.3")) + run.load_cgmacros(os.path.join(data, "cgmacros_1.0.0")))
    p["a1c_grp"], p["age_grp"], p["d"] = p["a1c"].map(run.a1c_group), p["age"].map(run.age_group), p["gmi"] - p["a1c"]
    ok = p[p["days_worn"] >= run.MIN_DAYS]
    s = ok[ok["sensor"] == "Dexcom G6"]
    cols = {"Dataset": "dataset", "Sex": "sex", "HbA1c group": "a1c_grp", "Race and ethnicity (CGMacros only)": "race", "Age (CGMacros only)": "age_grp"}
    out = []
    for r in load("cgm_gmi", "results", "rerun.json")["check5"]:
        if r["grouping"].startswith("Sensor"):
            w = ok[ok["dataset"] == "CGMacros"].pivot(index="pid", columns="sensor", values="d").dropna()
            other = [k for k in w if k != r["group"]][0]
            e = w[r["group"]] - w[other]
            near(round(ok[(ok["dataset"] == "CGMacros") & (ok["sensor"] == r["group"])]["d"].mean(), 2), r["bias"], 0.0051, r["group"])
            out.append(row(r["grouping"], r["group"], len(e), len(e), r["label_before_correction"], e.mean(), e.std(ddof=1) / len(e) ** .5, len(e) - 1, run.MARGIN_POINTS, own=float(w[r["group"]].mean())))
            continue
        col = cols[r["grouping"]]
        t = s[s[col].notna() & (s[col] != "not reported")]
        if "CGMacros only" in r["grouping"]:
            t = t[t["dataset"] == "CGMacros"]
        a, b = t[t[col] == r["group"]]["d"], t[t[col] != r["group"]]["d"]
        if "bias" in r:
            b3 = run.mean_ci(a)
            for v, k in (("mean", "bias"), ("lo", "bias_lo"), ("hi", "bias_hi")):
                near(round(b3[v], 2), r[k], 0.0051, f"GMI {r['group']} {k}")
        if min(len(a), len(b)) < MIN_N:
            out.append(row(r["grouping"], r["group"], len(a), len(b), r["label_before_correction"]))
            continue
        u, v = a.var(ddof=1) / len(a), b.var(ddof=1) / len(b)
        out.append(row(r["grouping"], r["group"], len(a), len(b), r["label_before_correction"], a.mean() - b.mean(), (u + v) ** .5, (u + v) ** 2 / (u ** 2 / (len(a) - 1) + v ** 2 / (len(b) - 1)), run.MARGIN_POINTS, own=float(a.mean())))
    return out, run.MARGIN_POINTS


def hazard_ratios(M, a, knots, g):
    """One Cox model, a step curve for the group and one for everybody else: log of the ratio of the two hazard ratios (8 against
    4 thousand steps), its standard error, and each side's log hazard ratio."""
    kk = np.asarray(knots) / 1000
    g = np.asarray(g, bool)
    B = M.cox.rcs_basis(a["steps"].to_numpy() / 1000, kk)
    X, _ = M.run.design_matrix(a, knots, with_steps=False)
    X, z = M._dedupe(X), g - g.mean()
    Q = X - X.mean(0)
    if np.std(z - Q @ np.linalg.lstsq(Q, z, rcond=None)[0]) > 1e-6:      # the group's own level, unless the covariates already hold it
        X = np.column_stack([X, g.astype(float)])
    X = np.column_stack([B * g[:, None], B * ~g[:, None], X])
    f = M.cox.fit_survey(a["time"].to_numpy(float), a["event"].to_numpy(float), X, a["w"].to_numpy(float), a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy())
    v = M.cox.rcs_basis(np.array([8.0]), kk)[0] - M.cox.rcs_basis(np.array([4.0]), kk)[0]
    c = np.r_[v, -v]
    b, C = f["beta"][:4], f["cov"][:4, :4]
    return float(c @ b), float(np.sqrt(c @ C @ c)), int(f["ddf"]), float(v @ b[:2]), float(v @ b[2:])


def all_curves(M, a, knots, col, levels):
    """The published model: a step curve for every group. {group: (log of the ratio of its hazard ratio to the others' average,
    standard error, degrees of freedom, its own log hazard ratio)}; the others are averaged by their weighted number of people."""
    kk = np.asarray(knots) / 1000
    B = M.cox.rcs_basis(a["steps"].to_numpy() / 1000, kk)
    G = [(a[col] == lv).to_numpy() for lv in levels]
    levels, G = zip(*[(lv, g) for lv, g in zip(levels, G) if g.any()])
    X, _ = M.run.design_matrix(a, knots, with_steps=False)
    X = np.column_stack([B * g[:, None] for g in G] + [M._dedupe(np.column_stack([X] + [g.astype(float) for g in G[1:]]))])
    f = M.cox.fit_survey(a["time"].to_numpy(float), a["event"].to_numpy(float), X, a["w"].to_numpy(float), a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy())
    v = M.cox.rcs_basis(np.array([8.0]), kk)[0] - M.cox.rcs_basis(np.array([4.0]), kk)[0]
    k, w, out = len(G), np.array([a["w"].to_numpy(float)[g].sum() for g in G]), {}
    L = np.zeros((k, X.shape[1]))
    for i in range(k):
        L[i, 2 * i:2 * i + 2] = v
    for i, lv in enumerate(levels):
        o = np.where(np.arange(k) == i, 0, w)
        c = L[i] - (o / o.sum()) @ L
        out[lv] = float(c @ f["beta"]), float(np.sqrt(c @ f["cov"] @ c)), int(f["ddf"]), float(L[i] @ f["beta"])
    return out


def step_rows(M, a, knots, groups, pub):
    """pub: published rows by grouping."""
    out, off = [], []
    for title, (col, levels) in groups.items():
        if title not in pub:
            continue
        full = all_curves(M, a, knots, col, levels)
        own = {r["group"]: r for r in M.group_hrs(a, knots, col, levels, dict(hr=1.0))}
        for r in pub[title]:
            g = (a[col] == r["group"]).to_numpy()
            o = a[col].isin(levels).to_numpy() & ~g
            for k in ("hr", "lo", "hi"):
                if r[k] is not None:
                    near(own[r["group"]][k], r[k], 0.0011, f"steps {r['group']} {k}")
            if min(g.sum(), o.sum()) < MIN_N or not (a["event"].to_numpy()[g].any() and a["event"].to_numpy()[o].any()):
                out.append(row(title, r["group"], int(g.sum()), int(o.sum()), r["label_before_correction"]))
                continue
            d, se, df, own_log, _ = hazard_ratios(M, a, knots, g)
            off.append(abs(np.exp(own_log) / r["hr"] - 1))
            first = row(title, r["group"], int(g.sum()), int(o.sum()), r["label_before_correction"], d, se, df, M.MARGIN_RATIO, True)
            d, se, df, own_log = full[r["group"]]
            near(np.exp(own_log), r["hr"], 0.0006, f"steps {r['group']} own hazard ratio")
            out.append(row(title, r["group"], int(g.sum()), int(o.sum()), r["label_before_correction"], d, se, df, M.MARGIN_RATIO, True, own=float(np.exp(own_log)), published_own=r["hr"],
                           two_curves={k: first[k] for k in ("difference", "lo", "hi", "new")}))
            if first["new"] != out[-1]["new"]:
                out[-1]["new"] = "unclear"
    return out, float(max(off))


def steps_new(data, alg):
    I = module("steps_mortality", "independent")
    M, d = I.check5, os.path.join(data, "nhanes_2011_steps")
    old, _ = I.run.build(os.path.join(data, "nhanes_2005"))
    old = old[old["valid_ge1"] & (old["WTMEC2YR"] > 0)]
    share = I.percentile_of(old["steps"], old["WTMEC2YR"], [4000, 8000, 12000])
    p = M.add_groups(I.people(d, d).assign(valid_days=np.nan)).drop(columns=["valid_days", "wear_lvl"])
    day = pd.read_pickle(os.path.join(d, "days_2011_2014.pkl"))
    mort = pd.concat([I.mortality(os.path.join(d, f"NHANES_{y}_MORT_2019_PUBLIC.dat")) for y in ("2011_2012", "2013_2014")])
    pub = load("steps_mortality", "results", "independent_2011_2014.json")["results"][alg]["groups"]
    b = p.merge(I.per_person(day, alg), on="SEQN", how="left").merge(mort, on="SEQN", how="left")
    v = b["valid_days"].fillna(0)
    a = I.analytic(b.assign(wear_lvl=np.where(v >= 4, "4-7 valid days", np.where(v >= 1, "1-3 valid days", "none"))))
    lev = [float(z) for z in I.cox.weighted_quantile(a["steps"], a["w"], share)]
    k = 4000 / (lev[1] - lev[0])                            # exactly as in independent.by_group: another order of the same sum moves a knot
    a = a.assign(steps=(a["steps"] - lev[0]) * k + 4000)
    return step_rows(M, a, I.cox.weighted_quantile(a["steps"], a["w"], [0.05, 0.50, 0.95]), I.GROUPS, pub), M.MARGIN_RATIO


def steps_old(data, rule):
    M = module("steps_mortality", "check5")
    base, _ = M.run.build(os.path.join(data, "nhanes_2005"))
    base = M.add_groups(base)
    e = base[base["mort_ok"] & (base["WTMEC2YR"] > 0)]
    base["p_incl"] = np.nan
    base.loc[e.index, "p_incl"] = M.inclusion_weights(e)
    pub = load("steps_mortality", "results", "check5.json")["panel_b"][rule]["groups"]
    a = M.cohort(base, rule)
    return step_rows(M, a, M.cox.weighted_quantile(a["steps"], a["w"], [0.05, 0.50, 0.95]), M.GROUPINGS, pub), M.MARGIN_RATIO


# ---------- the engine's three modules ----------
BUILT = ("activity_youth_6_19", "movement_wrist_age_sex", "movement_wrist_week")


def engine_worn():
    """From the published estimates of the two groups, treated as independent (the public files do not give more)."""
    out = {}
    for m in BUILT:
        out[m] = []
        for s in load(m, "results", "check5.json")["statistics"]:
            a, b = s["groups"]
            L = [(np.log(g["value"]), (g["ci"][1] - g["ci"][0]) / 2 / 1.959964 / g["value"]) for g in (a, b)]
            for (g, o), sign in (((a, b), 1), ((b, a), -1)):
                out[m].append(row(f"{s['id']}: {g['grouping']}", g["group"], g["n"], o["n"], g["label"], sign * (L[0][0] - L[1][0]), np.hypot(L[0][1], L[1][1]), 1e6, s["margin"], True, own=g["value"]))
    return out


def engine_left_out(m):
    if not os.path.isdir(ENGINE):                           # the public copy has no engine: the recorded rows are kept
        print(f"{m}: who is left out is not calculated again (needs DBbun's engine); recorded rows kept", flush=True)
        kept = next(p["rows"] for p in load("label_audit", "results", "labels.json")["parts"] if p["name"].startswith(f"{m}: who is left out"))
        return [{k: v for k, v in r.items() if k != "new_all_together"} for r in kept]
    sys.path.insert(0, ENGINE)
    for k in ("run", "check5", "cox"):
        sys.modules.pop(k, None)
    import check5 as E
    import datacard
    pub = load(m, "results", "check5.json")
    s, L = pub["specification"], pub["left_out"]
    with open(os.path.join(ENGINE, "runs", s["run"], "engine_run.json"), encoding="utf-8") as f:
        d = datacard.DATASETS[json.load(f)["steps"]["2 classify"]["data"]]
    files = {f: d.get("paths", {}).get(f, f"{d['local_dir']}/{f}.xpt") for f in d["files"]}
    p = E.people(files)
    p = p[(p["WTMEC2YR"].fillna(0) > 0) & p["RIDAGEYR"].between(*s["ages"])].reset_index(drop=True)
    G = E.group_columns(p, s["age_groups"])
    if s.get("races"):
        keep = G["race"].isin(s["races"])
        p, G = p[keep].reset_index(drop=True), {k: v[keep].reset_index(drop=True) for k, v in G.items()}
    days = p["SEQN"].map(E.valid_days(files, s["left_out"], p["SEQN"])).fillna(0)
    y = 100 * (days < s["left_out"]["days"]).to_numpy(float)
    D, rows = E.tk.Design(p["WTMEC2YR"].to_numpy(float), p["SDMVSTRA"], p["SDMVPSU"]), []
    for r in L["groups"]:
        c = G[r["grouping"]]
        g, o = (c == r["group"]).to_numpy(), (c.notna() & (c != r["group"])).to_numpy()
        a, sa = D.estimate(E.tk.w_mean(y / 100), g)
        a *= 100
        ci = E.tk.korn_graubard(a / 100, sa, r["n"], D.df)       # the published number of people includes some interviewed but not examined (weight zero)
        for v, k in zip((a, 100 * ci[0], 100 * ci[1]), (r["value"], *r["ci"])):
            near(float(v), k, 0.0011, f"{m} left out {r['group']}")
        e, se = D.estimate(lambda w, g=g, o=o: float(np.sum(w * g * y) / np.sum(w * g) - np.sum(w * o * y) / np.sum(w * o)), g | o)
        rows.append(row(r["grouping"], r["group"], int(g.sum()), int(o.sum()), r["label"], e, se, D.df, L["margin"], own=float(a)))
    return rows


# ---------- all together ----------
def opposite(rows):
    n = pd.Series([r["grouping"] for r in rows]).value_counts()
    for g in n.index[n == 2]:
        a, b = (r for r in rows if r["grouping"] == g)
        if "se" in a:
            z = a["difference"] * b["difference"] - 1 if a["scale"] == "ratio" else a["difference"] + b["difference"]
            if abs(z) > 1e-6 or a["new"] != b["new"]:
                raise SystemExit(f"STOP: {g}: the two sides do not mirror each other")


def count(rows, key):
    v = [r[key] for r in rows]
    return {k: v.count(k) for k in ("consistent", "gap", "unclear")}


def build(data):
    t = time.time()
    with ProcessPoolExecutor(8) as ex:                      # independent parts, side by side
        job = {"cuff": ex.submit(cuff, data), "gmi": ex.submit(gmi, data), **{a: ex.submit(steps_new, data, a) for a in ("scsslsteps", "actisteps")},
               **{r: ex.submit(steps_old, data, r) for r in ("standard", "wear-aware")}, **{m: ex.submit(engine_left_out, m) for m in BUILT}}
        got = {}
        for k, j in job.items():
            got[k] = j.result()
            print(f"{k} done, {time.time() - t:.0f} s", flush=True)
    (A, B, m1), (C, m2), m3 = got["cuff"], got["gmi"], got["standard"][1]
    N, O = {a: got[a][0] for a in ("scsslsteps", "actisteps")}, {r: got[r][0] for r in ("standard", "wear-aware")}
    S = [("Automated cuff against mercury (mm Hg)", A, m1, False, True), ("GMI against HbA1c (points)", C, m2, False, True),
         ("Steps and mortality, 2011-2014, main step method (ratio of hazard ratios)", N["scsslsteps"][0], m3, True, True),
         ("Automated cuff, by its own cuff size (mm Hg)", B, m1, False, False),
         ("Steps and mortality, 2011-2014, second step method", N["actisteps"][0], m3, True, False),
         ("Steps and mortality, 2005-2006, standard rule", O["standard"][0], m3, True, False),
         ("Steps and mortality, 2005-2006, wear-aware rule", O["wear-aware"][0], m3, True, False)]
    S += [(f"{m}: by days worn", r, 1.25, True, False) for m, r in engine_worn().items()]
    S += [(f"{m}: who is left out (percentage points)", r, 5.0, False, False) for m, r in ((m, got[m]) for m in BUILT)]
    parts = []
    for name, rows, margin, ratio, main in S:
        opposite(rows)
        k = widen(rows, margin, ratio)
        parts.append(dict(name=name, in_the_58=main, margin=margin, different_comparisons_with_enough_people=k, old=count(rows, "old"), new=count(rows, "new"),
                          new_all_together=count(rows, "new_all_together"), too_few=sum("why" in r for r in rows), rows=rows))
    m = [r for p in parts if p["in_the_58"] for r in p["rows"]]
    return dict(rules="protocol.md, part 1", the_58=dict(labels=len(m), old=count(m, "old"), new=count(m, "new"), new_all_together=count(m, "new_all_together"), too_few=sum("why" in r for r in m),
                                                       changed=sum(r["old"] != r["new"] for r in m)),
                largest_difference_between_own_hazard_ratio_here_and_published=dict(new_main=N["scsslsteps"][1], new_second=N["actisteps"][1], standard=O["standard"][1], wear_aware=O["wear-aware"][1]), parts=parts)


def text(o):
    c = lambda d: f"{d['consistent']} consistent, {d['gap']} gap, {d['unclear']} unclear"
    t = o["the_58"]
    L = ["Group labels, old rule and corrected rule. Public data, aggregates only.", f"THE 58 LABELS IN DBBUN'S CHALLENGE ENTRY. Old: {c(t['old'])}. New: {c(t['new'])} ({t['too_few']} too few people). "
         f"All looked at together: {c(t['new_all_together'])}. Changed: {t['changed']}",
         f"Own hazard ratio with one curve for all others (first method) against published, largest difference: {o['largest_difference_between_own_hazard_ratio_here_and_published']}"]
    for p in o["parts"]:
        L += ["", f"{p['name']}{'  [in the 58]' if p['in_the_58'] else ''}; margin {p['margin']}", f"  old: {c(p['old'])} | new: {c(p['new'])} ({p['too_few']} too few) | all together ({p['different_comparisons_with_enough_people']}): {c(p['new_all_together'])}"]
        for r in p["rows"]:
            d = f"{r['difference']:7.2f} ({r['lo']:.2f} to {r['hi']:.2f})" if "se" in r else "too few people"
            L.append(f"  {'*' if r['old'] != r['new'] else ' '} {r['grouping'][:42]:42s} {r['group'][:26]:26s} {r['n']!s:>6}/{r['others']!s:<6} {d:28s} {r['old']:10s} -> {r['new']:10s} | {r['new_all_together']}")
    return "\n".join(L + ["", "* changed. First number: people in the group; second: everybody else in the grouping. Ratios: 1 means no difference."])


def test():
    rng, ok = np.random.default_rng(7), []

    def say(g, msg):
        ok.append(bool(g))
        print(("ok    " if g else "FAILS ") + msg, flush=True)
    say([label(-1, 1, 2), label(2.1, 3, 2), label(1, 3, 2), label(-3, -2.1, 2), label(.81, 1.24, 1.25, True), label(1.3, 2, 1.25, True), label(.7, 1, 1.25, True)] ==
        ["consistent", "gap", "unclear", "gap", "consistent", "gap", "unclear"], "labels on made-up intervals")
    run = module("bp_cuff", "run")
    bp, L = run.bp, []
    for _ in range(1000):                                  # SYNTHETIC survey: 15 strata of 2 units, true difference exactly at the margin
        n = 1500
        h, u, g = rng.integers(0, 15, n), rng.integers(0, 2, n), rng.random(n) < .4
        y = 1 + 2.0 * g + rng.normal(0, .7, (15, 2))[h, u] + rng.normal(0, .7, (15, 2, 2))[h, u, g.astype(int)] + rng.normal(0, 8, n)
        D = bp.Design(rng.uniform(1, 3, n), h, u)
        d, se = D.estimate(lambda w: float(np.sum(w * g * y) / np.sum(w * g) - np.sum(w * ~g * y) / np.sum(w * ~g)))
        L.append(row("x", "a", int(g.sum()), int((~g).sum()), "x", d, se, D.df, 2.0)["new"])
    a, b = L.count("consistent") / len(L), L.count("gap") / len(L)
    say(a <= .05 and b <= .05, f"survey difference exactly at the margin, 1,000 samples: consistent {100 * a:.1f}%, gap {100 * b:.1f}%")
    M, L, R = module("steps_mortality", "check5"), [], []
    for _ in range(300):                                   # SYNTHETIC people: the hazard ratios of the two groups differ by exactly 1.25
        n = 2500
        a = pd.DataFrame({k: ref for k, ref in M.run.CAT_COVS.items()}, index=range(n)).assign(age=rng.integers(40, 80, n), female=rng.integers(0, 2, n), SDMVSTRA=rng.integers(1, 16, n), SDMVPSU=rng.integers(1, 3, n), w=1.0)
        a["steps"], g = np.clip(rng.gamma(5, 1800, n), 500, 30000), a["female"].to_numpy() == 1
        slope = np.where(g, -0.15 + np.log(1.25) / 4, -0.15)
        t = rng.exponential(1 / (0.01 * np.exp(slope * (a["steps"] / 1000 - 8) + 0.05 * (a["age"] - 60))))
        a["time"], a["event"] = np.minimum(t, 60), (t < 60).astype(float)
        d, se, df, *_ = hazard_ratios(M, a, M.cox.weighted_quantile(a["steps"], a["w"], [0.05, 0.50, 0.95]), g)
        R.append(d)
        L.append(row("x", "a", int(g.sum()), int((~g).sum()), "x", d, se, df, 1.25, True)["new"])
    a, b = L.count("consistent") / len(L), L.count("gap") / len(L)
    say(a <= .05 and b <= .05 and abs(np.exp(np.mean(R)) / 1.25 - 1) < .03, f"ratio of hazard ratios exactly 1.25, 300 samples: average {np.exp(np.mean(R)):.3f}, consistent {100 * a:.1f}%, gap {100 * b:.1f}%")
    L, R = [], []
    for _ in range(300):                                   # SYNTHETIC: one group of three differs from both others by exactly 1.25; the published model
        n = 2500
        a = pd.DataFrame({k: ref for k, ref in M.run.CAT_COVS.items()}, index=range(n)).assign(age=rng.integers(40, 80, n), female=rng.integers(0, 2, n), SDMVSTRA=rng.integers(1, 16, n), SDMVPSU=rng.integers(1, 3, n), w=1.0)
        a["steps"], a["grp"] = np.clip(rng.gamma(5, 1800, n), 500, 30000), rng.choice(["a", "b", "c"], n, p=[.4, .35, .25])
        slope = np.where(a["grp"] == "a", -0.15 + np.log(1.25) / 4, -0.15)
        t = rng.exponential(1 / (0.01 * np.exp(slope * (a["steps"] / 1000 - 8) + 0.05 * (a["age"] - 60))))
        a["time"], a["event"] = np.minimum(t, 60), (t < 60).astype(float)
        d, se, df, _ = all_curves(M, a, M.cox.weighted_quantile(a["steps"], a["w"], [0.05, 0.50, 0.95]), "grp", ["a", "b", "c"])["a"]
        R.append(d)
        L.append(row("x", "a", 900, 1500, "x", d, se, df, 1.25, True)["new"])
    a, b = L.count("consistent") / len(L), L.count("gap") / len(L)
    say(a <= .05 and b <= .05 and abs(np.exp(np.mean(R)) / 1.25 - 1) < .03, f"three groups, a curve for each, ratio exactly 1.25, 300 samples: average {np.exp(np.mean(R)):.3f}, consistent {100 * a:.1f}%, gap {100 * b:.1f}%")
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        sys.exit(0 if test() else 1)
    if len(sys.argv) != 3 or sys.argv[1] != "run":
        raise SystemExit(__doc__)
    t0 = time.time()
    O = build(sys.argv[2])
    T = text(O)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", "labels.json"), "w", encoding="utf-8") as f:
        json.dump(O, f, indent=1)
    with open(os.path.join(HERE, "results", "labels.txt"), "w", encoding="utf-8") as f:
        f.write(T + "\n")
    print(T, f"\n{time.time() - t0:.0f} seconds")
