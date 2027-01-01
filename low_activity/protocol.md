# Is low activity real? Rules written before the test (2026-12-31)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry and "the draft" is its draft; "module 1" is `steps_mortality`; `step_counters` is not public yet.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. No model is called when the code runs; $0.

**Why.** The draft says that the Phase II product divides low days into *not worn*, *may be undercounted* and *no reason found to doubt it*, and sets a target for the rule that does this: at least 80% found, at most 20% false alarms, set in half of the people and tested in the other half. This is a first version of that rule.

**The rule may use only the step counts themselves, minute by minute or for a walk.** A phone or an export from a watch often gives nothing else. The truth comes from something the rule does not see.

**Written in two stages.** Stage 1 (this text) is committed before any of the analysis below is done. Then the rule is set on the *building half*, which may be looked at freely. Stage 2 (the rule with its numbers) is added and committed before the *test half* is opened. The test is run once.

**Known before writing this.** Results for all people together, from earlier modules: nine wrist devices recorded 20 to 64 of 100 steps at 0.8 to 1.6 km/h and were within 10% at 4.0 to 6.4 km/h (`step_counters`); 1,315 recorded days hold no waking minute with the monitor on (`ai_ready_steps`). So the test half of both datasets is not wholly unseen: its people were part of those totals. No rule of this kind was tried before, and no cutoff was looked at.

## Part A. Was the device off?
- **Data:** NHANES 2011-2014, wrist monitor, minute by minute (Koffman and Muschelli, PhysioNet, doi:10.13026/ram4-kc89), adults 40 and over. Building half: 2011-2012. Test half: 2013-2014 (other people, other years).
- **Days:** full recorded days (1,440 minutes). **Low day:** under 5,000 steps by the main algorithm (`scsslsteps`), all minutes counted, whatever the survey says about wear. Only low days are scored, because on other days the question does not arise and they would make the rule look better than it is. The limit of 5,000 is DBbun's choice.
- **Truth:** the survey's own class for each minute (PAXPREDM, from the raw movement signal, not from steps). The monitor was *off* if at least 720 of the 1,440 minutes are non-wear. A monitor taken off only for the night is therefore not *off*.
- **Second truth, reported beside it:** under 600 waking minutes with the monitor on (the day does not count in module 1).
- **The rule may use:** the longest stretch of minutes without a step, and the number of clock hours with at least one step. One or both, with one cutoff each.
- **Compared with two simple habits,** on the same days: "zero steps means not worn", and "under 1,000 steps means not worn".
- **Second device:** the same rule, unchanged, on the second algorithm (`actisteps`); low days are then defined by that algorithm.

## Part B. Did the device miss steps?
- **Data:** CADENCE-Adults (Mora-Gonzalez et al., 2022, CC BY 4.0), nine consumer wrist devices, steps counted by hand on a treadmill. People are divided at random into two halves within sex and age group (under 41, 41 to 60, over 60), seed 20261231.
- **Unit:** one walk of one person with one device. **Truth:** the device recorded at least 10% fewer steps than the hand count.
- **The rule may use:** the steps per minute that the device itself recorded during the walk, with one cutoff for all nine devices, because the product may not know the device. A walk under the cutoff is *may be undercounted*.
- **Reported beside it:** each device; each speed range; the other twelve devices with the same cutoff.
- **Compared with:** "every walk slower than 2.5 mph is undercounted", which needs the speed, something the rule does not have.

## How a cutoff is chosen (building half only)
The cutoff, or pair, with the largest (share found minus share of false alarms). If several are within 1 point, the simplest, then the middle one. *Found:* share of the off days (undercounted walks) that the rule names. *False alarms:* share of the other low days (walks) that it names.

## The test
- **Targets, from the draft:** found at least 80%; false alarms at most 20%. Part A and Part B each have both.
- **Intervals:** people are drawn again with replacement 2,000 times (all days or walks of a person together); 95% percentile interval.
- **Label for each target:** *met* if the whole interval is on the right side; *not met* if it is wholly on the wrong side; otherwise *unclear*, with the number given. "The rule works" may be said only if all four are *met*.
- **Also given:** of the days (walks) named, the share that was right, because it depends on how common the problem is.
- **Unweighted.** The question is about the device and the days, not about the population.

## Is the rule equally right for different people?
- **Part A groups:** sex; age 70 and over; race and Hispanic origin (the survey's groups); income under 1.3 times the poverty line; difficulty walking (among those asked). **Part B groups:** sex; age 70 and over; BMI 25 and over.
- **Each group against everybody else in its grouping,** on the difference in false alarms and in the share found. **Margin: 10 points,** half of the false alarms allowed; DBbun's choice. *Consistent*, *gap* or *unclear* as in the other modules; under 30 people on a side with the kind of day in question: *unclear*. Also with intervals widened for the number of labels.
- **The false alarm that matters most** is an old or ill person who moves very little and is called "not worn": a real finding would be thrown away. The groups age 70 and over and difficulty walking are therefore reported first.

## Part C. The three outcomes together (no truth, so no accuracy)
On the low days of the test half: the share of days in each outcome, by group. First part A; then, for the days that are left, part B's cutoff on walks found in the minutes. How a walk is found in the minutes is fixed in stage 2. Nobody knows which of these days were really undercounted, so part C is only a demonstration and is called that.

## Must hold on SYNTHETIC data before the test
1. Planted off days and planted active days are classified correctly when they are far apart; a monitor taken off for the night only is not *off*.
2. The intervals hold the true share in 93% to 97% of 1,000 samples with repeated days per person.
3. A rule that names at random gives found equal to false alarms, and no target is *met*.

## What the entry may say, set now
- May say what was found in the test half, both numbers and both targets, and that the truth for "off" is the survey's algorithm on the same monitor, not somebody watching.
- May not say: that the rule works on a phone, on a current watch or at home; that a low day is real (only that no reason was found to doubt it); that walks so slow that the device recorded no step are seen; that people with walking aids were tested in part B (the study left them out).
- If a target is missed, the entry says so, and the draft's Phase II target stays as it is.

Everything is reported as it comes. The test is run once; a bug found later is fixed openly and both results are kept.

---
# Stage 2: the rule, set on the building half (written and committed before the test half was opened)

**Building half.** Part A: 20,952 full days of adults in 2011-2012; 6,740 low days of 1,837 people, 768 of them *off* (312 people). Part B: 129 of 258 people, 2,891 walks with the nine devices, 942 undercounted.

**Rule A: a low day is *not worn* if the longest stretch without a step is at least 10 hours and steps were recorded in at most 11 of the 24 clock hours.** On the building half it finds 91% with 14% false alarms. By the selection rule above: the best pair was 9.5 hours and 11 clock hours (93.5% and 15.9%); six pairs are within 1 point, all with both parts; 10 and 11 are their middle values. The habit "zero steps" finds 49% with 5% false alarms there, and "under 1,000 steps" 73% with 18%.

**Rule B: a walk is *may be undercounted* if the device recorded fewer than 80 steps a minute.** On the building half it finds 84% with 8% false alarms. The best cutoff was 75 (81% and 5%); 75 and 80 are within 1 point. With two there is no middle one; 80 was taken because it finds more. This tie was not foreseen in stage 1.

**Two things seen in the building half that the test must show:**
1. **Walks that leave no trace.** About half of the undercounted walks were recorded at under 20 steps a minute, most as zero. On a treadmill it is known that the person walked; at home such a walk is invisible. So the share found is also given for the *visible* undercounted walks (at least 20 recorded steps a minute). This number, expected to be clearly lower, is always given next to the main one.
2. **Everyday minutes are not treadmill minutes.** In the monitor's minute counts, 93% of the walks of five minutes or more on worn low days are under 80 steps a minute, because a minute of daily life holds pauses. Rule B is therefore expected to name nearly every such day. Part C will say so with the test half's numbers. Rule B may then not be used on everyday minutes, and part C's middle outcome is not a result.

3. **Being named is not being proven.** On the building half only 45% of the days named *not worn* were off, because most low days are worn. The share right when named is always given with rule A; such a day is a reason to ask about the device, never to delete the day.

**Part C, a walk in the minutes:** at least five minutes in a row (the length of the treadmill walks) with at least 20 steps in each. A day that rule A leaves is *may be undercounted* if at least half of its walking minutes are in walks under 80 steps a minute; *no walk to judge* if it has no such walk; otherwise *no reason found to doubt it*.

**Expected for the second algorithm:** rule A probably finds less there, because that algorithm counts some steps on a monitor that lies still. It is run unchanged.

**Number of labels for the widened intervals:** all group labels of parts A and B that have enough people, from the bootstrap standard error.
