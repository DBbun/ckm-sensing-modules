"""Module 5 core: CGM metrics (Battelino 2019) and GMI (Bergenstal 2018).

Pure functions on one person's readings; no dataset specifics here.
Readings: a pandas DataFrame with columns `time` (datetime64) and `glucose` (mg/dL).
"""
import numpy as np
import pandas as pd

GMI_A, GMI_B = 3.31, 0.02392          # Bergenstal 2018, Fig. 1 legend
DIFF_CUTS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]   # Bergenstal 2018, Table 3


def gmi(mean_glucose_mg_dl):
    return GMI_A + GMI_B * np.asarray(mean_glucose_mg_dl, dtype=float)


def sampling_minutes(times):
    """Typical interval between readings (median of positive gaps), in minutes."""
    d = np.diff(np.sort(times.values)).astype("timedelta64[s]").astype(float) / 60
    d = d[d > 0]
    return float(np.median(d)) if d.size else np.nan


def metrics(r, interval=None):
    """Battelino 2019 core metrics for one person.

    Percentages are of readings (the consensus allows % of readings or of time).
    `active_pct` = readings received / readings expected over the wear span.
    """
    r = r.dropna(subset=["glucose"]).sort_values("time")
    r = r[~r["time"].duplicated()]
    g = r["glucose"].to_numpy(float)
    n = g.size
    if n == 0:
        return {"n_readings": 0}
    interval = interval or sampling_minutes(r["time"])
    span_min = (r["time"].iloc[-1] - r["time"].iloc[0]).total_seconds() / 60
    expected = span_min / interval + 1 if interval and interval > 0 else np.nan
    mean = g.mean()
    pct = lambda m: 100.0 * m.sum() / n
    return {
        "n_readings": int(n),
        "interval_min": interval,
        "days_worn": span_min / 1440,
        "active_pct": 100.0 * n / expected if expected else np.nan,
        "mean_glucose": mean,
        "lowest": g.min(),
        "highest": g.max(),
        "sd": g.std(ddof=1) if n > 1 else np.nan,
        "cv_pct": 100.0 * g.std(ddof=1) / mean if n > 1 else np.nan,
        "gmi": float(gmi(mean)),
        "tir_pct": pct((g >= 70) & (g <= 180)),
        "tbr70_pct": pct(g < 70),
        "tbr54_pct": pct(g < 54),
        "tar180_pct": pct(g > 180),
        "tar250_pct": pct(g > 250),
    }


def differences(gmi_values, a1c_values, rounded=False):
    d = np.abs(np.asarray(gmi_values, float) - np.asarray(a1c_values, float))
    return np.round(d, 1) if rounded else d


def agreement(gmi_values, a1c_values, rounded=False):
    """Share of people at each |GMI - A1C| cut-off, as in Bergenstal 2018 Table 3.

    Corrected in version 0.2: differences are compared as they are. Version 0.1
    rounded them to 0.1 first (rounded=True), so a difference of 0.45 counted as 0.5.
    The source does not say how it counted, but its table fits only the first way:
    19% of its people differ by less than 0.1; rounding first would give about 9%.
    Returns {label: (n_at_or_above, n, percent)}.
    """
    d = differences(gmi_values, a1c_values, rounded)
    n = d.size
    out = {"0 to <0.1": (int((d < 0.1 - 1e-9).sum()), n, 100.0 * (d < 0.1 - 1e-9).mean() if n else np.nan)}
    for c in DIFF_CUTS:
        k = int((d >= c - 1e-9).sum())
        out[f">={c:.1f}"] = (k, n, 100.0 * k / n if n else np.nan)
    return out


def wilson(k, n, z=1.959964):
    """95% Wilson interval for a proportion, in percent."""
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (100 * (c - h), 100 * (c + h))


def _self_test():
    """Synthetic readings only (labeled synthetic; not evidence)."""
    # GMI matches the source's Table 1
    tab = {100: 5.7, 150: 6.9, 200: 8.1, 300: 10.5, 350: 11.7}
    for mg, want in tab.items():
        assert abs(round(float(gmi(mg)), 1) - want) < 1e-9, (mg, gmi(mg))
    # 10 days at 5-minute sampling, a known share in each range
    t = pd.date_range("2027-01-01", periods=10 * 288, freq="5min")
    g = np.full(t.size, 120.0)
    g[:288] = 60      # 1 day below 70 -> 10%
    g[288:576] = 200  # 1 day above 180 -> 10%
    r = pd.DataFrame({"time": t, "glucose": g})
    m = metrics(r)
    assert abs(m["tir_pct"] - 80) < 1e-9 and abs(m["tbr70_pct"] - 10) < 1e-9
    assert abs(m["tar180_pct"] - 10) < 1e-9 and m["tar250_pct"] == 0
    assert abs(m["interval_min"] - 5) < 1e-9 and abs(m["active_pct"] - 100) < 1e-6
    # drop 40% of readings -> active about 60%
    r2 = r.drop(r.index[1000:2152])
    assert abs(metrics(r2)["active_pct"] - 60) < 0.1
    # agreement table
    a = agreement([7.0, 7.0, 7.0, 7.0], [7.0, 7.3, 7.5, 8.1])
    assert a["0 to <0.1"][0] == 1 and a[">=0.3"][0] == 3 and a[">=0.5"][0] == 2 and a[">=1.0"][0] == 1
    assert agreement([7.0], [7.46])[">=0.5"][0] == 0 and agreement([7.0], [7.46], rounded=True)[">=0.5"][0] == 1
    lo, hi = wilson(28, 100)
    assert 20.0 < lo < 20.3 and 37.3 < hi < 37.7, (lo, hi)
    print("cgm.py self-test passed (synthetic data)")


if __name__ == "__main__":
    _self_test()
