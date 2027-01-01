"""The walking rule on walks that are known to be walks (Mobilise-D technical validation study). Rules: marked_walks_protocol.md.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. Aggregates only.
Run:  python -I -X utf8 low_activity/marked_walks.py test                                 (a small example worked out by hand)
      python -I -X utf8 low_activity/marked_walks.py people <participant_information.xlsx> <people.csv>
      <python with ssqueezepy> -I -X utf8 low_activity/marked_walks.py steps <oak folder> <folder with .mat files> <out folder> <people.csv> building|test
      python -I -X utf8 low_activity/marked_walks.py look|final|marks <out folder> <people.csv>
people.csv: id, cohort, sex, age, half. "look" shows the building half only. "final" opens the test half and was run once. "marks" was added after the test.
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import low_activity as la  # noqa: E402

LENGTH, GAP_S, GAP_SHARE, VISIBLE, PIECE, SEED = 30, 2.0, .10, 20, 10, 20261231
COUNTERS = {"oak": "Oak (main)", "verisense": "Verisense (second)"}
NO_WRIST = ("5084", "5086", "5089")                                                    # named in the change log of the data
PACES, SILENT = range(40, 121, 5), range(5, 96, 5)
CHOSEN = {"chosen: under 80 recorded steps a minute (the rule unchanged)": ("pace", 80, None), "silent share alone, from 5%": ("silent", None, 5)}    # stage 2, same for both counters


# ---------- people ----------
def people(path):
    """Usable people and the two halves, from the authors' table of data quality (daily life, reference system)."""
    q = pd.read_excel(path, sheet_name="Data Quality Summary", header=[0, 1])
    d = pd.read_excel(path, sheet_name="Participant Characteristics", header=[0, 1])
    d = d[pd.to_numeric(d.iloc[:, 0], errors="coerce").notna()]
    col = {str(c[1]).strip().lower(): c for c in d.columns}
    d = pd.DataFrame(dict(id=pd.to_numeric(d.iloc[:, 0]).astype(int).astype(str), sex=d[col["sex"]].fillna("unknown").astype(str).str.strip().str.lower(), age=pd.to_numeric(d[col["age"]], errors="coerce")))
    q = pd.DataFrame(dict(id=q.iloc[:, 0].astype(int).astype(str), cohort=q.iloc[:, 1].astype(str).str.strip(), quality=q.iloc[:, 7])).merge(d, on="id", how="left", validate="1:1")
    q["sex"] = q["sex"].fillna("unknown")
    e = q[(q["quality"] >= 2) & ~q["id"].isin(NO_WRIST)].copy()
    rng, b = np.random.default_rng(SEED), []
    for g in sorted((e["cohort"] + e["sex"]).unique()):
        i = rng.permutation(sorted(e.loc[e["cohort"] + e["sex"] == g, "id"]))
        b += list(i[:(len(i) + 1) // 2])
    e["half"] = np.where(e["id"].isin(b), "building", "test")
    return e[["id", "cohort", "quality", "sex", "age", "half"]]


# ---------- one walk ----------
def one_walk(a, b, contacts, sec, untimed=0):
    """a, b: start and end in whole seconds; contacts: times of foot contacts; sec: recorded steps in each second; untimed: steps the reference knows of but could not time."""
    c = np.sort(contacts[(contacts >= a) & (contacts < b)])
    gaps = np.diff(np.concatenate([[a], c, [b]]))
    s, n = sec[a:b], len(c) + untimed
    k = len(s) // PIECE
    return dict(length=b - a, true=n, count=s.sum(), pace=60 * s.sum() / (b - a), true_pace=60 * n / (b - a), gap=gaps[gaps > GAP_S].sum() / (b - a),
                silent=100 * np.mean(s[:k * PIECE].reshape(k, PIECE).sum(axis=1) == 0) if k else np.nan)


def table(z, who, counter):
    """Every walk of one person with at least 10 seconds."""
    sec, rows = z[counter], []
    for i, (s, e) in enumerate(z["walks"]):
        a, b = int(round(s)), min(int(round(e)), len(sec))
        if b - a >= PIECE:
            rows.append(dict(who=who, start=a, **one_walk(a, b, z["contacts"][z["walk_of"] == i], sec, z["untimed"][i])))
    return rows


def minutes(z, who, counter):
    """Clock minutes with at least 20 true steps, whatever else happened in them."""
    n = len(z[counter]) // 60
    t = np.bincount((np.unique(z["contacts"]) // 60).astype(int), minlength=n)[:n]
    c = z[counter][:n * 60].reshape(n, 60).sum(axis=1)
    return [dict(who=who, true=t[i], count=c[i], pace=float(c[i])) for i in np.flatnonzero(t >= VISIBLE)]


# ---------- from the files to steps in each second ----------
def find(x, word, path=""):
    """Every branch of a recording whose name holds the word."""
    for f in getattr(x, "_fieldnames", []):
        if word in f.lower():
            yield path + "." + f, getattr(x, f)
        else:
            yield from find(getattr(x, f), word, path + "." + f)


def one_file(job):
    """One person: steps per second from both counters, the reference walks and their foot contacts."""
    import scipy.io as sio
    import counters as co
    folder, path, out = job
    who = os.path.basename(path)[:-4]
    r = sio.loadmat(path, squeeze_me=True, struct_as_record=False)["data"].TimeMeasure1.Recording4
    w = [(k, v) for k, v in find(r, "wrist") if getattr(getattr(v, "Acc", None), "ndim", 0) == 2]
    if len(w) != 1:
        return who, f"{len(w)} wrist signals"
    a, fs, ref = np.asarray(w[0][1].Acc, float), float(w[0][1].Fs.Acc), r.Standards.INDIP.ContinuousWalkingPeriod
    t, bad = np.arange(len(a)) / fs, ~np.isfinite(a).all(axis=1)
    if bad.any():
        a = np.column_stack([np.interp(t, t[~bad], a[~bad, i]) for i in range(3)])
    size = float(np.median(np.linalg.norm(a, axis=1)))
    a = a / 9.80665 if size > 5 else a
    n = int(len(a) / fs)
    fit = lambda v: np.pad(v, (0, max(0, n - len(v))))[:n]
    ref = ref if isinstance(ref, (list, np.ndarray)) else [ref]
    c = [np.atleast_1d(np.asarray(x.InitialContact_Event, float)) for x in ref]
    lost = np.array([np.isnan(x).sum() for x in c])
    c = [np.unique(x[np.isfinite(x)]) for x in c]
    np.savez(os.path.join(out, who + ".npz"), oak=fit(co.oak_steps(t, a, co.oak(folder))), verisense=fit(co.verisense_steps(t, a)), walks=np.array([[float(x.Start), float(x.End)] for x in ref]),
             contacts=np.concatenate(c), untimed=lost, walk_of=np.repeat(np.arange(len(c)), [len(x) for x in c]))
    return who, f"{w[0][0]} {fs:g} Hz, size {size:.2f}, {n / 60:.0f} min, {len(ref)} walks, {sum(map(len, c))} contacts, last at {max(x.max() for x in c if len(x)) / 60:.0f} min, {100 * bad.mean():.2f}% filled in"


def moved(folder, m, counter, k, length=LENGTH, cut=0):
    """ADDED AFTER THE TEST, descriptive: the same walks with a mark that starts k seconds early and ends k seconds late; the first and last "cut" seconds of the mark are left out. Truth and count over what stays."""
    rows = []
    for c, i in m[["cohort", "id"]].to_numpy():
        z = dict(np.load(os.path.join(folder, f"{c}_{i}.npz")))
        d, _ = used(pd.DataFrame(table(z, i, counter)), length)
        t, sec = np.unique(z["contacts"]), z[counter]
        for a, n in d[["start", "length"]].to_numpy().astype(int):
            x, y = max(0, a - k + cut), min(len(sec), a + n + k - cut)
            true, got = ((t >= x) & (t < y)).sum(), sec[x:y].sum()
            rows.append(dict(who=i, under=got <= .9 * true, pace=60 * got / (y - x)))
    return pd.DataFrame(rows)


# ---------- the rule ----------
def named(d, rule):
    kind, p, q = rule
    low, still = d["pace"] < (p or 0), d["silent"] >= (q or 0)
    return {"pace": low, "silent": still, "or": low | still, "and": low & still}[kind]


def choose(d):
    """The rule with the largest (found minus false alarms); within 1 point the simplest, then the middle cutoff, then the one that finds more."""
    u = d["under"].to_numpy()
    low, still = np.array([d["pace"] < p for p in PACES]), np.array([d["silent"] >= q for q in SILENT])
    sc = lambda n: (100 * n[u].mean(), 100 * n[~u].mean())
    c = [(("pace", p, None), *sc(low[i])) for i, p in enumerate(PACES)] + [(("silent", None, q), *sc(still[j])) for j, q in enumerate(SILENT)]
    both = [((k, p, q), *sc(low[i] | still[j] if k == "or" else low[i] & still[j])) for k in ("or", "and") for i, p in enumerate(PACES) for j, q in enumerate(SILENT)]

    def best(x):
        top = max(f - a for _, f, a in x)
        x = [y for y in x if y[1] - y[2] >= top - 1]
        x = [y for y in x if y[0][0] in ("pace", "silent")] or x
        mid = []
        for k in ("pace", "silent", "or", "and"):
            z = [y for y in x if y[0][0] == k]
            mid += z[(len(z) - 1) // 2:len(z) // 2 + 1]                                # the middle one, or the two in the middle
        return max(mid, key=lambda y: y[1])
    return dict(chosen=best(c + both), pace=best(c[:len(PACES)]), silent=best(c[len(PACES):]), pair=max(both, key=lambda y: y[1] - y[2]))


def rates(d, n):
    return 100 * n[d["under"]].mean(), 100 * n[~d["under"]].mean()


def scored(d, n, rng):
    r = la.shares(d["under"], n, d["who"], rng)
    return dict(r, target=la.target(r))


def used(w, length):
    w = w[(w["length"] >= length) & (w["true"] > 0)]
    d = w[w["gap"] <= GAP_SHARE].copy()
    d["under"] = d["count"] <= .9 * d["true"]
    return d, len(w) - len(d)


def counted(d):
    return dict(walks=len(d), people=int(d["who"].nunique()), undercounted=float(100 * d["under"].mean()), per_100=float(100 * d["count"].sum() / d["true"].sum()), true_pace=[float(x) for x in np.percentile(d["true_pace"], [25, 50, 75])],
                truly_under_80=float(100 * (d["true_pace"] < 80).mean()))


def question_1(w, m, rng):
    """The rule unchanged, on everybody given."""
    out = {}
    for n in (LENGTH, 60, 10):
        d, left = used(w, n)
        f = d["pace"] < la.CADENCE
        o = dict(counted(d), gaps_not_used=left, rule=scored(d, f, rng))
        if n == LENGTH:
            slow = d["true_pace"] < 80
            o["false_alarms_truly_under_80"] = float(100 * slow[f & ~d["under"]].mean())
            o["false_share_slow"], o["false_share_others"] = (float(100 * f[~d["under"] & k].mean()) for k in (slow, ~slow))
            o["visible"] = scored(d[(d["pace"] >= VISIBLE) | ~d["under"]], f[(d["pace"] >= VISIBLE) | ~d["under"]], rng)
            o["cohorts"] = {}
            for c, i in m.groupby("cohort"):
                k = d["who"].isin(i["id"])
                if d[k]["who"].nunique() >= 11:
                    o["cohorts"][c] = dict(counted(d[k]), found=float(100 * f[k & d["under"]].mean()), false=float(100 * f[k & ~d["under"]].mean()))
            s = m.set_index("id")["sex"].reindex(d["who"]).to_numpy()
            k = np.isin(s, ["female", "male"])
            r = la.shares(d["under"][k], f[k], d["who"][k], rng, s[k] == "female")
            o["sex"] = {x: dict(r[x], label=la.label(r[x], *r[x]["diff"][1:])) for x in ("found", "false")}
        out[str(n)] = o
    return out


def load(folder, m, counter):
    w, q = [], []
    for c, i in m[["cohort", "id"]].to_numpy():
        z = dict(np.load(os.path.join(folder, f"{c}_{i}.npz")))
        w += table(z, i, counter)
        q += minutes(z, i, counter)
    q = pd.DataFrame(q)
    q["under"] = q["count"] <= .9 * q["true"]
    return pd.DataFrame(w), q


def study(folder, m, rng):
    out, t = {}, m[m["half"] == "test"]
    for c in COUNTERS:
        w, q = load(folder, m, c)
        d, left = used(w[w["who"].isin(t["id"])], LENGTH)
        out[c] = dict(question_1=question_1(w, m, rng), question_2={k: scored(d, named(d, v), rng) for k, v in CHOSEN.items()}, test_half=dict(counted(d), gaps_not_used=left), minutes=scored(q, q["pace"] < la.CADENCE, rng))
    return out


def text(o):
    f = lambda v: f"{v[0]:.1f} ({v[1]:.1f} to {v[2]:.1f})"
    row = lambda n, r: f"  {n}: {r['people']} people, {r['yes']} undercounted, {r['no']} not; found {f(r['found'])} [{r['target']['found']}], false alarms {f(r['false'])} [{r['target']['false']}], right when named {f(r['right'])}"
    about = lambda r: f"{r['walks']} walks of {r['people']} people, {r['undercounted']:.0f}% undercounted, {r['per_100']:.0f} recorded for every 100 true steps; true steps a minute {r['true_pace'][1]:.0f} (middle half {r['true_pace'][0]:.0f} to {r['true_pace'][2]:.0f}), {r['truly_under_80']:.0f}% truly under 80"
    L = ["Walks known to be walks, daily life, reference from sensors on the feet (Mobilise-D). Rules: marked_walks_protocol.md. Targets: found at least 80, false alarms at most 20"]
    for c, n in COUNTERS.items():
        L += ["", f"{n}. QUESTION 1, rule unchanged, all people"]
        for k, r in o[c]["question_1"].items():
            L += [f" at least {k} s: {about(r)}; {r['gaps_not_used']} walks not used for gaps", row("under 80 recorded", r["rule"])]
            if "sex" in r:
                L += [row("the same, undercounted walks that left a trace", r["visible"]), f"  of the false alarms {r['false_alarms_truly_under_80']:.0f}% truly under 80; false alarms in walks truly under 80: {r['false_share_slow']:.0f}%, in the others: {r['false_share_others']:.0f}%"]
                L += [f"  {g}: {about(x)}; found {x['found']:.0f}, false alarms {x['false']:.0f}" for g, x in r["cohorts"].items()]
                L += [f"  women minus men, {x}: {f(v['diff'])}, people {v['people']}: {v['label']}" for x, v in r["sex"].items()]
        L += [f"{n}. QUESTION 2, test half: {about(o[c]['test_half'])}; {o[c]['test_half']['gaps_not_used']} walks not used for gaps"] + [row(k, r) for k, r in o[c]["question_2"].items()] + [row("everyday minutes with at least 20 true steps, rule unchanged, all people", o[c]["minutes"])]
    return "\n".join(L)


def test():
    sec = np.zeros(100)
    sec[10:20], sec[30:40] = 2, 1                                                       # SYNTHETIC
    contacts = np.concatenate([np.arange(10, 30, .5), np.arange(35, 40, .5), [90.]])
    w = one_walk(10, 40, contacts, sec)
    ok = [w["true"] == 50, w["count"] == 30, w["pace"] == 60, w["true_pace"] == 100, abs(w["silent"] - 100 / 3) < 1e-9, abs(w["gap"] - 5.5 / 30) < 1e-9]
    z = dict(oak=sec, walks=np.array([[10., 40.], [88., 92.]]), contacts=contacts, walk_of=np.array([0] * 50 + [1]), untimed=np.array([2, 0]))
    ok += [[r["true"] for r in table(z, "P", "oak")] == [52], minutes(z, "P", "oak") == [dict(who="P", true=50, count=30.0, pace=30.0)]]
    d = pd.DataFrame(dict(pace=[30., 50, 70, 110, 78, 60], silent=[60., 50, 0, 0, 0, 0], under=[True, True, False, False, False, False]))
    r = choose(d)["chosen"]
    ok += [r[1:] == (100, 0) and r[0][0] in ("pace", "silent"), list(named(d, ("or", 65, 55))) == [True, True, False, False, False, True], list(named(d, ("and", 65, 55))) == [True] + [False] * 5]
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["test"]:
        sys.exit(0 if test() else 1)
    if a[:1] == ["people"] and len(a) == 3:
        p = people(a[1])
        p.to_csv(a[2], index=False)
        print(p.groupby(["half", "cohort"]).size().unstack().to_string())
        sys.exit(0)
    if a[:1] == ["steps"] and len(a) == 6:
        os.makedirs(a[3], exist_ok=True)
        m = pd.read_csv(a[4], dtype={"id": str})
        jobs = [(a[1], os.path.join(a[2], f"{c}_{i}.mat"), a[3]) for c, i in m.loc[m["half"] == a[5], ["cohort", "id"]].to_numpy() if not os.path.exists(os.path.join(a[3], f"{c}_{i}.npz"))]
        with ProcessPoolExecutor(4) as ex:
            for r in ex.map(one_file, jobs):
                print(*r, flush=True)
        sys.exit(0)
    if a[:1] == ["look"] and len(a) == 3:
        m = pd.read_csv(a[2], dtype={"id": str}).query("half == 'building'")
        for c, n in COUNTERS.items():
            d, left = used(load(a[1], m, c)[0], LENGTH)
            print(n, counted(d), "not used for gaps", left)
            for k in PACES:
                print("  pace under", k, *np.round(rates(d, d["pace"] < k), 1), end=";")
            print()
            for k in SILENT:
                print("  silent from", k, *np.round(rates(d, d["silent"] >= k), 1), end=";")
            print()
            for k, v in choose(d).items():
                print("  ", k, v[0], np.round(v[1:], 1))
        sys.exit(0)
    if a[:1] == ["final"] and len(a) == 3:
        o = study(a[1], pd.read_csv(a[2], dtype={"id": str}), np.random.default_rng(SEED))
        print(text(o))
        p = os.path.join(HERE, "results", "marked_walks")
        if os.path.exists(p + ".json"):
            raise SystemExit("results exist already; the test is run once.")
        open(p + ".txt", "w", encoding="utf-8", newline="\n").write(text(o) + "\n")
        json.dump(o, open(p + ".json", "w", encoding="utf-8", newline="\n"), indent=1)
        sys.exit(0)
    if a[:1] == ["marks"] and len(a) == 3:
        m, rng = pd.read_csv(a[2], dtype={"id": str}), np.random.default_rng(SEED)
        L = ["ADDED AFTER THE TEST, descriptive, no target. The rule unchanged when the mark starts early and ends late; all people. Steps without a time are left out here, so the first line differs a little from the test"]
        for c, n in COUNTERS.items():
            for k, length, cut in [(k, LENGTH, 0) for k in (0, 5, 10, 15, 30)] + [(k, 60, 0) for k in (0, 5, 10, 15)] + [(k, 60, 15) for k in (0, 5, 10, 15, 20)]:
                d = moved(a[1], m, c, k, length, cut)
                r = la.shares(d["under"], d["pace"] < la.CADENCE, d["who"], rng)
                L.append(f"{n}, walks of at least {length} s, mark {k} s too long at each end{', first and last 15 s left out' if cut else ''}: {len(d)} walks, {100 * d['under'].mean():.0f}% undercounted; found {r['found'][0]:.1f} ({r['found'][1]:.1f} to {r['found'][2]:.1f}), false alarms {r['false'][0]:.1f} ({r['false'][1]:.1f} to {r['false'][2]:.1f})")
        print("\n".join(L))
        open(os.path.join(HERE, "results", "marked_walks_marks.txt"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
        sys.exit(0)
    raise SystemExit(__doc__)
