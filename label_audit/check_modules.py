"""Do the three modules built by hand now carry the audit's labels? The modules and labels.py calculate them separately.

DBbun LLC, SCHARE Smart Devices, Phase I prototype. Written with AI assistance (Claude Code, claude-opus-5-6);
Uri Kartoun reviews. Reads only result files; no data, no model.

Run:  python -I -X utf8 label_audit/check_modules.py
"""
import json
import os
import sys

MODS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORD = {"consistent": "consistent", "gap stated": "gap", "insufficient evidence": "unclear"}


def load(*path):
    with open(os.path.join(MODS, *path), encoding="utf-8") as f:
        return json.load(f)


def compare(audit, rows, key, rounding):
    """Labels, old labels, and the difference with its interval, up to the module's rounding."""
    wrong = [] if len(audit) == len(rows) else [f"{len(rows)} rows, audit {len(audit)}"]
    for a, (group, r) in zip(audit, rows):
        d = r.get(key)
        same = a["group"] == group and WORD[r["label"]] == a["new"] and WORD[r["label_before_correction"]] == a["old"] and (d is None) == ("difference" not in a)
        if same and d:
            same = all(abs(d[k] - a[v]) <= rounding for k, v in (("est", "difference"), ("lo", "lo"), ("hi", "hi")))
        if not same:
            wrong.append(group)
    return wrong


def main():
    parts = {p["name"]: p["rows"] for p in load("label_audit", "results", "labels.json")["parts"]}
    audit = lambda start: next(v for k, v in parts.items() if k.startswith(start))
    groups = lambda t: [(r["group"], r) for rows in t["groups"].values() for r in rows]
    cuff, own = load("bp_cuff", "results", "reproduction.json")["check5"], load("bp_cuff", "results", "automated_cuff.json")["by_automated_cuff"]
    late, early = load("steps_mortality", "results", "independent_2011_2014.json")["results"], load("steps_mortality", "results", "check5.json")["panel_b"]
    todo = [("Automated cuff against", [(r["group"], r) for r in cuff], "difference_from_others", 0.0501),
            ("Automated cuff, by", [(k, r) for k, r in own.items() if "sbp" in r], "difference_from_others", 0.0501),
            ("GMI", [(r["group"], r) for r in load("cgm_gmi", "results", "rerun.json")["check5"]], "difference_from_others", 0.00501),
            ("Steps and mortality, 2011-2014, main", groups(late["scsslsteps"]), "ratio_to_others", 0.0006),
            ("Steps and mortality, 2011-2014, second", groups(late["actisteps"]), "ratio_to_others", 0.0006),
            ("Steps and mortality, 2005-2006, standard", groups(early["standard"]), "ratio_to_others", 0.0006),
            ("Steps and mortality, 2005-2006, wear-aware", groups(early["wear-aware"]), "ratio_to_others", 0.0006)]
    bad = 0
    for name, rows, key, rounding in todo:
        wrong = compare(audit(name), rows, key, rounding)
        bad += len(wrong)
        n = [WORD[r["label"]] for _, r in rows]
        print(f"{name}: {len(rows)} labels, {n.count('consistent')} consistent, {n.count('gap')} gap, {n.count('unclear')} unclear; different from the audit: {wrong or 'none'}")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
