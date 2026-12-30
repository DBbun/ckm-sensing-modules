"""An AI-ready dataset for the cuff module, made from NHANES 2017-2018 public files. Rules, written first: protocol.md.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. No model is called.
Run:  python -I -X utf8 ai_ready/ai_ready.py test                              (synthetic people)
      python -I -X utf8 ai_ready/ai_ready.py build <nhanes_2017> <output folder outside the repository>
"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
VERSION = "1.0.0"
SUPPRESS, MIN_N = 11, 30


def load_module(name):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, "..", "bp_cuff", name + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


bp = load_module("bp")
FILES = ["DEMO_J", "BPX_J", "BPXO_J", "BPQ_J", "BMX_J", "DIQ_J", "GHB_J", "HUQ_J"]
RACE = {1: "Mexican American", 2: "Other Hispanic", 3: "Non-Hispanic White", 4: "Non-Hispanic Black", 6: "Non-Hispanic Asian", 7: "Other or multiracial"}
RACEETH = {1: "Hispanic, Latino, or Spanish", 2: "Hispanic, Latino, or Spanish", 3: "White", 4: "Black or African American", 6: "Asian or Asian American"}
EDU = {1: "Less than 9th grade", 2: "9th to 11th grade, or 12th without a diploma", 3: "High school graduate or GED", 4: "Some college or associate degree", 5: "College graduate or above"}
EDU_CORE = {2: "Secondary/High School/Upper Secondary Education (grades 9th through 11th) without a High School diploma"}
VISITS = {0: "0", 1: "1", 2: "2-3", 3: "4-5", 4: "6-7", 5: "8-9", 6: "10-12", 7: "13-15", 8: "16 or more"}
M_CUFF, A_CUFF = {2: "child", 3: "adult", 4: "large", 5: "thigh"}, {2: "small", 3: "regular", 4: "large", 5: "extra-large"}
MAY_BE_LOGGED = ("bmi_kg_m2", "arm_circumference_cm", "hba1c_percent", "income_to_poverty_ratio", "mercury_systolic_mean_mm_hg", "automated_systolic_mean_mm_hg")
YN = {1: "yes", 2: "no"}
M_DEVICE, A_DEVICE = "Mercury sphygmomanometer, read by a physician", "Omron HEM-907XL, run by a health technician"
REASONS = {
    "refused": "The person refused", "do_not_know": "The person did not know", "not_asked_under_20": "Asked from age 20 on",
    "does_not_apply_men": "Women only", "not_released_outside_20_44": "The public file gives it for ages 20 to 44 only", "cannot_tell": "The survey could not tell",
    "not_asked_never_told_high_bp": "Asked only of people told that they have high blood pressure", "not_asked_never_told_to_take_medicine": "Asked only of people told to take medicine",
    "not_asked_earlier_answer_unknown": "Not asked, because an earlier answer was unknown", "not_reported": "Empty in the public file, no reason given",
    "no_body_measures_exam": "No body measures exam", "partial_body_measures_exam": "Only part of the body measures exam was done", "could_not_obtain": "The survey marks: could not obtain",
    "exam_refused": "Blood pressure exam: refused", "exam_no_time": "Blood pressure exam: no time", "exam_other_reason": "Blood pressure exam: other reason",
    "not_in_file": "The person is not in this file", "reading_not_obtained": "Other readings by this method exist, this one does not",
    "extra_reading_not_needed": "A fourth reading is tried only if an earlier one failed", "no_fifth_sound": "Recorded as 0: the sounds never stopped, so there is no diastolic value",
    "one_method_missing": "Needs a value from both methods", "not_in_main_sample": "Only for people in the main sample", "no_single_core_answer": "The survey's answer covers several answers of the core element, or none",
}


def read(folder):
    out = {}
    for f in FILES:
        x = pd.read_sas(os.path.join(folder, f + ".xpt"), format="xport")
        c = x.select_dtypes("number").columns
        x[c] = x[c].mask(x[c].abs() < 1e-10, 0.0)
        out[f] = x
    return out


def first(*pairs):
    """The first reason that applies to each person."""
    return np.select([np.asarray(c, bool) for c, _ in pairs], [r for _, r in pairs], default="")


def make(t):
    d = t["DEMO_J"]
    for f in FILES[1:]:
        d = d.merge(t[f].assign(**{"in_" + f: True}), on="SEQN", how="left")
    d = d[(d["RIDSTATR"] == 2) & (d["RIDAGEYR"] >= 18) & (d["WTMEC2YR"] > 0)].sort_values("SEQN").reset_index(drop=True)
    p, why = pd.DataFrame(index=d.index), {}

    def put(name, value, reason=None):
        v = pd.Series(value, index=d.index)
        p[name] = v
        if reason is not None:
            why[name] = np.where(v.isna(), reason, "")
            p[name + "_missing_reason"] = why[name]
    g = lambda c: d[c]
    put("person_id", g("SEQN").astype(int))
    put("dataset_version", VERSION)
    put("survey_weight", g("WTMEC2YR"))
    put("survey_stratum", g("SDMVSTRA").astype(int))
    put("survey_unit", g("SDMVPSU").astype(int))

    # readings: one row for each
    status = first((g("PEASCCT1") == 2, "exam_refused"), (g("PEASCCT1") == 3, "exam_no_time"), (g("PEASCCT1") == 4, "exam_other_reason"), (g("in_BPX_J").isna(), "not_in_file"), (np.ones(len(d)), "not_reported"))
    a_status = first((g("in_BPXO_J").isna(), "not_in_file"), (np.ones(len(d)), "not_reported"))
    rows, S = [], {}
    for method, sy, di, k, st, dev in (("mercury", "BPXSY", "BPXDI", 4, status, M_DEVICE), ("automated", "BPXOSY", "BPXODI", 3, a_status, A_DEVICE)):
        s, z = d[[f"{sy}{i}" for i in range(1, k + 1)]].to_numpy(float), d[[f"{di}{i}" for i in range(1, k + 1)]].to_numpy(float)
        some, three = (~np.isnan(s)).any(1), (~np.isnan(s[:, :3])).all(1)
        for i in range(k):
            rs = np.where(~np.isnan(s[:, i]), "", np.where((i == 3) & three, "extra_reading_not_needed", np.where(some, "reading_not_obtained", st)))
            zero = z[:, i] == 0
            rows.append(pd.DataFrame({"person_id": p["person_id"], "dataset_version": VERSION, "method": method, "device": dev, "reading_number": i + 1,
                                      "systolic_mm_hg": s[:, i], "systolic_mm_hg_missing_reason": rs, "diastolic_mm_hg": np.where(zero, np.nan, z[:, i]),
                                      "diastolic_mm_hg_missing_reason": np.where(zero, "no_fifth_sound", np.where(np.isnan(z[:, i]), rs, ""))}))
        ms, md, n = bp.mean_reading(s, z)
        z0 = np.where(z == 0, np.nan, z)
        S[method] = dict(s=ms, d=md, n=n, three=((~np.isnan(s)).sum(1) >= 3) & ((~np.isnan(z0)).sum(1) >= 3), st=st)
    r = pd.concat(rows).sort_values(["person_id", "method", "reading_number"], ascending=[True, False, True]).reset_index(drop=True)
    M, A = S["mercury"], S["automated"]

    preg = (g("RIDEXPRG") == 1).to_numpy()
    primary = (M["n"] >= 1) & (A["n"] >= 1)
    main = primary & ~preg & M["three"] & A["three"]
    put("in_primary_sample", primary.astype(int))
    put("in_main_sample", main.astype(int))
    # whole sampling units: 18 train, 6 validation, 6 test
    units = p["survey_stratum"] * 10 + p["survey_unit"]
    u = np.sort(units.unique())
    order = np.random.default_rng(20261230).permutation(u)
    a, b = round(.6 * len(u)), round(.8 * len(u))
    put("split", units.map({**{k: "train" for k in order[:a]}, **{k: "validation" for k in order[a:b]}, **{k: "test" for k in order[b:]}}))

    put("age", g("RIDAGEYR").astype(int))
    put("ageunit", "Years")
    put("age_topcoded_flag", (g("RIDAGEYR") >= 80).astype(int))
    put("sex", g("RIAGENDR").map({1: "male", 2: "female"}))
    put("sexatbirth", g("RIAGENDR").map({1: "Male", 2: "Female"}))
    put("race_hispanic_origin", g("RIDRETH3").map(RACE))
    put("raceeth", g("RIDRETH3").map(RACEETH), "no_single_core_answer")
    e = g("DMDEDUC2")
    e_why = first((g("RIDAGEYR") < 20, "not_asked_under_20"), (e == 7, "refused"), (e == 9, "do_not_know"), (e.isna(), "not_reported"), (np.ones(len(d)), "no_single_core_answer"))
    put("education_survey", e.map(EDU), e_why)
    put("education", e.map(EDU_CORE), e_why)
    put("income_to_poverty_ratio", g("INDFMPIR"), "not_reported")
    put("income_topcoded_flag", (g("INDFMPIR") >= 5).astype(int))
    v = g("HUQ051")
    put("care_visits_past_year", v.map(VISITS), first((v == 77, "refused"), (v == 99, "do_not_know"), (np.ones(len(d)), "not_reported")))
    q = g("RIDEXPRG")
    put("pregnant", q.map(YN), first((g("RIAGENDR") == 1, "does_not_apply_men"), (q == 3, "cannot_tell"), (np.ones(len(d)), "not_released_outside_20_44")))
    body = first((g("BMDSTATS") == 4, "no_body_measures_exam"), (g("BMDSTATS").isin([2, 3]), "partial_body_measures_exam"), (np.ones(len(d)), "not_reported"))
    put("bmi_kg_m2", g("BMXBMI"), body)
    put("arm_circumference_cm", g("BMXARMC"), np.where(g("BMIARMC") == 1, "could_not_obtain", body))
    h, m0, m1 = g("BPQ020"), g("BPQ040A"), g("BPQ050A")
    unknown = lambda x: first((x == 7, "refused"), (x == 9, "do_not_know"), (np.ones(len(d)), "not_reported"))
    put("told_high_bp", h.map(YN), unknown(h))
    put("takes_bp_medicine", m1.map(YN), first((h == 2, "not_asked_never_told_high_bp"), (h.isna() | h.isin([7, 9]), "not_asked_earlier_answer_unknown"), (m0 == 2, "not_asked_never_told_to_take_medicine"),
                                               (m0.isin([7, 9]), "not_asked_earlier_answer_unknown"), (m1 == 7, "refused"), (m1 == 9, "do_not_know"), (np.ones(len(d)), "not_reported")))
    put("told_diabetes", g("DIQ010").map({1: "yes", 2: "no", 3: "borderline"}), unknown(g("DIQ010")))
    put("hba1c_percent", g("LBXGH"), np.where(g("in_GHB_J").isna(), "not_in_file", "not_reported"))

    for nm, o, cuff, sizes in (("mercury", M, "BPACSZ", M_CUFF), ("automated", A, "BPAOCSZ", A_CUFF)):
        none = np.where(o["n"] > 0, "not_reported", o["st"])
        put(f"{nm}_device", M_DEVICE if nm == "mercury" else A_DEVICE)
        put(f"{nm}_cuff_size", g(cuff).map(sizes), none)
        put(f"{nm}_readings_used", o["n"])
        put(f"{nm}_systolic_mean_mm_hg", o["s"], none)
        put(f"{nm}_diastolic_mean_mm_hg", o["d"], np.where(o["n"] > 0, "no_fifth_sound", o["st"]))
    put("systolic_difference_mm_hg", M["s"] - A["s"], "one_method_missing")
    put("diastolic_difference_mm_hg", M["d"] - A["d"], "one_method_missing")
    mins = g("BPAOMNTS")
    put("minutes_between_methods", mins, first((~primary, "one_method_missing"), (np.ones(len(d)), "not_reported")))
    put("over_a_day_apart_flag", (mins.abs() > 1440).astype(int))
    put("arm_beyond_mercury_cuff_flag", (g("BMXARMC") >= 48).astype(int))
    lim = lambda s_, d_: (pd.Series(s_).notna() & ~pd.Series(s_).between(60, 270)) | (pd.Series(d_).notna() & ~pd.Series(d_).between(10, 160))
    put("mean_out_of_range_flag", (lim(M["s"], M["d"]) | lim(A["s"], A["d"])).astype(int).to_numpy())
    put("any_value_filled_in_flag", 0)

    # second weight: people with complete readings stand for the others like them
    ag = pd.cut(p["age"], [17, 39, 59, 200], labels=["18-39", "40-59", "60+"]).astype(str)
    big = g("RIDRETH3").replace({2: 1}).astype(int).astype(str)
    small = p["sex"] + "|" + ag
    cell = small + "|" + big
    n = pd.Series(main).groupby(cell).transform("sum")
    cell = cell.where(n >= MIN_N, small + "|joined")
    ok = ~preg
    w = p["survey_weight"]
    f = w.where(ok, 0).groupby(cell).transform("sum") / w.where(main, 0).groupby(cell).transform("sum")
    put("survey_weight_for_missing", (w * f).where(main), "not_in_main_sample")
    p.attrs["cells"] = dict(cell=cell, eligible=ok)

    # log versions
    logs = {}
    for c in MAY_BE_LOGGED:
        logs[c] = float(p[c].skew())
        if logs[c] > 1 and (p[c].dropna() > 0).all():
            put("log_" + c, np.log(p[c]), why[c])
    p.attrs["skewness"] = logs
    return p, r


# ---------- dictionary ----------
SRC = {  # field: (meaning, how it was made)
    "person_id": ("Survey participant number", "SEQN; public, not a name or address"), "dataset_version": ("Version of this dataset", "set by the code"),
    "survey_weight": ("Number of US adults this person stands for", "WTMEC2YR"), "survey_stratum": ("Sampling stratum", "SDMVSTRA"), "survey_unit": ("Sampling unit in the stratum", "SDMVPSU"),
    "survey_weight_for_missing": ("Survey weight that also makes up for adults without complete readings", "survey_weight times (all / complete) in the same sex, age group and race and ethnicity"),
    "in_primary_sample": ("At least one reading by each method", "readings_used of both methods"), "in_main_sample": ("Three complete readings by each method, not known to be pregnant", "readings, pregnant"),
    "split": ("Part for training, validation or test", "whole sampling units, fixed random order"),
    "age": ("Age. SCHARE core element Age", "RIDAGEYR; 80 means 80 or over"), "ageunit": ("SCHARE core element Age Units", "always Years"), "age_topcoded_flag": ("Age is 80 or over", "RIDAGEYR"),
    "sex": ("Sex, as asked in the survey", "RIAGENDR"), "sexatbirth": ("SCHARE core element Sex at Birth. Partial match: the survey did not ask about birth", "RIAGENDR"),
    "race_hispanic_origin": ("Race and Hispanic origin, the survey's six groups", "RIDRETH3"), "raceeth": ("SCHARE core element Race/Ethnicity. Partial match: one answer only", "RIDRETH3"),
    "education_survey": ("Highest education, the survey's five answers", "DMDEDUC2"), "education": ("SCHARE core element Education, only where one answer fits", "DMDEDUC2"),
    "income_to_poverty_ratio": ("Family income divided by the poverty line", "INDFMPIR; 5 means 5 or more"), "income_topcoded_flag": ("Ratio is 5 or more", "INDFMPIR"),
    "care_visits_past_year": ("Health care visits in the past year", "HUQ051"), "pregnant": ("Pregnant at the exam", "RIDEXPRG"), "bmi_kg_m2": ("Body mass index", "BMXBMI"),
    "arm_circumference_cm": ("Upper arm circumference", "BMXARMC"), "told_high_bp": ("Ever told of high blood pressure", "BPQ020"), "takes_bp_medicine": ("Now takes prescribed medicine for high blood pressure", "BPQ050A"),
    "told_diabetes": ("Ever told of diabetes", "DIQ010"), "hba1c_percent": ("HbA1c", "LBXGH"), "systolic_difference_mm_hg": ("Systolic, mercury minus automated", "the two means"),
    "diastolic_difference_mm_hg": ("Diastolic, mercury minus automated", "the two means"), "minutes_between_methods": ("Minutes between the two methods", "BPAOMNTS"),
    "over_a_day_apart_flag": ("Methods more than 24 hours apart", "minutes_between_methods"), "arm_beyond_mercury_cuff_flag": ("Arm of 48 cm or more, beyond the largest mercury cuff", "arm_circumference_cm"),
    "mean_out_of_range_flag": ("A mean outside 60-270 (systolic) or 10-160 (diastolic); kept", "the four means"), "any_value_filled_in_flag": ("A value was filled in; always 0", "set by the code"),
    "method": ("Which method", "file BPX_J or BPXO_J"), "device": ("Device and who used it", "NHANES documentation"), "reading_number": ("Order of the reading", "variable name"),
    "systolic_mm_hg": ("Systolic pressure", "BPXSY1-4, BPXOSY1-3"), "diastolic_mm_hg": ("Diastolic pressure", "BPXDI1-4, BPXODI1-3; 0 becomes empty"),
}
for _m, _n, _c, _s in (("mercury", "Mercury", "BPACSZ", "BPXSY1-4, BPXDI1-4"), ("automated", "Automated", "BPAOCSZ", "BPXOSY1-3, BPXODI1-3")):
    SRC.update({f"{_m}_device": (f"{_n}: device and who used it", "NHANES documentation"), f"{_m}_cuff_size": (f"{_n}: cuff size", _c), f"{_m}_readings_used": (f"{_n}: readings in the mean", _s),
                f"{_m}_systolic_mean_mm_hg": (f"{_n}: mean systolic", _s + "; first three available"), f"{_m}_diastolic_mean_mm_hg": (f"{_n}: mean diastolic", _s + "; first three available, 0 left out")})
UNITS = {"age": "years", "bmi_kg_m2": "kg/m2", "arm_circumference_cm": "cm", "hba1c_percent": "%", "minutes_between_methods": "minutes", "survey_weight": "people", "survey_weight_for_missing": "people"}
LIMITS = {"person_id": (93703, 102956), "survey_weight": (0, 1e6), "survey_weight_for_missing": (0, 5e6), "survey_stratum": (134, 148), "survey_unit": (1, 2), "age": (18, 80), "income_to_poverty_ratio": (0, 5),
          "bmi_kg_m2": (10, 100), "arm_circumference_cm": (10, 70), "hba1c_percent": (3, 20), "minutes_between_methods": (-60000, 60000), "reading_number": (1, 4),
          "systolic_mm_hg": (50, 270), "diastolic_mm_hg": (2, 160), "mercury_systolic_mean_mm_hg": (50, 270), "automated_systolic_mean_mm_hg": (50, 270)}
CATEGORY = {"dataset_version": [VERSION], "split": ["train", "validation", "test"], "ageunit": ["Years"], "sex": ["male", "female"], "sexatbirth": ["Male", "Female"], "race_hispanic_origin": list(RACE.values()),
            "raceeth": sorted(set(RACEETH.values())), "education_survey": list(EDU.values()), "education": list(EDU_CORE.values()), "care_visits_past_year": list(VISITS.values()), "pregnant": ["yes", "no"],
            "told_high_bp": ["yes", "no"], "takes_bp_medicine": ["yes", "no"], "told_diabetes": ["yes", "no", "borderline"], "mercury_device": [M_DEVICE], "automated_device": [A_DEVICE],
            "mercury_cuff_size": list(M_CUFF.values()), "automated_cuff_size": list(A_CUFF.values()), "method": ["mercury", "automated"], "device": [M_DEVICE, A_DEVICE]}
CORE = {"age", "ageunit", "sexatbirth", "raceeth", "education"}


def rule(c):
    """(data type, allowed values, minimum, maximum) of a column."""
    if c.endswith("_missing_reason"):
        return "text", None, None, None
    if c.startswith("log_"):
        lo, hi = LIMITS[c[4:]]
        return "decimal", None, float(np.log(lo)), float(np.log(hi))
    if c in CATEGORY:
        return "text", CATEGORY[c], None, None
    if c.endswith("_flag") or c.startswith("in_"):
        return "whole number", [0, 1], 0, 1
    if c.endswith("_readings_used"):
        return "whole number", None, 0, 3
    if c in LIMITS:
        return "whole number" if c in ("person_id", "survey_stratum", "survey_unit", "age", "reading_number") else "decimal", None, *LIMITS[c]
    if c.endswith("_difference_mm_hg"):
        return "decimal", None, -150, 150
    if "diastolic_mean" in c:
        return "decimal", None, 2, 160
    raise KeyError(c)


def dictionary(p, r):
    rows = []
    for table, x in (("people", p), ("readings", r)):
        for c in x.columns:
            kind, allowed, lo, hi = rule(c)
            base = c.removesuffix("_missing_reason").removeprefix("log_")
            meaning, made = SRC[base]
            if c.endswith("_missing_reason"):
                meaning, made, allowed = f"Why {c.removesuffix('_missing_reason')} is empty", "answers and status codes of the survey", sorted(set(x[c]) - {""})
            elif c.startswith("log_"):
                meaning, made = f"Natural logarithm of {base}", f"ln({base}); made because its skewness is above 1"
            unit = UNITS.get(c) or ("mm Hg" if "mm_hg" in c else "")
            rows.append({"table": table, "name": c, "data type": kind, "description": meaning + (f" ({unit})" if unit and not c.endswith("_missing_reason") and not c.startswith("log_") else ""), "allowed values": "; ".join(map(str, allowed)) if allowed else "",
                         "minimum": "" if lo is None else f"{lo:.10g}", "maximum": "" if hi is None else f"{hi:.10g}", "personal data": "no", "required": "no" if x[c].isna().any() or c.endswith("_missing_reason") else "yes",
                         "SCHARE core element": "yes" if c in CORE else "no", "made from": made})
    return pd.DataFrame(rows)


# ---------- checks ----------
def check(p, r, dic):
    """Each rule of protocol.md that needs no outside number -> list of (what, true or false)."""
    out = [("every column is in the dictionary, and only those", sorted(dic["table"] + "." + dic["name"]) == sorted([f"people.{c}" for c in p] + [f"readings.{c}" for c in r]))]
    bad = []
    for x in (p, r):
        for c in x.columns:
            kind, allowed, lo, hi = rule(c)
            v = x[c].dropna()
            if c.endswith("_missing_reason"):
                bad += [c] if not set(v) <= set(REASONS) | {""} else []
            elif allowed is not None:
                bad += [c] if not set(v) <= set(allowed) else []
            elif len(v):
                bad += [c] if v.min() < lo or v.max() > hi or (kind == "whole number" and (v % 1 != 0).any()) else []
    out.append((f"every value is allowed {bad or ''}", not bad))
    gaps = []
    for x in (p, r):
        for c in x.columns:
            w = c + "_missing_reason"
            if w in x:
                gaps += [c] if ((x[w] != "") != x[c].isna()).any() else []
            elif not c.endswith("_missing_reason") and x[c].isna().any():
                gaps.append(c)
    out.append((f"every empty value has a reason, and no other has {gaps or ''}", not gaps))
    out.append(("no sampling unit in two parts of the split", p.groupby(["survey_stratum", "survey_unit"])["split"].nunique().max() == 1))
    cell, ok = p.attrs["cells"]["cell"], p.attrs["cells"]["eligible"]
    a, b = p["survey_weight"].where(ok, 0).groupby(cell).sum(), p["survey_weight_for_missing"].fillna(0).groupby(cell).sum()
    out.append(("second weights add up to the first in every cell", bool(np.allclose(a, b, rtol=1e-9))))
    out.append(("one row for each person; seven readings each", p["person_id"].is_unique and (r.groupby("person_id").size() == 7).all() and set(r["person_id"]) == set(p["person_id"])))
    out.append(("nothing filled in", (p["any_value_filled_in_flag"] == 0).all()))
    return out


def save(x, path):
    x.to_csv(path, index=False, lineterminator="\n", encoding="utf-8")
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def numbers(folder, weight="survey_weight"):
    """Module 7's main numbers from the two saved tables alone; the original files are not opened."""
    p = pd.read_csv(os.path.join(folder, "people.csv"), dtype={"dataset_version": str}, low_memory=False)
    r = pd.read_csv(os.path.join(folder, "readings.csv"), low_memory=False)
    x = p[p["in_main_sample"] == 1].reset_index(drop=True)
    s = r.dropna(subset=["systolic_mm_hg"]).sort_values(["person_id", "method", "reading_number"]).groupby(["person_id", "method"])["systolic_mm_hg"].apply(lambda v: v.iloc[:3].mean()).unstack()
    again = x["person_id"].map(s["mercury"] - s["automated"])
    assert np.allclose(again, x["systolic_difference_mm_hg"], atol=1e-6), "the readings table and the people table disagree"
    D = bp.Design(x[weight].values, x["survey_stratum"].values, x["survey_unit"].values)
    ds, dd = x["systolic_difference_mm_hg"].values, x["diastolic_difference_mm_hg"].values

    def one(f, m=None):
        e, se = D.estimate(f, m)
        return [round(float(v), 1) + 0.0 for v in (e, *D.ci(e, se))]

    def against(m, known):
        o = known & ~m
        return one(lambda w: float(np.sum(w * m * ds) / np.sum(w * m) - np.sum(w * o * ds) / np.sum(w * o)), m | o)
    every = np.ones(len(x), bool)
    fem, bmi, cuff = (x["sex"] == "female").values, x["bmi_kg_m2"].values, x["automated_cuff_size"]
    return dict(adults=len(p), primary=int(p["in_primary_sample"].sum()), main=len(x), systolic=one(bp.w_mean(ds)), diastolic=one(bp.w_mean(dd)), women_against_men=against(fem, every),
                bmi_30_or_more_against_others=against(np.nan_to_num(bmi) >= 30, ~np.isnan(bmi)), extra_large_cuff=one(bp.w_mean(ds), (cuff == "extra-large").values))


def expected():
    j = lambda f: json.load(open(os.path.join(HERE, "..", "bp_cuff", "results", f), encoding="utf-8"))
    R, A = j("reproduction.json"), j("automated_cuff.json")
    L = lambda v: [v["est"] + 0.0, v["lo"] + 0.0, v["hi"] + 0.0]
    g = {(c["grouping"], c["group"]): c for c in R["check5"]}
    F, O = R["flow"], R["mean_difference"]["Overall"] if "Overall" in R["mean_difference"] else R["mean_difference"]
    return dict(adults=F["adults_examined"], primary=F["with_both_protocols"], main=F["with_3_readings_both"], systolic=L(O["sbp"]), diastolic=L(O["dbp"]),
                women_against_men=L(g["Sex", "Women"]["difference_from_others"]), bmi_30_or_more_against_others=L(g["Body mass index", "BMI 30+"]["difference_from_others"]),
                extra_large_cuff=L(A["by_automated_cuff"]["Cuff extra-large"]["sbp"]))


# ---------- documents ----------
def few(n):
    return 0 < n < SUPPRESS


def fields_page(p, r, dic):
    """How each field was made, and how it differs by group; weighted, all adults in the table."""
    ag = pd.cut(p["age"], [17, 39, 59, 200], labels=["18-39", "40-59", "60+"]).astype(str)
    race = p["race_hispanic_origin"].replace({"Mexican American": "Hispanic", "Other Hispanic": "Hispanic"})
    G = [("All", np.ones(len(p), bool))] + [(n, (p["sex"] == k).values) for n, k in (("Men", "male"), ("Women", "female"))] + [(k, (ag == k).values) for k in ("18-39", "40-59", "60+")] \
        + [(k.replace("Non-Hispanic", "NH").replace("Other or multiracial", "Other"), (race == k).values) for k in ("Hispanic", "Non-Hispanic Asian", "Non-Hispanic Black", "Non-Hispanic White", "Other or multiracial")]
    w = p["survey_weight"].values
    L = [f"# How each field was made, and how it differs by group (dataset {VERSION})", "",
         "Written by `ai_ready.py`. NHANES 2017-2018, adults 18 and over who were examined. Averages and shares use the survey weight; \"empty\" is a plain share of people. Fewer than 11 people: not shown. "
         "SCHARE's slides ask for \"pre-model explainability\" without defining it; this page is DBbun's reading of it: before any model, a reader can see where a field comes from and for whom it is missing or different.", "",
         "## Where each field comes from", "", "| Field | Meaning | Made from |", "|---|---|---|"]
    for t in ("people", "readings"):
        for _, d in dic[(dic["table"] == t) & ~dic["name"].str.endswith("_missing_reason")].iterrows():
            L.append(f"| {'readings: ' if t == 'readings' else ''}`{d['name']}` | {d['description']} | {d['made from']} |")
    used = sorted({v for x in (p, r) for c in x.columns if c.endswith("_missing_reason") for v in x[c].unique()} - {""})
    L += ["", "## Reason codes for empty values", "", "| Code | Meaning |", "|---|---|"] + [f"| `{k}` | {REASONS[k]} |" for k in used]
    num = ["age", "income_to_poverty_ratio", "bmi_kg_m2", "arm_circumference_cm", "hba1c_percent", "mercury_systolic_mean_mm_hg", "automated_systolic_mean_mm_hg", "systolic_difference_mm_hg",
           "mercury_diastolic_mean_mm_hg", "automated_diastolic_mean_mm_hg", "diastolic_difference_mm_hg"]
    yes = [("takes_bp_medicine", "yes"), ("told_high_bp", "yes"), ("told_diabetes", "yes"), ("automated_cuff_size", "extra-large"), ("mercury_cuff_size", "thigh")]
    head = lambda t: ["", t, "", "| Field | " + " | ".join(n for n, _ in G) + " |", "|---|" + "---|" * len(G)]
    L += head("## Averages by group")
    for c in num:
        v = p[c].values
        cells = []
        for _, m in G:
            k = m & ~np.isnan(v.astype(float))
            cells.append(f"{np.sum(w[k] * v[k]) / np.sum(w[k]):.1f}" if k.sum() >= SUPPRESS else "-")
        L.append(f"| `{c}` | " + " | ".join(cells) + " |")
    L += head("## Shares by group, % of people with an answer")
    for c, a in yes:
        cells = []
        for _, m in G:
            k = m & p[c].notna().values
            h = k & (p[c] == a).values
            cells.append("-" if k.sum() < SUPPRESS or few(h.sum()) or few(k.sum() - h.sum()) else f"{100 * w[h].sum() / w[k].sum():.1f}")
        L.append(f"| `{c}` = {a} | " + " | ".join(cells) + " |")
    L += head("## Empty, % of people")
    for c in p.columns:
        if c + "_missing_reason" in p and not c.startswith("log_") and c not in ("education", "raceeth", "pregnant", "survey_weight_for_missing"):
            q = p[c].isna().values
            cells = ["-" if few((q & m).sum()) else f"{100 * (q & m).sum() / m.sum():.1f}" for _, m in G]
            L.append(f"| `{c}` | " + " | ".join(cells) + " |")
    L += ["", "`takes_bp_medicine` is empty mostly because it was asked only of people told to take medicine; the module counts them as not taking it."]
    return "\n".join(L) + "\n"


def reasons_table(p, r):
    out = {}
    for t, x in (("people", p), ("readings", r)):
        for c in x.columns:
            if c.endswith("_missing_reason") and not c.startswith("log_"):
                k = x[c][x[c] != ""].value_counts()
                out[f"{t}.{c[:-15]}"] = {a: int(b) if b >= SUPPRESS else "under 11" for a, b in k.items()}
    return out


def facts(p, r):
    """Numbers behind BIASES.md."""
    m = r[r["method"] == "mercury"]["systolic_mm_hg"].dropna()
    a = r[r["method"] == "automated"]["systolic_mm_hg"].dropna()
    ok = p.attrs["cells"]["eligible"]
    ag = pd.cut(p["age"], [17, 39, 59, 200], labels=["18-39", "40-59", "60+"]).astype(str)
    race = p["race_hispanic_origin"].replace({"Mexican American": "Hispanic", "Other Hispanic": "Hispanic"})
    out_ = (p["in_main_sample"] == 0) & ok
    share = lambda k: round(100 * float(out_[ok & k].mean()), 1)
    every = pd.Series(True, index=p.index)
    f = lambda c: int(p[c].sum()) if p[c].sum() >= SUPPRESS or p[c].sum() == 0 else "under 11"
    k = p["survey_weight_for_missing"] / p["survey_weight"]
    main = p["in_main_sample"] == 1
    late = main & (p["over_a_day_apart_flag"] == 1)
    return dict(ending_in_0=dict(mercury=round(100 * float((m % 10 == 0).mean()), 1), automated=round(100 * float((a % 10 == 0).mean()), 1)), mercury_even=round(100 * float((m % 2 == 0).mean()), 1),
                without_complete_readings=dict(all=share(every), men=share(p["sex"] == "male"), women=share(p["sex"] == "female"), **{g: share(ag == g) for g in ("18-39", "40-59", "60+")},
                                               **{g: share(race == g) for g in sorted(race.unique())}),
                weight_factor=dict(lowest=round(float(k.min()), 2), highest=round(float(k.max()), 2)), cells=int(p.attrs["cells"]["cell"].nunique()),
                age_80_or_over=f("age_topcoded_flag"), income_5_or_more=f("income_topcoded_flag"), over_a_day_apart=f("over_a_day_apart_flag"), over_a_day_apart_in_main_sample=int(late.sum()) if late.sum() >= SUPPRESS or late.sum() == 0 else "under 11",
                arm_48_or_more=f("arm_beyond_mercury_cuff_flag"), other_or_multiracial=int((race == "Other or multiracial").sum()), raceeth_filled=round(100 * float(p["raceeth"].notna().mean()), 1),
                education_filled=round(100 * float(p["education"].notna().mean()), 1), education_survey_filled=round(100 * float(p["education_survey"].notna().mean()), 1))


def biases_page(o):
    """Each known bias, what was done, and the number behind it (from build.json)."""
    f, a, b = o["facts"], o["main_numbers"], o["with_the_second_weight"]
    m, z = f["without_complete_readings"], lambda v: f"{v[0]} ({v[1]} to {v[2]})"
    B = [("Some groups were sampled more than others", "corrected", "Survey weights, strata and sampling units are in the table and must be used"),
         ("Adults without three complete readings by both methods are missing from the comparison", "in part",
          f"{m['all']}% of adults not known to be pregnant: men {m['men']}%, women {m['women']}%; Hispanic {m['Hispanic']}%, non-Hispanic White {m['Non-Hispanic White']}%. A second weight lets similar people stand for them (factor {f['weight_factor']['lowest']} to "
          f"{f['weight_factor']['highest']}). It moves the systolic difference from {z(a['systolic'])} to {z(b['systolic'])}. It cannot repair a difference within the same sex, age and race and ethnicity"),
         ("People who were not examined at all, or live in institutions", "in part", "The survey's own weights allow for people who refused; people in institutions are not in the survey"),
         ("The person reading the mercury column rounds", "not corrected", f"All mercury values are even numbers, and {f['ending_in_0']['mercury']}% end in 0 (20% expected for even numbers; automated: {f['ending_in_0']['automated']}%, 10% expected)"),
         ("The largest mercury cuff is too small for some arms", "not corrected", f"{f['arm_48_or_more']} adults with an arm of 48 cm or more are flagged"),
         ("The two methods were not always used on the same day", "not corrected", f"{f['over_a_day_apart']} adults with more than 24 hours between them are flagged and kept, as in the module"),
         ("Device, staff and method change together", "not corrected", "Physicians read mercury, technicians ran the automated device: a difference is not all device error"),
         ("One device model of each kind", "not corrected", "Nothing here holds for another cuff (see ../open_cuffs)"),
         ("Groups too broad to see everybody", "not corrected", f"{f['other_or_multiracial']} adults are \"other or multiracial\", among them American Indian and Alaska Native people; no core answer is given for them"),
         ("Ages from 80 and incomes from 5 times the poverty line are cut off", "not corrected", f"{f['age_80_or_over']} and {f['income_5_or_more']} adults, flagged"),
         ("High blood pressure, medicine and diabetes are self-reported", "not corrected", "HbA1c is given beside the diabetes answer"),
         ("Income is missing more often in some groups", "not corrected", f"{o['income_empty']}% have none; by group in FIELDS.md. Not filled in")]
    L = [f"# Known biases, and what was done about each (dataset {o['version']})", "", "Written by `ai_ready.py`; numbers from `results/build.json`. *Corrected* means that the usual method was applied, not that no bias is left.", "",
         "| Bias | What was done | How large, and how |", "|---|---|---|"] + [f"| {x} | **{y}** | {t} |" for x, y, t in B]
    c = lambda k: sum(y == k for _, y, _ in B)
    return "\n".join(L + ["", f"{len(B)} biases: {c('corrected')} corrected, {c('in part')} in part, {c('not corrected')} not corrected."]) + "\n"


def scaling(p):
    t = p[p["split"] == "train"]
    c = [k for k in p.columns if rule(k)[0] == "decimal" and not k.startswith("survey_") and k != "minutes_between_methods"]
    return {k: dict(mean=round(float(t[k].mean()), 4), sd=round(float(t[k].std()), 4)) for k in c}


def build(folder, target):
    root = os.path.dirname(HERE)
    while not os.path.exists(os.path.join(root, ".git")) and os.path.dirname(root) != root:
        root = os.path.dirname(root)
    if os.path.dirname(root) != root and (os.path.realpath(target) + os.sep).startswith(os.path.realpath(root) + os.sep):
        sys.exit("The tables must stay outside the repository.")
    os.makedirs(target, exist_ok=True)
    p, r = make(read(folder))
    dic = dictionary(p, r)
    checks = check(p, r, dic)
    h = {n: save(x, os.path.join(target, n + ".csv")) for n, x in (("people", p), ("readings", r))}
    with tempfile.TemporaryDirectory() as t:
        p2, r2 = make(read(folder))
        checks.append(("a second build gives the same bytes", h == {n: save(x, os.path.join(t, n + ".csv")) for n, x in (("people", p2), ("readings", r2))}))
    ours, theirs = numbers(target), expected()
    checks += [(f"from the tables alone: {k} {ours[k]}, module 7 {theirs[k]}", ours[k] == theirs[k]) for k in theirs]
    other = numbers(target, "survey_weight_for_missing")
    sources = {f: hashlib.sha256(open(os.path.join(folder, f + ".xpt"), "rb").read()).hexdigest() for f in FILES}
    o = dict(dataset="DBbun cuff module, AI-ready example", version=VERSION, source="NHANES 2017-2018 public files", rows=dict(people=len(p), readings=len(r)), columns=dict(people=p.shape[1], readings=r.shape[1]),
             split={k: int(v) for k, v in p["split"].value_counts().items()}, checks=[dict(what=a, holds=bool(b)) for a, b in checks], main_numbers=ours, with_the_second_weight=other, facts=facts(p, r),
             income_empty=round(100 * float(p["income_to_poverty_ratio"].isna().mean()), 1), skewness={k: round(v, 2) for k, v in p.attrs["skewness"].items()}, missing_reasons=reasons_table(p, r), sha256=h, source_sha256=sources)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    w = lambda f, s: open(os.path.join(HERE, f), "w", encoding="utf-8", newline="\n").write(s)
    w("results/build.json", json.dumps(o, indent=1, ensure_ascii=False) + "\n")
    w("results/scaling.json", json.dumps(dict(note="mean and SD of the training part only; not applied to the tables", **scaling(p)), indent=1) + "\n")
    w("BIASES.md", biases_page(o))
    w("FIELDS.md", fields_page(p, r, dic))
    dic.to_csv(os.path.join(HERE, "data_dictionary.csv"), index=False, lineterminator="\n", encoding="utf-8")
    return o


# ---------- test ----------
def fake(rng, n=3000):
    """SYNTHETIC people in the survey's layout."""
    c = lambda v, q=None: rng.choice(np.array(v, float), n, p=q)
    nan = np.nan
    seqn = 93703.0 + np.arange(n)
    age, sex = rng.integers(10, 81, n).astype(float), c([1, 2])
    demo = pd.DataFrame(dict(SEQN=seqn, RIDSTATR=c([1, 2], [.05, .95]), RIDAGEYR=age, RIAGENDR=sex, RIDRETH3=c([1, 2, 3, 4, 6, 7]), WTMEC2YR=rng.uniform(5e3, 9e4, n), SDMVSTRA=134.0 + np.arange(n) % 15, SDMVPSU=1.0 + (np.arange(n) // 15) % 2,
                             INDFMPIR=np.where(rng.random(n) < .1, nan, np.minimum(rng.gamma(2, 1.3, n), 5)), DMDEDUC2=np.where(age < 20, nan, c([1, 2, 3, 4, 5, 7, 9])), RIDEXPRG=np.where((sex == 2) & (age >= 20) & (age <= 44), c([1, 2, 3], [.1, .8, .1]), nan)))
    true = rng.normal(124, 17, n)
    s = np.round((true[:, None] + 1.5 + rng.normal(0, 4, (n, 4))) / 2) * 2
    z = np.round((true[:, None] * .58 + rng.normal(0, 4, (n, 4))) / 2) * 2
    s[rng.random((n, 4)) < .04] = nan
    s[:, 3] = np.where(np.isnan(s[:, :3]).any(1), s[:, 3], nan)
    st = np.where(rng.random(n) < .06, c([2, 3, 4]), nan)
    s[~np.isnan(st)] = nan
    z[np.isnan(s)] = nan
    z[(rng.random((n, 4)) < .01) & ~np.isnan(z)] = 0
    bpx = pd.DataFrame({"SEQN": seqn, "PEASCCT1": st, "BPACSZ": np.where(np.isnan(st), c([2, 3, 4, 5]), nan), **{f"BPXSY{i + 1}": s[:, i] for i in range(4)}, **{f"BPXDI{i + 1}": z[:, i] for i in range(4)}})
    s = np.clip(np.round(true[:, None] + rng.normal(0, 4, (n, 3))), 55, 260)
    bpxo = pd.DataFrame({"SEQN": seqn, "BPAOCSZ": c([2, 3, 4, 5]), "BPAOMNTS": np.round(rng.normal(0, 60, n)), **{f"BPXOSY{i + 1}": s[:, i] for i in range(3)}, **{f"BPXODI{i + 1}": np.round(s[:, i] * .6) for i in range(3)}})[rng.random(n) > .1]
    told = c([1, 2, 9], [.4, .58, .02])
    m0 = np.where(told == 1, c([1, 2, 9], [.8, .18, .02]), nan)
    bpq = pd.DataFrame(dict(SEQN=seqn, BPQ020=told, BPQ040A=m0, BPQ050A=np.where(m0 == 1, c([1, 2]), nan)))
    st = c([1, 2, 4], [.9, .05, .05])
    bmx = pd.DataFrame(dict(SEQN=seqn, BMDSTATS=st, BMXBMI=np.where(st == 4, nan, np.round(20 + rng.gamma(2, 4, n), 1)), BMXARMC=np.where(st != 1, nan, np.round(rng.normal(33, 5, n), 1)), BMIARMC=np.where(st == 2, 1, nan)))
    return {"DEMO_J": demo, "BPX_J": bpx, "BPXO_J": bpxo, "BPQ_J": bpq, "BMX_J": bmx, "DIQ_J": pd.DataFrame(dict(SEQN=seqn, DIQ010=c([1, 2, 3, 9]))), "GHB_J": pd.DataFrame(dict(SEQN=seqn, LBXGH=np.round(5 + rng.gamma(1, .8, n), 1)))[rng.random(n) > .1],
            "HUQ_J": pd.DataFrame(dict(SEQN=seqn, HUQ051=c([0, 1, 2, 3, 8, 77, 99])))}


def test():
    ok = []

    def say(t, what):
        ok.append(bool(t))
        print("ok   " if t else "FAILS", what)
    t = fake(np.random.default_rng(1))
    p, r = make(t)
    dic = dictionary(p, r)
    for what, holds in check(p, r, dic):
        say(holds, what)
    LIMITS_OK = all(rule("log_" + c)[0] == "decimal" for c in MAY_BE_LOGGED if c != "income_to_poverty_ratio")
    say(LIMITS_OK, "a rule exists for every column that may get a log version")
    # planted faults must be seen
    names = lambda c: [w for w, h in c if not h]
    q = p.copy(); q.attrs = p.attrs; q.loc[0, "age"] = 17
    say(any("allowed" in w for w in names(check(q, r, dic))), "planted: an age of 17 is caught")
    q = p.copy(); q.attrs = p.attrs; i = q.index[q["bmi_kg_m2"].isna()][0]; q.loc[i, "bmi_kg_m2_missing_reason"] = ""
    say(any("reason" in w for w in names(check(q, r, dic))), "planted: an empty value without a reason is caught")
    q = p.copy(); q.attrs = p.attrs; q.loc[0, "split"] = "test" if q.loc[0, "split"] != "test" else "train"
    say(any("split" in w for w in names(check(q, r, dic))), "planted: one person moved to another part is caught")
    q = p.assign(extra=1); q.attrs = p.attrs
    try:
        say("every column is in the dictionary, and only those" in names(check(q, r, dic)), "planted: a column outside the dictionary is caught")
    except KeyError:
        say(True, "planted: a column outside the dictionary is caught")
    # reasons, person by person, from the raw answers
    d = t["DEMO_J"].set_index("SEQN").loc[p["person_id"]]
    young = (d["RIDAGEYR"] < 20).values
    say((p.loc[young, "education_survey_missing_reason"] == "not_asked_under_20").all() and (p.loc[~young, "education_survey_missing_reason"] != "not_asked_under_20").all(), "education: under 20 not asked")
    b = t["BPQ_J"].set_index("SEQN").loc[p["person_id"]]
    say((p["takes_bp_medicine_missing_reason"] == "not_asked_never_told_high_bp").values.tolist() == (b["BPQ020"] == 2).values.tolist(), "medicine: never told, not asked")
    z = t["BPX_J"].set_index("SEQN").loc[p["person_id"]]
    say((r["diastolic_mm_hg_missing_reason"] == "no_fifth_sound").sum() == int((z[[f"BPXDI{i}" for i in range(1, 5)]] == 0).sum().sum()), "diastolic 0 becomes empty, with its own reason")
    say(((p["mercury_systolic_mean_mm_hg_missing_reason"] == "exam_refused").values == (z["PEASCCT1"] == 2).values).all(), "refused exam: reason carried to the mean")
    # the second weight repairs a known gap
    t2 = fake(np.random.default_rng(2), 12000)
    old = t2["DEMO_J"].set_index("SEQN")["RIDAGEYR"]
    for f in ("BPXSY", "BPXOSY"):
        T = t2["BPX_J" if f == "BPXSY" else "BPXO_J"]
        for i in (1, 2, 3):
            T[f"{f}{i}"] += (0 if f == "BPXOSY" else 1) * np.where(T["SEQN"].map(old) >= 60, 6.0, 0.0)          # error 6 larger at 60+
    drop = (t2["BPXO_J"]["SEQN"].map(old) >= 60) & (np.random.default_rng(3).random(len(t2["BPXO_J"])) < .6)
    full = make(t2)[0]
    t2["BPXO_J"] = t2["BPXO_J"][~drop]
    part = make(t2)[0]
    mean = lambda x, w: float(np.average(x["systolic_difference_mm_hg"][x["in_main_sample"] == 1], weights=x[w][x["in_main_sample"] == 1]))
    a, b_, c_ = mean(full, "survey_weight"), mean(part, "survey_weight"), mean(part, "survey_weight_for_missing")
    say(abs(c_ - a) < abs(b_ - a) / 3, f"older people left out: true {a:.2f}, first weight {b_:.2f}, second weight {c_:.2f}")
    with tempfile.TemporaryDirectory() as f:
        h1 = [save(x, os.path.join(f, n)) for n, x in (("people.csv", p), ("readings.csv", r))]
        o = numbers(f)
        p2, r2 = make(fake(np.random.default_rng(1)))
        h2 = [save(x, os.path.join(f, n)) for n, x in (("a.csv", p2), ("b.csv", r2))]
        say(h1 == h2, "two builds, same bytes")
        m = p["in_main_sample"] == 1
        say(o["main"] == m.sum() and abs(o["systolic"][0] - np.average(p["systolic_difference_mm_hg"][m], weights=p["survey_weight"][m])) < .06, "numbers from the saved tables")
    fields_page(p, r, dic); facts(p, r); scaling(p); reasons_table(p, r)
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        sys.exit(0 if test() else 1)
    if len(sys.argv) == 4 and sys.argv[1] == "build":
        o = build(sys.argv[2], sys.argv[3])
        for c in o["checks"]:
            print("ok   " if c["holds"] else "FAILS", c["what"])
        sys.exit(0 if all(c["holds"] for c in o["checks"]) else 1)
    sys.exit(__doc__)
