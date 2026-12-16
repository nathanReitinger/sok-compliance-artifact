# Artifact: SoK: Measuring Compliance With Privacy and Data Protection Laws After the GDPR

**Open the visualizer: https://nathanreitinger.github.io/sok-compliance-artifact/visualizer/**

## Check the paper's tables

From a copy of this repository (Python 3, nothing to install):

```
python3 scripts/paper_tables.py --check
```

To see each step for Tables 2 to 8 and 10 (the raw answers, a.py's themes, then the table), run `python3 scripts/show_tables.py` (or `python3 scripts/show_tables.py 2` for one table).

It recomputes every table of the paper (Tables 1–10, Appendix F) and the numbers of Figure 1 from the CSV files in
`data/`, and prints, for each, "same as the paper" or every difference from what the paper prints
(`scripts/paper_values.json`, taken from the paper's PDF).

## Contents

| Folder | What it shows | Key files |
|---|---|---|
| [`visualizer/`](visualizer/README.md) | the pages linked above | `index.html`, `serve.py`, `figures/` |
| [`data/1_initial_corpus/`](data/1_initial_corpus/README.md) | everything pulled down for 2018–2022 | `initial_pull_2018_2022.csv` |
| [`data/2_culling/`](data/2_culling/README.md) | title/abstract relevance votes and how each paper was decided | `culling_decisions.csv`, `culling_votes_raw.csv`, `exclusionary_criteria.csv`, `culling_guidelines.md` |
| [`data/3_deep_coding/`](data/3_deep_coding/README.md) | full-paper coding: the codebook, each coder's codes, agreement, resolution | `question_set.csv`, `codebook.csv`, `coded_papers.csv`, `coding_decisions.csv`, `coding_records_raw.csv`, `resolution_by_question.csv` |
| [`data/4_thematic_analysis/`](data/4_thematic_analysis/README.md) | how consensus codes were collapsed into the themes of Tables 2–7 | `code_to_theme_mapping.csv`, `theme_counts.csv` |
| [`data/5_expansion_2023_2024/`](data/5_expansion_2023_2024/README.md) | 2023–2024 expansion: culling of the new pull and the start of deep coding (stopped early) | `culling_decisions.csv`, `coded_papers.csv`, `coding_decisions.csv` |
| [`data/6_recall/`](data/6_recall/README.md) | the recall check: a language model read the full text of culled papers to find relevant papers the culling missed; the calibration set, the 1,090, every run's answers, the top 3 runs, the coders' votes on the papers they found, the prompts (v1–v9) | `top_runs.csv`, `papers_found.csv`, `calibration_set.csv`, `sample_1090.csv`, `prompts/prompts.md` |
| [`scripts/`](scripts/) | re-computes the paper's tables, the IRR values, the summary table and the recall check from the released CSVs (standard library only; the summary table also needs TeX Live); [`scripts/recall/`](scripts/recall/README.md): the recall check's own scripts, as run | `reproduce_tables.py`, `paper_tables.py`, `compute_agreement.py`, `soktable.py`, `recall_tables.py` |

All CSV files are UTF-8, comma-separated, with a header row. List-valued codes are written as JSON arrays
(e.g., `["web scrape", "document analysis"]`); single codes as plain text. Dates are UTC calendar dates.

## Without the website

`python3 visualizer/serve.py`, run from a copy of this repository (Python 3, nothing to install), opens the same pages
on your own computer. `python3 scripts/reproduce_tables.py` recomputes every row of Tables 2–7 from
`data/3_deep_coding/coding_decisions.csv`, prints it next to the percentage printed in the paper, and exits with an
error if any row differs. `python3 scripts/paper_tables.py` computes every table of the paper (Tables 1–10,
Appendix F) and the numbers of Figure 1, prints each next to the paper's values, and writes them as LaTeX and CSV into
`visualizer/figures/paper_tables/`; in Python, `paper_tables.dataframes()` returns each table as a pandas DataFrame.
`python3 scripts/recall_tables.py` recomputes the recall check (each run's sensitivity and specificity, the top 3 runs, the
papers they called relevant) from `data/6_recall/`.
