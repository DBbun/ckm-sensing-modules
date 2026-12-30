"""The error by the automated device's own cuff size (the source groups by the mercury cuff). Real public data, aggregates only.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rule: automated_cuff_protocol.md, written before this code, after some of the numbers were known. Same people, code and margin
as check 5 (run.py). No cell under 30 people for a difference; counts under 11 suppressed.
Run: python -I bp_cuff/automated_cuff.py <nhanes_2017_dir>
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bp   # noqa: E402
import run  # noqa: E402

SIZES = ("Cuff small", "Cuff regular", "Cuff large", "Cuff extra-large")
MERCURY_MAX_CM = 48.0        # the largest mercury cuff is for arms of 38.0-47.9 cm (NHANES codebook, BPX_J)


def difference(D, x, m, over, known):
    """Mean difference, mercury minus automated, with both labels; None under 30 people. known: everyone the group is compared within."""
    n = int(m.sum())
    if n < run.MIN_N_LABEL:
        return dict(n=run.show_n(n), note="fewer than 30 people; not estimated")
    ds, dd = (x["ap_sbp"] - x["op_sbp"]).values, (x["ap_dbp"] - x["op_dbp"]).values
    ok = ~np.isnan(dd)
    e, lo, hi = run.raw_ci(D, bp.w_mean(ds), m)
    arm, o = x["arm"].values[m], known & ~m
    t = run.against_others(D, ds, m, o)
    return dict(n=n, sbp=run.est_ci(D, bp.w_mean(ds), m), dbp=run.est_ci(D, bp.w_mean(np.nan_to_num(dd)), m & ok),
                difference_from_others=run.rounded_difference(t), label=run.difference_label(n, int(o.sum()), t[1], t[2], run.MARGIN_MMHG),
                label_before_correction=run.equivalence_label(n, lo, hi, over, run.MARGIN_MMHG, min_n=run.MIN_N_LABEL),
                reference_label=run.reference_label(n, lo, hi, run.MARGIN_MMHG, min_n=run.MIN_N_LABEL),
                arm_cm_5_50_95=[round(float(q), 1) for q in np.nanpercentile(arm, [5, 50, 95])] if np.isfinite(arm).any() else None)


def analyze(x):
    c = x[(x["ap_n"] >= 1) & (x["op_n"] >= 1) & ~x["pregnant"] & x["ap_complete3"] & x["op_complete3"]].reset_index(drop=True)
    D = bp.Design(c["w"].values, c["strata"].values, c["psu"].values)
    over = run.raw_ci(D, bp.w_mean((c["ap_sbp"] - c["op_sbp"]).values))[0]
    auto = {k: (c["cuff_auto_grp"] == k).values for k in SIZES}
    merc = {k: (c["cuff_grp"] == k).values for k in ("Cuff adult", "Cuff large", "Cuff extra-large")}
    size, both = c["cuff_auto_grp"].isin(SIZES).values, (c["cuff_auto_grp"].isin(SIZES) & c["cuff_grp"].isin(merc)).values
    xl, arm = auto["Cuff extra-large"], c["arm"].values
    out = dict(n=len(c), overall=round(over, 1), by_automated_cuff={k: difference(D, c, m, over, size) for k, m in auto.items()},
               by_both_cuffs={f"mercury {a[5:]}, automated {b[5:]}": difference(D, c, m & k, over, both) for a, m in merc.items() for b, k in auto.items() if (m & k).sum() >= run.MIN_N_LABEL},
               extra_large_by_arm={"arm under 48 cm (mercury cuff made for it)": difference(D, c, xl & (arm < MERCURY_MAX_CM), over, size),
                                   "arm 48 cm or more (beyond the mercury cuff's range)": difference(D, c, xl & (arm >= MERCURY_MAX_CM), over, size)})
    a = x[x["cuff_auto_grp"].notna()].reset_index(drop=True)                       # everyone examined with a recorded size
    E = bp.Design(a["w"].values, a["strata"].values, a["psu"].values)
    share = {}
    for title, col in ((None, None),) + tuple(run.GROUPINGS[:4]):
        for lev in ["Everyone"] if col is None else sorted(v for v in a[col].dropna().unique() if v != "nan"):
            m = np.ones(len(a), bool) if col is None else (a[col] == lev).values
            y = (a["cuff_auto_grp"] == "Cuff extra-large").values
            k = int((m & y).sum())
            share[lev] = dict(n=int(m.sum()), note="fewer than 11 with this cuff; suppressed") if k < run.SUPPRESS else dict(n=int(m.sum()), **run.prevalence(E, y, int(m.sum()), mask=m))
    out["share_with_automated_extra_large_pct"] = share
    return out


def with_rows(R, o):
    """The real result (reproduction.json) with the automated device's cuff sizes added as one more grouping, for the report and FHIR."""
    extra = [dict(grouping="Cuff size (automated device)", group=k, **v) for k, v in o["by_automated_cuff"].items() if "sbp" in v]
    return {**R, "check5": R["check5"] + extra}


def text(o):
    L = [f"Mercury minus automated, by the automated device's own cuff size (n = {o['n']}, overall {o['overall']:+.1f} mm Hg systolic)"]
    for t in ("by_automated_cuff", "by_both_cuffs", "extra_large_by_arm"):
        L += ["", t.replace("_", " ") + ":"]
        for k, v in o[t].items():
            L.append(f"  {k}: n={v['n']} " + (f"SBP {v['sbp']['est']:+.1f} ({v['sbp']['lo']:+.1f} to {v['sbp']['hi']:+.1f}); DBP {v['dbp']['est']:+.1f} ({v['dbp']['lo']:+.1f} to {v['dbp']['hi']:+.1f}); "
                                              f"against the others {run.others_text(v)}; {v['label']}; {v['reference_label']}; arm {v['arm_cm_5_50_95']}" if "sbp" in v else v["note"]))
    L += ["", "share of adults measured with the automated extra-large cuff, %:"]
    return "\n".join(L + [f"  {k}: " + (f"{v['est']} ({v['lo']}-{v['hi']})" if "est" in v else v["note"]) for k, v in o["share_with_automated_extra_large_pct"].items()])


def main(folder):
    o = dict(data="NHANES 2017-2018, public files; aggregates only", rule="automated_cuff_protocol.md (a correction: some numbers were known before the rule)", **analyze(run.build(folder)))
    with open(os.path.join(HERE, "results", "automated_cuff.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1)
    print(text(o))
    return o


if __name__ == "__main__":
    main(sys.argv[1])
