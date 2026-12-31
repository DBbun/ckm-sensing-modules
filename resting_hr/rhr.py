"""Resting heart rate from minute-level smartwatch data, by an open rule (Speed et al., 2023, PMID 37115739).

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6).
The rules are in protocol.md, written before this code. Times are local clock times, one row a minute.
"""
import numpy as np
import pandas as pd

SETTLE = 4                  # still, worn minutes in a row that must come before a minute counts
NIGHT = (23 * 60, 6 * 60 + 30)   # 23:00 to 06:29
MIN_DAY_H, MIN_NIGHT_H, LONG_WEAR_H = 8, 3, 20
HR_RANGE = (30, 220)


def prepare(time, hr, activity, still_below, active_from):
    """One person, one row a minute. activity: METs x 10 or intensity level. Missing minutes are added as not worn."""
    t = pd.to_datetime(pd.Series(np.asarray(time))).dt.floor("min")
    if t.duplicated().any():
        raise ValueError(f"{int(t.duplicated().sum())} repeated minutes")
    d = pd.DataFrame({"hr": np.asarray(hr, float), "act": np.asarray(activity, float)}, index=pd.DatetimeIndex(t)).sort_index()
    bad = d.hr.notna() & ~d.hr.between(*HR_RANGE)
    if bad.any():
        raise ValueError(f"{int(bad.sum())} heart rates outside {HR_RANGE}")
    d = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="min"))
    d["worn"] = d.hr.notna()
    d["still"] = d.act < still_below
    d["active"] = d.act >= active_from
    run = (d.worn & d.still).to_numpy()
    d["still_min"] = minutes_in_run(run)        # 0 for the first still minute; -1 when not still or not worn
    d["settled"] = d.still_min >= SETTLE
    m = (d.index.hour * 60 + d.index.minute).to_numpy()
    d["mod"] = m
    d["night"] = (m >= NIGHT[0]) | (m < NIGHT[1])
    d["date"] = (d.index + pd.Timedelta(hours=1)).normalize()     # 23:00 opens the next date
    return d


def minutes_in_run(run):
    i = np.arange(run.size)
    last_break = np.maximum.accumulate(np.where(~run, i, -1))
    return np.where(run, i - last_break - 1, -1)


def daily(d):
    """One row a date: worn hours, validity, and the resting heart rate by each definition."""
    g = d.groupby("date")
    day, night, s = ~d.night, d.night, d.settled
    low = lambda mask: d.hr.where(mask).groupby(d.date).min()
    out = pd.DataFrame({
        "minutes": g.size(),
        "worn_h": g.worn.sum() / 60,
        "day_h": (d.worn & day).groupby(d.date).sum() / 60,
        "night_h": (d.worn & night).groupby(d.date).sum() / 60,
        "active_min": (d.active & d.worn & day).groupby(d.date).sum(),
        "day_low": low(s & day), "night_low": low(s & night),
        "day_low_any": low(d.worn & day),
        "early_mean": d.hr.where(s & (d["mod"] >= 180) & (d["mod"] < 420)).groupby(d.date).mean(),
        "median_24h": d.hr.where(s).groupby(d.date).median(),
        "day_mean": d.hr.where(s & day).groupby(d.date).mean()})
    out["full_date"] = out.minutes == 1440
    out["valid_day"] = (out.day_h >= MIN_DAY_H) & out.day_low.notna()
    out["valid_night"] = (out.night_h >= MIN_NIGHT_H) & out.night_low.notna()
    out["valid"] = out.valid_day & out.valid_night
    out["rhr"] = out[["day_low", "night_low"]].min(axis=1).where(out.valid)
    # share of the minutes with the day's lowest settled value that fall from 03:00 to 06:59
    r = out.rhr.reindex(d.date).to_numpy()
    at = d.settled.to_numpy() & (d.hr.to_numpy() == r)
    early = at & (d["mod"].to_numpy() >= 180) & (d["mod"].to_numpy() < 420)
    k = pd.DataFrame({"a": at, "e": early, "date": d.date.to_numpy()}).groupby("date").sum()
    out["early_share"] = (k.e / k.a.where(k.a > 0)).where(out.valid & (out.worn_h >= LONG_WEAR_H))
    return out


def settling(d, night, length=20):
    """Mean fall in heart rate from each still minute to the next, in still, worn stretches of 20 minutes or more.
    Returns sums and counts so that people can be resampled. Index 3 is the fall from minute 3 to minute 4."""
    s = d.still_min.to_numpy()
    start = np.flatnonzero(s == 0)
    keep = start[(start + length <= s.size)]
    keep = keep[s[keep + length - 1] == length - 1]
    keep = keep[d.night.to_numpy()[keep] == night]
    if keep.size == 0:
        return np.zeros(7), 0
    h = d.hr.to_numpy()[keep[:, None] + np.arange(8)]
    return (h[:, :7] - h[:, 1:]).sum(axis=0), int(keep.size)


def person(d):
    """The averages of one person that the claims use."""
    x = daily(d)
    v = x[x.valid]
    p = dict(valid_dates=int(x.valid.sum()), dates=int(x.full_date.sum()),
             day=x.day_low[x.valid_day].mean(), night=x.night_low[x.valid_night].mean(),
             day_minus_night=(v.day_low - v.night_low).mean(), rhr=v.rhr.mean(),
             still_rule=(x.day_low - x.day_low_any)[x.valid_day].mean(),
             early_share=x.early_share.mean(), active=x.active_min[x.valid_day].mean(),
             sd=v.rhr.std(ddof=1) if len(v) >= 4 else np.nan)
    week = v.rhr.iloc[:7]
    p["week_range"] = week.max() - week.min() if len(week) >= 4 else np.nan
    for k in ("early_mean", "median_24h", "day_low", "day_mean"):
        p["f_" + k] = (v[k] - v.rhr).mean()
    p["night_off"] = p["f_day_low"]             # with the night removed the open rule can only use the day
    f = x[x.full_date]
    p["drop20"] = 100 * (f.worn_h < LONG_WEAR_H).mean() if len(f) else np.nan
    p["drop_speed"] = 100 * (~f.valid).mean() if len(f) else np.nan
    p["few_days"] = 100.0 * (x.valid.sum() < 4)
    p["fall_day"], p["n_day"] = settling(d, False)
    p["fall_night"], p["n_night"] = settling(d, True)
    return p
