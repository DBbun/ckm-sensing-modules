"""Which columns of the modules' data dictionaries correspond to a SCHARE Core Common Data Element, and how well.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

Match, per value:
  exact     the same meaning, value for value
  partial   a value of the element fits, but the question, the grouping or the limits differ (said in the note)
  none      no single value of the element can be given without guessing
Nothing is guessed: a group that covers several values of the element is "none", with the reason.
"""
import csv
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FILES = ["steps_mortality", "bp_cuff", "activity_youth_6_19", "movement_wrist_age_sex", "movement_wrist_week"]     # modules with a data dictionary
ASKED = "The survey behind the numbers asked for sex, not for sex at birth on a birth certificate."
RACE = "The survey's groups: one group for each person. The element lets a person choose several."
PIR = "Income against the poverty line. Dollars and household size are not in this file, so no dollar range can be given."

# (module or *, column) -> (element, {own value: (value of the element or None, match, note)})
A = "Asian or Asian American"
B = "Black or African American"
H = "Hispanic, Latino, or Spanish"
W = "White"
AGE = ("Age", {"*": ("a number", "partial", "Whole years. 80 means 80 or over, as in the survey.")})
TOLD = "The survey asked if a doctor or other health professional ever said so; the element asks what applies now."
NOT_SAID = (None, "none", "The element has no value for \"does not have it\".")
yes = lambda to, note=TOLD: ("Conditions", {"yes": (to, "partial", note), "no": NOT_SAID})             # noqa: E731
MAP = {
    ("steps_mortality", "age"): ("Age", {"*": ("a number", "partial", "Whole years. 85 means 85 or over, as in the survey.")}),
    ("steps_mortality", "sex"): ("Sex", {"Women": ("Female", "partial", ASKED), "Men": ("Male", "partial", ASKED)}),
    ("steps_mortality", "race"): ("Race", {
        "Mexican American": (H, "partial", RACE + " Mexican American only."), "NH black": (B, "partial", RACE), "NH white": (W, "partial", RACE),
        "Other": (None, "none", "Several groups together, among them other Hispanic, Asian, and American Indian and Alaska Native people.")}),
    ("steps_mortality", "educ"): ("Education", {
        "<HS": (None, "none", "Less than high school covers four values of the element."),
        "HS": (None, "none", "High school covers two values of the element: a diploma and a GED."),
        ">HS": (None, "none", "Above high school covers four values of the element.")}),
    ("steps_mortality", "diabetes"): ("Conditions", {
        "yes": (None, "none", "The type of diabetes is not recorded; the element has one value for each type."),
        "borderline": (None, "none", "The element has no value for borderline diabetes."), "no": NOT_SAID}),
    ("steps_mortality", "stroke"): yes("Stroke"),
    ("steps_mortality", "chd"): yes("Coronary heart disease"),
    ("steps_mortality", "chf"): yes("Heart failure"),
    ("steps_mortality", "cancer"): yes("Cancer", TOLD + " Any cancer, also a past one."),
    ("steps_mortality", "emphysema"): yes("Other chronic respiratory disease (e.g., COPD, emphysema)", TOLD + " The element's value is wider."),
    ("steps_mortality", "bronchitis"): ("Conditions", {
        "current": ("Other chronic respiratory disease (e.g., COPD, emphysema)", "partial", "The element's value is wider."),
        "former": (None, "none", "The element asks about now."), "never": NOT_SAID}),
    ("steps_mortality", "smoke"): ("Conditions", {
        "current": ("Smoking", "partial", "The survey asked whether the person smokes, not whether a health care provider said so."),
        "former": (None, "none", "The element asks about now."), "never": NOT_SAID}),
    ("bp_cuff", "age"): AGE,
    ("movement_wrist_age_sex", "age_years"): AGE,
    ("movement_wrist_week", "age_years"): AGE,
    ("activity_youth_6_19", "age_years"): ("Age", {"*": ("a number", "exact", "Whole years, 6 to 19.")}),
    ("bp_cuff", "sex"): ("Sex", {"Women": ("Female", "partial", ASKED), "Men": ("Male", "partial", ASKED)}),
    ("*", "sex"): ("Sex", {"female": ("Female", "partial", ASKED), "male": ("Male", "partial", ASKED)}),
    ("bp_cuff", "race"): ("Race", {
        "Hispanic": (H, "partial", RACE), "Non-Hispanic Asian": (A, "partial", RACE),
        "Non-Hispanic Black": (B, "partial", RACE), "Non-Hispanic White": (W, "partial", RACE),
        "Other or multiracial": (None, "none", "Several groups together, among them American Indian and Alaska Native people.")}),
    ("activity_youth_6_19", "race"): ("Race", {
        "ma": (H, "partial", RACE + " Mexican American only."), "nhb": (B, "partial", RACE), "nhw": (W, "partial", RACE)}),
    ("movement_wrist_week", "race"): ("Race", {
        "hispanic": (H, "partial", RACE), "nh_asian": (A, "partial", RACE), "nh_white": (W, "partial", RACE),
        "nh_black_other": (None, "none", "The paper puts Black adults and all others in one group.")}),
    ("bp_cuff", "education"): ("Education", {
        "3": (None, "none", "High school or less covers six values of the element."),
        "4": (None, "none", "Some college covers two values of the element."),
        "5": (None, "none", "College graduate covers two values of the element.")}),
    ("movement_wrist_week", "schooling"): ("Education", {
        "edu_hs_or_below": (None, "none", "High school or less covers six values of the element."),
        "edu_above_hs": (None, "none", "Above high school covers four values of the element.")}),
    ("bp_cuff", "income_ratio"): ("Income", {"*": (None, "none", PIR)}),
    ("movement_wrist_week", "income"): ("Income", {"*": (None, "none", PIR)}),
    ("movement_wrist_week", "partner"): ("Marital", {
        "in_relationship": (None, "none", "Covers at least two values: married, and living as married."),
        "not_in_relationship": (None, "none", "Covers at least four values: widowed, divorced, separated, never married.")}),
    ("bp_cuff", "diabetes"): ("Conditions", {"True": (None, "none", "The type of diabetes is not recorded; the element has one value for each type."),
                                              "False": (None, "none", "The element has no value for \"does not have it\".")}),
    ("bp_cuff", "treated"): ("Meds", {"True": ("High blood pressure/hypertension", "partial", "The survey asked about prescribed medicine only."),
                                       "False": (None, "none", "The element has no value for \"does not take it\".")}),
}
# Columns about a person that have no element, so that nobody has to look for them again.
NO_ELEMENT = {"visits": "How often care was used. The nearest element asks where care is usually sought, which is another question.",
              "bmi": "No element for body mass index. Obesity is a value of the health conditions element, but as a diagnosis told by a health care provider.",
              "weight_group": "As for body mass index.", "bmi_cat": "As for body mass index.", "cuff": "Arm size and cuff size: no element."}
# Columns outside the 11 core elements read so far (core_elements.json); one of the other 17 may fit.
NOT_COMPARED = ("alcohol", "health", "mobility")
FORMAT = ["module", "column", "own_value", "element", "tinyId", "element_value", "nci_code", "match", "note"]


def place(module):
    """The module's folder: beside this one, or in engine_built/ in the public copy."""
    for p in (os.path.join(ROOT, module), os.path.join(ROOT, "engine_built", module)):
        if os.path.isdir(p):
            return p
    raise SystemExit(f"folder of {module} not found")


def elements():
    with open(os.path.join(HERE, "core_elements.json"), encoding="utf-8") as f:
        return json.load(f)["elements"]


def people(module):
    with open(os.path.join(place(module), "synthetic", "SYNTHETIC_people.csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def rows():
    el, out = elements(), []
    for m in FILES:
        p = people(m)
        for c in p[0]:
            hit = MAP.get((m, c)) or MAP.get(("*", c))
            if hit:
                key, values = hit
                own = ["*"] if "*" in values else sorted({x[c] for x in p})
                for v in own:
                    if v not in values:
                        raise SystemExit(f"{m}, {c}: the value {v!r} has no line in the map")
                    to, match, note = values[v]
                    code = next((x["nci"] for x in el[key]["values"] if x["value"] == to), "") if to else ""
                    out.append([m, c, "any" if v == "*" else v, el[key]["name"], el[key]["tinyId"], to or "", code or "", match, note])
            elif c in NO_ELEMENT:
                out.append([m, c, "any", "", "", "", "", "no element", NO_ELEMENT[c]])
            elif c in NOT_COMPARED:
                out.append([m, c, "any", "", "", "", "", "not compared", "Outside the 11 core elements read on 2026-12-30; one of the other 17 may fit."])
    return out


def write(path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(FORMAT)
        w.writerows(rows())


def summary():
    """For each column that has an element: exact, partial, or how many of its values fit."""
    t = {}
    for m, c, v, e, i, to, code, match, note in rows():
        if e:
            t.setdefault((m, c, e), []).append(match)
    return {k: ("exact" if set(v) == {"exact"} else "none" if set(v) == {"none"} else "partial" if "none" not in v else "partial, some values not at all")
            for k, v in t.items()}


if __name__ == "__main__":
    write(os.path.join(HERE, "cde_map.csv"))
    from collections import Counter
    s = summary()
    for k, v in s.items():
        print(*k, "->", v, sep=" | ")
    print(Counter(s.values()))
