# A second AI-ready example, for a wearable: rules written before the tables were built (2026-12-30)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry; "module 1" is `steps_mortality`.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** The first example (`../ai_ready`) is a cuff in a clinic. With a wearable, what is missing is whole days, and who wears it less is not chance. This one is for module 1 (daily steps and mortality), on the wrist monitor of NHANES 2011-2014: public survey files, open step counts for each minute (Koffman and Muschelli, PhysioNet, doi:10.13026/ram4-kc89, CC0) and the public linked mortality files.
**Known before writing this:** all of module 1's results, the codebooks, the number of missing answers in each question, and simple counts of the day records (6,277 of 7,149 adults have monitor data; on 789 full days nobody is seen awake with the monitor on). This is data preparation, not a new test of steps and mortality.

**Same as the first example:** the seven criteria on SCHARE's slides (July 2026), SCHARE's own column labels, a dictionary in the fields of its upload wizard, a reason code for every empty value, nothing filled in, a log version of a column with skewness above 1, no scaling, a split that keeps sampling units whole, and hashes of the tables and the source files.

## What is new for a wearable
1. **`days.csv` has nine rows for each adult**, one for each calendar day on which the monitor could record, also when nothing was recorded. The survey asked for seven full days; days 1 and 9 are partial by design.
2. **Each day has a status:** valid; first or last day; under 24 hours recorded; under 10 hours awake with the monitor on; no record for this day; no monitor data for this person. *Valid* is the module's rule: 1,440 minutes recorded and at least 10 hours awake with the monitor on.
3. **No false zeros.** On a day without one waking minute of wear, steps are empty, with that reason, and not 0.
4. **Why a person has no monitor data is not known.** The survey names refusal, a monitor not sent back, and damage, and does not say which. The reason code says so.
5. **Two step counts** from the same monitor, side by side: the module's main algorithm (stepcount, SSL version) and ActiLife. They differ, and no "true" count is chosen.
6. **The outcome columns** (died, months of follow-up) are marked as outcomes in the dictionary, so that they do not become inputs.

## A second weight
Adults in the module's main sample stand for the others examined, of the same sex, age group (40-59, 60-69, 70 and over) and race and Hispanic origin (30 cells). A cell with fewer than 30 people in the main sample is joined over race and Hispanic origin. Reported with both weights, whatever comes out: mean steps, and the module's main hazard ratios.
**What it cannot repair:** three things that are not in the cells (income below 1.3 times the poverty line, difficulty walking, fair or poor health) are compared: everybody examined, the main sample with the first weight, and with the second.

## Checks that must all pass
(a) From the two tables alone, with the module's own model code and its published step levels: 7,149, 6,277, 6,099 and 6,088 adults, 802 deaths, the mean steps, and the hazard ratios with their intervals for both algorithms at matched and printed levels, equal at the printed digits; (b) the medians in the people table come out of the days table; (c) minutes recorded each day equal those in the CDC's own day file; (d) every column is in the dictionary and every value allowed; (e) every empty value has a reason, and no filled one has; (f) two builds give the same bytes; (g) no sampling unit in two parts of the split; (h) the second weights add up to the first in every cell; (i) nine rows for each person.

A check that fails is reported, and the code corrected openly. Both tables stay outside the repository. In the repository: counts and averages, none for fewer than 11 people.

## What the entry may say
That a second module, with a wearable, has such a dataset, checked by DBbun's own code. Not that SCHARE rated it, that bias is removed, that a research wrist monitor stands for a consumer watch, or that a model was trained on it for prediction.
