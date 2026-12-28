# Datasheet: simulated people of module movement_wrist_week

**SYNTHETIC. No row is a real person.** Made by DBbun's engine from its own plan (`../cohort_plan.json`). Columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the study describes, and to see how the measure reacts when something changes. Not to learn anything about people.
- **What is in it.** `SYNTHETIC_people.csv`: 6,611 simulated people. `SYNTHETIC_stream_sample.csv`: a sample of their readings. The code makes the full week for everyone when it runs.
- **How it was made.** 56 inputs are numbers printed in the study, 2 are derived from them or measured in public files, 12 are assumed. Each one with its origin: `../results/virtual_people.json`.
- **How close it is.** Of the published values it was built from, 30 of 38 come out right. Of those held out, 19 of 19. With a second random start: 28 of 38 and 18 of 19.
- **Known limits.** Links between traits that the study does not report are missing, not invented. Use it for the direction of a change, not its size.
- **Do not use it** to estimate how common anything is, to compare groups of people, to train a clinical model, or as evidence.
- **Privacy.** Nothing was copied from a survey record; the inputs are group averages.
- **Assumed inputs:**
  - joint distribution of age, sex, race, partner, schooling, income, weight_group: independent. the paper gives each one alone
  - survey design effect: 1.7. NHANES multistage clustered sampling typically widens confidence intervals by about 1.5 to 2 times versus simple random sampling
  - sleep, minutes a day: 500.0. NHANES 2011-2014 wrist sleep-wear classification averages about 8 to 8.5 hours a day in adults
  - person-to-person SD, sleep: 80.0. minutes; not reported
  - nonwear, minutes a day: 10.0. valid days allow under 72 minutes of non-wear and most valid days have very little
  - person-to-person SD, nonwear: 3.0. minutes; not reported
  - unknown, minutes a day: 5.0. valid days require at least 1380 valid minutes and unclassifiable time is usually small
  - person-to-person SD, unknown: 18.0. minutes; not reported
  - sleep with movement: -0.3. correlation between people; not reported
  - a person's weekdays with the same person's weekend days: 0.8. correlation; not reported
  - stream: sleep and unknown minutes from day to day: 50 and 8. SD in minutes; not reported
  - day-to-day spread of movement, percent: 20.0. within-person day-to-day variation of total wrist movement in adults is typically around 15 to 25 percent
