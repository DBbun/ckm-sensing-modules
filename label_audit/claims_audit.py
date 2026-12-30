"""The 29 claims of the three released modules, tested as widely as they are worded. Rules: protocol.md, part 2.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6);
Uri Kartoun reviews. Uses only the modules' own published numbers; no data files, no model.

Run:  python -I -X utf8 label_audit/claims_audit.py        writes results/claims.json and .txt
      python -I -X utf8 label_audit/claims_audit.py test
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODS = os.path.dirname(HERE)
Y, A, W = "activity_youth_6_19", "movement_wrist_age_sex", "movement_wrist_week"
AGES = ["20_29", "30_39", "40_49", "50_59", "60_69", "70_79", "80plus"]
SEX = ["male", "female"]
women_more = [(f"mims_mean_female_{a}", f"mims_mean_male_{a}") for a in AGES]
oldest = lambda q, sexes: [(f"{q}_mean_{s}_{a}", f"{q}_mean_{s}_80plus") for s in sexes for a in AGES[:-1]]
hispanic = [("mims_diff_wkday_wkend_hispanic", f"mims_diff_wkday_wkend_{g}") for g in ("nh_white", "nh_black_other", "nh_asian")]
both_days = lambda a, b: [(f"mims_{d}_mean_{a}", f"mims_{d}_mean_{b}") for d in ("wkday", "wkend")]
within = [(f"validdays_mean_{s}_{a}", k) for s in SEX for a in AGES for k in (4.2, 6.3)]

# claim: (how far the comparison made covers it, every comparison to test, why)
AUDIT = {
    Y: {"c7": ("paper says more", [(f"vig_minday_{g}_bothsex", "vig_minday_nhw_bothsex") for g in ("nhb", "ma")], "the sentence also names Mexican American youth"),
        "c8": ("paper says more", [(f"mvpa_minday_nhb_{a}", f"mvpa_minday_nhw_{a}") for a in ("age6_11", "age12_15")], "the sentence also covers ages 12 to 15"),
        "c10": ("paper says more", [(f"mvpa_minday_{a}_age16_19", f"mvpa_minday_{b}_age16_19") for a, b in (("nhw", "nhb"), ("nhw", "ma"), ("nhb", "ma"))], "the sentence covers all groups")},
    A: {"c1": ("narrower", women_more, "only ages 40 to 49 were compared"),
        "c2": ("narrower", oldest("mims", ["male"]), "only ages 70 to 79 were compared with 80 and over"),
        "c3": ("narrower", oldest("mims", ["female"]), "only ages 70 to 79 were compared with 80 and over"),
        "c4": ("narrower", women_more, "only ages 20 to 29 were compared"),
        "c5": ("narrower", [(f"mims_mean_{s}_{a}", f"mims_mean_{s}_{b}") for s in SEX for a, b in zip(AGES, AGES[1:])], "only men, 20 to 29 against 60 to 69"),
        "c6": ("narrower", [(f"wakewear_mean_female_{a}", f"wakewear_mean_male_{a}") for a in AGES], "only ages 30 to 39 were compared"),
        "c7": ("narrower", oldest("wakewear", SEX), "only men, 70 to 79 against 80 and over"),
        "c8": ("narrower", within, "only men of 80 and over, against the upper limit"),
        "c9": ("narrower", within, "only men of 20 to 29, against the lower limit")},
    W: {"c1": ("paper says more", None, "the sentence also covers children, whom the module does not have: nothing more can be tested"),
        "c3": ("paper says more", hispanic, "the sentence does not limit the comparison to White adults"),
        "c10": ("paper says more", hispanic, "the sentence also names the other groups"),
        "c5": ("paper says more", both_days("age20_39", "age60plus"), "the sentence also covers weekend days"),
        "c6": ("paper says more", both_days("female", "male"), "the sentence also covers weekdays"),
        "c7": ("paper says more", both_days("edu_hs_or_below", "edu_above_hs"), "the sentence also covers weekend days")}}
NULL = {(Y, "c10"), (A, "c6")}
HELD = {"reproduced": "holds", "borderline": "not certain", "not certain": "not certain", "contradicted": "other way"}


def se(e):
    return (e["ci_high"] - e["ci_low"]) / 2 / 1.959964


def compare(val, left, right, null=False):
    """One comparison by the engine's rule for claims. right: an id, or a limit (4.2: at least; 6.3: at most)."""
    a = val[left]
    if isinstance(right, float):
        d, s = (a["value"] - right) * (1 if right == 4.2 else -1), se(a)
    else:
        d, s = a["value"] - val[right]["value"], float(np.hypot(se(a), se(val[right])))
    lo, hi = d - 1.959964 * s, d + 1.959964 * s
    if null:
        return d, lo, hi, "holds" if lo <= 0 <= hi else "other way"
    return d, lo, hi, "not certain" if lo <= 0 <= hi else "holds" if d > 0 else "other way"


def outcome(v):
    return "contradicted in part" if "other way" in v else "held" if set(v) == {"holds"} else "held in part" if "holds" in v else "not certain"


def load(m, f):
    top = os.path.join(MODS, "engine_built") if os.path.isdir(os.path.join(MODS, "engine_built", m)) else MODS      # the public copy keeps them there
    with open(os.path.join(top, m, f), encoding="utf-8") as h:
        return json.load(h)


def build():
    out = []
    for m in (Y, A, W):
        val = load(m, "results/reproduction.json")
        printed = {e["id"]: e for e in load(m, "source_values.json")["estimates"]}
        for c in load(m, "results/check4.json")["claims"]:
            if c["right"] and c["kind"] not in ("at_least", "at_most"):      # the same rule must give the recorded result
                d, lo, hi, _ = compare(val, c["left"], c["right"])
                if max(abs(d - c["difference"]), abs(lo - c["ci"][0]), abs(hi - c["ci"][1])) > 0.0002:
                    raise SystemExit(f"STOP: {m} {c['id']} does not give its recorded result")
            scope, pairs, why = AUDIT[m].get(c["id"], ("covers", None, ""))
            r = dict(module=m, claim=c["id"], in_words=c["in_words"], locator=c["locator"], tested=[c["left"], c["right"] or c["limit"]], recorded=c["result"], scope=scope, why=why)
            if pairs:
                null, r["comparisons"] = (m, c["id"]) in NULL, []
                for a, b in pairs:
                    d, lo, hi, v = compare(val, a, b, null)
                    p = compare(printed, a, b, null)
                    x = dict(left=a, right=b, difference=round(d, 3), ci=[round(lo, 3), round(hi, 3)], result=v, in_the_papers_own_numbers=p[3])
                    if null:
                        x["largest_difference_allowed_percent"] = round(100 * max(abs(lo), abs(hi)) / val[b]["value"], 1)
                    r["comparisons"].append(x)
                r["outcome"] = outcome([x["result"] for x in r["comparisons"]])
                r["outcome_in_the_papers_own_numbers"] = outcome([x["in_the_papers_own_numbers"] for x in r["comparisons"]])
            else:
                r["outcome"] = {"holds": "held", "not certain": "not certain", "other way": "contradicted in part"}[HELD[c["result"]]]
            out.append(r)
    n = lambda k, v: sum(r[k] == v for r in out)
    return dict(rules="protocol.md, part 2", claims=len(out), scope={k: n("scope", k) for k in ("covers", "narrower", "paper says more")},
                outcome={k: n("outcome", k) for k in ("held", "held in part", "not certain", "contradicted in part")}, rows=out)


def text(o):
    L = ["The 29 claims, tested as widely as they are worded. The modules' own numbers; the two sides treated as independent.",
         f"Comparison against claim: {o['scope']}", f"Outcome: {o['outcome']}"]
    for r in o["rows"]:
        L += ["", f"{r['module']} {r['claim']}: {r['in_words']}", f"  recorded: {r['recorded']} | {r['scope']}{': ' + r['why'] if r['why'] else ''} | outcome: {r['outcome']}"]
        if "comparisons" in r:
            v = [x["result"] for x in r["comparisons"]]
            L.append(f"  {v.count('holds')} of {len(v)} comparisons hold, {v.count('not certain')} not certain, {v.count('other way')} the other way; in the paper's own numbers: {r['outcome_in_the_papers_own_numbers']}")
            if "largest_difference_allowed_percent" in r["comparisons"][0]:
                L.append(f"  largest difference the intervals allow: {max(x['largest_difference_allowed_percent'] for x in r['comparisons'])}%")
            L += [f"    {x['left']} vs {x['right']}: {x['difference']} ({x['ci'][0]} to {x['ci'][1]}) {x['result']}; paper: {x['in_the_papers_own_numbers']}" for x in r["comparisons"] if x["result"] != "holds"]
    return "\n".join(L)


def test():
    e = lambda v, h: dict(value=v, ci_low=v - h, ci_high=v + h)
    V = dict(a=e(10, 1), b=e(5, 1), c=e(9.5, 1), d=e(5, .5))
    got = [compare(V, "a", "b")[3], compare(V, "b", "a")[3], compare(V, "a", "c")[3], compare(V, "a", "c", True)[3], compare(V, "a", "b", True)[3], compare(V, "d", 4.2)[3], compare(V, "d", 6.3)[3], compare(V, "a", 6.3)[3]]
    ok = got == ["holds", "other way", "not certain", "holds", "other way", "holds", "holds", "other way"]
    ok &= [outcome(v) for v in (["holds"], ["holds", "not certain"], ["not certain"], ["holds", "other way"])] == ["held", "held in part", "not certain", "contradicted in part"]
    ok &= abs(compare(V, "a", "b")[2] - 5 - 2 ** .5) < 1e-9
    print("ok" if ok else f"FAILS {got}")
    return ok


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        sys.exit(0 if test() else 1)
    O = build()
    with open(os.path.join(HERE, "results", "claims.json"), "w", encoding="utf-8") as f:
        json.dump(O, f, indent=1)
    with open(os.path.join(HERE, "results", "claims.txt"), "w", encoding="utf-8") as f:
        f.write(text(O) + "\n")
    print(text(O))
