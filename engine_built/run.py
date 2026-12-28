"""Rerun a module that DBbun's engine built, on the public CDC files. The engine itself is not needed.

DBbun LLC. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

  python -I run.py verify                                  are the module folders as the engine wrote them? (no data needed)
  python -I run.py fetch  <module> <data_dir>              download the module's public files from the CDC and check them
  python -I run.py run    <module> <data_dir>              run the module's code; compare with its own results and with the paper
  python -I run.py choices <module>                        the method choices that the paper leaves open, and their options
  python -I run.py run    <module> <data_dir> --set <choice>=<option>      the same run with another reading of the method

Modules: activity_youth_6_19, movement_wrist_age_sex, movement_wrist_week. Needs Python 3.11 or later, numpy, pandas, scipy.
The code of a module (analyze.py) was written by a language model. The engine ran it in a closed container; this script runs it
as ordinary Python, so read it first if that matters to you.
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MODULES = ("activity_youth_6_19", "movement_wrist_age_sex", "movement_wrist_week")
YEAR = {"C": 2003, "D": 2005, "G": 2011, "H": 2013}        # the letter at the end of an NHANES file name
URL = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{file}"
MINUTES = {"SEQN": "int32", "PAXSTAT": "int8", "PAXCAL": "int8", "PAXDAY": "int8", "PAXN": "int16", "PAXHOUR": "int8", "PAXMINUT": "int8", "PAXINTEN": "int32", "PAXSTEP": "float32"}
NOT_HERE = {"activity_youth_6_19": {"cohort_source.json"}}   # holds two paragraphs of the paper word for word (copyright)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def sha(p, text=False):
    h = hashlib.sha256()
    if text:                                               # line endings do not count, so a git checkout gives the same
        h.update(Path(p).read_bytes().replace(b"\r\n", b"\n"))
        return h.hexdigest()
    with open(p, "rb") as f:
        while b := f.read(1 << 22):
            h.update(b)
    return h.hexdigest()


def files_of(module):
    """[(file name, bytes, sha256)] from the module's own list."""
    rows = (HERE / module / "data_manifest.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return [(r[0], int(r[1]), r[2]) for r in (x.split("\t") for x in rows)]


# ------------------------------------------------------------------ verify
def verify():
    bad = 0
    for m in MODULES:
        parts, folder = load(HERE / m / "module.json")["parts"], HERE / m
        have = {p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file() and p.name != "module.json" and "__pycache__" not in p.parts}
        out = NOT_HERE.get(m, set())
        faults = [f"missing: {p}" for p in parts if p not in have and p not in out] + [f"added: {p}" for p in sorted(have - set(parts))]
        faults += [f"changed: {p}" for p, h in parts.items() if p in have and sha(folder / p, Path(p).suffix not in (".png", ".pdf")) != h]
        bad += len(faults)
        print(f"{m}: {len(set(parts) & have)} parts,", "all as the engine wrote them" if not faults else faults, f"(left out on purpose: {', '.join(sorted(out))})" if out else "")
    return 1 if bad else 0


# ------------------------------------------------------------------ fetch
def fetch(module, data):
    data.mkdir(parents=True, exist_ok=True)
    todo = files_of(module)
    print(f"{len(todo)} public files, {sum(b for _, b, _ in todo) / 1e6:,.0f} MB, from wwwn.cdc.gov into {data}")
    changed = []
    for name, size, want in todo:
        to = data / name
        if not to.exists():
            url, part = URL.format(year=YEAR[Path(name).stem[-1]], file=name), data / (name + ".part")
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "python-nhanes-fetch"}), timeout=300) as r, open(part, "wb") as f:
                while b := r.read(1 << 20):
                    f.write(b)
            part.replace(to)
        same = sha(to) == want
        changed += [] if same else [name]
        print(f"  {name}: {'same file as in the released run' if same else 'NOT the file of the released run'}", flush=True)
    if changed:
        print("The CDC may have changed these files, or a download broke off (delete the file and try again):", ", ".join(changed))
    return 1 if changed else 0


# ------------------------------------------------------------------ run
def numbers(df):
    """Codes that a SAS file stores as text ("1", "2", blank) come back as bytes: give them as numbers, blank as missing."""
    import numpy as np
    import pandas as pd
    for c in df.columns:
        if df[c].dtype == object:
            t = df[c].map(lambda v: v.decode("latin-1").strip() if isinstance(v, bytes) else v)
            full = [v for v in t.unique() if v != "" and v == v and v is not None]
            if full and all(isinstance(v, str) and v.isdigit() and len(v) < 10 for v in full):
                df[c] = pd.to_numeric(t.replace("", np.nan))
    return df


def minutes(data, stem):
    """A minute-by-minute file (2.5 to 3 GB unpacked) in small whole-number types. The same rows and values; kept as .pkl for the next run."""
    import pandas as pd
    small = data / f"{stem}.pkl"
    if small.exists():
        return pd.read_pickle(small)
    big = data / f"{stem}.xpt"
    made = not big.exists()
    if made:
        with zipfile.ZipFile(data / f"{stem}.zip") as z:
            inside = [n for n in z.namelist() if n.lower().endswith(".xpt")]
            if len(inside) != 1:
                raise SystemExit(f"{stem}.zip does not hold one .xpt file")
            with z.open(inside[0]) as a, open(big, "wb") as b:
                while x := a.read(1 << 22):
                    b.write(x)
    parts = []
    with pd.read_sas(big, format="xport", chunksize=4_000_000) as rd:
        for c in rd:
            types = {k: t for k, t in MINUTES.items() if k in c.columns}
            if c[[k for k in types if types[k] != "float32"]].isna().any().any():
                raise SystemExit(f"{stem}: a value is missing where none was")
            parts.append(c[list(types)].round(0).astype(types))
    df = pd.concat(parts, ignore_index=True)
    df.to_pickle(small)
    if made:
        big.unlink()                                       # the .zip and the small copy are enough
    return df


def tables_of(module, data):
    import pandas as pd
    out = {}
    for name, _, _ in files_of(module):
        stem = Path(name).stem
        if not (data / name).exists():
            raise SystemExit(f"{name} is not in {data}; first: python -I run.py fetch {module} {data}")
        if stem.startswith("PAXRAW"):
            out[stem] = minutes(data, stem)
            continue
        df = pd.read_sas(data / name, format="xport")
        n = df.select_dtypes("number").columns
        df[n] = df[n].mask(df[n].abs() < 1e-10, 0.0)       # zeros of a SAS transport file come back as about 5e-79
        out[stem] = numbers(df)
    return out


def run(module, data, changes):
    import numpy as np
    import toolkit
    folder, t0 = HERE / module, time.time()
    choices = {c["id"]: c for c in load(folder / "open_choices.json")["open_choices"]}
    use = {k: c["default"] for k, c in choices.items()}
    for x in changes:
        k, _, v = x.partition("=")
        if k not in choices or v not in [o["value"] for o in choices[k]["options"]]:
            raise SystemExit(f"unknown choice or option: {x}; see: python -I run.py choices {module}")
        use[k] = v
    tables = tables_of(module, data)
    ns = {"__name__": "module"}
    exec(compile((folder / "analyze.py").read_text(encoding="utf-8"), str(folder / "analyze.py"), "exec"), ns)
    f = ns["analyze"]
    try:
        res = f(tables, toolkit, use) if f.__code__.co_argcount > 2 else f(tables, toolkit)
    except Exception as e:  # noqa: BLE001
        raise SystemExit(f"the module's code stopped: {type(e).__name__}: {e}")
    plain = lambda v: None if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)) else float(v)  # noqa: E731
    res = {i: {k: plain(r.get(k)) for k in ("value", "ci_low", "ci_high", "n")} for i, r in res.items()}
    old = load(folder / "results" / "reproduction.json")
    far = [i for i in old if any((plain(old[i].get(k)) is None) != (res.get(i, {}).get(k) is None) or (old[i].get(k) is not None and abs(old[i][k] - res[i][k]) > 1e-6 * max(1, abs(old[i][k]))) for k in ("value", "ci_low", "ci_high", "n"))]
    agree = []
    print(f"{'result':<44}{'published (95% CI)':>32}{'this run (95% CI)':>32}{'people':>8}")
    for e in load(folder / "results" / "check3.json")["estimates"]:
        r, (lo, hi) = res.get(e["id"]), e["source_ci"]
        ok = bool(r) and None not in (r["value"], r["ci_low"], r["ci_high"], lo, hi) and lo <= r["value"] <= hi and r["ci_low"] <= e["source"] <= r["ci_high"]
        agree.append(ok)
        d = 0 if abs(e["source"]) >= 1000 else 1
        now = f"{r['value']:,.{d}f} ({r['ci_low']:,.{d}f} to {r['ci_high']:,.{d}f})" if r and None not in (r["value"], r["ci_low"], r["ci_high"]) else "none"
        print(f"{e['id']:<44}{e['source']:>14,.{d}f} ({lo:,.{d}f} to {hi:,.{d}f})".ljust(76) + f"{now:>32}{int(r['n']) if r and r['n'] is not None else '':>8}{'' if ok else '   differs'}")
    print(f"\n{sum(agree)} of {len(agree)} published values agree: each value lies inside the other's 95% interval.")
    if changes:
        print("Run with", ", ".join(changes), "instead of the released run's reading of the method.")
    print(f"{len(old) - len(far)} of {len(old)} results are the same as in the released run. {time.time() - t0:.0f} seconds.")
    return 1 if far and not changes else 0


def show_choices(module):
    for c in load(HERE / module / "open_choices.json")["open_choices"]:
        print(f"\n{c['id']}: {c['question']}")
        for o in c["options"]:
            print(f"  {o['value']}{'   (used)' if o['value'] == c['default'] else ''}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["verify", "fetch", "run", "choices"])
    ap.add_argument("module", nargs="?", choices=MODULES)
    ap.add_argument("data", nargs="?", type=Path)
    ap.add_argument("--set", action="append", default=[], metavar="CHOICE=OPTION")
    a = ap.parse_args()
    if a.what == "verify":
        return verify()
    if a.module is None or (a.data is None and a.what != "choices"):
        ap.error("a module is needed, and for fetch and run also a data folder")
    return fetch(a.module, a.data) if a.what == "fetch" else run(a.module, a.data, a.set) if a.what == "run" else show_choices(a.module) or 0


if __name__ == "__main__":
    sys.exit(main())
