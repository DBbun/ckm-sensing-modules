"""FHIR R4 export of module 5: six SYNTHETIC people with a glucose sensor, and the module's real population results.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
  fhir/SYNTHETIC_people_bundle.json    two people each with low, middle and high glucose, tagged as test data: mean glucose, GMI, time in range and HbA1c,
      and one day of readings. A reading that did not arrive is marked as having no value, never as zero.
  fhir/population_result_bundle.json   real aggregates from open data as two MeasureReports: GMI against HbA1c, overall and by group, with the labels;
      and two sensors worn by the same people. No group under 11 people.
  fhir/definitions/                    the two Measures, the module's short code list, and the small extension that carries a label.
Run:      python -I cgm_gmi/fhir_export.py
Validate: java -jar validator_cli.jar cgm_gmi/fhir/<file> -version 4.0.1 -ig cgm_gmi/fhir/definitions   (build_module.py does it)
"""
import datetime as dt
import html
import json
import os
import sys
import uuid

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import companion  # noqa: E402

OUT = os.path.join(HERE, "fhir")
NS = uuid.UUID("4e0b6a52-0c55-4b0e-9a8f-5d1a7b3c6f10")      # fixed namespace: same input, same ids
BASE, VERSION = "https://dbbun.com/fhir/", "0.2.0"
LOINC, UCUM, HL7 = "http://loinc.org", "http://unitsofmeasure.org", "http://terminology.hl7.org/CodeSystem/"
HTEST = {"system": HL7 + "v3-ActReason", "code": "HTEST", "display": "test health data"}
DAY = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)                  # synthetic calendar
PRODUCED = "2027-01-01T12:00:00Z"
LOCAL = "urn:uuid:" + str(uuid.uuid5(NS, "codes"))                     # this module's own short code list; resolved from the file, not online
EXT, URL = BASE + "StructureDefinition/gmi-group-label", BASE + "Measure/gmi-against-hba1c"
THREE = (("est", ""), ("lo", "Lower 95% confidence limit: "), ("hi", "Upper 95% confidence limit: "))
NAMES = {"difference": "GMI minus HbA1c, average", "share": "People whose GMI and HbA1c differ by 0.5 points or more",
         "sensors": "GMI from the Abbott Libre Pro minus GMI from the Dexcom G6, same people", "dexcom": "GMI from the Dexcom G6 minus HbA1c, average", "libre": "GMI from the Abbott Libre Pro minus HbA1c, average"}
MEASURES = {"": ("GmiAgainstHba1c", "GMI against HbA1c, overall and by group", ("difference", "share"), "People with 7 or more days of Dexcom G6 readings and a laboratory HbA1c"),
            "-two-sensors": ("GmiTwoSensors", "GMI from two sensors worn by the same people", ("sensors", "dexcom", "libre"), "People who wore both sensors for 7 or more days and had a laboratory HbA1c")}
COUNT = {"coding": [{"system": HL7 + "measure-population", "code": "measure-population", "display": "Measure Population"}]}


def ref(name):
    return {"reference": "urn:uuid:" + str(uuid.uuid5(NS, name))}


def ts(day):
    return (DAY + dt.timedelta(days=day)).isoformat().replace("+00:00", "Z")


def narrative(text):
    return {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">' + html.escape(text) + "</div>"}


def add(entries, name, resource, text):
    r = {"resourceType": resource.pop("resourceType")}
    if "meta" in resource:
        r["meta"] = resource.pop("meta")
    entries.append({"fullUrl": ref(name)["reference"], "resource": {**r, "text": narrative(text), **resource}})
    return ref(name)


def people_bundle():
    I, a = companion.load("inputs.json"), companion.assumptions(dict(people=companion.B))
    P, t = companion.recorded(I, a)
    order = np.argsort(t["mean_glucose"].to_numpy())
    six = [int(order[i]) for i in (9, 10, 29, 30, 49, 50)]              # the middle two of the lowest, middle and highest third
    E, made, absent = [], [], 0
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    app = add(E, "app", {"resourceType": "Device", "status": "active", "owner": org, "deviceName": [{"name": "DBbun glucose module", "type": "user-friendly-name"}],
                         "version": [{"value": VERSION}], "type": {"text": "Software"}}, f"DBbun glucose module {VERSION}")
    dev = add(E, "sensor", {"resourceType": "Device", "status": "active", "deviceName": [{"name": "Glucose sensor (simulated)", "type": "user-friendly-name"}], "type": {"text": "Continuous glucose sensor"}}, "Glucose sensor (simulated)")
    cat = lambda c, d: [{"coding": [{"system": HL7 + "observation-category", "code": c, "display": d}]}]                # noqa: E731
    for j, i in enumerate(six):
        p, m = P.iloc[i], t.iloc[i]
        days = int(p["days"])
        who = add(E, f"patient-{j}", {"resourceType": "Patient", "meta": {"security": [HTEST]}, "identifier": [{"system": BASE + "synthetic-person", "value": str(p["id"])}]}, "SYNTHETIC person (test health data), not a real patient")
        common = lambda: {"resourceType": "Observation", "meta": {"security": [HTEST]}, "status": "final", "subject": who, "performer": [org]}                # noqa: E731
        code = lambda c, d: {"coding": [{"system": LOINC, "code": c, "display": d}], "text": d}                          # noqa: E731
        q = lambda v, u, c: {"value": v, "unit": u, "system": UCUM, "code": c}                                         # noqa: E731
        whole = {"effectivePeriod": {"start": ts(0), "end": ts(days)}, "device": dev}
        mean = add(E, f"mean-{j}", {**common(), "category": cat("laboratory", "Laboratory"), "code": code("97507-8", "Average glucose [Mass/volume] in Interstitial fluid during Reporting Period"), **whole,
                                    "valueQuantity": q(round(float(m["mean_glucose"])), "mg/dL", "mg/dL")}, f"SYNTHETIC. Mean glucose over {days} days: {m['mean_glucose']:.0f} mg/dL")
        made += [mean, add(E, f"gmi-{j}", {**common(), "category": cat("laboratory", "Laboratory"), "code": code("97506-0", "Glucose management indicator"), **whole, "valueQuantity": q(round(float(m["gmi"]), 1), "%", "%"), "derivedFrom": [mean]}, f"SYNTHETIC. Glucose management indicator: {m['gmi']:.1f}%"),
                 add(E, f"tir-{j}", {**common(), "category": cat("laboratory", "Laboratory"), "code": code("97510-2", "Glucose measurements in range out of Total glucose measurements during reporting period"), **whole, "valueQuantity": q(round(float(m["tir_pct"]), 1), "%", "%")}, f"SYNTHETIC. Time in range, 70 to 180 mg/dL: {m['tir_pct']:.1f}%"),
                 add(E, f"hba1c-{j}", {**common(), "category": cat("laboratory", "Laboratory"), "code": code("4548-4", "Hemoglobin A1c/Hemoglobin.total in Blood"), "effectiveDateTime": ts(days), "valueQuantity": q(round(float(p["hba1c"]), 1), "%", "%")}, f"SYNTHETIC. Laboratory HbA1c: {p['hba1c']:.1f}%")]
        g = companion.readings(I, P.iloc[[i]].itertuples().__next__(), days, np.random.default_rng([a["seed"], i]), p["true_mean"])[:companion.PER_DAY]
        v = [str(int(x)) for x in g]
        if j == 0:
            v[:24] = ["E"] * 24                                         # two hours without a reading, as after a new sensor is put on
        lost = v.count("E")
        absent += lost
        made.append(add(E, f"day-{j}", {**common(), "category": cat("laboratory", "Laboratory"), "code": code("99504-3", "Glucose [Mass/volume] in Interstitial fluid"), "effectivePeriod": {"start": ts(0), "end": ts(1)}, "device": dev,
                                        "valueSampledData": {"origin": q(0, "mg/dL", "mg/dL"), "period": 300000, "dimensions": 1, "data": " ".join(v)}, **({"note": [{"text": f"{lost} readings did not arrive (simulated). They are marked E, no valid value, and are not zero."}]} if lost else {})},
                        f"SYNTHETIC. Readings of the first day, one every 5 minutes: {len(v) - lost} values" + (f", {lost} without a value (not zero)" if lost else "")))
    ptype = lambda c, d: {"coding": [{"system": HL7 + "provenance-participant-type", "code": c, "display": d}]}        # noqa: E731
    add(E, "prov", {"resourceType": "Provenance", "target": made, "recorded": PRODUCED, "agent": [{"type": ptype("performer", "Performer"), "who": dev}, {"type": ptype("assembler", "Assembler"), "who": app, "onBehalfOf": org}]},
        "Provenance: simulated glucose readings and measures, written by the DBbun glucose module")
    return {"resourceType": "Bundle", "meta": {"security": [HTEST]}, "type": "collection", "timestamp": PRODUCED, "entry": E}, absent


def own(code, text):
    return {"coding": [{"system": LOCAL, "code": code, "display": text}], "text": text}


def slug(t):
    return "by-" + "-".join("".join(c if c.isalnum() else " " for c in t.lower()).split())


def codes_of(stats):
    return [(f"{k}-{q}", k, q, t + NAMES[k]) for k in stats for q, t in THREE]


def definitions(titles):
    every = [x for m in MEASURES.values() for x in codes_of(m[2])]
    codes = {"resourceType": "CodeSystem", "id": "glucose-module-codes", "text": narrative("Names of the statistics and groupings of the glucose module"), "url": LOCAL, "version": VERSION, "name": "GlucoseModuleCodes",
             "title": "Codes of the glucose module", "status": "draft", "experimental": False, "date": PRODUCED[:10], "publisher": "DBbun LLC", "description": "Names of the statistics and the groupings the glucose module reports.",
             "caseSensitive": True, "content": "complete", "concept": [{"code": c, "display": t, "definition": t} for c, _, _, t in every] + [{"code": slug(t), "display": t, "definition": f"Grouping: {t}"} for t in titles]}
    ext = {"resourceType": "StructureDefinition", "id": "gmi-group-label", "text": narrative("The labels of a result or of one population group"), "url": EXT, "version": VERSION, "name": "GmiGroupLabel",
           "title": "Labels of a result or a group", "status": "draft", "date": PRODUCED[:10], "publisher": "DBbun LLC",
           "description": "Check 5 (the group against everybody else, margin 0.5 points) and the second label (the average error itself against zero, same margin).",
           "fhirVersion": "4.0.1", "kind": "complex-type", "abstract": False, "context": [{"type": "element", "expression": "MeasureReport.group"}, {"type": "element", "expression": "MeasureReport.group.stratifier.stratum"}],
           "type": "Extension", "baseDefinition": "http://hl7.org/fhir/StructureDefinition/Extension", "derivation": "constraint",
           "differential": {"element": [{"id": "Extension", "path": "Extension", "short": "Labels", "definition": "The labels in words.", "max": "1"}, {"id": "Extension.extension", "path": "Extension.extension", "max": "0"},
                                        {"id": "Extension.url", "path": "Extension.url", "fixedUri": EXT}, {"id": "Extension.value[x]", "path": "Extension.value[x]", "min": 1, "type": [{"code": "string"}]}]}}
    measures = [{"resourceType": "Measure", "id": "gmi-against-hba1c" + tail, "text": narrative(f"Measure: {title}"), "url": URL + tail, "version": VERSION, "name": name, "title": title, "status": "draft", "date": PRODUCED[:10], "publisher": "DBbun LLC",
                 "description": "How far the glucose management indicator (Bergenstal et al., 2018) lies from a laboratory HbA1c, with 95% confidence limits. Percentage points.",
                 "scoring": {"coding": [{"system": HL7 + "measure-scoring", "code": "continuous-variable", "display": "Continuous Variable"}]},
                 "group": [{"code": own(c, t), "population": [{"code": COUNT, "criteria": {"language": "text/plain", "expression": who}}], **({"stratifier": [{"code": own(slug(g), g)} for g in titles]} if k == "difference" else {})} for c, k, _, t in codes_of(stats)]}
                for tail, (name, title, stats, who) in MEASURES.items()]
    return measures, codes, ext


def score(k, v):
    return {"value": round(v, 3), "unit": "%" if k == "share" else "percentage points", "system": UCUM, "code": "%"}


def label(r, both=True):
    return {"extension": [{"url": EXT, "valueString": (f"check 5, against everybody else: {r['label']}; " if both else "") + f"the average error against zero: {r['reference_label']}"}]}


def report(E, org, tail, n, values, groups, overall, text):
    out = []
    for c, k, q, t in codes_of(MEASURES[tail][2]):
        g = {**(label(dict(reference_label=overall), False) if k == "difference" and q == "est" else {}), "code": own(c, t), "population": [{"code": COUNT, "count": n}], "measureScore": score(k, values[k][q])}
        if k == "difference" and groups:
            g["stratifier"] = [{"code": [own(slug(title), title)], "stratum": [{**(label(r) if q == "est" else {}), "value": {"text": r["group"]}, "population": [{"code": COUNT, "count": r["n"]}], "measureScore": score(k, r[{"est": "bias", "lo": "bias_lo", "hi": "bias_hi"}[q]])}
                                                                             for r in rows]} for title, rows in groups.items()]
        out.append(g)
    add(E, "report" + tail, {"resourceType": "MeasureReport", "status": "complete", "type": "summary", "measure": f"{URL}{tail}|{VERSION}", "date": PRODUCED, "reporter": org, "period": {"start": "2026-12-19", "end": "2027-01-01"}, "group": out}, text)


def result_bundle(R):
    E = []
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    v = lambda b: dict(est=b["mean"], lo=b["lo"], hi=b["hi"])                                       # noqa: E731
    groups = {}
    for r in R["check5"]:
        if isinstance(r["n"], int) and r["n"] >= 11 and not r["grouping"].startswith("Sensor"):
            groups.setdefault(r["grouping"], []).append(r)
    s, sh = R["sensor_comparison"], R["agreement_main"][">=0.5"]
    b = R["bias_gmi_minus_a1c"]
    when = " The period is when DBbun analyzed the files, not when people were measured."
    report(E, org, "", b["n"], dict(difference=v(b), share=dict(est=sh["pct"], lo=sh["lo"], hi=sh["hi"])), groups, R["overall_reference_label"],
           f"Real aggregates from open data (BIG IDEAs and CGMacros): {b['n']} people, most without diabetes. GMI is {b['mean']:.2f} points above HbA1c on average ({b['lo']:.2f} to {b['hi']:.2f})." + when)
    d = s["libre_minus_dexcom_gmi"]
    report(E, org, "-two-sensors", d["n"], dict(sensors=v(d), dexcom=v(s["bias_by_sensor"]["Dexcom G6"]), libre=v(s["bias_by_sensor"]["Abbott Libre Pro"])), None, None,
           f"Real aggregates from open data (CGMacros): {d['n']} people who wore both sensors. GMI from the Libre minus GMI from the Dexcom: {d['mean']:.2f} points ({d['lo']:.2f} to {d['hi']:.2f})." + when)
    return {"resourceType": "Bundle", "type": "collection", "timestamp": PRODUCED, "entry": E}, list(groups)


def main():
    people, absent = people_bundle()
    result, titles = result_bundle(companion.load("results", "rerun.json"))
    (one, two), codes, ext = definitions(titles)
    os.makedirs(os.path.join(OUT, "definitions"), exist_ok=True)
    for name, o in (("SYNTHETIC_people_bundle.json", people), ("population_result_bundle.json", result), ("definitions/Measure-gmi-against-hba1c.json", one), ("definitions/Measure-gmi-two-sensors.json", two),
                    ("definitions/CodeSystem-glucose-module-codes.json", codes), ("definitions/StructureDefinition-gmi-group-label.json", ext)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(o, f, indent=1)
    print(f"SYNTHETIC people: 6, {absent} readings marked as having no value | real results: 2 reports")


if __name__ == "__main__":
    sys.exit(main())
