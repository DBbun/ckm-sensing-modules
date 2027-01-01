"""One-page card for each public module: what it is for, what it is not for, the data, results by group, limits.

DBbun LLC, SCHARE Smart Devices, Phase I. Written with AI assistance (Claude Code, claude-opus-5-6); Uri Kartoun reviews.

    python -I -X utf8 module_cards/make_cards.py          writes cards/*.md and cde_map.csv
    python -I -X utf8 module_cards/make_cards.py test     builds them again and checks them; writes nothing

Every result in a card is read from the module's own result files by N(...). Numbers typed by hand (years, ages, limits that
define a measure, identifiers) stand in TYPED; the test fails on any other number. Group labels come from ../label_audit,
which holds the corrected ones. Nothing is computed from a person's data here.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import cde_map  # noqa: E402

READ = set()                     # every number printed through N


def J(rel):
    folder, rest = rel.split("/", 1)
    with open(os.path.join(cde_map.place(folder), rest), encoding="utf-8") as f:
        return json.load(f)


def N(x, dec=0, sign=False):
    s = f"{x:+,.{dec}f}" if sign else f"{x:,.{dec}f}"
    if float(s.replace(",", "")) == 0:
        s = s.replace("-", "").replace("+", "")
    READ.add(s.lstrip("+-"))
    return s


def ci(d, dec, est="est"):
    return f"{N(d[est], dec)} ({N(d['lo'], dec)} to {N(d['hi'], dec)})"


LABELS = {p["name"]: p for p in J("label_audit/results/labels.json")["parts"]}
CLAIMS = J("label_audit/results/claims.json")["rows"]


def names(part, label):
    out = []
    for r in part["rows"]:
        if r["new"] == label:
            out.append(nice(r))
    return ", ".join(out) or "none"


def nice(r):
    """The group's name as a reader needs it, with what it is a group of."""
    g, of = r["group"], r["grouping"].lower()
    if of == "age":
        g = f"ages {g}".replace("60+", "60 and over")
    elif of == "income" or g.startswith("PIR"):
        g = "income " + g.replace("PIR ", "") + ("" if "poverty" in g else " times poverty")
    elif of == "bmi":
        g = f"body mass index {g}"
    g = NICE.get(g, g)
    READ.update(re.findall(r"\d[\d,.]*\d|\d", g))
    return g


NICE = {"Other or multiracial": "other or multiracial", "Visits 4+": "4 or more healthcare visits a year", "Diabetes no": "without diabetes", "Diabetes yes": "with diabetes",
        "BMI 25-29.9": "BMI 25 to 29.9", "BMI 30+": "BMI 30 or more", "Cuff extra-large": "extra-large mercury cuff", "Cuff large": "large mercury cuff", "Cuff adult": "adult mercury cuff",
        "Men": "men", "Women": "women", "Some college": "some college"}


def by_group(part, dec, unit, what):
    """Counts, and every gap with its interval."""
    c = part["new"]
    n = c["consistent"] + c["gap"] + c["unclear"]
    L = [f"**{what}** ({N(n)} labels): {N(c['consistent'])} consistent, {N(c['gap'])} gap, {N(c['unclear'])} unclear. With all labels looked at together: "
         f"{N(part['new_all_together']['consistent'])}, {N(part['new_all_together']['gap'])}, {N(part['new_all_together']['unclear'])}."]
    for r in part["rows"]:
        if r["new"] == "gap":
            other = "the other sensor" if r["grouping"].startswith("Sensor") else "everybody else"
            L.append(f"- Gap: {nice(r)}, {N(r['difference'], dec, True)} {unit} against {other} ({N(r['lo'], dec)} to {N(r['hi'], dec)}).")
    return L


def claims(module):
    from collections import Counter
    c = Counter(r["outcome"] for r in CLAIMS if r["module"] == module)
    return c, sum(c.values())


# ---------------------------------------------------------------- the three modules made by hand
def cuff():
    r, m, a, msg = J("bp_cuff/results/reproduction.json"), J("bp_cuff/module.json"), J("bp_cuff/results/automated_cuff.json"), None
    g = r["agreement"]
    t = g["Total"]
    low = min((k for k in g if k != "Total"), key=lambda k: g[k]["htn"]["sens"])
    low2 = min((k for k in g if k != "Total"), key=lambda k: g[k]["st2"]["sens"])
    READ.update(re.findall(r"\d+", low + " " + low2))
    xl = a["by_automated_cuff"]["Cuff extra-large"]
    return dict(
        title="Automated cuff against mercury", version=m["version"], status="complete, reproduction only", folder="bp_cuff",
        what="How far an automated upper-arm blood pressure cuff reads from a mercury device in the same person, and whether the distance is the same in every group.",
        use=["To see in which groups an automated cuff may need a second reading or another check.",
             "To plan a test of a home cuff: which groups, which cuff sizes, how large a difference matters."],
        dont=["Not for judging a home cuff. The device was a clinic model used by trained staff.",
              "Not for diagnosing or treating anyone, and not for correcting a person's reading.",
              "Not for saying that race, sex or arm size causes a difference: they go together in these data."],
        data=f"NHANES 2017-2018, a national survey; public files. {N(t['n'])} adults with both kinds of reading ({N(r['flow']['with_3_readings_both'])} for mean differences). Device: Omron HEM-907XL.",
        source="Ostchega et al., 2022, PMC9745726, and Ostchega et al., 2021, PMID 34125665",
        results=[f"Mercury minus automated, systolic: {ci(r['mean_difference']['Overall']['sbp'], 1)} mm Hg; diastolic: {ci(r['mean_difference']['Overall']['dbp'], 1)}.",
                 f"Finding hypertension (130/80 or more, or taking medicine for it): of 100 people who have it by mercury the cuff finds {N(t['htn']['sens'])}; of 100 who do not, it is right for {N(t['htn']['spec'])}. Lowest: ages {low.replace('-', ' to ')}, {N(g[low]['htn']['sens'])} of 100. People who take medicine count as found by both devices, which raises the first number.",
                 f"Finding pressure of 140/90 or more, medicine not counted: {N(t['st2']['sens'])} of 100 found, {N(t['st2']['spec'])} of 100 right. Lowest: {low2.lower() if low2.startswith('Other') else low2}, {N(g[low2]['st2']['sens'])} of 100.",
                 f"By the automated device's own extra-large cuff ({N(xl['n'])} people): {ci(xl['sbp'], 1)} mm Hg lower than mercury."],
        groups=by_group(LABELS["Automated cuff against mercury (mm Hg)"], 1, "mm Hg", "The systolic difference by group, limit 2 mm Hg"),
        unclear="Unclear: " + names(LABELS["Automated cuff against mercury (mm Hg)"], "unclear") + ".",
        missing="American Indian and Alaska Native adults and Native Hawaiian and Pacific Islander adults are inside \"other or multiracial\". Rural adults are not marked. Children are not included.",
        limits=["Reproduction only. In open data on another device its main findings did not carry over: they hold for this device and this survey only (see the module's README).",
                "The share of high readings that are truly high (precision) is not given: the source does not report it.",
                "Corrected twice: which cuff the text speaks about (2026-12-24) and the group labels (2026-12-29)."],
        made="Code written by Claude Code (claude-opus-5-5, claude-opus-5-6); no language model runs inside the module.")


def gmi():
    r = J("cgm_gmi/results/rerun.json")
    ag, s, was = r["agreement_main"], r["sensor_comparison"], r["agreement_main_before_correction"]
    th, srt = r["by_mean_glucose"]["thirds_of_mean_glucose"], J("cgm_gmi/results/scenarios.json")
    G = {(x["people_in_the_group"], x["true_difference"]): x["called"] for x in srt["groups"]}
    p = LABELS["GMI against HbA1c (points)"]
    return dict(
        title="Glucose management indicator from a glucose sensor", version=r["version"], status="complete, tested only on people the source did not study", folder="cgm_gmi",
        what="How close the glucose management indicator (GMI), worked out from a continuous glucose sensor, comes to the HbA1c blood test in the same person.",
        use=["To see how often the sensor's number and the blood test disagree, and by how much.", "To compare two sensors worn by the same people.",
             "To plan a larger test by group."],
        dont=["Not for replacing an HbA1c test, and not for diagnosing diabetes.", "Not for saying that the number works equally well in every group: the data are too small to tell.",
              "One of the two datasets (CGMacros) is licensed for non-commercial use only."],
        data=f"BIG IDEAs and CGMacros, open on PhysioNet. {N(r['agreement_main']['>=0.5']['n'])} people with at least 7 days of data, some with diabetes, most without. Sensors: Dexcom G6 and Abbott Libre Pro.",
        source="Bergenstal et al., 2018, PMC6196826, and Battelino et al., 2019, PMC6973648",
        results=[f"GMI minus HbA1c: {ci(r['bias_gmi_minus_a1c'], 2, 'mean')} points on average.",
                 f"They differ by 0.5 points or more in {N(ag['>=0.5']['pct'])}% of people ({N(ag['>=0.5']['lo'])} to {N(ag['>=0.5']['hi'])}); the source found 28% in people with diabetes.",
                 f"The difference is about the same at low, middle and high glucose: {N(th['lower']['mean'], 2)}, {N(th['middle']['mean'], 2)} and {N(th['upper']['mean'], 2)} points.",
                 f"In the same {N(s['libre_minus_dexcom_gmi']['n'])} people, Libre gives {N(-s['libre_minus_dexcom_gmi']['mean'], 2)} points less than Dexcom."],
        groups=by_group(p, 2, "points", "GMI minus HbA1c by group, limit 0.5 points"),
        unclear=f"Unclear: all the other groups. In {N(p['too_few'])} of the {N(len(p['rows']))} labels one side has fewer than 30 people.",
        missing="Groups with fewer than 11 people are not shown. People without internet, a phone or a way to join a study are not in the data.",
        limits=["Records of about 8 to 10 days; the source asks for more.", "HbA1c was measured once, when people joined.",
                f"The limit for groups is wide: a true difference of 0.4 points between groups would be called consistent in {N(G[300, 0.4]['consistent'])} of 100 simulated draws with 300 people.",
                f"Corrected on 2027-01-01, after the results were known: differences are no longer rounded before they are counted ({N(was['>=0.5']['pct'])}% before, {N(ag['>=0.5']['pct'])}% now), and the statement that the number is worse for people with normal glucose is withdrawn.",
                "Group labels corrected on 2026-12-29."],
        made="Code written by Claude Code (claude-opus-5-5, claude-opus-5-6); no language model runs inside the module.")


def home():
    r, m, h = J("home_cuff/results/real.json"), J("home_cuff/module.json"), next(iter(J("open_cuffs/results/home.json").values()))
    o, g, msg, v = h["own"], h["groups"], h["message"]["135/85 both"], J("home_cuff/results/virtual_cohort.json")["counts"]
    c4, c3 = r["check4"], r["check3"]
    e = next(x for x in c4["claims"] if x["claim"] == "e" and x["country"] == "Kenya")["value"]
    age = next(x["printed"] for x in c4["by_age_from_print_only"] if x["country"] == "Kenya" and x["value"].startswith("specificity"))
    t3 = lambda q, dec=0: f"{N(q[0], dec)} ({N(q[1], dec)} to {N(q[2], dec)})"                        # noqa: E731
    pc = lambda q: f"{N(q[0])}% ({N(q[1])} to {N(q[2])})"                                            # noqa: E731
    L = lambda d: f"{N(d['consistent'])} consistent, {N(d['gap'])} gap, {N(d['unclear'])} unclear"    # noqa: E731
    k, w = g["Kenya, against The Gambia"]["systolic difference"], g["women, against men"]["systolic difference"]
    held = [v[x] for x in v if x != "built from"]
    return dict(
        title="Blood pressure cuff used at home, against a daytime monitor", version=m["version"], status=m["status"], folder="home_cuff",
        what="How close the average of a few days of home readings comes to the daytime average of a 24-hour monitor in the same person, and how many people with high pressure it finds.",
        use=["To turn single home readings into a person's average by the study's rule: the first day left out, at least 3 days.", "To see what an average just under the limit can hide.", "To plan a test of home cuffs in US homes: which groups, and how many people."],
        dont=["Not for saying how well a cuff works in US homes, or in people who were not trained.", "Not for replacing a 24-hour monitor, and not for diagnosing high blood pressure.", "The data record is licensed for non-commercial use only."],
        data=f"Harvard Dataverse, doi:10.7910/DVN/5EEUGH; {N(r['people'])} adults aged 30 and over in rural Kenya and The Gambia, trained by community health workers. Cuff: Omron M7 Intelli IT. These are the study's own data: a match shows that the code does what the study did.",
        source="Lucinde et al., 2026, PMC13852338",
        results=[f"Home minus monitor, systolic: {ci(h['everybody']['systolic'], 1)} mm Hg; Kenya {ci(o['Kenya']['systolic'], 1)}, The Gambia {ci(o['The Gambia']['systolic'], 1)}.",
                 f"Of 100 people with high daytime pressure the home cuff finds {t3(h['everybody']['sensitivity']['est'])}; of 100 without, it is right for {t3(h['everybody']['specificity']['est'])}.",
                 f"Of people less than 5 mm Hg under 135/85 at home, {pc(msg['high_in_window']['est'])} were high on the monitor; of those lower, {pc(msg['high_below']['est'])}.",
                 f"Printed values matched: {N(c3['all']['matched'])} of {N(c3['all']['of'])}, and {N(c3['appendix']['matched'])} of {N(c3['appendix']['of'])} more from the appendix."],
        groups=[f"**Home minus monitor and share found, by sex and country:** {L(h['main_labels'])}. With all labels looked at together: the same.",
                f"- Gap: Kenya, {N(k['est'], 1, True)} mm Hg against The Gambia ({N(k['lo'], 1)} to {N(k['hi'], 1)}), limit 2 mm Hg."],
        unclear=f"Unclear among others: women, {N(w['est'], 1, True)} mm Hg against men ({N(w['lo'], 1)} to {N(w['hi'], 1)}). Women are read {N(o['women']['systolic']['est'], 1)} and men {N(o['men']['systolic']['est'], 1)} above the monitor.",
        missing="People in US homes, people who were not trained, and people with fewer than 3 days of readings. The public file holds no age, arm size, race, ethnicity or income.",
        limits=[f"The study says that accuracy does not differ by sex or age group. Its own numbers do not support that: in Kenya AUROC is {N(e[0], 1)} points higher in women ({N(e[1], 1)} to {N(e[2], 1)}; it may be chance), and among people without high pressure the cuff is right for {N(age['30-39'])}% at ages 30-39 and {N(age['70 or older'])}% at 70 or older (from print only).",
                "The module failed its own release rule on that sentence at first. The status changed when the study's appendix, read afterwards, printed the same difference.",
                f"The simulated people are not close: {N(sum(x['matched'] for x in held))} of {N(sum(x['of'] for x in held))} held-out values match. Read the scenarios for direction, not size."],
        made="Code written by Claude Code (claude-opus-5-6); no language model runs inside the module.")


def steps():
    i, c, r = J("steps_mortality/results/independent_2011_2014.json")["results"], J("steps_mortality/results/check5.json"), J("steps_mortality/results/rerun_2005_2006.json")
    a, b = i["scsslsteps"]["matched"], i["actisteps"]["matched"]
    s, HID = J("steps_mortality/results/scenarios.json")["scenarios"], "no effect, hidden illness (20%, 5 times the risk)"
    p = LABELS["Steps and mortality, 2011-2014, main step method (ratio of hazard ratios)"]
    out = {(x["grouping"], x["group"]): x["standard"] for x in c["panel_a_excluded"]}
    e = lambda k: f"{N(out[k]['pct'])}%"                                                            # noqa: E731
    hr = lambda d: ci(d, 2, "hr")                                                                   # noqa: E731
    return dict(
        title="Daily steps and mortality", version=r["version"], status="complete, with an independent check", folder="steps_mortality",
        what="How strongly the number of daily steps goes together with the risk of dying in the years after, in adults 40 and over.",
        use=["To test whether the published link holds in other people, years and devices.", "To see whom a rule for valid days leaves out, before using it in a study."],
        dont=["Not for predicting how long a person will live, and not for telling a person how many steps to take.",
              "Not proof that walking more prevents death: illness can also lower steps.", "Not for step counts from a phone or a consumer watch: only research monitors were used."],
        data=f"Built on NHANES 2005-2006 (hip monitor, {N(r['main_2015']['n'])} adults, {N(r['main_2015']['deaths'])} deaths). Checked on NHANES 2011-2014, which the source did not use (wrist monitor, {N(a['n'])} adults, {N(a['deaths'])} deaths).",
        source="Saint-Maurice et al., 2020, PMID 32207799",
        results=[f"Independent check, about 8,000 against 4,000 steps (matched levels): hazard ratio {hr(a['hr']['middle'])}; the source has 0.49.",
                 f"With a second way of counting steps from the same monitor: {hr(b['hr']['middle'])}, outside the limit for agreement. The step algorithm has to be named with every result.",
                 f"Rerun on the source's own survey: {hr(r['main_2015']['hr_vs_4000']['8000'])}."],
        groups=by_group(p, 2, "", "The link by group, limit a factor of 1.25") +
               ["", f"**Whom the usual rule (4 valid days) leaves out:** {e(('All', 'All'))} of adults 40 and over; {e(('Income (PIR)', '<1.30'))} of those with low income against {e(('Income (PIR)', '3.50+'))} with high; {e(('Race and ethnicity', 'NH black'))} of non-Hispanic Black against {e(('Race and ethnicity', 'NH white'))} of non-Hispanic White adults."],
        unclear="Unclear means that the data cannot tell. The hazard ratio is below 1 in every group.",
        missing="American Indian and Alaska Native adults, Native Hawaiian and Pacific Islander adults and rural adults cannot be told apart in the public files. People who used a wheelchair or could not walk got no monitor in 2005-2006.",
        limits=["Observational data.", "The rerun uses one of the source's two survey cycles.", f"Simulated people show that a hidden illness alone, with no effect of steps, could give a hazard ratio of {N(s[HID]["printed"]["middle"]["mean"], 2)}. The data cannot rule this out.", "Group labels corrected on 2026-12-29."],
        made="Code written by Claude Code (claude-opus-5-5, claude-opus-5-6); no language model runs inside the module.")


def heart():
    d, r = J("resting_hr/results/lifesnaps.json"), J("resting_hr/results/rerun.json")
    a, b, k = d["main"], r["main"], d["maker"]["minus_open_rule"]
    n = lambda m, v: N(sum(c["verdict"] == v for c in m["claims"]))                                 # noqa: E731
    g, words = a["groups"], {"consistent": 0, "gap stated": 0, "insufficient evidence": 0}
    for x in g:
        words[x["label"]] += 1
    s4, s3, real = a["claims"][3], a["claims"][2], d["real_nights"]["S3"]
    return dict(
        title="Resting heart rate from a consumer smartwatch", version="0.2.0", status="prototype; does not meet DBbun's release rule", folder="resting_hr",
        what="A daily resting heart rate from a smartwatch by an open, published rule, and how far it lies from the number the maker shows.",
        use=["To compute the same number from any watch that gives heart rate and activity every minute.", "To see how much the number depends on the formula and on nights without the watch."],
        dont=["Not for judging one person's heart, and not an alarm.", "Not a test of accuracy: these data have no outside reference.", "Not for mixing the maker's number with the open one: they are two definitions."],
        data=f"Fitbit Sense in both. LifeSnaps, open on Zenodo: {N(a['people'])} volunteers in Europe, {N(a['valid_dates'])} valid dates. CGMacros, open on PhysioNet: {N(b['people'])} adults in California, {N(b['valid_dates'])} valid dates; non-commercial use only.",
        source="Speed et al., 2023, PMC10146540, and Quer et al., 2020, PMC7001906",
        results=[f"LifeSnaps: {n(a, 'holds')} of {N(len(a['claims']))} published claims hold, {n(a, 'not certain')} are unclear, {n(a, 'does not hold')} are contradicted. CGMacros: {n(b, 'holds')}, {n(b, 'not certain')} and {n(b, 'does not hold')}.",
                 f"The maker's number is {ci(k, 1, 'value')} beats a minute above the open rule, for the same {N(k['n'])} people and dates.",
                 f"Leaving out the nights raises the open rule's number by {ci(a['night_missing']['change'], 1, 'value')} beats (LifeSnaps) and {ci(b['night_missing']['change'], 1, 'value')} (CGMacros).",
                 f"Unclear, and in the source's abstract: that most lowest values fall between 03:00 and 07:00 ({N(s4['value'])}%, {N(s4['lo'])} to {N(s4['hi'])}), and that the rate is lower at night than by day ({ci(s3, 1, 'value')} with fixed night hours; {ci(real, 1, 'value')} with the logged sleep)."],
        groups=[f"**The change when the night is missing (limit 2 beats), the maker's number minus the open rule (limit 2 beats) and the dates dropped by a 20-hour rule (limit 5 points)**, LifeSnaps, by sex, age and body mass index ({N(len(g))} labels): {N(words['consistent'])} consistent, {N(words['gap stated'])} gap, {N(words['insufficient evidence'])} unclear."],
        unclear=f"Consistent: the two age groups, for the first two measures. CGMacros: all {N(len(b['groups']))} labels are unclear.",
        missing="LifeSnaps does not record race, ethnicity, skin tone or health conditions; people were recruited around universities, and just over half are under 30. CGMacros does not record skin tone.",
        limits=["One maker and one model of watch.", f"In {N(d['clock']['people_with_a_shifted_date'])} people of LifeSnaps the clock of the heart rate was off by whole hours on some or all dates; it was corrected by a rule written before the run, from steps, activity and sleep.",
                "The authors of the open rule worked for the owner of the watch's maker, which paid for their study.", "No simulated people and no standard export yet."],
        made="Code written by Claude Code (claude-opus-5-6); no language model runs inside the module.")


# ---------------------------------------------------------------- the three modules made by the engine
def engine(folder, title, what, use, dont, data, limits, extra):
    m, r5, v = J(f"{folder}/module.json"), J(f"{folder}/results/check5.json"), J(f"{folder}/results/check3.json")
    t, lo = v["tally"], r5["left_out"]
    c, n = claims(folder)
    days, left = LABELS[f"{folder}: by days worn"], LABELS[f"{folder}: who is left out (percentage points)"]
    held = f"{N(c['held'])} hold" + (f", {N(c['held in part'])} hold in part and {N(c['contradicted in part'])} are contradicted in part" if c["held in part"] else "")
    return dict(
        title=title, version=m["version"], status=m["status"], folder=folder, what=what, use=use, dont=dont, data=data(r5), source=f"{m['source']['title']} ({m['source']['pmcid']})",
        results=[f"Published values that came out the same: {N(t['consistent'])} of {N(sum(t.values()))}.", f"Of {N(n)} claims, tested as widely as the paper words them, {held}."] + extra(r5),
        groups=by_group(left, 1, "points", f"Whom the study's rule leaves out ({N(lo['overall']['value'])}% of the people examined at the study's ages), limit 5 points") + [""] +
               by_group(days, 2, "", "The measure by number of days worn, limit a factor of 1.25"),
        unclear="Unclear for being left out: " + names(left, "unclear") + ".",
        missing=("American Indian and Alaska Native people, Native Hawaiian and Pacific Islander people and rural people cannot be told apart in the public files."),
        limits=["Reproduction on the study's own data, not an independent check."] + limits,
        made=f"Made by DBbun's engine with one command. Language model: {m['model_calls'][0]['answered_model']} ({N(len(m['model_calls']))} calls while building, none when the module runs).")


def youth():
    s = lambda r, i: f"{N(r['statistics'][i]['overall']['value'])} minutes"                         # noqa: E731
    return engine("activity_youth_6_19", "Active minutes of children and teenagers, from a hip monitor",
        "Minutes a day of moderate and vigorous activity at ages 6 to 19, by age, sex and race and ethnicity, from a monitor worn at the hip.",
        ["To compare groups of children in a survey, with the study's own cut points.", "To see what other rules for valid days or other cut points would change."],
        ["Not for judging one child's activity.", "Not for consumer trackers or wrist devices.", "Not for saying why groups differ."],
        lambda r: f"NHANES 2003-2006, public files; {N(r['statistics'][0]['overall']['n'])} children and teenagers with at least 4 valid days.",
        ["\"No clear difference\" at ages 16 to 19 is not proof that the groups are alike.", "Only Mexican American, non-Hispanic Black and non-Hispanic White youth: the source has no other groups."],
        lambda r: [f"Average: {s(r, 0)} a day; males {s(r, 1)}, females {s(r, 2)}."])


def agesex():
    return engine("movement_wrist_age_sex", "Daily movement by age and sex, from a wrist monitor",
        "How much adults move in a day by age and sex, from a wrist monitor worn day and night, in MIMS units (a measure of movement that does not depend on the maker).",
        ["As a national reference for groups of adults measured with the same kind of monitor and the same units.", "To see what another rule for valid days would change."],
        ["Not for judging one person's day.", "Not for consumer watches: their numbers are not MIMS units.", "Not for steps or calories."],
        lambda r: f"NHANES 2011-2014, public files; {N(sum(e['n'] for e in J('movement_wrist_age_sex/results/check3.json')['estimates'] if e['id'].startswith('mims_mean')))} adults aged 20 and over with at least one valid day.",
        ["The module's own file records its claims as held; tested as widely as worded, some are not. The corrected outcomes are in `../label_audit/README.md` and are the ones given here.",
         "The source does not report by race and ethnicity or income, so the measure itself was not compared between those groups.",
         "The share left out was counted from age 3, although the module is about adults; from age 20 it is 19.3%."],
        lambda r: ["Contradicted in part: that activity falls with every step in age (women aged 30 to 39 move more than women aged 20 to 29), and that men and women are awake and wearing the monitor for a similar time."])


def week():
    s = lambda r, i: N(r["statistics"][i]["overall"]["value"])                                      # noqa: E731
    return engine("movement_wrist_week", "Movement on weekdays and at weekends, from a wrist monitor",
        "Whether adults move less at weekends than on weekdays, by group, from a wrist monitor worn day and night, in MIMS units.",
        ["To compare weekdays with weekends in groups of adults.", "To see what other rules for valid days would change."],
        ["Not for judging one person's week.", "Not for consumer watches: their numbers are not MIMS units.", "Not for people who need equipment to walk: the study left them out."],
        lambda r: f"NHANES 2011-2014, public files; {N(r['statistics'][0]['overall']['n'])} adults aged 20 and over with at least 4 valid days, one of them at a weekend.",
        ["**People who need special equipment to walk are left out by the study's own rule,** and the module repeats it. They move less, so the averages are slightly too high for all adults.",
         "Black adults and \"others\" are one group in the source.", "One sentence of the source also speaks of children, whom the module does not have."],
        lambda r: [f"All adults: {s(r, 0)} MIMS units on a weekday, {s(r, 1)} at a weekend."])


CARDS = {"steps_mortality": steps, "bp_cuff": cuff, "home_cuff": home, "cgm_gmi": gmi, "resting_hr": heart, "activity_youth_6_19": youth, "movement_wrist_age_sex": agesex, "movement_wrist_week": week}
SECTIONS = ["What it is for", "What it is not for", "Data", "Main results", "Results by group", "Who is not in the data", "Limits and corrections", "Fields that match SCHARE's core data elements", "How it was made"]


def fields(folder):
    s = {c: (e, v) for (m, c, e), v in cde_map.summary().items() if m == folder}
    if folder == "cgm_gmi":
        return "The simulated people file has no age, sex or other trait, because the paper reports nothing by group. HbA1c and the sensor's measures were not compared: one of the core elements not read yet may fit."
    if folder == "home_cuff":
        return "The simulated people file has one trait, sex, as woman or man. It is not yet in `../cde_map.csv`; in the other modules this column matches the core element in part."
    if not s:
        return "This module has no person-level file, so there is nothing to map."
    word = {"exact": "exact", "partial": "partial", "partial, some values not at all": "partial, some values not at all", "none": "no value fits"}
    return "Simulated people file: " + "; ".join(f"`{c}` to {e}: {word[v]}" for c, (e, v) in s.items()) + ". Value by value: `../cde_map.csv`."


def card(folder):
    d = CARDS[folder]()
    b = lambda xs: [f"- {x}" for x in xs]                                                           # noqa: E731
    body = [b(d["use"]), b(d["dont"]), [d["data"], "", f"Source study: {d['source']}."], b(d["results"]), d["groups"] + ["", d["unclear"]], [d["missing"]],
            b(d["limits"]), [fields(folder)], [d["made"] + " Uri Kartoun reviews."]]
    L = [f"# Module card: {d['title']}", "", f"DBbun LLC. Module `{folder}`, version {d['version']}. Status: {d['status']}. This card is written by `make_cards.py` from the module's result files; do not edit it by hand.", "", d["what"], ""]
    for h, x in zip(SECTIONS, body):
        L += [f"## {h}"] + x + [""]
    L += ["*Consistent: the group differs from everybody else by less than the limit, with 95% certainty. Gap: by more than the limit. Unclear: the data cannot tell; it does not mean that there is no difference.*", ""]
    return re.sub(r"(?<=\S)  +", " ", "\n".join(L))


# Numbers that may stand in a card without coming from a result file: years, ages, limits that define a measure, published values of the source, identifiers.
TYPED = {"95", "135/85", "at least 3 days", "fewer than 3 days", "aged 30", "24-hour", "ages 30-39", "at 70 or older", "less than 5 mm Hg", "10.7910/DVN/5EEUGH", "Omron M7", "2 mm", "1.25", "0.5 points", "0.4 points", "300 people", "130/80", "140/90", "of 100", "30 people", "11 people", "4 valid", "7 days", "8 to 10 days", "8,000 against 4,000", "0.49", "28%",
         "ages 6 to 19", "ages 16 to 19", "aged 20", "30 to 39", "20 to 29", "adults 40 and over", "below 1 in", "limit 5 points", "HEM-907", "Dexcom G6", "HbA1c", "100 people", "100 who", "03:00 and 07:00", "2 beats", "20-hour", "5 points", "under 30", "from age 3,", "from age 20 it is 19.3%", "4 valid days"}
PATTERNS = [r"PMC\d+", r"PMID \d+", r"NHANES \d{4}-\d{4}", r"\b20\d\d-\d\d-\d\d\b", r"\b20(03|05|11|17|18|19|20|21|22)\b(-20\d\d)?", r"claude-opus-5-[56]", r"2003.06|2011.2014", r"activity_youth_6_19"]


def loose_numbers(text):
    text = "\n".join(x for x in text.splitlines() if not x.startswith("Source study:"))
    text = re.sub(r"version \d+\.\d+\.\d+", " ", text)
    for p in PATTERNS:
        text = re.sub(p, " ", text)
    for t in sorted(TYPED, key=len, reverse=True):
        text = text.replace(t, " " if t != "95" else "95")
    if "-v" in sys.argv:
        print([text[max(0, m.start() - 30):m.end() + 20] for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", text) if m.group().rstrip(",") not in READ | {"95"}])
    return [n for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text) if n.rstrip(",") not in READ | {"95"}]


def test():
    bad = []
    counts = {}
    for folder in CARDS:
        READ.clear()
        text = card(folder)
        with open(os.path.join(HERE, "cards", folder + ".md"), encoding="utf-8") as f:
            if f.read() != text:
                bad.append(f"{folder}: the stored card differs from the one built now")
        bad += [f"{folder}: section missing: {s}" for s in SECTIONS if f"## {s}" not in text]
        bad += [f"{folder}: number without a source: {n}" for n in loose_numbers(text)]
        counts[folder] = (len(text.split()), len(READ))
        if "None" in text or "nan" in text.split():
            bad.append(f"{folder}: an empty value is printed")
    el = cde_map.elements()
    by_name = {e["name"]: e for e in el.values()}
    with open(os.path.join(HERE, "cde_map.csv"), encoding="utf-8", newline="") as f:
        stored = list(cde_map.csv.reader(f))
    if stored != [cde_map.FORMAT] + cde_map.rows():
        bad.append("cde_map.csv differs from the map built now")
    for m, c, v, e, i, to, code, match, note in stored[1:]:
        if e and by_name[e]["tinyId"] != i:
            bad.append(f"{m} {c}: wrong identifier")
        if to and to != "a number" and to not in [x["value"] for x in by_name[e]["values"]]:
            bad.append(f"{m} {c} {v}: {to!r} is not a value of the element")
        if match != "exact" and not note:
            bad.append(f"{m} {c} {v}: no note")
        if (match == "none") != (bool(e) and not to):
            bad.append(f"{m} {c} {v}: match and value do not agree")
    # A typed number that no one put in the list must be caught.
    READ.clear()
    if not loose_numbers(card("bp_cuff").replace("Not for diagnosing", "In 73.21% not for diagnosing")) == ["73.21"]:
        bad.append("the test does not catch a typed number")
    print("\n".join(bad) or "all checks passed", {k: f"{a} words, {b} numbers read" for k, (a, b) in counts.items()})
    return 1 if bad else 0


def main():
    os.makedirs(os.path.join(HERE, "cards"), exist_ok=True)
    for folder in CARDS:
        with open(os.path.join(HERE, "cards", folder + ".md"), "w", encoding="utf-8", newline="\n") as f:
            f.write(card(folder))
    cde_map.write(os.path.join(HERE, "cde_map.csv"))


if __name__ == "__main__":
    if "test" in sys.argv[1:]:
        sys.exit(test())
    main()
