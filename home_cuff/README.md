# Module 8: a blood pressure cuff used at home, against a daytime monitor (version 0.2.0)

DBbun LLC, SCHARE Smart Devices, Phase I. Code written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

**Status: complete, reproduction only.** Every part listed in `module.json` exists, and all 78 printed values of the paper are reproduced, and 56 of 58 more from its appendix (the other two: a misprint and, likely, rounding). **One sentence of the paper is wider than its own numbers:** that accuracy does not differ by sex or age group. In Kenya AUROC is 6.7 points higher in women (0.2 to 13.2; it may be chance), and the appendix prints the same. By age, read from print only, 5 of 6 tests differ. Check 4 failed on this at first; why the status changed once the appendix was read, and what speaks against it: `complete_module_protocol.md`, sections 9 to 11. Two-page report: `report/module8_report.pdf`.

**Whose homes.** 1,279 adults in rural Kenya and The Gambia, trained by community health workers, one cuff model (Omron M7 Intelli IT). **Not US homes.** No other open data on home cuffs were found. It does not mean that home cuffs are accurate, that they can replace a 24-hour monitor, or that they work equally well in every group.

**Source and data.** Lucinde RK et al., Lancet Glob Health 2026;14(12):104097 (PMID 42994443, PMC13852338, CC BY 4.0); Harvard Dataverse, doi:10.7910/DVN/5EEUGH (CC BY-NC 4.0 in the record). Download the files yourself under their terms; checksums are in `data_manifest.tsv`. No row of them is here.

## Files
| File | Role |
|---|---|
| `home_cuff.py` | From single home readings to a person's average (first day left out, at least 3 days), and the message for an average just under 135/85 |
| `source_ir.json` | What the paper prints, and where each number was read |
| `run.py` | Real data: checks 1 to 4; writes `results/real.json` and `inputs.json`. The analysis itself is `../open_cuffs/open_cuffs.py`, part A, unchanged |
| `companion.py` | Synthetic people and scenarios; `run_companion()` for other code |
| `synthetic/` | 1,279 SYNTHETIC people, data dictionary, datasheet |
| `fhir_export.py`, `fhir/` | FHIR R4: six SYNTHETIC people, the real population results, definitions, and the validator's result |
| `make_docs.py`, `report/` | Report, figure, datasheet, dictionary |
| `build_module.py`, `module.json` | Everything with one command; the list of parts with checksums, and the status |
| `test_module.py` | Tests on synthetic data and saved files |

## Results
- **Real data:** in `../open_cuffs/README.md` (part A) and the report. New here: 20 printed values not compared before (days measured, number of readings, the 24-hour average), all matched, and accuracy by sex as the paper measures it.
- **"High overestimated, low underestimated":** the paper's correlation is reproduced, but it does not show a cuff that reads high pressures too high. Two methods that are both right at every level give the same correlation if home averages only vary more by chance.
- **Synthetic people (projected, not evidence):** 18 of 18 values they were built from; held out, 6 of 12 from the paper and 6 of 9 from DBbun's analysis of the file. Too many have high pressure, so the scenarios show the direction of a change, not its exact size.
