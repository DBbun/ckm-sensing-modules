"""FHIR R4 export of module 8: six SYNTHETIC people who measure at home, and the module's real population results.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
  fhir/SYNTHETIC_people_bundle.json    three people from each country (low, middle or just under the limit, and high home pressure), tagged as test data: every home session, the
      home average worked out from them, and the monitor's daytime average. A session that was missed is marked absent, never zero.
  fhir/population_result_bundle.json   real aggregates from the open data as two MeasureReports: home minus monitor in mm Hg, overall and by group, with the
      labels; and how many people with high pressure are found. No group under 11 people.
  fhir/definitions/                    the two Measures, the module's short code list, and the small extension that carries the labels.
Run:      python -I home_cuff/fhir_export.py
Validate: java -jar validator_cli.jar home_cuff/fhir/<file> -version 4.0.1 -ig home_cuff/fhir/definitions   (build_module.py does it)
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
import home_cuff  # noqa: E402
import run        # noqa: E402

OUT = os.path.join(HERE, "fhir")
NS = uuid.UUID("b7a3f0c4-6c1e-4d0b-8a55-2f9d4e7c8b31")      # fixed namespace: same input, same ids
BASE, VERSION = "https://dbbun.com/fhir/", "0.2.0"
LOINC, UCUM, HL7 = "http://loinc.org", "http://unitsofmeasure.org", "http://terminology.hl7.org/CodeSystem/"
HTEST = {"system": HL7 + "v3-ActReason", "code": "HTEST", "display": "test health data"}
DAY = dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc)                  # synthetic calendar
PRODUCED = "2027-01-01T12:00:00Z"
LOCAL = "urn:uuid:" + str(uuid.uuid5(NS, "codes"))                     # this module's own short code list; resolved from the file, not online
EXT, URL = BASE + "StructureDefinition/home-cuff-group-label", BASE + "Measure/home-cuff-against-monitor"
THREE = (("est", ""), ("lo", "Lower 95% confidence limit: "), ("hi", "Upper 95% confidence limit: "))
NAMES = {"systolic": "Home average minus daytime monitor, systolic", "diastolic": "Home average minus daytime monitor, diastolic",
         "sensitivity": "People with high daytime pressure who are also high at home", "specificity": "People without high daytime pressure who are not high at home"}
MEASURES = {"": ("HomeCuffAgainstMonitor", "Home blood pressure against a daytime monitor, by group", ("systolic", "diastolic"), "Adults aged 30 or older with at least 3 days of home readings and a valid 24-hour monitor"),
            "-found": ("HomeCuffFound", "High blood pressure found at home, by group, at 135/85", ("sensitivity", "specificity"), "Adults aged 30 or older with at least 3 days of home readings and a valid 24-hour monitor; those with (or without) high daytime pressure")}
KIND = {"systolic": "systolic difference", "diastolic": "diastolic difference", "sensitivity": "sensitivity", "specificity": "specificity"}
TITLES = {"Sex": ("women, against men", ("women", "men")), "Country": ("Kenya, against The Gambia", ("Kenya", "The Gambia"))}
COUNT = {"coding": [{"system": HL7 + "measure-population", "code": "measure-population", "display": "Measure Population"}]}


def ref(name):
    return {"reference": "urn:uuid:" + str(uuid.uuid5(NS, name))}


def ts(day, hour=0):
    return (DAY + dt.timedelta(days=day, hours=hour)).isoformat().replace("+00:00", "Z")


def narrative(text):
    return {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">' + html.escape(text) + "</div>"}


def add(entries, name, resource, text):
    r = {"resourceType": resource.pop("resourceType")}
    if "meta" in resource:
        r["meta"] = resource.pop("meta")
    entries.append({"fullUrl": ref(name)["reference"], "resource": {**r, "text": narrative(text), **resource}})
    return ref(name)


def coded(code, display):
    return {"coding": [{"system": LOINC, "code": code, "display": display}], "text": display}


def mmhg(v):
    return {"value": v, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"}


def people_bundle():
    I, a = run.load("inputs.json"), companion.assumptions({})
    P = companion.people(I, a)
    R = companion.readings(I, P, a)
    t, _ = companion.recorded(I, a)
    six = []
    for s in companion.SITES:
        x = t[(t["country"] == s) & (t["days_measured"] == 7)].sort_values(["hs", "id"]).reset_index(drop=True)
        six += [x.iloc[len(x) * k // 6] for k in (1, 3, 5)]                   # the middle of the lowest, middle and highest third
    just = t[np.array([home_cuff.message(p, q) is not None for p, q in zip(t["hs"], t["hd"])]) & (t["country"] == "The Gambia") & (t["days_measured"] == 7)].sort_values("id")
    six[4] = just.iloc[0]                                                     # so that the file has an example of the message
    E, home, mon, n = [], [], [], dict(absent=0, message=0)
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    app = add(E, "app", {"resourceType": "Device", "status": "active", "owner": org, "deviceName": [{"name": "DBbun home cuff module", "type": "user-friendly-name"}], "version": [{"value": VERSION}], "type": {"text": "Software"}}, f"DBbun home cuff module {VERSION}")
    cuff = add(E, "cuff", {"resourceType": "Device", "status": "active", "deviceName": [{"name": "Home upper-arm cuff (simulated)", "type": "user-friendly-name"}], "type": {"text": "Automated upper-arm blood pressure monitor for home use"}}, "Home upper-arm cuff (simulated)")
    abpm = add(E, "monitor", {"resourceType": "Device", "status": "active", "deviceName": [{"name": "24-hour blood pressure monitor (simulated)", "type": "user-friendly-name"}], "type": {"text": "Ambulatory blood pressure monitor"}}, "24-hour blood pressure monitor (simulated)")
    cat = [{"coding": [{"system": HL7 + "observation-category", "code": "vital-signs", "display": "Vital Signs"}]}]
    gone = {"coding": [{"system": HL7 + "data-absent-reason", "code": "not-performed", "display": "Not Performed"}], "text": "Session missed; not counted as zero"}
    for j, p in enumerate(six):
        who = add(E, f"patient-{j}", {"resourceType": "Patient", "meta": {"security": [HTEST]}, "identifier": [{"system": BASE + "synthetic-person", "value": str(p["id"])}], "gender": "female" if p["female"] else "male"}, "SYNTHETIC person (test health data), not a real patient")
        common = lambda: {"resourceType": "Observation", "meta": {"security": [HTEST]}, "status": "final", "category": cat, "subject": who, "performer": [org]}                # noqa: E731
        r = R[R["person"] == p["id"]].reset_index(drop=True)
        if j == 0:
            r.loc[(r["day"] == 4) & (r["session"] == "evening"), ["systolic", "diastolic"]] = np.nan
        used = []
        for q in r.itertuples():
            absent = np.isnan(q.systolic)
            comp = [{"code": coded("8480-6", "Systolic blood pressure"), **({"dataAbsentReason": gone} if absent else {"valueQuantity": mmhg(int(q.systolic))})}, {"code": coded("8462-4", "Diastolic blood pressure"), **({"dataAbsentReason": gone} if absent else {"valueQuantity": mmhg(int(q.diastolic))})}]
            o = common()
            o["meta"]["profile"] = ["http://hl7.org/fhir/StructureDefinition/bp"]
            x = add(E, f"home-{j}-{q.Index}", {**o, "code": coded("85354-9", "Blood pressure panel with all children optional"), "effectiveDateTime": ts(q.day - 1, 7 if q.session == "morning" else 19), "device": cuff, "component": comp},
                    f"SYNTHETIC. Home, day {q.day}, {q.session}: " + ("session missed" if absent else f"{q.systolic:.0f}/{q.diastolic:.0f} mmHg"))
            home.append(x)
            n["absent"] += absent
            if q.day > 1 and not absent:
                used.append(x)
        h = home_cuff.home_average(r).iloc[0]
        days = int(r["day"].max())
        msg = home_cuff.message(h["systolic"], h["diastolic"])
        pair = lambda s, d: [{"code": coded("96608-5", "Systolic blood pressure mean"), "valueQuantity": mmhg(round(float(s), 1))}, {"code": coded("96609-3", "Diastolic blood pressure mean"), "valueQuantity": mmhg(round(float(d), 1))}]       # noqa: E731
        panel = coded("96607-7", "Blood pressure panel mean systolic and mean diastolic")
        home.append(add(E, f"average-{j}", {**common(), "code": panel, "effectivePeriod": {"start": ts(1), "end": ts(days)}, "device": cuff, "derivedFrom": used, "component": pair(h["systolic"], h["diastolic"]),
                                            **({"note": [{"text": f"{msg[0].upper() + msg[1:]}. Shown to help in {home_cuff.SHOWN_IN}. No reading was altered."}]} if msg else {})},
                            f"SYNTHETIC. Home average of {len(used)} sessions, the first day left out: {h['systolic']:.0f}/{h['diastolic']:.0f} mmHg" + (f"; {msg}" if msg else "")))
        n["message"] += msg is not None
        mon.append(add(E, f"monitor-{j}", {**common(), "code": panel, "effectivePeriod": {"start": ts(days + 1, 6), "end": ts(days + 1, 22)}, "device": abpm, "component": pair(p["ms"], p["md"])}, f"SYNTHETIC. Daytime average of a 24-hour monitor: {p['ms']:.0f}/{p['md']:.0f} mmHg"))
    ptype = lambda c, d: {"coding": [{"system": HL7 + "provenance-participant-type", "code": c, "display": d}]}        # noqa: E731
    for name, made, dev in (("home", home, cuff), ("monitor", mon, abpm)):
        add(E, f"prov-{name}", {"resourceType": "Provenance", "target": made, "recorded": PRODUCED, "agent": [{"type": ptype("performer", "Performer"), "who": dev}, {"type": ptype("assembler", "Assembler"), "who": app, "onBehalfOf": org}]},
            f"Provenance: simulated {name} readings, written by the DBbun home cuff module")
    return {"resourceType": "Bundle", "meta": {"security": [HTEST]}, "type": "collection", "timestamp": PRODUCED, "entry": E}, n


def own(code, text):
    return {"coding": [{"system": LOCAL, "code": code, "display": text}], "text": text}


def codes_of(stats):
    return [(f"{k}-{q}", k, q, t + NAMES[k]) for k in stats for q, t in THREE]


def definitions():
    every = [x for m in MEASURES.values() for x in codes_of(m[2])]
    codes = {"resourceType": "CodeSystem", "id": "home-cuff-module-codes", "text": narrative("Names of the statistics and groupings of the home cuff module"), "url": LOCAL, "version": VERSION, "name": "HomeCuffModuleCodes",
             "title": "Codes of the home cuff module", "status": "draft", "experimental": False, "date": PRODUCED[:10], "publisher": "DBbun LLC", "description": "Names of the statistics and the groupings the home cuff module reports.",
             "caseSensitive": True, "content": "complete", "concept": [{"code": c, "display": t, "definition": t} for c, _, _, t in every] + [{"code": "by-" + t.lower(), "display": t, "definition": f"Grouping: {t}"} for t in TITLES]}
    ext = {"resourceType": "StructureDefinition", "id": "home-cuff-group-label", "text": narrative("The labels of a result or of one population group"), "url": EXT, "version": VERSION, "name": "HomeCuffGroupLabel",
           "title": "Labels of a result or a group", "status": "draft", "date": PRODUCED[:10], "publisher": "DBbun LLC",
           "description": "Check 5 (the group against everybody else; margin 2 mm Hg, or 5 points for a share) and, for a difference, the second label (the average error itself against zero, margin 2 mm Hg).",
           "fhirVersion": "4.0.1", "kind": "complex-type", "abstract": False, "context": [{"type": "element", "expression": "MeasureReport.group"}, {"type": "element", "expression": "MeasureReport.group.stratifier.stratum"}],
           "type": "Extension", "baseDefinition": "http://hl7.org/fhir/StructureDefinition/Extension", "derivation": "constraint",
           "differential": {"element": [{"id": "Extension", "path": "Extension", "short": "Labels", "definition": "The labels in words.", "max": "1"}, {"id": "Extension.extension", "path": "Extension.extension", "max": "0"},
                                        {"id": "Extension.url", "path": "Extension.url", "fixedUri": EXT}, {"id": "Extension.value[x]", "path": "Extension.value[x]", "min": 1, "type": [{"code": "string"}]}]}}
    measures = [{"resourceType": "Measure", "id": "home-cuff-against-monitor" + tail, "text": narrative(f"Measure: {title}"), "url": URL + tail, "version": VERSION, "name": name, "title": title, "status": "draft", "date": PRODUCED[:10], "publisher": "DBbun LLC",
                 "description": "A blood pressure cuff used at home against the daytime average of a 24-hour monitor, with 95% confidence limits. After Lucinde et al., 2026 (PMID 42994443).",
                 "scoring": {"coding": [{"system": HL7 + "measure-scoring", "code": "continuous-variable" if tail == "" else "proportion", "display": "Continuous Variable" if tail == "" else "Proportion"}]},
                 "group": [{"code": own(c, t), "population": [{"code": COUNT, "criteria": {"language": "text/plain", "expression": who}}], "stratifier": [{"code": own("by-" + g.lower(), g)} for g in TITLES]} for c, k, _, t in codes_of(stats)]}
                for tail, (name, title, stats, who) in MEASURES.items()]
    return measures, codes, ext


def result_bundle(S):
    E = []
    org = add(E, "org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")

    def value(r, k, q):
        v = {"est": r[k]["est"][0], "lo": r[k]["est"][1], "hi": r[k]["est"][2]}[q] if k in ("sensitivity", "specificity") else r[k][q]
        return {"value": round(v / 100, 3)} if k in ("sensitivity", "specificity") else mmhg(round(v, 2))              # FHIR wants a proportion from 0 to 1, without a unit

    def label(k, r, g=None):
        text = ([f"check 5, against everybody else: {g['label']}"] if g else []) + ([f"the average error against zero: {r[k]['label']}"] if "label" in r[k] else [])
        return {"extension": [{"url": EXT, "valueString": "; ".join(text)}]} if text else {}
    every, strata = S["everybody"], 0
    for tail, (_, title, stats, _) in MEASURES.items():
        groups = []
        for c, k, q, t in codes_of(stats):
            st = []
            for g, (key, names) in TITLES.items():
                rows = []
                for nm in names:
                    r = S["own"][nm]
                    assert r[k]["n"] >= 11
                    strata += q == "est"
                    rows.append({**(label(k, r, S["groups"][key][KIND[k]]) if q == "est" else {}), "value": {"text": nm[0].upper() + nm[1:]}, "population": [{"code": COUNT, "count": r[k]["n"]}], "measureScore": value(r, k, q)})
                st.append({"code": [own("by-" + g.lower(), g)], "stratum": rows})
            groups.append({**(label(k, every) if q == "est" else {}), "code": own(c, t), "population": [{"code": COUNT, "count": every[k]["n"]}], "measureScore": value(every, k, q), "stratifier": st})
        add(E, "report" + tail, {"resourceType": "MeasureReport", "status": "complete", "type": "summary", "measure": f"{URL}{tail}|{VERSION}", "date": PRODUCED, "reporter": org, "period": {"start": "2023-08-18", "end": "2024-12-13"}, "group": groups},
            f"Real aggregates from open data (Lucinde et al., 2026; rural Kenya and The Gambia, {every['systolic']['n']} adults; not US homes). {title}. Evidence level: reproduction only.")
    return {"resourceType": "Bundle", "type": "collection", "timestamp": PRODUCED, "entry": E}, strata


def main():
    people, n = people_bundle()
    result, strata = result_bundle(run.saved_home()[0])
    (one, two), codes, ext = definitions()
    os.makedirs(os.path.join(OUT, "definitions"), exist_ok=True)
    for name, o in (("SYNTHETIC_people_bundle.json", people), ("population_result_bundle.json", result), ("definitions/Measure-home-cuff-against-monitor.json", one), ("definitions/Measure-home-cuff-found.json", two),
                    ("definitions/CodeSystem-home-cuff-module-codes.json", codes), ("definitions/StructureDefinition-home-cuff-group-label.json", ext)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(o, f, indent=1)
    print(f"SYNTHETIC people: 6, {n['absent']} session marked absent, {n['message']} message(s) | real results: 2 reports, {strata} group results")


if __name__ == "__main__":
    sys.exit(main())
