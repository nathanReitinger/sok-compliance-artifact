#!/usr/bin/env python3
"""
final_test_build.py -- builds the final-decision test (relevance_qwen.py --phase 5) from the coders' own decisions.
LAPTOP ONLY: it reads the release data and the coders' PDFs, which are not on QUEST.

THE RULE (fixed on 2026-12-12, before any run on this test; no paper is picked by hand or by a model's answer, and
no model output is read. 39 of the papers are the 20-20's, which every Phase 1 run decided and on which v4's text,
kept in v8 and v9, was developed; the other 101 are new to the prompts):
  relevant      every paper of the final corpus: coded_papers.csv, coding_status "final corpus (84)"
  not relevant  every paper the coders excluded after reading it in full: coding_status "excluded after full read:
                not relevant"; and the 20 not-relevant papers of the 20-20 (both coders voted them out from the title
                and abstract)
  left out      the 10 few-shot examples (the few-shot prompt shows them), papers without a PDF, PDFs that fail
                pdf_text.py's readability check (the same check a run makes), and every other coding status
                (judged from the abstract at the coding stage, published in 2023, the unofficial seed record)
So four of the 20-20's relevant seeds (524, 5638, 5890, 6899) are "not relevant" here: both coders excluded them
after a full read. Seed 65 is left out: published in 2023, so it got no relevance decision.

WHERE FROM (all read only; the PDFs are copied, never moved or changed):
  - release/repo/data/3_deep_coding/coded_papers.csv   the coders' decisions (from the column coding_status)
  - release/repo/data/2_culling/culling_decisions.csv  the title and culling decision of the 20 not-relevant seeds
  <coding data folder>/papers/<tool_file_id>.pdf                the PDFs the coders read (seed folders: the 20 not-relevant
                                                        seeds)
Paper numbers: the culling id (C6112 -> 6112). A seed-list paper (S id, files 0-14) keeps its seed-list number, as in
Phase 1 (S3 -> 3, S10 -> 10).

WRITES (nothing else):
  claude-misc/final_decision_test/relevant/<number>.pdf       the relevant papers of the test
  claude-misc/final_decision_test/not_relevant/<number>.pdf   the not-relevant papers of the test
  claude-misc/final_decision_test.csv                         every paper of coded_papers.csv and every 20-20 paper:
                                                              in the test or not, and why (no coder names)
The texts go to text_cache/ through pdf_text.py (Docling), as for every other PDF.

  ~/venv-docling/bin/python final_test_build.py --list      # the rule's papers and what is missing; writes nothing
  ~/venv-docling/bin/python final_test_build.py             # Docling for PDFs not in text_cache/ yet, then builds
  ~/venv-docling/bin/python final_test_build.py --replace   # build again over a different earlier build

Python 3.6 or newer; no regular expressions.
"""

import argparse
import csv
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent                       # recall/claude-misc
sys.path.insert(0, str(HERE))
import pdf_text  # noqa: E402  (next to this script)

RECALL = HERE.parent                                         # recall/
BASE = RECALL.parent                                         # the folder that holds recall/ and "- release"/
RELEASE_DATA = BASE / "- release" / "repo" / "data"
CODED = RELEASE_DATA / "3_deep_coding" / "coded_papers.csv"
CULLING = RELEASE_DATA / "2_culling" / "culling_decisions.csv"
PAPERS = BASE.parent / "papers"                              # <coding data folder>/papers: <tool_file_id>.pdf
TEST_DIR = HERE / "final_decision_test"
OUT_CSV = HERE / "final_decision_test.csv"

YES = "yes, is relevant"                                     # relevance_qwen.py's two answers (ground-truth column)
NO = "no, not relevant"
FINAL_CORPUS = "final corpus (84)"
FULL_READ_OUT = "excluded after full read: not relevant"
FOLDER = {YES: "relevant", NO: "not_relevant"}

FEW_SHOT = ["seed_few_shot_examples/five_relevant", "seed_few_shot_examples/five_not_relevant"]
SEED_YES = "seed_phase_one_test/yes_relevant_seed"
SEED_NO = "seed_phase_one_test/not_relevant_seed"

COLUMNS = ["paper number", "paper_id", "in test", "ground-truth", "coders' decision", "why", "in 20-20",
           "coding_status", "title", "pdf", "sha256", "pages", "words", "readable", "readability problems",
           "title match"]


def num_key(s):
    s = str(s)
    return (0, int(s), "") if s.isdigit() else (1, 0, s)


def sha256(path):
    h = hashlib.sha256()
    with open(str(path), "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    with open(str(path), newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pdfs_in(rel):
    """{paper number: path} of the PDFs in a folder under recall/"""
    folder = RECALL / rel
    if not folder.is_dir():
        sys.exit("[BUILD] folder not found: %s" % folder)
    return dict((p.stem, p) for p in sorted(folder.iterdir()) if p.suffix.lower() == ".pdf"
                and not p.name.startswith("."))


def rel_to_recall(path):
    try:
        return str(Path(path).relative_to(RECALL)).replace(os.sep, "/")
    except ValueError:                                       # <coding data folder>/papers: outside recall/
        return "papers/" + Path(path).name


def candidates():
    """Every paper the rule looks at, with the rule's decision; no text is read here."""
    for p in (CODED, CULLING, PAPERS):
        if not p.exists():
            sys.exit("[BUILD] not found: %s (this script runs on the laptop only)" % p)
    coded = read_csv(CODED)
    culling = dict((r["paper_id"], r) for r in read_csv(CULLING))
    few = {}
    for rel in FEW_SHOT:
        few.update(pdfs_in(rel))
    few_sha = dict((sha256(p), n) for n, p in few.items())
    seed_yes, seed_no = pdfs_in(SEED_YES), pdfs_in(SEED_NO)
    seed_sha = dict((n, sha256(p)) for d in (seed_yes, seed_no) for n, p in d.items())
    out = []
    for r in coded:
        pid, fid, status = r["paper_id"], r["tool_file_id"].strip(), r["coding_status"].strip()
        number = fid if pid.startswith("S") else pid[1:]
        if pid.startswith("C") and fid != pid[1:]:
            sys.exit("[BUILD] %s: tool_file_id %s is not its culling number; stop (the numbering is unclear)"
                     % (pid, fid))
        pdf = PAPERS / (fid + ".pdf")
        c = {"paper number": number, "paper_id": pid, "coding_status": status, "title": r["title"].strip(),
             "source": pdf if pdf.is_file() else None,
             "in 20-20": "relevant seed" if number in seed_yes else "not-relevant seed" if number in seed_no else ""}
        c["coders' decision"] = ("relevant" if status == FINAL_CORPUS else
                                 "not relevant" if status == FULL_READ_OUT or
                                 status.startswith("excluded: not relevant") else "none")
        if status == FINAL_CORPUS:
            c["label"], c["why"] = YES, "final corpus"
        elif status == FULL_READ_OUT:
            c["label"], c["why"] = NO, "excluded after a full read"
        else:
            c["label"], c["why"] = "", "left out: coding status not in the rule (%s)" % status
        out.append(c)
    in_coded = set(c["paper number"] for c in out)
    for number, path in sorted(seed_no.items(), key=lambda x: num_key(x[0])):
        if number in in_coded:
            sys.exit("[BUILD] not-relevant seed %s is also in coded_papers.csv: stop (unexpected)" % number)
        cr = culling.get("C" + number)
        if not cr or not cr.get("final_culling_decision", "").startswith("not relevant"):
            sys.exit("[BUILD] not-relevant seed %s: culling_decisions.csv has %s, not a 'not relevant' decision"
                     % (number, cr.get("final_culling_decision") if cr else "no record"))
        out.append({"paper number": number, "paper_id": "C" + number,
                    "coding_status": "culling: " + cr["final_culling_decision"], "title": cr["title"].strip(),
                    "source": path, "in 20-20": "not-relevant seed", "coders' decision": "not relevant",
                    "label": NO, "why": "20-20 not-relevant seed (voted out from the title and abstract)"})
    for number in seed_yes:
        if number not in in_coded:
            sys.exit("[BUILD] relevant seed %s is not in coded_papers.csv: stop (unexpected)" % number)
    # the few-shot examples are never test papers: by number and by content
    for c in out:
        src = c["source"]
        c["sha256"] = sha256(src) if src else ""
        if c["label"] and (c["paper number"] in few or c["sha256"] in few_sha):
            c["label"], c["why"] = "", "left out: a few-shot example"
        elif c["label"] and not src:
            c["label"], c["why"] = "", "left out: no PDF in papers/"
        if c["in 20-20"] and src and c["sha256"] != seed_sha[c["paper number"]]:
            sys.exit("[BUILD] seed %s: papers/%s.pdf is not the same file as its 20-20 copy: stop"
                     % (c["paper number"], c["paper number"]))
    return out


def check_unique(test):
    seen_n, seen_s = {}, {}
    for c in test:
        if c["paper number"] in seen_n:
            sys.exit("[BUILD] paper number %s twice (%s, %s): stop" % (c["paper number"], seen_n[c["paper number"]],
                                                                       c["paper_id"]))
        if c["sha256"] in seen_s:
            sys.exit("[BUILD] the same PDF twice (%s, %s): stop" % (seen_s[c["sha256"]], c["paper_id"]))
        seen_n[c["paper number"]], seen_s[c["sha256"]] = c["paper_id"], c["paper_id"]


def add_text(cands, extract):
    """The readability check of each PDF of the rule, from text_cache/ (with extract: Docling first, through
    pdf_text.py, for those not in it; a PDF Docling cannot read gets no text and is left out)."""
    todo = [c for c in cands if c["label"] and pdf_text.cached(c["source"]) is None]
    if todo and extract:
        if importlib.util.find_spec("docling") is None:
            sys.exit("[BUILD] %d PDF(s) need Docling and this Python has none: run it with ~/venv-docling/bin/python "
                     "(nothing built)" % len(todo))
        print("[BUILD] %d PDF(s) not in text_cache/ yet: pdf_text.py reads them with Docling (3 at a time)" % len(todo),
              flush=True)
        p = subprocess.run([sys.executable, str(HERE / "pdf_text.py"), "--workers", "3"]
                           + [str(c["source"]) for c in todo])
        if p.returncode:
            sys.exit("[BUILD] pdf_text.py stopped (exit code %d): nothing built" % p.returncode)
        failed = [c["paper_id"] for c in todo if pdf_text.cached(c["source"]) is None]
        if len(failed) * 10 > len(todo):          # more than 1 in 10: Docling itself is the problem, not the PDFs
            sys.exit("[BUILD] Docling read no text from %d of %d PDFs (%s): nothing built; look at pdf_text.py's "
                     "messages above" % (len(failed), len(todo), ", ".join(failed[:20])))
    elif todo:
        print("[BUILD] --list: %d PDF(s) of the rule are not in text_cache/ yet (the build reads them with Docling): %s"
              % (len(todo), ", ".join(c["paper_id"] for c in todo)))
    for c in cands:
        if not c["source"]:
            continue
        d = pdf_text.load_or_extract(c["source"], extract=False)
        if not d["pages"]:
            c.update({"readable": "", "readability problems": d["error"]})
            if c["label"] and extract:
                c["label"], c["why"] = "", "left out: no text (Docling could not read it)"
            elif c["label"]:
                c["why"] += " [text not read yet]"
            continue
        rep = d["report"]
        c.update({"pages": rep["pages"], "words": rep["words"], "readable": "yes" if rep["readable"] else "no",
                  "readability problems": rep["reasons"]})
        if c["title"]:                                     # information only: is it the paper the title names?
            tm = pdf_text.load_or_extract(c["source"], expected_title=c["title"], extract=False)["report"]
            c["title match"] = tm.get("title_match")
        if c["label"] and not rep["readable"]:
            c["label"], c["why"] = "", "left out: not readable (%s)" % rep["reasons"]


def show(cands):
    test = [c for c in cands if c["label"]]
    n_yes = sum(1 for c in test if c["label"] == YES)
    n_no = len(test) - n_yes
    print("[BUILD] the test: %d papers = %d relevant + %d not relevant (the %d-%d test)" % (len(test), n_yes, n_no,
                                                                                           n_yes, n_no))
    for label, word in ((YES, "relevant"), (NO, "not relevant")):
        part = [c for c in test if c["label"] == label]
        kinds = {}
        for c in part:
            k = c["why"] + (" (in the 20-20)" if c["in 20-20"] else "")
            kinds[k] = kinds.get(k, 0) + 1
        print("   %s: %s" % (word, "; ".join("%s %d" % (k, v) for k, v in sorted(kinds.items()))))
    out = [c for c in cands if not c["label"]]
    reasons = {}
    for c in out:
        reasons.setdefault(c["why"], []).append(c["paper_id"])
    print("[BUILD] left out: %d" % len(out))
    for why, ids in sorted(reasons.items()):
        print("   %s: %s" % (why, ", ".join(sorted(ids, key=lambda x: (x[0], num_key(x[1:]))))))
    moved = [c for c in cands if c["in 20-20"] == "relevant seed" and c["coders' decision"] != "relevant"]
    if moved:
        print("[BUILD] 20-20 relevant seeds the coders did not keep: " + ", ".join(
            "%s (%s)" % (c["paper number"], c["coding_status"]) for c in moved))


def build(cands, replace):
    test = sorted((c for c in cands if c["label"]), key=lambda c: num_key(c["paper number"]))
    check_unique(test)
    want = dict((TEST_DIR / FOLDER[c["label"]] / (c["paper number"] + ".pdf"), c) for c in test)
    have = []
    for sub in FOLDER.values():
        d = TEST_DIR / sub
        if d.is_dir():
            have += [p for p in sorted(d.iterdir()) if p.is_file() and not p.name.startswith(".")]
    extra = [p for p in have if p not in want]
    differ = [p for p in have if p in want and sha256(p) != want[p]["sha256"]]
    if (extra or differ) and not replace:
        sys.exit("[BUILD] %s holds another build (%d file(s) not in this one, %d different): nothing changed. "
                 "Run with --replace to build it again." % (TEST_DIR.name, len(extra), len(differ)))
    for p in extra + differ:                     # --replace: only files in the two folders of this test
        p.unlink()
    copied = 0
    for dest, c in sorted(want.items()):
        if dest.is_file() and sha256(dest) == c["sha256"]:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(c["source"]), str(dest))
        if sha256(dest) != c["sha256"]:
            sys.exit("[BUILD] the copy of %s differs from its source: stop" % c["source"])
        copied += 1
    rows = []
    for c in sorted(cands, key=lambda c: (0 if c["label"] else 1, num_key(c["paper number"]), c["paper_id"])):
        pdf = (TEST_DIR / FOLDER[c["label"]] / (c["paper number"] + ".pdf")) if c["label"] else c["source"]
        row = dict((k, c.get(k, "")) for k in COLUMNS)
        row.update({"in test": "yes" if c["label"] else "no", "ground-truth": c["label"],
                    "pdf": rel_to_recall(pdf) if pdf else ""})
        tm = c.get("title match")
        row["title match"] = "" if tm is None or tm == "" else "%.2f" % tm
        rows.append(row)
    tmp = OUT_CSV.with_name("." + OUT_CSV.name + ".tmp")
    with open(str(tmp), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    tmp.replace(OUT_CSV)
    print("[BUILD] %s: %d PDF(s) copied, %d already there and the same; %s: %d lines"
          % (TEST_DIR.name + "/", copied, len(want) - copied, OUT_CSV.name, len(rows)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="show the rule's papers and what is missing; write nothing")
    ap.add_argument("--replace", action="store_true", help="build again over a different earlier build")
    a = ap.parse_args()
    cands = candidates()
    add_text(cands, extract=not a.list)
    show(cands)
    if a.list:
        print("[BUILD] --list: nothing written")
        return
    build(cands, a.replace)


if __name__ == "__main__":
    main()
