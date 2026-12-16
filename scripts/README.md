# Scripts



## All Tables Reproduction

```
python3 paper_tables.py
```

Produces the tables as found in the paper based on datasets from data folder. 

```
(base) --@---8 scripts % python3 paper_tables.py     
NOT PART OF PAPER, repo-only
Figure 1 (fig:overview): Conferences: CCS, CHI, IPR, NDSS, PoPETS, S&P, SOUPS, USENIX, WPES, WWW. ACM Digital Library law keywords: CCPA, COPPA, CPRA, FERPA, GDPR, HIPAA.
   records from 10 conferences | 8893
   records from 6 ACM Digital Library law keywords | 2898
   culled (title and abstract) | 10894
   round 1: relevant | 108
   round 1: split | 206
   revote: relevant | 24
   exclusionary criteria applied | 65
   exclusionary criteria: relevant | 12
   seed set | 13
   total | 157
   coded (duplicates removed) | 138
   final corpus | 84

...
```



## Per Table Specifics

```
python3 show_tables.py <table desired>
```

Shows each table in detail. 

```
python3 show_tables.py 2
```

```

Step 1  raw data: data/3_deep_coding/coding_decisions.csv
        3,058 rows (paper x question); the final corpus: 84 papers, 1,848 rows
Step 2  themes: column themes_counted_in_paper of data/3_deep_coding/coding_decisions.csv, and data/4_thematic_analysis/code_to_theme_mapping.csv (478 codes)

...

                         Table 2  codes merged  papers  of   %
                Website analysis             3      36  84 43%
               Document analysis             3      22  84 26%
         Self-management request             2      17  84 20%
                  Tool developed             1      15  84 18%
             Mobile app analysis             2      12  84 14%
Qualitative or quantitative work             4      10  84 12%
          Adversarial experiment             2       3  84  4%
        Custom resource analysis             2       3  84  4%
          Software tool analysis             1       3  84  4%
      Static or dynamic analysis             2       2  84  2%
        Re-identification attack             1       1  84  1%
             Theory-based proofs             1       1  84  1%
                    VPA analysis             1       1  84  1%
        totals: 25 codes merged; 126 paper counts over the rows; 84 of the 84 papers are in at least one row, 0 in none
```



## Misc.

- `codebook.py` generates the full codebook (answers per questions per paper) and saves it at `data/3_deep_coding/codebook.csv`

- `compute_agreement.py` produces the pre-IRR statistics on each question asked of each paper 

- `recall/` is a folder with code related to the recall task. This code requires modifications per user to run on a gated HPC. The code was set to run on the author's HPC and is provided as an example only. 

- `recall_tables.py` shows the performance metrics from the top-3 LLMs on the recall task 

- `soktable.py` produces the latex tabel found in the visualizer (Section 4.2) or at `/visualizer/figures`

  

 



