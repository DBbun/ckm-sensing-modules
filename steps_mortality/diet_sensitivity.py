"""Module 1 sensitivity analysis: add diet quality (HEI-2005, continuous) to the model, as the source did.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Needs <pax_dir> (module 1 data, after wear.py) and <diet_dir> (after fetch_diet.py and hei.py).
HEI-2005 enters per 10 points, centered on the weighted mean; people without a reliable recall get the mean
and a missing indicator (the source used missing categories). Aggregates only.

Run:  python -I steps_mortality/diet_sensitivity.py <pax_dir> <diet_dir>
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run  # noqa: E402


def main(pax_dir, diet_dir):
    t0 = time.time()
    base, _ = run.build(pax_dir)
    hei = pd.read_pickle(os.path.join(diet_dir, "hei2005_D.pkl"))[["SEQN", "hei2005", "recall_days"]]
    base = base.merge(hei, on="SEQN", how="left")
    a = base[base["valid_ge1"] & base["mort_ok"] & (base["WTMEC2YR"] > 0)]
    w = a["WTMEC2YR"]
    has = a["hei2005"].notna()
    wmean_hei = float(np.sum(a.loc[has, "hei2005"] * w[has]) / np.sum(w[has]))
    base["hei_missing"] = base["hei2005"].isna().astype(float)
    base["hei10"] = (base["hei2005"].fillna(wmean_hei) - wmean_hei) / 10.0
    n_missing = int((~has).sum())

    run.EXTRA_CONT = []
    r0 = run.analyze(base, "2015")
    run.EXTRA_CONT = ["hei10", "hei_missing"] if n_missing >= run.MIN_LEVEL else ["hei10"]
    r1 = run.analyze(base, "2015")
    run.EXTRA_CONT = []

    hr = lambda r, v: r["hr_vs_4000"][v]
    out = dict(module="steps_mortality", analysis="sensitivity: adjusted for HEI-2005 (continuous)",
               cohort_n=r1["n"], deaths=r1["deaths"], hei_weighted_mean=round(wmean_hei, 1),
               hei_missing=n_missing if n_missing >= run.SUPPRESS or n_missing == 0 else "<11",
               hei_two_recall_days_pct=round(100 * float((a["recall_days"] == 2).mean()), 1),
               without_diet={v: hr(r0, v) for v in ("8000", "12000")},
               with_diet={v: hr(r1, v) for v in ("8000", "12000")},
               hr_per_10_hei_points=r1["extra_hr"].get("hei10"),
               c_without_diet=r0["c_with_steps"], c_with_diet=r1["c_with_steps"],
               source={"8000": src_hr("8000"), "12000": src_hr("12000")},
               note="Main analysis (censored about 2015-12-31). HEI-2005 scored from 24-hour recalls with USDA FPED "
                    "2005-2006 (see hei.py for the FPED-for-MPED substitutions). Aggregates only.",
               seconds=round(time.time() - t0, 1))
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "diet_sensitivity.json"), "w", encoding="utf-8"),
              indent=2, default=float)
    f = lambda d: f"{d['hr']:.2f} ({d['lo']:.2f}-{d['hi']:.2f})"
    L = [f"Module 1 sensitivity analysis: adjusted for diet quality (HEI-2005); {time.strftime('%Y-%m-%d')}",
         f"n={r1['n']} deaths={r1['deaths']}; HEI-2005 weighted mean {wmean_hei:.1f}; missing recall: {out['hei_missing']}; "
         f"two recall days: {out['hei_two_recall_days_pct']}%",
         f"HR 8000 vs 4000 steps/d:  without diet {f(hr(r0, '8000'))}  with diet {f(hr(r1, '8000'))}  source 0.49 (0.44-0.55)",
         f"HR 12000 vs 4000 steps/d: without diet {f(hr(r0, '12000'))}  with diet {f(hr(r1, '12000'))}  source 0.35 (0.28-0.45)",
         f"HR per 10 HEI-2005 points: {f(r1['extra_hr']['hei10'])}",
         f"C statistic with steps: without diet {r0['c_with_steps']}, with diet {r1['c_with_steps']}"]
    txt = "\n".join(L)
    open(os.path.join(HERE, "results", "diet_sensitivity.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


def src_hr(v):
    s = json.load(open(os.path.join(HERE, "source_ir.json"), encoding="utf-8"))["results"][f"hr_{v}_vs_4000"]
    return {k: s[k] for k in ("hr", "lo", "hi")}


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
