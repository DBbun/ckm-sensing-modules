"""Does a message on readings just under the limit find people whose pressure is high? Real public data (NHANES 2017-2018), aggregates only.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rule and decision: automated_cuff_protocol.md, sections 5-8, written before this code. It replaces the test of 2026-12-23, which
went by the mercury cuff. Not an independent test: the window comes from the same people. Clinic readings, not home readings.
Run: python -I bp_cuff/message_test.py <nhanes_2017_dir>        (after automated_cuff.py)
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bp   # noqa: E402
import run  # noqa: E402

LIMITS = {"130/80": (130, 80), "140/90": (140, 90)}      # the first is where US hypertension starts, and the main one here
WINDOW = 11          # mm Hg: mean difference with the automated extra-large cuff, rounded (results/automated_cuff.json; checked in main)
JUST_UNDER = 5
SIZES = ("Cuff regular", "Cuff large", "Cuff extra-large")
MESSAGE = "may read low: repeat, and confirm at the clinic"


def near(systolic, diastolic, limit, window):
    s, d = limit
    return (systolic >= s - window) & (systolic < s) & ~(diastolic >= d)


def message(systolic, diastolic, cuff, limit=LIMITS["130/80"], window=WINDOW):
    """The message for one person's automated reading, or None. cuff: the size on the automated device. No reading is altered."""
    return MESSAGE if cuff == "Cuff extra-large" and near(systolic, diastolic, limit, window) else None


def pct(D, y, m):
    n = int(m.sum())
    if n < run.SUPPRESS:
        return dict(n="<11")
    return dict(n=n, **run.prevalence(D, np.asarray(y, float), n, mask=m))


def test(x):
    b = x[(x["ap_n"] >= 1) & (x["op_n"] >= 1) & x["cuff_auto_grp"].isin(SIZES)].reset_index(drop=True)
    D = bp.Design(b["w"].values, b["strata"].values, b["psu"].values)
    S, Q, A, B = (b[k].values for k in ("op_sbp", "op_dbp", "ap_sbp", "ap_dbp"))
    out = {}
    for name, (ls, ld) in LIMITS.items():
        high, auto = (A >= ls) | (B >= ld), (S >= ls) | (Q >= ld)          # readings only, medicine not counted
        for w in (JUST_UNDER, WINDOW):
            inside = near(S, Q, (ls, ld), w)
            below = ~auto & ~inside
            for c in SIZES:
                m = (b["cuff_auto_grp"] == c).values
                i, l = pct(D, high, m & inside), pct(D, high, m & below)
                out.setdefault(name, {}).setdefault(f"within {w}", {})[c] = dict(
                    people=int(m.sum()), reached=pct(D, inside, m), high_on_mercury_in_window=i, high_on_mercury_below_window=l,
                    found_without_message=pct(D, auto, m & high), found_with_message=pct(D, auto | inside, m & high),
                    works=bool("lo" in i and "lo" in l and i["n"] >= run.MIN_N_LABEL and i["lo"] > l["hi"]))
    return dict(n=len(b), results=out)


def main(folder):
    with open(os.path.join(HERE, "results", "automated_cuff.json"), encoding="utf-8") as f:
        gap = json.load(f)["by_automated_cuff"]["Cuff extra-large"]["sbp"]["est"]
    if round(gap) != WINDOW:
        sys.exit(f"STOP: the window must be the measured difference, rounded: {gap}")
    o = dict(data="NHANES 2017-2018, adults 18+ with both readings and a recorded size of the automated cuff", evidence="reproduction level: the window comes from the same people",
             rule=f"average automated reading under the limit, systolic within the window; the message itself is only for the automated extra-large cuff, window {WINDOW}, limit 130/80", **test(run.build(folder)))
    r = o["results"]["130/80"]
    o["decision"] = dict(message_for_the_extra_large_cuff="stays" if r[f"within {WINDOW}"]["Cuff extra-large"]["works"] else "the data do not show that it helps",
                         repeat_any_reading_just_under_the_limit="stays" if all(r[f"within {JUST_UNDER}"][c]["works"] for c in ("Cuff regular", "Cuff large")) else "the data do not show that it helps")
    with open(os.path.join(HERE, "results", "message_test.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1)
    show = lambda v: f"{v['est']} ({v['lo']}-{v['hi']}, n={v['n']})" if "est" in v else f"n={v['n']}"
    for lim, ws in o["results"].items():
        for w, cs in ws.items():
            for c, v in cs.items():
                print(f"{lim} {w} {c}: " + "; ".join(f"{k} {show(v[k])}" for k in ("reached", "high_on_mercury_in_window", "high_on_mercury_below_window", "found_without_message", "found_with_message")) + f"; works {v['works']}")
    print(o["decision"])


if __name__ == "__main__":
    main(sys.argv[1])
