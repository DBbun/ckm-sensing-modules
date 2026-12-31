# A second AI-ready example, for a wearable (steps dataset 1.0.0)

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

Two tables for the steps module, made by one script from the wrist monitor of NHANES 2011-2014 and open step counts (Koffman and Muschelli, PhysioNet, doi:10.13026/ram4-kc89, CC0), measured against the seven AI-ready criteria on SCHARE's slides. Rules, written first: `protocol.md`. The first example, a cuff in a clinic: `../ai_ready`.

| File | What it holds |
|---|---|
| `people.csv` (not in the repository) | 7,149 adults aged 40 and over, one row each, 68 columns |
| `days.csv` (not in the repository) | 64,341 rows: nine possible days for each adult, 21 columns |
| `data_dictionary.csv` | Every column, in the fields of SCHARE's upload wizard; the outcomes are marked |
| `BIASES.md` | 14 known biases: 1 corrected, 2 in part, 11 not corrected |
| `FIELDS.md` | How each field was made, the reason codes, and how fields and days differ by group |
| `data_manifest_monitor_days.tsv` | The CDC's four files on the monitor and its days, with SHA-256; the other files are in `../steps_mortality/data_manifest_2011_2014.tsv` |
| `results/build.json` | Checks, counts, main numbers, hashes of the tables and of the source files |
| `results/scaling.json` | Mean and SD of the training part, for whoever trains a model |

## Result
All 26 checks hold. The module's numbers come out of the two tables alone: 7,149, 6,277, 6,099 and 6,088 adults, 802 deaths, mean steps 8,626 (main algorithm) and 11,584 (second), and all eight hazard ratios with their intervals, equal at three decimals (main: 0.49, 0.41 to 0.58).

- **False zeros.** On 1,315 recorded days there is not one waking minute with the monitor on. Steps are empty there, not 0.
- **Who is missing.** 14.8% of the adults are not in the main sample: 12.6% of non-Hispanic White and 22.7% of non-Hispanic Asian adults. By income there is little difference (14.6% and 15.0%).
- **The second weight** changes little: mean steps 8,648, the same hazard ratio.
- **The algorithm matters more:** on the same valid days the median is 7,742 steps with one and 11,076 with the other.

## Limits
- Made and checked by DBbun's own code. SCHARE has not reviewed it. The survival model of the module was fitted to it as a check; no prediction model was trained.
- Why a person has no monitor data (12.2%) is not in the public files.
- Of SCHARE's own column labels, five are used; `education` is filled for 14.4% of adults only, because most of the survey's answers cover several of the core element's answers.
- `waking_wear_minutes` follows the module (from each minute, without flagged minutes); asleep, off and unknown come from the CDC day file. The two sources give the same waking minutes on 96.8% of days.
- "The same bytes" was tested on one computer.
- The seven criteria come from slides; the written requirements should be compared before a deposit.
- In the first build one check failed: the range written for months of follow-up ended at 110, and the data go a little beyond. The range is now 0 to 120. The hazard ratios are now compared at three decimals and not at two (a rounding step had shown 0.59 for the published 0.58), and the bias list names the groups with the lowest and highest share. The tables did not change.

## Run
```
python -I -X utf8 ai_ready_steps/ai_ready_steps.py test
python -I steps_mortality/fetch_2011_2014.py <steps folder>
python -I steps_mortality/independent.py days <steps folder>
python -I steps_mortality/fetch_2011_2014.py <monitor folder> ai_ready_steps/data_manifest_monitor_days.tsv
python -I -X utf8 ai_ready_steps/ai_ready_steps.py build <steps folder> <monitor folder> <folder outside the repository>
```
`test` needs no data. The first three lines after it download the public files and turn minutes into days.
