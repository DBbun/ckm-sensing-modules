"""Tests of module 5's new parts, on synthetic data and saved files only. Under a minute.
DBbun LLC. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Run: python -I cgm_gmi/test_module.py"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_module   # noqa: E402
import cgm            # noqa: E402
import companion as c  # noqa: E402
import run            # noqa: E402

n = 0


def check(what, ok):
    global n
    n += 1
    assert ok, what


I, src, load = c.load("inputs.json"), c.load("source_ir.json"), build_module.load
T3 = src["results"]["abs_diff_gmi_a1c"]["value"]
P, t = c.recorded(I, c.assumptions({}))

# the people: marked, same seed same people, built-in values come out
saved = pd.read_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"))
check("marked synthetic, 528 people", (saved["synthetic"] == 1).all() and saved["id"].min() >= 9_000_001 and saved["id"].is_unique and len(saved) == 528)
check("the saved file is seed 1", np.allclose(saved["gmi"], t["gmi"], atol=0.002) and np.allclose(saved["hba1c"], t["a1c"]))
check("another seed, other people", not np.allclose(c.people(I, c.assumptions(dict(seed=2)))["true_mean"], P["true_mean"]))
check("days of readings as in the paper", abs(P["days"].mean() - 48) < 2 and P["days"].min() >= 13 and P["days"].max() <= 89)
check("glucose varies by about 36% around the mean", abs(t["cv_pct"].median() - 36) < 3)
check("the readings average the person's true mean", abs((t["mean_glucose"] - P["true_mean"]).mean()) < 1.5)
check("inputs: every number is there, none from under 30 people", "NaN" not in json.dumps(I) and min(I["n"], I["sd_within_a_day"]["people"], I["sd_between_days"]["people"]) >= 30)
o = c.people(I, c.assumptions(dict(people=c.B, n=4000)))
check("the open data's people: average glucose and days come back", abs(np.log(o["true_mean"]).mean() - I["mean_glucose_log"]["mean"]) < 0.01 and abs(o["days"].mean() - I["days_worn"]["mean"]) < 0.25)

# how differences are counted (corrected 2027-01-01)
check("0.45 is not 0.5; 0.5 is, in spite of binary fractions", [cgm.agreement([7.0], [x])[">=0.5"][0] for x in (7.45, 7.5, 6.5, 6.55)] == [0, 1, 1, 0])
cuts = np.array([k / 10 for k in range(1, 11)])
paper = np.array([T3[f">={x:.1f}"][0] for x in cuts])
worst = {s: min(np.abs(200 * stats.norm.sf((cuts - s) / sd) - paper).max() for sd in np.arange(0.2, 0.8, 0.002)) for s in (0, 0.05)}
check(f"the paper's table fits counting without rounding, not with it: {worst}", worst[0] < 2 and worst[0.05] > 7)
R = load("results/rerun.json")
now, was = R["agreement_main"], R["agreement_main_before_correction"]
check("the shares before the correction are kept", was[">=0.5"]["pct"] == 51.7 and now[">=0.5"]["pct"] == 43.3 and R["correction_2027_01_01"])
inside = lambda d, k: d["lo"] <= T3[k][0] <= d["hi"] and T3[k][1] <= d["pct"] <= T3[k][2]              # noqa: E731
check("no share matches the source, before or after", not any(inside(d[k], k) for d in (now, was) for k in c.CUTS))

# the changes
def gmi(**k):
    return c.recorded(I, c.assumptions(k))[1]


check("10 mg/dL low moves GMI by 0.239", abs((gmi(sensor_shift=-10.0)["gmi"] - t["gmi"]).mean() + 0.2392) < 0.01)
x = gmi(high_lost=0.3)
check("only high readings are lost", (x["n_readings"] <= t["n_readings"]).all() and x["tar250_pct"].sum() < 0.8 * t["tar250_pct"].sum() and x["mean_glucose"].mean() < t["mean_glucose"].mean())
x = gmi(reading_errors=0.01)
check("one reading in 5 people is wrong, and check 2 sees it", (x["highest"] > run.READINGS[1]).sum() == 5 and not run.ranges_ok(x) and run.ranges_ok(t))
x = gmi(unit_errors=0.01)
check("HbA1c in the other unit, and check 2 sees it", (x["a1c"] > 20).sum() == 5 and not run.ranges_ok(x))
x = t.copy()
x.loc[0, "lowest"] = 10
check("one impossible low reading fails check 2, although the average is fine", not run.ranges_ok(x))
x = t.copy()
x.loc[0, "a1c"] = 3.8
check("a real but low HbA1c passes", run.ranges_ok(x))
d = [(lambda z: z["gmi"] - z["a1c"])(gmi(people=c.B, n=2000, gmi_too_high=v)).mean() for v in (0.0, 0.48)]
check("the same error for everyone comes back as the average", abs(d[0]) < 0.04 and abs(d[1] - d[0] - 0.48) < 0.01)
for bad in (dict(worn_days=0), dict(people="everyone"), dict(color="red"), dict(spread="wide")):
    try:
        c.assumptions(bad)
        ok = False
    except ValueError:
        ok = True
    check(f"refused: {bad}", ok)
o = c.run_companion(worn_days=10, seed=3)
check("the function returns a labeled projection", o["label"].startswith("projected") and o["check2"] and o["people"] == 528)

# saved results
C3, SC = load("results/check3.json"), load("results/scenarios.json")
again = c.check3()
check("check 3: 11 values, saved as scored now, every miss with a cause", len(C3["values"]) == 11 and again["values"] == C3["values"] and all(k["matched"] or k["cause"] for k in C3["values"]))
check("all conditions set in advance hold", all(SC["must_hold"].values()) and set(SC["scenarios"]) == set(c.SCENARIOS))
W = SC["worse_for_normal_glucose"]
check("the sentence is withdrawn by the rule, and stands nowhere as true", W["sentence_withdrawn"] and W["sorting_alone_falls_inside_all_three_real_intervals"] and "The gap is not uniform" not in open(os.path.join(HERE, "README.md"), encoding="utf-8").read())

# FHIR, the list of parts, the report
B, Q = load("fhir/SYNTHETIC_people_bundle.json"), load("fhir/population_result_bundle.json")
obs = [e["resource"] for e in B["entry"] if e["resource"]["resourceType"] == "Observation"]
day = [k for k in obs if "valueSampledData" in k]
check("FHIR people: five measures for each of six, all tagged as test data", len(obs) == 30 and all(k["meta"]["security"][0]["code"] == "HTEST" for k in obs))
v = [k["valueSampledData"]["data"].split() for k in day]
check("a day has 288 places; a missing reading is E, not zero", len(day) == 6 and all(len(k) == 288 and "0" not in k for k in v) and v[0].count("E") == 24)
rep = [e["resource"] for e in Q["entry"] if e["resource"]["resourceType"] == "MeasureReport"]
s = {g["code"]["coding"][0]["code"]: g["measureScore"]["value"] for m in rep for g in m["group"]}
check("FHIR results are the saved ones", s["difference-est"] == round(R["bias_gmi_minus_a1c"]["mean"], 3) and s["share-est"] == now[">=0.5"]["pct"] and s["sensors-est"] == round(R["sensor_comparison"]["libre_minus_dexcom_gmi"]["mean"], 3))
check("no group under 11 in FHIR", all(k["population"][0]["count"] >= 11 for m in rep for g in m["group"] for z in g.get("stratifier", []) for k in z["stratum"]))
M = load("module.json")
g = subprocess.run(["git", "-C", HERE, "check-ignore", *[f for fs in build_module.PARTS.values() for f in fs]], capture_output=True, text=True)
check(f"no part is left out of git: {g.stdout.split()}", g.returncode != 0)
check("module.json: every part as written", all(build_module.sha(f) == h for fs in M["parts"].values() for f, h in fs.items()) and set(M["parts"]) == set(build_module.PARTS))
check("status follows the rule", M["status"] == "complete, tested only on people the source did not study" and all(x for k, x in M["release_rule"].items() if k.endswith("passes")) and M["fhir_validation"]["errors"] == 0)
text = re.sub(r"<[^>]+>|data:image[^\"]+", " ", open(os.path.join(HERE, "report", "module5_report.html"), encoding="utf-8").read())
check("the report says what it must", all(k in text for k in ("This does not mean that GMI is accurate", "projections, not evidence", "The sentence is withdrawn", "blind score was 6 of 9", "after the results were known")) and " nan" not in text)
print(f"module 5: {n} tests passed")
