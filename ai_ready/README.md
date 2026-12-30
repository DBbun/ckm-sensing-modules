# One AI-ready example, for the cuff module (dataset 1.0.0)

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

Two tables made by one script from NHANES 2017-2018 public files, measured against the seven AI-ready criteria on SCHARE's slides. Rules, written first: `protocol.md`.

| File | What it holds |
|---|---|
| `people.csv` (not in the repository) | 5,533 adults, one row each, 73 columns |
| `readings.csv` (not in the repository) | 38,731 rows: seven possible readings for each adult |
| `data_dictionary.csv` | Every column, in the fields of SCHARE's upload wizard |
| `BIASES.md` | 12 known biases: 1 corrected, 2 in part, 9 not corrected |
| `FIELDS.md` | How each field was made, the reason codes, and how fields differ by group |
| `results/build.json` | Checks, counts, main numbers, hashes of the tables and of the source files |
| `results/scaling.json` | Mean and SD of the training part, for whoever trains a model |

## Result
All 16 checks hold. The module's numbers come out of the two tables alone: 5,533, 4,689 and 4,494 adults; mercury minus automated 1.5 mm Hg systolic (0.8 to 2.2) and -1.3 diastolic (-2.2 to -0.4); women against men 3.0; BMI 30 or more against others 3.4; extra-large automated cuff 11.1.
18.0% of adults not known to be pregnant have no complete readings by both methods (Hispanic 23.5%, non-Hispanic White 13.7%). A second weight that makes up for them leaves the main numbers as they were.

## Limits
- Made and checked by DBbun's own code. SCHARE has not reviewed it, and no model was trained on it.
- Of SCHARE's own column labels, five are used. `age` and `ageunit` are complete, `raceeth` is filled for 94.8% of adults, and `education` for 10.8% only, because most of the survey's answers cover several of the core element's answers.
- "Not reported" often means only that the public file is empty and gives no reason. This is so for all 727 adults without automated readings.
- "The same bytes" was tested on one computer; other versions of the libraries may write a last digit differently.
- The seven criteria come from slides; the written requirements should be compared before a deposit.
- The first two runs stopped on faults in the code (a missing dictionary entry, a missing range), before any result was printed. `BIASES.md` and the reason codes were added to the output afterward; the tables did not change.

## Run
```
python -I -X utf8 ai_ready/ai_ready.py test
python -I -X utf8 ai_ready/ai_ready.py build <folder with the NHANES files> <folder outside the repository>
```
