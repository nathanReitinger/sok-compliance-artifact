#!/usr/bin/env python3
"""
calibration_view.py -- EVERY finished Phase 6 run, ranked by calibration sensitivity, each with the papers of the
1,090 it called relevant; then what the same answers said on the two special papers. No GPU; reads files only.

  python3 calibration_view.py                   # every run; also saved (below)
  python3 calibration_view.py --top 3           # only ranks 1 to 3 (a run tied with the third is in too)
  python3 calibration_view.py --min-sens 95     # only runs with a calibration sensitivity of at least 95%

THE RANK (the same as calibration_report2.py):
  - Every finished run competes. A run = one run id x one answer (model + prompt version + test); prompt versions v8
    and v9 only (RULE_PROMPTS).
  - Ranked by calibration sensitivity only, highest first; runs with equal sensitivity share a rank. Specificity only
    orders the runs inside a tie.
  - "#n" = the run's place in this listing (the paper table names runs by it). "run 2 of 3" = the second run of that
    answer, by start time.
  - A run whose sets are not whole (e.g. made with --limit: not 80 relevant + 45 or 42 rejected papers of
    calibration_test.csv, or fewer papers of the 1,090 than the other runs) is listed apart, not ranked.
  - A reply that is neither yes nor no counts as wrong, as in relevance_qwen.py's metrics (on a relevant paper a
    miss, on a rejected one a false yes); such replies are listed. On the 1,090 it is not a yes: it is listed apart.

THE TWO SPECIAL PAPERS (recall/seed_special: 6010, the menstrual-app privacy-policy paper; 7000, Leaky Forms) are in
NO Phase 6 run: they are in neither the calibration set nor the 1,090 (Phase 2 batches 9 and 4). Only Phase 1 runs
decide them, in no metric. So for each answer this shows what the SAME answer said on them in Phase 1: the same model,
prompt version and test, and the same settings fingerprint (relevance_qwen.py's hash of the settings that change a
decision) as its Phase 6 runs. A Phase 1 run with another fingerprint is marked.

READS (relevance_runs/ next to this script, or --runs-dir):
  calibration_history.csv            the finished Phase 6 runs (one line per run, test and set)
  calibration/<run>/results.csv      their answers (checked against the history); details.csv: which were forced
  calibration/<run>/run_config.json  runs not finished yet (raw_outputs.jsonl: how far they are)
  run_history.csv, phase1/<run>/     the Phase 1 runs and their answers on the special papers
  phase2_manifest.csv, calibration_test.csv (in the folder that holds relevance_runs/): the titles
WRITES (relevance_runs/, or --out; nothing else):
  calibration_view.txt               what it prints
  calibration_view_runs.csv          one row per run: rank, numbers, its papers of the 1,090, the 2 special papers
  calibration_view_papers.csv        one row per paper of the 1,090 called relevant by a run shown, with one column
                                     per run (yes; yes* = forced; no)

Python 3.6 or newer; standard library only; no regular expressions.
"""

import argparse
import csv
from fractions import Fraction
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RULE_PROMPTS = ("v8", "v9")
YES = "yes, is relevant"
NO = "no, not relevant"
CAL, P2 = "calibration", "1090"
SPECIAL = "seed_special"                  # the ground-truth value of a special paper (relevance_qwen.py SPECIAL)
FORCED = "constrained after thinking"     # details.csv "how" of an answer the constrained step forced
MARK = Fraction(95, 100)                  # a calibration sensitivity under this is marked "under 95%"
WIDTH = 110
TITLE_CHARS = 72
OUTPUTS = ("calibration_view.txt", "calibration_view_runs.csv", "calibration_view_papers.csv")


# ---------------------------------------------------------------------------------------------------------------------
#  small helpers
# ---------------------------------------------------------------------------------------------------------------------

def say(text):
    """print, as UTF-8 whatever the terminal's locale (a title may hold any letter; Python 3.6 has no UTF-8 fallback)"""
    data = text.encode("utf-8", "replace")
    out = getattr(sys.stdout, "buffer", None)
    if out is None:
        sys.stdout.write(data.decode("utf-8"))
    else:
        out.write(data)
        out.flush()


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def num_key(s):
    s = str(s)
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def as_int(x):
    try:
        return int(str(x).strip())
    except ValueError:
        return 0


def pct(a, b):
    return "n/a" if not b else "%.1f%%" % (100.0 * a / b)


def rate(a, b):
    return "%d/%d = %s" % (a, b, pct(a, b))


def short_model(m):
    """Qwen/Qwen4-35B-A3B-FP8 -> Qwen4-35B-A3B-FP8 (a think-more label is kept)"""
    head, sep, tail = m.partition(" [")
    return head.split("/")[-1] + (" [" + tail if sep else "")


def stamp_of(run_id, started):
    """the run's start as YYYYMMDD-HHMMSS: its 'started' value, else the stamp in its run id"""
    if started:
        return started
    for part in reversed(run_id.split("_")):
        if len(part) >= 15 and part[:8].isdigit() and part[8] == "-":
            return part[:15]
    return ""


def arm_key(r):
    """(model, prompt version, test) of a results.csv or history row"""
    return (r.get("ML-model-used", ""), (r.get("prompt-version") or "v1").strip(), r.get("test", ""))


def answer_name(key):
    return "%s %s %s" % (short_model(key[0]), key[1], key[2])


def forced_of(path):
    """{(prompt version, test, paper number)} of the answers a run's details.csv says the constrained step forced"""
    out = set()
    for r in read_csv(path):
        if r.get("how") == FORCED:
            out.add(((r.get("prompt-version") or "v1").strip(), r.get("test", ""), r.get("paper number", "")))
    return out


def sens(u):
    """exact, so equal rates tie even when the denominators differ"""
    n = u["calTP"] + u["calFN"]
    return Fraction(u["calTP"], n) if n else Fraction(0)


def spec(u):
    n = u["calTN"] + u["calFP"]
    return Fraction(u["calTN"], n) if n else Fraction(0)


def table(rows, head):
    widths = [max(len(str(r[i])) for r in [head] + rows) for i in range(len(head))]
    out = ["  ".join(str(c).ljust(w) for c, w in zip(head, widths)).rstrip()]
    out.append("  ".join("-" * w for w in widths))
    for r in rows:
        out.append("  ".join(str(c).ljust(w) for c, w in zip(r, widths)).rstrip())
    return out


def wrap_list(label, items):
    """'label a, b, c', continued under the label's indent when longer than WIDTH"""
    indent = " " * (len(label) - len(label.lstrip()) + 2)
    lines, line = [], label
    for i, item in enumerate(items):
        word = str(item) + ("," if i < len(items) - 1 else "")
        if len(line) + 1 + len(word) > WIDTH and line.strip():
            lines.append(line)
            line = indent + word
        else:
            line += " " + word
    lines.append(line)
    return lines


def titles(runs_dir):
    """{paper number: title}: the 1,090 and every Phase 2 paper (phase2_manifest.csv), then the calibration set"""
    t = {}
    for folder in (os.path.dirname(os.path.abspath(runs_dir)), HERE):
        for name in ("phase2_manifest.csv", "calibration_test.csv"):
            for r in read_csv(os.path.join(folder, name)):
                p = r.get("paper number", "")
                if p and r.get("title") and p not in t:
                    t[p] = r.get("title", "")
        if t:
            break
    return t


# ---------------------------------------------------------------------------------------------------------------------
#  the Phase 6 runs
# ---------------------------------------------------------------------------------------------------------------------

def load_runs(runs_dir, problems):
    """every finished Phase 6 run x answer (calibration_history.csv), checked against its results.csv"""
    by_run, order = {}, []
    for r in read_csv(os.path.join(runs_dir, "calibration_history.csv")):
        rid = r.get("run_id", "")
        if rid not in by_run:
            by_run[rid] = []
            order.append(rid)
        by_run[rid].append(r)
    runs = []
    for rid in order:
        rs = by_run[rid]
        folder = rs[0].get("run_folder") or "calibration/" + rid
        cfg = read_json(os.path.join(runs_dir, folder, "run_config.json"))
        started = stamp_of(rid, rs[0].get("started") or cfg.get("started") or "")
        arms = {}
        for r in rs:
            arms.setdefault(arm_key(r), {})[r.get("set", "")] = r
        results = read_csv(os.path.join(runs_dir, folder, "results.csv"))
        if not results:
            problems.append("run %s: no results.csv (its numbers come from calibration_history.csv alone; a paper "
                            "it did not call relevant shows as blank, not 'no')" % rid)
        details = os.path.join(runs_dir, folder, "details.csv")
        if not os.path.exists(details):
            problems.append("run %s: no details.csv (its forced answers are not marked)" % rid)
        forced = forced_of(details)
        for key in sorted(arms):
            sets = arms[key]
            if CAL not in sets or P2 not in sets:
                problems.append("run %s, %s: only the set(s) %s in calibration_history.csv (left out)" % (
                    rid, answer_name(key), ", ".join(sorted(sets))))
                continue
            u = {"run_id": rid, "started": started, "model": key[0], "prompt": key[1], "test": key[2], "key": key,
                 "fingerprint": sets[CAL].get("settings_fingerprint", ""), "note": sets[CAL].get("note", ""),
                 "p2decided": None, "calinvalid": [], "p2invalid": [],
                 "hist_invalid": sum(as_int(sets[s].get("invalid")) for s in (CAL, P2))}
            for s, tag in ((CAL, "cal"), (P2, "p2")):
                r = sets[s]
                for k in ("TP", "FN", "TN", "FP"):
                    u[tag + k] = as_int(r.get(k))
                u[tag + "forced"] = as_int(r.get("constrained_after_thinking"))
                u[tag + "papers"] = as_int(r.get("papers"))
                u[tag + "yes"] = sorted((r.get("said_yes") or "").split(), key=num_key)
            if results:
                check(u, results, problems)
            u["p2forcedyes"] = set(p for p in u["p2yes"] if (key[1], key[2], p) in forced)
            runs.append(u)
    by_answer = {}
    for u in runs:
        by_answer.setdefault(u["key"], []).append(u)
    for lst in by_answer.values():
        lst.sort(key=lambda u: (u["started"], u["run_id"]))
        for i, u in enumerate(lst):
            u["nth"] = "run %d of %d" % (i + 1, len(lst))
    return runs


def check(u, results, problems):
    """the history line's numbers against the run's results.csv (counted here); keeps which 1,090 papers it decided"""
    mine = [r for r in results if arm_key(r) == u["key"]]
    if not mine:
        problems.append("run %s, %s: no rows in its results.csv (not checked)" % (u["run_id"], answer_name(u["key"])))
        return
    got = {}
    for r in mine:
        s = "cal" if r.get("set") == CAL else "p2" if r.get("set") == P2 else "?"
        said, truth = r.get("machine-output"), r.get("ground-truth")
        if said not in (YES, NO):              # invalid: the opposite of the truth (relevance_qwen.py compute_metrics)
            u[s + "invalid"] = u.get(s + "invalid", []) + [r.get("paper number", "")]
            said = NO if truth == YES else YES
        yes = said == YES
        k = ("TP" if yes else "FN") if truth == YES else ("FP" if yes else "TN") if truth == NO else "other"
        got[s + k] = got.get(s + k, 0) + 1
    for s in ("cal", "p2"):
        for k in ("TP", "FN", "TN", "FP"):
            if got.get(s + k, 0) != u[s + k]:
                problems.append("run %s, %s: %s %s is %d in calibration_history.csv, %d in results.csv" % (
                    u["run_id"], answer_name(u["key"]), "calibration" if s == "cal" else "1090", k, u[s + k],
                    got.get(s + k, 0)))
    yes2 = sorted((r.get("paper number", "") for r in mine if r.get("set") == P2 and r.get("machine-output") == YES),
                  key=num_key)
    for s in ("cal", "p2"):
        u[s + "invalid"] = sorted(u.get(s + "invalid", []), key=num_key)
    if yes2 != u["p2yes"]:
        problems.append("run %s, %s: its papers of the 1,090 differ between calibration_history.csv and results.csv "
                        "(results.csv is shown)" % (u["run_id"], answer_name(u["key"])))
        u["p2yes"] = yes2
    u["p2decided"] = set(r.get("paper number", "") for r in mine if r.get("set") == P2)


def expected_sizes(runs_dir):
    """{test: (relevant, rejected)} of the calibration set, from calibration_test.csv ('in test' = yes; a row whose
    tests = zero-shot is not in the few-shot test); {} if the file is not found"""
    for folder in (os.path.dirname(os.path.abspath(runs_dir)), HERE):
        rows = read_csv(os.path.join(folder, "calibration_test.csv"))
        if rows:
            out = {}
            for test in ("zero-shot", "few-shot"):
                inn = [r for r in rows if r.get("in test") == "yes" and r.get("tests") in ("both", test)]
                out[test] = (sum(1 for r in inn if r.get("ground-truth") == YES),
                             sum(1 for r in inn if r.get("ground-truth") == NO))
            return out
    return {}


def whole(u, sizes, n1090):
    """'' if the run decided the whole calibration set and as many of the 1,090 as any run, else why not"""
    why = []
    want = sizes.get(u["test"])
    got = (u["calTP"] + u["calFN"], u["calTN"] + u["calFP"])
    if want and got != want:
        why.append("calibration %d relevant + %d rejected, not %d + %d" % (got + want))
    if n1090 and u["p2papers"] != n1090:
        why.append("%d papers of the 1,090 decided, not %d" % (u["p2papers"], n1090))
    return "; ".join(why)


def rank_runs(runs):
    """the RULE_PROMPTS runs, ranked by calibration sensitivity alone (specificity only orders a tie)"""
    ranked = [u for u in runs if u["prompt"] in RULE_PROMPTS]
    ranked.sort(key=lambda u: (-sens(u), -spec(u), u["started"], u["run_id"], u["model"], u["prompt"], u["test"]))
    rank, prev = 0, None
    for i, u in enumerate(ranked):
        if sens(u) != prev:
            rank, prev = i + 1, sens(u)
        u["rank"] = rank
    return ranked


def unfinished_runs(runs_dir, finished_ids):
    """one line per Phase 6 run folder with no line in calibration_history.csv yet"""
    base = os.path.join(runs_dir, "calibration")
    out = []
    if not os.path.isdir(base):
        return out
    for name in sorted(os.listdir(base)):
        cfg_path = os.path.join(base, name, "run_config.json")
        if name in finished_ids or not os.path.isfile(cfg_path):
            continue
        cfg = read_json(cfg_path)
        if cfg.get("mock") or cfg.get("smoke"):
            continue
        total = as_int(cfg.get("n_papers")) * len(list((cfg.get("settings") or {}).keys()))   # few-shot: 3 fewer
        done = 0
        raw = os.path.join(base, name, "raw_outputs.jsonl")
        if os.path.exists(raw):
            with open(raw, "rb") as f:
                done = sum(1 for line in f if line.strip())
        out.append("%s: %s, prompts %s, %s: %d of about %d decisions so far" % (
            name, cfg.get("model_label") or "", ",".join(cfg.get("prompts") or ["v1"]),
            ",".join(cfg.get("tests") or []), done, total))
    return out


# ---------------------------------------------------------------------------------------------------------------------
#  the special papers (Phase 1 runs)
# ---------------------------------------------------------------------------------------------------------------------

def load_special(runs_dir, problems, wanted):
    """({answer key: [its Phase 1 runs, oldest first]}, the special paper numbers). A Phase 1 run here = {run_id,
    started, fingerprint, answers: {paper number: (yes / no / invalid, forced?)}}. wanted = the Phase 6 answers: a
    missing file is reported only for a Phase 1 run of one of them."""
    out, papers = {}, set()
    hist = [r for r in read_csv(os.path.join(runs_dir, "run_history.csv")) if str(r.get("phase", "")).strip() == "1"]
    if not hist:
        problems.append("no Phase 1 run in run_history.csv: the special papers cannot be shown")
    by_run, order = {}, []
    for r in hist:
        rk = (r.get("run_id", ""), r.get("run_folder", ""))
        if rk not in by_run:
            by_run[rk] = {}
            order.append(rk)
        by_run[rk][arm_key(r)] = r.get("settings_fingerprint", "")
    for rid, folder in order:
        path = os.path.join(runs_dir, folder or "phase1/" + rid)
        cfg = read_json(os.path.join(path, "run_config.json"))
        if cfg.get("mock") or cfg.get("smoke"):
            continue
        if not os.path.exists(os.path.join(path, "results.csv")):
            if set(by_run[(rid, folder)]) & wanted:
                problems.append("Phase 1 run %s: no results.csv (its answers on the special papers are not shown)"
                                % rid)
            continue
        rows = [r for r in read_csv(os.path.join(path, "results.csv")) if r.get("ground-truth") == SPECIAL]
        if not rows:
            continue
        forced = forced_of(os.path.join(path, "details.csv"))
        arms = {}
        for r in rows:
            key, p = arm_key(r), r.get("paper number", "")
            papers.add(p)
            out_ = r.get("machine-output")
            word = "yes" if out_ == YES else "no" if out_ == NO else "invalid"
            arms.setdefault(key, {})[p] = (word, (key[1], key[2], p) in forced)
        started = stamp_of(rid, cfg.get("started") or "")
        for key in sorted(arms):
            out.setdefault(key, []).append({"run_id": rid, "started": started,
                                            "fingerprint": by_run[(rid, folder)].get(key, ""), "answers": arms[key]})
    for lst in out.values():
        lst.sort(key=lambda x: (x["started"], x["run_id"]))
    return out, sorted(papers, key=num_key)


def special_cells(p1runs, papers):
    """{paper: 'yes' / 'yes, no' ... (oldest Phase 1 run first; * = forced)}, or '-' for every paper when none"""
    cells = {}
    for p in papers:
        words = []
        for x in p1runs:
            if p in x["answers"]:
                w, f = x["answers"][p]
                words.append(w + ("*" if f else ""))
        cells[p] = ", ".join(words) if words else "-"
    return cells


def p1_run_note(x, fingerprints):
    same = x["fingerprint"] in fingerprints
    return "%s (%s)" % (x["run_id"], "same settings" if same else "OTHER settings: fingerprint %s, not %s" % (
        x["fingerprint"] or "?", "/".join(sorted(fingerprints)) or "?"))


# ---------------------------------------------------------------------------------------------------------------------
#  the report
# ---------------------------------------------------------------------------------------------------------------------

def paper_label(u, p):
    return p + ("*" if p in u["p2forcedyes"] else "")


def run_title(u):
    return "#%d  rank %d  %s %s %s  (%s)" % (u["place"], u["rank"], short_model(u["model"]), u["prompt"], u["test"],
                                             u["nth"])


def build(runs_dir, runs, ranked, shown, partial, unfinished, special, sp_papers, title, problems, how_shown):
    bar = "=" * WIDTH
    L = [bar, "PHASE 6 -- EVERY FINISHED RUN, by calibration sensitivity, with the papers of the 1,090 it called "
         "relevant", bar]
    n_models = len(set(u["model"] for u in ranked))
    L.append("%d finished run(s) of prompts %s (a run = one run id x one answer: model + prompt + test; %d model(s))."
             % (len(ranked), ", ".join(RULE_PROMPTS), n_models))
    L.append("Shown: %s. Rank = calibration sensitivity only (equal = same rank); specificity only orders a tie." %
             how_shown)
    other = [u for u in runs if u["prompt"] not in RULE_PROMPTS]
    if other:
        L.append("Not ranked (prompt versions outside %s): %d run(s)." % (", ".join(RULE_PROMPTS), len(other)))
    if unfinished:
        L.append("PROVISIONAL: %d run(s) not finished yet (listed at the end); the ranks can still change." %
                 len(unfinished))
    if partial:
        L.append("NOT RANKED, NOT WHOLE: %d run(s) did not decide the whole sets (listed at the end)." % len(partial))
    L.append("")

    # 1. the table
    head = ["#", "rank", "model", "prompt", "test", "sensitivity", "95%", "specificity", "forced",
            "the 1,090: relevant", "which run", "run id"]
    rows = []
    for u in shown:
        rows.append([u["place"], u["rank"], short_model(u["model"]), u["prompt"], u["test"],
                     rate(u["calTP"], u["calTP"] + u["calFN"]), "meets" if sens(u) >= MARK else "under",
                     rate(u["calTN"], u["calTN"] + u["calFP"]), u["calforced"],
                     "%d of %s" % (len(u["p2yes"]), format(u["p2papers"], ",")), u["nth"], u["run_id"]])
    L += table(rows, head) if rows else ["(no finished run to show)"]
    L.append("  forced = calibration answers the constrained step had to force; 95% = the calibration sensitivity "
             "against 95% (76 of 80)")
    L.append("")

    # 2. each run's papers of the 1,090
    L.append("EACH RUN'S PAPERS OF THE 1,090 (* = a forced answer), in the order above:")
    for u in shown:
        L.append("  " + run_title(u) + "  sensitivity %s, specificity %s" % (
            rate(u["calTP"], u["calTP"] + u["calFN"]), rate(u["calTN"], u["calTN"] + u["calFP"])))
        L.append("      run id %s" % u["run_id"])
        labels = [paper_label(u, p) for p in u["p2yes"]]
        L += wrap_list("      %d paper(s):" % len(labels), labels) if labels else ["      0 papers"]
    L.append("")

    # 3. the papers, with how many runs called each relevant
    papers = {}
    for u in shown:
        for p in u["p2yes"]:
            papers.setdefault(p, []).append(u)
    L.append("THE PAPERS OF THE 1,090 CALLED RELEVANT BY THE RUNS SHOWN: %d (most runs first; #n as above)" %
             len(papers))
    prow = []
    for p in sorted(papers, key=lambda p: (-len(papers[p]), min(u["rank"] for u in papers[p]), num_key(p))):
        us = papers[p]
        prow.append([p, "%d of %d" % (len(us), len(shown)), min(u["rank"] for u in us),
                     title.get(p, "")[:TITLE_CHARS], " ".join("#%d%s" % (u["place"], "*" if p in u["p2forcedyes"]
                                                                        else "") for u in us)])
    L += table(prow, ["paper", "runs", "best rank", "title", "which runs (* = forced)"]) if prow else ["  none"]
    L.append("")

    # 4. the special papers
    L += special_section(ranked, shown, special, sp_papers, title)

    # 5. invalid replies, runs not whole, not finished, checks
    bad = [u for u in shown if u["calinvalid"] or u["p2invalid"]]
    if bad or any(u["hist_invalid"] for u in shown):
        L.append("INVALID REPLIES (neither yes nor no). In the calibration numbers they count as wrong, as in "
                 "relevance_qwen.py;")
        L.append("in the 1,090 they are not a yes, so read those papers by hand:")
        for u in shown:
            if u["calinvalid"] or u["p2invalid"] or u["hist_invalid"]:
                L.append("  #%d %s (%s): calibration %s; the 1,090 %s" % (
                    u["place"], answer_name(u["key"]), u["run_id"], ", ".join(u["calinvalid"]) or "none",
                    ", ".join(u["p2invalid"]) or "none"))
        L.append("")
    if partial:
        L.append("NOT WHOLE, SO NOT RANKED (e.g. made with --limit):")
        for u in partial:
            L.append("  %s (%s, %s): %s" % (answer_name(u["key"]), u["nth"], u["run_id"], u["partial"]))
        L.append("")
    if unfinished:
        L.append("NOT FINISHED (no line in calibration_history.csv yet; not above):")
        L += ["  " + x for x in unfinished]
        L.append("")
    if problems:
        L.append("CHECKS -- PROBLEMS (%d):" % len(problems))
        L += ["  " + x for x in problems]
    else:
        L.append("CHECKS: every run's numbers in calibration_history.csv match its results.csv.")
    L.append(bar)
    return "\n".join(L) + "\n", papers


def special_section(ranked, shown, special, sp_papers, title):
    L = ["THE TWO SPECIAL PAPERS -- in NO Phase 6 run (neither the calibration set nor the 1,090), so no run above "
         "decided", "them. Only Phase 1 runs do. Below: what the SAME answer (same model, prompt and test; the same "
         "settings", "fingerprint as its Phase 6 runs) said on them in Phase 1 (* = forced; several runs: oldest "
         "first):"]
    if not sp_papers:
        L += ["  (no Phase 1 run with the special papers was found)", ""]
        return L
    for p in sp_papers:
        L.append("  %-6s %s" % (p, title.get(p, "")[:WIDTH - 9]))
    L.append("")
    answers = {}
    for u in ranked:
        answers.setdefault(u["key"], []).append(u)
    order = sorted(answers, key=lambda k: (min(u["rank"] for u in answers[k]), k))
    rows = []
    for k in order:
        us = answers[k]
        fps = set(u["fingerprint"] for u in us if u["fingerprint"])
        p1 = special.get(k, [])
        cells = special_cells(p1, sp_papers)
        places = [u for u in us if "place" in u]
        where = ("%s (best rank %d)" % (" ".join("#%d" % u["place"] for u in places), min(u["rank"] for u in us))
                 if places else "not shown (best rank %d)" % min(u["rank"] for u in us))
        runs_txt = "; ".join(p1_run_note(x, fps) for x in p1) if p1 else "none: no Phase 1 run of this answer"
        rows.append([answer_name(k), where] + [cells[p] for p in sp_papers] + [runs_txt])
    L += table(rows, ["answer", "its Phase 6 runs"] + list(sp_papers) + ["its Phase 1 run(s)"])
    L.append("")
    top = [u for u in ranked if u["rank"] <= 3]
    L.append("THE TOP 3 (ranks 1 to 3; a run tied with the third is in too) ON THE TWO SPECIAL PAPERS:")
    for u in top:
        p1 = special.get(u["key"], [])
        cells = special_cells(p1, sp_papers)
        fps = set([u["fingerprint"]]) if u["fingerprint"] else set()
        said = ", ".join("%s %s" % (p, cells[p]) for p in sp_papers)
        src = ("its answer in Phase 1: " + "; ".join(p1_run_note(x, fps) for x in p1)) if p1 else \
            "never decided: no Phase 1 run of this answer"
        L.append("  rank %d  %s (%s, %s): %s -- %s" % (u["rank"], answer_name(u["key"]), u["nth"], u["run_id"],
                                                      said if p1 else "-", src))
    L.append("")
    return L


def save(out_dir, text, shown, papers, special, sp_papers, title):
    """the three files, each written whole (a .tmp file, then renamed)"""
    def write_csv(name, rows, columns):
        path = os.path.join(out_dir, name)
        with open(path + ".tmp", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(columns)
            w.writerows(rows)
        os.replace(path + ".tmp", path)

    path = os.path.join(out_dir, OUTPUTS[0])
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(path + ".tmp", path)

    cols = ["#", "rank", "model", "prompt", "test", "run_id", "started", "run of this answer", "note",
            "calibration TP", "calibration FN", "sensitivity", "calibration TN", "calibration FP", "specificity",
            "calibration forced", "1090 papers decided", "1090 called relevant", "1090 relevant and forced",
            "1090 papers (* = forced)", "settings fingerprint"] + ["%s in Phase 1 (same answer)" % p
                                                                   for p in sp_papers]
    rows = []
    for u in shown:
        cells = special_cells(special.get(u["key"], []), sp_papers)
        rows.append([u["place"], u["rank"], short_model(u["model"]), u["prompt"], u["test"], u["run_id"],
                     u["started"], u["nth"], u["note"], u["calTP"], u["calFN"],
                     pct(u["calTP"], u["calTP"] + u["calFN"]), u["calTN"], u["calFP"],
                     pct(u["calTN"], u["calTN"] + u["calFP"]), u["calforced"], u["p2papers"], len(u["p2yes"]),
                     len(u["p2forcedyes"]), " ".join(paper_label(u, p) for p in u["p2yes"]), u["fingerprint"]]
                    + [cells[p] for p in sp_papers])
    write_csv(OUTPUTS[1], rows, cols)

    cols = ["paper number", "title", "runs that called it relevant", "runs shown", "best rank", "which runs (#)"]
    cols += ["#%d %s %s %s (%s, %s)" % (u["place"], short_model(u["model"]), u["prompt"], u["test"], u["nth"],
                                         u["run_id"]) for u in shown]
    rows = []
    for p in sorted(papers, key=lambda p: (-len(papers[p]), min(u["rank"] for u in papers[p]), num_key(p))):
        us = papers[p]
        row = [p, title.get(p, ""), len(us), len(shown), min(u["rank"] for u in us),
               " ".join("#%d" % u["place"] for u in us)]
        for u in shown:
            if p in u["p2yes"]:
                row.append("yes*" if p in u["p2forcedyes"] else "yes")
            elif u["p2decided"] is None or p in u["p2decided"]:
                row.append("no" if u["p2decided"] is not None else "")
            else:
                row.append("not decided")
        rows.append(row)
    write_csv(OUTPUTS[2], rows, cols)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", default=os.path.join(HERE, "relevance_runs"), help="default: relevance_runs/")
    ap.add_argument("--top", type=int, default=0, help="only ranks 1 to N (a run tied with rank N is in); 0 = all")
    ap.add_argument("--min-sens", default="", help="only runs with a calibration sensitivity of at least this "
                                                   "many percent (e.g. 95)")
    ap.add_argument("--out", default="", help="the folder for the three files (default: --runs-dir)")
    a = ap.parse_args()
    runs_dir = os.path.abspath(a.runs_dir)
    if not os.path.isfile(os.path.join(runs_dir, "calibration_history.csv")):
        raise SystemExit("[STOP] no calibration_history.csv in %s: no Phase 6 run has finished (or --runs-dir is "
                         "wrong)" % runs_dir)
    try:
        floor = Fraction(a.min_sens.strip()) / 100 if a.min_sens.strip() else None
    except ValueError:
        raise SystemExit("[STOP] --min-sens takes a number of percent, e.g. 95")
    problems = []
    runs = load_runs(runs_dir, problems)
    sizes = expected_sizes(runs_dir)
    if not sizes:
        problems.append("calibration_test.csv not found: the calibration sets' sizes were not checked")
    n1090 = max([u["p2papers"] for u in runs] or [0])     # a whole run decides all of the 1,090; a cut one fewer
    for u in runs:
        u["partial"] = whole(u, sizes, n1090)
    partial = [u for u in runs if u["partial"] and u["prompt"] in RULE_PROMPTS]
    ranked = rank_runs([u for u in runs if not u["partial"]])
    shown = [u for u in ranked if (not a.top or u["rank"] <= a.top) and (floor is None or sens(u) >= floor)]
    for i, u in enumerate(shown):
        u["place"] = i + 1
    how = ["every run"]
    if a.top:
        how = ["ranks 1 to %d" % a.top]
    if floor is not None:
        how.append("a calibration sensitivity of at least %s%%" % a.min_sens.strip())
    special, sp_papers = load_special(runs_dir, problems, set(u["key"] for u in runs))
    title = titles(runs_dir)
    unfinished = unfinished_runs(runs_dir, set(u["run_id"] for u in runs))
    out_dir = os.path.abspath(a.out) if a.out else runs_dir
    if not os.path.isdir(out_dir):
        raise SystemExit("[STOP] --out %s is not a folder" % out_dir)
    text, papers = build(runs_dir, runs, ranked, shown, partial, unfinished, special, sp_papers, title, problems,
                         ", ".join(how) + " (%d of %d)" % (len(shown), len(ranked)))
    save(out_dir, text, shown, papers, special, sp_papers, title)          # saved first: a print error loses nothing
    say(text)
    say("[SAVED] in %s: %s\n" % (out_dir, ", ".join(OUTPUTS)))


if __name__ == "__main__":
    main()
