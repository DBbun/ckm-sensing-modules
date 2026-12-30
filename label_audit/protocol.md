# Two corrections: the group labels, and the claims (rules written before the code, 2026-12-29)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Both faults were found by an outside review (ChatGPT).

**These are corrections, not rules set in advance of the results.** Every group's own estimate and every claim's outcome has been known for days. From them it can already be foreseen, for example, that women and men will differ by about 3 mm Hg on the automated cuff. The new labels have not been computed.

## Part 1. Group labels
**What was wrong.** The old label asked whether a group's 95% interval lies inside a margin around the overall average. It treated that average as exact, although it has its own uncertainty, and the average includes the group itself. The equivalence test it cites (Schuirmann, 1987) uses the interval of a difference.

**New rule, for every label**
- **Compared:** the group with everybody else in the same grouping (people whose answer is not known are left out where the old grouping left them out).
- **Measured:** the difference between the two with its own 95% interval, from the survey design. For associations, the ratio of the two hazard ratios.
- **Margin:** the same numbers as before: 2 mm Hg; 0.5 points; a ratio of 0.80 to 1.25. No margin is changed because results are known. A group differs more from everybody else than from an average that includes it, so the same margin is now a stricter test.
- **Label:** *consistent* if the whole interval lies inside the margin, *gap* if it lies wholly outside, otherwise *unclear*. Fewer than 30 people in the group or among the others: *unclear*, too few.
- **Many labels at once:** a second label uses intervals widened for the number of different comparisons with enough people in that module (Bonferroni). A grouping with two groups is one comparison and gives the same label twice; both are kept, so that the count can be set beside the old one, and the number of different comparisons is given too.

**How the interval is made**
- *Automated cuff* (27 labels, and the 3 by the device's own cuff size with at least 30 people): the same people, weights and jackknife as before, applied to the difference.
- *GMI against HbA1c* (15 labels): Welch's interval between two sets of people; for the two sensors, worn by the same people, the paired difference.
- *Steps and mortality, NHANES 2011-2014, main step method* (16 labels): the module's own Cox model with two step curves, one for the group and one for the others, and the ratio of their hazard ratios for the same two step levels as before.
- These are the 58 labels in DBbun's challenge entry (27 + 15 + 16). By the same method, reported apart: the second step method (16 labels) and NHANES 2005-2006 (13 and 15 labels).
- *Modules built by the engine:* the 14 labels by days worn are recomputed from the published estimates of the two groups, treated as independent. The labels of who is left out (51) are recomputed from the public files if that needs no change to the engine. The engine's files are not edited here.

**Must hold, or nothing is used**
1. Each group's own estimate and interval come out as published, to the printed digits.
2. The difference equals the group's estimate minus that of the others (ratio for hazard ratios; within 3% there, because the others get one curve instead of several).
3. In a grouping of two groups the two differences are each other's opposite, and the labels agree.
4. On SYNTHETIC data with a true difference at the margin, at most 5% of the labels are *consistent*, and at most 5% are *gap*.

**The second label, distance from the reference, does not change.** It compares a group with zero, which is exact.

## Part 2. The 29 claims
**What was wrong.** A claim such as "adult women generally move more than men" was tested on one age group (40 to 49).

**Rule.** For each of the 29 claims, the sentence quoted from the paper, the claim as the module words it, and the comparison made are set side by side:
- **covers:** the comparison is the claim;
- **narrower:** the claim as worded says more than the comparison tested;
- **paper says more:** the claim as worded is covered, but the paper's sentence goes further.

For the last two, every comparison that the sentence makes and that the module's own published numbers can test is tested, by the engine's rule for claims (difference, 95% interval, the two sides treated as independent). The comparisons, fixed now:

| Claim | Comparisons |
|---|---|
| movement_wrist_age_sex c1 and c4 (women move more; the same finding from the abstract and the results) | women against men in each of the 7 age groups |
| c2, c3 (lowest at 80 and over) | 80+ against each of the 6 younger groups, men; women |
| c5 (activity declines with age) | each age group against the next older one, men and women, 12 |
| c6 (wake wear similar for both sexes) | women against men in each of the 7 age groups; also the largest difference the intervals allow, in percent |
| c7 (wake wear lowest at 80 and over) | 80+ against each of the 6 younger groups, men and women, 12 |
| c8, c9 (mean valid days between 4.2 and 6.3) | all 14 groups against both limits |
| activity_youth_6_19 c7 (White youth less vigorous activity than Black and Mexican American youth) | both |
| c8 (White children less than Black children at 6 to 11 and at 12 to 15) | both ages |
| c10 (no difference between any groups at 16 to 19) | all 3 pairs; also the largest difference the intervals allow, in percent |
| movement_wrist_week c3 and c10 (weekday-weekend difference larger for Hispanic adults) | against White, Black or other, and Asian adults |
| c5 (younger adults more active than those 60 and over) | weekdays and weekend days |
| c6 (women more active) | weekdays and weekend days |
| c7 (less active with more education) | weekdays and weekend days |

**Outcome of a claim tested in full:** *held* if every comparison holds; *held in part* if some are not certain and none is contradicted; *contradicted in part* if any clearly goes the other way. For each comparison that is not certain, it is said whether the paper's own printed numbers are certain.
"No clear difference" is not proof of similarity; such claims are marked.
The recorded results of the three modules are not changed, and no module is released again or withdrawn by this audit. If a claim is contradicted in part, the module's description must say so.

Everything is reported as it comes. No model is called when the code runs.

## Amendment to part 1, 2026-12-29, after the first run was seen
**A condition failed.** With one curve for the group and one for everybody else, the group's own hazard ratio should stay within 3% of the published one. The largest differences were 3.3% (main step method), 4.8% (second method), 3.5% and 3.3% (2005-2006). By the rule above, those step labels may not be used. The 3% is not changed.
The cause: the published model gives every group in the grouping its own curve; with one shared curve for the others, the other terms of the model shift a little.

**Change, written before it was run.** The steps labels now come from the published model itself. "Everybody else" is the average of the other groups' log hazard ratios, weighted by the weighted number of people in each; the interval uses the joint covariance of all of them. The group's own hazard ratio and interval must equal the published ones to the printed digits. The first method stays in the file as a second look, and a label is *consistent* or *gap* only if both methods say so.
In the first run all 16 labels of the main step method were *unclear*, so this change was made knowing that result.

**Two faults in the code, found by the conditions and corrected in the first run:** the step levels were rescaled in another order of the same sum, which moved one knot (a published limit came out as 1.226 instead of 1.229); and in the comparison of men with women the group's own term was dropped for one of the two sides.
**Also added:** condition 1 is now checked for the intervals of GMI, and for the intervals of who is left out, not only for the estimates.
