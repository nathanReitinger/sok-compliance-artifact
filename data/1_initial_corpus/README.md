# 01 — Initial corpus (what was pulled down)

Papers published 2018–2022 were gathered from two sources (paper Section 3.1, Figure 1):
(1) the proceedings of ten privacy and security venues (CCS, CHI, WWW, WPES, S&P, IPR, NDSS, PoPETs, SOUPS, USENIX)
and (2) an ACM Digital Library search for the law keywords GDPR, CCPA, CPRA, COPPA, FERPA and HIPAA.

`initial_pull_2018_2022.csv` has one row per pulled record (11,791 rows = 8,893 conference + 2,898 keyword-search).
Records describing the same paper (same title/URL, e.g., found by two keyword searches) were de-duplicated before
culling, leaving 10,894 papers.

| Column | Meaning |
|---|---|
| `scrape_row` | row number in the original scrape output |
| `source_type` | `conference` or `ACM DL keyword search` |
| `venue_or_keyword` | conference short name, or the keyword that found the paper |
| `year` | publication year as listed in the proceedings (blank for keyword-search records, which were restricted to 2018–2022 in the query) |
| `title`, `doi`, `url` | identification of the paper (`doi` is extracted from the URL when present) |
| `abstract` | the abstract as scraped (HTML removed) |
| `session_or_keyword` | conference session, or the keyword that found the record |
| `culling_paper_id` | the id this record was loaded as in the culling tool (`C<id>`), see `data/2_culling/` |
| `loaded_into_culling_tool` | whether the record maps to a culling id |

Counts per source:

| Source | Records |
|---|---|
| CHI | 3512 |
| keyword: GDPR | 1976 |
| WWW | 1629 |
| CCS | 1070 |
| USENIX | 881 |
| IEEE | 518 |
| keyword: HIPAA | 429 |
| NDSS | 424 |
| PoPETS | 409 |
| keyword: CCPA | 293 |
| IPR | 193 |
| SOUPS | 159 |
| keyword: COPPA | 106 |
| WPES | 98 |
| keyword: FERPA | 65 |
| keyword: CPRA | 29 |
