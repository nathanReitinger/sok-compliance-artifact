# 03 — Deep coding (full-paper)

Each paper was coded independently by two coders using the Question Set (Table 1; [`question_set.csv`](question_set.csv)). Disagreements were resolved in a negotiation phase and the outcome was entered as a single consensus record; ties were broken. Coders could also vote that a paper was not relevant after a full read (all answers set to `noGoodFit`). Papers were reassigned if a coder was an author.

139 coding records = 13 seed papers (`S…`) + 126 culled papers (`C…`). One seed record
(S6) is marked *unofficial* in the source data (i.e., arxiv only, not published) and was not therefore coded; without it, **138 papers advanced to deep coding** (Figure 1): 84 final corpus + 54 removed (45 not relevant after a full read, 7 found to be published in 2023, 2 not relevant per abstract). 129 of the 138 were read and coded (126 by two coders, 3 by one); the other 9 were removed before coding. 6 papers were used to develop the Question Set (`used_to_develop_question_set`).

## Files

* **`coded_papers.csv`** — one row per coded paper: title, authors, venue and year (final corpus, from the paper's bibliography), DOI/URL, how it entered coding (seed / culling stage), coding status
  and how that status was determined, coders, each coder's relevance vote, consensus record, Appendix F number, dates.
* **`coding_decisions.csv`** — one row per paper × question
* **`coding_records_raw.csv`** — the raw records as stored in the tool
* **`resolution_by_question.csv`** — IRR (per question) 
* **`codebook_options.csv`** — the codebook as offered in the coding tool: for every question, the list of codes coders could pick from, which grew during open coding as coders added new codes (in the order they were added).
* **`codebook.csv`** — the codebook as used: every code of the consensus records of the 84 final papers, for each coded question, one row per code; the wordings of the same code merged, the coders' own included (case, spelling, notation, a venue's name and abbreviation), with the other wordings, the number and the ids of the papers whose consensus has the code, the papers where a coder entered it, and the themes it was counted under. A code that only one coder entered and no consensus kept is not listed. Made by `scripts/codebook.py`.
* **`coder_counts.csv`, `coder_pairs.csv`** — papers coded per coder and per coder pair (charts: the visualizer's coders stats page).
* `how_resolved` values: agreed (both coders gave the same code); consensus = one coder's answer; consensus = both coders' answers combined; consensus = revised answer (e.g., wording standardized, or a code agreed in discussion); agreed; consensus edited.

## 

> [!WARNING]
>
> Coder comments are not released: the coders' negotiation notes, reading notes, notes on exclusions and the coding tool's free-text `myths` field (notes on a paper's legal claims, not one of the 22 questions).

- Years outside 2018–2022: 
  - S3 (2016) is a seed paper, known before the search. 
  - C9222 was coded 2017 by both coders (stamped as 2017), but later corrected to be 2018 as it was in the proceedings of STAST 2017 but published by ACM in 2018 (https://dl.acm.org/doi/proceedings/10.1145/3167996).

- *Paper's primary conclusion* is not listed: it is a quotation each coder copied for reference, not a code
  (`coded = no` in `question_set.csv`), and it is left out of every count and statistic.
- In 11 of the 84 final papers one coder initially voted the paper *not relevant* (`noGoodFit`) while the other coded it; these relevance disagreements were resolved in negotiation in favor of keeping the paper (see `how_status_was_determined` in `coded_papers.csv`).
