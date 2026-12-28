# Module activity_youth_6_19 (version 0.1.0)

Made by DBbun's engine with one command from PMC3242154: Physical Activity in US Youth: Impact of Race/Ethnicity, Age, Gender, & Weight Status. DBbun LLC, SCHARE Smart Devices, Phase I. This file and every other file here was written by the engine; do not edit them by hand.

**Status: released, reproduction only.** Checks 1, 2 and 4 passed and every part was made by one command. It was rerun on the study's own public data, so it is not independently validated.

- **Start here:** `report/report.pdf`
- **Published values:** 72 of 72 agree (`results/check3.json`); claims: `results/check4.json`; groups: `results/check5.json`
- **Code of the measure:** `analyze.py`, run only in the engine's container. Method choices the paper leaves open: `open_choices.json`
- **Numbers read from the paper:** `source_values.json`
- **Simulated people:** `synthetic/` (never evidence), plan `cohort_plan.json`
- **FHIR R4:** `fhir/` (0 errors, 12 warnings from the official validator)
- **All parts, checksums and model calls:** `module.json`
- **Data files used, with checksums:** `data_manifest.tsv`; the files are public and are not copied here

```
python -I Engine/build.py --rerun Modules/activity_youth_6_19
python -I Engine/whatif.py Modules/activity_youth_6_19 --set counts_times=0.9
```
