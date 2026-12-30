# Module card: Daily movement by age and sex, from a wrist monitor

DBbun LLC. Module `movement_wrist_age_sex`, version 0.1.0. Status: released, reproduction only. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

How much adults move in a day by age and sex, from a wrist monitor worn day and night, in MIMS units (a measure of movement that does not depend on the maker).

## What it is for
- As a national reference for groups of adults measured with the same kind of monitor and the same units.
- To see what another rule for valid days would change.

## What it is not for
- Not for judging one person's day.
- Not for consumer watches: their numbers are not MIMS units.
- Not for steps or calories.

## Data
NHANES 2011-2014, public files; 8,675 adults aged 20 and over with at least one valid day.

Source study: U.S. Population-referenced Percentiles for Wrist-Worn Accelerometer-derived Activity (PMC8516690).

## Main results
- Published values that came out the same: 84 of 84.
- Of 9 claims, tested as widely as the paper words them, 3 hold, 4 hold in part and 2 are contradicted in part.
- Contradicted in part: that activity falls with every step in age (women aged 30 to 39 move more than women aged 20 to 29), and that men and women are awake and wearing the monitor for a similar time.

## Results by group
**Whom the study's rule leaves out (21% of the people examined at the study's ages), limit 5 points** (20 labels): 11 consistent, 3 gap, 6 unclear. With all labels looked at together: 7, 1, 12.
- Gap: ages 3-39, +9.4 points against everybody else (7.5 to 11.3).
- Gap: ages 60 and over, -8.4 points against everybody else (-10.9 to -5.9).
- Gap: body mass index under 25, +6.8 points against everybody else (5.1 to 8.5).

**The measure by number of days worn, limit a factor of 1.25** (4 labels): 4 consistent, 0 gap, 0 unclear. With all labels looked at together: 4, 0, 0.

Unclear for being left out: ages 40-59, Non-Hispanic Asian, Other Hispanic, other or multiracial, income 1.3 to below 3.5 times poverty, body mass index 30 or more.

## Who is not in the data
American Indian and Alaska Native people, Native Hawaiian and Pacific Islander people and rural people cannot be told apart in the public files.

## Limits and corrections
- Reproduction on the study's own data, not an independent check.
- The module's own file records its claims as held; tested as widely as worded, some are not. The corrected outcomes are in `../label_audit/README.md` and are the ones given here.
- The source does not report by race and ethnicity or income, so the measure itself was not compared between those groups.
- The share left out was counted from age 3, although the module is about adults; from age 20 it is 19.3%.

## Fields that match SCHARE's core data elements
Simulated people file: `sex` to Sex at Birth: partial; `age_years` to Age: partial. Value by value: `../cde_map.csv`.

## How it was made
Made by DBbun's engine with one command. Language model: claude-opus-5-5 (8 calls while building, none when the module runs). Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
