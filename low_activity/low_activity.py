"""Is low activity real? A first rule that says when a low step count may be a device that was off or missed steps.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules, written first and in two stages: protocol.md. No model is called. Aggregates only; counts below 11 are suppressed.

Run:  python -I -X utf8 low_activity/low_activity.py test                       (synthetic people)
      python -I -X utf8 low_activity/low_activity.py halves <nhanes_2011_steps> <people.csv> <folder>   (minutes, one file per half)
      python -I -X utf8 low_activity/low_activity.py building|final <folder> <people.csv> <cadence.xlsx>
people.csv comes from ai_ready_steps. "final" opens the test half and writes results/; it was run once.
"""
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cadence_data as sc  # noqa: E402

LOW, OFF_MIN, WAKE_MIN = 5000, 720, 600
STRETCH_H, CLOCK_H, CADENCE, VISIBLE, WALK_MIN = 10, 11, 80, 20, 5          # rule A, rule B, stage 2
FOUND, FALSE, MARGIN, MIN_N, SUPPRESS, BOOT, SEED = 80, 20, 10, 30, 11, 2000, 20261231
ALGS = ("scsslsteps", "actisteps")


# ---------- the rule ----------
def longest_still(s):
    """Longest run of minutes without a step, in hours, for each row."""
    best, now = np.zeros(len(s), int), np.zeros(len(s), int)
    for j in range(s.shape[1]):
        now = np.where(s[:, j] == 0, now + 1, 0)
        best = np.maximum(best, now)
    return best / 60


def clock_hours(s):
    return (s.reshape(len(s), 24, 60).sum(axis=2) > 0).sum(axis=1)


def not_worn(s):
    """Rule A. s: steps in each of the 1,440 minutes of a day."""
    return (longest_still(s) >= STRETCH_H) & (clock_hours(s) <= CLOCK_H)


def may_be_undercounted(per_minute):
    """Rule B. Steps per minute that the device recorded during one walk."""
    return np.asarray(per_minute) < CADENCE


def walks(s):
    """Walks in the minutes: day index, length, mean steps a minute."""
    d = np.diff(np.pad(s >= VISIBLE, ((0, 0), (1, 1))).astype(np.int8), axis=1)
    r, a = np.nonzero(d == 1)
    _, b = np.nonzero(d == -1)
    c = np.pad(np.cumsum(s, axis=1, dtype=float), ((0, 0), (1, 0)))
    n = b - a
    k = n >= WALK_MIN
    return r[k], n[k], (c[r, b] - c[r, a])[k] / n[k]


def outcome(s):
    r, n, c = walks(s)
    m, slow = np.bincount(r, n, len(s)), np.bincount(r, n * may_be_undercounted(c), len(s))
    left = np.where(m == 0, "no walk to judge", np.where(slow >= 0.5 * m, "may be undercounted", "no reason found to doubt it"))
    return np.where(not_worn(s), "not worn", left), c


# ---------- statistics ----------
def shares(truth, named, who, rng, groups=None):
    """Found, false alarms and share right, in %, with intervals from people drawn again. groups: boolean, or None."""
    t, f = np.asarray(truth, bool), np.asarray(named, bool)
    _, i = np.unique(who, return_inverse=True)
    P = i.max() + 1
    add = lambda m: np.bincount(i, m, P)
    g = np.ones(len(t), bool) if groups is None else np.asarray(groups, bool)
    cols = [add(x) for s in ((g,) if groups is None else (g, ~g)) for x in (s & t & f, s & t, s & ~t & f, s & ~t)]
    M = np.column_stack(cols).astype(float)
    W = rng.multinomial(P, np.full(P, 1 / P), size=BOOT) @ M
    M = M.sum(axis=0)
    with np.errstate(all="ignore"):
        calc = lambda a: (100 * a[..., 0] / a[..., 1], 100 * a[..., 2] / a[..., 3], 100 * a[..., 0] / (a[..., 0] + a[..., 2]))
        one = [(float(e), *map(float, np.nanpercentile(b, [2.5, 97.5]))) for e, b in zip(calc(M), calc(W))]
        if groups is None:
            return dict(people=int(P), yes=int(M[1]), no=int(M[3]), found=one[0], false=one[1], right=one[2])
        d = [(float(e - e2), *map(float, np.nanpercentile(b - b2, [2.5, 97.5])), float(np.nanstd(b - b2)))
             for e, e2, b, b2 in zip(calc(M[:4]), calc(M[4:]), calc(W[:, :4]), calc(W[:, 4:]))]
    n = lambda m: int(len(np.unique(i[m])))
    return dict(found=dict(group=100 * M[0] / M[1] if M[1] else None, rest=100 * M[4] / M[5] if M[5] else None, diff=d[0][:3], se=d[0][3], people=[n(g & t), n(~g & t)]),
                false=dict(group=100 * M[2] / M[3] if M[3] else None, rest=100 * M[6] / M[7] if M[7] else None, diff=d[1][:3], se=d[1][3], people=[n(g & ~t), n(~g & ~t)]))


def target(r):
    (f, a, b), (x, c, d) = r["found"], r["false"]
    return dict(found="met" if a >= FOUND else "not met" if b < FOUND else "unclear", false="met" if d <= FALSE else "not met" if c > FALSE else "unclear")


def label(v, lo, hi):
    return "unclear" if min(v["people"]) < MIN_N or not np.isfinite(lo) else "consistent" if -MARGIN <= lo and hi <= MARGIN else "gap" if lo > MARGIN or hi < -MARGIN else "unclear"


def by_group(truth, named, who, groups, rng):
    """groups: name -> (member or not, known or not)."""
    out = {}
    for name, (g, known) in groups.items():
        k = np.asarray(known, bool)
        out[name] = shares(np.asarray(truth)[k], np.asarray(named)[k], np.asarray(who)[k], rng, np.asarray(g, bool)[k])
    return out


def put_labels(*tables):
    v = [x[m] for t in tables for x in t.values() for m in ("found", "false")]
    n = sum(min(x["people"]) >= MIN_N for x in v)
    z = stats.norm.ppf(1 - 0.025 / max(n, 1))
    for x in v:
        x["label"] = label(x, *x["diff"][1:])
        w = label(x, x["diff"][0] - z * x["se"], x["diff"][0] + z * x["se"])
        x["label_together"] = w if w == x["label"] else "unclear"
        if min(x["people"]) < SUPPRESS:
            x.update(group=None, rest=None, diff=None, se=None, people=["under 11" if q < SUPPRESS else q for q in x["people"]])
    return n


# ---------- data ----------
def read_minutes(job):
    folder, name = job
    x = pd.read_csv(os.path.join(folder, f"nhanes_1440_{name}.csv.xz"), na_values=["NA"], dtype={"SEQN": int, **{f"min_{i:04d}": "float32" for i in range(1, 1441)}})
    return name, x[["SEQN", "PAXDAYM"]].astype(int), x.iloc[:, 3:].to_numpy(np.float32)


def halves(folder, people, out):
    os.makedirs(out, exist_ok=True)
    p = pd.read_csv(people, usecols=["person_id", "survey_cycle"])
    with ProcessPoolExecutor(3) as ex:
        g = {n: (k, v) for n, k, v in ex.map(read_minutes, [(folder, n) for n in ("PAXPREDM", *ALGS)])}
    k = g["PAXPREDM"][0]
    if not all(v[0].equals(k) for v in g.values()):
        raise SystemExit("person-days are not in the same order")
    for c, half in (("2011-2012", "building"), ("2013-2014", "test")):
        m = k["SEQN"].isin(p.loc[p["survey_cycle"] == c, "person_id"]).to_numpy()
        np.savez(os.path.join(out, f"minutes_{half}.npz"), seqn=k["SEQN"][m].to_numpy(), day=k["PAXDAYM"][m].to_numpy(), **{n: g[n][1][m] for n in g})


def part_a(path, people, rng):
    z = np.load(path)
    w = z["PAXPREDM"]
    full = np.isfinite(w).sum(axis=1) == 1440
    w, who = w[full], z["seqn"][full]
    off, short = (w == 3).sum(axis=1) >= OFF_MIN, (w == 1).sum(axis=1) < WAKE_MIN
    p = pd.read_csv(people, usecols=["person_id", "age", "sex", "race_hispanic_origin", "income_to_poverty_ratio", "walking_difficulty"]).set_index("person_id")
    out = dict(full_days=int(full.sum()))
    for a in ALGS:
        s = np.nan_to_num(z[a][full])
        low = s.sum(axis=1) < LOW
        s, q, t = s[low], p.loc[who[low]], off[low]
        f, tot = not_worn(s), s.sum(axis=1)
        r = dict(low_days=int(low.sum()), rule=shares(t, f, who[low], rng), zero_steps=shares(t, tot == 0, who[low], rng), under_1000=shares(t, tot < 1000, who[low], rng), second_truth=shares(short[low], f, who[low], rng))
        r["target"] = target(r["rule"])
        if a == ALGS[0]:
            yes = np.ones(len(q), bool)
            G = {"age 70 and over": (q["age"] >= 70, yes), "difficulty walking": (q["walking_difficulty"] == "yes", q["walking_difficulty"].isin(["yes", "no"])), "women": (q["sex"] == "female", yes),
                 "income under 1.3": (q["income_to_poverty_ratio"] < 1.3, q["income_to_poverty_ratio"].notna()), **{k: (q["race_hispanic_origin"] == k, yes) for k in sorted(p["race_hispanic_origin"].unique())}}
            r["groups"] = by_group(t, f, who[low], G, rng)
            o, c = outcome(s)
            r["part_c"] = dict(everybody=pd.Series(o).value_counts(normalize=True).mul(100).to_dict(), walks_under_cutoff=float(100 * may_be_undercounted(c).mean()),
                               **{k: pd.Series(o[np.asarray(g & n)]).value_counts(normalize=True).mul(100).to_dict() for k, (g, n) in G.items()})
        out[a] = r
    return out


def halves_b(m):
    """People divided at random within sex and age group; returns the building half."""
    p = m.drop_duplicates("ID")[["ID", "Sex", "age"]].sort_values("ID")
    g = p["Sex"].astype(str) + pd.cut(p["age"], [0, 40, 60, 200]).astype(str)
    rng, b = np.random.default_rng(SEED), []
    for k in sorted(g.unique()):
        i = rng.permutation(p.loc[g == k, "ID"].to_numpy())
        b += list(i[:(len(i) + 1) // 2])
    return set(b)


def part_b(path, half, rng):
    m, _ = sc.load(path)
    m = m[m["ID"].isin(halves_b(m)) == (half == "building")].copy()
    m["cad"], m["under"] = m["Steps"] / 5, m["pe"] <= -10
    main = m["Monitor"].map(lambda k: sc.DEV[k][2])
    d, o = m[main], m[~main]
    go = lambda q, **k: shares(q["under"], may_be_undercounted(q["cad"]), q["ID"], rng, **k)
    r = dict(rule=go(d), by_speed=shares(d["under"], d["mph"] < 2.5, d["ID"], rng))
    r["target"] = target(r["rule"])
    v = d[~d["under"] | (d["cad"] >= VISIBLE)]
    r["visible"] = go(v)
    r["visible"]["target"] = target(r["visible"])
    r["devices"] = {sc.DEV[k][0]: go(q) for k, q in d.groupby("Monitor")}
    r["others"] = {sc.DEV[k][0]: go(q) for k, q in o.groupby("Monitor")}
    r["speeds"] = {k: go(d[d["mph"].isin(s)]) for k, s in sc.SPEEDS.items()}
    yes = np.ones(len(d), bool)
    r["groups"] = by_group(d["under"], may_be_undercounted(d["cad"]), d["ID"], {"age 70 and over": (d["age"] >= 70, yes), "women": (d["Sex"] == "F", yes), "BMI 25 and over": (d["BMI"] >= 25, d["BMI"].notna())}, rng)
    return r


# ---------- output ----------
def text(a, b, half, n):
    f = lambda v: f"{v[0]:.1f} ({v[1]:.1f} to {v[2]:.1f})"

    def row(name, r, t=None):
        if r["people"] < SUPPRESS:
            return f"  {name}: under 11 people"
        few = lambda k: "under 11" if 0 < k < SUPPRESS else k
        show = lambda k, v: f(v) if k >= SUPPRESS else "too few"
        return (f"  {name}: {r['people']} people, {few(r['yes'])} yes, {few(r['no'])} no; found {show(r['yes'], r['found'])}, false alarms {show(r['no'], r['false'])}, right when named {f(r['right'])}"
                + (f"  [found: {t['found']}; false alarms: {t['false']}]" if t else ""))

    def groups(g):
        for k, v in g.items():
            for m, nm in (("false", "false alarms"), ("found", "found")):
                x = v[m]
                yield f"  {k}, {nm}: people {x['people'][0]} and {x['people'][1]}" + (f"; {x['group']:.1f} against {x['rest']:.1f}, difference {f(x['diff'])}" if x["diff"] else "") + f" [{x['label']}; all together: {x['label_together']}]"
    L = [f"Is low activity real? First rule, {half} half. Rules: protocol.md. Share in %, 95% interval. Targets: found at least {FOUND}, false alarms at most {FALSE}", "",
         f"PART A. Low days (under {LOW} steps); was the monitor off at least 12 of 24 hours? Full days: {a['full_days']}"]
    for k, nm in zip(ALGS, ("main algorithm", "second algorithm, same rule")):
        r = a[k]
        L += [f" {nm}: {r['low_days']} low days", row("rule A", r["rule"], r["target"]), row("habit: zero steps", r["zero_steps"]), row("habit: under 1,000 steps", r["under_1000"]), row("rule A, second truth (under 10 waking hours worn)", r["second_truth"])]
    L += [" Groups, main algorithm, each against everybody else; margin 10 points", *groups(a[ALGS[0]]["groups"]), "", "PART B. Walks on a treadmill, nine consumer wrist devices; did the device miss at least 10% of the steps?",
          row("rule B", b["rule"], b["target"]), row("rule B, without the undercounted walks that left almost no trace", b["visible"], b["visible"]["target"]), row("comparison: slower than 2.5 mph", b["by_speed"])]
    L += [row(k, v) for k, v in {**b["speeds"], **b["devices"]}.items()] + [" The other twelve devices, same cutoff"] + [row(k, v) for k, v in b["others"].items()] + [" Groups; margin 10 points", *groups(b["groups"]), "",
          f"PART C. Demonstration, no truth. Everyday walks of 5 minutes or more under {CADENCE} steps a minute: {a[ALGS[0]]['part_c']['walks_under_cutoff']:.0f}%"]
    L += [f"  {k}: " + ", ".join(f"{o} {v.get(o, 0):.0f}" for o in ("not worn", "may be undercounted", "no walk to judge", "no reason found to doubt it")) for k, v in a[ALGS[0]]["part_c"].items() if isinstance(v, dict)]
    return "\n".join(L + ["", f"Group labels with enough people: {n}"])


# ---------- synthetic tests ----------
def test():
    rng, ok = np.random.default_rng(5), []

    def say(good, msg):
        ok.append(bool(good))
        print(("ok    " if good else "FAILS ") + msg, flush=True)
    n = 400
    on = np.zeros((n, 1440), np.float32)
    on[:, 420:1320] = rng.poisson(3, (n, 900)) * (rng.random((n, 900)) < .3)          # active day, still at night
    off = np.zeros((n, 1440), np.float32)
    off[:, 480:600] = rng.poisson(20, (n, 120))                                       # worn two hours, then off
    say(not_worn(off).all() and not not_worn(on).any(), "1. planted days: off found, worn days (off or still at night) left alone")
    s = np.zeros((2, 1440), np.float32)
    s[0, 600:606], s[1, 600:604] = 100, 100
    r, k, c = walks(s)
    say(list(r) == [0] and list(k) == [6] and c[0] == 100, "extra: a walk of 6 minutes is found, one of 4 is not")
    say(outcome(s)[0][0] == "not worn" and longest_still(s)[0] == (1440 - 606) / 60, "extra: longest stretch counted to the end of the day")
    hold, rand = [], []
    for _ in range(1000):
        P = 150
        u = rng.beta(4, 1, P)                                                         # each person's own chance; mean 0.8
        who = np.repeat(np.arange(P), 4)
        t = rng.random(len(who)) < .5
        v = shares(t, rng.random(len(who)) < u[who], who, rng)["found"]
        hold.append(v[1] <= 80 <= v[2])
        q = shares(t, rng.random(len(who)) < .5, who, rng)
        rand.append((q["found"][0] - q["false"][0], "met" in target(q).values()))
    say(.93 <= np.mean(hold) <= .97, f"2. interval holds the true share in {100 * np.mean(hold):.1f}% of 1,000 samples")
    rand = np.array(rand, float)
    say(abs(rand[:, 0].mean()) < .5 and rand[:, 1].mean() == 0, f"3. random rule: found minus false alarms {rand[:, 0].mean():+.2f}; a target met in {int(rand[:, 1].sum())} of 1,000")
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


def main(a):
    if a[:1] == ["test"]:
        sys.exit(0 if test() else 1)
    if len(a) != 4 or a[0] not in ("halves", "building", "final"):
        raise SystemExit(__doc__)
    if a[0] == "halves":
        return halves(*a[1:])
    half, t, rng = {"building": "building", "final": "test"}[a[0]], time.time(), np.random.default_rng(SEED)
    A, B = part_a(os.path.join(a[1], f"minutes_{half}.npz"), a[2], rng), part_b(a[3], half, rng)
    n = put_labels(A[ALGS[0]]["groups"], B["groups"])
    txt = text(A, B, half, n)
    print(txt)
    if half == "test":
        r = os.path.join(HERE, "results")
        os.makedirs(r, exist_ok=True)
        if os.path.exists(os.path.join(r, "low_activity.json")):
            raise SystemExit("\nresults/ exist already; the test is run once.")
        with open(os.path.join(r, "low_activity.txt"), "w", encoding="utf-8") as f:
            f.write(txt + "\n")
        with open(os.path.join(r, "low_activity.json"), "w", encoding="utf-8") as f:
            json.dump(dict(part_a=A, part_b=B, labels_with_enough_people=n), f, indent=1)
    print(f"{time.time() - t:.0f} seconds")


if __name__ == "__main__":
    main(sys.argv[1:])
