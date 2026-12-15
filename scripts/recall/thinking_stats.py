#!/usr/bin/env python3
"""
thinking_stats.py -- how much the model thought: per run folder and test (with the prompt version and the model
label), from each run's raw_outputs.jsonl and, once the run has finished, its results.csv (the ground truth).
It writes no file; no GPU, no packages: plain Python 3.6 (the QUEST login node's python3 is enough).

  python3 thinking_stats.py                                  # every run in relevance_runs/ (phase1/, 3/, 4/, 5/)
  python3 thinking_stats.py relevance_runs                   # the same
  python3 thinking_stats.py relevance_runs/phase3            # the Phase 3 runs only
  python3 thinking_stats.py relevance_runs/phase4            # the Phase 4 runs only
  python3 thinking_stats.py relevance_runs/phase5            # the Phase 5 runs only (the final-decision test)
  python3 thinking_stats.py relevance_runs/phase1/<run id>   # one run (give several folders for several runs)
  python3 thinking_stats.py relevance_runs --examples 3      # + the start of the reply of 3 false negatives per test

PER RUN FOLDER AND TEST (and prompt version: a run of several, such as --prompt all, gets one block per version)
  papers; the output tokens of the first generation (out_tokens_1: the thinking + the answer) p10 / median / p90 /
  max; the thinking characters (median); papers with no thinking; finish reasons (length = the thinking used all of
  its room); how the answer came (thinking = the answer at the end of the model's own reply; constrained after
  thinking = the two-phrase fallback); the forced continuations of the thinking (think_forced / think_rounds;
  absent = 0); the answers.
  A finished run (results.csv with the ground truth) also gets the same lengths by outcome: true positive, false
  negative, true negative, false positive (a reply without a valid answer counts as wrong, as in metrics.txt), and
  the list of its false negatives and false positives with their output tokens. Phases 3, 4: the coders voted every
  paper not relevant, so there is no true positive or false negative there; a false positive is a paper the model
  flags (to re-check by hand).
  At the end: one summary line per run folder and test, then the same pooled per phase, model label, prompt version
  and test (when one of them has several runs).

  --examples N   also print the first 600 characters of raw_1 (the model's reply, its thinking first) of N false
                 negatives per run and test; for a test whose ground truth has no relevant paper (Phases 3, 4): of N
                 papers the model flagged; for a run without results.csv (not finished): of its first N papers.

The prompt version: results.csv's prompt-version column; for a run without results.csv, the line's own "prompt"
(a short label such as v2) or run_config.json's; absent = v1 (the runs from before there were prompt versions).
The model label: results.csv's ML-model-used (e.g. "Qwen/Qwen3.8-27B [think-more 1000]"), else run_config.json's.
A paper decided twice in one run (the same test and prompt version: a resumed run) counts once, its last line.
raw_outputs.jsonl may still be written while this reads it: a half-written last line is skipped (and counted).
"""

import argparse
import collections
import csv
import json
import math
import sys
import textwrap
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
YES = "yes, is relevant"
NO = "no, not relevant"
SPECIAL = "seed_special"
EXAMPLE_CHARS = 600
MAIN = ["TP", "FN", "TN", "FP"]
OUTCOME_NAMES = [("TP", "true positive"), ("FN", "false negative"), ("TN", "true negative"),
                 ("FP", "false positive"), ("special", "seed_special (not scored)"),
                 ("nogt", "no ground truth"), ("missing", "not in results.csv")]
WIDTH = 116                # where the lists of papers wrap
LIST_MAX = 40               # false positives listed at most (Phase 3 can flag many)


def say(text=""):
    """print, also where the terminal cannot show every character (Python 3.6 with LANG=C writes ASCII only)"""
    try:
        print(text)
    except UnicodeEncodeError:
        enc = getattr(sys.stdout, "encoding", None) or "ascii"
        print(text.encode(enc, "replace").decode(enc, "replace"))


def read_csv(path):
    """(rows, columns); ([], []) if there is no such file. A half-written last row has None for its missing cells."""
    if not path.is_file():
        return [], []
    with open(str(path), newline="", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        return rows, list(reader.fieldnames or [])


def read_json(path):
    try:
        with open(str(path), encoding="utf-8") as f:
            d = json.load(f)
    except (IOError, OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def read_jsonl(path):
    """(records, unreadable lines). Split on newline bytes only (a reply may hold U+2028 and the like, which
    str.splitlines() would also split on). A line that is no JSON object -- the last one, half-written while the run
    is going, or a line cut when a job was stopped -- is skipped and counted."""
    with open(str(path), "rb") as f:
        raw = f.read()
    recs, bad = [], 0
    for chunk in raw.split(b"\n"):
        line = chunk.decode("utf-8", "replace").strip()
        if not line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(d, dict):
            recs.append(d)
        else:
            bad += 1
    return recs, bad


def num_key(s):
    s = str(s)
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def to_int(x):
    """a count from a JSON value: true = 1; absent, empty or not a number = 0"""
    if isinstance(x, bool):
        return int(x)
    try:
        return int(float(x))
    except (TypeError, ValueError, OverflowError):
        return 0


def short_label(x, test=""):
    """a prompt-version label such as 'v2': a short one-line string, a dict's value for this test, or a list of one;
    else '' (also for 'all' and comma lists such as 'v1,v3', which name several versions)"""
    if isinstance(x, dict):
        x = x.get(test)
    if isinstance(x, (list, tuple)) and len(x) == 1:
        x = x[0]
    if isinstance(x, str):
        x = x.strip()
        if 0 < len(x) <= 40 and "\n" not in x and "," not in x and x.lower() != "all":
            return x
    return ""


def prompt_of(row):
    """a results.csv row's prompt version; empty or no such column = v1"""
    return (row.get("prompt-version") or "").strip() or "v1"


def pick_row(rows, label, has_pv):
    """the results.csv row of one raw_outputs.jsonl line, among the rows of its test and paper (a run of several
    prompt versions has one per version): the row of the line's own prompt version; a line without one: the only
    row; None if there is no such row"""
    if label and has_pv:
        for row in rows:
            if prompt_of(row) == label:
                return row
        return None
    return rows[0] if len(rows) == 1 else None


def quantile(xs, tenths):
    """xs sorted; the quantile at tenths/10, by linear interpolation between the closest ranks (numpy's default),
    with the rank computed exactly (no float error at a .5); None if xs is empty"""
    if not xs:
        return None
    lo, rest = divmod((len(xs) - 1) * tenths, 10)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * rest / 10.0


def fmt(x):
    """a whole number with thousands separators (a .5 rounds up); '-' for None"""
    return "-" if x is None else format(int(math.floor(x + 0.5)), ",")


def counted(values):
    """'stop 1,088, length 2': the most frequent first"""
    c = collections.Counter(values)
    return ", ".join("%s %s" % (k, format(v, ",")) for k, v in sorted(c.items(), key=lambda kv: (-kv[1], str(kv[0]))))


def wrap(head, items, indent, sep=","):
    """head + the items, separated by sep, wrapped at WIDTH"""
    lines, line = [], head
    for i, it in enumerate(items):
        piece = it + (sep if i < len(items) - 1 else "")
        if len(line) + 1 + len(piece) > WIDTH and line.strip():
            lines.append(line)
            line = " " * indent + piece
        else:
            line = line + " " + piece
    lines.append(line)
    return lines


def stats(recs):
    outs = sorted(r["out"] for r in recs)
    thinks = sorted(r["think"] for r in recs)
    return {"n": len(recs), "p10": quantile(outs, 1), "median": quantile(outs, 5), "p90": quantile(outs, 9),
            "max": outs[-1] if outs else None, "think": quantile(thinks, 5),
            "blank": sum(1 for r in recs if r["blank"]),
            "forced": sum(1 for r in recs if r["forced"] > 0)}


def answer_name(said):
    return "yes" if said == YES else "no" if said == NO else "no valid answer"


# ---- the run folders ----------------------------------------------------------------------------------------------

def find_runs(paths):
    """the run folders (those with a raw_outputs.jsonl): a run folder itself, or the runs in a runs dir's phase1/,
    phase3/, phase4/ and phase5/, or in a folder of runs (such as relevance_runs/phase3)"""
    found, seen = [], set()
    for p in paths:
        p = Path(p).expanduser().resolve()
        if (p / "raw_outputs.jsonl").is_file():
            runs = [p]
        elif p.is_dir():
            parents = [q for q in (p / "phase1", p / "phase3", p / "phase4", p / "phase5") if q.is_dir()] or [p]
            runs = [d for q in parents for d in sorted(q.iterdir())
                    if d.is_dir() and (d / "raw_outputs.jsonl").is_file()]
            if not runs:
                say("[WARN] no run folder (one with raw_outputs.jsonl) in %s" % p)
        else:
            say("[WARN] %s: no such folder" % p)
            runs = []
        for d in runs:
            if d not in seen:
                seen.add(d)
                found.append(d)
    return found


def phase_of(run_dir, cfg):
    """run_config.json's phase, else the run id (p1_, p3_, p4_, p5_...), else its folder (phase1/ ... phase5/)"""
    try:
        return int(cfg.get("phase"))
    except (TypeError, ValueError):
        pass
    if run_dir.name[:3] in ("p1_", "p3_", "p4_", "p5_"):
        return int(run_dir.name[1])
    if run_dir.parent.name in ("phase1", "phase3", "phase4", "phase5"):
        return int(run_dir.parent.name[-1])
    return 0


def id_parts(run_id):
    """(version, model) from a run id p<phase>_<version>_<model>[_batch..]_<stamp>; ('', '') if it is not one"""
    parts = run_id.split("_")
    if len(parts) >= 4 and parts[0] in ("p1", "p3", "p4", "p5"):
        return parts[1], parts[2] + " (from the run id)"
    return "", ""


def cfg_model(cfg, test, run_id):
    for k in ("model_label", "ML-model-used"):
        if isinstance(cfg.get(k), str) and cfg[k]:
            return cfg[k]
    s = cfg.get("settings")
    s = s.get(test) if isinstance(s, dict) else None
    if isinstance(s, dict) and s.get("model"):
        return str(s["model"])
    ms = cfg.get("model_settings")
    if isinstance(ms, dict) and ms.get("hf_id"):
        return str(ms["hf_id"])
    return id_parts(run_id)[1] or "?"


def cfg_prompt(cfg, test):
    s = cfg.get("settings")
    s = s.get(test) if isinstance(s, dict) else None
    for src in ((s if isinstance(s, dict) else {}), cfg):
        for k in ("prompt-version", "prompt_version", "prompt"):
            v = short_label(src.get(k), test)
            if v:
                return v
    return ""


def norm(d, default_test):
    """one raw_outputs.jsonl line, with only what is needed here (the first 600 characters of raw_1)"""
    raw = d.get("raw_1")
    raw = raw if isinstance(raw, str) else ("" if raw is None else str(raw))
    think = to_int(d.get("thinking_chars"))
    end = raw.rfind("</think>")
    prompt = ""
    for k in ("prompt", "prompt_version", "prompt-version"):
        prompt = short_label(d.get(k))
        if prompt:
            break
    paper = d.get("paper")
    return {"test": str(d.get("test") or default_test), "paper": "" if paper is None else str(paper),
            "out": to_int(d.get("out_tokens_1")), "think": think,
            # no thinking: thinking_chars 0, or nothing but white space before </think>
            "blank": think == 0 or (end >= 0 and not raw[:end].replace("<think>", "").strip()),
            "finish": str(d.get("finish_1") or "") or "none", "how": str(d.get("how") or "") or "none",
            "answer": d.get("answer") if isinstance(d.get("answer"), str) else "",
            "forced": to_int(d.get("think_forced")), "rounds": to_int(d.get("think_rounds")),
            "prompt": prompt, "head": raw[:EXAMPLE_CHARS], "chars": len(raw)}


def outcome_of(row, said):
    if row is None:
        return "missing"
    truth = row.get("ground-truth") or ""
    if truth == YES:
        return "TP" if said == YES else "FN"
    if truth == NO:
        return "TN" if said == NO else "FP"
    if truth == SPECIAL:
        return "special"
    return "nogt"


def load_run(run_dir):
    cfg = read_json(run_dir / "run_config.json")
    tests_cfg = [str(t) for t in (cfg.get("tests") or []) if t] if isinstance(cfg.get("tests"), list) else []
    lines, bad = read_jsonl(run_dir / "raw_outputs.jsonl")
    by_key, dup = {}, 0
    for d in lines:
        r = norm(d, tests_cfg[0] if tests_cfg else "")
        k = (r["test"], r["prompt"], r["paper"])     # a run of several prompt versions: one line per version
        if k in by_key:
            dup += 1
        by_key[k] = r                      # the last line of a paper counts (as when relevance_qwen.py resumes)
    rows, cols = read_csv(run_dir / "results.csv")
    has_gt = bool(rows) and "ground-truth" in cols
    has_pv = "prompt-version" in cols
    gt, model_of, version_of = collections.defaultdict(list), {}, {}
    for row in rows:
        t = row.get("test") or ""
        gt[(t, str(row.get("paper number") or ""))].append(row)
        if row.get("ML-model-used") and t not in model_of:
            model_of[t] = row["ML-model-used"]
        if row.get("version-model-build-number") and t not in version_of:
            version_of[t] = row["version-model-build-number"]
    run_id = str(cfg.get("run_id") or run_dir.name)
    groups = collections.OrderedDict()
    for r in sorted(by_key.values(), key=lambda r: num_key(r["paper"])):
        t = r["test"]
        row = pick_row(gt.get((t, r["paper"])) or gt.get(("", r["paper"])) or [], r["prompt"], has_pv)
        r["said"] = ((row.get("machine-output") if row else "") or r["answer"] or "")
        r["truth"] = (row.get("ground-truth") or "") if row else ""
        r["outcome"] = outcome_of(row, r["said"]) if has_gt else ""
        if row is not None and has_pv:
            prompt = prompt_of(row)
        else:
            prompt = r["prompt"] or cfg_prompt(cfg, t) or "v1"
        model = model_of.get(t) or model_of.get("") or cfg_model(cfg, t, run_id)
        version = (version_of.get(t) or version_of.get("") or str(cfg.get("version") or "")
                   or id_parts(run_id)[0] or "?")
        groups.setdefault((t, prompt, model, version), []).append(r)
    order = {t: i for i, t in enumerate(tests_cfg)}
    keys = sorted(groups, key=lambda k: (order.get(k[0], len(order)), k[0], k[1], k[2], k[3]))
    started = str(cfg.get("started") or "")
    return {"dir": run_dir, "id": run_id, "cfg": cfg, "phase": phase_of(run_dir, cfg),
            "groups": [(k, groups[k]) for k in keys], "bad": bad, "dup": dup, "has_results": bool(rows),
            "has_gt": has_gt, "n_papers": to_int(cfg.get("n_papers")), "sort": started or run_dir.name}


# ---- printing -----------------------------------------------------------------------------------------------------

def outcome_table(recs, show_forced):
    by = collections.defaultdict(list)
    for r in recs:
        by[r["outcome"]].append(r)
    head = ("    %-28s %6s %8s %8s %8s %8s %13s %12s"
            % ("by outcome", "papers", "out p10", "median", "p90", "max", "think median", "no thinking"))
    lines = [head + ("  %6s" % "forced" if show_forced else "")]
    for key, name in OUTCOME_NAMES:
        rs = by.get(key, [])
        if not rs and key not in MAIN:
            continue
        s = stats(rs)
        inv = sum(1 for r in rs if r["said"] not in (YES, NO))
        line = ("      %-26s %6d %8s %8s %8s %8s %13s %12d"
                % (name, s["n"], fmt(s["p10"]), fmt(s["median"]), fmt(s["p90"]), fmt(s["max"]), fmt(s["think"]),
                   s["blank"]))
        if show_forced:
            line += "  %6d" % s["forced"]
        if inv and key in MAIN:
            line += "   (%d without a valid answer: counted as wrong)" % inv
        lines.append(line)
    return lines, by


def paper_list(rs):
    return ["%s (%s%s)" % (r["paper"], format(r["out"], ","), "" if r["said"] in (YES, NO) else ", no valid answer")
            for r in rs]


def print_examples(n, rs, what):
    total = len(rs)
    rs = rs[:n]
    if not rs:
        say("    examples: no %s" % what)
        return
    say("    examples: %s %s of %s (the first %d characters of raw_1):"
        % (what, "1" if len(rs) == 1 else "1-%d" % len(rs), format(total, ","), EXAMPLE_CHARS))
    for r in rs:
        info = ["out_tokens_1 %s" % format(r["out"], ","), "thinking %s characters" % format(r["think"], ","),
                "finish %s" % r["finish"], "how %s" % r["how"], "said %s" % answer_name(r["said"])]
        if r["truth"]:
            info.append("truth %s" % ("yes" if r["truth"] == YES else "no" if r["truth"] == NO else r["truth"]))
        if r["forced"] or r["rounds"]:
            info.append("think_forced %d, think_rounds %d" % (r["forced"], r["rounds"]))
        if r["chars"] > EXAMPLE_CHARS:
            info.append("raw_1 has %s characters" % format(r["chars"], ","))
        for line in wrap("      --- paper %s:" % r["paper"], info, 10):
            say(line)
        text = r["head"].replace("\r", "")
        for line in (text.split("\n") if text.strip() else ["(raw_1 is empty)"]):
            for part in (textwrap.wrap(line, WIDTH - 8) or [""]):
                say("        " + part)
        if r["chars"] > EXAMPLE_CHARS:
            say("        [...]")


def print_run(run, examples):
    say("=" * WIDTH)
    flags = []
    if run["cfg"].get("smoke"):
        flags.append("[SMOKE TEST]")
    if run["cfg"].get("mock"):
        flags.append("[MOCK: random answers, no model]")
    say("phase %s  %s%s" % (run["phase"] or "?", run["id"], "   " + " ".join(flags) if flags else ""))
    say("         %s" % run["dir"])
    if run["has_gt"]:
        say("         finished: results.csv with the ground truth (outcomes below)")
    elif run["has_results"]:
        say("         results.csv has no ground-truth column: no outcomes")
    else:
        say("         no results.csv (the run has not finished, or it stopped): no ground truth; the papers decided "
            "so far")
    if run["bad"]:
        say("         %d unreadable line(s) in raw_outputs.jsonl skipped (half-written: the run is writing, or was "
            "stopped)" % run["bad"])
    if run["dup"]:
        say("         %d paper(s) decided twice (a resumed run): the last line counts" % run["dup"])
    if not run["groups"]:
        say("  no paper decided yet")
        return
    show_forced = any(r["forced"] for _, rs in run["groups"] for r in rs)
    for (test, prompt, model, version), rs in run["groups"]:
        s = stats(rs)
        of = ""
        if run["n_papers"] and run["n_papers"] != s["n"]:
            of = " (of %s in the run)" % format(run["n_papers"], ",")
        say("")
        say("  %s   prompt %s   %s   (version %s):  %s papers%s"
            % (test or "?", prompt, model, version, format(s["n"], ","), of))
        say("    output tokens of the first generation: p10 %s, median %s, p90 %s, max %s"
            % (fmt(s["p10"]), fmt(s["median"]), fmt(s["p90"]), fmt(s["max"])))
        say("    thinking: median %s characters; no thinking: %d paper(s)" % (fmt(s["think"]), s["blank"]))
        say("    finish reasons: %s" % counted(r["finish"] for r in rs))
        say("    how the answer came: %s" % counted(r["how"] for r in rs))
        forced = [r["forced"] for r in rs if r["forced"]]
        rounds = [r["rounds"] for r in rs if r["rounds"]]
        if forced or rounds:
            parts = []
            for name, vals in (("think_forced", forced), ("think_rounds", rounds)):
                if vals:
                    parts.append("%s > 0 for %d of %d papers (values %s)"
                                 % (name, len(vals), len(rs),
                                    ", ".join("%d: %d" % kv for kv in sorted(collections.Counter(vals).items()))))
                else:
                    parts.append("%s: absent or 0 for every paper" % name)
            for line in wrap("    forced continuations of the thinking:", parts, 6, ";"):
                say(line)
        else:
            say("    forced continuations of the thinking: none (think_forced and think_rounds absent or 0)")
        say("    answers: %s" % counted(answer_name(r["said"]) for r in rs))
        if run["has_gt"]:
            lines, by = outcome_table(rs, show_forced)
            for line in lines:
                say(line)
            truths = set(r["truth"] for r in rs)
            no_relevant = NO in truths and YES not in truths
            if no_relevant:
                say("    %s: the coders voted every paper not relevant, so there is no true positive or false "
                    "negative;" % ("Phase %d" % run["phase"] if run["phase"] in (3, 4) else
                                   "no relevant paper in this ground truth"))
                say("    a false positive is a paper the model flags (to re-check by hand).")
            fns, fps = by.get("FN", []), by.get("FP", [])
            if not no_relevant:
                for line in wrap("    false negatives (%d), paper (output tokens):" % len(fns),
                                 paper_list(fns) or ["none"], 6):
                    say(line)
            head = "    false positives%s (%d), paper (output tokens):" % (
                " = flagged" if no_relevant else "", len(fps))
            items = paper_list(fps[:LIST_MAX]) or ["none"]
            if len(fps) > LIST_MAX:
                items.append("... and %d more" % (len(fps) - LIST_MAX))
            for line in wrap(head, items, 6):
                say(line)
            if examples:
                if no_relevant:
                    print_examples(examples, fps, "flagged papers (false positives)")
                else:
                    print_examples(examples, fns, "false negatives")
        elif examples:
            print_examples(examples, rs, "papers")


def summary(entries, first_label, first_width):
    """entries: (first column, test, prompt, records); one line each"""
    form = "%-*s  %-9s  %-6s  %6s  %7s %6s %6s  %9s  %-15s  %s"
    lines = [form % (first_width, first_label, "test", "prompt", "papers", "out p10", "median", "p90", "think med",
                     "TP/FN/TN/FP", "median out TP/FN/TN/FP")]
    for first, test, prompt, rs in entries:
        s = stats(rs)
        have = [r for r in rs if r["outcome"]]
        by = collections.defaultdict(list)
        for r in have:
            by[r["outcome"]].append(r)
        tally = "/".join(str(len(by[k])) for k in MAIN) if have else "-"
        med = "/".join(fmt(stats(by[k])["median"]) for k in MAIN) if have else "-"
        lines.append(form % (first_width, first, test, prompt, format(s["n"], ","), fmt(s["p10"]), fmt(s["median"]),
                             fmt(s["p90"]), fmt(s["think"]), tally, med))
    return lines


def main():
    ap = argparse.ArgumentParser(description="how much the model thought, per run folder and test "
                                             "(raw_outputs.jsonl + results.csv); writes no file")
    ap.add_argument("paths", nargs="*",
                    help="run folders, or a runs dir (its phase1/, phase3/, phase4/ and phase5/ runs), or a folder of "
                         "runs "
                         "(default: %s)" % (HERE / "relevance_runs"))
    ap.add_argument("--examples", type=int, default=0, metavar="N",
                    help="print the first %d characters of raw_1 of N false negatives per run and test (Phases 3, 4: "
                         "N flagged papers; a run without results.csv: its first N papers)" % EXAMPLE_CHARS)
    a = ap.parse_args()
    paths = a.paths or [str(HERE / "relevance_runs")]
    dirs = find_runs(paths)
    if not dirs:
        sys.exit("[THINKING] no run folder (one with raw_outputs.jsonl) in %s" % ", ".join(paths))
    runs = sorted((load_run(d) for d in dirs), key=lambda r: (r["phase"] or 9, r["sort"], r["id"]))

    say("THINKING STATS   (%s; %d run folder(s))" % (time.strftime("%Y-%m-%d %H:%M"), len(runs)))
    say("out = output tokens of the first generation (out_tokens_1: the thinking + the answer); p10 / median / p90:")
    say("      linear interpolation between ranks (numpy's default). think = thinking characters (thinking_chars).")
    say("no thinking = thinking_chars 0, or only white space before </think>. forced = papers with think_forced > 0.")
    say("TP / FN / TN / FP = true positive / false negative / true negative / false positive, from the run's")
    say("      results.csv (finished runs only); a reply without a valid answer counts as wrong, as in metrics.txt.")
    for run in runs:
        print_run(run, max(0, a.examples))

    # ---- one line per run folder and test, then pooled per phase, model label, prompt version and test ------------
    entries, pools = [], collections.OrderedDict()
    for run in runs:
        for (test, prompt, model, version), rs in run["groups"]:
            entries.append((run["id"], test, prompt, rs))
            pool = pools.setdefault((run["phase"], model, version, prompt, test), [[], []])
            pool[0].append(run["id"])
            pool[1].extend(rs)
    if not entries:
        return
    say("=" * WIDTH)
    say("SUMMARY: one line per run folder and test (out = output tokens of the first generation; think med = median")
    say("thinking characters; median out TP/FN/TN/FP = the median output tokens of each outcome; Phases 3, 4: FP = "
        "flagged)")
    for line in summary(entries, "run", max(20, max(len(e[0]) for e in entries))):
        say(line)
    if any(len(p[0]) > 1 for p in pools.values()):
        say("")
        say("POOLED per phase, model label, version, prompt version and test (several runs: a paper decided in 2 runs")
        say("counts twice; TP/FN/TN/FP from the runs with results.csv only)")
        rows = []
        for (phase, model, version, prompt, test), (ids, rs) in pools.items():
            first = "%s %s (%s) x%d run%s" % (phase or "?", model, version, len(ids), "" if len(ids) == 1 else "s")
            rows.append((first, test, prompt, rs))
        for line in summary(rows, "phase model (version) x runs", max(20, max(len(r[0]) for r in rows))):
            say(line)
    else:
        say("(pooled per phase, model label, prompt version and test: each has a single run here, so the lines "
            "above are all)")


if __name__ == "__main__":
    main()
