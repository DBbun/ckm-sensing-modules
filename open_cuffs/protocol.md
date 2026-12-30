# Two open cuff datasets: rules written before the data files were downloaded (2026-12-30)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry and "the draft" is its draft; "module 7" is `bp_cuff`.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** Module 7 compares an automated cuff with mercury in one survey, run by trained staff. The draft says that home cuffs are untested because no open data were found. Two open datasets have now been found.

| | Part A: a cuff used at home | Part B: an automated cuff against a listener |
|---|---|---|
| Data | Harvard Dataverse, doi:10.7910/DVN/5EEUGH, CC BY-NC 4.0, five files, about 0.3 MB | OSC-AUS-BPM v2, Zenodo, doi:10.5281/zenodo.20627164, CC BY 4.0, 15.5 MB |
| Paper | Lancet Glob Health 2026, PMID 42994443, doi:10.1016/j.langlo.2026.104097 (CC BY 4.0) | none found |
| Compared | Home average (Omron M7 Intelli IT; first day left out) with the daytime average of a 24-hour monitor (Spacelabs 90227) | Oscillometric module (NIBP 2020 UP) and one cardiologist listening, in the same deflation |
| People | adults aged 30+, random samples, rural Kenya and The Gambia | patients of one cardiology clinic, Czech Republic |

**Known before writing this.** The full text of the paper and the README of the second dataset were read. No data file was opened. So the results by country in part A are known (sensitivity, average differences, limits of agreement), and that the paper found no difference by sex or age in its overall accuracy measure (its appendix was not read). Not known: the average differences by sex and age, the groups' intervals, the readings just under the limit, and everything in part B. All of module 7's results are known.

**Data handling.** Files stay outside the repository, on drive D. The home file has dates of birth: they become an age while the file is read and are dropped at once; never printed or stored. Only counts and averages are printed, none for fewer than 11 people. The home data carry a non-commercial license: no derived person-level file is made or shared.

## Shared rules
- **Margins, not new:** 2 mm Hg for a difference in blood pressure (module 7, check 5) and 5 percentage points for shares (step-counter test). They were chosen before these data were found.
- **Check 5 label,** on the 95% interval of the difference between a group and everybody else: *consistent* if inside the margin around zero, *gap* if wholly outside, otherwise *unclear*. Fewer than 30 people on either side: *unclear*, too few.
- **Second label,** the group's own average difference from the reference: *close* if its interval lies inside the margin around zero, *off* if wholly outside, otherwise *unclear*.
- **Many labels at once:** the main labels are also given with intervals widened for their number (Bonferroni). A gap that does not survive is "a gap only when looked at alone".
- **Intervals:** linear model with robust errors by person (CR2, Satterthwaite; `cr2` in the code). Shares alone: exact binomial.
- *Unclear* is never written as "no difference". Everything is reported as it comes, once. No setting changes after the run; a fault found later is corrected openly and both results are kept. No model is called when the code runs.

## Part A: home cuff
**Difference = home minus daytime monitor.** It is not device error alone: the two differ in time of day, activity and number of readings.

1. **Is the file read correctly?** The paper's printed numbers are computed again: people, age, sex, average pressures, shares with high pressure, the four combinations, sensitivity, specificity, predictive values, AUROC, average difference, limits of agreement and correlations, for each country; crude, and age-standardized to the WHO standard population. *Matched*: equal at the printed precision; *close*: one unit off in the last digit; otherwise *missed*. Steps 2 to 5 run only if at least 90% of the crude values are matched or close. Until then only the reading of the file may be corrected, and each correction is written down here.
2. **The paper's claims, in every group they cover.**
   - a. In Kenya home systolic pressure is higher on average than the daytime monitor.
   - b. In The Gambia no difference was observed. (The label says whether the interval also lies inside 2 mm Hg.)
   - c. In both countries home readings overestimate high and underestimate low systolic pressure (the correlation between difference and mean, with its interval).
   - d. In both countries more than 70% of the people with high daytime pressure were found.
   - e. Accuracy does not differ by sex or age. It *holds* only if every sensitivity and specificity label for sex and age is *consistent*; *contradicted* if any is a *gap*; otherwise *unclear*.
   A claim about a direction holds if the 95% interval lies wholly on that side, is contradicted if wholly on the other side, and is otherwise unclear.
3. **Is the home cuff equally right for everybody?** Groups: women and men; 60 or older and under 60; the two countries. Differences by sex and age are adjusted for country. Measures: average systolic difference, average diastolic difference, sensitivity and specificity at 135/85. That is 3 x 4 = **12 main labels.** The five age bands against all others (systolic difference) are extra, not main.
4. **Who is left out?** Among the records in the file, the share without valid home and monitor data (at least 3 days at home; valid monitor), by the same three groups, margin 5 points: 3 extra labels. The file may not hold everybody who was recruited (1,452).
5. **The message for readings just under the limit** (`bp_cuff/message_test.py`; today it stays off for home cuffs). Home average under the limit, systolic within 5 mm Hg of it. Same test as in module 7: the message *works* if at least 30 people get it and the interval of their share with high daytime pressure lies wholly above the interval for people with lower home readings. Limits: 135/85 for both methods (main, as in the paper) and 130/80 for both (the US home limit). Both countries together decide; each country is shown. Also shown: the share with high daytime pressure by home systolic band (under 120, 120-129, 130-134, 135-139, 140-149, 150 or more).

## Part B: automated cuff against a listener
**Difference = listener minus device,** the same direction as module 7 (mercury minus automated).

1. **Is the file read correctly?** 1,319 readings, 247 people, both values present in every reading, systolic above diastolic. If not: stop.
2. **Do module 7's findings hold in other people, with another device?** One value for each person: the average of that person's differences.
   - a. The device reads systolic lower than the reference (difference above 0).
   - b. It reads diastolic higher (difference below 0).
   - c. The systolic difference is larger in women than in men.
   - d. It is larger at BMI 30 or more than below 30.
   - e. It is larger at an arm of 42 cm or more than below.
   *Holds*, *contradicted* and *unclear* as in part A; fewer than 30 people on a side: *unclear*, too few. Beside each: is the size within 2 mm Hg of module 7's (interval of the difference between the two studies)?
3. **Check 5 labels** (systolic; margin 2): sex; 60 or older and under 60; BMI 30 or more and below 30; arm 42 cm or more and below; any recorded rhythm disorder and none. **5 main labels.** Extra: every cuff type with at least 30 people against the others; diastolic for the same five.
4. **Second ways:** all readings, with errors clustered by person; the first reading of each person only; without readings whose pressure the authors corrected. If the label of a main result differs in the first of these, the label is *unclear*; the other two are shown.
5. Shown without a label: average and standard deviation of the differences over all readings; the share of listener values that end in 0.

The names of columns and categories are looked at first (`read`: names, codes, counts, missing values; no comparison). How they map to the groups above is written below before the comparison is run.

## Must hold on SYNTHETIC data before the real run
1. Two identical methods: every difference 0, sensitivity and specificity 100%, no gap.
2. A built-in group difference of exactly the margin is called *consistent* in at most 5% and *gap* in at most 5% of 1,000 samples; a difference of 0 gives an interval that holds 0 in 93% to 97%.
3. If the countries differ, and one has more women, the sex difference adjusted for country is 0 on average (within 0.1).
4. The sign is right: a home cuff that reads 5 higher gives +5 in part A; a device that reads 5 lower gives +5 in part B.
5. Dates of birth do not leave the reader.

## What the entry may say, set now
- Part A is a reproduction of the paper plus a new analysis of the same open data. It is not an independent check of a DBbun module and not yet a complete module 8. Part B is a check of module 7's findings on open data its source did not use, with **another device and other people**: if a finding fails, it does not carry over to that setting; it is not shown to be wrong in NHANES.
- May not say: that any cuff is accurate, validated or safe; anything about US adults, race, ethnicity or income; that the home difference is device error; how the clinic patients represent anybody else.
- The paper's findings are credited to its authors.
- If most main labels are *unclear*, the entry says so first.
- Statements in the draft that no open data exist are corrected whatever the result. The message for home cuffs changes only if step A5 says that it works at the main limit, and even then only as "shown in one study in rural Kenya and The Gambia".

---
## Added after the clinic file was read, before any comparison (2026-12-30)
Looked at: names, codes, counts and missing values only. File: `osc_aus_bpm_dataset_v2.json`, 15,439,683 bytes, MD5 b5adcbd90920e88bebe1ad376127a38f (equal to the Zenodo record); 1,319 readings, 247 people.
- **Mapping.** Listener: `sysPressureA`, `diasPressureA`. Device: `sysPressureO`, `diasPressureO`. Person: `personalId`. Order: `creationDate`, then `id`. Rhythm disorder: `rhythmDisorders` other than "sinus rhythm" (the only other code is "AF/AFL"). Corrected pressure: `correctedVariables` names a listener pressure (11 entries).
- **One value for each person.** Age, BMI, arm, cuff and rhythm can change between visits. Each person gets the first recorded value, for all their readings.
- **What the counts already say.** 119 of 247 are women, 202 are 60 or older, 89 have a BMI of 30 or more. Fewer than 11 people have an arm of 42 cm or more, or a large cuff, and 14 have a rhythm disorder. So finding 2e and two of the five main labels will be *unclear*, too few people, whatever the values are. In other words this file cannot test module 7's largest error, the one with the extra-large cuff.
- **One extra group, not main:** arm 32 cm or more (55 people by the first reading) and below. Module 7's automated device takes its large cuff from 32 cm on; here most of these people had the standard cuff.
- **Part A waits.** Harvard Dataverse shows its license terms before a download, and they had not yet been accepted. No home file was downloaded.

---
## Added after the home files were read, before any comparison (2026-12-30)
Uri Kartoun decided to use the files under the terms of their record and downloaded them. The record says CC BY-NC 4.0; the authors' own readme inside it says CC BY 4.0. The stricter one is followed: the source is credited, the analysis is open and free to all, and no person-level file is shared. The checksums agree with the record (`Accuracy of HBPM_Dataset_anon.csv`: MD5 6df93c3281bc592c2a35be48b1d20067). Looked at: the readme, the codebook, the authors' Stata code, names, codes and counts.

- **No age.** The codebook and the record list date of birth and date of enrolment; the published files hold neither, nor an age. So the following cannot be done: the printed values on age and every age-standardized value (step 1), the age groups (steps 3 and 4), the age bands, and the age half of claim e. The main labels fall from 12 to **8** (women; Kenya; four measures each). Claim e is tested for sex only and is named so. The rule on dates of birth has nothing to act on.
- **The paper's rule for a valid monitor is not the one behind its numbers.** The text says at least 20 daytime and 7 night readings (and 70% of those programmed). With 3 days at home (6 readings, as in the authors' code) that gives at most 695 people in Kenya and 567 in The Gambia. The authors' code asks for 10 and 5, and gives 696 and 583, the printed numbers. **The main run follows the code**, because the aim of step 1 is to rerun the printed result. The whole analysis is also shown under the rule in the text (second way; no label changes the main one, but every label that differs is reported). The 90% rule of step 1 is applied to the main way only: it asks whether the file is read correctly, and both ways read it alike.
- **Mapping.** Home: `overall_home_sbp`, `overall_home_dbp` (first day already left out, by the paper). Monitor: `sbp_awake`, `dbp_awake`. Valid: home average present, `overall_home_readings` 6 or more, `awake_readings` 10 or more, `asleep_readings` 5 or more. Women: `sex` = "f". Country: `country`.
- **Who is left out (step 4)** is among the 1,377 records in the file.
