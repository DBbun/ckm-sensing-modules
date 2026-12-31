# Module 4: resting heart rate from a consumer smartwatch. Rules written before the code and the run (2026-12-29)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**The question.** A watch shows one "resting heart rate" a day. Its formula is usually the maker's secret. Can the number be computed by an open rule, do two published studies hold on people they did not study, and what happens to the number when the watch is not worn?

## Sources (open full text, read 2026-12-29)
- **Speed et al., PLOS Digit Health 2023;2(4):e0000236** (PMID 37115739, PMC10146540). 433 healthy, active adults, Fitbit Charge 4, up to 3 months. Gives the open rule used here: the lowest heart rate after at least 4 minutes of inactivity. The authors were employed by Google, which owns Fitbit and paid for the study.
- **Quer et al., PLoS One 2020;15(2):e0227709** (PMID 32023264, PMC7001906). 92,457 adults, Fitbit trackers, a median of 320 days. Its daily value comes from Fitbit's own unpublished formula.

## Data
CGMacros v1.0.0 (PhysioNet, open access, CC BY-NC-SA 4.0; Das et al., 2025, PMID 40998842): 45 adults, Fitbit Sense smartwatch, heart rate and activity every minute for about 10 days. 15 healthy, 16 with prediabetes, 14 with type 2 diabetes. Neither source used these people. On this computer since 2026-12-19. Aggregates only; groups under 11 people are suppressed.

**Looked at before writing this:** columns, share of minutes with a heart rate (89% on average), gaps, the coding of activity, and group sizes. **Not looked at:** any heart rate level, by person or by group.

**Not possible with these data, said now:** accuracy against an ECG (there is none), skin tone (not recorded), other makers, more than two weeks. An open-looking dataset with ECG and skin tone (BigIdeasLab_STEP, PhysioNet) needs a signed agreement, so it is not used.

## Definitions
- **Worn minute:** the minute has a heart rate.
- **Still minute:** under 1.5 METs, as in Speed et al. 34 people have METs (times 10: under 15). 11 people have Fitbit's four intensity levels instead: level 0, sedentary. Repeated without these 11.
- **Settled minute:** a worn, still minute after at least 4 worn, still minutes in a row.
- **Night:** 23:00 to 06:29, the source's average times in bed (23:02 to 06:27), because this dataset has no bed times. **Day:** 06:30 to 22:59. A night belongs to the date on which it ends.
- **Valid day:** at least 8 worn hours in the day window. **Valid night:** at least 3 worn hours in the night window. As in the source.
- **Daily resting heart rate, the open rule:** the lowest settled minute over a night and the day that follows it (23:00 to 22:59). Both must be valid.
- **Activity level:** minutes a valid day at 3 METs or more (or intensity levels 2 and 3).
- A person counts in a result with at least 1 valid unit for averages, and at least 4 valid daily values for day-to-day results.

## Claims tested
Averages are of people (each person's own average first). 95% CIs: 4,000 bootstrap samples of people, percentile, fixed seed. **Holds:** the CI lies wholly on the claimed side. **Does not hold:** wholly on the other side. Otherwise **not certain**.

| | Claim | Source's number | Holds if |
|---|---|---|---|
| S1 | Heart rate has settled after 4 still minutes, by day: the fall from minute 3 to minute 4 is under 0.5 (still stretches of 20 minutes or more) | 0.42 | CI below 0.5 |
| S2 | The same at night | 0.24 | CI below 0.5 |
| S3 | The lowest settled rate is higher by day than at night | +3.9 | CI above 0 |
| S4 | More than half of the daily lowest values fall between 03:00 and 06:59 | 53% | CI above 50% |
| S5 | The least active quarter of people has a higher rate than the most active quarter | +6.8 | CI above 0 |
| S6 | Ignoring movement changes the daytime lowest value by under 1 | 0.6 | CI of the difference below 1 |
| Q1 | Women have a higher resting rate than men | higher at every age | CI above 0 |
| Q2 | A person varies less from day to day than people differ from each other (SD) | 3.03 against 7.7 | CI of the ratio below 1 |

S4: when several minutes share the lowest value, each counts equally. Only date pairs with at least 20 worn hours are used in S4.

**Values set side by side, not claims:** day 54.5 and night 50.5 (Speed); 65.5 (Quer); day-to-day SD 3.03; range within a week, median 3 (Quer; the first 7 valid values, at least 4). Matched if the source's number lies in this module's 95% CI. **Expected in advance:** higher levels than Speed et al., whose people were younger, active and healthy; a wider day-to-day scatter than Quer et al., because a lowest minute is noisier than the maker's smoothed number.

## Questions of this project (no published number to match)
1. **How much depends on the formula?** For the same people and days: (a) the open rule; (b) the average settled minute from 03:00 to 06:59; (c) the median settled minute of the 24 hours; (d) the lowest settled minute by day only; (e) the average settled minute by day, closest to sitting in a clinic. Each against (a).
2. **What if the watch comes off at night?** The same people, night minutes removed: the change in the daily value, and the share of people whose average moves by 3 or more, about one day-to-day SD in Quer et al.
3. **How many days are enough?** Days needed for a reliability of 0.9 (Spearman-Brown, from the within-person and between-person variance).
4. **Whom do the wear rules leave out?** Share of days dropped by Quer's rule (20 worn hours) and by Speed's rule, and share of people with fewer than 4 valid days, by group.

## Check 5: groups
Groups: sex; Hispanic or Latino, and all others together; age under 45, 45-59, 60 and over; HbA1c under 5.7%, 5.7-6.4%, 6.5% and over; BMI under 30, 30 and over; device coding (METs or levels).
- **The measure:** a difference in heart rate between groups can be real, so it is not judged. What should be the same is the method: the change when the night is missing (question 2). Margin: the overall value plus or minus 2 beats a minute, DBbun's own choice, made now.
- **Who is left out:** share of days dropped by the 20-hour rule. Margin: 5 points.
- **Labels, as in every module:** consistent, CI inside the margin; gap stated, wholly outside; insufficient evidence, otherwise or under 30 people. Only women (29 at most) and Hispanic adults (34) come near 30, so nearly all groups will be "insufficient evidence". For each, the number of people needed is estimated (CI half-width equal to the margin).

## Must hold on synthetic people, or the code is wrong
Synthetic people with a known night and day level and a known fall after movement:
1. The open rule finds the planted lowest level exactly when there is no noise.
2. Minutes before the 4th still minute, and minutes with no heart rate, are never used.
3. Removing the night gives the planted day level.
4. A day under 8 worn hours or a night under 3 is dropped.
5. Six planted faults change a result or are caught: time shifted 12 hours, activity ten times too high, heart rate doubled, half the days lost, two people's files exchanged, repeated rows.

## Checks
1 runs; 2 types and ranges (heart rate 30 to 220, one row a minute, 45 people, group sizes as published); 3 values against the sources; 4 the claims; 5 groups. The run happens once. Results are kept whatever they are; a bug found later is fixed openly, with both results shown. No model is called when the code runs.
