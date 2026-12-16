# [artifact] SoK: Measuring Compliance With Privacy and Data Protection Laws After the GDPR

> [!IMPORTANT]
>
> **Check out the visualizer: https://nathanreitinger.github.io/sok-compliance-artifact/visualizer/**

---

This repository holds data, scripts, and visualization code. 

***Data*** concerns: 

- (1) the result of a web scrape producing a large set of paper titles/abstracts; 
- (2) which papers were culled (i.e., coders read paper titles and abstracts to make a determination of relevance to the `Research Objective`) by our team of coders (i.e., votes) in the `initial corpus` and what the resulting votes were on each paper; 
- (3) deep coding per paper (21 questions per paper) with detail on what codes were (answers to 21 questions) and what resolution was;
- (4) themes produced after codes per question per paper were resolved. Themes were produced by first normalizing entered codes (e.g., n/a and none and N/A treated as the same) and then grouping similar codes 
- (5) data concerning the a culling (7,172 records (6,953 distinct papers)) and coding (n=13) of an additional two years of papers. 
- (6) a recall test to assess how often papers might have been missed in culling given that culling used paper titles/abstracts without a full paper read.

***Scripts*** concerns: 

- Reproduction code to reproduce results found in the paper. 

***Visualization*** concerns: 

- A GitHub pages website providing access to the data. 



## Reproduction

```
1. [clone repo]
2. cd into scripts 
3. python3 paper_tables.py
```

To see each step for Tables 2 to 8 and 10 (the raw answers, a.py's themes, then the table), run `python3 show_tables.py` (or `python3 show_tables.py 2` for one table).

It recomputes every table of the paper (Tables 1–10, Appendix F) and the numbers of Figure 1 from the CSV files in data/`, and prints, for each, "same as the paper" or every difference from what the paper prints (`scripts/paper_values.json`, taken from the paper's PDF).



## Table of Contents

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

