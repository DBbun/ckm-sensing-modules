# Datasheet: synthetic blood pressure readings by two methods (module 7)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the papers describe, and to see how the measure could fail when something changes. Not to learn anything about people.
- **What is in it.** 4,477 made-up adults, each with three mercury and three automated-cuff readings, traits, and the cuff size the arm needs. Seed 1. No reading is missing; the scenarios remove or change readings when they run.
- **How it was made.** Shares and mean differences come from Ostchega et al., 2021 and 2022. What those papers do not report was measured by DBbun in the public NHANES 2017-2018 files, as aggregates with no cell under 30 people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is.** The 12 values it was built from come out right. Of 57 values held out, the first version matched 28. After one change, made because that score was low, it matches 25. The change is kept because it is right (both methods have the same spread in the real data), not because it helps the score.
- **Known biases.** Too many people are near or above the limits: 52% have hypertension by mercury (adjusted for age), against 45% in the source. Real pressure is not a normal curve, and here treatment is unrelated to pressure, which it is not in life. The sample has no clustering, so its intervals are narrower than the survey's. Differences by age and race come only from sex and cuff size, so they are weaker than in the source. The error by cuff size is the source's, which goes by the mercury cuff; both devices have the same size here, so the error with the automated extra-large cuff is too small (4.6 mm Hg here, 11.1 in the real data). Disagreement between methods does not grow with age here; in the survey it does.
- **Do not use it** to estimate how common high blood pressure is, to compare population groups, to train a clinical model, or as evidence that a cuff is accurate.
- **Privacy.** Nothing was copied from a survey record. The inputs are group averages.
- **Terms.** Free to use with the module's code under the same license. NHANES is a public-use survey of CDC/NCHS, which did not review this work.
- **Version.** 0.3.0, 2026-12-24. The same seed gives the same file.
