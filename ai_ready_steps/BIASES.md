# Known biases, and what was done about each (steps dataset 1.0.0)

Written by `ai_ready_steps.py`; numbers from `results/build.json`. *Corrected* means that the usual method was applied, not that no bias is left. Shares of people are plain; the comparison of the two weights is weighted.

| Bias | What was done | How large, and how |
|---|---|---|
| Some groups were sampled more than others | **corrected** | Survey weights, strata and sampling units are in the table and must be used |
| Who wears the monitor is not chance | **in part** | 14.8% of adults are not in the main sample. By race and Hispanic origin: from 12.6% (NH White) to 22.7% (NH Asian). By income: below 1.3 times the poverty line 14.6%, 3.5 or more 15.0%. A second weight lets similar people stand for them (factor 1.11 to 1.45). Mean steps 8,626 become 8,648; hazard ratio 0.49 (0.41 to 0.58) becomes 0.49 (0.41 to 0.59) |
| The second weight does not know income, walking or health | **not corrected** | income below 1.3: 20.4% of everybody, 20.2% with the first weight, 20.4% with the second; difficulty walking: 11.3% of everybody, 11.5% with the first weight, 11.5% with the second; fair or poor health: 20.5% of everybody, 20.1% with the first weight, 20.2% with the second |
| Why a person has no monitor data is unknown | **not corrected** | 12.2% have none. Refusal, a monitor not sent back or damage: the survey does not say which |
| People who were not examined at all, or live in institutions | **in part** | The survey's own weights allow for people who refused; people in institutions are not in the survey |
| A rule for valid days leaves out some groups more than others | **not corrected** | Under a rule of 4 valid days 19.4% would be out (19.8% with low income, 18.1% with high). The table keeps all days, so that another rule can be tried |
| The step count depends on the algorithm | **not corrected** | Median on the same valid days: 7,742 steps with the main algorithm, 11,076 with the second. Both are given; neither is called true |
| A wrist monitor may miss steps with a walker, a cane or a cart | **not corrected** | The table does not say who uses one; difficulty walking is given, where it was asked |
| A research monitor is not a phone or a consumer watch | **not corrected** | Nothing here holds for another device |
| Illness lowers steps and raises the risk of death | **not corrected** | An association in this table is not an effect of walking. The module also reports the result without the first 24 months |
| Difficulty walking was not asked of everybody | **not corrected** | 52.5% were not asked (under 60, no limitation reported) and are marked so; the module counts them as without difficulty |
| Groups too broad to see everybody | **not corrected** | 151 adults are "other or multiracial", among them American Indian and Alaska Native people; no core answer is given for them |
| Ages from 80 and incomes from 5 times the poverty line are cut off | **not corrected** | 658 and 1,260 adults, flagged |
| Health, illnesses, smoking and drinking are self-reported | **not corrected** | General health is empty for 9.1% and income for 8.7%. Not filled in |

14 biases: 1 corrected, 2 in part, 11 not corrected.
