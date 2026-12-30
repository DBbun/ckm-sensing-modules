# One AI-ready example, for the cuff module: rules written before the table was built (2026-12-30)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry; "module 7" is `bp_cuff`.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Why.** The entry promises data that meet SCHARE's seven AI-ready criteria (Think-a-Thon slides, July 2026, slide 34). This shows it once, for module 7 (automated cuff against mercury), on NHANES 2017-2018 public files.
**Known before writing this:** all of module 7's results, the survey codebooks, and the number of missing values in each variable. This is data preparation, not a new test of the cuff.

| SCHARE criterion | What is made |
|---|---|
| Cleaned and prepared for ML/DL | `people.csv`: one row for each adult examined; `readings.csv`: one row for each reading. One unit for each column. A split into train, validation and test that keeps each sampling unit whole. A column with skewness above 1 gets a log version. No column is scaled: the constants come from the training part only (`results/scaling.json`) |
| Missingness addressed | Every empty value has a reason code in the next column. Nothing is filled in, and a flag says so |
| Bias addressed | `BIASES.md`: each known bias, with *corrected*, *in part* or *not corrected*. A second survey weight makes up for adults without complete readings |
| Common data labels | Five columns carry SCHARE's own labels (`age`, `ageunit`, `sexatbirth`, `raceeth`, `education`; slides, February 2026, slide 91), with the element's own answers. An answer that would need a guess is left empty, with the reason |
| Documented metadata | `data_dictionary.csv` in the columns of SCHARE's upload wizard; the hash of every source file |
| Version control | A version number, and the hashes of both tables: the same files and code must give the same bytes |
| Pre-model explainability (the slides give no definition) | `FIELDS.md`: how each field was made, and how it differs by sex, age and race and ethnicity |

**Below a detection limit:** does not apply here. The one laboratory value, HbA1c, is a percentage without such a limit (NHANES documentation).

## Rules
1. **Second weight.** Among adults not known to be pregnant, those with three complete readings by both methods stand for the others of the same sex, age group and race and ethnicity (30 cells). A cell with fewer than 30 people with complete readings is joined over race and ethnicity. The main differences are reported with both weights, whatever comes out.
2. **Checks that must all pass:** (a) the module's numbers come out of the two tables alone, equal at the printed digits: 5,533, 4,689 and 4,494 people; the mean systolic and diastolic differences; women against men; BMI 30 or more; the automated extra-large cuff; (b) every column is in the dictionary and every value is allowed by it; (c) every empty value has a reason, and no filled one has; (d) two builds give the same bytes; (e) no sampling unit is in two parts of the split; (f) the second weights add up to the first in every cell.
3. **What stays where.** Both tables stay outside the repository, although the survey is public. In the repository: code, dictionary, documents, and counts and averages, none for fewer than 11 people.
4. A check that fails is reported, and the code corrected openly.

## What the entry may say
That one module has such a dataset, checked by DBbun's own code. Not that SCHARE rated or accepted it, that bias is removed, or that a model was trained on it.
