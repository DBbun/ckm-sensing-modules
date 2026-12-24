"""Does the extra-large cuff message find people whose pressure is high? Real public data (NHANES 2017-2018), aggregates only.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rule and decision: complete_module_protocol.md, section 4, written before this code. Not an independent test: the 4.8 mm Hg
comes from the same people. Limit 140/90, because these are clinic readings.
Run: python -I bp_cuff/message_test.py <nhanes_2017_dir>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bp   # noqa: E402
import run  # noqa: E402

LIMIT_S, LIMIT_D, WINDOW = 140, 90, 4.8
MESSAGE = "may read low: repeat, and confirm at the clinic"


def message(systolic, diastolic, cuff, limit_s=LIMIT_S, limit_d=LIMIT_D, window=WINDOW):
    """The message for one person's automated reading, or None. No reading is altered."""
    near = limit_s - window <= systolic < limit_s and not diastolic >= limit_d
    return MESSAGE if cuff == "Cuff extra-large" and near else None


def pct(D, y, m):
    n = int(m.sum())
    if n < run.SUPPRESS:
        return dict(n="<11")
    return dict(n=n, **run.prevalence(D, np.asarray(y, float), n, mask=m))


def test(x):
    both = x[(x["ap_n"] >= 1) & (x["op_n"] >= 1) & x["cuff_grp"].notna()].reset_index(drop=True)
    D = bp.Design(both["w"].values, both["strata"].values, both["psu"].values)
    high = both["ap_st2"].values == 1                                     # 140/90 or higher on mercury
    auto_high = both["op_st2"].values == 1
    inside = ~auto_high & (both["op_sbp"].values >= LIMIT_S - WINDOW) & (both["op_sbp"].values < LIMIT_S)
    below = ~auto_high & ~inside
    out = {}
    for c in ("Cuff adult", "Cuff large", "Cuff extra-large"):
        m = (both["cuff_grp"] == c).values
        a, b = pct(D, high, m & inside), pct(D, high, m & below)
        out[c] = dict(people=int(m.sum()), in_window=pct(D, inside, m), high_on_mercury_in_window=a, high_on_mercury_below_window=b,
                      found_without_message=pct(D, auto_high, m & high), found_with_message=pct(D, auto_high | inside, m & high),
                      intervals_apart=bool("lo" in a and "lo" in b and a["lo"] > b["hi"]))
    return dict(n=len(both), results=out)


def main(folder):
    o = dict(data="NHANES 2017-2018, adults 18+ with both readings and a recorded cuff size", evidence="reproduction level: the 4.8 mm Hg comes from the same people",
             rule=f"automated reading under {LIMIT_S}/{LIMIT_D}, systolic within {WINDOW} mm Hg of {LIMIT_S}; the message itself is only for the extra-large cuff", **test(run.build(folder)))
    xl = o["results"]["Cuff extra-large"]["intervals_apart"]
    o["decision"] = ("the message stays as worded" if xl else "the data do not show that the message helps") + \
        ("; the same window works with other cuffs too: " + ", ".join(k for k in ("Cuff adult", "Cuff large") if o["results"][k]["intervals_apart"]) if any(o["results"][k]["intervals_apart"] for k in ("Cuff adult", "Cuff large")) else "")
    with open(os.path.join(HERE, "results", "message_test.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1)
    print(json.dumps(o, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
