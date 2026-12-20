# Reference application: one synthetic person and its FHIR R4 export

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Code written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

- `synthetic_person.py`: one **synthetic** woman aged 58 at Tier 1 (phone steps and a basic home cuff with typed readings, 4 weeks), from a fixed seed. Not a real person and not derived from anyone's records. Four days have no phone data; one typed reading has an extra digit. The mock-up's panel C is drawn from it.
- `fhir_export.py`: writes `output/synthetic_person_bundle.json`, a FHIR R4 Bundle: Patient and Bundle tagged HTEST (test health data); devices; daily steps (LOINC 41950-7), with days without phone data recorded as data absent, not zero; blood pressure panels (LOINC 85354-9, 8480-6, 8462-4) on the FHIR core blood pressure profile, the out-of-range entry kept with a note; Provenance linking each value to its device and to the software that wrote it.
- `output/validation_summary.txt`: the official HL7 validator (7.0.10), terminology checking on: 0 errors, 0 warnings.

Run:
```
python -I reference_app/synthetic_person.py
python -I reference_app/fhir_export.py
java -jar validator_cli.jar reference_app/output/synthetic_person_bundle.json -version 4.0.1
```
