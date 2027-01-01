"""Tests of module 8, on synthetic data and saved files only. Under a minute.
DBbun LLC. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Run: python -I home_cuff/test_module.py"""
import json
import os
import re
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_module    # noqa: E402
import companion as c  # noqa: E402
import home_cuff       # noqa: E402
import make_docs       # noqa: E402
import run             # noqa: E402
from companion import oc  # noqa: E402

n = 0


def check(what, ok):
    global n
    n += 1
    assert ok, what


home_cuff._self_test()
I, load = run.load("inputs.json"), run.load
t, ok = c.recorded(I, c.assumptions({}))

# the people: marked, same seed same people, built-in values come out
saved = pd.read_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"))
check("marked synthetic, 1,279 people", (saved["synthetic"] == 1).all() and saved["id"].min() >= 9_000_001 and saved["id"].is_unique and len(saved) == 1279)
check("the saved file is seed 1", np.allclose(saved["home_systolic"], t["hs"], atol=0.051) and np.array_equal(saved["monitor_diastolic"], t["md"]))
check("another seed, other people", not np.allclose(c.people(I, c.assumptions(dict(seed=2)))["ms"], c.people(I, c.assumptions({}))["ms"]))
check("inputs: every number is there, none from under 30 people", "NaN" not in json.dumps(I) and I["between_sessions"]["people"] >= 30)
b, _ = c.recorded(I, c.assumptions(dict(size=20)))
for s in run.SITES:
    x, p = b[b["country"] == s], oc.PAPER[s]
    check(f"{s}: averages and spreads come back in many people", all(abs(x[k].mean() - v) < 0.6 for k, v in dict(hs=p["ms"][0] + c.SHIFT[s], hd=p["hd"][0], ms=p["ms"][0], md=p["md"][0]).items()) and all(abs(x[k].std() / p[k][1] - 1) < 0.04 for k in ("hs", "hd", "ms", "md")))
    got = np.corrcoef(np.column_stack([np.log(x["hs"]), x["hd"], np.log(x["ms"]), x["md"]]).T)
    check(f"{s}: the correlations come back", np.abs(got - np.array(I["correlations"][s])).max() < 0.03)
check("the cuff's range", ok and home_cuff.possible(*[c.readings(I, c.people(I, c.assumptions({})), c.assumptions({}))[k] for k in ("systolic", "diastolic")]).all())

# the changes
d = lambda q: (q["hs"] - q["ms"]).mean()                                        # noqa: E731
change = lambda **k: c.recorded(I, c.assumptions(k))                            # noqa: E731
check("5 low moves the average by 5", abs(d(change(cuff_shift=-5.0)[0]) - d(t) + 5) < 0.1)
check("first day left out: a higher first day changes nothing", np.allclose(change(first_day_higher=5.0)[0]["hs"], t["hs"]))
check("first day kept: it does", 0.4 < d(change(first_day_higher=5.0, keep_first_day=True)[0]) - d(t) < 1.2)
check("nicer readings only: lower averages, fewer valid people", d(change(high_readings_lost=0.25)[0]) < d(t) - 4 and len(change(high_readings_lost=0.25)[0]) < len(t))
check("one cuff for all: systolic rises by the average error", abs(d(change(one_cuff_for_all=True)[0]) - d(t) - (0.538 * 4.8 + 0.199 * 19.5)) < 0.7)
check("typing errors are seen by check 2", not change(typing_errors=0.001)[1])
for bad in (dict(days=2), dict(no_rest=2), dict(color="red")):
    try:
        c.assumptions(bad)
        ok = False
    except ValueError:
        ok = True
    check(f"refused: {bad}", ok)
o = c.run_companion(days=3, seed=3)
check("the function returns a labeled projection", o["label"].startswith("projected") and o["check2"] and o["people"] == 1279)
for s in run.SITES:
    e, p = c.own_noise(s), oc.PAPER[s]
    check(f"{s}: chance errors give the three printed spreads", np.isclose(e["home"] ** 2 + e["monitor"] ** 2, e["difference"] ** 2) and np.isclose(p["hs"][1] ** 2 - e["home"] ** 2, p["ms"][1] ** 2 - e["monitor"] ** 2))

# scoring and check 4
check("a value with intervals must lie inside both", run.row("x", 5, 6, (4, 7), (4.5, 8))["matched"] and not run.row("x", 5, 6, (4, 5.5), (4.5, 8))["matched"])
check("without intervals: 5%", run.row("x", 105, 100)["matched"] and not run.row("x", 106, 100)["matched"] and not run.row("x", 0.11, 0.139, within=0.02)["matched"])
H, M = np.repeat([True, True, False, False], [40, 20, 10, 130]), np.repeat([True, False, True, False], [40, 20, 10, 130])
a = run.accuracy(H, M)[0]
check("accuracy by hand: 40 of 50, 130 of 150", np.isclose(a["sens"][0], 80) and np.isclose(a["spec"][0], 100 * 130 / 150) and np.isclose(a["dor"][0], 40 * 130 / (20 * 10)) and np.isclose(a["lrp"][0], 6))
R, S = load("results", "real.json"), run.saved_home()[0]
C4 = R["check4"]
check("check 3: 78 values, 20 of them new, all matched", R["check3"]["all"] == dict(matched=78, of=78) and R["check3"]["counts"]["check 3, new"]["of"] == 20)
check("check 4 follows its rule", all(r["fault"] == ((r["outcome"] == "contradicted" and not r.get("contradicted_in_print")) or (r["outcome"] == "unclear" and bool(r["clear_in_the_papers_own_interval"]))) for r in C4["claims"]) and C4["result"] == ("fail" if any(r["fault"] for r in C4["claims"]) else "pass"))
check("the first result is kept, and claim e is contradicted in Kenya, in print too", C4["first_result"]["result"] == "fail" and C4["wider_than_the_papers_numbers"] and [(r["claim"], r["country"]) for r in C4["claims"] if r["outcome"] == "contradicted"] == [("e", "Kenya")])
check("printed difference by hand: 84.6 (80.7-88.5) minus 77.9 (72.7-83.1)", next(r for r in C4["claims"] if r["claim"] == "e")["papers_interval"] == [6.7, 0.2, 13.2])
AP = R["check3"]["appendix"]
check("appendix: 58 values, every miss has its cause", AP["of"] == len(AP["values"]) == 58 and AP["matched"] == sum(r["matched"] for r in AP["values"]) and all("cause" in r for r in AP["values"] if not r["matched"]))
check("by age: six tests, all reported", len(C4["by_age_from_print_only"]) == 6)
check("labels are those of open_cuffs", R["check5"]["labels"] == S["main_labels"])
P = load("source_ir.json")["printed"]
check("the source record equals the numbers scored", all(json.loads(json.dumps(v)) == P[s][k] for s in run.SITES for k, v in {**oc.PAPER[s], **run.NEW[s]}.items()))
SC = load("results", "scenarios.json")
check("all conditions set in advance hold", all(SC["must_hold"].values()) and set(SC["scenarios"]) == set(c.SCENARIOS))
V = load("results", "virtual_cohort.json")
check("the blind score is kept", V["counts"] == {"built from": dict(matched=18, of=18), "held out, paper": dict(matched=6, of=12), "held out, DBbun's analysis of the file": dict(matched=6, of=9)})

# FHIR, the list of parts, the report
B, Q = load("fhir", "SYNTHETIC_people_bundle.json"), load("fhir", "population_result_bundle.json")
obs = [e["resource"] for e in B["entry"] if e["resource"]["resourceType"] == "Observation"]
at = {e["fullUrl"]: e["resource"] for e in B["entry"]}
check("FHIR people: all tagged as test data", len(obs) == 6 * 16 and all(k["meta"]["security"][0]["code"] == "HTEST" for k in obs))
gone = [k for k in obs if "dataAbsentReason" in k["component"][0]]
check("one missed session, absent and not zero", len(gone) == 1 and "valueQuantity" not in gone[0]["component"][0] and all(p["valueQuantity"]["value"] > 0 for k in obs if k not in gone for p in k["component"]))
avg = [k for k in obs if "derivedFrom" in k]
check("each home average is the average of the readings it names", len(avg) == 6 and all(abs(np.mean([at[r["reference"]]["component"][0]["valueQuantity"]["value"] for r in k["derivedFrom"]]) - k["component"][0]["valueQuantity"]["value"]) < 0.051 for k in avg))
check("the message is given once, just under the limit", [130 <= k["component"][0]["valueQuantity"]["value"] < 135 for k in avg if "note" in k] == [True])
rep = [e["resource"] for e in Q["entry"] if e["resource"]["resourceType"] == "MeasureReport"]
s = {g["code"]["coding"][0]["code"]: g["measureScore"]["value"] for m in rep for g in m["group"]}
check("FHIR results are the saved ones", s["systolic-est"] == round(S["everybody"]["systolic"]["est"], 2) and s["sensitivity-est"] == round(S["everybody"]["sensitivity"]["est"][0] / 100, 3))
check("no group under 11 in FHIR", all(k["population"][0]["count"] >= 11 for m in rep for g in m["group"] for z in g["stratifier"] for k in z["stratum"]))
M = load("module.json")
g = subprocess.run(["git", "-C", HERE, "check-ignore", *[f for fs in build_module.PARTS.values() for f in fs]], capture_output=True, text=True)
check(f"no part is left out of git: {g.stdout.split()}", g.returncode != 0)
check("module.json: every part as written", all(build_module.sha(f) == h for fs in M["parts"].values() for f, h in fs.items()) and set(M["parts"]) == set(build_module.PARTS))
check("status follows the rule", M["status"] == make_docs.status(R, SC, M["fhir_validation"]["errors"])[0] and M["status"].startswith("complete") == all(M["release_rule"].values()) and M["fhir_validation"]["errors"] == 0)
text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>|data:image[^\"]+", "", open(os.path.join(HERE, "report", "module8_report.html"), encoding="utf-8").read()))
check("the report says what it must", all(k in text for k in ("Not US homes", "projections, not evidence", "is not shown to be the cuff's fault", "the published file holds no age", "failed on this at first", "wider than its own numbers", "does not mean that home cuffs are accurate", "6 of 12 held out")) and " nan" not in text and ("Status: Not released" in text) == M["status"].startswith("not"))
low = [int(x) for x in re.findall(r'"n": (\d+)', json.dumps(R)) if 0 < int(x) < 11]
check("no count under 11 that is DBbun's own", not low)
print(f"module 8: {n} tests passed")
