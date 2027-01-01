# CKM sensing modules

Executable companions of published studies on consumer and clinical sensing for cardiovascular-kidney-metabolic
(CKM) health, built by DBbun LLC (Cambridge, MA; https://dbbun.com). Each module turns one source into runnable code
that reruns or reproduces the source's main result on open data, checks the result against the source, and reports
how the measure holds up across population groups.

Version 0.19, January 2027. Phase I prototype for the NIMHD SCHARE Smart Devices and Sensing Technologies
Challenge. Not a medical device; no clinical advice.

## Modules

| Module | Source | Open data | What the rerun is |
|---|---|---|---|
| [`steps_mortality`](steps_mortality/) | Saint-Maurice et al., JAMA 2020 (PMID 32207799): daily steps and mortality | NHANES 2005-2006 and 2011-2014 step counts and public-use linked mortality | The source's analysis rerun on one of its two survey cycles (partial), then an independent check on 6,088 adults the source did not use (NHANES 2011-2014, wrist monitor). Complete end to end since version 0.17: synthetic people, scenarios, FHIR export and a two-page [report](steps_mortality/report/module1_report.pdf) |
| [`cgm_gmi`](cgm_gmi/) | Bergenstal et al., Diabetes Care 2018 (PMID 30224348); Battelino et al., Diabetes Care 2019 (PMID 31177185): GMI and time in range | BIG IDEAs and CGMacros (PhysioNet, open access) | A rerun on 60 people the sources did not study, most of them without diabetes; the sources' own data are not public. Complete end to end since version 0.18: synthetic people, scenarios, FHIR export and a two-page [report](cgm_gmi/report/module5_report.pdf) |
| [`bp_cuff`](bp_cuff/) | Ostchega et al., Am J Hypertens 2022 (PMID 35333925) and NCHS Series 2 No. 187: automated cuff vs mercury sphygmomanometer | NHANES 2017-2018 | A reproduction on the source's own public data (its findings did not carry over to another device: see [`open_cuffs`](open_cuffs/)). Complete end to end: synthetic people, scenarios, FHIR export and a two-page [report](bp_cuff/report/module7_report.pdf) |
| [`home_cuff`](home_cuff/) | Lucinde et al., Lancet Glob Health 2026 (PMID 42994443): a cuff used at home vs a daytime 24-hour monitor, rural Kenya and The Gambia | The study's own open data (Harvard Dataverse; non-commercial license) | A reproduction on the source's own public data: 78 of 78 printed values match. No open data from US homes were found. Complete end to end since version 0.19: synthetic people, scenarios, FHIR export and a two-page [report](home_cuff/report/module8_report.pdf) |
| [`resting_hr`](resting_hr/) (version 0.14) | Speed et al., PLOS Digit Health 2023 (PMID 37115739) and Quer et al., PLoS One 2020 (PMID 32023264): resting heart rate from a smartwatch | LifeSnaps (Zenodo) and CGMacros (PhysioNet, open access) | A rerun on two groups of people the sources did not study. **Prototype that does not meet DBbun's own release rule:** 5 of 8 claims hold in the larger group, 3 are not certain, none is contradicted |

**Built by the engine.** The modules above were built by hand with AI coding help. [`engine_built/`](engine_built/) holds three that DBbun's
engine made from a published study with one command, with no file edited by hand: activity at ages 6 to 19 (Belcher et al., 2010, PMID 21084930),
and movement of adults from a wrist monitor by age and sex (Belcher et al., 2021, PMID 34115727) and on weekdays and weekend days (To et al.,
2022, PMID 35813401). The model that wrote the code was not shown the results; the code matched all 213 published values that were compared. They are reproductions
on the studies' own public data, not independent checks. Their faults are listed there, and `engine_built/run.py` reruns them.

**What the finished home cuff module says (new in 0.19).** Of 10 people with high daytime pressure the home cuff finds about 8. These are 1,279 adults in rural Kenya and The Gambia, trained by community
health workers, with one cuff model: not US homes, and not proof that home cuffs are accurate. One sentence of the source is wider than its own numbers: that accuracy does not differ by sex or age group. In Kenya AUROC is 6.7 points higher in
women (95% CI 0.2 to 13.2; it may be chance), and of people without high pressure the cuff is right for 88% at ages 30-39 and 59% at 70 or older. The module failed its own release rule on that sentence at first; the status changed when the source's
appendix, read afterwards, printed the same difference. The rule, and what speaks against the decision, are in `home_cuff/complete_module_protocol.md`. Who is worse off is not known in advance: the clinic cuff of `bp_cuff` was right in men and 3.0
mm Hg low in women, and this home cuff was close in women (0.8 high) and 3.5 high in men. The synthetic people are not close: 12 of 21 held-out values match.

**What the finished glucose module says (version 0.18).** The source's four claims hold in the 60 people, but only 1 of 11 published values matches: GMI, the estimate from the sensor, was 0.48 points (95% CI 0.36 to 0.61) above the
laboratory HbA1c on average. Why is not known. In 43% of people the two differ by 0.5 points or more; the source has 28%. 13 of 15 group labels are insufficient evidence. This does not mean that GMI is accurate or that it can replace an HbA1c test.
**Two corrections, both made after the results were known.** (1) Up to version 0.17 each difference was rounded to 0.1 before it was counted, which does not fit the source's own table. Without that, the share at 0.5 or more goes from 52% to 43%; no check,
label or conclusion changed. (2) The statement that the formula fits people with normal glucose worse is withdrawn: sorting people by HbA1c makes that pattern by itself, as synthetic people with the same error for everyone show. The opposite is not proven either.
The margin of 0.5 points is wide: HbA1c has been 0.4 points higher in Black than in White persons with type 1 diabetes at the same glucose (Bergenstal et al., 2017, PMID 28605777), and check 5 could call that consistent. Read the difference, not only the label.

**What the finished steps module says (version 0.17).** All four claims of the source hold in people it did not use. At the matched middle level the hazard ratio is 0.49 (95% CI 0.41 to 0.58) with the main step
algorithm and 0.64 (0.54 to 0.77) with a second one; the source has 0.49. This is a link, not proof that walking prevents death. In simulated people for whom steps do nothing, a hidden illness in one person of five (half the steps, five times
the risk of death) gave 0.58 by itself, and leaving out the first two years did not remove it: the data cannot rule this out. The link cannot be shown to be equally strong in any group. In the rerun on the source's own survey, which has one of its two
cycles, 8 of 15 values match by the stricter rule. The monitors were made for research, not for consumers. Version 0.17 also corrects check 2 of this module, which looked only at each person's middle day and could miss one impossible day; it now looks at every day, and no result changed.

[`live_replay`](live_replay/) is not a module of its own: it sends the recorded readings of BIG IDEAs one by one, as HL7
FHIR messages, to a small receiver on the same computer that keeps the measures of `cgm_gmi` up to date. For all 16 people
the end result equals the calculation on the whole file, also when messages come late, twice or wrong; readings that
never arrive change it a little. Delays, absences and wrong messages are simulated; it is not live data from a person, a test of a real phone, or an alarm.

Each module folder has its own README with the results, the known differences from the source, and how to run it.

[`module_cards`](module_cards/) (version 0.9) has a one-page card for each module: what it is for and not for, its data, results by group and limits.
It also shows, value by value, which fields of the simulated people match the NIH-endorsed SCHARE/PhenX Core Common Data Elements, and which cannot.

[`resting_hr`](resting_hr/) computes a daily resting heart rate from a Fitbit Sense by an open rule. On the same dates the maker's own number is 11.2 beats a minute higher
(95% CI 10.6 to 11.8; 70 people). These are two definitions, not an error of the watch, but they must not be mixed. The data have no outside reference, so accuracy was not tested. One of the two
open datasets had a fault: in 26 of 71 people the clock of the heart rate was off by whole hours on some or all dates. It is found and corrected from steps, activity and sleep.

[`open_cuffs`](open_cuffs/) holds two checks on open data. **Part B (version 0.10)** asks whether the findings of `bp_cuff` hold with another automated device in other people: 247 patients
of one cardiology clinic, with a cardiologist listening during the same deflation (open data, doi:10.5281/zenodo.20627164). None of the five held: three were
contradicted and two undecided. People, reference and method differ too, so the cause is not known. The error of one cuff should not be moved to another.
**Part A (version 0.11)** reruns a study of a cuff used at home against a daytime monitor in rural Kenya and The Gambia (Lucinde et al., 2026, PMID 42994443; 1,279
adults): 114 of 118 printed values are matched or close. The home cuff read 3.6 mm Hg above the monitor in Kenya and level with it in The Gambia, a gap between the two;
six of eight group labels are insufficient evidence. It says nothing about US homes, and not all of a difference is device error.
Up to version 0.9, `bp_cuff` said that no other open dataset had both kinds of reading. That was wrong and is corrected.

[`ai_ready`](ai_ready/) (version 0.12) turns the public files behind `bp_cuff` into one dataset prepared for machine learning, measured against the seven
AI-ready criteria on SCHARE's slides (July 2026): 5,533 adults, a reason for every empty value, nothing filled in, a data dictionary, and 12 known biases, each with
what was done about it (1 corrected, 2 in part, 9 not). The tables are not in this repository; one script makes them from the CDC files, byte for byte (tested on one computer), and the main results of `bp_cuff`
come out of them alone. SCHARE has not reviewed it, and no model was trained on it.

[`ai_ready_steps`](ai_ready_steps/) (version 0.13) does the same for a wearable: the wrist monitor behind the independent check of `steps_mortality`, 7,149 adults
with nine possible days each. Every day says whether it counts, or why not. On 1,315 days there is not one waking minute with the monitor on; steps are empty there, not 0.
From 12.6% (non-Hispanic White) to 22.7% (non-Hispanic Asian) of adults are not in the main sample. 14 known biases: 1 corrected, 2 in part, 11 not. The tables are not in this
repository; one script makes them, and the main results of the independent check come out of them alone. It is a research monitor, not a consumer watch. SCHARE has not reviewed it, and
no prediction model was trained on it.

[`low_activity`](low_activity/) (version 0.16) asks whether a day with few steps was really an inactive day. A first rule looks only at the step counts. It was set on half of the people
and tested once on the other half. **Device off:** of low days with a research wrist monitor off for at least 12 hours it found 92%, with 12% false alarms; but of the days it named, only 54% were off, so such a
day is a reason to ask, never to delete it. **Steps missed, treadmill:** 84% found, 8% false alarms (nine consumer wrist devices). **Steps missed, any minute of daily life: the target was missed.** In 39 healthy adults whose steps were
counted on video, the rule found 81% of the undercounted minutes but gave 35% false alarms, because people pause. Setting it again did not help.
**Steps missed, a walk known to be a walk: both targets were met** (new in 0.16; rules published here before the data were downloaded). In 37 older or ill adults not looked at before, with sensors on the feet as the reference, the same rule
found 91% (83-96) of the undercounted walks, with 7% (2-14) false alarms. Start and end must be exact: marks 5 seconds too long at each end raised false alarms to 40%, and about half of the truly slow walks that were counted right were still named.
The rule should therefore be used only for walks that are marked as walks, without their ends; leaving out the ends was tried only on the same people and still has to be tested on others.
Nothing here is about a phone or a current watch.

[`label_audit`](label_audit/) holds the correction of version 0.8 (below): the rules, the code, and every label before and after.

[`reference_app`](reference_app/) holds one **synthetic** person (not a real patient) for the reference application,
and its FHIR R4 export: daily steps (LOINC 41950-7, days without phone data recorded as absent, not zero) and typed
home blood pressure readings (LOINC 85354-9 on the FHIR core blood pressure profile), with devices and provenance. The
official HL7 FHIR validator (7.0.10, terminology checking on) reports 0 errors and 0 warnings
(`reference_app/output/validation_summary.txt`).

**Correction in version 0.8 (group labels and claims).** An outside review by an AI model found two faults, and both were corrected
after the results were known. No estimate changed.

- **Group labels.** Up to version 0.7 each group was compared with the overall average as if that average were exact. The labels now
  use the interval of the difference between the group and everybody else. Of the 58 labels of the three modules built by hand (automated
  cuff, GMI, and steps in NHANES 2011-2014 with the main step algorithm), 14 are consistent, 6 are gaps and 38 are insufficient evidence; before,
  24, 2 and 32. When all labels are looked at together, which is stricter, 4, 3 and 51. The 6 gaps are women against men (2 labels), BMI 30 or more
  and the extra-large mercury cuff on the automated cuff, and the two glucose sensors against each other (2 labels). No group can be called consistent any more for steps and mortality.
- **Claims.** Nine of the 29 claims that the engine-built modules tested were tested more narrowly than they are worded. Tested as widely as
  worded, 23 hold, 4 hold in part and 2 are contradicted in part, all six in `movement_wrist_age_sex`.
- **Not changed:** the files in `engine_built/` still show the old labels and claim results, because they are never edited by hand. The corrected ones are in
  [`label_audit`](label_audit/).

**Correction in version 0.5 (`bp_cuff`).** Up to version 0.4, texts about "the extra-large cuff" went by the size of the
mercury cuff (4.8 mm Hg), not the automated device's own. With its own extra-large cuff, the automated device read 11.1 mm Hg
below mercury (95% CI 9.0 to 13.2, 299 adults). The message for readings just under the limit was tested again on that basis;
the earlier test is withdrawn. The reproduction of the source did not change. See
[`automated_cuff_protocol.md`](bp_cuff/automated_cuff_protocol.md).

## How every module is checked

- **Check 1, runs:** the code runs end to end, including a self-test on labeled synthetic data.
- **Check 2, types and ranges:** values fall in valid ranges; out-of-range values are flagged and counted.
- **Check 3, statistics:** the module's estimates are compared with the source's, with confidence intervals.
- **Check 4, source:** the qualitative claims of the source are tested one by one.
- **Check 5, fairness and consistency:** one statistic is computed in each population group (for example sex, age,
  race and Hispanic origin, income, device or wear level) and labeled with the labeling rule below.

**Labeling rule (check 5).** Each group is compared with everybody else in the same grouping. Each module uses a margin for that difference that matters in
practice: 2 mm Hg for blood pressure (about 7% in vascular death rates; Lewington et al., Lancet 2002, PMID 12493255),
0.5 points for GMI against HbA1c (the source's own threshold) and, for hazard ratios, a ratio of 0.80 to 1.25
(DBbun's choice). The modules in `engine_built/` use x0.80 to x1.25 for activity and movement, and 5 in every 100 people for the share left out. A group is **consistent** if the 95% confidence interval of the difference lies inside the margin, **gap stated** if it
lies entirely outside, and **insufficient evidence** if the interval crosses a margin limit or there are fewer than
30 people on either side (an equivalence test; Schuirmann, J Pharmacokinet Biopharm 1987, PMID 3450848). Groups with fewer than 11
people are suppressed. "Insufficient evidence" does not mean that there is no difference. The margins were chosen on 2026-12-20, after the first group results of the
three modules built by hand were known, and have not changed since; what is compared was corrected on 2026-12-29 (above). The modules in
`engine_built/` still use the earlier rule. **Correction:** version 0.3 said the margins were set in advance. That is true only of the independent check
of the steps module on NHANES 2011-2014, whose rules were written down before it was run.

**Second label, modules that compare a device with a reference.** A device that is wrong by the same amount for everyone
would pass check 5. These modules therefore also ask whether each group's average error is inside the same margin around
zero: close to the reference, off the reference, or insufficient evidence. This label was added after the first results
were known (`reference_label_protocol.md`).

## Data

No files with data from real people are in this repository. Each module's `fetch.py` (for `engine_built/`, its `run.py`) downloads the public files it needs into a folder you
choose and writes a SHA-256 manifest; the `data_manifest*.tsv` files list the exact files behind the results, so a new
download whose hashes differ shows that the publisher changed a file. Results in `results/` are aggregates only.
Synthetic data (self-tests, `reference_app/`, `bp_cuff/synthetic/`, `steps_mortality/synthetic/`, `cgm_gmi/synthetic/`, `home_cuff/synthetic/`, the examples of persons in the `fhir/` folders, and the `synthetic/` folders in `engine_built/`) are labeled as such.

Dataset terms stay with each dataset: NHANES and NCHS files are public-use files of the CDC National Center for Health
Statistics; the 2011-2014 step counts (Koffman and Muschelli, PhysioNet, doi:10.13026/ram4-kc89) are CC0; BIG IDEAs is under the Open Data Commons Attribution License 1.0; CGMacros is under CC BY-NC-SA 4.0
(non-commercial use only); LifeSnaps version 4 (Yfantidou et al., Zenodo, 2022, doi:10.5281/zenodo.7229547) is under CC BY 4.0, and its authors ask users to follow a code of conduct (no attempt to identify anyone, no advertising); OSC-AUS-BPM v2 (Kauzlaričová et al., Zenodo, 2026) is under CC BY 4.0; the home cuff data (Lucinde et al., Harvard Dataverse, 2026,
doi:10.7910/DVN/5EEUGH) are under CC BY-NC 4.0 (non-commercial use only); the treadmill data of `low_activity` (Mora-Gonzalez et al., 2022, doi:10.1186/s12966-022-01350-9) and OxWalk (Khalid et al., University of Oxford, 2022, doi:10.5287/bodleian:orq2abnbr) are under CC BY 4.0; the Mobilise-D technical validation study (Küderle, Zenodo, 2024, doi:10.5281/zenodo.15861907) is under CC BY-NC-ND 4.0 (non-commercial use only, adapted data may not be shared). `open_cuffs`, `home_cuff` and `low_activity` have no `fetch.py`: their READMEs name the files. For `open_cuffs` and `home_cuff`, download the files from those records. `ai_ready` uses the files of `bp_cuff/fetch.py`; the README of `ai_ready_steps` gives the three commands that download and prepare its files.

## Requirements

Python 3.11 or later with numpy, pandas and scipy. `steps_mortality/check5.py` also uses DBbun's open ckm-public-data
package (https://github.com/DBbun/ckm-public-data) for design-based survey proportions: clone it and pass its `src`
folder as the second argument. `low_activity/counters.py` also needs ssqueezepy and two files of the open package forest (see its README).

## AI disclosure

Code and documentation were written with AI assistance (Claude Code, Anthropic, models claude-opus-5-5 and claude-opus-5-6). The code and texts of
the modules in `engine_built/` were written by claude-opus-5-5 inside DBbun's engine. Uri Kartoun,
PhD (DBbun LLC) chose the sources, the analyses and the rules, and reviews the results.

## License

Code: MIT License (see LICENSE). One function in `low_activity/counters.py` is a Python version of an algorithm by Shimmer, also under the MIT License; its notice is in
`low_activity/THIRD_PARTY_NOTICE.txt`. Data are not redistributed; see Data above.
