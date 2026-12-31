# Module 4 on a second group of people: LifeSnaps. Rules written before any heart rate level was looked at (2026-12-31)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry; "module 5" is `cgm_gmi`.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. Adds to `protocol.md`; whatever is not named here stays as written there. The CGMacros result (`results/rerun.json`) is not touched.

**The question.** On 45 people five of eight claims were unclear. Are they clear on more people and many more days, with the same rule and the same model of watch?

## Data
LifeSnaps, version 4 (Yfantidou et al., Sci Data 2022;9:663, PMID 36316345, PMC9622868; doi:10.5281/zenodo.7229547; CC BY 4.0). `rais_anonymized.zip`, 615,037,493 bytes, md5 726afe263ab4b900a721eac19b2ca13a (matches the record). 71 volunteers in Greece, Cyprus, Italy and Sweden, Fitbit Sense, 2021 to 2022. Not used by either source. The paper's code of conduct is followed: no attempt to identify anyone, no advertising, the paper is cited. The files stay on Uri Kartoun's computer; only aggregates leave the scripts, groups under 11 people suppressed.

**Looked at before writing this:** record types and fields, coverage, repeats, clocks, coding of activity, group sizes, and the number of valid dates (64 people with at least 4; about 3,500 dates). **Not looked at:** any heart rate level, by person or by group. The CGMacros results were known.

**Known in advance, a fault in the data.** In 26 of the 71 people the clock of steps and heart rate differs from the clock of calories and sleep on some or all days, by whole hours, mostly 1 to 3. The paper converted heart rate and steps from universal time by the time zone in each person's profile, and calories and sleep were already local; a wrong profile zone or a clock change would do this. Calories and sleep are taken as right: when steps are moved to the calories' clock, the share of steps that falls inside logged sleep goes down or stays the same in all 26 people (for example from 22% to 5%). Heart rate played no part in finding this.

## Preparing the data
- **Clock:** for each date, the whole-hour shift from -5 to +5 that gives the highest correlation between log steps and log calories a minute, over that date and three dates on each side (at least 100 minutes with steps; otherwise the person's most common shift). Steps and heart rate are moved by it. Heart rate is never used to find it.
- **Minute heart rate:** the average of the samples in the minute (about one every 5 seconds), rounded to whole beats, as in CGMacros. Repeated samples count once.
- **Activity:** calories in the minute divided by the lowest of that date, which is 1 MET; rounded to a tenth. (Almost all values below 1.5 then fall on 1.0 to 1.4, as in CGMacros.)
- **Dates for the wear rules:** those with at least 1 worn hour. The files go on for weeks after some people stopped wearing the watch.
- **Sex and age group** (under 30; 30 and over) from the profile; BMI under 25, 25 and over, from the daily table. Not recorded: race, ethnicity, skin tone, health conditions.

Definitions of worn, still and settled minutes, night, day, valid dates and the open rule: unchanged, in the unchanged file `rhr.py`.

## Claims
The same eight, the same limits, the same way of judging (4,000 bootstrap samples of people, 95% CI). **The result is the one on LifeSnaps alone.** S1 to S5 are in the abstract of Speed et al.

**What follows for DBbun's release rule, decided now.** A claim is held for the module if it holds on LifeSnaps and is not contradicted on CGMacros. The module may be called ready for the claims part of the rule only if S1 to S5, and those of Q1 and Q2 that are in the abstract of Quer et al., are all held. One of them unclear or contradicted: it is not ready, and the entry goes on saying so. Results from both groups of people together are shown, but decide nothing, since one of them was known.

**Expected in advance:** S2, S4 and S6 become clear, because there are many more days a person. S5 and Q1 compare people with people, and 64 is still few: they may stay unclear. Levels nearer to Speed et al. than CGMacros was, since most people here are young. Lowest values later in the night than in the source, since many are students or university staff in southern Europe: S4 may fail for that reason.

## Also reported, never in place of the result above
1. **Real nights:** the logged main sleep in place of 23:00 to 06:29 (S2, S3, night level), as in Speed et al.
2. **Without the clock correction:** what the fault would have done.
3. **The maker's number:** Fitbit's own daily resting heart rate is in these files (zeros mean none). For the same people and dates, the maker's number minus the open rule; and Q1, Q2 and Quer's values (65.5; 3.03; 3) against it, since Quer et al. used it.
4. **Both groups of people together** (CGMacros and LifeSnaps, each person counted once).
5. Questions 1 to 4 of `protocol.md` (formulas, missing nights, days needed, wear rules).

**Not used:** the 73 electrocardiogram readings. They come from 11 people, 39 of them from one, and from the same watch: too few, and not an outside reference. So there is still no accuracy result.

## Groups (check 5)
Sex, age group, BMI group. Measures and margins as before (change when the night is missing, 2 beats; dates dropped by the 20-hour rule, 5 points), and one more with the margin of 2 beats: the maker's number minus the open rule. Each group against everybody else, at least 30 people on both sides, by the corrected rule. Women are 27 at most, so labels by sex will be "insufficient evidence".

## Must hold on synthetic people, or the code is wrong
1. A planted shift of 0, +2 and -1 hours, and one that changes halfway, is found from steps and calories, and heart rate is moved back.
2. The minute value is the rounded average; repeated samples do not count twice.
3. METs come back from calories for any resting level.
4. A date without steps takes the person's most common shift.
5. The maker's zeros are never used.
6. The planted night and day levels come back through the whole chain; without the clock correction they do not all come back.

## Run
One run. Results are kept whatever they are; a bug found later is fixed openly, with both results shown. No model is called when the code runs.

**Added on 2026-12-31 while testing on synthetic people, before the run:** for "real nights", dates without a logged sleep are left out (a night's low rate would otherwise count as day), and a second, shorter sleep on the same date is neither night nor day; nor are minutes from 23:00 to 06:29 outside the logged sleep, since the person may have been asleep.
