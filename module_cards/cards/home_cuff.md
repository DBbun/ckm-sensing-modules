# Module card: Blood pressure cuff used at home, against a daytime monitor

DBbun LLC. Module `home_cuff`, version 0.2.0. Status: complete, reproduction only. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.

How close the average of a few days of home readings comes to the daytime average of a 24-hour monitor in the same person, and how many people with high pressure it finds.

## What it is for
- To turn single home readings into a person's average by the study's rule: the first day left out, at least 3 days.
- To see what an average just under the limit can hide.
- To plan a test of home cuffs in US homes: which groups, and how many people.

## What it is not for
- Not for saying how well a cuff works in US homes, or in people who were not trained.
- Not for replacing a 24-hour monitor, and not for diagnosing high blood pressure.
- The data record is licensed for non-commercial use only.

## Data
Harvard Dataverse, doi:10.7910/DVN/5EEUGH; 1,279 adults aged 30 and over in rural Kenya and The Gambia, trained by community health workers. Cuff: Omron M7 Intelli IT. These are the study's own data: a match shows that the code does what the study did.

Source study: Lucinde et al., 2026, PMC13852338.

## Main results
- Home minus monitor, systolic: 1.8 (1.1 to 2.5) mm Hg; Kenya 3.6 (2.7 to 4.5), The Gambia -0.4 (-1.4 to 0.7).
- Of 100 people with high daytime pressure the home cuff finds 80 (75 to 84); of 100 without, it is right for 80 (77 to 82).
- Of people less than 5 mm Hg under 135/85 at home, 28% (16 to 43) were high on the monitor; of those lower, 8% (6 to 10).
- Printed values matched: 78 of 78, and 56 of 58 more from the appendix.

## Results by group
**Home minus monitor and share found, by sex and country:** 1 consistent, 1 gap, 6 unclear. With all labels looked at together: the same.
- Gap: Kenya, +3.9 mm Hg against The Gambia (2.6 to 5.3), limit 2 mm Hg.

Unclear among others: women, -2.9 mm Hg against men (-4.3 to -1.4). Women are read 0.8 and men 3.5 above the monitor.

## Who is not in the data
People in US homes, people who were not trained, and people with fewer than 3 days of readings. The public file holds no age, arm size, race, ethnicity or income.

## Limits and corrections
- The study says that accuracy does not differ by sex or age group. Its own numbers do not support that: in Kenya AUROC is 6.7 points higher in women (0.2 to 13.2; it may be chance), and among people without high pressure the cuff is right for 88% at ages 30-39 and 59% at 70 or older (from print only).
- The module failed its own release rule on that sentence at first. The status changed when the study's appendix, read afterwards, printed the same difference.
- The simulated people are not close: 12 of 21 held-out values match. Read the scenarios for direction, not size.

## Fields that match SCHARE's core data elements
The simulated people file has one trait, sex, as woman or man. It is not yet in `../cde_map.csv`; in the other modules this column matches the core element in part.

## How it was made
Code written by Claude Code (claude-opus-5-6); no language model runs inside the module. Uri Kartoun reviews.

*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*
