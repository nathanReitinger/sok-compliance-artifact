#!/usr/bin/env python3
"""
calibration_build.py -- builds calibration_test.csv, the calibration set of relevance_qwen.py --phase 6.
LAPTOP ONLY: it reads the release data, which is not on QUEST. It copies the 5 EXTRA papers' PDFs (below) to
calibration_extra/not_relevant/; the other PDFs are those of final_decision_test/ (already on QUEST). Every PDF's text
must already be in text_cache/.

THE RULE (fixed on 2026-12-13, before any Phase 6 run; no paper is picked by hand or by a model's answer, and no
model output is read):
  relevant      the final corpus: coded_papers.csv, coding_status "final corpus (84)", as in the final-decision
                test: 80 papers (left out: the few-shot examples 2 and 10257, 6132 without a PDF, 9573 whose PDF fails
                the readability check). The same 80 in both tests: the ranking is by sensitivity, so every answer
                is graded on the same relevant papers (and 2's PDF fails the readability check too)
  not relevant  ALL 45 papers the coders rejected after reading them in full (coding_status "excluded after full
                read: not relevant"). Not the 20-20's 20 not-relevant papers (voted out from the title and abstract,
                never read in full by the coders), and no paper of the 2023-2024 expansion.
                The final-decision test left 5 of the 45 out; here they are in (EXTRA below):
                  10218  the whole paper is a one-page extended abstract; its text is clean (the readability check
                         flags only its length)
                  9890   written in Portuguese with an English abstract; its text is clean (the check flags the
                         language)
                  495, 9964, 10732   few-shot examples (the few-shot prompt shows them, as relevant): in the
                         ZERO-SHOT test only. So the zero-shot test has 45 not-relevant papers, the few-shot test 42.
                Their PDFs (the coders' own, from <coding data folder>/papers/) are copied to calibration_extra/not_relevant/.
Four of the 45 (524, 5638, 5890, 6899) were relevant seeds of the 20-20 test, on which the prompts were developed.

WHERE FROM (read only):
  claude-misc/final_decision_test.csv                   every coded paper and every 20-20 paper: in the
                                                        final-decision test or not, and why (final_test_build.py)
  - release/repo/data/3_deep_coding/coded_papers.csv    the coders' decisions (coding_status): checked against it
  claude-misc/final_decision_test/<relevant|not_relevant>/<number>.pdf   each PDF's sha256 is checked
  <coding data folder>/papers/<number>.pdf                       the coders' PDFs of the EXTRA papers (copied, never changed)
  claude-misc/text_cache/<sha256>.json                  each PDF's text must be there (the runs read it from there)

WRITES (nothing else):
  claude-misc/calibration_test.csv    every row of final_decision_test.csv: in the calibration set or not, and why
                                      (columns: paper number, paper_id, in test, tests, ground-truth, why,
                                      coding_status, in 20-20, title, pdf, sha256, pages, words, readable,
                                      readability problems; tests = both or zero-shot; pdf is relative to claude-misc/)
  claude-misc/calibration_extra/not_relevant/<number>.pdf   copies of the EXTRA papers' PDFs

  python3 calibration_build.py --list       # the counts and the papers left out; writes nothing
  python3 calibration_build.py              # writes calibration_test.csv (stops if a different one is there)
  python3 calibration_build.py --replace    # writes it over a different earlier build

Python 3.6 or newer; standard library only; no regular expressions.
"""

import argparse
import csv
import hashlib
import io
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))                  # recall/claude-misc
BASE = os.path.dirname(os.path.dirname(HERE))                       # the folder that holds recall/ and "- release"/
CODED = os.path.join(BASE, "- release", "repo", "data", "3_deep_coding", "coded_papers.csv")
CODING_DONE = os.path.dirname(BASE)                                  # <coding data folder>: papers/<number>.pdf
FINAL_TEST = os.path.join(HERE, "final_decision_test.csv")
TEXT_CACHE = os.path.join(HERE, "text_cache")
OUT = os.path.join(HERE, "calibration_test.csv")
EXTRA_DIR = "calibration_extra/not_relevant"                        # relative to claude-misc/
# papers rejected after a full read that the final-decision test left out, and why they are in here
EXTRA = [("10218", "both", "the whole paper is a one-page extended abstract; its text is clean (the readability check "
                           "flags only its length)"),
         ("9890", "both", "written in Portuguese with an English abstract; its text is clean (the readability check "
                          "flags the language)"),
         ("495", "zero-shot", "a few-shot example (the few-shot prompt shows it as relevant): zero-shot test only"),
         ("9964", "zero-shot", "a few-shot example (the few-shot prompt shows it as relevant): zero-shot test only"),
         ("10732", "zero-shot", "a few-shot example (the few-shot prompt shows it as relevant): zero-shot test only")]

YES = "yes, is relevant"
NO = "no, not relevant"
FINAL = "final corpus (84)"
FULL_READ_NO = "excluded after full read: not relevant"
COLUMNS = ["paper number", "paper_id", "in test", "tests", "ground-truth", "why", "coding_status", "in 20-20", "title",
           "pdf", "sha256", "pages", "words", "readable", "readability problems"]
WANT = {YES: 80, NO: 45}                 # the rule's counts on 2026-12-13 (final_decision_test.csv of 2026-12-12)
WANT_FEW_SHOT_NO = 42                    # the few-shot test: without its 3 examples


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def num_key(s):
    return (0, int(s)) if s.isdigit() else (1, s)


def build():
    """The rows of calibration_test.csv, the PDFs to copy [(source, destination)] and the problems found."""
    problems, copies = [], []
    coded = {r["paper_id"]: r["coding_status"] for r in read_csv(CODED)}
    extra = dict((n, (tests, note)) for n, tests, note in EXTRA)
    rows = []
    for r in read_csv(FINAL_TEST):
        pid, status, in_final = r["paper_id"], r["coding_status"], r["in test"] == "yes"
        tests = "both"
        if pid.startswith("E"):
            problems.append("%s: an expansion paper in final_decision_test.csv (unexpected)" % pid)
        if pid in coded and coded[pid] != status:
            problems.append("%s: coding_status %r here, %r in coded_papers.csv" % (pid, status, coded[pid]))
        if pid not in coded and r["in 20-20"] != "not-relevant seed":
            problems.append("%s: not in coded_papers.csv and not a 20-20 not-relevant seed" % pid)
        if status == FINAL or status == FULL_READ_NO:
            want_gt = YES if status == FINAL else NO
            if in_final and r["ground-truth"] != want_gt:
                problems.append("%s: ground-truth %r, expected %r" % (pid, r["ground-truth"], want_gt))
            in_test = in_final
            why = r["why"]               # in: "final corpus" / "excluded after a full read"; out: why it is left out
            if r["paper number"] in extra:
                if in_final or status != FULL_READ_NO:
                    problems.append("%s: in EXTRA but %s" % (pid, "already in the final-decision test" if in_final
                                                             else "not rejected after a full read"))
                in_test, (tests, note) = True, extra[r["paper number"]]
                why = "excluded after a full read; " + note
        elif r["in 20-20"] == "not-relevant seed":
            in_test = False
            why = ("left out: a 20-20 not-relevant paper (voted out from the title and abstract at culling, not "
                   "read in full by the coders)")
        else:
            if in_final:
                problems.append("%s: in the final-decision test with coding_status %r (unexpected)" % (pid, status))
            in_test = False
            why = r["why"]
        pdf = r["pdf"]
        if pdf.startswith("claude-misc/"):
            pdf = pdf[len("claude-misc/"):]
        is_extra = in_test and r["paper number"] in extra
        if is_extra:                     # the coders' PDF (final_decision_test.csv: papers/<number>.pdf), copied here
            source = os.path.join(CODING_DONE, pdf)
            pdf = "%s/%s.pdf" % (EXTRA_DIR, r["paper number"])
            if not os.path.isfile(source):
                problems.append("%s: no PDF %s" % (pid, source))
            elif sha256_of(source) != r["sha256"]:
                problems.append("%s: %s is not the PDF of final_decision_test.csv (sha256 differs)" % (pid, source))
            else:
                copies.append((source, os.path.join(HERE, pdf)))
        row = {"paper number": r["paper number"], "paper_id": pid, "in test": "yes" if in_test else "no",
               "tests": tests if in_test else "",
               "ground-truth": (NO if is_extra else r["ground-truth"]) if in_test else "", "why": why,
               "coding_status": status, "in 20-20": r["in 20-20"], "title": r["title"], "pdf": pdf if in_test else "",
               "sha256": r["sha256"] if in_test else "", "pages": r["pages"], "words": r["words"],
               "readable": r["readable"], "readability problems": r["readability problems"]}
        if in_test and not is_extra:
            path = os.path.join(HERE, pdf)
            if not os.path.isfile(path):
                problems.append("%s: no PDF %s" % (pid, path))
            elif sha256_of(path) != r["sha256"]:
                problems.append("%s: %s is not the PDF of final_decision_test.csv (sha256 differs)" % (pid, pdf))
        if in_test:
            folder = os.path.basename(os.path.dirname(pdf))
            if folder != ("relevant" if row["ground-truth"] == YES else "not_relevant"):
                problems.append("%s: PDF in folder %s, ground-truth %r" % (pid, folder, row["ground-truth"]))
            if not os.path.isfile(os.path.join(TEXT_CACHE, r["sha256"] + ".json")):
                problems.append("%s: its text is not in text_cache/ (run pdf_text.py on its PDF with the Docling "
                                "python first)" % pid)
        rows.append(row)
    missing_extra = sorted(set(extra) - set(r["paper number"] for r in rows if r["in test"] == "yes"), key=num_key)
    if missing_extra:
        problems.append("EXTRA paper(s) not found in final_decision_test.csv: %s" % ", ".join(missing_extra))
    ids = [r["paper_id"] for r in rows]
    if len(set(ids)) != len(ids):
        problems.append("a paper_id is listed twice")
    numbers = [r["paper number"] for r in rows if r["in test"] == "yes"]
    if len(set(numbers)) != len(numbers):
        problems.append("a paper number is in the set twice")
    missing = sorted(set(coded) - set(ids))
    if missing:
        problems.append("%d paper(s) of coded_papers.csv not in final_decision_test.csv: %s" % (
            len(missing), ", ".join(missing[:10])))
    for gt, n in sorted(WANT.items()):
        got = sum(1 for r in rows if r["in test"] == "yes" and r["ground-truth"] == gt)
        if got != n:
            problems.append("%d papers %r in the set, the rule gave %d on 2026-12-13" % (got, gt, n))
    got = sum(1 for r in rows if r["in test"] == "yes" and r["ground-truth"] == NO and r["tests"] == "both")
    if got != WANT_FEW_SHOT_NO:
        problems.append("%d not-relevant papers in the few-shot test, the rule gave %d" % (got, WANT_FEW_SHOT_NO))
    rows.sort(key=lambda r: (r["in test"] != "yes", r["ground-truth"] != YES, num_key(r["paper number"])))
    return rows, copies, problems


def as_text(rows):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def report(rows):
    full = [r for r in rows if r["coding_status"] == FULL_READ_NO]
    print("THE CALIBRATION SET (relevance_qwen.py --phase 6)")
    print("  relevant:      %d (the final corpus: %d coded; left out: %s)" % (
        sum(1 for r in rows if r["in test"] == "yes" and r["ground-truth"] == YES),
        sum(1 for r in rows if r["coding_status"] == FINAL),
        "; ".join("%s (%s)" % (r["paper number"], r["why"][len("left out: "):])
                  for r in rows if r["coding_status"] == FINAL and r["in test"] != "yes")))
    print("  not relevant:  %d of the %d papers rejected after a full read (the few-shot test: %d)" % (
        sum(1 for r in full if r["in test"] == "yes"), len(full),
        sum(1 for r in full if r["in test"] == "yes" and r["tests"] == "both")))
    for r in full:
        if r["in test"] != "yes":
            print("                 left out: %s %s" % (r["paper number"], r["why"]))
        elif r["pdf"].startswith(EXTRA_DIR + "/"):
            print("                 %s (%s): %s" % (r["paper number"], r["tests"], r["why"]))
    print("  not used:      %d papers of the 20-20 (voted out from the title and abstract); %d other coding records "
          "(%s)" % (sum(1 for r in rows if r["in 20-20"] == "not-relevant seed"),
                    sum(1 for r in rows if r["coding_status"] not in (FINAL, FULL_READ_NO)
                        and r["in 20-20"] != "not-relevant seed"),
                    ", ".join(sorted(set(r["coding_status"] for r in rows if r["coding_status"] not in
                                         (FINAL, FULL_READ_NO) and r["in 20-20"] != "not-relevant seed")))))
    dev = [r["paper number"] for r in rows if r["in test"] == "yes" and r["ground-truth"] == NO
           and r["in 20-20"] == "relevant seed"]
    print("  note:          %d of the not-relevant papers were RELEVANT seeds of the 20-20 test (the prompts were "
          "developed on it): %s" % (len(dev), ", ".join(dev)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="the counts and the papers left out; write nothing")
    ap.add_argument("--replace", action="store_true", help="write over a different earlier build")
    a = ap.parse_args()
    rows, copies, problems = build()
    report(rows)
    if problems:
        sys.exit("[BUILD] stop: %d problem(s):\n  " % len(problems) + "\n  ".join(problems[:30]))
    if a.list:
        return
    for source, dest in copies:              # the EXTRA papers' PDFs: copied (the source is never changed)
        if os.path.isfile(dest) and sha256_of(dest) == sha256_of(source):
            continue
        if os.path.exists(dest) and not a.replace:
            sys.exit("[BUILD] %s is there and differs: add --replace to write over it" % dest)
        if not os.path.isdir(os.path.dirname(dest)):
            os.makedirs(os.path.dirname(dest))
        shutil.copy2(source, dest + ".tmp")
        os.replace(dest + ".tmp", dest)
        print("[BUILD] copied %s -> %s" % (os.path.basename(source), os.path.relpath(dest, HERE)))
    text = as_text(rows)
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8", newline="") as f:
            old = f.read()
        if old == text:
            print("[BUILD] %s is already this build: unchanged" % os.path.basename(OUT))
            return
        if not a.replace:
            sys.exit("[BUILD] %s is there and differs: add --replace to write over it" % os.path.basename(OUT))
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, OUT)
    print("[BUILD] wrote %s: %d rows, %d in the set" % (os.path.basename(OUT), len(rows),
                                                        sum(1 for r in rows if r["in test"] == "yes")))


if __name__ == "__main__":
    main()
