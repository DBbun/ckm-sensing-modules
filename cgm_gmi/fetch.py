"""Download the open CGM data module 2 needs, with SHA-256 manifests.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Both datasets are open access on PhysioNet (no credentialing):
  BIG IDEAs v1.1.3 (ODC Attribution 1.0): 16 Dexcom CSVs and Demographics.csv only (no wristband files).
  CGMacros v1.0.0 (CC BY-NC-SA 4.0): the 45 participant CSVs and bio.csv, read out of the zip with
  HTTP range requests, so the 3,499 meal photos (about 650 MB) are never transferred.
Files go to local folders outside the repository and are never committed.

Run:  python -I cgm_gmi/fetch.py <big_ideas_dir> <cgmacros_dir>
"""
import hashlib
import io
import os
import sys
import urllib.request
import zipfile

BIG = "https://physionet.org/files/big-ideas-glycemic-wearable/1.1.3/"
CGM_ZIP = "https://physionet.org/files/cgmacros/1.0.0/CGMacros_dateshifted365.zip"
UA = {"User-Agent": "python-physionet-fetch"}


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
        f.write(r.read())
    os.replace(tmp, dest)


class HttpRangeFile(io.RawIOBase):
    """Read-only, seekable view of a remote file through HTTP Range requests."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        req = urllib.request.Request(url, headers=UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as r:
            if r.headers.get("Accept-Ranges", "").lower() != "bytes":
                raise SystemExit("server does not accept range requests; stopping (full zip not downloaded)")
            self.size = int(r.headers["Content-Length"])
        self.transferred = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.size + off}[whence]
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0:
            return b""
        hdr = dict(UA, Range=f"bytes={self.pos}-{self.pos + n - 1}")
        with urllib.request.urlopen(urllib.request.Request(self.url, headers=hdr), timeout=300) as r:
            if r.status != 206:
                raise SystemExit(f"expected partial content, got HTTP {r.status}; stopping")
            b = r.read()
        self.pos += len(b)
        self.transferred += len(b)
        return b

    def readinto(self, buf):
        b = self.read(len(buf))
        buf[: len(b)] = b
        return len(b)


def safe_name(member):
    base = os.path.basename(member)
    if not base or base != member.split("/")[-1] or ".." in member or os.path.isabs(member):
        raise SystemExit(f"unexpected member name: {member}")
    return base


def fetch_big_ideas(d):
    os.makedirs(d, exist_ok=True)
    items = [(BIG + f"{i:03d}/Dexcom_{i:03d}.csv", os.path.join(d, f"Dexcom_{i:03d}.csv")) for i in range(1, 17)]
    items.append((BIG + "Demographics.csv", os.path.join(d, "Demographics.csv")))
    for url, dest in items:
        get(url, dest)
    write_manifest(d, items)
    print("BIG IDEAs:", len(items), "files,", sum(os.path.getsize(p) for _, p in items), "bytes")


def fetch_cgmacros(d):
    os.makedirs(d, exist_ok=True)
    rf = HttpRangeFile(CGM_ZIP)
    with zipfile.ZipFile(io.BufferedReader(rf, buffer_size=1 << 16)) as z:
        want = [m for m in z.namelist() if m.lower().endswith(".csv")]
        if not 40 <= len(want) <= 60:
            raise SystemExit(f"unexpected number of CSV members: {len(want)}; stopping")
        items = []
        for m in want:
            dest = os.path.join(d, safe_name(m))
            if not (os.path.exists(dest) and os.path.getsize(dest) > 0):
                with z.open(m) as src, open(dest + ".part", "wb") as out:
                    out.write(src.read())
                os.replace(dest + ".part", dest)
            items.append((CGM_ZIP + "#" + m, dest))
    write_manifest(d, items)
    print("CGMacros:", len(items), "CSV files; transferred", rf.transferred, "of", rf.size, "bytes in the zip")


def write_manifest(d, items):
    with open(os.path.join(d, "MANIFEST.tsv"), "w", encoding="utf-8") as f:
        f.write("file\tbytes\tsha256\turl\n")
        for url, dest in items:
            f.write(f"{os.path.basename(dest)}\t{os.path.getsize(dest)}\t{sha256(dest)}\t{url}\n")


if __name__ == "__main__":
    fetch_big_ideas(sys.argv[1])
    fetch_cgmacros(sys.argv[2])
