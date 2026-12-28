import numpy as np
import pandas as pd

# Table 2: r2 - 10-year age bands; 80 = top-coded 80+ (Table 2: footnote)
AGE_BANDS = [('20_29', 20, 29), ('30_39', 30, 39), ('40_49', 40, 49), ('50_59', 50, 59),
             ('60_69', 60, 69), ('70_79', 70, 79), ('80plus', 80, 200)]
SEXES = [('male', 1), ('female', 2)]
# Day-level summary variables in PAXDAY (Physical Activity p3; Table 2 rows)
DAYVARS = {'mims': 'PAXMTSD', 'wakewear': 'PAXWWMD', 'sleepwear': 'PAXSWMD',
           'nonwear': 'PAXNWMD', 'unknown': 'PAXUMD'}

OPTIONS = {
    'sleep_rule_level': ['day_level_strict', 'participant_level_mean', 'day_level_inclusive'],
    'weight_variable': ['mec_weight', 'nonresponse_adjusted', 'unweighted'],
    'weartime_averaging': ['person_mean_then_weighted', 'pooled_person_days'],
    'wrist_exclusion_rule': ['exclude_wrist_equals_dominant_or_missing', 'also_exclude_ambidextrous'],
    'age_variable': ['ridageyr', 'age_at_exam'],
}


def _stack(tables, names):
    # Stack the 2011-2012 (_G) and 2013-2014 (_H) cycles (data documentation)
    frames = [tables[n] for n in names if n in tables]
    return pd.concat(frames, ignore_index=True, sort=False)


def _num(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors='coerce')
    return df


def analyze(tables, tk, choices):
    for k, opts in OPTIONS.items():
        if choices.get(k) not in opts:
            raise ValueError('Unknown value for %s: %r' % (k, choices.get(k)))

    # ---------------- Demographics / design ----------------
    demo = _stack(tables, ['DEMO_G', 'DEMO_H'])
    demo = _num(demo, ['SEQN', 'RIDSTATR', 'RIAGENDR', 'RIDAGEYR', 'RIDEXAGM', 'RIDRETH1',
                       'WTMEC2YR', 'SDMVSTRA', 'SDMVPSU'])
    # Exam participants with a positive MEC weight form the design frame
    demo = demo[(demo['RIDSTATR'] == 2) & (demo['WTMEC2YR'] > 0) &
                demo['SDMVSTRA'].notna() & demo['SDMVPSU'].notna()].copy()
    demo = demo.drop_duplicates('SEQN').reset_index(drop=True)

    # Age variable (open choice age_variable)
    if choices['age_variable'] == 'ridageyr':
        age = demo['RIDAGEYR'].astype(float)
    elif choices['age_variable'] == 'age_at_exam':
        # Age at exam exists publicly only as months for ages 0-19 (RIDEXAGM); adults fall back to RIDAGEYR
        if 'RIDEXAGM' in demo.columns:
            age = np.floor(demo['RIDEXAGM'] / 12.0).where(demo['RIDEXAGM'].notna(), demo['RIDAGEYR']).astype(float)
        else:
            age = demo['RIDAGEYR'].astype(float)
    else:
        raise ValueError('age_variable')
    age = np.minimum(age, 80)  # top-coded at 80 (Statistical Analysis p1)
    demo['AGE'] = age

    # ---------------- Header file: status and wrist ----------------
    hd = _stack(tables, ['PAXHD_G', 'PAXHD_H'])
    hd = _num(hd, ['SEQN', 'PAXSTS', 'PAXHAND']).drop_duplicates('SEQN')
    # Participants p2: exclude dominant-wrist (PAXHAND=2) or unknown/missing placement (9/blank)
    if choices['wrist_exclusion_rule'] == 'exclude_wrist_equals_dominant_or_missing':
        hd['WRIST_OK'] = hd['PAXHAND'] == 1
    elif choices['wrist_exclusion_rule'] == 'also_exclude_ambidextrous':
        # Public files carry no separate handedness item; 'unknown' handedness is PAXHAND=9,
        # already excluded. Ambidextrous cases cannot be identified, so the rule coincides.
        hd['WRIST_OK'] = hd['PAXHAND'] == 1
    else:
        raise ValueError('wrist_exclusion_rule')
    hd['HAS_DATA'] = hd['PAXSTS'] == 1  # returned device with data

    # ---------------- Day file: valid days ----------------
    day = _stack(tables, ['PAXDAY_G', 'PAXDAY_H'])
    day = _num(day, ['SEQN', 'PAXDAYD', 'PAXVMD', 'PAXTMD'] + list(DAYVARS.values()))
    # Physical Activity p3: drop partial days 1 and 9 (only days 2-8)
    base = day['PAXDAYD'].between(2, 8)
    # Settled: 1440 valid (non-flagged) minutes
    base &= day['PAXVMD'] == 1440
    # Participants p2: non-wear < 72 min
    base &= day['PAXNWMD'] < 72
    sr = choices['sleep_rule_level']
    if sr == 'day_level_strict':
        valid = base & (day['PAXSWMD'] < 1020)
    elif sr == 'day_level_inclusive':
        valid = base & (day['PAXSWMD'] <= 1020)
    elif sr == 'participant_level_mean':
        valid = base.copy()
    else:
        raise ValueError('sleep_rule_level')
    vd = day[valid].copy()
    agg = vd.groupby('SEQN').agg(**{('S_' + k): (v, 'sum') for k, v in DAYVARS.items()},
                                 NDAYS=('PAXDAYD', 'count'))
    if sr == 'participant_level_mean':
        # Discussion: drop participants whose mean sleep-wear per valid day exceeds 17 h
        agg = agg[(agg['S_sleepwear'] / agg['NDAYS']) <= 1020]
    agg = agg.reset_index()

    df = demo.merge(hd[['SEQN', 'WRIST_OK', 'HAS_DATA']], on='SEQN', how='left')
    df = df.merge(agg, on='SEQN', how='left')
    df['NDAYS'] = df['NDAYS'].fillna(0)

    # Analytic sample (Table 2 caption): age 20+, device data, non-dominant wrist, >=1 valid day
    analytic = ((df['AGE'] >= 20) & (df['HAS_DATA'] == True) & (df['WRIST_OK'] == True) &
                (df['NDAYS'] >= 1)).to_numpy()

    sex = df['RIAGENDR'].to_numpy()
    agev = df['AGE'].to_numpy()
    band_of = np.full(len(df), '', dtype=object)
    for lab, lo, hi in AGE_BANDS:
        band_of[(agev >= lo) & (agev <= hi)] = lab

    # ---------------- Weights (open choice weight_variable) ----------------
    wbase = (df['WTMEC2YR'] / 2.0).to_numpy(dtype=float)  # 4-year combined MEC weight
    wc = choices['weight_variable']
    if wc == 'mec_weight':
        w = wbase.copy()
    elif wc == 'nonresponse_adjusted':
        # Ratio adjustment within sex x age band x race cells: analytic sample reweighted to
        # represent all PAM-eligible adult examinees (all adults are eligible)
        w = wbase.copy()
        elig = (agev >= 20)
        race = df['RIDRETH1'].to_numpy()
        cell = pd.Series(sex.astype(str)) + '|' + pd.Series(band_of.astype(str)) + '|' + pd.Series(race.astype(str))
        cell = cell.to_numpy()
        for c in np.unique(cell[elig]):
            inc = cell == c
            den = wbase[inc & analytic].sum()
            if den > 0:
                w[inc & analytic] *= wbase[inc & elig].sum() / den
    elif wc == 'unweighted':
        w = np.ones(len(df), dtype=float)
    else:
        raise ValueError('weight_variable')

    D = tk.Design(w, df['SDMVSTRA'].to_numpy(), df['SDMVPSU'].to_numpy())

    nd = np.where(analytic, df['NDAYS'].to_numpy(dtype=float), np.nan)
    sums = {k: np.where(analytic, df['S_' + k].to_numpy(dtype=float), np.nan) for k in DAYVARS}
    pmean = {k: sums[k] / nd for k in DAYVARS}  # person mean over valid days

    wa = choices['weartime_averaging']
    if wa not in OPTIONS['weartime_averaging']:
        raise ValueError('weartime_averaging')

    def _pooled_fn(S, n, m):
        S0 = np.where(m, np.nan_to_num(S), 0.0)
        n0 = np.where(m, np.nan_to_num(n), 0.0)
        def fn(wts):
            wts = np.asarray(wts, dtype=float)
            return float(np.sum(wts * S0) / np.sum(wts * n0))
        return fn

    out = {}

    def _store(eid, fn, m):
        est, se = D.estimate(fn, mask=m)
        lo, hi = (None, None)
        if se is not None and np.isfinite(se):
            lo, hi = D.ci(est, se)
            lo, hi = float(lo), float(hi)
        out[eid] = {'value': float(est), 'ci_low': lo, 'ci_high': hi, 'n': int(m.sum())}

    for sname, scode in SEXES:
        for lab, lo_, hi_ in AGE_BANDS:
            m = analytic & (sex == scode) & (band_of == lab)
            if m.sum() == 0:
                continue
            # MIMS: daily sum averaged over valid days, then weighted mean (Abstract p2, settled)
            _store('mims_mean_%s_%s' % (sname, lab), tk.w_mean(pmean['mims']), m)
            # Wear-time categories (Physical Activity p3; open choice weartime_averaging)
            for k in ['wakewear', 'nonwear', 'sleepwear', 'unknown']:
                eid = '%s_mean_%s_%s' % (k, sname, lab)
                if wa == 'person_mean_then_weighted':
                    _store(eid, tk.w_mean(pmean[k]), m)
                else:
                    _store(eid, _pooled_fn(sums[k], nd, m), m)
            # Valid days per participant (Table 2: r11)
            _store('validdays_mean_%s_%s' % (sname, lab), tk.w_mean(nd), m)

    return out
