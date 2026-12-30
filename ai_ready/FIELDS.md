# How each field was made, and how it differs by group (dataset 1.0.0)

Written by `ai_ready.py`. NHANES 2017-2018, adults 18 and over who were examined. Averages and shares use the survey weight; "empty" is a plain share of people. Fewer than 11 people: not shown. SCHARE's slides ask for "pre-model explainability" without defining it; this page is DBbun's reading of it: before any model, a reader can see where a field comes from and for whom it is missing or different.

## Where each field comes from

| Field | Meaning | Made from |
|---|---|---|
| `person_id` | Survey participant number | SEQN; public, not a name or address |
| `dataset_version` | Version of this dataset | set by the code |
| `survey_weight` | Number of US adults this person stands for (people) | WTMEC2YR |
| `survey_stratum` | Sampling stratum | SDMVSTRA |
| `survey_unit` | Sampling unit in the stratum | SDMVPSU |
| `in_primary_sample` | At least one reading by each method | readings_used of both methods |
| `in_main_sample` | Three complete readings by each method, not known to be pregnant | readings, pregnant |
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
| `care_visits_past_year` | Health care visits in the past year | HUQ051 |
| `pregnant` | Pregnant at the exam | RIDEXPRG |
| `bmi_kg_m2` | Body mass index (kg/m2) | BMXBMI |
| `arm_circumference_cm` | Upper arm circumference (cm) | BMXARMC |
| `told_high_bp` | Ever told of high blood pressure | BPQ020 |
| `takes_bp_medicine` | Now takes prescribed medicine for high blood pressure | BPQ050A |
| `told_diabetes` | Ever told of diabetes | DIQ010 |
| `hba1c_percent` | HbA1c (%) | LBXGH |
| `mercury_device` | Mercury: device and who used it | NHANES documentation |
| `mercury_cuff_size` | Mercury: cuff size | BPACSZ |
| `mercury_readings_used` | Mercury: readings in the mean | BPXSY1-4, BPXDI1-4 |
| `mercury_systolic_mean_mm_hg` | Mercury: mean systolic (mm Hg) | BPXSY1-4, BPXDI1-4; first three available |
| `mercury_diastolic_mean_mm_hg` | Mercury: mean diastolic (mm Hg) | BPXSY1-4, BPXDI1-4; first three available, 0 left out |
| `automated_device` | Automated: device and who used it | NHANES documentation |
| `automated_cuff_size` | Automated: cuff size | BPAOCSZ |
| `automated_readings_used` | Automated: readings in the mean | BPXOSY1-3, BPXODI1-3 |
| `automated_systolic_mean_mm_hg` | Automated: mean systolic (mm Hg) | BPXOSY1-3, BPXODI1-3; first three available |
| `automated_diastolic_mean_mm_hg` | Automated: mean diastolic (mm Hg) | BPXOSY1-3, BPXODI1-3; first three available, 0 left out |
| `systolic_difference_mm_hg` | Systolic, mercury minus automated (mm Hg) | the two means |
| `diastolic_difference_mm_hg` | Diastolic, mercury minus automated (mm Hg) | the two means |
| `minutes_between_methods` | Minutes between the two methods (minutes) | BPAOMNTS |
| `over_a_day_apart_flag` | Methods more than 24 hours apart | minutes_between_methods |
| `arm_beyond_mercury_cuff_flag` | Arm of 48 cm or more, beyond the largest mercury cuff | arm_circumference_cm |
| `mean_out_of_range_flag` | A mean outside 60-270 (systolic) or 10-160 (diastolic); kept | the four means |
| `any_value_filled_in_flag` | A value was filled in; always 0 | set by the code |
| `survey_weight_for_missing` | Survey weight that also makes up for adults without complete readings (people) | survey_weight times (all / complete) in the same sex, age group and race and ethnicity |
| `log_bmi_kg_m2` | Natural logarithm of bmi_kg_m2 | ln(bmi_kg_m2); made because its skewness is above 1 |
| `log_hba1c_percent` | Natural logarithm of hba1c_percent | ln(hba1c_percent); made because its skewness is above 1 |
| `log_mercury_systolic_mean_mm_hg` | Natural logarithm of mercury_systolic_mean_mm_hg | ln(mercury_systolic_mean_mm_hg); made because its skewness is above 1 |
| readings: `person_id` | Survey participant number | SEQN; public, not a name or address |
| readings: `dataset_version` | Version of this dataset | set by the code |
| readings: `method` | Which method | file BPX_J or BPXO_J |
| readings: `device` | Device and who used it | NHANES documentation |
| readings: `reading_number` | Order of the reading | variable name |
| readings: `systolic_mm_hg` | Systolic pressure (mm Hg) | BPXSY1-4, BPXOSY1-3 |
| readings: `diastolic_mm_hg` | Diastolic pressure (mm Hg) | BPXDI1-4, BPXODI1-3; 0 becomes empty |

## Reason codes for empty values

| Code | Meaning |
|---|---|
| `cannot_tell` | The survey could not tell |
| `could_not_obtain` | The survey marks: could not obtain |
| `do_not_know` | The person did not know |
| `does_not_apply_men` | Women only |
| `exam_no_time` | Blood pressure exam: no time |
| `exam_other_reason` | Blood pressure exam: other reason |
| `exam_refused` | Blood pressure exam: refused |
| `extra_reading_not_needed` | A fourth reading is tried only if an earlier one failed |
| `no_body_measures_exam` | No body measures exam |
| `no_fifth_sound` | Recorded as 0: the sounds never stopped, so there is no diastolic value |
| `no_single_core_answer` | The survey's answer covers several answers of the core element, or none |
| `not_asked_earlier_answer_unknown` | Not asked, because an earlier answer was unknown |
| `not_asked_never_told_high_bp` | Asked only of people told that they have high blood pressure |
| `not_asked_never_told_to_take_medicine` | Asked only of people told to take medicine |
| `not_asked_under_20` | Asked from age 20 on |
| `not_in_main_sample` | Only for people in the main sample |
| `not_released_outside_20_44` | The public file gives it for ages 20 to 44 only |
| `not_reported` | Empty in the public file, no reason given |
| `one_method_missing` | Needs a value from both methods |
| `partial_body_measures_exam` | Only part of the body measures exam was done |
| `reading_not_obtained` | Other readings by this method exist, this one does not |
| `refused` | The person refused |

## Averages by group

| Field | All | Men | Women | 18-39 | 40-59 | 60+ | Hispanic | NH Asian | NH Black | NH White | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `age` | 47.3 | 46.5 | 48.0 | 28.5 | 50.0 | 69.6 | 41.5 | 44.9 | 45.2 | 49.6 | 45.2 |
| `income_to_poverty_ratio` | 3.0 | 3.1 | 3.0 | 2.7 | 3.2 | 3.2 | 2.3 | 3.3 | 2.4 | 3.3 | 2.6 |
| `bmi_kg_m2` | 29.7 | 29.6 | 29.8 | 29.0 | 30.5 | 29.6 | 30.1 | 26.2 | 31.2 | 29.6 | 30.5 |
| `arm_circumference_cm` | 33.5 | 34.8 | 32.4 | 33.5 | 34.3 | 32.7 | 33.7 | 30.9 | 34.8 | 33.4 | 34.5 |
| `hba1c_percent` | 5.7 | 5.7 | 5.6 | 5.3 | 5.8 | 6.0 | 5.7 | 5.8 | 5.8 | 5.6 | 5.7 |
| `mercury_systolic_mean_mm_hg` | 123.4 | 124.6 | 122.2 | 115.1 | 124.1 | 133.6 | 121.1 | 122.5 | 128.2 | 123.3 | 120.9 |
| `automated_systolic_mean_mm_hg` | 121.7 | 124.4 | 119.2 | 114.0 | 122.6 | 130.7 | 119.8 | 122.4 | 126.0 | 121.6 | 119.2 |
| `systolic_difference_mm_hg` | 1.5 | 0.0 | 2.9 | 1.2 | 1.2 | 2.2 | 1.1 | 0.1 | 2.3 | 1.6 | 0.9 |
| `mercury_diastolic_mean_mm_hg` | 72.4 | 74.4 | 70.6 | 70.2 | 76.8 | 70.3 | 72.1 | 73.6 | 74.3 | 72.0 | 73.7 |
| `automated_diastolic_mean_mm_hg` | 73.9 | 75.3 | 72.5 | 71.8 | 77.3 | 72.4 | 72.9 | 74.4 | 76.6 | 73.5 | 75.1 |
| `diastolic_difference_mm_hg` | -1.4 | -1.0 | -1.7 | -1.5 | -0.7 | -2.0 | -0.8 | -0.3 | -2.2 | -1.5 | -1.3 |

## Shares by group, % of people with an answer

| Field | All | Men | Women | 18-39 | 40-59 | 60+ | Hispanic | NH Asian | NH Black | NH White | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `takes_bp_medicine` = yes | 81.8 | 80.0 | 83.4 | 43.9 | 75.8 | 92.2 | 82.5 | 87.6 | 83.8 | 80.5 | 84.8 |
| `told_high_bp` = yes | 31.7 | 33.5 | 29.9 | 12.6 | 32.3 | 56.9 | 21.5 | 26.9 | 39.6 | 33.1 | 34.3 |
| `told_diabetes` = yes | 11.2 | 12.6 | 9.9 | 2.0 | 11.2 | 23.6 | 9.8 | 11.9 | 11.1 | 11.3 | 13.9 |
| `automated_cuff_size` = extra-large | 7.3 | 7.8 | 6.9 | 8.3 | 9.1 | 4.0 | 4.5 | - | 12.4 | 7.4 | 9.1 |
| `mercury_cuff_size` = thigh | 19.8 | 22.8 | 16.9 | 20.3 | 23.4 | 14.7 | 19.2 | 6.8 | 27.4 | 19.3 | 24.3 |

## Empty, % of people

| Field | All | Men | Women | 18-39 | 40-59 | 60+ | Hispanic | NH Asian | NH Black | NH White | Other |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `education_survey` | 5.1 | 5.1 | 5.0 | 14.4 | - | - | 6.5 | 4.4 | 3.6 | 4.8 | 8.3 |
| `income_to_poverty_ratio` | 13.3 | 13.2 | 13.3 | 12.9 | 12.9 | 13.9 | 18.4 | 14.2 | 16.4 | 7.9 | 9.4 |
| `care_visits_past_year` | 0.3 | - | - | - | - | - | - | - | - | - | - |
| `bmi_kg_m2` | 1.8 | 1.8 | 1.7 | 1.3 | 1.2 | 2.7 | 2.2 | - | 1.8 | 1.7 | - |
| `arm_circumference_cm` | 5.1 | 4.3 | 5.9 | 4.6 | 3.7 | 6.8 | 5.7 | 5.9 | 5.2 | 4.3 | 5.6 |
| `told_high_bp` | - | - | - | - | - | - | - | 0.0 | 0.0 | - | 0.0 |
| `takes_bp_medicine` | 66.8 | 66.6 | 66.9 | 93.2 | 67.7 | 41.7 | 75.4 | 73.8 | 57.1 | 64.3 | 68.4 |
| `told_diabetes` | - | - | - | - | - | - | - | 0.0 | 0.0 | - | 0.0 |
| `hba1c_percent` | 4.9 | 5.2 | 4.6 | 6.4 | 4.3 | 4.1 | 3.0 | 6.9 | 7.5 | 3.6 | 4.9 |
| `mercury_cuff_size` | 3.8 | 3.5 | 4.2 | 4.2 | 3.7 | 3.7 | 5.1 | 5.2 | 3.3 | 3.0 | - |
| `mercury_systolic_mean_mm_hg` | 5.1 | 4.6 | 5.6 | 5.9 | 4.7 | 4.7 | 6.5 | 6.1 | 4.9 | 4.2 | - |
| `mercury_diastolic_mean_mm_hg` | 5.4 | 4.8 | 5.9 | 6.1 | 4.8 | 5.2 | 6.8 | 6.6 | 4.9 | 4.5 | 3.8 |
| `automated_cuff_size` | 13.1 | 11.2 | 15.0 | 14.4 | 12.0 | 12.9 | 17.9 | 15.6 | 12.5 | 9.4 | 12.2 |
| `automated_systolic_mean_mm_hg` | 13.1 | 11.2 | 15.0 | 14.4 | 12.0 | 12.9 | 17.9 | 15.6 | 12.5 | 9.4 | 12.2 |
| `automated_diastolic_mean_mm_hg` | 13.1 | 11.2 | 15.0 | 14.4 | 12.0 | 12.9 | 17.9 | 15.6 | 12.5 | 9.4 | 12.2 |
| `systolic_difference_mm_hg` | 15.3 | 12.9 | 17.4 | 17.0 | 14.3 | 14.4 | 20.8 | 17.5 | 14.7 | 11.3 | 12.5 |
| `diastolic_difference_mm_hg` | 15.5 | 13.1 | 17.7 | 17.2 | 14.4 | 14.9 | 21.1 | 18.0 | 14.7 | 11.6 | 12.8 |
| `minutes_between_methods` | 13.1 | 11.2 | 15.0 | 14.4 | 12.0 | 12.9 | 17.9 | 15.6 | 12.5 | 9.4 | 12.2 |

`takes_bp_medicine` is empty mostly because it was asked only of people told to take medicine; the module counts them as not taking it.
