import numpy as np
import pandas as pd

# Allowed options for every open choice (task spec: open_choices)
CHOICES = {
    'poststratification_of_weights': ('poststratify_to_mec_totals', 'poststratify_to_census_totals', 'no_poststratification'),
    'daily_mims_variable': ('paxmtsd_day_total', 'sum_valid_minutes', 'sum_wake_wear_minutes'),
    'valid_day_variables': ('paxvmd_nonwear_only', 'paxvmd_nonwear_plus_unknown', 'total_minutes'),
    'walking_equipment_exclusion': ('pfq054_yes_only', 'pfq054_yes_or_unknown'),
    'weekend_day_definition': ('sat_sun_calendar', 'fri_sat_sun'),
    'pregnancy_exclusion_rule': ('exclude_positive_only', 'exclude_positive_and_unknown'),
}


def _stack(tables, base):
    # Stack 2011-2012 (_G) and 2013-2014 (_H) cycles (data documentation)
    parts = [tables[base + s] for s in ('_G', '_H') if base + s in tables]
    if not parts:
        raise KeyError('required table not supplied: ' + base + '_G/_H')
    return pd.concat(parts, ignore_index=True, sort=False)


def _num(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')
        else:
            df[c] = np.nan
    return df


def _day_mims(tables, day, choice):
    # [Data analysis p2] 'daily MIMS-units'; open choice daily_mims_variable
    if choice == 'paxmtsd_day_total':
        return pd.to_numeric(day['PAXMTSD'], errors='coerce')
    # minute-level options need the PAXMIN files (not part of the default inputs)
    minute = _num(_stack(tables, 'PAXMIN').copy(), ['SEQN', 'PAXDAYM', 'PAXMTSM', 'PAXQFM', 'PAXPREDM'])
    keep = minute['PAXMTSM'] >= 0  # drops -0.01 invalid codes
    if choice == 'sum_valid_minutes':
        keep = keep & (minute['PAXQFM'] == 0)
    else:  # sum_wake_wear_minutes: PAXPREDM 1 = wake wear
        keep = keep & (minute['PAXPREDM'] == 1)
    minute['v'] = minute['PAXMTSM'].where(keep, 0.0)
    s = minute.groupby(['SEQN', 'PAXDAYM'])['v'].sum()
    key = pd.MultiIndex.from_arrays([day['SEQN'].to_numpy(), day['PAXDAYD'].to_numpy()])
    return pd.Series(s.reindex(key).to_numpy(), index=day.index)


def analyze(tables, tk, choices):
    # ---- validate choices ----
    for k, opts in CHOICES.items():
        if k not in choices or choices[k] not in opts:
            raise ValueError('unknown value for choice %s: %r' % (k, choices.get(k)))

    # ---- person-level files ----
    demo = _num(_stack(tables, 'DEMO').copy(), ['SEQN', 'RIDSTATR', 'RIAGENDR', 'RIDAGEYR', 'RIDRETH3', 'RIDEXPRG',
                                                 'DMDEDUC2', 'DMDMARTL', 'INDFMPIR', 'WTMEC2YR', 'SDMVSTRA', 'SDMVPSU'])
    bmx = _num(_stack(tables, 'BMX').copy(), ['SEQN', 'BMXBMI'])[['SEQN', 'BMXBMI']]
    pfq = _num(_stack(tables, 'PFQ').copy(), ['SEQN', 'PFQ054'])[['SEQN', 'PFQ054']]
    hd = _num(_stack(tables, 'PAXHD').copy(), ['SEQN', 'PAXSTS', 'PAXHAND'])[['SEQN', 'PAXSTS', 'PAXHAND']]
    df = demo.merge(bmx, on='SEQN', how='left').merge(pfq, on='SEQN', how='left').merge(hd, on='SEQN', how='left')

    # ---- day-level file ----
    day = _num(_stack(tables, 'PAXDAY').copy(), ['SEQN', 'PAXDAYD', 'PAXDAYWD', 'PAXTMD', 'PAXVMD', 'PAXMTSD',
                                                 'PAXSWMD', 'PAXNWMD', 'PAXUMD'])
    # [Study population p1] first and ninth days not used
    day = day[(day['PAXDAYD'] >= 2) & (day['PAXDAYD'] <= 8)].copy()

    # [Study population p1] valid day: >=1380 valid min, <72 min non-wear, <17 h (1020 min) sleep wear
    vd = choices['valid_day_variables']
    sleep_ok = day['PAXSWMD'] < 1020
    if vd == 'paxvmd_nonwear_only':
        valid = (day['PAXVMD'] >= 1380) & (day['PAXNWMD'] < 72) & sleep_ok
    elif vd == 'paxvmd_nonwear_plus_unknown':
        valid = (day['PAXVMD'] >= 1380) & ((day['PAXNWMD'] + day['PAXUMD'].fillna(0)) < 72) & sleep_ok
    else:  # total_minutes
        valid = (day['PAXTMD'] >= 1380) & (day['PAXNWMD'] < 72) & sleep_ok
    day['mims'] = _day_mims(tables, day, choices['daily_mims_variable'])
    day = day[valid.fillna(False) & day['mims'].notna()].copy()

    # Weekend definition (open choice weekend_day_definition)
    if choices['weekend_day_definition'] == 'sat_sun_calendar':
        wkend_codes = [1, 7]
        wkday_codes = [2, 3, 4, 5, 6]
    else:
        wkend_codes = [1, 6, 7]
        wkday_codes = [2, 3, 4, 5]
    is_we = day['PAXDAYWD'].isin(wkend_codes)
    is_wd = day['PAXDAYWD'].isin(wkday_codes)
    # [Data analysis p2] person-level averages over valid weekdays / weekend days
    wd = day[is_wd].groupby('SEQN')['mims'].agg(['count', 'mean']).rename(columns={'count': 'n_wd', 'mean': 'mims_wd'})
    we = day[is_we].groupby('SEQN')['mims'].agg(['count', 'mean']).rename(columns={'count': 'n_we', 'mean': 'mims_we'})
    df = df.merge(wd, left_on='SEQN', right_index=True, how='left').merge(we, left_on='SEQN', right_index=True, how='left')
    df['n_wd'] = df['n_wd'].fillna(0)
    df['n_we'] = df['n_we'].fillna(0)
    df['mims_diff'] = df['mims_wd'] - df['mims_we']  # settled: person-level weekday minus weekend

    # ---- analytic sample ----
    exam = (df['RIDSTATR'] == 2) & (df['WTMEC2YR'] > 0)
    adult = df['RIDAGEYR'] >= 20  # [Measures p1] adults >=20
    pam = df['PAXSTS'] == 1  # PAM data available
    hand = df['PAXHAND'] == 1  # settled: non-dominant wrist only
    days_ok = (df['n_wd'] >= 3) & (df['n_we'] >= 1)  # settled: >=3 weekdays and >=1 weekend day
    if choices['pregnancy_exclusion_rule'] == 'exclude_positive_only':
        preg = df['RIDEXPRG'] == 1
    else:
        preg = df['RIDEXPRG'].isin([1, 3])
    if choices['walking_equipment_exclusion'] == 'pfq054_yes_only':
        walk = df['PFQ054'] == 1
    else:
        walk = df['PFQ054'].isin([1, 7, 9])
    analytic = (exam & adult & pam & hand & days_ok & ~preg & ~walk).to_numpy()

    # ---- covariates ----
    age = df['RIDAGEYR']
    agegrp = np.select([(age >= 20) & (age <= 39), (age >= 40) & (age <= 59), age >= 60], [1, 2, 3], default=0)
    r3 = df['RIDRETH3']
    eth = np.select([r3.isin([1, 2]), r3 == 3, r3.isin([4, 7]), r3 == 6], [1, 2, 3, 4], default=0)  # settled ethnicity
    gender = df['RIAGENDR'].fillna(0).to_numpy()

    # ---- weights [Data analysis p1]: WTMEC2YR/2, then post-stratification (open choice) ----
    w0 = (df['WTMEC2YR'] / 2.0).to_numpy(dtype=float)
    w = w0.copy()
    cell = agegrp * 100 + gender * 10 + eth
    cell_ok = (agegrp > 0) & (gender > 0) & (eth > 0)
    ps = choices['poststratification_of_weights']
    if ps != 'no_poststratification':
        cur = pd.Series(w0[analytic & cell_ok]).groupby(cell[analytic & cell_ok]).sum()
        if ps == 'poststratify_to_mec_totals':
            base = exam.to_numpy() & adult.to_numpy() & cell_ok
            target = pd.Series(w0[base]).groupby(cell[base]).sum()
        else:
            # external Census/ACS control totals must be supplied as table CENSUS_TOTALS
            # with columns agegrp (1-3), gender (1-2), eth (1-4), total
            if 'CENSUS_TOTALS' not in tables:
                raise KeyError('poststratify_to_census_totals needs a CENSUS_TOTALS table of external control totals')
            ct = tables['CENSUS_TOTALS']
            target = pd.Series(ct['total'].to_numpy(dtype=float),
                               index=(ct['agegrp'] * 100 + ct['gender'] * 10 + ct['eth']).to_numpy())
        factor = (target / cur).reindex(cell).to_numpy()
        adj = analytic & cell_ok & np.isfinite(factor)
        w[adj] = w0[adj] * factor[adj]

    # ---- design over all MEC-examined persons; domains via masks ----
    ex = exam.to_numpy()
    D = tk.Design(w[ex], df['SDMVSTRA'].to_numpy()[ex], df['SDMVPSU'].to_numpy()[ex])
    A = analytic[ex]

    def arr(col):
        x = df[col].to_numpy(dtype=float)[ex].copy()
        x[~A] = np.nan
        return x

    ys = {'wkday': arr('mims_wd'), 'wkend': arr('mims_we'), 'diff': arr('mims_diff')}
    fns = {k: tk.w_mean(v) for k, v in ys.items()}

    # subgroup definitions [Measures p1-p2], settled codings
    sx = lambda a: np.asarray(a)[ex]
    mar = df['DMDMARTL']
    edu = df['DMDEDUC2']
    pir = df['INDFMPIR']
    bmi = df['BMXBMI']
    groups = {
        'total': np.ones(ex.sum(), dtype=bool),
        'age20_39': sx(agegrp == 1), 'age40_59': sx(agegrp == 2), 'age60plus': sx(agegrp == 3),
        'male': sx(gender == 1), 'female': sx(gender == 2),
        'not_in_relationship': sx(mar.isin([2, 3, 4, 5])), 'in_relationship': sx(mar.isin([1, 6])),
        'nh_white': sx(eth == 2), 'nh_black_other': sx(eth == 3), 'nh_asian': sx(eth == 4), 'hispanic': sx(eth == 1),
        'edu_hs_or_below': sx(edu.isin([1, 2, 3])), 'edu_above_hs': sx(edu.isin([4, 5])),
        'pir_low': sx(pir <= 1.3), 'pir_middle': sx((pir > 1.3) & (pir <= 3.5)), 'pir_high': sx(pir > 3.5),
        'not_owob': sx(bmi < 25), 'owob': sx(bmi >= 25),
    }
    names = {'wkday': 'mims_wkday_mean_', 'wkend': 'mims_wkend_mean_', 'diff': 'mims_diff_wkday_wkend_'}

    out = {}
    for g, gm in groups.items():
        dom = A & np.asarray(gm, dtype=bool)
        for k in ('wkday', 'wkend', 'diff'):
            est, se = D.estimate(fns[k], mask=dom)
            lo, hi = D.ci(est, se)
            n = int(np.sum(dom & ~np.isnan(ys[k])))
            out[names[k] + g] = {'value': float(est), 'ci_low': float(lo), 'ci_high': float(hi), 'n': n}
    return out
