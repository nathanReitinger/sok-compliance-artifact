#!/usr/bin/env python3
"""
calibration_report.py -- every Phase 6 run (relevance_qwen.py --phase 6: ONE RUN = the calibration set, then the
1,090). The top 3 runs and the 1,090 papers they found come first; the table of every run follows. No GPU; reads
files only.

  python3 calibration_report.py                 # the top 3, their papers, every run; also saved (below)
  python3 calibration_report.py --paper 6112    # each Phase 6 answer on paper 6112, with the model's own words

THE RULE (revised 2026-12-13; it replaces a first-run-only rule that had been fixed before any Phase 6 run):
  - Every finished run competes. A run = one run id x one answer (model + prompt version + test). The same model,
    or the same answer run again, can take more than one of the top 3 places.
  - Runs are ranked by calibration sensitivity ONLY, highest first. Runs with equal sensitivity share a rank.
  - Specificity does not affect the rank; it is shown and only sets the order runs are listed in within a tie.
    A sensitivity below 95% (76 of 80) is marked, but there is no gate.
  - THE TOP 3 = ranks 1 to 3; a run tied with the third is in it too (so it can hold more than 3).
  - Sensitivity = the 80 relevant papers it called relevant (the same 80 in both tests). Specificity = the papers
    rejected after a full read that it called not relevant (all 45 in the zero-shot test, 42 in the few-shot test,
    which is not graded on its own 3 examples).
  - Only the prompt versions of RULE_PROMPTS compete (v8 and v9, the versions run on the final-decision test); runs
    of other versions are listed for the record.
  - Because the best of all reruns is picked, the top runs' calibration numbers are likely optimistic. The table
    shows which run of its answer each one is ("run 1 of 3" = the first).

READS (relevance_runs/ next to this script, or --runs-dir):
  calibration_history.csv   one line per Phase 6 run, test and set (written by relevance_qwen.py at a run's end)
  calibration/<run id>/     each run's results.csv (checked against the line counts), run_config.json,
                            raw_outputs.jsonl (unfinished runs; --paper)
  calibration_test.csv, phase2_manifest.csv (next to this script): the titles
WRITES (relevance_runs/, each time; nothing else):
  calibration_report.txt    what it prints
  calibration_runs.csv      one row per run and answer: rank, whether it competes, the two sets' numbers
  calibration_papers.csv    one row per paper of the 1,090 called relevant by a top-3 run: which ones

Python 3.6 or newer; standard library only; no regular expressions.
"""

import argparse
import csv
from fractions import Fraction
import io
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
RULE_PROMPTS = ("v8", "v9")
TOP = 3
MARK = Fraction(95, 100)     # a sensitivity below this is flagged in the report
WIDTH = 110
YES = "yes, is relevant"
NO = "no, not relevant"
CAL, P2 = "calibration", "1090"
RUN_COLUMNS = ["rank", "competes", "in top 3", "model", "prompt", "test", "run_id", "started",
               "run of this answer", "calibration TP", "calibration FN", "sensitivity", "calibration TN",
               "calibration FP", "specificity", "calibration forced",
               "1090 papers decided", "1090 called relevant", "1090 forced", "1090 papers"]
PAPER_COLUMNS = ["paper number", "title", "top-3 runs that called it relevant", "how many", "in rank 1"]


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num_key(s):
    s = str(s)
    return (0, int(s)) if s.isdigit() else (1, s)


def as_int(x):
    try:
        return int(str(x).strip())
    except ValueError:
        return 0


def pct(a, b):
    return "n/a" if not b else "%.1f%%" % (100.0 * a / b)


def short_model(m):
    """Qwen/Qwen4-35B-A3B-FP8 -> Qwen4-35B-A3B-FP8 (a think-more label is kept)"""
    head, sep, tail = m.partition(" [")
    return head.split("/")[-1] + (" [" + tail if sep else "")


def stamp_of(run_id, started):
    """the run's start, as YYYYMMDD-HHMMSS (its run_config.json 'started', else the stamp in its run id)"""
    if started:
        return started
    for part in reversed(run_id.split("_")):
        if len(part) >= 15 and part[:8].isdigit() and part[8] == "-":
            return part[:15]
    return ""


class Runs(object):
    def __init__(self, runs_dir):
        self.runs_dir = runs_dir
        self.problems = []
        self.answers = {}          # (model, prompt, test) -> [run dicts, earliest first]
        self.unfinished = []
        rows = read_csv(os.path.join(runs_dir, "calibration_history.csv"))
        by_run = {}
        for r in rows:
            by_run.setdefault(r.get("run_id", ""), []).append(r)
        for rid, rs in sorted(by_run.items()):
            cfg = self.config(rs[0])
            started = stamp_of(rid, rs[0].get("started") or cfg.get("started") or "")
            arms = {}
            for r in rs:
                key = (r.get("ML-model-used", ""), (r.get("prompt-version") or "v1").strip(), r.get("test", ""))
                arms.setdefault(key, {})[r.get("set", "")] = r
            for key, sets in arms.items():
                run = {"run_id": rid, "started": started, "model": key[0], "prompt": key[1], "test": key[2],
                       "folder": rs[0].get("run_folder", ""), "complete": CAL in sets and P2 in sets}
                for s, r in sets.items():
                    tag = "cal" if s == CAL else "p2"
                    for k in ("TP", "FN", "TN", "FP"):
                        run[tag + k] = as_int(r.get(k))
                    run[tag + "forced"] = as_int(r.get("constrained_after_thinking"))
                    run[tag + "papers"] = as_int(r.get("papers"))
                    run[tag + "yes"] = sorted((r.get("said_yes") or "").split(), key=num_key)
                if not run["complete"]:
                    self.problems.append("run %s, %s %s %s: only the set(s) %s in calibration_history.csv" % (
                        rid, short_model(key[0]), key[1], key[2], ", ".join(sorted(sets))))
                    continue
                self.check_counts(run)
                self.answers.setdefault(key, []).append(run)
        for runs in self.answers.values():
            runs.sort(key=lambda u: (u["started"], u["run_id"]))
            for i, u in enumerate(runs):
                u["nth"] = "run %d of %d" % (i + 1, len(runs))
        self.find_unfinished(set(by_run))

    def config(self, row):
        path = os.path.join(self.runs_dir, row.get("run_folder", ""), "run_config.json")
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except (OSError, ValueError):
            return {}

    def check_counts(self, run):
        """the history line's counts against the run's results.csv (counted here)"""
        path = os.path.join(self.runs_dir, run["folder"], "results.csv")
        rows = [r for r in read_csv(path) if r.get("ML-model-used") == run["model"]
                and (r.get("prompt-version") or "v1").strip() == run["prompt"] and r.get("test") == run["test"]]
        if not rows:
            self.problems.append("run %s: no results.csv rows for %s %s (not checked)" % (
                run["run_id"], run["prompt"], run["test"]))
            return
        got = {}
        for r in rows:
            s = "cal" if r.get("set") == CAL else "p2" if r.get("set") == P2 else "?"
            yes, truth = r.get("machine-output") == YES, r.get("ground-truth")
            k = ("TP" if yes else "FN") if truth == YES else ("FP" if yes else "TN") if truth == NO else "other"
            got[s + k] = got.get(s + k, 0) + 1
        for s in ("cal", "p2"):
            for k in ("TP", "FN", "TN", "FP"):
                if got.get(s + k, 0) != run.get(s + k, 0):
                    self.problems.append("run %s, %s %s: %s %s is %d in calibration_history.csv, %d in results.csv"
                                         % (run["run_id"], run["prompt"], run["test"],
                                            "calibration" if s == "cal" else "1090", k, run.get(s + k, 0),
                                            got.get(s + k, 0)))
        yes2 = sorted((r["paper number"] for r in rows if r.get("set") == P2 and r.get("machine-output") == YES),
                      key=num_key)
        if yes2 != run.get("p2yes"):
            self.problems.append("run %s, %s %s: the 1,090 papers differ between calibration_history.csv and "
                                 "results.csv" % (run["run_id"], run["prompt"], run["test"]))

    def find_unfinished(self, finished_ids):
        base = os.path.join(self.runs_dir, "calibration")
        if not os.path.isdir(base):
            return
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name, "run_config.json")
            if name in finished_ids or not os.path.isfile(path):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    cfg = json.load(f)
            except (OSError, ValueError):
                continue
            if cfg.get("mock") or cfg.get("smoke"):
                continue
            arms = list((cfg.get("settings") or {}).keys())
            total = as_int(cfg.get("n_papers")) * len(arms)
            raw = os.path.join(base, name, "raw_outputs.jsonl")
            done = 0
            if os.path.exists(raw):
                with open(raw, "rb") as f:
                    done = sum(1 for line in f if line.strip())
            model = str(cfg.get("model_label") or "")
            prompts = cfg.get("prompts") or ["v1"]
            tests = cfg.get("tests") or []
            self.unfinished.append({"run_id": name, "started": stamp_of(name, cfg.get("started") or ""),
                                    "model": model, "prompts": prompts, "tests": tests, "done": done,
                                    "total": total})


def sens(u):
    """exact, so equal rates tie even when the denominators differ (zero-shot 45 rejects, few-shot 42)"""
    return Fraction(u["calTP"], u["calTP"] + u["calFN"]) if u["calTP"] + u["calFN"] else Fraction(0)


def spec(u):
    return Fraction(u["calTN"], u["calTN"] + u["calFP"]) if u["calTN"] + u["calFP"] else Fraction(0)


def rank_runs(runs):
    """(every RULE_PROMPTS run, ranked by sensitivity alone; the top-3 ones)"""
    ranked = [u for key, lst in sorted(runs.answers.items()) if key[1] in RULE_PROMPTS for u in lst]
    # specificity only orders the listing inside a tie; it never changes a rank
    ranked.sort(key=lambda u: (-sens(u), -spec(u), u["started"], u["run_id"], u["model"], u["prompt"], u["test"]))
    rank, prev = 0, None
    for i, u in enumerate(ranked):
        if sens(u) != prev:
            rank, prev = i + 1, sens(u)
        u["rank"] = rank
    top = [u for u in ranked if u["rank"] <= TOP]
    for i, u in enumerate(top):
        u["place"] = i + 1
    return ranked, top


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


def titles():
    t = {}
    for r in read_csv(os.path.join(HERE, "phase2_manifest.csv")):
        t[r.get("paper number", "")] = r.get("title", "")
    cal = {}
    for r in read_csv(os.path.join(HERE, "calibration_test.csv")):
        cal[r.get("paper number", "")] = r.get("title", "")
    return t, cal


def rate(a, b):
    return "%d/%d = %s" % (a, b, pct(a, b))


def line_of(u):
    return [u.get("rank", "-"), short_model(u["model"]), u["prompt"], u["test"],
            rate(u["calTP"], u["calTP"] + u["calFN"]), rate(u["calTN"], u["calTN"] + u["calFP"]),
            u["calforced"], "%d of %s" % (len(u["p2yes"]), format(u["p2papers"], ",")), u["nth"], u["run_id"]]


HEAD = ["rank", "model", "prompt", "test", "sensitivity", "specificity", "forced", "the 1,090: relevant",
        "which run", "run id"]


def top_section(runs, ranked, top):
    """the headline: one bullet per top run, then their papers together"""
    L = ["TOP %d RUNS: highest sensitivity" % TOP, "(%d finished run(s) competed)" % len(ranked)]
    waiting = [u for u in runs.unfinished if any(p in RULE_PROMPTS for p in u["prompts"])]
    if waiting:
        L.append("PROVISIONAL: %d run(s) not finished; the top %d can still change." % (len(waiting), TOP))
    if runs.problems:
        L.append("WARNING: %d problem(s) under CHECK at the bottom; fix them before using these numbers." %
                 len(runs.problems))
    L.append("")
    if not top:
        L.append("No finished Phase 6 run of %s yet (calibration_history.csv in %s)." % (
            " or ".join(RULE_PROMPTS), runs.runs_dir))
        return L
    for u in top:
        tied = sum(1 for v in top if v["rank"] == u["rank"]) > 1
        L.append("* #%d  %s | prompt %s | %s%s" % (
            u["place"], short_model(u["model"]), u["prompt"], u["test"],
            "   (tied at rank %d)" % u["rank"] if tied else ""))
        L.append("      sensitivity %s%s | specificity %s" % (
            rate(u["calTP"], u["calTP"] + u["calFN"]),
            "  ** BELOW %d%% **" % (MARK * 100) if sens(u) < MARK else "",
            rate(u["calTN"], u["calTN"] + u["calFP"])))
        L += wrap_list("      found %d of %s:" % (len(u["p2yes"]), format(u["p2papers"], ",")),
                       u["p2yes"] or ["(none)"])
        L.append("      %s of this answer, id %s" % (u["nth"], u["run_id"]))
        L.append("")
    t2, _ = titles()
    union = papers_of(top)
    L.append("ALL PAPERS FOUND BY THESE RUNS: %d" % len(union))
    for p in sorted(union, key=num_key):
        L.append("  %-6s %-70s %s" % (p, (t2.get(p) or "")[:70],
                                      " ".join("#%d" % u["place"] for u in union[p])))
    return L


def papers_of(top):
    """paper number -> the top runs that called it relevant"""
    union = {}
    for u in top:
        for p in u["p2yes"]:
            union.setdefault(p, []).append(u)
    return union


def report(runs):
    ranked, top = rank_runs(runs)
    L = ["=" * WIDTH]
    L += top_section(runs, ranked, top)
    L.append("=" * WIDTH)
    if ranked:
        L.append("")
        L.append("EVERY FINISHED RUN, by sensitivity:")
        L += table([line_of(u) for u in ranked], HEAD)
    other = [u for key, lst in sorted(runs.answers.items()) if key[1] not in RULE_PROMPTS for u in lst]
    if other:
        L.append("")
        L.append("FOR THE RECORD (other prompt versions, not ranked):")
        L += table([line_of(u) for u in other], HEAD)
    if runs.unfinished:
        L.append("")
        L.append("NOT FINISHED (no line in calibration_history.csv yet):")
        for u in runs.unfinished:
            L.append("  %s: %s, %s, %s: %d of %d decisions in raw_outputs.jsonl (continue a stopped one: "
                     "python3 run_on_quest.py --phase 6 --sbatch -- --resume relevance_runs/calibration/%s)" % (
                         u["run_id"], short_model(u["model"]), ",".join(u["prompts"]), ",".join(u["tests"]),
                         u["done"], u["total"], u["run_id"]))
    if runs.problems:
        L.append("")
        L.append("CHECK (fix before using the numbers):")
        L += ["  " + p for p in runs.problems]
    L.append("")
    L.append("The rule: calibration_report.py's docstring (revised 2026-12-13).")
    return "\n".join(L), top


def write_csv(path, rows, columns):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=columns, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(buf.getvalue())
    os.replace(tmp, path)


def save(runs, text, top):
    rd = runs.runs_dir
    with open(os.path.join(rd, "calibration_report.txt") + ".tmp", "w", encoding="utf-8") as f:
        f.write(text + "\n")
    os.replace(os.path.join(rd, "calibration_report.txt") + ".tmp", os.path.join(rd, "calibration_report.txt"))
    top_ids = set(id(u) for u in top)
    rows = []
    for key, lst in sorted(runs.answers.items()):
        for u in lst:
            competes = "yes" if key[1] in RULE_PROMPTS else "no (prompt not in the rule)"
            rows.append({"rank": u.get("rank", ""), "competes": competes,
                         "in top 3": "yes" if id(u) in top_ids else "no",
                         "model": u["model"], "prompt": u["prompt"], "test": u["test"], "run_id": u["run_id"],
                         "started": u["started"], "run of this answer": u["nth"],
                         "calibration TP": u["calTP"], "calibration FN": u["calFN"], "sensitivity": "%.4f" % sens(u),
                         "calibration TN": u["calTN"], "calibration FP": u["calFP"], "specificity": "%.4f" % spec(u),
                         "calibration forced": u["calforced"], "1090 papers decided": u["p2papers"],
                         "1090 called relevant": len(u["p2yes"]), "1090 forced": u["p2forced"],
                         "1090 papers": " ".join(u["p2yes"])})
    write_csv(os.path.join(rd, "calibration_runs.csv"), rows, RUN_COLUMNS)
    t2, _ = titles()
    union = papers_of(top)
    prow = [{"paper number": p, "title": t2.get(p, ""),
             "top-3 runs that called it relevant": "; ".join(
                 "%s %s %s [%s]" % (short_model(u["model"]), u["prompt"], u["test"], u["run_id"])
                 for u in union[p]),
             "how many": len(union[p]), "in rank 1": "yes" if any(u["rank"] == 1 for u in union[p]) else "no"}
            for p in sorted(union, key=num_key)]
    write_csv(os.path.join(rd, "calibration_papers.csv"), prow, PAPER_COLUMNS)
    return ["calibration_report.txt", "calibration_runs.csv", "calibration_papers.csv"]


def show_paper(runs_dir, paper):
    """each Phase 6 answer on this paper, with the model's own words (raw_outputs.jsonl)"""
    t2, cal = titles()
    print("PAPER %s: %s%s" % (paper, cal.get(paper) or t2.get(paper) or "(title not found)",
                              "  [calibration set]" if paper in cal else ""))
    base = os.path.join(runs_dir, "calibration")
    found = 0
    for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        raw = os.path.join(base, name, "raw_outputs.jsonl")
        if not os.path.isfile(raw):
            continue
        with open(raw, "rb") as f:
            for chunk in f:
                line = chunk.decode("utf-8", "replace").strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if str(d.get("paper")) != paper:
                    continue
                found += 1
                print("")
                print("-" * 100)
                print("run %s -- prompt %s, %s -- answer: %s (%s)" % (
                    name, d.get("prompt") or "v1", d.get("test", "?"), d.get("answer", "?"), d.get("how", "?")))
                print("-" * 100)
                print((d.get("raw_1") or "").strip() or "(no text)")
                if (d.get("raw_2") or "").strip():
                    print("[the constrained second step wrote:] " + d["raw_2"].strip())
    if not found:
        print("no Phase 6 run has decided paper %s (in %s)" % (paper, base))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs-dir", default=os.path.join(HERE, "relevance_runs"))
    ap.add_argument("--paper", default="", help="each Phase 6 answer on this paper, with the model's own words")
    ap.add_argument("--no-save", action="store_true", help="print only")
    a = ap.parse_args()
    runs_dir = os.path.abspath(a.runs_dir)
    if a.paper:
        show_paper(runs_dir, a.paper.strip())
        return
    runs = Runs(runs_dir)
    text, top = report(runs)
    print(text)
    if not a.no_save and os.path.isdir(runs_dir):
        saved = save(runs, text, top)
        print("[SAVED] in %s: %s" % (runs_dir, ", ".join(saved)))


if __name__ == "__main__":
    main()