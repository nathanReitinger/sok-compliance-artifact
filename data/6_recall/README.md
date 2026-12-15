# 6. The recall check

## Quick start

1. Open the visualizer's **Recall** page (section 8): the top 3 runs, the papers they found, the people's votes, the calibration set, the 1,090 and the prompts.
2. Recompute the numbers from the answers in this folder, from the repository's top folder:

   ```
   python3 scripts/recall_tables.py
   ```

   It prints the top 3 runs and the papers of the 1,090 they called relevant, and rewrites `phase6_runs.csv`, `top_runs.csv`, `papers_found.csv` and the answer columns of the two per-paper tables with the same content.
3. The scripts that ran the check are in `scripts/recall/` (its README lists every string replaced).

## What was done

A language model read the full text of papers that the culling had voted not relevant, to estimate how many relevant papers the culling missed. The model was first graded on a **calibration set** of papers whose relevance the coders had decided after reading them in full, then run on **the 1,090**: the first 1,090 papers with a readable PDF in a random order of the culled papers that both culling coders voted not relevant (pool: 10,168 papers). Orders 1 to 1,169 of that order hold the 1,090, each read in full, and 79 other papers that were skipped because no readable PDF was obtained (`sample_1090_skipped.csv`); those are not among the 1,090. Both sets were decided in one run (Phase 6) on our HPC cluster.

Every finished Phase 6 run competes; runs are ranked by calibration sensitivity only (rule: `scripts/recall/calibration_report2.py`, also in `scripts/recall_tables.py`). The top 3 runs called 12 papers of the 1,090 relevant. Two people read each of them; a split was decided by a third person who had not reviewed it.

## Files

| File | One row per | What |
|---|---|---|
| `calibration_set.csv` | paper | every paper considered for the calibration set: whether it is in it (both tests, zero-shot only, or left out, with why), its ground truth, how it entered coding, its coders and their relevance votes, its culling votes, and each top run's answer (`top_run_1` to `top_run_3`); also the 2 special papers (Phase 1 only, never scored) |
| `sample_1090.csv` | paper | the 1,090: random order, culling votes and decision, where the PDF came from, each top run's answer, and, for the papers a top run called relevant, the people's votes and decision |
| `sample_1090_skipped.csv` | paper | the 79 other papers of orders 1 to 1,169, skipped because no readable PDF was obtained (not among the 1,090), and why |
| `phase6_results.csv` | answer | every answer of every finished Phase 6 run (model, prompt version, test, set, paper, answer, ground truth; `how` = `constrained after thinking` when the answer was forced after the thinking ran out) |
| `phase6_run_settings.csv` | run and answer | the model's files (revision), vLLM, sampling, seed, context, thinking budget |
| `phase6_runs.csv` | run and answer | sensitivity, specificity, the papers of the 1,090 called relevant, the rank |
| `top_runs.csv` | run | the top 3 |
| `papers_found.csv` | paper | the papers of the 1,090 a top run called relevant, which runs, the people's decision |
| `human_review_votes.csv` | vote | each counted vote on those papers: reviewer (pseudonym), vote, date; the tie-breaker's |
| `prompts/prompts.md` | | every prompt version (v1 to v9) in full, how a decision is asked, the few-shot examples |
| `prompts/prompt_versions.csv` | version and test | the system prompts in full, what each version changed |
| `prompts/few_shot_examples.csv` | example | the 10 few-shot examples in the order shown, with the coders' final decision |

Papers are named by their release id (C = culling record, S = seed paper), as in the other folders; `paper_number` is the number the recall scripts use. People are named by the same pseudonyms as everywhere in this repository (Coder A to Coder F).

Two Phase 6 runs stopped before the end and have no results: p6_v1_Qwen4-35B-A3B-FP8_prompt-v9_20261214-011620, p6_v1_Qwen4-35B-A3B-FP8_prompt-v9_20261214-012351.
