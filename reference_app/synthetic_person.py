"""One SYNTHETIC person for the reference application (mock-up panel C and the FHIR export).

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-5); Uri Kartoun reviews.

Not a real person and not derived from any real person's records: every value is drawn from a seeded random
generator. A woman aged 58 at Tier 1: phone steps (as from an Apple Health export) and a basic home cuff with no
app, readings typed in, for 4 weeks. Four days have no phone data; one typed reading has an extra digit.

Run: python -I reference_app/synthetic_person.py   (prints a summary)
"""
import datetime as dt
import random

SEED = 20261220
DAYS = 28
START = dt.date(2027, 3, 1)                 # synthetic calendar, a Monday
MISSING = {5, 12, 13, 22}                   # days the phone was not carried: no steps recorded
SBP_RANGE, DBP_RANGE = (60, 270), (10, 160)  # plausible-range check for typed readings
HOME_LIMIT = (135, 85)                      # home limit, 2025 AHA/ACC guideline (Jones et al., 2025)


def make_person():
    rng = random.Random(SEED)
    steps = []
    for d in range(DAYS):
        steps.append(None if d in MISSING else max(800, int(rng.gauss(5200 + 45 * d, 1100))))
    bp_days = sorted(d for w in range(4) for d in rng.sample(range(7 * w, 7 * w + 7), 4))   # 4 readings a week
    readings = [(d, round(rng.gauss(138 - 0.25 * d, 4)), round(rng.gauss(87 - 0.15 * d, 3))) for d in bp_days]
    readings.append((bp_days[9], 1360, 84))                                                   # extra digit typed
    in_range = lambda r: SBP_RANGE[0] <= r[1] <= SBP_RANGE[1] and DBP_RANGE[0] <= r[2] <= DBP_RANGE[1]
    valid = [r for r in readings if in_range(r)]
    flagged = [r for r in readings if not in_range(r)]
    weeks, wk_steps = [], []
    for w in range(4):
        wk = [r for r in valid if 7 * w <= r[0] < 7 * (w + 1)]
        high = sum(1 for r in wk if r[1] >= HOME_LIMIT[0] or r[2] >= HOME_LIMIT[1])
        weeks.append((round(sum(r[1] for r in wk) / len(wk)), round(sum(r[2] for r in wk) / len(wk)), high, len(wk)))
        v = [x for x in steps[7 * w:7 * (w + 1)] if x is not None]
        wk_steps.append(round(sum(v) / len(v), -1))
    return dict(sex="female", age=58, start=START, days=DAYS, steps=steps, missing=sorted(MISSING),
                readings=readings, valid=valid, flagged=flagged, weeks=weeks, wk_steps=wk_steps)


def day(p, d):
    return p["start"] + dt.timedelta(days=d)


if __name__ == "__main__":
    p = make_person()
    print("SYNTHETIC person:", p["sex"], p["age"], "| days without steps:", p["missing"],
          "| readings:", len(p["readings"]), "| flagged:", p["flagged"], "| weekly BP:", p["weeks"])
