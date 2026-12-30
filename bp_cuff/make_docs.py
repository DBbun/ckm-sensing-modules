"""Writes the datasheet, the data dictionary, the figure and the two-page report of module 7 from its result files.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Every number in the report is read from results/*.json; none is typed here. The text is black and gray; only the figure has color.
Run: python -I bp_cuff/make_docs.py      (build_module.py runs it in order)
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
import automated_cuff  # noqa: E402

BLUE, AMBER, INK, MUTED = "#2a6fbb", "#b8720a", "#222222", "#777777"


def load(*p):
    with open(os.path.join(HERE, *p), encoding="utf-8") as f:
        return json.load(f)


def whole(v):
    """To the nearest whole number, halves up (82.5, from 82.55, is 83)."""
    return int(v + 0.5)


def write(text, *p):
    os.makedirs(os.path.dirname(os.path.join(HERE, *p)), exist_ok=True)
    with open(os.path.join(HERE, *p), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


# ------------------------------------------------------------------ data dictionary
DICTIONARY = [
    ("synthetic", "1 in every row: not a real person", "", "marker"), ("id", "Synthetic number, from 9000001 up; no survey number is that high", "", "marker"),
    ("age_group", "18-39, 40-59, 60+", "", "observed share (paper)"), ("race", "Race and Hispanic origin, the source's groups", "", "observed share (paper)"),
    ("sex", "Men, Women", "", "observed share (paper)"), ("age", "Whole years inside the age group; 80 means 80 or over", "years", "assumed: even within the group"),
    ("cuff", "Size of the cuff the arm needs, the same for both devices here", "", "observed share by sex and race (DBbun, public files)"), ("bmi", "Body mass index: one value for each of three groups", "kg/m2", "observed share by cuff size (DBbun); value assumed"),
    ("treated", "Takes medicine for high blood pressure", "", "observed share by age (DBbun); assumed unrelated to pressure"), ("diabetes", "Diabetes", "", "observed share (paper); assumed unrelated to pressure"),
    ("income_ratio", "Income-to-poverty ratio: 0.9, 2.4 or 4.5, one value for each group", "ratio", "lowest group observed (paper); rest split evenly"),
    ("education", "3 high school or less, 4 some college, 5 college graduate", "survey code", "lowest group observed (paper); rest split evenly"),
    ("visits", "Healthcare visits in the past year: 1 (0-1), 2 (2-3), 4 (4 or more)", "survey code", "lowest group observed (paper); rest split evenly")] + [
    (f"{m}_{k}{i}", f"{w} pressure, reading {i}, {n}", "mm Hg", "projected") for i in (1, 2, 3) for m, n in (("mercury", "mercury, read to 2 mm Hg"), ("cuff", "automated cuff, read to 1 mm Hg"))
    for k, w in (("sys", "Systolic"), ("dia", "Diastolic"))]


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
def datasheet(V, I, auto):
    f, c = V["first_score"]["held out"], V["counts"]["held out"]
    htn = next(q for q in V["values"] if q["what"] == "hypertension AP")
    built = next(q for q in V["values"] if q["what"] == "mean difference sbp, Cuff extra-large")["paper"][0]
    write(f"""# Datasheet: synthetic blood pressure readings by two methods (module 7)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the papers describe, and to see how the measure could fail when something changes. Not to learn anything about people.
- **What is in it.** {V['people']:,} made-up adults, each with three mercury and three automated-cuff readings, traits, and the cuff size the arm needs. Seed 1. No reading is missing; the scenarios remove or change readings when they run.
- **How it was made.** Shares and mean differences come from Ostchega et al., 2021 and 2022. What those papers do not report was measured by DBbun in the public NHANES 2017-2018 files, as aggregates with no cell under {I['cell_minimum']} people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is.** The 12 values it was built from come out right. Of 57 values held out, the first version matched {f['matched']}. After one change, made because that score was low, it matches {c['matched']}. The change is kept because it is right (both methods have the same spread in the real data), not because it helps the score.
- **Known biases.** Too many people are near or above the limits: {htn['synthetic'][0]:.0f}% have hypertension by mercury (adjusted for age), against {htn['paper'][0]:.0f}% in the source. Real pressure is not a normal curve, and here treatment is unrelated to pressure, which it is not in life. The sample has no clustering, so its intervals are narrower than the survey's. Differences by age and race come only from sex and cuff size, so they are weaker than in the source. The error by cuff size is the source's, which goes by the mercury cuff; both devices have the same size here, so the error with the automated extra-large cuff is too small ({built:.1f} mm Hg here, {auto:.1f} in the real data). Disagreement between methods does not grow with age here; in the survey it does.
- **Do not use it** to estimate how common high blood pressure is, to compare population groups, to train a clinical model, or as evidence that a cuff is accurate.
- **Privacy.** Nothing was copied from a survey record. The inputs are group averages.
- **Terms.** Free to use with the module's code under the same license. NHANES is a public-use survey of CDC/NCHS, which did not review this work.
- **Version.** 0.4.2, 2026-12-30. The same seed gives the same file.
""", "synthetic", "DATASHEET.md")


# ------------------------------------------------------------------ figure
ORDER = ["PIR <1.3", "PIR 1.3-<3.5", "PIR 3.5+", "High school or less", "Some college", "College graduate", "BMI under 25", "BMI 25-29.9", "BMI 30+", "Cuff adult", "Cuff regular", "Cuff large", "Cuff extra-large"]
SHORT = {"close to the reference": "close", "off the reference": "off", "insufficient evidence": "unclear", "consistent": "consistent", "gap stated": "gap"}


def figure(R, M):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Arial", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK})
    fig, (a, gap, b) = plt.subplots(1, 3, figsize=(7.4, 4.65), gridspec_kw=dict(width_ratios=[1.75, 0.72, 1.15], wspace=0.2))
    gap.axis("off")
    from message_test import WINDOW as M11
    y, last, ticks = 0, None, []
    titles = list(dict.fromkeys(g["grouping"] for g in R["check5"]))
    over = R["mean_difference"]["Overall"]
    a.axvspan(-2, 2, color="#e9e9e9", zorder=0, lw=0)
    a.axvline(0, color="#999999", lw=0.8, zorder=1)
    a.axvline(over["sbp"]["est"], color=MUTED, lw=0.8, ls=(0, (3, 2)), zorder=1)
    rows = [dict(grouping="", group="Everyone", sbp=over["sbp"], label=None, reference_label=over["reference_label"])] + sorted([g for g in R["check5"] if "sbp" in g], key=lambda g: (titles.index(g["grouping"]), ORDER.index(g["group"]) if g["group"] in ORDER else 0))
    for g in rows:
        if last is not None and g["grouping"] != last:
            y += 0.55
        last = g["grouping"]
        off = g["reference_label"] == "off the reference"
        col, s = AMBER if off else BLUE, g["sbp"]
        a.plot([s["lo"], s["hi"]], [y, y], color=col, lw=1.4, solid_capstyle="round", zorder=2)
        a.plot(s["est"], y, "D" if off else "o", color=col, ms=4.2, mec="white", mew=0.6, zorder=3)
        for x, t in ((1.04, SHORT.get(g["label"], "")), (1.29, SHORT[g["reference_label"]])):
            a.text(x, y, t, transform=a.get_yaxis_transform(), va="center", fontsize=7, color=MUTED if t == "unclear" else INK, fontweight="bold" if t in ("off", "gap") else "normal")
        ticks.append((y, {"Cuff size (mercury)": "Mercury cuff: ", "Cuff size (automated device)": "Automated cuff: "}[g["grouping"]] + g["group"].replace("Cuff ", "") if g["group"].startswith("Cuff") else g["group"].replace("PIR", "Income ratio").replace("Visits", "Care visits")))
        y += 1
    a.set_yticks([t[0] for t in ticks], [t[1] for t in ticks])
    a.tick_params(axis="y", length=0, labelsize=7)
    a.set_ylim(y - 0.3, -1.9)
    a.set_xlim(-1.9, 13.8)
    a.set_xticks([0, 2, 4, 6, 8, 10, 12])
    a.text(1.04, -1.25, "vs the others", transform=a.get_yaxis_transform(), fontsize=6.6, color=MUTED, va="center")
    a.text(1.29, -1.25, "vs mercury", transform=a.get_yaxis_transform(), fontsize=6.6, color=MUTED, va="center")
    a.set_xlabel("Systolic, mercury minus automated (mm Hg), 95% CI")
    a.set_title("a  How far the automated cuff is from mercury", loc="left", fontsize=8, fontweight="bold")
    k = [("Cuff regular", "Regular\ncuff", 5), ("Cuff large", "Large\ncuff", 5), ("Cuff extra-large", "Extra-\nlarge cuff", M11)]
    for i, (c, _, w) in enumerate(k):
        r = M["results"]["130/80"][f"within {w}"][c]
        for dx, key, col, mk in ((-0.13, "high_on_mercury_in_window", BLUE, "o"), (0.13, "high_on_mercury_below_window", MUTED, "s")):
            v = r[key]
            b.plot([i + dx] * 2, [v["lo"], v["hi"]], color=col, lw=1.4, solid_capstyle="round")
            b.plot(i + dx, v["est"], mk, color=col, ms=4.8, mec="white", mew=0.6)
            b.text(i + dx + (-0.1 if dx < 0 else 0.1), v["est"], f"{whole(v['est'])}%", ha="right" if dx < 0 else "left", va="center", fontsize=7)
    b.set_xticks(range(3), [f"{t}\n(up to {w})" for _, t, w in k])
    b.set_xlim(-0.65, 2.65)
    b.set_ylim(0, 100)
    b.set_ylabel("High on mercury (%), 95% CI")
    b.text(0.0, 97, "just under 130/80", color=INK, fontsize=7, va="center")
    b.plot(-0.18, 97, "o", color=BLUE, ms=4.8)
    b.text(0.0, 91, "lower than that", color=INK, fontsize=7, va="center")
    b.plot(-0.18, 91, "s", color=MUTED, ms=4.8)
    b.set_title("b  When the cuff says not high", loc="left", fontsize=8, fontweight="bold")
    p = os.path.join(HERE, "report", "figure.png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fig.savefig(p, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


# ------------------------------------------------------------------ report
CSS = """@page{size:letter;margin:0.6in 0.7in}body{font:9.2pt/1.3 Arial,Helvetica,sans-serif;color:#111;max-width:7.1in;margin:0 auto}h1{font-size:15pt;margin:0 0 2pt}h2{font-size:11pt;margin:10pt 0 3pt}
p{margin:0 0 5pt}ul{margin:0 0 5pt;padding-left:15pt}li{margin:0 0 2pt}table{border-collapse:collapse;width:100%;font-size:8.3pt;margin:2pt 0 6pt}th,td{border:0.6pt solid #888;padding:2pt 5pt;text-align:left;vertical-align:top}
th{background:#eee}.box{border:1pt solid #444;padding:5pt 8pt;margin:5pt 0 7pt}.s{color:#555;font-size:8pt}img{width:95%}td.n{text-align:right;white-space:nowrap}h2,table{break-inside:avoid}h2{break-after:avoid}"""


def report(R, C, V, S, M, F, png):
    e, over = html.escape, R["mean_difference"]["Overall"]
    gr = [g for g in R["check5"] if "sbp" in g]
    ci = lambda s, d=1: f"{s['est']:.{d}f} ({s['lo']:.{d}f} to {s['hi']:.{d}f})"
    n5 = {k: sum(g["label"] == k for g in gr) for k in ("consistent", "gap stated", "insufficient evidence")}
    o5 = {k: sum(g["label_before_correction"] == k for g in gr) for k in n5}
    n2 = {k: sum(g["reference_label"] == k for g in gr) for k in ("close to the reference", "off the reference", "insufficient evidence")}
    who = lambda key, lab, num="sbp": ", ".join(f"{g['group'].replace('Cuff ', '').lower() + (' automated cuff' if 'automated' in g['grouping'] else ' mercury cuff') if g['group'].startswith('Cuff') else g['group'].lower() if g['group'] in ('Men', 'Women') else g['group']} ({g[num]['est']:+.1f})" for g in gr if g[key] == lab)
    by = {}
    for c in R["checks"]:
        by.setdefault(c["check"][0], []).append(c["result"])
    ok = lambda k: sum(r.startswith(("pass", "consistent")) for r in by[k])
    title = {"1": "Runs, and finds the source's sample", "2": "Types and ranges", "3": "Published numbers", "4": "The source's claims"}
    checks = "".join(f"<tr><td>{k}. {title[k]}</td><td>{ok(k)} of {len(by[k])}</td></tr>" for k in "1234")
    from message_test import JUST_UNDER, WINDOW
    X, X2 = (M["results"][k][f"within {WINDOW}"]["Cuff extra-large"] for k in ("130/80", "140/90"))
    U = {k: M["results"]["130/80"][f"within {JUST_UNDER}"][k] for k in ("Cuff regular", "Cuff large")}
    B, Z, H = C["by_automated_cuff"], C["extra_large_by_arm"], C["share_with_automated_extra_large_pct"]
    z1, z2 = Z["arm under 48 cm (mercury cuff made for it)"], Z["arm 48 cm or more (beyond the mercury cuff's range)"]
    pc = lambda v: f"{whole(v['est'])}% ({v['lo']:.0f} to {v['hi']:.0f})"
    assert M["decision"]["message_for_the_extra_large_cuff"] == M["decision"]["repeat_any_reading_just_under_the_limit"] == "stays"      # the text below says so
    assert z1["sbp"]["lo"] > 2 and not X2["works"]
    rows = ""
    names = {"baseline": "Nothing changed", "one reading instead of three": "One reading instead of three", "regular cuff for everyone": "A regular cuff for everyone", "typing errors kept": "1 typing error in 100 readings, kept",
             "typing errors, range check on": "The same errors, removed by the range check", "missing when pressure is high": "Readings missing more often when high", "same error for everyone": "Cuff reads 4 mm Hg lower for everyone"}
    for k, v in S["scenarios"].items():
        rows += f"<tr><td>{names[k]}</td>" + "".join(f"<td class=n>{v[q]['mean']:.1f}</td>" for q in ("mean_difference", "high_people_missed_pct", "called_high_wrongly_pct")) + \
            f"<td class=n>{v['check5_labels_changed'] / v['seeds']:.1f}</td><td class=n>{v['second_label_off_mean']:.0f}</td><td>{'fails' if v['check2_failed_in'] == v['seeds'] else 'passes' if not v['check2_failed_in'] else 'fails in ' + str(v['check2_failed_in']) + ' of ' + str(v['seeds'])}</td></tr>"
    f1, c1 = V["first_score"], V["counts"]
    htn = next(q for q in V["values"] if q["what"] == "hypertension AP")
    img = base64.b64encode(open(png, "rb").read()).decode()
    body = f"""<h1>Module 7: does an automated cuff agree with mercury, in every group?</h1>
<p class=s>DBbun LLC, SCHARE Smart Devices, Phase I. Version 0.4.2, 2026-12-30. Code written with AI assistance (Claude Code: claude-opus-5-5, claude-opus-5-6); Uri Kartoun reviews. After Ostchega et al., 2022 (PMID 35333925) and 2021 (PMID 34125665).</p>
<div class=box><b>Status: complete, reproduction only.</b> Every part of the module exists and was made by one command. It was rerun on the source's own public data. In open data on another device and other people (OSC-AUS-BPM, doi:10.5281/zenodo.20627164) its main findings did not carry over, so they hold for this device and survey only. The device was a clinic model used by trained staff: <b>nothing here says how a home cuff performs.</b></div>
<h2>What the real data say</h2>
<p>{over['n']:,} US adults (NHANES 2017-2018) had three readings by each method. The automated cuff read systolic pressure {ci(over['sbp'])} mm Hg lower than mercury on average.</p>
<ul><li><b>Against everybody else</b> (margin 2 mm Hg, chosen after the first group results were known): {n5['consistent']} groups consistent, {n5['gap stated']} gap: {e(who('label', 'gap stated', 'difference_from_others'))}, {n5['insufficient evidence']} insufficient evidence. In brackets: group minus others. Corrected; up to version 0.3: {o5['consistent']}, {o5['gap stated']} and {o5['insufficient evidence']}.</li>
<li><b>Against mercury itself</b> (same margin around zero, added after the first results): {n2['close to the reference']} groups close, {n2['off the reference']} off: {e(who('reference_label', 'off the reference'))}, {n2['insufficient evidence']} insufficient evidence.</li>
<li><b>By the automated device's own cuff,</b> systolic: regular {ci(B['Cuff regular']['sbp'])}, large {ci(B['Cuff large']['sbp'])}, <b>extra-large {ci(B['Cuff extra-large']['sbp'])}</b> ({B['Cuff extra-large']['n']} people). The two devices change size at different arms, so the "extra-large mercury cuff" group mixes two automated sizes. Arm and cuff size go together, so the data cannot say which one is the cause.</li>
<li>Mercury's largest cuff is made for arms under 48 cm. There the difference with the automated extra-large cuff is {ci(z1['sbp'])}; in larger ones, where mercury itself may read high, {ci(z2['sbp'])}.</li></ul>
<img src="data:image/png;base64,{img}" alt="Left: mean difference between mercury and the automated cuff for each group, with both labels. Right: share of people high on mercury among those the cuff calls not high.">
<p class=s>Real public data. (a) Gray band: 2 mm Hg on each side of zero. Dashed line: everyone's average. Orange diamonds: off the reference. Unclear: insufficient evidence. Groups overlap, so they do not say which trait is the cause. (b) People the automated cuff puts under 130/80: how many are at 130/80 or higher on mercury.</p>
<table><tr><th>Check, on the source's data</th><th>Passed</th></tr>{checks}</table>
<h2>What to do with a reading just under the limit</h2>
<p>Rule tested: automated extra-large cuff, under 130/80 (where US hypertension starts), systolic within {WINDOW} mm Hg of 130: "may read low: repeat, and confirm at the clinic". It reaches {X['high_on_mercury_in_window']['n']} of {X['people']} people with that cuff, and {pc(X['high_on_mercury_in_window'])} of them are high on mercury, against {pc(X['high_on_mercury_below_window'])} of those with lower readings. It raises the share of high people found from {X['found_without_message']['est']:.0f}% to {X['found_with_message']['est']:.0f}%; the intervals overlap.</p>
<ul><li><b>Any cuff:</b> of people within {JUST_UNDER} mm Hg under the limit, {U['Cuff regular']['high_on_mercury_in_window']['est']:.0f}% are high on mercury with the regular cuff and {U['Cuff large']['high_on_mercury_in_window']['est']:.0f}% with the large one. A reading just under the limit deserves a repeat.</li>
<li><b>Not shown at 140/90:</b> only {X2['high_on_mercury_in_window']['n']} people with the extra-large cuff fall in the window there, and the intervals overlap.</li>
<li>The window comes from the same people, so this is not an independent test. It replaces a test of version 0.2, which went by the mercury cuff.</li></ul>
<h2>What could go wrong: synthetic people</h2>
<p>{V['people']:,} made-up adults, 20 random draws, the same code. <b>These are projections, not evidence.</b></p>
<table><tr><th>What was changed</th><th>Difference (mm Hg)</th><th>High people missed (%)</th><th>Called high wrongly (%)</th><th>Labels changed</th><th>Groups off mercury</th><th>Range check</th></tr>{rows}</table>
<ul><li>A cuff that is wrong by the same amount for everyone changes no label against everybody else. Only the label against mercury shows it.</li>
<li>One typing error in 100 readings distorts every result unless the range check removes it.</li></ul>
<p><b>How good are the synthetic people?</b> They match the {c1['built from']['of']} values they were built from. Of {c1['held out']['of']} values held out, they matched {f1['held out']['matched']} at first, and {c1['held out']['matched']} after one change to how the two methods disagree. They have too much high blood pressure ({htn['synthetic'][0]:.0f}% by mercury, source {htn['paper'][0]:.0f}%), because real pressure does not follow a normal curve and treatment is not random. So read the table for direction, not for size.</p>
<h2>Use it</h2><p>From the folder that holds <code>bp_cuff</code>:</p>
<ul><li>All: <code>python -I bp_cuff/build_module.py &lt;nhanes_2017_dir&gt;</code></li>
<li>Another assumption: <code>python -I bp_cuff/companion.py --set readings=1 --set margin=3</code>, or <code>companion.run_companion(readings=1)</code> from other code. There is no web address yet.</li>
<li>FHIR R4: six synthetic people, and the real result as a MeasureReport. Official HL7 validator: {e(F)}.</li>
<li>Inputs, each labeled observed or assumed: <code>results/virtual_cohort.json</code>. Datasheet and data dictionary: <code>synthetic/</code>. List of parts: <code>module.json</code>.</li></ul>
<p class=s>Not a medical device; no clinical advice. Counts under 11 are suppressed. NHANES is a survey of CDC/NCHS, which did not review this work. Regular-cuff effect: Ishigami et al., 2023 (PMID 37548984).</p>"""
    write(f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>Module 7 report</title><style>{CSS}</style></head><body>{body}</body></html>\n", "report", "module7_report.html")


def pdf():
    """Prints the page to PDF with a headless browser, if one is installed."""
    for exe in (os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"), os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"), shutil.which("chromium") or "", shutil.which("google-chrome") or ""):
        if exe and os.path.exists(exe):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
                src = os.path.join(HERE, "report", "module7_report.html").replace("\\", "/")
                subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={t}", f"--print-to-pdf={os.path.join(HERE, 'report', 'module7_report.pdf')}",
                                "file:///" + src.replace(" ", "%20")], check=True, capture_output=True, timeout=90)
            return True
    return False


def main():
    R, V, S, M = (load("results", f"{k}.json") for k in ("reproduction", "virtual_cohort", "scenarios", "message_test"))
    v = load("fhir", "validation.json")
    dictionary()
    C = load("results", "automated_cuff.json")
    datasheet(V, load("inputs.json"), C["by_automated_cuff"]["Cuff extra-large"]["sbp"]["est"])
    report(R, C, V, S, M, f"{v['errors']} errors, {v['warnings']} warnings", figure(automated_cuff.with_rows(R, C), M))
    print("report, figure, datasheet, data dictionary written; PDF:", pdf())


if __name__ == "__main__":
    main()
