# Datasheet: synthetic people with a week of daily steps and follow-up for deaths (module 1)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the paper describes, and to see how the measure could fail when something changes. Not to learn anything about people.
- **What is in it.** 4,840 made-up adults aged 40 and over: traits, up to seven days of steps, hours worn, and whether and when the person died. Seed 1. A day without a valid record is empty, not zero.
- **How it was made.** The share of women, the average steps and the two hazard ratios come from Saint-Maurice et al., 2020. What that paper does not report was measured by DBbun in the public NHANES 2005-2006 files, as aggregates with no count under 30 people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is.** It matches 4 of the 4 values it was built from and 7 of 11 held out. Nothing was tuned after the score.
- **Known biases.** Too few deaths among people with the fewest steps: 56.2 per 1,000 person-years, 76.7 in the source. A likely reason: traits are unrelated to each other within an age group and step level, while in life illnesses come together. Rare traits follow the average of everyone where an age group has too few people. Equal weights and no clustering, so intervals are narrower than the survey's. Income is not simulated.
- **The link between steps and death was put in by hand.** It cannot be used to show that walking helps.
- **Do not use it** to estimate risk, to compare population groups, to train a clinical model, or as evidence about any device.
- **Privacy.** Nothing was copied from a survey record. The inputs are group averages.
- **Terms.** Free to use with the module's code under the same license. NHANES is a public-use survey of CDC/NCHS, which did not review this work.
- **Version.** 0.2.0, 2027-01-01. The same seed gives the same file.
