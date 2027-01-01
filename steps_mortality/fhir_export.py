"""FHIR R4 export of module 1: six SYNTHETIC people with their daily steps, and the module's real population results.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
  fhir/SYNTHETIC_people_bundle.json    a woman and a man with few, middle and many steps, tagged as test data. One Observation a
      day (LOINC 41950-7) with the device and its provenance. A day without a valid record is marked absent, never zero.
  fhir/population_result_bundle.json   real NHANES aggregates as three MeasureReports: the rerun of the source (2005-2006), and the
      independent check (2011-2014) with each step algorithm, overall and by group, with the labels. No group under 11 people or deaths.
  fhir/definitions/                    the two Measures the results report on (without and with groups), its short code list, and the small extension that carries a label.
Run:      python -I steps_mortality/fhir_export.py
Validate: java -jar validator_cli.jar steps_mortality/fhir/<file> -version 4.0.1 -ig steps_mortality/fhir/definitions   (build_module.py does it)
"""
import csv
import datetime as dt
import html
import json
import os
import statistics
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "fhir")
NS = uuid.UUID("7c1f4f0a-52b9-4d5e-8f0e-1a6d3c9b2e41")      # fixed namespace: same input, same ids
BASE = "https://dbbun.com/fhir/"
VERSION = "0.2.0"
LOINC, UCUM, HL7 = "http://loinc.org", "http://unitsofmeasure.org", "http://terminology.hl7.org/CodeSystem/"
HTEST = {"system": HL7 + "v3-ActReason", "code": "HTEST", "display": "test health data"}
DAY = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)                  # synthetic calendar
PRODUCED = "2027-01-01T12:00:00Z"
LOCAL = "urn:uuid:" + str(uuid.uuid5(NS, "codes"))                     # this module's own short code list; resolved from the file, not online
EXT, URL = BASE + "StructureDefinition/steps-group-label", BASE + "Measure/steps-and-mortality"
STATS = [(f"{k}-{q}", k, q, f"{t}{c}") for k, c in (("middle", "middle against low step level"), ("high", "high against low step level"))
         for q, t in (("hr", "Hazard ratio of death, "), ("lo", "Lower 95% confidence limit of the hazard ratio, "), ("hi", "Upper 95% confidence limit of the hazard ratio, "))]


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


def six_people():
    """The first synthetic woman and man in the lowest, middle and highest third of steps; for the first of them, one who has a day without a record."""
    with open(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), encoding="utf-8") as f:
        P = list(csv.DictReader(f))
    for p in P:
        p["days"] = [float(p[f"steps_day{i}"]) if p[f"steps_day{i}"] else None for i in range(1, 8)]
        p["usual"] = statistics.median(v for v in p["days"] if v is not None)
    cut = statistics.quantiles([p["usual"] for p in P], n=3)
    level = lambda p: sum(p["usual"] >= c for c in cut)                                             # noqa: E731
    return [next(p for p in P if level(p) == lv and p["sex"] == s and ((None in p["days"]) or (lv, s) != (0, "Women"))) for lv in (0, 1, 2) for s in ("Women", "Men")]


def people_bundle():
    E, made, absent = [], [], 0
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    app = add(E, "app", {"resourceType": "Device", "status": "active", "owner": org, "deviceName": [{"name": "DBbun steps module", "type": "user-friendly-name"}],
                         "version": [{"value": VERSION}], "type": {"text": "Software"}}, f"DBbun steps module {VERSION}")
    dev = add(E, "monitor", {"resourceType": "Device", "status": "active", "deviceName": [{"name": "Hip-worn step monitor (simulated)", "type": "user-friendly-name"}], "type": {"text": "Activity monitor worn at the hip"}}, "Hip-worn step monitor (simulated)")
    for j, p in enumerate(six_people()):
        who = add(E, f"patient-{j}", {"resourceType": "Patient", "meta": {"security": [HTEST]}, "identifier": [{"system": BASE + "synthetic-person", "value": p["id"]}],
                                      "gender": "female" if p["sex"] == "Women" else "male", "birthDate": str(DAY.year - int(p["age"]) - 1)}, "SYNTHETIC person (test health data), not a real patient")
        for i, v in enumerate(p["days"]):
            o = {"resourceType": "Observation", "meta": {"security": [HTEST]}, "status": "final", "category": [{"coding": [{"system": HL7 + "observation-category", "code": "activity", "display": "Activity"}]}],
                 "code": {"coding": [{"system": LOINC, "code": "41950-7", "display": "Number of steps in 24 hour Measured"}], "text": "Number of steps in 24 hour Measured"},
                 "subject": who, "performer": [org], "device": dev, "effectivePeriod": {"start": ts(i), "end": ts(i + 1)}}
            if v is None:
                absent += 1
                o["dataAbsentReason"] = {"coding": [{"system": HL7 + "data-absent-reason", "code": "not-performed", "display": "Not Performed"}], "text": "Monitor not worn for 10 hours this day; left out, not counted as zero"}
            else:
                o["valueQuantity"] = {"value": int(v), "unit": "steps/day", "system": UCUM, "code": "/d"}
            made.append(add(E, f"steps-{j}-{i}", o, f"SYNTHETIC. Steps on day {i + 1}: " + ("no valid record (not zero)" if v is None else f"{int(v):,}")))
    ptype = lambda c, d: {"coding": [{"system": HL7 + "provenance-participant-type", "code": c, "display": d}]}        # noqa: E731
    add(E, "prov", {"resourceType": "Provenance", "target": made, "recorded": PRODUCED, "agent": [{"type": ptype("performer", "Performer"), "who": dev}, {"type": ptype("assembler", "Assembler"), "who": app, "onBehalfOf": org}]},
        "Provenance: simulated daily steps, written by the DBbun steps module")
    return {"resourceType": "Bundle", "meta": {"security": [HTEST]}, "type": "collection", "timestamp": PRODUCED, "entry": E}, absent


def own(code, text):
    return {"coding": [{"system": LOCAL, "code": code, "display": text}], "text": text}


def slug(t):
    return "by-" + "-".join("".join(c if c.isalnum() else " " for c in t.lower()).split())


def definitions(titles):
    codes = {"resourceType": "CodeSystem", "id": "steps-module-codes", "text": narrative("Names of the statistics and groupings of the steps module"), "url": LOCAL, "version": VERSION, "name": "StepsModuleCodes",
             "title": "Codes of the steps module", "status": "draft", "experimental": False, "date": PRODUCED[:10], "publisher": "DBbun LLC", "description": "Names of the statistics and the groupings the steps module reports.",
             "caseSensitive": True, "content": "complete", "concept": [{"code": c, "display": t, "definition": t} for c, _, _, t in STATS] + [{"code": slug(t), "display": t, "definition": f"Grouping: {t}"} for t in titles]}
    ext = {"resourceType": "StructureDefinition", "id": "steps-group-label", "text": narrative("The label of a result or of one population group"), "url": EXT, "version": VERSION, "name": "StepsGroupLabel",
           "title": "Label of a result or a group", "status": "draft", "date": PRODUCED[:10], "publisher": "DBbun LLC",
           "description": "The label of a result: for a group, check 5 (the ratio of its hazard ratio to everybody else's); for the whole sample, the size against the source's.",
           "fhirVersion": "4.0.1", "kind": "complex-type", "abstract": False, "context": [{"type": "element", "expression": "MeasureReport.group"}, {"type": "element", "expression": "MeasureReport.group.stratifier.stratum"}],
           "type": "Extension", "baseDefinition": "http://hl7.org/fhir/StructureDefinition/Extension", "derivation": "constraint",
           "differential": {"element": [{"id": "Extension", "path": "Extension", "short": "Label", "definition": "The label in words.", "max": "1"}, {"id": "Extension.extension", "path": "Extension.extension", "max": "0"},
                                        {"id": "Extension.url", "path": "Extension.url", "fixedUri": EXT}, {"id": "Extension.value[x]", "path": "Extension.value[x]", "min": 1, "type": [{"code": "string"}]}]}}
    measure = lambda tail, name, title, by: {                                                       # noqa: E731
               "resourceType": "Measure", "id": "steps-and-mortality" + tail, "text": narrative(f"Measure: {title}"), "url": URL + tail, "version": VERSION, "name": name,
               "title": title, "status": "draft", "date": PRODUCED[:10], "publisher": "DBbun LLC",
               "description": "Hazard ratio of death for a middle and a high level of daily steps against a low one, adjusted, with 95% confidence limits. After Saint-Maurice et al., 2020. An association, not an effect.",
               "scoring": {"coding": [{"system": HL7 + "measure-scoring", "code": "continuous-variable", "display": "Continuous Variable"}]},
               "group": [{"code": own(c, t), "population": [{"code": COUNT, "criteria": {"language": "text/plain", "expression": "Adults 40 and over with at least one valid day of monitor wear and follow-up for deaths"}}],
                          **({"stratifier": [{"code": own(slug(g), g)} for g in titles]} if by and k == "middle" else {})} for c, k, _, t in STATS]}
    return measure("", "StepsAndMortality", "Daily steps and mortality", False), measure("-by-group", "StepsAndMortalityByGroup", "Daily steps and mortality, overall and by group", True), codes, ext


COUNT = {"coding": [{"system": HL7 + "measure-population", "code": "measure-population", "display": "Measure Population"}]}
ratio = lambda v: {"value": round(v, 3), "unit": "hazard ratio", "system": UCUM, "code": "1"}        # noqa: E731
label = lambda t: [{"url": EXT, "valueString": t}]                                                  # noqa: E731


def report(E, org, name, n, hr, size, groups, period, text):
    out = []
    for code, k, q, t in STATS:
        g = {"code": own(code, t), "population": [{"code": COUNT, "count": n}], "measureScore": ratio(hr[k][q])}
        if q == "hr" and size:
            g = {"extension": label(f"size against the source: {size[k]}"), **g}
        if k == "middle" and groups:
            g["stratifier"] = [{"code": [own(slug(title), title)], "stratum": [{**({"extension": label(f"check 5, against everybody else: {r['label']}")} if q == "hr" else {}), "value": {"text": r["group"]},
                                "population": [{"code": COUNT, "count": r["n"]}], "measureScore": ratio(r[q])} for r in rows if r["n"] and r["deaths"] and r["hr"] is not None]} for title, rows in groups.items()]
        out.append(g)
    add(E, name, {"resourceType": "MeasureReport", "status": "complete", "type": "summary", "measure": f"{URL}{'-by-group' if groups else ''}|{VERSION}", "date": PRODUCED, "reporter": org, "period": dict(zip(("start", "end"), period)), "group": out}, text)


def result_bundle(old, new):
    E = []
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    f = lambda r: f"{r['hr']:.2f} ({r['lo']:.2f} to {r['hi']:.2f})"                                 # noqa: E731
    m = old["main_2015"]
    h = {"middle": m["hr_vs_4000"]["8000"], "high": m["hr_vs_4000"]["12000"]}
    report(E, org, "rerun", m["n"], h, None, None, ("2005", "2015"), f"Real aggregates, NHANES 2005-2006 (public files), a rerun on the source's own survey: {m['n']} adults, {m['deaths']} deaths. Hazard ratio, 8,000 against 4,000 steps a day: {f(h['middle'])}. An association, not an effect.")
    titles = []
    for alg, r in new["results"].items():
        a = r["matched"]
        titles = list(r["groups"])
        lv = ", ".join(f"{v:,.0f}" for v in a["levels"])
        report(E, org, f"check-{alg}", a["n"], a["hr"], a["size"], r["groups"], ("2011", "2019"), f"Real aggregates, NHANES 2011-2014 (public files), people the source did not use: {a['n']} adults, {a['deaths']} deaths. Step algorithm: {r['algorithm']}. "
               f"Low, middle and high level: {lv} steps a day. Hazard ratio, middle against low: {f(a['hr']['middle'])}. An association, not an effect.")
    return {"resourceType": "Bundle", "type": "collection", "timestamp": PRODUCED, "entry": E}, titles


def main():
    load = lambda f: json.load(open(os.path.join(HERE, "results", f), encoding="utf-8"))            # noqa: E731
    people, absent = people_bundle()
    result, titles = result_bundle(load("rerun_2005_2006.json"), load("independent_2011_2014.json"))
    measure, grouped, codes, ext = definitions(titles)
    os.makedirs(os.path.join(OUT, "definitions"), exist_ok=True)
    for name, o in (("SYNTHETIC_people_bundle.json", people), ("population_result_bundle.json", result), ("definitions/Measure-steps-and-mortality.json", measure), ("definitions/Measure-steps-and-mortality-by-group.json", grouped),
                    ("definitions/CodeSystem-steps-module-codes.json", codes), ("definitions/StructureDefinition-steps-group-label.json", ext)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(o, f, indent=1)
    print(f"SYNTHETIC people: 6, {sum(e['resource']['resourceType'] == 'Observation' for e in people['entry'])} days of steps, {absent} marked absent | real results: {sum(e['resource']['resourceType'] == 'MeasureReport' for e in result['entry'])} reports")


if __name__ == "__main__":
    sys.exit(main())
