# Known biases, and what was done about each (dataset 1.0.0)

Written by `ai_ready.py`; numbers from `results/build.json`. *Corrected* means that the usual method was applied, not that no bias is left.

| Bias | What was done | How large, and how |
|---|---|---|
| Some groups were sampled more than others | **corrected** | Survey weights, strata and sampling units are in the table and must be used |
| Adults without three complete readings by both methods are missing from the comparison | **in part** | 18.0% of adults not known to be pregnant: men 15.5%, women 20.3%; Hispanic 23.5%, non-Hispanic White 13.7%. A second weight lets similar people stand for them (factor 1.09 to 1.37). It moves the systolic difference from 1.5 (0.8 to 2.2) to 1.5 (0.8 to 2.1). It cannot repair a difference within the same sex, age and race and ethnicity |
| People who were not examined at all, or live in institutions | **in part** | The survey's own weights allow for people who refused; people in institutions are not in the survey |
| The person reading the mercury column rounds | **not corrected** | All mercury values are even numbers, and 18.6% end in 0 (20% expected for even numbers; automated: 10.5%, 10% expected) |
| The largest mercury cuff is too small for some arms | **not corrected** | 50 adults with an arm of 48 cm or more are flagged |
| The two methods were not always used on the same day | **not corrected** | 16 adults with more than 24 hours between them are flagged and kept, as in the module |
| Device, staff and method change together | **not corrected** | Physicians read mercury, technicians ran the automated device: a difference is not all device error |
| One device model of each kind | **not corrected** | Nothing here holds for another cuff (see ../open_cuffs) |
| Groups too broad to see everybody | **not corrected** | 288 adults are "other or multiracial", among them American Indian and Alaska Native people; no core answer is given for them |
| Ages from 80 and incomes from 5 times the poverty line are cut off | **not corrected** | 382 and 821 adults, flagged |
| High blood pressure, medicine and diabetes are self-reported | **not corrected** | HbA1c is given beside the diabetes answer |
| Income is missing more often in some groups | **not corrected** | 13.3% have none; by group in FIELDS.md. Not filled in |

12 biases: 1 corrected, 2 in part, 9 not corrected.
