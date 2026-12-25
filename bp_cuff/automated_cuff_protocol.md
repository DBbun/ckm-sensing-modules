# Which device's cuff? Correction of module 7: rule written before the new code (2026-12-24)

(It was committed in DBbun's private development repository; this public copy was exported after the run, so its history does not show that order. "The entry" is DBbun's challenge entry.)

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

## What was wrong
The module grouped people by the size of the **mercury** cuff (`BPACSZ`), as its source does. Its own texts then spoke of "the extra-large cuff" as if the **automated** device had used it. The two devices change size at different arm circumferences (NHANES 2017-2018 codebooks, BPX_J and BPXO_J):

| Size | Mercury cuff, arm (cm) | Automated cuff, arm (cm) |
|---|---|---|
| Child / small | 17.0-21.9 | 17-21.9 |
| Adult / regular | 22.0-29.9 | 22-31.9 |
| Large | 30.0-37.9 | 32-41.9 |
| Extra-large (mercury: "thigh") | 38.0-47.9 | 42-50 |

So an arm of 38 to 41.9 cm got the extra-large mercury cuff and the large automated one. Two AI reviewers in an internal review found this separately.

## Known before writing this
From checks made while confirming the error (aggregates): mean systolic difference, mercury minus automated, by the automated device's cuff: regular -0.4, large 1.6, extra-large 11.1 (95% CI 9.0 to 13.2, n = 299); by the mercury cuff, extra-large 4.8 (n = 839), made of 1.2 (automated large, n = 540) and 11.1. Shares of adults with the automated extra-large cuff by race. Fewer than 11 people with that cuff fall in the old message window (135.2 to under 140), and the automated cuff finds 57.5% (39.7 to 74.0) of the 96 of them at 140/90 or higher on mercury. **Not known:** anything at the limit 130/80, anything with a wider window, and the split by arm size below. This is therefore a correction, not a blind test.

## The rule
1. **Every sentence about "the extra-large cuff" of the automated device uses the automated device's own cuff size** (`BPAOCSZ`). The table by mercury cuff stays, always named so, because the source's numbers can only be compared with it. The groups and labels of check 5 do not change.
2. **New table, by the automated device's cuff** (regular, large, extra-large; the small cuff only if 30 or more people): mean difference, systolic and diastolic, 95% CI, on the same people and with the same code as check 5, and both labels with the same 2 mm Hg margin. Also: the same by both cuffs together (cells of 30 or more), and the share of US adults with each automated size by race and Hispanic origin, sex and income.
3. **Which device is wrong?** Mercury is the reference, but its largest cuff is made for arms up to 47.9 cm, so above that mercury itself may read too high. The extra-large group is split at 48 cm. If the difference in arms of 42 to 47.9 cm is not beyond the margin, no text may say that the automated cuff reads low with this size.
4. **Cuff size and arm size go together,** so no text says that the cuff causes the difference.
5. **The message.** It now applies when the automated device used its extra-large cuff. Window: the mean difference with that cuff, rounded to a whole number. Limit: 130/80, where US hypertension starts (main), and 140/90 (second). Rule: systolic below the limit by no more than the window, diastolic below its limit, on the average of the readings.
6. **Test, on people with both readings,** for each automated cuff size, both limits, and two windows (5 mm Hg, "just under", and the extra-large one): people reached; share of them high on mercury; the same share among people with lower readings; share of high people found without and with the message. "High" means the reading itself; medicine is not counted.
7. **Decision, set now:** the message stays, for this cuff, if at 130/80 with its own window the share high on mercury is larger inside the window than below it, the two 95% intervals do not overlap, and 30 or more people are inside. If not, the entry says that the data do not show that it helps. "Repeat any reading just under the limit" stays only if the same holds with the 5 mm Hg window for the regular and the large cuffs. The cost is reported too: the share of people reached who are not high on mercury.
8. The window comes from the same people, so this is not an independent test, and it says nothing about home cuffs.
9. **Synthetic people:** the source gives the error by mercury cuff size, and both devices get the same size in them. This stays, and the datasheet says that the error with the extra-large automated cuff is therefore too small in them.
10. `results/reproduction.json` must not change, apart from the run time. The old message test and its numbers stay in git history and are named as withdrawn in the README.

---
**Added after the run, 2026-12-24.**
1. **By the automated cuff:** regular -0.4 (-1.2 to 0.3), large 1.6 (0.8 to 2.4), extra-large 11.1 (9.0 to 13.2). The small cuff had 26 people and is not estimated.
2. **Split at 48 cm:** under it 9.8 (7.5 to 12.0, n = 249), beyond the margin, so the texts may say that the automated cuff reads low with this size. At 48 cm or more, 17.3 (14.0 to 20.6, n = 40). Arm size was not recorded for the rest.
3. **Message, main limit 130/80:** the condition is met: 83% (60 to 95) of 32 people against 23% (14 to 35), so it stays. About 17% of those it reaches are not high on mercury. **At 140/90 it is not met** (24 people; 30% against 10%, intervals overlap), and the texts say so.
4. **Any cuff, 5 mm Hg:** the condition is met for the regular and the large cuffs, at both limits.
5. 32 people is few, and 23% of people with lower readings are high too: the message does not make this cuff safe.
6. `results/reproduction.json` did not change.
