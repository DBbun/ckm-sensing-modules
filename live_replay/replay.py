"""Sender: replays recorded glucose readings to the receiver, reading by reading, and checks the result.

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules and decision: protocol.md. Real data: BIG IDEAs v1.1.3 (PhysioNet, open access); only aggregates leave this script.

  python -I live_replay/replay.py test                      synthetic readings only
  python -I live_replay/replay.py run  <big_ideas_dir>      all ways of arriving, as fast as possible
  python -I live_replay/replay.py pace <big_ideas_dir> [minutes]   true speed (30 minutes)
  python -I live_replay/replay.py example                   FHIR example, SYNTHETIC person
"""
import glob
import http.client
import json
import math
import os
import sys
import time
import uuid
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "cgm_gmi")]
import cgm  # noqa: E402
import receiver as rx  # noqa: E402

SEED, STEP, DAY, SUPPRESS = 20261224, 300, 86400, 11
WAYS = ["on time", "phone away, filled in", "phone away, lost", "maker's API", "messy network", "bad messages"]
KEYS = ["n_readings", "interval_min", "days_worn", "active_pct", "mean_glucose", "sd", "cv_pct", "gmi", "tir_pct", "tbr70_pct",
        "tbr54_pct", "tar180_pct", "tar250_pct"]


def load(d):
    people = {}
    for f in sorted(glob.glob(os.path.join(d, "Dexcom_*.csv"))):
        x = pd.read_csv(f, low_memory=False)
        x = x[x["Event Type"] == "EGV"]
        t = pd.to_datetime(x["Timestamp (YYYY-MM-DDThh:mm:ss)"]).to_numpy("datetime64[s]").astype("int64")
        people["Patient/" + os.path.basename(f)[7:10]] = (t, x["Glucose Value (mg/dL)"].to_numpy(float))
    return people


def observation(who, t, v):
    return {"resourceType": "Observation", "status": "final",
            "code": {"coding": [{"system": rx.LOINC, "code": rx.GLUCOSE}], "text": "Glucose, sensor"},
            "subject": {"reference": who}, "effectiveDateTime": rx.iso(int(t)),
            "valueQuantity": {"value": int(v) if float(v).is_integer() else float(v), "unit": "mg/dL", "system": rx.UCUM, "code": "mg/dL"}}


def arrivals(t, way, rng):
    """When each reading arrives (seconds; inf = never)."""
    a = t.astype(float)
    if way.startswith("phone away"):
        for d in range(math.ceil((t[-1] - t[0] + 1) / DAY)):
            length = rng.uniform(30, 180) * 60
            start = t[0] + d * DAY + rng.uniform(0, DAY - length)
            away = (t >= start) & (t < start + length)
            a[away] = start + length if way.endswith("filled in") else math.inf
    elif way == "maker's API":
        a += 3600
    elif way == "messy network":
        late = rng.random(t.size) < 0.05
        a[late] += rng.uniform(0, 1800, late.sum())
    return a


def messages(people, way, seed=SEED):
    """(arrival on the shared replay clock, arrival on the person's clock, person, Observation, is it a bad one), in order."""
    out = []
    arrived = {}
    for k, (who, (t, v)) in enumerate(people.items()):
        rng = np.random.default_rng([seed, WAYS.index(way) if way != WAYS[2] else 1, k])   # the same absences, filled in or lost
        a = arrivals(t, way, rng)
        arrived[who] = a
        out += [(a[i] - t[0], a[i], who, observation(who, t[i], v[i]), False) for i in range(t.size) if a[i] < math.inf]
        if way == "messy network":
            for i in np.flatnonzero(rng.random(t.size) < 0.05):
                late = a[i] + rng.uniform(0, 1800)
                out.append((late - t[0], late, who, observation(who, t[i], v[i]), False))
        if way == "bad messages":
            for j, i in enumerate(rng.choice(t.size, t.size // 100, replace=False)):
                o = observation(who, t[i], v[i])
                if j % 5 == 0:
                    o["valueQuantity"]["value"] *= 10
                elif j % 5 == 1:
                    o["valueQuantity"].update(value=round(v[i] / 18.018, 1), unit="mmol/L", code="mmol/L")
                elif j % 5 == 2:
                    del o["effectiveDateTime"]
                elif j % 5 == 3:
                    o["code"]["coding"][0]["code"] = "8867-4"
                else:
                    o["valueQuantity"]["value"] += 15 if v[i] < 300 else -15
                out.append((a[i] - t[0] + 1, a[i] + 1, who, o, True))
    out.sort(key=lambda m: m[0])
    return out, arrived


class Client:
    def __init__(self, port):
        self.c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)

    def post(self, o):
        self.c.request("POST", "/Observation", json.dumps(o), {"Content-Type": "application/fhir+json"})
        r = self.c.getresponse()
        r.read()
        return r.status

    def get(self, what, who, asof):
        self.c.request("GET", f"/{what}?person={who}&asof={asof}")
        return json.loads(self.c.getresponse().read())


def newest_at(t, a, ticks):
    """Time of the newest reading that has arrived by each tick (-inf: none yet)."""
    order = np.argsort(a, kind="stable")
    a2, best = a[order], np.maximum.accumulate(t[order].astype(float))
    i = np.searchsorted(a2, ticks, side="right") - 1
    return np.where(i >= 0, best[np.maximum(i, 0)], -np.inf)


def play(people, way):
    """Send everything for one way of arriving; compare the receiver with module 5 on the whole file."""
    msgs, arrived = messages(people, way)
    server, box = rx.serve()
    cl = Client(server.server_address[1])
    good, bad, ages = {}, {}, []
    check = set(np.random.default_rng(SEED).choice(len(msgs), min(300, len(msgs)), replace=False).tolist())
    t0 = time.perf_counter()
    for i, (_, now, who, o, is_bad) in enumerate(msgs):
        d = bad if is_bad else good
        code = cl.post(o)
        d[code] = d.get(code, 0) + 1
        if i in check and not is_bad:       # the receiver's own age of the newest reading against the calculation below
            t = people[who][0]
            seen = [m[1] for m in msgs[i + 1:i + 40] if m[2] == who and m[1] == now]
            if not seen:
                ages.append(abs(cl.get("summary", who, now)["newest"] - newest_at(t, arrived[who], np.array([now]))[0]))
    took = time.perf_counter() - t0
    same, diffs, statuses, codes = 0, [], [], set()
    for who, (t, v) in people.items():
        s = cl.get("summary", who, float(t[-1]))
        ref = cgm.metrics(pd.DataFrame({"time": t.astype("datetime64[s]"), "glucose": v}))
        gap = {k: s[k] - ref[k] for k in KEYS}
        same += all(abs(x) <= 1e-9 for x in gap.values())
        diffs.append(gap)
        statuses.append(s["status"])
        codes |= {o["status"] for o in cl.get("fhir", who, float(t[-1]))}
    server.shutdown()
    big = lambda k: round(max(abs(d[k]) for d in diffs), 3)
    r = dict(messages=len(msgs), seconds=round(took, 1), answers_good={str(k): n for k, n in sorted(good.items())},
             answers_bad={str(k): n for k, n in sorted(bad.items())}, people=len(people), people_same_as_module_5=same,
             all_say_too_little_data=all("too little data" in s for s in statuses), fhir_status=sorted(codes),
             newest_reading_checked=len(ages), newest_reading_wrong=int(sum(x > 0 for x in ages)))
    if way.endswith("lost"):
        r["largest_difference_in_a_person"] = {k: big(k) for k in ("active_pct", "mean_glucose", "gmi", "tir_pct", "tbr70_pct")}
        r["median_active_pct_change"] = round(float(np.median([d["active_pct"] for d in diffs])), 1)
    r.update(timing(people, arrived, way))
    return way, r


def timing(people, arrived, way):
    """Measures 4 to 6 of the protocol, on the arrival times."""
    old = ticks_n = hidden = shown_wrong = 0
    low, low_people, low_lost = [], 0, 0
    for who, (t, v) in people.items():
        a = arrived[who]
        ticks = np.arange(t[0], t[-1] + 1, STEP)
        new = newest_at(t, a, ticks)
        is_old = ticks - new > rx.OLD_MIN * 60
        old, ticks_n = old + int(is_old.sum()), ticks_n + ticks.size
        i = np.searchsorted(t, ticks, side="right") - 1
        have = (ticks - t[i] < 330) & is_old & np.isfinite(new)       # glucose really measured at that moment
        true, shown = v[i][have], v[np.searchsorted(t, new[have])]
        hidden += int(have.sum())
        shown_wrong += int((np.abs(shown - true) > np.where(true > 100, 0.2 * true, 20)).sum())
        lows = v < 70
        low_people += bool(lows.any())
        d = (a[lows] - t[lows]) / 60
        low_lost += int(np.isinf(d).sum())
        low += d[np.isfinite(d)].tolist()
    out = dict(pct_of_time_newest_over_15_min=round(100 * old / ticks_n, 1))
    if low_people >= SUPPRESS:
        out["low_readings"] = dict(people=low_people, arrived=len(low), never_arrived=low_lost if low_lost == 0 or low_lost >= SUPPRESS else "<11",
                                   delay_median_min=round(float(np.median(low)), 1), delay_p95_min=round(float(np.percentile(low, 95)), 1))
    if way in ("phone away, filled in", "maker's API"):
        out["old_value_shown"] = dict(moments=hidden, off_pct=round(100 * shown_wrong / hidden, 1))
    return out


def real_gaps(people):
    g = [np.diff(t) / 60 for t, _ in people.values()]
    act = [cgm.metrics(pd.DataFrame({"time": t.astype("datetime64[s]"), "glucose": v}))["active_pct"] for t, v in people.values()]
    per = [int((x > 15).sum()) for x in g]
    return dict(readings=int(sum(t.size for t, _ in people.values())), gaps_over_15_min=int(sum(per)),
                longest_gap_hours=round(max(x.max() for x in g) / 60, 1),
                expected_readings_present_pct=dict(median=round(float(np.median(act)), 1), lowest=round(min(act), 1)))


def run(d):
    people = load(d)
    with ProcessPoolExecutor(len(WAYS)) as ex:
        ways = dict(f.result() for f in [ex.submit(play, people, w) for w in WAYS])
    n = len(people)
    ok1 = all(ways[w]["people_same_as_module_5"] == n for w in WAYS if not w.endswith("lost"))
    b = ways["bad messages"]
    ok2 = set(b["answers_bad"]) <= {"400", "409", "422"} and all(set(ways[w]["answers_good"]) <= {"200", "201"} for w in WAYS)
    out = dict(data="BIG IDEAs v1.1.3, open access; aggregates only", rules="protocol.md", people=n, real_gaps=real_gaps(people), ways=ways,
               same_answer_every_way_but_lost=ok1, bad_messages_refused_and_no_good_one=ok2,
               every_summary_says_too_little_data=all(w["all_say_too_little_data"] and w["fhir_status"] == ["preliminary"] for w in ways.values()),
               condition_met=ok1 and ok2)
    save("replay.json", out)
    print(json.dumps(out, indent=1))


def pace(people, minutes, start=DAY):
    """True speed: each reading is sent at its own moment; how long until it shows in the receiver's answer?"""
    server, _ = rx.serve()
    cl, plan = Client(server.server_address[1]), []
    for who, (t, v) in people.items():
        for i in np.flatnonzero((t - t[0] >= start) & (t - t[0] < start + minutes * 60)):
            plan.append((t[i] - t[0] - start, who, int(t[i]), v[i]))
    plan.sort(key=lambda p: p[0])
    wait, t0 = [], time.perf_counter()
    for at, who, t, v in plan:
        time.sleep(max(0.0, t0 + at - time.perf_counter()))
        cl.post(observation(who, t, v))
        assert cl.get("summary", who, t)["newest"] == t
        wait.append(1000 * (time.perf_counter() - t0 - at))
    server.shutdown()
    return dict(people=len({p[1] for p in plan}), readings=len(plan), minutes_planned=minutes,
                minutes_taken=round((time.perf_counter() - t0) / 60, 1), delay_ms=dict(
                    median=round(float(np.median(wait)), 1), p95=round(float(np.percentile(wait, 95)), 1), longest=round(max(wait), 1)))


def synthetic(n=12, days=3, seed=1):
    rng, out = np.random.default_rng(seed), {}
    for k in range(n):
        t = 1798761600 + k * 977 + np.arange(days * 288) * STEP
        t = np.delete(t, np.arange(300, 330))                                   # a real gap
        v = np.clip(np.round(112 + 45 * np.sin(t / 9000 + k) + rng.normal(0, 8, t.size)), 40, 400)
        out[f"Patient/SYN-{k:02d}"] = (t, v)
    return out


def test():
    people = synthetic()
    for w in WAYS:
        _, r = play(people, w)
        assert r["newest_reading_wrong"] == 0 and r["newest_reading_checked"] > 50, (w, r)
        assert (r["people_same_as_module_5"] == len(people)) != w.endswith("lost"), (w, r)
        assert set(r["answers_good"]) <= {"200", "201"} and r["fhir_status"] == ["preliminary"]
        if w == "bad messages":
            assert set(r["answers_bad"]) == {"409", "422"}, r
        if w == "maker's API":
            assert r["low_readings"]["delay_median_min"] == 60
    # 14 days with every reading: nothing is missing, so the result is final; an old newest reading is still said
    p = rx.Person()
    for i in range(14 * 288 + 1):
        p.add(i * STEP, 100)
    assert p.summary(14 * DAY)["status"] == [] and p.summary(14 * DAY + 901)["status"] == ["old"]
    # a receiver that does not check for repeats, or the time of measurement, would be caught
    q = rx.Receiver()
    o = observation("Patient/SYN-00", 1798761600, 100)
    assert [q.post(json.dumps(o))[0] for _ in range(2)] == [201, 200] and q.summary("Patient/SYN-00", 1798761600)["n_readings"] == 1
    assert q.post(json.dumps(dict(o, valueQuantity=dict(o["valueQuantity"], value=101))))[0] == 409
    for wrong in ("{", "[]", "3", json.dumps(dict(o, subject=None)), json.dumps(dict(o, effectiveDateTime="2027-01-01T00:00:00")),
                  json.dumps(dict(o, valueQuantity=dict(o["valueQuantity"], value="100")))):
        assert q.post(wrong)[0] in (400, 422), wrong
    r = pace(synthetic(3), 0.02, start=DAY)
    assert r["people"] >= 1 and r["delay_ms"]["median"] < 1000
    print("PASS replay.py (synthetic readings, not evidence)")


def example():
    """FHIR R4 example of what goes in and what comes out; SYNTHETIC person."""
    who, (t, v) = next(iter(synthetic(1).items()))
    ns, tag = uuid.UUID("0b0b9a53-7a55-4b3a-9f43-6f5f6c3d2e10"), {"system": "http://terminology.hl7.org/CodeSystem/v3-ActReason", "code": "HTEST", "display": "test health data"}
    urn = lambda name: "urn:uuid:" + str(uuid.uuid5(ns, name))
    told = lambda text: {"status": "generated", "div": f'<div xmlns="http://www.w3.org/1999/xhtml">{text}</div>'}
    box = rx.Receiver()
    for a, b in zip(t, v):
        box.post(json.dumps(observation(who, a, b)))
    items = [("patient", {"resourceType": "Patient", "text": told("SYNTHETIC person, not a real patient"), "gender": "unknown"}),
             ("org", {"resourceType": "Organization", "text": told("DBbun LLC"), "name": "DBbun LLC"})]
    obs = [observation(who, a, b) for a, b in zip(t[-6:], v[-6:])] + box.fhir(who, float(t[-1]))
    for i, o in enumerate(obs):
        o = dict(o, subject={"reference": urn("patient")}, performer=[{"reference": urn("org")}])
        q = o["valueQuantity"]
        o["text"] = told(f"SYNTHETIC. {o['code']['text']}: {q['value']} {q['unit']}" + (f". {o['note'][0]['text']}" if "note" in o else ""))
        items.append((f"obs-{i}", o))
    b = {"resourceType": "Bundle", "meta": {"security": [tag]}, "type": "collection", "timestamp": rx.iso(int(t[-1])),
         "entry": [{"fullUrl": urn(k), "resource": r} for k, r in items]}
    save("SYNTHETIC_example_bundle.json", b)
    print("wrote the FHIR example,", len(items), "resources; SYNTHETIC person")


def save(name, obj):
    with open(os.path.join(HERE, "results", name), "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(obj, indent=1) + "\n")


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "test":
        test()
    elif what == "run":
        run(sys.argv[2])
    elif what == "pace":
        r = pace(load(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 30)
        save("true_speed.json", r)
        print(r)
    elif what == "example":
        example()
