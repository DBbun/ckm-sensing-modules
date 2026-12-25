"""Module 7 as an executable companion: synthetic people with a cuff and a mercury reading, and scenarios.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md, written before this code. Everything made here is SYNTHETIC: it shows that the code does
what the papers describe and how the measure could fail. It is never evidence about real people.

  measure   aggregates the papers do not report, from the public files (no cell under 30 people) -> inputs.json
  cohort    synthetic people in the layout of the survey files -> synthetic/SYNTHETIC_people.csv
  score     the module's real-data code, unchanged, on them; values built from and held out -> results/virtual_cohort.json
  scenarios five changed assumptions, seeds 1-20 -> results/scenarios.json

From other code:   import companion; companion.run_companion(readings=1)
Command line:      python -I bp_cuff/companion.py --set readings=1 --set margin=3
Make everything:   python -I bp_cuff/companion.py --all
Measure again:     python -I bp_cuff/companion.py --measure <nhanes_2017_dir>
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402

INPUTS = os.path.join(HERE, "inputs.json")
FIRST_ID = 9_000_001                       # far outside every NHANES number
N = 4477                                   # the companion report's sample
SEEDS = range(1, 21)
AGES = {"18-39": (18, 39), "40-59": (40, 59), "60+": (60, 80)}
CUFFS = {"Cuff adult": 3, "Cuff large": 4, "Cuff extra-large": 5}
RACES = {"Non-Hispanic White": 3, "Non-Hispanic Black": 4, "Non-Hispanic Asian": 6, "Hispanic": 1, "Other or multiracial": 7}
BMIS = {"BMI under 25": 22.5, "BMI 25-29.9": 27.0, "BMI 30+": 34.0}
SEXES = ("Men", "Women")
MIN_CELL = 30
# Ostchega et al., 2022, "Sample characteristics" (percent, weighted)
PAPER = {"age": {"18-39": 37.1, "40-59": 34.1, "60+": 28.8}, "women": 51.1,
         "race": {"Non-Hispanic White": 63.9, "Non-Hispanic Black": 11.0, "Non-Hispanic Asian": 5.5, "Hispanic": 14.7},
         "diabetes": 13.6, "PIR <1.3": 20.1, "High school or less": 39.0, "Visits 0-1": 33.0}
REGULAR_CUFF = {"Cuff adult": 0.0, "Cuff large": 4.8, "Cuff extra-large": 19.5}      # Ishigami et al., 2023 (PMID 37548984)
SCREEN_S, SCREEN_D = (60, 270), (10, 160)
DEFAULTS = dict(seed=1, n=N, readings=3, cuff="right size", typing_errors=0.0, range_check=False, missing=0.0,
                missing_if_high=0.0, extra_error=0.0, disagreement="in both methods", margin=run.MARGIN_MMHG)
SCENARIOS = {
    "baseline": {},
    "one reading instead of three": dict(readings=1),
    "regular cuff for everyone": dict(cuff="regular for everyone"),
    "typing errors kept": dict(typing_errors=0.01),
    "typing errors, range check on": dict(typing_errors=0.01, range_check=True),
    "missing when pressure is high": dict(missing=0.10, missing_if_high=0.30),
    "same error for everyone": dict(extra_error=-4.0),
}


def source():
    with open(os.path.join(HERE, "source_ir.json"), encoding="utf-8") as f:
        return json.load(f)


# ------------------------------------------------------------------ inputs measured in the public files
def measure(folder):
    """Aggregates the papers do not report, weighted, NHANES 2017-2018, people with 3 complete readings by both methods."""
    t = {f: run.read_xpt(os.path.join(folder, f + ".xpt")) for f in run.FILES}
    raw = t["DEMO_J"][["SEQN", "RIDSTATR", "RIDAGEYR", "WTMEC2YR"]]
    for f in ("BPX_J", "BPXO_J"):
        raw = raw.merge(t[f], on="SEQN", how="left")
    raw = raw[(raw["RIDSTATR"] == 2) & (raw["RIDAGEYR"] >= 18) & (raw["WTMEC2YR"] > 0)].reset_index(drop=True)
    x = run.from_tables(t).reset_index(drop=True)
    assert len(x) == len(raw) and np.array_equal(x["w"], raw["WTMEC2YR"])
    keep = ((x["ap_n"] >= 1) & (x["op_n"] >= 1) & ~x["pregnant"] & x["ap_complete3"] & x["op_complete3"] & x["cuff_grp"].notna()).values
    x, raw = x[keep].reset_index(drop=True), raw[keep].reset_index(drop=True)
    w = x["w"].values

    def mean_sd(v, m):
        ok = m & ~np.isnan(v)
        assert ok.sum() >= MIN_CELL
        mu = np.average(v[ok], weights=w[ok])
        return mu, np.sqrt(np.average((v[ok] - mu) ** 2, weights=w[ok]))

    def shares(cells, col, levels):
        """Share of each level within a cell; a cell with any level under 30 people is not used (returned as None)."""
        cnt = [int((cells & (x[col] == lv)).sum()) for lv in levels]
        if min(cnt) < MIN_CELL:
            return None
        tot = w[cells & x[col].isin(levels)].sum()
        return {lv: round(float(w[cells & (x[col] == lv)].sum() / tot), 4) for lv in levels}

    out = {"about": "Weighted aggregates measured by DBbun in the public NHANES 2017-2018 files because the papers do not report them. No cell under 30 people.",
           "n": len(x), "cell_minimum": MIN_CELL}
    rd = {}
    for name, cols in (("ap_s", [f"BPXSY{i}" for i in (1, 2, 3)]), ("ap_d", [f"BPXDI{i}" for i in (1, 2, 3)]),
                       ("op_s", [f"BPXOSY{i}" for i in (1, 2, 3)]), ("op_d", [f"BPXODI{i}" for i in (1, 2, 3)])):
        a = raw[cols].replace(0, np.nan).values
        ok = ~np.isnan(a).any(axis=1)
        rd[name] = round(float(np.sqrt(np.average(a[ok].var(axis=1, ddof=1), weights=w[ok]))), 2)
    out["sd_between_readings"] = rd
    pres = {}
    for ag in AGES:
        for sx in SEXES:
            m = ((x["age_grp"] == ag) & (x["sex"] == sx)).values
            ms, ss = mean_sd(x["ap_sbp"].values, m)
            md, sd = mean_sd(x["ap_dbp"].values, m)
            ok = m & x["ap_dbp"].notna().values
            r = np.average((x["ap_sbp"].values[ok] - ms) * (x["ap_dbp"].values[ok] - md), weights=w[ok]) / (ss * sd)
            pres[f"{ag}|{sx}"] = dict(n=int(m.sum()), sbp=round(ms, 1), sbp_sd=round(ss, 1), dbp=round(md, 1), dbp_sd=round(sd, 1), corr=round(float(r), 2))
    out["mercury_pressure_by_age_and_sex"] = pres
    out["treated_by_age"] = {ag: round(float(np.average(x["meds"][x["age_grp"] == ag], weights=w[(x["age_grp"] == ag).values])), 3) for ag in AGES}
    cuff = {}
    for sx in SEXES:
        cuff[f"{sx}|any"] = shares((x["sex"] == sx).values, "cuff_grp", list(CUFFS))
        for rc in RACES:
            v = shares(((x["sex"] == sx) & (x["race"] == rc)).values, "cuff_grp", list(CUFFS))
            if v:
                cuff[f"{sx}|{rc}"] = v
    for rc in RACES:
        v = shares((x["race"] == rc).values, "cuff_grp", list(CUFFS))
        if v:
            cuff[f"any|{rc}"] = v
    out["cuff_by_sex_and_race"] = cuff
    bm = {}
    for c in CUFFS:                                       # levels under 30 people are joined to the next one
        m, lv = (x["cuff_grp"] == c).values, list(BMIS)
        cnt = {b: int((m & (x["bmi_grp"] == b).values).sum()) for b in lv}
        use = [b for b in lv if cnt[b] >= MIN_CELL]
        tot = sum(w[m & (x["bmi_grp"] == b).values].sum() for b in use)
        bm[c] = {b: round(float(w[m & (x["bmi_grp"] == b).values].sum() / tot), 4) for b in use}
    out["bmi_by_cuff"] = bm
    dis = {}
    for c in CUFFS:
        res = {}
        for k in ("sbp", "dbp"):
            d = (x[f"ap_{k}"] - x[f"op_{k}"]).values
            v = sum(w[m].sum() * mean_sd(d, m)[1] ** 2 for m in (((x["cuff_grp"] == c) & (x["sex"] == sx)).values for sx in SEXES)) / w[(x["cuff_grp"] == c).values].sum()
            noise = (rd["ap_" + k[0]] ** 2 + rd["op_" + k[0]] ** 2) / 3
            res[k] = round(float(np.sqrt(max(v - noise, 0))), 2)
        dis[c] = res
    out["sd_of_disagreement_by_cuff"] = dis
    return out


# ------------------------------------------------------------------ the cohort
def cuff_shares(I, sx, rc):
    c = I["cuff_by_sex_and_race"]
    return c.get(f"{sx}|{rc}") or c.get(f"any|{rc}") or c[f"{sx}|any"]


def race_shares():
    r = dict(PAPER["race"])
    r["Other or multiracial"] = 100 - sum(r.values())
    return {k: v / 100 for k, v in r.items()}


def errors_by_sex_and_cuff(I, src, k):
    """Mercury minus automated, one number per sex and cuff size, added up from a sex part and a cuff part, so that the
    averages by sex and by cuff size come out as the companion report prints them (least squares, weighted by people)."""
    T = src["results"]["mean_difference_AP_minus_OP"][k]
    women, rs = PAPER["women"] / 100, race_shares()
    joint = {(sx, c): (women if sx == "Women" else 1 - women) * sum(rs[r] * cuff_shares(I, sx, r)[c] for r in RACES) for sx in SEXES for c in CUFFS}
    col = {**{sx: i for i, sx in enumerate(SEXES)}, **{c: 2 + i for i, c in enumerate(CUFFS)}}
    A, b = [], []
    for g in list(SEXES) + list(CUFFS):
        row, tot = np.zeros(5), sum(p for key, p in joint.items() if g in key)
        for (sx, c), p in joint.items():
            if g in (sx, c):
                row[col[sx]] += p / tot
                row[col[c]] += p / tot
        A.append(row)
        b.append(T[g][0])
    z = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
    return {(sx, c): float(z[col[sx]] + z[col[c]]) for sx in SEXES for c in CUFFS}


def draw(rng, shares, n):
    """Exactly the wanted shares (rounded), in random order."""
    k = list(shares)
    p = np.array([shares[i] for i in k], float)
    cut = np.round(np.cumsum(p / p.sum()) * n).astype(int)
    return rng.permutation(np.array(k, dtype=object)[np.searchsorted(cut, np.arange(n), side="right")])


def people(I, src, a):
    """One row per synthetic person: traits, usual pressure, and three readings by each method."""
    n, rng = a["n"], np.random.default_rng(a["seed"])
    P = pd.DataFrame(dict(synthetic=1, id=np.arange(FIRST_ID, FIRST_ID + n)))
    P["age_group"], P["race"] = draw(rng, PAPER["age"], n), draw(rng, race_shares(), n)
    P["sex"] = draw(rng, {"Men": 100 - PAPER["women"], "Women": PAPER["women"]}, n)
    lo = P["age_group"].map(lambda g: AGES[g][0]).values
    hi = P["age_group"].map(lambda g: AGES[g][1]).values
    P["age"] = rng.integers(lo, hi + 1)
    P["cuff"], P["bmi"], P["treated"] = "", 0.0, False
    for (sx, rc), idx in P.groupby(["sex", "race"]).groups.items():
        P.loc[idx, "cuff"] = draw(rng, cuff_shares(I, sx, rc), len(idx))
    for c, idx in P.groupby("cuff").groups.items():
        P.loc[idx, "bmi"] = np.array([BMIS[b] for b in draw(rng, I["bmi_by_cuff"][c], len(idx))])
    for g, idx in P.groupby("age_group").groups.items():
        s = I["treated_by_age"][g]
        P.loc[idx, "treated"] = draw(rng, {True: s, False: 1 - s}, len(idx)).astype(bool)
    half = lambda s, x, y, z: {x: s, y: (100 - s) / 2, z: (100 - s) / 2}
    P["diabetes"] = draw(rng, {True: PAPER["diabetes"], False: 100 - PAPER["diabetes"]}, n).astype(bool)
    P["income_ratio"] = draw(rng, half(PAPER["PIR <1.3"], 0.9, 2.4, 4.5), n).astype(float)
    P["education"] = draw(rng, half(PAPER["High school or less"], 3, 4, 5), n).astype(int)
    P["visits"] = draw(rng, half(PAPER["Visits 0-1"], 1, 2, 4), n).astype(int)

    rd, press = I["sd_between_readings"], I["mercury_pressure_by_age_and_sex"]
    g = [press[f"{ag}|{sx}"] for ag, sx in zip(P["age_group"], P["sex"])]
    v = lambda k: np.array([q[k] for q in g], float)
    # A person's two methods disagree by more than reading noise. First version: all of it sat in the cuff ("in the cuff
    # only"), which made cuff readings spread more than mercury ones. In the public files both spread the same, so by
    # default half of its variance now sits in each method (changed after the first score; see results/virtual_cohort.json).
    if a["disagreement"] not in ("in both methods", "in the cuff only"):
        raise ValueError("disagreement must be 'in both methods' or 'in the cuff only'")
    half_ = 0.5 if a["disagreement"] == "in both methods" else 0.0
    dis = {k: np.array([I["sd_of_disagreement_by_cuff"][c][k] for c in P["cuff"]]) for k in ("sbp", "dbp")}
    z = rng.standard_normal((n, 2))
    usual_s = v("sbp") + np.sqrt(np.maximum(v("sbp_sd") ** 2 - rd["ap_s"] ** 2 / 3 - half_ * dis["sbp"] ** 2, 1)) * z[:, 0]
    usual_d = v("dbp") + np.sqrt(np.maximum(v("dbp_sd") ** 2 - rd["ap_d"] ** 2 / 3 - half_ * dis["dbp"] ** 2, 1)) * (v("corr") * z[:, 0] + np.sqrt(1 - v("corr") ** 2) * z[:, 1])
    e = rng.standard_normal((n, 2))
    err = {}
    for j, k in enumerate(("sbp", "dbp")):
        b = errors_by_sex_and_cuff(I, src, k)
        err[k] = np.array([b[(sx, c)] for sx, c in zip(P["sex"], P["cuff"])]) + np.sqrt(1 - half_) * dis[k] * e[:, j]
    own = np.random.default_rng(30_000 + a["seed"]).standard_normal((n, 2)) * np.sqrt(half_)
    merc_s, merc_d = usual_s + own[:, 0] * dis["sbp"], usual_d + own[:, 1] * dis["dbp"]
    r = rng.standard_normal((n, 4, 3))
    for i in range(3):                                       # mercury is read to 2 mm Hg, the automated cuff to 1
        P[f"mercury_sys{i + 1}"] = 2 * np.round((merc_s + rd["ap_s"] * r[:, 0, i]) / 2)
        P[f"mercury_dia{i + 1}"] = 2 * np.round((merc_d + rd["ap_d"] * r[:, 1, i]) / 2)
        P[f"cuff_sys{i + 1}"] = np.round(usual_s - err["sbp"] + rd["op_s"] * r[:, 2, i])
        P[f"cuff_dia{i + 1}"] = np.round(usual_d - err["dbp"] + rd["op_d"] * r[:, 3, i])
    return P


def change(P, a):
    """The changed assumptions. Random draws are separate from the cohort's, so every scenario has the same people."""
    P, rng = P.copy(), np.random.default_rng(10_000 + a["seed"])
    cs, cd = [f"cuff_sys{i}" for i in (1, 2, 3)], [f"cuff_dia{i}" for i in (1, 2, 3)]
    u_typo, digit, u_miss = rng.random((len(P), 3)), rng.integers(0, 10, (len(P), 3)), rng.random(len(P))
    if a["cuff"] == "regular for everyone":
        P[cs] = P[cs].add(P["cuff"].map(REGULAR_CUFF).values, axis=0)
    elif a["cuff"] != "right size":
        raise ValueError("cuff must be 'right size' or 'regular for everyone'")
    P[cs] = P[cs] + a["extra_error"]
    if a["missing"] or a["missing_if_high"]:
        high = P[cs].mean(axis=1) >= 140
        P.loc[u_miss < np.where(high, a["missing_if_high"], a["missing"]), cs + cd] = np.nan
    if a["typing_errors"]:
        S = P[cs].values
        P[cs] = np.where(u_typo < a["typing_errors"], 10 * S + digit, S)
    if a["range_check"]:
        S, Dv = P[cs].values, P[cd].values
        bad = ~((S >= SCREEN_S[0]) & (S <= SCREEN_S[1]) & (Dv >= SCREEN_D[0]) & (Dv <= SCREEN_D[1]))
        P[cs], P[cd] = np.where(bad, np.nan, S), np.where(bad, np.nan, Dv)
    if a["readings"] not in (1, 2, 3):
        raise ValueError("readings must be 1, 2 or 3")
    return P


def survey_tables(P, seed):
    """The layout of the public files, so the module's real-data code runs on synthetic people without a change."""
    n, rng = len(P), np.random.default_rng(20_000 + seed)
    i = dict(SEQN=P["id"].values)
    f = lambda d: pd.DataFrame({**i, **d})
    pick = lambda c, yes, no: np.where(P[c], yes, no)
    return {
        "DEMO_J": f(dict(RIDSTATR=2, RIDAGEYR=P["age"].values, WTMEC2YR=1.0, SDMVSTRA=rng.integers(1, 16, n), SDMVPSU=rng.integers(1, 3, n),
                         RIAGENDR=np.where(P["sex"] == "Men", 1, 2), RIDRETH3=P["race"].map(RACES).values, INDFMPIR=P["income_ratio"].values,
                         DMDEDUC2=np.where(P["age"] >= 20, P["education"], np.nan), RIDEXPRG=np.nan)),
        "BPX_J": f(dict(BPACSZ=P["cuff"].map(CUFFS).values, **{f"BPXSY{k}": P[f"mercury_sys{k}"].values for k in (1, 2, 3)}, BPXSY4=np.nan,
                        **{f"BPXDI{k}": P[f"mercury_dia{k}"].values for k in (1, 2, 3)}, BPXDI4=np.nan)),
        "BPXO_J": f({"BPAOCSZ": P["cuff"].map(CUFFS).values, **{f"BPXOSY{k}": P[f"cuff_sys{k}"].values for k in (1, 2, 3)}, **{f"BPXODI{k}": P[f"cuff_dia{k}"].values for k in (1, 2, 3)}}),
        "BPQ_J": f(dict(BPQ050A=pick("treated", 1, 2))), "BMX_J": f(dict(BMXBMI=P["bmi"].values, BMXARMC=np.nan)), "DIQ_J": f(dict(DIQ010=pick("diabetes", 1, 2))),
        "GHB_J": f(dict(LBXGH=pick("diabetes", 7.0, 5.4))), "HUQ_J": f(dict(HUQ051=P["visits"].values))}


def assumptions(changes):
    bad = set(changes) - set(DEFAULTS)
    if bad:
        raise ValueError(f"unknown assumption: {sorted(bad)}; known: {sorted(DEFAULTS)}")
    return {**DEFAULTS, **changes}


def analyzed(a, I, src, P=None):
    x = run.from_tables(survey_tables(change(people(I, src, a) if P is None else P, a), a["seed"]))
    if a["readings"] < 3:                                    # the first one or two readings of each method
        Q = change(people(I, src, a) if P is None else P, a)
        for p, m in (("ap", "mercury"), ("op", "cuff")):
            for k, short in (("sbp", "sys"), ("dbp", "dia")):
                x[f"{p}_{k}"] = Q[[f"{m}_{short}{i + 1}" for i in range(a["readings"])]].mean(axis=1).values
        x = run.add_groups(x)
    return run.analyze(x, src, margin=a["margin"])


def summary(o):
    md, t = o["mean_difference"]["Overall"], o["agreement"]["Total"]["st2"]
    return dict(mean_difference=md["sbp"]["est"], stage2_mercury=o["prevalence"]["stage2"]["AP"]["est"], stage2_cuff=o["prevalence"]["stage2"]["OP"]["est"],
                high_people_missed_pct=round(100 - t["sens"], 1), called_high_wrongly_pct=round(100 - t["spec"], 1),
                check2=next(c["result"] for c in o["checks"] if c["check"].startswith("2 ")))


def run_companion(**changes):
    """The module on synthetic people under changed assumptions. Every number returned is a projection, not evidence."""
    a = assumptions(changes)
    with open(INPUTS, encoding="utf-8") as f:
        o = analyzed(a, json.load(f), source())
    return dict(label="projected (synthetic people)", assumptions=a, **summary(o), overall_second_label=o["mean_difference"]["Overall"]["reference_label"],
                groups=[dict(group=g["group"], n=g["n"], difference=g["sbp"]["est"], ci=[g["sbp"]["lo"], g["sbp"]["hi"]], check5=g["label"],
                             second_label=g["reference_label"]) for g in o["check5"] if "sbp" in g])


# ------------------------------------------------------------------ level 1: scored against the papers
def score(o, src):
    R, rows = src["results"], []

    def add(kind, what, e, s, lo, hi):
        rows.append(dict(kind=kind, what=what, synthetic=[e["est"], e["lo"], e["hi"]], paper=[s, round(lo, 2), round(hi, 2)],
                         matched=bool(lo <= e["est"] <= hi and e["lo"] <= s <= e["hi"])))
    groups = {"Overall": o["mean_difference"]["Overall"], **{g["group"]: g for g in o["check5"]}}
    for k in ("sbp", "dbp"):
        for g, (m, se) in R["mean_difference_AP_minus_OP"][k].items():
            built = g == "Overall" or g in SEXES or g in CUFFS
            add("built from" if built else "held out", f"mean difference {k}, {g}", groups[g][k], m, m - 1.96 * se, m + 1.96 * se)
    for g, v in R["agreement_table3"]["value"].items():
        for j, k in enumerate(("htn", "st2")):
            add("held out", f"kappa {k}, {g}", o["agreement"][g][k]["kappa"], *v[j][2:])
    for lab, key in (("hypertension", "hypertension_age_adjusted"), ("stage2", "stage2_age_adjusted")):
        for p in ("AP", "OP", "ratio_OP_AP"):
            add("held out", f"{lab} {p}", o["prevalence"][lab][p], *R[key]["value"][p])
    add("held out", "stage2 ratio, 60+", o["prevalence"]["stage2_age60plus"]["ratio_OP_AP"], *R["stage2_age60plus"]["value"]["ratio_OP_AP"])
    return rows


def counts(rows):
    return {k: dict(matched=sum(r["matched"] for r in rows if r["kind"] == k), of=sum(r["kind"] == k for r in rows)) for k in ("built from", "held out")}


def provenance(I, src):
    """Every input of the cohort: observed (in a paper, or measured in the public files), or assumed."""
    L = [dict(label="observed", what=f"share, {k}", value=v, basis="Ostchega et al., 2022, sample characteristics (%)")
         for k, v in {**PAPER["age"], "women": PAPER["women"], **PAPER["race"], "diabetes": PAPER["diabetes"], "income ratio under 1.3": PAPER["PIR <1.3"],
                      "high school or less": PAPER["High school or less"], "0-1 healthcare visits": PAPER["Visits 0-1"]}.items()]
    for k in ("sbp", "dbp"):
        for g in ("Overall",) + SEXES + tuple(CUFFS):
            L.append(dict(label="observed", what=f"mercury minus automated, {k}, {g}", value=src["results"]["mean_difference_AP_minus_OP"][k][g][0], basis="Ostchega et al., 2021, Tables C and D (mm Hg)"))
    for k, v in I.items():
        if k not in ("about", "n", "cell_minimum"):
            L.append(dict(label="observed", what=k.replace("_", " "), value="see inputs.json", basis="measured by DBbun in the public NHANES 2017-2018 files"))
    L.append(dict(label="observed", what="effect of a regular cuff (scenario only)", value=REGULAR_CUFF, basis="Ishigami et al., 2023 (mm Hg)"))
    for w, v in (("shape of pressure, reading spread and disagreement", "normal"), ("age, sex, race", "independent of each other"),
                 ("diabetes, income, education, visits", "unrelated to pressure within an age and sex group"), ("error by sex and by cuff size", "the two parts add up"), ("cuff size", "the same for both devices; the paper gives the error by mercury cuff size, so it is too small for the automated extra-large cuff (automated_cuff_protocol.md)"), ("disagreement between the methods", "half of its variance in each (both have the same spread in the public files)"),
                 ("the other income, education and visit levels", "split evenly; the paper reports only one level of each"), ("typing errors, missing readings, extra error", "the values named in each scenario")):
        L.append(dict(label="assumed", what=w, value=v, basis="not reported"))
    return L


def dump(o, *path):
    p = os.path.join(HERE, *path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1)


def one_seed(s):
    """Every scenario for one random draw. The same people in all of them."""
    with open(INPUTS, encoding="utf-8") as f:
        I = json.load(f)
    src = source()
    P = people(I, src, assumptions(dict(seed=s)))
    O = {name: analyzed(assumptions(dict(seed=s, **ch)), I, src, P) for name, ch in SCENARIOS.items()}
    first = score(analyzed(assumptions(dict(seed=s, disagreement="in the cuff only")), I, src), src) if s == 1 else None
    return dict(people=P if s == 1 else None, first=first, rows=score(O["baseline"], src),
                scenarios={k: dict(numbers=summary(o), l5={g["group"]: g["label"] for g in o["check5"]}, l2={g["group"]: g["reference_label"] for g in o["check5"]}) for k, o in O.items()})


def make_all():
    with ProcessPoolExecutor(max_workers=min(6, max(1, (os.cpu_count() or 2) // 2))) as pool:
        runs = list(pool.map(one_seed, SEEDS))
    with open(INPUTS, encoding="utf-8") as f:
        I = json.load(f)
    rows, first, spread = runs[0]["rows"], runs[0]["first"], [counts(r["rows"]) for r in runs]
    os.makedirs(os.path.join(HERE, "synthetic"), exist_ok=True)
    runs[0]["people"].to_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), index=False, lineterminator="\n")
    dump(dict(label="SYNTHETIC people; level 1, reproduction. Not evidence about real people.", people=N, seed=1,
              first_score=counts(first), first_score_note="The score under the rules written in advance. All of the disagreement between methods sat in the cuff.",
              counts=counts(rows), counts_note="After one change, made because the first score was low: the disagreement is shared by both methods, since both have the same spread in the public files. Not a blind score.",
              spread_over_20_seeds={k: [min(c[k]["matched"] for c in spread), max(c[k]["matched"] for c in spread)] for k in ("built from", "held out")},
              values=rows, inputs=provenance(I, source())), "results", "virtual_cohort.json")
    out = {}
    for name, ch in SCENARIOS.items():
        R = [r["scenarios"][name] for r in runs]
        S = [r["numbers"] for r in R]
        mean = lambda key, t: round(float(np.mean([sum(v == t for v in r[key].values()) for r in R])), 1)
        out[name] = dict(changed=ch, **{k: dict(mean=round(float(np.mean([q[k] for q in S])), 1), low=min(q[k] for q in S), high=max(q[k] for q in S)) for k in S[0] if k != "check2"},
                         check2_failed_in=sum(q["check2"] == "FAIL" for q in S), seeds=len(S), labels_seed1={g: [R[0]["l5"][g], R[0]["l2"][g]] for g in R[0]["l5"]},
                         check5_labels_changed=sum(r["scenarios"][name]["l5"][g] != t for r in runs for g, t in r["scenarios"]["baseline"]["l5"].items()),
                         second_label_off_mean=mean("l2", "off the reference"), second_label_close_mean=mean("l2", "close to the reference"))
    dump(dict(label="SYNTHETIC people; level 2, stress tests. Every number is a projection under the stated change, not evidence.", people=N, scenarios=out), "results", "scenarios.json")
    return rows, out


def main(argv):
    if argv[:1] == ["--measure"]:
        dump(measure(argv[1]), "inputs.json")
        print("wrote inputs.json (aggregates, no cell under 30 people)")
    elif argv[:1] == ["--all"]:
        rows, out = make_all()
        print("SYNTHETIC. Level 1:", counts(rows))
        for k, v in out.items():
            print(f"  {k}: difference {v['mean_difference']['mean']}, stage 2 by cuff {v['stage2_cuff']['mean']}%, missed {v['high_people_missed_pct']['mean']}%, "
                  f"called high wrongly {v['called_high_wrongly_pct']['mean']}%, check 2 failed in {v['check2_failed_in']}/20, check 5 labels changed {v['check5_labels_changed']}, "
                  f"second label close/off {v['second_label_close_mean']}/{v['second_label_off_mean']}")
    else:
        ch = {}
        for a in [argv[i + 1] for i, k in enumerate(argv) if k == "--set"]:
            k, v = a.split("=", 1)
            if k not in DEFAULTS:
                raise SystemExit(f"unknown assumption: {k}; known: {', '.join(DEFAULTS)}")
            t = type(DEFAULTS[k])
            ch[k] = v.lower() in ("1", "true", "yes") if t is bool else t(v)
        print(json.dumps(run_companion(**ch), indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
