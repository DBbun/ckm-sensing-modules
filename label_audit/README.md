# Corrections: group labels, and the 29 claims (2026-12-29)

DBbun LLC, SCHARE Smart Devices, Phase I. Code written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules and an amendment: `protocol.md`. Both corrections were made **after** the results were known. The faults were found by an outside review (ChatGPT).

```
python -I -X utf8 label_audit/labels.py test
python -I -X utf8 label_audit/labels.py run <data_dir>
python -I -X utf8 label_audit/claims_audit.py
python -I -X utf8 label_audit/check_modules.py
```

## 1. Group labels
The old label compared a group with the overall average as if that average were exact. The new one uses the interval of the difference between the group and everybody else. Margins are unchanged. Numbers are consistent / gap / unclear.

| | Old | New | New, all labels at once |
|---|---|---|---|
| Automated cuff against mercury | 18 / 1 / 8 | 14 / 4 / 9 | 4 / 1 / 22 |
| GMI against HbA1c | 4 / 1 / 10 | 0 / 2 / 13 | 0 / 2 / 13 |
| Steps and mortality, main step method | 2 / 0 / 14 | 0 / 0 / 16 | 0 / 0 / 16 |
| **The 58** | 24 / 2 / 32 | 14 / 6 / 38 | 4 / 3 / 51 |
| Cuff by its own cuff size | 1 / 1 / 1 | 1 / 2 / 0 | 1 / 1 / 1 |
| Steps, second step method | 3 / 0 / 13 | 2 / 0 / 14 | 0 / 0 / 16 |
| Steps, NHANES 2005-2006, both wear rules | 1 / 0 / 27 | 0 / 0 / 28 | 0 / 0 / 28 |
| Engine's modules, days worn | 14 / 0 / 0 | 12 / 0 / 2 | 12 / 0 / 2 |
| Engine's modules, who is left out | 26 / 4 / 21 | 20 / 8 / 23 | 9 / 5 / 37 |

- 13 of the 58 labels changed. 13 of the 58 have fewer than 30 people in the group or among the others, all in the GMI module.
- The 6 gaps are 4 different comparisons: women against men on the cuff (2 labels), BMI 30 or more, the extra-large mercury cuff, and the two glucose sensors against each other (2 labels).
- **Automated cuff:** the difference mercury minus automated is 3.0 mm Hg larger in women than in men (2.2 to 3.8), and 3.4 larger at BMI 30 or more than below it (2.2 to 4.6). Both were *unclear* under the old rule. Neither stays a gap when all labels are looked at together; the extra-large cuff does (4.1, 3.0 to 5.3).
- **Steps and mortality:** no group can be called consistent any more. All 16 are *unclear*.
- *Unclear* does not mean that there is no difference, and does not mean that there is one.

**What failed on the way.** The first method for the steps labels missed a condition set in advance (own hazard ratio within 3% of the published one; it was up to 3.3% off, 4.8% in the second step method). The labels now come from the published model itself. No label differs between the two methods.

**Checks.** Four tests on synthetic data hold. Each group's published estimate is matched, and its interval wherever one is computed again. The 27 cuff differences and labels were computed a second time with another formula (linearization): all agree.

## 2. The 29 claims
| Comparison against claim | Claims |
|---|---|
| covers the claim | 11 |
| narrower than the claim as worded | 9, all in `movement_wrist_age_sex` |
| covers the claim, but the paper's sentence goes further | 9 |

Tested as widely as worded: **23 held, 4 held in part, 2 contradicted in part** (recorded before: 27 of 29 held).

- **Contradicted in part, c5** (activity declines with age): women aged 30 to 39 moved more than women aged 20 to 29. 8 of 12 steps from one age group to the next hold.
- **Contradicted in part, c6** (wake wear similar for both sexes): women had 28 to 30 more minutes a day at ages 60 to 79. The intervals allow at most 5.4% at any age.
- **Held in part, c1 and c4** (women move more; one finding counted twice): 6 of 7 age groups; at 20 to 29 it is not certain here, though it is in the paper.
- **Held in part, c8 and c9** (valid days between 4.2 and 6.3): one group averages 6.28 and its interval crosses 6.3.
- Both contradictions are also in the paper's own printed numbers. The paper says "in general" and "similar"; the rerun agrees with its tables. The fault is in how the engine worded and tested the claims.
- "No clear difference" at ages 16 to 19 (`activity_youth_6_19`, c10) is not proof of similarity: the intervals allow up to 31.8%.
- One sentence (`movement_wrist_week`, c1) also speaks of children, whom the module does not have.

## What was changed, and what was not
**Changed on 2026-12-29:** the code, results, reports and FHIR export of `bp_cuff`, `cgm_gmi` and `steps_mortality`. They were run again on the same data: no estimate changed, only labels. Each module calculates the new labels with its own code, and `check_modules.py` finds them equal to the labels here, all 105. The earlier label stays beside the new one as `label_before_correction`.

**Not changed:** the files of the three modules written by DBbun's engine, which are never edited by hand; their old labels and the claims recorded as held are corrected only here. The engine's own rule for labels was corrected later the same day, for modules it builds from now on; its labels for these three modules equal the ones here. Its rule for claims was extended the same day, also for modules it builds from now on: each claim is tested in every group it covers.
