#!/usr/bin/env python3
"""
Recompute the paper's Tables 2-7 from the per-paper data in this repository and
compare them with the percentages printed in the paper. Standard library only.

    python3 scripts/reproduce_tables.py

Inputs:
  data/3_deep_coding/coding_decisions.csv        consensus codes + theme(s) each paper was counted under
  data/4_thematic_analysis/code_to_theme_mapping.csv   theme -> label printed in the paper
"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Percentages as printed in the paper (Tables 2-7).
PRINTED = {
    ("Table 2", "technical_type_of_study", "all papers"): {
        "Website analysis": 43, "Document analysis": 26, "Self-management request": 20, "Tool developed": 18,
        "Mobile app analysis": 14, "Qualitative or quantitative work": 12, "Custom resource analysis": 4,
        "Adversarial experiment": 4, "Software tool analysis": 4, "Static or dynamic analysis": 2,
        "Re-identification attack": 1, "Theory-based proofs": 1, "VPA analysis": 1},
    ("Table 3", "technical_limitations_were", "technical_limitations_noted"): {
        "Dataset issues": 62, "False negatives/positives": 28, "Lower bound identified, but not upper": 21,
        "Tool-based imperfections": 13, "Ecological validity issues": 13, "Imperfect ML/NLP": 13,
        "Partial observations": 8, "Anti-audit techniques possible": 8, "Manual limits": 8,
        "Ground truth unknown": 5, "Abnormal circumstances": 2, "Unstudied factors impacted results": 2,
        "Unverified external data used": 2, "No optimizations implemented": 2},
    ("Table 4", "legal_application_of_definition_of_law_method", "all papers"): {
        "Presence of information": 38, "Measured behavior": 35, "Custom legal-to-technical": 21, "Legal opinion": 8,
        "N/A": 6, "Tool determined compliance": 6, "Timing": 5, "Formal logic, proof, or graph": 4,
        "User opinion": 2, "Medical opinion": 1},
    ("Table 5", "legal_limitations_were", "legal_limitations_noted"): {
        "Court/authority not yet considered terms exactly": 46, "How data processed by entity changes legal outcome": 31,
        "Exceptions not analyzed": 26, "Other non-compliance may exist": 8, "Law studied not in force yet": 5,
        "Non-legal interpretation of legal instruments": 3, "Biases in comparing multiple methods to fulfill law": 3,
        "Finding compliance, but non-compliance may exist": 3, "The identity of the non-compliant entity is unclear": 3,
        "Results based on current law and law might change": 3},
    ("Table 6", "ethics_methods_were", "discuss_ethics"): {
        "IRB, institutional guidance, or ethics committee": 41, "Targeted entities’ information kept private": 29,
        "Coordinated disclosure of non-compliance": 26, "Ethics review unnecessary": 21,
        "No breaking laws (e.g., no falsified documents)": 18, "Fictitious accounts or data used": 18,
        "Minimization of data used or collected": 15, "Steps taken to minimize human risk or exposure": 12,
        "Authors’ own accounts or data used": 12, "Secure data handling practices (e.g., encryption)": 9, "Consent": 9,
        "Ensuring study does not deviate from standard workflow of company": 9,
        "Preemptively sharing purpose of study": 6, "Legal review of study": 6, "Debriefing about study purpose": 3},
    ("Table 7", "ethical_limitations_were", "discuss_ethics"): {
        "No consent obtained": 18, "Research caused company effort": 12, "Felt it necessary to follow the law": 6,
        "No ethics review available": 3, "Breaking entities’ terms of use": 3, "Failed ethical method": 3},
}
SEP = " | "


def read(rel):
    with open(os.path.join(ROOT, rel), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main():
    rows = [r for r in read("data/3_deep_coding/coding_decisions.csv") if r["coding_status"] == "final"]
    label = {}
    for m in read("data/4_thematic_analysis/code_to_theme_mapping.csv"):
        if m["label_in_paper"]:
            label[(m["question_key"], m["theme (a.py)"])] = m["label_in_paper"]
    papers = sorted({r["paper_id"] for r in rows})
    cons = {(r["paper_id"], r["question_key"]): r["consensus_code"].strip().lower() for r in rows}
    themes = defaultdict(set)
    for r in rows:
        for t in filter(None, (x.strip() for x in r["themes_counted_in_paper"].split(SEP))):
            themes[(r["question_key"], t)].add(r["paper_id"])
    denominators = {
        "all papers": len(papers),
        "technical_limitations_noted": sum(cons.get((p, "technical_limitations_noted")) == "yes" for p in papers),
        "legal_limitations_noted": sum(cons.get((p, "legal_limitations_noted")) == "yes" for p in papers),
        "discuss_ethics": sum(cons.get((p, "discuss_ethics")) == "yes" for p in papers),
    }
    print(f"final corpus: {len(papers)} papers; denominators: {denominators}\n")
    bad = 0
    for (table, q, den_key), printed in PRINTED.items():
        den = denominators[den_key]
        print(f"{table} ({q}; % of {den} papers{'' if den_key == 'all papers' else ' with ' + den_key + ' = yes'})")
        data = {}
        for (qq, t), ps in themes.items():
            if qq == q and (qq, t) in label:
                data[label[(qq, t)]] = len(ps)
        for lab, pct in sorted(printed.items(), key=lambda kv: -kv[1]):
            n = data.get(lab, 0)
            mine = round(100 * n / den) if den else 0
            ok = "ok" if mine == pct else "DIFFERS"
            bad += ok != "ok"
            print(f"   {lab[:62]:62s} n={n:3d}  data {mine:3d}%  paper {pct:3d}%  {ok}")
        print()
    print("all table rows reproduced" if bad == 0 else f"{bad} row(s) differ")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
