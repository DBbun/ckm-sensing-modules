# Module 1 on people the source did not use: rules written before any death was read (2026-12-22)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Question.** Saint-Maurice et al. (JAMA 2020) found, with hip monitors in NHANES 2003-2006, that adults 40 and over who walk more die less. Does that hold in NHANES 2011-2014: other people, another monitor on the wrist, later years?

**Data.** Minute-level step counts for NHANES 2011-2014 (Koffman and Muschelli, PhysioNet v1.0.3, doi:10.13026/ram4-kc89, CC0); NHANES questionnaires and exam files; public linked mortality to 2019-12-31.

**Steps.** *Main:* the open-source stepcount algorithm (SSL version). *Second:* ActiLife, from the maker of the hip monitor. Fixed before any result, because the algorithms differ widely (mean steps from 2,453 to 12,169 a day; Koffman et al., PMID 39589008).
A day counts if it has all 1,440 minutes and at least 10 hours of predicted waking wear; minutes with a quality flag or predicted non-wear are not used. Steps a day are the median over valid days; one valid day is enough, as in the source.

**Model.** The code of module 1 unchanged: weighted Cox model, spline with knots at the 5th, 50th and 95th percentiles, the same covariates (without diet), survey design. Weights are halved to pool two cycles. Follow-up is all that is public.

**Main comparison: the same place in the population, not the same number.** A wrist algorithm and a hip monitor do not count the same steps. The percentiles that 4,000, 8,000 and 12,000 steps have in module 1's NHANES 2005-2006 sample are found first, without deaths, and the steps at the same
percentiles in 2011-2014 are compared. *Second comparison:* 8,000 and 12,000 against 4,000 as printed, which asks whether the step numbers themselves carry over to a wrist device.

**What is judged**

1. The source's claims: (a) lower mortality at the two higher levels, upper 95% limit below 1 for both; (b) graded, lower at the highest; (c) crude death rates fall across the four step groups (at the matched levels); (d) steps improve the C statistic.
2. The size: the 95% interval against x0.80 to x1.25 around the source's hazard ratio (0.49 and 0.35). *Consistent* inside, *differs* entirely outside, *insufficient evidence* otherwise.
3. By group (check 5): the middle comparison in each group by age, sex, race and Hispanic origin (with non-Hispanic Asian adults, whom the older surveys did not name), income and valid days, against x0.80 to x1.25 around this survey's overall value.

**Sensitivity, reported and not judged:** without deaths and follow-up in the first 24 months (ill people walk less); 4 valid days.

**Known before writing this.** Module 1's results on 2005-2006, and the abstract of Koffman et al.: steps predict mortality in these same data for every algorithm, with hazard ratios of 0.88 to 0.96 per 500 steps. A lower mortality with more steps is therefore expected; its size at matched levels,
with the source's covariates, and by group is not known. The data are independent of the source, but others have studied this question in them.

**Limits.** Follow-up is shorter than in the source (about 6 years against 10). A wrist research monitor is not a phone or a consumer watch. Observational: walking less can be a sign of illness. The result is reported whatever it is, and no rule changes afterwards.
