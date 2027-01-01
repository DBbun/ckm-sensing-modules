"""Module 8 as an executable companion: synthetic people with a cuff at home and a daytime monitor, and scenarios.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md, written before this code. Everything made here is SYNTHETIC: it shows that the code does
what the paper describes and how the measure could fail. It is never evidence about real people.

  cohort    1,279 synthetic people like the paper's -> synthetic/SYNTHETIC_people.csv
  score     the module's own functions on their readings; values built from and held out -> results/virtual_cohort.json
  scenarios changed assumptions -> results/scenarios.json

From other code:   import companion; companion.run_companion(days=3)
Command line:      python -I home_cuff/companion.py --set days=3 --set cuff_shift=-5
Make everything:   python -I home_cuff/companion.py --all
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "open_cuffs")]
import home_cuff         # noqa: E402
import open_cuffs as oc  # noqa: E402
import run               # noqa: E402

SITES, load, dump = run.SITES, run.load, run.dump
DAYS = {s: np.array(run.NEW[s]["days"], float) for s in SITES}                  # people who measured on 3, 4, 5, 6, 7 days (paper, Table 1)
SHIFT = {s: -oc.PAPER[s]["bias"][0] for s in SITES}                             # home minus monitor, systolic (paper)
REGULAR_CUFF = {"regular": 0.0, "large": 4.8, "extra-large": 19.5}              # Ishigami et al., 2023 (PMID 37548984): error of a regular cuff, systolic
US_CUFFS = {"regular": 0.263, "large": 0.538, "extra-large": 0.199}             # module 7 (bp_cuff/inputs.json, NHANES 2017-2018): women and men averaged
SPREAD = 12.42                                                                  # standard deviation of the real systolic differences (../open_cuffs/results/home.json)
DEFAULTS = dict(seed=1, size=1, days=None, first_day_only=False, keep_first_day=False, first_day_higher=0.0, cuff_shift=0.0, one_cuff_for_all=False, no_rest=0.0, high_readings_lost=0.0, typing_errors=0.0)
SCENARIOS = {                                                                   # seeds 1-20
    "baseline": {},
    "three days": dict(days=3),
    "one day, the first": dict(first_day_only=True, first_day_higher=5.0),
    "the first day is kept": dict(keep_first_day=True, first_day_higher=5.0),
    "cuff reads 5 low": dict(cuff_shift=-5.0),
    "one regular cuff, US arm sizes": dict(one_cuff_for_all=True),
    "no rest in half the people": dict(no_rest=0.5),
    "only the nicer readings": dict(high_readings_lost=0.25),
    "typing errors": dict(typing_errors=0.001),
}
NO_REST = 5.0
SIZES, AWAY, DRAWS = (50, 200, 500, 1000), (0.0, 2.0, 4.0), 200
WORKERS = min(6, max(1, (os.cpu_count() or 2) // 3))
BANDS = (("under 120", 0, 120), ("120-129", 120, 130), ("130-134", 130, 135), ("135-139", 135, 140), ("140-149", 140, 150), ("150 or more", 150, 999))


# ------------------------------------------------------------------ the people
def assumptions(changes):
    bad = set(changes) - set(DEFAULTS)
    if bad:
        raise ValueError(f"unknown assumption: {sorted(bad)}; known: {sorted(DEFAULTS)}")
    a = {**DEFAULTS, **changes}
    if a["days"] is not None and a["days"] not in range(3, 15):
        raise ValueError("days must be from 3 to 14")
    for k in ("no_rest", "high_readings_lost", "typing_errors"):
        if not 0 <= a[k] <= 0.5:
            raise ValueError(f"{k} must be from 0 to 0.5")
    return a


def people(I, a):
    """One row a person: country, sex, days, the level the home readings move around, and the monitor's daytime average."""
    out = []
    for j, s in enumerate(SITES):
        p, n, rng = oc.PAPER[s], oc.PAPER[s]["n"] * a["size"], np.random.default_rng([a["seed"], j])
        days = rng.choice(np.arange(3, 8), n, p=DAYS[s] / DAYS[s].sum())
        used = np.mean(1 / (2.0 * (days - 1)))                                  # part of the spread of home averages that comes from single sessions
        b = I["between_sessions"]
        mean = np.array([p["ms"][0] + SHIFT[s], p["hd"][0], p["ms"][0], p["md"][0]], float)
        sd = np.array([p["hs"][1], p["hd"][1], p["ms"][1], p["md"][1]], float)
        level = np.sqrt(sd ** 2 - np.array([b["sd_systolic"] ** 2 * used, b["sd_diastolic"] ** 2 * used, 0, 0]))
        C = np.array(I["correlations"][s]) * np.outer(sd, sd)                   # mm Hg; the correlations were measured on averages, so the covariances stay
        C[0, 1] -= b["correlation"] * b["sd_systolic"] * b["sd_diastolic"] * used
        C[1, 0] = C[0, 1]
        np.fill_diagonal(C, level ** 2)
        R = C / np.outer(level, level)
        z = rng.multivariate_normal(np.zeros(4), R, n, check_valid="raise")
        g = lambda k: np.exp(np.log(mean[k]) - np.log1p((level[k] / mean[k]) ** 2) / 2 + np.sqrt(np.log1p((level[k] / mean[k]) ** 2)) * z[:, k])      # noqa: E731
        out.append(pd.DataFrame(dict(country=s, female=rng.random(n) < 1 - p["male"] / p["n"], days=days, level_s=g(0), level_d=mean[1] + level[1] * z[:, 1], ms=np.round(g(2)), md=np.round(mean[3] + level[3] * z[:, 3]))))
    P = pd.concat(out, ignore_index=True)
    P.insert(0, "id", np.arange(9_000_001, 9_000_001 + len(P)))
    P["ms"] = np.maximum(P["ms"], P["md"] + 1)
    return P


def readings(I, P, a):
    """Two sessions a day, each the device's own average, as the changed cuff or the changed habit recorded them."""
    rng, new = np.random.default_rng([a["seed"], 10]), np.random.default_rng([a["seed"], 20])       # draws of a changed assumption do not move the others
    b = I["between_sessions"]
    most = 14
    n = len(P)
    e = rng.multivariate_normal([0, 0], [[1, b["correlation"]], [b["correlation"], 1]], (n, most, 2))
    day = np.arange(1, most + 1)
    half = np.array([b["morning_minus_evening"][s] for s in P["country"]]) / 2                      # morning above, evening below the person's level
    S, D = (lv.to_numpy()[:, None, None] + half[:, [k]][:, :, None] * np.array([1, -1]) + sd * e[..., k] for k, (lv, sd) in enumerate(((P["level_s"], b["sd_systolic"]), (P["level_d"], b["sd_diastolic"]))))
    more = a["cuff_shift"] + a["first_day_higher"] * (day == 1)[None, :, None] + (NO_REST * (new.random(n) < a["no_rest"])[:, None, None] if a["no_rest"] else 0)
    S, D = S + more, D + more
    if a["one_cuff_for_all"]:
        S = S + new.choice(list(REGULAR_CUFF.values()), n, p=list(US_CUFFS.values()))[:, None, None]
    days = np.full(n, a["days"]) if a["days"] else np.ones(n, int) if a["first_day_only"] else P["days"].to_numpy()
    S, D = np.round(S), np.round(D)
    S = np.clip(S, np.maximum(D + 5, home_cuff.SYSTOLIC[0]), home_cuff.SYSTOLIC[1])          # a cuff shows nothing outside its range (corrected after the first run, protocol section 9)
    have = np.broadcast_to(day[None, :, None] <= days[:, None, None], S.shape).copy()
    if a["high_readings_lost"]:
        q = np.where(have, S, -np.inf).reshape(n, -1)
        rank = np.argsort(np.argsort(-q, axis=1, kind="stable"), axis=1)
        have &= ~(rank < np.round(a["high_readings_lost"] * have.reshape(n, -1).sum(1))[:, None]).reshape(have.shape)
    i, t, k = np.nonzero(have)
    r = pd.DataFrame(dict(person=P["id"].to_numpy()[i], day=t + 1, session=np.array(["morning", "evening"])[k], systolic=S[have], diastolic=D[have]))
    if a["typing_errors"]:
        w = new.choice(len(r), max(1, round(a["typing_errors"] * len(r))), replace=False)
        r.loc[w, "systolic"] *= 10
    return r


def recorded(I, a):
    """The module's own averages of the synthetic readings, beside the monitor: one row a valid person, in the layout the real analysis uses."""
    P = people(I, a)
    r = readings(I, P, a)
    first = a["keep_first_day"] or a["first_day_only"]
    h = home_cuff.home_average(r, leave_out_first_day=not first, min_days=1 if a["first_day_only"] else home_cuff.MIN_DAYS)
    t = P.merge(h.rename(columns=dict(person="id", days="days_measured", systolic="hs", diastolic="hd")), on="id")
    t = t[t["valid"]].reset_index(drop=True)
    t["site"] = t["country"]
    ok = bool(not h["impossible"].any() and home_cuff.possible(t["hs"], t["hd"]).all() and home_cuff.possible(t["ms"], t["md"]).all() and (t["readings"] >= (2 if a["first_day_only"] else 6)).all() and t["id"].is_unique)
    return t, ok


def summary(t, ok):
    H, M, d = home_cuff.high(t["hs"], t["hd"]), home_cuff.high(t["ms"], t["md"]), t["hs"] - t["ms"]
    o = dict(people=len(t), check2=ok, found=100 * float(H[M].mean()), right_when_not_high=100 * float((~H[~M]).mean()), high_at_home=100 * float(H.mean()))
    for s in SITES:
        x = d[t["country"] == s]
        h = stats.t.ppf(.975, len(x) - 1) * x.std() / np.sqrt(len(x))
        o[s] = dict(difference=float(x.mean()), lo=float(x.mean() - h), hi=float(x.mean() + h))
    return o


def run_companion(**changes):
    """The module on synthetic people under changed assumptions. Every number returned is a projection, not evidence."""
    a = assumptions(changes)
    return dict(label="projected (synthetic people)", assumptions=a, **summary(*recorded(load("inputs.json"), a)))


# ------------------------------------------------------------------ level 1: how close are the synthetic people?
COLUMNS = ["synthetic", "id", "country", "sex", "days_measured", "readings_used", "home_systolic", "home_diastolic", "monitor_systolic", "monitor_diastolic", "high_at_home", "high_on_monitor", "message"]


def virtual_cohort(I):
    t, ok = recorded(I, assumptions({}))
    H, M = home_cuff.high(t["hs"], t["hd"]), home_cuff.high(t["ms"], t["md"])
    out = t.assign(synthetic=1, sex=np.where(t["female"], "woman", "man"), home_systolic=t["hs"].round(1), home_diastolic=t["hd"].round(1), monitor_systolic=t["ms"].astype(int), monitor_diastolic=t["md"].astype(int),
                   high_at_home=H.astype(int), high_on_monitor=M.astype(int), message=[home_cuff.message(s, d) is not None for s, d in zip(t["hs"], t["hd"])]).astype(dict(message=int))
    os.makedirs(os.path.join(HERE, "synthetic"), exist_ok=True)
    out[COLUMNS].to_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), index=False, lineterminator="\n")
    rows = []
    for s in SITES:
        p, x = oc.PAPER[s], t[t["country"] == s]
        add = lambda *a, **k: rows.append(run.row(*a, site=s, **k))                                 # noqa: E731
        for k, w in dict(hs="home systolic", ms="monitor systolic", hd="home diastolic", md="monitor diastolic").items():
            add(f"{w}, average", x[k].mean(), p[k][0], kind="built from")
            add(f"{w}, standard deviation", x[k].std(), p[k][1], kind="built from")
        d = x["ms"] - x["hs"]
        h = stats.t.ppf(.975, len(x) - 1) * d.std() / np.sqrt(len(x))
        add("monitor minus home, systolic, mm Hg", d.mean(), p["bias"][0], ci=(d.mean() - h, d.mean() + h), pci=p["bias"][1:], kind="built from")
        hh, mm = oc.high(x["hs"], x["hd"]), oc.high(x["ms"], x["md"])
        acc = run.accuracy(hh, mm)[0]
        for k, e in dict(high_home=oc.exact(int(hh.sum()), len(x)), high_mon=oc.exact(int(mm.sum()), len(x)), **{k: acc[k] for k in ("sens", "spec", "ppv", "npv")}).items():
            q = p[k] if k in acc else p[k][1:]
            add(run.WORDS[k], e[0], q[0], ci=e[1:], pci=q[1:], kind="held out, paper")
    S = run.saved_home()[0]
    m = oc.message(t, (135, 85))
    own = [(f"high on the monitor, home systolic {nm}, %", oc.share(M[(t["hs"] >= a) & (t["hs"] < b)]), S["bands"][nm]) for nm, a, b in BANDS]
    own += [("high on the monitor, just under 135/85, %", m["high_in_window"], S["message"]["135/85 both"]["high_in_window"]), ("high on the monitor, lower home readings, %", m["high_below"], S["message"]["135/85 both"]["high_below"]),
            ("found at 130/80, %", oc.share(oc.high(t["hs"], t["hd"], (130, 80))[oc.high(t["ms"], t["md"], (130, 80))]), S["message"]["130/80 both"]["found_without"])]
    for w, a, b in own:
        rows.append(run.row(w, a["est"][0], round(b["est"][0], 1), ci=a["est"][1:], pci=[round(q, 1) for q in b["est"][1:]], site="both", kind="held out, DBbun's analysis of the file"))
    return dict(label="projected (synthetic people); not evidence", people=len(t), seed=1, check2=ok, counts=run.count(rows), values=rows,
                caution="the 12 values held out from the paper follow from three independent counts in each country",
                inputs=dict(observed_in_the_paper=["people and share of women, by country", "average and spread of home and daytime pressure", "average systolic difference", "days measured"],
                            observed_in_the_open_file_by_DBbun=[f"correlations of the four averages, by country ({', '.join(f'{oc.PAPER[s]['n']}' for s in SITES)} people)", f"spread between sessions, at most ({I['between_sessions']['people']} people)", "morning minus evening, average"],
                            assumed=["systolic pressure is normal on a logarithmic scale, diastolic on a plain one", "the spread between sessions is at its upper limit, the same for everybody, unrelated from one session to the next", "two sessions a day, none missed", "women and men do not differ",
                                     "first-day readings 5 mm Hg higher, where a scenario says so", "no rest adds 5 mm Hg, where a scenario says so"]))


# ------------------------------------------------------------------ section 5: what the correlation of difference and mean shows
def own_noise(s):
    """The chance error of each method, if both are right on average at every level and the three printed spreads hold."""
    p = oc.PAPER[s]
    sd = (p["bias"][2] - p["bias"][1]) / 2 / stats.t.ppf(.975, p["n"] - 1) * np.sqrt(p["n"])
    h, m = p["hs"][1], p["ms"][1]
    return dict(home=float(np.sqrt((sd ** 2 + h ** 2 - m ** 2) / 2)), monitor=float(np.sqrt((sd ** 2 - h ** 2 + m ** 2) / 2)), difference=float(sd))


def equal_methods():
    S, out = run.saved_home()[0], {}
    for j, s in enumerate(SITES):
        p, e, r = oc.PAPER[s], own_noise(s), []
        for seed in range(1, 101):
            rng = np.random.default_rng([seed, 30 + j])
            n = p["n"]
            level = rng.normal(p["ms"][0], np.sqrt(p["ms"][1] ** 2 - e["monitor"] ** 2), n)
            h, m = level + SHIFT[s] + rng.normal(0, e["home"], n), level + rng.normal(0, e["monitor"], n)
            r.append(np.corrcoef(h - m, h + m)[0, 1])
        real = S["claims"][f"c {s}"]["value"]
        out[s] = dict(chance_error_mm_hg=e, draws=100, correlation=float(np.mean(r)), middle_95_of_draws=[float(v) for v in np.percentile(r, [2.5, 97.5])], real=real, inside_the_real_interval=bool(real[1] <= np.mean(r) <= real[2]))
    return dict(question="Does the correlation of difference and mean show a cuff that reads high pressures too high? (complete_module_protocol.md, section 5)", countries=out, does_not_show_it=all(v["inside_the_real_interval"] for v in out.values()))


# ------------------------------------------------------------------ scenarios
def one(job):
    kind, name, seed = job
    if kind == "groups":
        rng, o = np.random.default_rng([seed, 40]), []
        g, r = rng.normal(0, SPREAD, max(SIZES)), rng.normal(0, SPREAD, max(SIZES))
        for n in SIZES:
            for w in AWAY:
                o.append((n, w, oc.diff(np.r_[g[:n] + w, r[:n]], np.r_[np.ones(n, bool), np.zeros(n, bool)], oc.MM)["label"]))
        return kind, name, seed, o
    return kind, name, seed, summary(*recorded(load("inputs.json"), assumptions({**SCENARIOS[name], "seed": seed})))


def scenarios():
    jobs = [("one thing changed", k, s) for k in SCENARIOS for s in range(1, 21)] + [("groups", "", s) for s in range(1, DRAWS + 1)]
    with ProcessPoolExecutor(WORKERS) as ex:
        got = list(ex.map(one, jobs, chunksize=4))
    by = {(n, s): r for k, n, s, r in got if k != "groups"}
    avg = lambda v: round(float(np.mean(v)), 2)                                                     # noqa: E731
    out = {}
    for name in SCENARIOS:
        g = [by[name, s] for s in range(1, 21)]
        out[name] = dict(changed=SCENARIOS[name], seeds=20, people=avg([r["people"] for r in g]), difference={s: avg([r[s]["difference"] for r in g]) for s in SITES}, found=avg([r["found"] for r in g]), found_lowest=avg(min(r["found"] for r in g)),
                         found_highest=avg(max(r["found"] for r in g)), right_when_not_high=avg([r["right_when_not_high"] for r in g]), high_at_home=avg([r["high_at_home"] for r in g]), check2_failed_in=sum(not r["check2"] for r in g))
    cells = [x for k, *_, r in got if k == "groups" for x in r]
    grp = [dict(people_in_each=n, true_difference=w, draws=DRAWS, called={t: sum(x == (n, w, t) for x in cells) for t in ("consistent", "gap", "unclear")}) for n in SIZES for w in AWAY]
    base = [by["baseline", s] for s in range(1, 21)]
    move = [abs(by["cuff reads 5 low", s][c]["difference"] - by["baseline", s][c]["difference"] + 5) for s in range(1, 21) for c in SITES]
    G = {(r["people_in_each"], r["true_difference"]): r["called"] for r in grp}
    must = {"nothing changed: the average difference is within 0.3 of what was built in, in each country": all(abs(out["baseline"]["difference"][c] - SHIFT[c]) < 0.3 for c in SITES),
            "nothing changed: the interval holds it in at least 16 of 20 draws": all(sum(r[c]["lo"] <= SHIFT[c] <= r[c]["hi"] for r in base) >= 16 for c in SITES),
            "cuff 5 low: the average difference moves by 5.0, within 0.1, in every draw": bool(max(move) < 0.1),
            "typing errors: check 2 fails in every draw": out["typing errors"]["check2_failed_in"] == 20,
            "every other scenario: check 2 passes in every draw": all(o["check2_failed_in"] == 0 for k, o in out.items() if k != "typing errors"),
            "no true difference: called a gap in at most 5% of draws at every size": all(G[n, 0.0]["gap"] <= 0.05 * DRAWS for n in SIZES),
            "a true difference of 2: called consistent, or a gap, each in at most 5%": all(max(G[n, 2.0]["gap"], G[n, 2.0]["consistent"]) <= 0.05 * DRAWS for n in SIZES)}
    return dict(label="projected (synthetic people); not evidence", people=sum(oc.PAPER[s]["n"] for s in SITES), scenarios=out, groups=grp, must_hold=must, overestimates_high=equal_methods())


def main(argv):
    if argv[:1] in (["--all"], ["--people"]):
        v = virtual_cohort(load("inputs.json"))
        dump(v, "results", "virtual_cohort.json")
        print("SYNTHETIC people:", v["counts"], "check 2", v["check2"])
        for r in v["values"]:
            if not r["matched"]:
                print("  missed:", r)
        if argv[0] == "--people":
            return
        s = scenarios()
        dump(s, "results", "scenarios.json")
        for k, o in s["scenarios"].items():
            print(f"  {k}: people {o['people']:.0f}, difference {o['difference']}, found {o['found']:.1f} ({o['found_lowest']:.0f}-{o['found_highest']:.0f}), right when not high {o['right_when_not_high']:.1f}, high at home {o['high_at_home']:.1f}, check 2 failed {o['check2_failed_in']}")
        for r in s["groups"]:
            print("  groups of", r["people_in_each"], "true difference", r["true_difference"], r["called"])
        print("must hold:", s["must_hold"])
        return print(json.dumps(s["overestimates_high"], indent=1))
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
