# CKM sensing modules

Executable companions of published studies on consumer and clinical sensing for cardiovascular-kidney-metabolic
(CKM) health, built by DBbun LLC (Cambridge, MA; https://dbbun.com). Each module turns one source into runnable code
that reruns or reproduces the source's main result on open data, checks the result against the source, and reports
how the measure holds up across population groups.

Prototype v0.1, December 2026. Phase I prototype for the NIMHD SCHARE Smart Devices and Sensing Technologies
Challenge. Not a medical device; no clinical advice.

## Modules

| Module | Source | Open data | What the rerun is |
|---|---|---|---|
| [`steps_mortality`](steps_mortality/) | Saint-Maurice et al., JAMA 2020 (PMID 32207799): daily steps and mortality | NHANES 2005-2006 accelerometry and public-use linked mortality | The source's analysis rerun on one of its two survey cycles (partial; see the module README) |
| [`cgm_gmi`](cgm_gmi/) | Bergenstal et al., Diabetes Care 2018 (PMID 30224348); Battelino et al., Diabetes Care 2019 (PMID 31177185): GMI and time in range | BIG IDEAs and CGMacros (PhysioNet, open access) | A rerun on open data the sources did not use |
| [`bp_cuff`](bp_cuff/) | Ostchega et al., Am J Hypertens 2022 (PMID 35333925) and NCHS Series 2 No. 187: automated cuff vs mercury sphygmomanometer | NHANES 2017-2018 | A reproduction on the source's own public data (no open paired dataset exists for a rerun) |

Each module folder has its own README with the results, the known differences from the source, and how to run it.

## How every module is checked

- **Check 1, runs:** the code runs end to end, including a self-test on labeled synthetic data.
- **Check 2, types and ranges:** values fall in valid ranges; out-of-range values are flagged and counted.
- **Check 3, statistics:** the module's estimates are compared with the source's, with confidence intervals.
- **Check 4, source:** the qualitative claims of the source are tested one by one.
- **Check 5, fairness and consistency:** one statistic is computed in each population group (for example sex, age,
  race and Hispanic origin, income, device or wear level) and labeled with the labeling rule below.

**Labeling rule (check 5).** A group is labeled **insufficient evidence** if it has fewer than 30 people,
**consistent** if its 95% confidence interval includes the overall value, and **gap stated** otherwise.
Groups with fewer than 11 people are suppressed.

## Data

No data files are in this repository. Each module's `fetch.py` downloads the public files it needs into a folder you
choose and writes a SHA-256 manifest; the `data_manifest*.tsv` files list the exact files behind v0.1, so a new
download whose hashes differ shows that the publisher changed a file. Results in `results/` are aggregates only.
Synthetic data appear only in self-tests and are labeled as such.

Dataset terms stay with each dataset: NHANES and NCHS files are public-use files of the CDC National Center for Health
Statistics; BIG IDEAs is under the Open Data Commons Attribution License 1.0; CGMacros is under CC BY-NC-SA 4.0
(non-commercial use only).

## Requirements

Python 3.11 or later with numpy, pandas and scipy. `steps_mortality/check5.py` also uses DBbun's open ckm-public-data
package (https://github.com/DBbun/ckm-public-data) for design-based survey proportions: clone it and pass its `src`
folder as the second argument.

## AI disclosure

Code and documentation were written with AI assistance (Claude Code, Anthropic, model claude-opus-5-5). Uri Kartoun,
PhD (DBbun LLC) chose the sources, the analyses and the rules, and reviews the results.

## License

Code: MIT License (see LICENSE). Data are not redistributed; see Data above.
