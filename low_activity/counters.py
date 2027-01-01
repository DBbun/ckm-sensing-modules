"""Two open step counters played over raw wrist movement: steps in each second. Rules: everyday_protocol.md.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Oak: Straczkiewicz et al., 2023 (code onnela-lab/forest, BSD-3, commit 7ba88ee; analysis.py and preprocess.py are kept outside the
repository and used unchanged). Verisense: written here in Python after the published code and its maintained copy in GGIR.
The license of the original is in THIRD_PARTY_NOTICE.txt.
Needs ssqueezepy, so it runs in an environment of its own.

Run:  <python of that environment> -I -X utf8 low_activity/counters.py test <folder with Oak's two files>
      <same> -I -X utf8 low_activity/counters.py run <folder with Oak's two files> <Wrist_100Hz folder> <out.npz>
"""
import os
import sys
import types
from concurrent.futures import ProcessPoolExecutor

import numpy as np

SET = dict(k=4, pmin=4, pmax=20, sim=-1.0, win=4, cont=4, var=.01, mag=1.25)          # revised settings, as in GGIR


def oak(folder):
    """Oak's own two files; the package around them (phones, maps) is not needed."""
    for n in ("forest", "forest.constants"):
        sys.modules.setdefault(n, types.ModuleType(n))
    sys.modules["forest.constants"].FP64Arr = np.ndarray
    out = {}
    for f in ("oak_preprocess.py", "oak_analysis.py"):
        p = os.path.join(folder, f)
        exec(compile(open(p, encoding="utf-8").read(), p, "exec"), out)
    return out


def oak_steps(t, a, o):
    _, vm = o["preprocess_bout"](t, a[:, 0], a[:, 1], a[:, 2])
    return o["find_walking"](vm)                                                       # steps per second, one value a second


def verisense_steps(t, a, s=SET, fs=15):
    """Peaks of the total acceleration that come at a walking rhythm, are alike, and lie in a stretch of movement."""
    g = np.arange(t[0], t[-1], 1 / fs)
    acc = np.sqrt(sum(np.interp(g, t, a[:, i]) ** 2 for i in range(3)))
    sec = np.zeros(int(np.ceil(len(acc) / fs)))
    if acc.std(ddof=1) < .025:
        return sec
    k, h, n = s["k"], round(s["k"] / 2), len(acc)
    first = np.arange(n // k) * k
    loc = first + acc[:n // k * k].reshape(-1, k).argmax(axis=1)
    loc = loc[(loc >= h)]                                                              # the published check needs h values before the peak
    near = np.array([acc[i - h:i + h + 1].argmax() == h for i in loc])
    loc = loc[near]
    loc = loc[acc[loc] > s["mag"]]
    if len(loc) < 3:
        return sec
    gap = np.append(np.diff(loc), 0)
    loc = loc[(gap > s["pmin"]) & (gap < s["pmax"])]
    if len(loc) < 3:
        return sec
    loc = loc[:-2][-np.abs(np.diff(acc[loc], 2)) > s["sim"]]
    m = len(loc)
    if m <= 5:
        return sec
    lively = np.array([acc[loc[i]:loc[i + 1] + 1].var(ddof=1) > s["var"] for i in range(m - 1)])
    keep = [i for i in range(s["cont"] - 1, m - 1) if lively[i - s["cont"] + 1:i + 1].sum() >= s["win"]]
    np.add.at(sec, loc[keep] // fs, 1)
    return sec


def one(job):
    folder, path = job
    import pandas as pd
    d = pd.read_csv(path)
    t = pd.to_datetime(d["timestamp"]).astype("datetime64[ns]").astype("int64").to_numpy() / 1e9
    t = t - t[0]
    a = d[["x", "y", "z"]].to_numpy(float)
    if np.median(np.sqrt((a ** 2).sum(axis=1))) > 5:                                    # m/s2; both counters expect g
        a = a / 9.80665
    n = int(t[-1]) // 60 * 60                                                          # whole minutes
    fit = lambda v: np.pad(v, (0, max(0, n - len(v))))[:n]
    return os.path.basename(path)[:3], dict(true=fit(np.bincount(t.astype(int), d["annotation"].to_numpy(float))), oak=fit(oak_steps(t, a, oak(folder))), verisense=fit(verisense_steps(t, a))), float(np.diff(t).max())


def test(folder):
    o, ok = oak(folder), []
    t = np.arange(0, 600, .01)
    rng = np.random.default_rng(3)
    for hz in (1.5, 1.8, 2.1):                                                          # SYNTHETIC
        a = np.zeros((len(t), 3))
        a[:, 0] = 1 + .5 * np.sin(2 * np.pi * hz * t) + rng.normal(0, .02, len(t))
        for n, v in (("oak", oak_steps(t, a, o)), ("verisense", verisense_steps(t, a))):
            r = v.sum() / (600 * hz)
            ok.append(abs(r - 1) < .05)
            print("ok   " if ok[-1] else "FAILS", n, f"{60 * hz:.0f} steps a minute: {100 * r:.1f}% counted")
    a = np.tile([1., 0, 0], (len(t), 1)) + rng.normal(0, .005, (len(t), 3))
    ok.append(oak_steps(t, a, o).sum() == 0 and verisense_steps(t, a).sum() == 0)
    print("ok   " if ok[-1] else "FAILS", "no movement, no steps")
    print(f"{sum(ok)} of {len(ok)} hold. SYNTHETIC data only.")
    return all(ok)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["test"] and len(a) == 2:
        sys.exit(0 if test(a[1]) else 1)
    if a[:1] != ["run"] or len(a) != 4:
        raise SystemExit(__doc__)
    jobs = [(a[1], os.path.join(a[2], f)) for f in sorted(os.listdir(a[2])) if f.endswith(".csv")]
    with ProcessPoolExecutor(8) as ex:
        r = list(ex.map(one, jobs))
    np.savez(a[3], **{f"{p}_{k}": v for p, d, _ in r for k, v in d.items()})
    print(len(r), "people; minutes", sum(len(d["true"]) // 60 for _, d, _ in r), "; largest gap between samples, s", max(g for *_, g in r))
