# Module 5: glucose management indicator (GMI) from CGM (prototype v0.1)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

**Sources.**
- Bergenstal RM et al., Glucose Management Indicator (GMI), Diabetes Care 2018;41(11):2275-2280 (PMID 30224348; PMC6196826). Source of GMI (%) = 3.31 + 0.02392 × mean glucose (mg/dL), and of Table 3: how often GMI and lab A1C differ, in 528 people with diabetes.
- Battelino T et al., International Consensus on Time in Range, Diabetes Care 2019;42(8):1593-1603 (PMID 31177185; PMC6973648). Source of time in range (70-180 mg/dL), time below and above range, CV and the targets.

**Rerun data (open access, PhysioNet):**
- BIG IDEAs v1.1.3 (16 people, Dexcom G6, HbA1c; ODC Attribution 1.0; Bent et al. 2021, PMID 34079049).
- CGMacros v1.0.0 (45 people wearing a Dexcom G6 and an Abbott Libre Pro together, HbA1c, age, sex, race and ethnicity; CC BY-NC-SA 4.0, non-commercial; Das et al. 2025, PMID 40998842).

Neither dataset was used to build the module.

## Files
| File | Role |
|---|---|
| `source_ir.json` | What the sources report, and where each number was read |
| `cgm.py` | Metrics for one person (days worn, active %, mean glucose, GMI, TIR/TBR/TAR, CV) and the GMI-A1C agreement table; self-test on synthetic readings |
| `fetch.py` | Downloads BIG IDEAs (glucose and demographics only) and the CGMacros CSV files, the latter read from inside the zip with HTTP range requests so the meal photos are never transferred |
| `run.py` | Rerun, checks 1-4 and check 5; writes `results/rerun.*` |
| `data_manifest_big_ideas.tsv`, `data_manifest_cgmacros.tsv` | SHA-256 manifests of the files behind v0.1 (downloaded 2026-12-19) |
| `results/rerun.txt`, `.json` | Aggregates only; groups under 11 people suppressed |

## Run
```
python -I cgm_gmi/fetch.py <data_dir>/big_ideas_1.1.3 <data_dir>/cgmacros_1.0.0
python -I cgm_gmi/run.py   <data_dir>/big_ideas_1.1.3 <data_dir>/cgmacros_1.0.0
```

## Result, v0.1 (2026-12-20)
The main analysis uses Dexcom G6 readings, the sensor family the source used, from 60 of 61 people with at least 7 days of data. Only 2 people reach the source's 10-day minimum. HbA1c ranges from 4.6% to 8.5% (mean 6.0%). Median time in range is 96.5%.

| | This rerun (n = 60) | Source (n = 528, diabetes) |
|---|---|---|
| \|GMI - A1C\| ≥ 0.3 | 73.3% (61.0-82.9) | 51% (47-55) |
| \|GMI - A1C\| ≥ 0.5 | 51.7% (39.3-63.8) | 28% (24-32) |
| \|GMI - A1C\| ≥ 1.0 | 18.3% (10.6-29.9) | 3% (2-4) |
| Slope of A1C on mean glucose, per mg/dL | 0.0237 (0.0189-0.0285) | 0.02392 |
| GMI minus A1C, mean | +0.48 (+0.36 to +0.61) | not reported |

- **Checks 1, 2 and 4 pass:** the formula reproduces the source's Table 1; GMI and A1C often differ; A1C rises with mean glucose (r = 0.79).
- **Check 3:** the slope matches the source. The agreement shares differ: GMI reads about 0.5 points above lab HbA1c overall.
- **The gap is not uniform.** It is mostly in people with HbA1c below 5.7% (+0.82; 78% differ by 0.5 or more). In HbA1c ≥6.5%, the source's population, it disappears (+0.04; 14.3% differ by 0.5 or more, 4.0-39.9, overlapping the source's 28%).
- **Reading:** the formula's slope holds, but its level fits people with diabetes, not people with normal glucose.

**Sensors (CGMacros, same people).** Libre gives a GMI 0.77 points lower than Dexcom (0.65-0.89). Against lab HbA1c, Dexcom reads +0.55 and Libre −0.22. This tests the source's caution that the formula was derived on one sensor.

## Check 5: fairness and consistency

> **Correction, 2026-12-29.** Before, each group was compared with the overall average as if that average were exact. The labels now come from the interval of the difference between the group and everybody else: 0 consistent, 2 gap stated, 13 insufficient evidence, instead of 4, 1 and 10. Found by an outside AI review and made after the results were known; margins, estimates and the second label (distance from the reference) did not change. Old and new, label by label: `../label_audit/README.md`; the earlier label is kept in the results as `label_before_correction`.

Statistic: mean GMI minus HbA1c, overall +0.48. Each group is compared with everybody else in the same grouping. Margin for that difference: 0.5 points, the source's own discordance threshold (Bergenstal et al., 2018). Labels (an equivalence test; Schuirmann, 1987, PMID 3450848):
- **Consistent:** the 95% CI of the difference lies inside the margin.
- **Gap stated:** it lies entirely outside.
- **Insufficient evidence:** the CI crosses a margin limit, or there are fewer than 30 people on one side. Groups under 11 people are suppressed.

The margin was chosen on 2026-12-20, after the first group results of this module were known, and has not changed since; what is compared was corrected on 2026-12-29 (see above). The rule replaced a rule (95% CI includes the overall value) that passed wide intervals as consistent.

Results:
- **Gap stated:** the two sensors against each other, in the same 45 people: Dexcom reads 0.77 points higher than Libre (0.65 to 0.89).
- **Consistent:** no group.
- **Insufficient evidence:** every other group. In each of them fewer than 30 people are on one side: 60 people are too few to compare parts of them. Black and White adults, and ages 60+, number fewer than 11 and are suppressed.

These datasets are too small to say whether GMI works equally well across race and ethnicity. That gap is reported rather than hidden.

## Second label: distance from the reference (added 2026-12-23)
Is the average error itself within 0.5 points of zero? Added after the results above were known (rule: `../reference_label_protocol.md`); no earlier number or label changed. The Libre sensor is **close to the reference** (-0.22, -0.38 to -0.06), although check 5 states a gap for it. Every other group, the Dexcom sensor (+0.55, 0.39 to 0.71) and the overall value (+0.48, 0.36 to 0.61) are **insufficient evidence**: the interval crosses 0.5, or there are fewer than 30 people.

## Known differences from the source
See `known_differences` in `results/rerun.json`:
- short records (about 8-10 days);
- people without diabetes included;
- different sensors;
- CGMacros glucose interpolated to one value per minute, so data loss cannot be measured there;
- HbA1c measured once at enrolment.

## Notes
- No data files are committed. Synthetic data appear only in the self-test of `cgm.py` and are labeled as such.
- CGMacros is licensed for non-commercial use only (CC BY-NC-SA 4.0). The module redistributes no CGMacros data; anyone who downloads it must follow its license.
