#!/usr/bin/env python3
"""
Show, step by step, how the paper's Tables 2 to 8 and 10 come out of the raw data.

  Step 1  the raw data: each coder's answer and the agreed (consensus) answer, per paper and question
  Step 2  a.py, the authors' analysis script, merges the agreed answers (codes) into themes
  Step 3  the table: for each row, the codes merged into it, the papers counted, the denominator and the percent,
          then the column totals, so every percent can be recomputed by hand (papers / of, rounded half up)

    python3 scripts/show_tables.py            # Tables 2 to 8 and 10
    python3 scripts/show_tables.py 2 10       # only some tables

Uses pandas to print if it is installed (Tables 8 and 10 need it). To compare every table with the paper:
python3 scripts/paper_tables.py --check
"""
import csv
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # the repository folder

# ---------------------------------------------------------------------------------------------------- the raw data
# 1. WHERE THE RAW DATA IS (both files are plain CSV in this repository):
#    data/3_deep_coding/coding_decisions.csv
#        one row per paper and question (3,058 rows; the 84 papers of the final corpus are the rows whose
#        coding_status starts with "final": 84 papers x 22 questions = 1,848 rows). Columns used here:
#        paper_id, question_key, coder_1 + coder_1_code and coder_2 + coder_2_code (the two coders' own answers),
#        consensus_code (the answer they agreed on), and themes_counted_in_paper (the theme or themes a.py puts
#        that agreed answer under, separated by " | ").
#    data/4_thematic_analysis/code_to_theme_mapping.csv
#        one row per distinct answer (code) and question: the code as a.py normalized it, its theme (a.py),
#        the label the paper prints for that theme (label_in_paper), where it is printed (where_in_paper,
#        e.g. "Table 2") and the final-corpus papers that gave that answer.
#    Both columns of a.py's result were written by the build, which ran a.py's own code on every answer;
#    a.py itself is not in this repository.
CODING = os.path.join("data", "3_deep_coding", "coding_decisions.csv")
MAPPING = os.path.join("data", "4_thematic_analysis", "code_to_theme_mapping.csv")

# 2. WHAT HAPPENS FOR EACH TABLE: table -> (the question it counts, the question that sets its denominator).
#    None = all 84 papers. Tables 3, 5, 6 and 7 count only the papers that answered yes to the second question.
THEMED = {
    2: ("technical_type_of_study", None),                                     # Technical type of study
    3: ("technical_limitations_were", "technical_limitations_noted"),         # of the papers noting technical limits
    4: ("legal_application_of_definition_of_law_method", None),               # How the law was applied
    5: ("legal_limitations_were", "legal_limitations_noted"),                 # of the papers noting legal limits
    6: ("ethics_methods_were", "discuss_ethics"),                             # of the papers discussing ethics
    7: ("ethical_limitations_were", "discuss_ethics"),                        # of the papers discussing ethics
}


def read(rel):
    with open(os.path.join(ROOT, rel), newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def pct(n, d):
    return (200 * n + d) // (2 * d)          # whole percent, rounded half up (e.g. 36/84 = 42.86 -> 43)


def yes(code):
    return code.strip().strip('[]"').strip().lower().startswith("yes")      # "yes", '["yes"]', "Yes ..."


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
    print(f"        {len(allrows):,} rows (paper x question); the final corpus: {len(papers)} papers, {len(final):,} rows")
    by = defaultdict(dict)                    # by[paper][question] = that paper's row for the question
    for r in final:
        by[r["paper_id"]][r["question_key"]] = r
    mapping = read(MAPPING)
    print(f"Step 2  a.py's themes: column themes_counted_in_paper of {CODING}, and {MAPPING} ({len(mapping):,} codes)")

    for n in which:
        print("\n" + "=" * 100)
        if n in THEMED:
            q, den_q = THEMED[n]
            # the denominator: all papers, or those whose agreed answer to den_q is yes
            den = [p for p in papers if den_q is None or yes(by[p].get(den_q, {}).get("consensus_code", ""))]
            # a.py's theme -> the row label the paper prints, for the rows of this table
            label_of = {m["theme (a.py)"]: m["label_in_paper"] for m in mapping
                        if m["question_key"] == q and m["where_in_paper"].startswith(f"Table {n}") and m["label_in_paper"]}
            # THE MERGING OF CODES: every distinct agreed answer of a final-corpus paper that a.py puts under a row
            merged = defaultdict(set)
            for m in mapping:
                if m["question_key"] == q and m["theme (a.py)"] in label_of and int(m["n_final_papers_with_this_code"] or 0) > 0:
                    merged[label_of[m["theme (a.py)"]]].add(m["code_as_entered (after a.py normalization)"])
            # the count: a paper counts once in a row if any of its themes is that row's theme
            count = defaultdict(set)
            for p in den:
                for t in by[p][q]["themes_counted_in_paper"].split("|"):
                    if t.strip() in label_of:
                        count[label_of[t.strip()]].add(p)

            print(f"Table {n}: question '{by[papers[0]][q]['question']}' ({q})")
            print(f"Step 1  the raw answers, first 3 of the {len(den)} papers:")
            show([[p, by[p][q]["coder_1"], by[p][q]["coder_1_code"][:40], by[p][q]["coder_2"], by[p][q]["coder_2_code"][:40],
                   by[p][q]["consensus_code"][:45]] for p in den[:3]],
                 ["paper", "coder", "answer", "coder", "answer", "agreed answer"])
            print("Step 2  a.py merges codes into themes; for those papers:")
            show([[p, by[p][q]["consensus_code"][:55], by[p][q]["themes_counted_in_paper"][:60]] for p in den[:3]],
                 ["paper", "agreed answer", "theme(s) a.py counts it under"])
            rows = sorted(([lab, len(merged[lab]), len(s), len(den), f"{pct(len(s), len(den))}%"] for lab, s in count.items()),
                          key=lambda r: (-r[2], r[0]))
            for lab, *_ in rows[:3]:
                print(f"        '{lab}' merges {len(merged[lab])} codes, e.g. " + "; ".join(f"'{c[:35]}'" for c in sorted(merged[lab])[:4]))
            who = "all papers of the final corpus" if den_q is None else f"the papers whose answer to {den_q} is yes"
            print(f"Step 3  Table {n} (of = {len(den)}, {who}):")
            show(rows, [f"Table {n}", "codes merged", "papers", "of", "%"])
            # 3. THE TOTALS: rows can sum to more than the denominator, because a paper can count in more than one row
            inrows = {p for s in count.values() for p in s}
            print(f"        totals: {sum(r[1] for r in rows)} codes merged; {sum(r[2] for r in rows)} paper counts over the rows; "
                  f"{len(inrows)} of the {len(den)} papers are in at least one row, {len(den) - len(inrows)} in none")
        elif n in (8, 10):
            # Tables 8 and 10 are made by scripts/paper_tables.py (the same file --check uses); shown here with its steps
            sys.path.insert(0, HERE)
            import paper_tables
            import pandas as pd
            q = "conference_list" if n == 8 else "legal_pincites"
            print(f"Table {n}: question '{by[papers[0]][q]['question']}' ({q})")
            print("Step 1  the raw answers, first 3 papers:")
            show([[p, by[p][q]["coder_1_code"][:40], by[p][q]["coder_2_code"][:40], by[p][q]["consensus_code"][:60]] for p in papers[:3]],
                 ["paper", "coder answer", "coder answer", "agreed answer"])
            if n == 8:
                print("Step 2  each paper's agreed venue, named as the paper names it (scripts/soktable.py VENUE); "
                      "a.py does not theme venues. One venue per paper, so the papers column totals 84.")
            else:
                print("Step 2  a.py's form of each pincite (themes_counted_in_paper), counted as a.py's write_pincite_table does "
                      "(ported in scripts/paper_tables.py): papers per provision, and per subsection of it; GDPR Art. 5(3) "
                      "is counted under the ePrivacy Directive, as the table's caption says")
                show([[p, by[p][q]["themes_counted_in_paper"][:80]] for p in papers[:3]], ["paper", "a.py's pincites"])
            df = paper_tables.dataframes(ROOT)
            d = df[next(k for k in df if str(k).replace("Table ", "") == str(n))]
            print(f"Step 3  Table {n}:")
            print(d.to_string(index=False))
            tot = {c: int(pd.to_numeric(d[c], errors="coerce").sum()) for c in d.columns
                   if pd.to_numeric(d[c], errors="coerce").notna().mean() > 0.8}
            print(f"        totals of the number columns: {tot}")
        else:
            print(f"Table {n}: not a table this script shows (Tables 2 to 8 and 10)")


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:] if a.isdigit()]
    main(args or [2, 3, 4, 5, 6, 7, 8, 10])
