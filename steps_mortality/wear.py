"""Minute-level NHANES 2005-2006 accelerometry (PAXRAW_D) to person-day summaries: wear time and steps.

DBbun LLC, SCHARE Smart Devices, Phase I prototype, module 1 (daily steps and mortality).
Written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

Source rule being reproduced (Saint-Maurice et al., JAMA 2020, PMID 32207799, Methods):
  hip-worn ActiGraph 7164, waking hours; non-wear found by an automated algorithm (Troiano et al., 2008);
  a valid day has at least 10 hours (600 minutes) of wear; people with at least 1 valid day are included;
  steps per day = median of daily step totals over valid days.

Non-wear (Troiano 2008, as commonly implemented in the NCI SAS code): an interval of at least 60 consecutive
minutes of zero activity counts, allowing interruptions of 1 or 2 consecutive minutes with counts from 1 to 100.
Implemented without a minute loop: zero-count runs are joined across allowed interruptions, and a joined window
whose span is at least 60 minutes is non-wear (the allowed interruption minutes inside it count as non-wear).

Days are 1,440-minute blocks of the 10,080-minute record (PAXN), not calendar days of the week (PAXDAY).
Records with PAXSTAT != 1 (unreliable) or PAXCAL != 1 (monitor not in calibration) exclude the person.

Run:  python -I steps_mortality/wear.py <data_dir>
Reads <data_dir>/PAXRAW_D.xpt; writes <data_dir>/pax_days_D.pkl (one row per person-day; stays local, git-ignored).
"""
import os
import sys
import time

import numpy as np
import pandas as pd

COLS = ["SEQN", "PAXSTAT", "PAXCAL", "PAXN", "PAXINTEN", "PAXSTEP"]
NONWEAR_MIN = 60      # minutes of zero counts that make a non-wear window
ALLOW_LEN = 2         # longest allowed interruption, minutes
ALLOW_MAX = 100       # highest count allowed inside an interruption
DAY = 1440
STORE_MAX = 32767     # largest count the monitor stores: off the scale, not activity
STEP_MAX = 300        # steps in one minute (five a second) that nobody walks or runs; DBbun's own wide limit


def impossible(counts, steps=None):
    """True where a minute cannot be real or has no step value."""
    c = np.asarray(counts, dtype=float)
    out = (c >= STORE_MAX) | (c < 0)
    if steps is not None:
        s = np.asarray(steps, dtype=float)
        out |= np.isnan(s) | (s >= STEP_MAX) | (s < 0)
    return out


def nonwear_mask(counts):
    """Boolean array, True where the minute is non-wear under the Troiano 2008 rule."""
    c = np.asarray(counts, dtype=float)
    n = len(c)
    out = np.zeros(n, dtype=bool)
    if n == 0:
        return out
    zero = c == 0
    # run-length encoding of zero / non-zero
    change = np.flatnonzero(np.diff(zero.astype(np.int8))) + 1
    starts = np.r_[0, change]
    ends = np.r_[change, n]
    lens = ends - starts
    isz = zero[starts]
    runmax = np.maximum.reduceat(np.where(np.isnan(c), np.inf, c), starts)
    prev_z = np.r_[False, isz[:-1]]
    next_z = np.r_[isz[1:], False]
    bridge = (~isz) & (lens <= ALLOW_LEN) & (runmax <= ALLOW_MAX) & prev_z & next_z
    breaker = (~isz) & (~bridge)
    # windows: maximal sequences of zero runs and bridges between breakers
    gid = np.cumsum(breaker)
    keep = ~breaker
    if not keep.any():
        return out
    g = gid[keep]
    s = starts[keep]
    e = ends[keep]
    # first start and last end of each window
    first = np.r_[True, g[1:] != g[:-1]]
    last = np.r_[g[1:] != g[:-1], True]
    ws, we = s[first], e[last]
    for a, b in zip(ws[(we - ws) >= NONWEAR_MIN], we[(we - ws) >= NONWEAR_MIN]):
        out[a:b] = True
    return out


def person_days(seqn, paxn, counts, steps, drop_impossible=False):
    """Per-day wear minutes and step totals for one person (arrays sorted by PAXN).
    drop_impossible: such minutes are missing: not worn time, no steps. Off in the recorded main run."""
    nw = nonwear_mask(counts)
    if drop_impossible:
        bad = impossible(counts, steps)
        nw = nw | bad
        steps = np.where(bad, 0.0, np.asarray(steps, dtype=float))
    day = (np.asarray(paxn, dtype=int) - 1) // DAY
    df = pd.DataFrame({"day": day, "wear": ~nw, "steps": np.nan_to_num(np.asarray(steps, dtype=float)),
                       "rec": 1})
    agg = df.groupby("day").agg(minutes=("rec", "sum"), wear_min=("wear", "sum"), steps=("steps", "sum"))
    agg = agg.reset_index()
    agg.insert(0, "SEQN", int(seqn))
    return agg


def run(data_dir, chunksize=2_000_000):
    path = os.path.join(data_dir, "PAXRAW_D.xpt")
    t0 = time.time()
    rows, bad = [], set()
    carry = None
    n_people = 0
    with pd.read_sas(path, format="xport", chunksize=chunksize) as reader:
        for chunk in reader:
            # SAS xport zeros can be read as tiny floats (about 5.4e-79); every column here is integer-valued
            chunk = chunk[COLS].round(0)
            if carry is not None:
                chunk = pd.concat([carry, chunk], ignore_index=True)
            last = chunk["SEQN"].iloc[-1]
            carry = chunk[chunk["SEQN"] == last]
            done = chunk[chunk["SEQN"] != last]
            for seqn, g in done.groupby("SEQN", sort=False):
                n_people += 1
                if (g["PAXSTAT"] != 1).any() or (g["PAXCAL"] != 1).any():
                    bad.add(int(seqn))
                    continue
                g = g.sort_values("PAXN")
                rows.append(person_days(seqn, g["PAXN"], g["PAXINTEN"], g["PAXSTEP"]))
            print(f"  {n_people} people, {time.time() - t0:.0f} s", flush=True)
    if carry is not None and len(carry):
        n_people += 1
        seqn = carry["SEQN"].iloc[0]
        if (carry["PAXSTAT"] != 1).any() or (carry["PAXCAL"] != 1).any():
            bad.add(int(seqn))
        else:
            g = carry.sort_values("PAXN")
            rows.append(person_days(seqn, g["PAXN"], g["PAXINTEN"], g["PAXSTEP"]))
    days = pd.concat(rows, ignore_index=True)
    days.attrs["excluded_unreliable_or_uncalibrated"] = sorted(bad)
    out = os.path.join(data_dir, "pax_days_D.pkl")
    days.to_pickle(out)
    pd.Series(sorted(bad), name="SEQN").to_pickle(os.path.join(data_dir, "pax_excluded_D.pkl"))
    print(f"people with records {n_people}; excluded (PAXSTAT/PAXCAL) {len(bad)}; person-days {len(days)}; "
          f"{time.time() - t0:.0f} s -> {out}")
    return days


def _self_test():
    """Synthetic check of the non-wear rule (synthetic minutes, not data)."""
    c = np.r_[np.full(30, 500), np.zeros(40), [50, 80], np.zeros(25), np.full(10, 300),
              np.zeros(59), np.full(5, 400), np.zeros(30), [150], np.zeros(40)]
    m = nonwear_mask(c)
    # window 1: 40 zeros + 2 allowed + 25 zeros = 67 >= 60 -> non-wear
    assert m[30:97].all() and not m[:30].any()
    # 59 zeros alone -> wear
    assert not m[107:166].any()
    # 30 zeros, a count of 150 (not allowed), 40 zeros -> both windows < 60 -> wear
    assert not m[171:].any()
    # impossible minutes: off-scale count, 300 steps, no step value; none is worn time or adds steps
    c, st = np.full(DAY, 500.0), np.full(DAY, 10.0)
    c[5], st[6], st[7] = STORE_MAX, STEP_MAX, np.nan
    a, b = (person_days(1, np.arange(1, DAY + 1), c, st, drop_impossible=d).iloc[0] for d in (False, True))
    assert (a["wear_min"], a["steps"]) == (DAY, 10 * (DAY - 2) + STEP_MAX)
    assert (b["wear_min"], b["steps"]) == (DAY - 3, 10 * (DAY - 3))
    print("wear.py self-test passed (synthetic minutes)")


if __name__ == "__main__":
    _self_test()
    if len(sys.argv) > 1:
        run(sys.argv[1])
