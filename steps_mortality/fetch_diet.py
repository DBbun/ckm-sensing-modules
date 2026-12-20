"""Download the public files for the HEI-2005 diet score (module 1 sensitivity analysis), with a SHA-256 manifest.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
NHANES 2005-2006 dietary recall files (CDC/NCHS) and USDA Food Patterns Equivalents (FPED) 2005-2006
per 100 g of each food. The per-person FPED files ship only as self-extracting .exe archives, so they are
not used; food-level equivalents are merged with the individual foods files instead.
Files go to a local folder outside the repository and are never committed.

Run:  python -I steps_mortality/fetch_diet.py <diet_dir>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch import get, sha256  # noqa: E402  (module 1's downloader)

BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2005/DataFiles/"
XPT = ["DR1TOT_D", "DR2TOT_D", "DR1IFF_D", "DR2IFF_D"]
FPED = "https://www.ars.usda.gov/ARSUserFiles/80400530/apps/FPED_0506.xls"


def main(d):
    os.makedirs(d, exist_ok=True)
    items = [(BASE + n + ".xpt", os.path.join(d, n + ".xpt")) for n in XPT]
    items.append((FPED, os.path.join(d, "FPED_0506.xls")))
    for url, dest in items:
        get(url, dest)
    with open(os.path.join(d, "MANIFEST.tsv"), "w", encoding="utf-8") as f:
        f.write("file\tbytes\tsha256\turl\n")
        for url, dest in items:
            f.write(f"{os.path.basename(dest)}\t{os.path.getsize(dest)}\t{sha256(dest)}\t{url}\n")
    print("manifest written")


if __name__ == "__main__":
    main(sys.argv[1])
