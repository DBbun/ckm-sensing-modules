# The walking rule on walks that are known to be walks, in older and ill adults. Rules published before the data were downloaded (2026-12-31)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. No language model is called when the code runs; $0. "The entry" is DBbun's challenge entry. This file was put in this public repository before the download, so its history shows the order. Stage 2, the rule with its numbers, is added here before the test half is opened.

**Why.** On everyday minutes the walking rule gave too many false alarms, because people pause (`everyday_protocol.md`). It did better in minutes walked without a pause, but with 14 healthy people nothing could be decided. Two questions are open: does the rule work when it is known that a walk is on, and does it work in people who are old or ill?

**Data.** Mobilise-D Technical Validation Study (Küderle, 2024; Zenodo record 15861907; CC BY-NC-ND 4.0; 58.4 GB): 108 people, older healthy adults and people with Parkinson's disease, multiple sclerosis, hip fracture, chronic obstructive pulmonary disease or congestive heart failure. Used: the 2.5 hours of unsupervised daily life, the wrist sensor (raw movement, non-dominant hand) and the reference system INDIP (pressure insoles, distance and motion sensors on the feet; Salis et al., 2023, doi:10.3389/fbioe.2023.1143248). The data stay outside the repository. Nothing derived from them is shared except code and totals. The authors made the data to test algorithms, not to learn about the diseases, and advise against comparing users of walking aids; both are respected.

**Known before writing this.** The page of the data, the code that reads them (package mobgap), and the abstract of a study of walking *detection* at the wrist in the same people (PMID 38691395): 83 of them had complete wrist data, and detection was worse after hip fracture and with two-sided walking aids. Nothing is known about step counts of the two counters below in these people, or about this rule.

**The "device".** As before, two open step counters with published settings play the device: Oak (main) and Verisense (second), `counters.py`, unchanged. To DBbun's knowledge neither was trained on these data.

## What is counted
- **People:** everyone whose recording has usable wrist data and a reference with quality 2 or 3 in the authors' own table (they advise this limit).
- **A walk:** a walking period of the reference ("continuous walking period") of at least **30 seconds**. Its start and end are taken as known. This stands for a walk marked by a person or a device, and is better than any real mark will be. Beside it: at least 60 seconds, and at least 10 seconds.
- **True steps:** the foot contacts of the reference inside the walk. A walk in which gaps of more than 2 seconds between contacts make up over 10% of its time is not used; their number is given.
- **Truth:** the device recorded at least 10% fewer steps than that.
- **Targets, intervals and words** as in `protocol.md`: at least 80% found, at most 20% false alarms; people drawn again 2,000 times; *met*, *not met*, *unclear*. "The rule works on marked walks" may be said only if both are *met* with the main counter.

## Question 1. The rule unchanged (all people)
*May be undercounted* if the device recorded fewer than 80 steps a minute over the walk. **Expected weak point:** a person who truly takes under 80 steps a minute is named although nothing was missed. So the false alarms are also split into walks truly under 80 and the others.

## Question 2. A better rule (set on one half, tested once on the other)
- **Halves:** people divided at random within disease group and sex, seed 20261231.
- **Candidates,** from the device's counts only: (a) recorded steps a minute, one cutoff in steps of 5; (b) **silent share:** the share of the walk's 10-second pieces without one recorded step, one cutoff in steps of 5 points. A slow person who is counted well has no silent pieces, a device that loses the walk has many; (c) a or b, or a and b, one cutoff each.
- **Choice:** the largest (found minus false alarms) in the building half; within 1 point the simplest (a or b before c), then the middle cutoff, then the one that finds more.
- **Test:** the chosen rule, and the best of (a) and of (b) alone, in the other half, once. The second counter: the same rule unchanged, and a cutoff of its own.

## Beside them, without a target
- How many steps each counter records for every 100 true ones, and the share of walks undercounted.
- The undercounted walks that left a trace (at least 20 recorded steps a minute).
- Each disease group, and older healthy adults, as results about the counters: numbers only, no labels, because each group has about 20 people. Groups under 11 people are not shown.
- Everyday minutes (at least 20 true steps), rule unchanged, to see whether the earlier result holds in other people.
- **One group label, sex,** if at least 30 people stand on each side; margin 10 points.

## Must hold on SYNTHETIC data
The walks, silent share, true steps and gaps of a small example worked out by hand.

## What the entry may say, set now
- What was found, with both numbers, the number of people, that the reference is a sensor system and not a person who counts, and that the device was an open step counter on a research sensor.
- May not say: that it holds for a phone or a watch on sale; that a person's own mark of a walk is as good as the reference; anything about a disease; anything about users of walking aids.
- If a target is missed or *unclear*, the entry says so.

Everything is reported as it comes. If the files turn out different from what is described here, the change is written in stage 2 before the test half is opened.

---

# Stage 2. The rule with its numbers (2026-12-31, before any result of the test half)

**What was downloaded.** Only the daily-life recordings of the usable people, taken out of the six files one by one (42.1 of 58.4 GB; the checksum of each was compared). The table of people comes from version 1.0.1 of the same record, because version 1.0.2 does not hold it. Usable: **83 people**, 44 in the building half and 39 in the test half. One person without a recorded sex was a group of their own in the division.

**What the files showed (building half).** The wrist sensor and the reference share one clock. The reference knows of some steps that it could not time (0.5% in walks of 30 seconds or more): they are counted as true steps of the walk. 366 walks of at least 30 seconds in 43 people; 37 were not used for gaps. True steps a minute: middle value 90; 22% of the walks were truly under 80.

**What the building half gave** (main counter; 62% of the walks undercounted; chosen by found minus false alarms):

| Rule | Found | False alarms |
|---|---|---|
| under 80 recorded steps a minute (unchanged) | 85.9% | 10.5% |
| silent share from 5% | 46.3% | 3.2% |
| best pair: under 80, or silent share from 10% | 86.8% | 11.3% |

- **Chosen: the rule unchanged, under 80.** The pair was better by less than 1 point, so the simplest stays. The second counter on its own gives the same cutoff, 80 (91.0% and 5.3%).
- **One point of the choice made exact:** where two cutoffs are equally in the middle, the one that finds more is taken.
- **So question 2 now asks:** does the unchanged rule hold in 39 people not looked at? The silent share alone is shown beside it.

**Question 1** is then run on all 83 people. Its building half has been seen, but the rule was fixed before these data were known. The numbers of the test half alone are the ones not seen by anybody.
