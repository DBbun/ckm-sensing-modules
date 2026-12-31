# Module card: Resting heart rate from a consumer smartwatch

DBbun LLC. Module `resting_hr`, version 0.2.0. Status: prototype; does not meet DBbun's release rule. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

A daily resting heart rate from a smartwatch by an open, published rule, and how far it lies from the number the maker shows.

## What it is for
- To compute the same number from any watch that gives heart rate and activity every minute.
- To see how much the number depends on the formula and on nights without the watch.

## What it is not for
- Not for judging one person's heart, and not an alarm.
- Not a test of accuracy: these data have no outside reference.
- Not for mixing the maker's number with the open one: they are two definitions.

## Data
Fitbit Sense in both. LifeSnaps, open on Zenodo: 71 volunteers in Europe, 3,479 valid dates. CGMacros, open on PhysioNet: 45 adults in California, 383 valid dates; non-commercial use only.

Source study: Speed et al., 2023, PMC10146540, and Quer et al., 2020, PMC7001906.

## Main results
- LifeSnaps: 5 of 8 published claims hold, 3 are unclear, 0 are contradicted. CGMacros: 3, 5 and 0.
- The maker's number is 11.2 (10.6 to 11.8) beats a minute above the open rule, for the same 70 people and dates.
- Leaving out the nights raises the open rule's number by 1.7 (1.4 to 2.1) beats (LifeSnaps) and 2.8 (2.3 to 3.3) (CGMacros).
- Unclear, and in the source's abstract: that most lowest values fall between 03:00 and 07:00 (52%, 47 to 56), and that the rate is lower at night than by day (0.0 (-0.6 to 0.6) with fixed night hours; 5.5 (4.8 to 6.2) with the logged sleep).

## Results by group
**The change when the night is missing (limit 2 beats), the maker's number minus the open rule (limit 2 beats) and the dates dropped by a 20-hour rule (limit 5 points)**, LifeSnaps, by sex, age and body mass index (18 labels): 4 consistent, 0 gap, 14 unclear.

Consistent: the two age groups, for the first two measures. CGMacros: all 28 labels are unclear.

## Who is not in the data
LifeSnaps does not record race, ethnicity, skin tone or health conditions; people were recruited around universities, and just over half are under 30. CGMacros does not record skin tone.

## Limits and corrections
- One maker and one model of watch.
- In 26 people of LifeSnaps the clock of the heart rate was off by whole hours on some or all dates; it was corrected by a rule written before the run, from steps, activity and sleep.
- The authors of the open rule worked for the owner of the watch's maker, which paid for their study.
- No simulated people and no standard export yet.

## Fields that match SCHARE's core data elements
This module has no person-level file, so there is nothing to map.

## How it was made
Code written by Claude Code (claude-opus-5-6); no language model runs inside the module. Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
