# Module 1: daily steps and mortality (v0.2.0, complete, with an independent check)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code, claude-opus-5-5; the independent check and version 0.2, claude-opus-5-6); Uri Kartoun reviews.

**Start here:** `report/module1_report.pdf`, two pages.

**Complete, with an independent check.** Every part of a finished module exists and is made by one command (`build_module.py`; the list is in `module.json`). All four of the source's claims hold in 6,088 people it did not use. This is a link, not proof that walking prevents death, and the monitors were made for research: nothing here speaks for a phone or a consumer watch. Rules, and what did not go by them: `complete_module_protocol.md`.

**Source:** Saint-Maurice PF et al. Association of Daily Step Count and Step Intensity With Mortality Among US Adults. JAMA 2020;323(12):1151-1160. PMID 32207799, doi:10.1001/jama.2020.1382.

**What this is:** an executable companion of the source. It reruns the source's main analysis on public NHANES 2005-2006 accelerometry (the cycle with public step counts), linked to the public-use mortality files, and checks the result against the source (checks 1-4). Evidence: a partial reproduction on real data from the source's own survey (one of its two cycles), so not an independent check; see the known differences below. A separate independent check on NHANES 2011-2014 is described further down. Check 5 (fairness and consistency) results are below.

## Files
| File | Role |
|---|---|
| `source_ir.json` | What the source reports, and where each number was read (intermediate representation) |
| `fetch.py` | Downloads the public NHANES 2005-2006 files and the linked mortality file, with a SHA-256 manifest |
| `data_manifest.tsv` | Copy of the manifest for the files behind v0.1 (downloaded 2026-12-19): name, bytes, SHA-256 and CDC URL of each. A new download whose hashes differ means CDC changed a file |
| `wear.py` | Minute data to person-days: Troiano 2008 non-wear rule, wear minutes, daily steps (self-test on synthetic minutes) |
| `cox.py` | Survey-weighted Cox model, Breslow ties, design-based variance (as SAS SURVEYPHREG), restricted cubic splines, weighted C (self-test on synthetic data) |
| `run.py` | Builds the cohort and covariates, fits the models, runs checks 1-4, writes `results/` |
| `check5.py` | Check 5, fairness and consistency: who each wear rule leaves out, and the HR in each group under each rule, labeled by the labeling rule; writes `results/check5.*` |
| `fetch_diet.py`, `hei.py`, `diet_sensitivity.py` | Diet-quality sensitivity analysis: downloads the 2005-2006 dietary recalls and USDA FPED 2005-2006, scores HEI-2005 per person (self-test on synthetic intakes), refits the main model with HEI-2005 added; writes `results/diet_sensitivity.*` |
| `data_manifest_diet.tsv` | Manifest of the diet files (downloaded 2026-12-19) |
| `independent_protocol.md`, `independent.py` | The independent check on NHANES 2011-2014: its rules, and its code (self-test on synthetic people); writes `results/independent_2011_2014.*` |
| `fetch_2011_2014.py`, `data_manifest_2011_2014.tsv` | Downloads the 22 public files of that check and compares each with the recorded SHA-256 |
| `build_module.py` | Makes everything below with one command and stops if a part is missing |
| `companion.py` | Synthetic people, scenarios, and `run_companion(...)`, a function other code can call; scores the rerun by the stricter rule (`results/check3.json`) |
| `fhir_export.py` | FHIR R4: six synthetic people, and the real results as MeasureReports |
| `make_docs.py` | Report, figure, datasheet, data dictionary |
| `inputs.json` | Aggregates the paper does not report, measured in the public files; no count under 30 people |
| `synthetic/` | **Synthetic** people, data dictionary, datasheet |
| `results/virtual_cohort.json`, `scenarios.json` | Score of the synthetic people, stress tests |
| `fhir/`, `report/`, `module.json` | The export with the validator's result (0 errors); the report; the parts with checksums |
| `test_module.py` | Tests of these parts |
| `results/rerun_2005_2006.txt`, `.json` | Aggregates only; counts below 11 suppressed |

## Run
Data stay outside the repository (public files, about 3.5 GB after unzipping; for example in `<data_dir>/nhanes_2005`).
```
python -I steps_mortality/fetch.py <data_dir>/nhanes_2005
python -I steps_mortality/wear.py  <data_dir>/nhanes_2005
python -I steps_mortality/run.py   <data_dir>/nhanes_2005
python -I steps_mortality/check5.py <data_dir>/nhanes_2005 <ckm-public-data>/src
python -I steps_mortality/fetch_diet.py <data_dir>/nhanes_2005_diet
python -I steps_mortality/hei.py <data_dir>/nhanes_2005_diet
python -I steps_mortality/diet_sensitivity.py <data_dir>/nhanes_2005 <data_dir>/nhanes_2005_diet
python -I steps_mortality/fetch_2011_2014.py <data_dir>/nhanes_2011_steps
python -I steps_mortality/independent.py test
python -I steps_mortality/independent.py days <data_dir>/nhanes_2011_steps
python -I steps_mortality/independent.py run <data_dir>/nhanes_2011_steps <data_dir>/nhanes_2011_steps <data_dir>/nhanes_2005
python -I steps_mortality/build_module.py <data_dir>/nhanes_2005 --java <java> --validator <validator_cli.jar>
python -I steps_mortality/companion.py --set counted=0.7 --set worn_days=1
python -I steps_mortality/test_module.py
```
Run time: under 2 minutes after the download for 2005-2006; a few minutes for the independent check, which also needs the 2005-2006 files (for the step percentiles).

## Result, v0.1 (2026-12-19)
Adults 40+, at least one valid day (10+ hours of wear): n = 2,376; 486 deaths to about 2015-12-31.

| | This rerun (2005-2006) | Source (2003-2006) |
|---|---|---|
| Mean age; women | 56.9; 54.1% | 56.8; 53.5% |
| Mean steps/day | 9,225 | 9,124 |
| Mean valid days; wear hours/day | 5.54; 14.0 | 5.7; 14.4 |
| HR 8,000 vs 4,000 steps/d | 0.40 (0.32-0.49) | 0.49 (0.44-0.55) |
| HR 12,000 vs 4,000 steps/d | 0.26 (0.17-0.40) | 0.35 (0.28-0.45) |
| Deaths per 1,000 person-years: <4,000 / 4,000-7,999 / 8,000-11,999 / 12,000+ | 73.8 / 20.5 / 6.1 / 4.1 | 76.7 / 21.4 / 6.9 / 4.8 |

All checks 1-4 pass. The hazard ratios point the same way and their intervals overlap the source's, but this rerun's point estimates are lower (a stronger association) and fall outside the source's intervals. Likely reasons: half the sample with no imputed steps and an approximate follow-up cutoff (adding diet does not change it; see below). With follow-up to 2019 (702 deaths) the HRs are 0.49 (0.39-0.62) and 0.35 (0.26-0.48), matching the source's point estimates; this is a sensitivity analysis, not the source's design.

## Diet-quality sensitivity analysis (2026-12-20)
The source adjusted for diet quality (HEI-2005, continuous). HEI-2005 is scored per person from the two 24-hour recalls (90.1% of the cohort have two reliable days; 88 have none and get a missing indicator), with food-group amounts from USDA FPED 2005-2006 merged on food and modification code (every food matched). Standards: NCI, "HEI-2005 Components & Standards for Scoring"; Guenther et al. 2008 (PMID 18954580). Weighted mean score 58.7.

| | Without diet | With HEI-2005 | Source |
|---|---|---|---|
| HR 8,000 vs 4,000 steps/d | 0.40 (0.32-0.49) | 0.40 (0.32-0.50) | 0.49 (0.44-0.55) |
| HR 12,000 vs 4,000 steps/d | 0.26 (0.17-0.40) | 0.27 (0.18-0.41) | 0.35 (0.28-0.45) |
| C statistic with steps | 0.876 | 0.877 | 0.824 |

HR per 10 HEI-2005 points: 0.90 (0.80-1.01). Diet quality does not explain the gap to the source. FPED stands in for MPED (no MPED exists for 2005-2006): dark green and orange vegetables = FPED dark green plus red and orange other than tomatoes; SoFAAS counts all alcohol calories; saturated fat and sodium are scored linearly between NCI's three standards (10, 8 and 0 points).

## Check 5: fairness and consistency (2026-12-19)

> **Correction, 2026-12-29.** Before, each group was compared with the overall hazard ratio as if it were exact. The labels now come from the interval of the ratio between the group's hazard ratio and everybody else's, from the same model. No group is consistent any more in NHANES 2005-2006 (1 before) or, with the main step algorithm, in NHANES 2011-2014 (2 before). Found by an outside AI review and made after the results were known; margins, estimates did not change. Old and new, label by label: `../label_audit/README.md`; the earlier label is kept in the results as `label_before_correction`.

Rules compared (chosen 2026-12-19): **standard**, at least 4 valid days (Troiano 2008), survey weights; **wear-aware**, at least 1 valid day (as the source), with survey weights divided by the modelled chance of having at least 1 valid day (age group, sex, race and ethnicity, income group, education). Group HRs come from one model per rule and grouping with group-specific spline terms and shared covariates, design-based variance (15 df). Labels (an equivalence test, Schuirmann 1987, PMID 3450848): each group's HR is divided by everybody else's in the grouping (their average, by weighted number of people); margin for that ratio 0.80 to 1.25 (about a quarter); consistent if its 95% CI lies inside the margin, gap stated if entirely outside, insufficient evidence if the CI crosses a margin limit or there are fewer than 30 people on one side. The margin was chosen on 2026-12-20, after the first group results of this module were known, and has not changed since; what is compared was corrected on 2026-12-29 (see above). The rule replaced a rule (95% CI includes the overall value) that passed wide intervals as consistent. The independent check below used the same margin, fixed in writing before its run.

- **Who is left out (examined adults 40+, survey-weighted):** the standard rule leaves out 29.7% overall, 39.4% with income below 1.30 times poverty vs 26.0% at 3.50 or more, and 34.0% of non-Hispanic Black vs 28.8% of non-Hispanic White adults. Requiring 1 valid day leaves out 17.8% overall, 23.9% vs 15.2% by income: these people have no usable device data under any rule, which is why the wear-aware rule reweights.
- **Association by group:** standard rule, overall HR 0.40 (0.34-0.48): all 13 groups insufficient evidence. Wear-aware, overall 0.41 (0.33-0.51): all 15 groups insufficient evidence; no group is gap stated. Point estimates: ages 40-59 0.28 (0.19-0.40), stronger than in the older groups (ratio 0.68, 0.43-1.08) but not clearly beyond the margin; people with only 1-3 valid days, whom the standard rule drops, 0.38 (0.21-0.69), against 0.42 for those with 4-7.
- **Reading:** the standard rule drops more lower-income and Black adults; the wear-aware rule keeps 347 more people (80 more deaths) with almost the same overall answer (0.41 instead of 0.40). But with 400-500 deaths, NHANES 2005-2006 is too small to show that the association is equally strong, within a quarter, in any group. The report says so instead of passing wide intervals (for example Mexican American adults, 0.45, 0.14-1.44) as consistent.

## Independent check on NHANES 2011-2014 (2026-12-22)
The rules (`independent_protocol.md`) were committed before any death was read, in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order; code `independent.py`; results `results/independent_2011_2014.*`; files and hashes `data_manifest_2011_2014.tsv`. The source used NHANES 2003-2006 and a hip monitor. This check uses other people, a wrist monitor and later years:
6,088 adults 40 and over, 802 deaths to the end of 2019, mean follow-up 6.8 years. Steps come from the open dataset of Koffman and Muschelli (PhysioNet, doi:10.13026/ram4-kc89, CC0). A wrist algorithm does not count the same steps as a hip monitor, so the main comparison is between the same places
in the population: the percentiles that 4,000, 8,000 and 12,000 steps have in 2005-2006 (11th, 41st and 77th).

| Hazard ratio against the lowest level | This check, main algorithm (stepcount) | Second algorithm (ActiLife) | Source |
|---|---|---|---|
| Middle level (8,000 on the hip; 7,169 here) | 0.49 (0.41-0.58), **consistent** | 0.64 (0.54-0.77), insufficient evidence | 0.49 (0.44-0.55) |
| High level (12,000 on the hip; 11,522 here) | 0.37 (0.28-0.49), insufficient evidence | 0.49 (0.37-0.65), insufficient evidence | 0.35 (0.28-0.45) |
| 8,000 against 4,000 steps as printed | 0.51 (0.43-0.61), consistent | 0.59 (0.47-0.74), insufficient evidence | 0.49 (0.44-0.55) |

- **All four of the source's claims hold** with both algorithms: lower mortality at both levels, lower still at the higher one, death rates falling across the four groups (72.8, 17.1, 7.8 and 6.4 per 1,000 person-years), and a better C statistic with steps (0.828 to 0.834, a small gain).
- **The size depends on the step algorithm.** The main one gives the source's number, the second a weaker link. The main algorithm was fixed before the run. A module must therefore name the algorithm behind a step count.
- **By group (main algorithm):** the hazard ratio is below 1, with the whole interval, in all 16 groups, among them non-Hispanic Asian adults, whom the older surveys did not name (0.32, 0.19-0.56; 39 deaths). By the check 5 rule all 16 are insufficient
  evidence: the link is there, but the data cannot show that it is equally strong. With the second algorithm men and women are consistent with each other (ratio 0.97, 0.80-1.18), the other 14 groups are insufficient evidence, and the interval of the hazard ratio reaches 1 in some small groups.
- **Sensitivity:** without the first 24 months 0.54 (0.45-0.67); with 4 valid days 0.49 (0.40-0.59).
- **Limits:** observational, so illness can lower steps, and leaving out the first two years weakens the link a little. A wrist research monitor is not a phone or a consumer watch. No diet covariate. Koffman et al. (PMID 39589008) had already shown that steps predict mortality in these data;
  new here are the source's own model, matched levels, and results by group. Tests on synthetic people: `independent.py test`.

## Synthetic people and scenarios (added 2027-01-01; synthetic, not evidence)
4,840 made-up adults in the layout of the survey files, run through the real-data code. They match the 4 values they were built from and 7 of 11 held out; too few of the least active die (56 against 77 per 1,000 person-years). Twenty draws for each change:

| What was changed | Hazard ratio, 8,000 against 4,000 recorded steps |
|---|---|
| Nothing | 0.50 |
| The device counts 30% fewer steps | 0.51; at the same places in the population 0.50 |
| One worn day instead of up to seven | 0.62 |
| **Steps do nothing;** a hidden illness (10% of people, 3 times the risk of death) halves steps | 0.79; without the first 24 months 0.79 |
| **Steps do nothing;** the same in 20%, 5 times the risk | 0.58; without the first 24 months 0.59 |
| Steps do nothing, nothing hidden | 1.01 |

- **A hidden illness alone could give a link near the real one** (0.49 and 0.64). The data cannot rule this out, and leaving out the first two years does not settle it.
- **Would check 5 see a real gap?** With no effect in men: in 19 of 20 draws. With no effect in non-Hispanic Black adults (about 525 people): in 14 of 20.

## Check 3 by the stricter rule (2027-01-01)
Version 0.1 called a value consistent if the intervals overlapped or if it was within 5% to 15%. By the one rule of all modules (each value inside the other's interval; 5% without one) **8 of 15 values match**. Missed: both hazard ratios, two of the four death rates, the length of follow-up and both C statistics. The likely cause is that the rerun has one of the source's two survey cycles. Causes: `results/check3.json`.

## Known differences from the source
- 2005-2006 only; the source added imputed 2003-2004 steps (5 imputations).
- Main analysis without diet quality; HEI-2005 is added in a sensitivity analysis (FPED in place of MPED), which leaves the HRs unchanged.
- Follow-up cutoff of 2015-12-31 approximated: exact interview dates are not public. For people alive in 2019 the months to the end of 2015 are exact; for deaths, the median of the living in the same six-month exam period is used.
- Non-wear rule written from its published description, not the source's code. People with any record flagged unreliable (PAXSTAT) or out of calibration (PAXCAL) are excluded (592 of 7,455 with monitor records, all ages).
- "Unknown" covariate levels with fewer than 20 people are merged into the reference level.
- C statistics are weighted Harrell C on the full sample; the source's method for C is not stated in the text read, so they are not compared directly (only the claim that steps improve C).

## Notes
- pandas reads SAS transport zeros as about 5.4e-79; both readers round them to 0 (this matters for the non-wear rule, which looks for zero counts).
- Impossible minutes (count at the monitor's maximum of 32,767, 300 or more steps in a minute, or no step value) are left as recorded in the main run. Setting them to missing changes none of the reported numbers (2026-12-24; rules written before the run, in DBbun's private repository).
- No files with data from real people are committed. Synthetic data appear in the self-tests, in `synthetic/` and in the persons of `fhir/`, and are labeled as such.
