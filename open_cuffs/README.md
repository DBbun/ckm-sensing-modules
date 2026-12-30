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

## Part A, not run: a cuff used at home
Harvard Dataverse, doi:10.7910/DVN/5EEUGH, is **CC BY-NC 4.0** and asks for its terms to be accepted before a download. Nothing was downloaded, so this part was not run. The paper itself is CC BY 4.0.
