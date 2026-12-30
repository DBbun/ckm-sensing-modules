# Modules built by DBbun's engine

The three modules in this folder were not written by hand. DBbun's engine read a published study and made every file of a module with one
command: the code of the measure, the checks, the report, the simulated people and the FHIR export. The files are here exactly as the engine
wrote them, with their faults (listed below). The engine itself is not public; `run.py` reruns the modules without it.

| Module | Study | Data (public, CDC/NCHS) | Published values matched | Claims of the study |
|---|---|---|---|---|
| [`activity_youth_6_19`](activity_youth_6_19/) | Belcher et al., Med Sci Sports Exerc 2010 (PMID 21084930): activity at ages 6 to 19, hip monitor | NHANES 2003-2006 | 72 of 72 | 10 of 10 reproduced |
| [`movement_wrist_age_sex`](movement_wrist_age_sex/) | Belcher et al., Med Sci Sports Exerc 2021 (PMID 34115727): movement, sleep and wear of adults, wrist monitor | NHANES 2011-2014 | 84 of 84 | 7 of 9 reproduced, 1 borderline, 1 not certain |
| [`movement_wrist_week`](movement_wrist_week/) | To et al., Prev Med Rep 2022 (PMID 35813401; CC BY 4.0): movement of adults on weekdays and weekend days, wrist monitor | NHANES 2011-2014 | 57 of 57 | 10 of 10 reproduced |

A value matches if it lies inside the other's 95% confidence interval. The model that wrote the code was not shown the published results.

**What this does not show.**
- These are reproductions on the studies' own data, not independent checks.
- They are the last three of six full runs of the engine. The first three were not released: one stopped at a software fault, and in two some
  claims of the paper were not certain enough in the rerun. Three in six is not a rate.
- Only the parts named in `module.json` under `scope` were run, not the whole papers.

## Whom the studies leave out

Each report shows who does not reach the study's own rule for enough valid days (panel b of the figure; `results/check5.json`). In
`movement_wrist_week` this is 31% of the adults examined, but 40% of non-Hispanic Asian adults and 40% of those aged 20 to 39. In
`activity_youth_6_19` it is 45% overall and 56% at ages 16 to 19. People with no usable monitor data are counted as left out. The numbers do not say why.

## Run one

Python 3.11 or later with numpy, pandas and scipy.

```
python -I run.py verify
python -I run.py fetch movement_wrist_week <data_dir>
python -I run.py run movement_wrist_week <data_dir>
python -I run.py choices movement_wrist_week
python -I run.py run movement_wrist_week <data_dir> --set weekend_day_definition=fri_sat_sun
```

- `verify` compares every file with the checksum the engine wrote for it. It needs no data.
- `fetch` downloads the public files from the CDC and compares them with the ones used here: 31 MB for the two wrist modules, about 930 MB
  for `activity_youth_6_19`, whose minute-by-minute files are large (see the note on memory below).
- `run` prints every published value beside the new one.
- `--set` reruns with another reading of a rule that the paper leaves open. One option, `poststratify_to_census_totals`, needs population totals
  that are not supplied, and stops with a message.

Tested on 2026-12-28 in a fresh copy of this repository on Windows: all 72, 84 and 57 results were the same as in the released runs. The wrist modules
take a few seconds and 0.3 GB of memory. `activity_youth_6_19` took about a minute the first time on a fast computer, with 6.4 GB of memory; it needs about
7 GB of free disk space, and keeps small copies of the minute files for the next run.

The code in each `analyze.py` was written by a language model. The engine ran it in a closed container without a network; `run.py` runs it as
ordinary Python on your computer. It uses only numpy, pandas and `toolkit.py`, a small file of general survey statistics written outside the engine's runs.

## In each folder

`report/report.pdf` (start here), `analyze.py`, `open_choices.json` (what the paper does not say, and what was assumed), `source_values.json`
(the numbers read from the paper), `results/` (checks and results, aggregates only), `synthetic/` (simulated people, **not real and not
evidence**), `fhir/` (HL7 FHIR R4; 0 errors from the official validator) and `module.json` (every file's checksum and every model call).

The READMEs and reports name commands that begin with `python -I Engine/`. Those belong to the engine and do not work here; use `run.py`.
The what-if runs on simulated people also need the engine.

`cohort_source.json` of `activity_youth_6_19` is left out, because it holds two paragraphs of the paper word for word. The other modules quote
single sentences, with their place in the paper. `movement_wrist_week` holds the numbers of Table 1 of To et al., used under CC BY 4.0.

## Known faults, left as the engine wrote them

- **All three modules, check 5, numbers of people.** The numbers of people in the part on who is left out include people who were interviewed
  but not examined: 6,229 (examined: 6,045), 18,045 (17,348) and 11,329 (10,907). The percentages and labels are right.
- **`movement_wrist_age_sex`, check 5.** The share of people left out (21.2%) was counted from age 3, though the module is about adults. For
  ages 20 and over it is 19.3% (95% CI 18.0 to 20.7), calculated after the run. The 84 values are not affected.
- **`movement_wrist_age_sex`, simulated people.** They wear the monitor on more days than real people (6.0 to 6.8 against 4.7 to 6.3), so
  none of the 14 published numbers of valid days comes back.
- **`movement_wrist_age_sex`, claims.** All nine were tested on one comparison each, narrower than their words. Tested in every group they
  cover (after the run): three held, four held in part, two are contradicted in part. Activity does not fall from every age group to the
  next: women aged 30 to 39 moved more than women aged 20 to 29. Wake wear is not the same for both sexes at ages 60 to 79, where women had 28
  to 30 more minutes a day. The paper's own tables show both.
- **All three modules, check 5, labels.** They compare a group with the overall average as if it were exact. With the interval of the
  difference between the groups, 12 instead of 14 of the labels by days worn are consistent; in `activity_youth_6_19`, girls with 4 to 5
  and 6 to 7 days are not certain. Of the 51 labels of who is left out, 20 instead of 26 are consistent and 8 instead of 4 are gaps.
- **`movement_wrist_week`, simulated people.** Only 30 of the 38 values they were built from come back: the paper prints numbers of
  people, not weighted shares, and the engine used them as shares.
- **`movement_wrist_week`, title of the report.** It says "adults and children"; only adults were run.
- **`activity_youth_6_19`, title of the report.** It mentions weight, which was not tested.

## AI disclosure

claude-opus-5-5 (Anthropic) read the studies and wrote the modules' code, the plans of the simulated people and the short texts of the reports.
The engine's own code, `run.py` and this page were written with Claude Code (Anthropic, claude-opus-5-5 and claude-opus-5-6). Code, not a
model, does all calculations and checks. Uri Kartoun, PhD (DBbun LLC) chose the studies and the rules, and reviews the results.
