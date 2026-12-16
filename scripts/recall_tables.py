#!/usr/bin/env python3
"""
The recall check's numbers, computed from the released answers. Standard library only.

    python3 scripts/recall_tables.py

Reads (data/6_recall/):
  phase6_results.csv         every answer of every finished Phase 6 run: the calibration set, then the 1,090
  human_review_votes.csv     the two reviewers' votes on each paper a top-3 run called relevant (and a tie-breaker's)
Writes (data/6_recall/):
  phase6_runs.csv            one row per run and answer (model + prompt version + test): both sets' numbers, the rank
  top_runs.csv               the top 3 (the rule below)
  papers_found.csv           the papers of the 1,090 that a top-3 run called relevant, with the human decision
  calibration_set.csv        its columns top_run_1 .. top_run_3 (each top run's answer; the other columns are kept)
  sample_1090.csv            the same columns, and which top runs called the paper relevant and what the coders decided
Running it again gives the same files.

THE RULE (as in scripts/recall/calibration_report2.py, which ranked the runs on the cluster):
  - Every finished run competes. A run = one run id x one answer (model + prompt version + test); the same answer run
    again is another run. Only prompt versions v8 and v9 compete (the versions run on the final-decision test).
  - Runs are ranked by calibration sensitivity only, highest first; equal sensitivity shares a rank. Specificity only
    orders the runs within a tie.
  - The top 3 = ranks 1 to 3 (a run tied with the third is in it too).
  - Sensitivity = the 80 relevant papers it called relevant. Specificity = the papers rejected after a full read it
    called not relevant (45 in the zero-shot test, 42 in the few-shot test, which does not grade its own 3 examples).
"""
import csv
import os
import sys
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction

YES, NO = "yes, is relevant", "no, not relevant"
CAL, SAMPLE = "calibration", "1090"
COMPETING_PROMPTS = ("v8", "v9")
TOP = 3
FORCED = "constrained after thinking"       # the model's thinking ran out: the answer was forced based on done work
RUN_COLUMNS = ["rank", "competes", "in_top_3", "place", "model", "prompt_version", "test", "run_id", "started",
               "run_of_this_answer", "calibration_TP", "calibration_FN", "sensitivity", "calibration_TN", "calibration_FP",
               "specificity", "calibration_forced", "sample_1090_decided", "sample_1090_called_relevant",
               "sample_1090_forced", "sample_1090_papers_called_relevant"]


def read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def pct(fr):
    return str((Decimal(fr.numerator) * 100 / Decimal(fr.denominator)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)) + "%"


def id_key(pid):
    return (pid[:1], int(pid[1:]) if pid[1:].isdigit() else 0)


def runs_from(results):
    """One record per run and answer, with both sets' numbers."""
    by = defaultdict(list)
    for r in results:
        by[(r["run_id"], r["model"], r["prompt_version"], r["test"])].append(r)
    runs = []
    for (run_id, model, prompt, test), rows in by.items():
        cal = [r for r in rows if r["set"] == CAL]
        smp = [r for r in rows if r["set"] == SAMPLE]
        tp = sum(r["ground_truth"] == YES and r["machine_output"] == YES for r in cal)
        fn = sum(r["ground_truth"] == YES and r["machine_output"] != YES for r in cal)
        tn = sum(r["ground_truth"] == NO and r["machine_output"] == NO for r in cal)
        fp = sum(r["ground_truth"] == NO and r["machine_output"] != NO for r in cal)
        runs.append({
            "run_id": run_id, "model": model, "prompt_version": prompt, "test": test, "started": rows[0]["started"],
            "TP": tp, "FN": fn, "TN": tn, "FP": fp,
            "sens": Fraction(tp, tp + fn) if tp + fn else Fraction(0), "spec": Fraction(tn, tn + fp) if tn + fp else Fraction(0),
            "cal_forced": sum(r["how"] == FORCED for r in cal), "n_sample": len(smp),
            "sample_yes": sorted((r["paper_id"] for r in smp if r["machine_output"] == YES), key=id_key),
            "sample_forced": sum(r["how"] == FORCED for r in smp),
            "answers": {(r["set"], r["paper_id"]): r["machine_output"] for r in rows},
        })
    # "run 2 of 3": the runs of the same answer (model, prompt version, test), by start time
    same = defaultdict(list)
    for r in runs:
        same[(r["model"], r["prompt_version"], r["test"])].append(r)
    for group in same.values():
        group.sort(key=lambda r: (r["started"], r["run_id"]))
        for i, r in enumerate(group, 1):
            r["run_of"] = f"run {i} of {len(group)}"
    # the rank: competing runs by sensitivity only; ties share a rank; specificity orders a tie
    comp = sorted((r for r in runs if r["prompt_version"] in COMPETING_PROMPTS),
                  key=lambda r: (-r["sens"], -r["spec"], r["started"], r["run_id"]))
    for i, r in enumerate(comp):
        r["rank"] = 1 + sum(1 for x in comp if x["sens"] > r["sens"])
    place = 0
    for r in comp:
        if r["rank"] <= TOP:
            place += 1
            r["place"] = f"#{place}"
    others = sorted((r for r in runs if r["prompt_version"] not in COMPETING_PROMPTS),
                    key=lambda r: (r["model"], r["prompt_version"], r["test"], r["started"]))
    return comp + others


def run_row(r):
    return [r.get("rank", ""), "yes" if "rank" in r else "no (prompt version not in the rule)", "yes" if "place" in r else "no",
            r.get("place", ""), r["model"], r["prompt_version"], r["test"], r["run_id"], r["started"], r["run_of"],
            r["TP"], r["FN"], f"{r['TP']}/{r['TP'] + r['FN']} = {pct(r['sens'])}", r["TN"], r["FP"],
            f"{r['TN']}/{r['TN'] + r['FP']} = {pct(r['spec'])}", r["cal_forced"], r["n_sample"], len(r["sample_yes"]),
            r["sample_forced"], "; ".join(r["sample_yes"])]


def human_decisions(votes):
    """paper -> {reviewers: [(who, vote, date)], tie: (who, vote, date) or None, decision}"""
    out = {}
    for v in votes:
        d = out.setdefault(v["paper_id"], {"reviewers": [], "tie": None})
        if v["role"] == "reviewer":
            d["reviewers"].append((v["reviewer"], v["vote"], v["date"]))
        elif v["role"] == "tie-breaker":
            d["tie"] = (v["reviewer"], v["vote"], v["date"])
    for pid, d in out.items():
        rv = [x[1] for x in d["reviewers"]]
        if len(rv) != 2:
            d["decision"] = f"open ({len(rv)} reviewer vote(s))"
        elif rv[0] == rv[1]:
            d["decision"] = "relevant" if rv[0] == "yes" else "not relevant"
        elif d["tie"]:
            d["decision"] = "relevant" if d["tie"][1] == "yes" else "not relevant"
        else:
            d["decision"] = "split, no tie-break yet"
    return out


def human_text(d):
    if not d:
        return ""
    s = "; ".join(f"{w}: {v}" for w, v, _d in d["reviewers"])
    if d["tie"]:
        s += f"; tie-breaker {d['tie'][0]}: {d['tie'][1]}"
    return s


def short(answer):
    return {YES: "yes", NO: "no"}.get(answer, answer)


def add_columns(path, new_cols, value_of):
    """Rewrite a per-paper table with the computed columns (replaced if already there); other columns are kept."""
    rows = read(path)
    if not rows:
        return
    header = [c for c in rows[0].keys() if c not in new_cols] + new_cols
    write(path, header, [[r.get(c, "") for c in header if c not in new_cols] + value_of(r) for r in rows])


def build(root, quiet=False):
    d = os.path.join(str(root), "data", "6_recall")
    results = read(os.path.join(d, "phase6_results.csv"))
    runs = runs_from(results)
    write(os.path.join(d, "phase6_runs.csv"), RUN_COLUMNS, [run_row(r) for r in runs])
    top = [r for r in runs if "place" in r]
    write(os.path.join(d, "top_runs.csv"), RUN_COLUMNS, [run_row(r) for r in top])

    votes = read(os.path.join(d, "human_review_votes.csv"))
    human = human_decisions(votes)
    titles = {r["paper_id"]: r for r in read(os.path.join(d, "sample_1090.csv"))}
    found = sorted({p for r in top for p in r["sample_yes"]}, key=id_key)
    rows = []
    for p in found:
        by = [r["place"] for r in top if p in r["sample_yes"]]
        t = titles.get(p, {})
        h = human.get(p)
        rows.append([p, t.get("title", ""), t.get("venue", ""), t.get("year", ""), "; ".join(by), len(by),
                     human_text(h), h["decision"] if h else "not reviewed"])
    write(os.path.join(d, "papers_found.csv"),
          ["paper_id", "title", "venue", "year", "called_relevant_by", "how_many_top_runs", "human_votes", "human_decision"], rows)

    cols = [f"top_run_{i}" for i in range(1, len(top) + 1)]
    add_columns(os.path.join(d, "calibration_set.csv"), cols,
                lambda r: [short(t["answers"].get((CAL, r["paper_id"]), "")) for t in top])
    add_columns(os.path.join(d, "sample_1090.csv"), cols + ["called_relevant_by", "human_votes", "human_decision"],
                lambda r: [short(t["answers"].get((SAMPLE, r["paper_id"]), "")) for t in top] +
                          ["; ".join(t["place"] for t in top if r["paper_id"] in t["sample_yes"]),
                           human_text(human.get(r["paper_id"])),
                           human[r["paper_id"]]["decision"] if r["paper_id"] in human else ""])
    reviewed_not_found = sorted(set(human) - set(found), key=id_key)
    found_not_reviewed = [p for p in found if p not in human]
    if not quiet:
        print(f"{len(runs)} runs x answers ({sum('rank' in r for r in runs)} compete); top {TOP}:")
        for r in top:
            print(f"  {r['place']} rank {r['rank']}  {r['model']} | prompt {r['prompt_version']} | {r['test']} | {r['run_of']} | "
                  f"sensitivity {r['TP']}/{r['TP'] + r['FN']} = {pct(r['sens'])} | specificity {r['TN']}/{r['TN'] + r['FP']} = "
                  f"{pct(r['spec'])} | {len(r['sample_yes'])} of {r['n_sample']:,} called relevant | {r['run_id']}")
        dec = defaultdict(list)
        for p in found:
            dec[human[p]["decision"] if p in human else "not reviewed"].append(p)
        print(f"papers of the 1,090 found by the top {TOP}: {len(found)}; coders' decision: " +
              "; ".join(f"{k}: {len(v)} ({', '.join(v)})" for k, v in sorted(dec.items())))
        if reviewed_not_found or found_not_reviewed:
            print(f"CHECK: reviewed but not found {reviewed_not_found}; found but not reviewed {found_not_reviewed}")
    return {"runs": runs, "top": top, "found": found, "human": human}


if __name__ == "__main__":
    build(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sys.exit(0)
