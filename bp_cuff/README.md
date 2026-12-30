# Module 7: automated upper-arm cuff vs mercury sphygmomanometer (v0.4.1, complete, reproduction only)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code: claude-opus-5-5 for v0.1, claude-opus-5-6 for v0.2 and v0.3); Uri Kartoun reviews.

**Start here:** `report/module7_report.pdf`, two pages.

**Complete, not validated.** Every part of a finished module exists and is made by one command (`build_module.py`; the list is in `module.json`). In open data on another device and other people (247 clinic patients; OSC-AUS-BPM, doi:10.5281/zenodo.20627164), none of its five main findings held: three were contradicted, two undecided. So they hold for this device and this survey only, and nothing here says how a home cuff performs (one home cuff is checked in `../open_cuffs`). Rules, and what did not go by them: `complete_module_protocol.md`. Version 0.3 corrects an error: see "By the automated device's own cuff".

**Why this module.** Home blood-pressure cuffs are automated oscillometric devices. Before a home cuff reading enters a CKM model, it should be known how close it is to a reference reading, and whether the gap is the same in every group. NHANES 2017-2018 measured the same adults with both methods, in random order. The data are public.

**Sources.**
- Ostchega Y et al., Differences in Hypertension and Stage II Hypertension by Demographic and Risk Factors, Obtained by Two Different Protocols in US Adults: NHANES 2017-2018. Am J Hypertens 2022;35(7):619-626 (PMID 35333925; PMC9745726; doi 10.1093/ajh/hpac042). Prevalence of hypertension and stage 2 hypertension by protocol; person-level agreement (sensitivity, specificity, kappa) by sex, age, race and Hispanic origin, income, education, healthcare visits, BMI and diabetes (Table 3).
- Ostchega Y et al., Comparing Blood Pressure Values Obtained by Two Different Protocols: NHANES 2017-2018. NCHS Vital and Health Statistics, Series 2, No. 187, 2021 (PMID 34125665). Mean differences between protocols by sex, age, race and Hispanic origin and cuff size (Tables C and D).

Devices in the source: Omron HEM-907XL (automated, health technician) and a mercury sphygmomanometer (physician), 3 readings each.

**Evidence.** A reproduction on the source's own public data: real data, but not an independent check (a rerun on data the source did not use). NHANES stopped mercury readings after 2017-2018, and no other open dataset found so far has paired automated and mercury readings in a general population. The module still runs checks 1-5; check 5 asks whether the automated cuff's gap is the same across groups, which the source reports only in part.

## Files
| File | Role |
|---|---|
| `source_ir.json` | What the sources report, and where each number was read |
| `bp.py` | Mean of readings, BP categories (2017 ACC/AHA), delete-one-PSU jackknife, age adjustment, kappa, Korn-Graubard CIs; self-test on synthetic data |
| `fetch.py` | Downloads 8 NHANES 2017-2018 files (about 12.3 MB) with a SHA-256 manifest |
| `run.py` | Reproduction, checks 1-4 and check 5; writes `results/reproduction.*`. `--synthetic` tests the pipeline on synthetic people |
| `build_module.py` | Makes everything below with one command and stops if a part is missing or a condition set in advance fails |
| `companion.py` | Synthetic people, scenarios, and `run_companion(...)`, a function other code can call |
| `automated_cuff.py` | The error by the automated device's own cuff size, and who is measured with it |
| `message_test.py` | The message for readings just under the limit, and its test on the real data |
| `fhir_export.py` | FHIR R4: six synthetic people, and the real result as a MeasureReport |
| `make_docs.py` | Report, figure, datasheet, data dictionary |
| `inputs.json` | Aggregates the papers do not report, measured in the public files; no cell under 30 people |
| `synthetic/` | **Synthetic** people, data dictionary, datasheet |
| `results/virtual_cohort.json`, `scenarios.json`, `automated_cuff.json`, `message_test.json` | Scores of the synthetic people, stress tests, error by automated cuff, test of the message |
| `fhir/` | The export, its definitions, and the validator's result (0 errors) |
| `report/` | The report (PDF and HTML) |
| `module.json` | Parts with checksums, release rule, record of model use |
| `data_manifest.tsv` | SHA-256 manifest of the 8 NHANES files behind v0.1 (downloaded 2026-12-20) |
| `results/reproduction.txt`, `.json` | Aggregates only; groups under 11 people suppressed |

## Run
```
python -I bp_cuff/bp.py
python -I bp_cuff/run.py --synthetic
python -I bp_cuff/fetch.py <data_dir>/nhanes_2017
python -I bp_cuff/run.py   <data_dir>/nhanes_2017
python -I bp_cuff/build_module.py <data_dir>/nhanes_2017 --java <java> --validator <validator_cli.jar>
python -I bp_cuff/companion.py --set readings=1 --set margin=3
python -I bp_cuff/test_module.py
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

> **Correction, 2026-12-29.** Up to version 0.3 each group was compared with the overall average as if that average were exact. The labels now come from the interval of the difference between the group and everybody else: 14 consistent, 4 gap stated, 9 insufficient evidence, instead of 18, 1 and 8. Found by an outside AI review and made after the results were known; margins, estimates and the second label (distance from the reference) did not change. Old and new, label by label: `../label_audit/README.md`; the earlier label is kept in the results as `label_before_correction`.

Mean systolic difference, mercury minus automated cuff (overall +1.5 mm Hg, 0.8 to 2.2), and how much it differs from everybody else:
- **Gap stated:** women +3.0 against men 0.0, a difference of 3.0 (2.2 to 3.8), which gives both a gap; BMI 30 or more, 3.4 more than below it (2.2 to 4.6); extra-large mercury cuff, 4.1 more than with the others (3.0 to 5.3). When all the labels are looked at together, only the extra-large cuff stays a gap.
- **Insufficient evidence (the interval of the difference crosses the margin):** non-Hispanic Asian, non-Hispanic Black and other or multiracial adults; four or more healthcare visits; BMI under 25 and 25-29.9; both diabetes groups; the large mercury cuff.
- **Consistent (the interval lies inside the margin):** the other 14 groups, among them every age, income and education group, and Hispanic and non-Hispanic White adults.
- **Plain reading:** relative to the mercury reference, the automated cuff reads systolic pressure about 5 mm Hg lower in people whose mercury cuff was extra-large, clearly more than in other groups (11 where its own cuff was; see below). In women and in people with obesity it reads about 3 mm Hg lower than mercury, and more than 2 mm Hg lower than in men or in people without obesity. Agreement on who has hypertension stays good (kappa 0.72-0.77) in every race and Hispanic-origin group.
- **What this means for a home-cuff module:** report readings by sex and arm size, and flag readings taken with an extra-large cuff, before they enter a CKM model.
- **Caveat:** the race and Hispanic-origin rows are not adjusted for age and cuff size (the source's are), so they do not separate race from arm size.

## Check 5
Statistic: mean systolic difference, mercury minus automated cuff, in each group (sex, age, race and Hispanic origin, income, education, healthcare visits, BMI, diabetes, mercury cuff size). Each group is compared with everybody else in the same grouping. Margin for that difference: 2 mm Hg (2 mm Hg of usual systolic pressure is about 7% in vascular death rates, from a twofold difference per 20 mm Hg; Lewington et al., 2002, PMID 12493255). A group is "consistent" if the 95% CI of the difference lies inside the margin, "gap stated" if entirely outside, and "insufficient evidence" if the CI crosses a margin limit or there are fewer than 30 people on one side (an equivalence test; Schuirmann, 1987, PMID 3450848). The margin was chosen on 2026-12-20, after the first group results of this module were known, and has not changed since; what is compared was corrected on 2026-12-29 (see above). The rule replaced a rule (95% CI includes the overall value) that passed wide intervals as consistent. Groups under 11 people are suppressed.

## Second label: distance from the reference (added 2026-12-23)
Check 5 compares a group with everybody else, so a cuff that is wrong by the same amount for everyone would pass. A second label asks whether the group's average error is itself close to zero, with the same 2 mm Hg. It was added after the results above were known (rule: `../reference_label_protocol.md`); no earlier number or label changed. Corrected the same day: ages 18-39 had been called close because the upper limit, 2.006, was rounded to 2.0 before the label was given.
- **Off the reference:** women (+3.0), BMI 30 or more (+3.4), extra-large mercury cuff (+4.8).
- **Close to the reference:** men, Hispanic and non-Hispanic Asian adults, BMI under 25 and 25-29.9, large mercury cuff, adults without diabetes, the highest income and education groups, and people with 0-1 healthcare visits.
- **Insufficient evidence:** the other 14 groups, and the overall value (+1.5, 0.8 to 2.2).

These groups overlap (women, BMI and cuff size), and the label does not say which one is the cause.

## By the automated device's own cuff (corrected 2026-12-24)
Up to version 0.2 this module grouped people by the size of the **mercury** cuff, as its source does, and then wrote about "the extra-large cuff" as if the automated device had used it. The two devices change size at different arms: an arm of 38 to 41.9 cm got the extra-large mercury cuff and the large automated one. Rule for the correction, written before the new code but after some of the numbers were known: `automated_cuff_protocol.md`. Code: `automated_cuff.py`. The tables above stay, because the source's numbers can only be compared by mercury cuff.

| Cuff on the automated device | People | Systolic, mercury minus automated (95% CI) | Against the others / against mercury |
|---|---|---|---|
| Regular (arm 22-31.9 cm) | 1,884 | -0.4 (-1.2 to 0.3) | gap stated / close |
| Large (32-41.9 cm) | 2,285 | 1.6 (0.8 to 2.4) | consistent / insufficient evidence |
| **Extra-large (42-50 cm)** | 299 | **11.1 (9.0 to 13.2)** | gap stated / off |

- **Which device is wrong?** The largest mercury cuff is made for arms up to 47.9 cm. In arms under 48 cm the difference with the automated extra-large cuff is 9.8 (7.5 to 12.0, n = 249); at 48 cm or more, where mercury itself may read too high, 17.3 (14.0 to 20.6, n = 40).
- **What the old number was.** The 4.8 with the extra-large mercury cuff mixes 540 people with the large automated cuff (1.2) and these 299.
- **Cuff and arm go together,** so the data cannot say that the cuff is the cause.
- **Who:** 7.3% of adults (5.8-9.1) were measured with the automated extra-large cuff: 12.4% (10.4-14.7) of non-Hispanic Black and 7.4% (5.4-9.9) of non-Hispanic White adults. Income shows no clear difference. Makers of home cuffs define "extra-large" in other ways.

## Readings just under the limit (test replaced 2026-12-24)
Withdrawn: the test of version 0.2 (35 people, 66% high on mercury), which went by the mercury cuff. New rule, in `message_test.py`: automated extra-large cuff, average reading under 130/80, systolic within 11 mm Hg of 130.
- **Extra-large cuff, 130/80:** 32 of 318 people get the message. 83% (60-95) of them are high on mercury, against 23% (14-35) of those with lower readings. The share of high people found goes from 64% (51-75) to 80% (71-88); the intervals overlap.
- **Extra-large cuff, 140/90:** not shown. Only 24 people fall in the window: 30% (7-65) against 10% (5-18).
- **Any cuff:** within 5 mm Hg under 130/80, 44% (29-60) are high on mercury with the regular cuff and 39% (26-53) with the large one, against 9% and 11% of those lower. A reading just under the limit deserves a repeat with any cuff.
- Not an independent test: the window comes from the same people.

## Synthetic people and scenarios (added 2026-12-23; synthetic, not evidence)
The synthetic people match the 12 values they were built from and 25 of 57 held out (28 before one change; see `complete_module_protocol.md`). They have too much high blood pressure, so the scenarios show direction, not size. A regular cuff for everyone turns the average error from 1.4 mm Hg too low into 5.0 too high; one typing error in 100 readings makes check 2 fail; a cuff that reads 4 mm Hg lower for everyone changes no check 5 label, and only the second label shows it.

## Known differences from the source
See `known_differences_in_this_rerun` in `source_ir.json`. In short: jackknife variance instead of Taylor linearization; race groups not adjusted for age and cuff size; a clinic-grade device run by trained staff, not a home cuff used by the participant.
