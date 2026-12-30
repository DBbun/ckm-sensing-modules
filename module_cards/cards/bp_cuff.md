# Module card: Automated cuff against mercury

DBbun LLC. Module `bp_cuff`, version 0.4.1. Status: complete, reproduction only. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

How far an automated upper-arm blood pressure cuff reads from a mercury device in the same person, and whether the distance is the same in every group.

## What it is for
- To see in which groups an automated cuff may need a second reading or another check.
- To plan a test of a home cuff: which groups, which cuff sizes, how large a difference matters.

## What it is not for
- Not for judging a home cuff. The device was a clinic model used by trained staff.
- Not for diagnosing or treating anyone, and not for correcting a person's reading.
- Not for saying that race, sex or arm size causes a difference: they go together in these data.

## Data
NHANES 2017-2018, a national survey; public files. 4,689 adults with both kinds of reading (4,494 for mean differences). Device: Omron HEM-907XL.

Source study: Ostchega et al., 2022, PMC9745726, and Ostchega et al., 2021, PMID 34125665.

## Main results
- Mercury minus automated, systolic: 1.5 (0.8 to 2.2) mm Hg; diastolic: -1.3 (-2.2 to -0.4).
- Finding hypertension (130/80 or more, or taking medicine for it): of 100 people who have it by mercury the cuff finds 86; of 100 who do not, it is right for 89. Lowest: ages 18 to 39, 70 of 100. People who take medicine count as found by both devices, which raises the first number.
- Finding pressure of 140/90 or more, medicine not counted: 70 of 100 found, 95 of 100 right. Lowest: other or multiracial, 61 of 100.
- By the automated device's own extra-large cuff (299 people): 11.1 (9.0 to 13.2) mm Hg lower than mercury.

## Results by group
**The systolic difference by group, limit 2 mm Hg** (27 labels): 14 consistent, 4 gap, 9 unclear. With all labels looked at together: 4, 1, 22.
- Gap: men, -3.0 mm Hg against everybody else (-3.8 to -2.2).
- Gap: women, +3.0 mm Hg against everybody else (2.2 to 3.8).
- Gap: BMI 30 or more, +3.4 mm Hg against everybody else (2.2 to 4.6).
- Gap: extra-large mercury cuff, +4.1 mm Hg against everybody else (3.0 to 5.3).

Unclear: Non-Hispanic Asian, Non-Hispanic Black, other or multiracial, 4 or more healthcare visits a year, BMI 25 to 29.9, BMI under 25, without diabetes, with diabetes, large mercury cuff.

## Who is not in the data
American Indian and Alaska Native adults and Native Hawaiian and Pacific Islander adults are inside "other or multiracial". Rural adults are not marked. Children are not included.

## Limits and corrections
- Reproduction only. In open data on another device its main findings did not carry over: they hold for this device and this survey only (see the module's README).
- The share of high readings that are truly high (precision) is not given: the source does not report it.
- Corrected twice: which cuff the text speaks about (2026-12-24) and the group labels (2026-12-29).

## Fields that match SCHARE's core data elements
Simulated people file: `race` to Race/Ethnicity Self-Identification: partial, some values not at all; `sex` to Sex at Birth: partial; `age` to Age: partial; `treated` to Health Conditions - Medication or Other Treatments: partial, some values not at all; `diabetes` to Health Conditions - Disease Disorders: no value fits; `income_ratio` to Annual Household Income Range: no value fits; `education` to Education: no value fits. Value by value: `../cde_map.csv`.

## How it was made
Code written by Claude Code (claude-opus-5-5, claude-opus-5-6); no language model runs inside the module. Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
