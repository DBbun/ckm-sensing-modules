# Two open cuff datasets (2026-12-30)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
**Rules:** `protocol.md`, committed before any download, and the mapping of columns before any comparison, in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. **Code:** `open_cuffs.py`. **All results:** `results/clinic.txt` and `.json`.

## Part B, run: do module 7's findings hold with another device, in other people? No
**Data:** OSC-AUS-BPM v2, doi:10.5281/zenodo.20627164 (CC BY 4.0). 247 patients of one cardiology clinic in the Czech Republic, 1,319 readings; the device (NIBP 2020 UP) and a cardiologist listening, in the same deflation. The file is not in this repository.

Reference minus device, mm Hg, 95% interval. One average for each person.

| Finding of module 7 (Omron HEM-907XL against mercury, NHANES 2017-2018) | Module 7 | Here | Outcome |
|---|---|---|---|
| a. The device reads systolic lower | 1.5 (0.8 to 2.2) | -2.7 (-3.2 to -2.2) | contradicted: it reads higher |
| b. It reads diastolic higher | -1.3 (-2.2 to -0.4) | 3.3 (2.9 to 3.7) | contradicted: it reads lower |
| c. The systolic gap is larger in women | 3.0 (2.2 to 3.8) | -0.2 (-1.2 to 0.8) | unclear in direction |
| d. It is larger at BMI 30 or more | 3.4 (2.2 to 4.6) | -1.2 (-2.3 to -0.2) | contradicted |
| e. It is larger at arms of 42 cm or more | 10.3 (8.1 to 12.6) | fewer than 11 people | cannot be tested |

- **Check 5 (margin 2):** consistent for sex and for age 60 or older; unclear for BMI, large arms and rhythm disorder (the last two have too few people). No gap. The same when all five are looked at together.
- **Second label:** the device is off its reference on average, systolic and diastolic.
- **Second ways:** all readings with errors by person, the first reading only, and without corrected readings give the same directions. Separate code that reads the file again and resamples people gives the same averages and intervals within 0.1.

## What it means
- **The error of one automated cuff cannot be moved to another.** Size, direction and the groups with the larger error all changed. So a reading must carry its device model, no fixed correction may be applied, and each device needs its own check.
- It does not show that module 7 is wrong in NHANES. Device, people, reference (a listener, not mercury read by survey physicians) and method (the same deflation, not separate readings) all differ, and the data cannot say which of them causes the change.
- The message for the extra-large cuff (`bp_cuff/message_test.py`) is neither supported nor contradicted: that cuff is almost absent here.

## Limits
One listener; 36% to 37% of the listener's values end in 0 (20% would be expected if all values were even numbers); clinic patients, most aged 60 or older; no race, ethnicity or income; not a home device; no published paper found.

## Changed after the run
Display only: when one side of a comparison has fewer than 11 people, the size of the other side and its averages are no longer printed, because the small number could be worked out from them. No result changed; the run was repeated with the same numbers. Later the function `cr2` was copied into this file from another DBbun module, so that it runs alone; every number stayed the same.

## Part A, run: a cuff used at home, against a daytime monitor
**Data:** Harvard Dataverse, doi:10.7910/DVN/5EEUGH, from Lucinde et al., Lancet Glob Health 2026 (PMID 42994443). The record says CC BY-NC 4.0, the authors' readme CC BY 4.0; the stricter one is followed. 1,377 records; 1,279 adults aged 30 or older in rural Kenya and The Gambia with valid data. After training by community health workers they measured themselves at home (Omron M7 Intelli IT) and also wore a 24-hour monitor. The files are not in this repository. **All results:** `results/home.txt` and `.json`; mapping and changes written before the comparison: end of `protocol.md`.

Home minus daytime monitor, mm Hg, 95% interval.

1. **The file is read correctly:** 114 of 118 printed values (97%) are matched or close. The four missed are the limits of agreement: the printed ones follow from 2 standard deviations, those here from 1.96.
2. **The paper's claims:**

| Claim | Here | Outcome |
|---|---|---|
| a. Kenya: home systolic is higher | 3.6 (2.7 to 4.5) | holds |
| b. The Gambia: no difference observed | -0.4 (-1.4 to 0.7) | holds, and lies inside 2 mm Hg |
| c. Home readings overestimate high and underestimate low systolic pressure | correlation 0.14 (0.07 to 0.21); 0.08 (0.00 to 0.16) | holds in both countries |
| d. More than 70% of people with high daytime pressure are found | Kenya 85.9% (80.1 to 90.6); The Gambia 73.4% (66.3 to 79.8) | holds in Kenya, unclear in The Gambia |
| e. Accuracy does not differ by sex (age: not testable) | sensitivity +1.3 points (-7.0 to 9.6), specificity +5.1 (-0.6 to 10.8), women against men | unclear |

3. **Is it equally right for everybody?** Eight main labels: 1 consistent, 1 gap, 6 unclear; the same when all are looked at together.
   - *Gap:* the systolic difference is 3.9 (2.6 to 5.3) higher in Kenya than in The Gambia, with the same device model and the same study methods.
   - *Consistent:* the diastolic difference in women and men.
   - *Unclear against the margin of 2:* the systolic difference is 2.9 (1.4 to 4.3) lower in women. The cuff is close to the monitor in women (0.8; 0.0 to 1.6) and off in men (3.5; 2.3 to 4.6).
   - Diastolic pressure at home is 3.8 (3.4 to 4.2) above the monitor for everybody: off.
4. **Left out:** 7.1% of the records have no valid data: 9.8 points fewer in Kenya than in The Gambia (gap); women and men consistent.
5. **Readings just under the limit:** at 135/85 the message *works* by the rule: 46 people (3.6%) would get it, and 28.3% of them (16.0 to 43.5) were high on the monitor, against 7.9% (6.1 to 10.1) of those with lower home readings. **At 130/80, the US limit, it does not pass** (41 people; the intervals overlap). In each country alone fewer than 30 people would get it, too few to say.

**Second way** (the paper's text asks for more monitor readings than the authors' code): 29 of 31 outcomes are the same. The country gap is a gap only when looked at alone, and the share of women left out becomes unclear.
**Added 2027-01-01 (from `../home_cuff/`):** by the paper's own measure of accuracy, AUROC, women and men do differ in Kenya: 6.7 points higher in women (0.2 to 13.2); in The Gambia -0.5 (-8.3 to 7.2). It may be chance. The paper's own appendix prints the same difference, so its sentence is wider than its numbers.
**Separate check:** plain code that reads the file again and resamples people gives the same averages, with interval ends within 0.7 mm Hg or points for the groups and 1.4 points for the message.

**What it means.** One home cuff, in trained users of two rural communities, was right on average in one country and not in the other. It says nothing about US homes, about untrained users or about other cuffs. A difference is not all device error: time of day, activity and number of readings differ too.

**Limits.** No age in the published files, so no age groups and none of the age-standardized values; no arm size, race or income; averages, not single readings. The paper's results by country were known before the run.

**Changed after the run (display only):** shares that stand for fewer than 11 people are not shown, and of the second way only the labels are stored, because the two ways differ by few people. No result changed.
