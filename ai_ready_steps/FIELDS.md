# How each field was made, and how it differs by group (steps dataset 1.0.0)

Written by `ai_ready_steps.py`. NHANES 2011-2014, adults 40 and over who were examined. Averages and shares use the survey weight; "empty" and day shares are plain. Under 11 people on either side: not shown. SCHARE's slides do not define "pre-model explainability"; this page is DBbun's reading of it.

## Where each field comes from

| Field | Meaning | Made from |
|---|---|---|
| `person_id` | Survey participant number | SEQN; public, not a name or address |
| `dataset_version` | Version of this dataset | set by the code |
| `survey_cycle` | Survey years | file name |
| `survey_weight` | Number of US adults this person stands for, both cycles together (people) | WTMEC2YR / 2 |
| `survey_stratum` | Sampling stratum | SDMVSTRA |
| `survey_unit` | Sampling unit in the stratum | SDMVPSU |
| `in_main_sample` | At least one valid day, and follow-up known | days table, linked mortality file |
| `split` | Part for training, validation or test | whole sampling units, fixed random order |
| `age` | Age. SCHARE core element Age (years) | RIDAGEYR; 80 means 80 or over |
| `ageunit` | SCHARE core element Age Units | always Years |
| `age_topcoded_flag` | Age is 80 or over | RIDAGEYR |
| `sex` | Sex, as asked in the survey | RIAGENDR |
| `sexatbirth` | SCHARE core element Sex at Birth. Partial match: the survey did not ask about birth | RIAGENDR |
| `race_hispanic_origin` | Race and Hispanic origin, the survey's six groups | RIDRETH3 |
| `raceeth` | SCHARE core element Race/Ethnicity. Partial match: one answer only | RIDRETH3 |
| `education_survey` | Highest education, the survey's five answers | DMDEDUC2 |
| `education` | SCHARE core element Education, only where one answer fits | DMDEDUC2 |
| `income_to_poverty_ratio` | Family income divided by the poverty line | INDFMPIR; 5 means 5 or more |
| `income_topcoded_flag` | Ratio is 5 or more | INDFMPIR |
| `bmi_kg_m2` | Body mass index (kg/m2) | BMXBMI |
| `smoking` | Smoking | SMQ020, SMQ040 |
| `alcohol` | Drinking, past 12 months | ALQ101, ALQ110, ALQ120Q |
| `health_self_rated` | General health, in the person's words | HSD010 |
| `told_diabetes` | Ever told of diabetes | DIQ010 |
| `walking_difficulty` | Difficulty walking a quarter mile or up ten steps | PFQ061B, PFQ061C; asked from age 60 on, and of younger people who reported a limitation |
| `told_stroke` | Ever told of stroke | MCQ160F |
| `told_coronary_heart_disease` | Ever told of coronary heart disease | MCQ160C |
| `told_heart_failure` | Ever told of heart failure | MCQ160B |
| `told_emphysema` | Ever told of emphysema | MCQ160G |
| `told_cancer` | Ever told of cancer | MCQ220 |
| `bronchitis` | Chronic bronchitis | MCQ160K, MCQ170K |
| `monitor_data` | Monitor data exist | PAXSTS |
| `monitor_on_nondominant_hand` | Worn on the hand that is used less, as asked | PAXHAND |
| `days_with_record` | Days with any record (days) | days table |
| `valid_days` | Valid days (days) | days table, day_status |
| `steps_main_median_per_day` | Steps a day, main algorithm (stepcount, SSL version) (steps) | median over valid days |
| `steps_second_median_per_day` | Steps a day, second algorithm (ActiLife) (steps) | median over valid days |
| `waking_wear_hours_per_day` | Hours awake with the monitor on (hours) | mean over valid days |
| `mortality_linked` | Could be linked to death records | ELIGSTAT |
| `outcome_died` | OUTCOME: died by the end of 2019 | MORTSTAT |
| `outcome_followup_months` | OUTCOME: months from the interview to death or the end of 2019 (months) | PERMTH_INT |
| `any_value_filled_in_flag` | A value was filled in; always 0 | set by the code |
| `survey_weight_for_missing` | Survey weight that also makes up for adults who are not in the main sample (people) | survey_weight times (all / main sample) in the same sex, age group and race and Hispanic origin |
| `log_bmi_kg_m2` | Natural logarithm of bmi_kg_m2 | ln(bmi_kg_m2); made because its skewness is above 1 |
| days: `person_id` | Survey participant number | SEQN; public, not a name or address |
| days: `dataset_version` | Version of this dataset | set by the code |
| days: `day_number` | Calendar day of the recording; 1 is the day of the exam | PAXDAYD |
| days: `day_status` | Whether the day counts, or why not | minutes_recorded, waking_wear_minutes, PAXSTS |
| days: `weekday` | Day of the week | PAXDAYWD |
| days: `minutes_recorded` | Minutes with a record (minutes) | step count files |
| days: `waking_wear_minutes` | Minutes awake with the monitor on, without a quality flag (minutes) | PAXPREDM, PAXFLGSM for each minute |
| days: `sleep_wear_minutes` | Minutes asleep with the monitor on (minutes) | PAXSWMD, CDC day file |
| days: `non_wear_minutes` | Minutes with the monitor off (minutes) | PAXNWMD, CDC day file |
| days: `unknown_wear_minutes` | Minutes that the survey could not classify (minutes) | PAXUMD, CDC day file |
| days: `steps_main` | Steps, main algorithm (stepcount, SSL version) (steps) | scsslsteps for each minute worn and not flagged |
| days: `steps_second` | Steps, second algorithm (ActiLife) (steps) | actisteps for each minute worn and not flagged |
| days: `over_30000_steps_flag` | More than 30,000 steps by either algorithm; kept | steps_main, steps_second |

## Reason codes for empty values

| Code | Meaning |
|---|---|
| `do_not_know` | The person did not know |
| `hand_unknown` | The survey marks: unknown |
| `no_body_measures_exam` | No body measures exam |
| `no_monitor_data` | No monitor data. The survey names refusal, a monitor not sent back and damage, and does not say which |
| `no_record_for_this_day` | The monitor's record ended before this day |
| `no_single_core_answer` | The survey's answer covers several answers of the core element, or none |
| `no_valid_day` | Monitor data, but no valid day |
| `no_waking_wear` | Not one waking minute with the monitor on, so steps are unknown, not 0 |
| `not_eligible_for_linkage` | The person could not be linked to death records |
| `not_in_main_sample` | Only for people in the main sample |
| `not_reported` | Empty in the public file, no reason given |
| `partial_body_measures_exam` | Only part of the body measures exam was done |
| `refused` | The person refused |

## Averages by group

| Field | All | Men | Women | 40-59 | 60-69 | 70+ | NH White | NH Black | NH Asian | Mexican American | Other | Income < 1.3 | Income 3.5+ | Difficulty walking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `age` | 57.8 | 57.3 | 58.2 | 49.5 | 64.0 | 76.1 | 58.9 | 56.1 | 55.8 | 52.7 | 55.0 | 57.7 | 56.7 | 64.4 |
| `income_to_poverty_ratio` | 3.1 | 3.2 | 3.0 | 3.1 | 3.2 | 2.8 | 3.3 | 2.4 | 3.2 | 2.0 | 2.4 | 0.8 | 4.7 | 2.3 |
| `bmi_kg_m2` | 29.3 | 29.1 | 29.6 | 29.6 | 29.5 | 28.3 | 29.2 | 31.2 | 25.0 | 30.7 | 29.6 | 29.7 | 28.9 | 31.4 |
| `valid_days` | 5.6 | 5.5 | 5.7 | 5.5 | 5.8 | 5.6 | 5.7 | 5.5 | 5.0 | 5.4 | 5.5 | 5.5 | 5.7 | 5.7 |
| `waking_wear_hours_per_day` | 14.9 | 14.8 | 14.9 | 15.2 | 14.8 | 14.0 | 14.7 | 15.2 | 15.1 | 15.3 | 15.2 | 14.9 | 14.9 | 14.5 |
| `steps_main_median_per_day` | 8,629.4 | 9,479.2 | 7,885.6 | 9,663.5 | 8,415.4 | 5,744.6 | 8,366.9 | 8,241.1 | 9,360.2 | 10,877.1 | 9,569.1 | 7,985.0 | 8,901.2 | 6,090.3 |
| `steps_second_median_per_day` | 11,585.9 | 11,962.5 | 11,256.2 | 12,681.3 | 11,310.3 | 8,586.3 | 11,193.4 | 11,550.4 | 12,564.8 | 14,277.5 | 12,788.4 | 11,348.0 | 11,546.5 | 9,405.5 |

## Shares by group, % of people with an answer

| Field | All | Men | Women | 40-59 | 60-69 | 70+ | NH White | NH Black | NH Asian | Mexican American | Other | Income < 1.3 | Income 3.5+ | Difficulty walking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `health_self_rated` = fair/poor | 20.5 | 19.3 | 21.5 | 19.6 | 20.0 | 23.6 | 16.5 | 29.3 | 17.0 | 41.8 | 32.0 | 39.6 | 10.3 | 41.5 |
| `walking_difficulty` = yes | 11.3 | 9.2 | 13.2 | 6.5 | 15.4 | 21.3 | 12.0 | 12.3 | 6.7 | 7.4 | 9.3 | 19.0 | 5.8 | 100.0 |
| `told_diabetes` = yes | 14.2 | 14.9 | 13.5 | 10.2 | 19.2 | 20.6 | 12.2 | 20.9 | 15.1 | 20.3 | 17.6 | 20.3 | 10.0 | 25.0 |
| `smoking` = current | 18.3 | 20.5 | 16.4 | 23.3 | 15.4 | 6.5 | 18.2 | 24.3 | 6.8 | 15.1 | 21.2 | 31.6 | 9.9 | 25.7 |
| `outcome_died` = yes | 11.0 | 11.9 | 10.2 | 4.1 | 8.7 | 34.7 | 12.1 | 11.4 | 5.3 | 6.1 | 7.5 | 17.0 | 6.3 | 23.1 |

## Days by status, % of the seven full days asked for (days 2 to 8)

| Field | All | Men | Women | 40-59 | 60-69 | 70+ | NH White | NH Black | NH Asian | Mexican American | Other | Income < 1.3 | Income 3.5+ | Difficulty walking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| valid | 77.7 | 76.4 | 78.8 | 76.8 | 79.7 | 77.4 | 79.8 | 78.2 | 70.9 | 76.6 | 77.1 | 77.3 | 79.1 | 79.0 |
| under 24 hours recorded | 0.4 | 0.4 | 0.4 | 0.4 | 0.4 | 0.4 | 0.4 | 0.4 | 0.3 | 0.3 | 0.6 | 0.4 | 0.4 | 0.5 |
| under 10 hours awake and worn | 8.7 | 9.3 | 8.1 | 9.2 | 6.9 | 9.5 | 8.9 | 10.3 | 7.3 | 6.7 | 8.1 | 9.7 | 6.8 | 9.3 |
| no record for this day | 1.0 | 1.0 | 1.1 | 1.0 | 1.1 | 1.0 | 0.9 | 1.1 | 1.3 | 0.6 | 1.4 | 1.3 | 0.8 | 1.3 |
| no monitor data | 12.2 | 12.9 | 11.6 | 12.6 | 11.9 | 11.7 | 9.9 | 10.0 | 20.2 | 15.9 | 12.9 | 11.3 | 12.9 | 9.9 |

## Empty, % of people

| Field | All | Men | Women | 40-59 | 60-69 | 70+ | NH White | NH Black | NH Asian | Mexican American | Other | Income < 1.3 | Income 3.5+ | Difficulty walking |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `education_survey` | - | - | - | 0.0 | - | - | - | - | 0.0 | 0.0 | - | - | 0.0 | 0.0 |
| `income_to_poverty_ratio` | 8.7 | 8.8 | 8.6 | 8.2 | 8.5 | 10.1 | 5.6 | 9.4 | 12.0 | 12.7 | 11.0 | 0.0 | 0.0 | 7.0 |
| `bmi_kg_m2` | 1.7 | 1.6 | 1.9 | 1.3 | 1.5 | 3.0 | 1.9 | 1.6 | 1.9 | 2.5 | - | 1.9 | 1.2 | - |
| `smoking` | - | - | - | - | - | - | - | - | - | 0.0 | 0.0 | - | - | 0.0 |
| `alcohol` | 9.8 | 9.4 | 10.2 | 12.9 | 5.2 | 8.1 | 6.8 | 10.3 | 20.0 | 12.1 | 7.2 | 12.0 | 8.1 | 8.0 |
| `health_self_rated` | 9.1 | 8.7 | 9.5 | 12.4 | 4.3 | 7.0 | 6.3 | 9.2 | 18.9 | 11.3 | 7.0 | 10.7 | 7.9 | 6.8 |
| `told_diabetes` | - | - | - | - | - | - | 0.0 | 0.0 | - | - | - | - | 0.0 | - |
| `walking_difficulty` | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| `told_stroke` | - | - | - | - | - | - | - | 0.0 | 0.0 | - | - | - | - | - |
| `told_coronary_heart_disease` | 0.5 | 0.6 | 0.3 | - | - | 1.0 | 0.5 | - | - | - | - | 0.7 | - | - |
| `told_heart_failure` | 0.3 | 0.4 | - | - | - | 0.7 | - | - | - | - | - | 0.6 | - | - |
| `told_emphysema` | - | - | - | - | - | - | - | - | 0.0 | - | - | - | - | - |
| `told_cancer` | - | - | - | - | - | 0.0 | - | 0.0 | 0.0 | - | - | - | - | - |
| `bronchitis` | 0.2 | - | - | - | - | - | - | - | - | - | - | - | - | - |
| `steps_main_median_per_day` | 14.7 | 15.5 | 13.9 | 14.9 | 14.0 | 15.0 | 12.6 | 12.8 | 22.3 | 17.6 | 15.6 | 14.5 | 14.8 | 13.3 |
| `steps_second_median_per_day` | 14.7 | 15.5 | 13.9 | 14.9 | 14.0 | 15.0 | 12.6 | 12.8 | 22.3 | 17.6 | 15.6 | 14.5 | 14.8 | 13.3 |
| `waking_wear_hours_per_day` | 14.7 | 15.5 | 13.9 | 14.9 | 14.0 | 15.0 | 12.6 | 12.8 | 22.3 | 17.6 | 15.6 | 14.5 | 14.8 | 13.3 |
| `outcome_died` | 0.2 | - | - | - | - | - | - | - | - | - | - | - | - | 0.0 |
| `outcome_followup_months` | 0.2 | - | - | - | - | - | - | - | - | - | - | - | - | 0.0 |
