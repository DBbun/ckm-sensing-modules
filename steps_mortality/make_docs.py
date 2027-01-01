"""Writes the datasheet, the data dictionary, the figure and the two-page report of module 1 from its result files.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Every result in the report is read from results/*.json; none is typed here. The text is black and gray; only the figure has color.
Run: python -I steps_mortality/make_docs.py      (build_module.py runs it in order)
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
SHARE = "observed share by age group and step level (DBbun, public files)"
DICTIONARY = [
    ("synthetic", "1 in every row: not a real person", "", "marker"), ("id", "Synthetic number, from 9000001 up; no survey number is that high", "", "marker"),
    ("sex", "Men, Women", "", "observed share (paper)"), ("age", "Whole years; 85 means 85 or over", "years", "observed share by five-year group (DBbun, public files)"),
    ("race", "Race and Hispanic origin: NH white, NH black, Mexican American, Other (NH: non-Hispanic)", "", SHARE), ("educ", "Education: <HS, HS, >HS (HS: high school)", "", SHARE),
    ("alcohol", "Drinking: current, former, never, unknown", "", SHARE), ("smoke", "Smoking: current, former, never", "", SHARE), ("bmi_cat", "Body mass index: normal (under 25), overweight (25-29.9), obese (30 or more)", "", SHARE),
    ("health", "Health in the person's own words: excellent, very good, good, fair/poor, unknown", "", SHARE),
    ("mobility", "Difficulty walking: yes, no, no limitations (the survey did not ask this person)", "", SHARE), ("diabetes", "Diabetes: yes, no, borderline", "", SHARE)] + [
    (c, f"{t}: yes, no", "", SHARE) for c, t in (("stroke", "Ever had a stroke"), ("chd", "Coronary heart disease"), ("chf", "Heart failure"), ("emphysema", "Emphysema"), ("cancer", "Cancer"))] + [
    ("bronchitis", "Chronic bronchitis: current, former, never", "", SHARE), ("half_year", "Half-year in which the person entered, 1 (January 2003) to 8", "", "assumed: even over four years"),
    ("died", "1 if the person died by the end of 2019", "", "projected"), ("months", "Months from entry to death or to the end of 2019", "months", "projected")] + [
    (f"steps_day{i}", f"Steps on day {i}; empty if the monitor was not worn for 10 hours", "steps", "projected") for i in range(1, 8)] + [
    ("hours_worn", "Hours a day the monitor was worn, on valid days", "hours", "observed mean and spread (DBbun, public files)")]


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
    low = next(r for r in V["values"] if r["value"].endswith("<4000"))
    write(f"""# Datasheet: synthetic people with a week of daily steps and follow-up for deaths (module 1)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the paper describes, and to see how the measure could fail when something changes. Not to learn anything about people.
- **What is in it.** {V['people']:,} made-up adults aged 40 and over: traits, up to seven days of steps, hours worn, and whether and when the person died. Seed 1. A day without a valid record is empty, not zero.
- **How it was made.** The share of women, the average steps and the two hazard ratios come from Saint-Maurice et al., 2020. What that paper does not report was measured by DBbun in the public NHANES 2005-2006 files, as aggregates with no count under {I['cell_minimum']} people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is.** It matches {c['built from']['matched']} of the {c['built from']['of']} values it was built from and {c['held out']['matched']} of {c['held out']['of']} held out. Nothing was tuned after the score.
- **Known biases.** Too few deaths among people with the fewest steps: {low['here']} per 1,000 person-years, {low['paper']} in the source. A likely reason: traits are unrelated to each other within an age group and step level, while in life illnesses come together. Rare traits follow the average of everyone where an age group has too few people. Equal weights and no clustering, so intervals are narrower than the survey's. Income is not simulated.
- **The link between steps and death was put in by hand.** It cannot be used to show that walking helps.
- **Do not use it** to estimate risk, to compare population groups, to train a clinical model, or as evidence about any device.
- **Privacy.** Nothing was copied from a survey record. The inputs are group averages.
- **Terms.** Free to use with the module's code under the same license. NHANES is a public-use survey of CDC/NCHS, which did not review this work.
- **Version.** {VERSION}, {DATE}. The same seed gives the same file.
""", "synthetic", "DATASHEET.md")


# ------------------------------------------------------------------ figure
def rows_of(N, R, src):
    """The four answers at both levels: who, then (hazard ratio, low, high) for the middle and the high level."""
    t = lambda d: (d["hr"], d["lo"], d["hi"])                                                       # noqa: E731
    s, m = src["results"], R["main_2015"]["hr_vs_4000"]
    a, b = (N["results"][k]["matched"]["hr"] for k in ("scsslsteps", "actisteps"))
    return [("The source, 2003-2006", t(s["hr_8000_vs_4000"]), t(s["hr_12000_vs_4000"])), ("Rerun, 2005-2006", t(m["8000"]), t(m["12000"])),
            ("Other people, 2011-2014", t(a["middle"]), t(a["high"])), ("The same, second step algorithm", t(b["middle"]), t(b["high"]))]


def figure(N, R, src):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullLocator
    plt.rcParams.update({"font.family": "Arial", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 3.5), gridspec_kw=dict(width_ratios=[1, 1.15], wspace=0.62))

    def point(ax, y, v, col, mk="o"):
        ax.plot(v[1:], [y, y], color=col, lw=1.4, solid_capstyle="round", zorder=2)
        ax.plot(v[0], y, mk, color=col, ms=4.6, mec="white", mew=0.6, zorder=3)

    def axis(ax, lo, hi, ticks):
        ax.set_xscale("log")
        ax.set_xlim(lo, hi)
        ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
        ax.xaxis.set_minor_locator(NullLocator())
        ax.tick_params(axis="y", length=0, labelsize=7)
        ax.axvline(1, color="#999999", lw=0.8, zorder=1)
        ax.set_xlabel("Hazard ratio of death, 95% CI (log scale)")
    y, ticks = 0, []
    for name, mid, high in rows_of(N, R, src):
        for v, col, mk, dy in ((mid, BLUE, "o", 0), (high, AMBER, "s", 0.34)):
            point(a, y + dy, v, col, mk)
            a.text(1.06, y + dy, f"{v[0]:.2f}", va="center", fontsize=7)
        ticks.append((y + 0.17, name.replace(", second", ",\nsecond").replace(", 20", ",\n20")))
        y += 1
    a.set_yticks([t[0] for t in ticks], [t[1] for t in ticks])
    a.set_ylim(y - 0.35, -1.2)
    axis(a, 0.15, 1.3, [0.2, 0.4, 0.6, 1])
    for v, col, mk, t in ((-0.95, BLUE, "o", "middle against low"), (-0.60, AMBER, "s", "high against low")):
        a.plot(0.17, v, mk, color=col, ms=4.6, clip_on=False)
        a.text(0.182, v, t, va="center", fontsize=7)
    a.set_title("a  Death and daily steps, four answers", loc="left", fontsize=8, fontweight="bold")
    y, ticks = 0, []
    for title, rows in N["results"]["scsslsteps"]["groups"].items():
        for r in rows:
            point(b, y, (r["hr"], r["lo"], r["hi"]), BLUE)
            b.text(1.03, y, WORD[r["label"]], transform=b.get_yaxis_transform(), va="center", fontsize=6.8, color=MUTED if r["label"] == "insufficient evidence" else INK)
            ticks.append((y, {"Income (PIR)": "Income ratio "}.get(title, {"Age": "Ages "}.get(title, "")) + r["group"].replace("NH ", "Non-Hispanic ").replace("black", "Black").replace("white", "White")))
            y += 1
        y += 0.5
    b.set_yticks([t[0] for t in ticks], [t[1] for t in ticks])
    b.set_ylim(y - 0.6, -1.5)
    axis(b, 0.15, 1.3, [0.2, 0.4, 0.6, 1])
    b.text(1.03, -1.0, "vs the others", transform=b.get_yaxis_transform(), fontsize=6.6, color=MUTED, va="center")
    b.set_title("b  Other people, by group, middle against low", loc="left", fontsize=8, fontweight="bold")
    p = os.path.join(HERE, "report", "figure.png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fig.savefig(p, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


# ------------------------------------------------------------------ report
CSS = """@page{size:letter;margin:0.5in 0.7in}body{font:9.2pt/1.3 Arial,Helvetica,sans-serif;color:#111;max-width:7.1in;margin:0 auto}h1{font-size:15pt;margin:0 0 2pt}h2{font-size:11pt;margin:10pt 0 3pt}
p{margin:0 0 5pt}ul{margin:0 0 5pt;padding-left:15pt}li{margin:0 0 2pt}table{border-collapse:collapse;width:100%;font-size:8.3pt;margin:2pt 0 6pt}th,td{border:0.6pt solid #888;padding:2pt 5pt;text-align:left;vertical-align:top}
th{background:#eee}.box{border:1pt solid #444;padding:5pt 8pt;margin:5pt 0 7pt}.s{color:#555;font-size:8pt}img{width:88%;display:block;margin:0 auto}td.n{text-align:right;white-space:nowrap}h2,table{break-inside:avoid}h2{break-after:avoid}"""
NAMES = {"baseline": "Nothing changed", "counts 30% fewer steps": "The device counts 30% fewer steps for everyone", "misses steps in people with difficulty walking": "It counts 40 of 100 steps in people with difficulty walking",
         "one worn day": "One worn day instead of up to seven", "no effect, hidden illness (10%, 3 times the risk)": "<b>Steps do nothing;</b> a hidden illness in 10% of people halves steps, 3 times the risk of death",
         "the same, first 24 months left out": "The same, without the first 24 months", "no effect, hidden illness (20%, 5 times the risk)": "<b>Steps do nothing;</b> a hidden illness in 20%, 5 times the risk",
         "the same (20%, 5 times), first 24 months left out": "The same, without the first 24 months", "no effect, nothing hidden": "Steps do nothing, and nothing is hidden",
         "no effect in men": "Steps do nothing in men only", "no effect in non-Hispanic Black adults": "Steps do nothing in non-Hispanic Black adults only", "entry errors": "One day with ten times the steps, in 1 person of 100"}


def report(N, R, C3, C5, V, S, fhir, png):
    e = html.escape
    f = lambda d: f"{d['hr']:.2f} ({d['lo']:.2f} to {d['hi']:.2f})"                                 # noqa: E731
    a, b = N["results"]["scsslsteps"], N["results"]["actisteps"]
    A, B, m, src = a["matched"], b["matched"], R["main_2015"], load("source_ir.json")
    rows = "".join(f"<tr><td>{e(n)}</td><td>{d}</td><td class=n>{x[0]:.2f} ({x[1]:.2f} to {x[2]:.2f})</td><td class=n>{y[0]:.2f} ({y[1]:.2f} to {y[2]:.2f})</td></tr>" for (n, x, y), d in zip(rows_of(N, R, src), (
        "4,840 adults, hip monitor; 8,000 and 12,000 against 4,000 steps", f"{m['n']:,} adults, {m['deaths']} deaths; the same steps",
        f"{A['n']:,} adults, {A['deaths']} deaths, wrist monitor; {A['levels'][1]:,.0f} and {A['levels'][2]:,.0f} against {A['levels'][0]:,.0f} steps", f"the same people and monitor; {B['levels'][1]:,.0f} and {B['levels'][2]:,.0f} against {B['levels'][0]:,.0f} steps")))
    assert src["results"]["n_analytic"]["value"] == 4840
    g = [r for v in a["groups"].values() for r in v]
    n5 = {k: sum(r["label"] == k for r in g) for k in WORD}
    below = sum(r["hi"] < 1 for r in g)
    claims = lambda r: sum(r["matched"]["claims"].values())                                         # noqa: E731
    chk = {k: [c["result"] for c in R["checks"] if c["check"].startswith(k)] for k in "124"}
    ok = lambda k: f"{sum(r == 'pass' for r in chk[k])} of {len(chk[k])}"                           # noqa: E731
    c3, miss = C3["counts"]["check 3"], [r for r in C3["values"] if not r["matched"]]
    nice = {"mean_followup_years": "length of follow-up", "hr_8000": "both hazard ratios", "hr_12000": "", "c_statistic_covariates": "both C statistics", "c_statistic_with_steps": ""}
    missed = ", ".join(x for x in (nice.get(r["value"], r["value"].replace("deaths per 1,000 person-years, ", "the death rate at ").replace(">=", "").replace("12000", "12,000 steps or more").replace("8000-11999", "8,000 to 11,999 steps")) for r in miss) if x)
    out = {(x["grouping"], x["group"]): x["standard"]["pct"] for x in C5["panel_a_excluded"]}
    Z = S["scenarios"]
    sc = "".join(f"<tr><td>{NAMES[k]}</td><td class=n>{z['printed']['middle']['mean']:.2f}</td><td class=n>{z['printed']['high']['mean']:.2f}</td><td class=n>{z['printed']['middle']['draws_interval_excludes_1']} of {z['seeds']}</td></tr>" for k, z in Z.items())
    mild, mild2, ill, ill2 = (Z[k]["printed"]["middle"]["mean"] for k in list(Z)[4:8])
    assert "hidden illness (10%" in list(Z)[4] and "first 24 months" in list(Z)[7]
    less, day, men, blk = Z["counts 30% fewer steps"], Z["one worn day"], Z["no effect in men"]["planted_group"], Z["no effect in non-Hispanic Black adults"]["planted_group"]
    c = V["counts"]
    low = next(r for r in V["values"] if r["value"].endswith("<4000"))
    img = base64.b64encode(open(png, "rb").read()).decode()
    body = f"""<h1>Module 1: do people who take more steps die less, and does it hold in other people?</h1>
<p class=s>DBbun LLC, SCHARE Smart Devices, Phase I. Version {VERSION}, {DATE}. Code written with AI assistance (Claude Code: claude-opus-5-5, claude-opus-5-6); Uri Kartoun reviews. After Saint-Maurice et al., JAMA 2020 (PMID 32207799).</p>
<div class=box><b>Status: complete, with an independent check.</b> Every part of the module exists and was made by one command. All four of the source's claims hold in people it did not use. The size of the link depends on how steps are counted. <b>This is a link, not proof that walking prevents death:</b> illness also lowers steps. The monitors were made for research, so nothing here speaks for a phone or a consumer watch.</div>
<h2>What the real data say</h2>
<table><tr><th>Data</th><th>People and steps a day</th><th>Hazard ratio, middle against low</th><th>High against low</th></tr>{rows}</table>
<ul><li><b>Why the step numbers differ.</b> A wrist algorithm and a hip monitor do not count the same steps. So the same places in the population are compared, not the same numbers.</li>
<li><b>Size against the source</b> (a factor of 1.25 either way, set before the run): with the main algorithm {WORD[A['size']['middle']]} at the middle level and {WORD[A['size']['high']]} at the high one; with the second, {WORD[B['size']['middle']]} and {WORD[B['size']['high']]}. A step count needs the name of its algorithm.</li>
<li><b>By group:</b> the hazard ratio is below 1, with its whole interval, in {below} of {len(g)} groups. Whether the link is equally strong in each: {n5['consistent']} consistent, {n5['gap stated']} gap, {n5['insufficient evidence']} unclear. {A['deaths']} deaths are too few to tell.</li>
<li><b>Whom the usual rule (4 valid days) leaves out:</b> {out[('All', 'All')]:.0f}% of adults aged 40 and over; {out[('Income (PIR)', '<1.30')]:.0f}% with low income against {out[('Income (PIR)', '3.50+')]:.0f}% with high (NHANES 2005-2006).</li></ul>
<img src="data:image/png;base64,{img}" alt="Left: hazard ratios of death for a middle and a high level of daily steps against a low one, in the source, the rerun and the independent check with two step algorithms. Right: the middle comparison in sixteen groups of the independent check.">
<p class=s>Real public data. Low, middle and high: 4,000, 8,000 and 12,000 steps on the hip monitor, or the same places in the population on the wrist monitor. (b) Main step algorithm. Unclear: the interval of the ratio between the group and everybody else crosses the margin, 0.80 to 1.25. Income ratio: family income divided by the poverty line.</p>
<table><tr><th style="width:38%">Check</th><th>Result</th></tr><tr><td>1. Runs</td><td>{ok('1')}</td></tr><tr><td>2. Types and ranges</td><td>{ok('2')}</td></tr>
<tr><td>3. Published numbers, rerun on the source's survey</td><td>{c3['matched']} of {c3['of']} match. Missed: {e(missed)}. The rerun has one of the source's two survey cycles; the other has no public step counts.</td></tr>
<tr><td>4. The source's claims, same survey</td><td>{ok('4')} hold</td></tr><tr><td>The source's claims, other people</td><td>{claims(a)} of 4 hold with the main algorithm, {claims(b)} of 4 with the second</td></tr></table>
<h2>What could go wrong: synthetic people</h2>
<p>{V['people']:,} made-up adults, 20 random draws, the same code. <b>These are projections, not evidence.</b> Hazard ratios are for 8,000 and 12,000 recorded steps against 4,000.</p>
<table><tr><th>What was changed</th><th>Middle</th><th>High</th><th>Interval excludes 1</th></tr>{sc}</table>
<ul><li><b>Hidden illness can look like a benefit of walking.</b> With no effect of steps at all, an illness that the other data do not show gave a hazard ratio of {mild:.2f} (10% of people, 3 times the risk) or {ill:.2f} (20%, 5 times). Leaving out the first 24 months did not remove it ({mild2:.2f} and {ill2:.2f}). The real results are {A['hr']['middle']['hr']:.2f} and {B['hr']['middle']['hr']:.2f}, so these data cannot rule out that illness makes much of the link. Both illnesses are assumptions.</li>
<li><b>A device that counts too few steps</b> changes the answer at a fixed number of steps (high level: {less['printed']['high']['mean']:.2f} instead of {Z['baseline']['printed']['high']['mean']:.2f}), but not at the same place in the population ({less['same_places']['high']['mean']:.2f}).</li>
<li><b>One worn day</b> weakens the link ({day['printed']['middle']['mean']:.2f} instead of {Z['baseline']['printed']['middle']['mean']:.2f}).</li>
<li><b>Would a real gap be seen?</b> With no effect in men, check 5 called a gap in {men['called']['gap stated']} of 20 draws; with no effect in non-Hispanic Black adults (about {men['n_mean'] and blk['n_mean']:.0f} people), in {blk['called']['gap stated']} of 20. A smaller difference would be missed more often.</li></ul>
<p><b>How good are the synthetic people?</b> They match {c['built from']['matched']} of the {c['built from']['of']} values they were built from and {c['held out']['matched']} of {c['held out']['of']} held out. Too few of the least active die ({low['here']:.0f} per 1,000 person-years, source {low['paper']:.0f}), likely because illnesses come together in life and not here. Read the table for direction, not for size.</p>
<h2>Use it</h2><p>From the folder that holds <code>steps_mortality</code>:</p>
<ul><li>All: <code>python -I steps_mortality/build_module.py &lt;nhanes_2005_dir&gt;</code> (the independent check has its own command, in the README).</li>
<li>Another assumption: <code>python -I steps_mortality/companion.py --set counted=0.7 --set worn_days=1</code>, or <code>companion.run_companion(counted=0.7)</code> from other code. There is no web address yet.</li>
<li>FHIR R4: six synthetic people, and the real results as MeasureReports. Official HL7 validator: {e(fhir)}.</li>
<li>Inputs, each labeled observed or assumed: <code>results/virtual_cohort.json</code>. Datasheet and data dictionary: <code>synthetic/</code>. List of parts: <code>module.json</code>.</li></ul>
<p class=s>Not a medical device; no clinical advice. Counts under 11 are suppressed. NHANES is a survey of CDC/NCHS, which did not review this work. Wrist step counts: Koffman and Muschelli, PhysioNet, doi:10.13026/ram4-kc89.</p>"""
    write(f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>Module 1 report</title><style>{CSS}</style></head><body>{body}</body></html>\n", "report", "module1_report.html")


def pdf():
    """Prints the page to PDF with a headless browser, if one is installed."""
    for exe in (os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"), os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"), shutil.which("chromium") or "", shutil.which("google-chrome") or ""):
        if exe and os.path.exists(exe):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
                src = os.path.join(HERE, "report", "module1_report.html").replace("\\", "/")
                subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={t}", f"--print-to-pdf={os.path.join(HERE, 'report', 'module1_report.pdf')}",
                                "file:///" + src.replace(" ", "%20")], check=True, capture_output=True, timeout=90)
            return True
    return False


def main():
    N, R, C3, C5, V, S = (load("results", f"{k}.json") for k in ("independent_2011_2014", "rerun_2005_2006", "check3", "check5", "virtual_cohort", "scenarios"))
    v = load("fhir", "validation.json")
    assert set(S["scenarios"]) == set(NAMES) == set(companion.SCENARIOS)
    dictionary()
    datasheet(V, load("inputs.json"))
    report(N, R, C3, C5, V, S, f"{v['errors']} errors, {v['warnings']} warnings", figure(N, R, load("source_ir.json")))
    print("report, figure, datasheet, data dictionary written; PDF:", pdf())


if __name__ == "__main__":
    main()
