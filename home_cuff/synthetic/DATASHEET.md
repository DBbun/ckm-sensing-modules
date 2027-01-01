# Datasheet: synthetic people with a blood pressure cuff at home and a daytime monitor (module 8)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the paper describes, and to see how home measurement could fail when something changes. Not to learn anything about people.
- **What is in it.** 1,279 made-up adults, one row each, modeled on two groups in rural Kenya and The Gambia: home average, daytime monitor average, days measured. Seed 1. The single home readings are not in the file; `companion.py` makes them again.
- **How it was made.** Numbers of people, share of women, averages and spreads, and days measured come from Lucinde et al., 2026. How the four averages go together, and how far one person's sessions lie apart, was measured by DBbun in the paper's open file, as correlations and spreads over hundreds of people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is: not very.** It matches all 18 values it was built from, but only 6 of 12 held out from the paper and 6 of 9 held out from DBbun's analysis of the file. Too many synthetic people have high pressure. Likely cause: real pressures have a longer upper tail than the shapes assumed here, diastolic pressure above all. Nothing was tuned afterwards.
- **Known biases.** No age, arm size, race, income or medication. Women and men do not differ, by assumption. Nobody misses a session.
- **The link between home and monitor was put in by hand.** It cannot be used to show that home cuffs are accurate.
- **Do not use it** to judge a cuff, to compare population groups, to train a clinical model, to say anything about US homes, or as evidence about any person.
- **Privacy.** Nothing was copied from a person's record. No input stands for fewer than 30 people.
- **Terms.** Free to use with the module's code under the same license. The source's file is licensed for non-commercial use in its record; none of its rows is here.
- **Version.** 0.2.0, 2027-01-01. The same seed gives the same file.
