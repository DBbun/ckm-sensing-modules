"""Download the public NHANES 2005-2006 files module 1 needs, with a SHA-256 manifest.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
All files are public (CDC/NCHS). They go to a git-ignored local folder and are never committed.

Run:  python -I steps_mortality/fetch.py <data_dir>
"""
import hashlib
import os
import sys
import urllib.request
import zipfile

BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles/"
XPT = ["DEMO_D", "BMX_D", "SMQ_D", "ALQ_D", "DIQ_D", "MCQ_D", "HSQ_D", "PFQ_D"]
PAX = "PAXRAW_D.zip"
MORT = ("https://ftp.cdc.gov/pub/Health_Statistics/NCHS/datalinkage/linked_mortality/"
        "NHANES_2005_2006_MORT_2019_PUBLIC.dat")
UA = {"User-Agent": "python-nhanes-fetch"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print("have", os.path.basename(dest))
        return
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 22)
            if not b:
                break
            f.write(b)
    os.replace(tmp, dest)
    print("got ", os.path.basename(dest), os.path.getsize(dest))


def main(d):
    os.makedirs(d, exist_ok=True)
    items = [(BASE + n + ".xpt", os.path.join(d, n + ".xpt")) for n in XPT]
    items += [(BASE + PAX, os.path.join(d, PAX)), (MORT, os.path.join(d, os.path.basename(MORT)))]
    for url, dest in items:
        get(url, dest)
    xpt = os.path.join(d, "PAXRAW_D.xpt")
    if not os.path.exists(xpt):
        with zipfile.ZipFile(os.path.join(d, PAX)) as z:
            names = z.namelist()
            inner = [n for n in names if n.lower().endswith(".xpt")]
            if len(inner) != 1 or os.path.isabs(inner[0]) or ".." in inner[0]:
                raise SystemExit(f"unexpected zip contents: {names}")
            with z.open(inner[0]) as src, open(xpt + ".part", "wb") as out:
                while True:
                    b = src.read(1 << 22)
                    if not b:
                        break
                    out.write(b)
            os.replace(xpt + ".part", xpt)
        print("unzipped PAXRAW_D.xpt", os.path.getsize(xpt))
    with open(os.path.join(d, "MANIFEST.tsv"), "w", encoding="utf-8") as f:
        f.write("file\tbytes\tsha256\turl\n")
        for url, dest in items:
            f.write(f"{os.path.basename(dest)}\t{os.path.getsize(dest)}\t{sha256(dest)}\t{url}\n")
    print("manifest written")


if __name__ == "__main__":
    main(sys.argv[1])
