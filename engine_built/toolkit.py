"""Vetted survey statistics that generated module code may call (passed in as `tk`).

DBbun LLC. Written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

Only general methods live here, none specific to a paper: survey design and variance, weighted means and ratios,
direct standardization to weights the caller supplies, and survey proportion intervals. Everything a paper
defines (who is included, how readings are averaged, cut points, the standard population) must be written by
the engine from the extraction. The functions are the ones tested in ../bp_cuff/bp.py (self-test there).
"""
import numpy as np
from scipy import stats


class Design:
    """Delete-one-PSU jackknife (JKn) replicate weights over strata and PSUs; t with (PSUs - strata) df."""

    def __init__(self, w, strata, psu):
        self.w = np.asarray(w, float)
        strata, psu = np.asarray(strata), np.asarray(psu)
        self.reps, self.fac = [], []
        hs = np.unique(strata)
        n_psu = 0
        for h in hs:
            ins = strata == h
            ps = np.unique(psu[ins])
            nh = len(ps)
            n_psu += nh
            if nh < 2:
                continue
            for p in ps:
                r = self.w.copy()
                r[ins & (psu == p)] = 0.0
                r[ins & (psu != p)] *= nh / (nh - 1)
                self.reps.append(r)
                self.fac.append((nh - 1) / nh)
        self.df = n_psu - len(hs)

    def estimate(self, fn, mask=None):
        """fn(weights) -> scalar. Returns (estimate, se). `mask` restricts to a subgroup (domain estimation)."""
        m = np.ones_like(self.w, bool) if mask is None else np.asarray(mask, bool)
        est = fn(np.where(m, self.w, 0.0))
        reps = np.array([fn(np.where(m, r, 0.0)) for r in self.reps])
        se = float(np.sqrt(np.sum(np.asarray(self.fac) * (reps - est) ** 2)))
        return float(est), se

    def ci(self, est, se):
        q = stats.t.ppf(0.975, self.df)
        return est - q * se, est + q * se


def w_mean(x):
    """Weighted mean of x as a function of the weights; rows with missing x are left out."""
    x = np.asarray(x, float)
    ok = ~np.isnan(x)
    x0 = np.where(ok, x, 0.0)
    return lambda w: float(np.sum(w * ok * x0) / np.sum(w * ok))


def direct_standardize(y, group, std_weights):
    """Directly standardized mean of y over groups, to weights {group label: share} given by the caller."""
    y = np.asarray(y, float)
    g = np.asarray(group)
    ok = ~np.isnan(y)
    y0 = np.where(ok, y, 0.0)

    def f(w):
        tot = 0.0
        for k, a in std_weights.items():
            s = (g == k) & ok
            sw = np.sum(w[s])
            if sw > 0:
                tot += a * np.sum(w[s] * y0[s]) / sw
        return tot
    return f


def korn_graubard(p, se, n, df, alpha=0.05):
    """Korn-Graubard (1998) CI for a survey proportion, as in the NCHS presentation standards."""
    if not (0 < p < 1) or se <= 0:
        return (0.0, 0.0) if p <= 0 else (1.0, 1.0)
    n_eff = min(p * (1 - p) / se ** 2, n)
    n_star = n_eff * (stats.t.ppf(1 - alpha / 2, n - 1) / stats.t.ppf(1 - alpha / 2, df)) ** 2
    x = p * n_star
    lo = stats.beta.ppf(alpha / 2, x, n_star - x + 1) if x > 0 else 0.0
    hi = stats.beta.ppf(1 - alpha / 2, x + 1, n_star - x) if x < n_star else 1.0
    return float(lo), float(hi)


def log_ratio(f_num, f_den):
    """log(f_num(w) / f_den(w)) as a function of the weights; exponentiate the estimate and CI for a ratio."""
    return lambda w: float(np.log(f_num(w) / f_den(w)))


def nonwear_mask(counts):
    """True where a minute is non-wear, for one person's counts in time order (NCI / Troiano 2008 algorithm: at least
    60 minutes of zero counts, allowing 1-2 minutes of counts up to 100). Copied from ../steps_mortality/wear.py,
    self-tested there."""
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
    bridge = (~isz) & (lens <= 2) & (runmax <= 100) & prev_z & next_z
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
    for a, b in zip(ws[(we - ws) >= 60], we[(we - ws) >= 60]):
        out[a:b] = True
    return out


def weighted_quantile(x, w, q):
    """Weighted quantile: the smallest x whose cumulative weight share reaches q (missing x left out)."""
    x, w = np.asarray(x, float), np.asarray(w, float)
    ok = ~np.isnan(x) & (w > 0)
    x, w = x[ok], w[ok]
    o = np.argsort(x, kind="stable")
    c = np.cumsum(w[o])
    return float(x[o][min(np.searchsorted(c, q * c[-1]), len(x) - 1)])


DOC = """Toolkit `tk` (vetted; use it for every survey estimate):
- tk.Design(w, strata, psu): JKn jackknife design. D.estimate(fn, mask=None) -> (estimate, se), where fn(weights)
  returns a scalar and mask restricts to a subgroup (domain estimation; do NOT subset rows for subgroups).
  D.ci(est, se) -> (lo, hi) with t on D.df degrees of freedom.
- tk.w_mean(x) -> fn: weighted mean (missing x left out). For a proportion pass a 0/1 array.
- tk.direct_standardize(y, group, std_weights) -> fn: direct standardization to {group label: share}.
- tk.korn_graubard(p, se, n, df) -> (lo, hi): CI for a proportion (NCHS standard).
- tk.log_ratio(f_num, f_den) -> fn: log of a ratio of two fns; exp() the estimate and CI.
- tk.weighted_quantile(x, w, q) -> float; for a jackknife CI pass fn = lambda w: tk.weighted_quantile(x, w, q).
- tk.nonwear_mask(counts) -> bool array: non-wear minutes for ONE person's accelerometer counts in time order (the
  NCI SAS macro / Troiano 2008 algorithm).
Any fn(weights) -> scalar works in D.estimate, so a weighted regression or an adjusted mean can be written as one
with numpy; it is called about 30 times per estimate, so prepare the arrays outside it."""
