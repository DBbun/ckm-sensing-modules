# The walking rule on everyday walks. Rules written before the data were downloaded (2026-12-31)

(They were committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. No language model is called when the code runs; $0.

**Why.** Rule B of `protocol.md` (a walk recorded at under 80 steps a minute may be undercounted) met its targets on a treadmill. On everyday minutes it named 95% of all walks, and nobody knew the true steps there. This test uses everyday walking with the true steps counted on video.

**Data.** OxWalk (Small et al., University of Oxford, 2022, doi:10.5287/bodleian:orq2abnbr, CC BY 4.0), `OxWalk_Dec2022.zip`, 289.8 MB: 39 healthy adults, unscripted daily life, movement monitor at the wrist and hip, each step marked from a camera that faced the feet. Kept outside the repository; aggregates only. The wrist recording is used.

**Known before writing this.** The page of the archive and the abstract of Small et al., 2024 (PMID 38768076) were read. Koffman et al., 2025 (PMID 39589008) also compared step algorithms on these data; the two articles report large errors for other algorithms in daily life. Nothing about minutes, cutoffs or this rule is known. Stage 2 below is written after the building half has been seen.

**The "device".** The data hold raw movement, not a product's step count. Two open step counters, neither trained on these data, play the device:
- **Main: Oak** (Straczkiewicz et al., npj Digital Medicine 2023, PMID 36823348; code onnela-lab/forest, BSD-3, commit 7ba88ee), with its published settings. It looks for a rhythm of 1.4 to 2.3 steps a second (84 to 138 a minute), so slower steps may be missed, as in the consumer devices.
- **Second: Verisense** (peak counting after Gu et al., 2017), written again in Python from its published description and code, with the revised settings of Rowlands et al., 2022, as given in the GGIR package: 4, 4, 20, -1.0, 4, 4, 0.01, 1.25.
The algorithm of `protocol.md` (stepcount) was trained on OxWalk and is therefore not used.

## Question 1. Does rule B, unchanged, work on everyday minutes? (all 39 people)
- **Unit:** a clock minute with at least 20 true steps. **Truth:** the device recorded at least 10% fewer steps than the video count in that minute. **Named:** under 80 recorded steps.
- **Targets, intervals and labels** as in `protocol.md`: found at least 80%, false alarms at most 20%; people drawn again 2,000 times; *met*, *not met*, *unclear*.
- **Beside it:** the same without the undercounted minutes that left almost no trace (under 20 recorded steps); walks as part C defined them (at least five minutes in a row with at least 20 recorded steps); the share of undercounted minutes; steps recorded for every 100 true ones.
- **Why a minute is named wrongly:** of the false alarms, the share in which the person truly took under 80 steps in that minute (a pause or a slow pace, counted correctly).

## Question 2. Is there a better rule? (set on one half, tested once on the other)
- **Halves:** people divided at random within sex and age group (under 41, 41 to 60, over 60) if the files give them, otherwise at random; seed 20261231.
- **The rule may use only what the device recorded.** With minute counts: (a) the count of the minute; (b) the highest count among the minute and its neighbors, one or two on each side, because a pause lowers a minute but not its neighbors. One cutoff, in steps of 5. With finer data, reported apart: (c) the pace while stepping, that is the steps in the 10-second pieces that hold at least one step, per minute of such pieces.
- **Choice:** largest (found minus false alarms) on the building half; within 1 point the simplest, then the middle cutoff, and if there is no middle one, the one that finds more.
- **Test:** the targets above on the other half, once, for (a) or (b), and for (c). For the second counter: the same cutoff unchanged, and a cutoff of its own from the building half.
- **With about 20 people a half, a result may well be *unclear*.** It is then called that.

## Groups
No group labels: 39 people cannot give 30 on each side. The number of women, men and people over 60 is stated if the files give it.

## Must hold on SYNTHETIC data
1. A made-up wrist signal with a known rhythm inside the range is counted within 5% by both counters; no movement gives no steps.
2. Minute totals and the three candidate rules give the values worked out by hand on a small example.

## What the entry may say, set now
- May say what was found, with both numbers, the number of people, and that the device was an open step counter on a research monitor.
- May not say: that it holds for a phone or a current watch; for people who walk slowly because of illness, or with aids (none took part); that the counters are good or bad in general.
- If the targets are missed, the entry says so, and the walking part stays limited to walks that are marked as walks.

Everything is reported as it comes; the test half is opened once.

---
# Stage 2: after the building half, before the test half was compared with the true steps

**File.** 303,854,842 bytes, SHA-256 8e201c3211ee9130055ff91c87f62e41e41e3a335de91f153c4cb8b473b975d3. 39 people, up to one hour each, 2,238 whole minutes. Age is given in three groups, 19 to 30, 31 to 44 and 45 to 81, so these are used for the halves instead of the ones named above; "over 60" cannot be counted.

**Steps.** Both counters were run on all 39 recordings in one go; only the building half (21 people, 1,217 minutes, 524 with at least 20 true steps) was compared with the video. Both synthetic conditions of the counters hold (7 of 7).

**Seen in the building half:**
- The main counter misses at least 10% of the steps in 23% of the walking minutes, the second in 68%.
- **No candidate reaches the targets even here.** Main counter: count of the minute under 75, 76% found and 27% false alarms; highest neighbor, 69% and 31% at best; pace while stepping under 90, 82% and 33%.
- So no good result is expected in the test half. It is run all the same, because the answer belongs in the entry.

**Set by the selection rule:** main counter: **(a) the count of the minute under 75** (70, 75 and 90 are within 1 point; the middle one). Finer data: **(c) pace while stepping under 90.** Second counter: 75 unchanged, and its own cutoff **90** (85 and 90 within 1 point; the one that finds more).

**Question 3, added now, descriptive, no target claimed in advance:** *a walk that is marked as a walk.* If a person (or a device) marks when a walk is on, minutes with pauses drop out. Minutes in which the video shows steps in all six 10-second pieces stand for this. Rule B unchanged (80) and the cutoff 90 are shown on the test half. In the building half: 65% and 10%, and 78% and 17%. It was added after the building half was seen; the test half was not.

**A stop before any result.** The first start of the test run ended with an error (one name used twice in the code that stores the long walks) before anything was printed or saved. Only that name was changed; then the run was started again.
