"""Module 4 on a second group of people: LifeSnaps v4 (rules: protocol_lifesnaps.md, written before any heart rate level was looked at).

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6).
Aggregates only leave this script; groups under 11 people are suppressed.

python -I -X utf8 resting_hr/lifesnaps.py test
python -I -X utf8 resting_hr/lifesnaps.py fetch <lifesnaps_dir>                    (0.62 GB from Zenodo, about 10 GB unpacked)
python -I -X utf8 resting_hr/lifesnaps.py extract <lifesnaps_dir>                  (about half a minute; writes <lifesnaps_dir>/people)
python -I -X utf8 resting_hr/lifesnaps.py run <lifesnaps_dir> <cgmacros_dir>       (once)
"""
import collections
import glob
import hashlib
import json
import mmap
import os
import pickle
import struct
import sys
import urllib.request
import zipfile
from datetime import datetime
from functools import lru_cache
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rhr  # noqa: E402
import run as R  # noqa: E402

SHIFTS, AROUND, MIN_STEP_MINUTES, WORKERS = range(-5, 6), 3, 100, 20
EPOCH = datetime(1970, 1, 1)
KEEP = {b"heart_rate", b"calories", b"steps", b"sleep", b"resting_heart_rate", b"Profile"}


URL, MD5 = "https://zenodo.org/api/records/7229547/files/rais_anonymized.zip/content", "726afe263ab4b900a721eac19b2ca13a"


def fetch(folder):
    """Download version 4, compare its checksum with the one on the Zenodo record, unpack."""
    os.makedirs(folder, exist_ok=True); path = os.path.join(folder, "rais_anonymized.zip")
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "python-zenodo-fetch"}), timeout=60) as r, open(path, "wb") as f:
            for b in iter(lambda: r.read(1 << 20), b""):
                f.write(b)
    h = hashlib.md5()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    if h.hexdigest() != MD5:
        sys.exit("checksum differs from the Zenodo record: delete the file and try again")
    with zipfile.ZipFile(path) as z:
        z.extractall(folder)
    print("downloaded, checked and unpacked")


# ---------- reading the database file (BSON) ----------
@lru_cache(maxsize=100000)
def day_seconds(s):
    return int((datetime.strptime(s, "%m/%d/%y" if "/" in s else "%Y-%m-%d") - EPOCH).total_seconds())


def seconds(s):
    d, _, h = s.replace("T", " ").partition(" ")
    return day_seconds(d) + (int(h[:2]) * 3600 + int(h[3:5]) * 60 + int(h[6:8]) if h else 0)


def decode(b, o):
    d = {}; o += 4
    while b[o] != 0:
        t = b[o]; e = b.index(b"\0", o + 1); k = b[o + 1:e].decode(); o = e + 1
        n = struct.unpack_from("<i", b, o)[0] if t in (2, 3, 4) else 0
        if t == 1: v = struct.unpack_from("<d", b, o)[0]; o += 8
        elif t == 2: v = b[o + 4:o + 3 + n].decode("utf-8", "replace"); o += 4 + n
        elif t in (3, 4): v = decode(b, o) if t == 3 else None; o += n
        elif t == 7: v = b[o:o + 12]; o += 12
        elif t == 8: v = bool(b[o]); o += 1
        elif t in (9, 18): v = struct.unpack_from("<q", b, o)[0]; o += 8
        elif t == 10: v = None
        elif t == 16: v = struct.unpack_from("<i", b, o)[0]; o += 4
        else: raise ValueError(f"BSON type {t}")
        d[k] = v
    return d


def read_part(a):
    path, lo, hi = a; out = collections.defaultdict(list)
    with open(path, "rb") as f:
        m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ); size = len(m); o = lo
        while lo:                                              # the first whole record after lo
            j = m.find(b"\x07_id\0", o); s = j - 4; n = struct.unpack_from("<i", m, s)[0]
            if 0 < n < 5_000_000 and s + n <= size and m[s + n - 1] == 0 and (s + n == size or m[s + n + 4:s + n + 9] == b"\x07_id\0"):
                o = s; break
            o = j + 1
        while o < hi and o < size:
            n = struct.unpack_from("<i", m, o)[0]; b = m[o:o + n]; o += n
            i = b.find(b"\x02type\0"); kind = b[i + 10:i + 9 + struct.unpack_from("<i", b, i + 6)[0]]
            if kind not in KEEP:
                continue
            j = b.find(b"\x07id\0"); who = b[j + 4:j + 16].hex(); d = decode(b, b.find(b"\x03data\0") + 6)
            if kind == b"heart_rate": out[who, "hr"].append((seconds(d["dateTime"]), d["value"]["bpm"]))
            elif kind in (b"calories", b"steps"): out[who, kind.decode()].append((seconds(d["dateTime"]), float(d["value"])))
            elif kind == b"sleep": out[who, "sleep"].append((seconds(d["startTime"]), seconds(d["endTime"]), seconds(d["dateOfSleep"])))
            elif kind == b"resting_heart_rate": out[who, "maker"].append((seconds(d["dateTime"]), d["value"].get("value") or 0.0))
            else: out[who, "profile"].append((d.get("gender"), d.get("age")))
    return {k: (v if k[1] == "profile" else np.array(v, float)) for k, v in out.items()}


def extract(folder):
    path = os.path.join(folder, "rais_anonymized/mongo_rais_anonymized/fitbit.bson"); size = os.path.getsize(path)
    cut = [size * i // 160 for i in range(161)]; parts = collections.defaultdict(list)
    with Pool(WORKERS) as p:
        for d in p.imap_unordered(read_part, [(path, a, b) for a, b in zip(cut, cut[1:])]):
            for k, v in d.items():
                parts[k].append(v)
    t = pd.read_csv(os.path.join(folder, "rais_anonymized/csv_rais_anonymized/daily_fitbit_sema_df_unprocessed.csv"), usecols=["id", "bmi"], dtype=str).dropna().drop_duplicates("id").set_index("id").bmi
    os.makedirs(os.path.join(folder, "people"), exist_ok=True); who = sorted({k[0] for k in parts})
    for i, w in enumerate(who):
        d = {k: np.unique(np.concatenate(parts[w, k]), axis=0) if (w, k) in parts else np.zeros((0, 3)) for k in ("hr", "calories", "steps", "sleep", "maker")}
        prof = [e for v in parts.get((w, "profile"), []) for e in v]; b = t.get(w)
        d["sex"] = {"FEMALE": "Women", "MALE": "Men"}.get(prof[0][0]) if prof else None
        d["age"] = {"<30": "Under 30", ">=30": "30 and over"}.get(prof[0][1]) if prof else None
        d["bmi"] = None if b is None else ("25 and over" if b.startswith(">=") or (b[0] != "<" and float(b) >= 25) else "Under 25")
        with open(os.path.join(folder, "people", f"q{i:02d}.pkl"), "wb") as f:
            pickle.dump(d, f, protocol=5)
    print(len(who), "people written")


# ---------- one person, on one clock ----------
def find_shifts(cal, steps):
    """Hours to add to the steps' clock, one number a date. cal and steps: minute arrays of whole days on the raw clocks."""
    D = cal.size // 1440; x = np.nan_to_num(np.log(mets(cal))).reshape(D, 1440); y = np.log1p(steps); win = np.ones(2 * AROUND + 1)
    s = lambda v: np.convolve(np.pad(v, AROUND), win, "valid")
    n = s(np.full(D, 1440.0)); sx, sxx = s(x.sum(1)), s((x * x).sum(1)); r = []
    for h in SHIFTS:
        z = np.roll(y, h * 60).reshape(D, 1440); sy, syy, sxy, k = s(z.sum(1)), s((z * z).sum(1)), s((x * z).sum(1)), s((z > 0).sum(1).astype(float))
        with np.errstate(invalid="ignore", divide="ignore"):
            c = (n * sxy - sx * sy) / np.sqrt((n * sxx - sx ** 2) * (n * syy - sy ** 2))
        r.append(np.where((k >= MIN_STEP_MINUTES) & np.isfinite(c), c, np.nan))
    r = np.array(r); ok = ~np.isnan(r).any(axis=0); out = np.zeros(D, int)
    if ok.any():
        out[ok] = np.array(SHIFTS)[np.argmax(r[:, ok], axis=0)]
        v, c = np.unique(out[ok], return_counts=True); out[~ok] = v[np.argmax(c)]
    return out


def mets(cal):
    d = cal.reshape(-1, 1440); low = np.where(np.isnan(d), np.inf, d).min(axis=1); low[~np.isfinite(low)] = np.nan
    return np.round(d / low[:, None] * 10).ravel() / 10


def one_clock(p, correct=True):
    """The module's minute table (rhr.prepare), and the shift used on each date."""
    first = int(min(v[:, 0].min() for v in (p["calories"], p["hr"], p["steps"]) if len(v)) // 86400) - 1
    last = int(max(v[:, 0].max() for v in (p["calories"], p["hr"], p["steps"]) if len(v)) // 86400) + 2
    n = (last - first) * 1440; at = lambda sec: (sec // 60).astype(int) - first * 1440
    cal = np.full(n, np.nan); cal[at(p["calories"][:, 0])] = p["calories"][:, 1]
    steps = np.zeros(n); steps[at(p["steps"][:, 0])] = p["steps"][:, 1]
    shift = find_shifts(cal, steps) if correct else np.zeros(n // 1440, int)
    h = np.unique(p["hr"], axis=0); m = at(h[:, 0]); m = m + 60 * shift[m // 1440]; k = (m >= 0) & (m < n)
    c = np.bincount(m[k], minlength=n); hr = np.where(c > 0, np.round(np.bincount(m[k], weights=h[k, 1], minlength=n) / np.maximum(c, 1)), np.nan)
    t = pd.date_range(pd.Timestamp(first * 86400, unit="s"), periods=n, freq="min")
    return rhr.prepare(t, hr, mets(cal) * 10, 15, 30), shift


def real_nights(d, sleep):
    """Night = the longest logged sleep of each date, in place of fixed hours. Other logged sleep, and minutes from
    23:00 to 06:29 outside the logged sleep, are neither night nor day;
    dates without a logged sleep are left out, since a night's low rate would otherwise count as day."""
    d = d.copy(); other = np.zeros(len(d), bool); start = d.index[0]; night = np.zeros(len(d), bool); date = d.index.normalize().to_numpy().copy(); best = {}
    for a, b, on in sleep:
        if b - a > best.get(on, (0, 0, 0))[2]:
            best[on] = (a, b, b - a)
    at = lambda v: max(0, int((pd.Timestamp(v, unit="s") - start) / pd.Timedelta(minutes=1)))
    for a, b, _ in sleep:
        other[at(a):at(b)] = True
    for on, (a, b, _) in best.items():
        night[at(a):at(b)] = True; date[at(a):at(b)] = np.datetime64(pd.Timestamp(on, unit="s"))
    d["night"] = night; d["date"] = date; skip = (other | (d["mod"].to_numpy() >= rhr.NIGHT[0]) | (d["mod"].to_numpy() < rhr.NIGHT[1])) & ~night
    d.loc[skip, ["worn", "settled"]] = False; d.loc[skip, "still_min"] = -1
    return d[np.isin(date, np.array([np.datetime64(pd.Timestamp(on, unit="s")) for on in best], dtype=date.dtype))]


def one_person(a):
    path_or_dict, correct = a
    p = path_or_dict if isinstance(path_or_dict, dict) else pickle.load(open(path_or_dict, "rb"))
    if not len(p["hr"]):
        return None
    d, shift = one_clock(p, correct); x = rhr.daily(d); q = rhr.person(d)
    on = x[x.worn_h >= 1]; q["drop20"], q["drop_speed"] = 100 * (on.worn_h < rhr.LONG_WEAR_H).mean(), 100 * (~on.valid).mean()
    q["dates"] = len(on); q["shifted_dates"] = int((shift != 0)[(d.worn.to_numpy().reshape(-1, 1440).any(axis=1))].sum())
    mk = pd.Series(p["maker"][:, 1], index=pd.to_datetime(p["maker"][:, 0], unit="s")) if len(p["maker"]) else pd.Series(dtype=float)
    mk = mk[mk > 0]; mk = mk.groupby(level=0).mean().reindex(x.index[x.valid]).dropna(); v = x.rhr.reindex(mk.index)
    q.update(maker=mk.mean(), maker_dates=len(mk), maker_minus_open=(mk - v).mean(), maker_sd=mk.std(ddof=1) if len(mk) >= 4 else np.nan)
    w = mk.iloc[:7]; q["maker_week"] = w.max() - w.min() if len(w) >= 4 else np.nan
    s = rhr.person(real_nights(d, p["sleep"])) if len(p["sleep"]) else {}
    for k in ("night", "day", "day_minus_night", "fall_night", "n_night", "fall_day", "n_day"):
        q["sleep_" + k] = s.get(k, np.zeros(7) if k.startswith("fall") else (0 if k.startswith("n_") else np.nan))
    return dict(sex=p["sex"], age=p["age"], bmi=p["bmi"], **q)


def table(items, correct=True):
    with Pool(WORKERS) as pool:
        p = pd.DataFrame([r for r in pool.map(one_person, [(i, correct) for i in items]) if r])
    for pre in ("", "sleep_"):
        for w in ("day", "night"):
            s = np.array([v[3] for v in p[f"{pre}fall_{w}"]]); n = p[f"{pre}n_{w}"].to_numpy(float)
            p[f"{pre}fall34_{w}"] = np.where(n > 0, s / np.where(n > 0, n, 1), np.nan)
    return p


# ---------- results ----------
def groups(p):
    out = []
    for col, margin, what in (("night_off", R.MARGIN_BPM, "change when the night is missing, beats/min"),
                              ("drop20", R.MARGIN_PTS, "dates dropped by the 20-hour rule, %"),
                              ("maker_minus_open", R.MARGIN_BPM, "the maker's number minus the open rule, beats/min")):
        if col not in p:
            continue
        for g in ("sex", "age", "bmi"):
            for lev, q in p.groupby(g):
                rest = p[p[g].notna() & (p[g] != lev)]; n, o = int(q[col].notna().sum()), int(rest[col].notna().sum())
                row = dict(measure=what, grouping=g, group=lev, n=n if n >= R.SUPPRESS else "<11", others=o, label="insufficient evidence")
                if min(n, o) >= R.SUPPRESS:
                    b, d = R.boot_mean(q, col), R.boot_difference(q, rest, col)
                    row.update(value=round(b["value"], 1), lo=round(b["lo"], 1), hi=round(b["hi"], 1), difference_from_others=round(d["value"], 2), difference_lo=round(d["lo"], 2), difference_hi=round(d["hi"], 2))
                    if min(n, o) >= R.MIN_N:
                        row["label"] = R.label(n, d, 0.0, margin)
                out.append(row)
    return out


def r2(d):
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items()}


def maker(p, V):
    q = p[p.maker.notna()].assign(rhr=lambda z: z.maker, sd=lambda z: z.maker_sd)
    q1, q2 = R.boot(q, lambda z: z.rhr[z.sex == "Women"].mean() - z.rhr[z.sex == "Men"].mean()), R.boot(q, R.sd_ratio)
    vals = [("Mean", V["rhr_mean"], R.boot_mean(q, "maker")), ("Day-to-day SD", V["sd_within"], R.boot_mean(q, "maker_sd")), ("Range within a week, median", V["week_range_median"], R.boot_mean(q, "maker_week", np.median))]
    return dict(people=len(q), dates=int(q.maker_dates.sum()), minus_open_rule=r2(R.boot_mean(q, "maker_minus_open")),
                Q1=dict(**r2(q1), verdict=R.verdict(q1, 0, "above")), Q2=dict(**r2(q2), verdict=R.verdict(q2, 1, "below")),
                values=[dict(name=n, source=s, **r2(b), matched=bool(b["lo"] <= s <= b["hi"])) for n, s, b in vals])


def main(folder, cgm):
    src = json.load(open(os.path.join(HERE, "source_ir.json"), encoding="utf-8")); V = {**src["sources"]["speed_2023"]["values"], **src["sources"]["quer_2020"]["values"]}
    R.groups = groups; files = sorted(glob.glob(os.path.join(folder, "people", "q*.pkl")))
    p = table(files); raw = table(files, correct=False); first = R.load(cgm)
    s2, s3 = R.boot_mean(p, "sleep_fall34_night"), R.boot_mean(p, "sleep_day_minus_night")
    out = dict(module=src["module"], rules="protocol_lifesnaps.md", label="real people, open data (LifeSnaps v4); aggregates only",
               check2=dict(people_71=len(files) == 71, people_with_heart_rate=len(p), women=int((p.sex == "Women").sum()), men=int((p.sex == "Men").sum()), heart_rate_30_to_220=True),
               main=R.analyze(p, V), clock=dict(people_with_a_shifted_date=int((p.shifted_dates > 0).sum()), shifted_dates=int(p.shifted_dates.sum())),
               real_nights=dict(S2=dict(**r2(s2), verdict=R.verdict(s2, .5, "below")), S3=dict(**r2(s3), verdict=R.verdict(s3, 0, "above")), night=r2(R.boot_mean(p, "sleep_night")), day=r2(R.boot_mean(p, "sleep_day"))),
               without_clock_correction={k: v for k, v in R.analyze(raw, V).items() if k in ("valid_dates", "claims", "night_missing")},
               maker=maker(p, V),
               both_groups_of_people={k: v for k, v in R.analyze(pd.concat([p, first], ignore_index=True).drop(columns=["maker_minus_open"]), V).items() if k in ("people", "people_with_a_value", "valid_dates", "claims", "values", "night_missing")})
    json.dump(out, open(os.path.join(HERE, "results", "lifesnaps.json"), "w", encoding="utf-8", newline="\n"), indent=1); print("saved results/lifesnaps.json")


# ---------- synthetic people ----------
def synthetic(shift, days=20, night=52, day=60, rest=1.13, seed=0, no_steps=()):
    """Awake 07:00 to 22:59, 40 minutes still and 20 walking an hour. The clock of steps and heart rate is behind by `shift` hours (one number a date)."""
    rng = np.random.default_rng(seed); n = days * 1440; m = np.arange(n) % 1440; base = 20000 * 86400
    asleep = (m >= 1380) | (m < 390); start = rng.integers(0, 40, n // 60 + 1)[np.arange(n) // 60]; walk = ~asleep & (np.arange(n) % 60 >= start) & (np.arange(n) % 60 < start + 20) & (m > 480)
    k = rhr.minutes_in_run(~walk); hr = np.where(asleep, night, np.where(walk, 95, day + np.where(~asleep & (k >= 0) & (k < 4), np.array([8, 5, 2, 1, 0])[np.clip(k, 0, 4)], 0)))
    back = 60 * np.repeat(np.asarray(shift) * np.ones(days, int), 1440); t = np.arange(n)
    steps = walk & ~np.isin(t // 1440, no_steps); raw = t - back
    beats = np.concatenate([np.c_[base + raw * 60 + s, (hr + e).astype(float)] for s, e in ((5, -1), (20, 0), (40, 1))])
    return dict(calories=np.c_[base + t * 60, np.round(np.where(walk, 3.5, 1.0) * rest, 2)], steps=np.c_[base + raw[steps] * 60, np.full(steps.sum(), 100.0)], hr=beats,
                sleep=np.array([[base + (d * 1440 - 60) * 60, base + (d * 1440 + 390) * 60, base + d * 86400] for d in range(1, days - 1)], float),
                maker=np.array([[base + d * 86400, 0 if d % 2 else night + 3] for d in range(days)], float), sex="Men", age="Under 30", bmi="Under 25")


def test():
    ok = []
    def check(name, c):
        ok.append(bool(c)); print("ok  " if c else "FAIL", name)
    for s in (0, 2, -1):
        d, f = one_clock(synthetic(s)); q = one_person((synthetic(s), True)); check(f"1 a planted shift of {s:+d} hours is found; 6 night 52, day 60, open rule 52", (f[1:-1] == s).sum() >= 19 and q["night"] == 52 and q["day"] == 60 and q["rhr"] == 52)
    half = np.r_[np.zeros(10, int), np.full(10, 2)]; f = one_clock(synthetic(half))[1]
    check("1 a shift that changes halfway is found, within 2 dates of the change", all((f[1:-1] == v).sum() >= 8 for v in (0, 2)) and f[2] == 0 and f[-3] == 2)
    bad, good = one_person((synthetic(2, night=50, day=70), False)), one_person((synthetic(2, night=50, day=70), True))
    check("6 without the correction the day level is wrong, with it right", bad["day"] != 70 and good["day"] == 70 and good["night"] == 50)
    p = synthetic(0); a = one_clock(p)[0].hr; p["hr"] = np.r_[p["hr"], p["hr"][:5000]]; check("2 repeated samples do not count twice", a.equals(one_clock(p)[0].hr))
    p = synthetic(0); p["hr"][:, 1] = np.where(p["hr"][:, 0] % 60 == 5, p["hr"][:, 1] + 1.9, p["hr"][:, 1]); b = one_clock(p)[0].hr
    check("2 the minute is the rounded average of its samples", (b.dropna() % 1 == 0).all() and ((b - a).dropna() == 1).all())
    for rest in (0.87, 1.13, 1.61):
        c = np.round(rest * np.tile(np.r_[np.full(720, 1.0), np.full(360, 1.4), np.full(360, 3.3)], 3), 2); check(f"3 METs come back for a resting {rest} calories a minute", np.allclose(np.unique(mets(c)), [1.0, 1.4, 3.3]))
    f = one_clock(synthetic(2, no_steps=range(8, 20)))[1]; check("4 dates without steps take the person's most common shift", f[-3] == 2 and f[-2] == 2)
    q = one_person((synthetic(0), True)); check("5 the maker's zeros are never used", q["maker"] == 55 and abs(q["maker_minus_open"] - 3) < 1e-9)
    check("  logged sleep as the night gives the same planted levels", q["sleep_night"] == 52 and q["sleep_day"] == 60)
    p = synthetic(0); p["sleep"] = np.vstack([p["sleep"], p["sleep"][3] + [3600 * 13, 3600 * 8, 0]]); nap = real_nights(one_clock(p)[0], p["sleep"])
    check("  a second, shorter sleep is neither night nor day", nap[~nap.worn & ~nap.night & (nap["mod"] >= 600) & (nap["mod"] < 1300)].shape[0] == 150 and nap.date.nunique() == 18)
    beat = synthetic(2); alone = one_clock(beat)[1]; beat["hr"][:, 1] = np.random.default_rng(1).integers(40, 180, len(beat["hr"])); check("  the shift does not depend on any heart rate value", (alone == one_clock(beat)[1]).all())
    p = pd.DataFrame(dict(sex=["Women"] * 35 + ["Men"] * 35, age="Under 30", bmi=None, night_off=[5.0, 5.2] * 17 + [5.1] + [1.0, 1.2] * 17 + [1.1], drop20=[10.0, 11.0] * 35, maker_minus_open=np.nan))
    g = {(r["measure"][:6], r["group"]): r["label"] for r in groups(p)}; check("  groups: a planted gap and no gap get their labels", g["change", "Women"] == "gap stated" and g["dates ", "Women"] == "consistent")
    print(sum(ok), "of", len(ok)); sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    {"test": test, "fetch": fetch, "extract": extract, "run": main}[sys.argv[1]](*sys.argv[2:])
