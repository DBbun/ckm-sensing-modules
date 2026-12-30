# Second label for device modules: distance from the reference

Written 2026-12-23, before the code and before the run. **Added after the first results:** the group differences and intervals of both modules below have been known since 2026-12-20, and an internal review (AI reviewers) pointed out the problem with them. This label is therefore not a rule set in advance, and every place that shows it must say so.

## Why
Check 5 asks whether a group differs from the **overall value**. For a device compared with a reference, that is only half the question. If the device is wrong by the same amount for everyone, every group is "consistent". And a group for which the device is right can look worse than one for which it is wrong: on the automated cuff, men (0.0 mm Hg from mercury) are "insufficient evidence" and non-Hispanic Black adults (+2.1) are "consistent".

## Rule
- **Which modules:** only those that compare a device or formula with a reference in the same people: module 7 (automated cuff against mercury, mean systolic difference) and module 5 (GMI against laboratory HbA1c, mean difference). It does not apply to associations such as steps and mortality.
- **Margin:** the numbers check 5 already uses, now around **zero**: 2 mm Hg and 0.5 percentage points. No new number is chosen, because the results are known.
- **Labels,** from the group's 95% confidence interval:
  - **close to the reference:** the whole interval lies inside the margin around zero;
  - **off the reference:** the whole interval lies outside it;
  - **insufficient evidence:** the interval crosses a margin limit, or the group has fewer than 30 people. Groups under 11 people stay suppressed.
- The overall value gets the label too.
- **Check 5 does not change.** Both labels are shown for every group, side by side. Neither blocks release.

## What it does not say
It is about the average error in a group. A group can be close on average while single readings are far off. "Off the reference" on public data says nothing yet about a home cuff.

## Checks before the results are used
1. A test on made-up intervals: inside, outside on each side, crossing, touching a limit, fewer than 30 people, no interval.
2. After the rerun, every number and every check 5 label in both result files must be the same as before; only the new label is added.

**Corrected 2026-12-23, after the run:** the cuff module gave its labels from intervals rounded to one decimal. With the unrounded interval, ages 18-39 (upper limit 2.006) move from close to insufficient evidence. The glucose module already used unrounded intervals.

**Clarified 2026-12-24:** "cuff size" in module 7's check 5 groups is the size of the mercury cuff, as in its source. By the automated device's own cuff, the extra-large size is off the reference by 11.1 mm Hg (bp_cuff/automated_cuff_protocol.md).

**Clarified 2026-12-29:** check 5 now compares a group with everybody else instead of the overall value (label_audit/README.md). The sentence "Check 5 does not change" above is about what this second label did on 2026-12-23. The second label itself is unchanged, and the reason for it still holds: a device that is wrong by the same amount for everyone shows no difference between groups.
