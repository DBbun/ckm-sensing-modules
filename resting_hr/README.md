# Module 4: resting heart rate from a consumer smartwatch (prototype v0.2)

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Built by hand with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. Rules written before the code and the run: `protocol.md` (2026-12-29). One run on each of two groups of people.

**Status: prototype. It does not meet DBbun's release rule.** In the second, larger group (71 people) 5 of 8 published claims hold, 3 are not certain and none is contradicted; two of the uncertain ones are in the abstract of the source. A claim that stays uncertain stops a release.

**What it does.** Computes a daily resting heart rate from minute-level smartwatch data by an open rule (Speed et al., 2023, PMID 37115739: the lowest heart rate after 4 minutes of inactivity), and tests what that study and Quer et al., 2020 (PMID 32023264; 92,457 people) reported on other adults who wore a Fitbit Sense: 45 (CGMacros v1.0.0; Das et al., 2025, PMID 40998842) and 71 (LifeSnaps, below).

## Files
| File | Role |
|---|---|
| `protocol.md` | Rules, claims and margins, committed before the code |
| `rhr.py` | The open rule, wear rules and settling curve for one person |
| `run.py` | The run: claims, values, formulas, missing nights, groups |
| `test_module.py` | 14 tests on synthetic people with planted levels and faults |
| `protocol_lifesnaps.md` | Rules for the second run, committed before any heart rate level was looked at |
| `lifesnaps.py` | The second run: reads LifeSnaps, puts its clocks right, uses `rhr.py` unchanged; 16 tests on synthetic people |
| `source_ir.json` | The sources' numbers and where each was read |
| `results/rerun.json`, `results/lifesnaps.json` | Aggregates only; groups under 11 people suppressed |

```
python -I resting_hr/test_module.py
python -I resting_hr/run.py <data_dir>/cgmacros_1.0.0
python -I -X utf8 resting_hr/lifesnaps.py test
python -I -X utf8 resting_hr/lifesnaps.py fetch <data_dir>/lifesnaps_4
python -I -X utf8 resting_hr/lifesnaps.py extract <data_dir>/lifesnaps_4
python -I -X utf8 resting_hr/lifesnaps.py run <data_dir>/lifesnaps_4 <data_dir>/cgmacros_1.0.0
```
The CGMacros files and their checksums are those of `cgm_gmi` (`cgm_gmi/fetch.py`, `data_manifest_cgmacros.tsv`). `fetch` downloads LifeSnaps (0.62 GB, about 10 GB unpacked) from Zenodo and checks it. The two runs write to `results/`. No data of the participants are in this folder. Whoever uses LifeSnaps is asked by its authors to follow their code of conduct: no attempt to identify anyone, no advertising, and a citation.

## First result: CGMacros (45 people; 44 with a daily value; 383 valid dates)
**Claims: 3 hold, 5 are not certain, none is contradicted.**

| Claim | Source | Here (95% CI) | Verdict |
|---|---|---|---|
| Settled after 4 still minutes, day (fall from minute 3 to 4 under 0.5) | 0.42 | 0.23 (0.12 to 0.34) | holds |
| The same at night | 0.24 | 0.41 (0.25 to 0.58) | not certain |
| Lowest rate higher by day than at night | +3.9 | +1.8 (0.8 to 2.7) | holds; smaller than in the source |
| More than half of lowest values from 03:00 to 06:59 | 53% | 55% (48 to 61) | not certain |
| Least active quarter higher than most active | +6.8 | +3.4 (-4.1 to 9.1) | not certain |
| Ignoring movement lowers the daytime value by under 1 | 0.6 | 0.6 (0.3 to 1.09) | not certain |
| Women higher than men | higher | +2.6 (-2.1 to 7.4) | not certain |
| A person varies less than people differ (ratio of SDs) | 0.39 | 0.34 (0.27 to 0.45) | holds |

**Values: none of 5 matches.** Day 61.2 against 54.5, night 58.8 against 50.5: higher, as expected in advance, since 30 of the 45 people have prediabetes or diabetes and the source's were younger, active and healthy. Against the maker's own number in Quer et al. (65.5): 57.8. Day-to-day SD 2.4 against 3.0; weekly range 6 against 3.

**1. The number depends on the formula.** For the same people and days, four other reasonable formulas give values 2.8 to 17.3 beats a minute higher than the open rule: lowest by day only +2.8, average settled 03:00-06:59 +7.6, median settled over 24 hours +11.3, average settled by day +17.3. People themselves differ by an SD of 7.9.

**2. A watch taken off at night raises the number** by 2.8 (2.3 to 3.3) with nothing changed in the heart; for 43% of people (30 to 57) the average moves by 3 or more.

**3. Two days are enough** for a reliability of 0.9 in comparing people.

**4. The wear rules drop days:** 17% (10 to 25) by the 20-hour rule of Quer et al., 14% (8 to 21) by Speed's.

## Check 5: groups
- **Effect of a missing night (margin 2 beats):** "insufficient evidence" for every group. With 45 people, no grouping has 30 on both sides. **Correction, 2026-12-29:** by the earlier rule, which compared a group with the overall average, Hispanic or Latino adults (34) and the 34 files with METs were *consistent*; a group is now compared with everybody else. No estimate changed.
- **Days dropped by the 20-hour rule (margin 5 points):** insufficient evidence for every group. A clear answer would take from 30 to about 210 people a group.

## Without the 11 people whose activity is coded in levels (planned)
S6 (movement) and Q1 (women higher: +7.0, 1.7 to 12.1) then hold, so 5 of 8 hold and 3 are not certain. The main result stays the one with all 45. **After the run,** heart rate and activity were checked for a time shift in every file: none was found.

## Limits
- **No accuracy result:** there is no ECG in these data. Skin tone is not recorded. A PhysioNet dataset with both (BigIdeasLab_STEP) needs a signed agreement and is not used.
- One maker; about 10 days; 45 people from one research center in California, mostly Hispanic or Latino. Fixed clock hours stand in for time in bed.
- The authors of the open rule worked for the owner of the device's maker, which paid for the study.
- Not here yet: simulated people, FHIR export, the link with mortality (Zhang et al., 2016), other makers.

# Second run: LifeSnaps (2026-12-31, one run)
71 other adults in four European countries, the same watch (Fitbit Sense), 70 with a daily value, 3,479 valid dates against 383 (Yfantidou et al., 2022, PMID 36316345; doi:10.5281/zenodo.7229547, version 4, CC BY 4.0). Rules: `protocol_lifesnaps.md`.

**Claims: 5 hold, 3 are not certain, none is contradicted.**

| Claim | Source | CGMacros, 45 people | LifeSnaps, 71 people (95% CI) | Verdict, LifeSnaps |
|---|---|---|---|---|
| S1 Settled after 4 still minutes, day | 0.42 | 0.23 | 0.04 (-0.05 to 0.14) | holds |
| S2 The same at night | 0.24 | 0.41, not certain | 0.07 (-0.25 to 0.37) | holds |
| S3 Lowest rate higher by day than at night | +3.9 | +1.8, held | 0.0 (-0.6 to 0.6) | not certain |
| S4 More than half of lowest values from 03:00 to 06:59 | 53% | 55%, not certain | 52% (47 to 56) | not certain |
| S5 Least active quarter higher than most active | +6.8 | +3.4, not certain | +5.6 (0.4 to 10.7) | holds |
| S6 Ignoring movement lowers the daytime value by under 1 | 0.6 | 0.6, not certain | 1.5 (0.99 to 2.0) | not certain |
| Q1 Women higher than men | higher | +2.6, not certain | +3.5 (0.5 to 6.8) | holds |
| Q2 A person varies less than people differ | 0.39 | 0.34, held | 0.62 (0.51 to 0.78) | holds |

**By the rule set in advance the module is not ready for release:** S3 and S4 are in the abstract of Speed et al. and are not certain here.
- **S3** depends on what is called night. With the logged sleep in place of 23:00 to 06:29, as the source did, the difference is +5.5 (4.8 to 6.2) and the claim holds. The rules said in advance that this is shown but does not replace the result. Looked at after the run: 79% of the "daytime" lowest minutes fall inside logged sleep, since half of these people wake after 08:20.
- **S4** is close to its limit in the source itself (53% against 50%). If the true share is 53%, at least 150 to 200 people are needed for a clear answer.
- Both groups of people together (116; decides nothing): S1, S2, S3, S5, Q1 and Q2 hold; S4 (53%, 49 to 57) and S6 stay not certain.

**What was expected in advance:** S2 became clear, as expected. S4 and S6 did not. S5 and Q1 did, though they might not have.

**1. The maker's number against the open rule.** On the same dates (70 people, 3,455 dates) Fitbit's own daily resting heart rate is 11.2 beats a minute higher (10.6 to 11.8). These are two definitions, not an error of the watch. The maker's mean, 65.9 (64.3 to 67.4), matches the 65.5 of Quer et al., who used the maker's number in 92,457 people. With the maker's number Q2 holds and Q1 is not certain (+1.9, -1.2 to 5.1).

**2. Other formulas** give 1.7 to 20.0 beats more than the open rule. **A watch taken off at night** raises the number by 1.7 (1.4 to 2.1); 20% of people move by 3 or more. This is probably too low, because morning sleep after 06:30 still counts as day.

**3. Four days** give a reliability of 0.9. **4. The 20-hour rule drops** 38% of dates (31 to 46), Speed's rule 29%.

**Groups: 18 labels, 4 consistent** (the two age groups, for the missing night and for the maker's number minus the open rule), 14 insufficient evidence.

**A fault in the public data, found before the run.** In 26 of the 71 people the clock of heart rate and steps is off by whole hours against calories and sleep, on 1,007 of the dates with a heart rate. It was found from steps, calories and sleep only. Without the correction (shown in the results) the verdicts are the same except S6, which would have been contradicted.

**Values:** 0 of 5 match by the open rule (day 57.4 against 54.5, night 56.8 against 50.5; day-to-day SD 3.4 against 3.0).

**Checked after the run:** heart rate falls 3.1, 0.6, 0.3 and 0.0 beats in the first four still minutes, much as in CGMacros (2.9, 0.8, 0.4, 0.2), so the minutes are lined up.

**Limits:** volunteers recruited around universities, just over half of them under 30; no race, ethnicity, skin tone or health conditions; 27 women; no outside reference (73 electrocardiograms from 11 people and the same watch, not used). Group sizes are too small for labels by sex.
