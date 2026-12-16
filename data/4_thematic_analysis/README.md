# 04 — Thematic analysis (from consensus codes to the themes in the paper)

Process (paper Section 3.5). After all consensus records were entered, one member of the research team went through
every question of the Question Set, in two passes, and the coding team reviewed all groupings:

1. **Collapse variants of the same code** — most answers are free text, so the same code was typed in different
   ways (e.g., `None` vs `N/A`, upper/lower case, `--`).
2. **Group similar codes into themes** — e.g., `web scrape`, `website analysis` and `advertising platform audit` →
   *Website analysis*.

These rules were written as code in the authors' analysis script. **The mapping in this folder was not re-typed:** it
was produced by executing the analysis script's own collapsing functions on the 84 consensus records and
recording every input → theme assignment. The resulting counts reproduce the paper's tables exactly
(68 of 68 table rows; see below). Percentages use the denominator stated in the
paper (all papers, papers that noted limitations, or papers that discussed ethics). A paper counts once per theme even
if several of its codes fall into that theme.

Flow: **Coder 1 code + Coder 2 code → consensus code (data/3_deep_coding) → collapsed variant → theme → row label printed in the paper**.

## Files

* **`code_to_theme_mapping.csv`** — every distinct consensus code (as passed to the collapsing step) → theme →
  label printed in the paper, with the number of final-corpus papers that used the code and their ids.
* **`theme_counts.csv`** — papers per theme, denominator, percentage from the data next to the percentage printed in
  the paper, and the ids of the papers in each theme (look them up in `data/3_deep_coding/coded_papers.csv`).

| Column | File | Meaning |
|---|---|---|
| `question`, `question_key` | both | the question of Table 1 (`question_key` as in `data/3_deep_coding/question_set.csv`) |
| `code_as_entered (after a.py normalization)` | mapping | a consensus code as passed to the analysis script's collapsing step |
| `theme (a.py)` | both | the theme the analysis script assigns |
| `label_in_paper` | both | the theme's label as printed in the paper (empty for themes reported only in the text) |
| `where_in_paper` | both | the table or section that reports the theme |
| `n_final_papers_with_this_code`, `final_papers_with_this_code` | mapping | how many final-corpus papers used the code, and their ids (`S<n>` seed papers, `C<n>` culled papers; separated by `; `) |
| `n_papers`, `papers` | counts | papers in the theme (each paper once) and their ids |
| `denominator`, `denominator_is` | counts | the papers the percentage is taken of (all 84, or those that noted limitations or discussed ethics) |
| `percent_from_data`, `percent_printed_in_paper`, `check` | counts | the percentage computed here, the one printed in the paper, and whether they match |
* **Flow diagrams** — one per question (codes on the left, themes on the right; band width = papers). They live with
  the rest of the visual material in [`visualizer/figures/themes/`](../../visualizer/figures/themes/); the visualizer's
  Themes page (`visualizer/themes.html`) and each question's page show the same flows as interactive figures (click a
  code or a theme to list its papers), and each question's page lists the papers per theme:

* [ethical_limitations_were](../../visualizer/figures/themes/ethical_limitations_were.svg)
* [ethics_methods_were](../../visualizer/figures/themes/ethics_methods_were.svg)
* [legal_application_of_definition_of_law_method](../../visualizer/figures/themes/legal_application_of_definition_of_law_method.svg)
* [legal_definition_of_law](../../visualizer/figures/themes/legal_definition_of_law.svg)
* [legal_limitations_were](../../visualizer/figures/themes/legal_limitations_were.svg)
* [technical_limitations_were](../../visualizer/figures/themes/technical_limitations_were.svg)
* [technical_target_resource_generation](../../visualizer/figures/themes/technical_target_resource_generation.svg)
* [technical_tools_used](../../visualizer/figures/themes/technical_tools_used.svg)
* [technical_type_of_study](../../visualizer/figures/themes/technical_type_of_study.svg)

## Tables 2–7 recomputed from the data

### Table 2 — Technical type of study (percent of 84 all papers)

| Row in paper | Theme in analysis script | Papers | % (data) | % (paper) | Check |
|---|---|---|---|---|---|
| Website analysis | Website analysis | 36 | 43 | 43 | match |
| Document analysis | Document analysis (e.g., privacy policy text) | 22 | 26 | 26 | match |
| Self-management request | Self-management request (e.g., access) | 17 | 20 | 20 | match |
| Tool developed | Tool developed (e.g., automated compliance check) | 15 | 18 | 18 | match |
| Mobile app analysis | Mobile app analysis | 12 | 14 | 14 | match |
| Qualitative or quantitative work | User study (qualitative or quantitative) | 10 | 12 | 12 | match |
| Adversarial experiment | Adversarial experiment | 3 | 4 | 4 | match |
| Custom resource analysis | Custom resource analysis (e.g., WHOIS records) | 3 | 4 | 4 | match |
| Software tool analysis | Software tool analysis | 3 | 4 | 4 | match |
| Static or dynamic analysis | Static or dynamic analysis | 2 | 2 | 2 | match |
| Re-identification attack | Re-identification attack | 1 | 1 | 1 | match |
| Theory-based proofs | Theory-based proofs | 1 | 1 | 1 | match |
| VPA analysis | Virtual Personal Assistant analysis | 1 | 1 | 1 | match |
### Table 3 — Technical limitations were (percent of 61 papers noting technical limitations)

| Row in paper | Theme in analysis script | Papers | % (data) | % (paper) | Check |
|---|---|---|---|---|---|
| Dataset issues | Dataset issues (e.g., limited in scope, bias, convenience sample, language exclusions) | 38 | 62 | 62 | match |
| False negatives/positives | False negatives and false positives in results due to imperfect measurement technique | 17 | 28 | 28 | match |
| Lower bound identified, but not upper | Lower bound identified, but not upper (e.g., no fewer than n targets non-compliant) | 13 | 21 | 21 | match |
| Ecological validity issues | Ecological validity issues (e.g., simulated users, help given during subject access requests) | 8 | 13 | 13 | match |
| Imperfect ML/NLP | Imperfect ML/NLP performance metrics | 8 | 13 | 13 | match |
| Tool-based imperfections | Tool-based imperfections (e.g., web scraping corner case errors, layered privacy policies fail) | 8 | 13 | 13 | match |
| Anti-audit techniques possible | Anti-audit techniques may have impacted results (e.g., web scraping study noted anti-crawler effects) | 5 | 8 | 8 | match |
| Manual limits | Manual limits (e.g., hard to scale due to manual effort required) | 5 | 8 | 8 | match |
| Partial observations | Unsure how data used by targeted entity | 5 | 8 | 8 | match |
| Ground truth unknown | Ground truth unknown (e.g., unsure what a complete data access request is) | 3 | 5 | 5 | match |
| Abnormal circumstances | Current events may have normal operations (e.g., COVID impacted business operations) | 1 | 2 | 2 | match |
| No optimizations implemented | No optimizations implemented | 1 | 2 | 2 | match |
| Unstudied factors impacted results | Unstudied factors may have impacted results | 1 | 2 | 2 | match |
| Unverified external data used | Unverified external data used | 1 | 2 | 2 | match |
### Table 4 — Method for law-to-technical translation (percent of 84 all papers)

| Row in paper | Theme in analysis script | Papers | % (data) | % (paper) | Check |
|---|---|---|---|---|---|
| Presence of information | Presence of information (e.g., phrase/hyperlink in privacy policy, app settings, SAR completness) | 32 | 38 | 38 | match |
| Measured behavior | Behavior of app, website, or virtual personal assistant (e.g., website followed privacy policy) | 29 | 35 | 35 | match |
| Custom legal-to-technical | Author created their own legal-to-technical definition (e.g., right to portability requires csv or json) | 18 | 21 | 21 | match |
| Legal opinion | Legal opinion | 7 | 8 | 8 | match |
| Tool determined compliance | Application of a tool, software, or analytical template (e.g., qual. coding, ML classifier, impact assessment) | 5 | 6 | 6 | match |
| N/A | N/A -- the authors did not specify | 5 | 6 | 6 | match |
| Timing | Timing (e.g., failing or adhering to legal time limits) | 4 | 5 | 5 | match |
| Formal logic, proof, or graph | Formal logic, proof, or graph | 3 | 4 | 4 | match |
| User opinion | User opinion (e.g., whether a subject access request seemed complete to a user) | 2 | 2 | 2 | match |
| Medical opinion | Medical opinion | 1 | 1 | 1 | match |
### Table 5 — Legal limitations were (percent of 39 papers noting legal limitations)

| Row in paper | Theme in analysis script | Papers | % (data) | % (paper) | Check |
|---|---|---|---|---|---|
| Court/authority not yet considered terms exactly | Court or authority has not yet considered or defined terms exactly | 18 | 46 | 46 | match |
| How data processed by entity changes legal outcome | Unsure of how data actually processed by targeted entity | 12 | 31 | 31 | match |
| Exceptions not analyzed | Exceptions not considered or only considered in part (e.g., law may not apply) | 10 | 26 | 26 | match |
| Other non-compliance may exist | Targeted entity may be non-compliant in other ways | 3 | 8 | 8 | match |
| Law studied not in force yet | Law studied is not in force (e.g., grace period) | 2 | 5 | 5 | match |
| Biases in comparing multiple methods to fulfill law | Biases in comparing multiple methods to fulfill law (filling out form versus sending letter) | 1 | 3 | 3 | match |
| Finding compliance, but non-compliance may exist | False negatives (e.g., targeted entity might not be compliant even if study found compliance) | 1 | 3 | 3 | match |
| Non-legal interpretation of legal instruments | Non-legal interpretation of legal instruments | 1 | 3 | 3 | match |
| Results based on current law and law might change | Results based on current law and law might change | 1 | 3 | 3 | match |
| The identity of the non-compliant entity is unclear | Who non-compliant entity is is unclear (multiple parties could have violated the law) | 1 | 3 | 3 | match |
### Table 6 — Methods used to address ethics (percent of 34 papers discussing ethics)

| Row in paper | Theme in analysis script | Papers | % (data) | % (paper) | Check |
|---|---|---|---|---|---|
| IRB, institutional guidance, or ethics committee | IRB, institutional guidance, or ethics committee involved | 14 | 41 | 41 | match |
| Targeted entities’ information kept private | Targeted entities' information kept private | 10 | 29 | 29 | match |
| Coordinated disclosure of non-compliance | Responsible disclosure (informing entity of non-compliance) | 9 | 26 | 26 | match |
| Ethics review unnecessary | IRB/ethics dismissed as unnecessary | 7 | 21 | 21 | match |
| Fictitious accounts or data used | Fictitious accounts or data used | 6 | 18 | 18 | match |
| No breaking laws (e.g., no falsified documents) | Refrain from breaking laws or terms of use (e.g., no use of falsified documents) | 6 | 18 | 18 | match |
| Minimization of data used or collected | Minimization of data used or collected in study | 5 | 15 | 15 | match |
| Authors’ own accounts or data used | Authors' own accounts or data used | 4 | 12 | 12 | match |
| Steps taken to minimize human risk or exposure | Steps taken to minimize human risk or exposure | 4 | 12 | 12 | match |
| Consent | Consent | 3 | 9 | 9 | match |
| Ensuring study does not deviate from standard workflow of company | Ensuring study does not deviate from standard workflow of company | 3 | 9 | 9 | match |
| Secure data handling practices (e.g., encryption) | Secure data handling practices observed (e.g., encryption) | 3 | 9 | 9 | match |
| Legal review of study | Legal review of study to ensure no illegal methods in use | 2 | 6 | 6 | match |
| Preemptively sharing purpose of study | Preemptively sharing purpose of study | 2 | 6 | 6 | match |
| Debriefing about study purpose | Debriefing (informing entity of purposes of study) | 1 | 3 | 3 | match |
### Table 7 — Ethical limitations were (percent of 34 papers discussing ethics)

| Row in paper | Theme in analysis script | Papers | % (data) | % (paper) | Check |
|---|---|---|---|---|---|
| No consent obtained | No consent obtained (e.g., deception deemed necessary), but noted desirability of consent | 6 | 18 | 18 | match |
| Research caused company effort | Research caused stress or additional work for targeted organizations, but unavoidable | 4 | 12 | 12 | match |
| Felt it necessary to follow the law | Limited efficacy of malicious attack, but felt it necessary to follow the law | 2 | 6 | 6 | match |
| Failed ethical method | Attempted a method to help with ethical aspects of study, but method failed | 1 | 3 | 3 | match |
| Breaking entities’ terms of use | Breaking terms of use considered necessary to study, but not ideal | 1 | 3 | 3 | match |
| No ethics review available | No IRB review, but none available at researchers' institution | 1 | 3 | 3 | match |

The labels in the paper's tables are shortened versions of the theme names used in the analysis
(`label_in_paper` column).
