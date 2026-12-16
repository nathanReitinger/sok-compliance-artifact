# Visualizer

Web pages for browsing all of the data in this repository. Nothing is loaded from the internet (no external
fonts, trackers or CDNs): the pages read the data in `visualizer/data/`, which is generated from the CSV files in
`../data/`, draw their charts with a bundled copy of [Highcharts](https://www.highcharts.com)
(`assets/highcharts/`, used under the Highcharts non-commercial license), and set their text in YaleNew (Carter & Cone
Type) and their headings in Roslindale (David Jonathan Ross), both used with permission and embedded in `assets/site.css`.
The menus at the top right set the theme (Light, Paper, Dark, Night, Glass, High contrast), the font (YaleNew, Source
Serif 4, Libre Caslon Text, EB Garamond, Alegreya or Inter; each of the last five in `assets/font-<name>.css`, SIL Open
Font License, see `assets/fonts/`) and the text size; the choice is kept in your browser only and carried in the address
of the site's links (`?ui=`).

## How to open it

Online: **https://nathanreitinger.github.io/sok-compliance-artifact/visualizer/** (nothing to install).

From a copy of the repository, run

```
python3 visualizer/serve.py
```

It needs only Python 3 (nothing to install). It starts a small web server on your own computer (127.0.0.1; nothing is
sent anywhere) and opens the start page in your browser. Stop it with Ctrl+C.

Opening the `.html` files directly from the disk is not supported; the pages then show the command above.

## Pages

| Page | What it shows |
|---|---|
| `index.html` (Table of Contents) | the sections of the site and their subsections |
| `culling.html` (culling-table) | all 10,894 culled papers with every vote, the revote, the exclusionary criterion and the decision; search, filters, sorting; one page per record (`culling-record.html?id=C123`) with the abstract and how the case was decided; the exclusionary criteria of Table 9 with the papers each rule decided (`culling.html?view=criteria`) |
| `coding.html` (coding-table) | the deep-coded papers, searchable by any coder's code, the consensus code and the theme; with "coders disagreed", every disagreement with both answers and its outcome; one page per paper (`paper.html?id=C308`) with its disagreements and outcomes, both coders' codes, the consensus, how it was resolved and the themes |
| `themes.html` (Themes) | the questions of Table 1 (click a question to open its chart of themes or answers, the papers in each, its codes-to-themes flow and every paper's codes; the not-coded conclusion quote and "Partially relevant" are left out here), the summary table written in LaTeX (the 84 papers grouped by type of study, each linked to the paper's page at its publisher or venue; download the `.tex`), the Question Set as a tree, and "Codes to themes": the flows of the 9 questions with themes (click a code or a theme to list its papers; the same flows as SVG files in `figures/themes/`); each question also has its own page (`question.html?q=...`) |
| `irr.html` (IRR (pre-resolution)) | the two coders' answers compared before disagreements were resolved |
| `codes.html` (codes) | the codebook: every code of the consensus records for each of the 21 coded questions (a click on a code lists its papers, by year, primary law and type of study), then the 84 final papers by the 21 coded questions (consensus codes, or themes) |
| `coders.html` (coders stats) | votes and papers per coder and per coder pair, and how ties were broken |
| `expansion.html` (2023-24 expansion) | the culling of the 2023-2024 pull and the fully deep-coded papers; one page per paper (`expansion-paper.html?id=E5`) |
| `paper-tables.html` (The paper's tables, under Themes) | every table of the paper (Tables 1 to 10, Appendix F) and the numbers of Figure 1, made by `scripts/paper_tables.py` and compared with what the paper prints: each as HTML with the papers behind every row and the paper's value next to each computed one, its LaTeX source and the table as CSV (`figures/paper_tables/`) |
| `recall.html` (Recall) | the recall check: the top 3 runs and the papers they called relevant, with the coders' votes on them; every Phase 6 run; the calibration set and the 1,090, one row per paper with each top run's answer; the prompts v1 to v9 (each version in full, or its changes against the one before); the scripts and the strings replaced in them |
| `downloads.html` (Downloads) | the data files, with what each contains |
| `list.html?g=...` | the papers behind one number of Figure 1 or another group (e.g., `list.html?g=cal80`) |
| `search.html?q=...` | search across papers, questions, themes and codes |

The data tables have a "Download this table (CSV)" button for the rows they show, and a link to the full data file.
Each page's address holds everything that is shown (filters, sorting, page of results, the questions opened on the
Themes page), so a view can be bookmarked or shared, and the browser's Back button returns to it. The "Smaller" and
"Bigger" buttons at the top of every page make all text smaller or larger; the choice is kept in your browser only. A box that
scrolls inside shows "Scroll for more"; an "i" button explains the number next to it.

## Files

| | |
|---|---|
| `index.html` and the other `.html` files | the pages |
| `assets/` | the script and the stylesheet shared by all pages (`site.js`, `site.css` with the text and heading fonts, `prefs.js` for the reader's settings), the Font menu's other fonts (`font-<name>.css`), Highcharts, and the font licenses (`fonts/`) |
| `data/` | the data the pages read, generated from the CSV files in `../data/` |
| `figures/` | Figure 1 of the paper, the pipeline figure, the summary table (`sok_table.tex` and its rendering `sok_table.svg`), one codes-to-themes figure for each of the 9 questions with themes (`themes/`), and the paper's tables as LaTeX and CSV (`paper_tables/`, made by `scripts/paper_tables.py`) |
| `serve.py` | the local web server (see above) |
