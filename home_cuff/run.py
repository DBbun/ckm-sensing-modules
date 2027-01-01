"""Module 8 on real open data: the checks of the entry's release rule for the home cuff study of Lucinde et al., 2026 (PMID 42994443).

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Rules: complete_module_protocol.md, written before this code. The analysis itself is ../open_cuffs/open_cuffs.py, part A, unchanged.
These are the paper's own data: a match shows that the code does what the paper did, not that it holds for other people.
Aggregates only; no count that stands for 1 to 10 people is printed or saved.
Run: python -I home_cuff/run.py <home_bp_dir>        writes results/real.json and inputs.json
"""
import json
import os
import sys

import numpy as np
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "open_cuffs")]
import home_cuff         # noqa: E402
import open_cuffs as oc  # noqa: E402

SITES = ("Kenya", "The Gambia")
WAYS = ((10, 5), (20, 7))                         # daytime and night readings a valid monitor needs: the authors' code (main), the paper's text
# Printed values not looked at in ../open_cuffs: Table 1 (days, number of readings) and the text on the 24-hour average
NEW = {"Kenya": dict(days=(4, 13, 22, 59, 598), readings=(15, 14, 16), high_24h=213, found_24h=178), "The Gambia": dict(days=(35, 88, 101, 136, 223), readings=(13, 10, 14), high_24h=211, found_24h=150)}


# Appendix 2 of the paper (section 10 of the rules): value, lower, upper, as printed, not standardized for age
S3 = {"Kenya": {"men": dict(high=(37.0, 31.0, 43.5), sens=(84.3, 75.0, 91.1), spec=(71.5, 63.6, 78.6), ppv=(63.6, 54.2, 72.2), npv=(88.5, 81.5, 93.6), auroc=(77.9, 72.7, 83.1)),
                "women": dict(high=(21.0, 17.0, 25.1), sens=(87.5, 77.3, 85.5), spec=(81.7, 77.3, 85.5), ppv=(56.0, 47.7, 64.1), npv=(96.1, 93.3, 98.0), auroc=(84.6, 80.7, 88.5))},
      "The Gambia": {"men": dict(high=(29.0, 24.0, 35.8), sens=(73.9, 61.9, 83.7), spec=(81.2, 74.4, 86.9), ppv=(62.2, 50.8, 72.7), npv=(88.2, 81.9, 92.8), auroc=(77.6, 71.5, 83.6)),
                     "women": dict(high=(31.0, 26.0, 36.1), sens=(73.1, 63.8, 81.2), spec=(80.9, 75.4, 85.7), ppv=(63.2, 54.1, 71.6), npv=(87.1, 81.9, 91.2), auroc=(77.0, 72.2, 81.9))}}
S3_AGE_STANDARDIZED = {"Kenya": {"men": (77.4, 71.6, 83.2), "women": (85.6, 81.3, 89.8)}, "The Gambia": {"men": (75.6, 70.1, 81.0), "women": (77.0, 70.5, 83.4)}}
S67 = {"Kenya": dict(s=(120, 18), d=(73, 10), high_mon=(30.5, 27.1, 34.0), neither=(56.5, 52.7, 60.1), home_only=(12.9, 10.6, 15.6), mon_only=(5.0, 3.6, 6.9), both=(25.6, 22.5, 29.0), sens=(83.6, 77.9, 88.3), spec=(81.4, 77.6, 84.7),
                     ppv=(66.4, 60.4, 72.0), npv=(91.8, 88.8, 94.2), auroc=(82.5, 79.4, 85.5), lrp=(4.48, 3.69, 5.45), lrn=(0.20, 0.15, 0.27), dor=(22.2, 14.5, 34.0)),
       "The Gambia": dict(s=(122, 18), d=(75, 9), high_mon=(36.4, 32.5, 40.4), neither=(54.0, 50.0, 58.0), home_only=(9.8, 7.6, 12.5), mon_only=(10.5, 8.2, 13.2), both=(25.7, 22.3, 29.4), sens=(71.1, 64.5, 77.1), spec=(84.7, 80.6, 88.2),
                          ppv=(72.5, 65.8, 78.4), npv=(83.8, 79.7, 87.4), auroc=(77.9, 74.3, 81.5), lrp=(4.64, 3.6, 5.98), lrn=(0.34, 0.28, 0.42), dor=(13.6, 9.02, 20.5))}
AGES = ("30-39", "40-49", "50-59", "60-69", "70 or older")
S45 = {"Kenya": dict(sens=((46.7, 21.3, 73.4), (87.1, 70.2, 96.4), (86.5, 71.2, 95.5), (86.4, 72.6, 94.8), (94.8, 85.6, 98.9)), spec=((87.6, 80.4, 92.9), (89.5, 82.0, 94.7), (82.2, 73.3, 89.1), (70.1, 60.0, 79.0), (58.6, 47.6, 69.1)),
                     auroc=((67.1, 53.7, 80.5), (88.3, 81.6, 95.0), (84.3, 77.6, 91.1), (78.2, 71.4, 85.1), (76.7, 70.8, 82.7))),
       "The Gambia": dict(sens=((58.3, 36.6, 77.9), (40.9, 20.7, 63.6), (79.5, 63.5, 90.7), (78.9, 62.7, 90.4), (85.2, 72.9, 93.4)), spec=((89.4, 81.9, 94.6), (84.0, 75.3, 90.6), (83.3, 73.2, 90.8), (72.6, 60.9, 82.4), (66.7, 52.1, 79.2)),
                          auroc=((73.9, 63.4, 84.4), (62.5, 51.3, 73.6), (81.4, 73.8, 89.1), (75.8, 67.4, 84.1), (75.9, 67.8, 84.0)))}


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


def dump(o, *p):
    os.makedirs(os.path.dirname(os.path.join(HERE, *p)), exist_ok=True)
    with open(os.path.join(HERE, *p), "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, indent=1, default=lambda v: v.item())
        f.write("\n")


def saved_home():
    d = load("..", "open_cuffs", "results", "home.json")
    return list(d.values())


def same(a, b):
    """Equal, numbers to 9 digits."""
    if isinstance(a, dict):
        return isinstance(b, dict) and a.keys() == b.keys() and all(same(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return isinstance(b, list) and len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return bool(np.isclose(a, b, rtol=1e-9, atol=1e-12)) if isinstance(a, float) and isinstance(b, float) else a == b


# ------------------------------------------------------------------ scoring by the entry's rule (check 3)
def row(what, here, paper, ci=None, pci=None, within=None, site="", kind="check 3"):
    """With intervals: each value inside the other's. Without: within 5%, or within an absolute distance."""
    if ci is not None:
        ok = pci[0] <= here <= pci[1] and ci[0] <= paper <= ci[1]
    else:
        ok = abs(here - paper) <= (abs(paper) * 0.05 if within is None else within) + 1e-9
    r = dict(country=site, value=what, kind=kind, here=round(float(here), 3), paper=paper, matched=bool(ok))
    return r if ci is None else {**r, "here_95ci": [round(float(v), 3) for v in ci], "paper_95ci": list(pci)}


def count(rows):
    return {k: dict(matched=sum(r["matched"] for r in rows if r["kind"] == k), of=sum(r["kind"] == k for r in rows)) for k in dict.fromkeys(r["kind"] for r in rows)}


def accuracy(H, M):
    """Shares in %, with exact intervals; AUROC of one cut-off with its standard error."""
    f = lambda a, b: oc.exact(int((a & b).sum()), int(b.sum()))                                     # noqa: E731
    e = dict(sens=f(H, M), spec=f(~H, ~M), ppv=f(M, H), npv=f(~M, ~H))
    se, sp, n1, n0 = e["sens"][0] / 100, e["spec"][0] / 100, int(M.sum()), int((~M).sum())
    s = 50 * np.sqrt(se * (1 - se) / (n1 - 1) + sp * (1 - sp) / (n0 - 1))
    e["auroc"] = [50 * (se + sp), 50 * (se + sp) - 1.959964 * s, 50 * (se + sp) + 1.959964 * s]
    ex = lambda v, t: [v, v * np.exp(-1.959964 * t), v * np.exp(1.959964 * t)]                       # noqa: E731
    e["lrp"] = ex(se / (1 - sp), np.sqrt((1 - se) / (se * n1) + sp / ((1 - sp) * n0)))
    e["lrn"] = ex((1 - se) / sp, np.sqrt(se / ((1 - se) * n1) + (1 - sp) / (sp * n0)))
    e["dor"] = ex((se / (1 - se)) / ((1 - sp) / sp), np.sqrt(1 / (se * n1) + 1 / ((1 - se) * n1) + 1 / (sp * n0) + 1 / ((1 - sp) * n0)))
    return e, s


PRINTED_CI = {"Kenya": dict(lrp=(3.38, 4.81), lrn=(0.13, 0.26), dor=(14.2, 35.8)), "The Gambia": dict(lrp=(3.11, 4.82), lrn=(0.26, 0.42), dor=(7.8, 17.9))}
WORDS = dict(sens="sensitivity, %", spec="specificity, %", ppv="positive predictive value, %", npv="negative predictive value, %", auroc="AUROC, %", lrp="likelihood ratio, positive", lrn="likelihood ratio, negative", dor="diagnostic odds ratio",
             high_home="high at home, %", high_mon="high on the daytime monitor, %", neither="high on neither, %", home_only="high at home only, %", mon_only="high on the monitor only, %", both="high on both, %")


def check3(v):
    """v: valid people with the two columns not used before (home_n, high_24h)."""
    rows = []
    for site in SITES:
        p, x, q = oc.PAPER[site], v[v["site"] == site], NEW[site]
        H, M, n = oc.high(x["hs"], x["hd"]), oc.high(x["ms"], x["md"]), len(x)
        add = lambda *a, **k: rows.append(row(*a, site=site, **k))                                  # noqa: E731
        d = x["ms"] - x["hs"]
        h = stats.t.ppf(.975, n - 1) * d.std() / np.sqrt(n)
        add("monitor minus home, systolic, mm Hg", d.mean(), p["bias"][0], ci=(d.mean() - h, d.mean() + h), pci=p["bias"][1:])
        for k, s in dict(high_home=H, high_mon=M, neither=~H & ~M, home_only=H & ~M, mon_only=~H & M, both=H & M).items():
            e = oc.exact(int(s.sum()), n)
            add(WORDS[k], e[0], p[k][1], ci=e[1:], pci=p[k][2:])
        for k, e in accuracy(H, M)[0].items():
            a = p[k] if k not in PRINTED_CI[site] else (p[k], *PRINTED_CI[site][k])
            add(WORDS[k], e[0], a[0], ci=e[1:], pci=a[1:])
        add("people", n, p["n"])
        add("men", int((~x["female"]).sum()), p["male"])
        for k, w in dict(hs="home systolic", ms="monitor systolic", hd="home diastolic", md="monitor diastolic").items():
            add(f"{w}, average", x[k].mean(), p[k][0])
            add(f"{w}, standard deviation", x[k].std(), p[k][1])
        for k, w, t in ((-1.959964, "lower", p["loa"][0]), (1.959964, "upper", p["loa"][1])):
            add(f"limit of agreement, {w}, mm Hg", d.mean() + k * d.std(), t)
        for a, b, w, t in (("ms", "hs", "systolic", p["r"][0]), ("md", "hd", "diastolic", p["r"][1])):
            add(f"correlation of difference and mean, {w}", np.corrcoef(x[a] - x[b], x[a] + x[b])[0, 1], t, within=0.02)
        days = np.clip(np.floor(x["home_n"] / 2), 3, 7)
        for k, t in zip(range(3, 8), q["days"]):
            add(f"people who measured on {k} days", int((days == k).sum()), t, kind="check 3, new")
        for w, o, t in zip(("median", "lower quartile", "upper quartile"), np.percentile(x["home_n"], [50, 25, 75]), q["readings"]):
            add(f"number of home readings, {w}", o, t, kind="check 3, new")
        add("people with a high 24-hour average (130/80)", int(x["high_24h"].sum()), q["high_24h"], kind="check 3, new")
        add("of them, found by the home cuff", int((x["high_24h"] & H).sum()), q["found_24h"], kind="check 3, new")
    for r in rows:                                          # the paper prints these small counts; DBbun's own are not shown
        if r["value"].startswith("people who measured on") and 0 < r["here"] < oc.SUPPRESS:
            r["here"] = "under 11"
    return rows


def appendix(v):
    """Check 3 for the values of appendix 2, a count of its own. v: valid people with the 24-hour averages."""
    rows = []
    for site in SITES:
        x = v[v["site"] == site]
        H, M, D, f = oc.high(x["hs"], x["hd"]), oc.high(x["ms"], x["md"]), x["high_24h"], x["female"]
        add = lambda *a, **k: rows.append(row(*a, site=site, kind="appendix", **k))                  # noqa: E731
        for nm, k in (("men", ~f), ("women", f)):
            e = dict(accuracy(H[k], M[k])[0], high=oc.exact(int(M[k].sum()), int(k.sum())))
            for q, t in S3[site][nm].items():
                add(f"{nm}: {WORDS['high_mon' if q == 'high' else q]}", e[q][0], t[0], ci=e[q][1:], pci=t[1:])
        t, n = S67[site], len(x)
        for c, k, w in (("sbp_24h", "s", "systolic"), ("dbp_24h", "d", "diastolic")):
            add(f"24-hour {w}, average", x[c].mean(), t[k][0])
            add(f"24-hour {w}, standard deviation", x[c].std(), t[k][1])
        e = accuracy(H, D)[0] | {k: oc.exact(int(s.sum()), n) for k, s in dict(high_mon=D, neither=~H & ~D, home_only=H & ~D, mon_only=~H & D, both=H & D).items()}
        for k in [k for k in t if k not in "sd"]:
            add(f"24 hours: {WORDS[k].replace('the daytime monitor', 'the 24-hour monitor')}", e[k][0], t[k][0], ci=e[k][1:], pci=t[k][1:])
    for r in rows:
        if r["value"] == "24-hour diastolic, standard deviation" and not r["matched"]:
            r["cause"] = "likely rounding: the paper prints whole numbers, and a difference of half a unit is more than 5% here"
        if "paper_95ci" in r and not r["paper_95ci"][0] <= r["paper"] <= r["paper_95ci"][1]:
            r["cause"] = "misprint in the appendix: the printed value lies outside its own printed interval"
    return rows


def by_age():
    """The same sentence covers age. From print only: is there any difference between the five age groups? (Cochran's Q)"""
    out = []
    for site in SITES:
        for k, v in S45[site].items():
            x, s = np.array([q[0] for q in v]), np.array([(q[2] - q[1]) / 3.919928 for q in v])
            w = 1 / s ** 2
            Q = float((w * (x - (w * x).sum() / w.sum()) ** 2).sum())
            out.append(dict(country=site, value=WORDS[k], printed=dict(zip(AGES, x.tolist())), Q=round(Q, 2), p=round(float(stats.chi2.sf(Q, 4)), 5), differs=bool(stats.chi2.sf(Q, 4) < .05)))
    return out


def printed_by_sex(site, t):
    """Women minus men, AUROC, from the printed intervals."""
    w, m = t[site]["women"], t[site]["men"]
    se = np.hypot(w[2] - w[1], m[2] - m[1]) / 3.919928
    return [round(float(v), 1) for v in (w[0] - m[0], w[0] - m[0] - 1.959964 * se, w[0] - m[0] + 1.959964 * se)]


# ------------------------------------------------------------------ check 4
def outcome(lo, hi, at):
    return "holds" if lo > at else "contradicted" if hi < at else "unclear"


def check4(v, S):
    """Every claim in every country it covers. S: the saved results of ../open_cuffs."""
    rows = []

    def add(claim, words, site, est, at=None, printed=None):
        """at: the level the interval must lie above; None: a claim of no difference. printed: the paper's own interval, turned to the claim's side."""
        est = [round(float(k), 4) for k in est]
        out = ("holds" if est[1] <= 0 <= est[2] else "contradicted") if at is None else outcome(est[1], est[2], at)
        clear = None if at is None or printed is None else bool(printed[0] > at)
        rows.append(dict(claim=claim, in_words=words, country=site, value=est, must_lie_above=at, outcome=out, clear_in_the_papers_own_interval=clear, papers_interval=printed, fault=bool(out == "contradicted" or (out == "unclear" and clear))))
    c = S["claims"]
    t = lambda m: [m["est"], m["lo"], m["hi"]]                                                     # noqa: E731
    K, G = (oc.PAPER[s] for s in SITES)
    add("a", "systolic pressure is higher at home, mm Hg", "Kenya", t(c["a"]["value"]), 0, [-K["bias"][2], -K["bias"][1]])
    add("b", "no systolic difference observed, mm Hg", "The Gambia", t(c["b"]["value"]))
    acc, sex = {}, {}
    for s in SITES:
        x = v[v["site"] == s]
        add("c", "high overestimated and low underestimated, systolic (correlation)", s, c[f"c {s}"]["value"], 0)
        add("c", "high overestimated and low underestimated, diastolic (correlation)", s, oc.fisher(np.corrcoef(x["hd"] - x["md"], x["hd"] + x["md"])[0, 1], len(x)), 0)
        add("d", "share of people with high daytime pressure who are found, %", s, c[f"d {s}"]["value"], 70, list(oc.PAPER[s]["sens"][1:]))
        H, M, f = oc.high(x["hs"], x["hd"]), oc.high(x["ms"], x["md"]), x["female"]
        acc[s] = accuracy(H, M)[0]["auroc"]
        (w, sw), (m, sm) = (accuracy(H[k], M[k]) for k in (f, ~f))
        sex[s] = {nm: dict(auroc=q["auroc"], sensitivity=q["sens"], specificity=q["spec"]) for nm, q in (("women", w), ("men", m))}
        diff, se = w["auroc"][0] - m["auroc"][0], np.hypot(sw, sm)
        add("e", "AUROC the same in women and men, points (women minus men)", s, [diff, diff - 1.959964 * se, diff + 1.959964 * se])
        p = printed_by_sex(s, {s: {nm: q["auroc"] for nm, q in S3[s].items()}})
        e = rows[-1]
        e.update(papers_interval=p, papers_age_standardized=printed_by_sex(s, S3_AGE_STANDARDIZED), contradicted_in_print=bool(not p[1] <= 0 <= p[2]))
        e["fault"] = e["outcome"] == "contradicted" and not e["contradicted_in_print"]                # section 10: the sentence is wider than the paper's own numbers
        add("f", "AUROC, %", s, acc[s], 75, list(oc.PAPER[s]["auroc"][1:]))
    g = S["groups"]["Kenya, against The Gambia"]["sensitivity"]
    se = np.hypot(K["sens"][2] - K["sens"][1], G["sens"][2] - G["sens"][1]) / 3.92
    p = K["sens"][0] - G["sens"][0]
    add("g", "share found, Kenya minus The Gambia, points", "both", t(g), 0, [round(p - 1.959964 * se, 1), round(p + 1.959964 * se, 1)])
    good = sum(r["outcome"] == "holds" for r in rows)
    weak = [f"{r['claim']}, {r['country']}: the paper's own interval does not support the sentence clearly" for r in rows if r["clear_in_the_papers_own_interval"] is False]
    wider = [f"{r['claim']}, {r['country']}: the paper's own printed numbers contradict the sentence" for r in rows if r.get("contradicted_in_print")]
    return dict(first_result=dict(result="fail", date="2027-01-01", why="claim e is contradicted in Kenya; the appendix had not been read (sections 9 and 10 of the rules)"), wider_than_the_papers_numbers=wider, by_age_from_print_only=by_age(),
                result="pass" if good >= 3 and not any(r["fault"] for r in rows) else "fail", holds=good, of=len(rows), claims=rows, by_sex=sex, not_clear_in_the_paper_itself=weak,
                stricter_reading_of_e=dict(where="../open_cuffs/protocol.md", rule="every difference by sex must lie inside 5 points", outcome=c["e"]["outcome"]),
                set_aside=["accuracy by age: the published file holds no age (read from print only, by_age_from_print_only)", "the home cuff identifies almost as many people as the monitor: no number to test", "results are similar with the 24-hour average as reference: no number to test"])


def sex_by_country(v):
    """Exploratory, section 12 of the rules: home minus monitor in women and men within each country, mm Hg. Blocks and labels nothing."""
    out = {"about": "asked after the results were known; no rule was set in advance"}
    ci = lambda d, s: [round(float(k), 1) for k in (d, d - 1.959964 * s, d + 1.959964 * s)]          # noqa: E731
    for w, a, b in (("systolic", "hs", "ms"), ("diastolic", "hd", "md")):
        o, diff = {}, {}
        for s in SITES:
            q = {nm: (v[a] - v[b])[(v["site"] == s) & (v["female"] == f)] for nm, f in (("women", True), ("men", False))}
            m = {nm: (x.mean(), x.std() / np.sqrt(len(x))) for nm, x in q.items()}
            diff[s] = (m["women"][0] - m["men"][0], np.hypot(m["women"][1], m["men"][1]))
            o[s] = {**{nm: dict(n=len(q[nm]), value=ci(*m[nm])) for nm in m}, "women minus men": ci(*diff[s])}
        (k, sk), (g, sg) = (diff[s] for s in SITES)
        out[w] = {**o, "does the difference by sex differ between the countries": ci(k - g, np.hypot(sk, sg))}
    return out


# ------------------------------------------------------------------ inputs for the synthetic people
def measure(v, r):
    """Aggregates the paper does not report. r: the raw columns of the same people."""
    out = {"about": "Aggregates measured by DBbun in the open file (doi:10.7910/DVN/5EEUGH) because the paper does not report them. No count under 30 people."}
    X = np.column_stack([np.log(v["hs"]), v["hd"], np.log(v["ms"]), v["md"]])
    out["correlations"] = {"order": ["home systolic (log)", "home diastolic", "monitor systolic (log)", "monitor diastolic"]}
    for s in SITES:
        k = (v["site"] == s).to_numpy()
        assert k.sum() >= 30
        out["correlations"][s] = np.round(np.corrcoef(X[k].T), 3).tolist()
    k = (r["overall_awake_sbp"].notna() & r["overall_asleep_sbp"].notna() & (r["overall_readings_awake"] >= 3) & (r["overall_readings_asleep"] >= 3)).to_numpy()
    q, site = r[k], v["site"][k]
    assert k.sum() >= 30
    d = {c: (q[f"overall_awake_{c}"] - q[f"overall_asleep_{c}"]) for c in ("sbp", "dbp")}
    share = (1 / (q["overall_readings_awake"] - 1) + 1 / (q["overall_readings_asleep"] - 1)).mean()       # the first day is not in the averages
    c = {n: x - x.groupby(site).transform("mean") for n, x in d.items()}
    out["between_sessions"] = dict(people=int(k.sum()), note="from morning minus evening averages of one person; at most, because a lasting difference between morning and evening counts as chance",
                                   sd_systolic=round(float(np.sqrt(c["sbp"].var() / share)), 2), sd_diastolic=round(float(np.sqrt(c["dbp"].var() / share)), 2), correlation=round(float(np.corrcoef(c["sbp"], c["dbp"])[0, 1]), 3),
                                   morning_minus_evening={s: [round(float(x[site == s].mean()), 2) for x in d.values()] for s in SITES})
    return out


def main(folder):
    raw = oc.raw_home(folder)
    d = oc.read_home(folder, *WAYS[0])
    one, two = (oc.home(oc.read_home(folder, *w)) if i == 0 else oc.home(oc.read_home(folder, *w), stop=False) for i, w in enumerate(WAYS))
    now = json.loads(json.dumps(oc.tidy(one), default=lambda v: v.item()))
    S, S2 = saved_home()
    first = same(now, S) and oc.labels(oc.tidy(two)) == S2["labels"]
    k = d["valid"].to_numpy()
    v, r = d[k].reset_index(drop=True), raw[k].reset_index(drop=True)
    v["home_n"], v["high_24h"] = r["overall_home_readings"], (r["sbp_24h"] >= 130) | (r["dbp_24h"] >= 80)
    c2 = {"home averages possible": bool(home_cuff.possible(v["hs"], v["hd"]).all()), "monitor averages possible": bool(home_cuff.possible(v["ms"], v["md"]).all()),
          "at least 6 home readings": bool((v["home_n"] >= 6).all()), "each person once": bool(r["study_id_anon"].is_unique)}
    v["sbp_24h"], v["dbp_24h"] = r["sbp_24h"], r["dbp_24h"]
    rows, c4, more = check3(v), check4(v, S), appendix(v)
    o = dict(data="Harvard Dataverse, doi:10.7910/DVN/5EEUGH; Lucinde et al., 2026 (PMID 42994443)", evidence="reproduction only: the paper's own data, rural Kenya and The Gambia, people trained by community health workers; not US homes",
             people=len(v), check1=dict(result="pass" if first else "fail", what="the code runs, and every number of ../open_cuffs/results/home.json comes out the same"),
             check2=dict(result="pass" if all(c2.values()) else "fail", parts=c2), check3=dict(counts=count(rows), all=dict(matched=sum(q["matched"] for q in rows), of=len(rows)), values=rows, appendix=dict(**count(more)["appendix"], values=more)), check4=c4,
             exploratory_sex_by_country=sex_by_country(v), check5=dict(labels=S["main_labels"], all_looked_at_together=S["main_labels_all_together"], from_="../open_cuffs/results/home.json"))
    dump(o, "results", "real.json")
    dump(measure(v, r), "inputs.json")
    print("check 1:", o["check1"]["result"], "| check 2:", o["check2"]["result"], "| check 3:", o["check3"]["counts"], "| check 4:", c4["result"], f"{c4['holds']} of {c4['of']}", "| check 5:", o["check5"]["labels"])
    print("appendix:", count(more))
    for q in c4["by_age_from_print_only"]:
        print("  by age, printed:", q["country"], q["value"], q["printed"], "p", q["p"])
    for q in rows + more:
        if not q["matched"]:
            print("  missed:", q)
    for q in c4["claims"]:
        print(" ", q["claim"], q["country"], q["in_words"], q["value"], q["outcome"], "FAULT" if q["fault"] else "", q["clear_in_the_papers_own_interval"])


if __name__ == "__main__":
    main(sys.argv[1])
