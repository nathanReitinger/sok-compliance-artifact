# Artifact: SoK — Measuring Compliance With Privacy and Data Protection Laws After the GDPR

This repository makes the paper-selection and coding process **fully inspectable**: every paper that was pulled,
every relevance vote cast during culling and how each case was decided, every code each coder assigned during
deep coding, whether the two coders agreed, how each disagreement was resolved, and how the resolved codes were
collapsed into the themes reported in the paper. All coder identities are replaced by consistent pseudonyms,
and the coders' comments are not included (see [ANONYMIZATION.md](ANONYMIZATION.md)).

![pipeline](visualizer/figures/pipeline.svg)

## Visualizer: browse everything in your browser

**[`visualizer/`](visualizer/README.md)** is an HTML version of all of the data: one search box for every paper (title,
DOI, id); every culling vote and how each case was decided; the 22 questions with their themes and the papers in each
theme; one page per coded paper with both coders' codes, the consensus, how each disagreement was resolved, and the
themes it was counted under; and who coded what. To open it, run

```
python3 visualizer/serve.py
```

from the repository folder (Python 3, nothing to install). It starts a small web server on your own computer and opens
the start page in your browser. The same pages are on the website view of this anonymized repository: in the
address of this page, change `/r/` to `/w/` and open `visualizer/` (`https://anonymous.4open.science/w/<repository id>/visualizer/`).
The visualizer's tables have a "Download this table (CSV)" button, and its Downloads page lists the data files with what
each one contains.

## 2023–2024 expansion

The process was repeated for 2023–2024 (a new pull of papers, culled by members of the same team, same pseudonyms; papers
still split after the revote were excluded, as there was no exclusionary-criteria step; deep coding started and was
stopped once a subset of papers had been fully resolved). All culling votes, and the codes of the papers that were
fully deep-coded, are in
[`data/5_expansion_2023_2024/`](data/5_expansion_2023_2024/README.md) (paper ids `E<id>`).

## "What about paper X?"

1. Search for the title (or DOI) in **[`data/2_culling/culling_decisions.csv`](data/2_culling/culling_decisions.csv)** — every one of the
   10,894 papers that entered culling, with the votes cast (who voted which way), the revote, the exclusionary
   criterion applied (if any), the final decision, and a one-line `decision_path`.
2. If it advanced to deep coding, the `advanced_to_deep_coding` column gives its `paper_id` (e.g., `C308`; seed papers are `S0`…`S14`).
   Look it up in **[`data/3_deep_coding/coded_papers.csv`](data/3_deep_coding/coded_papers.csv)** (one row per paper: coders, status, why) and
   **[`data/3_deep_coding/coding_decisions.csv`](data/3_deep_coding/coding_decisions.csv)** (one row per paper × question: both coders' codes,
   agreement, consensus, how it was resolved, and the theme(s) it was counted under).
   A readable page per paper is in the visualizer (`visualizer/paper.html?id=<paper_id>`).
3. Never culled? Check **[`data/1_initial_corpus/initial_pull_2018_2022.csv`](data/1_initial_corpus/initial_pull_2018_2022.csv)** (all 11,791 rows
   pulled from conferences and the ACM DL keyword search, with the culling id each row was loaded as).

## Contents

| Folder | What it shows | Key files |
|---|---|---|
| [`data/1_initial_corpus/`](data/1_initial_corpus/README.md) | everything pulled down for 2018–2022 | `initial_pull_2018_2022.csv` |
| [`data/2_culling/`](data/2_culling/README.md) | title/abstract relevance votes and how each paper was decided | `culling_decisions.csv`, `culling_votes_raw.csv`, `exclusionary_criteria.csv`, `culling_guidelines.md` |
| [`data/3_deep_coding/`](data/3_deep_coding/README.md) | full-paper coding: the codebook, each coder's codes, agreement, resolution | `question_set.csv`, `codebook_options.csv`, `coded_papers.csv`, `coding_decisions.csv`, `coding_records_raw.csv`, `resolution_by_question.csv` |
| [`data/4_thematic_analysis/`](data/4_thematic_analysis/README.md) | how consensus codes were collapsed into the themes of Tables 3–8 | `code_to_theme_mapping.csv`, `theme_counts.csv`; flow figures in [`visualizer/figures/themes/`](visualizer/figures/themes/) |
| [`data/5_expansion_2023_2024/`](data/5_expansion_2023_2024/README.md) | 2023–2024 expansion: culling of the new pull and the start of deep coding (stopped early) | `culling_decisions.csv`, `coded_papers.csv`, `coding_decisions.csv` |
| [`CODERS.md`](CODERS.md) | who coded what: value counts per coder and coder pair, and how ties were broken (culling and coding) | `data/2_culling/coder_counts.csv`, `data/3_deep_coding/coder_counts.csv` |
| [`visualizer/`](visualizer/README.md) | HTML version: search, click-through, and per-paper views of everything above | `index.html`, `serve.py`, `figures/` |
| [`scripts/`](scripts/) | re-computes the paper's tables, the IRR values and the summary table from the released CSVs (standard library only; the summary table also needs TeX Live) | `reproduce_tables.py`, `compute_agreement.py`, `soktable.py` |

All CSV files are UTF-8, comma-separated, with a header row. List-valued codes are written as JSON arrays
(e.g., `["web scrape", "document analysis"]`); single codes as plain text. Dates are UTC calendar dates.

## Reproducing the tables

```
python3 scripts/reproduce_tables.py
```

recomputes every row of Tables 3–8 from the per-paper consensus data in `data/3_deep_coding/coding_decisions.csv`,
prints it next to the percentage printed in the paper, and exits with an error if any row differs.

