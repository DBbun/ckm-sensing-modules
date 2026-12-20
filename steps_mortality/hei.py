"""HEI-2005 diet score per person, NHANES 2005-2006 (module 1 sensitivity analysis).

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-5).
Standards: NCI, "HEI-2005 Components & Standards for Scoring" (epi.grants.cancer.gov/hei/developing.html,
read 2026-12-20); Guenther et al., J Am Diet Assoc 2008 (PMID 18954580).
Method: simple per-person scoring. Each person's reliable recall days (DRxDRSTZ = 1) are summed, food-group
amounts come from USDA FPED 2005-2006 (per 100 g of each food) merged on food and modification code, and
each component is scored on its density per 1,000 kcal.

FPED in place of MPED (HEI-2005 was built on MPED; no MPED exists for 2005-2006):
  dark green and orange vegetables = V_DRKGR + V_REDOR_OTHER (tomatoes excluded; red vegetables other than
  tomatoes are included, a small difference); legumes = V_LEGUMES (cups) = PF_LEGUMES / 4 (oz);
  SoFAAS kcal = SOLID_FATS g x 9 + ADD_SUGARS tsp x 16 + alcohol g x 7 (all alcohol, as HEI-2005 sets no
  alcohol allowance). Saturated fat and sodium: 10 points at the best standard, 8 at the middle standard,
  0 at the worst, linear between (the NCI page confirms the three points, not the interpolation).

Run:  python -I steps_mortality/hei.py <diet_dir>   (writes <diet_dir>/hei2005_D.pkl; prints aggregates)
"""
import os
import sys

import numpy as np
import pandas as pd

FPED_COLS = {"F_TOTAL": "F_TOTAL (cup eq.)", "F_JUICE": "F_JUICE (cup eq.)", "V_TOTAL": "V_TOTAL (cup eq.)",
             "V_DRKGR": "V_DRKGR (cup eq.)", "V_REDOR_OTHER": "V_REDOR_OTHER (cup eq.)",
             "V_LEGUMES": "V_LEGUMES (cup eq.)", "G_TOTAL": "G_TOTAL (oz. eq.)", "G_WHOLE": "G_WHOLE (oz. eq.)",
             "D_TOTAL": "D_TOTAL (cup eq.)", "PF_MPS_TOTAL": "PF_MPS_TOTAL (oz. eq.)", "PF_EGGS": "PF_EGGS (oz. eq.)",
             "PF_NUTSDS": "PF_NUTSDS (oz. eq.)", "PF_SOY": "PF_SOY (oz. eq.)", "OILS": "OILS (grams)",
             "SOLID_FATS": "SOLID_FATS (grams)", "ADD_SUGARS": "ADD_SUGARS (tsp. eq.)"}
NUTR = ["KCAL", "SFAT", "SODI", "ALCO"]   # from the foods files: kcal, saturated fat g, sodium mg, alcohol g


def read_fped(path):
    import xlrd
    sh = xlrd.open_workbook(path, logfile=open(os.devnull, "w")).sheet_by_index(0)
    head = [str(h).strip() for h in sh.row_values(0)]
    df = pd.DataFrame([sh.row_values(r) for r in range(1, sh.nrows)], columns=head)
    out = pd.DataFrame({"food": df["FOODCODE"].astype(float).astype(int), "mod": df["MODCODE"].astype(float).astype(int)})
    for k, col in FPED_COLS.items():
        out[k] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
    return out


def read_xpt(d, name, cols):
    x = pd.read_sas(os.path.join(d, name + ".xpt"), format="xport")[cols]
    num = x.select_dtypes("number").columns
    x[num] = x[num].where(x[num].abs() > 1e-30, 0.0)   # SAS zeros read as ~5e-79
    return x


def foods(d, day, fped):
    p = f"DR{day}"
    x = read_xpt(d, f"{p}IFF_D", ["SEQN", f"{p}DRSTZ", f"{p}IFDCD", f"{p}MC", f"{p}IGRMS"] + [f"{p}I{n}" for n in NUTR])
    x = x[x[f"{p}DRSTZ"] == 1].rename(columns={f"{p}IFDCD": "food", f"{p}MC": "mod", f"{p}IGRMS": "grams",
                                              **{f"{p}I{n}": n for n in NUTR}})
    x["food"] = x["food"].astype(int)
    x["mod"] = x["mod"].fillna(0).astype(int)
    m = x.merge(fped, on=["food", "mod"], how="left", indicator=True)
    miss = m["_merge"] == "left_only"
    if miss.any():   # modification not listed: fall back to the unmodified food
        base = fped[fped["mod"] == 0].drop(columns="mod")
        fb = x[miss.to_numpy()].drop(columns="mod").merge(base, on="food", how="left")
        m = pd.concat([m[~miss].drop(columns="_merge"), fb], ignore_index=True)
    else:
        m = m.drop(columns="_merge")
    unmatched_g = float(m.loc[m["F_TOTAL"].isna(), "grams"].sum())
    total_g = float(m["grams"].sum())
    for k in FPED_COLS:
        m[k] = m[k].fillna(0.0) * m["grams"] / 100.0
    per = m.groupby("SEQN")[list(FPED_COLS) + NUTR].sum()
    per["days"] = 1
    return per, unmatched_g / total_g if total_g else 0.0


def adequacy(density, standard, maxpts):
    return np.clip(density / standard, 0, 1) * maxpts


def moderation(value, best, mid, worst, maxpts=10, midpts=8):
    v = np.asarray(value, float)
    s = np.where(v <= best, maxpts,
                 np.where(v <= mid, maxpts - (v - best) / (mid - best) * (maxpts - midpts),
                          np.where(v < worst, midpts - (v - mid) / (worst - mid) * midpts, 0.0)))
    return s


def score(t):
    """t: summed intakes per person (FPED groups, KCAL, SFAT g, SODI mg, ALCO g). Returns components and total."""
    k = t["KCAL"] / 1000.0
    legume_oz = t["V_LEGUMES"] * 4.0
    meat_oz = t["PF_MPS_TOTAL"] + t["PF_EGGS"] + t["PF_NUTSDS"] + t["PF_SOY"]
    need = np.maximum(2.5 * k - meat_oz, 0.0)                      # legumes go to Meat and Beans first
    leg_to_meat = np.minimum(legume_oz, need)
    leg_to_veg_cup = (legume_oz - leg_to_meat) / 4.0
    s = pd.DataFrame(index=t.index)
    s["total_fruit"] = adequacy(t["F_TOTAL"] / k, 0.8, 5)
    s["whole_fruit"] = adequacy((t["F_TOTAL"] - t["F_JUICE"]).clip(lower=0) / k, 0.4, 5)
    s["total_veg"] = adequacy((t["V_TOTAL"] + leg_to_veg_cup) / k, 1.1, 5)
    s["dark_green_orange_legumes"] = adequacy((t["V_DRKGR"] + t["V_REDOR_OTHER"] + leg_to_veg_cup) / k, 0.4, 5)
    s["total_grains"] = adequacy(t["G_TOTAL"] / k, 3.0, 5)
    s["whole_grains"] = adequacy(t["G_WHOLE"] / k, 1.5, 5)
    s["milk"] = adequacy(t["D_TOTAL"] / k, 1.3, 10)
    s["meat_beans"] = adequacy((meat_oz + leg_to_meat) / k, 2.5, 10)
    s["oils"] = adequacy(t["OILS"] / k, 12.0, 10)
    s["sat_fat"] = moderation(100 * t["SFAT"] * 9 / t["KCAL"], 7, 10, 15)
    s["sodium"] = moderation(t["SODI"] / 1000.0 / k, 0.7, 1.1, 2.0)
    sofaas_pct = 100 * (t["SOLID_FATS"] * 9 + t["ADD_SUGARS"] * 16 + t["ALCO"] * 7) / t["KCAL"]
    s["sofaas"] = np.clip((50 - sofaas_pct) / 30, 0, 1) * 20
    s["hei2005"] = s.sum(axis=1)
    return s


def run(d):
    fped = read_fped(os.path.join(d, "FPED_0506.xls"))
    p1, u1 = foods(d, 1, fped)
    p2, u2 = foods(d, 2, fped)
    tot = pd.concat([p1, p2]).groupby(level=0).sum()
    tot = tot[tot["KCAL"] > 0]
    sc = score(tot)
    sc["recall_days"] = tot["days"]
    sc.index.name = "SEQN"
    sc.reset_index().to_pickle(os.path.join(d, "hei2005_D.pkl"))
    print(f"people scored {len(sc)} (2 days: {(sc['recall_days'] == 2).sum()}); grams without an FPED match: "
          f"day 1 {100 * u1:.2f}%, day 2 {100 * u2:.2f}%")
    print("HEI-2005 unweighted mean", round(sc["hei2005"].mean(), 1), "SD", round(sc["hei2005"].std(), 1),
          "range", round(sc["hei2005"].min(), 1), "-", round(sc["hei2005"].max(), 1))
    print("component means:", {c: round(sc[c].mean(), 2) for c in sc.columns if c not in ("hei2005", "recall_days")})


def _self_test():
    """Synthetic intakes only (labeled synthetic; not evidence)."""
    z = {c: 0.0 for c in list(FPED_COLS) + NUTR}
    best = dict(z, KCAL=2000, F_TOTAL=2.0, F_JUICE=0.0, V_TOTAL=3.0, V_DRKGR=1.0, G_TOTAL=7.0, G_WHOLE=4.0,
                D_TOTAL=3.0, PF_MPS_TOTAL=6.0, OILS=30, SFAT=2000 * 0.06 / 9, SODI=1200, SOLID_FATS=10, ADD_SUGARS=5)
    worst = dict(z, KCAL=2000, SFAT=2000 * 0.20 / 9, SODI=5000, SOLID_FATS=150, ADD_SUGARS=20)
    mid = dict(best, SFAT=2000 * 0.10 / 9, SODI=2200)
    leg = dict(z, KCAL=1000, PF_MPS_TOTAL=1.5, V_LEGUMES=0.5)   # 2 oz legumes: 1 to meat, 1 (0.25 cup) to veg
    s = score(pd.DataFrame([best, worst, mid, leg]))
    assert abs(s.loc[0, "hei2005"] - 100) < 1e-6, s.loc[0]
    assert abs(s.loc[1, "hei2005"] - 0) < 1e-6, s.loc[1]
    assert abs(s.loc[2, "sat_fat"] - 8) < 1e-6 and abs(s.loc[2, "sodium"] - 8) < 1e-6
    assert abs(s.loc[3, "meat_beans"] - 10) < 1e-6 and abs(s.loc[3, "total_veg"] - 5 * 0.25 / 1.1) < 1e-6
    assert abs(moderation(12.5, 7, 10, 15) - 4) < 1e-9
    print("hei.py self-test passed (synthetic intakes)")


if __name__ == "__main__":
    _self_test()
    if len(sys.argv) > 1:
        run(sys.argv[1])
