# Finishing the steps module end to end: rules written before the code and the run (2027-01-01)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** The entry lists what a finished module contains. This module has real-data code, five checks and an independent check on people its source did not use. It has no synthetic people, no scenarios, no FHIR export, no datasheet and no single report.

**Known before writing this.** Every real-data result of the module (README.md), and that the hazard ratios of the rerun miss the source's by the stricter rule in section 2. No synthetic person has been made.

## 1. What must exist for the module to be called complete
Code; labeled synthetic data; figures; scenarios that can be rerun with other assumptions; the result of every check; a record of model use; every input labeled observed or assumed, and every synthetic result labeled projected; a function other code can call; FHIR export for persons and for the population result; a data dictionary; a datasheet; one report a person can read. `build_module.py` makes all of it with one command and writes the list, with a file for each item, to `module.json`. A missing item makes the build fail.

## 2. Release rule (the one rule for all modules)
- **Checks 1, 2 and 4 must pass** on the rerun of the source's own survey. Check 4: the source's four claims.
- **Check 3 is scored again by the entry's rule,** which is stricter than the one this module has used: a value with an interval matches if each value lies inside the other's 95% interval; one without, if it is within 5%. Values scored: every number in `source_ir.json` that the rerun also computes, except numbers of people and deaths (the rerun has one of the source's two survey cycles). Misses are published with their cause, if known. They do not block. The old tolerances stay in the results file.
- **Check 5** labels, never blocks.
- **The independent check is not run again.** Its saved result is used as it stands. The label of the module says what it found: with both step algorithms, and where the size differs.
- If a condition fails, `module.json` says "not released" and why.

**"Complete" does not mean** that steps prevent deaths, or that the result holds for a phone or a consumer watch.

## 3. The synthetic people
- 4,840 people, the source's number, equal weights, 30 strata of two units; seed 1 for the saved file and the score, seeds 1-20 for the scenarios.
- **From the paper (built from, 4 values):** share of women, mean steps a day, and the hazard ratios at 8,000 and 12,000 steps against 4,000. The true curve is the module's own spline through those two values.
- **Measured by DBbun in the public NHANES 2005-2006 files, because the paper does not report them,** in the module's own sample, weighted, no count under 30 people: age; steps by age and sex, on the scale (logarithm, cube root or square root) that is least skewed, chosen before any scoring; spread between a person's days; number of valid days; hours worn; each of the 14 covariates by age group and by step level (a cell with a level under 30 people is replaced by the age group, then by everyone; a level under 30 people in everyone is left out); the covariates' own hazard ratios in the fitted model; the overall death rate.
- **Assumed:** the covariates are unrelated to each other within an age group and step level; the risk of death grows with age at a constant rate; people entered evenly over the four years of the source; nobody is lost; no clustering.
- The people are written in the layout of the survey files and go through the module's real-data code. That code may be changed only so that it can take tables from memory; `results/rerun_2005_2006.json` must come out the same, number for number.

**Scoring (level 1).** By the rule in section 2. Built from: the 4 values above. Held out, never given to the cohort: mean age, valid days, hours worn, share with 3 or more valid days, mean follow-up, the four death rates by step group, and the two C statistics (11 values). Most come from one half of the same survey, so they are not independent evidence. The count is reported whatever it is, and nothing is tuned afterwards.

## 4. Scenarios (level 2, synthetic)
Same people, same code, one thing changed, seeds 1-20:
1. **The device counts 30% fewer steps for everyone.** Read at the printed numbers (8,000 against 4,000), and at the same places in the population (the percentiles that 4,000, 8,000 and 12,000 have in the true steps).
2. **The device misses steps in people who have difficulty walking:** it counts 40 of every 100. Others are counted right.
3. **One worn day** instead of up to seven.
4. **Steps do nothing, and illness hides behind them.** The true hazard ratio is 1. Some people have an illness the covariates do not show; it halves their steps and raises their risk of death: (a) 10% of people, 3 times the risk; (b) 20%, 5 times. With all follow-up, and without the first 24 months.
5. **Steps do nothing, and nothing is hidden.**
6. **Steps do nothing in one group only:** (a) in men; (b) in non-Hispanic Black adults. In how many of 20 draws does check 5 call it a gap?
7. **Entry errors:** in one person of 100, one day has ten times the steps.

Reported for each: hazard ratios at 8,000 and 12,000 against 4,000, in how many draws the interval excludes 1, and check 2.

**Must hold, or the code is wrong:** in 1, the hazard ratio at the same places differs from the baseline's by less than 0.01 in every draw; in 5, the average hazard ratio at 8,000 lies between 0.90 and 1.10, and its interval excludes 1 in at most 3 of 20 draws; in 7, check 2 fails in every draw. The rest is reported as it comes. These are projections under stated assumptions, not evidence.

**Why scenario 4 matters.** It shows how large a link could appear with no effect at all. If it comes near the real one, the report must say that the data cannot rule this out.

## 5. FHIR
- Six synthetic people (a woman and a man with few, middle and many steps), tagged as test data: daily steps (LOINC 41950-7), the device, provenance. A day without the device is marked absent, not zero.
- Two real population results as MeasureReports: the rerun (NHANES 2005-2006), and the independent check (NHANES 2011-2014) with both step algorithms, overall and by group, with labels. No group under 11 people or 11 deaths.
- The official HL7 validator, terminology checking on: 0 errors is required; warnings are reported.

## 6. After the run
No rule above changes after the run. A bug found later is fixed openly, and the first result stays.

---
**Added after the run, 2027-01-01. What did not go by the rules above:**
1. **A condition set in advance had passed for the wrong reason.** In the first run check 2 failed in every draw of every scenario, also with nothing changed: its limit for follow-up, 200 months, fits people who entered in 2005-2006, and the synthetic people enter from January 2003, as in the source (up to 204 months). So "entry errors: check 2 fails in every draw" said nothing. With the right limit it would have failed in 15 of 20 draws only.
2. **What that showed: check 2 could not see one wrong day.** It looked at each person's median, and one day with ten times the steps does not move the median of a week. The result hardly moves either (0.50 in both), but the error stayed unseen. Check 2 now looks at every valid day, in the real-data code too. The real files pass: the largest of 13,084 valid days has 37,900 steps. Every number of the rerun stayed the same.
3. **One condition was added:** in every scenario without entry errors, check 2 passes in every draw.
4. All other numbers of the second run are those of the first. Nothing was tuned: the synthetic people match 4 of 4 values built from and 7 of 11 held out.
5. **Scenario 4 came near the real result,** so the report says what section 4 asks for: with no effect of steps, a hidden illness in 20% of people gives a hazard ratio of 0.58, and leaving out the first 24 months does not remove it (0.59). The real ones are 0.49 and 0.64.
