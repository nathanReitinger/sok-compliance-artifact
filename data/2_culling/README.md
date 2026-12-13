# 02 — Culling (title/abstract relevance votes)

Process (paper Section 3.2): every paper's title and abstract (authors and venue hidden) was read by two coders, who
each voted *relevant* or *not relevant* to the Research Objective — did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩.
The first 80 papers (ids 1–80, a random subset) were culled by all five culling members to calibrate the criteria.
If both coders voted relevant the paper was included; if both voted not relevant it was excluded. Split papers were
discussed and **re-voted by the same two coders**; papers still split were decided by **Coder D, applying the
exclusionary criteria** of Appendix Table 10. Records can also be marked *not a paper* (front matter, workshop
summaries, etc.).

Each criterion has a rule code (`1a`, `1b`, `2`, `3`, `4`, `5`, `6a`, `6b`, `7`), recorded per paper in
`exclusionary_criterion_code`. Table 10 prints the criteria without these codes, in the order 1a, 1b, 2, 4, 3, 5, 6a,
6b, 7. **`exclusionary_criteria.csv`** has one row per criterion in that order: `code`, `table10_row`, `criterion`,
`include` (Table 10's Yes/No), `records` (how many records have the rule), `decided_by_this_rule` (the records whose
final decision came from the rule) and `recorded_but_decided_otherwise` (records that also have a rule but were decided
by the revote, as a seed paper, or through a duplicate record, with that decision). The visualizer shows the same
table with the titles (culling-table, 1.4).

## Files

**`culling_decisions.csv`** — one row per paper in the culling tool (10,894 rows):

| Column | Meaning |
|---|---|
| `paper_id`, `cart_id` | id in the culling tool (`C<id>`) |
| `title`, `doi`, `url`, `venue`, `year`, `found_via` | identification and where the paper came from (see `data/1_initial_corpus/`) |
| `duplicate_group` | ids that are records of the same paper (merged in the tool); a group is one paper |
| `calibration_batch` | `yes` for the 80 calibration papers voted on by all five members |
| `n_votes`, `votes` | each vote cast, as `Coder X: relevant` / `not relevant` / `not a paper` |
| `round1_outcome` | `all voters: relevant`, `all voters: not relevant`, `split (…)`, or `not a paper` |
| `revote_votes (original -> revised)`, `revote_outcome` | the revote of split papers |
| `exclusionary_criterion_code`, `exclusionary_criterion (Table 10)`, `exclusionary_criterion_decision` | the rule code, its criterion as worded in Table 10, and the decision under it (mostly papers still split after the revote; see `exclusionary_criteria.csv` for the records decided otherwise) |
| `outcome_from_this_ids_votes` | the outcome implied by this id's own votes |
| `listed_in_authors_relevant_list` | where the paper appears in the authors' recorded list of relevant papers |
| `final_culling_decision` | the decision used for the paper |
| `decision_path` | the whole path in words, e.g. `Round 1 (two coders): split … \| revote: still split \| exclusionary criterion 1b applied (include) \| => relevant (exclusionary criteria)` |
| `advanced_to_deep_coding` | `yes -> <paper_id> (<coding status>)` if the paper was deep-coded |
| `consistency_note` | flags the rare cases where a record's own votes and its final decision differ (a duplicate record, or a calibration paper whose discussion outcome was not carried forward) |

Coder comments (comments left during the revote and criteria step, the calibration discussion) are not released; the
votes and decisions are.

Duplicate records of the same paper (e.g., found by two sources with slightly different titles) were merged in the
tool; each record of a merged group can carry only part of the paper's votes (e.g., one vote each), so read such
papers at the level of their `duplicate_group`. The calibration batch was discussed at a team meeting on 2023-08-10;
the outcome for each discussed paper is in `decision_path`. None of the 10 calibration papers with split votes is
in the authors' relevant list, and none was revoted (the team's count of 2023-10-12, 223 splits, includes these 10; the
revote covered the other 213 records). For three of them the discussion did not record *not relevant*: C72 was recorded
as relevant, C73 was left undecided, and for C74 no decision was recorded (see `consistency_note`).

**`culling_guidelines.md`** — the guidelines page every culling member saw in the culling tool: the relevancy criteria
{measure} {legal} {compliance}, the voting rules, and every saved version of the page (it was refined while the
calibration batch was voted on).


**`culling_tool_records_raw.csv`** — every row the culling tool stored (votes and "opened the paper" events), per paper.

**`revote_sheet_raw.csv`** — the revote / exclusionary-criteria sheet as filled in by the coders (one row per
coder × split paper): votes, revised votes and criterion decisions (the coders' comments and notes in the sheet are
not released). It is the authors' newest copy of the sheet, which matches the copy saved with the culling tool except
for three later annotations: C317 and C9260 (decided in discussion) and C7015 (criterion code corrected from 1b to
1a). Titles and abstracts are shown without the tool's HTML tags.

For 12 records the culling tool gave both round-1 slots to the same coder (e.g., C732: Coder B twice): 10 with two
"not relevant" votes, which count as not relevant in round 1, and 2 with two "not a paper" votes (C8981, C9214). A record with any "not a paper" vote (proceedings front
matter, workshop summaries, posters, ...) counts as not a paper: 251 records, 2 of which had a "relevant" vote from the
other coder (C407, a poster, and C9852).

**`figure1_lists.csv`** — the paper ids behind the 108, 24, 65, 12 and seed-set boxes of the paper's Figure 1, an earlier
13-paper seed list, and the authors' recorded relevant list. The other boxes are counts over `culling_decisions.csv` and
`data/3_deep_coding/coded_papers.csv`.

**`culling_votes_raw.csv`** — every vote as entered (one row per vote; 22,305 rows): `stage`
(`calibration`, `round 1 (pair)`, `revote`, `exclusionary criteria`), `coder`, `vote`, `date_utc`.

## Reconciliation with the paper's Figure 1 and Section 3.2

The id lists behind the 108, 24, 65, 12 and seed boxes of Figure 1 are in [`figure1_lists.csv`](figure1_lists.csv).

| Figure 1 box | Paper | Data | Note |
|---|---|---|---|
| Culled | 10,894 | 10,894 | 80 calibration papers voted on by all five members (76 with five votes; 4 marked 'not a paper'), 10,814 in pairs |
| Round 1: relevant | 108 | 108 | identical to the authors' list, record for record; 93 distinct papers |
| Round 1: split (?) | 206 | 206 | 211 distinct split papers (213 records) were sent to the revote; 5 of them were already relevant in round 1 through a duplicate record and went no further (in neither the 24 nor the 65 list). The other 206 are the papers of the 24 and the 65 lists (3 papers are on both) plus 120 papers not relevant after the revote. |
| Revote: relevant | 24 | 28 | 24 new papers + 4 duplicate records of round-1 papers |
| Revote: not relevant | 117 (text) | 121 | title-level, as computed by the authors' culling script, over all 211 split papers; 120 of the 206. 206 − 24 − 65 = 117, and 3 papers are on both the 24 and the 65 list. |
| Revote: still split (?) | 65 | 62 | exclusionary criteria applied to 65 = 62 still split + 3 re-checked papers already relevant after the revote |
| Exclusionary criteria: relevant | 12 | 12 | 3 of these were also relevant after the revote; one further paper (C7015) is recorded as 1b in the tool but corrected to 1a in the authors' sheet and is therefore not relevant |
| Seed set | 13 | 13 | known a priori |
| Total | 157 | 157 | sum of the boxes (includes duplicate records) |
| Removed duplicates | 138 | 138 | 15 duplicate records among the 108, 3 papers counted in both the 24 and the 12, 1 seed record never coded |

The authors' contemporaneous culling summary reports the same counts as the data (211 split → 121 / 28 / 62 → 12 relevant,
50 not relevant); Figure 1 reports *new* papers per stage (24) and the number of papers the criteria were applied to (65), and leaves out
the 5 split papers that were already relevant in round 1 through a duplicate record (211 − 5 = 206).
Every record's own path is in `culling_decisions.csv` (`decision_path`); records that are duplicates of another record are
labeled as such.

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
