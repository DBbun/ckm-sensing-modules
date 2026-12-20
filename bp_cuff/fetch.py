"""Download the NHANES 2017-2018 public files module 3 needs, with a SHA-256 manifest.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Public CDC/NCHS files, no registration: 8 SAS transport files, about 12.3 MB in total.
Files go to a local folder outside the repository and are never committed.

Run:  python -I bp_cuff/fetch.py <nhanes_2017_dir>
"""
import hashlib
import os
import sys
import urllib.request

BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2017/DataFiles/"
FILES = ["DEMO_J", "BPX_J", "BPXO_J", "BPQ_J", "BMX_J", "DIQ_J", "GHB_J", "HUQ_J"]
UA = {"User-Agent": "python-nhanes-fetch"}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def get(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(tmp, "wb") as f:
        b = r.read()
        if b[:6] != b"HEADER":
            raise SystemExit(f"{url} is not a SAS transport file; stopping")
        f.write(b)
    os.replace(tmp, dest)


def main(d):
    os.makedirs(d, exist_ok=True)
    items = [(BASE + f + ".xpt", os.path.join(d, f + ".xpt")) for f in FILES]
    for url, dest in items:
        get(url, dest)
    with open(os.path.join(d, "MANIFEST.tsv"), "w", encoding="utf-8") as f:
        f.write("file\tbytes\tsha256\turl\n")
        for url, dest in items:
            f.write(f"{os.path.basename(dest)}\t{os.path.getsize(dest)}\t{sha256(dest)}\t{url}\n")
    print("NHANES 2017-2018:", len(items), "files,", sum(os.path.getsize(p) for _, p in items), "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
