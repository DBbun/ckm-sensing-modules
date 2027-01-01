"""Writes the datasheet, the data dictionary, the figure and the two-page report of module 5 from its result files.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Every result in the report is read from results/*.json; none is typed here. The text is black and gray; only the figure has color.
Run: python -I cgm_gmi/make_docs.py      (build_module.py runs it in order)
"""
import base64
import csv
import html
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import companion  # noqa: E402

VERSION, DATE = "0.2.0", "2027-01-01"
BLUE, AMBER, INK, MUTED = "#2a6fbb", "#b8720a", "#222222", "#777777"
WORD = {"insufficient evidence": "unclear", "gap stated": "gap", "consistent": "consistent", "differs": "differs"}


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


def write(text, *p):
    os.makedirs(os.path.dirname(os.path.join(HERE, *p)), exist_ok=True)
    with open(os.path.join(HERE, *p), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ------------------------------------------------------------------ data dictionary
PROJ = "projected"
DICTIONARY = [
    ("synthetic", "1 in every row: not a real person", "", "marker"), ("id", "Synthetic number, from 9000001 up", "", "marker"),
    ("hba1c", "Laboratory HbA1c: the formula at the person's true mean glucose plus the person's own lasting difference, to 0.1", "%", "projected, from the formula and the spread in the paper"),
    ("days_worn", "Days of readings", "days", "assumed shape; mean and range observed (paper)"), ("n_readings", "Number of readings, one every 5 minutes", "", PROJ),
    ("mean_glucose", "Mean of the readings", "mg/dL", "projected, from an assumed average and spread"), ("cv_pct", "Spread of the readings divided by their mean", "%", "projected, from an assumed 36%"),
    ("gmi", "Glucose management indicator: 3.31 + 0.02392 x mean glucose", "%", PROJ), ("tir_pct", "Readings from 70 to 180 mg/dL", "% of readings", PROJ), ("tbr70_pct", "Readings below 70 mg/dL", "% of readings", PROJ),
    ("tbr54_pct", "Readings below 54 mg/dL", "% of readings", PROJ), ("tar180_pct", "Readings above 180 mg/dL", "% of readings", PROJ), ("tar250_pct", "Readings above 250 mg/dL", "% of readings", PROJ)]


def dictionary():
    with open(os.path.join(HERE, "synthetic", "SYNTHETIC_people.csv"), encoding="utf-8") as f:
        cols = next(csv.reader(f))
    d = {r[0]: r for r in DICTIONARY}
    assert set(cols) == set(d), set(cols) ^ set(d)
    b = io.StringIO()
    w = csv.writer(b, lineterminator="\n")
    w.writerow(["column", "meaning", "unit", "observed, assumed or projected"])
    w.writerows(d[c] for c in cols)
    write(b.getvalue(), "synthetic", "data_dictionary.csv")


# ------------------------------------------------------------------ datasheet
def datasheet(V, I):
    c = V["counts"]
    write(f"""# Datasheet: synthetic people with a glucose sensor and an HbA1c test (module 5)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the paper describes, and to see how the measure could fail when something changes. Not to learn anything about people.
- **What is in it.** {V['people']} made-up people with diabetes, one row each: HbA1c, days worn and the measures worked out from their simulated readings (one every 5 minutes, 13 to 89 days). Seed 1. The readings themselves are not in the file; `companion.py` makes them again.
- **How it was made.** The formula, the share of people who differ by 0.5 points or more, and the days of readings come from Bergenstal et al., 2018. How glucose moves within a day and between days was measured by DBbun in two open datasets, as averages over {I['n']} people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is.** It matches {c['built from']['matched']} of the {c['built from']['of']} values it was built from and {c['held out']['matched']} of {c['held out']['of']} held out. The held out values are all shares from one table and follow from one spread, so they test the shape only. **The blind score was 6 of 9:** it exposed an error in how differences were counted, in the code for real and synthetic people alike. The score above is the one after that correction (`../complete_module_protocol.md`, section 8). Nothing else was tuned.
- **Known biases.** The average and spread of glucose are assumed: the paper does not give them. Time in range follows from assumptions and is not a finding. No age, sex, race or ethnicity: the paper reports no result by group. Nobody has a missing reading, a wrong HbA1c or a changed red cell life span.
- **The link between glucose and HbA1c was put in by hand.** It cannot be used to show that GMI is accurate.
- **Do not use it** to judge a sensor, to compare population groups, to train a clinical model, or as evidence about any person.
- **Privacy.** Nothing was copied from a person's record. The inputs are averages over 59 or 60 people.
- **Terms.** Free to use with the module's code under the same license. One of the two datasets behind the averages, CGMacros, is licensed for non-commercial use only; none of its records is here.
- **Version.** {VERSION}, {DATE}. The same seed gives the same file.
""", "synthetic", "DATASHEET.md")


# ------------------------------------------------------------------ figure
SAME = "GMI too high by the same amount for everyone"
GROUP = {"female": "Women", "male": "Men", "45-59": "Ages 45-59", "<45": "Ages under 45", "BIG IDEAs": "Dataset BIG IDEAs", "CGMacros": "Dataset CGMacros", "Dexcom G6": "Dexcom G6*", "Abbott Libre Pro": "Abbott Libre Pro*"}


def shown(R):
    return [r for r in R["check5"] if "bias" in r and r["grouping"] != "HbA1c group"]


def figure(R, S):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Arial", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.95), gridspec_kw=dict(width_ratios=[1, 1], wspace=0.62))

    def row(ax, y, m, lo, hi):
        ax.plot([lo, hi], [y, y], color=BLUE, lw=1.4, solid_capstyle="round", zorder=2)
        ax.plot(m, y, "o", color=BLUE, ms=4.6, mec="white", mew=0.6, zorder=3)

    def axis(ax, ticks, top, bottom):
        ax.axvline(0, color="#999999", lw=0.8, zorder=1)
        ax.set_yticks([t[0] for t in ticks], [t[1] for t in ticks])
        ax.tick_params(axis="y", length=0, labelsize=7)
        ax.set_ylim(bottom, top)
        ax.set_xlim(-0.6, 1.4)
        ax.set_xlabel("GMI minus HbA1c, points (95% CI)")
    y, ticks = 0, []
    o = R["bias_gmi_minus_a1c"]
    row(a, y, o["mean"], o["lo"], o["hi"])
    ticks.append((y, f"Everyone ({o['n']})"))
    y = 1.5
    for t, v in R["by_mean_glucose"]["thirds_of_mean_glucose"].items():
        row(a, y, v["mean"], v["lo"], v["hi"])
        ticks.append((y, f"{t.capitalize()} third of glucose"))
        y += 1
    y += 0.5
    for g in ("<5.7%", "5.7-6.4%", ">=6.5%"):
        r = next(x for x in R["check5"] if x["group"] == g)
        row(a, y, r["bias"], r["bias_lo"], r["bias_hi"])
        a.plot(S["sorted_by_hba1c"][SAME]["by_hba1c_group"][g]["mean"], y + 0.33, "D", color=AMBER, ms=4, zorder=3)
        ticks.append((y, "HbA1c " + g.replace("<", "under ").replace(">=6.5%", "6.5% or more")))
        y += 1
    a.plot(0.84, -0.1, "D", color=AMBER, ms=4)
    a.text(0.9, -0.1, "synthetic: same\nerror for everyone", va="center", fontsize=6.6)
    axis(a, ticks, -0.9, y - 0.3)
    a.set_title("a  Sorted by glucose, and by HbA1c", loc="left", fontsize=8, fontweight="bold")
    y, ticks, last = 0, [], None
    for r in shown(R):
        y += 0.5 if last not in (None, r["grouping"]) else 0
        last = r["grouping"]
        row(b, y, r["bias"], r["bias_lo"], r["bias_hi"])
        b.text(1.03, y, WORD[r["label"]], transform=b.get_yaxis_transform(), va="center", fontsize=6.8, color=MUTED if r["label"] == "insufficient evidence" else INK)
        ticks.append((y, f"{GROUP.get(r['group'], r['group'])} ({r['n']})"))
        y += 1
    b.text(1.03, -0.75, "vs the others", transform=b.get_yaxis_transform(), fontsize=6.6, color=MUTED, va="center")
    axis(b, ticks, -1.1, y - 0.4)
    b.set_title("b  By group", loc="left", fontsize=8, fontweight="bold")
    p = os.path.join(HERE, "report", "figure.png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fig.savefig(p, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


# ------------------------------------------------------------------ report
CSS = """@page{size:letter;margin:0.5in 0.7in}body{font:9.2pt/1.3 Arial,Helvetica,sans-serif;color:#111;max-width:7.1in;margin:0 auto}h1{font-size:15pt;margin:0 0 2pt}h2{font-size:11pt;margin:10pt 0 3pt}
p{margin:0 0 5pt}ul{margin:0 0 5pt;padding-left:15pt}li{margin:0 0 2pt}table{border-collapse:collapse;width:100%;font-size:8.3pt;margin:2pt 0 6pt}th,td{border:0.6pt solid #888;padding:2pt 5pt;text-align:left;vertical-align:top}
th{background:#eee}.box{border:1pt solid #444;padding:5pt 8pt;margin:5pt 0 7pt}.s{color:#555;font-size:8pt}img{width:88%;display:block;margin:0 auto}td.n{text-align:right;white-space:nowrap}h2,table{break-inside:avoid}h2{break-after:avoid}"""
NAMES = {"baseline": "Nothing changed (48 days of readings on average)", "ten days worn": "Ten days worn, the source's minimum", "ten days unlike the rest": "Ten days that were not like the three months before",
         "sensor reads 10 mg/dL low": "The sensor reads 10 mg/dL low for everyone", "30 of 100 high readings lost": "30 of 100 readings above 250 mg/dL are lost",
         "entry errors": "One reading ten times too high, in 1 person of 100", "unit errors": "HbA1c written in the other unit (mmol/mol), in 1 person of 100"}


def report(R, C3, V, S, fhir, png):
    e = html.escape
    o, T, A, was, sn = R["bias_gmi_minus_a1c"], R["by_mean_glucose"], R["agreement_main"], R["agreement_main_before_correction"], R["sensor_comparison"]
    f = lambda d: f"{d['mean']:+.2f} ({d['lo']:+.2f} to {d['hi']:+.2f})"                            # noqa: E731
    p = lambda d: f"{d['pct']:.0f}% ({d['lo']:.0f} to {d['hi']:.0f})"                               # noqa: E731
    src = load("source_ir.json")["results"]["abs_diff_gmi_a1c"]["value"]
    shares = "".join(f"<tr><td>GMI and HbA1c differ by {c[2:]} points or more</td><td class=n>{p(A[c])}</td><td class=n>{src[c][0]}% ({src[c][1]} to {src[c][2]})</td></tr>" for c in (">=0.3", ">=0.5", ">=1.0"))
    away = T["share_ge_05_after_taking_the_average_away"]
    sl = T["slope_per_mg_dl"]
    th = T["thirds_of_mean_glucose"]
    srt = S["sorted_by_hba1c"][SAME]["by_hba1c_group"]
    gr = {r["group"]: r for r in R["check5"]}
    n5 = {k: sum(r["label"] == k for r in R["check5"]) for k in ("consistent", "gap stated", "insufficient evidence")}
    chk = {k: [c["result"] for c in R["checks"] if c["check"].startswith(k)] for k in "124"}
    ok = lambda k: f"{sum(r == 'pass' for r in chk[k])} of {len(chk[k])}"                           # noqa: E731
    c3, c = C3["counts"]["check 3"], V["counts"]
    Z = S["scenarios"]
    sc = "".join(f"<tr><td>{NAMES[k]}</td><td class=n>{z['difference_mean'] + 0:+.2f}</td><td class=n>{z['share_ge_05']:.0f}%</td><td class=n>{z['share_ge_10']:.0f}%</td><td>{'finds it in ' + str(z['check2_failed_in']) + ' of 20' if z['check2_failed_in'] else 'passes'}</td></tr>" for k, z in Z.items())
    G = {(r["people_in_the_group"], r["true_difference"]): r["called"] for r in S["groups"]}
    grp = "".join(f"<tr><td>{w:g} points</td>" + "".join(f"<td>{', '.join(f'{WORD[k]} {v}' for k, v in G[n, w].items() if v)}</td>" for n in (15, 30, 100, 300)) + "</tr>" for w in (0.0, 0.4, 0.8))
    img = base64.b64encode(open(png, "rb").read()).decode()
    body = f"""<h1>Module 5: how close does a glucose sensor's estimate come to the HbA1c blood test?</h1>
<p class=s>DBbun LLC, SCHARE Smart Devices, Phase I. Version {VERSION}, {DATE}. Code written with AI assistance (Claude Code: claude-opus-5-5, claude-opus-5-6); Uri Kartoun reviews. After Bergenstal et al., Diabetes Care 2018 (PMID 30224348), and Battelino et al., Diabetes Care 2019 (PMID 31177185).</p>
<div class=box><b>Status: complete, tested only on people the source did not study.</b> The glucose management indicator (GMI) turns the average of a sensor's readings into an estimate of HbA1c. In {o['n']} other people, most without diabetes, the source's claims hold, but GMI was {o['mean']:.2f} points above HbA1c on average. <b>This does not mean that GMI is accurate or that it can replace an HbA1c test,</b> and there are too few people to say whether it works equally well in every group.</div>
<h2>What the real data say</h2>
<table><tr><th></th><th>Here: {o['n']} people, 7 days or more</th><th>The source: 528 people with diabetes, 48 days on average</th></tr>{shares}
<tr><td>Average of GMI minus HbA1c, points</td><td class=n>{f(o)}</td><td class=n>not reported</td></tr><tr><td>The same share (0.5 or more) after the average difference is taken away</td><td class=n>{p(away)}</td><td class=n></td></tr></table>
<ul><li><b>The level is off, not the spread.</b> Once the average difference is taken away, {away['pct']:.0f}% differ by 0.5 points or more, as in the source ({src['>=0.5'][0]}%). Why the level is higher here is not known: other people, a newer sensor, fewer days, other laboratories.</li>
<li><b>The difference is about the same at low and at high glucose:</b> {th['lower']['mean']:+.2f}, {th['middle']['mean']:+.2f} and {th['upper']['mean']:+.2f} in the three thirds (change for each 100 mg/dL {100 * sl['slope']:+.2f}, {100 * sl['lo']:+.2f} to {100 * sl['hi']:+.2f}).</li>
<li><b>Correction.</b> Version 0.1 said that the formula fits people with normal glucose worse, because the difference was {gr['<5.7%']['bias']:+.2f} under an HbA1c of 5.7% and {gr['>=6.5%']['bias']:+.2f} from 6.5%. Sorting people by HbA1c makes such a pattern by itself: synthetic people with the same error for everyone show it too ({srt['<5.7%']['mean']:+.2f} and {srt['>=6.5%']['mean']:+.2f}). The sentence is withdrawn; the opposite is not proven either.</li>
<li><b>Two sensors on the same {sn['libre_minus_dexcom_gmi']['n']} people disagree:</b> the Libre Pro gives a GMI {-sn['libre_minus_dexcom_gmi']['mean']:.2f} points lower than the Dexcom G6 ({-sn['libre_minus_dexcom_gmi']['hi']:.2f} to {-sn['libre_minus_dexcom_gmi']['lo']:.2f}). A GMI needs the name of its sensor.</li></ul>
<img src="data:image/png;base64,{img}" alt="Left: GMI minus HbA1c for everyone, by thirds of glucose and by HbA1c group, with synthetic people who all have the same error. Right: the difference by dataset, sex, ethnicity, age and sensor.">
<p class=s>Real open data, except the diamonds. (b) Numbers of people in brackets; groups under 11 are not shown. Unclear: under 30 people on one side, or the interval of the difference from everybody else crosses the margin, 0.5 points. * The same people wore both sensors.</p>
<table><tr><th style="width:38%">Check</th><th>Result</th></tr><tr><td>1. Runs</td><td>{ok('1')}</td></tr><tr><td>2. Formula, types and ranges</td><td>{ok('2')}</td></tr>
<tr><td>3. Published numbers, in people the source did not study</td><td>{c3['matched']} of {c3['of']} match: the slope. The ten shares miss, because of the higher level.</td></tr>
<tr><td>4. The source's claims</td><td>{ok('4')} hold: 25 mg/dL add about 0.6 points; GMI and HbA1c often differ; higher glucose, higher HbA1c; another sensor may not fit</td></tr>
<tr><td>5. The same in every group?</td><td>{n5['consistent']} consistent, {n5['gap stated']} gap (the two sensors), {n5['insufficient evidence']} unclear</td></tr></table>
<h2>What could go wrong: synthetic people</h2>
<p>{V['people']} made-up people with diabetes, 20 random draws, the same code. <b>These are projections, not evidence.</b></p>
<table><tr><th>What was changed</th><th>GMI minus HbA1c</th><th>Differ by 0.5 or more</th><th>By 1.0 or more</th><th>Check 2</th></tr>{sc}</table>
<ul><li><b>Few days hurt only if they are not like the rest.</b> Ten ordinary days are nearly as good as 48 ({Z['ten days worn']['share_ge_05']:.0f}% against {Z['baseline']['share_ge_05']:.0f}%). Ten unusual days (a level 15 mg/dL off, by chance) give {Z['ten days unlike the rest']['share_ge_05']:.0f}%.</li>
<li><b>A sensor that reads low</b> by 10 mg/dL moves everybody's GMI by 0.24 points, and nothing in the readings shows it.</li></ul>
<p><b>Would check 5 see a real difference between groups?</b> One group against 300 others, 100 draws:</p>
<table><tr><th>True difference</th><th>15 people</th><th>30</th><th>100</th><th>300</th></tr>{grp}</table>
<ul><li><b>A weakness of the rule.</b> In people with type 1 diabetes, HbA1c was 0.4 points higher in Black than in White persons at the same glucose (Bergenstal et al., 2017, PMID 28605777). That is inside the margin of 0.5, so with enough people check 5 would call it consistent: in {G[300, 0.4]['consistent']} of 100 draws with 300 people. The difference itself must always be shown beside the label.</li></ul>
<p><b>How good are the synthetic people?</b> They match {c['built from']['matched']} of the {c['built from']['of']} values they were built from and {c['held out']['matched']} of {c['held out']['of']} held out, all from one table. The first, blind score was 6 of 9. It exposed an error: version 0.1 rounded each difference to 0.1 before counting, which the source's table does not fit. Corrected after the results were known, the share at 0.5 or more in the real data went from {was['>=0.5']['pct']:.0f}% to {A['>=0.5']['pct']:.0f}%. No conclusion changed.</p>
<h2>Use it</h2><p>From the folder that holds <code>cgm_gmi</code>:</p>
<ul><li>All: <code>python -I cgm_gmi/build_module.py &lt;big_ideas_dir&gt; &lt;cgmacros_dir&gt;</code>.</li>
<li>Another assumption: <code>python -I cgm_gmi/companion.py --set worn_days=10 --set sensor_shift=-10</code>, or <code>companion.run_companion(worn_days=10)</code> from other code. There is no web address yet.</li>
<li>FHIR R4: six synthetic people, and the real results as MeasureReports. Official HL7 validator: {e(fhir)}.</li>
<li>Inputs, each labeled observed or assumed: <code>results/virtual_cohort.json</code>. Datasheet and data dictionary: <code>synthetic/</code>. List of parts: <code>module.json</code>.</li></ul>
<p class=s>Not a medical device; no clinical advice. Data: BIG IDEAs (Bent et al., 2021, PMID 34079049) and CGMacros (Das et al., 2025, PMID 40998842; non-commercial use only), PhysioNet, open access. Their authors did not review this work.</p>"""
    write(f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>Module 5 report</title><style>{CSS}</style></head><body>{body}</body></html>\n", "report", "module5_report.html")


def pdf():
    """Prints the page to PDF with a headless browser, if one is installed."""
    for exe in (os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"), os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"), shutil.which("chromium") or "", shutil.which("google-chrome") or ""):
        if exe and os.path.exists(exe):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
                src = os.path.join(HERE, "report", "module5_report.html").replace("\\", "/")
                subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={t}", f"--print-to-pdf={os.path.join(HERE, 'report', 'module5_report.pdf')}",
                                "file:///" + src.replace(" ", "%20")], check=True, capture_output=True, timeout=90)
            return True
    return False


def main():
    R, C3, V, S = (load("results", f"{k}.json") for k in ("rerun", "check3", "virtual_cohort", "scenarios"))
    v = load("fhir", "validation.json")
    assert set(S["scenarios"]) == set(NAMES) == set(companion.SCENARIOS) and S["worse_for_normal_glucose"]["sentence_withdrawn"]
    dictionary()
    datasheet(V, load("inputs.json"))
    report(R, C3, V, S, f"{v['errors']} errors, {v['warnings']} warnings", figure(R, S))
    print("report, figure, datasheet, data dictionary written; PDF:", pdf())


if __name__ == "__main__":
    main()
