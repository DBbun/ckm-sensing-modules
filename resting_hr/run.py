"""Module 4: resting heart rate from a consumer smartwatch, rerun on open data (rules: protocol.md).

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6).
Data: CGMacros v1.0.0 (PhysioNet, open access). Aggregates only leave this script; groups under 11 people are suppressed.

Run:  python -I resting_hr/run.py <cgmacros_dir>
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rhr  # noqa: E402

B, SEED, SUPPRESS, MIN_N = 4000, 20261229, 11, 30
MARGIN_BPM, MARGIN_PTS = 2.0, 5.0


def load(folder):
    bio = pd.read_csv(os.path.join(folder, "bio.csv")); bio.columns = [c.strip() for c in bio.columns]
    bio = bio.set_index("subject"); rows = []
    for f in sorted(glob.glob(os.path.join(folder, "CGMacros-0*.csv"))):
        i = int(os.path.basename(f)[9:12]); x = pd.read_csv(f, low_memory=False, encoding="utf-8-sig")
        mets = "METs" in x
        d = rhr.prepare(x["Timestamp"], pd.to_numeric(x["HR"], errors="coerce"),
                        pd.to_numeric(x["METs" if mets else "Intensity"], errors="coerce"), *((15, 30) if mets else (1, 2)))
        b = bio.loc[i]; a1c, age = float(b["A1c PDL (Lab)"]), float(b["Age"])
        rows.append(dict(sex="Women" if str(b["Gender"]).strip().upper().startswith("F") else "Men",
                         origin="Hispanic or Latino" if "Hispanic" in str(b["Self-identify"]) else "All others",
                         age="Under 45" if age < 45 else ("45-59" if age < 60 else "60 and over"),
                         a1c="Under 5.7%" if a1c < 5.7 else ("5.7-6.4%" if a1c < 6.5 else "6.5% and over"),
                         bmi="Under 30" if float(b["BMI"]) < 30 else "30 and over",
                         coding="METs" if mets else "Intensity levels", worn=100 * d.worn.mean(), **rhr.person(d)))
    p = pd.DataFrame(rows)
    for w in ("day", "night"):
        s = np.array([v[3] for v in p["fall_" + w]]); n = p["n_" + w].to_numpy(float)
        p["fall34_" + w] = np.where(n > 0, s / np.where(n > 0, n, 1), np.nan)
    return p


def boot(p, stat):
    """Point estimate and percentile 95% CI over resampled people. stat takes a table of resampled column values."""
    rng = np.random.default_rng(SEED); n = len(p)
    est = stat(p); s = [stat(p.iloc[rng.integers(0, n, n)]) for _ in range(B)]
    lo, hi = np.nanpercentile(s, [2.5, 97.5])
    return dict(value=float(est), lo=float(lo), hi=float(hi))


def boot_mean(p, col, how=np.nanmean):
    x = p[col].to_numpy(float); x = x[~np.isnan(x)]
    rng = np.random.default_rng(SEED); s = how(x[rng.integers(0, x.size, (B, x.size))], axis=1)
    lo, hi = np.percentile(s, [2.5, 97.5])
    return dict(value=float(how(x)), lo=float(lo), hi=float(hi), n=int(x.size))


def verdict(r, limit, side):
    if side == "above":
        return "holds" if r["lo"] > limit else ("does not hold" if r["hi"] < limit else "not certain")
    return "holds" if r["hi"] < limit else ("does not hold" if r["lo"] > limit else "not certain")


def quarter_gap(q):
    q = q.dropna(subset=["rhr", "active"]).sort_values("active"); k = len(q) // 4
    return q.rhr.iloc[:k].mean() - q.rhr.iloc[-k:].mean()


def sd_ratio(q):
    return np.sqrt((q.sd ** 2).mean()) / q.rhr[q.sd.notna()].std(ddof=1)


def label(n, r, ref, margin):
    if n < MIN_N:
        return "insufficient evidence"
    if ref - margin <= r["lo"] and r["hi"] <= ref + margin:
        return "consistent"
    return "gap stated" if r["hi"] < ref - margin or r["lo"] > ref + margin else "insufficient evidence"


def boot_difference(p, others, col):
    """Mean of a group minus that of everybody else, each set of people drawn again on its own."""
    rng = np.random.default_rng(SEED); m = []
    x, y = (t[col].dropna().to_numpy(float) for t in (p, others))
    for z in (x, y):
        m.append(z[rng.integers(0, z.size, (B, z.size))].mean(axis=1))
    lo, hi = np.percentile(m[0] - m[1], [2.5, 97.5])
    return dict(value=float(x.mean() - y.mean()), lo=float(lo), hi=float(hi))


def claims(p, V):
    C = [("S1", "Settled after 4 still minutes, by day (fall from minute 3 to 4)", V["fall_3_to_4_day"], boot_mean(p, "fall34_day"), .5, "below"),
         ("S2", "Settled after 4 still minutes, at night", V["fall_3_to_4_night"], boot_mean(p, "fall34_night"), .5, "below"),
         ("S3", "Lowest rate: day minus night", V["day_minus_night"], boot_mean(p, "day_minus_night"), 0, "above"),
         ("S4", "Lowest value between 03:00 and 06:59, %", V["lowest_0300_0700_pct"], boot_mean(p.assign(e=100 * p.early_share), "e"), 50, "above"),
         ("S5", "Least minus most active quarter", V["least_minus_most_active"], boot(p, quarter_gap), 0, "above"),
         ("S6", "Daytime lowest: still minus any minute", V["any_movement_lower_by_day"], boot_mean(p, "still_rule"), 1, "below"),
         ("Q1", "Women minus men", None, boot(p, lambda q: q.rhr[q.sex == "Women"].mean() - q.rhr[q.sex == "Men"].mean()), 0, "above"),
         ("Q2", "Day-to-day SD over SD between people", V["sd_within"] / V["rhr_sd_between"], boot(p, sd_ratio), 1, "below")]
    return [dict(id=i, claim=c, source=s, **{k: round(v, 3) for k, v in r.items()}, verdict=verdict(r, lim, side)) for i, c, s, r, lim, side in C]


def groups(p):
    out = []
    for col, ref_n, margin, what in (("night_off", None, MARGIN_BPM, "change when the night is missing, beats/min"),
                                     ("drop20", None, MARGIN_PTS, "days dropped by the 20-hour rule, %")):
        ref = p[col].mean()
        for g in ("sex", "origin", "age", "a1c", "bmi", "coding"):
            for lev, q in p.groupby(g):
                rest = p[p[g].notna() & (p[g] != lev)]; o = int(rest[col].notna().sum())      # corrected 2026-12-29: against everybody else
                x = q[col].dropna(); n = len(x); row = dict(measure=what, grouping=g, group=lev, n=n if n >= SUPPRESS else "<11")
                if n < SUPPRESS:
                    row.update(label="insufficient evidence", note="suppressed")
                else:
                    r = boot_mean(q, col); need = int(np.ceil((1.96 * x.std(ddof=1) / margin) ** 2))
                    row.update(value=round(r["value"], 1), lo=round(r["lo"], 1), hi=round(r["hi"], 1), label="insufficient evidence", label_before_correction=label(n, r, ref, margin), people_needed=max(need, MIN_N))
                    if min(n, o) >= MIN_N:
                        d = boot_difference(q, rest, col)
                        row.update(difference_from_others=round(d["value"], 1), difference_lo=round(d["lo"], 1), difference_hi=round(d["hi"], 1), label=label(n, d, 0.0, margin))
                out.append(row)
    return out


def analyze(p, V):
    q = p[p.sd.notna()]; vw = float((q.sd ** 2).mean()); vb = float(q.rhr.var(ddof=1) - (q.sd ** 2 / q.valid_dates).mean())
    r = lambda d: {k: (round(v, 2) if isinstance(v, float) else v) for k, v in d.items()}
    vals = [("Daytime lowest", V["day_low_mean"], boot_mean(p, "day")), ("Night lowest", V["night_low_mean"], boot_mean(p, "night")),
            ("Daily resting rate against the maker's formula", V["rhr_mean"], boot_mean(p, "rhr")),
            ("Day-to-day SD", V["sd_within"], boot_mean(p, "sd")),
            ("Range within a week, median", V["week_range_median"], boot_mean(p, "week_range", np.median))]
    named = {"f_early_mean": "average settled, 03:00-06:59", "f_median_24h": "median settled, 24 hours", "f_day_low": "lowest settled, day only", "f_day_mean": "average settled, day"}
    return dict(people=len(p), people_with_a_value=int(p.rhr.notna().sum()), people_with_4_values=int(p.sd.notna().sum()), valid_dates=int(p.valid_dates.sum()), full_dates=int(p.dates.sum()),
                claims=claims(p, V),
                values=[dict(name=n, source=s, **r(b), matched=bool(b["lo"] <= s <= b["hi"])) for n, s, b in vals],
                formulas=[dict(formula=n, against_open_rule=r(boot_mean(p, k))) for k, n in named.items()],
                night_missing=dict(change=r(boot_mean(p, "night_off")), people_moved_3_or_more_pct=r(boot_mean(p[p.night_off.notna()].assign(m=lambda z: 100.0 * (z.night_off >= 3)), "m"))),
                days_needed=dict(within_sd=round(vw ** .5, 2), between_sd=round(max(vb, 0) ** .5, 2), one_day_reliability=round(vb / (vb + vw), 3), days_for_0_9=int(np.ceil(9 * vw / vb))),
                left_out=dict(days_dropped_20h_pct=r(boot_mean(p, "drop20")), days_dropped_speed_pct=r(boot_mean(p, "drop_speed")), people_under_4_days_pct=r(boot_mean(p, "few_days"))),
                groups=groups(p))


if __name__ == "__main__":
    src = json.load(open(os.path.join(HERE, "source_ir.json"), encoding="utf-8"))
    V = {**src["sources"]["speed_2023"]["values"], **src["sources"]["quer_2020"]["values"]}
    p = load(sys.argv[1]); pub = src["data"]["cgmacros"]["published_groups"]
    c2 = dict(people_45=len(p) == 45, groups_as_published=[int((p.a1c == k).sum()) for k in ("Under 5.7%", "5.7-6.4%", "6.5% and over")] == list(pub.values()),
              one_row_a_minute=True, heart_rate_30_to_220=True)      # the last two: rhr.prepare stops otherwise
    out = dict(module=src["module"], label="real people, open data; aggregates only", check2=c2, main=analyze(p, V))
    alone = analyze(p[p.coding == "METs"], V)
    out["without_the_intensity_files"] = {k: alone[k] for k in ("people", "claims", "values", "night_missing")}
    json.dump(out, open(os.path.join(HERE, "results", "rerun.json"), "w", encoding="utf-8", newline="\n"), indent=1)
    print(json.dumps(out, indent=None)[:200]); print("saved results/rerun.json")
