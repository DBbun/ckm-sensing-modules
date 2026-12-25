"""Receiver for a live glucose stream: a small web service on this computer only.

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: protocol.md. Standard library only. Prototype: no sign-in and no encryption, so it listens on 127.0.0.1 and
nowhere else, and it keeps its data in memory.

  POST /Observation                     one reading, HL7 FHIR R4 Observation (LOINC 99504-3, mg/dL)
       201 stored | 200 seen before, counted once | 409 another value for that time | 422 or 400 refused
  GET  /summary?person=P&asof=SECONDS   module 5 measures from running totals, age of the newest reading, status
  GET  /fhir?person=P&asof=SECONDS      GMI and time in range as FHIR Observations
"""
import bisect
import datetime as dt
import json
import math
import statistics
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

LOINC, UCUM = "http://loinc.org", "http://unitsofmeasure.org"
GLUCOSE = "99504-3"
LOW, HIGH = 40, 400                  # the sensor's range, mg/dL
OLD_MIN = 15                         # newest reading older than this: "old" (DBbun's choice)
NEED_DAYS, NEED_PCT = 14, 70         # Battelino et al., 2019
GMI_A, GMI_B = 3.31, 0.02392         # Bergenstal et al., 2018
MAX_BODY = 64 * 1024


class Refused(Exception):
    def __init__(self, code, why):
        super().__init__(why)
        self.code = code


def seconds(text):
    """FHIR dateTime with a time zone -> whole seconds since 1970."""
    t = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("no time zone")
    return int(t.timestamp())


def iso(s):
    return dt.datetime.fromtimestamp(s, dt.timezone.utc).isoformat().replace("+00:00", "Z")


def read_observation(o):
    """(person, time, value) from one FHIR Observation, or Refused."""
    try:
        if o["resourceType"] != "Observation" or o["status"] != "final":
            raise Refused(422, "not a final Observation")
        if not any(c.get("system") == LOINC and c.get("code") == GLUCOSE for c in o["code"]["coding"]):
            raise Refused(422, "not a sensor glucose reading")
        q = o["valueQuantity"]
        if q.get("system") != UCUM or q.get("code") != "mg/dL":
            raise Refused(422, "unit is not mg/dL")
        person, t, v = o["subject"]["reference"], seconds(o["effectiveDateTime"]), q["value"]
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise Refused(422, f"missing or unreadable: {e}")
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not LOW <= v <= HIGH:
        raise Refused(422, "value outside 40 to 400 mg/dL")
    return person, t, v


class Person:
    """Running totals; the order in which readings arrive does not matter."""

    def __init__(self):
        self.value, self.times = {}, []
        self.n = self.sum = self.squares = 0
        self.count = dict(low54=0, low70=0, in_range=0, high180=0, high250=0)

    def add(self, t, v):
        if t in self.value:
            if self.value[t] == v:
                return 200
            raise Refused(409, "another value was already received for this time")
        self.value[t] = v
        bisect.insort(self.times, t)
        self.n, self.sum, self.squares = self.n + 1, self.sum + v, self.squares + v * v
        for k, hit in (("low54", v < 54), ("low70", v < 70), ("in_range", 70 <= v <= 180), ("high180", v > 180),
                       ("high250", v > 250)):
            self.count[k] += hit
        return 201

    def summary(self, asof):
        if not self.n:
            return dict(n_readings=0, status=["no readings"])
        n, first, last = self.n, self.times[0], self.times[-1]
        gaps = [b - a for a, b in zip(self.times, self.times[1:])]
        interval = statistics.median(gaps) / 60 if gaps else math.nan
        span = (last - first) / 60
        active = 100 * n / (span / interval + 1) if gaps else math.nan
        mean = self.sum / n
        sd = math.sqrt((n * self.squares - self.sum ** 2) / (n * (n - 1))) if n > 1 else math.nan
        pct = {k: 100 * c / n for k, c in self.count.items()}
        age = (asof - last) / 60
        status = (["old"] if age > OLD_MIN else []) + (
            [] if span / 1440 >= NEED_DAYS and active >= NEED_PCT else ["too little data"])
        return dict(n_readings=n, interval_min=interval, days_worn=span / 1440, active_pct=active, mean_glucose=mean, sd=sd,
                    cv_pct=100 * sd / mean, gmi=GMI_A + GMI_B * mean, tir_pct=pct["in_range"], tbr70_pct=pct["low70"],
                    tbr54_pct=pct["low54"], tar180_pct=pct["high180"], tar250_pct=pct["high250"],
                    first=first, newest=last, newest_value=self.value[last], age_min=age, status=status)


class Receiver:
    def __init__(self):
        self.people, self.answers, self.lock = {}, {}, threading.Lock()

    def post(self, body):
        try:
            try:
                o = json.loads(body)
            except ValueError:
                raise Refused(400, "not JSON")
            who, t, v = read_observation(o)
            with self.lock:
                code, why = self.people.setdefault(who, Person()).add(t, v), ""
        except Refused as r:
            code, why = r.code, str(r)
        with self.lock:
            self.answers[code] = self.answers.get(code, 0) + 1
        return code, why

    def summary(self, who, asof):
        with self.lock:
            p = self.people.get(who)
            return p.summary(asof) if p else dict(n_readings=0, status=["no readings"])

    def fhir(self, who, asof):
        """GMI and time in range as FHIR R4 Observations; "preliminary" while there is too little data."""
        s = self.summary(who, asof)
        if not s["n_readings"]:
            return []
        out = []
        for code, name, value, unit in (
                ("97506-0", "Glucose management indicator", s["gmi"], "%"),
                ("97510-2", "Glucose measurements in range out of Total glucose measurements during reporting period", s["tir_pct"], "%")):
            out.append({"resourceType": "Observation", "status": "preliminary" if "too little data" in s["status"] else "final",
                        "code": {"coding": [{"system": LOINC, "code": code}], "text": name},
                        "subject": {"reference": who}, "effectivePeriod": {"start": iso(s["first"]), "end": iso(s["newest"])},
                        "valueQuantity": {"value": round(value, 1), "unit": "%", "system": UCUM, "code": unit},
                        "note": [{"text": f"{s['n_readings']} readings over {s['days_worn']:.1f} days; {s['active_pct']:.0f}% of the "
                                          f"expected readings received; newest reading {s['age_min']:.0f} minutes old"
                                          + (f"; {', '.join(s['status'])}" if s["status"] else "")}]})
        return out


def serve():
    """Start on a free port of 127.0.0.1. Returns (server, receiver); stop with server.shutdown()."""
    receiver = Receiver()

    class Handler(BaseHTTPRequestHandler):
        protocol_version, wbufsize, disable_nagle_algorithm = "HTTP/1.1", -1, True

        def answer(self, code, obj):
            data = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self):
            size = self.headers.get("Content-Length", "")
            if self.path != "/Observation" or not size.isdigit() or int(size) > MAX_BODY:
                self.close_connection = True
                return self.answer(400, {"why": "wrong address or size"})
            code, why = receiver.post(self.rfile.read(int(size)))
            self.answer(code, {"why": why} if why else {})

        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                who, asof = q["person"], float(q["asof"])
            except (KeyError, ValueError):
                return self.answer(400, {"why": "person and asof are needed"})
            if u.path not in ("/summary", "/fhir"):
                return self.answer(404, {})
            self.answer(200, receiver.summary(who, asof) if u.path == "/summary" else receiver.fhir(who, asof))

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, receiver
