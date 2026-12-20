"""Survey-weighted Cox proportional hazards model with design-based (Taylor linearization) variance.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5);
Uri Kartoun reviews.

Why written here: the source (Saint-Maurice et al., 2020) used SAS PROC SURVEYPHREG, which fits a weighted Cox model
(Breslow ties) and estimates variance from the sample design (Binder, 1992). This file does the same in numpy:
  - weighted partial likelihood, Breslow ties, Newton-Raphson;
  - variance = I^-1 V I^-1, where V is the with-replacement between-PSU variance, within strata, of the weighted
    score residuals summed by PSU (the same design formula as ckm_public_data.survey._linearized_variance);
  - restricted cubic spline basis (Harrell) for the exposure, and hazard ratios between two exposure values with
    delta-method confidence intervals on the log scale, using t quantiles with design degrees of freedom.
"""
import numpy as np
from scipy import stats


def rcs_basis(x, knots):
    """Restricted cubic spline basis (Harrell), k knots -> k-1 columns (first is x itself)."""
    x = np.asarray(x, dtype=float)
    t = np.asarray(knots, dtype=float)
    k = len(t)
    scale = (t[-1] - t[0]) ** 2

    def p3(u):
        return np.maximum(u, 0.0) ** 3

    cols = [x]
    for j in range(k - 2):
        v = (p3(x - t[j]) - p3(x - t[k - 2]) * (t[k - 1] - t[j]) / (t[k - 1] - t[k - 2])
             + p3(x - t[k - 1]) * (t[k - 2] - t[j]) / (t[k - 1] - t[k - 2]))
        cols.append(v / scale)
    return np.column_stack(cols)


def weighted_quantile(x, w, q):
    x, w = np.asarray(x, float), np.asarray(w, float)
    o = np.argsort(x)
    cw = np.cumsum(w[o])
    cw = cw / cw[-1]
    return np.interp(q, cw, x[o])


def _risk_sums(time, event, X, w, beta):
    """Per-subject quantities in descending time order with Breslow tie handling."""
    eta = X @ beta
    r = w * np.exp(eta - eta.max())
    o = np.argsort(-time, kind="stable")
    t, d, Xo, ro, wo = time[o], event[o], X[o], r[o], w[o]
    S0 = np.cumsum(ro)
    S1 = np.cumsum(ro[:, None] * Xo, axis=0)
    # Breslow: everyone tied at time t is in the risk set -> use the cumulative value at the last tied index
    last = np.r_[t[1:] != t[:-1], True]
    idx_last = np.flatnonzero(last)
    grp = np.searchsorted(idx_last, np.arange(len(t)))
    S0t, S1t = S0[idx_last][grp], S1[idx_last][grp]
    return o, t, d, Xo, ro, wo, S0t, S1t, eta


def fit(time, event, X, w, max_iter=50, tol=1e-9):
    """Weighted Cox fit. Returns beta and the information matrix (model-based)."""
    time, event, X, w = (np.asarray(time, float), np.asarray(event, float), np.asarray(X, float),
                         np.asarray(w, float))
    p = X.shape[1]
    beta = np.zeros(p)
    ll_old = -np.inf
    halvings = 0
    step = np.zeros(p)
    for _ in range(max_iter * 2):
        o, t, d, Xo, ro, wo, S0t, S1t, eta = _risk_sums(time, event, X, w, beta)
        xbar = S1t / S0t[:, None]
        ev = d > 0
        etao = (X @ beta)[o]
        ll = float(np.sum(wo[ev] * (etao[ev] - (eta.max() + np.log(S0t[ev])))))
        U = (wo[ev, None] * (Xo[ev] - xbar[ev])).sum(axis=0)
        # information: sum over events of w_i * (S2/S0 - xbar xbar')
        S2 = np.cumsum(ro[:, None, None] * Xo[:, :, None] * Xo[:, None, :], axis=0)
        last = np.r_[t[1:] != t[:-1], True]
        idx_last = np.flatnonzero(last)
        grp = np.searchsorted(idx_last, np.arange(len(t)))
        S2t = S2[idx_last][grp]
        Vt = S2t / S0t[:, None, None] - xbar[:, :, None] * xbar[:, None, :]
        info = (wo[ev, None, None] * Vt[ev]).sum(axis=0)
        if ll < ll_old - 1e-9 and halvings < 20:
            # the last step lowered the likelihood: go back half way and retry
            step = step / 2
            beta = beta - step
            halvings += 1
            continue
        halvings = 0
        step = np.linalg.solve(info, U)
        beta = beta + step
        if abs(ll - ll_old) < tol and np.max(np.abs(step)) < 1e-7:
            break
        ll_old = ll
    return beta, info


def score_residuals(time, event, X, w, beta):
    """Weighted score residuals (one row per subject, original order), w_i * (Schoenfeld part - risk part)."""
    time, event, X, w = (np.asarray(time, float), np.asarray(event, float), np.asarray(X, float),
                         np.asarray(w, float))
    n, p = X.shape
    o, t, d, Xo, ro, wo, S0t, S1t, eta = _risk_sums(time, event, X, w, beta)
    xbar = S1t / S0t[:, None]
    ev = d > 0
    # unique event times (descending order arrays); for each, the weighted event count dN and xbar
    te = t[ev]
    ut, inv = np.unique(te, return_inverse=True)
    dN = np.bincount(inv, weights=wo[ev], minlength=len(ut))
    S0u = np.zeros(len(ut))
    xbu = np.zeros((len(ut), p))
    S0u[inv] = S0t[ev]
    xbu[inv] = xbar[ev]
    # ascending order of event times for cumulative sums over times <= t_i
    a = np.argsort(ut)
    ut, dN, S0u, xbu = ut[a], dN[a], S0u[a], xbu[a]
    h = dN / S0u                        # Breslow hazard increments (scaled by exp(-eta.max()))
    cum_h = np.cumsum(h)
    cum_hx = np.cumsum(h[:, None] * xbu, axis=0)
    # for each subject in original order: sum over event times <= own time
    k = np.searchsorted(ut, time, side="right") - 1
    rel = np.exp(X @ beta - (X @ beta).max())
    H = np.where(k >= 0, cum_h[np.maximum(k, 0)], 0.0)
    HX = np.where(k[:, None] >= 0, cum_hx[np.maximum(k, 0)], 0.0)
    risk_part = rel[:, None] * (X * H[:, None] - HX)
    # Schoenfeld part at own event time
    xbar_own = np.zeros((n, p))
    evo = event > 0
    pos = np.searchsorted(ut, time[evo])
    xbar_own[evo] = xbu[pos]
    sch = np.where(evo[:, None], X - xbar_own, 0.0)
    return w[:, None] * (sch - risk_part)


def design_variance(resid, strata, psu):
    """With-replacement between-PSU covariance of PSU totals, within strata."""
    import pandas as pd
    p = resid.shape[1]
    df = pd.DataFrame(resid, columns=range(p))
    df["h"], df["u"] = np.asarray(strata), np.asarray(psu)
    tot = df.groupby(["h", "u"], sort=False)[list(range(p))].sum().reset_index()
    V = np.zeros((p, p))
    for _, g in tot.groupby("h", sort=False):
        m = len(g)
        if m > 1:
            z = g[list(range(p))].to_numpy()
            z = z - z.mean(axis=0)
            V += m / (m - 1) * z.T @ z
    n_psu = tot.shape[0]
    n_str = tot["h"].nunique()
    return V, n_psu - n_str


def fit_survey(time, event, X, w, strata, psu):
    beta, info = fit(time, event, X, w)
    res = score_residuals(time, event, X, w, beta)
    V, ddf = design_variance(res, strata, psu)
    Iinv = np.linalg.inv(info)
    cov = Iinv @ V @ Iinv
    return dict(beta=beta, cov=cov, cov_model=Iinv, ddf=ddf)


def hr_between(fitres, cols, basis_a, basis_b, alpha=0.05):
    """HR of exposure value a vs b; basis_* are the spline rows (1-D) for the exposure columns `cols`."""
    b = fitres["beta"][cols]
    C = fitres["cov"][np.ix_(cols, cols)]
    dvec = np.asarray(basis_a, float) - np.asarray(basis_b, float)
    lhr = float(dvec @ b)
    se = float(np.sqrt(dvec @ C @ dvec))
    q = stats.t.ppf(1 - alpha / 2, fitres["ddf"])
    return dict(hr=np.exp(lhr), lo=np.exp(lhr - q * se), hi=np.exp(lhr + q * se), log_hr=lhr, se=se)


def harrell_c(time, event, risk, w=None):
    """Weighted Harrell C-index (pairs i<j comparable when the earlier time is an event). O(n log n) not needed
    at NHANES sizes; vectorized by event."""
    time, event, risk = np.asarray(time, float), np.asarray(event, bool), np.asarray(risk, float)
    w = np.ones(len(time)) if w is None else np.asarray(w, float)
    num = den = 0.0
    for i in np.flatnonzero(event):
        later = time > time[i]
        if not later.any():
            continue
        ww = w[i] * w[later]
        conc = (risk[i] > risk[later]) + 0.5 * (risk[i] == risk[later])
        num += float((ww * conc).sum())
        den += float(ww.sum())
    return num / den if den > 0 else np.nan


def _self_test(seed=7):
    """Synthetic check: recover a known log-HR with exponential times (synthetic data, not evidence)."""
    rng = np.random.default_rng(seed)
    n = 4000
    x = rng.normal(size=n)
    z = rng.binomial(1, 0.4, n)
    lam = 0.02 * np.exp(0.7 * x - 0.5 * z)
    t = rng.exponential(1 / lam)
    c = rng.uniform(0, 120, n)
    time = np.minimum(t, c)
    ev = (t <= c).astype(float)
    w = rng.uniform(0.5, 2.0, n)
    strata = rng.integers(0, 15, n)
    psu = rng.integers(0, 2, n)
    X = np.column_stack([x, z])
    r = fit_survey(time, ev, X, w, strata, psu)
    assert abs(r["beta"][0] - 0.7) < 0.08 and abs(r["beta"][1] + 0.5) < 0.12, r["beta"]
    se = np.sqrt(np.diag(r["cov"]))
    assert np.all(se > 0) and np.all(se < 0.2), se
    # unweighted fit, one stratum per PSU pair, should be close to the model-based SE
    r2 = fit_survey(time, ev, X, np.ones(n), np.arange(n) // 2, np.arange(n) % 2)
    se_d, se_m = np.sqrt(np.diag(r2["cov"])), np.sqrt(np.diag(r2["cov_model"]))
    assert np.all(np.abs(se_d / se_m - 1) < 0.25), (se_d, se_m)
    kn = [-1.5, 0, 1.5]
    B = rcs_basis(np.array([-3.0, 0, 3.0]), kn)
    assert B.shape == (3, 2) and B[0, 1] == 0.0
    print(f"cox.py self-test passed (synthetic data): beta={np.round(r['beta'], 3)}, design SE={np.round(se, 3)}")


if __name__ == "__main__":
    _self_test()
