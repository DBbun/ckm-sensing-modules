# Datasheet: synthetic people with a glucose sensor and an HbA1c test (module 5)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the paper describes, and to see how the measure could fail when something changes. Not to learn anything about people.
- **What is in it.** 528 made-up people with diabetes, one row each: HbA1c, days worn and the measures worked out from their simulated readings (one every 5 minutes, 13 to 89 days). Seed 1. The readings themselves are not in the file; `companion.py` makes them again.
- **How it was made.** The formula, the share of people who differ by 0.5 points or more, and the days of readings come from Bergenstal et al., 2018. How glucose moves within a day and between days was measured by DBbun in two open datasets, as averages over 60 people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is.** It matches 2 of the 2 values it was built from and 8 of 9 held out. The held out values are all shares from one table and follow from one spread, so they test the shape only. **The blind score was 6 of 9:** it exposed an error in how differences were counted, in the code for real and synthetic people alike. The score above is the one after that correction (`../complete_module_protocol.md`, section 8). Nothing else was tuned.
- **Known biases.** The average and spread of glucose are assumed: the paper does not give them. Time in range follows from assumptions and is not a finding. No age, sex, race or ethnicity: the paper reports no result by group. Nobody has a missing reading, a wrong HbA1c or a changed red cell life span.
- **The link between glucose and HbA1c was put in by hand.** It cannot be used to show that GMI is accurate.
- **Do not use it** to judge a sensor, to compare population groups, to train a clinical model, or as evidence about any person.
- **Privacy.** Nothing was copied from a person's record. The inputs are averages over 59 or 60 people.
- **Terms.** Free to use with the module's code under the same license. One of the two datasets behind the averages, CGMacros, is licensed for non-commercial use only; none of its records is here.
- **Version.** 0.2.0, 2027-01-01. The same seed gives the same file.
