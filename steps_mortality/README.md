# Module 1: daily steps and mortality (prototype v0.1)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

**Source:** Saint-Maurice PF et al. Association of Daily Step Count and Step Intensity With Mortality Among US Adults. JAMA 2020;323(12):1151-1160. PMID 32207799, doi:10.1001/jama.2020.1382.

**What this is:** an executable companion of the source. It reruns the source's main analysis on public NHANES 2005-2006 accelerometry (the cycle with public step counts), linked to the public-use mortality files, and checks the result against the source (checks 1-4). Evidence: a partial reproduction on real data from the source's own survey (one of its two cycles), so not an independent check; see the known differences below. Check 5 (fairness and consistency) results are below.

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
```
Run time: under 2 minutes after the download.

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
Rules compared (chosen 2026-12-19): **standard**, at least 4 valid days (Troiano 2008), survey weights; **wear-aware**, at least 1 valid day (as the source), with survey weights divided by the modelled chance of having at least 1 valid day (age group, sex, race and ethnicity, income group, education). Group HRs come from one model per rule and grouping with group-specific spline terms and shared covariates, design-based variance (15 df). Labels (rule set in advance, 2026-12-20; an equivalence test, Schuirmann 1987, PMID 3450848): margin = overall HR x0.80 to x1.25 (a group HR differing from the overall by more than about a quarter); consistent if the group's 95% CI lies inside the margin, gap stated if entirely outside, insufficient evidence if the CI crosses a margin limit or the group has fewer than 30 people. The rule changed on 2026-12-20, before this rerun; the earlier rule (95% CI includes the overall value) passed wide intervals as consistent.

- **Who is left out (examined adults 40+, survey-weighted):** the standard rule leaves out 29.7% overall, 39.4% with income below 1.30 times poverty vs 26.0% at 3.50 or more, and 34.0% of non-Hispanic Black vs 28.8% of non-Hispanic White adults. Requiring 1 valid day leaves out 17.8% overall, 23.9% vs 15.2% by income: these people have no usable device data under any rule, which is why the wear-aware rule reweights.
- **Association by group:** standard rule, overall HR 0.40 (0.34-0.48): men consistent (0.40, 0.35-0.46); the other 12 groups insufficient evidence. Wear-aware, overall 0.41 (0.33-0.51): all 15 groups insufficient evidence; no group is gap stated. Point estimates: ages 40-59 0.28 (0.19-0.40), stronger than overall but not clearly beyond the margin; people with only 1-3 valid days, whom the standard rule drops, 0.38 (0.21-0.69), against 0.42 for those with 4-7.
- **Reading:** the standard rule drops more lower-income and Black adults; the wear-aware rule keeps 347 more people (80 more deaths) with the same overall answer. But with 400-500 deaths, NHANES 2005-2006 is too small to show that the association holds within a quarter in any group but men. The report says so instead of passing wide intervals (for example Mexican American adults, 0.45, 0.14-1.44) as consistent.

## Known differences from the source
- 2005-2006 only; the source added imputed 2003-2004 steps (5 imputations).
- Main analysis without diet quality; HEI-2005 is added in a sensitivity analysis (FPED in place of MPED), which leaves the HRs unchanged.
- Follow-up cutoff of 2015-12-31 approximated: exact interview dates are not public. For people alive in 2019 the months to the end of 2015 are exact; for deaths, the median of the living in the same six-month exam period is used.
- Non-wear rule written from its published description, not the source's code. People with any record flagged unreliable (PAXSTAT) or out of calibration (PAXCAL) are excluded (592 of 7,455 with monitor records, all ages).
- "Unknown" covariate levels with fewer than 20 people are merged into the reference level.
- C statistics are weighted Harrell C on the full sample; the source's method for C is not stated in the text read, so they are not compared directly (only the claim that steps improve C).

## Notes
- pandas reads SAS transport zeros as about 5.4e-79; both readers round them to 0 (this matters for the non-wear rule, which looks for zero counts).
- No data files are committed. Synthetic data appear only in the three self-tests and are labeled as such.
