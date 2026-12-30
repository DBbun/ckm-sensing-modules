"""Two open cuff datasets: a cuff used at home, and an automated cuff against a listener.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6);
Uri Kartoun reviews. Rules, written before the data were downloaded: protocol.md. No model is called.
The files stay outside the repository; only aggregates are printed, none for fewer than 11 people.

Run:  python -I -X utf8 open_cuffs/open_cuffs.py test
      python -I -X utf8 open_cuffs/open_cuffs.py read home|clinic <folder>    names, codes, counts
      python -I -X utf8 open_cuffs/open_cuffs.py run  home|clinic <folder>    writes results/
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))

MM, PTS, MIN_N, SUPPRESS = 2.0, 5.0, 30, 11
BANDS = ((30, 40), (40, 50), (50, 60), (60, 70), (70, 200))
WHO = {30: 7.61 + 7.15, 40: 6.59 + 6.04, 50: 5.37 + 4.55, 60: 3.72 + 2.96, 70: 2.21 + 1.52 + 0.91 + 0.44 + 0.15 + 0.04 + 0.005}
# Module 7 (NHANES 2017-2018), mercury minus automated: estimate, low, high (bp_cuff/results)
MODULE7 = {"a": (1.5, 0.8, 2.2), "b": (-1.3, -2.2, -0.4), "c": (3.0, 2.2, 3.8), "d": (3.4, 2.2, 4.6), "e": (10.3, 8.1, 12.6)}


# ---------- statistics ----------
def cr2(X, y, g, c, level=0.95):
    """Least squares with errors clustered by person: CR2 variance and Satterthwaite degrees of freedom
    (Bell and McCaffrey) for the contrast c. Returns estimate, low, high, se, df."""
    B = np.linalg.inv(X.T @ X)
    b = B @ X.T @ y
    e = y - X @ b
    Bc = B @ c
    _, g = np.unique(g, return_inverse=True)
    order = np.argsort(g, kind="stable")
    X, e, g = X[order], e[order], g[order]
    cuts = np.flatnonzero(np.diff(g)) + 1
    v, own, xs = 0.0, [], []
    for idx in np.split(np.arange(len(g)), cuts):
        Xi = X[idx]
        lam, U = np.linalg.eigh(np.eye(len(idx)) - Xi @ B @ Xi.T)
        inv = np.where(lam > 1e-10, 1 / np.sqrt(np.clip(lam, 1e-10, None)), 0.0)
        a = U @ (inv * (U.T @ (Xi @ Bc)))          # A_i X_i B c
        v += float(a @ e[idx]) ** 2
        own.append(float(a @ a))
        xs.append(Xi.T @ a)
    P = np.array(xs)
    M = np.diag(own) - P @ B @ P.T                  # (I-H) is idempotent, so G'G = a_i'(I-H)_ij a_j
    df = np.trace(M) ** 2 / np.sum(M * M)
    est, se = float(c @ b), float(np.sqrt(v))
    q = stats.t.ppf(0.5 + level / 2, df)
    return dict(est=est, lo=est - q * se, hi=est + q * se, se=se, df=float(df))


def label(lo, hi, m):
    return "consistent" if -m <= lo and hi <= m else "gap" if lo > m or hi < -m else "unclear"


def near(lo, hi, m):
    return {"consistent": "close", "gap": "off"}.get(label(lo, hi, m), "unclear")


def exact(k, n):
    """Exact binomial interval, %."""
    lo = 0.0 if k == 0 else stats.beta.ppf(.025, k, n - k + 1)
    hi = 1.0 if k == n else stats.beta.ppf(.975, k + 1, n - k)
    return [100 * k / n, 100 * lo, 100 * hi]


def share(y):
    y = np.asarray(y, bool)
    return dict(n="under 11") if len(y) < SUPPRESS else dict(n=len(y), est=exact(int(y.sum()), len(y)))


def fit(y, cols, pid, c):
    X = np.column_stack([np.ones(len(y))] + [np.asarray(k, float) for k in cols])
    if np.linalg.matrix_rank(X) < X.shape[1]:
        return None
    y, c, pid = np.asarray(y, float), np.asarray(c, float), np.asarray(pid)
    return single(X, y, c) if len(np.unique(pid)) == len(y) else cr2(X, y, pid, c)


def single(X, y, c):
    """cr2 when every person has one row: the same numbers, without the loop over people (checked in test)."""
    B = np.linalg.inv(X.T @ X)
    b, lev = B @ X.T @ y, 1 - np.einsum("ij,jk,ik->i", X, B, X)
    a = np.where(lev > 1e-10, X @ B @ c / np.sqrt(np.clip(lev, 1e-10, None)), 0.0)
    P, o = X * a[:, None], a ** 2
    q, K = np.einsum("ij,jk,ik->i", P, B, P), B @ P.T @ P
    df = (o.sum() - q.sum()) ** 2 / (np.sum(o ** 2) - 2 * np.sum(o * q) + np.trace(K @ K))
    est, se = float(c @ b), float(np.sqrt(np.sum((a * (y - X @ b)) ** 2)))
    t = stats.t.ppf(.975, df)
    return dict(est=est, lo=est - t * se, hi=est + t * se, se=se, df=float(df))


def mean(y, pid=None):
    y = np.asarray(y, float)
    n = len(y) if pid is None else len(np.unique(pid))
    if n < SUPPRESS:
        return dict(n="under 11", label="unclear")
    r = fit(y, [], np.arange(len(y)) if pid is None else pid, [1])
    return dict(n=n, est=r["est"], lo=r["lo"], hi=r["hi"], label="unclear" if n < MIN_N else near(r["lo"], r["hi"], MM))


def diff(y, g, m, adjust=(), pid=None):
    """Group minus everybody else, with its interval and check 5 label. y in mm Hg, or 0/100 for shares."""
    y, g = np.asarray(y, float), np.asarray(g, bool)
    pid = np.arange(len(y)) if pid is None else np.asarray(pid)
    n = [len(np.unique(pid[g])), len(np.unique(pid[~g]))]
    show = n if min(n) >= SUPPRESS else ["under 11" if k < SUPPRESS else "not shown" for k in n]      # a small count must not follow from the other
    if min(n) < MIN_N:
        return dict(n=show, label="unclear", why="too few people")
    r = fit(y, [g, *adjust], pid, [0, 1] + [0] * len(adjust))
    if r is None:
        return dict(n=show, label="unclear", why="cannot be separated")
    return dict(n=n, est=r["est"], lo=r["lo"], hi=r["hi"], se=r["se"], df=r["df"], margin=m, label=label(r["lo"], r["hi"], m))


def widen(rows):
    k = max(len(rows), 1)
    for v in rows:
        if "se" in v:
            q = stats.t.ppf(1 - .025 / k, v["df"]) if v["se"] else 0
            v["wide"] = [v["est"] - q * v["se"], v["est"] + q * v["se"]]
            v["label_wide"] = label(*v["wide"], v["margin"])
        else:
            v["label_wide"] = "unclear"


def direction(lo, hi, sign):
    return "holds" if (lo > 0 if sign > 0 else hi < 0) else "contradicted" if (hi < 0 if sign > 0 else lo > 0) else "unclear"


def fisher(r, n):
    z, h = np.arctanh(r), 1.959964 / np.sqrt(n - 3)
    return [float(r), float(np.tanh(z - h)), float(np.tanh(z + h))]


def count(rows, key):
    return {k: sum(v[key] == k for v in rows) for k in ("consistent", "gap", "unclear")}


# ---------- part A: home ----------
# d: one row for each person: site (Kenya, The Gambia), female, age, hs hd (home), ms md (daytime monitor), valid
PAPER = {"Kenya": dict(n=696, age=(55, 43, 68), bands=(136, 136, 138, 141, 145), male=240, hs=(127, 20), ms=(123, 18), hd=(81, 10), md=(76, 10),
                       high_home=(268, 38.5, 34.9, 42.2), high_mon=(185, 26.6, 23.3, 30.0), neither=(402, 57.8, 54.0, 61.4), home_only=(109, 15.7, 13.1, 18.6),
                       mon_only=(26, 3.7, 2.6, 5.4), both=(159, 22.8, 19.9, 26.1), sens=(85.9, 80.1, 90.6), spec=(78.7, 74.9, 82.1), ppv=(59.3, 53.2, 65.3),
                       npv=(93.9, 91.2, 96.0), auroc=(82.3, 79.2, 85.4), lrp=4.03, lrn=0.18, dor=22.6, bias=(-3.59, -4.48, -2.71), loa=(-27.3, 20.1), r=(-0.139, -0.101),
                       std=dict(hs=123, ms=121, hd=80, md=76, high_home=32.5, high_mon=23.1, neither=63.6, home_only=13.5, mon_only=4.1, both=19.0, sens=82.6, spec=82.4, ppv=58.6, npv=94.0)),
         "The Gambia": dict(n=583, age=(53, 43, 65), bands=(128, 122, 117, 111, 105), male=234, hs=(124, 18), ms=(125, 17), hd=(81, 9), md=(78, 9),
                            high_home=(207, 35.5, 31.6, 39.5), high_mon=(177, 30.4, 26.6, 34.3), neither=(329, 56.4, 52.4, 60.4), home_only=(77, 13.2, 10.7, 16.2),
                            mon_only=(47, 8.1, 6.1, 10.6), both=(130, 22.3, 19.1, 25.9), sens=(73.4, 66.3, 79.8), spec=(81.0, 76.9, 84.7), ppv=(62.8, 55.8, 69.4),
                            npv=(87.5, 83.7, 90.7), auroc=(77.2, 73.5, 81.0), lrp=3.87, lrn=0.32, dor=11.8, bias=(0.35, -0.69, 1.39), loa=(-25.2, 25.9), r=(-0.083, -0.090),
                            std=dict(hs=122, ms=123, hd=80, md=78, high_home=31.2, high_mon=27.1, neither=60.6, home_only=12.4, mon_only=8.3, both=18.8, sens=68.7, spec=83.5, ppv=59.9, npv=88.1))}


def high(s, d, lim=(135, 85)):
    return (np.asarray(s) >= lim[0]) | (np.asarray(d) >= lim[1])


def standard(y, age):
    """Average standardized to the WHO standard population over the five age bands; None if a band is empty."""
    y, age = np.asarray(y, float), np.asarray(age, float)
    m = [y[(age >= a) & (age < b)] for a, b in BANDS]
    return None if any(len(k) == 0 for k in m) else float(np.average([k.mean() for k in m], weights=[WHO[a] for a, _ in BANDS]))


def step1_home(v):
    rows = []

    def add(site, kind, what, ours, printed, dec):
        u = 10.0 ** -dec
        off = np.inf if ours is None else abs(np.floor(ours / u + .5) * u - printed)
        rows.append(dict(site=site, kind=kind, what=what, printed=printed, ours=None if ours is None else round(float(ours), dec + 1),
                         label="matched" if off < u / 10 else "close" if off < 1.1 * u else "missed"))
    for site, p in PAPER.items():
        x = v[v["site"] == site]
        n, age = len(x), x["age"]
        H, M = high(x["hs"], x["hd"]), high(x["ms"], x["md"])
        cr = lambda w, o, q, k: add(site, "crude", w, o, q, k)
        cr("people", n, p["n"], 0)
        cr("men", int((~x["female"]).sum()), p["male"], 0)
        if age.notna().all():
            for w, o, q in zip(("age, median", "age, 25%", "age, 75%"), np.percentile(np.floor(age), [50, 25, 75]), p["age"]):
                cr(w, o, q, 0)
            for (a, b), q in zip(BANDS, p["bands"]):
                cr(f"ages from {a}", int(((age >= a) & (age < b)).sum()), q, 0)
        for k in ("hs", "ms", "hd", "md"):
            cr(f"{k} mean", x[k].mean(), p[k][0], 0)
            cr(f"{k} SD", x[k].std(), p[k][1], 0)
        sets = dict(high_home=H, high_mon=M, neither=~H & ~M, home_only=H & ~M, mon_only=~H & M, both=H & M)
        for k, s in sets.items():
            cr(f"{k} people", int(s.sum()), p[k][0], 0)
            for w, o, q in zip(("%", "low", "high"), exact(int(s.sum()), n), p[k][1:]):
                cr(f"{k} {w}", o, q, 1)
        acc = dict(sens=(H, M), spec=(~H, ~M), ppv=(M, H), npv=(~M, ~H))
        e = {k: exact(int((a & b).sum()), int(b.sum())) for k, (a, b) in acc.items()}
        se, sp, n1, n0 = e["sens"][0] / 100, e["spec"][0] / 100, M.sum(), (~M).sum()
        s = 50 * np.sqrt(se * (1 - se) / (n1 - 1) + sp * (1 - sp) / (n0 - 1))
        e["auroc"] = [50 * (se + sp), 50 * (se + sp) - 1.96 * s, 50 * (se + sp) + 1.96 * s]
        for k, t in e.items():
            for w, o, q in zip(("%", "low", "high"), t, p[k]):
                cr(f"{k} {w}", o, q, 1)
        cr("LR+", se / (1 - sp), p["lrp"], 2)
        cr("LR-", (1 - se) / sp, p["lrn"], 2)
        cr("DOR", (se / (1 - se)) / ((1 - sp) / sp), p["dor"], 1)
        d = x["ms"] - x["hs"]                                              # the paper's direction
        h = stats.t.ppf(.975, n - 1) * d.std() / np.sqrt(n)
        for w, o, q in zip(("mean", "low", "high"), (d.mean(), d.mean() - h, d.mean() + h), p["bias"]):
            cr(f"systolic difference {w}", o, q, 2)
        for w, o, q in zip(("low", "high"), (d.mean() - 1.96 * d.std(), d.mean() + 1.96 * d.std()), p["loa"]):
            cr(f"limit of agreement {w}", o, q, 1)
        cr("correlation, systolic", np.corrcoef(d, x["ms"] + x["hs"])[0, 1], p["r"][0], 3)
        cr("correlation, diastolic", np.corrcoef(x["md"] - x["hd"], x["md"] + x["hd"])[0, 1], p["r"][1], 3)
        if not age.notna().all():
            continue                                                       # the published files hold no age
        for k in ("hs", "ms", "hd", "md"):
            add(site, "standardized", f"{k} mean", standard(x[k], age), p["std"][k], 0)
        for k, s_ in sets.items():
            add(site, "standardized", f"{k} %", standard(100 * s_, age), p["std"][k], 1)
        for k, (a, b) in acc.items():
            add(site, "standardized", f"{k} %", standard(100 * a[b], age[b]), p["std"][k], 1)
    crude = [r for r in rows if r["kind"] == "crude"]
    good = sum(r["label"] != "missed" for r in crude)
    tally = {k: {l: sum(r["label"] == l for r in rows if r["kind"] == k) for l in ("matched", "close", "missed")} for k in ("crude", "standardized")}
    return dict(rows=rows, tally=tally, good=good, total=len(crude), go_on=bool(good >= .9 * len(crude)))


def home(d, stop=True):
    v = d[d["valid"]].reset_index(drop=True)
    out = dict(records=len(d), valid=len(v), step1=step1_home(v))
    if stop and not out["step1"]["go_on"]:
        return out
    ds, dd = v["hs"] - v["ms"], v["hd"] - v["md"]
    H, M, ken = high(v["hs"], v["hd"]), high(v["ms"], v["md"]), (v["site"] == "Kenya").to_numpy()
    G = {"women, against men": (v["female"].to_numpy(), [ken]), "60 or older, against under 60": ((v["age"] >= 60).to_numpy(), [ken]),
         "Kenya, against The Gambia": (ken, [])}
    aged = bool(v["age"].notna().all())
    if not aged:
        G.pop("60 or older, against under 60")
    rows, own = {}, {}
    for g, (z, adj) in G.items():
        sub = lambda y, k, m: diff(y[k], z[k], m, [a[k] for a in adj])
        e = np.ones(len(v), bool)
        rows[g] = {"systolic difference": sub(ds.to_numpy(), e, MM), "diastolic difference": sub(dd.to_numpy(), e, MM),
                   "sensitivity": sub(100.0 * H, M, PTS), "specificity": sub(100.0 * ~H, ~M, PTS)}
        a, b = g.split(", against ")
        for nm, k in ((a, z), (b, ~z)):
            own[nm] = dict(systolic=mean(ds[k]), diastolic=mean(dd[k]), sensitivity=share(H[k & M]), specificity=share(~H[k & ~M]), sd=float(ds[k].std()))
    main = [r for g in rows.values() for r in g.values()]
    widen(main)
    out["groups"], out["own"], out["everybody"] = rows, own, dict(systolic=mean(ds), diastolic=mean(dd), sd=float(ds.std()), sensitivity=share(H[M]), specificity=share(~H[~M]))
    out["main_labels"], out["main_labels_all_together"] = count(main, "label"), count(main, "label_wide")
    out["age_bands"] = {} if not aged else {f"{a} to {b - 1}" if b < 200 else f"{a} or older": diff(ds, (v["age"] >= a) & (v["age"] < b), MM, [ken]) for a, b in BANDS}
    # claims
    c = {}
    for site, k in (("Kenya", ken), ("The Gambia", ~ken)):
        m = mean(ds[k])
        c["a" if site == "Kenya" else "b"] = dict(value=m, outcome=direction(m["lo"], m["hi"], 1) if site == "Kenya" else ("holds" if m["lo"] <= 0 <= m["hi"] else "contradicted"))
        r = fisher(np.corrcoef(ds[k], (v["hs"] + v["ms"])[k])[0, 1], int(k.sum()))
        c[f"c {site}"] = dict(value=r, outcome=direction(r[1], r[2], 1))
        s = exact(int((H & M)[k].sum()), int(M[k].sum()))
        c[f"d {site}"] = dict(value=s, outcome="holds" if s[1] > 70 else "contradicted" if s[2] <= 70 else "unclear")
    L = [rows[g][q]["label"] for g in list(rows)[:-1] for q in ("sensitivity", "specificity")]
    c["e"] = dict(value=L, outcome="holds" if set(L) == {"consistent"} else "contradicted" if "gap" in L else "unclear")
    out["claims"] = c
    # who is left out, among the records in the file
    k = (d["female"].notna() & (d["age"].notna() | (not aged))).to_numpy()
    q = d[k]
    kq = (q["site"] == "Kenya").to_numpy()
    y = 100.0 * (~q["valid"].astype(bool)).to_numpy()
    out["left_out"] = dict(records_without_age_or_sex=int((~k).sum()), all=share(y > 0), women=diff(y, q["female"].astype(bool), PTS, [kq]),
                           kenya=diff(y, kq, PTS), **(dict(sixty_or_older=diff(y, q["age"] >= 60, PTS, [kq])) if aged else {}))
    # readings just under the limit
    out["message"] = {}
    for lim in ((135, 85), (130, 80)):
        for site, w in (("both", np.ones(len(v), bool)), ("Kenya", ken), ("The Gambia", ~ken)):
            out["message"][f"{lim[0]}/{lim[1]} {site}"] = message(v[w], lim)
    out["bands"] = {nm: share(M[(v["hs"] >= a) & (v["hs"] < b)]) for nm, a, b in
                    (("under 120", 0, 120), ("120-129", 120, 130), ("130-134", 130, 135), ("135-139", 135, 140), ("140-149", 140, 150), ("150 or more", 150, 999))}
    return out


def message(x, lim, window=5):
    H, M = high(x["hs"], x["hd"], lim), high(x["ms"], x["md"], lim)
    inside = (~H & (x["hs"] >= lim[0] - window)).to_numpy()
    below = ~H & ~inside
    i, l = share(M[inside]), share(M[below])
    return dict(people=len(x), get_it=share(inside), high_in_window=i, high_below=l, found_without=share(H[M]), found_with=share((H | inside)[M]),
                works=bool("est" in i and "est" in l and i["n"] >= MIN_N and i["est"][1] > l["est"][2]))


# ---------- part B: clinic ----------
# d: one row for each reading, in time order: pid, female, age, bmi, arm, cuff, rhythm (True, False, missing), so do (device), sa da (listener), corrected
def clinic(d):
    d = d.copy()
    d["ds"], d["dd"] = d["sa"] - d["so"], d["da"] - d["do"]
    bad = int((d[["sa", "da", "so", "do"]].isna().any(axis=1) | (d["sa"] <= d["da"]) | (d["so"] <= d["do"])).sum())
    out = dict(readings=len(d), people=int(d["pid"].nunique()), broken=bad)
    out["go_on"] = out["readings"] == 1319 and out["people"] == 247 and bad == 0
    if not out["go_on"] and not d.attrs.get("synthetic"):
        return out
    out.update(over_readings=dict(systolic=[float(d["ds"].mean()), float(d["ds"].std())], diastolic=[float(d["dd"].mean()), float(d["dd"].std())]),
               listener_ends_in_0=dict(systolic=float(100 * (d["sa"] % 10 == 0).mean()), diastolic=float(100 * (d["da"] % 10 == 0).mean())))
    G = {"women, against men": lambda t: t["female"], "60 or older, against under 60": lambda t: ge(t["age"], 60), "BMI 30 or more, against below": lambda t: ge(t["bmi"], 30),
         "arm 42 cm or more, against below": lambda t: ge(t["arm"], 42), "rhythm disorder, against none": lambda t: t["rhythm"], EXTRA: lambda t: ge(t["arm"], 32)}
    first = d.groupby("pid", sort=False).head(1)
    one = first.set_index("pid").drop(columns=["ds", "dd"]).join(d.groupby("pid")[["ds", "dd"]].mean()).reset_index()
    ways = {"one value a person": one, "all readings": d, "first reading": first, "without corrected readings": person(d[~d["corrected"]])}
    res = {}
    for w, t in ways.items():
        r = dict(everybody=dict(systolic=mean(t["ds"], t["pid"]), diastolic=mean(t["dd"], t["pid"])), groups={}, own={})
        for g, f in G.items():
            z = f(t)
            k = z.notna().to_numpy()
            z, u = z[k].astype(bool).to_numpy(), t[k]
            r["groups"][g] = {q: diff(u[c], z, MM, pid=u["pid"]) for q, c in (("systolic", "ds"), ("diastolic", "dd"))}
            small = min(u["pid"][z].nunique(), u["pid"][~z].nunique()) < SUPPRESS
            if small:
                continue                                    # no averages for the two sides either
            a, b = g.split(", against ")
            for nm, s in ((a, z), (f"{b} ({a})", ~z)):
                r["own"][nm] = {q: mean(u[c][s], u["pid"][s]) for q, c in (("systolic", "ds"), ("diastolic", "dd"))}
        res[w] = r
    P, Q = res["one value a person"], res["all readings"]
    for g in G:
        for q in ("systolic", "diastolic"):
            p = P["groups"][g][q]
            p["label_one_value"] = p["label"]
            if p["label"] != Q["groups"][g][q]["label"]:
                p["label"] = "unclear"
    main = [P["groups"][g]["systolic"] for g in G if g != EXTRA]
    widen(main)
    for p in main:
        if p["label"] == "unclear":
            p["label_wide"] = "unclear"
    out["ways"], out["main_labels"], out["main_labels_all_together"] = res, count(main, "label"), count(main, "label_wide")
    cuffs = one["cuff"].dropna()
    out["cuffs"] = {str(c): diff(one.loc[cuffs.index, "ds"], cuffs == c, MM) for c in sorted(cuffs.unique(), key=str)}
    E = P["everybody"]
    S = {"a": (E["systolic"], 1), "b": (E["diastolic"], -1), "c": (P["groups"]["women, against men"]["systolic"], 1),
         "d": (P["groups"]["BMI 30 or more, against below"]["systolic"], 1), "e": (P["groups"]["arm 42 cm or more, against below"]["systolic"], 1)}
    out["findings"] = {}
    for k, (v, sign) in S.items():
        if "lo" not in v:
            out["findings"][k] = dict(outcome="unclear", why="too few people", n=v["n"])
            continue
        m, lo, hi = MODULE7[k]
        se = np.hypot((v["hi"] - v["lo"]) / 3.92, (hi - lo) / 3.92)
        x = v["est"] - m
        out["findings"][k] = dict(value=[v["est"], v["lo"], v["hi"]], module7=[m, lo, hi], outcome=direction(v["lo"], v["hi"], sign),
                                  size=label(x - 1.96 * se, x + 1.96 * se, MM), size_difference=[x, x - 1.96 * se, x + 1.96 * se])
    return out


EXTRA = "arm 32 cm or more, against below"          # added after the counts were seen, before any comparison


def ge(s, x):
    return (s >= x).astype(object).where(s.notna(), None)


def person(d):
    return d.groupby("pid", sort=False).head(1).set_index("pid").drop(columns=["ds", "dd"]).join(d.groupby("pid")[["ds", "dd"]].mean()).reset_index()


# ---------- synthetic tests ----------
def fake_home(rng, n=1279, home=0.0, same=False, women=0.0):
    """SYNTHETIC people, never evidence."""
    site = np.where(rng.random(n) < .54, "Kenya", "The Gambia")
    f, age = rng.random(n) < .63, rng.uniform(30, 90, n)
    ms, md = rng.normal(123, 17, n), rng.normal(77, 9.5, n)
    e, u = (0, 0) if same else (rng.normal(0, 12, n), rng.normal(0, 7, n))
    return pd.DataFrame(dict(site=site, female=f, age=age, ms=ms, md=md, hs=ms + home + women * f + e, hd=md + u, valid=True))


def fake_clinic(rng, people=247, low=0.0, same=False):
    pid = np.repeat(np.arange(people), rng.integers(1, 10, people))
    n, pick = len(pid), lambda a: np.asarray(a)[pid]
    sa, da = 140 + rng.normal(0, 18, n), 80 + rng.normal(0, 9, n)
    e = 0 if same else pick(rng.normal(0, 5, people)) + rng.normal(0, 5, n)
    d = pd.DataFrame(dict(pid=pid, female=pick(rng.random(people) < .5), age=pick(rng.uniform(30, 90, people)), bmi=pick(rng.normal(29, 5, people)), arm=pick(rng.normal(33, 5, people)),
                          cuff=pick(np.where(rng.random(people) < .7, "M", "L")), rhythm=pick(rng.random(people) < .3), sa=sa, da=da, so=sa - low + e, do=da, corrected=False))
    d["female"], d["rhythm"] = d["female"].astype(object), d["rhythm"].astype(object)
    d.attrs["synthetic"] = True
    return d


def test():
    rng, ok = np.random.default_rng(1), []

    def say(good, msg):
        ok.append(bool(good))
        print(("ok    " if good else "FAILS ") + msg, flush=True)
    global step1_home
    keep, step1_home = step1_home, lambda v: dict(go_on=True)          # the paper's numbers do not belong to synthetic people
    try:
        h = home(fake_home(rng, same=True))
        say(h["everybody"]["systolic"]["est"] == 0 and h["everybody"]["sensitivity"]["est"][0] == 100 and h["main_labels"]["gap"] == 0 and h["main_labels"]["consistent"] == 12, "1. identical methods, home: 0, 100%, no gap")
        b = clinic(fake_clinic(rng, same=True))
        say(abs(b["ways"]["one value a person"]["everybody"]["systolic"]["est"]) < 1e-9 and b["main_labels"]["gap"] == 0, "1. identical methods, clinic: 0, no gap")
        h = home(fake_home(rng, home=5.0))
        say(4 < h["everybody"]["systolic"]["est"] < 6 and h["claims"]["a"]["outcome"] == "holds", f"4. home cuff 5 higher: {h['everybody']['systolic']['est']:+.1f}")
        b = clinic(fake_clinic(rng, low=5.0))
        v = b["ways"]["one value a person"]["everybody"]["systolic"]["est"]
        say(4 < v < 6 and b["findings"]["a"]["outcome"] == "holds", f"4. device 5 lower: {v:+.1f}")
        h = home(fake_home(rng, women=8.0))
        say(h["groups"]["women, against men"]["systolic difference"]["label"] == "gap", "a large built-in difference is called a gap")
    finally:
        step1_home = keep
    for true in (0.0, 2.0):
        e = []
        for _ in range(1000):
            z = rng.random(300) < .5
            r = diff(rng.normal(0, 8, 300) + true * z, z, MM)
            e.append((r["lo"], r["hi"], r["label"]))
        lo, hi, lab = (np.array(k) for k in zip(*e))
        cover = np.mean((lo <= true) & (true <= hi))
        good = .93 <= cover <= .97 and (true == 0 or (np.mean(lab == "consistent") <= .05 and np.mean(lab == "gap") <= .05))
        say(good, f"2. difference {true}: interval holds it {100 * cover:.1f}%; consistent {100 * np.mean(lab == 'consistent'):.1f}%, gap {100 * np.mean(lab == 'gap'):.1f}%")
    X = np.column_stack([np.ones(200), rng.random(200) < .3, rng.normal(0, 1, 200)])
    y, c = rng.normal(0, 8, 200) * (1 + X[:, 1]), np.array([0, 1.0, 0])
    p, q = single(X, y, c), cr2(X, y, np.arange(200), c)
    say(all(np.isclose(p[k], q[k]) for k in p), "extra: the fast form for one row a person equals cr2")
    e = []
    for _ in range(1000):
        s = rng.random(1200) < .5
        z = rng.random(1200) < np.where(s, .8, .4)
        e.append(diff(rng.normal(0, 12, 1200) + 5 * s, z, MM, [s])["est"])
    say(abs(np.mean(e)) < .1, f"3. countries differ, sex does not: {np.mean(e):+.2f}")
    r = exact(159, 185)
    say([round(k, 1) for k in r] == [85.9, 80.1, 90.6], f"exact interval, 159 of 185: {r[0]:.1f} ({r[1]:.1f}-{r[2]:.1f})")
    say("under 11" == share(np.ones(10))["n"] and "est" not in share(np.ones(10)), "fewer than 11 people are not shown")
    say(abs(sum(WHO.values()) - 49.265) < .01, "WHO weights, ages 30 and over, add up to 49.27")
    keep, step1_home = step1_home, lambda v: dict(go_on=True)
    h = home(fake_home(rng, same=True).assign(age=np.nan))
    step1_home = keep
    say(h["main_labels"]["consistent"] == 8 and len(h["claims"]["e"]["value"]) == 2, "extra: without ages, 8 main labels, claim e for sex only")
    say(dob_test(), "5. dates of birth become ages and do not leave the reader")
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


# ---------- reading ----------
def to_age(born, when):
    """Age in years; the dates themselves are not returned."""
    return ((pd.to_datetime(when, errors="coerce") - pd.to_datetime(born, errors="coerce")).dt.days / 365.25).rename("age")


def dob_test():
    a = to_age(pd.Series(["1960-01-01", "1990-07-01", None]), pd.Series(["2024-01-01"] * 3))
    return a.name == "age" and a.dtype == float and np.allclose(a[:2], [64, 33.5], atol=.05) and np.isnan(a[2])


def structure(d):
    """Names, types, counts, missing values; category names only for columns with 12 values or fewer. No comparison."""
    print(f"{len(d)} rows")
    for c in d.columns:
        try:
            k = d[c].nunique()
        except TypeError:
            print(f"  {c}: lists; missing {int(d[c].isna().sum())}")
            continue
        cat = d[c].value_counts() if k <= 12 else {}
        print(f"  {c}: {d[c].dtype}; {k} different; missing {int(d[c].isna().sum())}" + ("; " + ", ".join(f"{a}: {b if b >= SUPPRESS else 'under 11'}" for a, b in cat.items()) if len(cat) else ""))


CLINIC_FILE = "osc_aus_bpm_dataset_v2.json"


def raw_clinic(folder):
    with open(os.path.join(folder, CLINIC_FILE), encoding="utf-8") as f:
        return pd.DataFrame(json.load(f))


def read_clinic(folder):
    r = raw_clinic(folder)
    r["t"] = pd.to_datetime(r["creationDate"], utc=True)
    r = r.sort_values(["personalId", "t", "id"]).reset_index(drop=True)
    d = pd.DataFrame(dict(pid=r["personalId"], sa=r["sysPressureA"].astype(float), da=r["diasPressureA"].astype(float), so=r["sysPressureO"].astype(float), do=r["diasPressureO"].astype(float),
                          corrected=r["correctedVariables"].fillna("").str.contains("PressureA")))
    first = lambda c: r.groupby("personalId")[c].transform("first")          # first recorded value of the person
    d["female"], d["age"], d["bmi"], d["arm"], d["cuff"] = (first("gender") == "female").astype(object), first("age"), first("bmi"), first("armSize"), first("cuffType")
    d["rhythm"] = (first("rhythmDisorders") != "sinus rhythm").astype(object)
    return d


HOME_FILE = "Accuracy of HBPM_Dataset_anon.csv"


def raw_home(folder):
    return pd.read_csv(os.path.join(folder, HOME_FILE))


def read_home(folder, day=10, night=5):
    r = raw_home(folder)
    d = pd.DataFrame(dict(site=r["country"].map({"Kenya": "Kenya", "Gambia": "The Gambia"}), female=r["sex"] == "f", age=np.nan, hs=r["overall_home_sbp"], hd=r["overall_home_dbp"],
                          ms=r["sbp_awake"].astype(float), md=r["dbp_awake"].astype(float)))
    d["valid"] = r["overall_home_sbp"].notna() & (r["overall_home_readings"] >= 6) & (r["awake_readings"] >= day) & (r["asleep_readings"] >= night)
    return d


def few(v):
    """True if a share stands for 1 to 10 people, on either side."""
    k = round(v["n"] * v["est"][0] / 100) if "est" in v else 0
    return "est" in v and (0 < k < SUPPRESS or 0 < v["n"] - k < SUPPRESS)


def tidy(o):
    """Shares that stand for fewer than 11 people are not stored, nor a share they could be worked out from."""
    for m in o.get("message", {}).values():
        if few(m["high_in_window"]):
            m["high_in_window"] = dict(n=m["high_in_window"]["n"], few="fewer than 11 people high or not high")
            m["found_with"] = dict(n=m["found_with"]["n"], few="not shown")
    return o


def labels(o):
    return {**{f"{g}, {q}": v["label"] for g, x in o["groups"].items() for q, v in x.items()}, **{f"{g}, {q}, all together": v["label_wide"] for g, x in o["groups"].items() for q, v in x.items()},
            **{f"claim {k}": v["outcome"] for k, v in o["claims"].items()}, **{f"message {k} works": v["works"] for k, v in o["message"].items()},
            **{f"left out, {k}": v["label"] for k, v in o["left_out"].items() if isinstance(v, dict) and "label" in v}}


def pc(v):
    if "few" in v:
        return f"{v['few']}, n={v['n']}"
    return f"{v['est'][0]:.1f}% ({v['est'][1]:.1f} to {v['est'][2]:.1f}), n={v['n']}" if "est" in v else f"n={v['n']}"


def text_home(o, w):
    s = o["step1"]
    L = [f"A cuff used at home against a daytime monitor (doi:10.7910/DVN/5EEUGH, CC BY-NC 4.0; Lucinde et al., 2026, PMID 42994443). Home minus monitor. {w}. Rules: protocol.md",
         f"{o['records']} records, {o['valid']} valid", "", f"STEP 1. Printed values: {s['tally']['crude']} of {s['total']}"]
    L += [f"  {r['label']}: {r['site']}, {r['what']}: printed {r['printed']}, here {r['ours']}" for r in s["rows"] if r["label"] != "matched"]
    if "claims" not in o:
        return "\n".join(L + ["Stopped: fewer than 90% matched or close."])
    E = o["everybody"]
    L += ["", "STEP 2. The paper's claims"] + [f"  {k}: {v['outcome']}; " + (show(v["value"]) if isinstance(v["value"], dict) else str([round(float(x), 2) if isinstance(x, float) else x for x in v["value"]])) for k, v in o["claims"].items()]
    L += ["", "STEP 3. Groups", f"  everybody: systolic {show(E['systolic'])}, SD {E['sd']:.1f}; diastolic {show(E['diastolic'])}; found {pc(E['sensitivity'])}; right when not high {pc(E['specificity'])}"]
    L += [f"  {g}, {q}: {show(v)}" for g, x in o["groups"].items() for q, v in x.items()]
    L += [f"  own, {g}: systolic {show(v['systolic'])}, SD {v['sd']:.1f}; diastolic {show(v['diastolic'])}; found {pc(v['sensitivity'])}; right when not high {pc(v['specificity'])}" for g, v in o["own"].items()]
    L += [f"  Main labels: {o['main_labels']}; all together: {o['main_labels_all_together']}", "", "STEP 4. Left out of the records in the file: " + pc(o["left_out"]["all"])]
    L += [f"  {k}: {show(v)}" for k, v in o["left_out"].items() if isinstance(v, dict) and "label" in v]
    L += ["", "STEP 5. Readings just under the limit (within 5 mm Hg)"]
    for k, v in o["message"].items():
        L.append(f"  {k}: works {v['works']}; get it {pc(v['get_it'])}; high in the window {pc(v['high_in_window'])}; high below it {pc(v['high_below'])}; found without {pc(v['found_without'])}, with {pc(v['found_with'])}")
    return "\n".join(L + ["  High on the monitor by home systolic band: " + "; ".join(f"{k}: {pc(v)}" for k, v in o["bands"].items())])


def show(v):
    if "est" not in v:
        return f"n={'/'.join(map(str, v['n'])) if isinstance(v['n'], list) else v['n']} [{v['label']}]"
    n = "/".join(map(str, v["n"])) if isinstance(v["n"], list) else v["n"]
    return f"n={n} {v['est']:+.1f} ({v['lo']:+.1f} to {v['hi']:+.1f}) [{v['label']}" + (f"; all together: {v['label_wide']}]" if "label_wide" in v else "]")


def text_clinic(o):
    L = ["Automated cuff against a cardiologist listening, same deflation (OSC-AUS-BPM v2, doi:10.5281/zenodo.20627164, CC BY 4.0). Listener minus device, mm Hg. Rules: protocol.md",
         f"{o['readings']} readings, {o['people']} people, broken {o['broken']}"]
    if not o["go_on"]:
        return "\n".join(L + ["Stopped: the file is not as described."])
    for k in ("systolic", "diastolic"):
        L.append(f"All readings, {k}: average {o['over_readings'][k][0]:+.1f}, SD {o['over_readings'][k][1]:.1f}; listener values that end in 0: {o['listener_ends_in_0'][k]:.0f}%")
    L += ["", "MODULE 7'S FINDINGS HERE (a systolic lower, b diastolic higher, c women, d BMI 30 or more, e arm 42 cm or more)"]
    for k, v in o["findings"].items():
        L.append(f"  {k}: {v['outcome']}" + (f"; here {v['value'][0]:+.1f} ({v['value'][1]:+.1f} to {v['value'][2]:+.1f}), module 7 {v['module7'][0]:+.1f} ({v['module7'][1]:+.1f} to {v['module7'][2]:+.1f}); "
                 f"size: {v['size']}, difference {v['size_difference'][0]:+.1f} ({v['size_difference'][1]:+.1f} to {v['size_difference'][2]:+.1f})" if "value" in v else f"; {v['why']}"))
    for w, r in o["ways"].items():
        L += ["", w.upper()] + [f"  everybody, {q}: {show(v)}" for q, v in r["everybody"].items()]
        for g, v in r["groups"].items():
            L += [f"  {g}, {q}: {show(v[q])}" for q in ("systolic", "diastolic")]
        L += [f"  own average, {g}, {q}: {show(x)}" for g, v in r["own"].items() for q, x in v.items()]
    L += ["", f"Main labels: {o['main_labels']}; all together: {o['main_labels_all_together']}", "Cuff types against the others: " + "; ".join(f"{k} {show(v)}" for k, v in o["cuffs"].items())]
    return "\n".join(L)


def main(a):
    if a[:1] == ["test"]:
        sys.exit(0 if test() else 1)
    if len(a) != 3 or a[0] not in ("read", "run") or a[1] not in ("home", "clinic"):
        raise SystemExit(__doc__)
    if a[0] == "read":
        return structure((raw_clinic if a[1] == "clinic" else raw_home)(a[2]))
    if a[1] == "clinic":
        o = clinic(read_clinic(a[2]))
        txt = text_clinic(o)
    else:
        ways = {"Rule for a valid monitor as in the authors' code (10 daytime and 5 night readings; main)": (10, 5), "Rule as in the paper's text (20 and 7; second way)": (20, 7)}
        (w1, k1), (w2, k2) = ways.items()
        o = {w1: home(read_home(a[2], *k1))}
        o[w2] = home(read_home(a[2], *k2), stop=not o[w1]["step1"]["go_on"])
        o = {w: tidy(v) for w, v in o.items()}
        txt = text_home(o[w1], w1)
        if "claims" in o[w1]:                                              # the two ways differ by few people: only the labels of the second are stored
            one, two = labels(o[w1]), labels(o[w2])
            o[w2] = dict(labels=two, differ={k: [one[k], two[k]] for k in one if one[k] != two[k]})
            txt += f"\n\n{w2}: {len(one) - len(o[w2]['differ'])} of {len(one)} outcomes are the same. Different: " + "; ".join(f"{k}: {a} -> {b}" for k, (a, b) in o[w2]["differ"].items())
    print(txt)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    with open(os.path.join(HERE, "results", a[1] + ".txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(txt + "\n")
    with open(os.path.join(HERE, "results", a[1] + ".json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1, default=lambda v: v.item())


if __name__ == "__main__":
    main(sys.argv[1:])
