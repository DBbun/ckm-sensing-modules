"""FHIR R4 export of module 7: six SYNTHETIC people, and the module's real population result.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
  fhir/SYNTHETIC_people_bundle.json    a woman and a man for each cuff size, tagged as test data. Every reading by both methods is a
      blood pressure panel (LOINC 85354-9, 8480-6, 8462-4) with its device, the size of the cuff and its provenance. One reading
      is missing and marked absent; one typing error is kept, with a note.
  fhir/population_result_bundle.json   real NHANES 2017-2018 aggregates as a MeasureReport: mean systolic difference and its 95%
      limits for everyone and for each group, with both labels. No group under 11 people.
  fhir/definitions/                    the Measure the result reports on, its short code list, and the small extension that carries the two labels.
Run:      python -I bp_cuff/fhir_export.py
Validate: java -jar validator_cli.jar bp_cuff/fhir/<file> -version 4.0.1 -ig bp_cuff/fhir/definitions   (build_module.py does it)
"""
import datetime as dt
import html
import json
import os
import sys
import uuid

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import companion     # noqa: E402
import automated_cuff  # noqa: E402
import message_test  # noqa: E402

OUT = os.path.join(HERE, "fhir")
NS = uuid.UUID("0b0b7a0e-3c55-4b43-9d0c-6f5a7f2f9e07")
BASE = "https://dbbun.com/fhir/"
VERSION = "0.4.1"
LOINC, UCUM = "http://loinc.org", "http://unitsofmeasure.org"
HL7 = "http://terminology.hl7.org/CodeSystem/"
HTEST = {"system": HL7 + "v3-ActReason", "code": "HTEST", "display": "test health data"}
DAY = dt.datetime(2027, 3, 1, 9, 0, tzinfo=dt.timezone.utc)          # synthetic calendar
PRODUCED = "2026-12-29T12:00:00Z"
LOCAL = "urn:uuid:" + str(uuid.uuid5(NS, "codes"))                     # this module's own short code list; resolved from the file, not online
EXT = BASE + "StructureDefinition/group-label"


def ref(name):
    return {"reference": "urn:uuid:" + str(uuid.uuid5(NS, name))}


def ts(minute):
    return (DAY + dt.timedelta(minutes=minute)).isoformat().replace("+00:00", "Z")


def add(entries, name, resource, text):
    r = {"resourceType": resource.pop("resourceType")}
    if "meta" in resource:
        r["meta"] = resource.pop("meta")
    r["text"] = {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">' + html.escape(text) + "</div>"}
    entries.append({"fullUrl": ref(name)["reference"], "resource": {**r, **resource}})
    return ref(name)


def coded(code, display):
    return {"coding": [{"system": LOINC, "code": code, "display": display}], "text": display}


def mmhg(v):
    return {"value": v, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"}


def six_people():
    """The first synthetic woman and man, aged 40 or over, for each cuff size (seed 1); for the man with the extra-large cuff, the
    first one who gets the message, so the file has an example of it."""
    P = pd.read_csv(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"))
    P = P[P["age"] >= 40]
    six = [P[(P["cuff"] == c) & (P["sex"] == s)].iloc[0] for c in companion.CUFFS for s in ("Women", "Men")]
    S, Q = (P[[f"cuff_{k}{i}" for i in (1, 2, 3)]].mean(axis=1) for k in ("sys", "dia"))
    got = [message_test.message(a, b, c) is not None for a, b, c in zip(S, Q, P["cuff"])]
    six[5] = P[np.array(got) & (P["sex"] == "Men")].iloc[0]
    return six


def people_bundle():
    E = []
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    app = add(E, "app", {"resourceType": "Device", "status": "active", "owner": org, "deviceName": [{"name": "DBbun cuff module", "type": "user-friendly-name"}],
                         "version": [{"value": VERSION}], "type": {"text": "Software"}}, f"DBbun cuff module {VERSION}")
    dev = {(k, c): add(E, f"{k}-{c}", {"resourceType": "Device", "status": "active", "deviceName": [{"name": f"{n} (simulated)", "type": "user-friendly-name"}], "type": {"text": t},
                                       "property": [{"type": {"text": "Cuff size"}, "valueCode": [{"text": c.replace("Cuff ", "")}]}]}, f"{n} (simulated), {c.lower()}")
           for k, n, t in (("mercury", "Mercury sphygmomanometer", "Mercury sphygmomanometer"), ("cuff", "Automated upper-arm cuff", "Automated upper-arm blood pressure monitor")) for c in companion.CUFFS}
    made, notes = {q: [] for q in dev}, dict(absent=0, typing_error=0, message=0)
    for j, p in enumerate(six_people()):
        who = add(E, f"patient-{j}", {"resourceType": "Patient", "meta": {"security": [HTEST]}, "identifier": [{"system": BASE + "synthetic-person", "value": str(p["id"])}],
                                      "gender": "female" if p["sex"] == "Women" else "male", "birthDate": str(DAY.year - int(p["age"]) - 1)}, "SYNTHETIC person (test health data), not a real patient")
        mean = [sum(p[f"cuff_{s}{i}"] for i in (1, 2, 3)) / 3 for s in ("sys", "dia")]
        msg = message_test.message(mean[0], mean[1], p["cuff"])
        for d, (k, label) in enumerate((("mercury", "mercury"), ("cuff", "automated cuff"))):
            for i in (1, 2, 3):
                s, q = int(p[f"{k}_sys{i}"]), int(p[f"{k}_dia{i}"])
                absent, typo = (j, k, i) == (0, "cuff", 3), (j, k, i) == (1, "cuff", 2)
                if typo:
                    s = 10 * s + 4
                comp = [{"code": coded("8480-6", "Systolic blood pressure")}, {"code": coded("8462-4", "Diastolic blood pressure")}]
                gone = {"coding": [{"system": HL7 + "data-absent-reason", "code": "not-performed", "display": "Not Performed"}], "text": "Reading not taken; not counted as zero"}
                for c, v in zip(comp, (s, q)):
                    c.update({"dataAbsentReason": gone} if absent else {"valueQuantity": mmhg(v)})
                o = {"resourceType": "Observation", "meta": {"profile": ["http://hl7.org/fhir/StructureDefinition/bp"], "security": [HTEST]}, "status": "final",
                     "category": [{"coding": [{"system": HL7 + "observation-category", "code": "vital-signs", "display": "Vital Signs"}]}],
                     "code": coded("85354-9", "Blood pressure panel with all children optional"), "subject": who, "performer": [org], "device": dev[k, p["cuff"]],
                     "effectiveDateTime": ts(60 * d + 2 * i), "component": comp}
                note = []
                if typo:
                    note.append("Typed value out of the plausible range (systolic 60-270 mm Hg); left out of averages. Check the entry.")
                if msg and k == "cuff" and i == 3:
                    note.append(f"Average of the three readings {mean[0]:.0f}/{mean[1]:.0f} with the automated extra-large cuff, just under 130/80: {msg}. No reading was altered.")
                    notes["message"] += 1
                if note:
                    o["note"] = [{"text": t} for t in note]
                notes["absent"] += absent
                notes["typing_error"] += typo
                made[k, p["cuff"]].append(add(E, f"obs-{j}-{k}-{i}", o, f"SYNTHETIC. {label}, reading {i}: " + ("not taken" if absent else f"{s}/{q} mmHg") + f"; {p['cuff'].lower()}"))
    ptype = lambda c, d: {"coding": [{"system": HL7 + "provenance-participant-type", "code": c, "display": d}]}
    for (k, c), targets in made.items():
        add(E, f"prov-{k}-{c}", {"resourceType": "Provenance", "target": targets, "recorded": PRODUCED,
                             "agent": [{"type": ptype("performer", "Performer"), "who": dev[k, c]}, {"type": ptype("assembler", "Assembler"), "who": app, "onBehalfOf": org}]},
            f"Provenance: simulated {k} readings, {c.lower()}, written by the DBbun cuff module")
    return {"resourceType": "Bundle", "meta": {"security": [HTEST]}, "type": "collection", "timestamp": PRODUCED, "entry": E}, notes


SCORES = (("mean", "est", "Mean systolic difference, mercury minus automated cuff"), ("low", "lo", "Lower 95% confidence limit of the mean difference"), ("high", "hi", "Upper 95% confidence limit of the mean difference"))


def own(code, text):
    return {"coding": [{"system": LOCAL, "code": code, "display": text}], "text": text}


def slug(t):
    return "by-" + "-".join("".join(c if c.isalnum() else " " for c in t.lower()).split())


def code_list(titles):
    return {"resourceType": "CodeSystem", "id": "cuff-module-codes", "text": {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">Names of the three statistics and ten groupings of the cuff module</div>'},
            "url": LOCAL, "version": VERSION, "name": "CuffModuleCodes", "title": "Codes of the cuff module", "status": "draft", "experimental": False, "date": PRODUCED[:10], "publisher": "DBbun LLC",
            "description": "Names of the three statistics and the groupings the cuff module reports.", "caseSensitive": True, "content": "complete",
            "concept": [{"code": k, "display": t, "definition": t} for k, _, t in SCORES] + [{"code": slug(t), "display": t, "definition": f"Grouping: {t}"} for t in titles]}


def label_extension():
    return {"resourceType": "StructureDefinition", "id": "group-label", "text": {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">Two labels for one population group</div>'}, "url": EXT, "version": VERSION, "name": "GroupLabel", "title": "Fairness and consistency labels of a group", "status": "draft",
            "date": PRODUCED[:10], "publisher": "DBbun LLC",
            "description": "Two labels for one population group: check 5 (the difference between the group and everybody else; corrected 2026-12-29) and distance from the reference (added after the first results).",
            "fhirVersion": "4.0.1", "kind": "complex-type", "abstract": False, "context": [{"type": "element", "expression": "MeasureReport.group"}, {"type": "element", "expression": "MeasureReport.group.stratifier.stratum"}],
            "type": "Extension", "baseDefinition": "http://hl7.org/fhir/StructureDefinition/Extension", "derivation": "constraint",
            "differential": {"element": [
                {"id": "Extension", "path": "Extension", "short": "Label of a population group", "definition": "The label a group gets in the fairness and consistency check, in words.", "max": "2"},
                {"id": "Extension.extension", "path": "Extension.extension", "max": "0"},
                {"id": "Extension.url", "path": "Extension.url", "fixedUri": EXT},
                {"id": "Extension.value[x]", "path": "Extension.value[x]", "min": 1, "type": [{"code": "string"}]}]}}


def result_bundle(R):
    md = R["mean_difference"]["Overall"]
    titles = list(dict.fromkeys(g["grouping"] for g in R["check5"]))
    rows = [g for g in R["check5"] if "sbp" in g]
    E, url = [], BASE + "Measure/automated-cuff-vs-mercury"
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    count = {"coding": [{"system": HL7 + "measure-population", "code": "measure-population", "display": "Measure Population"}]}
    lab = lambda a, b: [{"url": EXT, "valueString": f"check 5, against everybody else: {a}"}, {"url": EXT, "valueString": f"against the reference (added after the first results): {b}"}]
    D = []
    add(D, "measure", {"resourceType": "Measure", "id": "automated-cuff-vs-mercury", "url": url, "version": VERSION, "name": "AutomatedCuffVersusMercury", "title": "Automated cuff against mercury, by group", "status": "draft", "date": PRODUCED[:10],
                       "publisher": "DBbun LLC", "description": "Mean systolic difference between a mercury reading and an automated upper-arm cuff in the same adults, with 95% confidence limits. After Ostchega et al., 2021 and 2022.",
                       "scoring": {"coding": [{"system": HL7 + "measure-scoring", "code": "continuous-variable", "display": "Continuous Variable"}]},
                       "group": [{"code": own(k, t), "population": [{"code": count, "criteria": {"language": "text/plain", "expression": "Adults 18 and over with three complete readings by both methods, not pregnant"}}],
                                  "stratifier": [{"code": own(slug(g), g)} for g in titles]} for k, _, t in SCORES]},
        "Measure: mean systolic difference, mercury minus automated cuff, by group")
    groups = []
    for key, f, text in SCORES:
        strat = []
        for t in titles:
            st = []
            for g in rows:
                if g["grouping"] == t:
                    s = {"extension": lab(g["label"], g["reference_label"])} if key == "mean" else {}
                    st.append({**s, "value": {"text": g["group"]}, "population": [{"code": count, "count": g["n"]}], "measureScore": mmhg(g["sbp"][f])})
            strat.append({"code": [own(slug(t), t)], "stratum": st})
        groups.append({**({"extension": [{"url": EXT, "valueString": f"against the reference (added after the first results): {md['reference_label']}"}]} if key == "mean" else {}),
                       "code": own(key, text), "population": [{"code": count, "count": md["n"]}], "measureScore": mmhg(md["sbp"][f]), "stratifier": strat})
    add(E, "report", {"resourceType": "MeasureReport", "status": "complete", "type": "summary", "measure": f"{url}|{VERSION}", "date": PRODUCED, "reporter": org,
                      "period": {"start": "2017", "end": "2018"}, "group": groups},
        f"Real aggregates, NHANES 2017-2018 (public files). Mean systolic difference {md['sbp']['est']} mm Hg ({md['sbp']['lo']} to {md['sbp']['hi']}) in {md['n']} adults, and for {len(rows)} groups. "
        "Evidence level: reproduction only, not an independent check.")
    return {"resourceType": "Bundle", "type": "collection", "timestamp": PRODUCED, "entry": E}, D[0]["resource"], code_list(titles), len(rows)


def main():
    with open(os.path.join(HERE, "results", "reproduction.json"), encoding="utf-8") as f:
        R = json.load(f)
    with open(os.path.join(HERE, "results", "automated_cuff.json"), encoding="utf-8") as f:
        R = automated_cuff.with_rows(R, json.load(f))
    people, notes = people_bundle()
    result, measure, codes, n = result_bundle(R)
    for name, o in (("SYNTHETIC_people_bundle.json", people), ("population_result_bundle.json", result), ("definitions/Measure-automated-cuff-vs-mercury.json", measure), ("definitions/CodeSystem-cuff-module-codes.json", codes),
                    ("definitions/StructureDefinition-group-label.json", label_extension())):
        os.makedirs(os.path.join(OUT, "definitions"), exist_ok=True)
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(o, f, indent=1)
    kinds = {}
    for e in people["entry"]:
        kinds[e["resource"]["resourceType"]] = kinds.get(e["resource"]["resourceType"], 0) + 1
    print("SYNTHETIC people:", kinds, notes, "| real population result:", n, "groups")


if __name__ == "__main__":
    main()
