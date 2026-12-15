#!/usr/bin/env python3
"""
final_test_report.py -- the final-decision test (Phase 5, the 80-60 test): its rule and what it picks against the
backup result, how every answer did on the test, and the 20-20 scored again with the coders' final decisions. No GPU.

  python3 final_test_report.py      # on QUEST in claude-misc/: parts 1-3 (plain Python 3.6 is enough)
  # part 4, the 20-20 scored again, computes new metrics with scikit-learn: run it in the scales env (as --evaluate):
  source ~/miniconda/etc/profile.d/conda.sh && conda activate scales && \\
      LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6 python final_test_report.py

It prints the report and writes it to relevance_runs/final_test_report.txt. It reads relevance_runs/run_history.csv
and all_results.csv through yes_papers.py (so answers, run numbers, model letters and 1090 counts are the same as in
its report) and final_decision_test.csv (the test, built on the laptop by final_test_build.py).

THE RULE (fixed before any run on the final-decision test: on 2026-12-12 for prompts v8 and v9; on 2026-12-13,
narrowed to prompt v9, with a new step: it must flag fewer papers than the backup result; both changes the user's
choice. RULE_HISTORY records each change and the report checks the constants against it). The aim: a high
sensitivity, and fewer papers to read in the 1090 than the backup result.
  1. An answer is a model with its settings (prompt version, think-more, build) in ONE test, zero-shot or few-shot,
     as in yes_papers.py. The rule takes the answers of prompt v9 (RULE_PROMPTS) that have a complete run on the
     final-decision test (all of its papers) and a complete 1090 run (every paper of Phase 2 batch 1; not a --limit
     run). Answers of other prompt versions on the test (v8) are shown for the record and change nothing.
  2. Each answer counts with its FIRST complete run on the final-decision test; a later run does not replace it.
  3. The gate: a sensitivity of at least 95% (GATE_SENSITIVITY) in that run, as run_history.csv holds it
     (scikit-learn's recall, written by relevance_qwen.py), one decimal as shown. A reply that is neither answer
     counts as wrong there.
  4. Of the answers that pass the gate, the one whose 1090 runs flag the FEWEST papers (every paper any of its
     complete 1090 runs called relevant, as yes_papers.py counts them). A tie goes to the higher sensitivity, then the
     higher specificity, in that run; answers still tied are all taken, and their papers read together.
  5. It must flag FEWER papers than the backup result's 12 (BEAT_BACKUP; tied answers: their papers together). If the
     best does not, the next in that order that does is taken (only tied answers can make that happen).
  6. If no answer passes the gate, or none flags fewer papers, THE BACKUP RESULT stands: locked in on 2026-12-12 as
     plain python3 yes_papers.py gave it then (prompt v8 on the 20-20: B v8 few-shot, and the 12 papers of its 1090
     run; BACKUP_ANSWER, BACKUP_PAPERS). If yes_papers.py now gives another, the report says CHECK and keeps these.
  The papers to read are the 1090 papers of the chosen answer(s).
The report says NOT FINAL YET while the pick can still change: an answer that passes the gate has no complete 1090
run yet; an answer of the rule's prompts has a 1090 run or a run on the test but no complete run on the test yet; a
model with a complete prompt v8 run on the 1090 (the backup's prompt: A and B) has no run of the rule's prompts on
the test yet (its job queued or loading its model, or not submitted); a run of the rule's prompts has no finished
record and can still change the pick (on the test: it holds an answer with no complete run there yet; on the 1090:
an answer that has not failed the gate), with what to do (wait, or resume it: a new run would leave the folder
open); all_results.csv holds such decisions of a run that run_history.csv does not list; or run_history.csv lists
such a run whose missing decisions could change the pick. A rerun on the 1090 (the reruns of 2026-12-13) counts
like the first 1090 run once it is complete, so a stopped one is to be resumed, not left (a 1090 run can only add
papers). A rerun on the test cannot change the pick (step 2). Under the pick, its runs one by one: each run on the
test (sensitivity, specificity, the relevant papers it missed, its forced decisions) and, with more than one, their
spread; each 1090 run with the papers no earlier run flagged; and its runs with no finished record yet. Part 1
also says why the test and the rule replace the first plan (the top answers by sensitivity on the 20-20) and, for
the record, what that plan's ranking gives on the test (the top 3 by sensitivity and their 1090 papers). It
says CHECK when the constants differ from RULE_HISTORY's last line, when a run on the test (or a run of the rule's
prompts on the 1090) started before the rule's last change, or when yes_papers.py gives another backup result.
The rule reads every metric it uses from run_history.csv. Part 4 computes metrics again, only because its ground
truth changes, with relevance_qwen.py's own compute_metrics (scikit-learn).

No regular expressions; no f-strings (Python 3.6).
"""

import argparse
import datetime as dt
import importlib.util
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent                       # recall/claude-misc
sys.path.insert(0, str(HERE))
import yes_papers as yp  # noqa: E402  (next to this script: the same answers, run numbers and 1090 counts)

TEST_CSV = HERE / "final_decision_test.csv"
OUT_NAME = "final_test_report.txt"
# THE RULE's constants, fixed before any run on the final-decision test. Change them only before the runs, and then
# add a line to RULE_HISTORY with the new values and the time: the report checks its last line against them
RULE_PROMPTS = ("v9",)                   # the prompt versions the rule takes
GATE_SENSITIVITY = 95.0                  # the gate: sensitivity (percent, one decimal as written) in the first run
BEAT_BACKUP = True                       # the pick must flag FEWER 1090 papers than the backup result, or it stands
RULE_HISTORY = (                         # (when, in QUEST's time like its run ids; RULE_PROMPTS, GATE_SENSITIVITY,
    #                                       BEAT_BACKUP; what changed)
    ("2026-12-12", ("v8", "v9"), 95.0, False, "set for prompts v8 and v9"),
    ("2026-12-13 03:04", ("v9",), 95.0, True, "narrowed to prompt v9, and the pick must flag fewer papers than the "
                                              "backup result (both the user's choice)"),
)
# THE BACKUP RESULT, locked in on 2026-12-12: plain python3 yes_papers.py's pick then (prompt v8 on the 20-20: B v8
# few-shot) and the 12 papers its 1090 run flagged. The rule compares with these, whatever yes_papers.py gives later
BACKUP_ANSWER = ("v1", "Qwen/Qwen4-35B-A3B-FP8", "v8", "few-shot")      # (build, model, prompt, test)
BACKUP_PAPERS = ("5282", "5283", "5880", "6112", "6335", "6485", "6499", "6695", "6765", "9075", "10006", "10213")
PH_TEST, PH_1090 = "5", "3"              # the final-decision test; Phase 3 = the 1090
YES, NO = yp.YES, yp.NO
LEFT_OUT = "left out"                    # part 4: a 20-20 paper the coders made no decision on (scored by none)


def answers_text(n):
    return "%d answer%s" % (n, "" if n == 1 else "s")


def stamp_of(run_id):
    """when a run started, from its id (QUEST's time): 'p5_v1_..._20261213-090500' -> '20261213-0905'; '' if none"""
    s = run_id.rsplit("_", 1)[-1]
    return s[:13] if len(s) >= 13 and s[8] == "-" and s[:8].isdigit() and s[9:13].isdigit() else ""


def history_stamp(when):
    """RULE_HISTORY's '2026-12-13 03:10' -> '20261213-0310', comparable with stamp_of()"""
    return when.replace("-", "").replace(" ", "-").replace(":", "")


class Report(object):
    def __init__(self, runs_dir):
        self.runs_dir = runs_dir
        self.rec = yp.Records(runs_dir)       # as plain yes_papers.py: its rule gives the backup result
        rows = yp.read_csv(TEST_CSV)
        if not rows:
            sys.exit("[FINAL TEST] %s not found here: it comes with the patch (README_relevance.md)" % TEST_CSV.name)
        self.test = dict((r["paper number"], r) for r in rows if r.get("in test") == "yes")
        self.seeds = dict((r["paper number"], r) for r in rows if r.get("in 20-20"))
        self.n_yes = sum(1 for r in self.test.values() if r["ground-truth"] == YES)
        self.n_no = len(self.test) - self.n_yes
        self.n_new_yes = sum(1 for r in self.test.values() if r["ground-truth"] == YES and not r.get("in 20-20"))
        self.left = [r for r in rows if r.get("in test") != "yes"]
        self.label = "%d-%d" % (self.n_yes, self.n_no)
        # every decision of Phase 5 (the test) and Phase 1 (the 20-20): (run id, answer) -> {paper: (said, truth)};
        # and the runs of the rule's prompts on the test and the 1090 whose decisions are in all_results.csv but that
        # run_history.csv does not list (yes_papers.py leaves those decisions out)
        self.dec = {PH_TEST: {}, "1": {}}
        self.unknown = {PH_TEST: set(), PH_1090: set()}
        for r in yp.read_csv(runs_dir / "all_results.csv"):
            ph, rid = r.get("phase", ""), r.get("run_id", "")
            if rid not in self.rec.number:
                if ph in self.unknown and yp.answer_of(r)[2] in RULE_PROMPTS:
                    self.unknown[ph].add(rid)
            elif ph in self.dec:
                self.dec[ph].setdefault((rid, yp.answer_of(r)), {})[r.get("paper number", "")] = (
                    r.get("machine-output", ""), r.get("ground-truth", ""))

    # ---- the test runs of an answer ----------------------------------------------------------------------------
    def test_runs(self, c):
        """answer c's runs on the final-decision test, oldest first: [(run id, counted, why not)]"""
        out = []
        for rid in self.rec.runs.get((c, PH_TEST), []):
            dec = self.dec[PH_TEST].get((rid, c), {})
            if (rid, c) in self.rec.incomplete or not dec:
                out.append((rid, False, "its decisions are not all in all_results.csv"))
            elif set(dec) != set(self.test):
                out.append((rid, False, "it decided %d papers, not the %d of this test (a --limit run, or another "
                                        "build of the test)" % (len(dec), len(self.test))))
            elif any(dec[p][1] != self.test[p]["ground-truth"] for p in dec):
                out.append((rid, False, "its ground truth differs from final_decision_test.csv"))
            else:
                out.append((rid, True, ""))
        return out

    def first_run(self, c):
        for rid, ok, _ in self.test_runs(c):
            if ok:
                return rid
        return None

    def metric(self, rid, c, name):
        return yp.value(self.rec.row[(rid, c)].get(name))

    def passes(self, rid, c):
        x = self.metric(rid, c, "sensitivity")
        return x is not None and round(x, 1) >= GATE_SENSITIVITY - 1e-9

    def cells(self, rid, c):
        """'77/80 = 96.2%', '48/60 = 80%', balanced accuracy, invalid: one test run, as run_history.csv holds it"""
        h = self.rec.row[(rid, c)]
        tp, fn, tn, fp = (yp.to_int(h.get(k)) for k in ("TP", "FN", "TN", "FP"))
        return ("%d/%d = %s" % (tp, tp + fn, yp.pct(self.metric(rid, c, "sensitivity"))),
                "%d/%d = %s" % (tn, tn + fp, yp.pct(self.metric(rid, c, "specificity"))),
                yp.pct(self.metric(rid, c, "balanced_accuracy")), str(yp.to_int(h.get("invalid"))))

    def flags(self, c):
        """answer c's complete 1090 runs and every paper any of them called relevant (as yes_papers.py counts)"""
        runs = self.rec.full_runs(c, PH_1090)
        papers = set()
        for rid in runs:
            papers.update(self.rec.per_run.get((rid, c), {}).get("yes", []))
        return runs, sorted(papers, key=yp.num_key)

    def flags_of(self, answers):
        """flags() of several answers together (tied answers are read together): (their 1090 runs, their papers)"""
        runs, papers = [], set()
        for c in answers:
            rs, ps = self.flags(c)
            runs += [r for r in rs if r not in runs]
            papers.update(ps)
        return runs, sorted(papers, key=yp.num_key)

    def left_out_text(self):
        """'19 papers: 5 a few-shot example; 3 not readable; ...': why the papers of final_decision_test.csv are not
        in the test, from its 'why' column (and, for another coding status, the status)"""
        why = {}
        for r in self.left:
            w = r.get("why", "")
            w = w[len("left out: "):] if w.startswith("left out: ") else w
            w = w.split(" (")[0]
            if w == "coding status not in the rule":
                w = "coding status '%s'" % r.get("coding_status", "")
            why.setdefault(w, []).append(r.get("paper number", ""))
        return "%s -- %s" % (yp.plural(len(self.left), "paper"), "; ".join(
            "%s: %s" % (w, ", ".join(sorted(ps, key=yp.num_key))) for w, ps in sorted(
                why.items(), key=lambda x: (-len(x[1]), x[0])))) if self.left else "none"

    def runs_words(self, runs):
        return yp.runs_text([self.rec.number[r] for r in runs])

    def name(self, c):
        return self.rec.short_name(c)

    def paper(self, p):
        """a test paper's number, '7 (seed list)' for one numbered from the seed list (its paper_id is S7): Phase 2's
        paper 7 is another paper"""
        r = self.test.get(p) or self.seeds.get(p) or {}
        return p + (" (seed list)" if r.get("paper_id", "").startswith("S") else "")

    # ---- the rule --------------------------------------------------------------------------------------------------
    def rule(self):
        """(chosen, above, pending, passed, failed, tested, missing) under THE RULE: lists of answers, but above = the
        groups of answers (tied answers are one group) ranked above the chosen one, or all of them when none is
        chosen, that do not flag fewer 1090 papers than the backup result (BEAT_BACKUP; when none does, chosen is
        empty and the backup result stands); missing = the answers of the rule's prompts with a complete 1090 run, or
        a run on the test, but no complete run on the test"""
        tested = [c for c in self.rec.in_order(set(c for (c, ph) in self.rec.runs if ph == PH_TEST))
                  if c[2] in RULE_PROMPTS and self.first_run(c)]
        missing = [c for c in self.rec.in_order(set(
            c for (c, ph) in self.rec.runs if c[2] in RULE_PROMPTS and
            (ph == PH_TEST or (ph == PH_1090 and self.rec.full_runs(c, PH_1090))))) if not self.first_run(c)]
        passed = [c for c in tested if self.passes(self.first_run(c), c)]
        failed = [c for c in tested if c not in passed]
        ready = [c for c in passed if self.flags(c)[0]]
        pending = [c for c in passed if c not in ready]

        def key(c):
            rid = self.first_run(c)
            spec = self.metric(rid, c, "specificity")
            return (len(self.flags(c)[1]), -round(self.metric(rid, c, "sensitivity"), 1),
                    -(round(spec, 1) if spec is not None else -1.0))
        ready.sort(key=key)
        groups = []                           # best first; answers still tied make one group, read together
        for c in ready:
            if groups and key(c) == key(groups[-1][0]):
                groups[-1].append(c)
            else:
                groups.append([c])
        chosen, above = (groups[0] if groups else []), []
        if BEAT_BACKUP:
            for i, g in enumerate(groups):
                if len(self.flags_of(g)[1]) < len(self.backup()[1]):
                    chosen, above = g, groups[:i]
                    break
            else:
                chosen, above = [], groups
        return chosen, above, pending, passed, failed, tested, missing

    @staticmethod
    def key_of(c):
        """an answer as a run folder names it: (model, think-more, prompt, test), its build left out"""
        return yp.base_model(c[1]), yp.think_of(c[1]), c[2], c[3]

    def todo(self, u):
        """what to do with the run folder u (yes_papers.py's unfinished_runs(): no finished record), from its job log:
        wait for the job that resumes it, resume it (the command), or read its error first"""
        j = self.rec.job_of_run(u["rid"])
        if j and j["resume"] == u["rid"] and not j["log"]:
            return "a job to resume it is queued (relevance_runs/%s/%s.sbatch): wait for it" % (yp.LOGS, j["name"])
        resume = "resume it: python3 run_on_quest.py --phase %s --sbatch -- --resume relevance_runs/%s" % (
            u["phase"], u["path"])
        log = "its job log (relevance_runs/%s/%s.log)" % (yp.LOGS, j["name"]) if j else ""
        if j and j["end"] == "error":
            return "%s ends with an error: read it before resuming the run" % log
        if j and j["end"]:
            return "%s ends %s, so it has stopped; %s (a new run would leave this folder open)" % (
                log, yp.END_WORDS[j["end"]], resume)
        return "still running, or stopped (squeue -u $USER shows which); if it stopped, %s" % resume

    def open_runs(self, failed):
        """the run folders of the rule's prompts on the test or the 1090 with no finished record (yes_papers.py's
        unfinished runs, not those whose lines run_history.csv lost: waits() asks to restore them) that can still
        change the pick, each with what to do (todo): a run on the test that holds an
        answer with no complete run on the test yet; a 1090 run that holds an answer that has not failed the gate (its
        papers would count; a rerun's too, since the reruns of 2026-12-13, so a stopped rerun is to be resumed, not
        left). Left out: a run on the test whose answers all have their first complete run there (the pick's are in
        run_lines), and a 1090 run whose answers all failed the gate"""
        have = set(self.key_of(c) for (c, ph) in self.rec.runs
                   if ph == PH_TEST and c[2] in RULE_PROMPTS and self.first_run(c))
        lost = set(self.key_of(c) for c in failed)
        full = set(self.key_of(c) for (c, ph) in self.rec.runs
                   if ph == PH_1090 and c[2] in RULE_PROMPTS and self.rec.full_runs(c, PH_1090))
        out = []
        lost_lines = self.unknown[PH_TEST] | self.unknown[PH_1090]
        for u in self.rec.unfinished_runs():
            prompts = [p for p in u["prompts"] if p in RULE_PROMPTS]
            if not prompts or u["phase"] not in (PH_TEST, PH_1090) or u["rid"] in lost_lines:
                continue                      # (lost_lines: finished, its run_history.csv lines lost: waits() says so)
            keys = [(u["model"], u["think"], p, t) for p in prompts for t in u["tests"]]
            need = [k for k in keys if (k not in have if u["phase"] == PH_TEST else k not in lost)]
            if not need:
                continue                      # its answers have their first complete test run, or failed the gate
            where = "%s (%s, %s, prompt%s %s, %s%s)" % (
                u["path"], "the %s test" % self.label if u["phase"] == PH_TEST else "the 1090",
                self.rec.letter(u["model"]), "" if len(prompts) == 1 else "s", ", ".join(prompts),
                " and ".join(u["tests"]),
                "; a rerun: once it is complete, its papers count too"
                if u["phase"] == PH_1090 and all(k in full for k in need) else "")
            out.append("%s: %s" % (where, self.todo(u)))
        return out

    def unseen(self):
        """[(model, job)]: the models (letters) with a complete 1090 run of the backup's prompt (yes_papers.py's
        RULE_PROMPT, v8) and no run of the rule's prompts on the test at all, finished or still going; job = the newest
        job of phase 5 for its model preset and the rule's prompts that has started no run yet (queued, or loading
        its model: its .sbatch in relevance_runs/logs/), or None (no job submitted, or one the report cannot match)"""
        def model(c):
            return yp.base_model(c[1]), yp.think_of(c[1])
        seen = set(model(c) for (c, ph) in self.rec.runs if ph == PH_TEST and c[2] in RULE_PROMPTS)
        seen.update((u["model"], u["think"]) for u in self.rec.unfinished_runs()
                    if u["phase"] == PH_TEST and any(p in RULE_PROMPTS for p in u["prompts"]))
        out = []
        for c in self.rec.in_order(set(c for (c, ph) in self.rec.runs if ph == PH_1090 and c[2] == yp.RULE_PROMPT)):
            if self.rec.full_runs(c, PH_1090) and model(c) not in seen:
                name = self.rec.letter(c[1]) + (" think-more %s" % model(c)[1] if model(c)[1] else "")
                if name in [n for n, _ in out]:
                    continue
                job = None
                for j in reversed(self.rec.jobs()):
                    if (j["phase"] == PH_TEST and j["preset"] == self.rec.preset_of(c) and not j["rid"]
                            and not j["resume"] and not j["end"]
                            and any(p in RULE_PROMPTS or p == "all" for p in j["prompts"])):
                        job = j
                        break
                out.append((name, job))
        return out

    def waits(self, pending, missing, failed):
        """what the pick still waits for: [] when it is final"""
        out = []
        if pending:
            out.append("%s pass%s the gate but ha%s no complete 1090 run yet" % (
                ", ".join(self.name(c) for c in pending), "es" if len(pending) == 1 else "",
                "s" if len(pending) == 1 else "ve"))
        if missing:
            out.append("%s ha%s a 1090 run or a run on the %s test, but no complete %s run yet" % (
                ", ".join(self.name(c) for c in missing), "s" if len(missing) == 1 else "ve", self.label,
                self.label))
        unseen = self.unseen()
        if unseen:
            out.append("%s ha%s a complete prompt %s run on the 1090 but no prompt %s run on the %s test yet (%s)" % (
                ", ".join(n for n, _ in unseen), "s" if len(unseen) == 1 else "ve", yp.RULE_PROMPT,
                " or ".join(RULE_PROMPTS), self.label, "; ".join(
                    "%s: its job %s is queued or loading its model (relevance_runs/%s/%s.sbatch), wait for it" % (
                        n, j["name"], yp.LOGS, j["name"]) if j else
                    "%s: submit its job (README step 4), unless squeue -u $USER lists it" % n for n, j in unseen)))
        runs = self.open_runs(failed)
        if runs:
            out.append("%s no finished record: %s" % ("this run has" if len(runs) == 1 else "these runs have",
                                                      "; ".join(runs)))
        short = []
        for rid, c in sorted(self.rec.incomplete, key=lambda x: (self.rec.number[x[0]], self.rec.order_key(x[1]))):
            ph = self.rec.row[(rid, c)].get("phase")
            if c[2] not in RULE_PROMPTS:
                continue
            if ph == PH_TEST:
                runs, first = self.rec.runs.get((c, PH_TEST), []), self.first_run(c)
                if first is None:
                    short.append("run %d (the %s test, %s, which has no complete run on the test yet)" % (
                        self.rec.number[rid], self.label, self.name(c)))
                elif runs.index(rid) < runs.index(first):
                    short.append("run %d (the %s test, %s: it finished before run %d, the run the rule counts now, "
                                 "so it may be the answer's first complete run)" % (
                                     self.rec.number[rid], self.label, self.name(c), self.rec.number[first]))
            elif ph == PH_1090 and c not in failed:
                short.append("run %d (the 1090, %s: its papers would count too)" % (self.rec.number[rid],
                                                                                  self.name(c)))
        if short:
            out.append("run_history.csv lists %s of prompt %s whose decisions are not all in all_results.csv: %s "
                       "(restore the missing lines)" % ("a run" if len(short) == 1 else "runs",
                                                        " or ".join(RULE_PROMPTS), "; ".join(short)))
        unknown = sorted(self.unknown[PH_TEST] | self.unknown[PH_1090])
        if unknown:
            out.append("all_results.csv holds prompt %s decisions on the %s test or the 1090 of %s that "
                       "run_history.csv does not list: %s (restore %s run_history.csv lines: a run on the test that "
                       "finished first is the one the rule counts, and a 1090 run adds its papers)" % (
                           " or ".join(RULE_PROMPTS), self.label,
                           "a run" if len(unknown) == 1 else "%d runs" % len(unknown),
                           ", ".join(unknown), "its" if len(unknown) == 1 else "their"))
        return out

    def backup(self):
        """the backup result, as locked in on 2026-12-12 (BACKUP_ANSWER, BACKUP_PAPERS) -> ([answers], [papers])"""
        return [BACKUP_ANSWER], sorted(BACKUP_PAPERS, key=yp.num_key)

    def live_backup(self):
        """the backup result plain yes_papers.py gives now (its rule: prompt v8 on the 20-20): ([answers], [papers])"""
        best = self.rec.best_answers(yp.TOP_ANSWERS, PH_1090)
        if not best:
            return [], []
        return [c for _, c in best], sorted((row[0] for row in self.rec.top_papers(best, PH_1090)), key=yp.num_key)

    def checks(self):
        """CHECK lines: the rule's constants against RULE_HISTORY's last line; runs that started before the rule's last
        change; yes_papers.py's backup result now against the one locked in"""
        out = []
        last = RULE_HISTORY[-1]
        if (tuple(RULE_PROMPTS), float(GATE_SENSITIVITY), bool(BEAT_BACKUP)) != (tuple(last[1]), float(last[2]),
                                                                                    bool(last[3])):
            out.append("the rule's constants (RULE_PROMPTS %s, GATE_SENSITIVITY %s, BEAT_BACKUP %s) are not those of "
                       "RULE_HISTORY's last line (%s: %s, %s, %s): a change needs its own dated line there" % (
                           ", ".join(RULE_PROMPTS), GATE_SENSITIVITY, BEAT_BACKUP, last[0], ", ".join(last[1]),
                           last[2], last[3]))
        early = sorted(set(rid for (c, ph), rids in self.rec.runs.items() for rid in rids
                           if ph == PH_TEST or (ph == PH_1090 and c[2] in RULE_PROMPTS))
                       | set(u["rid"] for u in self.rec.unfinished_runs() if u["phase"] == PH_TEST or (
                           u["phase"] == PH_1090 and any(p in RULE_PROMPTS for p in u["prompts"]))))
        early = [rid for rid in early if stamp_of(rid) and stamp_of(rid) < history_stamp(last[0])]
        if early:
            out.append("%s started before the rule's last change (%s): %s" % (
                "this run" if len(early) == 1 else "these runs", last[0], ", ".join(early)))
        live_answers, live_papers = self.live_backup()
        b_answers, b_papers = self.backup()
        if (live_answers, live_papers) != (b_answers, b_papers):
            out.append("plain python3 yes_papers.py now gives another backup result than the one locked in on "
                       "2026-12-12: %s. The rule keeps the locked one (a new prompt %s run on the 20-20 or the "
                       "1090, or missing run_history.csv or all_results.csv lines, would do this)" % (
                           "%s, %s: %s" % (" and ".join(self.name(c) for c in live_answers),
                                           yp.plural(len(live_papers), "paper"), ", ".join(live_papers) or "none")
                           if live_answers else "none (no v8 answer reaches its rule)", yp.RULE_PROMPT))
        return out

    def first_test_run(self):
        """(start, run id) of the first run on the test, finished or not, by its id's stamp; None if none"""
        rids = set(rid for (c, ph), xs in self.rec.runs.items() if ph == PH_TEST for rid in xs)
        rids.update(u["rid"] for u in self.rec.unfinished_runs() if u["phase"] == PH_TEST)
        stamped = sorted((stamp_of(r), r) for r in rids if stamp_of(r))
        return stamped[0] if stamped else None

    def who(self, answers):
        """'B v9 few-shot (80-60 run 16: sensitivity 77/80 = 96.2%, specificity 55/60 = 91.7%)'; several: '; '"""
        return "; ".join("%s (%s run %d: sensitivity %s, specificity %s)" % (
            self.name(c), self.label, self.rec.number[self.first_run(c)], self.cells(self.first_run(c), c)[0],
            self.cells(self.first_run(c), c)[1]) for c in answers)

    def forced_in(self, c, rid):
        """answer c's forced decisions in run rid (yes_papers.py's forced(): details.csv), their papers in order"""
        return sorted((k[3] for k in self.rec.forced() if k[0] == rid and k[1] == c[2] and k[2] == c[3]),
                      key=yp.num_key)

    def run_lines(self, answers, picked=True):
        """the answers (the pick; with no pick, the best that passes the gate) run by run: each complete run on the
        test with its sensitivity and specificity, the relevant papers it missed and its forced decisions; with more
        than one, the spread, the mean and the relevant papers found by at least one of them; each complete 1090 run
        with the papers no earlier one flagged; its runs with no finished record yet. The gate counts only
        the first run on the test; the 1090 runs count together (picked: they give the papers to read)"""
        out = []
        for c in answers:
            tests = [rid for rid, ok, _ in self.test_runs(c) if ok]
            r1090 = self.flags(c)[0]
            out += [""] + yp.wrap("%s, run by run (the gate counts only its first run on the %s test; %s):" % (
                self.name(c), self.label, "the papers to read are those of all its 1090 runs together" if picked else
                "its 1090 runs count together"))
            sens, spec, found, flagged = [], [], set(), set()
            for rid in tests:
                dec = self.dec[PH_TEST][(rid, c)]
                flagged.update(p for p, (said, gt) in dec.items() if gt != YES and said == YES)
                miss = sorted((p for p, (said, gt) in dec.items() if gt == YES and said != YES), key=yp.num_key)
                found.update(p for p, (said, gt) in dec.items() if gt == YES and said == YES)
                sens.append(self.metric(rid, c, "sensitivity"))
                spec.append(self.metric(rid, c, "specificity"))
                forced = []
                for p in self.forced_in(c, rid):
                    said, gt = dec.get(p, ("", ""))
                    forced.append("%s %s%s" % (self.paper(p), "yes" if said == YES else "no" if said == NO else "?",
                                               "" if said == gt else " (wrong)"))
                s, sp, _, _ = self.cells(rid, c)
                out += yp.wrap("the %s test, run %d%s: sensitivity %s (%s the gate), specificity %s; missed %s%s" % (
                    self.label, self.rec.number[rid], " (the one the rule counts)" if rid == tests[0] else "", s,
                    "passes" if self.passes(rid, c) else "below", sp, ", ".join(self.paper(p) for p in miss) or "none",
                    "; forced %d: %s" % (len(forced), ", ".join(forced)) if forced else ""), lead="- ", rest="  ")
            if len(tests) > 1:
                gone = sorted((p for p, r in self.test.items() if r["ground-truth"] == YES and p not in found),
                              key=yp.num_key)
                out += yp.wrap("its %d runs on the test: sensitivity from %s to %s, mean %s (%d of %d pass the gate); "
                               "specificity from %s to %s, mean %s. Together, a paper flagged if any run flagged it "
                               "(as the 1090 runs are read): %d/%d = %s of the relevant papers found (missed by all of "
                               "them: %s), %d/%d = %s of the not-relevant ones flagged by none" % (
                                   len(tests), yp.pct(min(sens)), yp.pct(max(sens)), yp.pct(statistics.mean(sens)),
                                   sum(1 for rid in tests if self.passes(rid, c)), len(tests), yp.pct(min(spec)),
                                   yp.pct(max(spec)), yp.pct(statistics.mean(spec)), len(found), self.n_yes,
                                   yp.pct(100.0 * len(found) / self.n_yes),
                                   ", ".join(self.paper(p) for p in gone) or "none", self.n_no - len(flagged),
                                   self.n_no, yp.pct(100.0 * (self.n_no - len(flagged)) / self.n_no)),
                               lead="- ", rest="  ")
            seen = set()
            for rid in r1090:
                yes = sorted(self.rec.per_run.get((rid, c), {}).get("yes", []), key=yp.num_key)
                new = [p for p in yes if p not in seen]
                seen.update(yes)
                forced = self.forced_in(c, rid)
                out += yp.wrap("the 1090, run %d: %s%s%s" % (
                    self.rec.number[rid], yp.plural(len(yes), "paper"),
                    (": " + ", ".join(yes) if yes else "") if rid == r1090[0] else
                    ", %d not flagged by an earlier run%s" % (len(new), ": " + ", ".join(new) if new else ""),
                    "; forced %d: %s" % (len(forced), ", ".join(
                        "%s %s" % (p, "yes" if p in yes else "no") for p in forced)) if forced else ""),
                    lead="- ", rest="  ")
            if len(r1090) > 1:
                out += yp.wrap("its %d 1090 runs together: %s%s%s" % (
                    len(r1090), yp.plural(len(seen), "paper"), " (the papers to read)" if picked else "",
                    ": " + ", ".join(sorted(seen, key=yp.num_key)) if seen else ""), lead="- ", rest="  ")
            lost_lines = self.unknown[PH_TEST] | self.unknown[PH_1090]
            for u in self.rec.unfinished_runs():
                if (u["phase"] in (PH_TEST, PH_1090) and u["model"] == yp.base_model(c[1])
                        and u["think"] == yp.think_of(c[1]) and c[2] in u["prompts"] and c[3] in u["tests"]):
                    if u["rid"] in lost_lines:
                        out += yp.wrap("%s: finished, but run_history.csv does not list it (what to do: NOT FINAL "
                                       "YET above)" % u["path"], lead="- ", rest="  ")
                        continue
                    out += yp.wrap("%s: no finished record yet; %s" % (
                        u["path"], "a run on the %s test: it cannot change the pick, and adds its line here once it "
                        "is complete; %s" % (self.label, self.todo(u)) if u["phase"] == PH_TEST else
                        "a 1090 run: once it is complete, its papers count too (what to do: NOT FINAL YET above)"),
                        lead="- ", rest="  ")
            since = stamp_of(tests[0]) if tests else ""
            for j in self.rec.jobs():
                if (j["phase"] in (PH_TEST, PH_1090) and not j["rid"] and not j["resume"] and not j["end"]
                        and "_smoke" not in j["name"] and j["preset"] == self.rec.preset_of(c)
                        and (not j["think"] or j["think"] == (yp.think_of(c[1]) or "0"))
                        and (c[2] in j["prompts"] or "all" in j["prompts"]) and c[3] in j["tests"]
                        and since and j["name"].rsplit("_", 1)[-1][:13] > since):
                    out += yp.wrap("job %s (%s): no run folder yet: queued or loading its model, unless squeue -u $USER "
                                   "no longer lists it (then it never started a run); %s" % (
                                       j["name"], "the %s test" % self.label if j["phase"] == PH_TEST else "the 1090",
                                       "it cannot change the pick" if j["phase"] == PH_TEST else
                                       "once its run is complete, its papers count too: until then this report does "
                                       "not know of it"), lead="- ", rest="  ")
        return out

    def part_rule(self):
        out = ["#### 1. the rule and what it picks", ""]
        b_answers, b_papers = self.backup()
        history = "; ".join("%s: %s" % (h[0], h[4]) for h in RULE_HISTORY)
        out += yp.wrap("THE RULE (fixed before any run on the final-decision test; %s): of the answers of prompt%s %s "
                       "(a model with its settings, in one test: zero-shot and few-shot are two answers) with a "
                       "complete run on the %s test and a complete 1090 run, take those whose FIRST complete %s run "
                       "has a sensitivity of at least %s; of them, the one whose 1090 runs flag the FEWEST papers (a "
                       "tie: the higher sensitivity, then specificity, in that run; still tied: all of them, their "
                       "papers together)%s: prompt v8 on the 20-20, as locked in on 2026-12-12." % (
                           history, "" if len(RULE_PROMPTS) == 1 else "s", " and ".join(RULE_PROMPTS), self.label,
                           self.label, yp.pct(GATE_SENSITIVITY),
                           ". If it flags FEWER papers than the backup result's %d, read its 1090 papers (if not, the "
                           "next in that order that does); if none passes, or none flags fewer, the backup result "
                           "stands" % len(b_papers) if BEAT_BACKUP else
                           ", and read its 1090 papers. If none passes, the backup result stands"))
        hard = sum(1 for r in self.test.values() if r.get("why") == "excluded after a full read")
        out += [""] + yp.wrap("WHY THIS TEST AND THIS RULE (they replace the first plan: the top answers by "
                              "sensitivity on the 20-20). On the 20-20 one relevant paper moves sensitivity by 5 "
                              "points; its 20 not-relevant seeds were all rejected in 39 of the 44 answer-runs before "
                              "the final test, so it could not tell a careful answer from a lenient one; and 4 of its "
                              "20 relevant seeds were later excluded by the coders after a full read. Ranking by its "
                              "sensitivity picked lenient answers: about 30 papers to read. The %s test, built by a "
                              "fixed rule before any run, has %d relevant papers (the final corpus) and %d not "
                              "relevant, %d of them excluded by the coders only after a full read (they look relevant "
                              "from the abstract): it measures sensitivity %s times more finely, and specificity on "
                              "hard cases. The rule keeps the sensitivity at %s or more there, then reads the fewest "
                              "papers." % (self.label, self.n_yes, self.n_no, hard,
                                           format(self.n_yes / 20.0, "g"), yp.pct(GATE_SENSITIVITY)))
        out += [""] + yp.wrap("The backup result (locked in on 2026-12-12: what plain python3 yes_papers.py gave "
                              "then): %s, %s: %s." % (" and ".join(self.name(c) for c in b_answers),
                                               yp.plural(len(b_papers), "paper"), ", ".join(b_papers)))
        out += [""] + yp.wrap("Prompt %s was written after reading the backup result's papers, so its 1090 count is "
                              "not a fresh measure of it; the gate measures its sensitivity on the test's %d relevant "
                              "papers only." % (" and ".join(RULE_PROMPTS), self.n_yes))
        first = self.first_test_run()
        out += [""] + yp.wrap("The rule's last change: %s (QUEST's time). The first run on the %s test: %s." % (
            RULE_HISTORY[-1][0], self.label, "started %s (%s)" % (yp.stamp_text(first[0]), first[1]) if first else
            "none yet"))
        for x in self.checks():
            out += [""] + yp.wrap("CHECK: %s." % x)
        chosen, above, pending, passed, failed, tested, missing = self.rule()
        waits = self.waits(pending, missing, failed)
        out.append("")
        if not tested:
            out += yp.wrap("Now: no answer of prompt %s has a complete run on the %s test yet, so the backup result "
                           "stands for now." % (" or ".join(RULE_PROMPTS), self.label))
            if waits:
                out += [""] + yp.wrap("Waiting for: %s." % "; ".join(waits))
            return out
        out += yp.wrap("Now: %s of prompt %s with a complete %s run; %d pass%s the gate (%s), %d do%s not%s." % (
            answers_text(len(tested)), " or ".join(RULE_PROMPTS), self.label, len(passed),
            "es" if len(passed) == 1 else "", ", ".join(self.name(c) for c in passed) or "none", len(failed),
            "es" if len(failed) == 1 else "", " (%s)" % ", ".join(self.name(c) for c in failed) if failed else ""))
        if waits:
            out += [""] + yp.wrap("NOT FINAL YET: %s. The pick below can change until then." % "; ".join(waits))
        prompts = " or ".join(RULE_PROMPTS)

        def not_fewer(g):
            """'B v9 few-shot (...); its 1090 run 18 flagged 12 papers, not fewer than the backup result's 12'"""
            runs, papers = self.flags_of(g)
            return "%s%s; %s 1090 %s flagged %s, not fewer than the backup result's %d" % (
                self.who(g), "" if len(g) == 1 else " (tied)", "its" if len(g) == 1 else "together their",
                self.runs_words(runs), yp.plural(len(papers), "paper"), len(b_papers))
        if chosen:
            runs, papers = self.flags_of(chosen)
            out += [""] + yp.wrap("%sTHE RULE PICKS: %s. THE 1090 PAPERS TO READ (%d, from 1090 %s): %s." % (
                "FOR NOW (NOT FINAL), " if waits else "", self.who(chosen), len(papers), self.runs_words(runs),
                ", ".join(papers) or "none"))
            for g in above:
                out += [""] + yp.wrap("Ranked above it but not taken: %s." % not_fewer(g))
            same = set(papers) == set(b_papers)
            out += [""] + yp.wrap("Against the backup result: %d papers instead of %d%s." % (
                len(papers), len(b_papers), " (the same papers)" if same else
                "; in both: %d, only in the backup: %d, only here: %d" % (
                    len(set(papers) & set(b_papers)), len(set(b_papers) - set(papers)),
                    len(set(papers) - set(b_papers)))))
            out += self.run_lines(chosen)
        elif above:
            out += [""] + yp.wrap("%s: of the answers of prompt %s that pass the gate and have a complete 1090 run, "
                                  "none flags fewer papers than the backup result. The best: %s." % (
                                      "FOR NOW (NOT FINAL), THE BACKUP RESULT STANDS" if waits else
                                      "THE BACKUP RESULT STANDS (above)", prompts, not_fewer(above[0])))
            out += self.run_lines(above[0], picked=False)
        elif not pending:
            out += [""] + yp.wrap("No answer of prompt %s passes the gate so far: the backup result stands for now."
                                  % prompts if waits else
                                  "No answer of prompt %s passes the gate: THE BACKUP RESULT STANDS (above)." % prompts)
        else:
            out += [""] + yp.wrap("Nothing to pick yet: the backup result stands until the answers above have their "
                                  "1090 runs.")
        top = self.top_by_sensitivity(3)
        if top:
            runs, papers = self.flags_of(top)
            mine = set(self.flags_of(chosen)[1]) if chosen else set()
            out += [""] + yp.wrap("For the record, not the rule: the first plan ranked the answers by sensitivity "
                                  "alone. On the %s test the top 3 by sensitivity in their first run (then "
                                  "specificity; any prompt) are %s; their 1090 runs flag %s together%s." % (
                                      self.label, ", ".join("%s (%s%s)" % (
                                          self.name(c), yp.pct(self.metric(self.first_run(c), c, "sensitivity")),
                                          "" if self.flags(c)[0] else "; no complete 1090 run") for c in top),
                                      yp.plural(len(papers), "paper"),
                                      ", %d of the pick's %d among them" % (len(set(papers) & mine), len(mine))
                                      if chosen else ""))
        return out

    def top_by_sensitivity(self, k):
        """for the record, the first plan's ranking on the test (not the rule): every answer with a complete run on
        the test, of any prompt, by the sensitivity of its first complete run there, then its specificity; the first
        k (ties beyond that: in yes_papers.py's order)"""
        tested = [c for c in self.rec.in_order(set(c for (c, ph) in self.rec.runs if ph == PH_TEST))
                  if self.first_run(c)]

        def key(c):
            rid = self.first_run(c)
            se, sp = self.metric(rid, c, "sensitivity"), self.metric(rid, c, "specificity")
            return (-(round(se, 1) if se is not None else -1.0), -(round(sp, 1) if sp is not None else -1.0))
        return sorted(tested, key=key)[:k]

    # ---- every answer on the test --------------------------------------------------------------------------------
    def part_answers(self, fence=False):
        """part 2; fence: the table between ``` lines (for yes_papers.py, whose report is also a Markdown file)"""
        out = ["", "#### 2. every answer on the %s test (%d relevant, %d not relevant papers)" % (
            self.label, self.n_yes, self.n_no), ""]
        answers = self.rec.in_order(set(c for (c, ph) in self.rec.runs if ph == PH_TEST))
        if not answers:
            return out + yp.wrap("No run on the %s test yet (run_on_quest.py --phase 5)." % self.label)
        out += yp.wrap("Each answer's first complete run (the one the rule counts). The rule takes only the answers "
                       "of prompt %s; the others are shown for the record, and (backup) marks the backup result's "
                       "answer. Sensitivity: relevant papers called relevant; specificity: not-relevant papers called "
                       "not relevant; both from run_history.csv (scikit-learn). Gate: sensitivity at least %s. 1090: "
                       "the answer's complete 1090 runs and the papers they flagged." % (
                           " or ".join(RULE_PROMPTS), yp.pct(GATE_SENSITIVITY)))
        b_answers = self.backup()[0]
        rows, later = [], []
        for c in answers:
            runs = self.test_runs(c)
            rid = self.first_run(c)
            r1090, papers = self.flags(c)
            name = self.name(c) + (" (backup)" if c in b_answers else "")
            if rid is None:
                rows.append([name, "-", "no complete run", "", "", "", "", "", ""])
            else:
                s, p, b, inv = self.cells(rid, c)
                rows.append([name, str(self.rec.number[rid]), s, p, b, inv,
                             "yes" if self.passes(rid, c) else "no",
                             self.runs_words(r1090) if r1090 else "none yet",
                             str(len(papers)) if r1090 else "-"])
            for x, ok, why in runs:
                if x != rid:
                    if ok:
                        s, p, b, _ = self.cells(x, c)
                        later.append("%s, run %d (not counted: not its first): sensitivity %s, specificity %s"
                                     % (self.name(c), self.rec.number[x], s, p))
                    else:
                        later.append("%s, run %d (not counted): %s" % (self.name(c), self.rec.number[x], why))
        grid = yp.table(["answer", "run", "sensitivity", "specificity", "balanced\naccuracy", "invalid",
                         "gate", "1090\nruns", "1090\npapers"], rows, right=(1, 5, 8))
        out += [""] + (["```"] + grid + ["```"] if fence else grid)
        for line in later:
            out += yp.wrap(line, lead="  - ", rest="    ")
        return out

    def top_block(self):
        """THE FINAL TEST for the top of yes_papers.py's report (its final_test()): {"rule": part 1 without its
        heading; "short": part 1 from its first CHECK line (or its "Now:") on, for the end of what yes_papers.py
        prints; "answers": part 2 without its heading, its table between ``` lines; "settled": True when nothing can
        change the outcome any more (an answer of the rule's prompts has a complete run on the test, and no NOT FINAL
        YET); "picked": True when the rule picks an answer for good (settled); "papers": the 1090 papers to read then;
        "who": the pick and its run on the test then (else [] and ''); "rule_words": the rule in a few words; "label":
        the test, '80-60'; "backup_who", "backup_papers": the backup result as locked in (it stands unless the rule
        picks); "backup_moved": True when plain yes_papers.py's own rule gives another backup result now (part 1's
        CHECK)}"""
        chosen, above, pending, passed, failed, tested, missing = self.rule()
        settled = bool(tested) and not self.waits(pending, missing, failed)
        picked = bool(chosen) and settled
        b_answers, b_papers = self.backup()
        rule = self.part_rule()[2:]                       # without "#### 1. the rule and what it picks", ""
        start = ([i for i, x in enumerate(rule) if x.startswith("CHECK: ")] or
                 [i for i, x in enumerate(rule) if x.startswith("Now: ")] or [0])
        words = ("the final test (final_test_report.py): of the prompt %s answers with a complete run on the %s test "
                 "and a complete 1090 run, those whose first %s run has a sensitivity of at least %s; of them, the "
                 "one whose 1090 runs flag the fewest papers%s" % (
                     " or ".join(RULE_PROMPTS), self.label, self.label, yp.pct(GATE_SENSITIVITY),
                     ", if fewer than the backup result's %d" % len(self.backup()[1]) if BEAT_BACKUP else ""))
        return {"rule": rule, "short": rule[start[0]:], "answers": self.part_answers(fence=True)[3:],
                "settled": settled, "picked": picked, "papers": self.flags_of(chosen)[1] if picked else [],
                "who": self.who(chosen) if picked else "", "rule_words": words, "label": self.label,
                "backup_who": " and ".join(self.name(c) for c in b_answers), "backup_papers": list(b_papers),
                "backup_moved": self.live_backup() != (b_answers, b_papers)}

    def part_papers(self):
        """the relevant papers each answer missed and the not-relevant ones it flagged, in its first complete run"""
        out = ["", "#### 3. the papers behind the numbers (first complete run of each answer)", ""]
        answers = [c for c in self.rec.in_order(set(c for (c, ph) in self.rec.runs if ph == PH_TEST))
                   if self.first_run(c)]
        if not answers:
            return out + yp.wrap("No complete run yet.")
        out += yp.wrap("missed = a relevant paper (final corpus) called not relevant, or no valid answer; flagged = a "
                       "not-relevant paper called relevant, or no valid answer (as the metrics count them; full "
                       "read: excluded by the coders after a full read; 20-20: one of the 20-20's not-relevant seeds, "
                       "or one of its relevant seeds the coders excluded after a full read).")
        missed_by, flagged_by = {}, {}
        for c in answers:
            dec = self.dec[PH_TEST][(self.first_run(c), c)]
            miss = sorted((p for p, (said, gt) in dec.items() if gt == YES and said != YES), key=yp.num_key)
            flag = sorted((p for p, (said, gt) in dec.items() if gt == NO and said != NO), key=yp.num_key)
            for p in miss:
                missed_by.setdefault(p, []).append(c)
            for p in flag:
                flagged_by.setdefault(p, []).append(c)
            full = [p for p in flag if not self.test[p].get("in 20-20")]
            seed = [p for p in flag if self.test[p].get("in 20-20")]
            new = [p for p in miss if not self.test[p].get("in 20-20")]
            shown = ", ".join(self.paper(p) + (" (20-20)" if self.test[p].get("in 20-20") else "") for p in miss)
            out += [""] + yp.wrap("%s: missed %d%s; of the %d relevant papers not in the 20-20: %d" % (
                self.name(c), len(miss), ": " + shown if miss else "", self.n_new_yes, len(new)), lead="- ", rest="  ")
            out += yp.wrap("flagged %d: full read %d%s; 20-20 %d%s" % (
                len(flag), len(full), " (%s)" % ", ".join(self.paper(p) for p in full) if full else "", len(seed),
                " (%s)" % ", ".join(self.paper(p) for p in seed) if seed else ""), lead="  ", rest="  ")
        for title, by in (("Relevant papers missed by any answer", missed_by),
                          ("Not-relevant papers flagged by any answer", flagged_by)):
            if not by:
                continue
            out += ["", "%s (how many of the %d answers; title):" % (title, len(answers))]
            for p in sorted(by, key=lambda p: (-len(by[p]), yp.num_key(p))):
                r = self.test[p]
                out += yp.wrap("%s  %d  %s%s" % (self.paper(p), len(by[p]), yp.cut(r.get("title", ""), 70),
                                                 " [20-20]" if r.get("in 20-20") else ""), lead="  ", rest="     ")
        return out

    # ---- the 20-20 again, with the coders' final decisions -----------------------------------------------------
    def part_seeds(self):
        out = ["", "#### 4. the 20-20 scored again with the coders' final decisions", ""]
        changed = sorted((p for p, r in self.seeds.items() if
                          (r["in 20-20"] == "relevant seed") != (r.get("coders' decision") == "relevant")),
                         key=yp.num_key)
        n_yes = sum(1 for r in self.seeds.values() if r.get("coders' decision") == "relevant")
        n_no = sum(1 for r in self.seeds.values() if r.get("coders' decision") == "not relevant")
        out += yp.wrap("The 20-20 as the runs scored it, and again with the coders' final decisions: relevant = the "
                       "final corpus, not relevant = excluded (after a full read, or from the title and abstract), "
                       "no decision = left out. That makes it %d relevant and %d not relevant; changed: %s." % (
                           n_yes, n_no, ", ".join(
                               "%s (%s)" % (p, "not relevant" if self.seeds[p].get("coders' decision") ==
                                            "not relevant" else "left out: " + self.seeds[p].get("coding_status", ""))
                               for p in changed)))
        missing = [pkg for pkg in ("numpy", "sklearn", "statsmodels") if importlib.util.find_spec(pkg) is None]
        if missing:
            return out + [""] + yp.wrap("NOT COMPUTED HERE: this needs scikit-learn and statsmodels (missing: %s). Run "
                                        "this script in the scales env (the top of this file) for part 4."
                                        % ", ".join(missing))
        try:      # its own compute_metrics: scikit-learn, invalid replies count as wrong; it exits if they cannot load
            import relevance_qwen as rq
            rq.metric_packages()
        except (SystemExit, Exception) as e:
            return out + [""] + yp.wrap("NOT COMPUTED HERE: scikit-learn and statsmodels are installed but do not load "
                                        "(%s). Run this script in the scales env, with LD_PRELOAD (the top of this "
                                        "file), for part 4." % yp.cut(str(e).strip() or type(e).__name__, 160))

        def new_truth(p, gt):
            r = self.seeds.get(p)
            if r is None or gt not in (YES, NO):
                return gt                        # a seed_special paper: unscored, as before
            d = r.get("coders' decision")
            return YES if d == "relevant" else NO if d == "not relevant" else LEFT_OUT

        b_answers = self.backup()[0]
        rows, odd = [], []
        order = self.rec.in_order(set(c for _, c in self.dec["1"]))
        keys = sorted(self.dec["1"], key=lambda k: (order.index(k[1]), self.rec.number[k[0]]))
        for rid, c in keys:
            if (rid, c) in self.rec.incomplete:
                continue
            dec = self.dec["1"][(rid, c)]
            old = [{"machine-output": s, "ground-truth": g} for s, g in dec.values()]
            new = [{"machine-output": s, "ground-truth": new_truth(p, g)} for p, (s, g) in dec.items()]
            mo, mn = rq.compute_metrics(old), rq.compute_metrics(new)
            h = self.rec.row.get((rid, c)) or {}
            if (rq._f(mo["sensitivity"]), rq._f(mo["specificity"])) != (h.get("sensitivity"), h.get("specificity")):
                odd.append("run %d, %s: computed again %s/%s, run_history.csv %s/%s" % (
                    self.rec.number[rid], self.name(c), rq._f(mo["sensitivity"]), rq._f(mo["specificity"]),
                    h.get("sensitivity"), h.get("specificity")))
            said = []
            for p in changed:
                x = dec.get(p, ("", ""))[0]
                said.append("yes" if x == YES else "no" if x == NO else "-" if not x else "?")
            rows.append([self.name(c) + (" (backup)" if c in b_answers else ""), str(self.rec.number[rid]),
                         rq._f(mo["sensitivity"]), rq._f(mo["specificity"]), rq._f(mo["balanced_accuracy"]),
                         "%d/%d = %s" % (mn["tp"], mn["n_gt_yes"], rq._f(mn["sensitivity"])),
                         "%d/%d = %s" % (mn["tn"], mn["n_gt_no"], rq._f(mn["specificity"])),
                         rq._f(mn["balanced_accuracy"])] + said)
        if not rows:
            return out + [""] + yp.wrap("No complete 20-20 run.")
        out += [""] + yp.table(["answer", "run", "sens.", "spec.", "bal.", "sensitivity", "specificity", "balanced"]
                               + changed, rows, right=(1, 2, 3, 4, 7),
                               groups=((2, 4, "as run"), (5, 7, "coders' final decisions"))
                               + (((8, 7 + len(changed), "its answer"),) if changed else ()))
        out += [""] + yp.wrap("Metrics from scikit-learn (relevance_qwen.py's compute_metrics; a reply that is neither "
                              "answer counts as wrong; '?': such a reply, '-': not decided in that run).")
        if odd:
            out += [""] + yp.wrap("CHECK: computed again, these differ from run_history.csv: " + "; ".join(odd))
        return out


def main():
    ap = argparse.ArgumentParser(description="the final-decision test (Phase 5): the rule against the backup result, "
                                             "every answer on the test, and the 20-20 scored again with the coders' "
                                             "final decisions (the top of this file)")
    ap.add_argument("--runs-dir", default=str(HERE / "relevance_runs"),
                    help="the relevance_runs/ folder to read (default: %(default)s)")
    a = ap.parse_args()
    runs_dir = Path(a.runs_dir)
    rep = Report(runs_dir)
    lines = ["FINAL-DECISION TEST REPORT (Phase 5, the %s test) -- made %s from %s" % (
        rep.label, dt.datetime.now().strftime("%Y-%m-%d %H:%M"), yp.plural(len(rep.rec.run_ids), "finished run")), ""]
    lines += yp.wrap("The %s test: %d papers labelled by the coders' final decisions (final_decision_test.csv): %d "
                     "relevant (the final corpus) and %d not relevant (excluded after a full read, and the 20-20's "
                     "not-relevant seeds); %d of them are the 20-20's papers, the rest new to the prompts. Left out: "
                     "%s." % (rep.label, len(rep.test), rep.n_yes, rep.n_no,
                              sum(1 for r in rep.test.values() if r.get("in 20-20")), rep.left_out_text()))
    lines += [""] + rep.part_rule() + rep.part_answers() + rep.part_papers() + rep.part_seeds()
    if rep.rec.checks:
        lines += ["", "#### notes on the records", ""]
        for x in rep.rec.checks:
            lines += yp.wrap(x, lead="- ", rest="  ")
    for line in lines:
        yp.say(line)
    out = runs_dir / OUT_NAME
    yp.write_text(out, lines)
    yp.say("\n[FINAL TEST] saved %s" % yp.shown_path(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
