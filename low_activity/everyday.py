"""The walking rule on everyday walks (OxWalk, steps counted on video). Rules, in two stages: everyday_protocol.md.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. Aggregates only.
Run:  python -I -X utf8 low_activity/everyday.py test                                  (a small example worked out by hand)
      python -I -X utf8 low_activity/everyday.py building|final <steps_by_second.npz> <metadata.csv>
The first file is written by counters.py. "final" opens the test half and writes results/everyday.*; it was run once.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import low_activity as la  # noqa: E402

WALK, MINUTE_CUT, PACE_CUT, OWN_CUT, SEED = 20, 75, 90, 90, 20261231
COUNTERS = {"oak": "Oak (main)", "verisense": "Verisense (second)"}


def pieces(v, s):
    return v.reshape(-1, s).sum(axis=1)


def pace(v):
    """Steps a minute over the 10-second pieces that hold a step."""
    t = pieces(v, 10).reshape(-1, 6)
    n = (t > 0).sum(axis=1)
    return np.where(n > 0, t.sum(axis=1) / np.maximum(n, 1) * 6, 0)


def building_half(m):
    rng, b = np.random.default_rng(SEED), []
    for g in sorted((m["sex"] + m["age"]).unique()):
        i = rng.permutation(sorted(m.loc[m["sex"] + m["age"] == g, "participant"]))
        b += list(i[:(len(i) + 1) // 2])
    return set(b)


def minutes(z, people, counter):
    out = []
    for p in sorted(people):
        t, r = z[f"{p}_true"], z[f"{p}_{counter}"]
        out.append(pd.DataFrame(dict(who=p, true=pieces(t, 60), count=pieces(r, 60), pace=pace(r), full=(pieces(t, 10).reshape(-1, 6) > 0).all(axis=1), minute=range(len(t) // 60))))
    return pd.concat(out, ignore_index=True)


def scored(d, named, rng):
    r = la.shares(d["under"], named, d["who"], rng)
    return dict(r, target=la.target(r))


def part(d, rng, cuts, unchanged=True):
    all_, d = d, d[d["true"] >= WALK].copy()
    d["under"] = d["count"] <= .9 * d["true"]
    out = dict(people=int(d["who"].nunique()), walking_minutes=len(d), undercounted=float(100 * d["under"].mean()), per_100=float(100 * all_["count"].sum() / all_["true"].sum()),
               per_100_walking=float(100 * d["count"].sum() / d["true"].sum()))
    for k, (col, c, which) in cuts.items():
        q = d if which == "all" else d[~d["under"] | (d["count"] >= WALK)] if which == "visible" else d[d["full"]]
        out[k] = scored(q, q[col] < c, rng)
        if which == "all" and col == "count":
            f = q[~q["under"] & (q[col] < c)]
            out[k]["false_alarms_truly_under_80"] = float(100 * (f["true"] < 80).mean())
    return out


def long_walks(z, people, counter):
    """Walks as in part C of protocol.md: at least five minutes in a row with at least 20 recorded steps."""
    rows = []
    for p in sorted(people):
        c, t = pieces(z[f"{p}_{counter}"], 60), pieces(z[f"{p}_true"], 60)
        _, n, _ = la.walks(np.pad(c, (0, 1440 - len(c)))[None, :])
        a = np.flatnonzero(np.diff(np.pad(c >= WALK, (1, 1)).astype(int)) == 1)
        b = np.flatnonzero(np.diff(np.pad(c >= WALK, (1, 1)).astype(int)) == -1)
        k = b - a >= la.WALK_MIN
        assert list(n) == list((b - a)[k])
        rows += [(p, c[i:j].mean(), t[i:j].mean()) for i, j in zip(a[k], b[k])]
    w = pd.DataFrame(rows, columns=["who", "count", "true"])
    w["under"] = w["count"] <= .9 * w["true"]
    return w


def study(z, m, half, rng):
    b, everybody = building_half(m), set(m["participant"])
    some = b if half == "building" else everybody - b
    out = dict(men_women=m["sex"].value_counts().to_dict(), age=m["age"].value_counts().to_dict(), half_people=len(some))
    for c in COUNTERS:
        new = {"minute": ("count", MINUTE_CUT, "all"), "pace": ("pace", PACE_CUT, "all")}
        new.update({"own": ("count", OWN_CUT, "all")} if c == "verisense" else {})
        new.update({"marked_80": ("count", la.CADENCE, "full"), "marked_90": ("count", 90, "full")})
        o = dict(new_rule=part(minutes(z, some, c), rng, new))
        if half == "test":
            o["rule_b"] = part(minutes(z, everybody, c), rng, {"unchanged": ("count", la.CADENCE, "all"), "visible": ("count", la.CADENCE, "visible")})
            w = long_walks(z, everybody, c)
            o["long_walks"] = dict(n=len(w), walkers=int(w["who"].nunique()), named=float(100 * (w["count"] < la.CADENCE).mean()), **(scored(w, w["count"] < la.CADENCE, rng) if w["under"].any() and not w["under"].all() else {}))
        out[c] = o
    return out


def text(o, half):
    f = lambda v: f"{v[0]:.1f} ({v[1]:.1f} to {v[2]:.1f})"
    row = lambda n, r: (f"  {n}: {r['people']} people, {r['yes']} undercounted, {r['no']} not; found {f(r['found'])} [{r['target']['found']}], false alarms {f(r['false'])} [{r['target']['false']}], right when named {f(r['right'])}"
                        + (f"; of the false alarms {r['false_alarms_truly_under_80']:.0f}% truly under 80 steps" if "false_alarms_truly_under_80" in r else ""))
    N = {"unchanged": "rule B unchanged, under 80", "visible": "the same, without undercounted minutes under 20 recorded", "minute": f"new rule, count under {MINUTE_CUT}", "pace": f"finer data, pace while stepping under {PACE_CUT}", "own": f"its own cutoff, {OWN_CUT}",
         "marked_80": "marked walks only, under 80", "marked_90": "marked walks only, under 90"}
    L = [f"Everyday walks, true steps from video (OxWalk, 39 people), {half} half. Rules: everyday_protocol.md. Targets: found at least 80, false alarms at most 20", f"Sex {o['men_women']}, age {o['age']}"]
    for c, n in COUNTERS.items():
        for k, t in (("rule_b", "QUESTION 1, all people"), ("new_rule", f"QUESTIONS 2 and 3, {half} half")):
            if k in o[c]:
                r = o[c][k]
                L += ["", f"{n}. {t}: {r['people']} people, {r['walking_minutes']} walking minutes, {r['undercounted']:.0f}% undercounted; recorded for every 100 true steps {r['per_100_walking']:.0f} (all minutes {r['per_100']:.0f})"] + [row(N[x], v) for x, v in r.items() if isinstance(v, dict)]
        if "long_walks" in o[c]:
            w = o[c]["long_walks"]
            L.append(f"  walks of 5 minutes or more: {w['n']} of {w['walkers']} people, {w['named']:.0f}% under 80" + (f"; {w['yes']} undercounted; found {f(w['found'])}, false alarms {f(w['false'])}" if "found" in w else ""))
    return "\n".join(L)


def test():
    v = np.zeros(120)
    v[[0, 1, 2, 10, 11]], v[60:120] = 2, 1                                              # SYNTHETIC: 10 steps in two pieces, then one a second
    z = {"P1_true": v, "P1_oak": v * .5}
    d = minutes(z, ["P1"], "oak")
    ok = [list(d["true"]) == [10, 60], list(d["count"]) == [5, 30], list(d["pace"]) == [15, 30], list(d["full"]) == [False, True]]
    r = part(d, np.random.default_rng(1), {"a": ("count", 75, "all")})
    ok.append(r["walking_minutes"] == 1 and r["undercounted"] == 100 and r["a"]["found"][0] == 100)
    w = np.full(360, 1.0)
    w[0:20] = 0
    ok.append(len(long_walks({"P1_true": w, "P1_oak": w}, ["P1"], "oak")) == 1)
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["test"]:
        sys.exit(0 if test() else 1)
    if len(a) != 3 or a[0] not in ("building", "final"):
        raise SystemExit(__doc__)
    half = {"building": "building", "final": "test"}[a[0]]
    o = study(np.load(a[1]), pd.read_csv(a[2]), half, np.random.default_rng(SEED))
    print(text(o, half))
    if half == "test":
        p = os.path.join(HERE, "results", "everyday")
        if os.path.exists(p + ".json"):
            raise SystemExit("results exist already; the test is run once.")
        open(p + ".txt", "w", encoding="utf-8").write(text(o, half) + "\n")
        json.dump(o, open(p + ".json", "w", encoding="utf-8"), indent=1)
