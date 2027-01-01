# Finishing the home cuff module end to end: rules written before the code and the run (2027-01-01)

(Sections 1 to 8, and section 10 before its comparisons, were committed in DBbun's private development repository before the code ran; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry; "module 7" is `bp_cuff`; "the engine" is DBbun's own program, which is not public.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** The entry lists what a finished module contains. Module 8, a blood pressure cuff used at home, has one real-data run (`../open_cuffs/`, part A; Lucinde et al., Lancet Glob Health 2026, PMID 42994443) and nothing else: no function that turns home readings into an average, no synthetic people, no scenarios, no FHIR export, no datasheet, no report.

**Known before writing this.** Every result in `../open_cuffs/results/home.txt`, and the paper's full text, read again today (PMC13852338, CC BY 4.0). So it is known how most of section 2 comes out, and this is said there. Not known: the 20 printed values in section 2 marked *new*, accuracy by sex as the paper measures it, and everything synthetic. From the data file, only column names and counts were looked at again.

## 1. What must exist for the module to be called complete
As in `../steps_mortality/complete_module_protocol.md`, section 1. `build_module.py` makes all of it with one command and writes the list to `module.json`. A missing item makes the build fail.

## 2. Release rule (the one rule for all modules)
**Checks 1, 2 and 4 must pass.**
- **Check 1.** The code runs, and every number in `../open_cuffs/results/home.json` comes out the same. That run is not repeated for a better number.
- **Check 2.** In the people analyzed: home and monitor averages from 60 to 270 (systolic) and 10 to 160 mm Hg (diastolic), as in module 7; systolic above diastolic; at least 6 home readings; each person once.
- **Check 4, the paper's claims,** each in both countries where it covers both, by the rule used for the other modules. A claim about a direction or a level *holds* if the 95% interval lies wholly on its side, is *contradicted* if wholly on the other side, and is otherwise *unclear*. A claim of no difference holds if the interval includes zero. The check fails if a claim is contradicted, or if it is unclear here but clear in the paper's own printed interval. At least 3 must hold.

| | Claim | Clear in the paper's own interval? |
|---|---|---|
| a | Kenya: systolic pressure is higher at home than on the daytime monitor | yes |
| b | The Gambia: no difference observed | (no difference) |
| c | Home readings overestimate high and underestimate low pressure; systolic, and "similar" for diastolic (correlation of difference and mean; 4 tests) | no interval printed |
| d | More than 70% of people with high daytime pressure are found (2 tests) | Kenya yes; The Gambia no (66.3 to 79.8) |
| e | Overall accuracy (AUROC) does not differ by sex (2 tests) | (no difference) |
| f | AUROC is above 75% (abstract; 2 tests) | Kenya yes; The Gambia no (73.5 to 81.0) |
| g | Fewer people with high pressure are found in The Gambia than in Kenya | yes |

Set aside before the run, and listed in the report: accuracy by **age** (the published file holds no age), and sentences without a number ("almost as many", "similar with the 24-hour average").

*Known outcome:* by this rule a, b, d, f and g give no fault, and neither does c for systolic pressure. Claim e is judged more strictly in `../open_cuffs/`, where it had to lie inside 5 points and was *unclear*. Both outcomes are shown: "no difference seen" is not "the same". If the paper's own interval does not support its sentence in one country, the report says so.

**Check 3** is scored again by the entry's rule: a value with an interval matches if each value lies inside the other's 95% interval; one without, if it is within 5% (correlations within 0.02). Values, for each country: 15 with an interval (difference, six shares, sensitivity, specificity, predictive values, AUROC, likelihood ratios, odds ratio); 14 without (people, men, eight averages and spreads, two limits of agreement, two correlations); and 10 *new* ones without (people by days measured, 5; median and quartiles of the number of readings, 3; people with a high 24-hour average, at 130/80, and how many of them the home cuff found, 2). Together 78. Age-standardized values cannot be computed. These are the paper's own data, so a match shows that the code does what the paper did, no more.

**Check 5** labels, never blocks. The eight labels are those of `../open_cuffs/`, unchanged.

**Status if the rule is met: "complete, reproduction only".** No open data of a home cuff in other people were found. The report must say this at its head: rural Kenya and The Gambia, one cuff model, people trained by community health workers. **Not US homes.**

**"Complete" does not mean** that home cuffs are accurate, that they can replace a 24-hour monitor, or that they work equally well in every group.

## 3. The function
`home_cuff.home_average(readings)` takes single home readings and gives each person's average by the paper's rule: the first day is left out, and at least 3 days are needed. An impossible reading is reported, not silently dropped. `home_cuff.message()` marks an average just under 135/85 (systolic within 5 mm Hg) as "just under the limit: measure again, and confirm with a monitor or at the clinic". It gives no message at 130/80, where the test did not pass, and no reading is altered. Synthetic readings go through the same functions.

## 4. The synthetic people
1,279: 696 and 583, one set for each country.
- **From the paper (built from):** people and share of women; average and spread of home and daytime pressure, systolic and diastolic; days measured.
- **Measured by DBbun in the open file** (aggregates, no count under 30 people): how the four averages go together (correlations, by country), and how far morning and evening averages of one person lie apart, which gives an upper limit for the spread between sessions.
- **Assumed:** systolic pressure is normal on a logarithmic scale, diastolic on a plain one; the spread between sessions is at that upper limit, the same for everybody, and unrelated from session to session; two sessions a day; women and men do not differ.
- **No person is copied.** Only averages and correlations go in.

**Scoring (level 1), seed 1.** Built from: the 16 averages and spreads and the 2 average systolic differences, 18. Held out from the paper: high at home, high on the monitor, sensitivity, specificity and the two predictive values, for each country, 12; they follow from three independent counts a country, and the report says so. Held out from DBbun's own analysis of the file: the share with high daytime pressure in six bands of home systolic pressure, in the window just under 135/85 and below it, and the share found at 130/80, 9. Rule as in check 3. Counted whatever it is; nothing is tuned afterwards.

## 5. Is "overestimates high, underestimates low" about the cuff? 
The paper's test compares the two methods' spreads: the correlation of difference and mean is above zero whenever home averages vary more than monitor averages. That can come from a cuff that exaggerates, or from home averages that only vary more by chance. **Synthetic:** both methods right on average at every level, each with its own chance error, sized so that the three spreads (home, monitor, difference) are the printed ones; 100 draws. **Rule:** if the average correlation falls inside the real 95% interval in both countries, the report says that the claim's number is reproduced, but that it does not show a cuff that reads high pressures too high. This is nearly arithmetic and is expected to happen; it is run to show it. The claim's outcome in check 4 does not change.

## 6. Scenarios (level 2, synthetic), seeds 1-20
One thing changed each time:
1. **Three days** instead of up to seven (the first is still left out).
2. **One day only,** and it is the first: first-day readings are 5 mm Hg higher (an assumption).
3. **The first day is kept,** with the same assumption.
4. **The cuff reads 5 mm Hg low** for everybody.
5. **One regular cuff for everybody,** in people with US arm sizes: shares of regular, large and extra-large cuffs from module 7 (NHANES 2017-2018), and the error of a regular cuff from Ishigami et al., 2023 (PMID 37548984): systolic 4.8 and 19.5 mm Hg too high. Only systolic readings are changed.
6. **No rest before measuring:** in half of the people readings are 5 mm Hg higher (an assumption).
7. **Only the nicer readings are written down:** the highest quarter of each person's readings is missing, as could happen without a memory in the device.
8. **Typing errors:** one reading in 1,000 is ten times too high.

Reported: home minus monitor by country, share of people with high daytime pressure who are found, share right when not high, and check 2.

**Groups:** one group and everybody else, of equal size (50, 200, 500 or 1,000 people each); true difference 0, 2 or 4 mm Hg; the spread of the real differences (12.4); 200 draws. How often does check 5 say consistent, gap or unclear? The margin is 2 mm Hg, so a true difference of 2 should be called neither.

**Must hold, or the code is wrong:** with nothing changed, the average difference in each country, over the draws, is within 0.3 of what was built in, and its interval holds that value in at least 16 of 20 draws; in 4, the average difference moves by 5.0, within 0.1, in every draw; in 8, check 2 fails in every draw; in every other scenario it passes in every draw; with no true difference, check 5 says "gap" in at most 5% of draws at every size; with a true difference of 2, it says "consistent" or "gap" each in at most 5%.

## 7. FHIR
- Six synthetic people, three from each country (low, middle and high home pressure), tagged as test data. Each home session is a blood pressure panel (LOINC 85354-9 with 8480-6 and 8462-4); the person's home average and daytime monitor average are panels of means (96607-7 with 96608-5 and 96609-3), the home average derived from its readings. A session that was missed is marked absent, not zero. The message, where it applies, is a note.
- The real results as MeasureReports, overall, by sex and by country, with labels. No group under 11 people, and no share that stands for fewer than 11.
- The official HL7 validator, terminology checking on: 0 errors is required; warnings are reported.

## 8. After the run
No rule above changes after the run. A bug found later is fixed openly, and the first result stays.

## 9. What happened (added after the run, 2027-01-01)
**The first result stands: check 4 fails, so the module is not released.** Checks 1 and 2 pass, and all 78 printed values match, the 20 new ones included.

1. **Claim e is contradicted in Kenya.** AUROC is 84.6% in women and 77.9% in men: 6.7 points (0.2 to 13.2). In The Gambia it is -0.5 (-8.3 to 7.2). Separate code that reads the file again gives the same numbers, with resampled intervals of 0.4 to 12.9 and, by the stricter rule for a valid monitor, 0.3 to 13.6. It is one of 13 tests and the interval nearly reaches zero, so it may be chance. The rule does not ask about that, and is not changed.
2. **A sentence of the entry's rule was left out of section 2.** It says: "If the paper's own numbers contradict its sentence in some group, the module says so." In the engine's code (`scope.py`) such a case is not a fault: the sentence is wider than its data. Whether it applies here depends on what the paper prints for women and men, in its appendix 2 (pages 11 to 13), which has not been read. **Until it is read, the status stays "not released".** If the appendix prints the same difference in Kenya, clear in its own intervals, the entry's rule is met and the status becomes "complete, reproduction only", with this history kept. If it does not, the status stays.
3. **The synthetic people are not close.** They match all 18 values they were built from, 6 of 12 held out from the paper and 6 of 9 held out from DBbun's analysis of the file. Too many have high pressure. Looking at the file afterwards: all four averages have a longer upper tail than assumed (skewness of diastolic pressure 0.7 to 1.0, where 0 was assumed). Nothing was tuned; the score above is the blind one.
4. **One fault was corrected.** In the first run, 7 or 8 of 16,000 synthetic readings fell under 60 mm Hg, and after a change one rose above 270: values a cuff does not show. Check 2 therefore failed where it should pass. Readings now stay inside the cuff's range. No score changed, and no average in the scenarios by more than 0.01 mm Hg. All conditions of section 6 hold after the correction; before it, one did not.
5. **Section 5 came out as expected:** both methods right at every level, with chance errors only, give correlations of 0.18 and 0.09; the real ones are 0.14 (0.07 to 0.21) and 0.08 (0.00 to 0.16).

## 10. The appendix is read (2027-01-01; written before the new comparisons below were run)
Appendix 2 (mmc2.pdf, 561,824 bytes, md5 7f14cd225732dc1e24b3edf826818961; PubMed Central, CC BY 4.0) was downloaded with Uri Kartoun's approval and read.

**What it prints for claim e (Table S3).** Kenya, AUROC: women 84.6 (80.7 to 88.5), men 77.9 (72.7 to 83.1). The difference, with its interval worked out from the two printed intervals as everywhere in check 4, is 6.7 points (0.2 to 13.2); standardized for age, 85.6 against 77.4, 8.2 points (1.0 to 15.4). The Gambia: -0.6 (-8.4 to 7.2).

**Decision, by point 2 of section 9.** The paper's own numbers contradict its sentence in Kenya. By the entry's rule this is not a fault of the module; the module must say so. Check 4 passes with that said, and the status becomes **"complete, reproduction only"**. The first result, "fail", stays recorded in `results/real.json` and here.

**What speaks against the decision, and is shown with it.**
- The exception was noticed after the failure, although it is older than this module.
- The two printed intervals overlap (80.7 to 83.1). Only the interval of the difference excludes zero, and only just for the values not standardized for age. A reader who goes by overlap would say "not different", as the authors may have done.
- The engine's own claims form is more careful: when more than half of a claim's further comparisons are contradicted in print, it suspects a misreading and asks again. Here the sentence was read again: "which did not differ by sex or age group" (Discussion). It is not misread.

**By age (Tables S4 and S5): from print only, no rerun possible.** The same sentence covers age. For AUROC, sensitivity and specificity, in each country, the five printed age groups are tested for any difference (Cochran's Q, 4 degrees of freedom, standard errors from the printed intervals; an approximation, since the intervals of shares are not symmetric). Six tests; all are reported. They cannot change the status: the data to rerun them are not published.

**New values for check 3, a third count, "appendix".** Same rule as before. Table S3, values not standardized for age: prevalence, sensitivity, specificity, two predictive values and AUROC, for women and men in two countries, 24 (AUROC, sensitivity and specificity by sex were already seen to match when this was written). Tables S6 and S7, against the 24-hour average: average and spread, systolic and diastolic, 4; high on the 24-hour monitor and the four combinations, 5; sensitivity to odds ratio, 8; for two countries, 34. Together 58. They are not added to the 78. A printed value that cannot be right is counted as missed, with its cause.

**Nothing else changes:** not the synthetic people, the scenarios, the labels or the function.

## 11. Result of the new comparisons (one run, 2027-01-01)
- **Appendix values: 56 of 58 match.** Missed: the sensitivity in Kenyan women (87.5 here and in print, but the printed interval, 77.3 to 85.5, does not contain it: it is the interval of the next row, a misprint), and the spread of 24-hour diastolic pressure in The Gambia (8.49 here, 9 in print; likely rounding).
- **By age, from print only: 5 of 6 tests differ** (not AUROC in The Gambia). Kenya, sensitivity 47% at ages 30-39 (21 to 73) and 95% at 70 or older; specificity 88% and 59%. The Gambia, sensitivity 41% at 40-49 and 85% at 70 or older; specificity 89% at 30-39 and 67% at 70 or older. Older people's pressures lie closer to the limit, which lowers specificity with any device, so this is not shown to be the cuff. The sentence "did not differ by sex or age group" is therefore wider than the paper's numbers for age too.
- Nothing was run again for a better number.

## 12. An exploratory question: is it always women who are worse off?
Asked by Uri Kartoun on 2027-01-01, after the results above were known: could the gap be larger in men in some countries or regions? No rule was set in advance, so this labels nothing and supports no claim alone.
- **Home minus monitor, systolic.** Kenya: women 2.9 (1.9 to 3.9), men 4.9 (3.2 to 6.6). The Gambia: women -1.9 (-3.2 to -0.6), men 1.9 (0.3 to 3.6). In Kenya the cuff is further off in men; in The Gambia equally far off in both, low in women and high in men.
- **Whether the two countries differ in this is not shown:** 1.8 mm Hg (-1.1 to 4.7). Diastolic pressure: no difference by sex in either.
- **Against the clinic cuff in US adults (module 7)** the direction is the other way round: there women are read 3.0 low and men right. The device, the reference, the people and the setting all differ, so the cause is open.
- **What follows:** a module must not assume in advance which group is worse off. The public NHANES files name no state or region, so the question cannot be asked inside the United States with the data used here.
