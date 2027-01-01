"""Module 8 end to end with one command: every part of a finished module, and the list of parts in module.json.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md. The build stops if a part is missing or a condition set in advance fails. If only the release
rule is not met, every part is still built, and the status says what is not met.

  python -I home_cuff/build_module.py <home_bp_dir> --java <java> --validator <validator_cli.jar>
Without the folder the saved real-data results are used; without the validator the saved validation is used, if the FHIR files are the same.
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import companion    # noqa: E402
import fhir_export  # noqa: E402
import home_cuff    # noqa: E402
import make_docs    # noqa: E402
import run          # noqa: E402

VERSION, load, dump = make_docs.VERSION, run.load, run.dump
FHIR = ["fhir/SYNTHETIC_people_bundle.json", "fhir/population_result_bundle.json", "fhir/definitions/Measure-home-cuff-against-monitor.json", "fhir/definitions/Measure-home-cuff-found.json",
        "fhir/definitions/CodeSystem-home-cuff-module-codes.json", "fhir/definitions/StructureDefinition-home-cuff-group-label.json"]
PARTS = {                                           # what a finished module contains (section 1 of the rules): files that hold it
    "code": ["home_cuff.py", "run.py", "companion.py", "fhir_export.py", "make_docs.py", "build_module.py", "../open_cuffs/open_cuffs.py"],
    "source's reported numbers, with where each was read": ["source_ir.json"],
    "labeled synthetic data": ["synthetic/SYNTHETIC_people.csv"],
    "figures": ["report/figure.png"],
    "scenarios that rerun with other assumptions": ["companion.py", "results/scenarios.json"],
    "results of every check": ["results/real.json", "results/virtual_cohort.json", "../open_cuffs/results/home.json"],
    "inputs labeled observed or assumed, results labeled projected": ["results/virtual_cohort.json", "synthetic/data_dictionary.csv", "inputs.json"],
    "function other code can call": ["home_cuff.py", "companion.py"],
    "FHIR export, people and population results": FHIR + ["fhir/validation.json"],
    "data dictionary": ["synthetic/data_dictionary.csv"],
    "datasheet": ["synthetic/DATASHEET.md"],
    "report a person can read": ["report/module8_report.html", "report/module8_report.pdf"],
    "real-data files with checksums": ["data_manifest.tsv"],
    "rules written in advance": ["complete_module_protocol.md", "../open_cuffs/protocol.md"],
}


def sha(f):
    """Line endings are ignored, so the same file has the same checksum on Windows and Linux."""
    with open(os.path.join(HERE, f), "rb") as h:
        return hashlib.sha256(h.read().replace(b"\r\n", b"\n")).hexdigest()


def validate(java, jar):
    files = {f: sha(f) for f in FHIR}
    if not (java and jar):
        v = load("fhir", "validation.json")
        if v["sha256"] != files:
            sys.exit("STOP: the FHIR files changed since the last validation; run again with --java and --validator")
        return v
    p = subprocess.run([java, "-jar", jar, *(os.path.join(HERE, f) for f in FHIR), "-version", "4.0.1", "-ig", os.path.join(HERE, "fhir", "definitions")], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    got = re.findall(r"(\d+) errors, (\d+) warnings, (\d+) notes", p.stdout)
    if len(got) != len(FHIR):
        sys.exit("STOP: the validator did not report on every file:\n" + p.stdout[-1500:] + p.stderr[-500:])
    v = dict(tool="official HL7 FHIR validator " + (re.search(r"Version ([\d.]+)", p.stdout) or [0, "?"])[1], fhir="R4 (4.0.1)",
             terminology_checking="on" if re.search(r"Connected to Terminology Server|tx\.fhir\.org", p.stdout) else "off",
             errors=sum(int(g[0]) for g in got), warnings=sum(int(g[1]) for g in got), files={f: dict(errors=int(g[0]), warnings=int(g[1]), notes=int(g[2])) for f, g in zip(FHIR, got)},
             warning_texts=sorted({re.sub(r"^.*?\): ", "", w).strip()[:200] for w in re.findall(r"Warning @ (.*)", p.stdout)}), sha256=files)
    dump(v, "fhir", "validation.json")
    return v


def manifest(v):
    R, V, C = (load("results", f"{k}.json") for k in ("real", "virtual_cohort", "scenarios"))
    missing = [f"{k}: {f}" for k, fs in PARTS.items() for f in fs if not os.path.exists(os.path.join(HERE, f)) or not os.path.getsize(os.path.join(HERE, f))]
    must = {**C["must_hold"], "FHIR validator: 0 errors": v["errors"] == 0}
    state, _ = make_docs.status(R, C, v["errors"])
    m = dict(module="8. Blood pressure cuff used at home", version=VERSION, date=make_docs.DATE, status=state,
             status_meaning="Every part exists. The published numbers are reproduced in the paper's own data: 1,279 adults in rural Kenya and The Gambia, trained by community health workers, one cuff model. Not US homes. It does not mean that home cuffs are accurate, that they can replace a 24-hour monitor, or that they work equally well in every group.",
             release_rule={f"check {n} passes": R[f"check{n}"]["result"] == "pass" for n in (1, 2, 4)}, check_3=R["check3"]["all"],
             check_4_first_result=R["check4"]["first_result"], check_4_sentence_wider_than_its_numbers=R["check4"]["wider_than_the_papers_numbers"], check_3_appendix={k: R["check3"]["appendix"][k] for k in ("matched", "of")},
             check_4_not_met=[f"claim {r['claim']}, {r['country']}: {r['in_words']}: {r['value']} {r['outcome']}" for r in R["check4"]["claims"] if r["fault"]],
             check_5_labels=R["check5"]["labels"], conditions_set_in_advance=must, overestimates_high_is_not_shown_to_be_the_cuff=C["overestimates_high"]["does_not_show_it"], synthetic_people=V["counts"],
             fhir_validation={k: v[k] for k in ("tool", "terminology_checking", "errors", "warnings")},
             model_calls=dict(by_this_code="none: no part of the module calls a language model when it runs", used_to_write_it=["Claude Code, claude-opus-5-6"], reviewed_by="Uri Kartoun"),
             parts={k: {f: sha(f) for f in fs} for k, fs in PARTS.items()} if not missing else {},
             not_included=["the source's data (each user downloads them under their terms)", "people in US homes, and people who were not trained", "age, arm size, race, ethnicity and income: not in the published file (accuracy by age is read from print only)", "a web address for the function (Phase II)"])
    return m, missing, [k for k, t in must.items() if not t]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("data", nargs="?", help="the folder with the source's files")
    p.add_argument("--java")
    p.add_argument("--validator")
    a = p.parse_args()
    home_cuff._self_test()
    if a.data:
        run.main(a.data)
    companion.main(["--all"])
    fhir_export.main()
    v = validate(a.java, a.validator)
    make_docs.main()
    m, missing, failed = manifest(v)
    if missing:
        sys.exit("STOP: not complete. Missing: " + "; ".join(missing))
    dump(m, "module.json")
    print(f"module 8: {m['status']}; {len(m['parts'])} parts; FHIR {v['errors']} errors, {v['warnings']} warnings")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
