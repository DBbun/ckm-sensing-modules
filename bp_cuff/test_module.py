"""Tests of module 7's new parts, on synthetic data and saved files only. About 5 seconds.
DBbun LLC. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Run: python -I bp_cuff/test_module.py"""
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import automated_cuff  # noqa: E402
import build_module   # noqa: E402
import companion as c  # noqa: E402
import fhir_export    # noqa: E402
import message_test   # noqa: E402
import run            # noqa: E402

n = 0


def check(what, ok):
    global n
    n += 1
    assert ok, what


I, src = build_module.load("inputs.json"), c.source()
A = c.assumptions({})
P = c.people(I, src, A)

# the people: marked, exact shares, planted errors come out
check("marked synthetic, numbers no survey uses", (P["synthetic"] == 1).all() and P["id"].min() >= 9_000_001 and P["id"].is_unique)
check("shares as in the paper", abs((P["sex"] == "Women").mean() * 100 - 51.1) < 0.1 and abs((P["age_group"] == "60+").mean() * 100 - 28.8) < 0.1 and abs(P["diabetes"].mean() * 100 - 13.6) < 0.1)
check("same seed, same people", P.equals(c.people(I, src, A)) and not P.equals(c.people(I, src, c.assumptions(dict(seed=2)))))
saved = pd.read_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"))
check("saved file is seed 1", np.allclose(saved["cuff_sys1"], P["cuff_sys1"]) and (saved["synthetic"] == 1).all())
b = c.errors_by_sex_and_cuff(I, src, "sbp")
check("error grows most with the extra-large cuff, more in women", b[("Women", "Cuff extra-large")] == max(b.values()) and all(b[("Women", k)] > b[("Men", k)] for k in c.CUFFS))
sd = lambda m: np.std(P[[f"{m}_sys{i}" for i in (1, 2, 3)]].mean(axis=1))
check("both methods spread alike", abs(sd("mercury") - sd("cuff")) < 1.0)

# the changes
Q = c.change(P, c.assumptions(dict(cuff="regular for everyone")))
d = (Q["cuff_sys1"] - P["cuff_sys1"]).groupby(P["cuff"]).mean()
check("regular cuff adds 0, 4.8, 19.5", np.allclose([d[k] for k in c.CUFFS], [0, 4.8, 19.5]) and Q["mercury_sys1"].equals(P["mercury_sys1"]))
Q = c.change(P, c.assumptions(dict(typing_errors=0.01)))
share = (Q[["cuff_sys1", "cuff_sys2", "cuff_sys3"]] > 270).values.mean()
check("1 in 100 typed wrong", 0.007 < share < 0.013)
R = c.change(P, c.assumptions(dict(typing_errors=0.01, range_check=True)))
check("range check removes them all", np.nanmax(R[["cuff_sys1", "cuff_sys2", "cuff_sys3"]].values) <= 270)
Q = c.change(P, c.assumptions(dict(missing=0.10, missing_if_high=0.30)))
hi = P[["cuff_sys1", "cuff_sys2", "cuff_sys3"]].mean(axis=1) >= 140
gone = Q["cuff_sys1"].isna()
check("missing 10% and 30%", abs(gone[~hi].mean() - 0.10) < 0.02 and abs(gone[hi].mean() - 0.30) < 0.05)
for bad in (dict(readings=4), dict(cuff="small"), dict(disagreement="none"), dict(color="red")):
    try:
        c.run_companion(n=500, **bad)
        check(f"refuses {bad}", False)
    except ValueError:
        check(f"refuses {bad}", True)

# the function other code calls
o = c.run_companion()
e = c.run_companion(extra_error=-4.0)
check("labeled as a projection", o["label"].startswith("projected"))
check("same error for everyone: check 5 blind, second label not", [g["check5"] for g in o["groups"]] == [g["check5"] for g in e["groups"]] and e["overall_second_label"] == "off the reference")
check("a wider margin cannot add gaps", sum(g["check5"] == "gap stated" for g in c.run_companion(margin=6.0)["groups"]) == 0)
check("labels do not depend on rounding", run.reference_label(100, 0.4, 2.006, 2.0) == "insufficient evidence" and run.reference_label(100, 0.4, 1.996, 2.0) == "close to the reference")

lab = run.difference_label
check("label against the others: inside, outside, crossing, too few on either side", [lab(100, 100, -1.9, 1.9, 2.0), lab(100, 100, 2.1, 4, 2.0), lab(100, 100, -4, -2.1, 2.0), lab(100, 100, 1, 3, 2.0), lab(29, 100, 0, 1, 2.0), lab(100, 29, 0, 1, 2.0)]
      == ["consistent", "gap stated", "gap stated", "insufficient evidence", "insufficient evidence", "insufficient evidence"])

# the message
m = message_test.message
XL = "Cuff extra-large"
check("message: only inside the window, only this cuff", m(119, 79, XL) and m(129.9, 70, XL) and not m(118.9, 70, XL) and not m(130, 70, XL) and not m(125, 80, XL) and not m(125, 70, "Cuff large")
      and m(135, 85, XL, (140, 90)) and not m(128.9, 85, XL, (140, 90)))

# whose cuff: the automated device's own size, not the mercury cuff's
real, auto = build_module.load("results/reproduction.json"), build_module.load("results/automated_cuff.json")
x = run.synthetic(n=6000)
x["cuff_auto_grp"] = np.where(np.arange(len(x)) % 3 == 0, XL, "Cuff regular")
x["op_sbp"] = x["ap_sbp"] - np.where(x["cuff_auto_grp"] == XL, 9.0, 0.0)
g = automated_cuff.analyze(x)["by_automated_cuff"]
check("a planted error of 9 comes out by the automated cuff only", abs(g[XL]["sbp"]["est"] - 9) < 0.01 and abs(g["Cuff regular"]["sbp"]["est"]) < 0.01)
check("against the others: 9 for one cuff, -9 for the other, a gap for both", abs(g[XL]["difference_from_others"]["est"] - 9) < 0.01 and abs(g["Cuff regular"]["difference_from_others"]["est"] + 9) < 0.01 and g[XL]["label"] == g["Cuff regular"]["label"] == "gap stated")
check("no difference from fewer than 30 people", all("sbp" not in v for t in ("by_automated_cuff", "by_both_cuffs", "extra_large_by_arm") for v in auto[t].values() if not isinstance(v["n"], int) or v["n"] < 30))
check("same people and overall value as check 5", auto["n"] == real["mean_difference"]["Overall"]["n"] and auto["overall"] == real["mean_difference"]["Overall"]["sbp"]["est"])
check("window is the measured difference", message_test.WINDOW == round(auto["by_automated_cuff"][XL]["sbp"]["est"]))

# FHIR
with open(os.path.join(HERE, "fhir", "SYNTHETIC_people_bundle.json"), encoding="utf-8") as f:
    B = json.load(f)
tag = lambda r: any(t["code"] == "HTEST" for t in r.get("meta", {}).get("security", []))
check("every synthetic person and reading is tagged as test data", tag(B) and all(tag(x["resource"]) for x in B["entry"] if x["resource"]["resourceType"] in ("Patient", "Observation")))
check("files are what the code makes", B == json.loads(json.dumps(fhir_export.people_bundle()[0])))
real = fhir_export.result_bundle(automated_cuff.with_rows(real, auto))[0]
counts = [p["count"] for g in real["entry"][1]["resource"]["group"] for s in g["stratifier"] for t in s["stratum"] for p in t["population"]]
check("no real group under 11 people, real result not tagged as test data", min(counts) >= 11 and not tag(real))

# the list of parts
g = subprocess.run(["git", "-C", HERE, "check-ignore", *[f for fs in build_module.PARTS.values() for f in fs]], capture_output=True, text=True)
check(f"no part is left out of git: {g.stdout.split()}", g.returncode != 0)
M, v = build_module.load("module.json"), build_module.validate(None, None)
check("validator result belongs to these files, 0 errors", v["errors"] == 0)
now, missing, failed = build_module.manifest(v)
check("no part missing, no condition failed", not missing and not failed)
stale = [f for k, fs in now["parts"].items() for f, h in fs.items() if M["parts"][k].get(f) != h]
check(f"module.json is up to date: {stale}", not stale)
check("says what it is not", M["status"] == "complete, reproduction only" and "home cuffs are untested" in M["status_meaning"])
print(f"PASS {n} checks")
