# Module card: Active minutes of children and teenagers, from a hip monitor

DBbun LLC. Module `activity_youth_6_19`, version 0.1.0. Status: released, reproduction only. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

Minutes a day of moderate and vigorous activity at ages 6 to 19, by age, sex and race and ethnicity, from a monitor worn at the hip.

## What it is for
- To compare groups of children in a survey, with the study's own cut points.
- To see what other rules for valid days or other cut points would change.

## What it is not for
- Not for judging one child's activity.
- Not for consumer trackers or wrist devices.
- Not for saying why groups differ.

## Data
NHANES 2003-2006, public files; 3,104 children and teenagers with at least 4 valid days.

Source study: Physical Activity in US Youth: Impact of Race/Ethnicity, Age, Gender, & Weight Status (PMC3242154).

## Main results
- Published values that came out the same: 72 of 72.
- Of 10 claims, tested as widely as the paper words them, 10 hold.
- Average: 53 minutes a day; males 62 minutes, females 44 minutes.

## Results by group
**Whom the study's rule leaves out (45% of the people examined at the study's ages), limit 5 points** (11 labels): 3 consistent, 2 gap, 6 unclear. With all labels looked at together: 2, 2, 7.
- Gap: ages 16-19, +15.9 points against everybody else (12.0 to 19.7).
- Gap: ages 6-11, -12.2 points against everybody else (-15.6 to -8.7).

**The measure by number of days worn, limit a factor of 1.25** (6 labels): 4 consistent, 0 gap, 2 unclear. With all labels looked at together: 4, 0, 2.

Unclear for being left out: ages 12-15, Mexican American, Non-Hispanic White, income 1.3 to below 3.5 times poverty, income 3.5 or more times poverty, income below 1.3 times poverty.

## Who is not in the data
American Indian and Alaska Native people, Native Hawaiian and Pacific Islander people and rural people cannot be told apart in the public files.

## Limits and corrections
- Reproduction on the study's own data, not an independent check.
- "No clear difference" at ages 16 to 19 is not proof that the groups are alike.
- Only Mexican American, non-Hispanic Black and non-Hispanic White youth: the source has no other groups.

## Fields that match SCHARE's core data elements
Simulated people file: `sex` to Sex at Birth: partial; `race` to Race/Ethnicity Self-Identification: partial; `age_years` to Age: exact. Value by value: `../cde_map.csv`.

## How it was made
Made by DBbun's engine with one command. Language model: claude-opus-5-5 (8 calls while building, none when the module runs). Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
