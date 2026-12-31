"""Tests on SYNTHETIC people with planted levels (protocol.md, "Must hold"). Run: python -I resting_hr/test_module.py"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rhr  # noqa: E402


def make(days=8, night=52, day=60, noise=0, seed=0):
    """Awake 07:00 to 22:59: 40 minutes still, 20 moving. After moving, the rate falls 8, 5, 2, 1 and then stays."""
    rng = np.random.default_rng(seed)
    t = pd.date_range("2026-01-01 23:00", periods=days * 1440, freq="min")
    m = t.hour * 60 + t.minute
    asleep = np.asarray((m >= 1380) | (m < 390))
    moving = ~asleep & np.asarray(t.minute >= 40)
    act = np.where(moving, 35, 10)
    k = rhr.minutes_in_run(~moving)
    extra = np.where((k >= 0) & (k < 4) & ~asleep, np.array([8, 5, 2, 1, 0])[np.clip(k, 0, 4)], 0)
    hr = np.where(asleep, night, np.where(moving, 95, day + extra)).astype(float)
    if noise:
        hr = np.round(hr + rng.normal(0, noise, hr.size))
    return t, hr, act.astype(float)


def run(t, hr, act):
    d = rhr.prepare(t, hr, act, 15, 30)
    return d, rhr.daily(d), rhr.person(d)


ok = []
def check(name, cond):
    ok.append(bool(cond)); print("ok  " if cond else "FAIL", name)


t, hr, act = make()
d, x, p = run(t, hr, act)
check("1 the open rule finds the planted night and day levels", p["rhr"] == 52 and p["night"] == 52 and p["day"] == 60 and p["valid_dates"] == 8)
low = hr.copy(); k = d.still_min.to_numpy(); low[(k >= 0) & (k < 4)] = 40
check("2a minutes before the 4th still minute are never used", run(t, low, act)[2]["rhr"] == 52)
gap = hr.copy(); gap[600:603] = np.nan; dg = run(t, gap, act)[0]
check("2b no value from minutes without a heart rate; the count starts again after a gap",
      not dg.settled.iloc[600:607].any() and dg.settled.iloc[607] == dg.still.iloc[603:608].all())
check("3 removing the night gives the planted day level", p["rhr"] + p["night_off"] == 60)
off = hr.copy(); mm = d["mod"].to_numpy(); dt = d.date.to_numpy(); dates = np.unique(dt)
off[(dt == dates[2]) & ~d.night.to_numpy() & (mm >= 390 + 479)] = np.nan
off[(dt == dates[3]) & d.night.to_numpy() & ((mm >= 1380) | (mm >= 119))] = np.nan
y = run(t, off, act)[1]
check("4 a day under 8 worn hours and a night under 3 are dropped, the others kept",
      not y.valid_day.iloc[2] and y.valid_night.iloc[2] and not y.valid_night.iloc[3] and y.valid_day.iloc[3] and y.valid.sum() == 6)
check("  the fall from minute 3 to 4 is the planted 1", abs(p["fall_day"][3] / p["n_day"] - 1) < 1e-9)
tie = hr.copy(); check("  ties share the timing claim: 210 of 450 night minutes less 4", abs(x.early_share.iloc[1] - 210 / 446) < 0.02)
wide = rhr.prepare(t, hr, act, 15, 30)
check("  a time stamp that is missing counts as not worn", rhr.daily(rhr.prepare(np.delete(t, slice(2000, 2600)), np.delete(hr, slice(2000, 2600)), np.delete(act, slice(2000, 2600)), 15, 30)).worn_h.sum() == 8 * 24 - 10)

# 5: planted faults, on two noisy people
t, hr, act = make(noise=2, seed=1); base = run(t, hr, act)[2]
t2, hr2, act2 = make(night=66, day=72, noise=2, seed=2); base2 = run(t2, hr2, act2)[2]
diff = lambda q, r=base: abs(q["rhr"] - r["rhr"]) > 1 or abs(q["day_minus_night"] - r["day_minus_night"]) > 1 or q["valid_dates"] != r["valid_dates"] or abs(np.nan_to_num(q["early_share"]) - r["early_share"]) > .1
check("5a time shifted 12 hours changes the result", diff(run(t + pd.Timedelta(hours=12), hr, act)[2]))
check("5b activity ten times too high changes the result", diff(run(t, hr, act * 10)[2]))
try: c = diff(run(t, hr * 2, act)[2])
except ValueError: c = True
check("5c heart rate doubled changes the result or is stopped", c)
h = hr.copy(); h[: len(h) // 2] = np.nan
check("5d half the days lost shows in the number of valid days", run(t, h, act)[2]["valid_dates"] < base["valid_dates"])
check("5e two people's files exchanged changes each person's result", diff(base2))
try: run(t.append(t[:100]), np.append(hr, hr[:100]), np.append(act, act[:100])); c = False
except ValueError: c = True
check("5f repeated rows are stopped", c)
print(f"{sum(ok)} of {len(ok)} pass"); sys.exit(0 if all(ok) else 1)
