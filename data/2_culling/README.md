# 02 — Culling (title/abstract relevance votes)

Every paper's title and abstract (authors and venue hidden) was read by two coders, who each voted *relevant* or *not relevant* to the Research Objective — did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. 

The first 80 papers (ids 1–80, a random subset) were culled by all five culling members to calibrate the criteria. If both coders voted *relevant* the paper was included; if both voted *not relevant* it was excluded. 

Split papers were re-voted on and then determined per exclusionary criteria (Appendix E, Table 9). Records were also be marked *not a paper* (front matter, workshop summaries, etc.).

- Each exclusionary rule has a rule code (`1a`, `1b`, `2`, `3`, `4`, `5`, `6a`, `6b`, `7`), recorded per paper in
  `exclusionary_criterion_code`. 
- CART was used to code: https://joss.theoj.org/papers/10.21105/joss.06494

## Files

**`culling_decisions.csv`** — one row per paper in the culling tool (10,894 rows):

| Column | Meaning |
|---|---|
| `paper_id`, `cart_id` | id in the culling tool (`C<id>`) |
| `title`, `doi`, `url`, `venue`, `year`, `found_via` | identification and where the paper came from (see `data/1_initial_corpus/`) |
| `duplicate_group` | ids that are records of the same paper (merged in the tool); a group is one paper |
| `calibration_batch` (different from recall calibration batch) | `yes` for the 80 calibration papers voted on by all five members |
| `n_votes`, `votes` | each vote cast, as `Coder X: relevant` / `not relevant` / `not a paper` |
| `round1_outcome` | `all voters: relevant`, `all voters: not relevant`, `split (…)`, or `not a paper` |
| `revote_votes (original -> revised)`, `revote_outcome` | the revote of split papers |
| `exclusionary_criterion_code`, `exclusionary_criterion (Table 9)`, `exclusionary_criterion_decision` | the rule code, its criterion as worded in Table 9, and the decision under it (mostly papers still split after the revote; see `exclusionary_criteria.csv` for the records decided otherwise) |
| `outcome_from_this_ids_votes` | the outcome implied by this id's own votes |
| `listed_in_authors_relevant_list` | where the paper appears in the authors' recorded list of relevant papers |
| `final_culling_decision` | the decision used for the paper |
| `decision_path` | the whole path in words, e.g. `Round 1 (two coders): split … \| revote: still split \| exclusionary criterion 1b applied (include) \| => relevant (exclusionary criteria)` |
| `advanced_to_deep_coding` | `yes -> <paper_id> (<coding status>)` if the paper was deep-coded |
| `consistency_note` | flags the rare cases where a record's own votes and its final decision differ (a duplicate record, or a calibration paper whose discussion outcome was not carried forward) |

- Coder comments (comments left during the revote and criteria step, the calibration discussion) are not released; the votes and decisions are.

- Duplicate records of the same paper (e.g., found by two sources with slightly different titles) were merged 

- **`culling_guidelines.md`** — the guidelines page every culling member saw in the culling tool: the relevancy criteria {measure} {legal} {compliance}, the voting rules, and every saved version of the page (it was refined while the calibration batch was voted on).

- **`culling_tool_records_raw.csv`** — every row the culling tool stored (votes and "opened the paper" events), per paper.

- **`revote_sheet_raw.csv`** — the revote / exclusionary-criteria sheet as filled in by the coders.

- **`culling_votes_raw.csv`** — every vote as entered (one row per vote; 22,305 rows): `stage`
  (`calibration`, `round 1 (pair)`, `revote`, `exclusionary criteria`), `coder`, `vote`, `date_utc`.

## Reconciliation with the paper's Figure 1 and Section 3.2

The id lists behind the 108, 24, 65, 12 and seed boxes of Figure 1 are in [`figure1_lists.csv`](figure1_lists.csv).

| Figure 1 box | Paper | Data | Note |
|---|---|---|---|
| Culled | 10,894 | 10,894 | 80 calibration papers voted on by all five members (76 with five votes; 4 marked 'not a paper'), 10,814 in pairs |
| Round 1: relevant | 108 | 108 | identical to the authors' list, record for record; 93 distinct papers |
| Round 1: split (?) | 206 | 206 | 211 distinct split papers (213 records) were sent to the revote; 5 of them were already relevant in round 1 through a duplicate record and went no further (in neither the 24 nor the 65 list). The other 206 are the papers of the 24 and the 65 lists (3 papers are on both) plus 120 papers not relevant after the revote. |
| Revote: relevant | 24 | 28 | (not discrepancy) 24 new papers + 4 duplicate records of round-1 papers |
| Revote: not relevant | 117 (text) | 121 | (not discrepancy) some papers on not seen as duplicate per title-level, as computed by the culling script |
| Revote: still split (?) | 65 | 62 | (not discrepancy) exclusionary criteria applied to 65 = 62 still split + 3 re-checked papers already relevant after the revote |
| Exclusionary criteria: relevant | 12 | 12 | 3 of these were also relevant after the revote; one further paper (C7015) is recorded as 1b in the tool but corrected to 1a in the authors' sheet and is therefore not relevant |
| Seed set | 13 | 13 | known a priori |
| Total | 157 | 157 | sum of the boxes (includes duplicate records) |
| Removed duplicates | 138 | 138 | 15 duplicate records among the 108, 3 papers counted in both the 24 and the 12, 1 seed record never coded |

--

Exclusionary criteria (records in `culling_decisions.csv`, by code and decision):

| Code | Decision | Papers |
|---|---|---|
| 1a | not relevant | 13 |
| 1b | relevant | 7 |
| 2 | not relevant | 11 |
| 3 | not relevant | 9 |
| 4 | not relevant | 2 |
| 5 | not relevant | 11 |
| 6a | not relevant | 10 |
| 6b | relevant | 4 |
| 7 | relevant | 1 |
