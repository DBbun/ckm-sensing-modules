"""From single home blood pressure readings to a person's average, and the message for an average just under the limit.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rule for the average: Lucinde et al., 2026 (PMID 42994443): the first day is left out; at least 3 days are needed.
No reading is altered, and an impossible one is reported, not silently dropped. Not a medical device; no clinical advice.

  import home_cuff
  people = home_cuff.home_average(readings)      # readings: person, day (1, 2, ...), systolic, diastolic; one row for each time the person measured
Self-test (synthetic readings): python -I home_cuff/home_cuff.py
"""
import numpy as np
import pandas as pd

LIMIT = (135, 85)                                  # mm Hg, home average and daytime monitor (European Society of Hypertension, as in the paper)
JUST_UNDER = 5
SYSTOLIC, DIASTOLIC = (60, 270), (10, 160)         # what counts as possible, as in module 7
MIN_DAYS, PER_DAY = 3, 2
MESSAGE = "just under the limit: measure again, and confirm with a monitor or at the clinic"
SHOWN_IN = "one study of adults in rural Kenya and The Gambia, at 135/85 only"


def possible(s, d):
    s, d = np.asarray(s, float), np.asarray(d, float)
    return (s >= SYSTOLIC[0]) & (s <= SYSTOLIC[1]) & (d >= DIASTOLIC[0]) & (d <= DIASTOLIC[1]) & (s > d)


def high(s, d, limit=LIMIT):
    return (np.asarray(s, float) >= limit[0]) | (np.asarray(d, float) >= limit[1])


def home_average(readings, leave_out_first_day=True, min_days=MIN_DAYS):
    """One row a person: days, readings, average (missing if there are too few days), and how many readings are impossible."""
    r = readings.dropna(subset=["systolic", "diastolic"])
    r = r.assign(impossible=~possible(r["systolic"], r["diastolic"]))
    g = r.groupby("person", sort=True)
    o = pd.DataFrame(dict(days=g["day"].nunique(), readings=g.size(), impossible=g["impossible"].sum()))
    used = (r[r["day"] > 1] if leave_out_first_day else r).groupby("person")
    o["readings_used"] = used.size().reindex(o.index).fillna(0).astype(int)
    o["valid"] = (o["days"] >= min_days) & (o["readings"] >= PER_DAY * min_days) & (o["readings_used"] > 0)
    for k in ("systolic", "diastolic"):
        o[k] = used[k].mean().reindex(o.index).where(o["valid"])
    return o.reset_index()


def message(s, d, limit=LIMIT):
    """The message for one home average, or None. Only at 135/85: at 130/80 it did not pass the test (../open_cuffs, step A5)."""
    return MESSAGE if tuple(limit) == LIMIT and not high(s, d) and s >= LIMIT[0] - JUST_UNDER else None


def _self_test():
    r = pd.DataFrame([("a", d, s, 80) for d in (1, 2, 3) for s in (120 + 30 * (d == 1), 124 + 30 * (d == 1))] + [("b", d, 130, 80) for d in (1, 2) for _ in range(2)] + [("c", d, s, 70) for d in (1, 2, 3) for s in (118, 1180 if d == 2 else 118)],
                     columns=["person", "day", "systolic", "diastolic"])
    o = home_average(r).set_index("person")
    assert o.loc["a", "systolic"] == 122 and o.loc["a", "readings_used"] == 4                  # the high first day is left out
    assert not o.loc["b", "valid"] and np.isnan(o.loc["b", "systolic"])                        # two days are too few
    assert o.loc["c", "impossible"] == 1 and o.loc["c", "systolic"] > 300                      # reported, and still visible
    assert home_average(r, leave_out_first_day=False).set_index("person").loc["a", "systolic"] == 132
    assert [message(*v) is not None for v in ((129, 80), (130, 80), (134.9, 84.9), (135, 80), (132, 85))] == [False, True, True, False, False]
    assert message(128, 78, (130, 80)) is None and list(high([135, 134, 134], [70, 85, 84])) == [True, True, False]
    assert list(possible([120, 50, 120, 90, 1200], [80, 40, 5, 95, 80])) == [True, False, False, False, False]
    print("home_cuff.py self-test passed (synthetic readings)")


if __name__ == "__main__":
    _self_test()
