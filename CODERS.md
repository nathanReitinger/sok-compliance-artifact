# Who coded what (culling and deep coding)

All people are shown as pseudonyms (Coder A–F), the same in culling and deep coding. Computed from
[`data/2_culling/culling_votes_raw.csv`](data/2_culling/culling_votes_raw.csv) and
[`data/3_deep_coding/coded_papers.csv`](data/3_deep_coding/coded_papers.csv); also as CSV in
`data/2_culling/coder_counts.csv`, `data/2_culling/coder_pairs.csv`, `data/3_deep_coding/coder_counts.csv`, `data/3_deep_coding/coder_pairs.csv`.

## Culling (title/abstract votes)

| Coder | Calibration votes | Round-1 votes | Revote votes | Total |
|---|---|---|---|---|
| Coder B | 76 | 5772 | 105 | 5953 |
| Coder C | 76 | 242 | 11 | 329 |
| Coder D | 76 | 7306 | 129 | 7511 |
| Coder E | 80 | 4474 | 86 | 4640 |
| Coder F | 76 | 3618 | 110 | 3804 |

Coders who voted on the same paper in round 1 (records per combination). Single-coder rows are records carrying one
vote (one of two records of a duplicated paper, whose other record carries the other vote; or a record one coder marked
"not a paper"), and the 12 records whose two round-1 votes came from the same coder (10 voted "not relevant" twice, 2
"not a paper" twice).

| Coders | Records |
|---|---|
| Coder B + Coder D | 3135 |
| Coder D + Coder E | 2230 |
| Coder D + Coder F | 1716 |
| Coder B + Coder E | 1429 |
| Coder B + Coder F | 1125 |
| Coder E + Coder F | 707 |
| Coder C + Coder D | 112 |
| Coder D | 105 |
| Coder E | 54 |
| Coder C + Coder E | 52 |
| Coder B + Coder C | 50 |
| Coder F | 43 |
| Coder C + Coder F | 26 |
| Coder B | 25 |
| Coder C | 2 |
| Coder B + Coder D + Coder F | 1 |
| Coder B + Coder D + Coder E | 1 |

**Tie-breaking in culling.** Split papers were re-voted by the same two coders; papers still split after the revote
were decided by **Coder D, applying the exclusionary criteria** of Table 10 (65 papers, Figure 1; 68
records carry a criterion code, 3 of them papers already decided by the revote; see `data/2_culling/revote_sheet_raw.csv`,
columns `exclusionary_criteria_decision (FINAL62)` and `exclusionary_criterion_code (CODE)`; in
`data/2_culling/culling_votes_raw.csv` the stage `exclusionary criteria (tie-break)`). These decisions are not counted as
votes in the tables above.

## Deep coding (full papers)

| Coder | Papers coded | Final corpus | Excluded |
|---|---|---|---|
| Coder A | 56 | 36 | 20 |
| Coder D | 106 | 74 | 32 |
| Coder E | 27 | 14 | 13 |
| Coder F | 66 | 44 | 22 |

| Coder pair | Papers coded | Final corpus |
|---|---|---|
| Coder D + Coder F | 49 | 36 |
| Coder A + Coder D | 41 | 28 |
| Coder D + Coder E | 16 | 10 |
| Coder A + Coder F | 9 | 6 |
| Coder E + Coder F | 8 | 2 |
| Coder A | 3 | 0 |
| Coder A + Coder E | 3 | 2 |

**Tie-breaking in deep coding.** Every final-corpus paper has two independent coder records and one negotiated consensus record
(`data/3_deep_coding/coding_decisions.csv`: `agreement`, `how_resolved`, `consensus_matches`). When the two coders could
not agree, **Coder D broke the tie**; the outcome is the consensus record (the tool does not store the
tie-break as a separate record, so the ties are not counted per paper). In 11 final-corpus papers one coder initially voted
the paper not relevant; the consensus kept the paper (see `how_status_was_determined` in `data/3_deep_coding/coded_papers.csv`).
