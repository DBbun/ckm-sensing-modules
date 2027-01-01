"""Module 1 as an executable companion: synthetic people who wear a step monitor and are followed for deaths, and scenarios.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md, written before this code. Everything made here is SYNTHETIC: it shows that the code does
what the paper describes and how the measure could fail. It is never evidence about real people.

  measure   aggregates the paper does not report, from the public files (no count under 30 people) -> inputs.json
  cohort    synthetic people in the layout of the survey files -> synthetic/SYNTHETIC_people.csv
  score     the module's real-data code, unchanged, on them; values built from and held out -> results/virtual_cohort.json
  scenarios changed assumptions, seeds 1-20 -> results/scenarios.json
  check 3   the real rerun scored by the entry's rule -> results/check3.json

From other code:   import companion; companion.run_companion(counted=0.7)
Command line:      python -I steps_mortality/companion.py --set counted=0.7 --set worn_days=1
Make everything:   python -I steps_mortality/companion.py --all
Measure again:     python -I steps_mortality/companion.py --measure <nhanes_2005_dir>
"""
import os

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):      # one thread for each of the parallel draws
    os.environ.setdefault(_k, "1")
import json  # noqa: E402
import sys  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import check5  # noqa: E402
import cox  # noqa: E402
import independent  # noqa: E402
import run  # noqa: E402

INPUTS = os.path.join(HERE, "inputs.json")
FIRST_ID = 9_000_001                       # far outside every NHANES number
N = 4840                                   # the source's sample
SEEDS = range(1, 21)
MIN_CELL = 30
AGE_BINS = [(a, a + 4) for a in range(40, 80, 5)] + [(80, 85)]        # 85 means 85 or over in this survey
DECADES = {"40-49": (40, 49), "50-59": (50, 59), "60-69": (60, 69), "70-79": (70, 79), "80+": (80, 200)}
AGES3 = {"40-59": (40, 59), "60-69": (60, 69), "70+": (70, 200)}
LEVELS = ("few", "middle", "many")         # thirds of steps within an age group
SCALES = {"logarithm": (np.log, np.exp), "cube root": (np.cbrt, lambda x: np.maximum(x, 0) ** 3), "square root": (np.sqrt, lambda x: np.maximum(x, 0) ** 2)}
KNOTS = (3000, 9000, 16000)                # the source's, rounded as it prints them
PRINTED = [4000, 8000, 12000]
MONTHS = 204                               # the source's first people, January 2003, followed to the end of 2019
DEFAULTS = dict(seed=1, n=N, hazard_ratio_8000=None, hazard_ratio_12000=None, counted=1.0, counted_if_difficulty_walking=1.0, worn_days=7,
                ill=0.0, ill_risk=1.0, ill_steps=1.0, no_effect_in="nobody", entry_errors=0.0, skip_months=0)
NOBODY, MEN, BLACK = "nobody", "men", "non-Hispanic Black adults"
NULL = dict(hazard_ratio_8000=1.0, hazard_ratio_12000=1.0)
SCENARIOS = {
    "baseline": {},
    "counts 30% fewer steps": dict(counted=0.7),
    "misses steps in people with difficulty walking": dict(counted_if_difficulty_walking=0.4),
    "one worn day": dict(worn_days=1),
    "no effect, hidden illness (10%, 3 times the risk)": dict(**NULL, ill=0.10, ill_risk=3.0, ill_steps=0.5),
    "the same, first 24 months left out": dict(**NULL, ill=0.10, ill_risk=3.0, ill_steps=0.5, skip_months=24),
    "no effect, hidden illness (20%, 5 times the risk)": dict(**NULL, ill=0.20, ill_risk=5.0, ill_steps=0.5),
    "the same (20%, 5 times), first 24 months left out": dict(**NULL, ill=0.20, ill_risk=5.0, ill_steps=0.5, skip_months=24),
    "no effect, nothing hidden": dict(NULL),
    "no effect in men": dict(no_effect_in=MEN),
    "no effect in non-Hispanic Black adults": dict(no_effect_in=BLACK),
    "entry errors": dict(entry_errors=0.01),
}


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


def dump(o, *p):
    os.makedirs(os.path.dirname(os.path.join(HERE, *p)), exist_ok=True)
    with open(os.path.join(HERE, *p), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1, default=float)
        f.write("\n")


def group_of(age, groups):
    out = np.full(len(age), "", dtype=object)
    for g, (lo, hi) in groups.items():
        out[(np.asarray(age) >= lo) & (np.asarray(age) <= hi)] = g
    return out


def thirds(steps, w, ages):
    """few, middle or many steps among people of the same age group."""
    out = np.full(len(steps), "", dtype=object)
    for g in AGES3:
        m = ages == g
        cut = cox.weighted_quantile(steps[m], w[m], [1 / 3, 2 / 3])
        out[m] = np.array(LEVELS, dtype=object)[np.searchsorted(cut, steps[m], side="right")]
    return out


# ------------------------------------------------------------------ inputs measured in the public files
def measure(folder):
    """Aggregates the paper does not report, weighted, NHANES 2005-2006, the module's own sample."""
    base, _ = run.build(folder)
    a = prepared(base)
    w, s, age = a["w"].to_numpy(float), a["steps"].to_numpy(float), a["age"].to_numpy(float)
    women = a["female"].to_numpy() == 1
    avg = lambda v, m=slice(None): float(np.average(v[m], weights=w[m]))                            # noqa: E731
    sd = lambda v, m=slice(None): float(np.sqrt(np.average((v[m] - avg(v, m)) ** 2, weights=w[m])))  # noqa: E731
    skew = {k: round(float(np.average(((f(s) - avg(f(s))) / sd(f(s))) ** 3, weights=w)), 2) for k, (f, _) in SCALES.items()}
    scale = min(skew, key=lambda k: abs(skew[k]))
    x = SCALES[scale][0](s)
    out = dict(about="Weighted aggregates measured by DBbun in the public NHANES 2005-2006 files because the paper does not report them. No count under 30 people.",
               n=len(a), cell_minimum=MIN_CELL, skewness_of_steps=skew, scale_of_steps=scale)
    ab = {}
    for sx, m in (("Women", women), ("Men", ~women)):
        for lo, hi in AGE_BINS:
            c = m & (age >= lo) & (age <= hi)
            assert c.sum() >= MIN_CELL, (sx, lo)
            ab[f"{sx}|{lo}-{hi}"] = round(float(w[c].sum() / w[m].sum()), 4)
    out["age_within_sex"] = ab
    st = {}
    for g, (lo, hi) in DECADES.items():
        for sx, m in (("Women", women), ("Men", ~women)):
            c = m & (age >= lo) & (age <= hi)
            assert c.sum() >= MIN_CELL
            st[f"{g}|{sx}"] = dict(n=int(c.sum()), mean=round(avg(x, c), 2), sd=round(sd(x, c), 2))
    out["steps_on_that_scale"] = st
    d = pd.read_pickle(os.path.join(folder, "pax_days_D.pkl"))
    d = d[(d["minutes"] == 1440) & (d["wear_min"] >= 600) & d["SEQN"].isin(a["SEQN"])]
    d = d.assign(x=SCALES[scale][0](d["steps"].clip(lower=1)))
    g = d.groupby("SEQN")["x"].agg(["var", "size"])
    g = g[g["size"] >= 2].join(a.set_index("SEQN")["w"])
    out["sd_between_days"] = round(float(np.sqrt(np.average(g["var"], weights=g["w"]))), 2)
    k = a["valid_days"].to_numpy(int)
    assert min((k == i).sum() for i in range(1, 8)) >= MIN_CELL
    out["valid_days"] = {str(i): round(float(w[k == i].sum() / w.sum()), 4) for i in range(1, 8)}
    wh = a["wear_hours"].to_numpy(float)
    out["hours_worn"] = dict(mean=round(avg(wh), 2), sd=round(sd(wh), 2))
    ag = group_of(age, AGES3)
    th = thirds(s, w, ag)
    cov = {}
    for c in run.CAT_COVS:
        v = a[c].to_numpy(object)
        keep = [lv for lv in sorted(set(v)) if (v == lv).sum() >= MIN_CELL]

        def share(m):
            cnt = [int((m & (v == lv)).sum()) for lv in keep]
            tot = w[m & np.isin(v, keep)].sum()
            return {lv: round(float(w[m & (v == lv)].sum() / tot), 4) for lv in keep} if min(cnt) >= MIN_CELL else None
        cells = {"everyone": share(np.ones(len(a), bool))}
        for g3 in AGES3:
            for key, m in [(g3, ag == g3)] + [(f"{g3}|{lv}", (ag == g3) & (th == lv)) for lv in LEVELS]:
                if (q := share(m)) is not None:
                    cells[key] = q
        cov[c] = cells
    out["covariates"] = cov
    knots = cox.weighted_quantile(a["steps"], w, [0.05, 0.50, 0.95])
    X, names = run.design_matrix(a, knots)
    fr = cox.fit_survey(a["time"].to_numpy(float), a["event"].to_numpy(float), X, w, a["SDMVSTRA"].to_numpy(), a["SDMVPSU"].to_numpy())
    hr = {n: round(float(np.exp(b)), 3) for n, b in zip(names, fr["beta"]) if not n.startswith("steps")}
    out["hazard_ratio_of_each_covariate"] = {n: v for n, v in hr.items() if "=" not in n or n.split("=")[1] in cov[n.split("=")[0]]["everyone"]}
    out["deaths_per_1000_person_years"] = round(float(12000 * (w * a["event"]).sum() / (w * a["time"]).sum()), 2)
    return out


# ------------------------------------------------------------------ the cohort
def draw(rng, shares, n):
    """Exactly the wanted shares (rounded), in random order."""
    k = list(shares)
    p = np.array([shares[i] for i in k], float)
    cut = np.round(np.cumsum(p / p.sum()) * n).astype(int)
    return rng.permutation(np.array(k, dtype=object)[np.searchsorted(cut, np.arange(n), side="right")])


def curve(steps, hr8, hr12):
    """Log hazard ratio against 4,000 steps: the module's own spline, passing through the two given hazard ratios."""
    kn = np.array(KNOTS) / 1000
    B = cox.rcs_basis(np.array([4.0, 8.0, 12.0]), kn)
    b = np.linalg.solve(B[1:] - B[0], np.log([hr8, hr12]))
    return (cox.rcs_basis(np.asarray(steps, float) / 1000, kn) - B[0]) @ b


def people(I, src, a):
    """One row per synthetic person: traits, up to seven days of steps, hours worn, months followed and whether the person died."""
    n, rng, R = a["n"], np.random.default_rng(a["seed"]), src["results"]
    to, back = SCALES[I["scale_of_steps"]]
    P = pd.DataFrame(dict(synthetic=1, id=np.arange(FIRST_ID, FIRST_ID + n)))
    P["sex"] = draw(rng, {"Women": R["pct_women"]["value"], "Men": 100 - R["pct_women"]["value"]}, n)
    P["age"] = 0
    for sx, idx in P.groupby("sex").groups.items():
        b = draw(rng, {k: v for k, v in I["age_within_sex"].items() if k.startswith(sx + "|")}, len(idx))
        lo, hi = (np.array([int(k.split("|")[1].split("-")[i]) for k in b]) for i in (0, 1))
        P.loc[idx, "age"] = rng.integers(lo, hi + 1)
    dec, ag = group_of(P["age"], DECADES), group_of(P["age"], AGES3)
    k = draw(rng, I["valid_days"], n).astype(int)
    q = [I["steps_on_that_scale"][f"{g}|{s}"] for g, s in zip(dec, P["sex"])]
    mean, sd, sw = np.array([v["mean"] for v in q]), np.array([v["sd"] for v in q]), I["sd_between_days"]
    noise = 1.25 * sw ** 2 * np.mean(1 / k)                            # part of the spread between people that is day-to-day chance
    usual = mean + np.sqrt(np.maximum(sd ** 2 - noise, 0.01 * sd ** 2)) * rng.standard_normal(n)
    day = back(np.maximum(usual[:, None] + sw * rng.standard_normal((n, 7)), to(1.0)))
    worn = rng.random((n, 7)).argsort(axis=1).argsort(axis=1) < k[:, None]
    med = np.nanmedian(np.where(worn, day, np.nan), axis=1)
    f = R["mean_steps"]["value"] / med.mean()                          # the source's average
    day, med = day * f, med * f
    P["ill_hidden"] = rng.random(n) < a["ill"]
    lv = thirds(med, np.ones(n), ag)
    for c, cells in I["covariates"].items():
        P[c] = ""
        for (g, t), idx in P.groupby([ag, lv]).groups.items():
            P.loc[idx, c] = draw(rng, cells.get(f"{g}|{t}") or cells.get(g) or cells["everyone"], len(idx))
    hr8, hr12 = (R[f"hr_{v}_vs_4000"]["hr"] if a[f"hazard_ratio_{v}"] is None else a[f"hazard_ratio_{v}"] for v in (8000, 12000))
    H = I["hazard_ratio_of_each_covariate"]
    g = np.log(H["age"])
    eff = curve(med, hr8, hr12)
    eff[{NOBODY: np.zeros(n, bool), MEN: (P["sex"] == "Men").to_numpy(), BLACK: (P["race"] == "NH black").to_numpy()}[a["no_effect_in"]]] = 0
    eta = g * (P["age"].to_numpy() - 57) + np.log(H["female"]) * (P["sex"] == "Women") + eff + np.log(a["ill_risk"]) * P["ill_hidden"]
    for name, v in H.items():
        if "=" in name:
            c, level = name.split("=")
            eta = eta + np.log(v) * (P[c] == level)
    eta = eta.to_numpy(float)
    entry = rng.random(n) * 48                                         # months after January 2003; follow-up of the source ends with 2015
    full = 156 - entry
    death = lambda u, h0: 12 * np.log1p(-np.log(u) * g / (h0 * np.exp(eta))) / g                     # noqa: E731
    cal, lo, hi = np.random.default_rng(40_000 + a["seed"]).random((8, n)), 1e-7, 10.0              # baseline risk from draws that are not used for the people
    for _ in range(60):
        h0 = np.sqrt(lo * hi)
        t = death(cal, h0)
        rate = 12000 * (t <= full).sum() / np.minimum(t, full).sum()
        lo, hi = (h0, hi) if rate < I["deaths_per_1000_person_years"] else (lo, h0)
    t, full19 = death(rng.random(n), h0), full + 48                    # the public file follows to the end of 2019
    P["half_year"] = (entry // 6).astype(int) + 1
    P["died"] = (t <= full19).astype(int)
    P["months"] = np.floor(np.minimum(t, full19)).astype(int)
    hours = np.clip(rng.normal(I["hours_worn"]["mean"], I["hours_worn"]["sd"], n), 10, 24)
    for i in range(7):
        P[f"steps_day{i + 1}"] = np.where(worn[:, i], np.round(day[:, i]), np.nan)
    P["hours_worn"] = np.round(hours, 1)
    return P


DAYS = [f"steps_day{i}" for i in range(1, 8)]


def change(P, a):
    """The changed assumptions about the recording. Deaths were drawn from the true steps and stay."""
    P, rng = P.copy(), np.random.default_rng(10_000 + a["seed"])
    S = P[DAYS].to_numpy(float)
    S = S * np.where(P["ill_hidden"], a["ill_steps"], 1.0)[:, None] * a["counted"]
    S = S * np.where(P["mobility"] == "yes", a["counted_if_difficulty_walking"], 1.0)[:, None]
    have = ~np.isnan(S)
    if a["worn_days"] not in range(1, 8):
        raise ValueError("worn_days must be 1 to 7")
    S[have.cumsum(axis=1) > a["worn_days"]] = np.nan
    if a["entry_errors"]:
        who = rng.random(len(P)) < a["entry_errors"]
        S[who, (~np.isnan(S)).argmax(axis=1)[who]] *= 10
    P[DAYS] = np.round(S)
    return P


def survey_tables(P, seed):
    """The layout of the public files, so the module's real-data code runs on synthetic people without a change."""
    n, rng = len(P), np.random.default_rng(20_000 + seed)
    f = lambda **d: pd.DataFrame(dict(SEQN=P["id"].to_numpy(), **d))                                # noqa: E731
    m = lambda c, d: P[c].map(d).astype(float).to_numpy()                                           # noqa: E731
    yn = {"yes": 1, "no": 2}
    T = {"DEMO_D": f(RIDSTATR=2, RIAGENDR=m("sex", {"Men": 1, "Women": 2}), RIDAGEYR=P["age"].to_numpy(float), RIDRETH1=m("race", {"NH white": 3, "NH black": 4, "Mexican American": 1, "Other": 5}),
                     DMDEDUC2=m("educ", {"<HS": 2, "HS": 3, ">HS": 4}), INDFMPIR=np.nan, RIDEXMON=P["half_year"].to_numpy(), WTMEC2YR=1.0, SDMVPSU=rng.integers(1, 3, n), SDMVSTRA=rng.integers(1, 31, n)),
         "BMX_D": f(BMXBMI=m("bmi_cat", {"normal": 22.5, "overweight": 27.0, "obese": 34.0})),
         "SMQ_D": f(SMQ020=m("smoke", {"never": 2, "former": 1, "current": 1}), SMQ040=m("smoke", {"former": 3, "current": 1})),
         "ALQ_D": f(ALQ101=m("alcohol", {"current": 1, "former": 1, "never": 2}), ALQ110=m("alcohol", {"never": 2}), ALQ120Q=m("alcohol", {"current": 52, "former": 0})),
         "DIQ_D": f(DIQ010=m("diabetes", {"yes": 1, "no": 2, "borderline": 3})),
         "MCQ_D": f(MCQ160B=m("chf", yn), MCQ160C=m("chd", yn), MCQ160F=m("stroke", yn), MCQ160G=m("emphysema", yn), MCQ160K=m("bronchitis", {"current": 1, "former": 1, "never": 2}),
                    MCQ170K=m("bronchitis", {"current": 1, "former": 2}), MCQ220=m("cancer", yn)),
         "HSQ_D": f(HSD010=m("health", {"excellent": 1, "very good": 2, "good": 3, "fair/poor": 4})),
         "PFQ_D": f(PFQ061B=m("mobility", {"yes": 2, "no": 1}), PFQ061C=m("mobility", {"no": 1}))}
    S = P[DAYS].to_numpy(float)
    days = pd.DataFrame(dict(SEQN=np.repeat(P["id"].to_numpy(), 7), minutes=1440, steps=np.nan_to_num(S).ravel(), wear_min=np.where(np.isnan(S), 0, 60 * P["hours_worn"].to_numpy()[:, None]).ravel()))
    mort = f(ELIGSTAT=1, MORTSTAT=P["died"].to_numpy(), PERMTH_INT=P["months"].to_numpy(float), PERMTH_EXM=P["months"].to_numpy(float))
    return T, days, mort


def prepared(base, skip=0):
    """The people and the follow-up of run.analyze (to the end of 2015), for the other models of this module."""
    a = base[base["valid_ge1"] & base["mort_ok"] & base["PERMTH_INT"].notna() & (base["WTMEC2YR"] > 0)].copy()
    a["time"] = np.minimum(a["PERMTH_INT"], a["cut2015"]) - skip
    a["event"] = ((a["MORTSTAT"] == 1) & (a["PERMTH_INT"] <= a["cut2015"])).astype(float)
    a = a[a["time"] > 0].copy()
    a["w"] = a["WTMEC2YR"] / a["WTMEC2YR"].mean()
    return a


def assumptions(changes):
    bad = set(changes) - set(DEFAULTS)
    if bad:
        raise ValueError(f"unknown assumption: {sorted(bad)}; known: {sorted(DEFAULTS)}")
    a = {**DEFAULTS, **changes}
    if a["no_effect_in"] not in (NOBODY, MEN, BLACK):
        raise ValueError(f"no_effect_in must be '{NOBODY}', '{MEN}' or '{BLACK}'")
    return a


def recorded(a, I, src):
    """The synthetic people as the device recorded them, through the module's own reading of the survey files."""
    T, days, mort = survey_tables(change(people(I, src, a), a), a["seed"])
    return run.build(None, read=lambda d, name, cols: T[name][["SEQN", *cols]], days=days, mort=mort)[0]


def summary(a, I, src):
    base = recorded(a, I, src)
    d = prepared(base, a["skip_months"])
    out = dict(people=len(d), deaths=int(d["event"].sum()), check2=run.ranges_ok(base, MONTHS))
    levels = dict(printed=PRINTED)
    if a["counted"] != 1:                   # the same places in the population as 4,000, 8,000 and 12,000 true steps
        true = prepared(recorded({**a, "counted": 1.0}, I, src))
        levels["same_places"] = [float(v) for v in cox.weighted_quantile(d["steps"], d["w"], independent.percentile_of(true["steps"], true["w"], PRINTED))]
    for k, v in levels.items():
        out[k] = independent.model(d, v)["hr"]
    if a["no_effect_in"] != NOBODY:
        d = check5.add_groups(d)
        col, lv, me = ("sex", ["Men", "Women"], "Men") if a["no_effect_in"] == MEN else ("race", ["NH white", "NH black", "Mexican American", "Other"], "NH black")
        kn = cox.weighted_quantile(d["steps"], d["w"], [0.05, 0.50, 0.95])
        r = next(x for x in check5.group_hrs(d, kn, col, lv, out["printed"]["middle"]) if x["group"] == me)
        out["planted_group"] = {k: r[k] for k in ("group", "n", "deaths", "hr", "lo", "hi", "ratio_to_others", "label")}
    return out


def run_companion(**changes):
    """The module on synthetic people under changed assumptions. Every number returned is a projection, not evidence."""
    a = assumptions(changes)
    return dict(label="projected (synthetic people)", assumptions=a, **summary(a, load("inputs.json"), load("source_ir.json")))


# ------------------------------------------------------------------ scoring by the entry's rule (check 3)
CAUSES = {"half": "likely, not shown: the rerun has one of the source's two survey cycles, without its imputed steps", "end": "the people of 2003-2004, followed about two years longer, are not in the rerun",
          "c": "likely: the source does not say how it computed C; here it is Harrell's, weighted, in the full sample"}
WHY = {"mean_followup_years": "end", "hr_8000": "half", "hr_12000": "half", "c_statistic_covariates": "c", "c_statistic_with_steps": "c"}


def score(r, src, built=()):
    """r: the output of run.analyze. A value with an interval matches if each lies inside the other's; one without, within 5%."""
    R, rows = src["results"], []

    def add(what, mine, paper, ci=None, theirs=None):
        ok = mine is not None and (theirs[0] <= mine <= theirs[1] and ci[0] <= paper <= ci[1] if ci else abs(mine - paper) <= 0.05 * abs(paper))
        rows.append(dict(value=what, kind=("built from" if what in built else "held out") if built else "check 3", here=mine, paper=paper, **(dict(here_95ci=ci, paper_95ci=theirs) if ci else {}), matched=bool(ok)))
    for k in ("mean_age", "pct_women", "mean_valid_days", "mean_wear_hours", "pct_ge3_valid_days", "mean_steps", "mean_followup_years"):
        add(k, r[k], R[k]["value"])
    for v in ("8000", "12000"):
        o, t = r["hr_vs_4000"][v], R[f"hr_{v}_vs_4000"]
        add(f"hr_{v}", o["hr"], t["hr"], [o["lo"], o["hi"]], [t["lo"], t["hi"]])
    for c, t in zip(r["categories"], R["steps_categories"]):
        add(f"deaths per 1,000 person-years, {t['label']}", c["rate_per_1000py"], t["rate_per_1000py"])
    add("c_statistic_covariates", r["c_covariates"], R["c_statistic_covariates"]["value"])
    add("c_statistic_with_steps", r["c_with_steps"], R["c_statistic_with_steps"]["value"])
    return rows


def count(rows):
    return {k: dict(matched=sum(r["matched"] for r in rows if r["kind"] == k), of=sum(r["kind"] == k for r in rows)) for k in dict.fromkeys(r["kind"] for r in rows)}


def check3():
    """The saved rerun on real data, scored by the entry's rule. No data are read."""
    rows = score(load("results", "rerun_2005_2006.json")["main_2015"], load("source_ir.json"))
    for r in rows:
        if not r["matched"]:
            r["cause"] = CAUSES[WHY.get(r["value"], "half")]
    return dict(rule="a value with a 95% interval matches if each value lies inside the other's interval; one without, if it is within 5% (complete_module_protocol.md, section 2)",
                evidence="real public data, the source's own survey (one of its two cycles)", counts=count(rows), values=rows)


BUILT = ("pct_women", "mean_steps", "hr_8000", "hr_12000")


def virtual_cohort(I, src):
    a = assumptions({})
    P = people(I, src, a)
    os.makedirs(os.path.join(HERE, "synthetic"), exist_ok=True)
    P.drop(columns="ill_hidden").to_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), index=False, lineterminator="\n", float_format="%.10g")
    r = run.analyze(recorded(a, I, src))
    rows = score(r, src, BUILT)
    return dict(label="projected (synthetic people); not evidence", people=len(P), seed=1, counts=count(rows), values=rows, deaths=r["deaths"],
                inputs=dict(observed_in_the_paper=["share of women", "mean steps a day", "hazard ratio at 8,000 steps", "hazard ratio at 12,000 steps", "number of people"],
                            observed_in_public_files_by_DBbun=[k for k in I if k not in ("about", "n", "cell_minimum")],
                            assumed=["the covariates are unrelated to each other within an age group and step level", "the risk of death grows with age at a constant rate", "the risk follows the median of the days worn",
                                     "people entered evenly over four years", "nobody is lost to follow-up", "equal weights, no clustering", "income is not simulated"]))


def one(job):
    name, seed = job
    return name, seed, summary(assumptions({**SCENARIOS[name], "seed": seed}), load("inputs.json"), load("source_ir.json"))


def scenarios():
    jobs = [(k, s) for k in SCENARIOS for s in SEEDS]
    with ProcessPoolExecutor(min(6, max(1, (os.cpu_count() or 2) // 3))) as ex:
        got = list(ex.map(one, jobs, chunksize=2))
    out = {}
    for name in SCENARIOS:
        g = [r for k, _, r in got if k == name]

        def hr(key, lv):
            v = np.array([[r[key][lv][q] for q in ("hr", "lo", "hi")] for r in g])
            return dict(mean=round(float(np.exp(np.log(v[:, 0]).mean())), 3), lowest=round(float(v[:, 0].min()), 3), highest=round(float(v[:, 0].max()), 3), draws_interval_excludes_1=int(((v[:, 2] < 1) | (v[:, 1] > 1)).sum()))
        o = dict(changed=SCENARIOS[name], seeds=len(g), deaths_mean=round(float(np.mean([r["deaths"] for r in g])), 1), check2_failed_in=sum(not r["check2"] for r in g),
                 **{k: {lv: hr(k, lv) for lv in ("middle", "high")} for k in ("printed", "same_places") if k in g[0]})
        if "planted_group" in g[0]:
            q = [r["planted_group"] for r in g]
            o["planted_group"] = dict(group=q[0]["group"], n_mean=round(float(np.mean([x["n"] for x in q])), 0), hr_mean=round(float(np.exp(np.mean([np.log(x["hr"]) for x in q]))), 3),
                                      called={t: sum(x["label"] == t for x in q) for t in ("gap stated", "insufficient evidence", "consistent")})
        out[name] = o
    first = {s: r for k, s, r in got if k == "baseline"}
    same = max(abs(r["same_places"]["middle"]["hr"] - first[s]["printed"]["middle"]["hr"]) for k, s, r in got if k == "counts 30% fewer steps")
    z, e = out["no effect, nothing hidden"]["printed"]["middle"], out["entry errors"]
    must = {"30% fewer steps: at the same places the hazard ratio moves by less than 0.01 in every draw": bool(same < 0.01),
            "no effect: the average hazard ratio is between 0.90 and 1.10": bool(0.90 < z["mean"] < 1.10), "no effect: the interval excludes 1 in at most 3 of 20 draws": z["draws_interval_excludes_1"] <= 3,
            "entry errors: check 2 fails in every draw": e["check2_failed_in"] == e["seeds"],
            "every other scenario: check 2 passes in every draw (added after the first run)": all(o["check2_failed_in"] == 0 for k, o in out.items() if k != "entry errors")}
    return dict(label="projected (synthetic people); not evidence", people=N, scenarios=out, largest_move_at_the_same_places=round(float(same), 5), must_hold=must)


def main(argv):
    if argv[:1] == ["--measure"]:
        return dump(measure(argv[1]), "inputs.json")
    I, src = load("inputs.json"), load("source_ir.json")
    if argv[:1] in (["--all"], ["--people"]):
        c, v = check3(), virtual_cohort(I, src)
        dump(c, "results", "check3.json")
        dump(v, "results", "virtual_cohort.json")
        if argv[0] == "--people":
            return print("check 3, real data:", c["counts"], "| SYNTHETIC people:", v["counts"])
        s = scenarios()
        dump(s, "results", "scenarios.json")
        print("check 3, real data:", c["counts"], "| SYNTHETIC people:", v["counts"])
        for k, o in s["scenarios"].items():
            print(f"  {k}: {o['printed']['middle']} {o['printed']['high']['mean']} deaths {o['deaths_mean']} check2 failed {o['check2_failed_in']}", o.get("same_places", {}).get("middle", ""), o.get("planted_group", ""))
        return print("must hold:", s["must_hold"])
    ch = {}
    for i, t in enumerate(argv):
        if t == "--set":
            k, v = argv[i + 1].split("=", 1)
            try:
                v = json.loads(v)
            except ValueError:
                pass
            ch[k] = v
    print(json.dumps(run_companion(**ch), indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1:])
