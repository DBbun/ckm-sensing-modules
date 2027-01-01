# Module card: Glucose management indicator from a glucose sensor

DBbun LLC. Module `cgm_gmi`, version 0.2.0. Status: complete, tested only on people the source did not study. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

How close the glucose management indicator (GMI), worked out from a continuous glucose sensor, comes to the HbA1c blood test in the same person.

## What it is for
- To see how often the sensor's number and the blood test disagree, and by how much.
- To compare two sensors worn by the same people.
- To plan a larger test by group.

## What it is not for
- Not for replacing an HbA1c test, and not for diagnosing diabetes.
- Not for saying that the number works equally well in every group: the data are too small to tell.
- One of the two datasets (CGMacros) is licensed for non-commercial use only.

## Data
BIG IDEAs and CGMacros, open on PhysioNet. 60 people with at least 7 days of data, some with diabetes, most without. Sensors: Dexcom G6 and Abbott Libre Pro.

Source study: Bergenstal et al., 2018, PMC6196826, and Battelino et al., 2019, PMC6973648.

## Main results
- GMI minus HbA1c: 0.48 (0.36 to 0.61) points on average.
- They differ by 0.5 points or more in 43% of people (32 to 56); the source found 28% in people with diabetes.
- The difference is about the same at low, middle and high glucose: 0.44, 0.53 and 0.49 points.
- In the same 45 people, Libre gives 0.77 points less than Dexcom.

## Results by group
**GMI minus HbA1c by group, limit 0.5 points** (15 labels): 0 consistent, 2 gap, 13 unclear. With all labels looked at together: 0, 2, 13.
- Gap: Dexcom G6, +0.77 points against the other sensor (0.65 to 0.89).
- Gap: Abbott Libre Pro, -0.77 points against the other sensor (-0.89 to -0.65).

Unclear: all the other groups. In 13 of the 15 labels one side has fewer than 30 people.

## Who is not in the data
Groups with fewer than 11 people are not shown. People without internet, a phone or a way to join a study are not in the data.

## Limits and corrections
- Records of about 8 to 10 days; the source asks for more.
- HbA1c was measured once, when people joined.
- The limit for groups is wide: a true difference of 0.4 points between groups would be called consistent in 77 of 100 simulated draws with 300 people.
- Corrected on 2027-01-01, after the results were known: differences are no longer rounded before they are counted (52% before, 43% now), and the statement that the number is worse for people with normal glucose is withdrawn.
- Group labels corrected on 2026-12-29.

## Fields that match SCHARE's core data elements
The simulated people file has no age, sex or other trait, because the paper reports nothing by group. HbA1c and the sensor's measures were not compared: one of the core elements not read yet may fit.

## How it was made
Code written by Claude Code (claude-opus-5-5, claude-opus-5-6); no language model runs inside the module. Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
