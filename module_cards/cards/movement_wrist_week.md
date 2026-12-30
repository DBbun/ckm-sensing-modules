# Module card: Movement on weekdays and at weekends, from a wrist monitor

DBbun LLC. Module `movement_wrist_week`, version 0.1.0. Status: released, reproduction only. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

Whether adults move less at weekends than on weekdays, by group, from a wrist monitor worn day and night, in MIMS units.

## What it is for
- To compare weekdays with weekends in groups of adults.
- To see what other rules for valid days would change.

## What it is not for
- Not for judging one person's week.
- Not for consumer watches: their numbers are not MIMS units.
- Not for people who need equipment to walk: the study left them out.

## Data
NHANES 2011-2014, public files; 6,611 adults aged 20 and over with at least 4 valid days, one of them at a weekend.

Source study: Differences in physical activity between weekdays and weekend days among U.S. children and adults: Cross-sectional analysis of NHANES 2011–2014 data (PMC9260628).

## Main results
- Published values that came out the same: 57 of 57.
- Of 10 claims, tested as widely as the paper words them, 10 hold.
- All adults: 13,936 MIMS units on a weekday, 13,290 at a weekend.

## Results by group
**Whom the study's rule leaves out (31% of the people examined at the study's ages), limit 5 points** (20 labels): 6 consistent, 3 gap, 11 unclear. With all labels looked at together: 0, 2, 18.
- Gap: ages 20-39, +14.1 points against everybody else (11.0 to 17.2).
- Gap: ages 60 and over, -12.2 points against everybody else (-15.5 to -9.0).
- Gap: Non-Hispanic Asian, +9.6 points against everybody else (6.5 to 12.7).

**The measure by number of days worn, limit a factor of 1.25** (4 labels): 4 consistent, 0 gap, 0 unclear. With all labels looked at together: 4, 0, 0.

Unclear for being left out: ages 40-59, Mexican American, Non-Hispanic Black, Non-Hispanic White, Other Hispanic, other or multiracial, income 1.3 to below 3.5 times poverty, income below 1.3 times poverty, some college, body mass index 30 or more, body mass index under 25.

## Who is not in the data
American Indian and Alaska Native people, Native Hawaiian and Pacific Islander people and rural people cannot be told apart in the public files.

## Limits and corrections
- Reproduction on the study's own data, not an independent check.
- **People who need special equipment to walk are left out by the study's own rule,** and the module repeats it. They move less, so the averages are slightly too high for all adults.
- Black adults and "others" are one group in the source.
- One sentence of the source also speaks of children, whom the module does not have.

## Fields that match SCHARE's core data elements
Simulated people file: `sex` to Sex at Birth: partial; `race` to Race/Ethnicity Self-Identification: partial, some values not at all; `partner` to Marital Status: no value fits; `schooling` to Education: no value fits; `income` to Annual Household Income Range: no value fits; `age_years` to Age: partial. Value by value: `../cde_map.csv`.

## How it was made
Made by DBbun's engine with one command. Language model: claude-opus-5-5 (8 calls while building, none when the module runs). Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
