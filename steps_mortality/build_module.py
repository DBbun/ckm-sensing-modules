"""Module 1 end to end with one command: every part of a finished module, and the list of parts in module.json.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md. The build stops if a part is missing or a condition set in advance fails.

  python -I steps_mortality/build_module.py <nhanes_2005_dir> --java <java> --validator <validator_cli.jar>
Add --saved-scenarios to skip the twelve scenarios, which take about five minutes.
Without the folder the saved real-data results are used; without the validator the saved validation is used, if the FHIR files are the same.
The independent check (independent.py) is never run from here: its saved result is used.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import companion    # noqa: E402
import fhir_export  # noqa: E402
import make_docs    # noqa: E402
import run          # noqa: E402

VERSION = make_docs.VERSION
FHIR = ["fhir/SYNTHETIC_people_bundle.json", "fhir/population_result_bundle.json", "fhir/definitions/Measure-steps-and-mortality.json", "fhir/definitions/Measure-steps-and-mortality-by-group.json",
        "fhir/definitions/CodeSystem-steps-module-codes.json", "fhir/definitions/StructureDefinition-steps-group-label.json"]
PARTS = {                                           # what a finished module contains (section 1 of the rules): files that hold it
    "code": ["wear.py", "cox.py", "run.py", "check5.py", "independent.py", "fetch.py", "fetch_2011_2014.py", "companion.py", "fhir_export.py", "make_docs.py", "build_module.py"],
    "source's reported numbers, with where each was read": ["source_ir.json"],
    "labeled synthetic data": ["synthetic/SYNTHETIC_people.csv"],
    "figures": ["report/figure.png"],
    "scenarios that rerun with other assumptions": ["companion.py", "results/scenarios.json"],
    "results of every check": ["results/rerun_2005_2006.json", "results/check3.json", "results/check5.json", "results/independent_2011_2014.json", "results/diet_sensitivity.json", "results/virtual_cohort.json"],
    "inputs labeled observed or assumed, results labeled projected": ["results/virtual_cohort.json", "synthetic/data_dictionary.csv", "inputs.json"],
    "function other code can call": ["companion.py"],
    "FHIR export, people and population results": FHIR + ["fhir/validation.json"],
    "data dictionary": ["synthetic/data_dictionary.csv"],
    "datasheet": ["synthetic/DATASHEET.md"],
    "report a person can read": ["report/module1_report.html", "report/module1_report.pdf"],
    "real-data files with checksums": ["data_manifest.tsv", "data_manifest_2011_2014.tsv", "data_manifest_diet.tsv"],
    "rules written in advance": ["complete_module_protocol.md", "independent_protocol.md"],
}


def sha(f):
    """Line endings are ignored, so the same file has the same checksum on Windows and Linux."""
    with open(os.path.join(HERE, f), "rb") as h:
        return hashlib.sha256(h.read().replace(b"\r\n", b"\n")).hexdigest()


def load(f):
    with open(os.path.join(HERE, f), encoding="utf-8") as h:
        return json.load(h)


def validate(java, jar):
    files = {f: sha(f) for f in FHIR}
    if not (java and jar):
        v = load("fhir/validation.json")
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
    companion.dump(v, "fhir", "validation.json")
    return v


def manifest(v):
    R, C3, I, V, S = (load(f"results/{k}.json") for k in ("rerun_2005_2006", "check3", "independent_2011_2014", "virtual_cohort", "scenarios"))
    missing = [f"{k}: {f}" for k, fs in PARTS.items() for f in fs if not os.path.exists(os.path.join(HERE, f)) or not os.path.getsize(os.path.join(HERE, f))]
    ok = lambda n: bool(t := [c["result"] for c in R["checks"] if c["check"].startswith(n)]) and all(x == "pass" for x in t)      # noqa: E731
    must = {**S["must_hold"], "FHIR validator: 0 errors": v["errors"] == 0}
    rule = {f"check {n} passes": ok(n) for n in "124"}
    labels = lambda r: {t: sum(g["label"] == t for q in r["groups"].values() for g in q) for t in ("consistent", "gap stated", "insufficient evidence")}      # noqa: E731
    failed = [k for k, t in {**must, **rule}.items() if not t]
    m = dict(module="1. Daily steps and mortality", version=VERSION, date=make_docs.DATE, status="complete, with an independent check" if not failed else "not released: " + "; ".join(failed),
             status_meaning="Every part exists. All four of the source's claims hold in people it did not use, with two step algorithms; the size agrees with the source for one algorithm at the middle level and is unclear otherwise. A link, not proof of an effect. Research monitors, not phones or consumer watches.",
             release_rule={**rule, "check 3, rerun on the source's survey": C3["counts"]["check 3"], "check 3 misses, published": {r["value"]: r["cause"] for r in C3["values"] if not r["matched"]}},
             independent_check={r["algorithm"]: dict(people=r["matched"]["n"], deaths=r["matched"]["deaths"], claims_that_hold=f"{sum(r['matched']['claims'].values())} of 4", size_against_the_source=r["matched"]["size"], check_5_labels=labels(r)) for r in I["results"].values()},
             conditions_set_in_advance=must, synthetic_people=V["counts"], fhir_validation={k: v[k] for k in ("tool", "terminology_checking", "errors", "warnings")},
             model_calls=dict(by_this_code="none: no part of the module calls a language model when it runs", used_to_write_it=["Claude Code, claude-opus-5-5 (version 0.1)", "Claude Code, claude-opus-5-6 (the independent check, and version 0.2)"], reviewed_by="Uri Kartoun"),
             parts={k: {f: sha(f) for f in fs} for k, fs in PARTS.items()} if not missing else {},
             not_included=["phones and consumer watches (no open data with deaths found)", "the source's 2003-2004 half (its step counts are not public)", "a web address for the function (Phase II)"])
    return m, missing, failed


def main():
    p = argparse.ArgumentParser()
    p.add_argument("data", nargs="?")
    p.add_argument("--java")
    p.add_argument("--validator")
    p.add_argument("--saved-scenarios", action="store_true", help="use the saved scenarios (they take about five minutes)")
    a = p.parse_args()
    if a.data:
        run.main(a.data)
        companion.dump(companion.measure(a.data), "inputs.json")
    companion.main(["--people" if a.saved_scenarios else "--all"])
    fhir_export.main()
    v = validate(a.java, a.validator)
    make_docs.main()
    m, missing, failed = manifest(v)
    if missing:
        sys.exit("STOP: not complete. Missing: " + "; ".join(missing))
    companion.dump(m, "module.json")
    print(f"module 1: {m['status']}; {len(m['parts'])} parts; FHIR {v['errors']} errors, {v['warnings']} warnings")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
