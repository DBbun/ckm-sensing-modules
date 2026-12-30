"""Module 1, independent check: does the steps-and-mortality finding hold in NHANES 2011-2014, people the source did not use?

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: independent_protocol.md, committed before any death was read. Wrist monitor and open step algorithms (Koffman and Muschelli,
PhysioNet, doi:10.13026/ram4-kc89, CC0) against the source's hip monitor. The covariates and the survival model are module 1's own code.
Aggregates only; counts below 11 are suppressed.

Run:  python -I steps_mortality/independent.py days <data_dir>                  minutes to person-days (kept with the data)
      python -I steps_mortality/independent.py run <data_dir> <demo_dir> <nhanes_2005_dir>
      python -I steps_mortality/independent.py test                             synthetic people only
"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check5  # noqa: E402
import cox  # noqa: E402
import run  # noqa: E402

ALGS = {"scsslsteps": "stepcount, SSL version (main)", "actisteps": "ActiLife (second)"}
SOURCE = {"middle": (0.49, 0.44, 0.55), "high": (0.35, 0.28, 0.45)}
GROUPS = {"Age": ("age_grp", ["40-59", "60-69", "70+"]), "Sex": ("sex", ["Men", "Women"]),
          "Race and Hispanic origin": ("race5", ["NH white", "NH black", "NH Asian", "Mexican American", "Other"]),
          "Income (PIR)": ("pir_grp", ["<1.30", "1.30-3.49", "3.50+", "not reported"]), "Valid days": ("wear_lvl", ["1-3 valid days", "4-7 valid days"])}


def minutes(d, name):
    x = pd.read_csv(os.path.join(d, f"nhanes_1440_{name}.csv.xz"), dtype={"SEQN": str}, na_values=["NA"], low_memory=False)
    m = [c for c in x if c.startswith("min_")]
    if len(m) != 1440:
        raise SystemExit(f"{name}: {len(m)} minute columns")
    v = x[m]
    v = v.map({"TRUE": 1, "FALSE": 0, True: 1, False: 0}.get) if v.dtypes.iloc[0] == object or v.dtypes.iloc[0] == bool else v
    return x[["SEQN", "PAXDAYM"]].assign(SEQN=x["SEQN"].astype(float).astype(int)), v.to_numpy(np.float32)


def day_summary(pred, flag, steps):
    """One row per person-day: minutes recorded, minutes of waking wear, and steps in minutes that are worn and not flagged."""
    ok = (flag == 0) & np.isin(pred, (1, 2, 4))
    return dict(minutes=np.isfinite(pred).sum(axis=1), wear_min=((pred == 1) & (flag == 0)).sum(axis=1),
                **{k: np.where(ok, np.nan_to_num(v), 0).sum(axis=1) for k, v in steps.items()})


def days(d):
    with ThreadPoolExecutor(2) as ex:
        got = dict(zip(["PAXPREDM", "PAXFLGSM", *ALGS], ex.map(lambda n: minutes(d, n), ["PAXPREDM", "PAXFLGSM", *ALGS])))
    key = got["PAXPREDM"][0]
    for n, (k, _) in got.items():
        if not k.equals(key):
            raise SystemExit(f"{n}: person-days are not in the same order")
    out = key.assign(**day_summary(got["PAXPREDM"][1], got["PAXFLGSM"][1], {a: got[a][1] for a in ALGS}))
    out.to_pickle(os.path.join(d, "days_2011_2014.pkl"))
    print("person-days", len(out), "people", out["SEQN"].nunique())


def per_person(day, alg):
    v = day[(day["minutes"] == 1440) & (day["wear_min"] >= 600)]
    return v.groupby("SEQN").agg(valid_days=(alg, "size"), steps=(alg, "median"), wear_hours=("wear_min", lambda s: s.mean() / 60)).reset_index()


def mortality(path):
    spec = [("SEQN", 0, 6), ("ELIGSTAT", 14, 15), ("MORTSTAT", 15, 16), ("PERMTH_INT", 42, 45), ("PERMTH_EXM", 45, 48)]
    m = pd.read_fwf(path, colspecs=[(a, b) for _, a, b in spec], names=[n for n, _, _ in spec], na_values=["."], dtype=str)
    for c in m.columns:
        m[c] = pd.to_numeric(m[c].str.strip(), errors="coerce")
    if set(m["ELIGSTAT"].dropna().unique()) - {1, 2, 3} or not set(m["MORTSTAT"].dropna().unique()) <= {0, 1}:
        raise SystemExit("mortality layout check failed")
    return m


def people(d, demo_dir):
    """Everyone examined at 40 and over in both cycles: covariates by module 1's code, plus the groups. No deaths here."""
    def read(folder, name, cols=None):
        return run.read_xpt(demo_dir if name.startswith("DEMO") else folder, name, cols)
    out = []
    for c in "GH":
        p = run.code_covariates(d, c, read)
        r3 = read(d, f"DEMO_{c}", ["RIDRETH3"])
        p = p.merge(r3, on="SEQN", how="left").assign(cycle=c)
        out.append(p)
    p = pd.concat(out, ignore_index=True)
    p["WTMEC2YR"] = p["WTMEC2YR"] / 2
    p["race5"] = np.where(p["RIDRETH3"] == 6, "NH Asian", p["race"])
    return p[(p["age"] >= 40) & (p["RIDSTATR"] == 2) & (p["WTMEC2YR"] > 0)].copy()


def analytic(base, min_days=1, skip=0):
    a = base[(base["valid_days"].fillna(0) >= min_days) & (base["ELIGSTAT"] == 1) & base["PERMTH_INT"].notna()].copy()
    a["time"], a["event"] = a["PERMTH_INT"] - skip, (a["MORTSTAT"] == 1).astype(float)
    a = a[a["time"] > 0]
    a["w"] = a["WTMEC2YR"] / a["WTMEC2YR"].mean()
    return a


def percentile_of(x, w, v):
    x, w = np.asarray(x, float), np.asarray(w, float)
    return np.array([float(w[x < k].sum() + w[x == k].sum() / 2) / float(w.sum()) for k in v])


def verdict(r, ref):
    lab = check5.equivalence_label(10 ** 6, r["lo"], r["hi"], ref, 1.25, ratio=True)
    return {"gap stated": "differs"}.get(lab, lab)


def model(a, levels):
    """levels: steps a day (low, middle, high). Hazard ratios of middle and high against low, the C statistics, crude rates."""
    knots = cox.weighted_quantile(a["steps"], a["w"], [0.05, 0.50, 0.95])
    X, _ = run.design_matrix(a, knots)
    X0, _ = run.design_matrix(a, knots, with_steps=False)
    t, e, w = (a[c].to_numpy(float) for c in ("time", "event", "w"))
    h, u = a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy()
    fr, f0 = cox.fit_survey(t, e, X, w, h, u), cox.fit_survey(t, e, X0, w, h, u)
    B = cox.rcs_basis(np.asarray(levels, float) / 1000, np.asarray(knots) / 1000)
    hr = {k: {q: float(v) for q, v in cox.hr_between(fr, [0, 1], B[i], B[0]).items() if q in ("hr", "lo", "hi")} for i, k in ((1, "middle"), (2, "high"))}
    rates, cut = [], [-np.inf, *levels, np.inf]
    for lo, hi in zip(cut, cut[1:]):
        m = ((a["steps"] >= lo) & (a["steps"] < hi)).to_numpy()
        n, dth = int(m.sum()), int(e[m].sum())
        rates.append(dict(n=n if n >= 11 else None, deaths=dth if dth >= 11 else None, per_1000_person_years=float(12000 * (w * e)[m].sum() / (w * t)[m].sum()) if dth >= 11 else None))
    return dict(n=len(a), deaths=int(e.sum()), design_df=int(fr["ddf"]), mean_followup_years=float(np.average(t, weights=w) / 12), levels=[float(v) for v in levels], knots=[float(k) for k in knots],
                mean_steps=float(np.average(a["steps"], weights=w)), mean_age=float(np.average(a["age"], weights=w)), mean_valid_days=float(np.average(a["valid_days"], weights=w)),
                hr=hr, size={k: verdict(hr[k], SOURCE[k][0]) for k in hr}, c_covariates=float(cox.harrell_c(t, e, X0 @ f0["beta"], w)), c_with_steps=float(cox.harrell_c(t, e, X @ fr["beta"], w)), rates=rates)


def claims(m):
    r = [x["per_1000_person_years"] for x in m["rates"]]
    return dict(lower_mortality=m["hr"]["middle"]["hi"] < 1 and m["hr"]["high"]["hi"] < 1, graded=m["hr"]["high"]["hr"] < m["hr"]["middle"]["hr"],
                rates_fall=all(x is not None for x in r) and all(x > y for x, y in zip(r, r[1:])), c_improves=m["c_with_steps"] > m["c_covariates"])


def by_group(a, levels, overall):
    """The middle comparison in each group, by module 1's check 5 code: steps are rescaled so the two levels compared are 8 and 4 thousand."""
    k = 4000 / (levels[1] - levels[0])
    b = a.assign(steps=(a["steps"] - levels[0]) * k + 4000)
    knots = cox.weighted_quantile(b["steps"], b["w"], [0.05, 0.50, 0.95])
    return {g: check5.group_hrs(b, knots, col, lv, overall) for g, (col, lv) in GROUPS.items()}


def study(base_by_alg, share, groups=True):
    out = {}
    for alg, base in base_by_alg.items():
        a = analytic(base)
        matched = [float(v) for v in cox.weighted_quantile(a["steps"], a["w"], share)]
        r = dict(algorithm=ALGS.get(alg, alg), matched=model(a, matched), as_printed=model(a, [4000, 8000, 12000]))
        for k in ("matched", "as_printed"):
            r[k]["claims"] = claims(r[k])
        r["sensitivity"] = {"without the first 24 months": model(analytic(base, skip=24), matched), "4 valid days": model(analytic(base, min_days=4), matched)}
        if groups:
            r["groups"] = by_group(a, matched, r["matched"]["hr"]["middle"])
        out[alg] = r
    return out


def rounded(x):
    return {k: rounded(v) for k, v in x.items()} if isinstance(x, dict) else [rounded(v) for v in x] if isinstance(x, list) else round(x, 3) if isinstance(x, float) else x


def text(o):
    f = lambda r: f"{r['hr']:.2f} ({r['lo']:.2f}-{r['hi']:.2f})"
    L = [f"Module 1 on NHANES 2011-2014, {o['date']}. Levels are the steps at the percentiles {o['percentiles_of_4000_8000_12000']} that 4,000, 8,000 and 12,000 steps have in 2005-2006", f"flow {o['flow']}"]
    for r in o["results"].values():
        for k in ("matched", "as_printed"):
            m = r[k]
            L += ["", f"{r['algorithm']}, {k}: n={m['n']} deaths={m['deaths']} follow-up {m['mean_followup_years']} y, mean steps {m['mean_steps']:.0f}, levels {[round(v) for v in m['levels']]}",
                  f"  middle {f(m['hr']['middle'])} [{m['size']['middle']}; source 0.49 (0.44-0.55)]   high {f(m['hr']['high'])} [{m['size']['high']}; source 0.35 (0.28-0.45)]",
                  f"  claims {m['claims']}; C {m['c_covariates']} -> {m['c_with_steps']}; rates {[x['per_1000_person_years'] for x in m['rates']]}; groups n {[x['n'] for x in m['rates']]} deaths {[x['deaths'] for x in m['rates']]}"]
        for k, m in r["sensitivity"].items():
            L.append(f"  {k}: n={m['n']} deaths={m['deaths']} middle {f(m['hr']['middle'])} high {f(m['hr']['high'])}")
        for g, rows in r.get("groups", {}).items():
            L += [f"  {g:<26} {x['group']:<18} n={x['n']} deaths={x['deaths']} " + (f(x) if x["hr"] is not None else "-") + (f"; against the others x{f(dict(hr=t['est'], lo=t['lo'], hi=t['hi']))}" if (t := x.get("ratio_to_others")) else "") + f" [{x['label']}]" for x in rows]
    return "\n".join(L)


def main(d, demo_dir, d2005):
    t0 = time.time()
    old, _ = run.build(d2005)
    old = old[old["valid_ge1"] & (old["WTMEC2YR"] > 0)]
    share = percentile_of(old["steps"], old["WTMEC2YR"], [4000, 8000, 12000])
    p, day = check5.add_groups(people(d, demo_dir).assign(valid_days=np.nan)).drop(columns=["valid_days", "wear_lvl"]), pd.read_pickle(os.path.join(d, "days_2011_2014.pkl"))
    mort = pd.concat([mortality(os.path.join(d, f"NHANES_{y}_MORT_2019_PUBLIC.dat")) for y in ("2011_2012", "2013_2014")])
    B = {}
    for alg in ALGS:
        b = p.merge(per_person(day, alg), on="SEQN", how="left").merge(mort, on="SEQN", how="left")
        B[alg] = b.assign(wear_lvl=np.where(b["valid_days"].fillna(0) >= 4, "4-7 valid days", np.where(b["valid_days"].fillna(0) >= 1, "1-3 valid days", "none")))
    b = B["scsslsteps"]
    flow = dict(examined_age40=len(b), with_monitor_record=int(b["SEQN"].isin(day["SEQN"]).sum()), with_a_valid_day=int((b["valid_days"] >= 1).sum()), and_mortality_eligible=int(((b["valid_days"] >= 1) & (b["ELIGSTAT"] == 1)).sum()))
    o = dict(module="steps_mortality", check="independent check on NHANES 2011-2014", rules="independent_protocol.md", date=time.strftime("%Y-%m-%d"), percentiles_of_4000_8000_12000=[round(float(v), 3) for v in share], flow=flow,
             results=study(B, share), source={k: dict(zip(("hr", "lo", "hi"), v)) for k, v in SOURCE.items()}, note="Real public data the source did not use. Aggregates only; counts below 11 suppressed.", seconds=round(time.time() - t0, 1))
    o = rounded(o)
    json.dump(o, open(os.path.join(HERE, "results", "independent_2011_2014.json"), "w", encoding="utf-8"), indent=1, default=float)
    t = text(o)
    open(os.path.join(HERE, "results", "independent_2011_2014.txt"), "w", encoding="utf-8").write(t + "\n")
    print(t)
    print("seconds", o["seconds"])


def test():
    """Synthetic people, not evidence: a wrist that counts 60% of the hip's steps must give the hip's answer at matched levels, not at the printed ones."""
    pred = np.full((3, 1440), 1.0)
    pred[0, :900], pred[1, :5] = 3, np.nan
    flag, st = np.zeros((3, 1440)), np.full((3, 1440), 10.0)
    flag[2, :100] = 1
    s = day_summary(pred, flag, {"a": st})
    assert list(s["minutes"]) == [1440, 1435, 1440] and list(s["wear_min"]) == [540, 1435, 1340] and list(s["a"]) == [5400, 14350, 13400], s
    rng, n = np.random.default_rng(3), 12000
    hip = np.clip(rng.gamma(5, 1800, n), 500, 30000)
    b = pd.DataFrame({k: ref for k, ref in run.CAT_COVS.items()}, index=range(n)).assign(age=rng.integers(40, 80, n), female=rng.integers(0, 2, n), WTMEC2YR=rng.uniform(1, 3, n), SDMVSTRA=rng.integers(1, 29, n), SDMVPSU=rng.integers(1, 3, n), ELIGSTAT=1, valid_days=rng.integers(1, 8, n), pir=rng.uniform(0, 5, n))
    b["race"] = rng.choice(["NH white", "NH black", "Mexican American", "Other"], n)
    b["race5"] = b["race"]
    men_only = np.where(b["female"] == 1, 1.0, 0.0)                         # planted gap: steps do not matter in men
    for gap in (False, True):
        slope = -0.18 * hip / 1000 * (men_only if gap else 1)
        t = rng.exponential(1 / (0.004 * np.exp(slope + 0.05 * (b["age"] - 60))))
        b["PERMTH_INT"], b["MORTSTAT"] = np.ceil(np.minimum(t, 90)), (t < 90).astype(int)
        w = check5.add_groups(b.assign(steps=0.6 * hip))
        r = study({"wrist": w}, percentile_of(hip, b["WTMEC2YR"], [4000, 8000, 12000]))["wrist"]
        true, m, q = np.exp(-0.18 * 4), r["matched"]["hr"]["middle"], r["as_printed"]["hr"]["middle"]
        if gap:
            sex = {x["group"]: x for x in r["groups"]["Sex"]}
            print("synthetic, steps matter in women only:", {k: (float(v["hr"]), v["label"]) for k, v in sex.items()})
            assert sex["Men"]["hr"] > 0.85 and sex["Men"]["label"] != "consistent" and sex["Women"]["hr"] < 0.6 and sex["Women"]["label"] == "gap stated"
        else:
            print(f"synthetic, true hazard ratio {true:.2f}: matched levels {m['hr']:.2f} ({m['lo']:.2f}-{m['hi']:.2f}), printed numbers {q['hr']:.2f}; claims {r['matched']['claims']}")
            assert m["lo"] < true < m["hi"] and abs(m["hr"] - true) < 0.07 and q["hr"] < 0.36 and all(r["matched"]["claims"].values())
            assert abs(np.log(r["groups"]["Sex"][0]["hr"] / m["hr"])) < 0.2


if __name__ == "__main__":
    {"days": days, "run": main, "test": test}[sys.argv[1]](*sys.argv[2:])
