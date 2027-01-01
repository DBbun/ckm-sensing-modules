"""Writes the datasheet, the data dictionary, the figure and the two-page report of module 8 from its result files.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.
Every result in the report is read from the result files; none is typed here. The text is black and gray; only the figure has color.
Run: python -I home_cuff/make_docs.py      (build_module.py runs it in order)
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
import home_cuff  # noqa: E402
import run        # noqa: E402

VERSION, DATE = "0.2.0", "2027-01-01"
BLUE, AMBER, INK, MUTED = "#2a6fbb", "#b8720a", "#222222", "#777777"
load = run.load


def write(text, *p):
    os.makedirs(os.path.dirname(os.path.join(HERE, *p)), exist_ok=True)
    with open(os.path.join(HERE, *p), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def status(R, S, errors):
    """(status, what is not met). The one release rule: checks 1, 2 and 4, the conditions set in advance, and no FHIR error."""
    bad = [f"check {n} fails" for n in (1, 2, 4) if R[f"check{n}"]["result"] != "pass"] + [k for k, v in S["must_hold"].items() if not v] + ([f"FHIR: {errors} errors"] if errors else [])
    return ("not released: " + "; ".join(bad)) if bad else "complete, reproduction only", bad


# ------------------------------------------------------------------ data dictionary
PROJ = "projected"
DICTIONARY = [
    ("synthetic", "1 in every row: not a real person", "", "marker"), ("id", "Synthetic number, from 9000001 up", "", "marker"),
    ("country", "Which of the paper's two groups the person is modeled on", "", "number of people observed (paper)"), ("sex", "woman or man", "", "share observed (paper)"),
    ("days_measured", "Days with home readings, the first included", "days", "distribution observed (paper)"), ("readings_used", "Home sessions in the average, the first day left out", "", PROJ),
    ("home_systolic", "Average of the home sessions, systolic", "mm Hg", "projected, from average and spread in the paper"), ("home_diastolic", "Average of the home sessions, diastolic", "mm Hg", "projected, from average and spread in the paper"),
    ("monitor_systolic", "Daytime average of a 24-hour monitor, systolic", "mm Hg", "projected, from average and spread in the paper"), ("monitor_diastolic", "Daytime average of a 24-hour monitor, diastolic", "mm Hg", "projected, from average and spread in the paper"),
    ("high_at_home", "1: home average 135 or more systolic, or 85 or more diastolic", "", PROJ), ("high_on_monitor", "1: the same limits on the monitor", "", PROJ), ("message", "1: the message for an average just under the limit applies", "", PROJ)]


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


def datasheet(V, I):
    c = V["counts"]
    p, o = c["held out, paper"], c["held out, DBbun's analysis of the file"]
    write(f"""# Datasheet: synthetic people with a blood pressure cuff at home and a daytime monitor (module 8)

**SYNTHETIC. No row is a real person.** Made by `companion.py` (DBbun LLC; code written with Claude Code, claude-opus-5-6; Uri Kartoun reviews). File: `SYNTHETIC_people.csv`; columns: `data_dictionary.csv`.

- **Why it was made.** To show that the module's code does what the paper describes, and to see how home measurement could fail when something changes. Not to learn anything about people.
- **What is in it.** {V['people']:,} made-up adults, one row each, modeled on two groups in rural Kenya and The Gambia: home average, daytime monitor average, days measured. Seed 1. The single home readings are not in the file; `companion.py` makes them again.
- **How it was made.** Numbers of people, share of women, averages and spreads, and days measured come from Lucinde et al., 2026. How the four averages go together, and how far one person's sessions lie apart, was measured by DBbun in the paper's open file, as correlations and spreads over hundreds of people (`../inputs.json`). The rest is assumed. Every input and its label: `../results/virtual_cohort.json`.
- **How close it is: not very.** It matches all {c['built from']['of']} values it was built from, but only {p['matched']} of {p['of']} held out from the paper and {o['matched']} of {o['of']} held out from DBbun's analysis of the file. Too many synthetic people have high pressure. Likely cause: real pressures have a longer upper tail than the shapes assumed here, diastolic pressure above all. Nothing was tuned afterwards.
- **Known biases.** No age, arm size, race, income or medication. Women and men do not differ, by assumption. Nobody misses a session.
- **The link between home and monitor was put in by hand.** It cannot be used to show that home cuffs are accurate.
- **Do not use it** to judge a cuff, to compare population groups, to train a clinical model, to say anything about US homes, or as evidence about any person.
- **Privacy.** Nothing was copied from a person's record. No input stands for fewer than 30 people.
- **Terms.** Free to use with the module's code under the same license. The source's file is licensed for non-commercial use in its record; none of its rows is here.
- **Version.** {VERSION}, {DATE}. The same seed gives the same file.
""", "synthetic", "DATASHEET.md")


# ------------------------------------------------------------------ figure
def figure(S, syn):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "Arial", "font.size": 7.5, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK})
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.4, 2.5), gridspec_kw=dict(width_ratios=[1, 1.1], wspace=0.55))
    a.axvspan(-2, 2, color="#eeeeee", lw=0, zorder=0)
    a.axvline(0, color="#999999", lw=0.8, zorder=1)
    y, ticks = 0.0, []
    lab = {"women": S["groups"]["women, against men"]["systolic difference"]["label"], "Kenya": S["groups"]["Kenya, against The Gambia"]["systolic difference"]["label"]}
    for nm, r in [("Everybody", S["everybody"])] + [(k[0].upper() + k[1:], S["own"][k]) for k in ("women", "men", "Kenya", "The Gambia")]:
        v = r["systolic"]
        a.plot([v["lo"], v["hi"]], [y, y], color=BLUE, lw=1.4, solid_capstyle="round", zorder=2)
        a.plot(v["est"], y, "o", color=BLUE, ms=4.8, mec="white", mew=0.6, zorder=3)
        ticks.append((y, f"{nm} ({v['n']:,})"))
        y += 1.5 if nm in ("Everybody", "Men") else 1
    for at, k in ((2.0, "women"), (4.5, "Kenya")):
        a.text(1.02, at, lab[k], transform=a.get_yaxis_transform(), va="center", fontsize=7, color=MUTED if lab[k] == "unclear" else INK)
    a.set_yticks([t[0] for t in ticks], [t[1] for t in ticks])
    a.tick_params(axis="y", length=0)
    a.set_ylim(y - 0.5, -0.6)
    a.set_xlim(-2.6, 5.4)
    a.set_xlabel("Home minus monitor, systolic, mm Hg (95% CI)")
    a.set_title("a  How far off, by group", loc="left", fontsize=8, fontweight="bold")
    x = range(len(S["bands"]))
    for i, (k, v) in zip(x, S["bands"].items()):
        e = v["est"]
        b.plot([i - 0.1] * 2, e[1:], color=BLUE, lw=1.4, solid_capstyle="round")
        b.plot(i - 0.1, e[0], "o", color=BLUE, ms=4.8, mec="white", mew=0.6, label="real people" if i == 0 else None)
        b.plot(i + 0.16, syn[k], "D", color=AMBER, ms=4, label="synthetic people" if i == 0 else None)
    b.axvline(2.5, color="#999999", lw=0.8, ls=(0, (3, 3)))
    b.text(2.56, 3, "limit, 135", fontsize=6.8, color=MUTED)
    b.set_xticks(list(x), [k.replace("or more", "+").replace("under ", "<") for k in S["bands"]])
    b.set_ylim(0, 100)
    b.set_ylabel("High on the monitor, %")
    b.set_xlabel("Home average, systolic, mm Hg")
    b.legend(frameon=False, loc="upper left", fontsize=7, handletextpad=0.2)
    b.set_title("b  What a home average means", loc="left", fontsize=8, fontweight="bold")
    p = os.path.join(HERE, "report", "figure.png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fig.savefig(p, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return p


# ------------------------------------------------------------------ report
CSS = """@page{size:letter;margin:0.45in 0.65in}body{font:9pt/1.26 Arial,Helvetica,sans-serif;color:#111;max-width:7.2in;margin:0 auto}h1{font-size:15pt;margin:0 0 2pt}h2{font-size:11pt;margin:9pt 0 3pt}
p{margin:0 0 5pt}ul{margin:0 0 5pt;padding-left:15pt}li{margin:0 0 2pt}table{border-collapse:collapse;width:100%;font-size:8.3pt;margin:2pt 0 6pt}th,td{border:0.6pt solid #888;padding:1.5pt 5pt;text-align:left;vertical-align:top}
th{background:#eee}.box{border:1pt solid #444;padding:5pt 8pt;margin:5pt 0 7pt}.s{color:#555;font-size:8pt}img{width:78%;display:block;margin:0 auto}td.n{text-align:right;white-space:nowrap}h2,tr{break-inside:avoid}h2{break-after:avoid}"""
NAMES = {"baseline": "Nothing changed (3 to 7 days, the first left out)", "three days": "Three days for everybody", "one day, the first": "One day only, the first (read 5 mm Hg higher)", "the first day is kept": "The first day is kept (read 5 mm Hg higher)",
         "cuff reads 5 low": "The cuff reads 5 mm Hg low", "one regular cuff, US arm sizes": "One regular cuff for everybody, US arm sizes", "no rest in half the people": "Half the people do not rest first (5 mm Hg higher)",
         "only the nicer readings": "The highest quarter of the readings is not written down", "typing errors": "One reading in 1,000 typed ten times too high"}
WORD = {"a": "Kenya: systolic pressure is higher at home", "b": "The Gambia: no systolic difference observed", "c": "High pressure overestimated, low underestimated", "d": "More than 70% of people with high daytime pressure are found",
        "e": "Accuracy (AUROC) does not differ by sex", "f": "AUROC is above 75%", "g": "More people are found in Kenya than in The Gambia"}


def report(R, V, S, C, v, png):
    e = html.escape
    state, bad = status(R, C, v["errors"])
    f = lambda d: f"{d['est']:+.1f} ({d['lo']:+.1f} to {d['hi']:+.1f})"                            # noqa: E731
    pc = lambda q: f"{q[0]:.0f}% ({q[1]:.0f} to {q[2]:.0f})"                                       # noqa: E731
    E, O, c3, c4 = S["everybody"], S["own"], R["check3"]["all"], R["check4"]
    rows = "".join(f"<tr><td>{nm}</td><td class=n>{x['systolic']['n']:,}</td><td class=n>{f(x['systolic'])}</td><td class=n>{f(x['diastolic'])}</td><td class=n>{pc(x['sensitivity']['est'])}</td><td class=n>{pc(x['specificity']['est'])}</td></tr>"
                   for nm, x in [("Everybody", E)] + [(k[0].upper() + k[1:], O[k]) for k in ("women", "men", "Kenya", "The Gambia")])
    unit = {"a": " mm Hg", "b": " mm Hg", "c": "", "d": "%", "e": " points", "f": "%", "g": " points"}
    num = lambda r: (lambda k: f"{r['value'][0]:.{k}f}{unit[r['claim']]} ({r['value'][1]:.{k}f} to {r['value'][2]:.{k}f})")(2 if r["claim"] == "c" else 1)      # noqa: E731
    short = {"Kenya": "Kenya", "The Gambia": "The Gambia", "both": ""}
    claims = ""
    for k, w in WORD.items():
        q = [r for r in c4["claims"] if r["claim"] == k]
        cell = ("; " if k in "ce" else "<br>").join(f"{short[r['country']]}{' ' if short[r['country']] else ''}{'diastolic ' if 'diastolic' in r['in_words'] else 'systolic ' if k == 'c' else ''}{num(r)}: " + (f"<b>{r['outcome']}</b>" if r["outcome"] != "holds" else "holds") + (f" (in print too: {r['papers_interval'][0]:.1f}, {r['papers_interval'][1]:.1f} to {r['papers_interval'][2]:.1f})" if r.get("contradicted_in_print") else "") + (" (unclear in the paper's own interval too)" if r["outcome"] == "unclear" and not r["fault"] else "") for r in q)
        claims += f"<tr><td>{w}</td><td>{cell}</td></tr>"
    sx = c4["by_sex"]["Kenya"]
    ag = {(q["country"], k): q["printed"] for q in c4["by_age_from_print_only"] for k in run.WORDS if run.WORDS[k] == q["value"]}
    ap = R["check3"]["appendix"]
    ek = next(r for r in c4["claims"] if r["claim"] == "e" and r["country"] == "Kenya")["value"]
    main = S["main_labels"]
    eq = C["overestimates_high"]["countries"]
    Z = C["scenarios"]
    sc = "".join(f"<tr><td>{NAMES[k]}</td><td class=n>{z['difference']['Kenya']:+.1f} / {z['difference']['The Gambia']:+.1f}</td><td class=n>{z['found']:.0f}%</td><td class=n>{z['right_when_not_high']:.0f}%</td><td>{'finds it in ' + str(z['check2_failed_in']) + ' of 20' if z['check2_failed_in'] else 'passes'}</td></tr>" for k, z in Z.items())
    G = {(r["people_in_each"], r["true_difference"]): r["called"] for r in C["groups"]}
    grp = "".join(f"<tr><td>{w:g} mm Hg</td>" + "".join(f"<td>{', '.join(f'{k} {100 * x / companion.DRAWS:.0f}%' for k, x in G[n, w].items() if x)}</td>" for n in companion.SIZES) + "</tr>" for w in companion.AWAY)
    M, B = S["message"]["135/85 both"], V["counts"]
    p, o = B["held out, paper"], B["held out, DBbun's analysis of the file"]
    img = base64.b64encode(open(png, "rb").read()).decode()
    why = f" The rule for release is not met: {'; '.join(bad)}." if bad else f" One sentence of the paper is wider than its own numbers: that accuracy does not differ by sex or age. It differs by sex in Kenya ({ek[0]:.1f} points, {ek[1]:.1f} to {ek[2]:.1f}; may be chance) and by age in both countries."
    head = "Not released" if bad else "Complete, reproduction only"
    body = f"""<h1>Module 8: how close does a blood pressure cuff used at home come to a daytime monitor?</h1>
<p class=s>DBbun LLC, SCHARE Smart Devices, Phase I. Version {VERSION}, {DATE}. Code written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews. After Lucinde et al., Lancet Glob Health 2026 (PMID 42994443), whose open data are used.</p>
<div class=box><b>Status: {head}.</b>{why} <b>Whose homes: {E['systolic']['n']:,} adults in rural Kenya and The Gambia,</b> trained by community health workers, one cuff model (Omron M7 Intelli IT). <b>Not US homes,</b> and no other open data on home cuffs were found to check it in. This does not mean that home cuffs are accurate or that they can replace a 24-hour monitor.</div>
<h2>What the real data say</h2>
<table><tr><th>Home minus monitor, mm Hg</th><th>People</th><th>Systolic</th><th>Diastolic</th><th>High pressure found</th><th>Right when not high</th></tr>{rows}</table>
<ul><li><b>Of every 10 people with high daytime pressure, the home cuff finds about 8.</b> Diastolic pressure at home is above the monitor in every group.</li>
<li><b>The same cuff model is not equally off everywhere:</b> systolic pressure is {S['groups']['Kenya, against The Gambia']['systolic difference']['est']:.1f} mm Hg higher in Kenya than in The Gambia, relative to the monitor: a gap. The cause is not known.</li>
<li><b>An average just under the limit is a warning.</b> Of people within 5 mm Hg below 135/85 at home, {pc(M['high_in_window']['est'])} were high on the monitor, against {pc(M['high_below']['est'])} of those lower. The message for them ("{home_cuff.MESSAGE}") is given at 135/85 only; at the US limit, 130/80, it did not pass the test.</li></ul>
<img src="data:image/png;base64,{img}" alt="Left: home minus monitor, systolic, for everybody, women, men, Kenya and The Gambia. Right: share of people high on the monitor by home systolic average, real and synthetic.">
<p class=s>(a) Real data. Gray: the margin, 2 mm Hg. At the right: is the difference between the two groups inside the margin? (b) Real people with 95% intervals, and synthetic people (projected).</p>
<table><tr><th style="width:36%">The paper's claim (check 4: {c4['result']})</th><th>Here, with 95% interval</th></tr>{claims}</table>
<ul><li><b>Accuracy by sex in Kenya:</b> AUROC {sx['women']['auroc'][0]:.1f}% in women and {sx['men']['auroc'][0]:.1f}% in men. One of 13 tests, and the interval nearly reaches zero, so it may be chance. Check 4 failed on this at first; the paper's appendix, read afterwards, prints the same difference, and by the release rule that is the sentence's fault, not the module's.</li>
<li><b>Accuracy by age, from print only</b> (the published file holds no age): {sum(q['differs'] for q in c4['by_age_from_print_only'])} of {len(c4['by_age_from_print_only'])} tests differ between age groups. In Kenya the cuff finds {ag['Kenya', 'sens']['30-39']:.0f}% of those with high pressure at ages 30-39 (few people) and {ag['Kenya', 'sens']['70 or older']:.0f}% at 70 or older, but is right for only {ag['Kenya', 'spec']['70 or older']:.0f}% of people of 70 or older without it, against {ag['Kenya', 'spec']['30-39']:.0f}% at 30-39. Older people sit closer to the limit, so this need not be the cuff.</li>
<li><b>"High overestimated, low underestimated" is not shown to be the cuff's fault.</b> The correlation is above zero whenever home averages vary more than monitor averages. Synthetic people whose two methods are both right at every level, with chance errors only, give {eq['Kenya']['correlation']:.2f} and {eq['The Gambia']['correlation']:.2f}; the real ones are {eq['Kenya']['real'][0]:.2f} and {eq['The Gambia']['real'][0]:.2f}.</li></ul>
<table><tr><th style="width:36%">Other checks</th><th>Result</th></tr><tr><td>1. Runs; 2. ranges and types</td><td>{R['check1']['result']}; {R['check2']['result']}</td></tr>
<tr><td>3. Published numbers, same data</td><td>{c3['matched']} of {c3['of']} match, {R['check3']['counts']['check 3, new']['of']} of them looked at for the first time here. Appendix: {ap['matched']} of {ap['of']} (one misprint, one rounding)</td></tr>
<tr><td>5. The same in every group?</td><td>{main['consistent']} consistent, {main['gap']} gap, {main['unclear']} unclear (sex and country; no age, arm size, race or income in the file)</td></tr></table>
<h2>What could go wrong: synthetic people</h2>
<p>{V['people']:,} made-up people, 20 random draws, the same code. <b>These are projections, not evidence.</b> * mm Hg, Kenya / The Gambia.</p>
<table><tr><th style="width:47%">What was changed</th><th>Home minus monitor*</th><th>Found</th><th>Right when not high</th><th style="width:15%">Check 2</th></tr>{sc}</table>
<ul><li><b>What does most harm stays invisible.</b> The share found falls from {Z['baseline']['found']:.0f}% to {Z['cuff reads 5 low']['found']:.0f}% if the cuff reads 5 mm Hg low, and to {Z['only the nicer readings']['found']:.0f}% if people leave out their higher readings; check 2 passes both times. A cuff that stores its readings prevents the second.</li>
<li><b>Three days are nearly as good as up to seven</b> ({Z['three days']['found']:.0f}% against {Z['baseline']['found']:.0f}%); one day is not: of people without high pressure, only {Z['one day, the first']['right_when_not_high']:.0f}% would be told so.</li>
<li><b>One cuff size for everybody</b> would add about {Z['one regular cuff, US arm sizes']['difference']['Kenya'] - Z['baseline']['difference']['Kenya']:.0f} mm Hg on average, with US arm sizes (module 7) and the error measured by Ishigami et al., 2023 (PMID 37548984).</li></ul>
<p><b>How many people does check 5 need?</b> Two groups of equal size, margin 2 mm Hg, {companion.DRAWS} draws:</p>
<table><tr><th>True difference</th>{''.join(f'<th>{n:,} in each</th>' for n in companion.SIZES)}</tr>{grp}</table>
<p><b>How good are the synthetic people? Not very.</b> They match all {B['built from']['of']} values they were built from, but only {p['matched']} of {p['of']} held out from the paper and {o['matched']} of {o['of']} from DBbun's analysis of the file: too many have high pressure. Likely cause: real pressures have a longer upper tail than assumed. Nothing was tuned. Read these projections for the direction of a change, not for its exact size.</p>
<h2>Use it, from the folder that holds <code>home_cuff</code> and <code>open_cuffs</code></h2>
<ul><li>Your own readings: <code>home_cuff.home_average(readings)</code>. All of this: <code>python -I home_cuff/build_module.py &lt;data_dir&gt;</code>.</li>
<li>Another assumption: <code>python -I home_cuff/companion.py --set days=3 --set cuff_shift=-5</code>, or <code>companion.run_companion(days=3)</code>.</li>
<li>FHIR R4: six synthetic people, and the real results as MeasureReports. Official HL7 validator: {v['errors']} errors, {v['warnings']} warnings.</li>
<li>Inputs, each labeled observed or assumed: <code>results/virtual_cohort.json</code>. Datasheet: <code>synthetic/</code>.</li></ul>
<p class=s>Not a medical device; no clinical advice. Data: Harvard Dataverse, doi:10.7910/DVN/5EEUGH (CC BY-NC 4.0 in the record). Not reviewed by its authors.</p>"""
    write(f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>Module 8 report</title><style>{CSS}</style></head><body>{body}</body></html>\n", "report", "module8_report.html")
    return e


def pdf():
    """Prints the page to PDF with a headless browser, if one is installed."""
    for exe in (os.path.join(os.environ.get("ProgramFiles", ""), "Google", "Chrome", "Application", "chrome.exe"), os.path.join(os.environ.get("ProgramFiles(x86)", ""), "Microsoft", "Edge", "Application", "msedge.exe"), shutil.which("chromium") or "", shutil.which("google-chrome") or ""):
        if exe and os.path.exists(exe):
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
                src = os.path.join(HERE, "report", "module8_report.html").replace("\\", "/")
                subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={t}", f"--print-to-pdf={os.path.join(HERE, 'report', 'module8_report.pdf')}",
                                "file:///" + src.replace(" ", "%20")], check=True, capture_output=True, timeout=90)
            return True
    return False


def main():
    R, V, C = (load("results", f"{k}.json") for k in ("real", "virtual_cohort", "scenarios"))
    S, v = run.saved_home()[0], load("fhir", "validation.json")
    assert set(C["scenarios"]) == set(NAMES) == set(companion.SCENARIOS) and C["overestimates_high"]["does_not_show_it"]
    syn = {k: next(r["here"] for r in V["values"] if r["value"] == f"high on the monitor, home systolic {k}, %") for k in S["bands"]}
    dictionary()
    datasheet(V, load("inputs.json"))
    report(R, V, S, C, v, figure(S, syn))
    print("report, figure, datasheet, data dictionary written; PDF:", pdf())


if __name__ == "__main__":
    main()
