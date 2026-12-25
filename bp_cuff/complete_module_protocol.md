# Finishing the cuff module end to end: rules written before the code and the run (2026-12-23)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** The entry lists what a finished module contains. No module had all of it. This one had real-data code, the five checks and two labels. It had no virtual cohort of its own, no scenarios, no FHIR export, no datasheet and no single report.

**Known before writing this.** Every real-data result of the module (README.md), including the average error by cuff size, and the engine's earlier virtual cohort for the same paper (in DBbun's private repository), which knew nothing about cuff size or about differences between women and men.

## 1. What must exist for the module to be called complete
Code; labeled synthetic data; figures; scenarios that can be rerun with other assumptions; the result of every check; a record of model calls; every input labeled observed or assumed, and every synthetic result labeled projected; a function other code can call; FHIR export for persons and for the population result; a data dictionary; a datasheet; one report a person can read. `build_module.py` makes all of it with one command and writes the list, with a file for each item, to `module.json`. A missing item makes the build fail.

**"Complete" is not "validated".** No open dataset outside the source has both kinds of reading, so the module stays "reproduction only" (the release rule). A web address for the function, home-cuff data and a mapping to common data elements are not part of it.

## 2. The virtual cohort (synthetic)
- 4,477 people, the size of the companion report's sample, equal weights, one fixed seed (1) for scoring and seeds 1-20 for the spread.
- **From the two papers:** shares of age, sex, race and Hispanic origin, diabetes, income, education and visits; mean differences between the two methods, overall, by sex and by cuff size, systolic and diastolic.
- **Measured by DBbun in the same public files, because the papers do not report them:** cuff size by sex and race, body mass index by cuff size, mean and spread of pressure by age and sex, treatment by age, spread between repeated readings, spread of disagreement between methods by cuff size. Aggregates only, no cell under 30 people. They are kept in a file, so the cohort can be made without the survey files.
- **Assumed:** normal distributions; age, sex and race independent; diabetes, income, education and visits unrelated to pressure within an age and sex group; the errors by sex and by cuff size add up.
- The people are written in the layout of the survey files and go through the module's real-data code, unchanged.

**Scoring (level 1).** A value is matched when each value lies inside the other's 95% interval. Built from: the 12 mean differences overall, by sex and by cuff size. Held out: 57 values never given to the cohort: 36 kappa values (Table 3), 7 prevalences and ratios, 14 mean differences by age and race. The held-out values are not independent evidence, since the pressure distribution comes from the same survey. Whatever the count is, it is reported, and nothing is tuned afterwards.

## 3. Scenarios (level 2, synthetic)
Same people, same code, one thing changed, seeds 1-20:
1. **One reading instead of three**, both methods.
2. **A regular cuff for everyone:** the automated reading rises by 4.8 mm Hg in people who need a large cuff and 19.5 in those who need an extra-large one (Ishigami et al., 2023, PMID 37548984). Mercury is unchanged.
3. **Typing errors:** one automated reading in 100 gets an extra digit; (a) kept, (b) removed by the range check (systolic 60-270, diastolic 10-160).
4. **Missing for a reason:** 10% of people give no automated reading, 30% if their pressure is 140 or higher.
5. **The same error for everyone:** the automated cuff reads 4 mm Hg lower in every person.

Reported for each: overall difference, stage 2 prevalence by the automated cuff, share of people at 140/90 or higher on mercury that it misses, share below that it calls high, and the two labels of each group.

**Must hold, or the code is wrong:** in 3a check 2 fails; in 5 no check 5 label changes and the second label moves to "off the reference" for groups that were close. The rest is reported as it comes. These are projections under stated assumptions, not evidence.

## 4. The extra-large cuff message, tested on the real data
The entry proposes a message, not a correction. Rule in code, at the office limit of 140/90 because these are clinic readings: automated reading below the limit, extra-large cuff, systolic within 4.8 mm Hg of 140 (135.2 to under 140): "may read low: repeat, and confirm".

On the 4,689 adults with both readings, for each cuff size with the same window: how many people get the message, how many of them are at 140/90 or higher on mercury, the same share among people below the window, and the share of high people found without and with the message.

**Decision, set now:** the message stays in the entry as worded if, with the extra-large cuff, the share high on mercury is larger inside the window than below it and the two 95% intervals do not overlap. If they overlap, the entry must say the data do not show that the message helps. If the message works as well with the other cuffs, that is stated too: it would then be about readings near a limit, not about this cuff. The 4.8 comes from these same people, so this is not an independent test.

## 5. FHIR
- Six synthetic people (a woman and a man for each cuff size), tagged as test data: every reading by both methods, the cuff size, the device, provenance. One missing reading is marked absent; one typing error is kept with a note.
- The real population result as a MeasureReport: mean difference and its 95% limits for each group, both labels, no group under 11 people.
- The official HL7 validator, terminology checking on: 0 errors is required; warnings are reported.

## 6. After the run
The refactoring needed to pass synthetic people through the real-data code must leave every number in `results/reproduction.json` unchanged. No rule above changes after the run; a bug found later is fixed openly.

---
**Added after the run, 2026-12-23. What did not go by the rules above:**
1. **The first synthetic score was low: 28 of 57 held-out values matched** (12 of 12 built from). Looking for the cause, all of the disagreement between the two methods turned out to sit in the automated cuff, so its readings spread more than mercury's (by 2 to 3 mm Hg); in the public files both spread the same. It now sits half in each. This breaks "nothing is tuned afterwards", so the first score is kept beside the new one. The new score is lower, 25 of 57. The change is kept because it agrees with the measured spread. Nothing else was changed.
2. **Why it still misses.** The synthetic people have too much high pressure: real pressure is skewed, not normal, and treated people have higher readings than here. The intervals of the synthetic sample are also about 0.6 as wide as the survey's; 45 of the 57 values fall inside the paper's own interval, but the rule asks for both directions.
3. **A labeling error in the real-data code.** The labels were computed from intervals rounded to one decimal. For ages 18-39 the upper limit is 2.006, which was read as 2.0, inside the margin. Labels now use the unrounded interval, as the other modules do. One second label changed (ages 18-39: close to insufficient evidence; so 10 close, 3 off, 14 insufficient evidence). No number and no check 5 label changed. The error showed up because, in scenario 5, five check 5 labels moved that should not have; now none does.
4. **The message (section 4).** The condition set in advance is met with the extra-large cuff: 66% (46-82) high on mercury inside the window, 7% (4-12) below it. It is met with the other cuffs too, so the message is about readings near the limit, not about this cuff. The entry says so. **Withdrawn 2026-12-24:** this test went by the mercury cuff, not the automated device's. The new rule and test are in automated_cuff_protocol.md.
