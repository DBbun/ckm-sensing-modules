"""Module 7 end to end with one command: every part of a finished module, and the list of parts in module.json.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md. The build stops if a part is missing or a condition set in advance fails.

  python -I bp_cuff/build_module.py <nhanes_2017_dir> --java <java> --validator <validator_cli.jar>
Without the folder the saved real-data results are used; without the validator the saved validation is used, if the FHIR files are the same.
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
import automated_cuff  # noqa: E402
import companion     # noqa: E402
import fhir_export   # noqa: E402
import make_docs     # noqa: E402
import message_test  # noqa: E402
import run           # noqa: E402

VERSION = "0.4.2"
FHIR = ["fhir/SYNTHETIC_people_bundle.json", "fhir/population_result_bundle.json", "fhir/definitions/Measure-automated-cuff-vs-mercury.json",
        "fhir/definitions/CodeSystem-cuff-module-codes.json", "fhir/definitions/StructureDefinition-group-label.json"]
PARTS = {                                           # what a finished module contains (section 1 of the rules): files that hold it
    "code": ["bp.py", "run.py", "fetch.py", "companion.py", "automated_cuff.py", "message_test.py", "fhir_export.py", "make_docs.py", "build_module.py"],
    "source's reported numbers, with where each was read": ["source_ir.json"],
    "labeled synthetic data": ["synthetic/SYNTHETIC_people.csv"],
    "figures": ["report/figure.png"],
    "scenarios that rerun with other assumptions": ["companion.py", "results/scenarios.json"],
    "results of every check": ["results/reproduction.json", "results/virtual_cohort.json", "results/automated_cuff.json", "results/message_test.json"],
    "inputs labeled observed or assumed, results labeled projected": ["results/virtual_cohort.json", "synthetic/data_dictionary.csv", "inputs.json"],
    "function other code can call": ["companion.py"],
    "FHIR export, people and population result": FHIR + ["fhir/validation.json"],
    "data dictionary": ["synthetic/data_dictionary.csv"],
    "datasheet": ["synthetic/DATASHEET.md"],
    "report a person can read": ["report/module7_report.html", "report/module7_report.pdf"],
    "real-data files with checksums": ["data_manifest.tsv"],
    "rules written in advance": ["complete_module_protocol.md", "automated_cuff_protocol.md", "../reference_label_protocol.md"],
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
             errors=sum(int(g[0]) for g in got), warnings=sum(int(g[1]) for g in got),
             files={f: dict(errors=int(g[0]), warnings=int(g[1]), notes=int(g[2])) for f, g in zip(FHIR, got)},
             warning_texts=sorted({re.sub(r"^.*?\): ", "", w).strip()[:200] for w in re.findall(r"Warning @ (.*)", p.stdout)}), sha256=files)
    companion.dump(v, "fhir", "validation.json")
    return v


def manifest(v):
    R, V, S = load("results/reproduction.json"), load("results/virtual_cohort.json"), load("results/scenarios.json")["scenarios"]
    missing = [f"{k}: {f}" for k, fs in PARTS.items() for f in fs if not os.path.exists(os.path.join(HERE, f)) or not os.path.getsize(os.path.join(HERE, f))]
    ok = lambda n: all(c["result"].startswith(("pass", "consistent")) for c in R["checks"] if c["check"].startswith(n))
    labels = lambda key: {t: sum(g[key] == t for g in R["check5"]) for t in sorted({g[key] for g in R["check5"]})}
    must = {"typing errors kept: check 2 fails in every draw": S["typing errors kept"]["check2_failed_in"] == S["typing errors kept"]["seeds"],
            "same error for everyone: no check 5 label changes": S["same error for everyone"]["check5_labels_changed"] == 0,
            "same error for everyone: groups that were close are no longer close": S["same error for everyone"]["second_label_close_mean"] < S["baseline"]["second_label_close_mean"] / 10,
            "FHIR validator: 0 errors": v["errors"] == 0}
    A, M = load("results/automated_cuff.json")["by_automated_cuff"], load("results/message_test.json")
    m = dict(module="7. Automated cuff against mercury", version=VERSION, date="2026-12-30", status="complete, reproduction only",
             status_meaning="Every part exists. Not validated. In open data on another device (247 clinic patients; OSC-AUS-BPM, doi:10.5281/zenodo.20627164) none of five main findings held: three were contradicted, two undecided. Clinic device. One home cuff was compared with a daytime monitor in rural Kenya and The Gambia (../open_cuffs); US home cuffs are untested.",
             release_rule={"checks 1, 2 and 4 pass": ok("1") and ok("2") and ok("4"), "check 3 misses, published": [c["check"] for c in R["checks"] if c["check"].startswith("3") and c["result"] != "consistent"],
                           "check 5 labels (never block)": labels("label"), "labels against the reference (added after the first results)": labels("reference_label")},
             correction_2026_12_24=dict(what="texts and the message now go by the automated device's own cuff size, not the mercury cuff's (automated_cuff_protocol.md)",
                                        systolic_difference_by_automated_cuff={k: v["sbp"]["est"] for k, v in A.items() if "sbp" in v}, message_decision=M["decision"]),
             correction_2026_12_29=dict(what="check 5 labels now use the interval of the difference between a group and everybody else; before, a group was compared with the overall average as if it were exact. Margin unchanged; made after the results were known (../label_audit/README.md)",
                                        labels_before=labels("label_before_correction"), labels_now=labels("label")),
             conditions_set_in_advance=must, synthetic_people=dict(first_score=V["first_score"], after_one_change=V["counts"]),
             fhir_validation={k: v[k] for k in ("tool", "terminology_checking", "errors", "warnings")},
             model_calls=dict(by_this_code="none: no part of the module calls a language model when it runs", used_to_write_it=["Claude Code, claude-opus-5-5 (version 0.1)", "Claude Code, claude-opus-5-6 (versions 0.2 to 0.4)"],
                              reviewed_by="Uri Kartoun"),
             parts={k: {f: sha(f) for f in fs} for k, fs in PARTS.items()} if not missing else {},
             not_included=["independent check of this device (no open data; another device: ../open_cuffs)", "home cuffs (one, in Kenya and The Gambia: ../open_cuffs; no open US data found)", "a web address for the function (Phase II)", "mapping to common data elements (Phase II)"])
    return m, missing, [k for k, t in must.items() if not t] + ([] if m["release_rule"]["checks 1, 2 and 4 pass"] else ["release rule"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("data", nargs="?")
    p.add_argument("--java")
    p.add_argument("--validator")
    a = p.parse_args()
    if a.data:
        run.main([a.data])
        companion.dump(companion.measure(a.data), "inputs.json")
        automated_cuff.main(a.data)
        message_test.main(a.data)
    companion.main(["--all"])
    fhir_export.main()
    v = validate(a.java, a.validator)
    make_docs.main()
    m, missing, failed = manifest(v)
    if missing or failed:
        sys.exit("STOP: not complete. Missing: " + "; ".join(missing or ["nothing"]) + ". Failed: " + "; ".join(failed or ["nothing"]))
    companion.dump(m, "module.json")
    print(f"module 7: {m['status']}; {len(m['parts'])} parts; FHIR {v['errors']} errors, {v['warnings']} warnings")


if __name__ == "__main__":
    main()
