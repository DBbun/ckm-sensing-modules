# Finishing the glucose module end to end: rules written before the code and the run (2027-01-01)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry; "module 5" is `cgm_gmi`.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** The entry lists what a finished module contains. This module has real-data code and five checks. It has no synthetic people, no scenarios, no FHIR export, no datasheet and no report.

**Known before writing this.** Every real-data result of the module (README.md). Two things in it pull in different directions. The README says that GMI reads too high "mostly in people with HbA1c below 5.7%" (+0.82, +0.42 and +0.04 in the three HbA1c groups) and that the formula "fits people with diabetes, not people with normal glucose". But the saved regression of HbA1c on glucose has nearly the formula's slope (0.0237 against 0.0239), which means that the average difference is about the same at every glucose level. Sorting people by HbA1c itself can make such a pattern even if the formula is equally right or wrong for everyone: whoever has a low HbA1c for their glucose lands in the low group. Section 5 tests this. From a first look at the same files (aggregates only): how glucose varies within and between days in these 61 people. No synthetic person has been made.

## 1. What must exist for the module to be called complete
As in `../steps_mortality/complete_module_protocol.md`, section 1. `build_module.py` makes all of it with one command and writes the list to `module.json`. A missing item makes the build fail.

## 2. Release rule (the one rule for all modules)
- **Checks 1, 2 and 4 must pass.** Check 2 is changed first: until now it looked at each person's average, which hides one impossible reading. It will look at every reading (39 to 501 mg/dL, what the two sensors can report) in the real-data code too. Check 4, the source's claims: each 25 mg/dL adds about 0.6 points (our slope times 25: its interval must hold 0.6 and lie above 0); GMI and HbA1c often differ (lower limit of the share at 0.5 or more at least 10%, as before); higher glucose goes with higher HbA1c; the formula may not hold for another sensor (the interval of the difference between two sensors in the same people excludes 0).
- **Check 3 is scored again by the entry's rule:** a value with an interval matches if each value lies inside the other's 95% interval; one without, if it is within 5%. Values scored: the ten shares of Table 3 from 0.1 to 1.0 points (the eleventh, "0 to under 0.1", is what the first leaves over) and the slope, 11 in all. Misses are published with a cause, if known, and do not block. Most are expected to miss: nobody here is from the source's studies, and most have no diabetes.
- **Check 5** labels, never blocks.
- **No real-data result is changed or run again for a better number.** Every number in `results/rerun.json` must come out the same, apart from check 2's text and the additions of section 5.
- The source's own data are not public, so there is no rerun on them. The status must say: tested only on people the source did not study, most without diabetes.

**"Complete" does not mean** that GMI is accurate, that it can replace an HbA1c test, or that it works equally well in every group.

## 3. The synthetic people
Two sets. Both wear the sensor at one reading every 5 minutes; the readings go through the module's own `cgm.py` and the functions of `run.py`.

**Set A, people like the source's:** 528 with diabetes.
- From the paper (built from, 3 values): the formula (intercept and slope: HbA1c is the formula at the person's true mean glucose, plus the person's own lasting difference); the share that differs by 0.5 or more (28%), which fixes the spread of that difference; days worn, mean 48, from 13 to 89.
- Assumed: the lasting difference is normally distributed and unrelated to glucose; mean glucose has an average of 165 mg/dL and a spread of 35 (the paper does not give them, and the score should hardly depend on them); glucose varies by 36% around a person's mean, the consensus's limit between stable and unstable (Battelino et al., 2019); HbA1c reflects the same three months in everyone.

**Set B, people like those in the open data:** 60 a draw.
- Measured by DBbun in the open files (60 people with 7 or more days; aggregates, no count under 30 people): average and spread of mean glucose (logarithm), how the within-day and between-day spread grows with mean glucose, the shape of an average day, how alike readings one hour apart are, and days worn.
- From the paper: the formula and the spread of the lasting difference.

**Scoring (level 1), set A, seed 1.** Built from: the slope and the share at 0.5. Held out: the nine other shares of Table 3. They all follow from one spread if the differences are normal, so this tests the shape only, and says so. Counted whatever it is; nothing is tuned afterwards.

## 4. Scenarios (level 2, synthetic), seeds 1-20 unless stated
Set A, one thing changed:
1. **Ten days worn**, the source's minimum, instead of 48 on average.
2. **Ten days that were not like the rest:** the person's level in those ten days differs from the three months before, by chance, with a spread of 15 mg/dL (an assumption).
3. **The sensor reads 10 mg/dL low** for everyone.
4. **High readings get lost:** 30 of every 100 readings above 250 mg/dL are missing.
5. **Entry errors:** in one person of 100, one reading is ten times too high.
6. **Unit errors:** in one person of 100, HbA1c is written in mmol/mol.

Set B:
7. **Formula right for everyone**, 100 draws.
8. **Formula off by the same amount for everyone:** GMI reads 0.48 points too high at every glucose level (the average difference in the real data), 100 draws. Once with the source's spread (this one decides, section 5) and once with the spread measured in the 60 people.

Groups (people like set B, GMI right on average for everybody else), 100 draws each: the average difference of one group is 0, 0.4 or 0.8 points away; the group has 15, 30, 100 or 300 people, everybody else 300. 0.4 points is the difference between Black and White people with type 1 diabetes at the same glucose in Bergenstal et al., Ann Intern Med 2017 (PMID 28605777, abstract read). **How often does check 5 say consistent, gap or insufficient evidence?** The margin is 0.5 points, so a real difference of 0.4 should not be called a gap; how often it is called consistent must be reported.

**Must hold, or the code is wrong:** in 3, the average GMI moves by 0.239 points, within 0.01, in every draw; with nothing changed the average difference over the draws is within 0.05 of 0, and its interval excludes 0 in at most 3 of 20 draws; in 5 and 6, check 2 fails in every draw; in every other scenario it passes in every draw; with no difference between groups, check 5 says "gap" in at most 5 of 100 draws at every size. The rest is reported as it comes.

## 5. Is the formula worse for people with normal glucose? (the sentence in the README)
- **Synthetic:** scenario 8 gives, for each HbA1c group, the average difference that a constant error and the sorting alone would produce. Only the overall 0.48 is put in; the three groups are not.
- **Real, added to the rerun:** the slope of GMI minus HbA1c on mean glucose with its 95% interval; the average difference in the lower, middle and upper third of mean glucose; and the share at 0.5 or more after the average difference is taken away.
- **Rule:** if scenario 8 falls inside the real 95% interval in all three HbA1c groups, and the interval of the real slope holds 0, the README's sentence is withdrawn: these data do not show that the formula fits people with normal glucose worse than others. If not, it stays for the group that lies outside. Either way the text is corrected in the README, the card and the report, and the change is shown to Uri Kartoun for the entry.

## 6. FHIR
- Six synthetic people of set B (low, middle and high mean glucose, two each), tagged as test data: mean glucose (LOINC 97507-8), GMI (97506-0), time in range (97510-2) and HbA1c (4548-4), and for each one day of readings (99504-3). A reading that did not arrive is marked absent, not zero.
- The real population results as MeasureReports, overall and by group, with labels. No group under 11 people.
- The official HL7 validator, terminology checking on: 0 errors is required; warnings are reported.

## 7. After the run
No rule above changes after the run. A bug found later is fixed openly, and the first result stays.

## 8. What happened (added after the run, 2027-01-01)
The first run of the synthetic people and scenarios showed three faults in DBbun's code. All were corrected, and everything was run again. One correction changes real-data results, against the sentence in section 2 that they would all stay the same.

1. **Differences were rounded to 0.1 before they were counted (since version 0.1), so 0.45 counted as 0.5.** The first synthetic people, made with that rule, matched only 6 of 9 held out values, and the smallest differences were far off. The paper does not say how it counted, but its table does: with normal differences and no rounding, one spread gives all ten shares within 1.7 points; with rounding first, the best spread misses by up to 9.1. Corrected in `cgm.agreement`.
   - Real data: the share at 0.5 or more goes from 51.7% to 43.3%, at 1.0 from 18.3% to 16.7%. **The correction makes the result look better, and it was found after the result was known.** The earlier shares stay in `results/rerun.json` (`agreement_main_before_correction`, `pct_diff_ge05_before_correction`).
   - It changes no conclusion: none of the ten shares matches the source before or after; every check, group label and average difference is the same.
   - Synthetic people: 8 of 9 held out values match after the correction. That is not a blind score: the blind one is 6 of 9.
2. **Check 2 refused HbA1c under 4%.** One synthetic person in some draws had 3.7% to 3.9%. Public survey files (NHANES 2005-2023) hold real values from 2.0% to 17.8%. The limits are now 2% to 20%; a value in mmol/mol still falls outside. No real person here is affected.
3. **A sensor that reads 10 mg/dL low was simulated below the sensor's own lower limit of 40 mg/dL,** so check 2 failed for the wrong reason. The change now comes before the limit, as in a real sensor.

Because of 2 and 3, the condition "check 2 passes in every other scenario" failed in the first run. All conditions hold after the corrections. **The decision of section 5 was the same in both runs: the sentence is withdrawn.**
