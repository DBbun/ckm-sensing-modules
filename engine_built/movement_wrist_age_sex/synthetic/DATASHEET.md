# Datasheet: simulated people of module movement_wrist_age_sex

**SYNTHETIC. No row is a real person.** Made by DBbun's engine from its own plan (`../cohort_plan.json`). Columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the study describes, and to see how the measure reacts when something changes. Not to learn anything about people.
- **What is in it.** `SYNTHETIC_people.csv`: 8,675 simulated people. `SYNTHETIC_stream_sample.csv`: a sample of their readings. The code makes the full week for everyone when it runs.
- **How it was made.** 70 inputs are numbers printed in the study, 4 are derived from them or measured in public files, 19 are assumed. Each one with its origin: `../results/virtual_people.json`.
- **How close it is.** Of the published values it was built from, 56 of 56 come out right. Of those held out, 14 of 28. With a second random start: 56 of 56 and 14 of 28.
- **Known limits.** Links between traits that the study does not report are missing, not invented. Use it for the direction of a change, not its size.
- **Do not use it** to estimate how common anything is, to compare groups of people, to train a clinical model, or as evidence.
- **Privacy.** Nothing was copied from a survey record; the inputs are group averages.
- **Assumed inputs:**
  - share age=20_29: 1371.0. sum of males 680 and females 691 aged 20–29 in Table 2: r3
  - share age=30_39: 1456.0. sum of males 702 and females 754 aged 30–39 in Table 2: r3
  - share age=40_49: 1493.0. sum of males 688 and females 805 aged 40–49 in Table 2: r3
  - share age=50_59: 1458.0. sum of males 679 and females 779 aged 50–59 in Table 2: r3
  - share age=60_69: 1485.0. sum of males 721 and females 764 aged 60–69 in Table 2: r3
  - share age=70_79: 880.0. sum of males 426 and females 454 aged 70–79 in Table 2: r3
  - share age=80plus: 532.0. sum of males 254 and females 278 aged 80+ in Table 2: r3
  - share sex=male: 4150.0. sum of male age-group counts in Table 2: r3
  - share sex=female: 4525.0. sum of female age-group counts in Table 2: r3
  - joint distribution of age, sex: independent. the paper gives each one alone
  - survey design effect: 1.3. NHANES complex multistage design typically widens standard errors by about 1.2–1.4 times
  - sleep with movement: -0.3. correlation between people; not reported
  - race: not used. the study does not report by race; the column holds one code so that a module that reads it can run
  - stream: sleep and unknown minutes from day to day: 50 and 8. SD in minutes; not reported
  - day-to-day spread of movement, percent: 25.0. typical within-person day-to-day variation of daily wrist accelerometer volume in adults
  - income: even shares. not taken from the study and not linked to movement
  - schooling: even shares. not taken from the study and not linked to movement
  - partner: even shares. not taken from the study and not linked to movement
  - weight group: even shares. not taken from the study and not linked to movement
