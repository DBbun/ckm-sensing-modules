"""FHIR R4 export of the reference application's SYNTHETIC person (mock-up panel C).

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

Writes one FHIR R4 Bundle (type collection) with:
  Patient       the synthetic person; tagged HTEST (test health data) in meta.security, as is the Bundle
  Organization  DBbun LLC, the producer
  Device x3     phone step counter, basic home cuff, and the DBbun reference application (software)
  Observation   one per day of steps, LOINC 41950-7; days with no phone data carry dataAbsentReason, not zero
  Observation   one per typed cuff reading, blood pressure panel LOINC 85354-9 with systolic 8480-6 and
                diastolic 8462-4, declared against the FHIR core blood pressure profile; an out-of-range entry is
                kept with a note that it was left out of averages
  Provenance    links every Observation to the device that measured it and the software that wrote it

No real person's data is involved. Times are in UTC on a synthetic calendar.

Run:      python -I reference_app/fhir_export.py
Writes:   reference_app/output/synthetic_person_bundle.json
Validate: java -jar validator_cli.jar reference_app/output/synthetic_person_bundle.json -version 4.0.1
"""
import datetime as dt
import html
import json
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import synthetic_person  # noqa: E402

OUT = os.path.join(HERE, "output", "synthetic_person_bundle.json")
NS = uuid.UUID("5d0c8a52-7f4e-4f3b-9c1e-2b7a1f0d6c11")     # fixed namespace: same input, same ids
LOINC, UCUM = "http://loinc.org", "http://unitsofmeasure.org"
OBS_CAT = "http://terminology.hl7.org/CodeSystem/observation-category"
HTEST = {"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HTEST",
         "display": "test health data"}
VERSION = "0.1.0"


def urn(name):
    return "urn:uuid:" + str(uuid.uuid5(NS, name))


def ts(d, hour=0, minute=0):
    return dt.datetime(d.year, d.month, d.day, hour, minute, tzinfo=dt.timezone.utc).isoformat().replace("+00:00", "Z")


def narrative(text):
    """Short human-readable text for each resource (FHIR best practice dom-6)."""
    return {"status": "generated", "div": '<div xmlns="http://www.w3.org/1999/xhtml">' + html.escape(text) + "</div>"}


def loinc(code, display):
    return {"coding": [{"system": LOINC, "code": code, "display": display}], "text": display}


def build():
    p = synthetic_person.make_person()
    entries = []

    def add(name, resource, text=None):
        if text:
            resource = {"resourceType": resource["resourceType"], "text": narrative(text),
                        **{k: v for k, v in resource.items() if k != "resourceType"}}
        entries.append({"fullUrl": urn(name), "resource": resource})
        return {"reference": urn(name)}

    patient = add("patient", {
        "resourceType": "Patient", "meta": {"security": [HTEST]},
        "identifier": [{"system": "https://dbbun.com/fhir/synthetic-person", "value": "panel-c-0001"}],
        "gender": p["sex"], "birthDate": str(p["start"].year - p["age"] - 1)},
        "SYNTHETIC person (test health data), not a real patient")
    org = add("org", {"resourceType": "Organization", "name": "DBbun LLC"}, "DBbun LLC")
    phone = add("dev-phone", {
        "resourceType": "Device", "status": "active", "patient": patient, "owner": org,
        "deviceName": [{"name": "Phone step counter (Apple Health export)", "type": "user-friendly-name"}],
        "type": {"text": "Smartphone pedometer"}}, "Phone step counter (Apple Health export)")
    cuff = add("dev-cuff", {
        "resourceType": "Device", "status": "active", "patient": patient,
        "deviceName": [{"name": "Basic home blood pressure cuff, no app (readings typed in)",
                        "type": "user-friendly-name"}],
        "type": {"text": "Automated upper-arm blood pressure monitor"}},
        "Basic home blood pressure cuff, no app; readings typed in")
    app = add("dev-app", {
        "resourceType": "Device", "status": "active", "owner": org,
        "deviceName": [{"name": "DBbun reference application", "type": "user-friendly-name"}],
        "version": [{"value": VERSION}], "type": {"text": "Software"}}, "DBbun reference application " + VERSION)

    by_device = {"dev-phone": [], "dev-cuff": []}
    for d, v in enumerate(p["steps"]):
        day = synthetic_person.day(p, d)
        obs = {
            "resourceType": "Observation", "status": "final",
            "category": [{"coding": [{"system": OBS_CAT, "code": "activity", "display": "Activity"}]}],
            "code": loinc("41950-7", "Number of steps in 24 hour Measured"),
            "subject": patient, "performer": [patient], "device": phone,
            "effectivePeriod": {"start": ts(day), "end": ts(day + dt.timedelta(days=1))}}
        if v is None:
            obs["dataAbsentReason"] = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/data-absent-reason",
                                                   "code": "unknown", "display": "Unknown"}],
                                       "text": "No phone data this day; left out of averages, not counted as zero"}
        else:
            obs["valueQuantity"] = {"value": v, "unit": "steps/day", "system": UCUM, "code": "/d"}
        txt = f"Steps on {day.isoformat()}: " + ("no phone data (not zero)" if v is None else f"{v:,}")
        by_device["dev-phone"].append(add(f"steps-{d}", obs, txt))

    for i, (d, sbp, dbp) in enumerate(p["readings"]):
        day = synthetic_person.day(p, d)
        obs = {
            "resourceType": "Observation", "meta": {"profile": ["http://hl7.org/fhir/StructureDefinition/bp"]},
            "status": "final",
            "category": [{"coding": [{"system": OBS_CAT, "code": "vital-signs", "display": "Vital Signs"}]}],
            "code": loinc("85354-9", "Blood pressure panel with all children optional"),
            "subject": patient, "performer": [patient], "device": cuff, "effectiveDateTime": ts(day, 12, 30),
            "component": [
                {"code": loinc("8480-6", "Systolic blood pressure"),
                 "valueQuantity": {"value": sbp, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"}},
                {"code": loinc("8462-4", "Diastolic blood pressure"),
                 "valueQuantity": {"value": dbp, "unit": "mmHg", "system": UCUM, "code": "mm[Hg]"}}]}
        if (d, sbp, dbp) in p["flagged"]:
            obs["note"] = [{"text": "Typed value out of the plausible range (systolic 60-270 mm Hg); left out of "
                                    "averages. Check the entry."}]
        txt = f"Blood pressure on {day.isoformat()}: {sbp}/{dbp} mmHg (typed)" + (
            "; out of range, left out of averages" if "note" in obs else "")
        by_device["dev-cuff"].append(add(f"bp-{i}", obs, txt))

    recorded = ts(synthetic_person.day(p, p["days"]), 6, 0)
    for dev_name, dev_ref in (("dev-phone", phone), ("dev-cuff", cuff)):
        add(f"prov-{dev_name}", {
            "resourceType": "Provenance", "target": by_device[dev_name], "recorded": recorded,
            "agent": [
                {"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type",
                                      "code": "performer", "display": "Performer"}]}, "who": dev_ref},
                {"type": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/provenance-participant-type",
                                      "code": "assembler", "display": "Assembler"}]}, "who": app,
                 "onBehalfOf": org}]}, f"Provenance: {dev_name[4:]} readings, written by the DBbun reference application")

    return {"resourceType": "Bundle", "meta": {"security": [HTEST]}, "type": "collection",
            "timestamp": recorded, "entry": entries}, p


def main():
    bundle, p = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=1)
    kinds = {}
    for e in bundle["entry"]:
        kinds[e["resource"]["resourceType"]] = kinds.get(e["resource"]["resourceType"], 0) + 1
    print("wrote", os.path.relpath(OUT), "| SYNTHETIC person |", kinds,
          "| days without phone data:", len(p["missing"]), "| flagged readings:", len(p["flagged"]))


if __name__ == "__main__":
    main()
