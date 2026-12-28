# Rerun of: Physical Activity in US Youth (NHANES 2003-2006 accelerometry).
# PIR-adjusted mean minutes/day of moderate, vigorous and MVPA by race x age and race x sex.
import warnings
import numpy as np
import pandas as pd

ALLOWED = {
    'accel_reweighting': ('poststrat_age_sex_race', 'inverse_prob_logistic', 'halved_mec_only'),
    'adjusted_mean_margin': ('predictive_margin_pooled', 'at_mean_dummies', 'lsmeans_equal', 'within_group_margin'),
    'model_structure': ('single_cell_model_common_pir', 'domain_models', 'full_interaction_pir'),
    'youth_cutpoint_equation': ('troiano_freedson_table', 'freedson_3_6_mets', 'trost_fixed'),
    'age_in_cutpoint': ('integer_exam_age', 'decimal_exam_age', 'screening_age'),
    'wear_time_algorithm': ('troiano_2008', 'nonwear_60_strict', 'nonwear_20'),
    'per_person_daily_average': ('mean_valid_days', 'mean_all_days', 'weekday_weekend_weighted'),
    'threshold_inequality': ('inclusive_lower', 'strict_above'),
    'learned_valid_day_hours': ('as_in_paper', 'eight_hours'),
}


def _validate(choices):
    for key, vals in ALLOWED.items():
        if key not in choices:
            raise ValueError('missing choice: ' + key)
        if choices[key] not in vals:
            raise ValueError('unknown value for ' + key + ': ' + str(choices[key]))


def _freedson_cpm(mets, age):
    # Freedson child equation (Physical Activity p1): METs = 2.757 + 0.0015*cpm - 0.08957*age - 0.000038*cpm*age
    return (mets - 2.757 + 0.08957 * age) / (0.0015 - 0.000038 * age)


# trost_fixed: paper prints no fixed values; ASSUMED = Freedson 4/7 MET counts at age 12, constant for all ages 6-17
TROST_FIXED_MOD = float(round(_freedson_cpm(4.0, 12.0)))
TROST_FIXED_VIG = float(round(_freedson_cpm(7.0, 12.0)))

# Approximate CDC 2000 BMI-for-age 5th percentiles at whole years (Anthropometrics p1); used only if no LMS table is supplied
P5_AGES = np.arange(2, 21, dtype=float)
P5_BOYS = np.array([14.7, 14.3, 14.0, 13.8, 13.7, 13.7, 13.8, 14.0, 14.2, 14.5, 14.9, 15.4, 15.9, 16.4, 16.9, 17.3, 17.7, 18.1, 18.5])
P5_GIRLS = np.array([14.4, 14.0, 13.7, 13.5, 13.4, 13.4, 13.5, 13.7, 14.0, 14.4, 14.8, 15.3, 15.7, 16.1, 16.5, 16.8, 17.1, 17.4, 17.6])


def _arr(s):
    if pd.api.types.is_numeric_dtype(s):
        return s.to_numpy(dtype=float)
    return pd.to_numeric(s, errors='coerce').to_numpy(dtype=float)


def _cutpoints(age_yr, age_cut, choices):
    # Physical Activity p1 / Table 4 footnote (settled): 18+ use 2020/5999; 6-17 age-specific
    eq = choices['youth_cutpoint_equation']
    a = np.asarray(age_cut, dtype=float)
    if eq == 'troiano_freedson_table':
        m = _freedson_cpm(4.0, a)
        v = _freedson_cpm(7.0, a)
    elif eq == 'freedson_3_6_mets':
        m = _freedson_cpm(3.0, a)
        v = _freedson_cpm(6.0, a)
    elif eq == 'trost_fixed':
        m = np.full(a.shape, TROST_FIXED_MOD)
        v = np.full(a.shape, TROST_FIXED_VIG)
    else:
        raise ValueError('unknown youth_cutpoint_equation')
    aic = choices['age_in_cutpoint']
    if aic in ('integer_exam_age', 'screening_age'):
        # whole-year ages: rounded counts as tabulated in Troiano 2008
        m = np.round(m)
        v = np.round(v)
    elif aic != 'decimal_exam_age':
        raise ValueError('unknown age_in_cutpoint')
    adult = age_yr >= 18
    m = np.where(adult, 2020.0, m)
    v = np.where(adult, 5999.0, v)
    return m, v


def _zero_runs(cnt0, pstart, L):
    # non-wear = L+ consecutive zero-count minutes within a person, no interruptions
    z = cnt0 == 0
    st = pstart.copy()
    st[1:] |= z[1:] != z[:-1]
    rid = np.cumsum(st) - 1
    ln = np.bincount(rid)
    return z & (ln[rid] >= L)


def _accel_summary(pax, mod_by, vig_by, choices, tk, min_wear):
    cand = mod_by.index.to_numpy()
    seq_all = _arr(pax['SEQN'])
    keep = np.isin(seq_all, cand)
    if not keep.any():
        return None
    seq = seq_all[keep].astype(np.int64)
    del seq_all

    def col(c):
        if c in pax.columns:
            return _arr(pax[c])[keep]
        return np.full(seq.size, np.nan)
    cnt = col('PAXINTEN')
    dow = col('PAXDAY')
    stat = col('PAXSTAT')
    cal = col('PAXCAL')
    paxn = col('PAXN')
    # time order: SEQN then PAXN (documentation says sorted; re-sort only if not)
    if seq.size > 1:
        ds = np.diff(seq)
        dn = np.diff(paxn)
        if not np.all((ds > 0) | ((ds == 0) & (dn > 0))):
            o = np.lexsort((paxn, seq))
            seq, cnt, dow, stat, cal = seq[o], cnt[o], dow[o], stat[o], cal[o]
    nrow = seq.size
    pstart = np.ones(nrow, dtype=bool)
    pstart[1:] = seq[1:] != seq[:-1]
    pid = np.cumsum(pstart) - 1
    useq = seq[pstart]
    npers = useq.size
    # data-quality flags (Troiano 2008 / NCI macro): drop persons with PAXSTAT!=1 or PAXCAL!=1
    badrow = ((~np.isnan(stat)) & (stat != 1)) | ((~np.isnan(cal)) & (cal != 1))
    bad = np.bincount(pid, weights=badrow.astype(float), minlength=npers) > 0
    cnt0 = np.where(np.isnan(cnt), 0.0, cnt)
    alg = choices['wear_time_algorithm']
    if alg == 'troiano_2008':
        # Physical Activity p1 (refs 30, 42): vetted Troiano/NCI non-wear algorithm, one person at a time
        nonwear = np.zeros(nrow, dtype=bool)
        starts = np.flatnonzero(pstart)
        ends = np.r_[starts[1:], nrow]
        for s0, e0 in zip(starts, ends):
            nonwear[s0:e0] = np.asarray(tk.nonwear_mask(cnt0[s0:e0]), dtype=bool)
    elif alg == 'nonwear_60_strict':
        nonwear = _zero_runs(cnt0, pstart, 60)
    elif alg == 'nonwear_20':
        nonwear = _zero_runs(cnt0, pstart, 20)
    else:
        raise ValueError('unknown wear_time_algorithm')
    wear = (~nonwear) & (~np.isnan(cnt))
    # calendar days: new day whenever PAXDAY changes within a person
    dstart = pstart.copy()
    dstart[1:] |= dow[1:] != dow[:-1]
    did = np.cumsum(dstart) - 1
    nday = int(did[-1]) + 1
    day_pid = pid[dstart]
    day_dow = dow[dstart]
    wear_min = np.bincount(did, weights=wear.astype(float), minlength=nday)
    # valid day: 10+ wear hours (Physical Activity p1), or 8 h under learned_valid_day_hours=eight_hours
    valid = wear_min >= min_wear
    # per-minute intensity thresholds (Statistical Analyses p1; settled: moderate band excludes vigorous)
    modc = mod_by.reindex(useq).to_numpy(dtype=float)[pid]
    vigc = vig_by.reindex(useq).to_numpy(dtype=float)[pid]
    c = np.where(wear, cnt0, -1.0)
    ineq = choices['threshold_inequality']
    if ineq == 'inclusive_lower':
        mv = c >= modc
        vg = c >= vigc
    elif ineq == 'strict_above':
        mv = c > modc
        vg = c > vigc
    else:
        raise ValueError('unknown threshold_inequality')
    mv &= wear
    vg &= wear & mv
    md = mv & ~vg
    vday = valid.astype(float)
    nvalid = np.bincount(day_pid, weights=vday, minlength=npers)
    opt = choices['per_person_daily_average']
    if opt not in ALLOWED['per_person_daily_average']:
        raise ValueError('unknown per_person_daily_average')
    out = {'SEQN': useq, 'nvalid': nvalid, 'bad': bad.astype(float)}
    with np.errstate(divide='ignore', invalid='ignore'):
        for name, flag in (('mod', md), ('vig', vg), ('mvpa', mv)):
            dx = np.bincount(did, weights=flag.astype(float), minlength=nday)
            if opt == 'mean_valid_days':
                val = np.bincount(day_pid, weights=dx * vday, minlength=npers) / nvalid
            elif opt == 'mean_all_days':
                anyw = (wear_min > 0).astype(float)
                val = (np.bincount(day_pid, weights=dx * anyw, minlength=npers)
                       / np.bincount(day_pid, weights=anyw, minlength=npers))
            else:
                # (5*weekday mean + 2*weekend mean)/7 over valid days; PAXDAY 1=Sunday, 7=Saturday
                wk = np.isin(day_dow, [1, 7]).astype(float)
                vwe = vday * wk
                vwd = vday * (1.0 - wk)
                nwe = np.bincount(day_pid, weights=vwe, minlength=npers)
                nwd = np.bincount(day_pid, weights=vwd, minlength=npers)
                mwe = np.bincount(day_pid, weights=dx * vwe, minlength=npers) / nwe
                mwd = np.bincount(day_pid, weights=dx * vwd, minlength=npers) / nwd
                val = np.where((nwe > 0) & (nwd > 0), (5.0 * mwd + 2.0 * mwe) / 7.0,
                               np.where(nwd > 0, mwd, mwe))
            out[name] = val
    return pd.DataFrame(out)


def _bmi_p5(tables, sex, agemos):
    # 5th percentile of 2000 CDC BMI-for-age (Anthropometrics p1)
    z = -1.6448536
    lms = tables.get('CDC_BMIAGE') if hasattr(tables, 'get') else None
    if lms is not None and set(['Sex', 'Agemos', 'L', 'M', 'S']).issubset(set(lms.columns)):
        out = np.full(len(sex), np.nan)
        for s in (1, 2):
            t = lms[pd.to_numeric(lms['Sex'], errors='coerce') == s].sort_values('Agemos')
            a = t['Agemos'].to_numpy(dtype=float)
            L = np.interp(agemos, a, t['L'].to_numpy(dtype=float))
            M = np.interp(agemos, a, t['M'].to_numpy(dtype=float))
            S = np.interp(agemos, a, t['S'].to_numpy(dtype=float))
            p = M * (1.0 + L * S * z) ** (1.0 / L)
            out = np.where(sex == s, p, out)
        return out
    yrs = agemos / 12.0
    return np.where(sex == 1, np.interp(yrs, P5_AGES, P5_BOYS),
                    np.where(sex == 2, np.interp(yrs, P5_AGES, P5_GIRLS), np.nan))


def _wlogit(X, y, w, iters=100):
    w = w / w.mean()
    b = np.zeros(X.shape[1])
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(X @ b)))
        g = X.T @ (w * (y - p))
        H = X.T @ (X * (w * p * (1.0 - p))[:, None])
        step = np.linalg.solve(H + 1e-10 * np.eye(X.shape[1]), g)
        b = b + step
        if np.max(np.abs(step)) < 1e-9:
            break
    return 1.0 / (1.0 + np.exp(-(X @ b)))


def _make_fn(y, gcode, G, target, pir, idx, structure, margin):
    # Statistical Analyses p1: means adjusted for categorized PIR, as a weighted regression written as fn(weights)
    ok = ~np.isnan(y)
    y0 = np.where(ok, y, 0.0)
    okf = ok.astype(float)
    ing = gcode == target
    X = None
    if structure == 'single_cell_model_common_pir':
        # one model: cell indicators + 4 PIR dummies (ref <100%), common PIR effect
        X = np.hstack([np.eye(G)[gcode], np.eye(5)[pir][:, 1:]])
    elif structure not in ('domain_models', 'full_interaction_pir'):
        raise ValueError('unknown model_structure')
    if margin not in ALLOWED['adjusted_mean_margin']:
        raise ValueError('unknown adjusted_mean_margin')

    def fn(w_full):
        w = np.asarray(w_full, dtype=float)[idx] * okf
        if X is not None:
            sw = np.sqrt(np.clip(w, 0.0, None))
            beta = np.linalg.lstsq(X * sw[:, None], y0 * sw, rcond=None)[0]
            pred = beta[target] + np.r_[0.0, beta[G:]]
        else:
            # domain_models (minutes ~ PIR within the domain) and full_interaction_pir (cell x PIR)
            # are both saturated in cell x PIR: predictions = weighted cell x PIR means.
            # An empty PIR category in a cell falls back to the cell mean (PIR effect dropped).
            wg = w * ing
            tw = np.bincount(pir, weights=wg, minlength=5)
            sy = np.bincount(pir, weights=wg * y0, minlength=5)
            gm = sy.sum() / tw.sum()
            pred = np.where(tw > 0, sy / np.where(tw > 0, tw, 1.0), gm)
        if margin == 'predictive_margin_pooled':
            # everyone set to the target cell, averaged over the pooled analytic PIR distribution
            s = np.bincount(pir, weights=w, minlength=5)
        elif margin == 'at_mean_dummies':
            # prediction at the pooled weighted mean of the PIR indicators (linear model)
            s = np.bincount(pir, weights=w, minlength=5)
        elif margin == 'lsmeans_equal':
            s = np.ones(5)
        else:
            s = np.bincount(pir, weights=w * ing, minlength=5)
        s = s / s.sum()
        return float(np.dot(pred, s))
    return fn, int(ing.sum())


def analyze(tables, tk, choices):
    _validate(choices)
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        return _run(tables, tk, choices)


def _run(tables, tk, choices):
    # ---- Demographics: stack 2003-04 and 2005-06 (Sample p2: cycles pooled)
    cols = ['SEQN', 'RIDSTATR', 'RIAGENDR', 'RIDAGEYR', 'RIDAGEEX', 'RIDRETH1', 'INDFMPIR',
            'WTMEC2YR', 'SDMVSTRA', 'SDMVPSU']
    parts = []
    for nm in ('DEMO_C', 'DEMO_D'):
        d = tables[nm]
        parts.append(pd.DataFrame({c: (pd.to_numeric(d[c], errors='coerce') if c in d.columns else np.nan)
                                   for c in cols}))
    demo = pd.concat(parts, ignore_index=True).drop_duplicates('SEQN').reset_index(drop=True)
    n = len(demo)
    seqn = demo['SEQN'].to_numpy(dtype=float).astype(np.int64)
    sex = demo['RIAGENDR'].to_numpy(dtype=float)
    race = demo['RIDRETH1'].to_numpy(dtype=float)
    age_scr = demo['RIDAGEYR'].to_numpy(dtype=float)
    age_ex_mo = demo['RIDAGEEX'].to_numpy(dtype=float)
    pir = demo['INDFMPIR'].to_numpy(dtype=float)
    wmec = demo['WTMEC2YR'].to_numpy(dtype=float)
    # Demographics p1: age = time between birth and exam -> completed years from exam months
    age_yr = np.where(np.isnan(age_ex_mo), age_scr, np.floor(age_ex_mo / 12.0))
    examined = demo['RIDSTATR'].to_numpy(dtype=float) == 2
    in_race = np.isin(race, [1, 3, 4])  # settled: NHW, NHB, MA only (Table 1 r3)
    base_w = np.where(np.isnan(wmec), 0.0, wmec) / 2.0  # Statistical Analyses p1: combine two cycles
    base = examined & (age_yr >= 6) & (age_yr <= 19) & in_race & (base_w > 0)

    # ---- Intensity cut points per person (Physical Activity p1; age_in_cutpoint choice)
    aic = choices['age_in_cutpoint']
    if aic == 'integer_exam_age':
        age_cut = age_yr
    elif aic == 'decimal_exam_age':
        age_cut = np.where(np.isnan(age_ex_mo), age_scr, age_ex_mo / 12.0)
    elif aic == 'screening_age':
        age_cut = age_scr
    else:
        raise ValueError('unknown age_in_cutpoint')
    modc, vigc = _cutpoints(age_yr, age_cut, choices)
    mod_by = pd.Series(modc[base], index=seqn[base])
    vig_by = pd.Series(vigc[base], index=seqn[base])

    # ---- Accelerometer reduction (Physical Activity p1; Statistical Analyses p1)
    lv = choices['learned_valid_day_hours']
    if lv == 'eight_hours':
        min_wear = 480.0
    elif lv == 'as_in_paper':
        min_wear = 600.0  # 10+ hours of wear
    else:
        raise ValueError('unknown learned_valid_day_hours')
    summ = []
    for nm in ('PAXRAW_C', 'PAXRAW_D'):
        if nm in tables:
            s = _accel_summary(tables[nm], mod_by, vig_by, choices, tk, min_wear)
            if s is not None:
                summ.append(s)
    acc = pd.concat(summ, ignore_index=True).drop_duplicates('SEQN').set_index('SEQN')
    acc_r = acc.reindex(seqn)
    nvalid = acc_r['nvalid'].to_numpy(dtype=float)
    bad = acc_r['bad'].to_numpy(dtype=float)
    accel_ok = (nvalid >= 4) & (bad == 0)  # Physical Activity p1: 4+ valid days

    # ---- Anthropometrics (Anthropometrics p1)
    bparts = []
    for nm in ('BMX_C', 'BMX_D'):
        if nm in tables:
            b = tables[nm]
            bparts.append(pd.DataFrame({c: (pd.to_numeric(b[c], errors='coerce') if c in b.columns else np.nan)
                                        for c in ('SEQN', 'BMXBMI', 'BMXWT', 'BMXHT')}))
    bmx = pd.concat(bparts, ignore_index=True).dropna(subset=['SEQN'])
    bmx['SEQN'] = bmx['SEQN'].astype(np.int64)
    bmx = bmx.drop_duplicates('SEQN').set_index('SEQN').reindex(seqn)
    bmi = bmx['BMXBMI'].to_numpy(dtype=float)
    wt = bmx['BMXWT'].to_numpy(dtype=float)
    ht = bmx['BMXHT'].to_numpy(dtype=float)
    bmi = np.where(np.isnan(bmi), wt / (ht / 100.0) ** 2, bmi)
    agemos_bmi = np.where(np.isnan(age_ex_mo), age_scr * 12.0 + 6.0, age_ex_mo + 0.5)
    p5 = _bmi_p5(tables, sex, agemos_bmi)

    # ---- Analytic sample (General Results p1; settled complete-case rules)
    demo_ok = np.isin(sex, [1, 2]) & in_race & ~np.isnan(pir)
    anth_ok = ~np.isnan(bmi)
    not_under = bmi >= p5  # settled: exclude BMI < 5th percentile
    analytic = base & accel_ok & demo_ok & anth_ok & not_under

    # PIR categories (settled, Table 8 r12): <1, 1-<2, 2-<3, 3-<4, >=4
    pircat = np.select([pir < 1, pir < 2, pir < 3, pir < 4, pir >= 4], [0, 1, 2, 3, 4], default=-1)
    # Age groups (settled): 6-11, 12-15, 16-19
    agegrp = np.select([(age_yr >= 6) & (age_yr <= 11), (age_yr >= 12) & (age_yr <= 15),
                        (age_yr >= 16) & (age_yr <= 19)], [0, 1, 2], default=-1)

    # ---- Weights (Statistical Analyses p1; accel_reweighting choice)
    rw = choices['accel_reweighting']
    w = np.zeros(n)
    if rw == 'halved_mec_only':
        w[analytic] = base_w[analytic]
    elif rw == 'poststrat_age_sex_race':
        cell = np.where(base, agegrp * 100 + np.nan_to_num(sex) * 10 + np.nan_to_num(race), -1)
        for cv in np.unique(cell[analytic]):
            inb = base & (cell == cv)
            ina = analytic & (cell == cv)
            T = base_w[inb].sum()
            S = base_w[ina].sum()
            w[ina] = base_w[ina] * T / S
    elif rw == 'inverse_prob_logistic':
        bi = np.flatnonzero(base)
        X = np.column_stack([np.ones(bi.size), agegrp[bi] == 1, agegrp[bi] == 2, sex[bi] == 2,
                             race[bi] == 4, race[bi] == 1]).astype(float)
        yb = analytic[bi].astype(float)
        p = _wlogit(X, yb, base_w[bi])
        w[bi] = np.where(yb == 1, base_w[bi] / p, 0.0)
    else:
        raise ValueError('unknown accel_reweighting')

    # ---- Design on all stacked rows (weights 0 outside the analytic sample); 30 strata x 2 PSUs
    D = tk.Design(w, demo['SDMVSTRA'].to_numpy(dtype=float), demo['SDMVPSU'].to_numpy(dtype=float))

    idx = np.flatnonzero(analytic)
    pir_a = pircat[idx].astype(int)
    race_a = race[idx]
    ri = np.select([race_a == 3, race_a == 4, race_a == 1], [0, 1, 2], default=0)
    ai = agegrp[idx].astype(int)
    si = (sex[idx] == 2).astype(int)
    factors = {
        'race_age': (ri * 3 + ai, 9),
        'age': (ai, 3),
        'race_sex': (ri * 2 + si, 6),
        'race': (ri, 3),
        'sex': (si, 2),
        'all': (np.zeros(idx.size, dtype=int), 1),
    }
    outcomes = {o: acc_r[o].to_numpy(dtype=float)[idx] for o in ('mod', 'vig', 'mvpa')}

    races = [('nhw', 0), ('nhb', 1), ('ma', 2)]
    ages = [('age6_11', 0), ('age12_15', 1), ('age16_19', 2)]
    sexes = [('male', 0), ('female', 1)]
    specs = []
    for rn, r in races:
        for an, a in ages:
            specs.append((rn + '_' + an, 'race_age', r * 3 + a))   # Table 4 cells
        for sn, s in sexes:
            specs.append((rn + '_' + sn, 'race_sex', r * 2 + s))   # Table 5 cells
        specs.append((rn + '_bothsex', 'race', r))
    for an, a in ages:
        specs.append(('allre_' + an, 'age', a))
    for sn, s in sexes:
        specs.append(('allre_' + sn, 'sex', s))
    specs.append(('allre_bothsex', 'all', 0))

    structure = choices['model_structure']
    margin = choices['adjusted_mean_margin']
    results = {}
    for o in ('mod', 'vig', 'mvpa'):
        y = outcomes[o]
        for suffix, fac, tgt in specs:
            gcode, G = factors[fac]
            fn, n_g = _make_fn(y, gcode, G, tgt, pir_a, idx, structure, margin)
            est, se = D.estimate(fn, mask=analytic)
            lo, hi = D.ci(est, se)
            results[o + '_minday_' + suffix] = {'value': float(est), 'ci_low': float(lo),
                                                 'ci_high': float(hi), 'n': n_g}
    return results
