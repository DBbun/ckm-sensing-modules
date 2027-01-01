"""Tests of module 1's new parts, on synthetic data and saved files only. Under a minute.
DBbun LLC. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Run: python -I steps_mortality/test_module.py"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_module   # noqa: E402
import companion as c  # noqa: E402
import run            # noqa: E402

n = 0


def check(what, ok):
    global n
    n += 1
    assert ok, what


I, src, load = c.load("inputs.json"), c.load("source_ir.json"), build_module.load
A = c.assumptions({})
P = c.people(I, src, A)
S = P[c.DAYS].to_numpy(float)

# the people: marked, built-in values come out, same seed same people
check("marked synthetic, numbers no survey uses", (P["synthetic"] == 1).all() and P["id"].min() >= 9_000_001 and P["id"].is_unique and len(P) == 4840)
check("women and mean steps as in the paper", abs((P["sex"] == "Women").mean() * 100 - 53.5) < 0.05 and abs(np.nanmedian(S, axis=1).mean() - 9124) < 1)
saved = pd.read_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), keep_default_na=False, na_values=[""])
check("saved file is seed 1", np.allclose(saved[c.DAYS].to_numpy(float), S, equal_nan=True) and saved["months"].equals(P["months"]) and "ill_hidden" not in saved)
check("another seed, other people", not np.allclose(np.nan_to_num(c.people(I, src, c.assumptions(dict(seed=2)))[c.DAYS].to_numpy(float)), np.nan_to_num(S)))
b = c.curve([4000, 8000, 12000], 0.49, 0.35)
check("the true curve passes through the two hazard ratios", np.allclose(np.exp(b), [1, 0.49, 0.35]))
check("no count under 30 people in the inputs", I["cell_minimum"] == 30 and min(v["n"] for v in I["steps_on_that_scale"].values()) >= 30)

# the survey layout is read back as it was written
base = c.recorded(A, I, src)
check("every trait comes back from the survey codes", all((base[k].to_numpy() == P[k].to_numpy()).all() for k in run.CAT_COVS) and (base["age"].to_numpy() == P["age"].to_numpy()).all())
check("valid days and the median come back", (base["valid_days"].to_numpy() == (~np.isnan(S)).sum(axis=1)).all() and np.allclose(base["steps"], np.nanmedian(S, axis=1)))

# the changes
ch = lambda **k: c.change(P, c.assumptions(k))[c.DAYS].to_numpy(float)                              # noqa: E731
check("30% fewer steps", abs(np.nansum(ch(counted=0.7)) / np.nansum(S) - 0.7) < 0.001)
w = (P["mobility"] == "yes").to_numpy()
q = ch(counted_if_difficulty_walking=0.4)
check("40 of 100 steps with difficulty walking, others unchanged", abs(np.nansum(q[w]) / np.nansum(S[w]) - 0.4) < 0.001 and np.allclose(q[~w], S[~w], equal_nan=True) and 0.05 < w.mean() < 0.3)
check("one worn day", ((~np.isnan(ch(worn_days=1))).sum(axis=1) == 1).all())
q = ch(entry_errors=0.01)
who = np.nanmax(q / np.maximum(S, 1), axis=1) > 5
check("one day ten times too high in 1 person of 100", 0.005 < who.mean() < 0.016 and (np.nansum(q != S, axis=1)[who] - np.isnan(S[who]).sum(axis=1) == 1).all())
Q = c.people(I, src, c.assumptions(dict(ill=0.2, ill_risk=5.0, hazard_ratio_8000=1.0, hazard_ratio_12000=1.0)))
check("hidden illness: 1 in 5, and they die more", abs(Q["ill_hidden"].mean() - 0.2) < 0.02 and Q["died"][Q["ill_hidden"]].mean() > 1.8 * Q["died"][~Q["ill_hidden"]].mean())
check("the overall death rate is kept", abs(Q["died"].mean() - P["died"].mean()) < 0.03)
for bad in (dict(worn_days=0), dict(no_effect_in="women"), dict(color="red")):
    try:
        c.change(P, c.assumptions(bad))
        check(f"refused: {bad}", False)
    except ValueError:
        check(f"refused: {bad}", True)

# check 2 sees one wrong day
check("check 2 passes on sound people", run.ranges_ok(base, c.MONTHS))
x = base.copy()
x.loc[x.index[0], "most_steps_in_a_day"] = 90000
check("check 2 fails on one wrong day, although the median is fine", not run.ranges_ok(x, c.MONTHS))

# scoring by the entry's rule
r = load("results/rerun_2005_2006.json")["main_2015"]
s3 = c.score(r, src)
hit = {k["value"]: k["matched"] for k in s3}
check("15 values, and the two hazard ratios miss", len(s3) == 15 and not hit["hr_8000"] and not hit["hr_12000"] and hit["mean_steps"])
z = json.loads(json.dumps(r))
z["mean_steps"], z["hr_vs_4000"]["8000"] = 9124 * 1.06, dict(hr=0.50, lo=0.45, hi=0.56)
h2 = {k["value"]: k["matched"] for k in c.score(z, src)}
check("6% off misses, an interval that holds both matches", not h2["mean_steps"] and h2["hr_8000"])
C3 = load("results/check3.json")
check("every miss has a cause, and the saved score is this one", all(k["matched"] or k["cause"] for k in C3["values"]) and [k["matched"] for k in C3["values"]] == [k["matched"] for k in s3])

# the function
o = c.run_companion(counted=0.7, seed=3)
check("the function returns a labeled projection", o["label"].startswith("projected") and o["check2"] and 0.3 < o["printed"]["middle"]["hr"] < 0.75 and "same_places" in o)
o = c.run_companion(no_effect_in="men", seed=3)
check("a planted gap is reported", o["planted_group"]["group"] == "Men" and o["planted_group"]["hr"] > 0.8)

# saved results, FHIR, the list of parts
SC = load("results/scenarios.json")
check("all conditions set in advance hold", all(SC["must_hold"].values()) and set(SC["scenarios"]) == set(c.SCENARIOS))
B, R = load("fhir/SYNTHETIC_people_bundle.json"), load("fhir/population_result_bundle.json")
obs = [e["resource"] for e in B["entry"] if e["resource"]["resourceType"] == "Observation"]
check("FHIR people: 42 days, each with a value or a reason, all tagged as test data", len(obs) == 42 and all(("valueQuantity" in k) != ("dataAbsentReason" in k) and k["meta"]["security"][0]["code"] == "HTEST" for k in obs) and any("dataAbsentReason" in k for k in obs))
rep = [e["resource"] for e in R["entry"] if e["resource"]["resourceType"] == "MeasureReport"]
N = load("results/independent_2011_2014.json")["results"]
got = {m["group"][0]["measureScore"]["value"] for m in rep}
check("FHIR results are the saved ones", got == {round(r["hr_vs_4000"]["8000"]["hr"], 3), *(round(v["matched"]["hr"]["middle"]["hr"], 3) for v in N.values())})
check("no group under 11 in FHIR", all(t["population"][0]["count"] >= 11 for m in rep for g in m["group"] for s in g.get("stratifier", []) for t in s["stratum"]))
M = load("module.json")
g = subprocess.run(["git", "-C", HERE, "check-ignore", *[f for fs in build_module.PARTS.values() for f in fs]], capture_output=True, text=True)
check(f"no part is left out of git: {g.stdout.split()}", g.returncode != 0)
check("module.json: every part as written", all(build_module.sha(f) == h for fs in M["parts"].values() for f, h in fs.items()) and set(M["parts"]) == set(build_module.PARTS))
check("status follows the rule", M["status"] == "complete, with an independent check" and all(v for k, v in M["release_rule"].items() if k.endswith("passes")) and M["fhir_validation"]["errors"] == 0)
T = open(os.path.join(HERE, "report", "module1_report.html"), encoding="utf-8").read()
text = re.sub(r"<[^>]+>|data:image[^\"]+", " ", T)
check("the report says what it must", all(t in text for t in ("not proof that walking prevents death", "projections, not evidence", "cannot rule out that illness")) and " nan" not in text)
print(f"module 1: {n} tests passed")
