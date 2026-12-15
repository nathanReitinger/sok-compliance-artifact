#!/usr/bin/env python3
"""
compare_models.py -- one table of every model you ran: Phase 1 (the 20-20-2 seed papers), Phase 3 (Phase 2 batch 1,
the original 1,090 double-"no" papers) and Phase 4 (batches 2-6: 5,450 more, half of the records). Reads only
relevance_runs/run_history.csv and relevance_runs/all_results.csv (no GPU, no packages, plain Python 3.6: the QUEST
login node's python3 is enough).

  python3 run_on_quest.py --compare                 # the same as the next line
  python3 compare_models.py                         # every version, model and prompt version
  python3 compare_models.py --version v1            # one version only
  python3 compare_models.py --prompt v2             # one prompt version only (run_on_quest.py --compare -- --prompt v2)
  python3 compare_models.py --runs-dir <folder>     # another relevance_runs/ folder (e.g. a copy on the laptop)

It prints the table and writes, in relevance_runs/ (written again each time; your runs are never changed):
  model_comparison.txt               the table below
  model_comparison.csv               the same, one line per model, prompt version and test (for a spreadsheet)
  model_comparison_phase3_flags.csv  every Phase 3 paper that at least one model called relevant: which models,
                                     prompt versions and tests did, and the paper's title, venue and year (the
                                     papers to re-check by hand)
  model_comparison_phase4_flags.csv  the same for Phase 4
The papers to read, most models first, with each model's Phase 1 result and what it wrote: python3 yes_papers.py

HOW TO READ IT
  One entry per version, model and prompt version (the prompt-version column of the two files; rows written before
  that column existed are prompt v1). A model label such as "Qwen/Qwen3.8-27B [think-more 1000]" is a model of its
  own.
  Phase 1 has ground truth (the coders' folders): sensitivity = relevant papers found (of 20), specificity =
  not-relevant papers rejected (of 20). The 2 seed_special papers have no yes/no label: their answers are shown, not
  scored. With 20 papers per class, 1 paper = 5 points; the [..] is the 95% Wilson interval.
  Phase 3 and 4 papers were all voted "not relevant" by both coders, so there is no sensitivity there: the number to
  read is how many papers a model FLAGS as relevant (the candidates the coders may have missed). Fewer is not better
  or worse by itself: read it next to the model's Phase 1 sensitivity and specificity.
  The same model and prompt run more than once on Phase 1: the latest run is shown, the others are counted ("runs"),
  and each run's TP / TN / FN / FP is listed on its own line below it (the run-to-run variance).
  Mock and smoke runs are never in these files, so they are never in the table.
"""

import argparse
import csv
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
YES = "yes, is relevant"
NO = "no, not relevant"
SPECIAL = "seed_special"
TESTS = ["zero-shot", "few-shot"]
PROMPT_DEFAULT = "v1"           # rows written before the prompt-version column existed
PHASES = [("3", "1,090 (Phase 3)"), ("4", "5,450 (Phase 4)")]   # Phase 2 batch 1; batches 2-6 (README: the phases)


def read_csv(path):
    if not path.exists():
        return []
    with open(str(path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, columns):
    tmp = path.with_name("." + path.name + ".tmp")
    with open(str(tmp), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    tmp.replace(path)


def num_key(s):
    s = str(s)
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def to_int(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return 0


def prompt_of(r):
    """the row's prompt version; a row without the column (or with it empty) is v1"""
    return (r.get("prompt-version") or "").strip() or PROMPT_DEFAULT


def key_of(r):
    """(version, model, prompt version) of a run_history.csv or all_results.csv row"""
    return (r.get("version-model-build-number", ""), r.get("ML-model-used", ""), prompt_of(r))


def wilson(k, n, z=1.959964):
    """95% Wilson score interval for k of n (the same interval statsmodels gives with method='wilson')."""
    if not n:
        return None
    p = float(k) / n
    den = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4.0 * n * n)) / den
    return max(0.0, mid - half), min(1.0, mid + half)


def pct(k, n, ci=False):
    if not n:
        return "-"
    s = "%d/%d = %.0f%%" % (k, n, 100.0 * k / n)
    if ci:
        lo, hi = wilson(k, n)
        s += " [%.0f-%.0f]" % (100 * lo, 100 * hi)
    return s


def main():
    ap = argparse.ArgumentParser(description="one table of every model you ran (Phases 1, 3 and 4)")
    ap.add_argument("--runs-dir", default=str(HERE / "relevance_runs"))
    ap.add_argument("--version", default="", help="only this version-model-build-number (default: all)")
    ap.add_argument("--prompt", default="",
                    help="only this prompt version, e.g. v2 (default: all; rows without the column are %s)"
                         % PROMPT_DEFAULT)
    a = ap.parse_args()
    runs = Path(a.runs_dir).resolve()
    history = read_csv(runs / "run_history.csv")
    results = read_csv(runs / "all_results.csv")
    if not history:
        sys.exit("[COMPARE] no %s yet: run Phase 1, 3 or 4 first (mock and smoke runs are not recorded)"
                 % (runs / "run_history.csv"))
    if a.version:
        history = [h for h in history if h.get("version-model-build-number") == a.version]
        results = [r for r in results if r.get("version-model-build-number") == a.version]
        if not history:
            sys.exit("[COMPARE] no run of version %r in run_history.csv" % a.version)
    if a.prompt:
        history = [h for h in history if prompt_of(h) == a.prompt]
        results = [r for r in results if prompt_of(r) == a.prompt]
        if not history:
            sys.exit("[COMPARE] no run of prompt version %r in run_history.csv" % a.prompt)

    finished = {h["run_id"]: h.get("finished", "") for h in history}
    # the models (version, model, prompt version), in the order they were first run
    models = []
    for h in sorted(history, key=lambda h: h.get("finished", "")):
        key = key_of(h)
        if key not in models:
            models.append(key)
    preset_of = {}
    thinking_of = {}
    for h in history:
        key = key_of(h)
        preset_of[key] = h.get("model_preset", "")
        thinking_of[key] = h.get("thinking", "")

    titles = {}
    for r in read_csv(HERE / "phase2_manifest.csv"):
        titles[r.get("paper number", "")] = r

    lines = ["MODEL COMPARISON   (%s; from %s)" % (time.strftime("%Y-%m-%d %H:%M"), runs),
             "",
             "Phase 1 = the 20 relevant + 20 not-relevant seed papers (+ the 2 seed_special papers: answers shown,",
             "          not scored). [..] = 95% Wilson interval; with 20 papers per class, 1 paper = 5 points.",
             "Phase 3 = Phase 2 batch 1 (the original 1,090 papers); Phase 4 = batches 2-6 (5,450 papers, half of the",
             "          records). Both coders voted every one of them not relevant, so there is no sensitivity here:",
             "          the number is how many papers the model FLAGS as relevant (the ones to re-check by hand).",
             ""]
    out_rows = []
    flags = {"3": {}, "4": {}}                     # phase -> paper -> {(version, model, prompt, test): answer}
    for i, key in enumerate(models, 1):
        version, model, prompt = key
        lines.append("%d. %s   (version %s, prompt %s, preset %s, thinking %s)"
                     % (i, model, version, prompt, preset_of.get(key) or "-", thinking_of.get(key) or "-"))
        # ---- Phase 1: the latest run of this model and prompt, per test (and every run, if there are several) ----
        p1 = [h for h in history if key_of(h) == key and h.get("phase") == "1"]
        special = {}
        for test in TESTS:
            hs = sorted((h for h in p1 if h.get("test") == test), key=lambda h: h.get("finished", ""))
            row = {"model": model, "version": version, "prompt-version": prompt, "preset": preset_of.get(key, ""),
                   "test": test}
            if hs:
                h = hs[-1]
                tp, fn, tn, fp = (to_int(h.get(k)) for k in ("TP", "FN", "TN", "FP"))
                inv = to_int(h.get("invalid"))
                row.update({"phase1_run": h["run_id"], "phase1_runs": len(hs), "phase1_TP": tp, "phase1_FN": fn,
                            "phase1_TN": tn, "phase1_FP": fp, "phase1_invalid": inv,
                            "phase1_sensitivity": "%.3f" % (float(tp) / (tp + fn)) if tp + fn else "",
                            "phase1_specificity": "%.3f" % (float(tn) / (tn + fp)) if tn + fp else "",
                            "phase1_accuracy": ("%.3f" % (float(tp + tn) / (tp + tn + fp + fn))
                                                if tp + tn + fp + fn else "")})
                sp = sorted((r for r in results if r.get("run_id") == h["run_id"] and r.get("test") == test
                             and prompt_of(r) == prompt and r.get("ground-truth") == SPECIAL),
                            key=lambda r: num_key(r["paper number"]))
                special[test] = ", ".join("%s: %s" % (r["paper number"],
                                                     "yes" if r["machine-output"] == YES else
                                                     "no" if r["machine-output"] == NO else r["machine-output"])
                                          for r in sp)
                row["phase1_seed_special"] = special[test]
                text = ("sensitivity %s, specificity %s, accuracy %s"
                        % (pct(tp, tp + fn, True), pct(tn, tn + fp), pct(tp + tn, tp + tn + fp + fn)))
                if inv:
                    text += ", %d invalid" % inv
                if special[test]:
                    text += "; special %s" % special[test]
                if len(hs) > 1:
                    text += "   (%d runs; latest shown)" % len(hs)
            else:
                text = "not run yet"
            lines.append("     20-20-2 (Phase 1)  %-9s: %s" % (test, text))
            if len(hs) > 1:                        # run-to-run variance: each run of this model, prompt and test
                each = []
                for j, hj in enumerate(hs, 1):
                    counts = "TP %d, TN %d, FN %d, FP %d" % tuple(to_int(hj.get(c)) for c in ("TP", "TN", "FN", "FP"))
                    if to_int(hj.get("invalid")):
                        counts += ", %d invalid" % to_int(hj.get("invalid"))
                    each.append("%s: %s" % (hj["run_id"], counts))
                    lines.append("%s run %d of %d: %s   %s (finished %s)%s"
                                 % (" " * 34, j, len(hs), counts, hj["run_id"], hj.get("finished") or "?",
                                    "   <- latest" if j == len(hs) else ""))
                row["phase1_each_run"] = "; ".join(each)
            out_rows.append(row)
        # ---- Phases 3 and 4: every paper this model and prompt decided (the latest answer per paper and test) --
        for ph, tag in PHASES:
            pr = [r for r in results if key_of(r) == key and r.get("phase") == ph]
            latest = {}
            for r in sorted(pr, key=lambda r: finished.get(r.get("run_id", ""), "")):
                latest[(r.get("test"), r["paper number"])] = r
            flagged_by_test = {}
            for test in TESTS:
                rs = [r for (t, _), r in latest.items() if t == test]
                n = len(rs)
                yes = [r["paper number"] for r in rs if r["machine-output"] == YES]
                inv = sum(1 for r in rs if r["machine-output"] not in (YES, NO))
                batches = sorted({r.get("batch", "") for r in rs if r.get("batch", "")}, key=num_key)
                if n:                           # a test not run in this phase has no set: no 'both tests' line
                    flagged_by_test[test] = set(yes)
                for r in rs:
                    flags[ph].setdefault(r["paper number"], {})[(version, model, prompt, test)] = r["machine-output"]
                row = out_rows[-len(TESTS) + TESTS.index(test)]
                row.update({"phase%s_papers" % ph: n, "phase%s_flagged_yes" % ph: len(yes),
                            "phase%s_invalid" % ph: inv, "phase%s_batches" % ph: ",".join(batches)})
                if n:
                    text = ("%s papers (batch %s): flagged %d as relevant (%.1f%%)"
                            % (format(n, ","), ",".join(batches) or "?", len(yes), 100.0 * len(yes) / n))
                    if inv:
                        text += ", %d invalid" % inv
                else:
                    text = "not run yet"
                lines.append("     %-18s %-9s: %s" % (tag, test, text))
            both = flagged_by_test.get("zero-shot", set()) & flagged_by_test.get("few-shot", set())
            if all(flagged_by_test.get(t) is not None for t in TESTS) and pr:
                lines.append("     %-18s both tests: %d paper(s) flagged by zero-shot AND few-shot" % (tag, len(both)))
        lines.append("")

    # ---- Phase 3 and Phase 4 papers flagged by at least one model --------------------------------------------
    # one column per version, model, prompt version and test (a model run in two versions or with two prompts: two
    # columns, never mixed)
    cols = [(v, m, p, t) for (v, m, p) in models for t in TESTS]
    several = len(set(v for v, _, _ in models)) > 1

    def label(c):
        v, m, p, t = c
        return "%s (%s; prompt %s) | %s" % (m, v, p, t) if several else "%s (prompt %s) | %s" % (m, p, t)
    flag_rows = {}
    for ph, _ in PHASES:
        flag_rows[ph] = []
        for paper, said in flags[ph].items():
            n_yes = sum(1 for c in cols if said.get(c) == YES)
            if not n_yes:
                continue
            info = titles.get(paper, {})
            row = {"paper number": paper, "flagged_by": n_yes, "batch": info.get("batch", ""),
                   "title": info.get("title", ""), "venue": info.get("venue", ""), "year": info.get("year", ""),
                   "doi": info.get("doi", "")}
            for c in cols:
                row[label(c)] = "yes" if said.get(c) == YES else "no" if said.get(c) == NO else said.get(c, "")
            flag_rows[ph].append(row)
        flag_rows[ph].sort(key=lambda r: (-r["flagged_by"], num_key(r["paper number"])))
        if flags[ph]:
            decided_by_all = [p for p, said in flags[ph].items() if all(c in said for c in cols)]
            yes_by_all = [p for p in decided_by_all if all(flags[ph][p].get(c) == YES for c in cols)]
            lines.append("Phase %s across models: %d paper(s) flagged by at least one model and test; %d flagged by "
                         "every model and test (of %d papers that all of them decided)."
                         % (ph, len(flag_rows[ph]), len(yes_by_all), len(decided_by_all)))
            lines.append("")

    runs.mkdir(parents=True, exist_ok=True)
    text = "\n".join(lines)
    print(text)
    (runs / "model_comparison.txt").write_text(text + "\n", encoding="utf-8")
    columns = ["model", "version", "prompt-version", "preset", "test", "phase1_sensitivity", "phase1_specificity",
               "phase1_accuracy", "phase1_TP", "phase1_FN", "phase1_TN", "phase1_FP", "phase1_invalid",
               "phase1_seed_special", "phase1_runs", "phase1_run", "phase1_each_run", "phase3_papers",
               "phase3_flagged_yes", "phase3_invalid", "phase3_batches", "phase4_papers", "phase4_flagged_yes",
               "phase4_invalid", "phase4_batches"]
    write_csv(runs / "model_comparison.csv", out_rows, columns)
    for ph, _ in PHASES:
        write_csv(runs / ("model_comparison_phase%s_flags.csv" % ph), flag_rows[ph],
                  ["paper number", "flagged_by", "batch", "title", "venue", "year", "doi"]
                  + [label(c) for c in cols])
    print("[SAVED] %s, %s, %s, %s" % (runs / "model_comparison.txt", runs / "model_comparison.csv",
                                      runs / "model_comparison_phase3_flags.csv",
                                      runs / "model_comparison_phase4_flags.csv"))
    print("[READ] the papers to read, most models first, with each model's Phase 1 result: python3 yes_papers.py")


if __name__ == "__main__":
    main()
