# Module card: Daily steps and mortality

DBbun LLC. Module `steps_mortality`, version 0.2.0. Status: complete, with an independent check. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

How strongly the number of daily steps goes together with the risk of dying in the years after, in adults 40 and over.

## What it is for
- To test whether the published link holds in other people, years and devices.
- To see whom a rule for valid days leaves out, before using it in a study.

## What it is not for
- Not for predicting how long a person will live, and not for telling a person how many steps to take.
- Not proof that walking more prevents death: illness can also lower steps.
- Not for step counts from a phone or a consumer watch: only research monitors were used.

## Data
Built on NHANES 2005-2006 (hip monitor, 2,376 adults, 486 deaths). Checked on NHANES 2011-2014, which the source did not use (wrist monitor, 6,088 adults, 802 deaths).

Source study: Saint-Maurice et al., 2020, PMID 32207799.

## Main results
- Independent check, about 8,000 against 4,000 steps (matched levels): hazard ratio 0.49 (0.41 to 0.58); the source has 0.49.
- With a second way of counting steps from the same monitor: 0.64 (0.54 to 0.77), outside the limit for agreement. The step algorithm has to be named with every result.
- Rerun on the source's own survey: 0.40 (0.32 to 0.49).

## Results by group
**The link by group, limit a factor of 1.25** (16 labels): 0 consistent, 0 gap, 16 unclear. With all labels looked at together: 0, 0, 16.

**Whom the usual rule (4 valid days) leaves out:** 30% of adults 40 and over; 39% of those with low income against 26% with high; 34% of non-Hispanic Black against 29% of non-Hispanic White adults.

Unclear means that the data cannot tell. The hazard ratio is below 1 in every group.

## Who is not in the data
American Indian and Alaska Native adults, Native Hawaiian and Pacific Islander adults and rural adults cannot be told apart in the public files. People who used a wheelchair or could not walk got no monitor in 2005-2006.

## Limits and corrections
- Observational data.
- The rerun uses one of the source's two survey cycles.
- Simulated people show that a hidden illness alone, with no effect of steps, could give a hazard ratio of 0.58. The data cannot rule this out.
- Group labels corrected on 2026-12-29.

## Fields that match SCHARE's core data elements
Simulated people file: `sex` to Sex at Birth: partial; `age` to Age: partial; `race` to Race/Ethnicity Self-Identification: partial, some values not at all; `educ` to Education: no value fits; `smoke` to Health Conditions - Disease Disorders: partial, some values not at all; `diabetes` to Health Conditions - Disease Disorders: no value fits; `stroke` to Health Conditions - Disease Disorders: partial, some values not at all; `chd` to Health Conditions - Disease Disorders: partial, some values not at all; `chf` to Health Conditions - Disease Disorders: partial, some values not at all; `emphysema` to Health Conditions - Disease Disorders: partial, some values not at all; `cancer` to Health Conditions - Disease Disorders: partial, some values not at all; `bronchitis` to Health Conditions - Disease Disorders: partial, some values not at all. Value by value: `../cde_map.csv`.

## How it was made
Code written by Claude Code (claude-opus-5-5, claude-opus-5-6); no language model runs inside the module. Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
