"""Blood-pressure readings, categories and survey statistics for module 3 (automated cuff vs mercury).

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Survey variance: delete-one-PSU jackknife (JKn) over NHANES strata and PSUs, t with (PSUs - strata) df.
Run the self-test (synthetic data only):  python -I bp_cuff/bp.py
"""
import numpy as np
from scipy import stats

AGE_STD = {"18-39": 0.420263, "40-59": 0.357202, "60+": 0.222535}   # source Tables 1-2 notes (2000 census)


# ---------------------------------------------------------------- readings and categories
def mean_reading(sys_r, dia_r, max_n=3):
    """Mean of the first `max_n` available readings per person (rows = people, columns = readings in order).

    A diastolic of 0 (no fifth Korotkoff sound) is left out of the diastolic mean, as in NCHS practice.
    Returns (sbp, dbp, n_sbp_readings)."""
    s = np.asarray(sys_r, float)
    d = np.asarray(dia_r, float).copy()
    d[d == 0] = np.nan
    def first_k(a):
        out = np.full(a.shape[0], np.nan)
        cnt = np.zeros(a.shape[0], int)
        for i, row in enumerate(a):
            v = row[~np.isnan(row)][:max_n]
            cnt[i] = v.size
            if v.size:
                out[i] = v.mean()
        return out, cnt
    sbp, ns = first_k(s)
    dbp, _ = first_k(d)
    return sbp, dbp, ns


def categories(sbp, dbp, on_meds):
    """Hypertension (>=130/80 or medication), stage 2 (>=140/90) and stage 1 high BP (>=130/80), as 0/1 arrays.
    A missing diastolic counts as below threshold if the systolic is present."""
    s = np.asarray(sbp, float)
    d = np.nan_to_num(np.asarray(dbp, float), nan=-1.0)
    m = np.asarray(on_meds, bool)
    st1 = ((s >= 130) | (d >= 80)).astype(int)
    st2 = ((s >= 140) | (d >= 90)).astype(int)
    htn = (st1.astype(bool) | m).astype(int)
    return htn, st2, st1


# ---------------------------------------------------------------- survey jackknife
class Design:
    """Replicate weights for the delete-one-PSU jackknife."""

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
    x = np.asarray(x, float)
    return lambda w: float(np.sum(w * x) / np.sum(w))


def age_adjusted(y, age_grp):
    """Direct age adjustment of a 0/1 outcome to the 2000 census weights."""
    y = np.asarray(y, float)
    g = np.asarray(age_grp)
    def f(w):
        tot = 0.0
        for k, a in AGE_STD.items():
            s = g == k
            sw = np.sum(w[s])
            if sw > 0:
                tot += a * np.sum(w[s] * y[s]) / sw
        return tot
    return f


def kappa_stats(ref, test):
    """Sensitivity, specificity and Cohen's kappa, weighted, with `ref` as the reference. Returns 3 functions."""
    a = np.asarray(ref, int)
    b = np.asarray(test, int)
    def sens(w):
        return float(np.sum(w * (a == 1) * (b == 1)) / np.sum(w * (a == 1)))
    def spec(w):
        return float(np.sum(w * (a == 0) * (b == 0)) / np.sum(w * (a == 0)))
    def kappa(w):
        t = np.sum(w)
        po = np.sum(w * (a == b)) / t
        pa, pb = np.sum(w * a) / t, np.sum(w * b) / t
        pe = pa * pb + (1 - pa) * (1 - pb)
        return float((po - pe) / (1 - pe))
    return sens, spec, kappa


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


# ---------------------------------------------------------------- self-test (synthetic)
def _self_test():
    rng = np.random.default_rng(7)
    # readings: 4th reading used when one of the first 3 is missing; diastolic 0 dropped
    s = np.array([[120, 122, 124, np.nan], [130, np.nan, 134, 136], [np.nan] * 4])
    d = np.array([[80, 0, 82, np.nan], [70, np.nan, 72, 74], [np.nan] * 4])
    sbp, dbp, ns = mean_reading(s, d)
    assert np.allclose(sbp[:2], [122, (130 + 134 + 136) / 3]) and np.isnan(sbp[2])
    assert np.allclose(dbp[:2], [81, 72]) and list(ns) == [3, 3, 0]
    htn, st2, st1 = categories([129, 131, 120, 145, 120], [79, 70, 85, 70, np.nan], [0, 0, 0, 0, 1])
    assert list(st1) == [0, 1, 1, 1, 0] and list(st2) == [0, 0, 0, 1, 0] and list(htn) == [0, 1, 1, 1, 1]

    # design: 15 strata x 2 PSUs; equal weights -> jackknife SE of a mean close to the usual cluster SE
    n = 6000
    strata = np.repeat(np.arange(15), n // 15)
    psu = np.tile(np.repeat([1, 2], n // 30), 15)
    w = np.ones(n)
    D = Design(w, strata, psu)
    assert D.df == 15 and len(D.reps) == 30
    x = rng.normal(0, 1, n)
    est, se = D.estimate(w_mean(x))
    assert abs(est - x.mean()) < 1e-12 and 0.5 * x.std() / np.sqrt(n) < se < 2.0 * x.std() / np.sqrt(n)

    # kappa: perfect agreement -> 1; independent -> about 0
    ref = rng.integers(0, 2, n)
    sens, spec, kap = kappa_stats(ref, ref)
    assert sens(w) == 1 and spec(w) == 1 and abs(kap(w) - 1) < 1e-12
    _, _, kap0 = kappa_stats(ref, rng.integers(0, 2, n))
    assert abs(kap0(w)) < 0.05
    # textbook 2x2: 20 yes/yes, 5 yes/no, 10 no/yes, 15 no/no -> po 0.7, pe 0.5, kappa 0.4
    a = np.array([1] * 25 + [0] * 25)
    b = np.array([1] * 20 + [0] * 5 + [1] * 10 + [0] * 15)
    sens, spec, kap = kappa_stats(a, b)
    assert abs(kap(np.ones(50)) - 0.4) < 1e-12 and abs(sens(np.ones(50)) - 0.8) < 1e-12 and abs(spec(np.ones(50)) - 0.6) < 1e-12

    # age adjustment: same prevalence in every age group -> adjusted equals it
    ages = rng.choice(list(AGE_STD), n)
    y = rng.random(n) < 0.3
    adj = age_adjusted(y, ages)(w)
    assert abs(adj - sum(AGE_STD[k] * y[ages == k].mean() for k in AGE_STD)) < 1e-12
    assert abs(sum(AGE_STD.values()) - 1) < 1e-6

    # Korn-Graubard: with a simple-random-sample SE and large df it approaches Clopper-Pearson
    lo, hi = korn_graubard(0.3, np.sqrt(0.3 * 0.7 / 1000), 1000, 10 ** 6)
    cp = stats.beta.ppf([0.025, 0.975], [300, 301], [701, 700])
    assert abs(lo - cp[0]) < 0.002 and abs(hi - cp[1]) < 0.002
    print("bp.py self-test passed (synthetic data)")


if __name__ == "__main__":
    _self_test()
