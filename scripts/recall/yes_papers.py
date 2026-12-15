#!/usr/bin/env python3
"""
yes_papers.py -- THE REPORT OF THE RECALL CHECK: at the top, THE PAPERS TO READ: THE FINAL TEST (final_test_report.py,
next to this script: of the prompt v9 answers whose first 80-60 run has a sensitivity of at least 95%, the one whose
1090 runs flag the fewest papers, if fewer than the backup result's 12), its pick and its papers with their titles
(when it picks none, the backup result as locked in on 2026-12-12: B v8 few-shot's 12 papers; while it is not final,
what it waits for); then the backup rule (this report's own rule, the rule before the final test, which gave the
backup result: of the prompt v8 answers, take the one with the best balance of sensitivity and specificity in a single
20-20 run, as long as that balance is at least 95%, and read every 1090 paper it called relevant); then which models
we tested, how they did, how they decided the two special papers, the papers every answer called relevant, and every
variation we tried. It is built from the run records each time it runs, so run it again after new runs: a new model,
prompt version or phase shows up by itself.

QUICK START (QUEST: cd /path/to/project/recall/recall/claude-misc; or the laptop, on a copy of relevance_runs/)
  python3 yes_papers.py                  # the report: printed here, and saved as relevance_runs/yes_papers.txt;
                                         # THE PAPERS TO READ: at its top (the final test: its rule, its pick and
                                         # the papers with their titles), again at the end of what is printed, and
                                         # in relevance_runs/final_test_papers.csv (top_papers.csv: the backup
                                         # rule's)
  python3 yes_papers.py --paper 6112     # one paper in full: every answer, and what each model that said yes wrote
  python3 yes_papers.py --paper 6010,7000 > special.txt   # what EVERY answer wrote about the special papers
  python3 yes_papers.py --runs-dir ~/Desktop/relevance_runs --out-dir ~/Desktop/report   # a copy of relevance_runs/
  python3 yes_papers.py --top-answers 3  # the 3 best prompt v8 answers at 95% or more (fewer when fewer reach it),
                                         # saved in a folder of its own: the full report stays
  python3 yes_papers.py --top-prompt all --rank sensitivity --top-answers 3 --min-balanced 0
                                         # the rule before 2026-12-12: the top 3 of every prompt version by
                                         # sensitivity, no floor (saved in a folder of its own too)

THE REPORT, in this order (relevance_runs/yes_papers.txt; yes_papers.md is the same text, for a Markdown viewer):
  the papers to read    THE FINAL TEST, as final_test_report.py gives it (its parts 1 and 2): the rule, what it
                        picks, the papers to read with their titles (the pick's, or the backup result's as locked
                        in; while it is not final: wait), and every answer on the 80-60 test. When it cannot be read
                        (no final_decision_test.csv), the report says so and goes on as before
  the backup rule       (without a final test: "the rule") this report's own rule (prompt v8 on the 20-20), in
                        words, and what it gives now: the answer it takes (a model with its settings, in ONE test:
                        zero-shot and few-shot count apart), its 20-20 result, and the numbers of the 1090 papers
                        it called relevant (the 5450 too, once run)
  its papers            (without a final test: "the papers to read") the answer the backup rule takes, then every
                        1090 paper it called relevant, with its title and the runs that said yes; how it ranks
                        and a caution; for the best on the 20-20 with no finished 1090 run: the command to start
                        one, or what its queued, running or stopped job needs (a list of the same kind for the
                        5450 once such an answer has a finished 5450 run)
  in short              the whole report in a few lines
  models                which models we tested (A, B, C ...), and their runs
  data                  the 20-20 test and the 2 special papers (Phase 1), the 1,090 (Phase 3), the 5,450 (Phase 4)
  results: 20-20        per model, prompt version and test: sensitivity k/20, specificity k/20, the runs; a bar
                        chart; in short: the best answer, few-shot against zero-shot, the prompt versions,
                        think-more, how much a rerun moves, and which relevant papers were missed
  the 2 special papers  6010 and 7000: per paper, test and model, yes or no; a conclusion per paper
  results: 1090         per model: how many of the 1,090 it called relevant (and which), in how many runs; then
                        every paper any answer called relevant (for the record: not the papers to read)
  results: 5450         the same for Phase 4
  what we tried         every variation: the models and how they ran, the prompt versions (their text), zero-shot
                        and few-shot, think-more, the data sets, what stayed the same, and every run
Printed here, the paper lists of results: 1090 and 5450 stop after 15 papers (--top N; 0: all); the file has all.

THE OTHER FILES, next to it (relevance_runs/, or --out-dir; with --prompt or --version, or with a rule other than
the default one (--top-prompt, --rank, --top-answers, --min-balanced), and no --out-dir: a folder of their own, such
as relevance_runs/yes_papers_prompt-v4/, so that the full report and its top_papers.csv are never replaced):
  yes_papers_details.txt  the tables behind the report: each answer's Phase 1 mean (precision, accuracy and F1
                          too), every Phase 1 run with each answer's lowest, highest and sd, Phases 3 and 4 run by
                          run, the special papers per answer, and each paper called relevant with its title, venue, DOI,
                          PDF and the Phase 1 result of the answers that said yes
  prompts.txt             the system prompt of every prompt version and test that ran, as relevance_qwen.py wrote
                          it, the user message around each paper, and what each model's chat template adds
  special_papers.txt      what each answer wrote about the special papers (its thinking and reply), run by run
  for a spreadsheet: final_test_papers.csv (THE PAPERS TO READ by the final test, with title, venue, DOI and PDF:
  its pick's 1090 papers, or, when it picks none, the backup result's as locked in; only a header while it is not
  final), top_papers.csv (the backup rule's: each paper this report's own rule's answer called relevant, with its
  title, venue, DOI and PDF), yes_papers.csv (one line per paper any answer called relevant), phase1_metrics.csv
  (per answer), phase1_runs.csv (per Phase 1 run and answer), special_papers.csv (per special paper, phase and
  answer), runs.csv (per run: model, settings, papers)

HOW IT COUNTS
  An "answer" is a model with its settings (prompt version, think-more) and one test (zero-shot or few-shot). A
  "run" is one job (run_on_quest.py ... --sbatch): it decides every paper of its phase (or of the batches it was
  given) once per answer; one such answer to one paper is a "decision". A run counts once it finished
  (run_history.csv has it): mock and smoke runs never do, and a run still going (or stopped and not resumed) is
  listed under "what we tried" as not counted. Run numbers and model letters come from every finished run, so they
  stay the same with --prompt or --version.
  Phase 1 numbers are relevance_qwen.py's (scikit-learn), read from run_history.csv: sensitivity = recall = the
  relevant seed papers found; specificity = the not-relevant seed papers rejected. With several runs, "43/60 = 71.7%"
  is the runs' counts added up and the mean of the runs' values (Python's statistics module). A reply that could
  not be read counts as wrong in these numbers (relevance_qwen.py) and as neither yes nor no everywhere else.
  THE RULE, the papers to read (per phase): of the answers of prompt v8 (--top-prompt; all: every version) with a
  finished run in that phase whose decisions are all here, and whose best single 20-20 run has a balanced accuracy of
  at least 95% (--min-balanced; 0: no floor), take the best one (--top-answers N: the N best, fewer when fewer reach
  95%; any still tied with the last place are taken too), and read every paper of that phase it called relevant in
  at least one of its runs. Each answer is one test: a model's zero-shot and few-shot are two answers. The same model
  with another prompt version, think-more or build version gives other answers. Each is ranked by its best
  single 20-20 run, never the mean of its runs: the higher balanced accuracy (the mean of sensitivity and
  specificity: scikit-learn's balanced_accuracy_score, as relevance_qwen.py wrote it in run_history.csv; one
  decimal), a tie going to the higher sensitivity, then specificity. With --rank sensitivity (the rule before
  2026-12-12, with --top-prompt all, --top-answers 3 and --min-balanced 0): the higher sensitivity first, then
  that run's specificity.
  Ranks are written #1, #2 ... (two tied for third are both #3); in the paper list each answer goes by its model
  letter and test (with its prompt version, think-more and build when two share a letter). A paper's "count": how
  many of them said yes, of those that decided the paper (yes or no). A job: what run_on_quest.py ... --sbatch
  queued (relevance_runs/logs/<name>.sbatch, and its log <name>.log once it starts); its log names the run it
  started ([RUN] <run id>).
  Phases 3 and 4: both coders voted every paper not relevant, so there is no sensitivity (nothing relevant to find);
  each yes is a paper the coders may have missed, or a false alarm (the papers to read are only the rule's).
  Specificity: run_history.csv's counts (TN of TN + FP), and the mean of the runs' values only over runs of the same
  batches (else each run's own); ">99.9%" when a value rounds to 100% but some papers were called relevant. A paper
  is listed in the results when any answer said yes in any run. Order: most models, then most answers, then most yes
  decisions, then the number.
  A forced decision (*): the thinking ran out of room, or the reply after it was neither phrase, so relevance_qwen.py
  decoded the answer once more, held to the two phrases (details.csv: how = constrained ...). It is shown, marked *
  (also in the top list's papers and top_papers.csv); the special papers' conclusions count it apart and say
  why it was forced.
  The special papers: per model and test "yes (6 of 6)" / "no (2 of 2)" when its decisions agree, else "5 of 6 yes"
  and each prompt version's runs. The conclusion: each model always yes, always no or mixed; then yes / no / mostly
  yes / mostly no / split over the models, by test, and all decisions together.
  Checks: a run whose decisions are missing from all_results.csv (fewer papers there than run_history.csv says) is
  named at the top and left out of every paper list.

OPTIONS: --top-prompt vN|all (the rule's prompt version; default: --prompt's, else v8), --rank balanced|sensitivity
(the rule ranks by balanced accuracy; sensitivity: sensitivity first), --top-answers N (the rule takes the N best,
default 1; N also sets how many of the best on the 20-20 are checked for a missing 1090 run; 0: no papers to read),
--min-balanced P (the rule's floor: it takes only answers whose best 20-20 run has a balanced accuracy of at least P
percent; default 95; 0: no floor),
--top N (papers printed per phase; 0: all), --phase 3|4 (print one phase's papers only), --min-models K (print only
the papers at least K models called relevant), --prompt v1 / --version v1 (count only those runs), --bars ascii (#
instead of blocks), --paper N[,N] [--all-answers]. Plain Python 3.6, no packages: QUEST's login node is enough. It
never changes a run: it only reads relevance_runs/ (and phase2_*.csv, text_cache/, final_test_report.py and
final_decision_test.csv next to this script) and writes the files above. The final test is in the full report only
(not with --prompt, --version or another rule).
"""

import argparse
import codecs
import csv
import json
import locale
import os
import importlib.util
import shlex
import statistics
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
YES = "yes, is relevant"
NO = "no, not relevant"
TESTS = ["zero-shot", "few-shot"]
PROMPT_DEFAULT = "v1"           # rows written before the prompt-version column existed
PHASES = ["3", "4"]
PHASE_BATCHES = {"3": ["1"], "4": ["2", "3", "4", "5", "6"]}    # README_relevance.md: "The phases at a glance"
PHASE_LABEL = {"1": "20-20", "3": "1090", "4": "5450", "5": "80-60"}   # the user's names of the phases; 5 = the
# final-decision test (relevance_qwen.py --phase 5): listed with the runs, never in this report's rule or lists
# (its own report: final_test_report.py)
PHASE_NAMES = {"3": "Phase 2 batch 1, the original 1,090 papers",
               "4": "Phase 2 batches 2-6: 5,450 papers (half as many as the 10,894 culling records), none from batch 1"}
CULLING_RECORDS = 10894         # README: each Phase 2 batch is 10% of the 10,894 culling records
THINK_TAG = " [think-more "     # ML-model-used of a think-more run: "<model> [think-more N]" (relevance_qwen.py)
PDF_DIR = "data_phase_two"      # under the recall folder: data_phase_two/<paper number>.pdf
SPECIAL = "seed_special"        # the ground-truth of the special papers in all_results.csv (relevance_qwen.py)
SPECIAL_DIR = "seed_special"    # under the recall folder: seed_special/<paper number>.pdf
EXAMPLE_DIR = "seed_few_shot_examples"
GPU_NAME = "NVIDIA H100"        # run_on_quest.py asks QUEST's gengpu partition for gpu:h100 (its GPU_TYPE)
# seed PDFs numbered by the seed-set list, not by culling unique_id: culling records 2, 3 and 10 are other papers
# (README_relevance.md; phase2_skips.txt: "seed PDFs not named by their culling id")
SEED_LIST = ("2", "3", "10")
FORCED = "*"                    # marks a forced decision (relevance_qwen.py: how = "constrained ...")
KEEP = "\x01"                   # holds two words together through wrap() ('B. Qwen4-35B-A3B-FP8'); written as a space
# a preset's 'about' (model_presets.py, saved in run_config.json) ends with notes on running it; the report keeps
# the part before the first of these
ABOUT_CUTS = ("; the newer", "; fits ", ". Needs ", " (EXPERIMENTAL", "; needs ")
WIDTH = 116                     # the report's lines
RULE = "=" * 118
BAR = 40                        # characters of a bar at 100% (one character = 2.5%)
EIGHTHS = u" ▏▎▍▌▋▊▉"     # 0/8 to 7/8 of a block, for the end of a bar
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TITLE_ROOM = 64                 # characters of a title in the table of papers (the whole title follows below it)
LIST_PAPERS = 10                # a Phase 3/4 results line names the papers called relevant when there are this few
# THE RULE for the papers to read (the top of the report, and top_papers.csv): of the answers of prompt version
# RULE_PROMPT with a finished 20-20 run and 1090 run, take the TOP_ANSWERS best by balanced accuracy in a single 20-20
# run (ties all taken), as long as it is at least MIN_BALANCED, and read every 1090 paper they called relevant.
# --top-prompt, --top-answers, --rank, --min-balanced change it.
RULE_PROMPT = "v8"              # the rule's prompt version (--top-prompt; all: every version)
TOP_ANSWERS = 1                 # the rule takes the best answer (--top-answers)
RANKS = ("balanced", "sensitivity")     # --rank; the rule: balanced (balanced accuracy, run_history.csv's)
MIN_BALANCED = 95.0             # the rule's floor (--min-balanced; 0: none): an answer is taken only when its best
                                # 20-20 run has at least this balanced accuracy (percent, one decimal, as written)
METRICS = ("sensitivity", "specificity", "precision", "accuracy", "F1")    # run_history.csv columns (scikit-learn)
STATS = ("mean", "lowest", "highest", "sd")
ROLE_WORDS = ("system", "user", "assistant")    # the role names a chat template writes after its start token
SKIP_SHORT = (("IEEE", "only on IEEE Xplore"), ("downloaded, but the PDF failed", "unreadable PDF"),
              ("no official open PDF", "no official PDF"))   # phase2_skipped.csv 'why skipped', in a few words
IEEE_DOI = "10.1109/"           # IEEE's DOI prefix: the official copy is on IEEE Xplore, which Phase 2 cannot download
DOI_HOSTS = ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:")
LOGS = "logs"                   # relevance_runs/logs/: run_on_quest.py's job scripts (.sbatch) and their logs (.log)
LOG_HEAD = 2000000              # bytes of a job log searched for its '[RUN] <run id>' line (it comes after the model loads)
LOG_TAIL = 20000                # bytes at the end of a job log read for how the job ended
# how a job log ends (Slurm's and relevance_qwen.py's words; plain text, checked in this order) -> what the report says
LOG_ENDS = (("DUE TO TIME LIMIT", "time limit"), ("CANCELLED AT", "cancelled"),
            ("Traceback (most recent call last)", "error"), ("[FATAL]", "error"), ("oom_kill", "error"),
            ("Exited with exit code", "error"))
END_WORDS = {"time limit": "at the time limit", "cancelled": "with the job cancelled", "error": "with an error"}
CSV_COLUMNS = ["phase", "rank", "paper number", "models_yes", "models_decided", "answers_yes", "answers",
               "yes_decisions", "decisions", "said_yes", "said_no", "unreadable", "forced", "yes_runs", "batch", "title",
               "venue", "year", "doi", "pdf", "counted"]
# top_papers.csv: THE PAPERS TO READ (rule: the rule in words); top_yes = how many of the rule's answers said yes (each
# answer in its own test, at least one run), of
# top_decided (those that decided the paper); yes_decisions of decisions = their yes and no decisions on it, one per
# answer and run
TOP_COLUMNS = ["phase", "row", "paper number", "title", "top_yes", "top_decided", "flagged_by", "yes_decisions",
               "decisions", "forced", "venue", "year", "doi", "pdf", "top_answers", "rule", "counted"]
# THE FINAL TEST (final_test_report.py: the 80-60 test and its rule) gives THE PAPERS TO READ (the top of this report,
# and final_test_papers.csv): its pick's 1090 papers, or, when it picks none, the backup result as locked in on
# 2026-12-12. This report's own rule above (RULE_PROMPT, the 20-20) is then "the backup rule" (top_papers.csv): it gave
# the backup result, and a later v8 run or lost lines could make it give other papers (the final test keeps the locked)
FINAL_TEST = "final_test_report.py"
FINAL_CSV = "final_test_papers.csv"
FINAL_COLUMNS = ["row", "paper number", "title", "venue", "year", "doi", "pdf", "answer", "rule"]
SPECIAL_COLUMNS = ["paper number", "phase", "answer", "model", "think_more", "version", "prompt", "test", "result",
                   "runs", "runs_yes", "forced", "every_run", "phase1", "pdf", "counted"]
PHASE1_COLUMNS = (["model", "think_more", "version", "prompt", "test", "runs", "TP", "FN", "TN", "FP", "invalid",
                   "raw_correct"] + ["%s_%s" % (s, m) for m in METRICS for s in STATS]
                  + ["each_run_sensitivity", "run_ids", "counted"])
# run: the run's number (as in the report and runs.csv); nth_run: which of the answer's runs it is (1 = its oldest)
RUN_COLUMNS = (["model", "think_more", "version", "prompt", "test", "run", "nth_run", "runs", "finished", "run_id", "TP",
                "FN", "TN", "FP", "invalid", "raw_correct"] + list(METRICS) + ["counted"])
RUNS_COLUMNS = ["run", "run_id", "finished", "phase", "model", "model_preset", "model_commit", "think_more", "prompts",
                "tests", "papers", "batches", "results", "version", "code", "vllm", "gpus", "nodes", "context",
                "thinking", "think_max_tokens", "sampling", "seed_base", "extractor", "examples", "run_folder", "note",
                "counted"]


# ---- small helpers ---------------------------------------------------------------------------------------------
def clean(text):
    """the text as written out: KEEP back to a space"""
    return text.replace(KEEP, " ")


def say(text=""):
    """print, as UTF-8 whatever the terminal's locale (a title may hold any letter)"""
    data = (clean(text) + "\n").encode("utf-8", "replace")
    out = getattr(sys.stdout, "buffer", None)
    if out is None:
        sys.stdout.write(data.decode("utf-8"))
    else:
        out.write(data)


def read_csv(path):
    if not path.is_file():
        return []
    with open(str(path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, columns):
    tmp = path.with_name("." + path.name + ".tmp")
    with open(str(tmp), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(dict((k, clean(v) if isinstance(v, str) else v) for k, v in r.items()))
    tmp.replace(path)


def write_text(path, lines):
    tmp = path.with_name("." + path.name + ".tmp")
    tmp.write_text(clean("\n".join(lines)) + "\n", encoding="utf-8")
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


def prompt_key(p):
    """v1 < v2 < v10"""
    return (len(p), p)


def answer_of(r):
    """(version, model, prompt version, test) of a run_history.csv or all_results.csv row"""
    return (r.get("version-model-build-number", ""), r.get("ML-model-used", ""), prompt_of(r), r.get("test", ""))


def base_model(model):
    """the model itself: 'Qwen/Qwen4-35B-A3B-FP8 [think-more 1000]' -> 'Qwen/Qwen4-35B-A3B-FP8'"""
    return model.split(THINK_TAG)[0]


def think_of(model):
    """the think-more tokens of '<model> [think-more 1000]': '1000'; '' for a model that thinks as long as it likes"""
    return model.split(THINK_TAG, 1)[1].rstrip("]").strip() if THINK_TAG in model else ""


def plural(n, word, words=None):
    return "%s %s" % (format(n, ","), word if n == 1 else (words or word + "s"))


def join_and(items):
    """'a', 'a and b', 'a, b, and c'"""
    items = list(items)
    if len(items) < 3:
        return " and ".join(items)
    return ", ".join(items[:-1]) + ", and " + items[-1]


def numbers_text(ns):
    """run numbers in a few characters: '1, 2', '3-9', '3, 4, 11'"""
    ns = sorted(set(ns))
    out, i = [], 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1:
            j += 1
        out += ["%d-%d" % (ns[i], ns[j])] if j - i >= 2 else [str(x) for x in ns[i:j + 1]]
        i = j + 1
    return ", ".join(out)


def runs_text(ns):
    """'run 11', 'runs 5, 6', 'runs 1-11'"""
    ns = sorted(set(ns))
    return "%s %s" % ("run" if len(ns) == 1 else "runs", numbers_text(ns))


def runs_count(ns):
    """'1 run (run 11)', '3 runs (runs 3, 4, 11)': how many, then which (in the order given)"""
    return "%s (%s %s)" % (plural(len(ns), "run"), "run" if len(ns) == 1 else "runs", ", ".join(str(n) for n in ns))


def marked_runs(said):
    """the runs that said yes, [(run number, forced)] -> 'runs 5, 6' / 'runs 5*, 6' (* a forced decision)"""
    if not any(f for _, f in said):
        return runs_text([n for n, _ in said])
    nums = sorted(set(said))
    return "%s %s" % ("run" if len(nums) == 1 else "runs", ", ".join("%d%s" % (n, FORCED if f else "") for n, f in nums))


def said_runs(said):
    """the runs that said yes, [(run number, forced, test)] -> 'runs 5, 6' / 'zero-shot: run 2' / 'run 5; zero-shot:
    run 6': runs with test '' first, then each other test named (* a forced decision); the top list always passes
    '': each answer there is one test and counts only its own runs"""
    parts = []
    for t in [""] + sorted(set(x for _, _, x in said if x)):
        runs = [(k, f) for k, f, x in said if x == t]
        if runs:
            parts.append(("%s: " % t if t else "") + marked_runs(runs))
    return "; ".join(parts)


def code(text):
    """a command in backticks, its words held together through wrap()"""
    return "`%s`" % text.replace(" ", KEEP)


def norm_doi(doi):
    """a DOI without its resolver ('https://doi.org/10.1109/X' -> '10.1109/x'), lower case"""
    doi = (doi or "").strip().lower()
    for host in DOI_HOSTS:
        if doi.startswith(host):
            doi = doi[len(host):]
    return doi.strip()


def seed_no(paper):
    """a seed paper's number as the report shows it: '10 (seed list)' for the 3 numbered by the seed-set list"""
    return "%s (seed list)" % paper if paper in SEED_LIST else paper


def stamp_text(s):
    """'20261210-144712' -> '2026-12-10 14:47' (anything else as it is)"""
    s = str(s or "")
    if len(s) >= 13 and s[8] == "-" and s[:8].isdigit() and s[9:13].isdigit():
        return "%s-%s-%s %s:%s" % (s[0:4], s[4:6], s[6:8], s[9:11], s[11:13])
    return s or "?"


def shown_path(path):
    """a folder or file as the saved files name it: from the current folder when the current folder is this script's
    folder, the folder itself or the one that holds it (relevance_runs/...), else its last two parts
    (.../claude-misc/relevance_runs), so no saved file holds the cluster's project folder or a user name (run from /
    or /Users, the path from the current folder would)"""
    path = Path(path)
    here = Path.cwd().resolve()
    try:
        rel = path.relative_to(here)
    except ValueError:
        rel = None
    if rel is not None and (len(rel.parts) <= 1 or here == HERE):
        return str(rel) or "."
    return ".../" + "/".join(path.parts[-2:])


def as_dict(x):
    return x if isinstance(x, dict) else {}


def as_list(x):
    """a list of texts: a text alone becomes a list of one; anything that is not a list becomes []"""
    if isinstance(x, str):
        return [x] if x else []
    return [str(v) for v in x if v not in (None, "")] if isinstance(x, (list, tuple)) else []


def clean_config(d):
    """a run_config.json as read, with the parts the report reads held to their kind ({} for a dict, [] for a list),
    so a file edited by hand (a list where a dict belongs, a text where a list belongs) cannot stop the report"""
    d = dict(as_dict(d))
    arms = {}
    for arm, s in as_dict(d.get("settings")).items():
        if isinstance(s, dict):
            s = dict(s)
            s["think_more"], s["sampling"] = as_dict(s.get("think_more")), as_dict(s.get("sampling"))
            for k in ("system_prompt", "prompt_version", "test"):
                s[k] = s.get(k) if isinstance(s.get(k), str) else ""
            arms[arm] = s
    d["settings"], d["model_settings"] = arms, dict(as_dict(d.get("model_settings")))
    for k in ("hf_id", "revision"):
        d["model_settings"][k] = d["model_settings"].get(k) if isinstance(d["model_settings"].get(k), str) else ""
    d["model_revision"] = d.get("model_revision") if isinstance(d.get("model_revision"), str) else ""
    d["prompts"], d["tests"] = as_list(d.get("prompts")), as_list(d.get("tests"))
    return d


def short(answer):
    """'yes' / 'no' for the two answer phrases; anything else (PARSE_ERROR, empty) as it is"""
    return "yes" if answer == YES else "no" if answer == NO else (answer or "(empty)")


def mark(answer, forced=False):
    """an answer in a table: Y yes, . no, ? neither (a reply that could not be read); * after a forced one"""
    return ("Y" if answer == YES else "." if answer == NO else "?") + (FORCED if forced else "")


def cell(said, forced=None):
    """the answers of several decisions in a few words: 'yes' / 'no' / 'unreadable' when they agree (none forced),
    else '2 of 3 yes (Y Y .*)': how many said yes, then each, oldest first (Y yes, . no, ? unreadable, * forced)"""
    forced = list(forced or [False] * len(said))
    if not said:
        return "-"
    if all(x not in (YES, NO) for x in said):
        return "unreadable"
    if len(set(said)) == 1 and not any(forced):
        return short(said[0])
    return "%d of %d yes (%s)" % (said.count(YES), len(said), " ".join(mark(x, f) for x, f in zip(said, forced)))


def wrap(text, width=WIDTH, lead="", rest=None):
    """the words of text as lines of at most width characters (a longer word gets a line of its own): the first line
    starts with lead, the others with rest (default: as many spaces as lead)"""
    rest = " " * len(lead) if rest is None else rest
    lines, now, empty = [], lead, True
    for word in text.split():
        if empty:
            now, empty = now + word, False
        elif len(now) + 1 + len(word) > width:
            lines.append(now)
            now = rest + word
        else:
            now = now + " " + word
    return lines + ([now] if not empty else [])


def rewrap(lines, old, new):
    """wrapped paragraphs (wrap(), apart by empty lines) with old put as new: a paragraph that holds old is wrapped
    again, the others stay as they are"""
    out, para = [], []
    for x in list(lines) + [""]:
        if x:
            para.append(x)
            continue
        text = " ".join(para)
        out += (wrap(text.replace(old, new)) if old in text else para) + [""]
        para = []
    return out[:-1]


def fit(text, lead="", rest=None):
    """a line kept as it is (its spacing too) when it fits, else wrapped"""
    return [lead + text] if len(lead) + len(text) <= WIDTH else wrap(text, lead=lead, rest=rest)


def bullet(text, lead="- ", rest="  "):
    return wrap(text, lead=lead, rest=rest)


def fenced(text, lead="   "):
    """text in a Markdown code fence, its line breaks kept; a line longer than the report's is wrapped"""
    out = [lead + "```"]
    for line in text.split("\n"):
        out += [lead + line] if len(lead) + len(line) <= WIDTH else wrap(line, WIDTH, lead, lead)
    return out + [lead + "```"]


def value(text):
    """a metric as relevance_qwen.py wrote it ('55.0%'; F1 '0.710'), as a number (55.0; 0.71); None for 'n/a'"""
    text = (text or "").strip()
    try:
        return float(text[:-1]) if text.endswith("%") else float(text)
    except ValueError:
        return None


def written(x, metric):
    """a number as relevance_qwen.py writes that metric: '71.7%' (F1: '0.835'); 'n/a' for None"""
    if x is None:
        return "n/a"
    return "%.3f" % x if metric == "F1" else "%.1f%%" % x


def pct(x):
    """a percentage in the report: '55%' when whole, else '71.7%'; 'n/a' for None. Rounded as Python and
    relevance_qwen.py's '{:.1%}' round (a tie to the even digit), so the report agrees with run_history.csv"""
    if x is None:
        return "n/a"
    r = round(x, 1)
    return "%d%%" % int(round(r)) if abs(r - round(r)) < 1e-9 else "%.1f%%" % r


def share(k, n, mean):
    """'1,089/1,090 = 99.9%': counts (added up over runs) and the mean of the runs' values; '>99.9%' when that rounds
    to 100% though k < n, '<0.1%' when it rounds to 0% though k > 0, so that a miss never reads as none"""
    v = pct(mean)
    if mean is not None and k < n and round(mean, 1) >= 100.0:
        v = ">99.9%"
    elif mean is not None and k > 0 and round(mean, 1) <= 0.0:
        v = "<0.1%"
    return "%s/%s = %s" % (format(k, ","), format(n, ","), v) if n else v


def spread(values):
    """(mean, lowest, highest, sample standard deviation) of the values that are numbers, with Python's statistics
    module; Nones if none is (the standard deviation needs two)"""
    xs = [x for x in values if x is not None]
    if not xs:
        return (None, None, None, None)
    return (statistics.mean(xs), min(xs), max(xs), statistics.stdev(xs) if len(xs) > 1 else None)


def counted(k, n, mean, metric):
    """'43/60 = 71.7%': the runs' counts added up, and the mean of the runs' values"""
    return "%d/%d = %s" % (k, n, written(mean, metric)) if n else written(mean, metric)


def deviation(x, metric):
    """a standard deviation: '2.9' (percentage points; F1 '0.019'); '-' if there is none (fewer than two values)"""
    if x is None:
        return "-"
    return "%.3f" % x if metric == "F1" else "%.1f" % x


def utf8_locale():
    """True if this shell's locale is UTF-8 (then the bars are blocks, else #)"""
    try:
        return codecs.lookup(locale.getpreferredencoding(False)).name == "utf-8"
    except (LookupError, ValueError):
        return False


def bar(x, top, blocks):
    """a bar BAR characters long at top (100 for a %), filled to x, then a light track to the end"""
    cells = 0.0 if x is None else max(0.0, min(1.0, x / top)) * BAR
    if not blocks:
        n = int(round(cells))
        return "#" * n + "." * (BAR - n)
    full = int(cells)
    part = int(round((cells - full) * 8))
    if part == 8:
        full, part = full + 1, 0
    filled = u"█" * full + (EIGHTHS[part] if part else "")
    return filled + u"░" * (BAR - len(filled))


def scale(blocks):
    """the two lines over the bars: 0%, 25%, 50%, 75%, 100%, and a tick under each"""
    label = [" "] * (BAR + 3)
    for i, name in enumerate(["0%", "25%", "50%", "75%", "100%"]):
        at = max(0, min(i * BAR // 4 - len(name) // 2, len(label) - len(name)))
        label[at:at + len(name)] = list(name)
    tick, line = (u"┬", u"─") if blocks else ("+", "-")
    return "".join(label).rstrip(), "".join(tick if i % (BAR // 4) == 0 else line for i in range(BAR + 1))


def table(headers, rows, right=(), groups=()):
    """a text table: the columns as wide as their widest cell, a rule under the header; the columns in right are
    right-aligned (the numbers). A header may have two lines ('sensitivity\\n= recall'). groups: (first column, last
    column, label) put the label over those columns, on a line of its own above the header."""
    heads = [str(h).split("\n") for h in headers]
    depth = max(len(h) for h in heads)
    heads = [[""] * (depth - len(h)) + h for h in heads]          # short headers sit on the last line
    widths = [max([len(x) for x in heads[i]] + [len(str(r[i])) for r in rows if i < len(r)])
              for i in range(len(headers))]
    for first, last, label in groups:                              # room for '-- label --' over its columns
        span = sum(widths[first:last + 1]) + 2 * (last - first)
        if span < len(label) + 6:
            widths[last] += len(label) + 6 - span

    def line(cells):
        cells = list(cells) + [""] * (len(widths) - len(cells))
        return ("  " + "  ".join(str(x).rjust(w) if i in right else str(x).ljust(w)
                                 for i, (x, w) in enumerate(zip(cells, widths)))).rstrip()
    out = []
    if groups:
        starts = [2 + sum(widths[:i]) + 2 * i for i in range(len(widths))]
        top = [" "] * (starts[-1] + widths[-1])
        for first, last, label in groups:
            span = starts[last] + widths[last] - starts[first]
            top[starts[first]:starts[first] + span] = list((" " + label + " ").center(span, "-"))
        out.append("".join(top).rstrip())
    out += [line([h[k] for h in heads]) for k in range(depth)]
    out.append("  " + "  ".join("-" * w for w in widths))
    return out + [line(r) for r in rows]


def section(number, title, legend):
    """the head of a numbered section of the details file: its title between two rules, then its legend"""
    return ["", RULE, "%s. %s" % (number, title), RULE] + ["  " + x for x in legend] + ([""] if legend else [])


def doi_link(doi):
    doi = (doi or "").strip()
    return doi if not doi or doi.startswith("http") else "https://doi.org/" + doi


def short_title(title):
    """a paper's short name: its title up to the first colon ('Leaky Forms'), else its first six words"""
    title = (title or "").strip()
    if ":" in title[1:]:
        return title.split(":", 1)[0].strip()
    words = title.split()
    return " ".join(words[:6]) + (" ..." if len(words) > 6 else "")


def cut(text, room):
    """text in at most room characters, cut after a whole word ('...' at the end when cut)"""
    if len(text) <= room:
        return text
    head = text[:max(0, room - 3)]
    if " " in head[len(head) // 2:]:
        head = head[:head.rindex(" ")]
    return head.rstrip(" ,;:-") + "..."


def pad(text, width):
    """text and then spaces to width, spaces that wrap() keeps (so that a wrapped line keeps its columns)"""
    return text + KEEP * (width - len(text))


def pack(items, room, sep=", "):
    """items joined by sep over as few lines of room characters as hold them; a line that goes on ends with sep
    (without its space); an item too long for a line is wrapped, its next lines indented by 2"""
    tail = sep.rstrip()
    lines = []
    for i, x in enumerate(items):
        end = len(tail) if i < len(items) - 1 else 0
        if lines and len(lines[-1]) + len(sep) + len(x) + end <= room:
            lines[-1] += sep + x
            continue
        if lines:
            lines[-1] += tail
        lines += wrap(x, max(1, room - end), rest="  ")
    return lines or [""]


def command_block(cmd, lead="  "):
    """a shell command in a Markdown code fence, on one line however long (a command split over lines can lose its
    end when copied)"""
    return [lead + "```", lead + cmd, lead + "```"]


def job_words(line):
    """the arguments of relevance_qwen.py in a job script's line: '... python3 .../relevance_qwen.py --phase 3 ...'
    (one node), or that inside srun ... bash -lc '...' (several nodes); [] if none"""
    try:
        toks = shlex.split(line)
    except ValueError:
        toks = line.split()
    for i, t in enumerate(toks):
        if t.endswith("relevance_qwen.py"):
            return toks[i + 1:]
        if "relevance_qwen.py " in t:
            return job_words(t[t.rfind("relevance_qwen.py"):])
    return []


def read_ends(path):
    """(the head and the end of a file, as text); ('', '') if it cannot be read"""
    try:
        with open(str(path), "rb") as f:
            head = f.read(LOG_HEAD)
            size = os.fstat(f.fileno()).st_size
            if size > len(head):
                f.seek(max(len(head), size - LOG_TAIL))
                tail = head[-LOG_TAIL:] + f.read()
            else:
                tail = head[-LOG_TAIL:]
    except OSError:
        return "", ""
    return head.decode("utf-8", "replace"), tail[-LOG_TAIL:].decode("utf-8", "replace")


def batches_text(batches):
    """'2,3,4,5' -> 'batches 2-5'; '1' -> 'batch 1'; '2,4' -> 'batches 2, 4'"""
    bs = sorted(set(x.strip() for x in (batches or "").split(",") if x.strip()), key=num_key)
    if not bs:
        return ""
    if len(bs) == 1:
        return "batch " + bs[0]
    if all(x.isdigit() for x in bs) and [int(x) for x in bs] == list(range(int(bs[0]), int(bs[-1]) + 1)):
        return "batches %s-%s" % (bs[0], bs[-1])
    return "batches " + ", ".join(bs)


def compact(d):
    """a settings dict as 'key value, key value' ('temperature 1.0, top_p 0.95'); '-' if empty"""
    if not isinstance(d, dict) or not d:
        return "-"
    return ", ".join("%s %s" % (k, v) for k, v in d.items())


def phase1_run(h):
    """one Phase 1 run and test (a run_history.csv row): its counts, and its metrics as relevance_qwen.py computed them
    with scikit-learn and wrote them there ('55.0%', F1 '0.710'); they are read, not computed again"""
    d = dict((k, to_int(h.get(k))) for k in ("TP", "FN", "TN", "FP", "invalid"))
    d.update((k, (h.get(k) or "").strip()) for k in METRICS + ("balanced_accuracy", "raw_correct"))
    right, _, scored = d["raw_correct"].partition("/")
    d["correct"], d["scored"] = to_int(right), to_int(scored)
    if not d["scored"]:                         # a row without raw_correct: right = TP + TN of the scored papers
        d["correct"], d["scored"] = d["TP"] + d["TN"], d["TP"] + d["TN"] + d["FP"] + d["FN"]
    d["run_id"] = h.get("run_id", "")
    d["finished"] = h.get("finished", "")
    return d


def phase1_text(st):
    """'Phase 1 (mean of 3 runs): sensitivity 71.7%, specificity 100.0%, F1 0.835' of an answer (stats())"""
    if not st:
        return "Phase 1: not run"
    return "Phase 1 (%s): sensitivity %s, specificity %s, F1 %s" % (
        "1 run" if st["runs"] == 1 else "mean of %d runs" % st["runs"], written(st["sensitivity"][0], "sensitivity"),
        written(st["specificity"][0], "specificity"), written(st["F1"][0], "F1"))


def put(store, paper, c, item):
    """store[paper][c]: the decisions of answer c, one per run (output, run_id), oldest first; a later row of the
    same run replaces the earlier (a resumed run)"""
    runs = store.setdefault(paper, {}).setdefault(c, [])
    for i, (_, run_id) in enumerate(runs):
        if run_id == item[1]:
            runs[i] = item
            return
    runs.append(item)


def paragraphs(text):
    return text.split("\n\n")


def added_paragraphs(base, text):
    """how text differs from base, by paragraph (blank-line separated): ([(added paragraph, the paragraph before it,
    the paragraph after it)], [base paragraphs it does not have])"""
    b, t = paragraphs(base), paragraphs(text)
    added = []
    for i, p in enumerate(t):
        if p not in b:
            added.append((p, t[i - 1] if i > 0 else "", t[i + 1] if i + 1 < len(t) else ""))
    return added, [p for p in b if p not in t]


def opening(paragraph, words=7):
    """the first words of a paragraph, to name it: '"A paper is relevant only when all three ..."'"""
    ws = paragraph.split()
    return "\"%s%s\"" % (" ".join(ws[:words]), " ..." if len(ws) > words else "")


def strip_tokens(text):
    """a chat template's text without its special tokens ('<|im_start|>', '<｜System｜>') and role words"""
    for start, end in (("<|", "|>"), (u"<｜", u"｜>")):
        while True:
            i = text.find(start)
            j = text.find(end, i + len(start)) if i >= 0 else -1
            if i < 0 or j < 0:
                break
            text = text[:i] + "\n" + text[j + len(end):]
    lines = [x.strip() for x in text.split("\n")]
    return " ".join(x for x in lines if x and x not in ROLE_WORDS)


def phase2_short(why):
    for start, words in SKIP_SHORT:
        if why.startswith(start):
            return words
    return why.split(" (")[0]


class Records(object):
    """What the run records say: the runs, each answer's Phase 1 runs, and every decision of every run."""

    def __init__(self, runs_dir, version="", prompt="", rank=RANKS[0], top_prompt=RULE_PROMPT,
                 min_balanced=MIN_BALANCED):
        self.runs_dir = runs_dir
        self.rank = rank                            # --rank: what ranks the answers on the 20-20 (run_key)
        self.top_prompt = top_prompt                # --top-prompt: the prompt version the rule ranks ('': all)
        self.min_balanced = min_balanced            # --min-balanced: the rule's floor, balanced accuracy (0: none)
        self.final = None                           # THE FINAL TEST (final_test(); main sets it): None = not read
        self.shown_dir = shown_path(runs_dir)
        hist_path, res_path = runs_dir / "run_history.csv", runs_dir / "all_results.csv"
        if not hist_path.is_file():
            sys.exit("[YES PAPERS] no %s: not the relevance_runs/ folder (--runs-dir), or no run has finished yet"
                     % hist_path)
        history = read_csv(hist_path)
        if not history:
            sys.exit("[YES PAPERS] %s has no finished run yet" % hist_path)
        results = read_csv(res_path)
        self.checks = []
        if not results:
            self.checks.append("all_results.csv is %s, so every decision is missing: the 20-20 numbers below come from "
                               "run_history.csv, but no paper list, special paper or 1090/5450 count can be shown."
                               % ("missing" if not res_path.is_file() else "empty"))
        # one line per run and answer (a hand-merged run_history.csv may repeat lines: the last one counts)
        one, dupes = {}, 0
        for h in history:
            key = (h.get("run_id", ""), answer_of(h))
            dupes += key in one
            one[key] = h
        if dupes:
            self.checks.append("run_history.csv repeats %s (the same run and answer): each counted once."
                               % plural(dupes, "line"))
        history = sorted(one.values(), key=lambda h: (h.get("finished", ""), h.get("run_id", "")))
        # run numbers, model letters and the special papers from every finished run: the same under the filters
        first = {}
        for h in history:
            first.setdefault(h.get("run_id", ""), h.get("finished", ""))
        every = sorted(first, key=lambda x: (first[x], x))
        self.every_run_id = set(every)
        self.number = dict((rid, i) for i, rid in enumerate(every, 1))
        all_models = []
        for h in history:
            m = base_model(h.get("ML-model-used", ""))
            if m not in all_models:
                all_models.append(m)
        self.letters = dict((m, LETTERS[i] if i < len(LETTERS) else str(i + 1)) for i, m in enumerate(all_models))
        names = dict((m, m.split("/", 1)[-1]) for m in all_models)    # without 'Qwen/', unless two then look alike
        self.names = names if len(set(names.values())) == len(names) else dict((m, m) for m in all_models)
        self.left_out = sum(1 for r in results if r.get("run_id", "") not in self.every_run_id)
        self.specials = sorted(set(r.get("paper number", "") for r in results
                                   if r.get("phase") == "1" and r.get("ground-truth") == SPECIAL), key=num_key)
        # --version / --prompt: count only those runs
        if version:
            history = [h for h in history if h.get("version-model-build-number") == version]
            results = [r for r in results if r.get("version-model-build-number") == version]
        if prompt:
            history = [h for h in history if prompt_of(h) == prompt]
            results = [r for r in results if prompt_of(r) == prompt]
        self.version, self.prompt = version, prompt
        self.chosen = " and ".join(x for x in ("version " + version if version else "",
                                               "prompt " + prompt if prompt else "") if x)
        if not history:
            sys.exit("[YES PAPERS] no run of %s in run_history.csv" % self.chosen)
        self.history = history
        self.finished, self.folder, self.run_rows = {}, {}, {}
        for h in history:
            rid = h.get("run_id", "")
            self.finished.setdefault(rid, h.get("finished", ""))
            self.folder.setdefault(rid, h.get("run_folder", ""))
            self.run_rows.setdefault(rid, []).append(h)
        self.run_ids = sorted(self.finished, key=lambda x: self.number[x])       # oldest first
        self.models = [m for m in all_models if any(base_model(h.get("ML-model-used", "")) == m for h in history)]
        self.several_versions = len(set(h.get("version-model-build-number", "") for h in history)) > 1
        # the runs of each answer in each phase, oldest first; the run_history.csv row of each run and answer
        self.runs, self.row = {}, {}
        for h in history:
            c, rid = answer_of(h), h.get("run_id", "")
            self.row[(rid, c)] = h
            lst = self.runs.setdefault((c, h.get("phase", "")), [])
            if rid not in lst:
                lst.append(rid)
        # Phase 1: every run of each answer, oldest first (its counts and metrics: phase1_run)
        self.phase1 = {}
        for h in history:
            if h.get("phase") == "1":
                self.phase1.setdefault(answer_of(h), []).append(phase1_run(h))
        # a run whose decisions are not all in all_results.csv is left out of every list (named at the top)
        known = set(self.finished)
        have = {}
        for r in results:
            if r.get("run_id", "") in known:
                have.setdefault((r["run_id"], answer_of(r)), set()).add(r.get("paper number", ""))
        self.incomplete = {}
        for (rid, c), h in sorted(self.row.items(), key=lambda x: (self.number[x[0][0]], x[0][1])):
            want, got = to_int(h.get("papers")), len(have.get((rid, c), ()))
            if want and got < want:
                self.incomplete[(rid, c)] = (got, want)
                if results:
                    self.checks.append("run %d (%s), %s: run_history.csv says %s papers, all_results.csv holds %s; "
                                       "its decisions are left out of every list below."
                                       % (self.number[rid], rid, self.tag(c), format(want, ","), format(got, ",")))
        # every decision: Phase 1 seed papers (seed), special papers (special), Phases 3 and 4 (dec[phase]):
        # paper -> answer -> [(machine-output, run_id)], one per run, oldest first
        self.seed, self.truth, self.special = {}, {}, {}
        self.dec = dict((ph, {}) for ph in PHASES)
        for r in sorted((r for r in results if r.get("run_id", "") in known), key=lambda r: self.number[r["run_id"]]):
            ph, paper, c = r.get("phase", ""), r.get("paper number", ""), answer_of(r)
            if (r["run_id"], c) in self.incomplete:
                continue
            item = (r.get("machine-output", ""), r["run_id"])
            if ph == "1" and r.get("ground-truth") == SPECIAL:
                put(self.special, paper, c, item)
            elif ph == "1" and r.get("ground-truth") in (YES, NO):
                put(self.seed, paper, c, item)
                self.truth[paper] = r["ground-truth"]
            elif ph in PHASES:
                put(self.dec[ph], paper, c, item)
        # each Phase 3/4 run and answer: the papers it called relevant, and those it could not read
        self.per_run = {}
        for ph in PHASES:
            for paper, by in self.dec[ph].items():
                for c, xs in by.items():
                    for x, rid in xs:
                        d = self.per_run.setdefault((rid, c), {"yes": [], "bad": [], "n": 0})
                        d["n"] += 1
                        if x == YES:
                            d["yes"].append(paper)
                        elif x != NO:
                            d["bad"].append(paper)
        for d in self.per_run.values():
            d["yes"].sort(key=num_key)
        self.titles = dict((r.get("paper number", ""), r) for r in read_csv(HERE / "phase2_manifest.csv"))
        self.batches = dict((r.get("batch", ""), r) for r in read_csv(HERE / "phase2_batches.csv"))
        self.raw_lines = {}                         # (raw_outputs.jsonl, paper) -> its lines that name the paper
        self._stats, self._configs, self._ranked, self._unfinished, self._forced = {}, {}, {}, None, None
        self._jobs, self._pool, self._pool_by, self._skipped = None, None, None, None
        self._best = {}

    # ---- files of a run ----------------------------------------------------------------------------------------
    def run_file(self, run_id, name):
        """a file of the run's folder (run_history.csv's run_folder, else phase*/<run id>/), or None"""
        folder = self.folder.get(run_id) or ""
        path = self.runs_dir / folder / name if folder else None
        if path is None or not path.is_file():
            found = sorted(self.runs_dir.glob("phase*/%s/%s" % (run_id, name)))
            path = found[0] if found else None
        return path

    def forced(self):
        """every forced decision (details.csv's how = 'constrained ...') of the counted runs and prompt versions:
        (run id, prompt version, test, paper) -> its details.csv row"""
        if self._forced is None:
            self._forced = {}
            for rid in self.run_ids:
                path = self.run_file(rid, "details.csv")
                for row in read_csv(path) if path else []:
                    if self.prompt and prompt_of(row) != self.prompt:
                        continue
                    if (row.get("how") or "").strip().startswith("constrained"):
                        self._forced[(rid, prompt_of(row), row.get("test", ""), row.get("paper number", ""))] = row
        return self._forced

    def is_forced(self, c, run_id, paper):
        return (run_id, c[2], c[3], paper) in self.forced()

    def forced_why(self, c, run_id, paper):
        """why that decision was forced, from its details.csv row: 'its thinking ran out of room (32,768 tokens)' /
        'after 15,826 tokens it ended without either phrase'"""
        row = self.forced().get((run_id, c[2], c[3], paper)) or {}
        tokens = to_int(row.get("out_tokens_1"))
        if (row.get("finish_1") or "").strip() == "length":
            return "its thinking ran out of room (%s tokens)" % format(tokens, ",")
        if (row.get("how") or "").strip() == "constrained (no thinking)":
            return "its reply was neither phrase"
        if tokens:
            return "after %s it ended without either phrase" % plural(tokens, "token")
        return "it ended without either phrase"

    # ---- Phase 2 files next to this script ---------------------------------------------------------------------
    def pool_rows(self):
        """phase2_sample_order.csv: every paper of the Phase 2 pool, in its random order"""
        if self._pool is None:
            self._pool = read_csv(HERE / "phase2_sample_order.csv")
            self._pool_by = dict((r.get("paper number", ""), r) for r in self._pool)
        return self._pool

    def paper_info(self, paper):
        """a paper's phase2_manifest.csv row (title, batch, venue, year, DOI), else its phase2_sample_order.csv row
        (title, venue, year, DOI; no batch), else {}"""
        if paper in self.titles:
            return self.titles[paper]
        self.pool_rows()
        return self._pool_by.get(paper) or {}

    def skipped_row(self, paper):
        """the paper's phase2_skipped.csv row (why Phase 2 skipped it), or None"""
        if self._skipped is None:
            self._skipped = dict((r.get("paper number", ""), r) for r in read_csv(HERE / "phase2_skipped.csv"))
        return self._skipped.get(paper)

    def done_batches(self, ph):
        """the batches of phase ph that phase2_batches.csv lists as complete"""
        return [b for b in PHASE_BATCHES[ph] if (self.batches.get(b) or {}).get("status") == "complete"]

    # ---- jobs (relevance_runs/logs/) ---------------------------------------------------------------------------
    def jobs(self):
        """every job run_on_quest.py queued, oldest first: [{name, phase, preset, prompts, tests, think, resume (the run
        id it resumes), log (True if its log exists), rid (the run its log names), end (how its log ends: 'time
        limit', 'cancelled', 'error', or '' = no end message: still going, or ended without one)}], from the
        relevance_qwen.py line of relevance_runs/logs/<name>.sbatch and from <name>.log"""
        if self._jobs is None:
            out = []
            scripts = sorted((self.runs_dir / LOGS).glob("*.sbatch"), key=lambda p: (p.stem.rsplit("_", 1)[-1], p.stem))
            for path in scripts:
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                line = ""
                for x in text.split("\n"):
                    if "relevance_qwen.py" in x and not x.lstrip().startswith("#"):
                        line = x
                words = job_words(line)
                if not words:
                    continue

                def arg(flag):
                    return words[words.index(flag) + 1] if flag in words[:-1] else ""
                prompts = arg("--prompt")
                tests = arg("--test")
                job = {"name": path.stem, "phase": arg("--phase"), "preset": arg("--model"),
                       "prompts": prompts.split(",") if prompts else [PROMPT_DEFAULT],
                       "tests": [tests] if tests and tests != "both" else list(TESTS), "think": arg("--think-more"),
                       "resume": arg("--resume").rstrip("/").split("/")[-1], "log": False, "rid": "", "end": ""}
                log = path.with_name(path.stem + ".log")
                if log.is_file():
                    job["log"] = True
                    head, tail = read_ends(log)
                    for x in head.split("\n"):
                        i = x.find("[RUN] ")
                        w = x[i + len("[RUN] "):].strip() if i >= 0 else ""
                        if w and " " not in w:          # '[RUN] <run id>' (not '[RUN] folder: ...' and the like)
                            job["rid"] = w
                            break
                    for said, what in LOG_ENDS:
                        if said in tail:
                            job["end"] = what
                            break
                out.append(job)
            self._jobs = out
        return self._jobs

    def job_of_run(self, run_id):
        """the newest job of a run: one that resumes it, or the one whose log names it; None if none"""
        found = [j for j in self.jobs() if run_id in (j["rid"], j["resume"])]
        return found[-1] if found else None

    def waiting_job(self, c, ph):
        """the newest job of phase ph that would decide answer c (its model preset, think-more, prompt version and
        test) and has started no run (no log yet, or a log without '[RUN] <run id>'), or None"""
        for j in reversed(self.jobs()):
            if j["rid"] or j["resume"] or j["phase"] != ph or j["preset"] != self.preset_of(c):
                continue
            if j["think"] and j["think"] != (think_of(c[1]) or "0"):
                continue
            if (c[2] in j["prompts"] or "all" in j["prompts"]) and c[3] in j["tests"]:
                return j
        return None

    # ---- answers, models, names ---------------------------------------------------------------------------------
    def order_key(self, c):
        """answers grouped by model (in the order of the models' first runs), then version, think-more (none first),
        prompt version and test (zero-shot first)"""
        m, think = base_model(c[1]), think_of(c[1])
        return (self.models.index(m) if m in self.models else len(self.models), m, c[0],
                -1 if not think else int(think) if think.isdigit() else 10 ** 9, think, prompt_key(c[2]),
                TESTS.index(c[3]) if c[3] in TESTS else len(TESTS), c[3])

    def in_order(self, answers):
        return sorted(answers, key=self.order_key)

    def answers_of(self, phase):
        """the answers with a finished run in that phase, in order"""
        return self.in_order(set(c for (c, ph) in self.runs if ph == phase))

    def name(self, model):
        """the model itself, as the report shows it: 'Qwen4-35B-A3B-FP8'"""
        m = base_model(model)
        return self.names.get(m, m)

    def lettered(self, model):
        """'B. Qwen4-35B-A3B-FP8' (held together on one line)"""
        m = base_model(model)
        return "%s.%s%s" % (self.letters.get(m, "?"), KEEP, self.name(m))

    def letter(self, model):
        return self.letters.get(base_model(model), "?")

    def variant(self, c):
        """'prompt v1' (', think-more 1000') (', version v1' when the records hold several versions)"""
        think = think_of(c[1])
        return "prompt %s%s%s" % (c[2], ", think-more %s" % think if think else "",
                                  ", version %s" % c[0] if self.several_versions else "")

    def variant_short(self, c):
        """'v1' ('v1 think-more 1000') ('v1 build v2' when the records hold several versions)"""
        think = think_of(c[1])
        return "%s%s%s" % (c[2], " think-more %s" % think if think else "",
                           " build %s" % c[0] if self.several_versions else "")

    def plain_variant(self, c):
        """prompt v1, no think-more, one version: the setting most runs use"""
        return c[2] == PROMPT_DEFAULT and not think_of(c[1]) and not self.several_versions

    def tag(self, c):
        """'Qwen4-35B-A3B-FP8, prompt v1, few-shot' (with its think-more and version, if any)"""
        return "%s, %s, %s" % (self.name(c[1]), self.variant(c), c[3])

    def answer_name(self, c, show_prompt=True):
        """'B. Qwen4-35B-A3B-FP8 v1 think-more 1000 few-shot': the model, then its prompt version (when show_prompt),
        think-more and build version, then the test"""
        think = think_of(c[1])
        return "%s%s%s%s %s" % (self.lettered(c[1]), " " + c[2] if show_prompt else "",
                                " think-more %s" % think if think else "",
                                " build %s" % c[0] if self.several_versions else "", c[3])

    def label(self, c):
        """the full name of an answer (CSV columns, --paper): 'Qwen/Qwen4-35B-A3B-FP8 (prompt v1) | few-shot'"""
        v, m, p, t = c
        return ("%s (%s; prompt %s) | %s" % (m, v, p, t) if self.several_versions
                else "%s (prompt %s) | %s" % (m, p, t))

    def model_lines(self, answers, line_of, notes=None, lead="   "):
        """the lines of a results section: per model 'B. Qwen4-35B-A3B-FP8' (with its prompt version on the same line
        when it has one only), then per prompt version and think-more its tests, one line each (line_of(c)); a blank
        line before each model and each prompt version, so that a Markdown viewer keeps them apart"""
        out = []
        for m in self.models:
            mine = [c for c in answers if base_model(c[1]) == m]
            if not mine:
                continue
            variants = []
            for c in mine:
                if c[:3] not in variants:
                    variants.append(c[:3])
            out += [""] if out else []
            if len(variants) == 1:
                out += wrap("%s (%s)" % (self.lettered(m), self.variant(mine[0])))
                for c in mine:
                    out += fit(line_of(c), lead + "- ", lead + "  ")
            else:
                out += wrap(self.lettered(m))
                for v in variants:
                    out += ["", lead + self.variant(v + ("",))]
                    for c in mine:
                        if c[:3] == v:
                            out += fit(line_of(c), lead + "- ", lead + "  ")
            if notes:
                out += notes(m)
        return out

    def stats(self, c):
        """an answer's Phase 1 runs taken together: runs, the counts added up (TP, FN, TN, FP, invalid, correct,
        scored), and per metric (mean, lowest, highest, sample standard deviation) of the runs' values; None if no
        run"""
        if c not in self._stats:
            runs = self.phase1.get(c) or []
            st = None
            if runs:
                st = {"runs": len(runs)}
                for k in ("TP", "FN", "TN", "FP", "invalid", "correct", "scored"):
                    st[k] = sum(r[k] for r in runs)
                for m in METRICS + ("balanced_accuracy",):
                    st[m] = spread([value(r[m]) for r in runs])
            self._stats[c] = st
        return self._stats[c]

    def p1(self, c):
        return phase1_text(self.stats(c))

    def p1_cell(self, c, metric):
        st = self.stats(c)
        k, n = (st["TP"], st["TP"] + st["FN"]) if metric == "sensitivity" else (st["TN"], st["TN"] + st["FP"])
        return share(k, n, st[metric][0])

    def p1_runs(self, c):
        """'1 run (run 11)' / '3 runs (runs 3, 4, 11): 75%, 70%, 70%' (and each run's specificity when they differ)"""
        runs = self.phase1[c]
        nums = [self.number[r["run_id"]] for r in runs]
        if len(runs) == 1:
            return runs_count(nums)
        specs = [pct(value(r["specificity"])) for r in runs]
        return "%s: %s%s" % (runs_count(nums), ", ".join(pct(value(r["sensitivity"])) for r in runs),
                             "" if len(set(specs)) == 1 else " (specificity %s)" % ", ".join(specs))

    def p1_line(self, c, sens_w=0, spec_w=0):
        """'few-shot  | sensitivity 48/60 = 80% | specificity 60/60 = 100% | 3 runs (3, 4, 11): 80%, 75%, 85%'"""
        return "%s | sensitivity %s | specificity %s | %s" % (
            pad(c[3], 9), pad(self.p1_cell(c, "sensitivity"), sens_w), pad(self.p1_cell(c, "specificity"), spec_w),
            self.p1_runs(c))

    def shown(self, path):
        """a file under the runs folder as the saved files name it (shown_path)"""
        try:
            return "%s/%s" % (self.shown_dir, Path(path).relative_to(self.runs_dir))
        except ValueError:
            return shown_path(path)

    def config(self, run_id):
        """the run's run_config.json, {} if it cannot be read"""
        if run_id not in self._configs:
            path = self.run_file(run_id, "run_config.json")
            d = {}
            if path is not None:
                try:
                    d = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    d = {}
            self._configs[run_id] = clean_config(d)
        return self._configs[run_id]

    def run_model(self, run_id):
        return base_model(self.run_rows[run_id][0].get("ML-model-used", ""))

    def run_phase(self, run_id):
        return self.run_rows[run_id][0].get("phase", "")

    def run_prompts(self, run_id):
        return sorted(set(prompt_of(h) for h in self.run_rows[run_id]), key=prompt_key)

    def filter_text(self):
        return " of %s" % self.chosen if self.chosen else ""

    def runs_phrase(self, runs):
        """'all 11 runs' / 'run 11 only' / 'runs 3, 4, 11'"""
        runs = set(runs)
        if len(runs) > 1 and runs == set(self.run_ids):
            return "all %d runs" % len(runs)
        return runs_text([self.number[r] for r in runs]) + (" only" if len(runs) == 1 else "")

    def complete_runs(self, c, ph):
        """the runs of answer c in phase ph whose decisions are all in all_results.csv"""
        return [rid for rid in self.runs.get((c, ph), []) if (rid, c) not in self.incomplete]

    def part_run(self, rid, c):
        """(papers, of) when run rid decided only some of the papers of its batches for answer c (a --limit run, e.g.
        30 of the 1,090): run_history.csv's papers against the papers phase2_batches.csv gives its batches (saved, else
        size); None when it decided them all, or when phase2_batches.csv does not give its batches"""
        h = self.row.get((rid, c)) or {}
        bs = [b.strip() for b in (h.get("batch") or "").split(",") if b.strip()]
        sizes = [to_int((self.batches.get(b) or {}).get("saved")) or to_int((self.batches.get(b) or {}).get("size"))
                 for b in bs]
        if not sizes or not all(sizes):
            return None
        got, of = to_int(h.get("papers")), sum(sizes)
        return (got, of) if 0 < got < of else None

    def full_runs(self, c, ph):
        """the complete runs of answer c in phase ph that decided every paper of their batches: only these count for
        the top list of phase ph (a run on part of the 1090 says nothing about the rest)"""
        return [rid for rid in self.complete_runs(c, ph) if self.part_run(rid, c) is None]

    def part_text(self, c, ph):
        """'run 15: 30 of 1,090 papers' / 'run 13: 30 of 1,090 papers; run 15: 30 of 1,090 papers': answer c's
        complete runs in phase ph that decided only part of their batches"""
        out = []
        for rid in self.complete_runs(c, ph):
            p = self.part_run(rid, c)
            if p:
                out.append("run %d: %s of %s papers" % (self.number[rid], format(p[0], ","), format(p[1], ",")))
        return "; ".join(out)

    # ==== THE REPORT ==============================================================================================
    def report(self, blocks, top=0, min_models=1, phase="all", n_best=TOP_ANSWERS):
        files = ["yes_papers_details.txt (the tables behind it)", "prompts.txt (the prompts as sent)",
                 "special_papers.txt (what each model wrote about %s, run by run)"
                 % (" and ".join(self.specials) or "the special papers")]
        out = ["### Recall check: the report", ""]
        if self.final:                              # the final test decides; this report's own rule: the backup
            out += ["#### the papers to read: the final test", ""] + self.final_lines() + [""]
            out += ["#### the backup rule: the rule before the final test", ""]
        else:
            out += ["#### the rule: which papers to read", ""]
        out += self.rule_lines(n_best) + [""]
        out += wrap("Built %s from %s: %s (%s). Run `python3 yes_papers.py` again after new runs." % (
            time.strftime("%Y-%m-%d %H:%M"), self.shown_dir,
            ("all %s" % plural(len(self.run_ids), "finished run")) if not self.chosen
            else plural(len(self.run_ids), "finished run"),
            ("no filter by code version or prompt version" if not self.chosen else "counting only %s" % self.chosen)))
        out += [""] + wrap("Sections: %s, %sin short, models, data, results: 20-20, the 2 special papers, "
                           "results: 1090, results: 5450, what we tried. Next to this file: %s; for a spreadsheet: "
                           "%sphase1_metrics.csv, phase1_runs.csv, special_papers.csv, yes_papers.csv, runs.csv." % (
                               "the papers to read (the final test), the backup rule" if self.final else "the rule",
                               "".join("%s (%s), " % (self.top_head(), self.top_title(n_best, ph))
                                       for ph in PHASES
                                       if n_best and (ph == PHASES[0] or self.best_answers(n_best, ph))),
                               "; ".join(files), self.csv_words(n_best)))
        out += [""] + wrap("Words used here. A run: one job on the cluster; it decides every paper of its phase (or of "
                           "the batches it was given) once with each test and each prompt version it was given. An "
                           "answer: one model with its settings (prompt version, think-more) in one test, zero-shot "
                           "or few-shot, e.g. %s. A decision: one answer's yes or no on one paper in one run. "
                           "Think-more N: when the model ends its thinking before N tokens, it is nudged to think on, "
                           "a few times at most, so it can still stop short of N (what we tried, think-more). Run "
                           "numbers: as in \"every run\" at the end; #1, #2 ...: the ranks of the rule's answers."
                           % self.example_answer())
        for x in self.checks:
            out += [""] + wrap(x, lead="Check: ", rest="       ")
        if self.left_out:
            out += [""] + wrap("Left out: %s of all_results.csv whose run is not in run_history.csv (their "
                               "run_history.csv lines are missing: removed by hand, or lost when two jobs wrote at "
                               "once)." % plural(self.left_out, "line"), lead="Check: ", rest="       ")
        out += [""]
        if n_best:
            out += self.top_section(n_best) + [""]
        out += self.short_section(n_best) + [""]
        out += self.models_section() + [""] + self.data_section() + [""] + self.phase1_section(blocks) + [""]
        out += self.special_section() + [""]
        for ph in PHASES:
            if phase in ("all", ph):
                out += self.phase_section(ph, top, min_models) + [""]
        return out + self.tried_section()

    def final_state(self):
        """THE FINAL TEST at the top: '' (not shown: not the full report), 'error' (it could not be read), 'picked' (it
        picks an answer for good: its 1090 papers are the papers to read), 'stands' (it picks none for good: the
        backup result, as locked in, stands), 'waits' (not final yet)"""
        ft = self.final
        if not ft:
            return ""
        if ft["error"]:
            return "error"
        return "picked" if ft["picked"] else "stands" if ft["settled"] else "waits"

    def picked(self):
        """True when THE FINAL TEST picks an answer for good: its 1090 papers are the papers to read"""
        return self.final_state() == "picked"

    def to_read(self):
        """the papers to read by THE FINAL TEST: the pick's (picked), or the backup result's as locked in (stands);
        [] otherwise (not final yet, or not read)"""
        st = self.final_state()
        return self.final["papers"] if st == "picked" else self.final["backup_papers"] if st == "stands" else []

    def locked_words(self):
        """'the backup result, as locked in on 2026-12-12: B v8 few-shot, 12 papers'"""
        return "the backup result, as locked in on 2026-12-12: %s, %s" % (
            self.final["backup_who"], plural(len(self.final["backup_papers"]), "paper"))

    def moved_words(self):
        """when this report's own rule (the backup rule) gives another backup result now than the one locked in"""
        return ("This report's own rule (the backup rule, below) gives other papers now (a later prompt %s run, or "
                "lost lines): the locked ones count (the CHECK at the top)." % RULE_PROMPT
                if self.final_state() not in ("", "error") and self.final["backup_moved"] else "")

    def csv_words(self, n_best):
        """the csv files of the papers to read: 'final_test_papers.csv (the papers to read), top_papers.csv (...), '"""
        st = self.final_state()
        top = "top_papers.csv (the backup rule's papers), " if n_best else ""
        if st in ("picked", "stands"):
            return "%s (the papers to read%s), %s" % (FINAL_CSV, "" if st == "picked" else
                                                     ": the backup result's, as locked in", top)
        if st:
            return "%s (only a header: the final test %s), %s" % (
                FINAL_CSV, "is not final yet" if st == "waits" else "could not be read",
                "top_papers.csv (the papers to read: the backup rule's), " if st == "error" and n_best else top)
        return "top_papers.csv (the papers to read), " if n_best else ""

    def paper_lines(self, papers):
        """'- 5282: <title> -- IPR 2021 -- data_phase_two/5282.pdf', a line (or more) per paper"""
        out = []
        for p in papers:
            info = self.paper_info(p)
            where = " ".join(x for x in (info.get("venue", ""), info.get("year", "")) if x)
            out += wrap("%s: %s%s -- %s/%s.pdf" % (p, info.get("title") or "(title not in phase2_manifest.csv)",
                                                   " -- " + where if where else "", PDF_DIR, p), lead="- ", rest="  ")
        return out

    def titles_lines(self):
        """the papers to read by THE FINAL TEST (to_read()), with their titles"""
        papers = self.to_read()
        what = ("The %s" % ("paper to read" if len(papers) == 1 else "%d papers to read" % len(papers))
                if self.picked() else "The papers to read, %s" % self.locked_words())
        return wrap("%s, with %s (with venue, DOI and PDF: %s):" % (
            what, "its title" if len(papers) == 1 else "their titles", FINAL_CSV)) + self.paper_lines(papers)

    def final_lines(self):
        """THE FINAL TEST at the top of the report (final_test_report.py's parts 1 and 2): its rule and what it picks,
        the papers to read with their titles (once it is final), and every answer on its test"""
        ft = self.final
        st = self.final_state()
        if st == "error":
            return wrap("THE FINAL TEST could not be read (%s): python3 %s says why. Until it can, the papers to read "
                        "are the backup rule's (below)." % (ft["error"], FINAL_TEST))
        out = list(ft["rule"])
        if st in ("picked", "stands"):
            out += [""] + self.titles_lines()
        else:
            out += [""] + self.wait_lines()
        if self.moved_words():
            out += [""] + wrap(self.moved_words())
        out += ["", "Every answer on the %s test:" % ft["label"], ""] + ft["answers"]
        out += [""] + wrap("Which relevant papers each answer missed on the %s test, and which not-relevant ones it "
                           "flagged: python3 %s (relevance_runs/final_test_report.txt)." % (ft["label"], FINAL_TEST))
        return out

    def wait_lines(self):
        """while THE FINAL TEST is not final: wait for it; with no pick at its end, the backup result is read"""
        return wrap("Wait for the final test to be final before reading papers: its pick can still change. If it ends "
                    "with no pick, the papers to read are %s: %s." % (
                        self.locked_words(), ", ".join(self.final["backup_papers"]) or "none"))

    def final_rows(self):
        """final_test_papers.csv, THE PAPERS TO READ by THE FINAL TEST (to_read()): the pick's 1090 papers, or the
        backup result's as locked in, with title, venue, year, DOI and PDF; none while it is not final"""
        st = self.final_state()
        who = (self.final["who"] if st == "picked" else
               "%s (%s; the final test picks no answer)" % (self.final["backup_who"], "the backup result, as locked "
                                                            "in on 2026-12-12") if st == "stands" else "")
        rows = []
        for i, p in enumerate(self.to_read(), 1):
            info = self.paper_info(p)
            rows.append({"row": i, "paper number": p, "title": info.get("title", ""), "venue": info.get("venue", ""),
                         "year": info.get("year", ""), "doi": info.get("doi", ""), "pdf": "%s/%s.pdf" % (PDF_DIR, p),
                         "answer": who, "rule": self.final["rule_words"]})
        return rows

    def top_head(self):
        """what this report's own rule gives: 'the papers to read'; with THE FINAL TEST at the top, 'the backup
        rule's papers' (the rule before the final test)"""
        return "the backup rule's papers" if self.final else "the papers to read"

    def rule_label(self, ph):
        """(head, note) of this report's own rule's papers of phase ph in rule_lines: 'THE 1090 PAPERS TO READ', '';
        with THE FINAL TEST at the top (the 1090): 'THE BACKUP RULE'S 1090 PAPERS' and what they are now"""
        st = self.final_state()
        if st in ("", "error") or ph != PHASES[0]:
            return "THE %s PAPERS TO READ" % PHASE_LABEL[ph], ""
        if st == "picked":
            note = "the final test's pick, at the top, replaces them"
        elif self.final["backup_moved"]:
            note = ("not the backup result: the final test keeps the one locked in on 2026-12-12, %s's %s (at the "
                    "top)" % (self.final["backup_who"], plural(len(self.final["backup_papers"]), "paper")))
        elif st == "stands":
            note = "the backup result: the papers to read, since the final test picks no answer"
        else:
            note = "the backup result: the papers to read if the final test ends with no pick"
        return "THE BACKUP RULE'S %s PAPERS" % PHASE_LABEL[ph], "; " + note

    def no_papers(self):
        """what this report's own rule gives when no answer meets it: 'there are no papers to read' (with THE FINAL
        TEST at the top: 'the backup rule gives no papers')"""
        return ("the backup rule gives no papers" if self.final_state() not in ("", "error")
                else "there are no papers to read")

    def final_short(self):
        """THE FINAL TEST in the in-short section: the papers to read, or why there are none yet"""
        ft = self.final
        st = self.final_state()
        if st == "error":
            return ("The final test could not be read (%s), so the papers to read are the backup rule's (below)."
                    % ft["error"])
        if st == "picked":
            return "The papers to read: the final test's pick (at the top), %s: %s of the 1090: %s." % (
                ft["who"], plural(len(ft["papers"]), "paper"), ", ".join(ft["papers"]) or "none")
        if st == "stands":
            text = ("The papers to read: the final test (at the top) picks no answer, so %s: %s." % (
                self.locked_words(), ", ".join(ft["backup_papers"]) or "none"))
        else:
            text = ("The final test (at the top) is not final yet (it says what it waits for): wait for it before "
                    "reading papers. If it ends with no pick, the papers to read are %s." % self.locked_words())
        return text + (" " + self.moved_words() if self.moved_words() else "")

    def end_lines(self, n):
        """the papers to read again where the printing ends: THE FINAL TEST (its pick and papers, the backup result
        it keeps, or what it waits for); without it, or when it cannot be read, this report's own rule"""
        out = []
        st = self.final_state()
        if st:
            out += ["#### the papers to read (as at the top): the final test", ""]
            if st == "error":
                out += self.final_lines()
            elif st == "picked":
                out += self.final["short"] + [""] + self.titles_lines()
            elif st == "stands":                    # part 1's "(above)": the locked paragraph, here below
                out += rewrap(self.final["short"], "THE BACKUP RESULT STANDS (above)",
                              "THE BACKUP RESULT STANDS (below)") + [""] + self.titles_lines()
            else:
                out += self.final["short"] + [""] + self.wait_lines()
            if self.moved_words():
                out += [""] + wrap(self.moved_words())
            out += [""]
        if n and st in ("", "error"):
            out += ["#### %s (as at the top)" % ("the backup rule: the rule before the final test" if st
                                                 else "the rule: which papers to read"), ""]
            out += self.rule_lines(n, True) + [""]
        return out

    def example_answer(self):
        cs = self.in_order(self.phase1) or self.in_order(c for c, _ in self.runs)
        c = cs[-1] if cs else None
        return ("%s, %s, %s" % (self.lettered(c[1]), self.variant(c), c[3]) if c
                else "B.%sQwen4-35B-A3B-FP8, prompt v3, few-shot" % KEEP)

    # ---- the top answers -------------------------------------------------------------------------------------------
    def run_key(self, r):
        """how a Phase 1 run ranks: (sensitivity, specificity) as run_history.csv holds them, one decimal as shown
        (specificity -1 when n/a); --rank balanced: (balanced accuracy, sensitivity, specificity), balanced accuracy
        as relevance_qwen.py wrote it there (scikit-learn's balanced_accuracy_score), read, not computed"""
        spec = value(r["specificity"])
        key = (round(value(r["sensitivity"]), 1), round(spec, 1) if spec is not None else -1.0)
        return (round(value(r["balanced_accuracy"]), 1),) + key if self.rank == "balanced" else key

    def rank_metric(self):
        """the run_history.csv column that ranks the answers first: sensitivity, or balanced_accuracy (--rank)"""
        return "balanced_accuracy" if self.rank == "balanced" else "sensitivity"

    def rank_prefix(self):
        """'balanced accuracy ' before the value that ranks an answer (--rank balanced, the rule); '' for sensitivity,
        whose value stands alone"""
        return "balanced accuracy " if self.rank == "balanced" else ""

    def answers_word(self, many=True):
        """'prompt v8 answers' ('prompt v8 answer'), or 'answers' ('answer') with every prompt version: the answers the
        rule ranks (--top-prompt)"""
        word = "answers" if many else "answer"
        return "prompt %s %s" % (self.top_prompt, word) if self.top_prompt else word

    def balanced_of(self, c):
        """the balanced accuracy of answer c's best 20-20 run (the run that ranks it: best_runs), as run_history.csv
        holds it, one decimal; None when that run has none"""
        best = self.best_runs(c)
        x = value(best[0].get("balanced_accuracy")) if best else None
        return round(x, 1) if x is not None else None

    def reaches_floor(self, c):
        """whether answer c's best 20-20 run has at least the rule's floor of balanced accuracy (--min-balanced; with
        0, every answer does)"""
        if not self.min_balanced:
            return True
        x = self.balanced_of(c)
        return x is not None and x >= self.min_balanced - 1e-9

    def floor_words(self):
        """the rule's floor in words (--min-balanced), after 'in a single 20-20 run': ', as long as it is at least 95%'
        (--rank balanced), or ', of those whose best run has a balanced accuracy of at least 95%'; '' with no floor"""
        if not self.min_balanced:
            return ""
        if self.rank == "balanced":
            return ", as long as it is at least %s" % pct(self.min_balanced)
        return ", of those whose best run has a balanced accuracy of at least %s" % pct(self.min_balanced)

    def none_reach(self, ph=None):
        """when the rule's floor (--min-balanced) leaves out every answer it would rank: 'no prompt v8 answer with a
        1090 run reaches 95% balanced accuracy in a single 20-20 run (the best: B v8 zero-shot, balanced accuracy
        92.5%, run 25)'; '' when some answer reaches it, or when no answer would rank without the floor either"""
        if not self.min_balanced or self.best_answers(1, ph):
            return ""
        low = self.best_answers(1, ph, floor=False)
        if not low:
            return ""
        c = low[0][1]
        return ("no %s%s%s reaches %s balanced accuracy in a single 20-20 run (the best: %s, balanced accuracy "
                "%s, %s)" % (self.answers_word(False), self.filter_text(),
                             " with a %s run" % PHASE_LABEL[ph] if ph else "", pct(self.min_balanced),
                             self.short_name(c), pct(self.balanced_of(c)), self.best_run_text(c)))

    def rule_result(self, c):
        """'balanced accuracy 97.5%, sensitivity 19/20 = 95%, specificity 20/20 = 100% (run 25)': answer c's best
        20-20 run, the one that ranks it"""
        return "%ssensitivity %s, specificity %s (%s)" % (
            "%s%s, " % (self.rank_prefix(), pct(self.answer_key(c)[0])) if self.rank == "balanced" else "",
            self.best_cell(c, "sensitivity"), self.best_cell(c, "specificity"), self.best_run_text(c))

    def rule_lines(self, n, at_end=False):
        """THE RULE for the papers to read, in words (--top-prompt, --rank, --top-answers), and what it gives now:
        per phase with a list, the answer(s) it takes and the numbers of the papers they called relevant; at the top
        of the report, and (at_end) again at the end of what is printed"""
        if not n:
            return wrap("No papers to read are picked: --top-answers 0.")
        how = ("the best balance of sensitivity and specificity in a single 20-20 run%s: the highest balanced accuracy "
               "(their mean, scikit-learn's balanced_accuracy_score, from run_history.csv), a tie going to the higher "
               "sensitivity, then specificity" % self.floor_words() if self.rank == "balanced" else
               "the highest sensitivity in a single 20-20 run%s, a tie going to that run's higher specificity"
               % self.floor_words())
        fewer = ("; fewer than %d when fewer reach %s" % (n, pct(self.min_balanced))
                 if self.min_balanced and n > 1 else "")
        out = wrap("The rule%s: of the %s (a model with its settings, in one test: a model's zero-shot and few-shot "
                   "are two answers) that have finished both a 20-20 run and a full 1090 run (not a --limit run), take "
                   "%s with %s; answers still tied with %s are taken too%s. "
                   "Read every 1090 paper %s called relevant, in any of "
                   "its 1090 runs. The same for the 5450, once such an answer has a 5450 run." % (
                       " before the final test, the backup rule (on 2026-12-12 it gave the backup result)"
                       if self.final else "",
                       self.answers_word() if self.top_prompt else "answers of every prompt version",
                       "the one" if n == 1 else "the %d" % n, how, "it" if n == 1 else "the last", fewer,
                       "it" if n == 1 else "each"))
        listed = False
        for ph in PHASES:
            label = PHASE_LABEL[ph]
            best = self.best_answers(n, ph)
            listed = listed or bool(best)
            if not best:
                if ph == PHASES[0]:
                    low = self.none_reach(ph)
                    out += [""] + wrap("Now: %s, so %s." % (low, self.no_papers()) if low else
                                       "Now: no %s%s has finished both a 20-20 run and a %s run yet%s, so %s "
                                       "yet." % (self.answers_word(False), self.filter_text(), label,
                                                 self.decisions_note(ph), self.no_papers()))
                continue
            rows = self.top_papers(best, ph)
            forced = [any(f for _, _, said in row[1] for _, f, _ in said) for row in rows]
            runs = sorted(set(self.number[r] for _, c in best for r in self.full_runs(c, ph)))
            who = "; ".join("%s%s, %s, %s: %s" % ("" if len(best) == 1 else "#%d " % r, self.lettered(c[1]),
                                                  self.settings(c), c[3], self.rule_result(c)) for r, c in best)
            only = ""
            if self.min_balanced and len(best) < n and len(self.best_answers(n, ph, floor=False)) > len(best):
                only = " (only %s with a %s run reach%s %s balanced accuracy)" % (
                    "1 %s" % self.answers_word(False) if len(best) == 1 else "%d %s" % (len(best), self.answers_word()),
                    label, "es" if len(best) == 1 else "", pct(self.min_balanced))
            head, note = self.rule_label(ph)
            out += [""] + wrap("Now, the %s%s: %s. %s (%d, from %s %s %s%s): %s%s" % (
                label, only, who, head, len(rows), "its" if len(best) == 1 else "their", label, runs_text(runs),
                note,
                ", ".join(row[0] + (FORCED if f else "") for row, f in zip(rows, forced)) + "." if rows else "none.",
                " (* forced: its answer was decoded once more, held to the two phrases.)" if any(forced) else ""))
        if not listed:
            return out
        out += [""] + wrap("Their titles: \"%s\" %s; with venue, DOI and PDF: top_papers.csv. The rest "
                           "of the report covers every finished run, for the record: its results sections list every "
                           "paper any answer called relevant, not the papers to read." % (
                               self.top_head(), "in yes_papers.txt" if at_end else "below"))
        return out

    def best_runs(self, c):
        """answer c's best Phase 1 run: the one with the highest sensitivity, then specificity (--rank balanced:
        balanced accuracy, then sensitivity, then specificity), as run_history.csv holds them (one decimal, as shown;
        run_key), with any other run of it that scored the same, oldest first; [] when no run of it has a sensitivity
        (or, with --rank balanced, a balanced accuracy). Not the mean of its runs: the top list ranks single runs"""
        if c not in self._best:
            runs = [r for r in self.phase1.get(c) or [] if value(r["sensitivity"]) is not None and
                    (self.rank != "balanced" or value(r["balanced_accuracy"]) is not None)]
            top = max(self.run_key(r) for r in runs) if runs else None
            self._best[c] = [r for r in runs if self.run_key(r) == top]
        return self._best[c]

    def answer_key(self, c):
        """how an answer ranks on the 20-20: run_key of its best single run (best_runs): (sensitivity, specificity),
        or with --rank balanced (balanced accuracy, sensitivity, specificity); None when it has no such run"""
        best = self.best_runs(c)
        return self.run_key(best[0]) if best else None

    def best_cell(self, c, metric):
        """'17/20 = 85%': the counts and the value of that metric (sensitivity or specificity) in answer c's best run"""
        r = self.best_runs(c)[0]
        k, n = (r["TP"], r["TP"] + r["FN"]) if metric == "sensitivity" else (r["TN"], r["TN"] + r["FP"])
        return share(k, n, value(r[metric]))

    def best_run_text(self, c, held=False):
        """'run 14' / 'run 11, its best of 3 runs' / 'runs 4, 11, tied as its best of 3 runs' (both scored the same):
        the 20-20 run that ranks answer c (held: 'run 14' kept on one line through wrap())"""
        nums = [self.number[r["run_id"]] for r in self.best_runs(c)]
        text = runs_text(nums)
        text = text.replace(" ", KEEP) if held else text
        total = len(self.phase1.get(c) or [])
        if total < 2:
            return text
        return "%s, %sits best of %d runs" % (text, "tied as " if len(nums) > 1 else "", total)

    def best_short(self, c):
        """'85%, run 11, its best of 3 runs': answer c's sensitivity in its best 20-20 run, and which run that is
        (--rank balanced: 'balanced accuracy 92.5%, run 11, its best of 3 runs')"""
        return "%s%s, %s" % (self.rank_prefix(), pct(self.answer_key(c)[0]), self.best_run_text(c))

    def best_answers(self, n, ph=None, floor=True):
        """[(rank, answer)], best first: every answer on its own (a model with its settings, build version, think-more
        and prompt version, in ONE test: a model's zero-shot and few-shot are two answers, and both can be listed),
        ranked by its best single 20-20 run (answer_key: the higher sensitivity, then that run's higher specificity;
        --rank balanced: the higher balanced accuracy first; never the mean of its runs); with ph, only an answer with
        a finished run in phase ph whose decisions are all here and that decided every paper of its batches
        (full_runs: not a --limit run); only answers of prompt version top_prompt when it is set (--top-prompt; the
        rule: RULE_PROMPT); with floor, only answers that reach the rule's floor (reaches_floor: --min-balanced); the
        n best, and any tied with the n-th"""
        rows = sorted(((self.answer_key(c), c) for c in self.phase1
                       if self.answer_key(c) is not None and (not ph or self.full_runs(c, ph))
                       and (not self.top_prompt or c[2] == self.top_prompt)
                       and (not floor or self.reaches_floor(c))),
                      key=lambda x: (tuple(-v for v in x[0]), self.order_key(x[1])))
        if not rows or n < 1:
            return []
        last = rows[min(n, len(rows)) - 1][0]
        keep = [x for i, x in enumerate(rows) if i < n or x[0] == last]
        return [(1 + sum(1 for y in rows if y[0] > x[0]), x[1]) for x in keep]

    def decisions_note(self, ph):
        """' (with its decisions in all_results.csv)' when a finished run of phase ph has its decisions missing"""
        if any(self.run_phase(rid) == ph for rid, _ in self.incomplete):
            return " (with its decisions in all_results.csv)"
        return ""

    def top_title(self, n, ph):
        """'the top 3 with a 1090 run' ('the best with a 1090 run' when the list holds one place); with the rule's
        prompt version (--top-prompt): 'the best prompt v8 answer with a 1090 run'"""
        k = len(self.best_answers(n, ph))
        m = min(n, k) if k else n
        label = PHASE_LABEL[ph]
        if self.top_prompt:
            return ("the best %s with a %s run" % (self.answers_word(False), label) if m == 1
                    else "the top %d %s with a %s run" % (m, self.answers_word(), label))
        return "the best with a %s run" % label if m == 1 else "the top %d with a %s run" % (m, label)

    def best_where(self, n):
        """('the 3 best on the 20-20', alone): the n best on the 20-20 as the text names them ('the best on the 20-20';
        '(4, with a tie for place 3)' when a tie adds some), and whether that is one answer alone"""
        best = self.best_answers(n)
        k = min(n, len(best))
        if self.top_prompt:
            where = ("the best %s on the 20-20" % self.answers_word(False) if k == 1
                     else "the %d best %s on the 20-20" % (k, self.answers_word()))
        else:
            where = "the best on the 20-20" if k == 1 else "the %d best on the 20-20" % k
        if len(best) > k:
            where += " (%d, with a tie for place %d)" % (len(best), best[-1][0])
        return where, len(best) == 1

    def unfinished_runs(self):
        """run folders under phase*/ whose run is not in run_history.csv at all (mock and smoke runs left out): their
        phase, model, think-more, prompt versions and tests, from run_config.json"""
        if self._unfinished is None:
            out = []
            for path in sorted(self.runs_dir.glob("phase*/*/run_config.json")):
                rid = path.parent.name
                if rid in self.every_run_id:
                    continue
                try:
                    d = json.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    d = {}
                d = clean_config(d)
                if d.get("mock") or d.get("smoke"):
                    continue
                arms = list(d["settings"].values())
                think = d.get("think_more") or ""
                for s in arms:
                    think = think or s["think_more"].get("min_thinking_tokens") or ""
                prompts = d["prompts"] or sorted(set(str(s.get("prompt_version") or PROMPT_DEFAULT) for s in arms))
                out.append({"rid": rid, "path": "%s/%s" % (path.parent.parent.name, rid),
                            "phase": str(d.get("phase") or path.parent.parent.name.replace("phase", "")),
                            "model": str(d["model_settings"].get("hf_id") or ""), "think": str(think or ""),
                            "prompts": prompts or [PROMPT_DEFAULT],
                            "tests": d["tests"] or as_list([s.get("test") for s in arms]),
                            "started": stamp_text(d.get("started"))})
            self._unfinished = out
        return self._unfinished

    def started_run(self, c, ph):
        """an unfinished run of phase ph that holds answer c (its model, think-more, prompt version and test), or None"""
        for u in self.unfinished_runs():
            if (u["phase"] == ph and u["model"] == base_model(c[1]) and u["think"] == think_of(c[1])
                    and c[2] in u["prompts"] and c[3] in u["tests"]):
                return u
        return None

    def preset_of(self, c):
        """the model preset of the answer's runs (run_history.csv model_preset), else the Hugging Face id"""
        for (rid, cc), h in self.row.items():
            if cc == c and h.get("model_preset"):
                return h["model_preset"]
        return base_model(c[1])

    def short_name(self, c):
        """'B v1 few-shot': the answer's model letter, prompt version (think-more, build) and test"""
        return "%s %s %s" % (self.letter(c[1]), self.variant_short(c), c[3])

    def top_name(self, rank, c):
        """'#2 B v1': a top answer's rank, model letter and prompt version (think-more, build)"""
        return "#%d %s %s" % (rank, self.letter(c[1]), self.variant_short(c))

    def settings(self, c):
        """'prompt v1' (', think-more 1000') (', build v2' when the records hold several versions), as variant_short
        names them in the top list"""
        think = think_of(c[1])
        return "prompt %s%s%s" % (c[2], ", think-more %s" % think if think else "",
                                  ", build %s" % c[0] if self.several_versions else "")

    def setup_tag(self, c):
        """'Qwen4-35B-A3B-FP8, prompt v1': an answer's model and settings, without its test"""
        return "%s, %s" % (self.name(c[1]), self.settings(c))

    def list_names(self, best):
        """each top answer's name in the paper list: its model letter and test ('B few-shot'), with its prompt version
        (think-more, build) when another top answer has the same letter ('B v4 few-shot', 'B v1 think-more 1000
        zero-shot')"""
        letters = [self.letter(c[1]) for _, c in best]
        return dict((c, "%s %s" % (self.letter(c[1]), c[3]) if letters.count(self.letter(c[1])) == 1
                     else self.short_name(c)) for _, c in best)

    def todo(self, c, ph):
        """what answer c needs in phase ph, where it has no finished run: {kind: 'started' (run: its run folder, job:
        that run's newest job or None), 'waiting' (job: queued, or loading its model), 'new' (failed: the newest job
        for it, which stopped before its run began, or None), or 'none' (Phase 4 with no complete batch), key: answers
        with the same key share one line below}"""
        u = self.started_run(c, ph)
        if u:
            return {"kind": "started", "key": ("started", u["rid"]), "run": u, "job": self.job_of_run(u["rid"])}
        j = self.waiting_job(c, ph)
        if j and not j["end"]:
            return {"kind": "waiting", "key": ("waiting", j["name"]), "job": j}
        if ph != PHASES[0] and not self.done_batches(ph):
            return {"kind": "none", "key": ("none",)}
        return {"kind": "new", "key": ("new", self.preset_of(c), think_of(c[1])), "failed": j}

    def top_line(self, rank, c, ph, tied=False):
        """'#3 B. Qwen4-35B-A3B-FP8, prompt v1: few-shot, sensitivity 17/20 = 85%, specificity 100% (run 11, its best
        of 3 runs); 1090 runs 5, 6': a top answer's model, settings and test, its best 20-20 run, then its runs in
        phase ph, in that test (a Phase 4 run's batches; how many replies could not be read)"""
        label = PHASE_LABEL[ph]
        runs = sorted(self.full_runs(c, ph), key=lambda r: self.number[r])
        nums = [self.number[r] for r in runs]
        bs = [self.row[(r, c)].get("batch", "") if (r, c) in self.row else "" for r in runs]
        if ph == PHASES[0] or not any(bs):
            where = runs_text(nums)
        elif len(set(bs)) == 1:
            where = "%s (%s)" % (runs_text(nums), batches_text(bs[0]))
        else:
            where = ", ".join("run %d (%s)" % (k, batches_text(b)) for k, b in zip(nums, bs))
        bad = sum(len(self.per_run.get((r, c), {}).get("bad", [])) for r in runs)
        ran = "%s %s%s" % (label, where, " (%s could not be read)" % plural(bad, "reply", "replies") if bad else "")
        if len(ran) <= 40:
            ran = ran.replace(" ", KEEP)
        return "#%d %s, %s%s: %s, %s%s, %s (%s); %s" % (
            rank, self.lettered(c[1]), self.settings(c), " (tied)" if tied else "", c[3],
            ("%s%s, " % (self.rank_prefix(), pct(self.answer_key(c)[0]))).replace(" ", KEEP)
            if self.rank == "balanced" else "",
            ("sensitivity %s" % self.best_cell(c, "sensitivity")).replace(" ", KEEP),
            ("specificity %s" % self.best_cell(c, "specificity").split(" = ")[-1]).replace(" ", KEEP),
            self.best_run_text(c, True), ran)

    def top_papers(self, best, ph):
        """the papers of phase ph that the top answers called relevant: [(paper, [(rank, answer, said)], how many of the
        top answers decided it (yes or no), yes decisions, decisions)]; each top answer is one test and counts only its
        own decisions in its full runs (full_runs; a model's other test is another answer); said = [(run number,
        forced, '')] of those runs that said yes; the papers more of them called relevant first, then more yes
        decisions, then the papers more models (then answers) called relevant in the whole phase, then by number"""
        overall = dict((r["paper number"], (r["models_yes"], r["answers_yes"])) for r in self.ranked(ph))
        full = dict((c, set(self.full_runs(c, ph))) for _, c in best)
        rows = []
        for paper, by in self.dec[ph].items():
            flags, decided, yes, n = [], 0, 0, 0
            for rank, c in best:
                said, seen = [], False
                for x, rid in by.get(c, []):
                    if x not in (YES, NO) or rid not in full[c]:
                        continue
                    seen, n = True, n + 1
                    if x == YES:
                        yes += 1
                        said.append((self.number[rid], self.is_forced(c, rid, paper), ""))
                decided += 1 if seen else 0
                if said:
                    flags.append((rank, c, sorted(said)))
            if flags:
                rows.append((paper, flags, decided, yes, n))
        rows.sort(key=lambda r: (-len(r[1]), -r[3], tuple(-x for x in overall.get(r[0], (0, 0))), num_key(r[0])))
        return rows

    def caution(self, best, ph):
        """how far to trust the list: each top answer is ranked by one 20-20 run, and those with more runs had more
        tries; how far reruns of one answer moved, against the gaps between them; whether the list leaves out an answer
        with a finished run in phase ph, and how far below the last shown the best of those is"""
        label = PHASE_LABEL[ph]
        n = len(best)

        def sens(c):
            return self.answer_key(c)[0]
        several = [c for _, c in best if len(self.phase1.get(c) or []) > 1]
        parts = []
        if several and n == 1:
            parts.append("it is ranked by its best single 20-20 run of %d, so it had more tries at a high score than "
                         "an answer with 1 run" % len(self.phase1[several[0]]))
        elif several:
            parts.append("each is ranked by its best single 20-20 run, so one with more runs had more tries at a high "
                         "score (%s)" % join_and("%s: %s" % (self.short_name(c), plural(len(self.phase1[c]), "run"))
                                                 for c in several))
        else:
            parts.append("its 20-20 result rests on 1 run" if n == 1
                         else "the 20-20 result of each of these %d rests on 1 run" % n)
        metric = self.rank_metric()
        moved = self.rerun_moves(self.in_order(self.phase1), metric)
        gap = None
        if moved:
            gap, m = max(moved, key=lambda x: x[0])
            gap = round(gap, 1)
            st = self.stats(m)
            text = "reruns of one answer moved %sby up to %s points (%s %s %s: %s to %s over %s)" % (
                "its balanced accuracy " if self.rank == "balanced" else "", pct(gap).rstrip("%"), self.letter(m[1]),
                self.variant_short(m), m[3], pct(st[metric][1]), pct(st[metric][2]), plural(st["runs"], "run"))
            gaps = [sens(best[i][1]) - sens(best[i + 1][1]) for i in range(n - 1)]
            within = [g for g in gaps if g <= gap + 0.05]
            shown = ", ".join(pct(sens(c)) for _, c in best)
            if gaps and len(within) == len(gaps):
                text += ", at least as much as %s between them (%s): their order may be chance" % (
                    "the gap" if len(gaps) == 1 else "each gap", shown)
            elif within:
                text += (", at least as much as %d of the %d gaps between them (%s): their order may be partly chance"
                         % (len(within), len(gaps), shown))
            elif gaps:
                text += ", less than %s between them (%s)" % ("the gap" if len(gaps) == 1 else "any gap", shown)
            parts.append(text)
        else:
            parts.append("no answer has been run twice yet, so how much a rerun moves is not known")
        out = "A caution: %s." % ", and ".join(parts)
        mine = set(c for _, c in best)
        rest = [c for _, c in self.best_answers(10 ** 6, ph, floor=False) if c not in mine]
        if not rest:
            return out + " %s with a finished %s run%s so far, so the list leaves none out." % (
                "It is the only %s" % self.answers_word(False) if n == 1 else "They are all the %s"
                % self.answers_word(), label, self.decisions_note(ph))
        c = rest[0]
        d = round(sens(best[-1][1]) - sens(c), 1)
        who = "%s (%s)" % (self.short_name(c), self.best_short(c))
        if not self.reaches_floor(c):
            return out + " The best left out, %s, is below the rule's floor of %s balanced accuracy%s." % (
                who, pct(self.min_balanced), "" if self.rank == "balanced"
                else " (its balanced accuracy in that run: %s)" % pct(self.balanced_of(c)))
        if d < 0.05:
            return out + (" The best left out, %s, has the same %s in its best 20-20 run as %s has in its "
                          "own, and ranks lower only on that run's %s."
                          % (who, "balanced accuracy" if self.rank == "balanced" else "sensitivity",
                             "the one shown" if n == 1 else "the last shown",
                             "sensitivity" if self.rank == "balanced" else "specificity"))
        return out + " The best left out, %s, is %s points below %s: %s." % (
            who, pct(d).rstrip("%"), "it" if n == 1 else "the last shown",
            "within how far reruns moved, so %s may be chance" % ("which one is listed" if n == 1
                                                                 else "which make this list")
            if gap is not None and d <= gap + 0.05
            else "more than reruns moved" if gap is not None else "how far reruns move is not known")

    def new_command(self, ph, preset, think, prompts, tests=None):
        """the run_on_quest.py command of a new run (Phase 4: on its batches that phase2_batches.csv lists as
        complete); tests: the tests the answers need (one: --test that test; else both, the default)"""
        batch = ""
        if ph != PHASES[0] and self.done_batches(ph) != PHASE_BATCHES[ph]:
            batch = " --batch %s" % ",".join(self.done_batches(ph))
        tests = sorted(set(tests or TESTS))
        return "python3 run_on_quest.py --phase %s%s --model %s --prompt %s%s%s --sbatch" % (
            ph, batch, preset, ",".join(sorted(prompts, key=prompt_key)), " --think-more %s" % think if think else "",
            " --test %s" % tests[0] if len(tests) == 1 else "")

    def todo_lines(self, named, ph):
        """for the answers [(name, answer)] with no full finished run in phase ph, grouped by what they need: what that
        is, and the command (a new run, or the resume of a run that stopped); one with only a run on part of the papers
        (a --limit run) needs a new run too"""
        groups = []
        for name, c in named:
            if self.full_runs(c, ph) or (self.runs.get((c, ph)) and not self.complete_runs(c, ph)):
                continue                           # finished (or its decisions missing: the Check at the top)
            t = self.todo(c, ph)
            if t["kind"] == "none":
                continue
            for g in groups:
                if g["key"] == t["key"]:
                    g["answers"].append((name, c))
                    if t.get("failed") and t["failed"] not in g["failed"]:
                        g["failed"].append(t["failed"])
                    break
            else:
                groups.append(dict(t, answers=[(name, c)], failed=[t["failed"]] if t.get("failed") else []))
        out = []
        for g in groups:
            names = join_and(name for name, _ in g["answers"])
            them = "it" if len(g["answers"]) == 1 else "them"
            cmd = ""
            if g["kind"] == "new":
                tests = sorted(set(c[3] for _, c in g["answers"]), key=lambda t: TESTS.index(t) if t in TESTS else 9)
                cmd = self.new_command(ph, g["key"][1], g["key"][2], set(c[2] for _, c in g["answers"]), tests)
                if g["failed"]:
                    j = g["failed"][-1]
                    text = ("%s: the last job for %s (relevance_runs/%s/%s.log) ended %s before its run began: send "
                            "that log; once the cause is fixed, start a run again:" % (
                                names, them, LOGS, j["name"], END_WORDS.get(j["end"], "early")))
                else:
                    part = any(self.complete_runs(c, ph) for _, c in g["answers"])
                    text = ("%s: %s. First check %s: a job still queued or loading its model has no run folder yet, "
                            "so this report cannot see it. If there is none, start one run for %s (it does each "
                            "prompt version given, %s):" % (
                                names, "no full %s run yet" % PHASE_LABEL[ph] if part else "not run yet",
                                code("squeue -u $USER"), them,
                                "in both tests" if len(tests) > 1 else "in the %s test only" % tests[0]))
            elif g["kind"] == "waiting":
                j = g["job"]
                text = "%s: a job for %s is %s (relevance_runs/%s/%s.%s): wait for it (%s)." % (
                    names, them, "loading its model" if j["log"] else "queued", LOGS, j["name"],
                    "log; no run folder yet" if j["log"] else "sbatch; no log yet", code("squeue -u $USER"))
            else:
                u, j = g["run"], g["job"]
                resume = "python3 run_on_quest.py --phase %s --sbatch -- --resume relevance_runs/%s" % (ph, u["path"])
                keeps = "a resume keeps the run's own settings (no --test)"
                text = "%s: a run started %s and has no finished record (relevance_runs/%s)." % (
                    names, u["started"], u["path"])
                log = "Its job log (relevance_runs/%s/%s.log)" % (LOGS, j["name"]) if j else ""
                if j is None:
                    text += (" Resume it only if %s no longer lists its job and its job log in relevance_runs/%s/ ends "
                             "at the time limit (after an error, send the log instead); %s:"
                             % (code("squeue -u $USER"), LOGS, keeps))
                    cmd = resume
                elif j["resume"] == u["rid"] and not j["log"]:
                    text += " A job to resume it is queued (relevance_runs/%s/%s.sbatch; no log yet): wait for it (%s)." % (
                        LOGS, j["name"], code("squeue -u $USER"))
                elif j["end"] == "error":
                    text += " %s ends with an error: send that log before resuming it." % log
                elif j["end"]:
                    text += " %s ends %s, so the job has stopped: resume it; %s:" % (log, END_WORDS[j["end"]], keeps)
                    cmd = resume
                else:
                    text += (" %s ends mid-run: the job is still going, or was killed without a message. Resume it "
                             "only once %s no longer lists that job's script (%s.sbatch); %s:" % (
                                 log, code('squeue -u $USER -o "%.10i %.9T %o"'), j["name"], keeps))
                    cmd = resume
            out += [""] + bullet(text) + (command_block(cmd) if cmd else [])
        return out

    def top_section(self, n):
        """per phase: of the answers with a 20-20 run and a full finished run in that phase (full_runs), the n best on
        the 20-20, and the papers of that phase they called relevant: the 1090 always, the 5450 once any answer with a
        20-20 run has a full finished 5450 run"""
        out = []
        for ph in PHASES:
            if ph == PHASES[0] or self.best_answers(n, ph):
                out += ([""] if out else []) + self.top_phase(n, ph)
        return out

    def top_phase(self, n, ph):
        """the top list of phase ph: who is in it (a line each), the papers they called relevant, how they rank, a
        caution, then the best on the 20-20 that are not in it yet, and what each needs"""
        label = PHASE_LABEL[ph]
        best = self.best_answers(n, ph)
        title = self.top_title(n, ph)
        if not best:
            out = ["#### %s: %s: none yet" % (self.top_head(), title), ""]
            if not self.best_answers(n, floor=False):
                return out + wrap("No finished Phase 1 run of a%s %s%s yet: nothing to rank." % (
                    "" if self.top_prompt else "n", self.answers_word(False), self.filter_text()))
            low = self.none_reach(ph)
            out += wrap(low[0].upper() + low[1:] + ", so there is no list." if low else
                        "No %s%s has finished both a 20-20 run and a %s run yet%s, so there is no list yet." % (
                            self.answers_word(False), self.filter_text(), label, self.decisions_note(ph)))
            return out + self.waiting_lines(n, ph, False)
        k = len(best)
        one = k == 1
        out = ["#### %s: %s, and the %s papers %s called relevant" % (
            self.top_head(), title, label, "it" if one else "they"), ""]
        both = "both a 20-20 run and a %s run%s" % (label, self.decisions_note(ph))
        last = best[-1][0]
        n_last = sum(1 for r, _ in best if r == last)
        named = ("balanced accuracy (the mean of sensitivity and specificity)" if self.rank == "balanced"
                 else "sensitivity")
        floor = self.floor_words()
        if k > n:
            lead = ("Of the %s (a model with its settings, in one test) that have finished %s, the %s with the "
                    "highest %s in a single 20-20 run%s, best first (%d shown: %d tie for place %d):"
                    % (self.answers_word(), both, "one" if n == 1 else n, named, floor, k, n_last, last))
        elif k < n and self.min_balanced and len(self.best_answers(10 ** 6, ph, floor=False)) > k:
            lead = ("Of the %s (a model with its settings, in one test) that have finished %s, only %s %s %s "
                    "balanced accuracy in a single 20-20 run%s:" % (
                        self.answers_word(), both, "1" if one else k, "reaches" if one else "reach",
                        pct(self.min_balanced), "" if one else ", best first by %s" % named))
        elif k < n:
            lead = "Only %s (a model with its settings, in one test) %s finished %s so far%s:" % (
                "1 %s" % self.answers_word(False) if one else "%d %s" % (k, self.answers_word()),
                "has" if one else "have", both, "" if one else ", best first by %s in a single 20-20 run" % named)
        else:
            lead = ("Of the %s (a model with its settings, in one test) that have finished %s, the %s with the "
                    "highest %s in a single 20-20 run%s%s:" % (self.answers_word(), both, "one" if one else k, named,
                                                                floor, "" if one else ", best first"))
        out += wrap(lead) + [""]
        for rank, c in best:
            out += bullet(self.top_line(rank, c, ph, sum(1 for r, _ in best if r == rank) > 1))
        out += [""] + self.top_table(best, ph)
        out += [""] + wrap(
            "How %s: by %s in %s best single 20-20 run (one decimal), never the mean of %s runs; a tie goes "
            "to that run's higher %s%s. Each test counts on its own: a model's zero-shot and few-shot are two "
            "answers, and both can be in the list. The same model with another prompt version, think-more or build "
            "version gives other answers. A %s paper counts for %s when %s own test said yes in any of %s %s "
            "runs on all the papers of their batches (a --limit run on part of them does not count).%s" % (
                "it ranks" if one else "they rank",
                "balanced accuracy (scikit-learn's balanced_accuracy_score, as run_history.csv holds it: the mean of "
                "sensitivity and specificity)" if self.rank == "balanced" else "sensitivity",
                "its" if one else "each one's", "its" if one else "their",
                "sensitivity, then specificity" if self.rank == "balanced" else "specificity",
                "" if one else "; any still tied with the last place are shown too", label,
                "it" if one else "an answer", "its", "its", label,
                " An answer whose best 20-20 run has a balanced accuracy below %s is never taken (--min-balanced)."
                % pct(self.min_balanced) if self.min_balanced else ""))
        out += [""] + wrap(self.caution(best, ph))
        return out + self.waiting_lines(n, ph, True)

    def top_table(self, best, ph):
        """every paper of phase ph that at least one of the top answers called relevant (each in its own test): how many
        of them said yes, and which, with their runs that said yes"""
        label = PHASE_LABEL[ph]
        rows = self.top_papers(best, ph)
        one = len(best) == 1
        more = len(self.ranked(ph)) - len(rows)       # papers that only answers outside this list called relevant
        if not rows:
            return wrap("%s called no %s paper relevant%s." % (
                "It" if one else "None of them", label,
                "; %s %s called relevant only by answers not in this list (results: %s)" % (
                    plural(more, "paper"), "was" if more == 1 else "were", label) if more else ""))
        names = self.list_names(best)
        flags = [x for row in rows for x in row[1]]
        forced = any(f for _, _, said in flags for _, f, _ in said)
        text = "The %s papers %s called relevant: %d%s (%s)." % (
            label, "it" if one else "they", len(rows), "" if one else ", the most of them first",
            "%d more %s called relevant only by answers not in this list: results: %s" % (
                more, "was" if more == 1 else "were", label) if more
            else "every %s paper any answer called relevant" % label)
        if one:
            text += " Column \"said yes\": the runs that said yes"
        else:
            text += (" Column \"count\": how many of the %d said yes, of those that decided the paper. Column "
                     "\"said yes\": which, with the runs that said yes" % len(best))
        text += "%s." % ("; * = a forced decision (decoded once more, held to the two phrases)" if forced else "")
        counts = ["%d of %d" % (len(row[1]), row[2]) for row in rows]
        whos = [["%s (%s)" % (names[c], said_runs(said)) for _, c, said in row[1]] for row in rows]
        titles = ["%s: %s" % (row[0], (self.titles.get(row[0]) or {}).get("title")
                              or "(title not in phase2_manifest.csv)") for row in rows]
        mid = 0 if one else 2 + max([len("count")] + [len(x) for x in counts])     # the count column and its gap
        who_w = max(len(", ".join(w)) for w in whos)
        paper_w = min(max(len(x) for x in titles), max(30, WIDTH - mid - who_w - 2))
        cells = [pack(w, WIDTH - paper_w - mid - 2) for w in whos]
        who_w = max(len(y) for ys in cells for y in ys)
        paper_w = min(max(len(x) for x in titles), max(paper_w, WIDTH - mid - who_w - 2))   # room the cells left

        def line(paper, count, said):
            return ("%s  %s%s" % (paper.ljust(paper_w), (count.ljust(mid - 2) + "  ") if mid else "", said)).rstrip()
        lines = [line("paper", "count", "said yes"), line("-" * paper_w, "-" * (mid - 2), "-" * max(8, who_w))]
        for t, k, ys in zip(titles, counts, cells):
            lines += [line(cut(t, paper_w), k, ys[0])] + [line("", "", y) for y in ys[1:]]
        return wrap(text) + ["", "```"] + lines + ["```"]

    def waiting_lines(self, n, ph, listed=True):
        """the answers among the n best on the 20-20 with no full finished run in phase ph whose decisions are here
        (listed: whether phase ph has a list): those not in its list, those whose runs decided only part of its papers
        (a --limit run), those in it with their other test, then what each needs (the command to start or resume a
        run), then those whose finished runs have their decisions missing"""
        label = PHASE_LABEL[ph]
        others = [c for _, c in self.best_answers(n) if not self.full_runs(c, ph)]
        if not others:
            return []

        def named(c):
            return "%s (%s)" % (self.short_name(c), self.best_short(c))

        def finished(c):
            nums = [self.number[r] for r in self.runs[(c, ph)]]
            return "has finished %s %s, but %s decisions are missing from all_results.csv (Check at the top)" % (
                label, runs_text(nums), "its" if len(nums) == 1 else "their")

        def partial(c):
            k = len(self.complete_runs(c, ph))
            return ("has finished %s on part of the papers only (%s), and the list counts only a run on all of them"
                    % ("a %s run" % label if k == 1 else "%s runs" % label, self.part_text(c, ph)))

        def state(c):
            return (partial(c) if self.complete_runs(c, ph) else finished(c) if self.runs.get((c, ph))
                    else "has no finished %s run yet" % label)
        where, alone = self.best_where(n)
        among = where if alone else "among " + where
        shown = dict((c[:3], c) for _, c in self.best_answers(n, ph))
        beside = [c for c in others if c[:3] in shown]
        others = [c for c in others if c[:3] not in shown]
        unrun = [c for c in others if not self.runs.get((c, ph))]
        part = [c for c in others if self.complete_runs(c, ph)]
        missing = [c for c in others if self.runs.get((c, ph)) and not self.complete_runs(c, ph)]
        out = []
        if unrun:
            many = len(unrun) > 1
            names = join_and(named(c) for c in unrun)
            if listed:
                text = "Not in this list yet: %s %s %s, but %s no finished %s run." % (
                    names, "are" if many else "is", among, "have" if many else "has", label)
            elif missing or part:
                text = "Of %s, %s %s no finished %s run yet." % (where, names, "have" if many else "has", label)
            elif alone:
                text = "The best on the 20-20 has no finished %s run yet: %s." % (label, names)
            else:
                text = "None of %s has a finished %s run yet: %s." % (where, label, names)
            out += [""] + wrap(text + " Run this report again once %s one." % ("they have" if many else "it has"))
        for c in part:
            out += [""] + wrap("%s%s is %s, but %s." % ("Not in this list yet: " if listed else "", named(c), among,
                                                        partial(c)))
        for c in beside:
            s = shown[c[:3]]
            out += [""] + wrap("%s %s is in this list with its %s (%s): its %s (%s), %s, %s." % (
                self.letter(c[1]), self.variant_short(c), s[3], self.best_short(s), c[3], self.best_short(c), among,
                state(c)))
        todo_for = [c for c in unrun + part + beside if not self.runs.get((c, ph)) or self.complete_runs(c, ph)]
        todo = self.todo_lines([(self.short_name(c), c) for c in todo_for], ph)
        if todo:
            out += [""] + wrap("What %s (the commands run on the cluster's login node, in claude-misc/: the folder "
                               "of run_on_quest.py):" % ("it needs" if len(todo_for) == 1 else "each needs")) + todo
        for c in missing:
            out += [""] + wrap("%s%s is %s and %s." % ("Not in this list: " if listed else "", named(c), among,
                                                       finished(c)))
        return out

    # ---- in short --------------------------------------------------------------------------------------------------
    def few_vs_zero(self, answers):
        """the sensitivity of few-shot minus zero-shot, per model, prompt version and think-more (the means)"""
        pairs = []
        for v in sorted(set(c[:3] for c in answers)):
            z, f = self.stats(v + ("zero-shot",)), self.stats(v + ("few-shot",))
            if z and f and z["sensitivity"][0] is not None and f["sensitivity"][0] is not None:
                pairs.append(f["sensitivity"][0] - z["sensitivity"][0])
        if not pairs:
            return ""
        more = sum(1 for d in pairs if d > 1e-9)
        same = sum(1 for d in pairs if abs(d) <= 1e-9)
        fewer = len(pairs) - more - same
        where = "the 1 pair" if len(pairs) == 1 else "all %d pairs" % len(pairs)
        if same == len(pairs):
            return "few-shot found as many relevant papers as zero-shot in %s" % where
        if more == len(pairs) or fewer == len(pairs):
            how = "found %s relevant papers than zero-shot in %s" % ("more" if more else "fewer", where)
            xs = sorted(abs(d) for d in pairs)          # all one way: how far, without a sign
        else:
            how = "found more relevant papers than zero-shot in %d of %d pairs, as many in %d, fewer in %d" % (
                more, len(pairs), same, fewer)
            xs = sorted(pairs)                          # both ways: few-shot minus zero-shot
        size = pct(xs[0]).rstrip("%") if len(xs) == 1 else "%s to %s" % (pct(xs[0]).rstrip("%"),
                                                                         pct(xs[-1]).rstrip("%"))
        return "few-shot %s, by %s points of sensitivity" % (how, size)

    def short_section(self, n_best):
        out = ["#### in short", ""]
        per = {}
        for rid in self.run_ids:
            per[self.run_phase(rid)] = per.get(self.run_phase(rid), 0) + 1
        out += bullet("Models: %s (%s); %s: %s." % (
            plural(len(self.models), "open-weight model"), join_and(self.lettered(m) for m in self.models),
            plural(len(self.run_ids), "finished run"),
            ", ".join("%d on the %s" % (per[ph], PHASE_LABEL[ph]) for ph in ["1"] + PHASES + ["5"] if per.get(ph))))
        if self.final:
            out += bullet(self.final_short())
        answers = self.in_order(self.phase1)
        if answers:
            sens = [(self.stats(c)["sensitivity"][0], c) for c in answers if self.stats(c)["sensitivity"][0] is not None]
            specs = [value(r["specificity"]) for c in answers for r in self.phase1[c]]
            specs = [x for x in specs if x is not None]
            parts = []
            if sens:
                lo = min(sens, key=lambda x: x[0])
                hi = max(sens, key=lambda x: x[0])
                parts.append("sensitivity from %s (%s, %s, %s) to %s (%s, %s, %s; %s), by answer (the mean of its "
                             "runs)" % (pct(lo[0]), self.lettered(lo[1][1]), self.variant(lo[1]), lo[1][3], pct(hi[0]),
                                        self.lettered(hi[1][1]), self.variant(hi[1]), hi[1][3],
                                        plural(self.stats(hi[1])["runs"], "run")))
            if specs:
                parts.append("specificity 100% in every run" if min(specs) == 100.0
                             else "specificity from %s to %s by run" % (pct(min(specs)), pct(max(specs))))
            few = self.few_vs_zero(answers)
            out += bullet("20-20: %s.%s" % ("; ".join(parts), " " + few[0].upper() + few[1:] + "." if few else ""))
        else:
            out += bullet("20-20: no finished Phase 1 run%s yet." % self.filter_text())
        if n_best and self.best_answers(n_best, floor=False):
            for ph in PHASES:
                best = self.best_answers(n_best, ph)
                if ph == PHASES[0] or best:
                    out += bullet(self.top_short(n_best, ph, best))
        if self.specials:
            parts = []
            for p in self.specials:
                title = short_title(self.paper_info(p).get("title", ""))
                by = self.special.get(p)
                parts.append("%s%s: %s" % (p, " (%s)" % title if title else "",
                                           self.conclusion_short(by, p) if by else "no Phase 1 decision%s"
                                           % self.filter_text()))
            out += bullet("The %s: %s." % (plural(len(self.specials), "special paper"), "; ".join(parts)))
        for ph in PHASES:
            label = PHASE_LABEL[ph]
            if not self.answers_of(ph):
                out += bullet("%s: not run yet%s." % (label, self.filter_text()))
                continue
            if not self.decided_papers(ph):
                out += bullet("%s: %s, but none of their decisions is in all_results.csv (Check at the top)." % (
                    label, plural(len(set(r for c in self.answers_of(ph) for r in self.runs[(c, ph)])), "run")))
                continue
            rows = self.ranked(ph)
            if not rows:
                out += bullet("%s: none of the %s papers decided was called relevant by any answer." % (
                    label, format(self.decided_papers(ph), ",")))
                continue
            n_models = len(set(base_model(c[1]) for c in self.answers_of(ph)))
            every = [r["paper number"] for r in rows if r["models_yes"] == n_models]
            out += bullet("%s, for the record (results: %s): %s of the %s papers decided %s called relevant by at "
                          "least one answer%s; the papers to read are only the rule's (at the top)." % (
                              label, label, format(len(rows), ","), format(self.decided_papers(ph), ","),
                              "was" if len(rows) == 1 else "were",
                              "" if not every or n_models < 2 else " (%s by %s)" % (
                                  join_and(every) if len(every) <= 5 else "%d of them" % len(every),
                                  "both models" if n_models == 2 else "all %d models" % n_models)))
        return out

    def top_short(self, n, ph, best):
        """the in-short line of the top list of phase ph: who is in it, then the papers they called relevant, as
        'paper (names)', each name a top answer's letter, settings and test; for the 1090 also those among the n best on
        the 20-20 that are not in it yet"""
        label = PHASE_LABEL[ph]

        def runs_of(c, inner=False):
            """'85% (run 11, its best of 3 runs)' ('85%, run 11, its best of 3 runs' inside brackets): the sensitivity
            of the answer's best 20-20 run, and which run"""
            return self.best_short(c) if inner else "%s%s (%s)" % (self.rank_prefix(), pct(self.answer_key(c)[0]),
                                                                    self.best_run_text(c))
        if best:
            names = self.list_names(best)
            rows = self.top_papers(best, ph)
            marked = [any(f for _, _, said in row[1] for _, f, _ in said) for row in rows]
            papers = ", ".join("%s%s (%s)" % (row[0], FORCED if m else "", ", ".join(names[c] for _, c, _ in row[1]))
                               for row, m in zip(rows, marked))
            title = self.top_title(n, ph)
            head = self.top_head()
            text = "%s, %s (above): %s. The %s papers %s called relevant: %s%s." % (
                head[0].upper() + head[1:], title,
                "; ".join("%s (%s%s %s)" % (self.top_name(r, c), c[3], "," if self.rank == "balanced" else "",
                                            runs_of(c, True)) for r, c in best),
                label, "it" if len(best) == 1 else "they", papers or "none", " (* forced)" if any(marked) else "")
        else:
            low = self.none_reach(ph)
            text = (low[0].upper() + low[1:] + ", so %s." % self.no_papers() if low else
                    "No %s%s has finished both a 20-20 run and a %s run yet%s, so %s yet." % (
                        self.answers_word(False), self.filter_text(), label, self.decisions_note(ph),
                        self.no_papers()))
        if ph != PHASES[0]:
            return text
        others = [c for _, c in self.best_answers(n) if not self.full_runs(c, ph)]
        where, alone = self.best_where(n)
        lead = "The best on the 20-20" if alone else "Among " + where
        unrun = [c for c in others if not self.runs.get((c, ph))]
        part = [c for c in others if self.complete_runs(c, ph)]
        missing = [c for c in others if self.runs.get((c, ph)) and not self.complete_runs(c, ph)]
        parts = []
        if unrun:
            parts.append("with no finished %s run yet: %s" % (
                label, join_and("%s %s" % (self.short_name(c), runs_of(c)) for c in unrun)))
        if part:
            parts.append("with a %s run on part of the papers only, not counted: %s" % (
                label, "; ".join("%s %s, its %s %s" % (self.short_name(c), runs_of(c), label, self.part_text(c, ph))
                                 for c in part)))
        if missing:
            parts.append("with %s %s decisions missing (Check at the top): %s" % (
                "its" if len(missing) == 1 else "their", label,
                join_and("%s %s" % (self.short_name(c), runs_of(c)) for c in missing)))
        return text + (" %s, %s." % (lead, "; ".join(parts)) if parts else "")

    # ---- models --------------------------------------------------------------------------------------------------
    def models_section(self):
        out = ["#### models", ""]
        names = ["`%s`" % self.names[m] for m in self.models]
        out += wrap("We tested %s on our HPC cluster: %s." % (plural(len(names), "open-weight model"),
                                                              join_and(names)))
        for m in self.models:
            runs = [rid for rid in self.run_ids if self.run_model(rid) == m]
            per = []
            for ph in ["1"] + PHASES + ["5"]:
                n = sum(1 for rid in runs if self.run_phase(rid) == ph)
                if n:
                    per.append("Phase %s (%s): %d" % (ph, PHASE_LABEL[ph], n))
            prompts = sorted(set(prompt_of(h) for rid in runs for h in self.run_rows[rid]), key=prompt_key)
            thinks = {}
            for rid in runs:
                t = think_of(self.run_rows[rid][0].get("ML-model-used", ""))
                if t:
                    thinks[t] = thinks.get(t, 0) + 1
            hf = (self.config(runs[0]).get("model_settings") or {}).get("hf_id") or m
            extra = ["prompt%s %s" % ("s" if len(prompts) > 1 else "", ", ".join(prompts))]
            extra += ["think-more %s in %s" % (t, plural(n, "run")) for t, n in sorted(thinks.items())]
            out += [""] + wrap("%s. `%s` (Hugging Face: %s): %s -- %s; %s." % (
                self.letters[m], self.names[m], hf, plural(len(runs), "run"), ", ".join(per), "; ".join(extra)),
                lead="", rest="   ")
        out += [""] + wrap("Settings, prompts and every run: \"what we tried\" at the end.")
        return out

    # ---- data ----------------------------------------------------------------------------------------------------
    def phase2_facts(self):
        """what the Phase 2 files say: the pool (phase2_sample_order.csv), the skipped papers by reason
        (phase2_skipped.csv), and the papers with an IEEE DOI (official copy only on IEEE Xplore) in the pool, by
        venue, and in the batches"""
        pool = self.pool_rows()
        skipped = read_csv(HERE / "phase2_skipped.csv")
        why = {}
        for r in skipped:
            k = phase2_short(r.get("why skipped", "") or "?")
            why[k] = why.get(k, 0) + 1
        ieee = {}
        for r in pool:
            if norm_doi(r.get("doi")).startswith(IEEE_DOI):
                v = (r.get("venue") or "?").strip("()")
                ieee[v] = ieee.get(v, 0) + 1
        return {"pool": len(pool), "pool_ieee": sum(ieee.values()),
                "ieee_venues": sorted(ieee.items(), key=lambda x: (-x[1], x[0])),
                "skipped": len(skipped), "why": sorted(why.items(), key=lambda x: (-x[1], x[0])),
                "batch_ieee": sum(1 for r in self.titles.values()
                                  if norm_doi(r.get("doi")).startswith(IEEE_DOI) or r.get("venue") == "IEEE"),
                "saved": len(self.titles)}

    def data_section(self):
        n_yes = sum(1 for t in self.truth.values() if t == YES)
        n_no = sum(1 for t in self.truth.values() if t == NO)
        specials = self.specials
        size = to_int((self.batches.get("1") or {}).get("size")) or 1090
        out = ["#### data", ""]
        out += bullet("20-20 (Phase 1): %s the coders called relevant and %s they called not relevant: the truth "
                      "for sensitivity and specificity. Plus the %s (%s), which we flagged as papers the coders may "
                      "have missed: decided in every Phase 1 run, but scored in no metric. Seed papers %s are numbered "
                      "by the seed-set list (\"seed list\"): culling records %s are other papers."
                      % (plural(n_yes or 20, "seed paper"), plural(n_no or 20, "seed paper"),
                         plural(len(specials) or 2, "special paper"), ", ".join(specials) or "6010, 7000",
                         join_and(SEED_LIST), join_and(SEED_LIST)))
        done = [b for b in sorted(self.batches, key=num_key) if self.batches[b].get("status") == "complete"]
        open_ = [b for b in sorted(self.batches, key=num_key) if self.batches[b].get("status") != "complete"]
        state = ""
        if self.batches:
            state = " Complete: %s%s." % (
                batches_text(",".join(done)) or "none",
                "; still open: %s" % ", ".join("%s (%s of %s saved%s)" % (
                    b, format(to_int(self.batches[b].get("saved")), ","),
                    format(to_int(self.batches[b].get("size")), ","),
                    "" if any(b in bs for bs in PHASE_BATCHES.values()) else "; in no phase") for b in open_)
                if open_ else "")
        f = self.phase2_facts()
        pool = ("the %s papers both coders voted not relevant (of the %s culling records; records of the same paper "
                "joined)" % (format(f["pool"], ","), format(CULLING_RECORDS, ",")) if f["pool"]
                else "the papers both coders voted not relevant")
        skip = (" A paper without one is skipped (%s so far: %s)." % (
            format(f["skipped"], ","), ", ".join("%d %s" % (n, w) for w, n in f["why"])) if f["skipped"] else "")
        ieee = ""
        if f["saved"] and not f["batch_ieee"] and f["pool_ieee"]:
            ieee = (" IEEE Xplore refuses automated downloads, so no paper with an IEEE DOI (%s...) is in any batch: "
                    "this check says nothing about the %s such papers of the pool (%s; by venue: %s)." % (
                        IEEE_DOI, format(f["pool_ieee"], ","), pct(100.0 * f["pool_ieee"] / f["pool"]),
                        ", ".join("%s %s" % (format(n, ","), v) for v, n in f["ieee_venues"])))
        out += bullet("Phase 2 is data collection only (no model): %s, in one random order, taken in batches of %s "
                      "(10%% of %s). A paper is used only with a readable PDF from an official source (not arXiv), "
                      "its text by Docling.%s%s%s" % (pool, format(size, ","), format(CULLING_RECORDS, ","), skip,
                                                      ieee, state))
        out += bullet("1090 (Phase 3): Phase 2 batch 1, the original %s papers. Both coders voted every one not "
                      "relevant." % format(size, ","))
        b4 = PHASE_BATCHES["4"]
        planned = sum(to_int((self.batches.get(b) or {}).get("size")) or size for b in b4)
        known = [b for b in b4 if b in self.batches]
        saved = sum(to_int(self.batches[b].get("saved")) for b in known)
        note = ""
        if self.batches and not known:
            note = " This phase2_batches.csv does not list their batches yet."
        elif known and saved < planned:
            note = " %s of them are saved so far." % format(saved, ",")
        out += bullet("5450 (Phase 4): Phase 2 batches %s-%s: %d x %s = %s papers (half as many as the %s culling "
                      "records), none from batch 1; both coders voted every one not relevant.%s"
                      % (b4[0], b4[-1], len(b4), format(size, ","), format(planned, ","), format(CULLING_RECORDS, ","),
                         note))
        return out

    # ---- results: 20-20 ------------------------------------------------------------------------------------------
    def phase1_section(self, blocks):
        out = ["#### results: 20-20", ""]
        answers = self.in_order(self.phase1)
        if not answers:
            return out + ["No finished Phase 1 run%s in the records yet." % self.filter_text()]
        n_yes = max(r["TP"] + r["FN"] for c in answers for r in self.phase1[c])
        n_no = max(r["TN"] + r["FP"] for c in answers for r in self.phase1[c])
        multi = [c for c in answers if self.stats(c)["runs"] > 1]
        example = ""
        if multi:
            st = self.stats(multi[0])
            example = " (e.g. %s: %s x %d papers)" % (self.p1_cell(multi[0], "sensitivity"),
                                                       plural(st["runs"], "run"), n_yes)
        out += wrap("Sensitivity = the relevant seed papers found (of %d); specificity = the not-relevant seed papers "
                    "rejected (of %d). With several runs, a line shows the counts of all its runs added up%s, the "
                    "mean of the runs, and each run's value; run numbers in parentheses." % (n_yes, n_no, example))
        out.append("")
        sens_w = max(len(self.p1_cell(c, "sensitivity")) for c in answers)
        spec_w = max(len(self.p1_cell(c, "specificity")) for c in answers)

        def notes(m):
            lines = []
            mine = [rid for rid in self.run_ids if self.run_model(rid) == m and self.run_phase(rid) == "1"]
            for rid in mine:
                pvs = self.run_prompts(rid)
                if len(pvs) > 1:
                    lines += wrap("Run %d asked prompts %s side by side, so it counts under each: %s of this model "
                                  "in all." % (self.number[rid], join_and(pvs), plural(len(mine), "Phase 1 run")),
                                  lead="   ")
            return ([""] + lines) if lines else []
        out += self.model_lines(answers, lambda c: self.p1_line(c, sens_w, spec_w), notes)
        out += ["", "```", "SENSITIVITY: the share of the %d relevant seed papers found (each answer: the mean of its "
                "runs; one %s = 2.5%%)" % (n_yes, u"█" if blocks else "#"), ""]
        out += self.chart(answers, "sensitivity", blocks) + ["```"]
        specs = [value(r["specificity"]) for c in answers for r in self.phase1[c]]
        if specs and all(x == 100.0 for x in specs):
            out += [""] + wrap("SPECIFICITY: 100%% for every answer in every run (each run rejected all %d not-relevant "
                               "seed papers), so it has no chart." % n_no)
        else:
            out += ["", "```", "SPECIFICITY: the share of the %d not-relevant seed papers rejected (each answer: the "
                    "mean of its runs; one %s = 2.5%%)" % (n_no, u"█" if blocks else "#"), ""]
            out += self.chart(answers, "specificity", blocks) + ["```"]
        out += ["", "In short (20-20):", ""] + self.phase1_short(answers)
        return out

    def chart(self, answers, metric, blocks):
        """a bar per answer: its mean over its Phase 1 runs; a blank line between models"""
        heads = ["model", "prompt (build)" if self.several_versions else "prompt", "test"]
        tail = 2 + BAR + 2 + 6 + 2 + max(len(plural(self.stats(c)["runs"], "run")) for c in answers)
        for name in (self.lettered, self.letter):         # the model's letter only, if its name does not fit
            cells = [[name(c[1]), self.variant_short(c), c[3]] for c in answers]
            widths = [max([len(h)] + [len(x[i]) for x in cells]) for i, h in enumerate(heads)]
            if sum(widths) + 2 * (len(widths) - 1) + tail <= WIDTH:
                break

        def left(xs):
            return "  ".join(x.ljust(w) for x, w in zip(xs, widths))
        label, ticks = scale(blocks)
        lines = [" " * (len(left(heads)) + 2) + label, left(heads) + "  " + ticks]
        last = None
        for c, x in zip(answers, cells):
            if last is not None and base_model(c[1]) != last:
                lines.append("")
            last = base_model(c[1])
            st = self.stats(c)
            lines.append("%s  %s  %6s  %s" % (left(x), bar(st[metric][0], 100, blocks), pct(st[metric][0]),
                                               plural(st["runs"], "run")))
        return lines

    def rerun_moves(self, answers, metric="sensitivity"):
        """[(how much the answer's sensitivity (or metric: balanced_accuracy) moved over its runs, answer)] of the
        answers with several runs"""
        moved = []
        for c in answers:
            st = self.stats(c)
            if st["runs"] > 1 and st[metric][1] is not None:
                moved.append((st[metric][2] - st[metric][1], c))
        return moved

    def phase1_short(self, answers):
        out = []
        moved = self.rerun_moves(answers)
        top_move = max(moved, key=lambda x: x[0]) if moved else None       # a tie: the first answer in order
        means = [(self.stats(c)["sensitivity"][0], c) for c in answers]
        known = [x for x, _ in means if x is not None]
        if known:
            best = max(known)
            tops = [c for x, c in means if x == best]
            single = all(self.stats(c)["runs"] == 1 for c in tops)
            out += bullet("Highest sensitivity: %s: %s, %s.%s" % (
                "; ".join("%s, %s, %s" % (self.lettered(c[1]), self.variant(c), c[3]) for c in tops), pct(best),
                " / ".join(self.p1_runs(c).split(":")[0] for c in tops),
                " Reruns of one answer moved by up to %s points (below), so a lead from a single run may be chance."
                % pct(top_move[0]).rstrip("%") if single and top_move and top_move[0] > 0 else ""))
        specs = [value(r["specificity"]) for c in answers for r in self.phase1[c]]
        specs = [x for x in specs if x is not None]
        if specs and min(specs) == 100.0:
            out += bullet("Specificity: 100% in every run of every answer: no model called a not-relevant seed paper "
                          "relevant.")
        elif specs:
            low = min((value(r["specificity"]), c) for c in answers for r in self.phase1[c]
                      if value(r["specificity"]) is not None)
            out += bullet("Specificity: from %s (lowest run: %s, %s, %s) to %s." % (
                pct(low[0]), self.lettered(low[1][1]), self.variant(low[1]), low[1][3], pct(max(specs))))
        few = self.few_vs_zero(answers)
        if few:
            out += bullet("Few-shot against zero-shot (the same model, prompt version and think-more): %s." % few)
        # prompt versions side by side: the runs that asked several
        for rid in self.run_ids:
            pvs = self.run_prompts(rid)
            if self.run_phase(rid) != "1" or len(pvs) < 2:
                continue
            parts, gaps = [], []
            for test in TESTS:
                vals = [(prompt_of(h), value(h.get("sensitivity"))) for h in self.run_rows[rid] if h.get("test") == test]
                vals = sorted([v for v in vals if v[1] is not None], key=lambda v: prompt_key(v[0]))
                if vals:
                    parts.append("%s %s" % (test, ", ".join("%s %s" % (p, pct(x)) for p, x in vals)))
                    gaps.append(max(x for _, x in vals) - min(x for _, x in vals))
            if not parts:
                continue
            gap = max(gaps)
            out += bullet("Prompt versions side by side (run %d, %s): %s. They differ by up to %s points within this "
                          "run%s." % (self.number[rid], self.lettered(self.run_model(rid)), "; ".join(parts),
                                      pct(gap).rstrip("%"),
                                      "; reruns of one answer moved by up to %s, so a difference this size may be "
                                      "chance" % pct(top_move[0]).rstrip("%") if top_move and gap <= top_move[0]
                                      else ""))
        # think-more against the same answer without it
        seen = []
        for c in answers:
            think = think_of(c[1])
            if not think or (c[0], c[1], c[2]) in seen:
                continue
            seen.append((c[0], c[1], c[2]))
            parts = []
            for test in TESTS:
                with_, without = self.stats(c[:3] + (test,)), self.stats((c[0], base_model(c[1]), c[2], test))
                if with_:
                    parts.append("%s %s%s" % (test, pct(with_["sensitivity"][0]), " (without: %s, %s)" % (
                        pct(without["sensitivity"][0]), plural(without["runs"], "run")) if without else ""))
            rids = sorted(set(r["run_id"] for t in TESTS for r in self.phase1.get(c[:3] + (t,), [])),
                          key=lambda r: self.number[r])
            got = [g for g in (self.nudges(rid, to_int(think)) for rid in rids) if g]
            short_of = ""
            if got and sum(g["under"] for g in got):
                short_of = (" %d of its %d decisions still ended under %s tokens of thinking and answer, so this "
                            "measures the nudge, not %s tokens of thinking." % (
                                sum(g["under"] for g in got), sum(g["n"] for g in got), format(to_int(think), ","),
                                format(to_int(think), ",")))
            out += bullet("Think-more %s (%s, prompt %s, %s): %s.%s" % (
                think, self.lettered(c[1]), c[2], runs_text([self.number[r] for r in rids]), "; ".join(parts),
                short_of))
        # how much a rerun moves
        temps = sorted(set(str(((s or {}).get("sampling") or {}).get("temperature"))
                           for rid in self.run_ids for s in (self.config(rid).get("settings") or {}).values()
                           if isinstance(s, dict) and (s.get("sampling") or {}).get("temperature") is not None))
        if top_move:
            gap, c = top_move
            st = self.stats(c)
            out += bullet("Run again, the same answer moved by up to %s points of sensitivity (%s, %s, %s: %s to %s "
                          "over %d runs). Each paper gets the same sampling seed in every run, but vLLM's batched GPU "
                          "arithmetic is not bit-for-bit repeatable, and the models sample their replies%s, so a tiny "
                          "difference can change a reply: a gap this size between two single runs may be chance." % (
                              pct(gap).rstrip("%"), self.lettered(c[1]), self.variant(c), c[3],
                              pct(st["sensitivity"][1]), pct(st["sensitivity"][2]), st["runs"],
                              " (temperature %s)" % " / ".join(temps) if temps else ""))
        # the relevant seed papers missed
        missed = []
        for paper, by in self.seed.items():
            if self.truth.get(paper) != YES:
                continue
            said = [x for c in by for x, _ in by[c]]
            missed.append((sum(1 for x in said if x != YES), len(said), paper))
        if missed:
            never = sorted((p for k, n, p in missed if k == n and n), key=num_key)
            some = sorted(((k, n, p) for k, n, p in missed if 0 < k < n), key=lambda x: (-x[0], num_key(x[2])))
            found = [p for k, n, p in missed if k == 0]
            n_dec = max(n for _, n, _ in missed)
            parts = []
            if never:
                parts.append("never found: %s" % ", ".join(seed_no(p) for p in never))
            if some:
                parts.append("missed in some decisions (times missed, of %d): %s" % (n_dec, ", ".join(
                    "%s (%d%s)" % (seed_no(p), k, "" if n == n_dec else " of %d" % n) for k, n, p in some)))
            parts.append("found in every decision: %d of the %d" % (len(found), len(missed)))
            pick = (some[0][2] if some else never[0] if never else "")
            out += bullet("The relevant seed papers, over all answers and runs (%s per paper): %s.%s" % (
                plural(n_dec, "decision"), "; ".join(parts),
                " What the models wrote about one: %s (its wrong decisions; add %s for every decision)." % (
                    code("python3 yes_papers.py --paper %s" % pick), code("--all-answers")) if pick else ""))
        bad = sum(r["invalid"] for c in answers for r in self.phase1[c])
        out += bullet("Replies that could not be read (20-20 runs): %s." % (
            "none" if not bad else "%d (each counted as wrong)" % bad))
        return out

    # ---- the special papers --------------------------------------------------------------------------------------
    def verdict(self, decisions, paper):
        """one model's decisions of a paper in one test: [(c, output, run_id)] -> 'yes (1 of 1)' / 'yes (6 of 6)' /
        '5 of 6 yes -- v1: yes in 2 of 3 runs (runs 3, 4: yes; run 11*: no); v2: yes; ...' (* a forced decision)"""
        rows = [(c, x, rid, self.is_forced(c, rid, paper)) for c, x, rid in decisions]
        read = [x for _, x, _, _ in rows if x in (YES, NO)]
        bad = [(c, rid) for c, x, rid, _ in rows if x not in (YES, NO)]
        bad_note = ("; %d unreadable: %s" % (len(bad), ", ".join("%s run %d" % (self.variant_short(c),
                                                                                self.number[rid]) for c, rid in bad))
                    if bad else "")
        if not read:
            return "unreadable (%d)" % len(bad)
        if len(set(read)) == 1 and not any(f for _, _, _, f in rows):
            return "%s (%d of %d%s)" % (short(read[0]), len(read), len(read),
                                        " readable" + bad_note if bad else "")
        variants = []
        for c, _, _, _ in rows:
            if c not in variants:
                variants.append(c)

        def by_run(xs):
            """'runs 3, 4: yes; run 11*: no'"""
            groups = []
            for x, rid, f in xs:
                for g in groups:
                    if g[0] == x:
                        g[1].append("%d%s" % (self.number[rid], FORCED if f else ""))
                        break
                else:
                    groups.append((x, ["%d%s" % (self.number[rid], FORCED if f else "")]))
            return "; ".join("%s %s: %s" % ("run" if len(ns) == 1 else "runs", ", ".join(ns), short(x))
                             for x, ns in groups)
        text = "%d of %d yes%s" % (read.count(YES), len(read), " (readable%s)" % bad_note if bad else "")
        if len(variants) > 1:
            parts = []
            for c in variants:
                xs = [(x, rid, f) for cc, x, rid, f in rows if cc == c]
                ys = [x for x, _, _ in xs if x in (YES, NO)]
                if len(xs) == 1:
                    parts.append("%s: %s%s" % (self.variant_short(c), short(xs[0][0]), FORCED if xs[0][2] else ""))
                elif len(set(ys)) == 1 and len(ys) == len(xs) and not any(f for _, _, f in xs):
                    parts.append("%s: %s (%d runs)" % (self.variant_short(c), short(ys[0]), len(xs)))
                else:
                    parts.append("%s: yes in %d of %d runs (%s)" % (self.variant_short(c), ys.count(YES), len(xs),
                                                                     by_run(xs)))
            text += " -- " + "; ".join(parts)
        else:
            text += " (%s)" % by_run([(x, rid, f) for _, x, rid, f in rows])
        return text

    def special_section(self):
        papers = self.specials
        out = ["#### the %s" % plural(len(papers) or 2, "special paper"), ""]
        if not papers:
            return out + ["No finished Phase 1 run decided a special paper yet."]
        out += wrap("Both coders voted them not relevant, but we flagged them as papers the coders may have missed. "
                    "So every Phase 1 run decides them too, next to the 40 seed papers; they count in no metric. Below: "
                    "per test and model, yes or no and out of how many decisions (its runs and prompt versions "
                    "together): \"yes (6 of 6)\" = all 6 said yes; \"5 of 6 yes\" lists each prompt version's runs. "
                    "%s = a forced decision: the reply after the thinking was not one of the two phrases (or the "
                    "thinking ran out of room), so the answer was decoded once more, held to the two phrases; the "
                    "conclusion counts it apart and says why. What each model wrote about them: special_papers.txt."
                    % FORCED)
        for p in papers:
            info = self.titles.get(p, {})
            about = self.paper_info(p)              # the manifest row, else the pool's (title, venue, year)
            title = about.get("title", "")
            batch = info.get("batch", "")
            phase = [ph for ph in PHASES if batch in PHASE_BATCHES[ph]]
            out += [""] + wrap("%s (%s)" % (p, short_title(title)) if title else p)
            where = " ".join(x for x in (about.get("venue", ""), about.get("year", "")) if x)
            if title:
                out += wrap("%s%s" % (title, " -- " + where if where else ""), lead="   ")
            if info:
                out += wrap("In Phase 2 batch %s, %s" % (
                    batch or "?", "so Phase %s decides it too (from %s/%s.pdf)." % (phase[0], PDF_DIR, p) if phase
                    else "which no Phase 3 or 4 run covers: only the Phase 1 runs decide it."), lead="   ")
            elif self.skipped_row(p):
                out += wrap("Skipped in Phase 2 (%s), so only the Phase 1 runs decide it." % phase2_short(
                    self.skipped_row(p).get("why skipped", "") or "?"), lead="   ")
            elif about:
                held = sorted(set(r.get("batch", "") for r in self.titles.values() if r.get("batch")), key=num_key)
                out += wrap("Not in phase2_manifest.csv here (%s), so its Phase 2 batch is not known here: a Phase 4 "
                            "run may decide it too." % ("it holds %s" % batches_text(",".join(held)) if held
                                                        else "no phase2_manifest.csv here"), lead="   ")
            else:
                out += wrap("Not in phase2_manifest.csv or phase2_sample_order.csv here, so its title and Phase 2 batch "
                            "are not known here.", lead="   ")
            if p in self.special:
                out += self.decisions_by_test(self.special[p], p)
                out += [""] + self.conclusion(self.special[p], p, "   Conclusion: ")
            else:
                out += ["", "   Phase 1: no finished run%s decided it." % self.filter_text()]
            for ph in phase:
                if p in self.dec[ph]:
                    out += ["", "   Phase %s (%s):" % (ph, PHASE_LABEL[ph])] + self.decisions_by_test(self.dec[ph][p], p)
                    out += [""] + self.conclusion(self.dec[ph][p], p, "   In Phase %s: " % ph)
                else:
                    out += [""] + wrap("Phase %s (%s): not decided yet (no finished Phase %s run%s of batch %s)."
                                       % (ph, PHASE_LABEL[ph], ph, self.filter_text(), batch), lead="   ")
        return out

    def decisions_by_test(self, by, paper):
        """per test (few-shot first, as in the user's notes), per model: its verdict; a model whose decisions here all
        come from one setting other than prompt v1 says which"""
        out = []
        for test in sorted(set(c[3] for c in by), key=lambda t: (-TESTS.index(t) if t in TESTS else 1, t)):
            out += ["", "   %s" % test]
            for m in self.models:
                mine = self.in_order([c for c in by if c[3] == test and base_model(c[1]) == m])
                decisions = [(c, x, rid) for c in mine for x, rid in by[c]]
                if not decisions:
                    continue
                kinds = set(c[:3] for c in mine)
                name = self.lettered(m)
                if len(kinds) == 1 and not self.plain_variant(mine[0]):
                    name += " (%s)" % self.variant(mine[0])
                out += wrap("%s: %s" % (name, self.verdict(decisions, paper)), lead="   - ", rest="     ")
        return out

    def judge(self, by, paper):
        """the decisions of one paper in one phase, taken together: per model its yes and readable decisions (forced
        ones set apart), per test which models said yes in most of theirs, the word for the paper"""
        rows = [(c, x, rid, self.is_forced(c, rid, paper)) for c in by for x, rid in by[c]]
        read = [(c, x, rid) for c, x, rid, f in rows if x in (YES, NO) and not f]
        forced = [(c, x, rid) for c, x, rid, f in rows if f and x in (YES, NO)]
        bad = [(c, x, rid) for c, x, rid, _ in rows if x not in (YES, NO)]
        models = []
        for m in self.models:
            xs = [x for c, x, _ in read if base_model(c[1]) == m]
            if xs:
                k = xs.count(YES)
                models.append((m, k, len(xs), "always yes" if k == len(xs) else "always no" if k == 0 else "mixed"))
        tests = []
        for test in TESTS[::-1]:                                 # few-shot first, as listed above
            per = []
            for m in self.models:
                xs = [x for c, x, _ in read if base_model(c[1]) == m and c[3] == test]
                if xs:
                    per.append((m, 2 * xs.count(YES) - len(xs)))
            if per:
                tests.append((test, [m for m, s in per if s > 0], len(per)))
        if not models:
            word = "none"
        elif all(kind == "always yes" for _, _, _, kind in models):
            word = "yes"
        elif all(kind == "always no" for _, _, _, kind in models):
            word = "no"
        elif all(2 * k > n for _, k, n, _ in models):
            word = "mostly yes"
        elif all(2 * k < n for _, k, n, _ in models):
            word = "mostly no"
        else:
            word = "split"
        return {"word": word, "models": models, "tests": tests, "read": read, "forced": forced, "bad": bad}

    def conclusion(self, by, paper, lead):
        """the word (yes / no / mostly yes / mostly no / split), then each model (always yes / always no / mixed, with
        its count), the tests by model, all decisions together, and the forced and unreadable ones set apart"""
        j = self.judge(by, paper)
        rest = " " * 3
        if j["word"] == "none":
            return wrap("none: no decision could be counted (%s unreadable, %d forced)." % (
                len(j["bad"]), len(j["forced"])), lead=lead, rest=rest)
        forced = j["forced"]
        aside = ((", the forced one aside" if len(forced) == 1 else ", the %d forced ones aside" % len(forced))
                 if forced else "")
        head = {"yes": "yes: every model said yes in every decision%s" % aside,
                "no": "no: no model said yes in any decision%s" % aside,
                "mostly yes": "mostly yes: every model said yes in most of its decisions%s" % aside,
                "mostly no": "mostly no: every model said no in most of its decisions%s" % aside,
                "split": "split: the models disagree%s" % aside}[j["word"]]
        order = {"always yes": 0, "always no": 1, "mixed": 2}
        models = sorted(j["models"], key=lambda x: (order[x[3]], self.models.index(x[0])))

        def plus(m, only=False):
            """'plus 1 forced no (run 11*)' of model m's forced decisions"""
            fm = [(x, rid) for c, x, rid in forced if base_model(c[1]) == m]
            if not fm:
                return ""
            if len(fm) == 1:
                return "%s1 forced %s (run %d%s)" % ("" if only else ", plus ", short(fm[0][0]),
                                                     self.number[fm[0][1]], FORCED)
            return "%s%d forced: %s" % ("" if only else ", plus ", len(fm), ", ".join(
                "%s (run %d%s)" % (short(x), self.number[rid], FORCED) for x, rid in fm))
        parts = ["%s: %s (%d of %d%s)%s" % (self.lettered(m), kind, n - k if kind == "always no" else k, n,
                                            " yes" if kind == "mixed" else "", plus(m)) for m, k, n, kind in models]
        parts += ["%s: only %s" % (self.lettered(m), plus(m, True)) for m in self.models
                  if m not in [x[0] for x in models] and any(base_model(c[1]) == m for c, _, _ in forced)]
        tests = "; ".join("%s %d of %d model%s said yes%s" % (
            t, len(yes), n, "" if n == 1 else "s", " (%s)" % ", ".join(self.letter(m) for m in yes)
            if yes and len(yes) < n else "") for t, yes, n in j["tests"])
        # every readable decision, the forced ones too
        every = [(c, x, False) for c, x, _ in j["read"]] + [(c, x, True) for c, x, _ in forced]
        total = len(every)
        mine = {}
        for c, _, _ in every:
            mine[base_model(c[1])] = mine.get(base_model(c[1]), 0) + 1
        big = max(mine.items(), key=lambda x: x[1]) if mine else None

        def count(word):
            k = sum(1 for _, x, _ in every if x == word)
            f = sum(1 for _, x, g in every if x == word and g)
            return "%d %s%s" % (k, short(word), "" if not f else " (forced)" if f == k == 1 else " (all forced)"
                                if f == k else " (%d of them forced)" % f)
        together = "All %d decisions: %s, %s%s." % (
            total, count(YES), count(NO), "; %d of the %d are %s's" % (big[1], total, self.letter(big[0]))
            if big and len(mine) > 1 and 2 * big[1] > total else "")
        apart_text = "".join(" The forced %s (%s, %s, %s, run %d%s): %s, so its answer was decoded once more, held to "
                             "the two phrases; what it wrote: special_papers.txt." % (
                                 short(x), self.letter(c[1]), self.variant(c), c[3], self.number[rid], FORCED,
                                 self.forced_why(c, rid, paper)) for c, x, rid in forced)
        if j["bad"]:
            apart_text += " Not counted: %s (%s)." % (
                plural(len(j["bad"]), "unreadable reply", "unreadable replies"), "; ".join(
                    "%s, %s, %s, run %d" % (self.letter(c[1]), self.variant(c), c[3], self.number[rid])
                    for c, _, rid in j["bad"]))
        return wrap("%s. %s. By test: %s. %s%s" % (head, "; ".join(parts), tests, together, apart_text), lead=lead,
                    rest=rest)

    def conclusion_short(self, by, paper):
        """'yes (15 of 16 decisions, every model; the 1 no was forced)' / 'split (always yes: B; mixed: A; ...)'"""
        j = self.judge(by, paper)
        if j["word"] == "none":
            return "none (no decision could be counted)"
        apart = "; %s set apart" % ", ".join("1 forced %s" % short(x) for _, x, _ in j["forced"]) if j["forced"] else ""
        if j["word"] in ("yes", "no"):
            want = YES if j["word"] == "yes" else NO
            every = [x for _, x, _ in j["read"]] + [x for _, x, _ in j["forced"]]
            against = [x for _, x, _ in j["forced"] if x != want]       # all forced: every unforced one agrees
            return "%s (%d of %d decisions, every model%s)" % (
                j["word"], every.count(want), len(every), "" if not against else "; the %s forced" % (
                    "1 %s was" % short(against[0]) if len(against) == 1 else "%d %s were" % (len(against),
                                                                                            short(against[0]))))
        kinds = {}
        for m, _, _, kind in j["models"]:
            kinds.setdefault(kind, []).append(self.letter(m))
        return "%s (%s%s)" % (j["word"], "; ".join("%s: %s" % (k, ", ".join(kinds[k]))
                                                   for k in ("always yes", "always no", "mixed") if k in kinds), apart)

    # ---- results: 1090 and 5450 ----------------------------------------------------------------------------------
    def ranked(self, ph):
        """the papers of this phase that at least one answer called relevant (in any run), ranked"""
        if ph in self._ranked:
            return self._ranked[ph]
        rows = []
        answers = self.answers_of(ph)
        show_prompt = len(set(c[2] for c in answers)) > 1
        for paper, by in self.dec[ph].items():
            yes = self.in_order([c for c in by if any(x == YES for x, _ in by[c])])
            if not yes:
                continue
            decided = [c for c in by if any(x in (YES, NO) for x, _ in by[c])]
            bad = self.in_order([c for c in by if any(x not in (YES, NO) for x, _ in by[c])])
            models_yes = set(base_model(c[1]) for c in yes)
            info = self.titles.get(paper, {})
            said = [x for c in by for x, _ in by[c]]
            row = {"phase": ph, "paper number": paper, "models_yes": len(models_yes),
                   "models_decided": len(set(base_model(c[1]) for c in decided)), "answers_yes": len(yes),
                   "answers": len(decided), "yes_decisions": said.count(YES),
                   "decisions": sum(1 for x in said if x in (YES, NO)), "yes": yes, "by": by,
                   "no": self.in_order([c for c in decided if c not in yes]), "bad": bad,
                   "said_yes": "; ".join("%s: %s [%s]" % (self.label(c), cell([x for x, _ in by[c]]), self.p1(c))
                                         for c in yes),
                   "said_no": ", ".join(self.answer_name(c, show_prompt) for c in self.in_order(
                       [c for c in decided if c not in yes])),
                   "unreadable": "; ".join("%s: %s" % (self.label(c), ", ".join(short(x) for x, _ in by[c]))
                                           for c in bad),
                   "forced": "; ".join("%s: run %d" % (self.label(c), self.number[rid]) for c in by
                                       for _, rid in by[c] if self.is_forced(c, rid, paper)),
                   "yes_runs": ", ".join(sorted(set(rid for c in yes for x, rid in by[c] if x == YES))),
                   "batch": info.get("batch", ""), "title": info.get("title", ""), "venue": info.get("venue", ""),
                   "year": info.get("year", ""), "doi": info.get("doi", ""), "pdf": "%s/%s.pdf" % (PDF_DIR, paper)}
            for c in answers:
                row[self.label(c)] = cell([x for x, _ in by.get(c, [])]) if c in by else ""
            rows.append(row)
        rows.sort(key=lambda r: (-r["models_yes"], -r["answers_yes"], -r["yes_decisions"], num_key(r["paper number"])))
        for i, r in enumerate(rows, 1):
            r["rank"] = i
        self._ranked[ph] = rows
        return rows

    def decided_papers(self, ph):
        """the papers of this phase that at least one answer decided yes or no"""
        return sum(1 for by in self.dec[ph].values() if any(x in (YES, NO) for c in by for x, _ in by[c]))

    def phase_line(self, c, ph):
        """one answer's line in results: 1090 / 5450: what it called relevant, its specificity, its runs"""
        runs = self.runs[(c, ph)]
        good, missing = [], []
        for rid in runs:
            if (rid, c) in self.incomplete:
                missing.append(rid)
                continue
            h = self.row[(rid, c)]
            d = self.per_run.get((rid, c), {"yes": [], "bad": [], "n": 0})
            good.append({"rid": rid, "n": self.number[rid], "yes": d["yes"], "bad": len(d["bad"]),
                         "papers": to_int(h.get("papers")) or d["n"], "batch": h.get("batch", ""),
                         "spec": value(h.get("specificity")), "tn": to_int(h.get("TN")), "fp": to_int(h.get("FP"))})
        gone = ("; decisions missing for %s (Check at the top)" % runs_text([self.number[r] for r in missing])
                if missing else "")
        if not good:
            return "%s | no counted decisions%s" % (pad(c[3], 9), gone)
        bad = sum(x["bad"] for x in good)
        unread = " | %s" % plural(bad, "unreadable reply", "unreadable replies") if bad else ""
        groups = []
        for x in good:
            for g in groups:
                if (g[0]["batch"], g[0]["papers"]) == (x["batch"], x["papers"]):
                    g.append(x)
                    break
            else:
                groups.append([x])

        def spec(g):
            tn, fp = sum(x["tn"] for x in g), sum(x["fp"] for x in g)
            return share(tn, tn + fp, spread([x["spec"] for x in g])[0])

        def mark_p(p, g):
            """the paper, with * when one of these runs' yes on it was forced"""
            return p + (FORCED if any(self.is_forced(c, x["rid"], p) for x in g if p in x["yes"]) else "")

        def papers(g):
            """'6112' / '5880, 6112 in both; 6485 in run 5 only' (when few; * a forced yes)"""
            union = sorted(set(p for x in g for p in x["yes"]), key=num_key)
            if not union or len(union) > LIST_PAPERS:
                return ""
            if len(g) == 1:
                return ": " + ", ".join(mark_p(p, g) for p in union)
            parts, done = [], []
            for p in union:
                who = tuple(x["n"] for x in g if p in x["yes"])
                if who in done:
                    continue
                done.append(who)
                ps = [mark_p(q, g) for q in union if tuple(x["n"] for x in g if q in x["yes"]) == who]
                parts.append("%s in %s" % (", ".join(ps), ("both" if len(g) == 2 else "all %d" % len(g))
                                           if len(who) == len(g) else runs_text(who) + " only"))
            return ": " + "; ".join(parts)
        nums = "(%s %s)" % ("run" if len(good) == 1 else "runs", ", ".join(str(x["n"]) for x in good))
        if len(groups) == 1:
            g = groups[0]
            ks = [len(x["yes"]) for x in g]
            many = len(g) > 1
            said = ("%d of %s relevant%s" % (ks[0], format(g[0]["papers"], ","), " in each" if many else "")
                    if len(set(ks)) == 1 else "%s of %s relevant" % (join_and(str(k) for k in ks),
                                                                      format(g[0]["papers"], ",")))
            where = "" if ph == "3" and batches_text(g[0]["batch"]) in ("", "batch 1") else " (%s)" % batches_text(
                g[0]["batch"])
            return "%s | called %s%s%s | specificity %s | %s %s%s%s" % (
                pad(c[3], 9), said, where, papers(g), spec(g), plural(len(g), "run"), nums, unread, gone)
        parts = []
        for g in groups:
            ks = [len(x["yes"]) for x in g]
            parts.append("%s of %s (%s, %s; specificity %s)%s" % (
                join_and(str(k) for k in ks), format(g[0]["papers"], ","), batches_text(g[0]["batch"]) or "?",
                runs_text([x["n"] for x in g]), spec(g), papers(g)))
        disjoint = len(set(b for g in groups for b in g[0]["batch"].split(","))) == sum(
            len(g[0]["batch"].split(",")) for g in groups)
        total = sum(len(x["yes"]) for g in groups for x in g[:1]) if all(len(g) == 1 for g in groups) else None
        return "%s | called %s | %s %s on different %s%s%s%s" % (
            pad(c[3], 9), "; ".join(parts), plural(len(good), "run"), nums,
            "batches" if disjoint else "sets of papers",
            "; %d of %s in all" % (total, format(sum(g[0]["papers"] for g in groups), ","))
            if disjoint and total is not None else "", unread, gone)

    def phase_section(self, ph, top=0, min_models=1):
        label = PHASE_LABEL[ph]
        out = ["#### results: %s" % label, ""]
        answers = self.answers_of(ph)
        if ph != PHASES[0]:
            out += wrap("Phase %s = %s. Read it like results: %s above." % (ph, PHASE_NAMES[ph],
                                                                            PHASE_LABEL[PHASES[0]]))
        else:
            out += wrap("Phase %s = %s. Both coders voted every paper not relevant, so sensitivity cannot be measured "
                        "here: there is no relevant paper to find (run_history.csv: n/a). What counts is how many "
                        "papers a model called relevant: each one a paper the coders may have missed or a false alarm "
                        "of the model. The papers to read are only the rule's (at the top); this section shows every "
                        "answer, for the record. Specificity takes the coders' votes as the truth: "
                        "the papers rejected of those decided (the counts of all runs added up, then the mean of the "
                        "runs). Each line names the papers when there are at most %d; all of them are listed below."
                        % (ph, PHASE_NAMES[ph], LIST_PAPERS))
        if not answers:
            return out + ["", "Not run yet: no finished Phase %s run%s in the records." % (ph, self.filter_text())]
        out.append("")
        out += self.model_lines(answers, lambda c: self.phase_line(c, ph))
        rows = self.ranked(ph)
        decided = self.decided_papers(ph)
        out += [""] + wrap("%s decided; %s called relevant by at least one model, sorted by how many models said yes "
                           "(then answers, then yes decisions):" % (plural(decided, "paper"),
                                                                    plural(len(rows), "paper")))
        pick = [r for r in rows if r["models_yes"] >= min_models]
        if min_models > 1:
            out += ["(only the %s that at least %s called relevant%s)" % (
                plural(len(pick), "paper"), plural(min_models, "model"),
                ": the first %d here" % top if top and len(pick) > top else "")]
        shown = pick[:top] if top else pick
        show_prompt = len(set(c[2] for c in answers)) > 1
        for r in shown:
            names = []
            for c in r["yes"]:
                xs = [x for x, _ in r["by"][c]]
                name = self.answer_name(c, show_prompt)
                if len(xs) > 1:
                    name += " (%s)" % ("%d runs" % len(xs) if xs.count(YES) == len(xs)
                                       else "%d of %d runs" % (xs.count(YES), len(xs)))
                if any(self.is_forced(c, rid, r["paper number"]) for x, rid in r["by"][c] if x == YES):
                    name += FORCED
                names.append(name)
            num = "%d. " % r["rank"]
            sub = " " * len(num) + "- "
            out += [""] + wrap("%s%s (%s)" % (num, r["paper number"], ", ".join(names)), rest=" " * len(num))
            where = " ".join(x for x in (r["venue"], r["year"]) if x)
            out += wrap("%s%s -- %s" % (r["title"] or "(title not in phase2_manifest.csv)",
                                        " -- " + where if where else "", r["pdf"]), lead=sub, rest=" " * len(sub))
            out += wrap("%d of %s, %d of %s said yes%s%s" % (
                r["models_yes"], plural(r["models_decided"], "model"), r["answers_yes"],
                plural(r["answers"], "answer"), "; said no: %s" % ", ".join(
                    self.answer_name(c, show_prompt) for c in r["no"]) if r["no"] else "",
                "; unreadable: %s" % ", ".join(self.answer_name(c, show_prompt) for c in r["bad"])
                if r["bad"] else ""), lead=sub, rest=" " * len(sub))
        if len(shown) < len(pick):
            out += ["", "... and %d more: all of them in yes_papers.txt (here: --top 0)" % (len(pick) - len(shown))]
        if not rows:
            out += ["", "(none)"]
        return out

    # ---- what we tried -------------------------------------------------------------------------------------------
    def arm_settings(self, run_id):
        """the settings of each test of a run: [(prompt version, test, settings)]"""
        out = []
        for arm, s in (self.config(run_id).get("settings") or {}).items():
            if isinstance(s, dict):
                pv = s.get("prompt_version") or PROMPT_DEFAULT
                if not self.prompt or pv == self.prompt:
                    out.append((pv, s.get("test") or arm, s))
        return out

    def gpu_names(self):
        """the GPUs the job logs name ('[GPU] 4 GPU(s): NVIDIA H100 80GB HBM3, ...'), else the one the jobs ask for"""
        names = set()
        for path in sorted(self.runs_dir.glob("logs/*.log")):
            try:
                with open(str(path), "rb") as f:
                    head = f.read(400000).decode("utf-8", "replace")
            except OSError:
                continue
            i = head.find("[GPU] ")
            if i >= 0:
                line = head[i:].split("\n", 1)[0]
                if "): " in line:
                    names.update(x.strip() for x in line.split("): ", 1)[1].split(",") if x.strip())
        return join_and(sorted(names)) if names else "%s (the jobs ask for gpu:h100)" % GPU_NAME

    def tried_section(self):
        out = ["#### what we tried", ""]
        out += wrap("The settings below come from the runs' own records (run_history.csv and each run's "
                    "run_config.json and job log), so they show what actually ran; how a decision is made comes from "
                    "relevance_qwen.py.")
        out += ["", "##### the models", ""]
        at_once = sorted(set(str(self.config(r).get("concurrency")) for r in self.run_ids
                             if self.config(r).get("concurrency")), key=num_key)
        out += wrap("All open-weight, from Hugging Face, run with vLLM on %s GPUs of our HPC cluster. Each request "
                    "holds one paper (never several)%s; a think-more decision continues over up to 7 requests, and a "
                    "forced answer adds one." % (self.gpu_names(), ", up to %s requests at a time" % " / ".join(at_once)
                                                 if at_once else ""))
        for m in self.models:
            runs = [rid for rid in self.run_ids if self.run_model(rid) == m]
            plain = [rid for rid in runs if not think_of(self.run_rows[rid][0].get("ML-model-used", ""))] or runs
            cfg = self.config(plain[0])
            ms = cfg.get("model_settings") or {}
            commit = (cfg.get("model_revision") or ms.get("revision") or "")[:12]
            out += [""] + wrap("%s. %s (Hugging Face: %s%s%s)" % (
                self.letters[m], self.names[m], ms.get("hf_id") or m, ", files at commit %s" % commit if commit else "",
                "; not pinned by its preset: the copy in the cluster's Hugging Face cache"
                if commit and not ms.get("revision") else ""))
            about = ms.get("about") or ""
            for cut_at in ABOUT_CUTS:               # the preset's notes on running it, not on the model
                if cut_at in about:
                    about = about[:about.index(cut_at)]
            if about.strip():
                out += wrap("what it is: " + about.strip().rstrip(";,."), lead="   - ", rest="     ")
            if any(self.config(r) for r in runs):
                out += wrap("how it ran: " + self.how_it_ran(runs), lead="   - ", rest="     ")
            else:
                out += ["   - how it ran: (no run_config.json of its runs could be read)"]
        out += ["", "##### the prompt versions", ""] + self.prompts_lines()
        out += ["", "##### zero-shot and few-shot", ""] + self.tests_lines()
        out += ["", "##### think-more", ""] + self.think_lines()
        out += ["", "##### the data sets", ""] + self.data_lines()
        out += ["", "##### the same in every run", ""] + self.same_lines()
        out += ["", "##### every run (oldest first)", ""] + self.every_run_list()
        return out

    def values(self, runs, get):
        """the values get(run_id) takes over these runs: 'x' when one, else 'x (runs 1, 2); y (run 3)'"""
        seen = []
        for rid in runs:
            v = get(rid)
            v = "-" if v in (None, "", {}, []) else str(v)
            for item in seen:
                if item[0] == v:
                    item[1].append(self.number[rid])
                    break
            else:
                seen.append((v, [self.number[rid]]))
        if len(seen) == 1:
            return seen[0][0]
        return "; ".join("%s (%s)" % (v, runs_text(ns)) for v, ns in seen)

    def first_arm(self, rid):
        arms = self.arm_settings(rid)
        return arms[0][2] if arms else {}

    def template_added(self, rid):
        """what the model's chat template puts before the system prompt (from the run's prompt_example_zero-shot.txt
        or few-shot): (the text sent, special tokens kept; the words; True if a message of its own), or None"""
        for pv, test, s in self.arm_settings(rid):
            sp = s.get("system_prompt") or ""
            name = "prompt_example_%s%s.txt" % (test, "" if pv == PROMPT_DEFAULT else "_" + pv)
            path = self.run_file(rid, name)
            if not sp or path is None:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, ValueError):
                continue
            i = text.find(sp)
            if i < 0:
                continue
            raw = text[:i]
            words = strip_tokens(raw)
            j = raw.find(words.split()[-1]) + len(words.split()[-1]) if words else -1
            own = bool(words) and ("<|" in raw[j:] or u"<｜" in raw[j:])
            return raw, words, own
        return None

    def how_it_ran(self, runs):
        def gpus(rid):
            d = self.config(rid)
            if not d.get("tp"):
                return None
            nodes = d.get("nodes") or 1
            extra = (self.first_arm(rid).get("engine_extra") or {})
            pp = extra.get("pipeline_parallel_size") or 1
            layout = (" (tensor parallel %d per node x pipeline parallel %d across nodes)" % (d["tp"] // pp, pp)
                      if isinstance(pp, int) and pp > 1 and isinstance(d["tp"], int) else "")
            return "%s GPU%s on %s node%s%s" % (d["tp"], "" if d["tp"] == 1 else "s", nodes, "" if nodes == 1 else "s",
                                               layout)

        def engine(rid):
            extra = self.first_arm(rid).get("engine_extra") or {}
            parts = ["prefix caching %s" % ("on" if extra.get("enable_prefix_caching", True) else "off")]
            if (extra.get("engram_config") or {}).get("cpu_offload"):
                parts.append("Engram tables in CPU RAM")
            return ", ".join(parts)

        def thinking(rid):
            s = self.first_arm(rid)
            kw = dict(s.get("chat_template_kwargs") or {})
            on = kw.pop("enable_thinking", s.get("thinking"))
            kw.pop("preserve_thinking", None)
            if on is None:
                return None
            added = self.template_added(rid)
            where = ""
            if added and added[1]:
                where = ": the chat template adds \"%s\" %s" % (
                    added[1], "as a system message of its own, before the system prompt" if added[2]
                    else "at the start of the system prompt")
            return "on%s%s, at most %s thinking tokens" % (
                " (%s)" % compact(kw) if kw else "", where, format(s["think_max_tokens"], ",")
                if isinstance(s.get("think_max_tokens"), int) else "?") if on else "off"
        parts = [("", self.values(runs, gpus)),
                 ("", self.values(runs, engine)),
                 ("vLLM ", self.values(runs, lambda r: self.config(r).get("vllm"))),
                 ("context ", self.values(runs, lambda r: format(self.first_arm(r)["max_model_len"], ",") + " tokens"
                                          if isinstance(self.first_arm(r).get("max_model_len"), int) else None)),
                 ("thinking ", self.values(runs, thinking)),
                 ("sampling: ", self.values(runs, lambda r: compact(self.first_arm(r).get("sampling")))),
                 ("sampling seed: one per paper, from ", self.values(runs, lambda r: self.first_arm(r).get("seed")))]
        return "; ".join(k + v for k, v in parts) + "."

    def prompt_texts(self):
        """(prompt version, test) -> [(system prompt, [run ids])], and the user templates [(template, [run ids])]"""
        texts, users = {}, []
        for rid in self.run_ids:
            for pv, test, s in self.arm_settings(rid):
                text = s.get("system_prompt")
                if text:
                    lst = texts.setdefault((pv, test), [])
                    for item in lst:
                        if item[0] == text:
                            item[1].append(rid)
                            break
                    else:
                        lst.append((text, [rid]))
                tpl = s.get("user_template")
                if tpl:
                    for item in users:
                        if item[0] == tpl:
                            if rid not in item[1]:
                                item[1].append(rid)
                            break
                    else:
                        users.append((tpl, [rid]))
        return texts, users

    def prompts_lines(self):
        texts, users = self.prompt_texts()
        versions = sorted(set(prompt_of(h) for h in self.history), key=prompt_key)     # from the runs' records
        out = []
        if not texts:
            return wrap("(no run_config.json with its prompts could be read; the prompt versions that ran: %s)"
                        % ", ".join(versions))
        base_v = [v for v in versions if any(k[0] == v for k in texts)][0]
        base = (texts.get((base_v, "zero-shot")) or texts.get((base_v, "few-shot")))[0][0]
        base_few = (texts.get((base_v, "few-shot")) or [("", [])])[0][0]
        out += wrap("Each version as a block below: its exact words; lines longer than this report's are wrapped here "
                    "(prompts.txt has the exact text, line for line).")
        out.append("")
        for pv in versions:
            used = sorted(set(h.get("run_id", "") for h in self.history if prompt_of(h) == pv),
                          key=lambda r: self.number[r])
            models = []
            for rid in used:
                if self.lettered(self.run_model(rid)) not in models:
                    models.append(self.lettered(self.run_model(rid)))
            head = "%s (%s; %s)" % (pv, ", ".join(models), self.runs_phrase(used))
            zero = texts.get((pv, "zero-shot")) or texts.get((pv, "few-shot"))
            unread = [rid for rid in used if not any(v == pv for v, _, _ in self.arm_settings(rid))]
            if not zero:
                out += bullet("%s: (prompt text not available: run_config.json of %s missing or unreadable)"
                              % (head, runs_text([self.number[r] for r in unread])))
                out.append("")
                continue
            if pv == base_v:
                out += bullet(head + ": the system prompt, in full (zero-shot):")
                out += fenced(zero[0][0])
            else:
                added, removed = added_paragraphs(base, zero[0][0])
                where = ""
                if len(added) == 1 and added[0][1]:
                    where = ", after the paragraph starting %s" % opening(added[0][1])
                    few_text = (texts.get((pv, "few-shot")) or [("", [])])[0][0]
                    fp = paragraphs(few_text)
                    if added[0][0] in fp:
                        nxt = fp[fp.index(added[0][0]) + 1] if fp.index(added[0][0]) + 1 < len(fp) else ""
                        if nxt and nxt not in paragraphs(base) and nxt in paragraphs(base_few):
                            where += " (in few-shot: before the sentence announcing the examples)"
                out += bullet("%s: %s + %s%s:" % (head, base_v, "this paragraph" if len(added) == 1 else
                                                  "%s paragraphs" % len(added), where))
                for p, _, _ in added:
                    out += fenced(p)
                if removed:
                    out += ["  and without:"]
                    for p in removed:
                        out += fenced(p)
            if len(zero) > 1:
                out += ["  (this version's text differs between runs: prompts.txt has each)"]
            if unread:
                out += wrap("(prompt text not available for %s: run_config.json missing or unreadable)"
                            % runs_text([self.number[r] for r in unread]), lead="  ")
            out.append("")
        if base_few:
            added, _ = added_paragraphs(base, base_few)
            if added:
                p, before, after = added[0]
                out += bullet("Few-shot adds to each version this sentence%s:" % (
                    ", before the paragraph starting %s" % opening(after) if after else ""))
                for p, _, _ in added:
                    out += fenced(p)
                out.append("")
        if users:
            out += bullet("The user message around each paper (every version and test%s):" % (
                "" if len(users) == 1 else "; it differs between runs, see prompts.txt"))
            out += fenced(users[0][0].replace("{paper}", "<the paper's text>"))
            out.append("")
        out += wrap("Exact texts of every version and test, and what each model's chat template adds: prompts.txt. A "
                    "whole prompt as the model saw it (its chat template, the examples, a paper): "
                    "`prompt_example_<test>.txt` (prompt v1) and `prompt_example_<test>_<version>.txt` in each run's "
                    "folder.")
        return out

    def tests_lines(self):
        ex, orders = {}, []
        for rid in reversed(self.run_ids):              # the newest run that lists its examples
            for pv, test, s in self.arm_settings(rid):
                if s.get("examples"):
                    key = [str(e[0]) for e in s["examples"]]
                    if key not in orders:
                        orders.append(key)
                    if not ex:
                        ex = s
        out = bullet("zero-shot: the system prompt (the criterion's definition and the instructions) and the paper's "
                     "text. No examples.")
        if ex:
            items = [(str(e[0]), short(e[1])) for e in ex["examples"] if len(e) > 1]
            rel = [p for p, a in items if a == "yes"]
            nrel = [p for p, a in items if a == "no"]
            first = ex.get("example_first_page") or {}
            overlap = sorted(set(rel + nrel) & set(self.truth), key=num_key)
            runs_of = []
            for p, a in items:
                if not runs_of or runs_of[-1][0] != a:
                    runs_of.append([a, 0])
                runs_of[-1][1] += 1
            shape = ", then ".join("%d %s" % (n, a) for a, n in runs_of)
            out += bullet("few-shot: the same, plus %s the coders decided (%d relevant, %d not relevant), shown "
                          "before the paper as earlier exchanges: each the same user message with the beginning of "
                          "the example's text (at most %s characters, cut back to the last full sentence, then the line "
                          "\"[... rest of the paper omitted ...]\"%s), and the coders' decision as the model's reply. "
                          "The example replies carry no reasoning (an empty thinking block where the template writes "
                          "one). In this order, the same in every run%s (a shuffle, seed %s): %s. That is %s, so the "
                          "example just before the paper is a %s. %s" % (
                              plural(len(items), "example paper"), len(rel), len(nrel),
                              format(ex.get("example_chars") or 0, ","),
                              "".join("; paper %s from its page %s, where the paper starts" % (k, v)
                                      for k, v in sorted(first.items())),
                              "" if len(orders) <= 1 else " (except: runs.csv has each run's)",
                              ex.get("example_order_seed", "?"),
                              ", ".join("%s (%s)" % (seed_no(p), a) for p, a in items), shape, items[-1][1] if items
                              else "?", "None of them is among the 40 scored seed papers." if not overlap
                              else "ALSO SCORED SEED PAPERS: %s." % ", ".join(overlap)))
        else:
            out += bullet("few-shot: the same, plus 10 example papers the coders decided (5 relevant, 5 not "
                          "relevant: recall/%s/), before the paper." % EXAMPLE_DIR)
        out += [""] + wrap("Each run does both tests unless it was started with --test; the two differ only by the "
                           "examples and the sentence announcing them.")
        return out

    def think_lines(self):
        used = {}
        for rid in self.run_ids:
            t = think_of(self.run_rows[rid][0].get("ML-model-used", ""))
            if t:
                used.setdefault(t, []).append(rid)
        sets = []
        for runs in used.values():
            for rid in runs:
                s = self.first_arm(rid).get("think_more") or {}
                if s and s not in sets:
                    sets.append(s)
        if len(sets) == 1:
            how = "the word \"%s\" is added on its own line and it thinks on, at most %s times per decision" % (
                sets[0].get("nudge", "?"), sets[0].get("max_forced", "?"))
        else:
            how = ("a word such as \"Wait\" is added and it thinks on, a few times at most per decision (each run's "
                   "run_config.json: think_more)")
        out = wrap("Off unless named (the model thinks as long as it likes, up to its thinking-token limit). "
                   "Think-more N (budget forcing, as in s1: Muennighoff et al. 2025): when the model ends its thinking "
                   "before N thinking tokens, %s." % how)
        if not used:
            return out + ["- Not used in any counted run."]
        for t, runs in sorted(used.items(), key=lambda x: num_key(x[0])):
            out += bullet("think-more %s: %s, %s (%s)." % (
                t, join_and(sorted(set(self.lettered(self.run_model(r)) for r in runs))), plural(len(runs), "run"),
                ", ".join("Phase %s: run %d" % (self.run_phase(r), self.number[r]) for r in runs)))
            for rid in runs:
                got = self.nudges(rid, to_int(t))
                if got:
                    out += bullet("run %d: nudged in %d of %d decisions; %d used all %s nudges; %d still had fewer "
                                  "than %s tokens of thinking and answer together." % (
                                      self.number[rid], got["nudged"], got["n"], got["all"], got["max"], got["under"],
                                      format(to_int(t), ",")), lead="  - ", rest="    ")
        return out

    def nudges(self, rid, tokens):
        """a think-more run's raw_outputs.jsonl: decisions, nudged ones, those that used every nudge, those whose
        thinking and answer stayed under the tokens; None without the file"""
        path = self.run_file(rid, "raw_outputs.jsonl")
        if path is None:
            return None
        top = to_int((self.first_arm(rid).get("think_more") or {}).get("max_forced")) or 6
        got = {"n": 0, "nudged": 0, "all": 0, "under": 0, "max": top}
        last = {}
        for line in split_lines(path.read_bytes()):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            last[(str(d.get("paper", "")), d.get("test", ""), d.get("prompt") or PROMPT_DEFAULT)] = d
        for d in last.values():
            got["n"] += 1
            forced = to_int(d.get("think_forced"))
            got["nudged"] += forced > 0
            got["all"] += forced >= top
            got["under"] += to_int(d.get("out_tokens_1")) < tokens
        return got if got["n"] else None

    def data_lines(self):
        out = []
        p1 = [r for r in self.run_ids if self.run_phase(r) == "1"]
        # the seed papers the counted decisions hold (as in data: 20 each when a filter or a missing file leaves none)
        n_yes = sum(1 for t in self.truth.values() if t == YES) or 20
        n_no = sum(1 for t in self.truth.values() if t == NO) or 20
        out += bullet("Phase 1 (20-20): recall/seed_phase_one_test/: %d relevant (yes_relevant_seed/) and %d not "
                      "relevant (not_relevant_seed/), the coders' decisions; recall/%s/: %s, not scored; %s."
                      % (n_yes, n_no, SPECIAL_DIR, ", ".join(self.specials) or "-", plural(len(p1), "run")))
        out += bullet("Few-shot examples: recall/%s/: 5 relevant and 5 not relevant, shown to the model in few-shot "
                      "only, never scored." % EXAMPLE_DIR)
        f = self.phase2_facts()
        out += bullet("Phase 2 (data collection): phase2_manifest.csv (each paper, its batch, source, DOI and sha256), "
                      "phase2_batches.csv (each batch: its stretch of the random order, saved, skipped), "
                      "phase2_skipped.csv (each skipped paper and why: %s) and phase2_sample_order.csv (the random "
                      "order of the %s papers of the pool); the PDFs in recall/%s/." % (
                          ", ".join("%d %s" % (n, w) for w, n in f["why"]) or "none", format(f["pool"], ","), PDF_DIR))
        for ph in PHASES:
            runs = [r for r in self.run_ids if self.run_phase(r) == ph]
            batches = sorted(set(b for r in runs for h in self.run_rows[r]
                                 for b in (h.get("batch") or "").split(",") if b.strip()), key=num_key)
            orders = []
            for b in PHASE_BATCHES[ph]:
                info = self.batches.get(b)
                if info and info.get("first order"):
                    last = info.get("last order") or ""
                    orders.append("batch %s: orders %s%s, %s saved, %s skipped" % (
                        b, format(to_int(info.get("first order")), ","),
                        "-" + format(to_int(last), ",") if last.strip() else " on (still open)",
                        format(to_int(info.get("saved")), ","), format(to_int(info.get("skipped")), ",")))
            out += bullet("Phase %s (%s): %s%s; %s%s." % (
                ph, PHASE_LABEL[ph], PHASE_NAMES[ph], " (%s)" % "; ".join(orders) if orders else "",
                plural(len(runs), "run") if runs else "not run yet",
                ", on %s" % batches_text(",".join(batches)) if batches else ""))
        return out

    def extractor_text(self, rid):
        """'Docling 2.157.0 (docling-core 2.110.0, ...)' from text_cache/<pdf sha256>.json of a paper the run read
        (pdf_text.py's cache next to this script), else None"""
        path = self.run_file(rid, "details.csv")
        for row in (read_csv(path) if path else [])[:5]:
            sha = (row.get("pdf_sha256") or "").strip()
            cache = HERE / "text_cache" / (sha + ".json")
            if sha and cache.is_file():
                try:
                    name = json.loads(cache.read_text(encoding="utf-8")).get("extractor") or ""
                except (OSError, ValueError):
                    continue
                if name:
                    head, _, rest = name.partition(", ")
                    return "%s%s" % (head[:1].upper() + head[1:], " (%s)" % rest if rest else "")
        return None

    def metrics_text(self, rid):
        """'scikit-learn 1.10.0, statsmodels 0.15.0' from the run's metrics.txt ('metrics computed with ...')"""
        path = self.run_file(rid, "metrics.txt")
        if path is None:
            return None
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, ValueError):
            return None
        i = text.find("metrics computed with ")
        if i < 0:
            return None
        return text[i + len("metrics computed with "):].split("\n", 1)[0].split(" (")[0].strip() or None

    def same_lines(self):
        cut_n = sum(to_int(h.get("papers_cut")) for h in self.history)
        bad = sum(to_int(h.get("invalid")) for h in self.history)
        label = self.values(self.run_ids, lambda r: self.first_arm(r).get("extractor"))
        tool = self.values(self.run_ids, self.extractor_text)
        out = bullet("The paper's whole text, references included, extracted from its PDF by %s (cache label %s). "
                     "A paper too long for the context would lose the end of its text; %s." % (
                         tool if tool != "-" else "Docling", label,
                         "no paper was cut in any run" if not cut_n else "papers cut, all runs and tests: %d" % cut_n))
        forced = sorted(self.forced(), key=lambda x: (self.number[x[0]], x[3]))
        cases = []
        for rid, pv, test, paper in forced:
            c = [cc for (r, cc) in self.row if r == rid and cc[2] == pv and cc[3] == test]
            who = self.lettered(c[0][1]) if c else self.lettered(self.run_model(rid))
            cases.append("run %d, %s, prompt %s, %s, paper %s%s" % (
                self.number[rid], who, pv, test, seed_no(paper) if self.run_phase(rid) == "1" else paper,
                " (a special paper)" if paper in self.specials else ""))
        n_forced = sum(to_int(h.get("constrained_after_thinking")) for h in self.history)
        out += bullet("The reply: exactly \"%s\" or \"%s\" (case, spaces, quotes, Markdown marks and a final period "
                      "ignored). If the thinking runs out of room, or the reply after it is neither phrase, the "
                      "model's own thinking is closed and its answer decoded once more from there, greedily "
                      "(temperature 0) and held to the two phrases (vLLM structured outputs): a forced decision (%s). "
                      "%s. Replies that still could not be read (all runs, all phases): %d." % (
                          YES, NO, FORCED, ("Forced in all %s together: %s" % (
                              plural(len(self.run_ids), "run"), "; ".join(cases))) if cases else
                          "Forced in all runs together: %s" % ("never" if not n_forced else "%d (details.csv of "
                                                               "those runs not found)" % n_forced), bad))
        repeat = self.values(self.run_ids, lambda r: self.config(r).get("repeatable_vllm"))
        out += bullet("Each paper is decided on its own, with its own sampling seed made from %s and the paper's "
                      "number (SHA-256 of \"%s:<paper>\"; after the first think-more round, each round adds 7919 x the "
                      "round number): the same in every run, test and prompt version (vLLM's engine seed: %s too). "
                      "vLLM's batched GPU arithmetic is not bit-for-bit repeatable (repeatable_vllm: %s), so a rerun "
                      "with the same seeds can still give another reply." % (
                          self.values(self.run_ids, lambda r: self.first_arm(r).get("seed")),
                          self.values(self.run_ids, lambda r: self.first_arm(r).get("seed")),
                          self.values(self.run_ids, lambda r: self.first_arm(r).get("seed")), repeat))
        out += bullet("The metrics: relevance_qwen.py with %s (recall_score, precision_score, f1_score, ...), per run "
                      "and test; a reply that could not be read counts as wrong. The means here: Python's statistics "
                      "module." % self.values(self.run_ids, lambda r: self.metrics_text(r) or "scikit-learn"))
        versions = sorted(set(h.get("version-model-build-number", "") for h in self.history))
        out += bullet("The code: relevance_qwen.py, pdf_text.py and model_presets.py as each run started (copies in "
                      "its code_snapshot/; SHA-256 of the three together, first 10 hex digits): %s. Code version "
                      "(run_history.csv version-model-build-number): %s; the settings fingerprints show the same "
                      "prompts and settings across these code hashes." % (
                          self.values(self.run_ids, lambda r: self.run_rows[r][0].get("code")), ", ".join(versions)))
        return out

    def run_result(self, rid):
        """'zero-shot 55%/100%, few-shot 65%/100%' (Phase 1: sensitivity/specificity) / 'zero-shot 1 yes (6112), ...'"""
        parts = []
        several = len(self.run_prompts(rid)) > 1
        for h in sorted(self.run_rows[rid], key=lambda h: (prompt_key(prompt_of(h)),
                                                           TESTS.index(h.get("test")) if h.get("test") in TESTS
                                                           else 9)):
            name = "%s%s" % (h.get("test", ""), " (%s)" % prompt_of(h) if several else "")
            c = answer_of(h)
            if h.get("phase") in ("1", "5"):
                parts.append("%s %s/%s" % (name, pct(value(h.get("sensitivity"))), pct(value(h.get("specificity")))))
            elif (rid, c) in self.incomplete:
                parts.append("%s: decisions missing" % name)
            else:
                yes = self.per_run.get((rid, c), {}).get("yes", [])
                parts.append("%s %d yes%s" % (name, len(yes), " (%s)" % ", ".join(yes) if 0 < len(yes) <= LIST_PAPERS
                                              else ""))
        return ", ".join(parts)

    def every_run_list(self):
        out = wrap("%s: each test's sensitivity/specificity; Phases 3 and 4: how many papers each test called "
                   "relevant (and which, when there are at most %d)." % (
                       "Phases 1 and 5" if any(self.run_phase(r) == "5" for r in self.run_ids) else "Phase 1",
                       LIST_PAPERS))
        for rid in self.run_ids:
            h = self.run_rows[rid][0]
            think = think_of(h.get("ML-model-used", ""))
            num = "Run %d: " % self.number[rid]     # not '7. ': a Markdown viewer renumbers such a list
            ph = self.run_phase(rid)
            papers = to_int(h.get("papers"))
            what = (" (20 + 20 + the %d special)" % len(self.specials) if ph == "1" and papers == 40 + len(self.specials)
                    else " (%s)" % batches_text(h.get("batch")) if h.get("batch") else "")
            line = "Phase %s (%s), %s, prompt%s %s%s, %s papers%s: %s." % (
                ph, PHASE_LABEL.get(ph, "?"), self.lettered(self.run_model(rid)),
                "s" if len(self.run_prompts(rid)) > 1 else "", ", ".join(self.run_prompts(rid)),
                ", think-more %s" % think if think else "", format(papers, ",") if papers else "?", what,
                self.run_result(rid))
            out += [""] + wrap("%s%s (finished %s)" % (num, rid, self.finished[rid] or "?"), rest=" " * len(num))
            out += wrap(line, lead=" " * len(num))
            note = (h.get("note") or "").strip()
            if note and not all(w in (line + " " + rid) for w in note.replace(",", " ").split()):
                out += wrap("note: %s" % note, lead=" " * len(num))
        missing = self.unfinished_runs()
        if missing:
            out += [""] + wrap("Not counted (a run folder without a finished record: still running, stopped at its "
                               "time limit and not resumed, or failed):")
            for u in missing:
                out += bullet("%s (started %s)" % (u["path"], u["started"]))
        return out

    # ==== THE DETAILS FILE ========================================================================================
    def details(self):
        out = ["THE TABLES BEHIND THE REPORT   (%s; from %s; %s)" % (
            time.strftime("%Y-%m-%d %H:%M"), self.shown_dir,
            "counting only %s" % self.chosen if self.chosen else "all finished runs, no filter"),
            "",
            "  1. Runs per model             4. Phases 3 and 4, run by run",
            "  2. Phase 1: each answer       5. The special papers, per answer",
            "  3. Phase 1: every run         6. Phase 3: papers called relevant 7. Phase 4: papers called relevant",
            "",
            "An answer = a model, its prompt version (and think-more) and a test. A decision = one run's answer to one",
            "paper. The report (the rule and the papers to read, models, results, the special papers, what we tried):",
            "yes_papers.txt."]
        out += section(1, "RUNS PER MODEL", [
            "Finished runs only. A think-more run has a line of its own here; everywhere else it counts with its",
            "model (\"3 of 3 models\")."])
        out += self.runs_table()
        out += section(2, "PHASE 1: EACH ANSWER, THE MEAN OF ITS RUNS   (20 relevant + 20 not-relevant seed papers "
                          "per run)", [
            "Each value is the mean of the answer's runs (runs: how many); a/b = x%: the runs' counts added up, and",
            "the mean. sensitivity = recall: relevant papers found; specificity: not-relevant papers rejected;",
            "precision: of the papers it called relevant, the share that are; accuracy: right of the 40 (raw:",
            "right/scored); F1: the harmonic mean of precision and recall. n/a: could not be computed (precision of a",
            "run that called nothing relevant); the mean leaves such runs out. unreadable: replies that could not be",
            "read, all runs added up (each counted as wrong above). Each run's values: relevance_qwen.py",
            "(scikit-learn, run_history.csv)."])
        out += self.phase1_table()
        out += section(3, "PHASE 1: EVERY RUN", [
            "Each answer's runs, oldest first. TP: relevant papers it called relevant; FN: relevant papers it called",
            "not relevant or whose reply could not be read; TN: not-relevant papers it called not relevant; FP:",
            "not-relevant papers it called relevant or whose reply could not be read; unreadable: how many of those",
            "FN and FP were replies it could not read. Several runs: all runs (counts added up, mean of the values),",
            "lowest and highest, and sd: the sample standard deviation (n-1; percentage points; F1: 0 to 1)."])
        out += self.every_run_lines()
        out += section(4, "PHASES 3 AND 4, RUN BY RUN", [
            "Both coders voted every Phase 3 and Phase 4 paper not relevant. decided: the papers the run answered",
            "yes or no; said yes: how many it called relevant (sections 6 and 7 list them);",
            "specificity: run_history.csv's TN of TN + FP; unreadable: replies that could not be read."])
        out += self.phase34_table()
        out += section(5, "THE SPECIAL PAPERS (%s/: %s), PER ANSWER" % (
            SPECIAL_DIR, ", ".join(self.specials) or "none in the records yet"), [
            "yes / no / unreadable: what all of the answer's Phase 1 runs said; 2 of 3 yes (Y Y .*): its runs",
            "disagreed, and what each run said, oldest first (Y yes, . no, ? unreadable, * forced: the answer was",
            "decoded once more, held to the two phrases). decisions: the runs that decided the paper. What each",
            "answer wrote, run by run: special_papers.txt."])
        out += self.special_table()
        for i, ph in enumerate(PHASES):
            rows = self.ranked(ph)
            by_models = {}
            for r in rows:
                by_models[r["models_yes"]] = by_models.get(r["models_yes"], 0) + 1
            split = ", ".join("%s by %s" % (plural(by_models[k], "paper"), plural(k, "model"))
                              for k in sorted(by_models, reverse=True))
            out += section(6 + i, "PHASE %s, THE PAPERS CALLED RELEVANT (%s)" % (ph, PHASE_NAMES[ph]), [
                "%s decided; %s called relevant by at least one model, in at least one run%s"
                % (plural(self.decided_papers(ph), "paper"), plural(len(rows), "paper"), " (%s)" % split if split
                   else "") if self.dec[ph] else
                "Not run yet: no finished Phase %s run%s in the records." % (ph, self.filter_text())])
            if rows:
                out += self.papers_table(ph, rows)
                for r in rows:
                    out += [""] + self.entry(r)
        return out

    def runs_table(self):
        per = {}
        for h in self.history:
            key = (h.get("version-model-build-number", ""), h.get("ML-model-used", ""))
            d = per.setdefault(key, {"runs": dict((ph, set()) for ph in ["1"] + PHASES), "prompts": set(),
                                     "times": []})
            if h.get("phase") in d["runs"]:
                d["runs"][h["phase"]].add(h.get("run_id", ""))
            d["prompts"].add(prompt_of(h))
            d["times"].append(h.get("finished", "") or "?")
        headers = ((["version"] if self.several_versions else []) + ["model", "think-more", "Phase 1\nruns",
                                                                    "Phase 3\nruns", "Phase 4\nruns",
                                                                    "prompt\nversions", "first run", "latest run"])
        lead = 3 if self.several_versions else 2
        rows, every = [], dict((ph, set()) for ph in ["1"] + PHASES)

        def order(k):                               # by model (first run first), version, think-more (none first)
            m, t = base_model(k[1]), think_of(k[1])
            return (self.models.index(m) if m in self.models else len(self.models), k[0], to_int(t) if t else -1, k)
        for key in sorted(per, key=order):
            v, m = key
            d = per[key]
            for ph in every:
                every[ph] |= d["runs"][ph]
            rows.append(([v] if self.several_versions else []) + [self.lettered(m), think_of(m) or "-"]
                        + [str(len(d["runs"][ph])) for ph in ["1"] + PHASES]
                        + [", ".join(sorted(d["prompts"], key=prompt_key)), min(d["times"]), max(d["times"])])
        rows.append([])
        rows.append(["all models"] + [""] * (lead - 1) + [str(len(every[ph])) for ph in ["1"] + PHASES])
        return table(headers, rows, right=set(range(lead, lead + 3)))

    def lead(self, c):
        """the first cells of a details table line: (version,) model, think-more, prompt version, test"""
        return (([c[0]] if self.several_versions else []) + [self.lettered(c[1]), think_of(c[1]) or "-", c[2], c[3]])

    def lead_headers(self):
        return (["version"] if self.several_versions else []) + ["model", "think-more", "prompt", "test"]

    def phase1_table(self):
        answers = self.in_order(self.phase1)
        if not answers:
            return ["  (no Phase 1 run in the records yet)"]
        bad = any(self.stats(c)["invalid"] for c in answers)
        headers = self.lead_headers() + ["runs", "sensitivity\n= recall", "specificity", "precision",
                                         "accuracy\n(raw)", "F1"] + (["unreadable"] if bad else [])
        rows = []
        for c in answers:
            st = self.stats(c)
            rows.append(self.lead(c) + [str(st["runs"]),
                                        counted(st["TP"], st["TP"] + st["FN"], st["sensitivity"][0], "sensitivity"),
                                        counted(st["TN"], st["TN"] + st["FP"], st["specificity"][0], "specificity"),
                                        written(st["precision"][0], "precision"),
                                        counted(st["correct"], st["scored"], st["accuracy"][0], "accuracy"),
                                        written(st["F1"][0], "F1")] + ([str(st["invalid"])] if bad else []))
        n = len(self.lead_headers())
        return table(headers, rows, right=set(range(n, n + 7)))

    def every_run_lines(self):
        answers = self.in_order(self.phase1)
        if not answers:
            return ["  (no Phase 1 run in the records yet)"]
        headers = ["run", "finished", "TP", "FN", "TN", "FP", "unreadable", "sensitivity", "specificity",
                   "precision", "accuracy (raw)", "F1"]
        blocks = []
        for c in answers:
            runs = self.phase1[c]
            rows = [["%d of %d (run %d)" % (i, len(runs), self.number[r["run_id"]]), r["finished"] or "?", r["TP"],
                     r["FN"], r["TN"], r["FP"], r["invalid"], r["sensitivity"] or "n/a", r["specificity"] or "n/a",
                     r["precision"] or "n/a", counted(r["correct"], r["scored"], value(r["accuracy"]), "accuracy"),
                     r["F1"] or "n/a"]
                    for i, r in enumerate(runs, 1)]
            if len(runs) > 1:
                st = self.stats(c)
                rows.append(["all runs", "", st["TP"], st["FN"], st["TN"], st["FP"], st["invalid"]]
                            + [written(st[m][0], m) for m in ("sensitivity", "specificity", "precision")]
                            + [counted(st["correct"], st["scored"], st["accuracy"][0], "accuracy"),
                               written(st["F1"][0], "F1")])
                for i, name in ((1, "lowest"), (2, "highest")):
                    rows.append([name, "", "", "", "", "", ""] + [written(st[m][i], m) for m in METRICS])
                rows.append(["sd", "", "", "", "", "", ""] + [deviation(st[m][3], m) for m in METRICS])
            blocks.append(("%s: %s" % (self.tag(c), plural(len(runs), "run")), rows))
        lines = table(headers, [r for _, rows in blocks for r in rows], right=set(range(2, 12)))
        head, body = lines[:2], lines[2:]
        out = [("  " + x) for x in head]
        for title, rows in blocks:
            out += ["", "  " + title] + ["  " + body.pop(0) for _ in rows]
        return out

    def phase34_table(self):
        rows = []
        for ph in PHASES:
            for c in self.answers_of(ph):
                runs = self.runs[(c, ph)]
                for i, rid in enumerate(runs, 1):
                    h = self.row[(rid, c)]
                    tn, fp = to_int(h.get("TN")), to_int(h.get("FP"))
                    if (rid, c) in self.incomplete:
                        got, want = self.incomplete[(rid, c)]
                        rows.append([ph] + self.lead(c) + ["%d of %d (run %d)" % (i, len(runs), self.number[rid]),
                                                           self.finished[rid], batches_text(h.get("batch")),
                                                           "missing: %s of %s" % (format(got, ","), format(want, ",")),
                                                           "-", "-", "-"])
                        continue
                    d = self.per_run.get((rid, c), {"yes": [], "bad": [], "n": 0})
                    decided = d["n"] - len(d["bad"])
                    yes = len(d["yes"])
                    rows.append([ph] + self.lead(c) + ["%d of %d (run %d)" % (i, len(runs), self.number[rid]),
                                                       self.finished[rid], batches_text(h.get("batch")),
                                                       format(decided, ","),
                                                       format(yes, ",") if decided else "-",
                                                       share(tn, tn + fp, value(h.get("specificity"))),
                                                       str(len(d["bad"]))])
        if not rows:
            return ["  (no Phase 3 or Phase 4 run%s in the records yet)" % self.filter_text()]
        n = 1 + len(self.lead_headers())
        return table(["phase"] + self.lead_headers() + ["run", "finished", "batches", "decided", "said yes",
                                                        "specificity", "unreadable"], rows,
                     right={n + 3, n + 4, n + 5, n + 6})

    def special_table(self):
        papers = [p for p in self.specials if p in self.special]
        if not papers:
            return ["  (no Phase 1 run%s decided a special paper yet)" % self.filter_text()]
        cols = self.in_order(set(c for p in papers for c in self.special[p]))
        headers = self.lead_headers() + [x for p in papers for x in ("paper %s" % p, "decisions")]
        rows = []
        for c in cols:
            cells = []
            for p in papers:
                runs = self.special[p].get(c) or []
                cells += [cell([x for x, _ in runs], [self.is_forced(c, rid, p) for _, rid in runs]),
                          str(len(runs)) if runs else "-"]
            rows.append(self.lead(c) + cells)
        n = len(self.lead_headers())
        return table(headers, rows, right=set(n + 1 + 2 * i for i in range(len(papers))))

    def column_names(self, cols):
        """the answer columns of a papers table, by model letter and test: 'Az' 'Af' (z zero-shot, f few-shot), with
        the prompt version, think-more and build when the model has several ('Bf-v3', 'Bz-tm1000')"""
        names = {}
        for c in cols:
            m = base_model(c[1])
            kinds = set(cc[:3] for cc in cols if base_model(cc[1]) == m)
            t = {"zero-shot": "z", "few-shot": "f"}.get(c[3], c[3][:1])
            tag = self.letter(m) + t
            if len(kinds) > 1:
                bits = [c[2]] + (["tm%s" % think_of(c[1])] if think_of(c[1]) else []) + (
                    ["b%s" % c[0]] if self.several_versions else [])
                tag += "-" + "-".join(bits)
            names[c] = tag
        return names

    def papers_table(self, ph, rows):
        """one line per paper, a column per answer: Y yes in every run that decided it, y yes in some, . no,
        ? unreadable, - did not decide it"""
        cols = self.answers_of(ph)
        names = self.column_names(cols)
        lines = ["  The answers (model letter, then z zero-shot or f few-shot; -v2 and the like when the model ran",
                 "  several prompt versions, -tm1000 for think-more):"]
        lines += ["    %s  %s" % (names[c].ljust(max(len(x) for x in names.values())), self.tag(c)) for c in cols]
        lines += ["  Y: said yes (in every run that decided it); y: yes in some runs; *: a forced yes among them; .: no;",
                  "  ?: a reply it could not read; -: did not decide the paper", ""]

        def sign(by, c, paper):
            runs = by.get(c, [])
            xs = [x for x, _ in runs]
            if not xs:
                return "-"
            if YES in xs:
                return ("Y" if all(x == YES for x in xs) else "y") + (
                    FORCED if any(self.is_forced(c, rid, paper) for x, rid in runs if x == YES) else "")
            return "." if NO in xs else "?"
        heads = ["#", "paper", "models\nsaid yes", "answers\nsaid yes", " ".join(names[c] for c in cols), "title"]
        body = []
        for r in rows:
            title = r["title"] or "(title not in phase2_manifest.csv)"
            body.append([str(r["rank"]), r["paper number"], "%d of %d" % (r["models_yes"], r["models_decided"]),
                         "%d of %d" % (r["answers_yes"], r["answers"]),
                         " ".join(sign(r["by"], c, r["paper number"]).ljust(len(names[c])) for c in cols).rstrip(),
                         cut(title, TITLE_ROOM)])
        return lines + table(heads, body, right={0, 1, 2, 3})

    def entry(self, r):
        lines = ["%d. paper %s   %d of %s, %d of %s said yes   (Phase %s, batch %s)"
                 % (r["rank"], r["paper number"], r["models_yes"], plural(r["models_decided"], "model"),
                    r["answers_yes"], plural(r["answers"], "answer"), r["phase"], r["batch"] or "?")]
        lines += wrap(r["title"] or "(title not in phase2_manifest.csv)", lead="   ")
        lines.append("   %s   %s   PDF: %s" % (" ".join(x for x in (r["venue"], r["year"]) if x) or "-",
                                              doi_link(r["doi"]) or "(no DOI)", r["pdf"]))
        tags = ["%s: %s" % (self.tag(c), cell([x for x, _ in r["by"][c]],
                                              [self.is_forced(c, rid, r["paper number"]) for _, rid in r["by"][c]]))
                for c in r["yes"]]
        cells = []
        for c in r["yes"]:
            st = self.stats(c)
            cells.append([str(st["runs"])] + [written(st[m][0], m) for m in ("sensitivity", "specificity", "F1")]
                         if st else ["0", "not run", "", ""])
        heads = ["runs", "sensitivity", "specificity", "F1"]
        widths = [max([len(h)] + [len(x[i]) for x in cells]) for i, h in enumerate(heads)]
        caption = "Phase 1, the mean of its runs:"
        room = max([len(caption)] + [len(x) for x in tags])
        lines.append("   " + " " * 5 + caption.rjust(room) + "   "
                     + "  ".join(h.rjust(w) for h, w in zip(heads, widths)))
        for tag, row in zip(tags, cells):
            lines.append("   yes  %s   %s" % (tag.ljust(room), "  ".join(x.rjust(w) for x, w in zip(row, widths))))
        if r["no"]:
            lines += wrap("; ".join(self.tag(c) for c in r["no"]), lead="   no   ", rest="        ")
        if r["bad"]:
            lines += wrap("%s (replies it could not read: counted neither way)" % "; ".join(self.tag(c) for c in r["bad"]),
                          lead="   ?    ", rest="        ")
        return lines

    # ==== THE CSV FILES AND prompts.txt ===========================================================================
    def rule_short(self, n):
        """the rule in a few words, for top_papers.csv: 'the best prompt v8 answer by balanced accuracy in a single
        20-20 run, at least 95% (ties taken too): every paper it called relevant, in any of its runs'"""
        return ("%s %s by %s in a single 20-20 run%s (ties taken too): every paper %s called relevant, in any of %s "
                "runs" % (
            "the best" if n == 1 else "the %d best" % n, self.answers_word(n != 1),
            "balanced accuracy" if self.rank == "balanced" else "sensitivity",
            "" if not self.min_balanced else ", at least %s" % pct(self.min_balanced) if self.rank == "balanced"
            else " (balanced accuracy at least %s)" % pct(self.min_balanced),
            "it" if n == 1 else "one of them", "its" if n == 1 else "their"))

    def top_rows(self, n_best):
        """top_papers.csv, THE PAPERS TO READ: per phase with a list, each paper the rule's answers called relevant
        (each answer in its own test)"""
        rows = []
        for ph in PHASES:
            best = self.best_answers(n_best, ph)
            answers = "; ".join("#%d %s, %s (%s)" % (r, self.setup_tag(c), c[3], self.best_short(c)) for r, c in best)
            for i, (paper, flags, decided, yes, n) in enumerate(self.top_papers(best, ph), 1):
                info = self.titles.get(paper, {})
                rows.append({"phase": ph, "row": i, "paper number": paper, "title": info.get("title", ""),
                             "top_yes": len(flags), "top_decided": decided,
                             "flagged_by": "; ".join("#%d %s, %s: %s" % (r, self.setup_tag(c), c[3], said_runs(said))
                                                     for r, c, said in flags),
                             "yes_decisions": yes, "decisions": n,
                             "forced": "; ".join("#%d %s, %s: %s" % (r, self.setup_tag(c), c[3],
                                                                     said_runs([x for x in said if x[1]]))
                                                 for r, c, said in flags if any(x[1] for x in said)),
                             "venue": info.get("venue", ""), "year": info.get("year", ""), "doi": info.get("doi", ""),
                             "pdf": "%s/%s.pdf" % (PDF_DIR, paper), "top_answers": answers,
                             "rule": self.rule_short(n_best)})
        return rows

    def special_rows(self):
        rows = []
        for p in self.specials:
            phases = ([("1", self.special[p])] if p in self.special else []) + [
                (ph, self.dec[ph][p]) for ph in PHASES if p in self.dec[ph]]
            for ph, by in phases:
                for c in self.in_order(by):
                    runs = by[c]
                    forced = [self.is_forced(c, rid, p) for _, rid in runs]
                    rows.append({"paper number": p, "phase": ph, "answer": self.label(c), "model": base_model(c[1]),
                                 "think_more": think_of(c[1]), "version": c[0], "prompt": c[2], "test": c[3],
                                 "result": cell([x for x, _ in runs], forced), "runs": len(runs),
                                 "runs_yes": sum(1 for x, _ in runs if x == YES),
                                 "forced": ", ".join(rid for (_, rid), f in zip(runs, forced) if f),
                                 "every_run": "; ".join("%s (%s)" % (short(x), rid) for x, rid in runs),
                                 "phase1": self.p1(c),
                                 "pdf": "%s/%s.pdf" % (SPECIAL_DIR if ph == "1" else PDF_DIR, p)})
        return rows

    def phase1_rows(self):
        rows = []
        for c in self.in_order(self.phase1):
            st, runs = self.stats(c), self.phase1[c]
            r = {"model": base_model(c[1]), "think_more": think_of(c[1]), "version": c[0], "prompt": c[2],
                 "test": c[3], "runs": st["runs"], "raw_correct": "%d/%d" % (st["correct"], st["scored"]),
                 "each_run_sensitivity": ", ".join(x["sensitivity"] or "n/a" for x in runs),
                 "run_ids": ", ".join(x["run_id"] for x in runs)}
            for k in ("TP", "FN", "TN", "FP", "invalid"):
                r[k] = st[k]
            for m in METRICS:
                for s, x in zip(STATS, st[m]):
                    # the precision of relevance_qwen.py's strings ('71.7%', F1 '0.835'), as in the report
                    r["%s_%s" % (s, m)] = "" if x is None else deviation(x, m) if s == "sd" else written(x, m)
            rows.append(r)
        return rows

    def run_rows_csv(self):
        rows = []
        for c in self.in_order(self.phase1):
            runs = self.phase1[c]
            for i, x in enumerate(runs, 1):
                r = {"model": base_model(c[1]), "think_more": think_of(c[1]), "version": c[0], "prompt": c[2],
                     "test": c[3], "run": self.number[x["run_id"]], "nth_run": i, "runs": len(runs),
                     "finished": x["finished"], "run_id": x["run_id"], "raw_correct": "%d/%d" % (x["correct"], x["scored"])}
                for k in ("TP", "FN", "TN", "FP", "invalid") + METRICS:
                    r[k] = x[k]
                rows.append(r)
        return rows

    def runs_csv(self):
        rows = []
        for rid in self.run_ids:
            h, d, s = self.run_rows[rid][0], self.config(rid), self.first_arm(rid)
            ex = []
            for _, _, a in self.arm_settings(rid):
                for e in a.get("examples") or []:
                    item = "%s (%s)" % (e[0], short(e[1])) if len(e) > 1 else str(e[0])
                    if item not in ex:
                        ex.append(item)          # the order the model saw them in
            rows.append({"run": self.number[rid], "run_id": rid, "finished": self.finished[rid],
                         "phase": self.run_phase(rid), "model": self.run_model(rid),
                         "model_preset": h.get("model_preset", ""),
                         "model_commit": d.get("model_revision") or (d.get("model_settings") or {}).get("revision") or "",
                         "think_more": think_of(h.get("ML-model-used", "")),
                         "prompts": ", ".join(self.run_prompts(rid)),
                         "tests": ", ".join(sorted(set(x.get("test", "") for x in self.run_rows[rid]),
                                                   key=lambda t: TESTS.index(t) if t in TESTS else 9)),
                         "papers": h.get("papers", ""), "batches": h.get("batch", ""), "results": self.run_result(rid),
                         "version": h.get("version-model-build-number", ""), "code": h.get("code", ""),
                         "vllm": d.get("vllm", ""), "gpus": d.get("tp", ""),
                         "nodes": d.get("nodes") or (1 if d.get("tp") else ""),
                         "context": s.get("max_model_len", ""),
                         "thinking": compact(s.get("chat_template_kwargs")) if s else "",
                         "think_max_tokens": s.get("think_max_tokens", ""),
                         "sampling": compact(s.get("sampling")) if s else "",
                         "seed_base": s.get("seed", ""), "extractor": s.get("extractor", ""),
                         "examples": ", ".join(ex), "run_folder": self.folder.get(rid, ""), "note": h.get("note", "")})
        return rows

    def prompts_file(self):
        texts, users = self.prompt_texts()
        out = ["THE PROMPTS AS relevance_qwen.py WROTE THEM, AND WHAT EACH MODEL'S CHAT TEMPLATE ADDS   (%s; from the "
               "run_config.json and prompt_example files of each run in %s)" % (time.strftime("%Y-%m-%d %H:%M"),
                                                                                self.shown_dir),
               "",
               "Each request: the model's chat template adds its own text (below, at the end) before the system prompt,",
               "then (few-shot) the example papers as earlier exchanges, then the user message with the paper. A whole",
               "prompt as the model saw it: prompt_example_<test>.txt (prompt v1) and prompt_example_<test>_<version>.txt",
               "in each run's folder. The runs, by number: yes_papers.txt, \"every run\"."]
        if not texts:
            return out + ["", "(no run_config.json with its prompts could be read)"]
        for (pv, test) in sorted(texts, key=lambda k: (prompt_key(k[0]), TESTS.index(k[1]) if k[1] in TESTS else 9)):
            for text, rids in texts[(pv, test)]:
                out += ["", RULE, "prompt %s, %s: the system prompt   (%s)" % (
                    pv, test, runs_text([self.number[r] for r in rids])), RULE, text]
        for tpl, rids in users:
            out += ["", RULE, "the user message: {paper} is the paper's text   (%s)" % runs_text(
                [self.number[r] for r in rids]), RULE, tpl]
        for m in self.models:
            runs = [rid for rid in self.run_ids if self.run_model(rid) == m]
            seen = []
            for rid in runs:
                got = self.template_added(rid)
                if got is None:
                    continue
                for item in seen:
                    if item[0] == got[0]:
                        item[1].append(self.number[rid])
                        break
                else:
                    seen.append((got[0], [self.number[rid]]))
            for raw, nums in seen:
                out += ["", RULE, "%s: what its chat template puts before the system prompt, exactly (special tokens "
                                  "kept)   (%s)" % (self.lettered(m), runs_text(nums)), RULE, raw]
        return out


# ---- --paper: one paper in full ---------------------------------------------------------------------------------
def split_lines(raw):
    """a JSONL file's lines: split on newline bytes only (a reply may hold U+2028 and the like)"""
    for chunk in raw.split(b"\n"):
        line = chunk.decode("utf-8", errors="replace")
        if line.strip():
            yield line


def raw_output(rec, c, run_id, paper):
    """what the model wrote for this paper in that run (its raw_outputs.jsonl record), or None"""
    path = rec.run_file(run_id, "raw_outputs.jsonl")
    if path is None:
        return None, "no raw_outputs.jsonl of run %s under %s" % (run_id, rec.shown_dir)
    best = None
    key = (str(path), paper)
    if key not in rec.raw_lines:                    # a run's file is read once per paper (both tests)
        rec.raw_lines[key] = [x for x in split_lines(path.read_bytes()) if paper in x]   # cheap filter first
    for line in rec.raw_lines[key]:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if (str(d.get("paper", "")) == paper and d.get("test", "") == c[3]
                and (d.get("prompt") or PROMPT_DEFAULT) == c[2]):
            best = d                                # a resumed run: the last record is the one that counts
    if best is None:
        return None, "paper %s, %s, prompt %s is not in %s" % (paper, c[3], c[2], rec.shown(path))
    return best, rec.shown(path)


def print_raw(rec, c, answer, run_id, paper, out=say, which=""):
    """what one answer wrote about the paper in that run: its thinking and answer, then its constrained answer"""
    d, where = raw_output(rec, c, run_id, paper)
    out("")
    out("--- %s said %r   (%s%s, run %d)%s ---" % (rec.tag(c), short(answer), which, run_id, rec.number.get(run_id, 0),
                                                 "   FORCED" if rec.is_forced(c, run_id, paper) else ""))
    if d is None:
        out("   (%s)" % where)
        return
    out("   from %s; %s thinking characters, decided by: %s" % (where, d.get("thinking_chars", "?"), d.get("how", "?")))
    out(d.get("raw_1") or "(nothing written)")
    if d.get("raw_2"):
        out("--- its answer after the thinking (constrained to the two phrases) ---")
        out(d["raw_2"])


def answer_lines(rec, by, out, paper):
    """one line per answer: what all its runs said (cell), the runs, its Phase 1 result"""
    cols = rec.in_order(by)
    cells = dict((c, cell([x for x, _ in by[c]], [rec.is_forced(c, rid, paper) for _, rid in by[c]])) for c in cols)
    room = max(len(x) for x in cells.values())
    width = max(len(rec.tag(c)) for c in cols)
    for c in cols:
        runs = by[c]
        out("   %s  %s  %s" % (cells[c].ljust(room), rec.tag(c).ljust(width), rec.p1(c)))
        out("   %s  %s" % (" " * room, "; ".join("run %d%s: %s" % (rec.number.get(rid, 0),
                                                                   FORCED if rec.is_forced(c, rid, paper) else "",
                                                                   short(x)) for x, rid in runs)))


def show_special(rec, paper, out=say):
    """a special paper: its title, how every answer decided it (Phase 1, and Phase 3/4 if its batch is in one), then
    what each answer wrote in each run (Phase 1, then Phases 3 and 4)"""
    info = rec.titles.get(paper, {})
    about = rec.paper_info(paper)                   # the manifest row, else the pool's (title, venue, year)
    out(RULE)
    out("PAPER %s   a special paper (%s/%s.pdf): decided in every Phase 1 run, in no metric" % (paper, SPECIAL_DIR,
                                                                                            paper))
    for x in wrap(about.get("title") or "(title not in phase2_manifest.csv or phase2_sample_order.csv)", lead="   "):
        out(clean(x))
    batch = info.get("batch", "")
    phase = [ph for ph in PHASES if batch in PHASE_BATCHES[ph]]
    out("   %s; Phase 2 batch %s%s" % (" ".join(x for x in (about.get("venue", ""), about.get("year", "")) if x) or "-",
                                       batch or "?", ": Phase %s decides it too" % phase[0] if phase
                                       else ": in no Phase 3 or 4 run" if info
                                       else " (not in phase2_manifest.csv here)"))
    out(RULE)
    out("Every answer (all its runs: yes / no, or 2 of 3 yes (Y Y .*) oldest first, * forced; run numbers as in")
    out("yes_papers.txt, \"every run\"):")
    if paper in rec.special:
        out("Phase 1:")
        answer_lines(rec, rec.special[paper], out, paper)
    else:
        out("Phase 1: no finished run%s decided it." % rec.filter_text())
    blocks = [rec.special[paper]] if paper in rec.special else []
    for ph in phase:
        if paper in rec.dec[ph]:
            out("")
            out("Phase %s:" % ph)
            answer_lines(rec, rec.dec[ph][paper], out, paper)
            blocks.append(rec.dec[ph][paper])
    for by in blocks:
        for c in rec.in_order(by):
            runs = by[c]
            for i, (answer, run_id) in enumerate(runs, 1):
                print_raw(rec, c, answer, run_id, paper, out, "" if len(runs) == 1 else "run %d of %d: " % (i, len(runs)))
    out("")


def show_seed(rec, paper, all_answers):
    """a Phase 1 seed paper: every answer's decisions, then what each answer wrote when it was wrong (all_answers:
    every time)"""
    by, truth = rec.seed[paper], rec.truth.get(paper)
    say(RULE)
    say("PAPER %s   a Phase 1 seed paper: the coders called it %s (recall/seed_phase_one_test/%s/%s.pdf)%s"
        % (paper, short(truth), "yes_relevant_seed" if truth == YES else "not_relevant_seed", paper,
           "; numbered by the seed-set list, not culling record %s" % paper if paper in SEED_LIST else ""))
    say(RULE)
    answer_lines(rec, by, say, paper)
    for c in rec.in_order(by):
        runs = by[c]
        for i, (answer, run_id) in enumerate(runs, 1):
            if answer != truth or all_answers:
                print_raw(rec, c, answer, run_id, paper, say,
                          "" if len(runs) == 1 else "run %d of %d: " % (i, len(runs)))
    say("")


def show_paper(rec, paper, all_answers):
    if paper in rec.seed:
        show_seed(rec, paper, all_answers)
    found = paper in rec.seed
    if paper in rec.specials:
        show_special(rec, paper)
        found = True
    for ph in PHASES:
        by = rec.dec[ph].get(paper)
        if not by or paper in rec.specials:
            continue
        found = True
        ranked = dict((r["paper number"], r) for r in rec.ranked(ph))
        info = rec.titles.get(paper, {})
        say(RULE)
        say("PAPER %s   Phase %s (%s), batch %s" % (paper, ph, PHASE_NAMES[ph], info.get("batch") or "?"))
        for x in wrap(info.get("title") or "(title not in phase2_manifest.csv)", lead="   "):
            say(x)
        say("   %s   %s   PDF: %s/%s.pdf" % (" ".join(x for x in (info.get("venue", ""), info.get("year", "")) if x)
                                            or "-", doi_link(info.get("doi")) or "(no DOI)", PDF_DIR, paper))
        r = ranked.get(paper)
        if r:
            say("   %d of %s, %d of %s said yes: rank %d of the %s of Phase %s that any model called relevant"
                % (r["models_yes"], plural(r["models_decided"], "model"), r["answers_yes"],
                   plural(r["answers"], "answer"), r["rank"], plural(len(ranked), "paper"), ph))
        else:
            say("   no model called it relevant (%s)" % plural(len(by), "answer"))
        say(RULE)
        answer_lines(rec, by, say, paper)
        for c in rec.in_order(by):
            runs = by[c]
            for i, (answer, run_id) in enumerate(runs, 1):
                if answer == YES or all_answers:
                    print_raw(rec, c, answer, run_id, paper, say,
                              "" if len(runs) == 1 else "run %d of %d: " % (i, len(runs)))
        say("")
    if not found:
        say("[YES PAPERS] paper %s: no answer in the records%s: not a Phase 1 seed or special paper, and no finished "
            "Phase 3 or 4 run decided it (Phase 3 = batch 1, Phase 4 = batches 2-6)" % (paper, rec.filter_text()))
    return found


def final_test(runs_dir):
    """THE FINAL TEST for the top of the report: final_test_report.py's top_block() (next to this script; it reads the
    same runs_dir), with "error": ''. When it cannot be read (no final_decision_test.csv, or an error), "error" says
    why in a few words (no paths: the report is saved) and the rest is empty"""
    try:
        if not (HERE / FINAL_TEST).is_file():
            raise SystemExit("%s is not next to yes_papers.py" % FINAL_TEST)
        spec = importlib.util.spec_from_file_location("final_test_report", str(HERE / FINAL_TEST))
        ft = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ft)
        block = ft.Report(runs_dir).top_block()
    except SystemExit as e:                         # final_test_report.py's own message: no final_decision_test.csv
        why = str(e.code) if e.code not in (None, 0) else "it stopped"
        block = {"error": why.replace("[FINAL TEST] ", "")}
    except Exception as e:                          # any other error: the report goes on without the final test
        block = {"error": "%s: python3 %s shows it in full" % (type(e).__name__, FINAL_TEST)}
    else:
        block["error"] = ""
    if block["error"]:
        block.update({"rule": [], "short": [], "answers": [], "settled": False, "picked": False, "papers": [],
                      "who": "", "rule_words": "", "label": PHASE_LABEL["5"]})
    return block


def main():
    ap = argparse.ArgumentParser(description="the report of the recall check: the papers to read (THE FINAL TEST, "
                                             "final_test_report.py: its pick on the 80-60 test and its 1090 papers), "
                                             "the backup result (this report's own rule: the "
                                             "best prompt v8 answer by balanced accuracy, at least 95%, and the "
                                             "1090 papers it called relevant), models, the 20-20 results, "
                                             "the special papers, the papers called relevant in Phases 3 and 4, and "
                                             "every variation tried (README_relevance.md)")
    ap.add_argument("--runs-dir", default=str(HERE / "relevance_runs"),
                    help="the relevance_runs/ folder to read (default: %(default)s)")
    ap.add_argument("--out-dir", default="", help="where the report and the other files go (default: --runs-dir; with "
                                                  "--prompt or --version, or another rule (--top-prompt, --rank, "
                                                  "--top-answers, --min-balanced): a folder of their own in it)")
    ap.add_argument("--top-answers", type=int, default=TOP_ANSWERS,
                    help="the rule: of the answers of --top-prompt with a 1090 run (a model with its settings, in one "
                         "test: zero-shot and few-shot count apart), take the N best by --rank in a single 20-20 run "
                         "(their best run, not the mean; ties with the N-th taken too) and read the 1090 papers each "
                         "called relevant in its own test; N also sets how many of the best on the 20-20 are checked "
                         "for a missing 1090 run, and the size of the 5450 list (0: none; default: %(default)s)")
    ap.add_argument("--rank", choices=RANKS, default=RANKS[0],
                    help="what ranks the answers for the rule, in each one's best single 20-20 run: balanced: "
                         "balanced accuracy, the mean of sensitivity and specificity (scikit-learn's, from "
                         "run_history.csv), then sensitivity, then specificity; or sensitivity, then specificity "
                         "(default: %(default)s)")
    ap.add_argument("--top-prompt", default=None, metavar="vN|all",
                    help="the prompt version whose answers the rule ranks (all: every version; default: --prompt's, "
                         "else " + RULE_PROMPT + ")")
    ap.add_argument("--min-balanced", type=float, default=MIN_BALANCED, metavar="P",
                    help="the rule's floor: it takes only answers whose best single 20-20 run has a balanced accuracy "
                         "of at least P percent (0: no floor; default: %(default)s)")
    ap.add_argument("--phase", choices=["3", "4", "all"], default="all",
                    help="print the papers of one phase only (default: both); the files always hold both")
    ap.add_argument("--min-models", type=int, default=1,
                    help="print only the papers at least this many models called relevant (default: 1)")
    ap.add_argument("--top", type=int, default=15, help="print the first N papers per phase (0: all; default: 15)")
    ap.add_argument("--paper", default="", metavar="N[,N]",
                    help="show these papers in full: every answer, and what each model that said yes wrote")
    ap.add_argument("--all-answers", action="store_true", help="with --paper: what the models that said no wrote too")
    ap.add_argument("--version", default="", help="count only this version-model-build-number (default: all)")
    ap.add_argument("--prompt", default="", help="count only this prompt version, e.g. v1 (default: all)")
    ap.add_argument("--bars", choices=["auto", "blocks", "ascii"], default="auto",
                    help="the bar charts: blocks, ascii (#), or auto: blocks in the saved files, and here blocks if "
                         "this shell's locale is UTF-8, else # (default: auto)")
    a = ap.parse_args()
    if a.top < 0 or a.min_models < 1 or a.top_answers < 0:
        ap.error("--top and --top-answers must be 0 or more and --min-models 1 or more")
    if not 0 <= a.min_balanced <= 100:
        ap.error("--min-balanced must be from 0 to 100 (a percentage)")
    top_prompt = a.top_prompt if a.top_prompt is not None else (a.prompt or RULE_PROMPT)
    top_prompt = "" if top_prompt == "all" else top_prompt
    rec = Records(Path(a.runs_dir).expanduser().resolve(), a.version, a.prompt, a.rank, top_prompt, a.min_balanced)
    try:
        if a.paper:
            papers = [x.strip() for x in a.paper.split(",") if x.strip()]
            found = [show_paper(rec, p, a.all_answers) for p in papers]
            sys.stdout.flush()
            return 0 if all(found) else 1
        file_blocks = a.bars != "ascii"
        term_blocks = a.bars == "blocks" or (a.bars == "auto" and utf8_locale())
        own = [x for x in ("version-" + a.version if a.version else "", "prompt-" + a.prompt if a.prompt else "",
                           "rank-" + a.rank if a.rank != RANKS[0] else "",
                           "top-prompt-" + (top_prompt or "all") if top_prompt != (a.prompt or RULE_PROMPT) else "",
                           "top-answers-%d" % a.top_answers if a.top_answers != TOP_ANSWERS else "",
                           "min-balanced-" + pct(a.min_balanced).rstrip("%")
                           if abs(a.min_balanced - MIN_BALANCED) > 1e-9 else "") if x]
        if not own:                                 # the full report: THE FINAL TEST at its top
            rec.final = final_test(rec.runs_dir)
        if a.out_dir:
            out_dir = Path(a.out_dir).expanduser().resolve()
        elif own:                                   # a filtered report, or another rule's, never replaces the full one
            out_dir = rec.runs_dir / ("yes_papers_" + "_".join(own))
        else:
            out_dir = rec.runs_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        full = rec.report(file_blocks, n_best=a.top_answers)
        write_text(out_dir / "yes_papers.txt", full)
        write_text(out_dir / "yes_papers.md", full)
        write_text(out_dir / "yes_papers_details.txt", rec.details())
        write_text(out_dir / "prompts.txt", rec.prompts_file())
        specials = rec.specials
        wrote = ["WHAT EACH ANSWER WROTE ABOUT THE SPECIAL PAPERS (%s), RUN BY RUN   (%s; from %s; %s)"
                 % (", ".join(specials) or "none", time.strftime("%Y-%m-%d %H:%M"), rec.shown_dir,
                    "counting only %s" % rec.chosen if rec.chosen else "all finished runs, no filter"),
                 "How each model decided them: yes_papers.txt, \"the 2 special papers\". Phase 1 first, then Phases 3 "
                 "and 4 (a special paper in their batches).", ""]
        for p in specials:
            show_special(rec, p, wrote.append)
        if not specials:
            wrote.append("(no Phase 1 run decided a special paper)")
        write_text(out_dir / "special_papers.txt", wrote)
        csv_rows = [r for ph in PHASES for r in rec.ranked(ph)]
        columns = CSV_COLUMNS + [rec.label(c) for c in rec.in_order(set(c for ph in PHASES
                                                                         for c in rec.answers_of(ph)))]
        saved = [(csv_rows, "yes_papers.csv", columns), (rec.special_rows(), "special_papers.csv", SPECIAL_COLUMNS),
                 (rec.phase1_rows(), "phase1_metrics.csv", PHASE1_COLUMNS),
                 (rec.run_rows_csv(), "phase1_runs.csv", RUN_COLUMNS), (rec.runs_csv(), "runs.csv", RUNS_COLUMNS)]
        if a.top_answers:
            saved.insert(0, (rec.top_rows(a.top_answers), "top_papers.csv", TOP_COLUMNS))
        if rec.final:                               # only a header until the final test picks an answer for good
            saved.insert(0, (rec.final_rows(), FINAL_CSV, FINAL_COLUMNS))
        for rows, name, cols in saved:
            for r in rows:
                r["counted"] = rec.chosen or "all finished runs"
            write_csv(out_dir / name, rows, cols)
        same = a.top == 0 and a.min_models == 1 and a.phase == "all" and term_blocks == file_blocks
        shown = full if same else rec.report(term_blocks, a.top, a.min_models, a.phase, a.top_answers)
        for line in shown:
            say(line)
        say("")
        for line in rec.end_lines(a.top_answers):  # the papers to read, again where the printing ends
            say(line)
        for line in wrap("[SAVED] in %s: yes_papers.txt (this report, every paper; yes_papers.md: the same), "
                         "yes_papers_details.txt (the tables behind it), prompts.txt (the prompts as sent), "
                         "special_papers.txt (what each answer wrote about %s); for a spreadsheet %syes_papers.csv, "
                         "phase1_metrics.csv, phase1_runs.csv, special_papers.csv, runs.csv" % (
                             out_dir, " and ".join(specials) or "the special papers", rec.csv_words(a.top_answers)),
                         rest="        "):
            say(line)
        if a.bars == "auto" and not term_blocks:
            say("[NOTE] bars of # here: this shell's locale is not UTF-8 (--bars blocks: blocks); the saved files have "
                "blocks")
        sys.stdout.flush()
    except BrokenPipeError:                         # the output piped into head or less, which quit early
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
    return 0


if __name__ == "__main__":
    sys.exit(main())
