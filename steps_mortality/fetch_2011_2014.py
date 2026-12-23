"""Download the public files of the independent check (NHANES 2011-2014) and compare each with the recorded SHA-256.

DBbun LLC, SCHARE Smart Devices. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
The list is data_manifest_2011_2014.tsv: step counts from PhysioNet (Koffman and Muschelli, CC0), the rest from CDC/NCHS.

Run:  python -I steps_mortality/fetch_2011_2014.py <data_dir>
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fetch  # noqa: E402


def main(d, manifest=os.path.join(HERE, "data_manifest_2011_2014.tsv")):
    os.makedirs(d, exist_ok=True)
    with open(manifest, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    changed = []
    for r in rows:
        dest = os.path.join(d, r["file"])
        fetch.get(r["url"], dest)
        if fetch.sha256(dest) != r["sha256"]:
            changed.append(r["file"])
    print(f"{len(rows) - len(changed)} of {len(rows)} files match the recorded SHA-256")
    if changed:
        raise SystemExit("different from the files behind the published results: " + ", ".join(changed))


if __name__ == "__main__":
    main(*sys.argv[1:])
