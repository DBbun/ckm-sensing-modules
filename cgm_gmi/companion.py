"""Module 5 as an executable companion: synthetic people with a glucose sensor and an HbA1c test, and scenarios.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md, written before this code. Everything made here is SYNTHETIC: it shows that the code does
what the paper describes and how the measure could fail. It is never evidence about real people.

  measure   aggregates the paper does not report, from the open files (no count under 30 people) -> inputs.json
  cohort    528 synthetic people like the source's -> synthetic/SYNTHETIC_people.csv
  score     the module's own code on their readings; values built from and held out -> results/virtual_cohort.json
  scenarios changed assumptions -> results/scenarios.json
  check 3   the real rerun scored by the entry's rule -> results/check3.json

From other code:   import companion; companion.run_companion(worn_days=10)
Command line:      python -I cgm_gmi/companion.py --set worn_days=10 --set sensor_shift=-10
Make everything:   python -I cgm_gmi/companion.py --all
Measure again:     python -I cgm_gmi/companion.py --measure <big_ideas_dir> <cgmacros_dir>
"""
import glob
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import signal, stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cgm  # noqa: E402
import run  # noqa: E402

PER_DAY = 288                              # one reading every 5 minutes
START = pd.Timestamp("2027-03-01")         # synthetic calendar
A, B = "the source's people", "the open data's people"
SIZE = {A: 528, B: 60}
DEFAULTS = dict(seed=1, people=A, n=None, worn_days=None, unlike_days_sd=0.0, sensor_shift=0.0, high_lost=0.0, reading_errors=0.0, unit_errors=0.0,
                gmi_too_high=0.0, spread=None)
MEAN_A, SD_A, CV_A = 165.0, 35.0, 0.36     # assumed for set A; the last is the limit between stable and unstable glucose (Battelino et al., 2019)
DAYS_A = (48, 13, 89)                      # Bergenstal et al., 2018: mean and range of days of readings
SHARE_05 = 28                              # Bergenstal et al., 2018, Table 3: % of people who differ by 0.5 points or more
OFFSET = 0.48                              # the average difference in the real data, points (results/rerun.json)
SCENARIOS = {                              # seeds 1-20
    "baseline": {},
    "ten days worn": dict(worn_days=10),
    "ten days unlike the rest": dict(worn_days=10, unlike_days_sd=15.0),
    "sensor reads 10 mg/dL low": dict(sensor_shift=-10.0),
    "30 of 100 high readings lost": dict(high_lost=0.3),
    "entry errors": dict(reading_errors=0.01),
    "unit errors": dict(unit_errors=0.01),
}
SORTED = {                                 # 100 draws: what sorting people by HbA1c does by itself
    "formula right for everyone": dict(people=B),
    "GMI too high by the same amount for everyone": dict(people=B, gmi_too_high=OFFSET),
    "the same, with the spread of the open data": dict(people=B, gmi_too_high=OFFSET, spread="open data"),
}
SIZES, AWAY, OTHERS = (15, 30, 100, 300), (0.0, 0.4, 0.8), 300
GROUPS = ("<5.7%", "5.7-6.4%", ">=6.5%")
WORKERS = min(6, max(1, (os.cpu_count() or 2) // 3))


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


def dump(o, *p):
    os.makedirs(os.path.dirname(os.path.join(HERE, *p)), exist_ok=True)
    with open(os.path.join(HERE, *p), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1, default=float)
        f.write("\n")


# ------------------------------------------------------------------ inputs measured in the open files
def measure(big_dir, cgm_dir):
    """Aggregates over the people of the main analysis (Dexcom, 7 days or more). Nothing about one person, no count under 30."""
    tr = []
    for f in sorted(glob.glob(os.path.join(big_dir, "Dexcom_*.csv"))):
        x = pd.read_csv(f, low_memory=False)
        x = x[x["Event Type"] == "EGV"]
        tr.append((pd.to_datetime(x["Timestamp (YYYY-MM-DDThh:mm:ss)"]), pd.to_numeric(x["Glucose Value (mg/dL)"], errors="coerce")))
    for f in sorted(glob.glob(os.path.join(cgm_dir, "CGMacros-0*.csv"))):
        x = pd.read_csv(f, usecols=["Timestamp", "Dexcom GL"])
        tr.append((pd.to_datetime(x["Timestamp"]), x["Dexcom GL"]))
    rows, shape = [], []
    for t, g in tr:
        r = pd.DataFrame(dict(time=t.to_numpy(), g=g.to_numpy(float))).dropna().drop_duplicates("time").set_index("time")["g"].sort_index()
        days = (r.index[-1] - r.index[0]).total_seconds() / 86400
        if days < run.MIN_DAYS:
            continue
        g5 = r.resample("5min").mean()
        d = g5.groupby(g5.index.date)
        full = d.count() >= 0.8 * PER_DAY
        m = g5.groupby(g5.index.hour).mean().reindex(range(24))
        rest = g5 - g5.index.hour.map(m).to_numpy() - g5.index.map(lambda q: q.date()).map(d.mean() - g5.mean()).to_numpy(float)
        rows.append(dict(mean=r.mean(), days=days, between=d.mean()[full].std() if full.sum() >= 3 else np.nan, within=d.std()[full].mean(), one_hour=rest.autocorr(12)))
        shape.append((m / m.mean()).to_numpy())
    T, lg = pd.DataFrame(rows), np.log
    n = len(T)
    assert n >= 30

    def power(y):
        q = T[T[y].notna()]
        assert len(q) >= 30
        b = np.polyfit(lg(q["mean"]), lg(q[y]), 1)
        return dict(people=len(q), power=round(float(b[0]), 3), constant=round(float(b[1]), 3), sd_of_the_rest_log=round(float((lg(q[y]) - np.polyval(b, lg(q["mean"]))).std(ddof=2)), 3))
    s = np.nanmean(shape, axis=0)
    return dict(about="Aggregates measured by DBbun in BIG IDEAs v1.1.3 and CGMacros v1.0.0 (PhysioNet, open access), Dexcom readings of the people with 7 or more days, because the paper does not report them.",
                n=n, mean_glucose_log=dict(mean=round(float(lg(T["mean"]).mean()), 4), sd=round(float(lg(T["mean"]).std(ddof=1)), 4)),
                sd_within_a_day=power("within"), sd_between_days=power("between"), alike_one_hour_apart=round(float(T["one_hour"].median()), 3),
                average_day=[round(float(v), 4) for v in s / s.mean()], days_worn=dict(mean=round(float(T["days"].mean()), 2), sd=round(float(T["days"].std(ddof=1)), 2)))


# ------------------------------------------------------------------ the people
def spread_of_the_source():
    """Spread of GMI minus HbA1c if 28% differ by 0.5 or more and the differences are normal."""
    return 0.5 / stats.norm.ppf(1 - SHARE_05 / 200)


def assumptions(changes):
    bad = set(changes) - set(DEFAULTS)
    if bad:
        raise ValueError(f"unknown assumption: {sorted(bad)}; known: {sorted(DEFAULTS)}")
    a = {**DEFAULTS, **changes}
    if a["people"] not in SIZE:
        raise ValueError(f"people must be one of {sorted(SIZE)}")
    if a["worn_days"] is not None and not 1 <= a["worn_days"] <= 90:
        raise ValueError("worn_days must be from 1 to 90")
    if a["spread"] not in (None, "open data"):
        raise ValueError("spread must be None or 'open data'")
    a["n"] = a["n"] or SIZE[a["people"]]
    return a


def people(I, a):
    """One row per person: true mean glucose over the three months, HbA1c, days worn, and how much glucose varies."""
    n, rng = a["n"], np.random.default_rng(a["seed"])
    P = pd.DataFrame(dict(synthetic=1, id=np.arange(9_000_001, 9_000_001 + n)))
    if a["people"] == A:
        M = np.clip(rng.normal(MEAN_A, SD_A, n), 90, 330)
        lo, hi = DAYS_A[1], DAYS_A[2]
        q = (DAYS_A[0] - lo) / (hi - lo)
        P["days"] = np.round(lo + (hi - lo) * rng.beta(4 * q, 4 * (1 - q), n)).astype(int)
        part = np.exp(np.polyval([I["sd_between_days"]["power"], I["sd_between_days"]["constant"]], np.log(M)) - np.polyval([I["sd_within_a_day"]["power"], I["sd_within_a_day"]["constant"]], np.log(M)))
        within = CV_A * M / np.sqrt(1 + part ** 2)
        between = part * within
    else:
        M = np.exp(rng.normal(I["mean_glucose_log"]["mean"], I["mean_glucose_log"]["sd"], n))
        P["days"] = np.clip(np.round(rng.normal(I["days_worn"]["mean"], I["days_worn"]["sd"], n)), run.MIN_DAYS, 14).astype(int)
        within, between = (np.exp(np.polyval([I[k]["power"], I[k]["constant"]], np.log(M)) + rng.normal(0, I[k]["sd_of_the_rest_log"], n)) for k in ("sd_within_a_day", "sd_between_days"))
    sd = spread_of_the_source() if a["spread"] is None else load("results", "rerun.json")["by_mean_glucose"]["sd_around_the_average"]
    chance = cgm.GMI_B * between / np.sqrt(P["days"])                                 # the part of the spread that few days add by themselves
    own = np.sqrt(np.maximum(sd ** 2 - 0.01 / 12 - chance ** 2, 0.25 * sd ** 2)) * rng.standard_normal(n)
    P["true_mean"], P["within"], P["between"] = M, within, between
    P["hba1c"] = np.round(cgm.gmi(M) - a["gmi_too_high"] + own, 1)
    return P


def readings(I, p, days, rng, mean, shift=0.0):
    """The sensor's readings of one person, whole mg/dL, between the sensor's limits."""
    n = int(days) * PER_DAY
    hour = np.repeat(np.tile(I["average_day"], int(days)), PER_DAY // 24)
    phi = I["alike_one_hour_apart"] ** (1 / 12)
    z = signal.lfilter([np.sqrt(1 - phi ** 2)], [1, -phi], rng.standard_normal(n), zi=[phi * rng.standard_normal()])[0]
    day = np.repeat(mean + p.between * rng.standard_normal(int(days)), PER_DAY)
    s2 = np.log1p(max((p.within / mean) ** 2 - np.var(I["average_day"]), 0.0004))
    return np.clip(np.round(np.maximum(day, 45) * hour * np.exp(np.sqrt(s2) * z - s2 / 2) + shift), 40, 400)


CLOCK = pd.date_range(START, periods=90 * PER_DAY, freq="5min")


def metrics_of(g, have=None):
    r = pd.DataFrame(dict(time=CLOCK[:g.size], glucose=g))
    return cgm.metrics(r if have is None else r[have], interval=5.0)


def recorded(I, a):
    """The module's own measures on the readings as the changed sensor recorded them: the table run.py makes from real files."""
    P = people(I, a)
    rng, out = np.random.default_rng(10_000 + a["seed"]), []
    new = np.random.default_rng(20_000 + a["seed"])                      # draws that belong to a changed assumption: the others stay the same
    wrong = set(new.choice(len(P), max(1, round(a["reading_errors"] * len(P))), replace=False)) if a["reading_errors"] else set()
    unit = new.choice(len(P), max(1, round(a["unit_errors"] * len(P))), replace=False) if a["unit_errors"] else []
    for i, p in enumerate(P.itertuples()):
        own = np.random.default_rng([a["seed"], i])
        g = readings(I, p, a["worn_days"] or p.days, own, p.true_mean + (a["unlike_days_sd"] * new.standard_normal() if a["unlike_days_sd"] else 0), a["sensor_shift"])
        have = None
        if a["high_lost"]:
            have = ~((g > 250) & (new.random(g.size) < a["high_lost"]))
        if i in wrong:
            g[new.integers(g.size)] *= 10
        out.append(dict(pid=p.id, a1c=p.hba1c, **metrics_of(g, have)))
    t = pd.DataFrame(out)
    t.loc[list(unit), "a1c"] = np.round(10.929 * (t.loc[list(unit), "a1c"] - 2.15))       # % to mmol/mol
    return P, t


def summary(t):
    d = t["gmi"] - t["a1c"]
    b, tab = run.mean_ci(d), cgm.agreement(t["gmi"], t["a1c"])
    g = t["a1c"].map(run.a1c_group)
    return dict(people=len(t), check2=run.ranges_ok(t), difference={k: b[k] for k in ("mean", "lo", "hi")}, share_ge_05=tab[">=0.5"][2], share_ge_10=tab[">=1.0"][2],
                gmi_mean=float(t["gmi"].mean()), by_hba1c_group={k: dict(n=int((g == k).sum()), mean=float(d[g == k].mean()) if (g == k).any() else None) for k in GROUPS})


def run_companion(**changes):
    """The module on synthetic people under changed assumptions. Every number returned is a projection, not evidence."""
    a = assumptions(changes)
    return dict(label="projected (synthetic people)", assumptions=a, **summary(recorded(load("inputs.json"), a)[1]))


# ------------------------------------------------------------------ scoring by the entry's rule (check 3)
CUTS = [f">={c:.1f}" for c in cgm.DIFF_CUTS]


def score(tab, slope, src, built=()):
    """tab: {cut: (%, low, high)}. A value with an interval matches if each lies inside the other's; one without, within 5%."""
    R, rows = src["results"]["abs_diff_gmi_a1c"]["value"], []
    kind = lambda w: ("built from" if w in built else "held out") if built else "check 3"           # noqa: E731
    for c in CUTS:
        (m, lo, hi), (e, l2, h2), w = tab[c], R[c], f"share that differs by {c[2:]} or more, %"
        rows.append(dict(value=w, kind=kind(c), here=round(m, 1), paper=e, here_95ci=[round(lo, 1), round(hi, 1)], paper_95ci=[l2, h2], matched=bool(l2 <= m <= h2 and lo <= e <= hi)))
    rows.append(dict(value="slope, points for each mg/dL", kind=kind("slope"), here=round(slope, 5), paper=cgm.GMI_B, matched=bool(abs(slope - cgm.GMI_B) <= 0.05 * cgm.GMI_B)))
    return rows


def count(rows):
    return {k: dict(matched=sum(r["matched"] for r in rows if r["kind"] == k), of=sum(r["kind"] == k for r in rows)) for k in dict.fromkeys(r["kind"] for r in rows)}


def check3():
    """The saved rerun on real data, scored by the entry's rule. No data are read."""
    R = load("results", "rerun.json")
    rows = score({c: tuple(R["agreement_main"][c][k] for k in ("pct", "lo", "hi")) for c in CUTS}, R["regression_a1c_on_mean_glucose"]["slope"], load("source_ir.json"))
    v = R["by_mean_glucose"]["share_ge_05_after_taking_the_average_away"]
    for r in rows:
        if not r["matched"]:
            r["cause"] = (f"GMI is {R['bias_gmi_minus_a1c']['mean']:.2f} points above HbA1c on average in these people; without that average, {v['pct']}% ({v['lo']} to {v['hi']}) would differ by 0.5 or more. "
                          "Why it is higher is not known: other people (most without diabetes), a newer sensor, 7 to 14 days instead of 48, other laboratories")
    return dict(rule="a value with a 95% interval matches if each value lies inside the other's interval; one without, if it is within 5% (complete_module_protocol.md, section 2)",
                evidence="real open data, people the source did not study, most without diabetes", counts=count(rows), values=rows)


COLUMNS = ["synthetic", "id", "hba1c", "days_worn", "n_readings", "mean_glucose", "cv_pct", "gmi", "tir_pct", "tbr70_pct", "tbr54_pct", "tar180_pct", "tar250_pct"]


def virtual_cohort(I, src):
    P, t = recorded(I, assumptions({}))
    t = t.assign(synthetic=1, id=t["pid"], hba1c=t["a1c"], n_readings=t["n_readings"].astype(int))
    os.makedirs(os.path.join(HERE, "synthetic"), exist_ok=True)
    t[COLUMNS].round(3).to_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), index=False, lineterminator="\n", float_format="%.10g")
    tab = {c: (100 * k / n, *cgm.wilson(k, n)) for c, (k, n, _) in cgm.agreement(t["gmi"], t["a1c"]).items() if c in CUTS}
    rows = score(tab, run.slope_ci(t["mean_glucose"], t["a1c"])["slope"], src, (">=0.5", "slope"))
    return dict(label="projected (synthetic people); not evidence", people=len(t), seed=1, counts=count(rows), values=rows,
                caution="all shares follow from one spread if the differences are normal, so the held out values test the shape only",
                inputs=dict(observed_in_the_paper=["the formula", "28% differ by 0.5 points or more", "days of readings: mean 48, 13 to 89", "number of people"],
                            observed_in_open_files_by_DBbun=[k for k in I if k not in ("about", "n")],
                            assumed=["the lasting difference between a person's HbA1c and the formula is normal and unrelated to glucose", "mean glucose of the source's people: 165 mg/dL, spread 35",
                                     "glucose varies by 36% around a person's mean in people with diabetes", "HbA1c reflects the same three months in everyone", "no reading is missing"]))


# ------------------------------------------------------------------ scenarios
def one(job):
    kind, name, seed = job
    I = load("inputs.json")
    if kind == "groups":                   # the same people for every size and distance; group members are added one after the other
        P, t = recorded(I, assumptions(dict(people=B, n=OTHERS + max(SIZES), seed=5000 + seed)))
        d, o = (t["gmi"] - t["a1c"]).to_numpy(), []
        rest = pd.Series(d[:OTHERS])
        for size in SIZES:
            for away in AWAY:
                e = run.against_others(pd.Series(d[OTHERS:OTHERS + size] - away), rest)
                o.append((size, away, run.difference_label(size, OTHERS, e[1], e[2], run.MARGIN_POINTS)))
        return kind, name, seed, o
    return kind, name, seed, summary(recorded(I, assumptions({**{**SCENARIOS, **SORTED}[name], "seed": seed}))[1])


def scenarios():
    jobs = [("one thing changed", k, s) for k in SCENARIOS for s in range(1, 21)] + [("sorted", k, s) for k in SORTED for s in range(1, 101)] + [("groups", "", s) for s in range(1, 101)]
    with ProcessPoolExecutor(WORKERS) as ex:
        got = list(ex.map(one, jobs, chunksize=2))
    avg = lambda v: round(float(np.mean(v)), 3)                                                     # noqa: E731
    out = {}
    for name in SCENARIOS:
        g = [r for k, n, _, r in got if n == name]
        out[name] = dict(changed=SCENARIOS[name], seeds=len(g), difference_mean=avg([r["difference"]["mean"] for r in g]), draws_interval_excludes_0=sum(r["difference"]["lo"] > 0 or r["difference"]["hi"] < 0 for r in g),
                         share_ge_05=avg([r["share_ge_05"] for r in g]), share_ge_05_lowest=avg(min(r["share_ge_05"] for r in g)), share_ge_05_highest=avg(max(r["share_ge_05"] for r in g)),
                         share_ge_10=avg([r["share_ge_10"] for r in g]), gmi_mean=avg([r["gmi_mean"] for r in g]), check2_failed_in=sum(not r["check2"] for r in g))
    real = {r["group"]: r for r in load("results", "rerun.json")["check5"] if r["grouping"] == "HbA1c group"}
    srt = {}
    for name in SORTED:
        g = [r for k, n, _, r in got if n == name]
        q = {}
        for k in GROUPS:
            v = [r["by_hba1c_group"][k]["mean"] for r in g if r["by_hba1c_group"][k]["n"]]
            q[k] = dict(mean=avg(v), middle_95_of_draws=[round(float(x), 2) for x in np.percentile(v, [2.5, 97.5])], people_mean=avg([r["by_hba1c_group"][k]["n"] for r in g]),
                        real=real[k]["bias"], real_95ci=[real[k]["bias_lo"], real[k]["bias_hi"]], inside_the_real_interval=bool(real[k]["bias_lo"] <= np.mean(v) <= real[k]["bias_hi"]))
        srt[name] = dict(changed=SORTED[name], draws=len(g), difference_mean=avg([r["difference"]["mean"] for r in g]), by_hba1c_group=q, check2_failed_in=sum(not r["check2"] for r in g))
    cells = [x for k, *_, r in got if k == "groups" for x in r]
    grp = [dict(people_in_the_group=s, others=OTHERS, true_difference=w, draws=100, called={t: sum(x == (s, w, t) for x in cells) for t in ("consistent", "gap stated", "insufficient evidence")}) for s in SIZES for w in AWAY]
    by = {(n, s): r for _, n, s, r in got}
    move = [abs(by["sensor reads 10 mg/dL low", s]["gmi_mean"] - by["baseline", s]["gmi_mean"] + 10 * cgm.GMI_B) for s in range(1, 21)]
    z, slope = out["baseline"], load("results", "rerun.json")["by_mean_glucose"]["slope_per_mg_dl"]
    must = {"10 mg/dL low: the average GMI moves by 0.239 points, within 0.01, in every draw": bool(max(move) < 0.01),
            "nothing changed: the average difference is within 0.05 of 0": bool(abs(z["difference_mean"]) < 0.05), "nothing changed: the interval excludes 0 in at most 3 of 20 draws": z["draws_interval_excludes_0"] <= 3,
            "entry and unit errors: check 2 fails in every draw": all(out[k]["check2_failed_in"] == 20 for k in ("entry errors", "unit errors")),
            "every other scenario: check 2 passes in every draw": all(o["check2_failed_in"] == 0 for k, o in {**out, **srt}.items() if k not in ("entry errors", "unit errors")),
            "no difference between groups: called a gap in at most 5 of 100 draws at every size": all(r["called"]["gap stated"] <= 5 for r in grp if r["true_difference"] == 0)}
    inside = all(v["inside_the_real_interval"] for v in srt["GMI too high by the same amount for everyone"]["by_hba1c_group"].values())
    flat = slope["lo"] <= 0 <= slope["hi"]
    return dict(label="projected (synthetic people); not evidence", people=SIZE[A], scenarios=out, sorted_by_hba1c=srt, groups=grp, must_hold=must,
                worse_for_normal_glucose=dict(question="Is the formula worse for people with normal glucose? (complete_module_protocol.md, section 5)", sorting_alone_falls_inside_all_three_real_intervals=inside,
                                              real_slope_of_the_difference_on_glucose_holds_0=flat, sentence_withdrawn=bool(inside and flat)))


def main(argv):
    if argv[:1] == ["--measure"]:
        return dump(measure(argv[1], argv[2]), "inputs.json")
    I, src = load("inputs.json"), load("source_ir.json")
    if argv[:1] in (["--all"], ["--people"]):
        c, v = check3(), virtual_cohort(I, src)
        dump(c, "results", "check3.json")
        dump(v, "results", "virtual_cohort.json")
        print("check 3, real data:", c["counts"], "| SYNTHETIC people:", v["counts"])
        if argv[0] == "--people":
            return
        s = scenarios()
        dump(s, "results", "scenarios.json")
        for k, o in s["scenarios"].items():
            print(f"  {k}: difference {o['difference_mean']:+.3f}, 0.5 or more {o['share_ge_05']:.1f}% ({o['share_ge_05_lowest']:.0f}-{o['share_ge_05_highest']:.0f}), 1.0 or more {o['share_ge_10']:.1f}%, check 2 failed {o['check2_failed_in']}")
        for k, o in s["sorted_by_hba1c"].items():
            print(f"  {k}: {o['difference_mean']:+.2f};", "; ".join(f"{g} {q['mean']:+.2f} (real {q['real']:+.2f}, {q['real_95ci']}, inside {q['inside_the_real_interval']}, people {q['people_mean']})" for g, q in o["by_hba1c_group"].items()))
        for r in s["groups"]:
            print("  group", r["people_in_the_group"], "true difference", r["true_difference"], r["called"])
        print("must hold:", s["must_hold"])
        return print(s["worse_for_normal_glucose"])
    ch = {}
    for i, t in enumerate(argv):
        if t == "--set":
            k, v = argv[i + 1].split("=", 1)
            try:
                v = json.loads(v)
            except ValueError:
                pass
            ch[k] = v
    print(json.dumps(run_companion(**ch), indent=1, default=float))


if __name__ == "__main__":
    main(sys.argv[1:])
