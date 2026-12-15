# The recall check's scripts

Quick start: these are the scripts that ran the recall check, as they were; they need the papers' PDFs, a GPU cluster and the models, so they are here to be read, not run. The numbers in `data/6_recall/` are recomputed without them by `python3 scripts/recall_tables.py` (standard library only).

## What changed from the originals

Only identifying strings were replaced, nothing else: every other byte is the original's. 7 of the 17 files have a replacement.

| Replaced (what it was) | With |
|---|---|
| the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` |
| the allocation (project) id on our HPC cluster | `ALLOCATION_ID` |
| the login host of our HPC cluster | `HPC_LOGIN_HOST` |
| the name of the authors' local data folder | `<coding data folder>` |

Every replacement, by file and line:

| File | Line | Replaced | With | Times |
|---|---|---|---|---|
| relevance_qwen.py | 655 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| relevance_qwen.py | 2483 | the allocation (project) id on our HPC cluster | `ALLOCATION_ID` | 1 |
| model_presets.py | 19 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| model_presets.py | 219 | the allocation (project) id on our HPC cluster | `ALLOCATION_ID` | 1 |
| run_on_quest.py | 54 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 79 | the allocation (project) id on our HPC cluster | `ALLOCATION_ID` | 1 |
| run_on_quest.py | 85 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 86 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 105 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 106 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 107 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 205 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 217 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| run_on_quest.py | 228 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| sync_check.py | 14 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| sync_check.py | 15 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 2 |
| sync_check.py | 20 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| sync_check.py | 66 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |
| sync_check.py | 257 | the login host of our HPC cluster | `HPC_LOGIN_HOST` | 1 |
| sync_check.py | 370 | the login host of our HPC cluster | `HPC_LOGIN_HOST` | 1 |
| sync_check.py | 567 | the login host of our HPC cluster | `HPC_LOGIN_HOST` | 1 |
| final_test_build.py | 22 | the name of the authors' local data folder | `<coding data folder>` | 1 |
| final_test_build.py | 60 | the name of the authors' local data folder | `<coding data folder>` | 1 |
| final_test_build.py | 109 | the name of the authors' local data folder | `<coding data folder>` | 1 |
| calibration_build.py | 24 | the name of the authors' local data folder | `<coding data folder>` | 1 |
| calibration_build.py | 32 | the name of the authors' local data folder | `<coding data folder>` | 1 |
| calibration_build.py | 60 | the name of the authors' local data folder | `<coding data folder>` | 1 |
| yes_papers.py | 14 | the project folder on our HPC cluster (its path holds the allocation id) | `/path/to/project` | 1 |

## The files

sha256 of the original and of the file here (they differ only where a line above was replaced). "Ran in the top runs": the file is byte for byte the copy that each Phase 6 run saved when it started (its code_snapshot).

| File | What it does | Original sha256 | Released sha256 | Ran in the top runs |
|---|---|---|---|---|
| relevance_qwen.py | "yes, is relevant" / "no, not relevant" decisions with Qwen on QUEST (vLLM), in TWO TESTS: zero-shot : the instructions and the definition only few-shot : the same instructions and definition + the 10 seed examples … | `d20a70bbad6deab2` | `2d7757a47439fb35` | yes |
| model_presets.py | the models relevance_qwen.py can run, with every setting that differs between models. | `73ec596adf4f2c80` | `0ad61f3d34b7a276` | yes |
| pdf_text.py | PDF -> text with Docling, the strict "is this PDF machine-readable?" check, and the text cache. | `a1dadf3fcfdbc9ff` | `a1dadf3fcfdbc9ff` | yes |
| run_on_quest.py | start relevance_qwen.py on QUEST GPU node(s) (same srun line as your mtd_wrapper.py). | `193afaee9e5d1fee` | `67d0ed1b699ad66e` |  |
| sync_check.py | is QUEST's copy of recall/ the same as the laptop's? (plain Python 3.6, no packages needed) | `b48be168649ed5e8` | `53f647aae7999447` |  |
| phase2_download.py | Phase 2 (run on your laptop): a random 10% of the culling corpus, drawn from the papers both coders voted "no, not relevant", downloaded by DOI into recall/data_phase_two/<unique_id>.pdf. | `bebd542f92a6c262` | `bebd542f92a6c262` |  |
| phase2_audit.py | a read-only audit of the Phase 2 papers downloaded so far (plain Python 3.6+, standard library). | `887d30c840885597` | `887d30c840885597` |  |
| phase2_reproduce.py | does a second download of the Phase 2 sample give the same PDFs? It downloads papers of phase2_manifest.csv again, into a NEW folder and with the downloader's own code, and compares each new PDF with the sample's … | `60baf1660438556f` | `60baf1660438556f` |  |
| final_test_build.py | builds the final-decision test (relevance_qwen.py --phase 5) from the coders' own decisions. LAPTOP ONLY: it reads the release data and the coders' PDFs, which are not on QUEST. | `10ad8280ffe8ab78` | `9364e6feaa3868bb` |  |
| final_test_report.py | the final-decision test (Phase 5, the 80-60 test): its rule and what it picks against the backup result, how every answer did on the test, and the 20-20 scored again with the coders' final decisions. No GPU. | `c50faa8587d0f54e` | `c50faa8587d0f54e` |  |
| calibration_build.py | builds calibration_test.csv, the calibration set of relevance_qwen.py --phase 6. LAPTOP ONLY: it reads the release data, which is not on QUEST. It copies the 5 EXTRA papers' PDFs (below) to … | `e9acaade8e30cf9e` | `5ed864c9287cb1eb` |  |
| calibration_report.py | every Phase 6 run (relevance_qwen.py --phase 6: ONE RUN = the calibration set, then the 1,090), one line per answer (model + prompt version + test): what it did on the calibration set and what it then called relevant … | `20c698536b9fabd8` | `20c698536b9fabd8` |  |
| calibration_report2.py | every Phase 6 run (relevance_qwen.py --phase 6: ONE RUN = the calibration set, then the 1,090). The top 3 runs and the 1,090 papers they found come first; the table of every run follows. No GPU; reads files only. | `a9a8baf1a3e1df92` | `a9a8baf1a3e1df92` |  |
| calibration_view.py | EVERY finished Phase 6 run, ranked by calibration sensitivity, each with the papers of the 1,090 it called relevant; then what the same answers said on the two special papers. No GPU; reads files only. | `48a2f8de54185a90` | `48a2f8de54185a90` |  |
| compare_models.py | one table of every model you ran: Phase 1 (the 20-20-2 seed papers), Phase 3 (Phase 2 batch 1, the original 1,090 double-"no" papers) and Phase 4 (batches 2-6: 5,450 more, half of the records). Reads only … | `8b6518f6341623f2` | `8b6518f6341623f2` |  |
| thinking_stats.py | how much the model thought: per run folder and test (with the prompt version and the model label), from each run's raw_outputs.jsonl and, once the run has finished, its results.csv (the ground truth). It writes no … | `5eff840f54bf0356` | `5eff840f54bf0356` |  |
| yes_papers.py | THE REPORT OF THE RECALL CHECK: at the top, THE PAPERS TO READ: THE FINAL TEST (final_test_report.py, next to this script: of the prompt v9 answers whose first 80-60 run has a sensitivity of at least 95%, the one … | `098f2d5a9f7f3465` | `4335f5f004df09f9` |  |

The cluster's name (QUEST) is kept: it is part of the scripts' names and of their instructions.
