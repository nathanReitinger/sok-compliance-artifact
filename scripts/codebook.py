#!/usr/bin/env python3
"""
The codebook as it was used: every code the coders entered for each coded question of the Question Set (Table 2) on
the 84 final-corpus papers, both coders' records and the consensus record, from the released CSVs (Python 3, standard
library only):

    python3 scripts/codebook.py      # writes data/3_deep_coding/codebook.csv

Entries that say the same thing are one code: case and spacing, punctuation, plurals, misspellings, placeholders, the
notation of a legal provision, a venue's abbreviation and its full name, a code with or without its example text (the
rules of compute_agreement.py, RULES). Not codes: noGoodFit (a coder's vote that the paper is not relevant), the marker
"other" of the coding tool, and answers that name nothing.

One row per question and code, in Question Set order, the most used codes first:
    section, question_key, question        the question (Table 2)
    code                                   the code, in its most frequent wording (with its capitals where a coder wrote
                                           it so, e.g. GDPR for gdpr; not for yes/no answers)
    also_entered_as                        its other wordings (JSON list; empty if none)
    papers_consensus                       final papers whose consensus record has the code
    papers_coders                          final papers where at least one coder entered it
    themes                                 the themes the paper counts the code under (JSON list; questions with themes)
"""
from __future__ import annotations

import csv
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compute_agreement as cag  # noqa: E402  (the merging rules)

ROOT = Path(__file__).resolve().parents[1]
NOT_CODES = {"nogoodfit", "other"}
FIELDS = ["section", "question_key", "question", "code", "also_entered_as", "papers_consensus", "papers_coders", "themes"]


def build(root=None):
    cag.ROOT = Path(root) if root else ROOT
    papers = {r["paper_id"]: r for r in cag.read("data/3_deep_coding/coded_papers.csv")}
    final = {p for p, r in papers.items() if r["coding_status"].startswith("final")}
    qs = cag.read("data/3_deep_coding/question_set.csv")
    dec = [r for r in cag.read("data/3_deep_coding/coding_decisions.csv") if r["paper_id"] in final]
    themes = cag.themes_of_codes()
    out = []
    for q in qs:
        k = q["question_key"]
        if k in cag.EXCLUDED_QUESTIONS or not q.get("coded", "yes").startswith("yes"):
            continue
        rows = [r for r in dec if r["question_key"] == k]
        coder_rows = [(r["paper_id"], r["coder_1_code"], r["coder_2_code"]) for r in rows]
        cons_rows = [(r["paper_id"], r["consensus_code"], "") for r in rows]
        canon = {}
        _units, _listed, shown = cag.collapse(k, q["question (Table 2)"], coder_rows + cons_rows, themes, canon_out=canon)

        def keys(answer):
            ks = set()
            for raw in cag.answer_items(answer):
                ks.update(canon[raw][0])
            return {x for x in ks if shown.get(x, "").casefold() not in NOT_CODES}
        by_cons, by_coders, words = defaultdict(set), defaultdict(set), defaultdict(Counter)
        for r in rows:
            for x in keys(r["consensus_code"]):
                by_cons[x].add(r["paper_id"])
            for x in keys(r["coder_1_code"]) | keys(r["coder_2_code"]):
                by_coders[x].add(r["paper_id"])
            for a in (r["coder_1_code"], r["coder_2_code"], r["consensus_code"]):
                for raw in cag.answer_items(a):
                    if len(canon[raw][0]) == 1:
                        words[canon[raw][0][0]][raw] += 1
        found = set(by_cons) | set(by_coders)
        yes_no = "Yes" in q.get("values", "")
        for x in sorted(found, key=lambda x: (-len(by_cons[x]), -len(by_coders[x]), shown[x].casefold())):
            label = shown[x]
            capital = [w for w in words[x] if w != w.lower() and w.lower() == label.lower()]
            if label == label.lower() and capital and not yes_no:        # gdpr -> GDPR, popets -> PoPETS
                label = sorted(capital, key=lambda w: (-words[x][w], w))[0]
            other = sorted((w for w in words[x] if w != label), key=lambda w: (-words[x][w], w))
            th = set()
            for w in [label] + other:
                th |= themes.get((k, html.unescape(" ".join(w.lower().split()))), set())
            out.append(dict(section=q["section"], question_key=k, question=q["question (Table 2)"], code=label,
                            also_entered_as=json.dumps(other, ensure_ascii=False) if other else "",
                            papers_consensus=len(by_cons[x]), papers_coders=len(by_coders[x]),
                            themes=json.dumps(sorted(th), ensure_ascii=False) if th else ""))
    return out


def main(root=None, quiet=False):
    rows = build(root)
    with open(cag.ROOT / "data/3_deep_coding/codebook.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    if not quiet:
        per = Counter(r["question_key"] for r in rows)
        print(f"codebook: {len(rows)} codes for {len(per)} questions (final corpus); written: data/3_deep_coding/codebook.csv")
    return rows


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
