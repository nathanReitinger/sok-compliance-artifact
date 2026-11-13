# 5 — Expansion: 2023–2024 (culling, and the papers fully deep-coded)

To check whether the 2018–2022 corpus missed newer methods, the process was repeated for papers published in
2023–2024: a new pull from the same venues and ACM DL keyword search, culling by Coder A, Coder B, Coder D, Coder E, Coder F, and deep
coding by Coder A, Coder D, Coder E with the same Question Set (same pseudonyms as in the rest of this repository). One
difference from 2018–2022: papers still split after the revote were excluded (no exclusionary-criteria step). Deep coding was stopped after 13 papers had
been fully coded (two coders and a negotiated consensus record for every analyzed question); only those 13 are
included here — work that was still in progress when the expansion was stopped is not part of this release. Paper ids
here are `E<id>` (a separate numbering from the 2018–2022 `C<id>` ids).

## Numbers

| Step | Records |
|---|---|
| Culled (title + abstract, two coders each) | 7,172 records (6,953 distinct papers) |
| Relevant in round 1 (both coders) | 66 |
| Relevant after the revote of split papers | 20 |
| → relevant (eligible for deep coding) | 86 records (74 distinct papers; the others were pulled twice) |
| Not relevant in round 1 | 6,757 |
| Not relevant after the revote | 76 |
| Not relevant: two 'not relevant' votes in total (e.g., revote split 1–1) | 64 |
| Not a paper | 188 |
| No votes recorded | 1 |
| **Fully deep-coded** (two coders + consensus) before the expansion was stopped | 13 |

Culling rule (the authors' script): two 'not relevant' votes → excluded, two 'relevant' votes → included; otherwise the
two coders re-voted and two equal revote votes decided the paper.

## Files

| File | Content |
|---|---|
| `culling_decisions.csv` | all 7,172 records (6,953 distinct papers): title, DOI/URL, abstract, source, round-1 votes, revote votes, decision, decision path, and whether the paper was fully deep-coded (`fully_deep_coded`) |
| `culling_votes_raw.csv` | every vote (14,528) with coder and date |
| `coded_papers.csv` | the 13 fully deep-coded papers: title, DOI/URL, coders, relevance votes, consensus date |
| `coding_decisions.csv` | for each of the 13 papers and question: both coders' codes, agreement, consensus code, how it was resolved, and whose code the consensus adopted (coder comments are not released) |
