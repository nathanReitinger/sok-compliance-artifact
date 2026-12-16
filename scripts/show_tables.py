#!/usr/bin/env python3
"""
Show, step by step, how the paper's Tables 2 to 8 and 10 come out of the raw data.

  Step 1  the raw data: each coder's answer and the agreed (consensus) answer, per paper and question
          (data/3_deep_coding/coding_decisions.csv)
  Step 2  a.py, the authors' analysis script, groups the answers into themes. The build ran a.py's own code on
          every answer: its theme for each paper is the column themes_counted_in_paper, and its theme for each
          answer is in data/4_thematic_analysis/code_to_theme_mapping.csv
  Step 3  the table: the papers counted under each theme, over the table's denominator, as the paper prints it
          (whole percent, rounded half up)

    python3 scripts/show_tables.py            # Tables 2 to 8 and 10
    python3 scripts/show_tables.py 2 10       # only some tables

Uses pandas to print the tables if it is installed; the numbers do not depend on it.
To compare every table with the paper, run: python3 scripts/paper_tables.py --check
"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CODING = os.path.join("data", "3_deep_coding", "coding_decisions.csv")
MAPPING = os.path.join("data", "4_thematic_analysis", "code_to_theme_mapping.csv")

# table -> (question, who the percentages are of)
THEMED = {
    2: ("technical_type_of_study", None),
    3: ("technical_limitations_were", "technical_limitations_noted"),
    4: ("legal_application_of_definition_of_law_method", None),
    5: ("legal_limitations_were", "legal_limitations_noted"),
    6: ("ethics_methods_were", "discuss_ethics"),
    7: ("ethical_limitations_were", "discuss_ethics"),
}


def read(rel):
    with open(os.path.join(ROOT, rel), newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def pct(n, d):
    return (200 * n + d) // (2 * d)          # whole percent, rounded half up


def yes(code):
    return code.strip().strip('[]"').strip().lower().startswith("yes")


def show(rows, header):
    try:
        import pandas as pd
        print(pd.DataFrame(rows, columns=header).to_string(index=False))
    except ImportError:
        for r in [header] + rows:
            print("  ".join(str(x) for x in r))


def main(which):
    print(f"Step 1  raw data: {CODING}")
    allrows = read(CODING)
    final = [r for r in allrows if r["coding_status"].startswith("final")]
    papers = sorted({r["paper_id"] for r in final})
    print(f"        {len(allrows):,} rows (paper x question); the final corpus: {len(papers)} papers, "
          f"{len(final):,} rows")
    by = defaultdict(dict)
    for r in final:
        by[r["paper_id"]][r["question_key"]] = r
    mapping = read(MAPPING)
    print(f"Step 2  a.py's themes: column themes_counted_in_paper of {CODING}, and {MAPPING} ({len(mapping):,} answers)")

    for n in which:
        print("\n" + "=" * 100)
        if n in THEMED:
            q, den_q = THEMED[n]
            den = [p for p in papers if den_q is None or yes(by[p].get(den_q, {}).get("consensus_code", ""))]
            label_of = {}
            for m in mapping:
                if m["question_key"] == q and m["where_in_paper"].startswith(f"Table {n}") and m["label_in_paper"]:
                    label_of[m["theme (a.py)"]] = m["label_in_paper"]
            qlabel = by[papers[0]][q]["question"]
            print(f"Table {n}: question '{qlabel}' ({q})")
            print(f"Step 1  the raw answers, first 3 papers of {len(den)}:")
            show([[p, by[p][q]["coder_1"], by[p][q]["coder_1_code"][:45], by[p][q]["coder_2"], by[p][q]["coder_2_code"][:45],
                   by[p][q]["consensus_code"][:45]] for p in den[:3]],
                 ["paper", "coder", "answer", "coder", "answer", "agreed answer"])
            print("Step 2  a.py's theme for each agreed answer of those papers:")
            show([[p, by[p][q]["consensus_code"][:60], by[p][q]["themes_counted_in_paper"][:60]] for p in den[:3]],
                 ["paper", "agreed answer", "theme(s) a.py counts it under"])
            count = defaultdict(set)
            for p in den:
                for t in by[p][q]["themes_counted_in_paper"].split("|"):
                    if t.strip() in label_of:
                        count[label_of[t.strip()]].add(p)
            who = "all papers of the final corpus" if den_q is None else f"papers whose answer to {den_q} is yes"
            print(f"Step 3  Table {n}: papers per theme / {len(den)} ({who})")
            rows = sorted(([lab, f"{pct(len(s), len(den))}%"] for lab, s in count.items()),
                          key=lambda r: (-int(r[1][:-1]), r[0]))
            show(rows, [f"Table {n}", "%"])
        elif n in (8, 10):
            sys.path.insert(0, HERE)
            import paper_tables
            name = f"Table {n}"
            q = "conference_list" if n == 8 else "legal_pincites"
            print(f"{name}: question '{by[papers[0]][q]['question']}' ({q})")
            print("Step 1  the raw answers, first 3 papers:")
            show([[p, by[p][q]["coder_1_code"][:40], by[p][q]["coder_2_code"][:40], by[p][q]["consensus_code"][:60]] for p in papers[:3]],
                 ["paper", "coder answer", "coder answer", "agreed answer"])
            if n == 8:
                print("Step 2  each agreed venue is named as in the paper (scripts/soktable.py VENUE); a.py does not theme venues")
            else:
                print("Step 2  a.py's form of each pincite (themes_counted_in_paper), counted as a.py's write_pincite_table does "
                      "(ported in scripts/paper_tables.py): papers per provision, and per subsection")
                show([[p, by[p][q]["themes_counted_in_paper"][:80]] for p in papers[:3]], ["paper", "a.py's pincites"])
            df = paper_tables.dataframes(ROOT)
            key = next(k for k in df if str(k).replace("Table ", "") == str(n))
            print(f"Step 3  {name}:")
            print(df[key].to_string(index=False))
        else:
            print(f"Table {n}: not a table this script shows (Tables 2 to 8 and 10)")


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:] if a.isdigit()]
    main(args or [2, 3, 4, 5, 6, 7, 8, 10])
