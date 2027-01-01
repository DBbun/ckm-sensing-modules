# Is low activity real? A first rule, tested once (2026-12-31)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. No model is called when the code runs; $0.

A day with few steps may be an inactive day, a day without the device, or a day on which the device missed steps. This rule looks only at the step counts and names the last two.

**Rules:** `protocol.md`, in two stages. Stage 1 was committed before any analysis, stage 2 (the rule with its numbers) before the test half was opened, in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. **Code:** `low_activity.py`. **All results:** `results/`. One test; no setting was changed after it.

## The rule
- **A. Not worn:** the longest stretch without a step is at least 10 hours, and steps were recorded in at most 11 of the 24 clock hours.
- **B. May be undercounted:** the device recorded fewer than 80 steps a minute during a walk.

## Result in the test half
DBbun's targets, set before: at least 80% found, at most 20% false alarms. 95% intervals, people drawn again.

| | Found | False alarms | Right when named | Targets |
|---|---|---|---|---|
| **A. Monitor off at least 12 of 24 hours.** NHANES 2013-2014, wrist, 1,967 adults aged 40 and over, 7,307 days under 5,000 steps, 965 off | 91.5% (89.2-93.5) | 12.0% (10.4-13.6) | 53.7% (48.8-58.6) | both met |
| Habit: "zero steps" | 51.8% | 3.7% | 68.1% | |
| Habit: "under 1,000 steps" | 74.7% | 17.1% | 39.9% | |
| **B. Device missed at least 10% of the steps.** CADENCE-Adults, treadmill, 129 people, nine consumer wrist devices, 2,886 walks, 976 undercounted | 84.2% (80.7-87.4) | 7.9% (6.5-9.2) | 84.6% (81.7-87.3) | both met |
| "Slower than 2.5 mph" (needs the speed) | 85.9% | 41.5% | 51.4% | |

**Equally right for different people?** Margin 10 points, each group against everybody else. Of 26 labels 21 are consistent, none a gap and 5 unclear; allowing for the number of labels 11, 0 and 15. Age 70 and over, and difficulty walking, where a wrong "not worn" would throw away a real finding: false alarms 13.2% against 11.1%, and 4.2% against 5.0%, both consistent.

## What the rule cannot do yet
1. **A day named "not worn" was worn almost half of the time** (right in 54%). Most low days are worn, so even few false alarms add up. Such a day is a reason to ask about the device, never to delete it.
2. **Walks that leave almost no trace are invisible at home.** About half of the undercounted walks were recorded at under 20 steps a minute. On the treadmill they count as found, because it is known that the person walked. Of the others the rule found 67.6% (62.3-72.8): target not met.
3. **Part B cannot be used on everyday minutes.** 95% of the monitor's everyday walks of five minutes or more on low days are under 80 steps a minute, because such minutes hold pauses. With parts A and B together only 2% of low days would be left as "no reason found to doubt it" (and 33% have no walk to judge). That split is a demonstration that the walking part fails here, not a result.
4. **The cutoffs do not carry over to another step algorithm.** With the second algorithm (ActiLife), part A found 73.8% (69.8-77.3; not met), with 0.6% false alarms.
5. **Against the stricter truth,** under 10 waking hours worn, part A found 62.1%: it does not see a monitor that was off for only part of the day.
6. At normal speeds part B found 20% of the undercounted walks.

## Limits
- "Off" is the survey's own algorithm on the same monitor's raw signal, not somebody watching.
- The test half was not wholly unseen: its people were part of totals published earlier in this project. No rule like this had been tried on them.
- A research monitor worn day and night; treadmill walks; devices of 2015 to 2019. Nothing here is about a phone, a current watch or life at home. The treadmill study left out people with walking aids, heart disease or stroke.
- The limits of 5,000 steps, 12 hours and 10 points are DBbun's choices.
- Unweighted: about days and devices, not about the US population.

## Everyday walks: tested, and not solved (2026-12-31)
Rules: `everyday_protocol.md`, committed before the download (in the private repository, as above). Data: OxWalk, 39 healthy adults in daily life, up to an hour each, steps counted on video, CC BY 4.0 (doi:10.5287/bodleian:orq2abnbr; Small et al., 2024, PMID 38768076). The data hold raw wrist movement, so two open step counters that were not trained on them play the device (`counters.py`): Oak (Straczkiewicz et al., 2023, PMID 36823348; main) and Verisense (second). Code: `everyday.py`. Results: `results/everyday.txt`. One test.

| Minutes with at least 20 true steps | Counter | People | Found | False alarms |
|---|---|---|---|---|
| Rule B unchanged (under 80) | Oak | 39 | 81.2% (72.1-89.6) unclear | 35.1% (26.5-48.8) **not met** |
| | Verisense | 39 | 74.2% (64.1-84.9) unclear | 25.0% (15.2-42.0) unclear |
| Cutoff set again on half of the people (under 75) | Oak | 18 | 88.3% (76.4-100) unclear | 42.2% (29.3-62.9) **not met** |
| Its own cutoff (under 90) | Verisense | 18 | 86.7% (79.6-94.4) unclear | 37.8% (20.5-76.4) **not met** |
| Finer data: pace while stepping (under 90) | Oak | 18 | 83.3% (73.2-95.6) unclear | 47.1% (30.6-70.8) **not met** |
| Only minutes walked without a pause (under 80), descriptive | Oak | 14 | 80.0% (58.3-100) unclear | 13.0% (3.9-29.6) unclear |
| | Verisense | 14 | 60.2% (46.3-80.2) unclear | 14.5% (0.0-52.5) unclear |

- **Why it fails:** people pause. Most minutes with few recorded steps really had few steps. (That the false alarms were truly slow minutes follows almost by definition: a minute counted right and under 80 has under 89 true steps.)
- **What helps:** knowing that a walk is on. In minutes walked without a pause the false alarms fall, but 14 people are too few to decide, and how much was found differs between the counters. This question was added after the building half was seen.
- **For the product:** "may be undercounted" may be given only to a walk that the person or the device marks as a walk. On everyday minutes this label is not given.
- **Also seen:** over all minutes, Oak recorded 117 steps for every 100 true ones, because it also counts when nobody walks. A count can be too high as well as too low; the rule says nothing about that.
- **Limits:** healthy adults who walk without aids, none ill; a research monitor and open counters, not a product. Nothing here is about people who walk slowly because of illness.

## Next test, announced before the data were downloaded
`marked_walks_protocol.md`: does the walking rule work when it is known that a walk is on, and in older and ill adults? No result yet.

## How to run
```
python -I -X utf8 low_activity/low_activity.py test
python -I -X utf8 low_activity/everyday.py test
python -I -X utf8 low_activity/low_activity.py halves <steps folder> <people.csv> <work folder>
python -I -X utf8 low_activity/low_activity.py final <work folder> <people.csv> <CADENCE file>.xlsx
<python with ssqueezepy> -I -X utf8 low_activity/counters.py test <oak folder>
<python with ssqueezepy> -I -X utf8 low_activity/counters.py run <oak folder> <Wrist_100Hz folder> <steps_by_second.npz>
python -I -X utf8 low_activity/everyday.py final <steps_by_second.npz> <metadata.csv>
```
The first two lines need no data. No data are in the repository:
- `<steps folder>`: `nhanes_1440_PAXPREDM`, `nhanes_1440_scsslsteps` and `nhanes_1440_actisteps` (`.csv.xz`; Koffman and Muschelli, PhysioNet, doi:10.13026/ram4-kc89). `people.csv` is made by `../ai_ready_steps`.
- CADENCE file: Additional file 4 of Mora-Gonzalez et al., 2022 (doi:10.1186/s12966-022-01350-9, CC BY 4.0).
- OxWalk: doi:10.5287/bodleian:orq2abnbr (CC BY 4.0). `<oak folder>`: `analysis.py` and `preprocess.py` of github.com/onnela-lab/forest (`src/forest/oak`, commit 7ba88ee, BSD-3), saved as `oak_analysis.py` and `oak_preprocess.py`.

`final` prints the results again and does not overwrite the ones in `results/`. `cadence_data.py` was taken out of another module after the test, so that this folder runs by itself; the results are the same.

## Checks
Synthetic tests: 5 of 5 (`test`). The main numbers of the test half were computed a second time by separate code that reads the files in another way: 16 of 16 agree. For the everyday test: synthetic tests 7 of 7 (`counters.py`) and 6 of 6 (`everyday.py`); 16 of 16 main numbers agree with separate code that reads the video marks again.
