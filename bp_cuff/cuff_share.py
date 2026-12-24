"""Who needs the extra-large cuff? Weighted share of US adults (18+, NHANES 2017-2018 exam) by group, and how often
mercury readings of 140/90 or higher (medication not counted) are also that high on the automated cuff,
by cuff size. Descriptive, added 2026-12-23 for the worked example in the entry; not one of the module's checks.
Aggregates only; groups under 11 people suppressed.
Run: python -I bp_cuff/cuff_share.py <folder with the NHANES 2017-2018 files>"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bp   # noqa: E402
import run  # noqa: E402

x = run.build(sys.argv[1])
x = x[x["cuff_grp"].notna()].reset_index(drop=True)
D = bp.Design(x["w"].values, x["strata"].values, x["psu"].values)
xl = (x["cuff_grp"] == "Cuff extra-large").values
out = dict(data="NHANES 2017-2018 adults 18+ examined with a recorded mercury cuff size", n=len(x), n_extra_large=int(xl.sum()), share_pct={})
out["share_pct"]["Everyone"] = run.prevalence(D, xl, len(x))
for title, col in run.GROUPINGS[:5]:
    for lev in sorted(x[col].dropna().unique()):
        m = (x[col] == lev).values
        if lev == "nan" or m.sum() < run.SUPPRESS or (m & xl).sum() < run.SUPPRESS:
            continue
        out["share_pct"][f"{title} / {lev}"] = dict(n=int(m.sum()), **run.prevalence(D, xl, int(m.sum()), mask=m))
both = x[(x["ap_n"] >= 1) & (x["op_n"] >= 1)].reset_index(drop=True)
E = bp.Design(both["w"].values, both["strata"].values, both["psu"].values)
s2 = (both["ap_sbp"] >= 140) | (both["ap_dbp"] >= 90)       # readings only, medication not counted
t2 = (both["op_sbp"] >= 140) | (both["op_dbp"] >= 90)
out["of_people_at_140_90_on_mercury_pct_also_on_automated"] = {}
for lev in ("Cuff adult", "Cuff large", "Cuff extra-large"):
    m = ((both["cuff_grp"] == lev) & s2).values
    out["of_people_at_140_90_on_mercury_pct_also_on_automated"][lev] = dict(n=int(m.sum()), **run.prevalence(E, t2.values, int(m.sum()), mask=m))
with open(os.path.join(HERE, "results", "cuff_share.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2)
print(json.dumps(out, indent=1))
