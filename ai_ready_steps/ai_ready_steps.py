"""An AI-ready dataset for the steps module, from the wrist monitor of NHANES 2011-2014. Rules, written first: protocol.md.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. No model is called.
Run:  python -I -X utf8 ai_ready_steps/ai_ready_steps.py test                                 (synthetic people)
      python -I -X utf8 ai_ready_steps/ai_ready_steps.py build <nhanes_2011_steps> <folder with PAXHD and PAXDAY> <output folder outside the repository>
The first folder is filled by steps_mortality/fetch_2011_2014.py and "independent.py days".
"""
import hashlib
import json
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "steps_mortality"), os.path.join(HERE, "..", "ai_ready")]
import ai_ready as first_example  # noqa: E402
import independent  # noqa: E402
import run  # noqa: E402

VERSION = "1.0.0"
SUPPRESS, MIN_N = 11, 30
first, save, few = first_example.first, first_example.save, first_example.few
RACE, RACEETH, EDU, EDU_CORE = first_example.RACE, first_example.RACEETH, first_example.EDU, first_example.EDU_CORE
FILES = ["DEMO", "BMX", "SMQ", "ALQ", "DIQ", "MCQ", "HSQ", "PFQ"]
WEEKDAY = {"1": "Sunday", "2": "Monday", "3": "Tuesday", "4": "Wednesday", "5": "Thursday", "6": "Friday", "7": "Saturday"}
STATUS = ["valid", "first_or_last_day", "under_24_hours_recorded", "under_10_hours_awake_and_worn", "no_record_for_this_day", "no_monitor_data"]
DISEASES = {"told_stroke": ("stroke", "MCQ160F"), "told_coronary_heart_disease": ("chd", "MCQ160C"), "told_heart_failure": ("chf", "MCQ160B"), "told_emphysema": ("emphysema", "MCQ160G"), "told_cancer": ("cancer", "MCQ220")}
MAIN, SECOND = "scsslsteps", "actisteps"
MAY_BE_LOGGED = ("bmi_kg_m2", "steps_main_median_per_day", "steps_second_median_per_day", "waking_wear_hours_per_day")
REASONS = {
    "refused": "The person refused", "do_not_know": "The person did not know", "not_reported": "Empty in the public file, no reason given", "no_single_core_answer": "The survey's answer covers several answers of the core element, or none",
    "no_body_measures_exam": "No body measures exam", "partial_body_measures_exam": "Only part of the body measures exam was done",
    "no_monitor_data": "No monitor data. The survey names refusal, a monitor not sent back and damage, and does not say which", "no_record_for_this_day": "The monitor's record ended before this day",
    "no_waking_wear": "Not one waking minute with the monitor on, so steps are unknown, not 0", "no_valid_day": "Monitor data, but no valid day", "hand_unknown": "The survey marks: unknown",
    "not_eligible_for_linkage": "The person could not be linked to death records", "not_in_main_sample": "Only for people in the main sample",
}

# name: (meaning, made from, allowed values or limits, unit); a list is a set of answers, a tuple is a range, a third entry "whole" means whole numbers
YN = ["yes", "no"]
SPEC = {
    "person_id": ("Survey participant number", "SEQN; public, not a name or address", (62161, 83731, "whole"), ""), "dataset_version": ("Version of this dataset", "set by the code", [VERSION], ""),
    "survey_cycle": ("Survey years", "file name", ["2011-2012", "2013-2014"], ""), "survey_weight": ("Number of US adults this person stands for, both cycles together", "WTMEC2YR / 2", (0, 1e6), "people"),
    "survey_stratum": ("Sampling stratum", "SDMVSTRA", (90, 118, "whole"), ""), "survey_unit": ("Sampling unit in the stratum", "SDMVPSU", (1, 3, "whole"), ""),
    "survey_weight_for_missing": ("Survey weight that also makes up for adults who are not in the main sample", "survey_weight times (all / main sample) in the same sex, age group and race and Hispanic origin", (0, 1e7), "people"),
    "in_main_sample": ("At least one valid day, and follow-up known", "days table, linked mortality file", [0, 1], ""), "split": ("Part for training, validation or test", "whole sampling units, fixed random order", ["train", "validation", "test"], ""),
    "age": ("Age. SCHARE core element Age", "RIDAGEYR; 80 means 80 or over", (40, 80, "whole"), "years"), "ageunit": ("SCHARE core element Age Units", "always Years", ["Years"], ""), "age_topcoded_flag": ("Age is 80 or over", "RIDAGEYR", [0, 1], ""),
    "sex": ("Sex, as asked in the survey", "RIAGENDR", ["male", "female"], ""), "sexatbirth": ("SCHARE core element Sex at Birth. Partial match: the survey did not ask about birth", "RIAGENDR", ["Male", "Female"], ""),
    "race_hispanic_origin": ("Race and Hispanic origin, the survey's six groups", "RIDRETH3", list(RACE.values()), ""), "raceeth": ("SCHARE core element Race/Ethnicity. Partial match: one answer only", "RIDRETH3", sorted(set(RACEETH.values())), ""),
    "education_survey": ("Highest education, the survey's five answers", "DMDEDUC2", list(EDU.values()), ""), "education": ("SCHARE core element Education, only where one answer fits", "DMDEDUC2", list(EDU_CORE.values()), ""),
    "income_to_poverty_ratio": ("Family income divided by the poverty line", "INDFMPIR; 5 means 5 or more", (0, 5), ""), "income_topcoded_flag": ("Ratio is 5 or more", "INDFMPIR", [0, 1], ""),
    "bmi_kg_m2": ("Body mass index", "BMXBMI", (10, 100), "kg/m2"), "smoking": ("Smoking", "SMQ020, SMQ040", ["never", "former", "current"], ""), "alcohol": ("Drinking, past 12 months", "ALQ101, ALQ110, ALQ120Q", ["never", "former", "current"], ""),
    "health_self_rated": ("General health, in the person's words", "HSD010", ["excellent", "very good", "good", "fair/poor"], ""), "told_diabetes": ("Ever told of diabetes", "DIQ010", ["yes", "no", "borderline"], ""),
    "walking_difficulty": ("Difficulty walking a quarter mile or up ten steps", "PFQ061B, PFQ061C; asked from age 60 on, and of younger people who reported a limitation", ["yes", "no", "not asked"], ""),
    **{k: (f"Ever told of {k[5:].replace('_', ' ')}", c, YN, "") for k, (_, c) in DISEASES.items()}, "bronchitis": ("Chronic bronchitis", "MCQ160K, MCQ170K", ["never", "former", "current"], ""),
    "monitor_data": ("Monitor data exist", "PAXSTS", YN, ""), "monitor_on_nondominant_hand": ("Worn on the hand that is used less, as asked", "PAXHAND", YN, ""),
    "days_with_record": ("Days with any record", "days table", (0, 9, "whole"), "days"), "valid_days": ("Valid days", "days table, day_status", (0, 7, "whole"), "days"),
    "steps_main_median_per_day": ("Steps a day, main algorithm (stepcount, SSL version)", "median over valid days", (0, 60000), "steps"), "steps_second_median_per_day": ("Steps a day, second algorithm (ActiLife)", "median over valid days", (0, 60000), "steps"),
    "waking_wear_hours_per_day": ("Hours awake with the monitor on", "mean over valid days", (10, 24), "hours"), "mortality_linked": ("Could be linked to death records", "ELIGSTAT", YN, ""),
    "outcome_died": ("OUTCOME: died by the end of 2019", "MORTSTAT", YN, ""), "outcome_followup_months": ("OUTCOME: months from the interview to death or the end of 2019", "PERMTH_INT", (0, 120, "whole"), "months"),
    "any_value_filled_in_flag": ("A value was filled in; always 0", "set by the code", [0, 1], ""),
    "day_number": ("Calendar day of the recording; 1 is the day of the exam", "PAXDAYD", (1, 9, "whole"), ""), "weekday": ("Day of the week", "PAXDAYWD", list(WEEKDAY.values()), ""), "day_status": ("Whether the day counts, or why not", "minutes_recorded, waking_wear_minutes, PAXSTS", STATUS, ""),
    "minutes_recorded": ("Minutes with a record", "step count files", (0, 1440, "whole"), "minutes"), "waking_wear_minutes": ("Minutes awake with the monitor on, without a quality flag", "PAXPREDM, PAXFLGSM for each minute", (0, 1440, "whole"), "minutes"),
    "sleep_wear_minutes": ("Minutes asleep with the monitor on", "PAXSWMD, CDC day file", (0, 1440, "whole"), "minutes"), "non_wear_minutes": ("Minutes with the monitor off", "PAXNWMD, CDC day file", (0, 1440, "whole"), "minutes"),
    "unknown_wear_minutes": ("Minutes that the survey could not classify", "PAXUMD, CDC day file", (0, 1440, "whole"), "minutes"), "steps_main": ("Steps, main algorithm (stepcount, SSL version)", "scsslsteps for each minute worn and not flagged", (0, 80000), "steps"),
    "steps_second": ("Steps, second algorithm (ActiLife)", "actisteps for each minute worn and not flagged", (0, 80000), "steps"), "over_30000_steps_flag": ("More than 30,000 steps by either algorithm; kept", "steps_main, steps_second", [0, 1], ""),
}
CORE = {"age", "ageunit", "sexatbirth", "raceeth", "education"}


def read(folder, pax):
    """The public files, in memory."""
    f = {f"{n}_{c}": run.read_xpt(folder, f"{n}_{c}") for n in FILES for c in "GH"}
    f.update({f"{n}_{c}": run.read_xpt(pax, f"{n}_{c}") for n in ("PAXHD", "PAXDAY") for c in "GH"})
    f["days"] = pd.read_pickle(os.path.join(folder, "days_2011_2014.pkl"))
    f["mortality"] = pd.concat([independent.mortality(os.path.join(folder, f"NHANES_{y}_MORT_2019_PUBLIC.dat")) for y in ("2011_2012", "2013_2014")])
    return f


def plain(s):
    return s.map(lambda b: b.decode().strip() if isinstance(b, bytes) else b)


def make(f):
    out = []
    for c, years in (("G", "2011-2012"), ("H", "2013-2014")):
        d = run.code_covariates(None, c, lambda _, name, cols: f[name][["SEQN"] + [k for k in cols if k != "SEQN"]])
        d = d.merge(f[f"DEMO_{c}"][["SEQN", "RIDRETH3", "DMDEDUC2", "INDFMPIR"]], on="SEQN").assign(cycle=years)
        for name, cols in (("BMX", ["BMXBMI", "BMDSTATS"]), ("SMQ", ["SMQ020", "SMQ040"]), ("ALQ", ["ALQ101", "ALQ110", "ALQ120Q"]), ("DIQ", ["DIQ010"]), ("HSQ", ["HSD010"]),
                           ("MCQ", ["MCQ160B", "MCQ160C", "MCQ160F", "MCQ160G", "MCQ160K", "MCQ170K", "MCQ220"]), ("PFQ", ["PFQ061B", "PFQ061C"]), ("PAXHD", ["PAXSTS", "PAXHAND"])):
            d = d.merge(f[f"{name}_{c}"][["SEQN"] + cols], on="SEQN", how="left")
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    d = d[(d["age"] >= 40) & (d["RIDSTATR"] == 2) & (d["WTMEC2YR"] > 0)].merge(f["mortality"], on="SEQN", how="left").sort_values("SEQN").reset_index(drop=True)
    p, everybody = pd.DataFrame(index=d.index), np.ones(len(d), bool)

    def put(name, value, reason=None):
        v = pd.Series(value, index=d.index)
        p[name] = v
        if reason is not None:
            p[name + "_missing_reason"] = np.where(v.isna(), reason, "")

    def answer(*cols, dk=(9,), no=(7,)):
        return first((d[list(cols)].isin(no).any(axis=1), "refused"), (d[list(cols)].isin(dk).any(axis=1), "do_not_know"), (everybody, "not_reported"))
    known = lambda c: d[c].where(d[c] != "unknown")
    put("person_id", d["SEQN"].astype(int))
    put("dataset_version", VERSION)
    put("survey_cycle", d["cycle"])
    put("survey_weight", d["WTMEC2YR"] / 2)
    put("survey_stratum", d["SDMVSTRA"].astype(int))
    put("survey_unit", d["SDMVPSU"].astype(int))
    has = (d["PAXSTS"] == 1).to_numpy()

    # days: nine rows for each person
    r = pd.DataFrame({"person_id": np.repeat(p["person_id"].to_numpy(), 9), "dataset_version": VERSION, "day_number": np.tile(np.arange(1, 10), len(p))})
    k = f["days"].rename(columns={"SEQN": "person_id", "PAXDAYM": "day_number"})
    cdc = pd.concat([f["PAXDAY_G"], f["PAXDAY_H"]])
    cdc = pd.DataFrame({"person_id": cdc["SEQN"].astype(int), "day_number": plain(cdc["PAXDAYD"]).astype(int), "weekday": plain(cdc["PAXDAYWD"]).map(WEEKDAY), "cdc_minutes": cdc["PAXTMD"], "cdc_wake": cdc["PAXWWMD"],
                        "sleep_wear_minutes": cdc["PAXSWMD"], "non_wear_minutes": cdc["PAXNWMD"], "unknown_wear_minutes": cdc["PAXUMD"]})
    r = r.merge(k, on=["person_id", "day_number"], how="left", validate="1:1").merge(cdc, on=["person_id", "day_number"], how="left", validate="1:1")
    rec, monitor = r["minutes"].notna().to_numpy(), np.repeat(has, 9)
    r["same_minutes"] = np.where(rec | r["cdc_minutes"].notna(), r["minutes"] == r["cdc_minutes"], True)
    aside = pd.DataFrame({"same_minutes": r["same_minutes"], "recorded": rec, "same_wake": r["wear_min"] == r["cdc_wake"], "other_verdict": rec & (r["minutes"] == 1440) & ((r["wear_min"] >= 600) != (r["cdc_wake"] >= 600))})
    r["day_status"] = first((~monitor, "no_monitor_data"), (~rec, "no_record_for_this_day"), (r["day_number"].isin([1, 9]) & (r["minutes"] < 1440), "first_or_last_day"), (r["minutes"] < 1440, "under_24_hours_recorded"),
                            (r["wear_min"] < 600, "under_10_hours_awake_and_worn"), (np.ones(len(r), bool), "valid"))
    gone = np.where(monitor, "no_record_for_this_day", "no_monitor_data")
    worn = r["wear_min"].fillna(0) > 0
    days = r[["person_id", "dataset_version", "day_number", "day_status"]].copy()
    for name, v, why in (("weekday", r["weekday"].where(rec), gone), ("minutes_recorded", r["minutes"], gone), ("waking_wear_minutes", r["wear_min"], gone), ("sleep_wear_minutes", r["sleep_wear_minutes"], gone), ("non_wear_minutes", r["non_wear_minutes"], gone),
                         ("unknown_wear_minutes", r["unknown_wear_minutes"], gone), ("steps_main", r[MAIN].astype(float).where(worn), np.where(rec, "no_waking_wear", gone)), ("steps_second", r[SECOND].astype(float).where(worn), np.where(rec, "no_waking_wear", gone))):
        days[name] = v
        days[name + "_missing_reason"] = np.where(v.isna(), why, "")
    days["over_30000_steps_flag"] = ((days["steps_main"] > 30000) | (days["steps_second"] > 30000)).astype(int)
    v = days[days["day_status"] == "valid"].groupby("person_id").agg(n=("steps_main", "size"), a=("steps_main", "median"), b=("steps_second", "median"), h=("waking_wear_minutes", lambda s: s.mean() / 60)).reindex(p["person_id"]).reset_index()
    count = v["n"].fillna(0).astype(int).to_numpy()
    linked = (d["ELIGSTAT"] == 1).to_numpy()
    main = (count >= 1) & linked & (d["PERMTH_INT"] > 0).to_numpy()
    put("in_main_sample", main.astype(int))
    units = p["survey_stratum"] * 10 + p["survey_unit"]
    u = np.sort(units.unique())
    order = np.random.default_rng(20261230).permutation(u)
    a, b = round(.6 * len(u)), round(.8 * len(u))
    put("split", units.map({**{x: "train" for x in order[:a]}, **{x: "validation" for x in order[a:b]}, **{x: "test" for x in order[b:]}}))

    put("age", d["age"].astype(int))
    put("ageunit", "Years")
    put("age_topcoded_flag", (d["age"] >= 80).astype(int))
    put("sex", np.where(d["female"] == 1, "female", "male"))
    put("sexatbirth", np.where(d["female"] == 1, "Female", "Male"))
    put("race_hispanic_origin", d["RIDRETH3"].map(RACE))
    put("raceeth", d["RIDRETH3"].map(RACEETH), "no_single_core_answer")
    e_why = answer("DMDEDUC2")
    put("education_survey", d["DMDEDUC2"].map(EDU), e_why)
    put("education", d["DMDEDUC2"].map(EDU_CORE), np.where(d["DMDEDUC2"].isin(list(EDU)), "no_single_core_answer", e_why))
    put("income_to_poverty_ratio", d["INDFMPIR"], "not_reported")
    put("income_topcoded_flag", (d["INDFMPIR"] >= 5).astype(int))
    put("bmi_kg_m2", d["BMXBMI"], first((d["BMDSTATS"] == 4, "no_body_measures_exam"), (d["BMDSTATS"].isin([2, 3]), "partial_body_measures_exam"), (everybody, "not_reported")))
    put("smoking", known("smoke"), answer("SMQ020", "SMQ040"))
    put("alcohol", known("alcohol"), first(((d["ALQ101"] == 7) | (d["ALQ110"] == 7) | (d["ALQ120Q"] == 777), "refused"), ((d["ALQ101"] == 9) | (d["ALQ110"] == 9) | (d["ALQ120Q"] == 999), "do_not_know"), (everybody, "not_reported")))
    put("health_self_rated", known("health"), answer("HSD010"))
    put("told_diabetes", known("diabetes"), answer("DIQ010"))
    put("walking_difficulty", known("mobility").replace("no limitations", "not asked"), answer("PFQ061B", "PFQ061C"))
    for name, (c, raw) in DISEASES.items():
        put(name, known(c), answer(raw))
    put("bronchitis", known("bronchitis"), answer("MCQ160K", "MCQ170K"))

    put("monitor_data", np.where(has, "yes", "no"))
    hand = plain(d["PAXHAND"])
    put("monitor_on_nondominant_hand", hand.map({"1": "yes", "2": "no"}), np.where(has, "hand_unknown", "no_monitor_data"))
    put("days_with_record", rec.reshape(-1, 9).sum(axis=1))
    put("valid_days", count)
    none = np.where(has, "no_valid_day", "no_monitor_data")
    put("steps_main_median_per_day", v["a"].to_numpy(), none)
    put("steps_second_median_per_day", v["b"].to_numpy(), none)
    put("waking_wear_hours_per_day", v["h"].to_numpy(), none)
    put("mortality_linked", np.where(linked, "yes", "no"))
    put("outcome_died", d["MORTSTAT"].where(linked).map({1: "yes", 0: "no"}), np.where(linked, "not_reported", "not_eligible_for_linkage"))
    put("outcome_followup_months", d["PERMTH_INT"].where(linked), np.where(linked, "not_reported", "not_eligible_for_linkage"))
    put("any_value_filled_in_flag", 0)

    small = p["sex"] + "|" + age_group(p)
    cell = small + "|" + race5(p)
    n = pd.Series(main).groupby(cell).transform("sum")
    cell = cell.where(n >= MIN_N, small + "|joined")
    w = p["survey_weight"]
    put("survey_weight_for_missing", (w * w.groupby(cell).transform("sum") / w.where(main, 0).groupby(cell).transform("sum")).where(main), "not_in_main_sample")
    skew = {c: float(p[c].skew()) for c in MAY_BE_LOGGED}
    for c in MAY_BE_LOGGED:
        if skew[c] > 1 and (p[c].dropna() > 0).all():
            put("log_" + c, np.log(p[c]), p[c + "_missing_reason"].to_numpy())
    p.attrs.update(cell=cell.tolist(), skewness=skew)
    return p, days, aside


def age_group(p):
    return pd.cut(p["age"], [39, 59, 69, 200], labels=["40-59", "60-69", "70+"]).astype(str)


def race5(p):
    return p["race_hispanic_origin"].replace({"Other Hispanic": "Other", "Other or multiracial": "Other"})


def rule(c):
    """(data type, allowed values, minimum, maximum, whole numbers) of a column."""
    if c.startswith("log_"):
        lo, hi = SPEC[c[4:]][2][:2]
        return "decimal", None, float(np.log(max(lo, 1))), float(np.log(hi)), False
    a = SPEC[c][2]
    if isinstance(a, tuple):
        return "whole number" if len(a) == 3 else "decimal", None, a[0], a[1], len(a) == 3
    return ("whole number", a, 0, 1, True) if a == [0, 1] else ("text", a, None, None, False)


def dictionary(p, days):
    rows, f = [], lambda v: "" if v is None else f"{v:.10g}"
    for table, x in (("people", p), ("days", days)):
        for c in x.columns:
            if c.endswith("_missing_reason"):
                base = c.removesuffix("_missing_reason")
                kind, allowed, lo, hi, text, made = "text", sorted(set(x[c]) - {""}), None, None, f"Why {base} is empty", "answers and status codes of the survey"
            else:
                kind, allowed, lo, hi, _ = rule(c)
                text, made, _, unit = SPEC[c.removeprefix("log_")]
                text, made = (f"Natural logarithm of {c[4:]}", f"ln({c[4:]}); made because its skewness is above 1") if c.startswith("log_") else (text + (f" ({unit})" if unit else ""), made)
            rows.append({"table": table, "name": c, "data type": kind, "description": text, "allowed values": "; ".join(map(str, allowed or [])), "minimum": f(lo), "maximum": f(hi), "personal data": "no",
                         "required": "no" if x[c].isna().any() or c.endswith("_missing_reason") else "yes", "SCHARE core element": "yes" if c in CORE else "no", "made from": made})
    return pd.DataFrame(rows)


def check(p, days, aside, dic):
    bad, gaps = [], []
    for x in (p, days):
        for c in x.columns:
            v = x[c].dropna()
            if c.endswith("_missing_reason"):
                bad += [c] if not set(v) <= set(REASONS) | {""} else []
                continue
            if c.removeprefix("log_") not in SPEC:
                bad.append(c)
                continue
            _, allowed, lo, hi, whole = rule(c)
            bad += [c] if (not set(v) <= set(allowed) if allowed is not None else len(v) and (v.min() < lo or v.max() > hi or (whole and (v % 1 != 0).any()))) else []
            why = c + "_missing_reason"
            gaps += [c] if (((x[why] != "") != x[c].isna()).any() if why in x else x[c].isna().any()) else []
    cell = pd.Series(p.attrs["cell"])
    a, b = p["survey_weight"].groupby(cell).sum(), p["survey_weight_for_missing"].fillna(0).groupby(cell).sum()
    v = days[days["day_status"] == "valid"].groupby("person_id")[["steps_main", "steps_second"]].median().reindex(p["person_id"])
    same = all(np.allclose(v[k].to_numpy(), p[c].to_numpy(), equal_nan=True) for k, c in (("steps_main", "steps_main_median_per_day"), ("steps_second", "steps_second_median_per_day")))
    return [("every column is in the dictionary, and only those", sorted(dic["table"] + "." + dic["name"]) == sorted([f"people.{c}" for c in p] + [f"days.{c}" for c in days])),
            (f"every value is allowed {bad or ''}", not bad), (f"every empty value has a reason, and no other has {gaps or ''}", not gaps),
            ("no sampling unit in two parts of the split", p.groupby(["survey_stratum", "survey_unit"])["split"].nunique().max() == 1),
            ("second weights add up to the first in every cell", bool(np.allclose(a, b, rtol=1e-9))),
            ("nine rows for each person", p["person_id"].is_unique and len(days) == 9 * len(p) and (days.groupby("person_id")["day_number"].nunique() == 9).all() and set(days["person_id"]) == set(p["person_id"])),
            ("medians in the people table come out of the days table", same), ("minutes recorded each day equal the CDC day file", bool(aside["same_minutes"].all())),
            ("no steps without a waking minute of wear", not (days["steps_main"].notna() & ~(days["waking_wear_minutes"] > 0)).any()), ("nothing filled in", bool((p["any_value_filled_in_flag"] == 0).all()))]


# ---------- the module's numbers, from the saved tables alone ----------
def model_frame(folder, weight):
    p = pd.read_csv(os.path.join(folder, "people.csv"), dtype={"dataset_version": str}, low_memory=False, keep_default_na=False, na_values=[""])
    x = p[p["in_main_sample"] == 1].reset_index(drop=True)
    u = lambda c: x[c].fillna("unknown")
    b = x["bmi_kg_m2"]
    m = pd.DataFrame({"time": x["outcome_followup_months"], "event": (x["outcome_died"] == "yes").astype(float), "w": x[weight] / x[weight].mean(), "age": x["age"], "female": (x["sex"] == "female").astype(float), "valid_days": x["valid_days"],
                      "SDMVSTRA": x["survey_stratum"], "SDMVPSU": x["survey_unit"], "main": x["steps_main_median_per_day"], "second": x["steps_second_median_per_day"],
                      "race": x["race_hispanic_origin"].map({"Non-Hispanic White": "NH white", "Non-Hispanic Black": "NH black", "Mexican American": "Mexican American"}).fillna("Other"),
                      "educ": x["education_survey"].map(dict(zip(EDU.values(), ("<HS", "<HS", "HS", ">HS", ">HS")))).fillna("unknown"), "alcohol": u("alcohol"), "smoke": u("smoking"), "health": u("health_self_rated"), "diabetes": u("told_diabetes"),
                      "bmi_cat": np.select([b < 25, b < 30, b >= 30], ["normal", "overweight", "obese"], "unknown"), "mobility": u("walking_difficulty").replace("not asked", "no limitations"), "bronchitis": u("bronchitis"),
                      **{c: u(name) for name, (c, _) in DISEASES.items()}})
    return p, m


def numbers(folder, levels, weight="survey_weight", which=None):
    p, m = model_frame(folder, weight)
    jobs = [(alg, kind) for alg in levels for kind in levels[alg] if which is None or (alg, kind) == which]
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(lambda j: independent.model(m.assign(steps=m[{MAIN: "main", SECOND: "second"}[j[0]]]), levels[j[0]][j[1]]), jobs))
    out = dict(examined=len(p), with_monitor_data=int((p["monitor_data"] == "yes").sum()), with_a_valid_day=int((p["valid_days"] >= 1).sum()), main_sample=len(m), deaths=int(m["event"].sum()))
    for (alg, kind), r in zip(jobs, got):
        out[f"mean steps, {alg}"] = round(r["mean_steps"])
        out |= {f"{alg}, {kind}, {k}": [round(float(r["hr"][k][q]), 3) for q in ("hr", "lo", "hi")] for k in ("middle", "high")}
    return out


def published():
    o = json.load(open(os.path.join(HERE, "..", "steps_mortality", "results", "independent_2011_2014.json"), encoding="utf-8"))
    f, R = o["flow"], o["results"]
    levels = {a: {k: R[a][k]["levels"] for k in ("matched", "as_printed")} for a in (MAIN, SECOND)}
    out = dict(examined=f["examined_age40"], with_monitor_data=f["with_monitor_record"], with_a_valid_day=f["with_a_valid_day"], main_sample=R[MAIN]["matched"]["n"], deaths=R[MAIN]["matched"]["deaths"])
    for a in levels:
        for kind in levels[a]:
            out[f"mean steps, {a}"] = round(R[a][kind]["mean_steps"])
            out |= {f"{a}, {kind}, {k}": [R[a][kind]["hr"][k][q] for q in ("hr", "lo", "hi")] for k in ("middle", "high")}
    return out, levels


# ---------- documents ----------
def groups(p):
    race, ag, pir = race5(p), age_group(p), p["income_to_poverty_ratio"]
    g = [("All", np.ones(len(p), bool)), ("Men", p["sex"] == "male"), ("Women", p["sex"] == "female")] + [(k, ag == k) for k in ("40-59", "60-69", "70+")]
    g += [(a, race == k) for a, k in (("NH White", "Non-Hispanic White"), ("NH Black", "Non-Hispanic Black"), ("NH Asian", "Non-Hispanic Asian"), ("Mexican American", "Mexican American"), ("Other", "Other"))]
    return [(n, np.asarray(m, bool)) for n, m in g + [("Income < 1.3", pir < 1.3), ("Income 3.5+", pir >= 3.5), ("Difficulty walking", p["walking_difficulty"] == "yes")]]


def share(hit, of, w=None):
    """Percent; None if either side stands for fewer than 11 people."""
    hit, of = np.asarray(hit, bool), np.asarray(of, bool)
    a, n = int((hit & of).sum()), int(of.sum())
    if n < SUPPRESS or few(a) or few(n - a):
        return None
    return round(100 * (float(w[hit & of].sum() / w[of].sum()) if w is not None else a / n), 1)


def facts(p, days, aside):
    w, main, G = p["survey_weight"].to_numpy(), (p["in_main_sample"] == 1).to_numpy(), groups(p)
    w2 = p["survey_weight_for_missing"].fillna(0).to_numpy()
    n4 = (p["valid_days"] < 4).to_numpy()
    pir, health, walk = p["income_to_poverty_ratio"], p["health_self_rated"], p["walking_difficulty"]
    away = {}
    for name, hit, of in (("income below 1.3", pir < 1.3, pir.notna()), ("difficulty walking", walk == "yes", walk.notna()), ("fair or poor health", health == "fair/poor", health.notna())):
        away[name] = dict(everybody=share(hit, of, w), main_sample=share(hit, of & main, w), main_sample_second_weight=share(hit, of & main, w2))
    f = w2[main] / w[main]
    c = lambda s: int(s) if s >= SUPPRESS or s == 0 else "under 11"
    ok = days["day_status"] == "valid"
    both = days[ok]
    return dict(not_in_main_sample={n: share(~main, m) for n, m in G}, fewer_than_4_valid_days={n: share(n4, m) for n, m in G}, no_monitor_data={n: share(p["monitor_data"] == "no", m) for n, m in G}, balance=away,
                weight_factor=dict(lowest=round(float(f.min()), 2), highest=round(float(f.max()), 2)), cells=len(set(p.attrs["cell"])), day_status={k: c(v) for k, v in days["day_status"].value_counts().items()},
                days_without_waking_wear=c((days["steps_main_missing_reason"] == "no_waking_wear").sum()), days_over_30000_steps=c(days["over_30000_steps_flag"].sum()), dominant_hand=c((p["monitor_on_nondominant_hand"] == "no").sum()),
                median_steps_valid_days=dict(main=round(float(both["steps_main"].median())), second=round(float(both["steps_second"].median()))), wake_minutes_equal_cdc_day_file=round(100 * float(aside["same_wake"][aside["recorded"]].mean()), 1),
                days_whose_validity_would_change=c(aside["other_verdict"].sum()), age_80_or_over=c(p["age_topcoded_flag"].sum()), income_5_or_more=c(p["income_topcoded_flag"].sum()), income_empty=share(pir.isna(), np.ones(len(p), bool)),
                other_or_multiracial=c((p["race_hispanic_origin"] == "Other or multiracial").sum()), health_empty=share(health.isna(), np.ones(len(p), bool)), walking_not_asked=share(walk == "not asked", np.ones(len(p), bool)),
                education_core_filled=share(p["education"].notna(), np.ones(len(p), bool)), raceeth_filled=share(p["raceeth"].notna(), np.ones(len(p), bool)))


def biases_page(o):
    f, a, b = o["facts"], o["main_numbers"], o["with_the_second_weight"]
    m, k = f["not_in_main_sample"], f"{MAIN}, matched, middle"
    lo, hi = (pick(("NH White", "NH Black", "NH Asian", "Mexican American", "Other"), key=m.get) for pick in (min, max))
    hr = lambda v: f"{v[0]:.2f} ({v[1]:.2f} to {v[2]:.2f})"
    left = "; ".join(f"{n}: {v['everybody']}% of everybody, {v['main_sample']}% with the first weight, {v['main_sample_second_weight']}% with the second" for n, v in f["balance"].items())
    B = [("Some groups were sampled more than others", "corrected", "Survey weights, strata and sampling units are in the table and must be used"),
         ("Who wears the monitor is not chance", "in part", f"{m['All']}% of adults are not in the main sample. By race and Hispanic origin: from {m[lo]}% ({lo}) to {m[hi]}% ({hi}). By income: below 1.3 times the poverty line {m['Income < 1.3']}%, 3.5 or more {m['Income 3.5+']}%. "
          f"A second weight lets similar people stand for them (factor {f['weight_factor']['lowest']} to {f['weight_factor']['highest']}). Mean steps {a['mean steps, ' + MAIN]:,} become {b['mean steps, ' + MAIN]:,}; hazard ratio {hr(a[k])} becomes {hr(b[k])}"),
         ("The second weight does not know income, walking or health", "not corrected", left), ("Why a person has no monitor data is unknown", "not corrected", f"{f['no_monitor_data']['All']}% have none. Refusal, a monitor not sent back or damage: the survey does not say which"),
         ("People who were not examined at all, or live in institutions", "in part", "The survey's own weights allow for people who refused; people in institutions are not in the survey"),
         ("A rule for valid days leaves out some groups more than others", "not corrected", f"Under a rule of 4 valid days {f['fewer_than_4_valid_days']['All']}% would be out ({f['fewer_than_4_valid_days']['Income < 1.3']}% with low income, {f['fewer_than_4_valid_days']['Income 3.5+']}% with high). The table keeps all days, so that another rule can be tried"),
         ("The step count depends on the algorithm", "not corrected", f"Median on the same valid days: {f['median_steps_valid_days']['main']:,} steps with the main algorithm, {f['median_steps_valid_days']['second']:,} with the second. Both are given; neither is called true"),
         ("A wrist monitor may miss steps with a walker, a cane or a cart", "not corrected", "The table does not say who uses one; difficulty walking is given, where it was asked"), ("A research monitor is not a phone or a consumer watch", "not corrected", "Nothing here holds for another device"),
         ("Illness lowers steps and raises the risk of death", "not corrected", "An association in this table is not an effect of walking. The module also reports the result without the first 24 months"),
         ("Difficulty walking was not asked of everybody", "not corrected", f"{f['walking_not_asked']}% were not asked (under 60, no limitation reported) and are marked so; the module counts them as without difficulty"),
         ("Groups too broad to see everybody", "not corrected", f"{f['other_or_multiracial']} adults are \"other or multiracial\", among them American Indian and Alaska Native people; no core answer is given for them"),
         ("Ages from 80 and incomes from 5 times the poverty line are cut off", "not corrected", f"{f['age_80_or_over']:,} and {f['income_5_or_more']:,} adults, flagged"),
         ("Health, illnesses, smoking and drinking are self-reported", "not corrected", f"General health is empty for {f['health_empty']}% and income for {f['income_empty']}%. Not filled in")]
    c = lambda s: sum(y == s for _, y, _ in B)
    return "\n".join([f"# Known biases, and what was done about each (steps dataset {VERSION})", "", "Written by `ai_ready_steps.py`; numbers from `results/build.json`. *Corrected* means that the usual method was applied, not that no bias is left. Shares of people are plain; the comparison of the two weights is weighted.", "",
                      "| Bias | What was done | How large, and how |", "|---|---|---|"] + [f"| {x} | **{y}** | {t} |" for x, y, t in B] + ["", f"{len(B)} biases: {c('corrected')} corrected, {c('in part')} in part, {c('not corrected')} not corrected."]) + "\n"


def fields_page(p, days, dic):
    G, w = groups(p), p["survey_weight"].to_numpy()
    head = lambda t: ["", t, "", "| Field | " + " | ".join(n for n, _ in G) + " |", "|---|" + "---|" * len(G)]
    show = lambda v: "-" if v is None else f"{v:,.1f}"
    L = [f"# How each field was made, and how it differs by group (steps dataset {VERSION})", "", "Written by `ai_ready_steps.py`. NHANES 2011-2014, adults 40 and over who were examined. Averages and shares use the survey weight; \"empty\" and day shares are plain. Under 11 people on either side: not shown. "
         "SCHARE's slides do not define \"pre-model explainability\"; this page is DBbun's reading of it.", "", "## Where each field comes from", "", "| Field | Meaning | Made from |", "|---|---|---|"]
    L += [f"| {'days: ' if d['table'] == 'days' else ''}`{d['name']}` | {d['description']} | {d['made from']} |" for _, d in dic[~dic["name"].str.endswith("_missing_reason")].iterrows()]
    used = sorted({v for x in (p, days) for c in x.columns if c.endswith("_missing_reason") for v in x[c].unique()} - {""})
    L += ["", "## Reason codes for empty values", "", "| Code | Meaning |", "|---|---|"] + [f"| `{k}` | {REASONS[k]} |" for k in used] + head("## Averages by group")
    for c in ("age", "income_to_poverty_ratio", "bmi_kg_m2", "valid_days", "waking_wear_hours_per_day", "steps_main_median_per_day", "steps_second_median_per_day"):
        v = p[c].to_numpy(float)
        cells = [float(np.average(v[m & ~np.isnan(v)], weights=w[m & ~np.isnan(v)])) if (m & ~np.isnan(v)).sum() >= SUPPRESS else None for _, m in G]
        L.append(f"| `{c}` | " + " | ".join(map(show, cells)) + " |")
    L += head("## Shares by group, % of people with an answer")
    for c, a in (("health_self_rated", "fair/poor"), ("walking_difficulty", "yes"), ("told_diabetes", "yes"), ("smoking", "current"), ("outcome_died", "yes")):
        L.append(f"| `{c}` = {a} | " + " | ".join(show(share(p[c] == a, m & p[c].notna().to_numpy(), w)) for _, m in G) + " |")
    L += head("## Days by status, % of the seven full days asked for (days 2 to 8)")
    full = days[days["day_number"].between(2, 8)]
    st = full["day_status"].to_numpy().reshape(len(p), 7)
    for s in STATUS:
        if s != "first_or_last_day":
            hit = (st == s).sum(axis=1)
            L.append(f"| {s.replace('_', ' ')} | " + " | ".join(show(100 * hit[m].sum() / (7 * m.sum())) if (hit[m] > 0).sum() >= SUPPRESS else "-" for _, m in G) + " |")
    L += head("## Empty, % of people")
    for c in p.columns:
        if c + "_missing_reason" in p and not c.startswith("log_") and c not in ("education", "raceeth", "survey_weight_for_missing", "monitor_on_nondominant_hand"):
            L.append(f"| `{c}` | " + " | ".join(show(share(p[c].isna(), m)) for _, m in G) + " |")
    return "\n".join(L) + "\n"


def reasons_table(p, days):
    out = {}
    for t, x in (("people", p), ("days", days)):
        for c in x.columns:
            if c.endswith("_missing_reason") and not c.startswith("log_"):
                out[f"{t}.{c.removesuffix('_missing_reason')}"] = {a: int(b) if b >= SUPPRESS else "under 11" for a, b in x[c][x[c] != ""].value_counts().items()}
    return out


def outside(target):
    root = os.path.dirname(HERE)
    while not os.path.exists(os.path.join(root, ".git")) and os.path.dirname(root) != root:
        root = os.path.dirname(root)
    if os.path.dirname(root) != root and (os.path.realpath(target) + os.sep).startswith(os.path.realpath(root) + os.sep):
        sys.exit("The tables must stay outside the repository.")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def build(folder, pax, target):
    outside(target)
    os.makedirs(target, exist_ok=True)
    p, days, aside = make(read(folder, pax))
    dic = dictionary(p, days)
    checks = check(p, days, aside, dic)
    h = {n: save(x, os.path.join(target, n + ".csv")) for n, x in (("people", p), ("days", days))}
    with tempfile.TemporaryDirectory() as t:
        p2, d2, _ = make(read(folder, pax))
        checks.append(("a second build gives the same bytes", h == {n: save(x, os.path.join(t, n + ".csv")) for n, x in (("people", p2), ("days", d2))}))
    theirs, levels = published()
    ours = numbers(target, levels)
    checks += [(f"from the tables alone: {k} {ours[k]}, module {theirs[k]}", ours[k] == theirs[k]) for k in theirs]
    other = numbers(target, levels, "survey_weight_for_missing", (MAIN, "matched"))
    src = {n: sha(os.path.join(folder, n)) for n in [f"{f}_{c}.xpt" for f in FILES for c in "GH"] + ["days_2011_2014.pkl"] + [f"NHANES_{y}_MORT_2019_PUBLIC.dat" for y in ("2011_2012", "2013_2014")]}
    src |= {n: sha(os.path.join(pax, n)) for n in [f"{f}_{c}.xpt" for f in ("PAXHD", "PAXDAY") for c in "GH"]}
    train = p[p["split"] == "train"]
    o = dict(dataset="DBbun steps module, AI-ready example", version=VERSION, source="NHANES 2011-2014 public files; minute-level step counts, doi:10.13026/ram4-kc89", rows=dict(people=len(p), days=len(days)), columns=dict(people=p.shape[1], days=days.shape[1]),
             split={k: int(v) for k, v in p["split"].value_counts().items()}, checks=[dict(what=a, holds=bool(b)) for a, b in checks], main_numbers=ours, with_the_second_weight=other, facts=facts(p, days, aside),
             skewness={k: round(v, 2) for k, v in p.attrs["skewness"].items()}, missing_reasons=reasons_table(p, days), sha256=h, source_sha256=src)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    w = lambda f, s: open(os.path.join(HERE, f), "w", encoding="utf-8", newline="\n").write(s)
    w("results/build.json", json.dumps(o, indent=1, ensure_ascii=False) + "\n")
    w("results/scaling.json", json.dumps(dict(note="mean and SD of the training part only; not applied to the tables", **{c: dict(mean=round(float(train[c].mean()), 4), sd=round(float(train[c].std()), 4)) for c in ("income_to_poverty_ratio", *MAY_BE_LOGGED)}), indent=1) + "\n")
    w("BIASES.md", biases_page(o))
    w("FIELDS.md", fields_page(p, days, dic))
    dic.to_csv(os.path.join(HERE, "data_dictionary.csv"), index=False, lineterminator="\n", encoding="utf-8")
    return o


# ---------- test ----------
def fake(seed, n=6000):
    """SYNTHETIC people in the layout of the survey's files."""
    rng, f, days, mort = np.random.default_rng(seed), {}, [], []
    for c, start, strata in (("G", 62161, 90), ("H", 73557, 104)):
        q = lambda v, pr=None: rng.choice(np.array(v, float), n, p=pr)
        nan, seqn = np.nan, start + np.arange(n) // 1
        age, sex = rng.integers(20, 81, n).astype(float), q([1, 2])
        f[f"DEMO_{c}"] = pd.DataFrame(dict(SEQN=seqn, RIDSTATR=q([1, 2], [.05, .95]), RIAGENDR=sex, RIDAGEYR=age, RIDRETH1=3.0, RIDRETH3=q([1, 2, 3, 4, 6, 7]), DMDEDUC2=q([1, 2, 3, 4, 5, 7, 9], [.1, .15, .25, .28, .2, .01, .01]), INDFMPIR=np.where(rng.random(n) < .1, nan, np.minimum(rng.gamma(2, 1.3, n), 5)),
                                                RIDEXMON=1.0, WTMEC2YR=rng.uniform(5e3, 9e4, n), SDMVPSU=1.0 + np.arange(n) % 2, SDMVSTRA=strata + (np.arange(n) // 2) % 14.0))
        st = q([1, 2, 4], [.9, .05, .05])
        f[f"BMX_{c}"] = pd.DataFrame(dict(SEQN=seqn, BMDSTATS=st, BMXBMI=np.where(st == 4, nan, np.round(20 + rng.gamma(2, 4, n), 1))))
        s = q([1, 2, 9], [.45, .54, .01])
        f[f"SMQ_{c}"] = pd.DataFrame(dict(SEQN=seqn, SMQ020=s, SMQ040=np.where(s == 1, q([1, 2, 3]), nan)))
        a = q([1, 2, 9], [.7, .28, .02])
        f[f"ALQ_{c}"] = pd.DataFrame(dict(SEQN=seqn, ALQ101=a, ALQ110=np.where(a == 2, q([1, 2]), nan), ALQ120Q=np.where(a == 1, q([0, 2, 7, 9, 777, 999]), nan)))[rng.random(n) > .08]
        f[f"DIQ_{c}"] = pd.DataFrame(dict(SEQN=seqn, DIQ010=q([1, 2, 3, 9])))
        yn = lambda: q([1, 2, 9], [.08, .9, .02])
        k = yn()
        f[f"MCQ_{c}"] = pd.DataFrame({"SEQN": seqn, **{x: yn() for x in ("MCQ160B", "MCQ160C", "MCQ160F", "MCQ160G", "MCQ220")}, "MCQ160K": k, "MCQ170K": np.where(k == 1, q([1, 2]), nan)})
        f[f"HSQ_{c}"] = pd.DataFrame(dict(SEQN=seqn, HSD010=np.where(rng.random(n) < .1, nan, q([1, 2, 3, 4, 5, 9]))))
        asked = age >= 60
        f[f"PFQ_{c}"] = pd.DataFrame(dict(SEQN=seqn, PFQ061B=np.where(asked, q([1, 2, 3, 9], [.7, .2, .09, .01]), nan), PFQ061C=np.where(asked, q([1, 2, 3], [.7, .2, .1]), nan)))
        has = rng.random(n) < np.where(age >= 70, .6, .9)                          # older people wear it less: a gap to repair
        last = np.where(rng.random(n) < .9, 9, rng.integers(1, 10, n))
        f[f"PAXHD_{c}"] = pd.DataFrame(dict(SEQN=seqn, PAXSTS=np.where(has, 1.0, 2.0), PAXHAND=np.where(has, rng.choice([b"1", b"1", b"1", b"2", b"9"], n), b"")))
        i = np.repeat(np.flatnonzero(has), 9)
        d = pd.DataFrame(dict(SEQN=seqn[i], PAXDAYM=np.tile(np.arange(1, 10), int(has.sum()))))
        keep = d["PAXDAYM"].to_numpy() <= last[i]
        d, i = d[keep].reset_index(drop=True), i[keep]
        d["minutes"] = np.where(d["PAXDAYM"] == 1, 700, np.where(d["PAXDAYM"] == 9, 500, np.where(rng.random(len(d)) < .01, 900, 1440)))
        d["wear_min"] = np.where(rng.random(len(d)) < .03, 0, np.minimum(rng.integers(300, 1000, len(d)), d["minutes"]))
        level = np.clip(12000 - 130 * (age[i] - 40) + rng.normal(0, 2500, n)[i] + rng.normal(0, 900, len(d)), 200, 40000)
        d[MAIN], d[SECOND] = np.round(level) * (d["wear_min"] > 0), np.round(level * 1.3) * (d["wear_min"] > 0)
        days.append(d)
        txt = lambda v: np.array([str(int(z)).encode() for z in v], dtype=object)
        f[f"PAXDAY_{c}"] = pd.DataFrame(dict(SEQN=d["SEQN"], PAXDAYD=txt(d["PAXDAYM"]), PAXDAYWD=txt(d["PAXDAYM"] % 7 + 1), PAXTMD=d["minutes"], PAXWWMD=d["wear_min"], PAXSWMD=0, PAXNWMD=d["minutes"] - d["wear_min"], PAXUMD=0))
        dead = rng.random(n) < .1
        ok = rng.random(n) < .99
        mort.append(pd.DataFrame(dict(SEQN=seqn, ELIGSTAT=np.where(ok, 1.0, 3.0), MORTSTAT=np.where(ok, dead * 1.0, nan), PERMTH_INT=np.where(ok, np.where(dead, rng.integers(1, 70, n), 80), nan), PERMTH_EXM=nan)))
    f["days"], f["mortality"] = pd.concat(days, ignore_index=True), pd.concat(mort, ignore_index=True)
    return f


def test():
    ok = []

    def say(t, what):
        ok.append(bool(t))
        print("ok   " if t else "FAILS", what)
    f = fake(1)
    p, days, aside = make(f)
    dic = dictionary(p, days)
    for what, holds in check(p, days, aside, dic):
        say(holds, what)
    say(all(rule("log_" + c)[0] == "decimal" for c in MAY_BE_LOGGED), "a rule exists for every column that may get a log version")
    fails = lambda *a: [w for w, h in check(*a, dic) if not h]

    def changed(x, **kw):
        y = x.copy()
        y.attrs = x.attrs
        for c, (i, v) in kw.items():
            y.loc[i, c] = v
        return y
    say(any("allowed" in w for w in fails(changed(p, age=(0, 39)), days, aside)), "planted: an age of 39 is caught")
    i = days.index[days["steps_main_missing_reason"] == "no_waking_wear"][0]
    q = changed(days, steps_main=(i, 0.0), steps_main_missing_reason=(i, ""))
    say("no steps without a waking minute of wear" in fails(p, q, aside), "planted: a false zero on a day not worn is caught")
    say(any("reason" in w for w in fails(changed(p, steps_main_median_per_day_missing_reason=(p.index[p["valid_days"] == 0][0], "")), days, aside)), "planted: an empty value without a reason is caught")
    say("medians in the people table come out of the days table" in fails(changed(p, steps_main_median_per_day=(p.index[p["valid_days"] > 0][0], 1.0)), days, aside), "planted: a wrong median is caught")
    say("nine rows for each person" in fails(p, days.iloc[1:], aside), "planted: a lost day is caught")
    z = {k: (v.copy() if hasattr(v, "copy") else v) for k, v in f.items()}
    j = z["PAXDAY_G"].index[z["PAXDAY_G"]["SEQN"].isin(p["person_id"])][0]
    z["PAXDAY_G"].loc[j, "PAXTMD"] += 1
    say("minutes recorded each day equal the CDC day file" in [w for w, h in check(*make(z), dic) if not h], "planted: one minute of difference from the CDC day file is caught")
    # the module's own functions on the same synthetic files
    per = independent.per_person(f["days"], MAIN).set_index("SEQN").reindex(p["person_id"])
    say((per["valid_days"].fillna(0).to_numpy() == p["valid_days"]).all() and np.allclose(per["steps"], p["steps_main_median_per_day"], equal_nan=True) and np.allclose(per["wear_hours"], p["waking_wear_hours_per_day"], equal_nan=True), "valid days, steps and hours equal the module's own function")
    raw = pd.concat([f["PAXHD_G"], f["PAXHD_H"]]).set_index("SEQN").loc[p["person_id"]]
    say(((p["steps_main_median_per_day_missing_reason"] == "no_monitor_data").to_numpy() == (raw["PAXSTS"] == 2).to_numpy()).all(), "no monitor data: the reason follows the survey's status")
    a = pd.concat([f["ALQ_G"], f["ALQ_H"]]).set_index("SEQN").reindex(p["person_id"])
    say(((p["alcohol_missing_reason"] == "refused").to_numpy() == (a["ALQ120Q"] == 777).to_numpy()).all() and (p.loc[a["ALQ120Q"].isin([7, 9]).to_numpy(), "alcohol"] == "current").all(), "alcohol: 777 is a refusal, 7 and 9 are days")
    m = (p["in_main_sample"] == 1).to_numpy()
    mean = lambda w, k: float(np.average(p["age"][k], weights=p[w][k]))
    t, b, c = mean("survey_weight", np.ones(len(p), bool)), mean("survey_weight", m), mean("survey_weight_for_missing", m)
    say(abs(c - t) < abs(b - t) / 3, f"older people without data: true mean age {t:.2f}, first weight {b:.2f}, second weight {c:.2f}")
    with tempfile.TemporaryDirectory() as d:
        h = [save(x, os.path.join(d, k + ".csv")) for k, x in (("people", p), ("days", days))]
        p2, d2, _ = make(fake(1))
        say(h == [save(x, os.path.join(d, k)) for k, x in (("a", p2), ("b", d2))], "two builds, same bytes")
        o = numbers(d, {MAIN: {"matched": [4000, 8000, 12000]}})
        say(o["main_sample"] == m.sum() and o["mean steps, " + MAIN] == round(float(np.average(p["steps_main_median_per_day"][m], weights=p["survey_weight"][m]))), "numbers from the saved tables")
        fx = facts(p, days, aside)
        both = {**o, f"mean steps, {MAIN}": 1}
        say("not corrected" in biases_page(dict(facts=fx, main_numbers=o, with_the_second_weight=both)) and len(fields_page(p, days, dic)) > 1000 and reasons_table(p, days), "the pages can be written")
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        sys.exit(0 if test() else 1)
    if len(sys.argv) == 5 and sys.argv[1] == "build":
        o = build(*sys.argv[2:])
        for c in o["checks"]:
            print("ok   " if c["holds"] else "FAILS", c["what"])
        sys.exit(0 if all(c["holds"] for c in o["checks"]) else 1)
    sys.exit(__doc__)
