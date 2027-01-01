# Module cards, and the match with SCHARE's core data elements (2026-12-30)

DBbun LLC, SCHARE Smart Devices, Phase I. Code written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

```
python -I -X utf8 module_cards/make_cards.py          # writes cards/ and cde_map.csv
python -I -X utf8 module_cards/make_cards.py test     # builds them again and checks them
```

## The cards
`cards/`: one page for each of the seven public modules. What it is for and not for, the data, the main results, results by group, who is not in the data, limits and corrections, how it was made. The idea of a card for every model is from Mitchell et al., "Model Cards for Model Reporting", 2019 (doi:10.1145/3287560.3287596). These modules are measures that were rerun and checked, not models trained to predict, so the training sections are left out.

- Results are read from each module's result files. The test fails if a number stands in a card and is neither read from a file nor in a short list of typed ones (years, ages, limits, published values).
- Group labels and claims are the corrected ones of `../label_audit/`. The files of the engine-built modules still hold the earlier ones and are not edited by hand.
- A card is only as good as the module: it adds no new evidence.

## The match with the core elements
`core_elements.json`: 11 of the 28 SCHARE/PhenX Core Common Data Elements, read from the NIH CDE Repository on 2026-12-30. `cde_map.csv`: every value of every matching column in the five modules that have a data dictionary. (The steps module joined on 2027-01-01.)

30 columns correspond to a core element:

| Result | Columns | Which |
|---|---|---|
| Exact | 1 | age (youth module) |
| Partial | 10 | age of adults (80 or 85 stands for that age or over), sex (the survey did not ask about the birth certificate), race and ethnicity (youth module) |
| Partial, and some values fit nothing | 11 | race and ethnicity where a group is mixed ("other or multiracial", "Black and others"), medicine for blood pressure, and in the steps module smoking and six illnesses (the survey asked "ever told", the element asks about now) |
| No value fits | 8 | education, income, living with a partner, diabetes |

**What this shows.** The groups of the published studies are too coarse. "High school or less" covers six values of the element, and income against the poverty line cannot be turned back into dollars. Nothing was guessed to fill these. Data collected in Phase II should therefore record the element's own answer first and make the study's groups from it: education, income range and household size, type of diabetes, and race and ethnicity with more than one choice.

**Limits.** The match was made by reading the definitions, once, by the AI assistant; no second person has checked it. The simulated people take their groups from the papers, so a better match needs the survey files, not better code. Three columns of the steps module (drinking, health in the person's own words, difficulty walking) were not compared: one of the 17 elements not read yet may fit. The glucose module's simulated people have no age, sex or other trait, because its paper reports nothing by group; HbA1c was not compared either. The repository's own rules for accepting data may ask for more.
