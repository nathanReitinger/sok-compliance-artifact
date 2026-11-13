# 03 — Deep coding (full-paper qualitative coding)

Process (paper Sections 3.3–3.4): each paper was coded independently by two coders using the Question Set
(Table 2; [`question_set.csv`](question_set.csv)), each entering their own record in the coding tool. Disagreements were
resolved in a negotiation phase and the outcome was entered as a single **consensus record**; Coder D broke ties
when the two could not agree (the tool stores no separate tie-break record — the outcome is the consensus record). Coders could also vote that a paper was not relevant after a full read (all answers set to `noGoodFit`).
Papers were reassigned if a coder was an author.

**139 coding records** = 13 seed papers (`S…`) + 126 culled papers (`C…`). One seed record
(S6) is marked *unofficial* in the source data and was never coded; without it, **138 papers** advanced to deep
coding (Figure 1): **84 final corpus** + **54 removed** (45 not relevant after a full read, 7 found to be
published in 2023, 2 not relevant per abstract). 129 of the 138 were read and coded (126 by two coders, 3 by
one); the other 9 were removed before coding. 6 papers were used to develop the Question Set (`used_to_develop_question_set`).

## Files

* **`coding_guidelines.md`** — the rules page of the deep-coding tool, with its saved versions.
* **`coded_papers.csv`** — one row per coded paper: title, authors, venue and year (final corpus, from the paper's
  bibliography), reference number in the paper, DOI/URL, how it entered coding (seed / culling stage), coding status
  and **how that status was determined**, coders, each coder's relevance vote, consensus record, Appendix F number,
  dates.
* **`coding_decisions.csv`** — one row per paper × question (3,058 rows): `coder_1_code`, `coder_2_code` (raw, as
  entered), `agreement` (after ignoring case, spacing and empty placeholders such as `--`/`na`), `consensus_code`,
  `how_resolved`, `consensus_matches` (whose code the consensus adopted), and `themes_counted_in_paper` (the theme(s)
  this paper contributed to in Tables 3–8).
* **`coding_records_raw.csv`** — the raw records as stored in the tool, one row per coder record and consensus
  record, one column per question, plus the tool's flag `user_says_they_are_done`.
* **`resolution_by_question.csv`** — the summary below.
* **`pdf_annotations.csv`** — the highlights each coder made on the PDFs while coding: paper, coder, date, type, page
  and position (the text of the few annotation comments is not released).
* **`codebook_options.csv`** — the codebook as offered in the coding tool: for every question, the list of codes coders
  could pick from, which grew during open coding as coders added new codes (in the order they were added).
* **`codebook.csv`** — the codebook as used: every code of the consensus records of the 84 final papers, for each coded
  question, one row per code; the wordings of the same code merged, the coders' own included (case, spelling, notation,
  a venue's name and abbreviation), with the other wordings, the number and the ids of the papers whose consensus has
  the code, the papers where a coder entered it, and the themes it was counted under. A code that only one coder entered
  and no consensus kept is not listed. Made by `scripts/codebook.py`.
* **`coder_counts.csv`, `coder_pairs.csv`** — papers coded per coder and per coder pair (see also [`../../CODERS.md`](../../CODERS.md)).

Coder comments are not released: the coders' negotiation notes, reading notes, notes on exclusions and the coding
tool's free-text `myths` field (notes on a paper's legal claims, not one of the 22 questions).

Years outside 2018–2022: S3 (2016) is a seed paper, known before the search. C9222 ("Towards a comprehensive
analytical framework for smart toy privacy practices") is coded 2017 by both coders; it is a 2018 paper, in the
proceedings of STAST 2017 published by ACM in 2018 (https://dl.acm.org/doi/proceedings/10.1145/3167996).

`how_resolved` values: **agreed** (both coders gave the same code); **consensus = one coder's answer**; **consensus = both coders' answers combined**;
**consensus = revised answer** (e.g., wording standardized, or a code agreed in discussion); **agreed; consensus edited**.

## Resolution per question (final corpus, 84 papers)

How the consensus was reached where the two coders' answers differed (or the consensus was edited), per coded question.
*Paper's primary conclusion* is not listed: it is a quotation each coder copied for reference, not a code
(`coded = no` in `question_set.csv`), and it is left out of every count and statistic.
In 11 of the 84 final papers one coder initially voted the paper *not relevant* (`noGoodFit`) while the other coded
it; these relevance disagreements were resolved in negotiation in favor of keeping the paper (see `how_status_was_determined`
in `coded_papers.csv`).

| Section | Question | Agreed with one coder | Combined both codes | Revised | Same code, consensus edited |
|---|---|---|---|---|---|
| General | Conference | 7 | 0 | 0 | 0 |
| General | Year | 1 | 0 | 0 | 0 |
| General | Legal Expertise | 4 | 0 | 0 | 0 |
| General | Primary law being studied | 18 | 0 | 2 | 0 |
| General | Evidence of non-compliance | 2 | 0 | 0 | 0 |
| General | Multi-law paper | 12 | 0 | 0 | 1 |
| General | Partially relevant | 25 | 0 | 0 | 1 |
| Technical | Technical type of study | 46 | 2 | 11 | 1 |
| Technical | Resource used to find companies to audit | 37 | 2 | 14 | 0 |
| Technical | Tools used to assess compliance | 49 | 4 | 9 | 0 |
| Technical | Technical limitations noted | 20 | 0 | 0 | 0 |
| Technical | Technical limitations were | 37 | 9 | 13 | 0 |
| Legal | Pincite used | 15 | 0 | 42 | 0 |
| Legal | Resources used to define law | 45 | 1 | 6 | 0 |
| Legal | Method for law-to-technical translation | 47 | 3 | 9 | 0 |
| Legal | Were legal limitations noted | 26 | 0 | 0 | 2 |
| Legal | Legal limitations were | 28 | 5 | 4 | 0 |
| Ethics | Did this paper discuss ethics | 10 | 0 | 0 | 0 |
| Ethics | Methods used to address ethics | 19 | 2 | 9 | 0 |
| Ethics | Ethical limitations noted | 18 | 0 | 0 | 0 |
| Ethics | Ethical limitations were | 14 | 0 | 1 | 0 |
