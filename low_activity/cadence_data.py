"""Reads the open CADENCE-Adults file: recorded and hand-counted steps of every treadmill walk.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Data: Mora-Gonzalez et al., 2022, Int J Behav Nutr Phys Act, doi:10.1186/s12966-022-01350-9, Additional file 4 (CC BY 4.0). Not in the repository.
"""
import hashlib

import pandas as pd

SHA256 = "816038aa223629c73a2028a046cdf57786f8c97aedc3fb0e2235cb46511f0a96"

# file name: (name, place, main?, people in the article, average error at normal speeds as printed (low, high))
DEV = {
    "AppleWatch": ("Apple Watch Series 1", "wrist", True, 174, (4, 4)),
    "Ionic": ("Fitbit Ionic", "wrist", True, 98, (4, 4)),
    "VivoActive3": ("Garmin vivoactive 3", "wrist", True, 96, (1, 2)),
    "VivoActiveHR": ("Garmin vivoactive HR", "wrist", True, 77, (7, 7)),
    "VivoFit2": ("Garmin vivofit 2", "wrist", True, 80, (7, 7)),
    "Vivofit3": ("Garmin vivofit 3", "wrist", True, 77, (1, 2)),
    "M600": ("Polar M600", "wrist", True, 97, (6, 6)),
    "GearFit": ("Samsung Gear Fit2", "wrist", True, 80, (1, 2)),
    "Samsung": ("Samsung Gear Fit2 Pro", "wrist", True, 98, (4, 4)),
    "One": ("Fitbit One", "waist", False, 160, (1, 2)),
    "Zip": ("Fitbit Zip", "waist", False, 98, (1, 2)),
    "NL1000": ("NL-1000", "waist", False, 258, (1, 2)),
    "SW200": ("Digi-Walker SW-200", "waist", False, 258, (8, 8)),
    "PiezoRx": ("PiezoRx", "waist", False, 98, (1, 2)),
    "ActiCal": ("Actical", "waist", False, 250, (4, 4)),
    "ActiGraph_Waist": ("ActiGraph GT9X, waist", "waist", False, 254, (4, 4)),
    "ActiGraph_Wrist": ("ActiGraph GT9X, wrist", "wrist", False, 254, (52, 52)),
    "GeneActiv_Waist": ("GENEActiv, waist", "waist", False, 224, (1, 2)),
    "GeneActiv_Wrist": ("GENEActiv, wrist", "wrist", False, 217, (9, 9)),
    "ActivPAL": ("activPAL", "thigh", False, 249, (1, 2)),
    "StepWatch": ("StepWatch", "ankle", False, 253, (1, 2)),
}
SPEEDS = {"very slow": (0.5, 1.0), "slow": (1.5, 2.0), "normal": (2.5, 3.0, 3.5, 4.0)}   # mph, as in the file


def load(path):
    raw = open(path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise SystemExit("The file is not the one this module was written for (checksum differs).")
    return prepare(pd.read_excel(path, sheet_name="Analytic dataset"))


def prepare(d):
    d = d.rename(columns={"TreadmillSpeed_MPH": "mph", "Age_years": "age"})
    hand = d[d["Monitor"] == "Hand_Count"][["ID", "mph", "Steps"]].rename(columns={"Steps": "true"}).dropna()
    m = d[d["Monitor"] != "Hand_Count"].merge(hand, on=["ID", "mph"], how="left")
    unknown = set(m["Monitor"]) - set(DEV)
    if unknown:
        raise SystemExit(f"unknown devices: {unknown}")
    lost = m[m["true"].notna() & m["Steps"].isna()].groupby("Monitor").size().to_dict()
    extra = int((m["true"].isna() & m["Steps"].notna()).sum())
    m = m[m["true"].notna() & m["Steps"].notna()].copy()
    m["pe"] = 100 * (m["Steps"] - m["true"]) / m["true"]
    m["ape"] = m["pe"].abs()
    m["place"] = m["Monitor"].map(lambda k: DEV[k][1])
    return m, dict(people=int(hand["ID"].nunique()), bouts=int(len(hand)), bouts_without_device_value=lost,
                   device_values_without_count=extra)
