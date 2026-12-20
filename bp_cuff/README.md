# Module 3: automated upper-arm cuff vs mercury sphygmomanometer (prototype v0.1)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

**Why this module.** Home blood-pressure cuffs are automated oscillometric devices. Before a home cuff reading enters a CKM model, it should be known how close it is to a reference reading, and whether the gap is the same in every group. NHANES 2017-2018 measured the same adults with both methods, in random order. The data are public.

**Sources.**
- Ostchega Y et al., Differences in Hypertension and Stage II Hypertension by Demographic and Risk Factors, Obtained by Two Different Protocols in US Adults: NHANES 2017-2018. Am J Hypertens 2022;35(7):619-626 (PMID 35333925; PMC9745726; doi 10.1093/ajh/hpac042). Prevalence of hypertension and stage 2 hypertension by protocol; person-level agreement (sensitivity, specificity, kappa) by sex, age, race and Hispanic origin, income, education, healthcare visits, BMI and diabetes (Table 3).
- Ostchega Y et al., Comparing Blood Pressure Values Obtained by Two Different Protocols: NHANES 2017-2018. NCHS Vital and Health Statistics, Series 2, No. 187, 2021 (PMID 34125665). Mean differences between protocols by sex, age, race and Hispanic origin and cuff size (Tables C and D).

Devices in the source: Omron HEM-907XL (automated, health technician) and a mercury sphygmomanometer (physician), 3 readings each.

**Evidence.** A reproduction on the source's own public data: real data, but not an independent check (a rerun on data the source did not use). NHANES stopped mercury readings after 2017-2018, and no other open dataset found so far has paired automated and reference readings in a general population. The module still runs checks 1-5; check 5 asks whether the automated cuff's gap is the same across groups, which the source reports only in part.

## Files
| File | Role |
|---|---|
| `source_ir.json` | What the sources report, and where each number was read |
| `bp.py` | Mean of readings, BP categories (2017 ACC/AHA), delete-one-PSU jackknife, age adjustment, kappa, Korn-Graubard CIs; self-test on synthetic data |
| `fetch.py` | Downloads 8 NHANES 2017-2018 files (about 12.3 MB) with a SHA-256 manifest |
| `run.py` | Reproduction, checks 1-4 and check 5; writes `results/reproduction.*`. `--synthetic` tests the pipeline on synthetic people |
| `data_manifest.tsv` | SHA-256 manifest of the 8 NHANES files behind v0.1 (downloaded 2026-12-20) |
| `results/reproduction.txt`, `.json` | Aggregates only; groups under 11 people suppressed |

## Run
```
python -I bp_cuff/bp.py
python -I bp_cuff/run.py --synthetic
python -I bp_cuff/fetch.py <data_dir>/nhanes_2017
python -I bp_cuff/run.py   <data_dir>/nhanes_2017
```

## Result, v0.1 (2026-12-20)
The source's numbers reproduce. NHANES 2017-2018, adults 18+ with readings in both protocols (n = 4,689, as in the source); mean differences on the companion report's sample (n = 4,494 vs 4,477; see known differences).

| | This reproduction | Source |
|---|---|---|
| Hypertension, age adjusted, mercury / automated | 45.1% / 44.5% | 45.1% / 44.5% |
| Ratio automated / mercury | 0.99 (0.94-1.04) | 0.99 (0.94-1.04) |
| Stage 2, age adjusted, mercury / automated | 17.1% / 15.8% | 17.1% / 15.8% |
| Stage 2 ratio, age 60+ | 0.88 (0.79-0.99) | 0.88 (0.78-0.98) |
| Kappa, hypertension | 0.75 (0.71-0.79) | 0.75 (0.71-0.79) |
| Kappa, hypertension, by race and Hispanic origin | 0.72-0.77 | 0.72-0.77 |
| Mean SBP, mercury minus automated (mm Hg) | 1.5 (0.8 to 2.2) | 1.5 (SE 0.31) |
| Mean DBP, mercury minus automated (mm Hg) | -1.3 (-2.2 to -0.4) | -1.3 (SE 0.42) |

Checks 1-4: all pass or consistent. All 36 kappa values in the source's Table 3 overlap this reproduction's. Check 2 flags one person whose mercury diastolic mean is 8 mm Hg; the source kept this person, and so does the module.

## Check 5 result
Mean systolic difference, mercury minus automated cuff (overall +1.5 mm Hg):
- **Gap stated:** extra-large cuff +4.8 (3.6 to 6.0), entirely beyond the 2 mm Hg margin.
- **Insufficient evidence (95% CI crosses the margin):** women +3.0 (2.2 to 3.8) and men 0.0; every BMI group, including BMI 30+ at +3.4; non-Hispanic Asian and other or multiracial adults; adults with diabetes.
- **Consistent (95% CI inside the margin):** every age, income, education and healthcare-visit group; Hispanic, non-Hispanic Black and non-Hispanic White adults; adults without diabetes; adult and large cuffs.
- **Plain reading:** relative to the mercury reference, the automated cuff reads systolic pressure about 5 mm Hg lower with the extra-large cuff, clearly more than in other groups. In women and in people with obesity it reads about 3 mm Hg lower, but the data cannot yet say whether that differs from the overall +1.5 by more than 2 mm Hg. Agreement on who has hypertension stays good (kappa 0.72-0.77) in every race and Hispanic-origin group.
- **What this means for a home-cuff module:** report readings by sex and arm size, and flag extra-large-cuff readings, before they enter a CKM model.
- **Caveat:** the race and Hispanic-origin rows are not adjusted for age and cuff size (the source's are), so they do not separate race from arm size.

## Check 5
Statistic: mean systolic difference, mercury minus automated cuff, in each group (sex, age, race and Hispanic origin, income, education, healthcare visits, BMI, diabetes, cuff size). Margin, set in advance: the overall difference plus or minus 2 mm Hg (2 mm Hg of usual systolic pressure is about 7% in vascular death rates, from a twofold difference per 20 mm Hg; Lewington et al., 2002, PMID 12493255). A group is "consistent" if its 95% CI lies inside the margin, "gap stated" if entirely outside, and "insufficient evidence" if the CI crosses a margin limit or the group has fewer than 30 people (an equivalence test; Schuirmann, 1987, PMID 3450848). The rule changed on 2026-12-20, before this rerun; the earlier rule (95% CI includes the overall value) passed wide intervals as consistent. Groups under 11 people are suppressed.

## Known differences from the source
See `known_differences_in_this_rerun` in `source_ir.json`. In short: jackknife variance instead of Taylor linearization; race groups not adjusted for age and cuff size; a clinic-grade device run by trained staff, not a home cuff used by the participant.
