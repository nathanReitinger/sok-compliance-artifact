#!/usr/bin/env python3
"""
relevance_qwen.py -- "yes, is relevant" / "no, not relevant" decisions with Qwen on QUEST (vLLM), in TWO TESTS:
  zero-shot : the instructions and the definition only
  few-shot  : the same instructions and definition + the 10 seed examples (5 relevant, 5 not relevant)
Used for Phase 1 (the 20 + 20 test papers + the 2 seed_special papers), Phase 3 (batch 1 of the Phase 2 download: the
original 1,090 papers), Phase 4 (its batches 2-6: 5,450 papers, half of the records, without batch 1) and Phase 5
(the final-decision test, the 80-60 test: papers labelled by the coders' final decisions; final_test_build.py).

WHAT ONE RUN DOES
  1. Reads the 10 few-shot examples (their labels come from their folders; they are part of the few-shot prompt):
       recall/seed_few_shot_examples/five_relevant       -> "yes, is relevant"
       recall/seed_few_shot_examples/five_not_relevant   -> "no, not relevant"
  2. Collects the papers to decide, WITHOUT their labels:
       --phase 1 : recall/seed_phase_one_test/yes_relevant_seed/*.pdf and .../not_relevant_seed/*.pdf (20 + 20) and
                   recall/seed_special/*.pdf (2 papers without a yes/no label: their answers are reported, not
                   scored), globbed into one list and shuffled. The model gets only the text of each PDF (no file
                   name, folder or number).
       --phase 3 : recall/data_phase_two/*.pdf of Phase 2 batch 1: the original 1,090 papers
       --phase 4 : recall/data_phase_two/*.pdf of Phase 2 batches 2-6: 5 x 1,090 = 5,450 papers, half of the 10,894
                   records, without batch 1 (--batch 2,3: a part of them). PHASE_BATCHES below; the batch of each
                   paper is in phase2_manifest.csv, column "batch"
       --phase 5 : recall/claude-misc/final_decision_test/relevant/*.pdf and .../not_relevant/*.pdf: the
                   final-decision test (PHASE5_DIRS below), shuffled into one list like Phase 1
       --phase 6 : ONE RUN OF TWO SETS (2026-12-13): first the calibration set, then the 1,090 of Phase 3 (Phase 2
                   batch 1). The calibration set (calibration_test.csv, built on the laptop by calibration_build.py)
                   = the final corpus's 80 papers of the final-decision test + ALL 45 papers the coders rejected
                   after a full read (no 20-20 paper, no expansion paper). 5 of the 45 are not in the final-decision
                   test; their PDFs are in calibration_extra/not_relevant/. 3 of them are few-shot examples: the
                   zero-shot test decides them, the few-shot test does not (column "tests"), so the few-shot test
                   has 42 not-relevant papers. Every test and prompt version decides the calibration set before any
                   of them starts the 1,090. Labels: the calibration set from its folder (PHASE6_DIRS), the 1,090
                   from phase2_manifest.csv (as in Phase 3). Metrics per set (results.csv column "set"); the summary
                   at the top of metrics.txt gives each test's two results side by side; calibration_report.py ranks
                   the runs.
  3. ONE DECISION PER PDF PER TEST: for every paper separately it builds one chat and the model answers exactly
     "yes, is relevant" or "no, not relevant". The zero-shot chat = instructions with the definition + this one
     paper; the few-shot chat = the same + the 10 examples (each followed by its decision) before this one paper.
     The model reads the WHOLE paper (references included; see pdf_text.py). Several one-paper chats may run on the
     GPU at the same time (--concurrency); a chat never holds more than one paper to decide.
  4. Only after every paper has its decisions does it look up the ground truth (Phases 1 and 5: the folder the PDF
     is in; Phases 3 and 4: phase2_manifest.csv), write results.csv (column "test" says which test), load results.csv
     back, and print + save the metrics of each test and the paired comparison of the two (metrics.txt). The
     metrics come from scikit-learn (sklearn.metrics) and statsmodels (Wilson confidence intervals, McNemar's test).

OUTPUT (recall/claude-misc/relevance_runs/phase<1|3|4|5>/<run id>/; Phase 6: relevance_runs/calibration/<run id>/)
  results.csv        version-model-build-number, ML-model-used, test, paper number, machine-output, ground-truth,
                     prompt-version (v1, the prompt of every run before 2026-12-10, unless --prompt says otherwise)
  metrics.txt        per test: raw correct, confusion matrix, SENSITIVITY, specificity, precision, F1, ... and the
                     answers on the seed_special papers (in no metric); then zero-shot vs few-shot side by side and
                     McNemar's test (a run of several prompt versions: per test and version, then each version vs v1)
  details.csv        per test and paper: how the answer was obtained, tokens, time, readability of the PDF
  raw_outputs.jsonl  everything the model wrote (including its thinking) -- read this to see WHY it erred
  prompt_example_<test>.txt  the complete prompt of the first paper of each test
  run_config.json    every setting of this run + fingerprints of the prompts and settings
  code_snapshot/     a copy of this script, pdf_text.py and model_presets.py as they were for this run
and, across runs (your list of outputs and improvements):
  relevance_runs/run_history.csv   one line per run AND test: version, model, fingerprint, metrics, batch, --note
  relevance_runs/all_results.csv   every run's results.csv rows (+ run id, phase and the paper's Phase 2 batch)
  Phase 6 runs write their lines to relevance_runs/calibration_history.csv (one line per run, test and set) and
  relevance_runs/calibration_results.csv instead, so the reports of Phases 1-5 (yes_papers.py,
  final_test_report.py) stay as they are

HOW TO RUN (on QUEST; run_on_quest.py does the srun for you -- see README_relevance.md)
  python3 run_on_quest.py --list-models                   # the models you can pick (model_presets.py)
  python3 run_on_quest.py --phase 1                       # the default model (model_presets.py), both tests
  python3 run_on_quest.py --phase 1 --model qwen3-235b-awq   # another model, by its preset name
  python3 run_on_quest.py --phase 1 --test few-shot       # one test only
  python3 run_on_quest.py --phase 3                       # Phase 2 batch 1: the original 1,090 papers
  python3 run_on_quest.py --phase 4                       # Phase 2 batches 2-6: 5,450 papers (half of the records)
  python3 run_on_quest.py --phase 4 --batch 2,3           # a part of Phase 4 (two of its five batches)
  python3 run_on_quest.py --phase 5 --prompt v8,v9        # the final-decision test (80 + 60 papers), two prompts
  python3 run_on_quest.py --phase 1 --model deepseek-v4.1-flash-1017   # 8 GPUs = 2 nodes: run_on_quest.py starts
                                                          # this script on both (node 0 decides; node 1 lends GPUs)
  python3 run_on_quest.py --compare                       # every model's Phase 1, 3 and 4 results side by side
  python3 run_on_quest.py --phase 1 --prompt all          # prompt versions v1 to v9 (PROMPTS below): each paper is
                                                          # decided with each (or one: --prompt v9; a list: v8,v9)
  python3 run_on_quest.py --phase 1 --model qwen4-35b-a3b-fp8-thinkmore   # THINK MORE (below): a model of its own
  python3 run_on_quest.py --phase 1 --model qwen4-35b-a3b-fp8 --think-more 2000   # the same, another amount
  # or, inside an allocation you already have (one node):
  python3 relevance_qwen.py --phase 1 --note "first try"
  # without a GPU: on the laptop, or on the QUEST login node after
  #   source ~/miniconda/etc/profile.d/conda.sh && conda activate scales && export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6
  python3 relevance_qwen.py --phase 1 --dry-run           # text from text_cache/, every prompt built, sizes shown
  python3 relevance_qwen.py --phase 1 --dry-run --model <name>   # the same with that model's own chat template
  python3 relevance_qwen.py --phase 1 --mock              # random answers: tests the CSV / metrics plumbing
  python3 relevance_qwen.py --preflight                   # this env: packages, LD_PRELOAD, vLLM, the model's files
  python3 relevance_qwen.py --phase 1 --smoke             # GPU: the real model on 4 papers (run_on_quest.py --smoke)
  python3 relevance_qwen.py --evaluate relevance_runs/phase1/<run id>/results.csv   # metrics again
  python3 relevance_qwen.py --evaluate relevance_runs/phase4/<batch 2-3 run> relevance_runs/phase4/<batch 4-6 run>
                                                          # several runs together (relevance_runs/combined/)

TO IMPROVE BETWEEN RUNS: edit the "EDIT HERE" blocks below (prompt, example length, ...) or a model's settings in
model_presets.py, bump BUILD_VERSION, add a line to CHANGELOG, run again, and compare the lines of run_history.csv.
To compare MODELS, run the same version with another --model (no new version needed: the model is in the
ML-model-used column).
No regular expressions are used in this script.
"""

import sys

sys.stdout.reconfigure(line_buffering=True)

import argparse
import csv
import datetime as _dt
import glob
import hashlib
import json
import math
import os
import random
import shutil
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pdf_text  # noqa: E402  (next to this script)
import model_presets  # noqa: E402  (next to this script: the models and their settings)

# ══════════════════════════════════════════════════════════════════════════════════════════════
#  EDIT HERE (1/4) -- VERSION AND CHANGELOG.  Bump BUILD_VERSION whenever you change anything below.
#  It is written into the "version-model-build-number" column of results.csv.
# ══════════════════════════════════════════════════════════════════════════════════════════════

BUILD_VERSION = "v1"

CHANGELOG = """
v1  2026-12-08  two tests per run: zero-shot (instructions + definition) and few-shot (+ the 5/5 seed examples, first
                6,000 characters of each); the model reads the whole paper with its references (Docling text);
                Qwen3 thinking on; QuixiAI/Qwen3-235B-A22B-AWQ on 4 GPUs with YaRN (131,072-token context).
                Later the same day: the model is picked per run (model_presets.py; default Qwen/Qwen3.8-27B, 262,144
                tokens natively); Phase 1 also decides the 2 seed_special papers (answers reported, not scored).
                Before the first GPU run: Qwen3.8's few-shot examples are shown as plain answers (preserve_thinking
                False, not after empty <think></think> blocks); prefix caching off for it (vLLM's default for models
                with linear-attention layers); a constrained-decoding self-test when the model has loaded.
                2026-12-09: more models to compare (same version: ML-model-used says which model answered):
                Qwen/Qwen4-35B-A3B (-FP8 on 1 GPU, BF16 on 2) and deepseek-ai/DeepSeek-V4.1-Flash-1017 (8 GPUs on 2
                QUEST nodes), each pinned to one commit of its files, in the conda env vllm-new; their prompts go to
                vLLM as the token ids of the model's own chat encoder. Qwen3.8's prompts and settings are unchanged
                (the same settings fingerprints).
                Evening, before their first GPU run (Qwen3.8 unchanged): Qwen4 without DeepGEMM (vLLM's ready-made
                FP8 kernels; DeepGEMM's are built at start-up and need a CUDA compiler); their replies are decoded
                without spaces added between special tokens; DeepSeek's job uses the env's own CUDA compiler; the
                quick smoke test runs 2 GPUs per node (a 2-node model: 2 x 2 in its own layout). vllm-new lives in
                project space, as do its jobs' kernel caches (the home folder was full); downloads run in scales;
                the jobs' env check accepts an env outside a folder named envs (conda names it by its path there).
                2026-12-10 (nothing above changes: the v1 prompt, the presets and their fingerprints are the same):
                two new things to compare, each its own column / model, never mixed into the v1 results:
                PROMPT VERSIONS (--prompt): v2 and v3 add a check of the three parts (v3 also the SoK paper's own
                clarifications) to the v1 prompt; results.csv and the logs get a prompt-version column (v1 for every
                run before). THINK MORE (--think-more N, presets <model>-thinkmore): budget forcing (s1): the model
                that ends its thinking before N tokens is told "Wait" and thinks on (at most 6 times); such a run is
                the model "<model> [think-more N]". Also: a Phase 2 batch that the random order ran out under (the
                last) counts as complete once every paper of it and every batch before it are settled; Phase 3
                warns about papers of its batches skipped for a temporary reason; run_history.csv and
                all_results.csv are appended to unless rows are replaced or a column is new; code_snapshot/ is
                the code as the run started.
                Afternoon: PHASE 4 (--phase 4) = Phase 2 batches 2-6 (5,450 papers, half of the 10,894 records,
                without batch 1), run and scored like Phase 3, in relevance_runs/phase4/ (run ids p4_...); Phase 3
                is batch 1 only, the original 1,090 (PHASE_BATCHES). Same prompts, settings and fingerprints.
                Evening: PROMPT VERSION v4 (--prompt v4), sensitivity first: v1 + one paragraph: the model writes
                down the strongest evidence for each part, read broadly, and answers yes unless a part's evidence
                is missing or in its short "not enough" list (doubt is not failure). v1-v3 and every preset are
                unchanged (the same prompts and settings fingerprints).
                2026-12-12: PROMPT VERSION v5 (--prompt v5), few flags in Phases 3 and 4: v1 + one paragraph: the
                model looks for ONE compliance check (real entities examined against a law's requirements, with the
                authors' result for them) and answers yes only if it can name the check's entities, law and result;
                the three parts must belong to that one check (v4 took each part's evidence from anywhere in the
                paper). v4's broad reading of each part is kept, its "doubt is not failure" is not. Each part lists
                what is not enough (a law raised only in a discussion section or an aside among them), and few-shot
                is told to follow the rules, not the examples. v1-v4 and every preset are unchanged (the same
                prompts and settings fingerprints).
                Later on 2026-12-12: PROMPT VERSIONS v6 and v7 (--prompt v6 / v7), fewer flags still. v6 = v5 +
                the check must be something the paper set out to do, and before a yes the model copies the results
                sentence that states the check's result and tests the check against every "not enough" item (five
                named cases win over one). v7 = three steps: what the paper set out to do (one of three kinds of
                check, or none: a no), the check's entities, law and result, and the results sentence that states
                it. v1-v5 and every preset are unchanged (the same prompts and settings fingerprints).
                Later on 2026-12-12: PROMPT VERSION v8 (--prompt v8) = v4's three parts word for word, without
                its "doubt is not failure" ending, + the SoK's exclusionary criteria table, row by row, as the
                coders used it (the catch-all is noted, not applied: the model has the full paper). v1-v7 and
                every preset are unchanged (the same prompts and settings fingerprints).
                At night on 2026-12-12: PROMPT VERSION v9 (--prompt v9) = v8 word for word + one paragraph between
                its three parts and the criteria: the three parts must come together in one compliance check that
                the paper reports in a study's methods or results, with a list of what is not a check (law only as
                motivation or background, a law or an unlawful-remark only in a discussion, footnote or aside, only
                that a law applies, a yardstick the paper does not tie to a law, only the authors' own system), and
                the model names the check's entities, law and result before a yes. Tools and privacy policies stay
                as the coders' criteria say. v1-v8 and every preset are unchanged (the same prompts and settings
                fingerprints).
                Also at night on 2026-12-12: PHASE 5 (--phase 5), the final-decision test: 80 relevant papers (the
                final corpus) and 60 not relevant (excluded by the coders after a full read, and the 20-20's 20
                not-relevant seeds), built by final_test_build.py by a rule fixed before any run
                (final_decision_test.csv says why each paper is in or out). Labels from its two folders, as in
                Phase 1. Phases 1, 3 and 4, the prompts and every preset are unchanged (the same fingerprints).
                2026-12-13 (evening): PHASE 6 (--phase 6), one run of two sets: the calibration set
                (calibration_test.csv: the final-decision test's 80 relevant papers + all 45 papers excluded after
                a full read, 3 of them few-shot examples decided in the zero-shot test only; no 20-20 paper) and
                then the 1,090 (Phase 2 batch 1). Metrics per set;
                its lines go to calibration_history.csv and calibration_results.csv. Phases 1-5, the prompts and
                every preset are unchanged (the same fingerprints).
"""

# ══════════════════════════════════════════════════════════════════════════════════════════════
#  EDIT HERE (2/4) -- MODEL AND ENGINE (each can also be changed per run on the command line)
# ══════════════════════════════════════════════════════════════════════════════════════════════

# THE MODEL is picked per run:  --model <name>  (list the names with --list-models). Without --model: the
# DEFAULT_MODEL of model_presets.py; a resumed run (--resume) keeps its own model. The models, and everything that
# differs between them (GPUs, context, YaRN, how thinking is switched, sampling, room for the thinking), are in
# model_presets.py. Per run, --tp, --gpu-mem, --max-model-len, --long-context and --thinking change one of a
# preset's values. Switching models needs no new BUILD_VERSION: results.csv (column ML-model-used) and
# run_history.csv say which model answered, so the same version run with two models compares the models.
CONCURRENCY = 16                # --concurrency  one-paper chats on the GPU at once (1 = strictly one at a time)
# Sampling: each model's recommended values are in its preset (thinking models should not decode greedily).
# Each paper gets its own fixed seed. That fixes the random draws, not the outcome: vLLM does not promise identical
# outputs between runs, so re-running the same version can flip a borderline paper. Before reading a 1-2 paper
# difference between two versions as real, run one version twice to see how much the answers move on their own.
SEED = 2273
# FALLBACK: if the thinking runs out of room or the reply is not exactly one of the two phrases, the model is asked
# once more, after its own thinking, with decoding constrained to exactly the two phrases (temperature 0).
# Without thinking (--thinking off) that constrained answer is the only step.
# THINK MORE (--think-more N, or a preset whose name ends in -thinkmore; 0 = off, as in every run before 2026-12-10):
# "budget forcing" (Muennighoff et al. 2025, "s1: Simple test-time scaling"). When the model ends its thinking
# (</think>) before it has written N tokens, that end is taken away and THINK_MORE_NUDGE is added, so it goes on
# thinking; at most THINK_MORE_MAX_FORCED times per paper (s1 saw no gain beyond about 6, and loops). Then it ends
# its thinking and answers on its own, as in a normal run (the same room, think_max_tokens, for all of it). The
# continuation is given to vLLM as the exact token ids of everything so far, so the model reads its own tokens.
# Its run is a model of its own in every file: ML-model-used "<model> [think-more N]", its own fingerprint.
# vLLM counts a presence or frequency penalty only on a request's own output, and each nudge starts a new request:
# with such a penalty (qwen3-235b-awq, a model without a preset) the thinking before a nudge is no longer penalized
# (a [WARN] says so). The three -thinkmore presets have none.
THINK_MORE_NUDGE = "Wait"
THINK_MORE_MAX_FORCED = 6

# ══════════════════════════════════════════════════════════════════════════════════════════════
#  EDIT HERE (3/4) -- WHAT THE MODEL READS
# ══════════════════════════════════════════════════════════════════════════════════════════════

TESTS = ["zero-shot", "few-shot"]   # --test both|zero-shot|few-shot
# The paper being decided: its WHOLE text (pdf_text.py), references included. Only a paper too long for the
# context loses the END of its text (marked in the prompt; details.csv column paper_text_cut says how much).
EXAMPLE_CHARS = 6000            # few-shot test: the first 6,000 characters of each example (title, abstract, intro)
# The example PDF five_relevant/2.pdf is a chapter with the proceedings volume's cover pages in front: its excerpt
# starts on the page where the paper starts. {example paper number: first page of the paper (counted from 1)}
EXAMPLE_FIRST_PAGE = {"2": 3}
EXAMPLE_ORDER_SEED = 7          # order of the 10 examples in the prompt (mixed yes/no, fixed)

# ══════════════════════════════════════════════════════════════════════════════════════════════
#  EDIT HERE (4/4) -- THE PROMPT (the two tests differ ONLY by the examples and the sentence announcing them)
# ══════════════════════════════════════════════════════════════════════════════════════════════

YES = "yes, is relevant"
NO = "no, not relevant"
ANSWERS = [YES, NO]

DEFINITION = (
    "Did the paper ⟨measure⟩ ⟨legal⟩ ⟨compliance⟩. We defined measurement to mean a real-world assessment "
    "(e.g., conducting a web scrape on real companies, rather than exploring how a compliance tool works in theory), "
    "legal to mean dealing with some type of law (e.g., the \"CCPA\" or \"BIPA\" as opposed to a privacy policy or a "
    "terms of service agreement), and compliance to mean an analysis of whether one or more entities (referred to as "
    "\"targeted entities\") adhered to the law being studied (e.g., the paper made a legal judgment on compliance as "
    "opposed to analyzing a law without making a decision on compliance)."
)

INSTRUCTIONS = f"""You are screening research papers for a systematic literature review (a systematization of \
knowledge, SoK) on measuring compliance with privacy and data protection laws. For each paper you are given the \
text extracted from its PDF (the whole paper, including its reference list), and you decide whether the paper \
meets the review's relevance criterion:

{DEFINITION}

A paper is relevant only when all three parts hold: measure, legal, and compliance, as defined above."""

EXAMPLES_SENTENCE = """First you will see example papers that the review's coders already decided (only the \
beginning of each example is shown), each followed by its decision. Then you will see one new paper. Decide on \
that one paper only."""

REPLY_RULE = f"""Reply with exactly one of these two phrases and nothing else:
{YES}
{NO}"""

SYSTEM_PROMPTS = {
    "zero-shot": f"{INSTRUCTIONS}\n\n{REPLY_RULE}",
    "few-shot": f"{INSTRUCTIONS}\n\n{EXAMPLES_SENTENCE}\n\n{REPLY_RULE}",
}

# PROMPT VERSIONS (--prompt v1 | v2 | ... | v9 | all | a list such as v8,v9). v1 = SYSTEM_PROMPTS above,
# unchanged: the prompt of every run before 2026-12-10 (its settings fingerprints stay the same). v2 to v9 add ONE
# paragraph after the instructions (in few-shot: before the sentence announcing the examples); the rest is v1's.
#   v2: check the three parts one at a time, in the thinking.
#   v3: v2 + the clarifications of the SoK paper itself: Table 10's refined exclusions (tools, privacy policies,
#       participants' opinions), Appendix G (what counts as law), Section 3 (legal terms only in the abstract;
#       partly relevant papers).
#   v4: SENSITIVITY FIRST (2026-12-10, evening): EVIDENCE FIRST. The model first writes down the strongest
#       evidence for each part, from any study or section, read broadly (any real entity, also through a
#       compliance-checking tool, authorities included; any type of law, or a rule the paper ties to a law; any
#       finding on adherence, even hedged, partial or tool-produced). A part fails only if that evidence is missing
#       or in its short "not enough" list (the definition's own negative cases); doubt is not failure, so the answer
#       is yes unless a part fails. Written after reading why v1-v3 missed relevant Phase 1 papers: its Phase 1
#       sensitivity is a development figure, not a held-out test. More papers to read in Phases 3 and 4 is the
#       expected cost.
#   v5: FEW FLAGS (2026-12-12): ONE CHECK. The model looks in the methods and results for one compliance check: the
#       authors examined real entities against requirements of a law and report what they found for those
#       entities. Each part keeps v4's broad reading (authorities and their decisions, tools run on real systems,
#       rules tied to a law, hedged or tool-produced results), but all three must belong to that one check (v4 took
#       each part's evidence from any section, so a law named in the introduction could join a technical result; in
#       v5 a requirement set out elsewhere counts only if the study tests it, and a law raised only in a discussion
#       section or an aside does not), each part has a longer "not enough" list, and the answer is yes only if the
#       model can name the check's entities, law and result. In few-shot it is told to follow the rules, not the
#       examples (each example shows only a paper's beginning). v4's "doubt is not failure" and "answer yes unless
#       one fails" are gone. Written after reading the Phase 1 seeds and the 26 papers v4 flagged in the 1,090
#       (Phase 3): its Phase 1 and Phase 3 results are development figures; Phase 4 (other papers) is the held-out
#       check of how many it flags.
#   v6: FEWER FLAGS, STRICTER (2026-12-12, later): v5 + three things. The check must be something the paper set
#       out to do (a stated aim, research question or contribution, the purpose of a study or results section, or
#       how entities answered legal requests the authors sent them). Before a yes the model copies the results
#       sentence that states the check's result, names the case the check fits, and tests the check against every
#       "not enough" item; only five named cases win over such an item (regulator guidance, a compliance tool
#       tested with example policies, what a law requires for certification, an audit built around a legal test,
#       an authority's legal mandate). A few "not enough" items are worded more exactly than in v5.
#   v7: FEWER FLAGS, THREE STEPS (2026-12-12, later): a new form, not v5 + more. 1. What the paper, or one of its
#       studies or results sections, set out to do: (a) check real entities against a law or a rule tied to one,
#       (b) build a compliance tool and run it on real entities, (c) code enforcement records, or (d) none of these
#       (a law analysis, technical work that only names a law, a user study or survey, a proposal, the authors' own
#       system, a review), which is a no. 2. The check's entities, law and result, with v5's "not a check" cases in
#       short. 3. The results sentence that states it (one in a discussion, conclusion or related work does not
#       count).
#       v6 and v7 were written after the 22-run report of 2026-12-12 and the papers v4 flagged in the 1,090: their
#       Phase 1 and Phase 3 results are development figures; Phase 4 (other papers) is the held-out check.
#   v8: v4 + THE CODERS' EXCLUSIONARY CRITERIA (2026-12-12, midday): v4's three parts word for word (the
#       version with the best sensitivity), without its "doubt is not failure" ending, then the SoK's exclusionary
#       criteria table as the coders used it, row by row: a tool not tested in a measurement study, no; tested at
#       least minimally on a real-world entity, yes; participants' opinions, no; a technically defined part of a
#       statute without a judgment on real-world compliance, no; an exploratory look at laws, no; a privacy policy
#       as the yardstick, no, unless the paper explicitly states the policy's legal significance, yes. The
#       catch-all (close papers go on to a full-paper review) is noted, not applied: the model has the full paper.
#   v9: v8 + ONE CHECK (2026-12-12, night): v8 word for word, with one paragraph between its three parts and the
#       criteria. The three parts must come together in one compliance check that the paper reports in a study's
#       methods or results: real entities examined against a law, or a rule the paper ties to one (directly, by
#       legal requests, by a tool run on them, or by coding enforcement records), with the authors' own result for
#       them, hedged or partial included; the requirement may be set out elsewhere if the study tests it. Not a
#       check: law only as motivation, background, related work or a future use; a law, or a remark that something
#       is or may be unlawful, only in a discussion or conclusion section, a footnote or an aside, when checking that
#       law is not among the aims; only that a law applies (that they must comply), how it changed their documents,
#       or how they dispute or work around it; a law only named next to technical results; a yardstick the paper
#       does not tie to a law (platform rules, industry codes, seal or icon schemes, principles); only the authors'
#       own system, facility or model. Before a yes the model names the check's entities, law and result. Tools and
#       privacy policies stay as the coders' criteria say: v5-v7's rule against every privacy-policy yardstick is
#       not taken (it goes against the coders' yes for a policy with stated legal significance). Written after
#       reading the 12 papers B v8 few-shot flagged in the 1,090 (7 broke the definition or a criterion): its
#       Phase 3 results are development figures.
# A run of several versions decides every paper with each one; its files say which version answered (column
# prompt-version; metrics.txt: one block per test and version, then each version vs v1 on the same papers).
# A new version: add CHECK_V10 and "v10" to PROMPTS (the old versions must not change: their runs would no longer
# compare). Keep PROMPTS on one line: run_on_quest.py reads the versions from it.
CHECK_V2 = """Before you answer, check the three parts in your thinking, one at a time, against what the paper \
actually did (methods and results, not just title or abstract):
1. Measure: what real-world assessment did the authors make, of which entities?
2. Legal: which law does that assessment apply?
3. Compliance: did the authors judge whether those entities adhered to that law?
Mark each part yes or no in your thinking."""

CHECK_V3 = """Before you answer, check the three parts in your thinking, one at a time, against what the paper \
actually did (methods and results, not just title or abstract):
1. Measure: what real-world assessment did the authors make, of which entities? A tool relating to compliance, \
including formal or static analysis, counts if tested at least minimally on a real-world entity (e.g., real \
software or a system architecture), even if meant to help organizations comply; an untested tool does not.
2. Legal: which law does that assessment apply? Any type of law counts (statute, case law, agency regulation), not \
only privacy law. A privacy policy or terms of service is not law itself; checking one counts only with explicit \
reference to its legal significance.
3. Compliance: did the authors judge whether those entities adhered to that law? Participants' opinions on \
compliance are not such a judgment (experts applying a legal term for the authors can be). One study within the \
paper can suffice; legal terms in the abstract alone cannot.
Mark each part yes or no in your thinking."""

CHECK_V4 = """In your thinking, find the strongest evidence for each part in the methods and results of any study or \
section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's \
architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, \
even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform \
rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as \
motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, \
authorities included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in \
general, or participants' opinions.
A part fails only if its strongest evidence is missing or not enough; doubt about strength or scope is not failure. \
'All three parts hold' means none fails: answer yes unless one fails. A person checks every yes; missed papers are \
lost. Example answers, if shown, are the coders' decisions, not yours."""

CHECK_V5 = """In your thinking, look in the methods and results for a compliance CHECK: the authors examined real \
entities against requirements of a law, say how, and report what they found for those entities. Its parts must \
belong together: the result is about those entities and that requirement, in one study. The requirement may be set \
out elsewhere (as in the introduction or background) if the study tests it, but a law raised only in a discussion \
section, or in remarks apart from the study's results, does not add up to a check.
1. Measure: real entities: companies, websites, apps, programs, devices, deployed systems or the published design of \
a real system, organizations, or public authorities; examined by the authors directly, by requests they sent, or by \
a tool they ran on them, even just to test the tool; or enforcement records (fines, sanctions, decisions on \
complaints) that the authors collected and coded by the violations found. Not enough: invented, hypothetical or \
example cases; only the authors' own system or facility; people's views or self-reports (interviews, surveys, user \
studies); claims or results from other work (news, other papers, the authors' own earlier work) that the paper only \
repeats or summarizes.
2. Legal: the requirements come from a law of any type or field, not only privacy law (statute, regulation, court \
ruling), or from one of these rules tied to a specific law: regulator guidance, even if non-binding or draft; a \
standard or certification rule a law makes binding; a platform policy the paper says implements a law, mirrors it or \
is meant to avoid violating it; legal provisions the authors encode in a tool built to check compliance with that \
law, even if they test it with example policies they wrote. Not enough: law only as motivation, background or the \
reason a system exists; ethical or privacy principles, best practices, expectations or other non-binding \
declarations, even if inspired by laws; an entity's own privacy policy, terms or bylaws as the yardstick (whether \
its practices match what it says); platform rules the paper does not tie to a law.
3. Compliance: the authors' result for those entities: whether, or how many, comply, violate, meet or miss the \
requirements (such as answering legal requests in time, or lacking what a law requires for certification), also when \
hedged ("potential violation", "might not be in line with"); what the enforcement records found; for a tool built to \
check compliance, its verdicts on whether they meet the requirements, or even only how well it worked on them; for \
authorities, whether they did what the law or their legal mandate requires of them in real cases the authors \
studied, also when the authors argue that an authority failed its mandate. Not enough: a law only named next to \
results on risks, harms, attacks, leaks, bias, data saved, techniques or the performance of other tools; what a law \
or ruling says, means or should say, or how courts read or scope it, even across many cases; whether a law applies \
to them (that they must or should comply), how a law changed their documents or practices, or how they dispute or \
work around it, without checking whether they meet it; an aside (a sentence or two, a footnote, even with a figure) \
that something is or may be unlawful, when checking that law is not among the study's aims or research questions.
Answer yes only if you found such a check (one study or section is enough) and can name its entities, its law and \
its result; otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you \
see only the beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's \
text) counts. Follow these rules, not the examples: decide by whether this paper has such a check, not by likeness \
to an example or by how lenient the coders seem."""

CHECK_V6 = """In your thinking, look in the methods and results for a compliance CHECK: the authors examined real \
entities against requirements of a law, say how, and report what they found for those entities. Its parts must \
belong together: the result is about those entities and that requirement, in one study. The requirement may be set \
out elsewhere (as in the introduction or background) if the study tests it, but a law raised only in a discussion \
section, or in remarks apart from the study's results, does not add up to a check. The check must also be something \
the paper set out to do: one of its stated aims, research questions or contributions, the purpose of one of its \
studies or results sections, or how entities answered legal requests the authors sent them.
1. Measure: real entities: companies, websites, apps, programs, devices, deployed systems or the published design of \
a real system, organizations, or public authorities; examined by the authors directly, by requests they sent, or by \
a tool they ran on them, even just to test the tool; or enforcement records (fines, sanctions, decisions on \
complaints) that the authors collected and coded by the violations found. Not enough: invented, hypothetical or \
example cases; only the authors' own system or facility as the entities examined; people's views or self-reports \
(interviews, surveys, user studies); claims or results from other work (news, other papers, the authors' own earlier \
work) that the paper only repeats or summarizes.
2. Legal: the requirements come from a law of any type or field, not only privacy law (statute, regulation, court \
ruling), or from one of these rules tied to a specific law: regulator guidance, even if non-binding or draft; a \
standard or certification rule a law makes binding; a platform policy the paper says implements a law, mirrors it or \
is meant to avoid violating it; legal provisions the authors encode in a tool built to check compliance with that \
law, even if they test it with example policies they wrote. Not enough: law only as motivation, background or the \
reason a system exists, when the study tests none of its requirements; ethical or privacy principles, best \
practices, expectations or other non-binding declarations, even if inspired by laws; an entity's own privacy policy, \
terms or bylaws as the yardstick (whether its practices match what it says, even when a law requires the \
disclosure); platform rules the paper does not tie to a law.
3. Compliance: the authors' result for those entities: whether, or how many, comply, violate, meet or miss the \
requirements (such as answering legal requests in time, or lacking what a law requires for certification), also when \
hedged ("potential violation", "might not be in line with"); what the enforcement records found; for a tool built to \
check compliance, its verdicts on whether they meet the requirements, or even only how well it worked on them; for \
authorities, whether they did what the law or their legal mandate requires of them in real cases the authors \
studied, also when the authors argue that an authority failed its mandate; for an audit of real entities built \
around a legal test (as for discrimination in ad delivery), that one of them may fail it. Not enough: a law only \
named next to results on risks, harms, attacks, leaks, bias, data saved, techniques or the performance of other \
tools; what a law or ruling says, means or should say, or how courts read or scope it, even across many cases; \
whether a law applies to them (that they must or should comply), how a law changed their documents or practices, or \
how they dispute or work around it, without checking whether they meet it; an aside (a sentence or two, a footnote, \
even with a figure) that something is or may be unlawful, when checking that law is not something the paper set out \
to do (as above).
Before you answer yes, copy into your thinking the sentence of the study's results that states the check's result \
for those entities, with its section; name the case above that the check fits; and test the check against every "Not \
enough" item above. Only these cases win over a "Not enough" item that seems to fit: regulator guidance, a \
compliance tool tested with example policies, what a law requires for certification, an audit built around a legal \
test, and an authority's legal mandate. Answer yes only if you found such a check (one study or section is enough), \
can name its entities, its law and its result, copied that sentence, and no "Not enough" item rules it out; \
otherwise answer no. Example answers, if shown, are the coders' decisions on whole papers of which you see only the \
beginning, so an example's yes does not show that what you see there (a survey, an analysis of a law's text) counts. \
Follow these rules, not the examples: decide by whether this paper has such a check, not by likeness to an example \
or by how lenient the coders seem."""

CHECK_V7 = """In your thinking, decide in three steps, from the paper's methods and results.
1. What the paper did. Say which of these the paper, or one of its studies or results sections, sets out to do: (a) \
check whether real entities (companies, websites, apps, programs, devices, deployed systems or the published design \
of a real system, organizations, or public authorities) meet the requirements of a law or of a rule tied to one \
(step 2), also by legal requests the authors sent them, by a technical audit of a property the paper says a law \
requires of them, or by an audit built around a legal test (as for discrimination in ad delivery) that ends in \
whether they may be breaking that law; for authorities, whether they did what their legal mandate requires in real \
cases, also when the authors argue that one failed it; (b) build a tool to check compliance with a law or a rule \
tied to one, and run or test it on real entities; (c) collect enforcement records (fines, sanctions, decisions on \
complaints) and code them by the violations found; (d) none of these: only if no study or section fits (a), (b) or \
(c), as for: an analysis of what a law or ruling says, means or should say, how courts read or scope it, even across \
many cases, or whether a kind of technology in general can comply; technical, security or measurement work that only \
names a law; a user study, survey, interviews or ethnography; a design, ethics or transparency proposal; the \
authors' own system or facility; a review or summary of other work, the authors' earlier work included. For (d), \
answer no.
2. The check. Name its entities, its law and the authors' own result for those entities: whether or how many comply, \
violate, meet or miss the requirements, also when hedged ("might not be in line with"); for a tool, its verdicts on \
them, or even only how well it worked on them; for authorities, whether they did what the law or their legal mandate \
requires in the cases studied. The law (statute, regulation, court ruling) may be of any field, or a rule tied to \
one: regulator guidance, even if non-binding; a standard a law makes binding; a platform policy the paper says \
implements or mirrors a law, or is meant to avoid violating it; legal provisions encoded in the tool, even if tested \
with example policies. The requirement may be stated in the introduction or background if this study tests it. It is \
not a check when the yardstick is an entity's own privacy policy or terms (whether its practices match what it says, \
even when a law requires the disclosure), principles or best practices; when the law is only motivation or \
background; when a law is only named next to results on risks, attacks, bias, data saved or the performance of other \
tools; or when the result is only that a law applies to them, how a law changed their documents, or how they dispute \
or work around it, without checking whether they meet it.
3. The evidence. Copy the sentence of that study's results that states the result; one sentence is enough if it \
reports that study's own finding. A sentence only in a discussion or conclusion section or the related work, or a \
passing remark outside the study, does not count.
Answer yes only if step 1 is (a), (b) or (c) and steps 2 and 3 succeed; otherwise answer no. Example answers, if \
shown, are the coders' decisions on whole papers of which you see only the beginning, so an example's yes does not \
show that what you see there (a survey, an analysis of a law's text) counts. Follow these steps, not the examples: \
decide by whether this paper has such a check, not by likeness to an example or by how lenient the coders seem."""

CHECK_V8 = """In your thinking, find the strongest evidence for each part in the methods and results of any study or \
section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's \
architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, \
even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform \
rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as \
motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities \
included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or \
participants' opinions.
Then apply the review's exclusionary criteria, the ones its coders used. Each says whether a paper of that kind is \
included:
- Paper developed a tool that relates to compliance, but authors did not test the tool in a measurement study \
(included: no).
- Paper developed a tool that relates to compliance, and tested it at least minimally on a real-world entity \
(included: yes).
- Participants' opinions on compliance is not a judgment of compliance without explicit legal reference (included: \
no).
- Participants' opinions, even those tasked with ensuring compliance, is not a judgment of compliance (included: \
no).
- Technically defined part of a statute, but did not make a judgment on real-world compliance (included: no).
- Exploratory look on laws in the compliance setting without explicit analysis of compliance (included: no).
- Assessing compliance to a privacy policy without explicit reference to legal significance of privacy policy \
(included: no).
- Assessing compliance to a privacy policy, but with explicit reference to the legal significance of the policy \
(included: yes).
The coders' last criterion, a catch-all (preference given to inclusion when a paper is close to relevant), sent such \
papers on to a full-paper review. You have the full paper, so decide it here by the criteria above.
Answer yes only if all three parts hold in one study or section, as the criteria marked "yes" allow, and no \
criterion marked "no" fits the paper; otherwise answer no. Example answers, if shown, are the coders' decisions on \
whole papers of which you see only the beginning: decide by these criteria, not by likeness to an example."""

CHECK_V9 = """In your thinking, find the strongest evidence for each part in the methods and results of any study or \
section, whatever the paper's aim:
1. Measure: real entities the authors examined (companies, apps, programs, deployed systems, a system's \
architecture, organizations, authorities' decisions), directly or through a compliance-checking tool run on them, \
even just to test it; one suffices. Not enough: invented examples, or only the authors' own system or model.
2. Legal: any type of law, not only privacy law, or a rule the paper ties to a law (regulator guidance, a platform \
rule restating a law, requirements derived from legal provisions, even by the authors). Not enough: law only as \
motivation, a passing remark or the study's own procedure.
3. Compliance: any finding, even hedged, partial, technical or tool-produced, on whether those entities, authorities \
included, meet that law or rule. Not enough: findings only on a law's text, a technique or risk in general, or \
participants' opinions.
The three parts must come together in one compliance CHECK that the paper reports: in the methods or results of a \
study, the authors examined real entities against the requirements of a law, or of a rule the paper ties to one \
(directly, by legal requests they sent, through a compliance-checking tool run on them, or by coding enforcement \
records by the violations found), and give their own result for those entities, even hedged or partial. The \
requirement may be set out elsewhere (as in the introduction or background) if the study tests it. These are not a \
check: a law only as motivation, background, related work or a suggested future use; a law, or a remark that \
something is or may be unlawful, only in a discussion or conclusion section, a footnote or an aside, when checking \
that law is not among the aims or research questions of the paper or of that study; a finding only that a law \
applies to the entities (that they must or should comply), how it changed their documents, or how they dispute or \
work around it, without checking whether they meet it; a law only named next to results on risks, leaks, attacks, \
bias, techniques, data saved or performance; a yardstick that is not a law and that the paper does not tie to one \
(platform rules, industry codes, seal or icon schemes, principles or best practices); only the authors' own system, \
facility or model. A tool built to check compliance with a law, or with a rule the paper ties to one, counts as the \
criteria below say for tools; a privacy policy counts as they say for privacy policies. Before a yes, name in your \
thinking the check's entities, its law and its result.
Then apply the review's exclusionary criteria, the ones its coders used. Each says whether a paper of that kind is \
included:
- Paper developed a tool that relates to compliance, but authors did not test the tool in a measurement study \
(included: no).
- Paper developed a tool that relates to compliance, and tested it at least minimally on a real-world entity \
(included: yes).
- Participants' opinions on compliance is not a judgment of compliance without explicit legal reference (included: \
no).
- Participants' opinions, even those tasked with ensuring compliance, is not a judgment of compliance (included: \
no).
- Technically defined part of a statute, but did not make a judgment on real-world compliance (included: no).
- Exploratory look on laws in the compliance setting without explicit analysis of compliance (included: no).
- Assessing compliance to a privacy policy without explicit reference to legal significance of privacy policy \
(included: no).
- Assessing compliance to a privacy policy, but with explicit reference to the legal significance of the policy \
(included: yes).
The coders' last criterion, a catch-all (preference given to inclusion when a paper is close to relevant), sent such \
papers on to a full-paper review. You have the full paper, so decide it here by the criteria above.
Answer yes only if all three parts hold in one study or section, as the criteria marked "yes" allow, and no \
criterion marked "no" fits the paper; otherwise answer no. Example answers, if shown, are the coders' decisions on \
whole papers of which you see only the beginning: decide by these criteria, not by likeness to an example."""


def _with_check(check):
    return {"zero-shot": f"{INSTRUCTIONS}\n\n{check}\n\n{REPLY_RULE}",
            "few-shot": f"{INSTRUCTIONS}\n\n{check}\n\n{EXAMPLES_SENTENCE}\n\n{REPLY_RULE}"}


PROMPTS = {"v1": SYSTEM_PROMPTS, "v2": _with_check(CHECK_V2), "v3": _with_check(CHECK_V3), "v4": _with_check(CHECK_V4), "v5": _with_check(CHECK_V5), "v6": _with_check(CHECK_V6), "v7": _with_check(CHECK_V7), "v8": _with_check(CHECK_V8), "v9": _with_check(CHECK_V9)}
PROMPT_DEFAULT = "v1"                # without --prompt (a resumed run: its own)

USER_TEMPLATE = """Paper:
<<<
{paper}
>>>

Does this paper meet the criterion? Reply with exactly "yes, is relevant" or "no, not relevant"."""

CUT_MARK = "\n[... the rest of the paper's text does not fit the model's context and is left out ...]"

# Optional: a short reason shown after an example's decision, e.g. {"495": "measures how a real company ..."}.
# Keys are paper numbers (file names) of the few-shot examples. Empty = decision only.
EXAMPLE_NOTES = {}

# ══════════════════════════════════════════════════════════════════════════════════════════════
#  PATHS (same folder layout as on your laptop: this script lives in recall/claude-misc/)
# ══════════════════════════════════════════════════════════════════════════════════════════════

RECALL_DIR = HERE.parent
FEW_SHOT_DIRS = {"seed_few_shot_examples/five_relevant": YES, "seed_few_shot_examples/five_not_relevant": NO}
# seed_special: papers without a yes/no label. They are decided like the others; their ground-truth column says
# SPECIAL, and they are left out of every metric (metrics.txt lists their answers on their own).
SPECIAL = "seed_special"
PHASE1_DIRS = {"seed_phase_one_test/yes_relevant_seed": YES, "seed_phase_one_test/not_relevant_seed": NO,
               "seed_special": SPECIAL}
PHASE3_DIR = "data_phase_two"
PHASE2_MANIFEST = HERE / "phase2_manifest.csv"
PHASE2_BATCHES = HERE / "phase2_batches.csv"          # the batch ledger: a batch is decided only once 'complete'
# THE PHASES (README_relevance.md, "The phases at a glance"): 1 = the 20-20-2 seed test; 2 = the download of the
# Phase 2 papers on the laptop (phase2_download.py: a random order of the papers both coders voted not relevant, in
# batches of 1,090 = 10% of the 10,894 records); 3 = batch 1, the original 1,090; 4 = batches 2-6 (5 x 1,090 =
# 5,450 papers, half of the records), without batch 1. Phases 3 and 4 are run and scored alike.
PHASE_BATCHES = {3: ["1"], 4: ["2", "3", "4", "5", "6"]}
# PHASE 5 (2026-12-12): the final-decision test, built on the laptop by final_test_build.py from the coders' final
# decisions (final_decision_test.csv: every paper, in the test or not, and why). Relevant = the final corpus; not
# relevant = excluded after a full read + the 20-20's not-relevant seeds; the few-shot examples and unreadable PDFs
# are left out. Its folders are in claude-misc/ (next to this script). Scored like Phase 1: the label is the folder.
PHASE5_DIRS = {"final_decision_test/relevant": YES, "final_decision_test/not_relevant": NO}
# PHASE 6 (2026-12-13): one run of two sets, in this order: the calibration set, then the 1,090 (Phase 2 batch 1,
# Phase 3's papers). calibration_test.csv (calibration_build.py, on the laptop) lists the calibration set: the rows
# with "in test" = yes, each with its PDF in final_decision_test/ (the label is the folder, as in Phase 5) and the
# PDF's sha256 (checked before the model starts).
PHASE6_CSV = HERE / "calibration_test.csv"
# the calibration set's folders: the final-decision test's, and calibration_extra/ for papers it left out (their label
# is the folder too)
PHASE6_DIRS = {**PHASE5_DIRS, "calibration_extra/relevant": YES, "calibration_extra/not_relevant": NO}
PHASE6_SETS = ("calibration", "1090")
PHASE6_BATCH = "1"                     # the 1,090 = Phase 2 batch 1
PHASE6_FOLDER = "calibration"          # relevance_runs/calibration/<run id>/ (the Phase 1-5 reports read phase*/)
PHASE6_HISTORY = "calibration_history.csv"    # relevance_runs/: one line per run, test and set
PHASE6_RESULTS = "calibration_results.csv"    # relevance_runs/: every Phase 6 results.csv row (+ run id, batch)
RUNS_DIR = HERE / "relevance_runs"
TEXT_CACHE = HERE / "text_cache"
HF_CACHE_ON_QUEST = "/path/to/project/hf_cache"     # same as mtd7.py; used only if it exists

RESULT_COLUMNS = ["version-model-build-number", "ML-model-used", "test", "paper number", "machine-output",
                  "ground-truth", "prompt-version"]


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  metrics packages (checked at the start, so a missing package does not show up after hours on the GPU)
# ══════════════════════════════════════════════════════════════════════════════════════════════

def metric_packages():
    try:
        import numpy
        import sklearn
        import statsmodels
        from sklearn import metrics as skm
        from statsmodels.stats.contingency_tables import mcnemar
        from statsmodels.stats.proportion import proportion_confint
    except ImportError as e:
        if "GLIBCXX" in str(e):
            sys.exit(f"[FATAL] numpy cannot load: this system's C++ library is older than numpy needs ({e}).\n"
                     f"        Start the job with LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6 (run_on_quest.py "
                     f"does this; inside your own allocation: export LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6)")
        sys.exit(f"[FATAL] a metrics package is missing ({e}). In this environment run:\n"
                 f"            pip install scikit-learn statsmodels")
    versions = f"scikit-learn {sklearn.__version__}, statsmodels {statsmodels.__version__}"
    return numpy, skm, proportion_confint, mcnemar, versions


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  papers and text
# ══════════════════════════════════════════════════════════════════════════════════════════════

def _num_key(s):
    return (0, int(s)) if str(s).isdigit() else (1, str(s))


def list_pdfs(folder: Path):
    return sorted([Path(p) for p in glob.glob(str(folder / "*.pdf")) + glob.glob(str(folder / "*.PDF"))],
                  key=lambda p: _num_key(p.stem))


def collect_examples(recall_dir: Path):
    ex = []
    for sub, label in FEW_SHOT_DIRS.items():
        pdfs = list_pdfs(recall_dir / sub)
        if not pdfs:
            sys.exit(f"[FATAL] no few-shot PDFs in {recall_dir / sub}")
        ex += [{"paper": p.stem, "pdf": p, "label": label} for p in pdfs]
    order = sorted(ex, key=lambda e: _num_key(e["paper"]))
    random.Random(EXAMPLE_ORDER_SEED).shuffle(order)
    return order


def phase6_targets(recall_dir: Path):
    """Phase 6: the calibration set (the rows of calibration_test.csv with "in test" = yes: each PDF must be in a
    folder of PHASE6_DIRS whose label is the row's ground-truth, have the row's paper number as its name and the row's
    sha256), shuffled as Phase 5 is; then every PDF of data_phase_two/, shuffled as Phase 3 is (main() keeps Phase 2
    batch 1). Each paper carries its set, and "only": the one test that decides it (column tests: zero-shot for the
    few-shot examples), else "". No label is kept here."""
    if not PHASE6_CSV.exists():
        sys.exit(f"[FATAL] {PHASE6_CSV.name} not found next to this script: it comes with the patch (built on the "
                 f"laptop by calibration_build.py)")
    with open(PHASE6_CSV, newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("in test") or "").strip() == "yes"]
    label_of = {(HERE / sub).resolve(): label for sub, label in PHASE6_DIRS.items()}
    cal, problems = [], []
    for r in rows:
        n, pdf = (r.get("paper number") or "").strip(), HERE / (r.get("pdf") or "").strip()
        tests = (r.get("tests") or "both").strip()
        if tests not in ("both",) + tuple(TESTS):
            problems.append(f"{n}: tests {tests!r} (both, {' or '.join(TESTS)})")
            continue
        if not pdf.is_file():
            problems.append(f"{n}: no PDF {pdf}")
            continue
        if pdf.stem != n or label_of.get(pdf.parent.resolve()) != (r.get("ground-truth") or "").strip():
            problems.append(f"{n}: {pdf} does not match its row (paper number, folder or ground-truth)")
            continue
        if hashlib.sha256(pdf.read_bytes()).hexdigest() != (r.get("sha256") or "").strip():
            problems.append(f"{n}: {pdf.name} is not the PDF of {PHASE6_CSV.name} (sha256 differs)")
            continue
        cal.append({"paper": n, "pdf": pdf, "set": PHASE6_SETS[0], "only": "" if tests == "both" else tests})
    numbers = [t["paper"] for t in cal]
    dup = sorted({n for n in numbers if numbers.count(n) > 1}, key=_num_key)
    if dup:
        problems.append(f"paper number(s) listed twice: {dup}")
    if not cal and not problems:
        problems.append("no row with 'in test' = yes")
    if problems:
        sys.exit(f"[FATAL] the calibration set ({PHASE6_CSV.name}): {len(problems)} problem(s):\n   "
                 + "\n   ".join(problems[:20]) + "\n        Upload final_decision_test/ and the patch again.")
    order = [(HERE / s).resolve() for s in PHASE6_DIRS]
    cal.sort(key=lambda t: (order.index(t["pdf"].parent.resolve()), _num_key(t["paper"])))
    random.Random(SEED).shuffle(cal)
    folder = recall_dir / PHASE3_DIR
    if not folder.is_dir():
        sys.exit(f"[FATAL] folder not found: {folder}\n        Copy it from the laptop (README_relevance.md, "
                 f"'Copy to QUEST').")
    p2 = [{"paper": p.stem, "pdf": p, "set": PHASE6_SETS[1]} for p in list_pdfs(folder)]
    random.Random(SEED).shuffle(p2)                # the same order as Phase 3's
    print(f"[PAPERS] the calibration set: {len(cal)} papers of {PHASE6_CSV.name} ("
          + ", ".join(f"{sum(1 for r in rows if (r.get('ground-truth') or '').strip() == lab)} {lab!r}"
                      for lab in (YES, NO)) + "; " + ", ".join(
              f"{sum(1 for t in cal if t['only'] == x)} in the {x} test only" for x in TESTS) +
          "), every PDF checked against its sha256")
    return cal + p2


def collect_targets(phase: int, recall_dir: Path, papers_dir=None):
    """The papers to decide: paper number + PDF path only. No label is kept here."""
    if phase == 6 and not papers_dir:
        return phase6_targets(recall_dir)
    if papers_dir:
        folders = [Path(papers_dir)]
    elif phase == 1:
        folders = [recall_dir / sub for sub in PHASE1_DIRS]
    elif phase == 5:
        folders = [HERE / sub for sub in PHASE5_DIRS]
    else:
        folders = [recall_dir / PHASE3_DIR]
    pdfs = []
    for f in folders:
        if not f.is_dir():
            sys.exit(f"[FATAL] folder not found: {f}\n        Copy it from the laptop (README_relevance.md, "
                     f"'Copy to QUEST').")
        pdfs += list_pdfs(f)
    numbers = [p.stem for p in pdfs]
    dup = sorted({n for n in numbers if numbers.count(n) > 1})
    if dup:
        sys.exit(f"[FATAL] the same paper number appears twice: {dup}")
    targets = [{"paper": p.stem, "pdf": p} for p in pdfs]
    random.Random(SEED).shuffle(targets)          # mixes the two Phase 1 folders
    return targets


def check_phase3_folder(targets):
    """Phase 3: the folder must hold exactly the papers of phase2_manifest.csv (paper numbers only; no labels are
    read). Stops before the GPU starts if a copy is stale."""
    if not PHASE2_MANIFEST.exists():
        return                                    # ground_truth() warns about this
    with open(PHASE2_MANIFEST, newline="", encoding="utf-8") as f:
        listed = {row["paper number"] for row in csv.DictReader(f)}
    here = {t["paper"] for t in targets}
    extra, missing = sorted(here - listed, key=_num_key), sorted(listed - here, key=_num_key)
    if extra or missing:
        sys.exit(f"[FATAL] {PHASE3_DIR}/ does not match {PHASE2_MANIFEST.name}: "
                 f"{len(extra)} PDF(s) not in the manifest {extra[:10]}, "
                 f"{len(missing)} paper(s) of the manifest missing {missing[:10]}.\n"
                 f"        Copy recall/{PHASE3_DIR}/ and claude-misc/{PHASE2_MANIFEST.name} from the laptop again "
                 f"(rsync -a --delete ...). To decide another set of PDFs on purpose, use --papers-dir.")
    print(f"[PAPERS] {PHASE3_DIR}/ matches {PHASE2_MANIFEST.name} ({len(listed):,} papers)")


def phase2_batch_of():
    """paper number -> its Phase 2 batch, from phase2_manifest.csv (column "batch"; a manifest written before
    batches existed has no such column, and all its papers are batch 1). {} if there is no manifest."""
    if not PHASE2_MANIFEST.exists():
        return {}
    with open(PHASE2_MANIFEST, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        has_column = "batch" in (reader.fieldnames or [])
        return {row["paper number"]: (row["batch"].strip() if has_column else "1") for row in reader}


def phase_batches(phase: int, wanted: str) -> str:
    """The batches of a Phase 3 or 4 run, as a --batch value: the phase's own (PHASE_BATCHES) or, with --batch, a
    part of them. A batch of the other phase, or of no phase, stops the run before the GPU starts."""
    own = PHASE_BATCHES[phase]
    if wanted in ("", "all"):
        return ",".join(own)
    chosen = [x.strip() for x in wanted.split(",") if x.strip()]
    if not chosen:
        sys.exit(f"[FATAL] --phase {phase} --batch {wanted!r} names no batch: give batch numbers, e.g. "
                 f"--batch {','.join(own)} (or leave --batch out: the whole phase)")
    other = [x for x in chosen if x not in own]
    if other:
        home = {b: p for p, bs in PHASE_BATCHES.items() for b in bs}
        sys.exit(f"[FATAL] --phase {phase} --batch {wanted}: Phase {phase} is Phase 2 batch(es) {', '.join(own)}; "
                 + "; ".join(f"batch {x} is Phase {home[x]} (--phase {home[x]})" if x in home else
                             f"batch {x} is in no phase (Phase 4 = half of the records: batches 2-6)" if x.isdigit()
                             else f"{x!r} is not a batch number" for x in other))
    # each batch once, in order: --batch 6,5,4,3,2 is the whole phase (no batch tag in the run id), 3,2 is 2,3
    return ",".join(sorted(set(chosen), key=int))


def select_batches(targets, wanted: str, batch_of):
    """Phases 3 and 4: the papers of the batches asked for (phase_batches: the phase's own, or a part of them; or
    all). Returns (targets, batches)."""
    if not batch_of:
        if wanted != "all":
            sys.exit(f"[FATAL] --batch {wanted}: {PHASE2_MANIFEST.name} not found, so the batches are unknown")
        return targets, []
    present = sorted({b for b in batch_of.values() if b}, key=_num_key)
    loose = sorted((p for p, b in batch_of.items() if not b), key=_num_key)
    if loose:
        print(f"[WARN] {len(loose)} paper(s) of {PHASE2_MANIFEST.name} have no batch ({loose[:10]}): past the end of "
              f"the last batch because the download run on the laptop was stopped early. Run phase2_download.py "
              f"there again (it sets them aside) and copy the folder and manifest again.")
    if wanted == "all":
        chosen, kept = present, list(targets)
    else:
        chosen = sorted({x.strip() for x in wanted.split(",") if x.strip()}, key=_num_key)
        unknown = [x for x in chosen if x not in present]
        if not chosen or unknown:
            sys.exit(f"[FATAL] --batch {wanted}: {PHASE2_MANIFEST.name} has batch(es) {', '.join(present)}"
                     + (f", not {', '.join(unknown)}" if unknown else "") + ". If a batch is missing, copy "
                     f"recall/{PHASE3_DIR}/ and claude-misc/{PHASE2_MANIFEST.name} from the laptop again.")
        kept = [t for t in targets if batch_of.get(t["paper"]) in chosen]
    if PHASE2_BATCHES.exists():
        with open(PHASE2_BATCHES, newline="", encoding="utf-8") as f:
            ledger = list(csv.DictReader(f))
        status = {r["batch"].strip(): (r.get("status") or "").strip() for r in ledger}
        # the last batch: the random order (phase2_sample_order.csv) can run out under it before it has its size,
        # and phase2_download.py then leaves it 'open'. Once every paper of the order was tried (saved or skipped)
        # and every batch before it is complete (so none of its papers can still move to the batch before it), it
        # is decided as it is. Like any batch, it gains the papers skipped for a temporary reason that a later
        # phase2_download.py --retry-temporary saves (the [WARN] below): decide it again then.
        order_csv = HERE / "phase2_sample_order.csv"
        n_order = 0
        if order_csv.exists():
            with open(order_csv, newline="", encoding="utf-8") as f:
                n_order = sum(1 for _ in csv.DictReader(f))
        for r in ledger:
            b = r["batch"].strip()
            try:
                ran_out = n_order > 0 and int(r["first order"]) - 1 + int(r["saved"]) + int(r["skipped"]) == n_order
            except (KeyError, TypeError, ValueError):
                ran_out = False
            before_done = all(status.get(x) == "complete" for x in status if _num_key(x) < _num_key(b))
            if b in chosen and status.get(b) == "open" and ran_out and before_done:
                status[b] = "complete"
                print(f"[NOTE] Phase 2 batch {b}: {r['saved']} papers, not {r['size']}: the random order "
                      f"({n_order:,} papers) ran out under it, and every paper of it was tried")
        unfinished = [b for b in chosen if status.get(b) != "complete"]
        if unfinished:
            done = [b for b in chosen if b not in unfinished]
            sys.exit(f"[FATAL] Phase 2 batch(es) {', '.join(unfinished)} are not complete in {PHASE2_BATCHES.name} "
                     f"(status: {', '.join(status.get(b) or 'not listed' for b in unfinished)}): their download on the "
                     f"laptop stopped early, or papers of them wait on a temporary failure (a site that refused for "
                     f"hours: phase2_download.py keeps such a batch open). Finish it there (~/venv-docling/bin/python "
                     f"phase2_download.py, with --retry-temporary for those papers; it goes on where it stopped) and "
                     f"upload the new files" + (f"; or decide only the complete batches (--batch {','.join(done)})"
                                                if done else "") + ".")
    # papers the download skipped for a temporary reason (rate limit, server error, time-out, a site that refused
    # for the rest of the run) are not in their batch now: a retry that saves them adds them to it. Many of them
    # (dl.acm.org refused from 2026-12-10 11:04 UTC on: batches 6 and 7) leave a batch with fewer of those venues.
    skipped_csv = HERE / "phase2_skipped.csv"
    if skipped_csv.exists():
        temp = {}
        with open(skipped_csv, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if "temporary" in (r.get("why skipped") or ""):
                    b = (r.get("batch") or "").strip()
                    temp[b] = temp.get(b, 0) + 1
        hit = [b for b in chosen if temp.get(b)]
        if hit:
            print(f"[WARN] papers skipped for a temporary reason ({skipped_csv.name}): "
                  + ", ".join(f"batch {b}: {temp[b]:,}" for b in hit)
                  + ". They are not in these batches now. On the laptop, ~/venv-docling/bin/python phase2_download.py "
                  "--retry-temporary tries them again; those it saves join their batch (then upload and decide the "
                  "batch again). Many in one batch (a site that refused for hours) leave it with fewer papers of "
                  "that site's venues.")
    print(f"[PAPERS] Phase 2 batch {', '.join(chosen)}: {len(kept):,} of the {len(targets):,} papers ("
          + ", ".join(f"batch {b}: {sum(1 for t in kept if batch_of.get(t['paper']) == b):,}" for b in chosen) + ")")
    return kept, chosen


def ground_truth(phase: int, recall_dir: Path, paper_numbers, papers_dir=None):
    """Looked up only AFTER the model has decided every paper."""
    gt = {}
    if phase == 1 and not papers_dir:
        for sub, label in PHASE1_DIRS.items():
            for p in list_pdfs(recall_dir / sub):
                gt[p.stem] = label
    elif phase == 5 and not papers_dir:
        for sub, label in PHASE5_DIRS.items():
            for p in list_pdfs(HERE / sub):
                gt[p.stem] = label
    else:
        if PHASE2_MANIFEST.exists():
            with open(PHASE2_MANIFEST, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    gt[row["paper number"]] = row["ground-truth"]
        else:
            print(f"[WARN] {PHASE2_MANIFEST.name} not found: every Phase 3/4 paper is taken as "
                  f"'{NO}' (all were double-voted not relevant by the coders)")
            gt = {n: NO for n in paper_numbers}
    return {n: gt.get(n, "unknown") for n in paper_numbers}


def load_texts(items, cache_dir: Path):
    """The text of each PDF, from text_cache/ (filled on the laptop by pdf_text.py). A PDF that is not in the cache
    is read with Docling if this Python has it; otherwise it is listed and the run stops before the GPU starts."""
    missing = []
    for it in items:
        try:
            d = pdf_text.load_or_extract(it["pdf"], cache_dir=cache_dir)
        except pdf_text.DoclingMissing:
            d = pdf_text.load_or_extract(it["pdf"], cache_dir=cache_dir, extract=False)
        if not d["pages"]:
            missing.append(f"{it['pdf']}: {d['error']}")
        it["sha256"], it["pages"], it["text"], it["readability"] = d["sha256"], d["pages"], d["clean_text"], d["report"]
        it["hidden_text_pages"] = d.get("hidden_text_pages", [])
    if missing:
        sys.exit(f"[FATAL] no text for {len(missing)} PDF(s):\n   " + "\n   ".join(missing[:20]) +
                 "\n        Run on the laptop:  python3 pdf_text.py --all   (with the Python that has Docling), then "
                 "copy claude-misc/text_cache/ to QUEST again (rsync -a).")
    return items


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  prompt
# ══════════════════════════════════════════════════════════════════════════════════════════════

def example_text(e) -> str:
    text = pdf_text.clean_text(e["pages"], first_page=EXAMPLE_FIRST_PAGE.get(e["paper"], 1))
    return pdf_text.make_excerpt(text, EXAMPLE_CHARS)


def example_messages(examples):
    msgs = []
    for e in examples:
        msgs.append({"role": "user", "content": USER_TEMPLATE.format(paper=example_text(e))})
        note = EXAMPLE_NOTES.get(e["paper"], "").strip()
        msgs.append({"role": "assistant", "content": (f"{note}\n{e['label']}" if note else e["label"])})
    return msgs


def build_messages(test: str, examples_msgs, paper_text: str, prompt_version: str = PROMPT_DEFAULT):
    """The chat for ONE paper in one test: instructions (+ the examples in the few-shot test) + this paper.
    prompt_version: v1 (SYSTEM_PROMPTS), v2, ... (PROMPTS)."""
    shots = examples_msgs if test == "few-shot" else []
    return ([{"role": "system", "content": PROMPTS[prompt_version][test]}] + shots +
            [{"role": "user", "content": USER_TEMPLATE.format(paper=paper_text)}])


def parse_prompts(text: str):
    """--prompt: 'all' = every version of PROMPTS; else one version or a comma list (each once). None if bad."""
    t = (text or "").strip().lower()
    if t == "all":
        return list(PROMPTS)
    out = [x.strip() for x in t.split(",") if x.strip()]
    if not out or len(set(out)) < len(out) or any(x not in PROMPTS for x in out):
        return None
    return out


def arm_label(prompt: str, test: str) -> str:
    """One test with one prompt version, as a run's files and metrics.txt name it: the test alone for v1 (as in every
    run before the prompt versions, so their names, files and fingerprints stay the same), else e.g. 'zero-shot (v2)'."""
    return test if prompt == PROMPT_DEFAULT else f"{test} ({prompt})"


def arm_parts(arm: str):
    """(prompt version, test) of an arm_label."""
    if arm.endswith(")") and " (" in arm:
        test, prompt = arm[:-1].rsplit(" (", 1)
        return prompt, test
    return PROMPT_DEFAULT, arm


def arm_of(row) -> str:
    """The arm_label of a results.csv / details.csv row (its prompt-version column; none or empty = v1)."""
    return arm_label((row.get("prompt-version") or "").strip() or PROMPT_DEFAULT, row.get("test", ""))


def arm_file(arm: str) -> str:
    """The arm in a file name: prompt_example_zero-shot.txt (v1, as before), prompt_example_zero-shot_v2.txt."""
    prompt, test = arm_parts(arm)
    return test if prompt == PROMPT_DEFAULT else f"{test}_{prompt}"


def plain_render(messages):
    """Readable version of a chat (for prompt_example_*.txt and --dry-run; the GPU run uses the model's template)."""
    return "\n\n".join(f"===== {m['role'].upper()} =====\n{m['content']}" for m in messages)


def fingerprint(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def safe_name(s: str, limit: int = 40) -> str:
    """Letters, digits and dots kept; anything else becomes '-' (for folder names)."""
    s = "".join(ch if (ch.isascii() and ch.isalnum()) or ch == "." else "-" for ch in s)
    while "--" in s:
        s = s.replace("--", "-")
    return s.strip("-")[:limit]


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  answer parsing (exact phrases only; anything else goes to the constrained FALLBACK)
# ══════════════════════════════════════════════════════════════════════════════════════════════

def _drop_between(text: str, opening: str, closing: str, forbidden: str) -> str:
    out, i = [], 0
    while True:
        j = text.find(opening, i)
        if j == -1:
            out.append(text[i:])
            return "".join(out)
        k = text.find(closing, j + len(opening))
        inner = text[j + len(opening):k] if k != -1 else ""
        if k == -1 or len(inner) > 40 or any(c in inner for c in forbidden):
            out.append(text[i:j + len(opening)])
            i = j + len(opening)
            continue
        out.append(text[i:j])
        i = k + len(closing)


def drop_special_tokens(text: str) -> str:
    """Remove chat tokens such as <|im_end|> (Qwen) and <｜end▁of▁sentence｜> (DeepSeek, with full-width bars): short,
    with no '<', '>' or bar inside."""
    text = _drop_between(text, "<|", "|>", "<>|")
    return _drop_between(text, "<｜", "｜>", "<>｜")


def think_open(prompt: str) -> str:
    """How the chat template opens the thinking at the end of the prompt: 'newline' = '<think>\\n' (Qwen3.8 and the
    Qwen3 'Thinking-2507' models), 'tight' = a bare '<think>' (Qwen4, DeepSeek-V4.1), '' = not opened (the model
    writes <think> itself, or thinking is off)."""
    if prompt.endswith("<think>\n"):
        return "newline"
    if prompt.endswith("<think>"):
        return "tight"
    return ""


def close_thinking(prompt: str, think: str, thinking_on: bool) -> str:
    """The prompt continued after the model's own thinking (think; may be empty) with the thinking closed the way
    the model's own format closes it, ready for the constrained answer. Qwen3.8 ('newline'): '...\\n</think>\\n\\n';
    Qwen4 / DeepSeek-V4.1 ('tight'): '...</think>'. A prompt that did not open the thinking gets an empty
    '<think>\\n\\n</think>\\n\\n' block if thinking is on (as Qwen3 writes itself), nothing if it is off."""
    style = think_open(prompt)
    close = "</think>" if style == "tight" else "\n</think>\n\n"
    if think.strip():
        return prompt + think.rstrip() + close
    if style:
        return prompt + close
    return prompt + ("<think>\n\n</think>\n\n" if thinking_on else "")


def split_thinking(text: str, finish: str = "", opens: bool = False):
    """(thinking, answer_part, thinking_closed). A reply without </think> is all thinking if it opened <think>,
    if the token limit cut it off, or if the prompt itself opened <think> (opens=True: the chat templates of
    Qwen3.8, Qwen3 'Thinking-2507', Qwen4 and DeepSeek-V4.1 end the prompt with '<think>' (think_open)), so a phrase
    quoted in the reasoning is never taken for the answer."""
    if "</think>" in text:
        i = text.rfind("</think>")
        return text[:i], text[i + len("</think>"):], True
    if "<think>" in text or finish == "length" or opens:
        return text, "", False
    return "", text, True


def parse_answer(answer_part: str):
    """YES or NO if the reply is exactly one of the two phrases (case, white space, surrounding quotes, markdown
    marks and a final period ignored); otherwise None."""
    t = answer_part.strip().lower()
    for ch in "*_`\"'#>“”‘’":
        t = t.replace(ch, "")
    t = " ".join(t.split()).rstrip(".").strip()
    return t if t in ANSWERS else None


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  the engine (vLLM).  Everything that touches CUDA/vLLM runs only from main() -- vLLM starts worker
#  processes that re-import this file, and they must not start a second engine (see mtd7.py's note).
# ══════════════════════════════════════════════════════════════════════════════════════════════

def model_context(model_id, revision=None):
    """(native context in tokens, rope_theta) from the model's config.json: through transformers, or, if this
    transformers does not know the model's architecture, from the file itself (huggingface_hub). revision: the
    commit a preset pins (None: the newest)."""
    try:
        from transformers import AutoConfig
        cfg = AutoConfig.from_pretrained(model_id, trust_remote_code=True, revision=revision)
        cfg = getattr(cfg, "text_config", None) or cfg
        native = int(getattr(cfg, "max_position_embeddings", 0) or 0)
        theta = getattr(cfg, "rope_theta", None)
        rp = getattr(cfg, "rope_parameters", None)
    except Exception as e:                     # noqa: BLE001 -- e.g. a model newer than this transformers
        print(f"[ENGINE] transformers cannot read {model_id}'s config ({type(e).__name__}); reading config.json")
        from huggingface_hub import hf_hub_download
        raw = json.loads(Path(hf_hub_download(model_id, "config.json", revision=revision)).read_text(encoding="utf-8"))
        cfg = raw.get("text_config") or raw
        native = int(cfg.get("max_position_embeddings") or raw.get("max_position_embeddings") or 0)
        theta = cfg.get("rope_theta", raw.get("rope_theta"))
        rp = cfg.get("rope_parameters") or raw.get("rope_parameters")
    if theta is None and isinstance(rp, dict):
        theta = rp.get("rope_theta")
    return native, theta


def vllm_version():
    """(major, minor) of the installed vLLM, or () if unknown."""
    try:
        from importlib.metadata import version
        parts = version("vllm").split(".")[:2]
        return tuple(int("".join(ch for ch in x if ch.isdigit()) or 0) for x in parts)
    except Exception:                          # noqa: BLE001
        return ()


def installed_vllm() -> str:
    try:
        from importlib.metadata import version
        return version("vllm")
    except Exception:                          # noqa: BLE001
        return ""


def vllm_knows(arch):
    """True / False: is arch (a model architecture, e.g. 'Qwen4MoeForConditionalGeneration') in this vLLM's model
    registry? None if that cannot be found out (no vLLM, or a vLLM without ModelRegistry.get_supported_archs)."""
    try:
        from vllm import ModelRegistry
        return arch in set(ModelRegistry.get_supported_archs())
    except Exception:                          # noqa: BLE001
        return None


def vllm_tokenizer(mdl):
    """The tokenizer the job's vLLM uses for a preset whose engine sets tokenizer_mode (DeepSeek-V4.1: vLLM's own chat
    encoder), or None (no vLLM here, or it cannot build it). The model is not loaded."""
    mode = mdl["engine"].get("tokenizer_mode")
    if not mode:
        return None
    try:
        try:
            from vllm.tokenizers import get_tokenizer
        except ImportError:
            from vllm.tokenizers.registry import get_tokenizer
        return get_tokenizer(mdl["hf_id"], tokenizer_mode=mode, trust_remote_code=True,
                             revision=mdl.get("revision"))
    except Exception as e:                     # noqa: BLE001 -- e.g. no vLLM on the laptop
        print(f"[DRY RUN] vLLM's tokenizer ({mode}) is not available here ({type(e).__name__}: {str(e)[:160]})")
        return None


def template_tokenizer(mdl):
    """--dry-run: the model's tokenizer with its chat template (a few MB; the model itself is not loaded). None if it
    cannot be had here (no transformers, no network, or a tokenizer this transformers cannot build). A preset whose
    engine sets tokenizer_mode: vLLM's tokenizer if this env has vLLM (it builds the prompts of the job), else the
    model's Jinja chat template. The model's own tokenizer code runs if its repository has one (trust_remote_code:
    Qwen4's tokenizer is its chat encoder; the job's vLLM runs the same code). Returns (tokenizer or None, whether it
    is vLLM's)."""
    tok = vllm_tokenizer(mdl)
    from_vllm = tok is not None
    how = (f"vLLM's {mdl['engine'].get('tokenizer_mode')} tokenizer for {mdl['hf_id']} (as in the job)" if from_vllm
           else "")
    try:
        if tok is None:
            tok = hf_tokenizer(mdl)
            how = f"{mdl['hf_id']}'s own tokenizer and chat template" + (
                " (Jinja; the job's vLLM uses its own encoder for this model: the same text except where a paper's text "
                "looks like a chat token)" if mdl["engine"].get("tokenizer_mode") else "")
        tok.apply_chat_template([{"role": "user", "content": "x"}], tokenize=False, add_generation_prompt=True,
                                **mdl["chat_kwargs"])
    except Exception as e:                     # noqa: BLE001
        print(f"[DRY RUN] {mdl['hf_id']}'s tokenizer is not available here ({type(e).__name__}: {str(e)[:160]}); "
              f"prompt sizes are estimates (characters / 4)")
        return None, False
    print(f"[DRY RUN] using {how}: the prompt sizes are exact")
    return tok, from_vllm


def hf_tokenizer(mdl):
    """The model's tokenizer from transformers, at the preset's commit (its Jinja chat template, or its own tokenizer
    code: trust_remote_code)."""
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(mdl["hf_id"], trust_remote_code=True, revision=mdl.get("revision"))


def first_difference(a: str, b: str) -> int:
    """Where two texts first differ (the shorter one's length if one starts the other); -1 if they are the same."""
    if a == b:
        return -1
    return next((k for k, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))


def encoder_vs_template(tok, mdl, chats):
    """--dry-run with vLLM's encoder (a preset with tokenizer_mode): do it and the model's Jinja chat template write the
    same prompt text for these chats, thinking on and off? Returns the differences ([] = the same); None if the Jinja
    template cannot be had here."""
    try:
        jinja = hf_tokenizer(mdl)
    except Exception as e:                     # noqa: BLE001
        print(f"[DRY RUN] the model's Jinja chat template cannot be loaded here ({type(e).__name__}): vLLM's encoder "
              f"is not compared with it")
        return None
    out = []
    for name, msgs in chats:
        for mode in ("chat_on", "chat_off"):
            if mdl[mode] is None:
                continue
            a = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **mdl[mode])
            b = jinja.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **mdl[mode])
            i = first_difference(a, b)
            if i >= 0:
                out.append(f"{name}, thinking {'on' if mode == 'chat_on' else 'off'}: from character {i}: "
                           f"{a[i:i + 60]!r} (vLLM) vs {b[i:i + 60]!r} (Jinja)")
    return out


def yarn_overrides(max_model_len, theta, vver, base):
    """vLLM hf_overrides that switch on YaRN (factor = max_model_len / base; base = the preset's yarn_from, 32,768 for
    Qwen3), in the form each vLLM version documents: rope_theta always inside the rope settings (if it is missing,
    transformers 5 silently uses 10,000); vLLM >= 0.30 no longer stretches max_position_embeddings by the factor, so
    it is set too."""
    if theta is None:
        theta = 1000000.0
        print("[WARN] rope_theta not found in the model's config; using Qwen3's 1,000,000")
    rope = {"rope_type": "yarn", "factor": round(max_model_len / base, 4),
            "original_max_position_embeddings": base, "rope_theta": theta}
    if vver and vver < (0, 12):                # vLLM <= 0.11: the older spelling
        return {"rope_scaling": {k: v for k, v in rope.items() if k != "rope_theta"}, "rope_theta": theta}
    ov = {"rope_parameters": rope}
    if not vver or vver >= (0, 30):
        ov["max_position_embeddings"] = max_model_len
    return ov


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  a job on several nodes (a preset with nodes > 1: 8 H100s = 2 QUEST nodes of 4 GPUs each)
#  run_on_quest.py starts this script once on every node of the job (srun, one task per node). Node 0
#  (SLURM_PROCID 0) does everything a one-node job does; vLLM spreads the model over the GPUs of all the nodes
#  (its multiprocessing backend, no Ray). The other nodes only lend their GPUs: run_worker starts vLLM's GPU workers
#  there, as 'vllm serve --headless' does, with the engine settings node 0 writes for them, and stops them when node
#  0 stops.
# ══════════════════════════════════════════════════════════════════════════════════════════════

def node_rank() -> int:
    """This node's number in the job (the srun task: one per node); 0 outside SLURM."""
    try:
        return int(os.environ.get("SLURM_PROCID") or 0)
    except ValueError:
        return 0


def multinode_files(runs_dir):
    """(settings, done) of this srun step: node 0 writes its engine settings to the first and creates the second when
    it stops. In the runs folder, which every QUEST node sees (GPFS)."""
    tag = f"{os.environ.get('SLURM_JOB_ID') or 'nojob'}.{os.environ.get('SLURM_STEP_ID') or '0'}"
    folder = Path(runs_dir) / "multinode"
    return folder / f"{tag}.json", folder / f"{tag}.done"


def node_ip() -> str:
    """This node's address on the cluster network ('' if it cannot be found or is a loopback address)."""
    import socket
    try:
        ip = socket.gethostbyname(socket.gethostname())
    except OSError:
        return ""
    return "" if ip.startswith("127.") else ip


def multinode_handoff(runs_dir, smoke):
    """Node 0 of a job on several nodes: the file for its engine settings, its address and port (RECALL_MASTER_ADDR /
    RECALL_MASTER_PORT change them), and the 'done' file, created when this process stops (atexit: also after a
    FATAL), which tells the other nodes to stop."""
    import atexit
    import socket
    settings, done = multinode_files(runs_dir)
    settings.parent.mkdir(parents=True, exist_ok=True)
    for f in (settings, done):
        if f.exists():
            f.unlink()
    ip = node_ip()
    if ip:
        os.environ.setdefault("VLLM_HOST_IP", ip)     # the address vLLM gives the other nodes for this node
    addr = os.environ.get("RECALL_MASTER_ADDR") or ip or socket.gethostname()
    try:
        port = int(os.environ.get("RECALL_MASTER_PORT") or 0)
    except ValueError:
        port = 0
    if not port:                               # one port per job (two jobs on one node do not collide)
        try:
            port = 20000 + int(os.environ.get("SLURM_JOB_ID") or 0) % 20000
        except ValueError:
            port = 29501

    def stop():
        try:
            done.write_text(_dt.datetime.now().isoformat() + "\n", encoding="utf-8")
        except OSError:
            pass
    atexit.register(stop)
    return {"settings": settings, "done": done, "addr": addr, "port": port, "smoke": bool(smoke)}


def run_worker(a, rank, mdl, runs_dir):
    """Node 1, 2, ... of a job on several nodes: vLLM's GPU workers for this node's GPUs, with the engine settings that
    node 0 wrote, until node 0 stops. This node decides nothing and writes no results."""
    nodes = int(mdl.get("nodes") or 1)
    if nodes == 1:
        print(f"[NODE {rank}] {mdl['preset'] or mdl['hf_id']} runs on one node: nothing to do on this one")
        return
    if os.path.isdir(HF_CACHE_ON_QUEST):       # the same model cache as node 0
        os.environ.setdefault("HF_HOME", HF_CACHE_ON_QUEST)
        os.environ.setdefault("TRANSFORMERS_CACHE", HF_CACHE_ON_QUEST)
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")      # as vLLM's own command line sets it
    ip = node_ip()
    if ip:
        os.environ.setdefault("VLLM_HOST_IP", ip)
    local = mdl["tp"] // nodes
    if a.smoke:
        gpu_report(local, f"node {rank} of {nodes}")
    settings_file, done_file = multinode_files(runs_dir)
    print(f"[NODE {rank}] {os.environ.get('SLURMD_NODENAME', '')} {ip}: waiting for node 0's engine settings "
          f"({settings_file})")
    deadline = time.time() + 4 * 3600
    while not settings_file.exists():
        if done_file.exists():
            print(f"[NODE {rank}] node 0 stopped before it started the model: nothing to do here")
            return
        if time.time() > deadline:
            sys.exit(f"[FATAL] node {rank}: node 0 wrote no engine settings within 4 hours ({settings_file})")
        time.sleep(5)
    kw = dict(json.loads(settings_file.read_text(encoding="utf-8"))["kw"], node_rank=rank)
    try:
        import dataclasses
        import threading
        from vllm.engine.arg_utils import EngineArgs
        from vllm.usage.usage_lib import UsageContext
        from vllm.v1.executor.multiproc_executor import MultiprocExecutor
    except ImportError as e:
        sys.exit(f"[FATAL] node {rank}: this vLLM cannot start GPU workers for another node ({e})")
    fields = {f.name for f in dataclasses.fields(EngineArgs)}
    for k, v in (("disable_log_stats", True), ("renderer_num_workers", 1)):   # what vllm.LLM sets on node 0
        if k in fields:
            kw.setdefault(k, v)
    unknown = sorted(k for k in kw if k not in fields)
    if unknown:
        sys.exit(f"[FATAL] node {rank}: this vLLM's engine has no setting {', '.join(unknown)}")
    print(f"[NODE {rank}] starting vLLM's GPU workers on this node's {local} GPU(s) (node 0: {kw.get('master_addr')}, "
          f"port {kw.get('master_port')}); they load their part of the model, then serve node 0 until it stops")
    # the same engine configuration as node 0 (vllm.LLM: UsageContext.LLM_CLASS), without a scheduler of its own
    cfg = EngineArgs(**kw).create_engine_config(usage_context=UsageContext.LLM_CLASS, headless=True)
    executor = MultiprocExecutor(cfg, monitor_workers=False)
    print(f"[NODE {rank}] the GPU workers are ready")
    died = threading.Event()

    def watch():
        try:
            executor.start_worker_monitor(inline=True)       # returns when a GPU worker of this node stops
        finally:
            died.set()
    threading.Thread(target=watch, daemon=True, name="recall-worker-monitor").start()
    while not died.is_set() and not done_file.exists():
        time.sleep(5)
    if not done_file.exists():
        # node 0 normally stops soon after it (its engine fails, or it was shutting down anyway): wait for it
        print(f"[NODE {rank}] a GPU worker on this node stopped; waiting up to a minute for node 0")
        for _ in range(12):
            if done_file.exists():
                break
            time.sleep(5)
    stopped = done_file.exists()
    try:
        executor.shutdown()
    except Exception:                          # noqa: BLE001 -- the job ends anyway
        pass
    if not stopped:
        sys.exit(f"[FATAL] node {rank}: a GPU worker on this node stopped while node 0 still runs (the first error "
                 f"above)")
    print(f"[NODE {rank}] node 0 has stopped: this node's GPU workers are stopped too")


class Engine:
    def __init__(self, mdl, tp, max_model_len, gpu_mem, concurrency, overrides, handoff=None):
        """mdl = this run's model settings (resolve_model): hf_id, engine, sampling, chat_kwargs, output, ...
        tp = the GPUs of the job, all nodes together. handoff (a job on several nodes, see multinode_handoff): where
        this node (node 0) writes the engine settings for the other nodes, and its address."""
        import torch
        if not torch.cuda.is_available():
            sys.exit("[FATAL] no CUDA GPU visible. Run inside srun/sbatch with --gres=gpu:... (or use --dry-run).")
        n = torch.cuda.device_count()
        print(f"[GPU] {n} GPU(s): " + ", ".join(torch.cuda.get_device_name(i) for i in range(n)))
        nodes = int(mdl.get("nodes") or 1)
        pp = int(mdl["engine"].get("pipeline_parallel_size") or 1)
        if nodes == 1 and n < tp:
            sys.exit(f"[FATAL] --tp {tp} but only {n} GPU(s). Ask SLURM for {tp} GPUs or lower --tp.")
        if nodes > 1 and n < tp // nodes:
            sys.exit(f"[FATAL] --tp {tp} on {nodes} nodes needs {tp // nodes} GPU(s) on each node; this node has {n}.")
        try:
            import vllm
            from vllm import LLM, SamplingParams
        except ImportError as e:
            sys.exit(f"[FATAL] cannot import vllm ({e}). {mdl['preset'] or mdl['hf_id']} runs in the conda env "
                     f"'{mdl.get('env') or 'scales'}': start it with run_on_quest.py (it activates that env), or "
                     f"activate that env yourself.")
        model_id = mdl["hf_id"]
        self.mdl = mdl
        self._native = {}                      # prompt_ids: prompt -> the model's own encoder's ids (one chunk)
        layout = f"TP={tp}" if pp == 1 and nodes == 1 else (f"TP={tp // pp} x PP={pp} = {tp} GPUs"
                                                           + (f" on {nodes} nodes" if nodes > 1 else ""))
        print(f"[ENGINE] vLLM {getattr(vllm, '__version__', '?')} -- loading {model_id} ({layout}, "
              f"max_model_len={max_model_len}, {concurrency} chats at once"
              + (", YaRN hf_overrides " + json.dumps(overrides) if overrides else "")
              + (", " + json.dumps(mdl["engine"]) if mdl["engine"] else "")
              + ") ... loading a large model takes several minutes (the first time: + the download)")
        self.SamplingParams = SamplingParams
        kw = dict(model=model_id, tokenizer=model_id, tensor_parallel_size=tp // pp, gpu_memory_utilization=gpu_mem,
                  max_model_len=max_model_len, trust_remote_code=True, enable_prefix_caching=True, seed=SEED,
                  dtype="auto", max_num_seqs=concurrency)
        if mdl.get("revision"):                # the preset pins the model's files to one commit
            kw.update(revision=mdl["revision"], tokenizer_revision=mdl["revision"])
        kw.update(mdl["engine"])
        # 2026-12-09 fix 1: QUEST's GPU nodes have no CUDA compiler (nvcc), so FlashInfer's GDN prefill kernel (which
        # vLLM >= 0.23 picks on H100 for Qwen3.8's linear-attention layers) cannot be built there and the first real
        # prompt would fail. Triton/FLA needs no nvcc. (Only where this vLLM has the setting; a preset may override.)
        try:
            import dataclasses
            from vllm.engine.arg_utils import EngineArgs
            if "gdn_prefill_backend" in {f.name for f in dataclasses.fields(EngineArgs)}:
                kw.setdefault("gdn_prefill_backend", "triton")
        except Exception:                      # noqa: BLE001 -- an older vLLM: nothing to change
            pass
        if kw.get("gdn_prefill_backend"):
            print(f"[ENGINE] GDN prefill kernel: {kw['gdn_prefill_backend']} (FlashInfer's needs nvcc, which the "
                  f"GPU nodes lack)")
        nvcc = shutil.which("nvcc")
        print(f"[ENGINE] CUDA compiler for kernels built at start-up: {nvcc or 'none'}"
              + (f" (CUDA_HOME {os.environ['CUDA_HOME']})" if os.environ.get("CUDA_HOME") else "")
              + (f"; DeepGEMM {'off' if os.environ.get('VLLM_USE_DEEP_GEMM') == '0' else 'on if it imports'}"))
        # does DeepGEMM load on this GPU node? vLLM goes on without it, without a word, and DeepSeek's job needs it.
        # Tested in a child process (so that no CUDA starts in this one before vLLM's workers), in vllm-new only
        self.deep_gemm = None                  # None: not tested; else (imports?, the module or the error)
        if mdl.get("env") == model_presets.NEW_ENV and os.environ.get("VLLM_USE_DEEP_GEMM") != "0":
            ok, info = import_verdict(import_test(DEEP_GEMM_MODULES, 600), DEEP_GEMM_MODULES)
            self.deep_gemm = (bool(ok), info or "the import test did not finish in 10 minutes")
            print("[ENGINE] DeepGEMM on this GPU node: "
                  + (f"imports ({info})" if ok else f"does NOT import: {self.deep_gemm[1]}"))
        # 2026-12-09 fix 2: expandable_segments:True puts the CUDA-graph memory where vLLM's custom all-reduce cannot
        # share it between the GPUs (PyTorch 2.11 + vLLM 0.23: "custom_all_reduce.cuh:455 'invalid argument'", every
        # worker died). Off for vLLM's processes, whatever the shell set.
        for var in ("PYTORCH_CUDA_ALLOC_CONF", "PYTORCH_ALLOC_CONF"):
            parts = [x for x in os.environ.get(var, "").split(",") if x.strip()]
            keep = [x for x in parts if x.replace(" ", "").lower() != "expandable_segments:true"]
            if len(keep) != len(parts):
                if keep:
                    os.environ[var] = ",".join(keep)
                else:
                    os.environ.pop(var, None)
                print(f"[WARN] {var} had expandable_segments:True: turned off (vLLM's custom all-reduce cannot "
                      f"share that memory between GPUs)")
        cc = kw.get("compilation_config")
        if isinstance(cc, dict) and int(cc.get("max_cudagraph_capture_size") or 0) > concurrency:
            kw["compilation_config"] = dict(cc, max_cudagraph_capture_size=concurrency)   # never above the chats at once
        if overrides:                          # YaRN, on top of any hf_overrides of the preset
            kw["hf_overrides"] = dict(kw.get("hf_overrides") or {}, **overrides)
        if nodes > 1:
            # vLLM's multiprocessing backend across nodes: this node is node_rank 0 (it schedules and decides); the
            # other nodes start the same engine settings without a scheduler (run_worker), from this file
            kw.update(nnodes=nodes, node_rank=0, distributed_executor_backend="mp",
                      master_addr=handoff["addr"], master_port=handoff["port"])
            tmp = handoff["settings"].with_name(handoff["settings"].name + ".tmp")
            tmp.write_text(json.dumps({"kw": kw, "smoke": bool(handoff.get("smoke"))}, indent=1), encoding="utf-8")
            tmp.replace(handoff["settings"])
            print(f"[NODES] node 0 ({handoff['addr']}, port {handoff['port']}) wrote the engine settings for the "
                  f"other {nodes - 1} node(s): {handoff['settings']}")
        try:
            self.llm = LLM(**kw)
        except Exception as e:                 # noqa: BLE001
            if overrides:
                import traceback
                traceback.print_exc()
                sys.exit(f"[FATAL] vLLM did not start ({type(e).__name__}: {str(e)[:400]}).\n"
                         f"        YaRN hf_overrides were on: {json.dumps(overrides)}. The cause is the first error "
                         f"above (EngineCore / WorkerProc).\n"
                         f"        Only if it is about rope / YaRN / rope_parameters: try --long-context off (papers "
                         f"longer than the native context are cut), --max-model-len 65536, or the default model.")
            raise
        self.max_model_len = max_model_len
        try:
            mc = self.llm.llm_engine.model_config
            got = getattr(mc, "max_model_len", max_model_len)
            # the text model's config: for Qwen3.8 the top-level config holds no rope settings (its text_config does)
            hc = getattr(mc, "hf_text_config", None) or getattr(mc, "hf_config", None)
            rope = getattr(hc, "rope_parameters", None) or getattr(hc, "rope_scaling", None)
            print(f"[ENGINE] max_model_len {got}; rope: {rope}")
            self.max_model_len = int(got)
        except Exception:                      # noqa: BLE001 -- informational only
            pass
        self.tok = self.llm.get_tokenizer()
        self.choice_mode = self._detect_choice_mode()
        tested = self._test_choice()
        print(f"[ENGINE] ready. Constrained two-phrase decoding: {self.choice_mode} ({tested})")

    # vLLM has moved its structured-output API three times (see mtd7.py); try newest -> oldest.
    def _special_kw(self):
        """prompt_ids presets (Qwen4, DeepSeek): the decoded text has no spaces around special tokens. Qwen4's
        tokenizer is a slow (tiktoken) one, whose decoder by default joins a special token to its neighbours with a
        space, so the thinking handed back to the fallback step would not be the model's own text (vLLM's own Qwen4
        parser sets the same for its server). The older presets: vLLM's default, as in their runs so far."""
        return {"spaces_between_special_tokens": False} if self.mdl.get("prompt_ids") else {}

    def _choice_params(self, max_tokens, mode):
        sp = self.SamplingParams
        base = dict(max_tokens=max_tokens, temperature=0.0, **self._special_kw())
        if mode == "structured_outputs":
            from vllm.sampling_params import StructuredOutputsParams
            return sp(**base, structured_outputs=StructuredOutputsParams(choice=ANSWERS))
        if mode == "guided_decoding":
            from vllm.sampling_params import GuidedDecodingParams
            return sp(**base, guided_decoding=GuidedDecodingParams(choice=ANSWERS))
        if mode == "guided_choice":
            return sp(**base, guided_choice=ANSWERS)
        return sp(**base)

    def _detect_choice_mode(self):
        for mode in ("structured_outputs", "guided_decoding", "guided_choice"):
            try:
                self._choice_params(8, mode)
                return mode
            except Exception:                  # noqa: BLE001
                continue
        print("[WARN] this vLLM has no constrained decoding I recognise; the fallback answer is parsed instead")
        return "none"

    def _test_choice(self):
        """One tiny constrained request right after the model loads (seconds). A paper whose thinking runs out of
        room is decided by this step, possibly hours into a run: it must work before any paper is decided."""
        if self.choice_mode == "none":
            return "not tested: none"
        msgs = [{"role": "user", "content": f"Reply with exactly one of these two phrases: '{YES}' or '{NO}'. Is this "
                                            f"sentence about a paper?"}]
        p = self.render(msgs)
        if self.mdl.get("prompt_ids"):
            self.remember(p, self.native_ids(msgs))
        p = close_thinking(p, "", self.mdl["thinking_on"])                 # as decide_chunk's fallback does
        try:
            text = self.generate([p], [self.choice_params()])[0][0]
        except Exception as e:                 # noqa: BLE001
            import traceback
            traceback.print_exc()
            sys.exit(f"[FATAL] constrained two-phrase decoding ({self.choice_mode}) fails with this vLLM and model: "
                     f"{type(e).__name__}: {str(e)[:300]}. Nothing was decided.")
        self.forget()
        ans = parse_answer(drop_special_tokens(text))
        if ans not in ANSWERS:
            sys.exit(f"[FATAL] constrained two-phrase decoding ({self.choice_mode}) answered {text[:80]!r}, not one of "
                     f"the two phrases. Nothing was decided.")
        return f"tested: {ans!r}"

    def render(self, messages) -> str:
        """The chat as the model reads it: its own chat template, with this run's thinking arguments (chat_kwargs:
        e.g. enable_thinking=True for Qwen3)."""
        return self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                            **self.mdl["chat_kwargs"])

    def n_tokens(self, text: str) -> int:
        return len(self.tok(text, add_special_tokens=False)["input_ids"])

    def cut_tokens(self, text: str, n_keep: int) -> str:
        ids = self.tok(text, add_special_tokens=False)["input_ids"]
        return self.tok.decode(ids[:max(0, n_keep)])

    def think_params(self, max_tokens, seed, stop_token_ids=None):
        """The sampling of the thinking. stop_token_ids (THINK MORE only): also stop where the model ends its
        thinking, so that decide_chunk can let it think on; without it, the settings of every run before."""
        more = {"stop_token_ids": list(stop_token_ids)} if stop_token_ids else {}
        return self.SamplingParams(max_tokens=max_tokens, seed=seed, skip_special_tokens=False,
                                   **self._special_kw(), **self.mdl["sampling"], **more)

    def end_think_id(self):
        """The token id of '</think>' (THINK MORE), or None if this tokenizer writes it with more than one token."""
        ids = self.text_ids("</think>")
        return ids[0] if len(ids) == 1 else None

    def generate_full(self, prompts, params):
        """As generate, for THINK MORE: a prompt is a text (given to vLLM as generate gives it) or a list of token ids
        (a continuation: given as they are). For each a dict: text, ids (the reply's token ids), finish, stop
        (vLLM's stop_reason: the stop token's id if it stopped at one) and prompt_ids (the ids vLLM read)."""
        own = bool(self.mdl.get("prompt_ids"))
        req = [({"prompt_token_ids": self.prompt_ids(p)} if own else p) if isinstance(p, str)
               else {"prompt_token_ids": [int(i) for i in p]} for p in prompts]
        outs = self.llm.generate(req, params, use_tqdm=False)
        res = []
        for p, r, o in zip(prompts, req, outs):
            got = list(getattr(o, "prompt_token_ids", None) or [])
            if not got:                        # vLLM did not say: the ids it was given, or the text's own ids
                got = list(r["prompt_token_ids"]) if isinstance(r, dict) else self.text_ids(p)
            c = o.outputs[0]
            res.append({"text": c.text, "ids": [int(i) for i in c.token_ids], "finish": c.finish_reason,
                        "stop": getattr(c, "stop_reason", None), "prompt_ids": got})
        return res

    def choice_params(self):
        return self._choice_params(12, self.choice_mode)

    def text_ids(self, text: str):
        """The token ids of a text exactly as it reads: no begin-of-sequence or other token added (the chat template
        already wrote every special token it wants)."""
        return list(self.tok(text, add_special_tokens=False)["input_ids"])

    def native_ids(self, messages):
        """The chat's token ids from the model's own chat encoder (its tokenizer's apply_chat_template with
        tokenize=True: Qwen's encoding_qwen4.py for Qwen4, vLLM's DeepSeek-V4.1 encoder for DeepSeek, which writes
        text that looks like a chat token as plain text)."""
        return token_id_list(self.tok.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                          **self.mdl["chat_kwargs"]))

    def remember(self, prompt: str, ids):
        """prompt_ids presets: the encoder's ids of this prompt (fit_prompt), until forget() (one chunk at a time)."""
        self._native[prompt] = list(ids)

    def forget(self):
        self._native = {}

    def prompt_ids(self, prompt: str):
        """The token ids vLLM gets for a prompt (prompt_ids presets): the model's own encoder's for a prompt of this
        chunk (remember); for a continuation of one (the model's thinking and the tag that closes it, decide_chunk's
        fallback) those ids + the text after it; for any other prompt its text as it reads."""
        ids = self._native.get(prompt)
        if ids is not None:
            return list(ids)
        base = max((b for b in self._native if prompt.startswith(b)), key=len, default=None)
        if base is not None:                   # the prompt ends with a chat token, so the split is exact
            return list(self._native[base]) + self.text_ids(prompt[len(base):])
        return self.text_ids(prompt)

    def ids_problem(self, messages, prompt: str) -> str:
        """'' if the text prompt gives exactly the token ids of the model's own chat encoder; else what differs."""
        return ids_difference(self.native_ids(messages), self.text_ids(prompt))

    def generate(self, prompts, params):
        if self.mdl.get("prompt_ids"):         # token ids we made (prompt_ids), not text vLLM tokenizes again
            prompts = [{"prompt_token_ids": self.prompt_ids(p)} for p in prompts]
        outs = self.llm.generate(prompts, params, use_tqdm=False)
        return [(o.outputs[0].text, len(o.outputs[0].token_ids), o.outputs[0].finish_reason) for o in outs]


def token_id_list(x):
    """apply_chat_template(tokenize=True) returns a list of ids, a list with one list, or a dict / BatchEncoding with
    input_ids, depending on the tokenizer and the transformers version: always a flat list of ints here."""
    if hasattr(x, "keys") and "input_ids" in x:
        x = x["input_ids"]
    if hasattr(x, "tolist"):
        x = x.tolist()
    x = list(x)
    if x and isinstance(x[0], (list, tuple)):
        x = list(x[0])
    return [int(i) for i in x]


def ids_difference(want, got) -> str:
    """'' if the two lists of token ids are the same; else where they first differ."""
    if list(want) == list(got):
        return ""
    i = next((k for k, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
    return (f"{len(want)} tokens from the model's own encoder, {len(got)} from the text prompt; first difference at "
            f"token {i}: {list(want[i:i + 6])} vs {list(got[i:i + 6])}")


def paper_seed(paper: str) -> int:
    return (int(hashlib.sha256(f"{SEED}:{paper}".encode()).hexdigest()[:8], 16)) & 0x7FFFFFFF


def fit_prompt(engine, test, ex_msgs, text, thinking, with_messages=False, prompt_version=PROMPT_DEFAULT):
    """(prompt, prompt tokens, room for the answer, characters of the paper cut off) [+ the chat's messages if
    with_messages]. The whole paper if it fits; else the end of its text is cut so that the prompt leaves the model's
    think_max_tokens (or 64 without thinking). A prompt_ids preset: the size is that of the token ids of the model's
    own chat encoder, and those ids are what vLLM gets for this prompt (engine.remember; decide_chunk forgets them).
    prompt_version: v1, v2, ... (PROMPTS)."""
    need = engine.mdl["think_max_tokens"] if thinking else 64
    budget = engine.max_model_len - need - 16
    paper, cut = text, 0
    own_ids = bool(engine.mdl.get("prompt_ids"))
    for _ in range(6):
        msgs = build_messages(test, ex_msgs, paper, prompt_version)
        prompt = engine.render(msgs)
        ids = engine.native_ids(msgs) if own_ids else None
        n = len(ids) if own_ids else engine.n_tokens(prompt)
        if n <= budget:
            if own_ids:
                engine.remember(prompt, ids)
            out = (prompt, n, engine.max_model_len - n - 16, cut)
            return out + (msgs,) if with_messages else out
        over = n - budget + 64
        keep = engine.n_tokens(paper) - over - engine.n_tokens(CUT_MARK)
        if keep < 2000:
            break
        paper = engine.cut_tokens(text, keep).rstrip() + CUT_MARK
        cut = len(text) - (len(paper) - len(CUT_MARK))
    sys.exit(f"[FATAL] a {test} prompt ({n} tokens) does not fit max_model_len {engine.max_model_len} even with the "
             f"paper cut. Shorten EXAMPLE_CHARS or raise --max-model-len.")


def nudge_text(thought: str) -> str:
    """THINK_MORE_NUDGE on a line of its own after the thinking so far."""
    sep = "" if thought.endswith("\n\n") else "\n" if thought.endswith("\n") else "\n\n"
    return sep + THINK_MORE_NUDGE


def think_longer(engine, prompts, room, seeds, think_more):
    """THINK MORE (budget forcing; see THINK_MORE_NUDGE): the thinking + answer of each prompt, as (text, tokens,
    finish reason, forced continuations, rounds). Each round, every paper still thinking is one request. While it
    has thought fewer than think_more tokens (and was forced fewer than THINK_MORE_MAX_FORCED times) its request stops
    at '</think>'; that end is then replaced by THINK_MORE_NUDGE and the next round goes on from there. Once it has
    thought enough (or was forced that often) the end is kept and the model writes its answer on its own, in one more
    round (or, if it was not stopped, already did). Everything shares the paper's room (room[i], as without THINK
    MORE); a continuation is the exact token ids so far: the prompt as vLLM read it + the reply's ids + the nudge's.
    Round 0 uses the paper's own seed (seeds[i]), so it is the same draw as a run without THINK MORE until the
    first '</think>'."""
    end_id = engine.end_think_id()
    if end_id is None:
        sys.exit("[FATAL] --think-more: this model's tokenizer writes '</think>' with more than one token, so the end "
                 "of its thinking cannot be found; run it without --think-more")
    st = [{"base": None, "ids": [], "text": "", "forced": 0, "rounds": 0, "closed": False, "finish": ""}
          for _ in prompts]
    active = list(range(len(prompts)))
    while active:
        reqs, params, forcing = [], [], []
        for i in active:
            s = st[i]
            force = not s["closed"] and s["forced"] < THINK_MORE_MAX_FORCED and len(s["ids"]) < think_more
            seed = (seeds[i] + 7919 * s["rounds"]) & 0x7FFFFFFF
            params.append(engine.think_params(room[i] - len(s["ids"]), seed, [end_id] if force else None))
            reqs.append(prompts[i] if s["base"] is None else s["base"] + s["ids"])
            forcing.append(force)
        still = []
        for i, force, o in zip(active, forcing, engine.generate_full(reqs, params)):
            s = st[i]
            s["rounds"] += 1
            if s["base"] is None:
                s["base"] = list(o["prompt_ids"])
            ids, text = list(o["ids"]), o["text"]
            ended = force and o["finish"] == "stop" and (o["stop"] == end_id or bool(ids and ids[-1] == end_id))
            if ended:                      # stopped at '</think>': keep the reply without it
                if ids and ids[-1] == end_id:
                    ids = ids[:-1]
                if text.endswith("</think>"):
                    text = text[:-len("</think>")]
            s["ids"] += ids
            s["text"] += text
            if not ended:                  # the model answered, or ran out of room: this paper is done
                s["finish"] = o["finish"] or ""
                continue
            nudge = nudge_text(s["text"])
            nudge_ids = engine.text_ids(nudge)
            if len(s["ids"]) < think_more and room[i] - len(s["ids"]) > len(nudge_ids) + 16:
                s["ids"] += nudge_ids      # think on
                s["text"] += nudge
                s["forced"] += 1
            else:                          # thought enough: the thinking ends here; its answer comes next
                s["ids"].append(end_id)
                s["text"] += "</think>"
                s["closed"] = True
            if room[i] - len(s["ids"]) <= 0:
                s["finish"] = "length"
                continue
            still.append(i)
        active = still
    return [(s["text"], len(s["ids"]), s["finish"], s["forced"], s["rounds"]) for s in st]


def decide_chunk(engine, test, chunk, ex_msgs, thinking, check_all=False, prompt_version=PROMPT_DEFAULT,
                 think_more=0):
    """chunk = list of target papers; each becomes its OWN chat with exactly one paper in it. check_all (--smoke):
    a paper answered in its thinking also gets the constrained step, as a check ('check_answer'; its answer stays).
    prompt_version: v1, v2, ... (PROMPTS). think_more: THINK MORE's number of tokens (0 = off)."""
    prompts, sizes = [], []
    for t in chunk:
        prompt, n, room, cut = fit_prompt(engine, test, ex_msgs, t["text"], thinking, prompt_version=prompt_version)
        prompts.append(prompt)
        sizes.append((n, room, cut))

    results = [None] * len(chunk)
    second = []                              # indices that need the constrained answer
    # templates that end the prompt with an open '<think>\n' (Qwen3.8, Qwen3 'Thinking-2507') or '<think>' (Qwen4,
    # DeepSeek-V4.1): the reply starts inside the thinking
    opens = [bool(think_open(p)) for p in prompts]
    if thinking:
        room = [min(engine.mdl["think_max_tokens"], sizes[i][1]) for i in range(len(chunk))]
        seeds = [paper_seed(t["paper"]) for t in chunk]
        if think_more:
            replies = think_longer(engine, prompts, room, seeds, think_more)
        else:
            params = [engine.think_params(room[i], seeds[i]) for i in range(len(chunk))]
            replies = [(text, n_out, finish, None, None) for text, n_out, finish in engine.generate(prompts, params)]
        for i, (text, n_out, finish, forced, rounds) in enumerate(replies):
            text = drop_special_tokens(text)
            think, answer_part, closed = split_thinking(text, finish, opens[i])
            ans = parse_answer(answer_part) if closed else None
            results[i] = {"raw_1": text, "out_tokens_1": n_out, "finish_1": finish, "thinking_chars": len(think),
                          "answer": ans, "how": "thinking" if ans else None}
            if think_more:
                results[i].update(think_forced=forced, think_rounds=rounds)
            if ans is None:
                second.append(i)
    else:
        second = list(range(len(chunk)))
        for i in second:
            results[i] = {"raw_1": "", "out_tokens_1": 0, "finish_1": "", "thinking_chars": 0,
                          "answer": None, "how": None}

    check = [i for i in range(len(chunk)) if i not in second] if (check_all and thinking) else []
    if second or check:
        cont = []
        for i in second + check:
            if thinking:
                # continue after the model's own thinking, close it, and constrain the answer to the two phrases
                think, _, _ = split_thinking(results[i]["raw_1"], results[i]["finish_1"], opens[i])
                cont.append(close_thinking(prompts[i], think, True))
            else:
                # no thinking; a template that opened <think> anyway gets it closed empty (as Qwen3 does itself)
                cont.append(close_thinking(prompts[i], "", False))
        outs = engine.generate(cont, [engine.choice_params()] * len(cont))
        for i, (text, n_out, finish) in zip(second + check, outs):
            ans = parse_answer(drop_special_tokens(text))
            if i in check:                       # --smoke: the constrained step as a check; the answer stays
                results[i].update({"check_answer": ans or "PARSE_ERROR", "raw_check": text})
                continue
            results[i].update({"raw_2": text, "out_tokens_2": n_out, "finish_2": finish})
            if ans:
                results[i]["answer"] = ans
                results[i]["how"] = ("constrained after thinking" if thinking else "constrained (no thinking)")
            else:
                results[i]["answer"] = "PARSE_ERROR"
                results[i]["how"] = "no valid answer"
    for i, t in enumerate(chunk):
        results[i].update({"test": test, "prompt": prompt_version, "paper": t["paper"], "prompt_tokens": sizes[i][0],
                           "paper_text_cut": sizes[i][2]})
    engine.forget()                          # prompt_ids presets: this chunk's token ids (fit_prompt)
    return results, prompts


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  metrics (scikit-learn + statsmodels)
# ══════════════════════════════════════════════════════════════════════════════════════════════

NAN = float("nan")


def compute_metrics(rows):
    """rows: dicts with 'machine-output' and 'ground-truth' for ONE test. Positive class = YES.
    A reply that is neither phrase counts as a wrong answer (the opposite of the ground truth)."""
    np, skm, proportion_confint, _, _ = metric_packages()
    scored = [r for r in rows if r["ground-truth"] in ANSWERS]
    y_true = [r["ground-truth"] for r in scored]
    said = [r["machine-output"] for r in scored]
    y_pred = [p if p in ANSWERS else (NO if g == YES else YES) for g, p in zip(y_true, said)]
    n = len(y_true)
    m = {"n": len(rows), "scored": n, "unknown_ground_truth": len(rows) - n,
         "invalid_outputs": sum(1 for p in said if p not in ANSWERS),
         "invalid_on_yes": sum(1 for g, p in zip(y_true, said) if g == YES and p not in ANSWERS),
         "invalid_on_no": sum(1 for g, p in zip(y_true, said) if g == NO and p not in ANSWERS),
         "pred_yes": said.count(YES), "pred_no": said.count(NO),
         "tp": 0, "fn": 0, "fp": 0, "tn": 0, "n_gt_yes": 0, "n_gt_no": 0, "correct": 0}
    for k in ("accuracy", "sensitivity", "specificity", "precision", "npv", "f1", "balanced_accuracy", "mcc", "kappa"):
        m[k] = NAN
    for k in ("accuracy_ci", "sensitivity_ci", "specificity_ci", "precision_ci"):
        m[k] = (NAN, NAN)
    if not n:
        return m
    cm = skm.confusion_matrix(y_true, y_pred, labels=[YES, NO])     # rows = truth, columns = model
    tp, fn, fp, tn = (int(cm[0][0]), int(cm[0][1]), int(cm[1][0]), int(cm[1][1]))
    n_yes, n_no = tp + fn, fp + tn
    both = bool(n_yes and n_no)

    def ci(k, total):
        if not total:
            return (NAN, NAN)
        lo, hi = proportion_confint(k, total, alpha=0.05, method="wilson")
        return (float(lo), float(hi))

    m.update({"tp": tp, "fn": fn, "fp": fp, "tn": tn, "n_gt_yes": n_yes, "n_gt_no": n_no, "correct": tp + tn,
              "accuracy": float(skm.accuracy_score(y_true, y_pred)), "accuracy_ci": ci(tp + tn, n),
              "sensitivity_ci": ci(tp, n_yes), "specificity_ci": ci(tn, n_no)})
    if n_yes:
        m["sensitivity"] = float(skm.recall_score(y_true, y_pred, pos_label=YES, zero_division=np.nan))
    if n_no:
        m["specificity"] = float(skm.recall_score(y_true, y_pred, pos_label=NO, zero_division=np.nan))
    if both:
        m.update({"precision": float(skm.precision_score(y_true, y_pred, pos_label=YES, zero_division=np.nan)),
                  "precision_ci": ci(tp, tp + fp),
                  "npv": float(skm.precision_score(y_true, y_pred, pos_label=NO, zero_division=np.nan)),
                  "f1": float(skm.f1_score(y_true, y_pred, pos_label=YES, zero_division=np.nan)),
                  "balanced_accuracy": float(skm.balanced_accuracy_score(y_true, y_pred)),
                  "mcc": float(skm.matthews_corrcoef(y_true, y_pred)),
                  "kappa": float(skm.cohen_kappa_score(y_true, y_pred))})
    return m


def compare_tests(rows_a, rows_b):
    """Paired comparison of two tests on the same papers: exact McNemar test (statsmodels) on right/wrong, for all
    papers, for the relevant papers (sensitivity) and for the not-relevant papers (specificity)."""
    _, _, _, mcnemar, _ = metric_packages()
    a = {r["paper number"]: r for r in rows_a if r["ground-truth"] in ANSWERS}
    b = {r["paper number"]: r for r in rows_b if r["ground-truth"] in ANSWERS}
    common = sorted(set(a) & set(b), key=_num_key)
    out = {}
    for name, keep in (("all papers", lambda g: True), (f"truth '{YES}' (sensitivity)", lambda g: g == YES),
                       (f"truth '{NO}' (specificity)", lambda g: g == NO)):
        ps = [p for p in common if keep(a[p]["ground-truth"])]
        ra = [a[p]["machine-output"] == a[p]["ground-truth"] for p in ps]
        rb = [b[p]["machine-output"] == b[p]["ground-truth"] for p in ps]
        both = sum(1 for x, y in zip(ra, rb) if x and y)
        only_a = sum(1 for x, y in zip(ra, rb) if x and not y)
        only_b = sum(1 for x, y in zip(ra, rb) if y and not x)
        neither = sum(1 for x, y in zip(ra, rb) if not x and not y)
        p = float(mcnemar([[both, only_a], [only_b, neither]], exact=True).pvalue) if only_a + only_b else NAN
        out[name] = {"papers": len(ps), "both right": both, "only first right": only_a,
                     "only second right": only_b, "both wrong": neither, "p": p}
    return out


def _f(x, pct=True):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    return f"{x:.1%}" if pct else f"{x:.3f}"


def _ci(c):
    return "" if any(isinstance(x, float) and math.isnan(x) for x in c) else f"   (95% CI {_f(c[0])} - {_f(c[1])})"


def test_block(test, rows, m, details):
    special = sorted((r for r in rows if r["ground-truth"] == SPECIAL), key=lambda r: _num_key(r["paper number"]))
    n_special = len(special)
    pv, base = arm_parts(test)
    what = ('instructions + definition only' if base == 'zero-shot' else 'instructions + definition + the 10 examples'
            if base == 'few-shot' else '') + ('' if pv == PROMPT_DEFAULT else f'; prompt version {pv}')
    L = [f"{'-' * 78}", f"TEST: {test}   ({what})",
         f"{'-' * 78}",
         f"papers decided : {m['n']}   (ground truth: {m['n_gt_yes']} '{YES}', {m['n_gt_no']} '{NO}'"
         + (f", {n_special} {SPECIAL} (not scored)" if n_special else "")
         + (f", {m['unknown_ground_truth'] - n_special} unknown" if m["unknown_ground_truth"] > n_special else "")
         + ")",
         f"RAW CORRECT    : {m['correct']} / {m['scored']}"]
    if m["n_gt_yes"]:
        L.append(f"  relevant papers the model found (true positives)       : {m['tp']} / {m['n_gt_yes']}")
    if m["n_gt_no"]:
        L.append(f"  not-relevant papers the model rejected (true negatives) : {m['tn']} / {m['n_gt_no']}")
    inv_yes, inv_no = m["invalid_on_yes"], m["invalid_on_no"]
    L += ["", "confusion matrix (rows = ground truth, columns = model; an invalid reply counts as wrong):",
          f"{'':26}{'model: yes':>12}{'model: no':>12}{'invalid':>10}",
          f"{'truth: ' + YES:26}{m['tp']:>12}{m['fn'] - inv_yes:>12}{inv_yes:>10}",
          f"{'truth: ' + NO:26}{m['fp'] - inv_no:>12}{m['tn']:>12}{inv_no:>10}", ""]
    if m["n_gt_yes"]:
        L.append(f"SENSITIVITY (recall: share of relevant papers found)  : {_f(m['sensitivity'])}{_ci(m['sensitivity_ci'])}")
    if m["n_gt_no"]:
        L.append(f"specificity (share of not-relevant papers rejected)   : {_f(m['specificity'])}{_ci(m['specificity_ci'])}")
    if m["n_gt_yes"] and m["n_gt_no"]:
        L += [f"precision (share of the model's yes truly relevant)   : {_f(m['precision'])}{_ci(m['precision_ci'])}",
              f"negative predictive value                             : {_f(m['npv'])}",
              f"accuracy                                              : {_f(m['accuracy'])}{_ci(m['accuracy_ci'])}",
              f"F1 (relevant class)                                   : {_f(m['f1'], False)}",
              f"balanced accuracy                                     : {_f(m['balanced_accuracy'])}",
              f"Matthews correlation (MCC)                            : {_f(m['mcc'], False)}",
              f"Cohen's kappa (model vs. coders)                      : {_f(m['kappa'], False)}"]
    else:
        L += [f"accuracy (agreement with the coders)                  : {_f(m['accuracy'])}{_ci(m['accuracy_ci'])}",
              "(sensitivity, precision, F1, MCC and kappa need both classes in the ground truth: not applicable here)"]
    fns = [r["paper number"] for r in rows if r["ground-truth"] == YES and r["machine-output"] == NO]
    fps = [r["paper number"] for r in rows if r["ground-truth"] == NO and r["machine-output"] == YES]
    inv = [r["paper number"] for r in rows if r["ground-truth"] in ANSWERS and r["machine-output"] not in ANSWERS]
    L += ["", f"model said '{YES}': {m['pred_yes']}    model said '{NO}': {m['pred_no']}    invalid: {m['invalid_outputs']}",
          "papers the model got wrong:",
          f"  relevant papers it called '{NO}' (false negatives): {', '.join(fns) or 'none'}",
          f"  not-relevant papers it called '{YES}' (false positives): {', '.join(fps) or 'none'}"]
    if inv:
        L.append(f"  papers without a valid answer (counted as wrong): {', '.join(inv)}")
    if special:
        L.append(f"{SPECIAL} papers (no ground truth, so in no number above): "
                 + "; ".join(f"{r['paper number']}: {r['machine-output']}" for r in special))
    if details:
        hows = {}
        for d in details:
            hows[d.get("how", "?")] = hows.get(d.get("how", "?"), 0) + 1
        L.append("how the answers were obtained: " + ", ".join(f"{k}: {v}" for k, v in sorted(hows.items())))
        cut = [d["paper number"] for d in details if str(d.get("paper_text_cut", "0")) not in ("0", "", "None")]
        if cut:
            L.append(f"papers whose text was cut to fit the context: {', '.join(cut)}")
    return L


def pair_block(ta, tb, per):
    """Two tests (or a test with two prompt versions) side by side on the same papers, + McNemar's exact test."""
    (ra, ma), (rb, mb) = per[ta], per[tb]
    keys = [("sensitivity", True), ("specificity", True), ("precision", True), ("accuracy", True),
            ("f1", False), ("balanced_accuracy", True), ("mcc", False), ("kappa", False)]
    w = max(14, len(ta) + 1, len(tb) + 1)     # column width: 14 (zero-shot, few-shot), wider for 'zero-shot (v2)'
    L = ["=" * 78, f"{ta.upper()} vs {tb.upper()} (the same papers)", "=" * 78,
         f"{'':22}{ta:>{w}}{tb:>{w}}",
         f"{'raw correct':22}{str(ma['correct']) + '/' + str(ma['scored']):>{w}}"
         f"{str(mb['correct']) + '/' + str(mb['scored']):>{w}}"]
    for k, pct in keys:
        L.append(f"{k.replace('_', ' '):22}{_f(ma[k], pct):>{w}}{_f(mb[k], pct):>{w}}")
    L += ["", "McNemar's exact test (paired: is one test right on papers where the other is wrong?)"]
    for name, c in compare_tests(ra, rb).items():
        L.append(f"  {name:38} papers {c['papers']:>4}: both right {c['both right']}, only {ta} right "
                 f"{c['only first right']}, only {tb} right {c['only second right']}, both wrong "
                 f"{c['both wrong']}   p = {_f(c['p'], False)}")
    L.append("  (p < 0.05: the two tests differ by more than chance; n/a: they never disagree)")
    return L


def phase6_summary(run_id, version, model_label, arms, rows, details, per_set, tags=""):
    """Phase 6: each test (and prompt version) of the run on one line per set -- the calibration set's sensitivity
    and specificity (sklearn, from metrics_text), then the papers of the 1,090 it called relevant."""
    cal, p2 = PHASE6_SETS
    L = ["=" * 78, f"PHASE 6 -- ONE RUN: the calibration set, then the 1,090 -- run {run_id}{tags}", "=" * 78,
         f"model: {model_label}   version: {version}", ""]
    for arm in arms:
        forced = {s: sum(1 for d in details if arm_of(d) == arm and d.get("set") == s
                         and d.get("how") == "constrained after thinking") for s in PHASE6_SETS}
        L.append(f"{arm}")
        m = per_set.get(cal, {}).get(arm)
        if m:
            L.append(f"   the calibration set: sensitivity {m['tp']}/{m['tp'] + m['fn']} = {_f(m['sensitivity'])}, "
                     f"specificity {m['tn']}/{m['tn'] + m['fp']} = {_f(m['specificity'])}"
                     + (f", {m['invalid_outputs']} invalid" if m.get("invalid_outputs") else "")
                     + f" ({forced[cal]} forced decision(s))")
        yes = sorted((r["paper number"] for r in rows if arm_of(r) == arm and r.get("set") == p2
                      and r["machine-output"] == YES), key=_num_key)
        n2 = sum(1 for r in rows if arm_of(r) == arm and r.get("set") == p2)
        if n2:
            L.append(f"   the 1,090: {len(yes)} of {n2:,} papers called relevant ({forced[p2]} forced decision(s))"
                     + (": " + ", ".join(yes) if yes else ""))
        L.append("")
    L.append("(sensitivity = the relevant papers of the calibration set it called relevant; specificity = the "
             "papers rejected after a full read it called not relevant. calibration_report.py ranks every Phase 6 "
             "run.)")
    L.append("=" * 78)
    return "\n".join(L)


def metrics_text(rows, title, details=None):
    """The metrics of each test in rows (column 'test'; with several prompt versions, column prompt-version: each
    test and version on its own, e.g. 'zero-shot (v2)'), then the two tests side by side + McNemar's test (per prompt
    version), then each prompt version vs v1 on the same test."""
    *_, versions = metric_packages()
    tests = list(dict.fromkeys(arm_of(r) for r in rows))
    version = rows[0]["version-model-build-number"] if rows else "?"
    model = rows[0]["ML-model-used"] if rows else "?"
    L = ["=" * 78, title, "=" * 78,
         f"version-model-build-number : {version}",
         f"ML-model-used              : {model}",
         f"tests                      : {', '.join(tests)}",
         f"metrics computed with {versions} (sklearn.metrics; Wilson 95% CIs and McNemar's exact test from statsmodels)",
         f"positive class = '{YES}'", ""]
    per = {}
    for test in tests:
        rt = [r for r in rows if arm_of(r) == test]
        dt = [d for d in (details or []) if arm_of(d) == test]
        per[test] = (rt, compute_metrics(rt))
        L += test_block(test, rt, per[test][1], dt) + [""]
    by_prompt = {}
    for arm in tests:
        by_prompt.setdefault(arm_parts(arm)[0], []).append(arm)
    pairs = [tuple(arms) for arms in by_prompt.values() if len(arms) == 2]          # zero-shot vs few-shot
    pairs += [(arm_label(PROMPT_DEFAULT, arm_parts(arm)[1]), arm) for p, arms in by_prompt.items()
              if p != PROMPT_DEFAULT for arm in arms if arm_label(PROMPT_DEFAULT, arm_parts(arm)[1]) in per]
    for ta, tb in pairs:
        L += pair_block(ta, tb, per)
    L.append("=" * 78)
    return "\n".join(L), {t: v[1] for t, v in per.items()}


def read_results(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    need = [c for c in RESULT_COLUMNS if c not in ("test", "prompt-version")]
    missing = [c for c in need if c not in (rows[0].keys() if rows else need)]
    if missing:
        sys.exit(f"[FATAL] {path} lacks columns {missing}")
    for r in rows:
        r.setdefault("test", "")
        if not (r.get("prompt-version") or "").strip():      # written before there were prompt versions: v1
            r["prompt-version"] = PROMPT_DEFAULT
    return rows


def _write_csv(path, rows, columns, append=False):
    exists = Path(path).exists() and Path(path).stat().st_size > 0
    with open(path, "a" if append else "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        if not (append and exists):
            w.writeheader()
        w.writerows(rows)


def _put_run_rows(path, rows, columns, run_id):
    """Add one run's rows to a cumulative log (run_history.csv, all_results.csv). Rows of the same run_id from before
    (a resumed run that had already finished) are replaced, so no row is there twice. Written via a temporary file."""
    path = Path(path)
    if path.exists() and path.stat().st_size > 0:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            old_cols = list(reader.fieldnames or [])
            old_rows = list(reader)
        kept = [r for r in old_rows if r.get("run_id") != run_id]
        if len(kept) < len(old_rows):
            print(f"[LOG] {path.name}: the {len(old_rows) - len(kept)} earlier line(s) of run {run_id} are replaced")
        # rewritten only to replace rows or to add a new column; otherwise appended in the file's own column order,
        # so two jobs that finish at the same time both keep their rows (a rewrite reads, then replaces the file)
        if len(kept) < len(old_rows) or not set(columns) <= set(old_cols):
            cols = old_cols + [c for c in columns if c not in old_cols]
            tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
            with open(tmp, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
                w.writeheader()
                w.writerows(kept)
                w.writerows(rows)
            tmp.replace(path)
            return
        columns = old_cols
    _write_csv(path, rows, columns, append=True)


def read_done(partial, tests):
    """The papers a run has decided already: its raw_outputs.jsonl, one JSON record per line, by (arm_label, paper)
    (a line without "prompt": v1, as every line written before there were prompt versions). Split on newline bytes
    only (a reply may hold U+2028 and the like, which str.splitlines() would also split on)."""
    done = {}
    if not partial.exists():
        return done
    raw = partial.read_bytes()
    if raw and not raw.endswith(b"\n"):            # the job was stopped while writing: start new lines cleanly
        with open(partial, "ab") as f:
            f.write(b"\n")
    bad = 0
    for chunk in raw.split(b"\n"):
        line = chunk.decode("utf-8", errors="replace")
        if line.strip():
            try:
                d = json.loads(line)
            except ValueError:
                bad += 1
                continue
            done[(arm_label(d.get("prompt") or PROMPT_DEFAULT, d.get("test", tests[0])), d["paper"])] = d
    if bad:
        print(f"[WARN] {bad} unreadable line(s) in raw_outputs.jsonl (the job was stopped while writing); "
              f"those papers are decided again")
    return done


def _append_csv(path, rows, columns):
    """Append rows. If the file has other columns (written by an older version of this script), it is rewritten
    with the columns of both, so no value lands under the wrong header."""
    path = Path(path)
    if path.exists() and path.stat().st_size > 0:
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            old_cols = list(reader.fieldnames or [])
            old_rows = list(reader) if old_cols != list(columns) else None
        if old_rows is not None:
            cols = old_cols + [c for c in columns if c not in old_cols]
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
                w.writeheader()
                w.writerows(old_rows)
                w.writerows(rows)
            return
    _write_csv(path, rows, columns, append=True)


CODE_FILES = (Path(__file__).resolve(), HERE / "pdf_text.py", HERE / "model_presets.py")
# their bytes as this process read them when it started: the hash and code_snapshot/ (written after the model has
# loaded, ~17 minutes for DeepSeek) both use these, so a new copy of the code unpacked meanwhile gets into neither
CODE_AT_START = {f: f.read_bytes() for f in CODE_FILES}


def code_sha256() -> str:
    """One hash of this script, pdf_text.py and model_presets.py as this process started with them (recorded per
    run; prompts and model settings are covered by the fingerprint)."""
    h = hashlib.sha256()
    for f in CODE_FILES:
        h.update(CODE_AT_START[f])
    return h.hexdigest()[:10]


# ══════════════════════════════════════════════════════════════════════════════════════════════
#  main
# ══════════════════════════════════════════════════════════════════════════════════════════════

def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", type=int, choices=[1, 3, 4, 5, 6],
                    help="1 = the 20+20 seed test (+ the 2 seed_special papers); 3 = Phase 2 batch 1 (the original "
                         "1,090 papers of data_phase_two/); 4 = Phase 2 batches 2-6 (5,450 papers, half of the "
                         "records, without batch 1); 5 = the final-decision test (claude-misc/final_decision_test/: "
                         "the coders' final decisions, 80 relevant + 60 not relevant); 6 = ONE RUN of the "
                         "calibration set (calibration_test.csv: 80 relevant + the 45 rejected after a full read; "
                         "few-shot: 42) and then the 1,090 of Phase 3")
    ap.add_argument("--test", choices=["both", "zero-shot", "few-shot"], default="",
                    help="zero-shot = instructions + definition; few-shot = + the 10 examples; both (default; with "
                         "--resume: the run's own)")
    ap.add_argument("--prompt", default="",
                    help=f"prompt version(s): {', '.join(PROMPTS)} (PROMPTS in this script), all, or a comma list such "
                         f"as v1,v3: each paper is decided with each (default {PROMPT_DEFAULT}; with --resume: the "
                         f"run's own)")
    ap.add_argument("--think-more", type=int, default=None, metavar="N",
                    help="THINK MORE (budget forcing): a model that ends its thinking before N tokens is told "
                         f"'{THINK_MORE_NUDGE}' and thinks on, at most {THINK_MORE_MAX_FORCED} times per paper; 0 = off "
                         "(default: the preset's, 0 except the -thinkmore presets; with --resume: the run's own). "
                         "The run is a model of its own: ML-model-used '<model> [think-more N]'")
    ap.add_argument("--version", default=None,
                    help=f"version-model-build-number (default {BUILD_VERSION}; with --resume: the run's own)")
    ap.add_argument("--model", default="",
                    help=f"a preset name from model_presets.py (default {model_presets.DEFAULT_MODEL}; with --resume: "
                         f"the run's own model) or a Hugging Face id; see --list-models")
    ap.add_argument("--list-models", action="store_true", help="print the models of model_presets.py and stop")
    ap.add_argument("--tp", type=int, default=0,
                    help="GPUs of the job, all nodes together (default: the model's preset). vLLM's tensor parallel "
                         "size is this divided by the preset's pipeline_parallel_size (1 if it has none)")
    ap.add_argument("--nodes", type=int, default=0,
                    help="QUEST nodes the model runs on (default: the model's preset; with --resume: the run's own). "
                         "run_on_quest.py sets it and starts this script on each node")
    ap.add_argument("--engine-json", default="",
                    help="vLLM engine settings on top of the preset's 'engine', as JSON, e.g. "
                         "'{\"max_num_batched_tokens\": 2048}' (with --resume: the run's own; a change is a change of "
                         "settings, so it gets its own fingerprint)")
    ap.add_argument("--max-model-len", type=int, default=0,
                    help="tokens per chat (default: the model's preset; with --resume: the run's own)")
    ap.add_argument("--long-context", choices=["on", "off"], default="",
                    help="on (default): YaRN when --max-model-len is more than the model reads natively (models whose "
                         "preset has yarn_from); off: --max-model-len is lowered to the native context")
    ap.add_argument("--gpu-mem", type=float, default=0.0, help="share of GPU memory (default: the model's preset)")
    ap.add_argument("--think-max-tokens", type=int, default=0,
                    help="room for the thinking + the answer (default: the model's preset; with --resume: the run's "
                         "own). Less room: more papers are decided by the fallback (run_on_quest.py --smoke uses "
                         "a small value: it checks the GPU and the packages, not the model)")
    ap.add_argument("--thinking", choices=["on", "off"], default="",
                    help="default: on if the model can think (with --resume: the run's own)")
    ap.add_argument("--concurrency", type=int, default=None,
                    help=f"one-paper chats running at once on the GPU (default {CONCURRENCY}; with --resume: the "
                         f"run's own)")
    ap.add_argument("--batch", default="",
                    help="Phase 3 or 4: a part of the phase's Phase 2 batches (Phase 3: 1; Phase 4: 2-6, e.g. --batch "
                         "2,3); default: all of them (phase2_manifest.csv, column batch; with --resume: the run's own)")
    ap.add_argument("--limit", type=int, default=0,
                    help="decide only the first N papers (smoke test; Phase 6: the first N of each set)")
    ap.add_argument("--papers-dir", default="", help="decide the PDFs of this folder instead")
    ap.add_argument("--note", default="", help="what you changed / why -- saved in run_history.csv "
                                                "(with --resume: the run's own note unless you give a new one)")
    ap.add_argument("--resume", default="", help="continue an interrupted run (its run folder); the run keeps its "
                                                 "version, tests, note and concurrency; its settings must not change")
    ap.add_argument("--dry-run", action="store_true", help="no GPU: text from the cache, build prompts, show sizes")
    ap.add_argument("--mock", action="store_true", help="no GPU: random answers, to test the CSV/metrics plumbing")
    ap.add_argument("--smoke", action="store_true",
                    help="smoke test: the GPUs and packages of this job (nvidia-smi, torch on each GPU, versions), "
                         "then the model on a few papers (Phases 1 and 5: the first paper of each folder + the "
                         "longest; Phases 3 and 4: the first 2 + the longest); version 'smoke', not added to "
                         "run_history.csv or "
                         "all_results.csv; ends with SMOKE TEST PASSED or FAILED")
    ap.add_argument("--smoke-for", default="",
                    help="with --smoke: the model (preset) whose env this smoke test checks, when it runs a smaller "
                         "model in that env (run_on_quest.py --smoke sets it; only printed and recorded)")
    ap.add_argument("--preflight", action="store_true",
                    help="no GPU: is this env ready for a job (packages, LD_PRELOAD, vLLM version, the model's "
                         "config and files)? run_on_quest.py --check runs it on the login node")
    ap.add_argument("--strict", action="store_true",
                    help="with --dry-run: stop with an error if the model's tokenizer or chat template cannot be "
                         "loaded, its thinking switch does not work, or a prompt cannot fit (run_on_quest.py --check)")
    ap.add_argument("--evaluate", nargs="+", default=[], metavar="RUN",
                    help="only recompute metrics for a results.csv (or a run folder); several runs, e.g. two parts of "
                         "Phase 4: their papers together, in a new folder relevance_runs/combined/")
    ap.add_argument("--runs-dir", default=str(RUNS_DIR))
    ap.add_argument("--recall-dir", default=str(RECALL_DIR))
    ap.add_argument("--text-cache", default=str(TEXT_CACHE))
    a = ap.parse_args()
    if not a.evaluate and not a.phase and not a.list_models and not a.preflight:
        ap.error("--phase 1, 3, 4, 5 or 6 is required (or --evaluate results.csv, --list-models, --preflight)")
    if a.smoke and (a.mock or a.dry_run):
        ap.error("--smoke runs the real model; leave out --mock / --dry-run")
    if a.prompt and parse_prompts(a.prompt) is None:
        ap.error(f"--prompt {a.prompt}: give {', '.join(PROMPTS)}, all, or a comma list such as v1,v3 (each once)")
    if a.think_more is not None and a.think_more < 0:
        ap.error("--think-more: a whole number of tokens, 0 or more (0 = off)")
    return a


def resolve_model(a, old):
    """This run's model settings: the preset that --model names (a resumed run without --model: its own model and
    settings), changed by --thinking, --max-model-len, --long-context, --tp and --gpu-mem. A dict with the keys of a
    preset (model_presets.py) plus: preset (its name, '' for a Hugging Face id without a preset), thinking_on,
    chat_kwargs (the chat template arguments), long_context, tp."""
    bad = model_presets.problems()
    if bad:
        sys.exit("[FATAL] model_presets.py: " + "; ".join(bad))
    before = {}
    if old and old.get("settings"):
        before = next(iter(old["settings"].values()))         # the resumed run's model settings (same in each test)
    name = a.model
    if not name and old:                       # the resumed run's own model: its preset if it still exists, else its id
        mp = old.get("model_preset") or ""
        name = mp if mp and model_presets.find(mp)[1] else before.get("model", "")
    name = name or model_presets.DEFAULT_MODEL
    key, p = model_presets.find(name)
    if p is None:
        if "/" not in name:
            sys.exit(f"[FATAL] --model {name!r} is neither a preset in model_presets.py nor a Hugging Face id "
                     f"(Org/Name). The presets: {', '.join(model_presets.PRESETS)}")
        print(f"[WARN] {name} has no preset in model_presets.py: it runs with the GENERIC settings there "
              f"(Qwen3-style thinking switch, <think> tags, Qwen's sampling, no YaRN). Better: add a preset for it.")
        key, p = "", dict(model_presets.GENERIC, hf_id=name)
        if old and "model_preset" not in old:  # a run of the script before model_presets.py: YaRN from 32,768
            p["yarn_from"] = 32768
    m = dict(p, preset=key)
    if before and before.get("model") != m["hf_id"]:
        before, old = {}, None                 # another model than the resumed run's: none of its settings carry over
    if a.thinking:
        on = a.thinking == "on"
    elif before:
        on = bool(before.get("thinking"))
    else:
        on = p["thinking"] != "never"
    kwargs = p["chat_on"] if on else p["chat_off"]
    if kwargs is None:
        sys.exit(f"[FATAL] {key or name} {'never thinks' if on else 'always thinks'} (its preset: thinking "
                 f"'{p['thinking']}'): --thinking {'on' if on else 'off'} is not possible with it")
    # the engine settings: the preset's (a resumed run: its own, as recorded), then --engine-json on top
    engine = dict(before.get("engine_extra", {}) if before else p["engine"])
    extra = getattr(a, "engine_json", "") or ""
    if extra:
        try:
            more = json.loads(extra)
        except ValueError as e:
            sys.exit(f"[FATAL] --engine-json is not JSON ({e}): {extra!r}")
        if not isinstance(more, dict):
            sys.exit(f"[FATAL] --engine-json must be a JSON object ({{...}}), not {extra!r}")
        fixed = sorted(set(more) & set(model_presets.ENGINE_FIXED))
        if fixed:
            sys.exit(f"[FATAL] --engine-json cannot set {', '.join(fixed)}: they come from other options "
                     f"(--tp, --nodes, --max-model-len, --concurrency, the preset)")
        engine.update(more)
    m.update(thinking_on=on, chat_kwargs=dict(kwargs), engine=engine,
             max_model_len=a.max_model_len or before.get("max_model_len") or p["max_model_len"],
             long_context=a.long_context or before.get("long_context") or "on",
             tp=a.tp or (old.get("tp") if old else 0) or p["gpus"],
             nodes=getattr(a, "nodes", 0) or (old.get("nodes") if old else 0) or p.get("nodes") or 1,
             gpu_mem=a.gpu_mem or (old.get("gpu_mem") if old else 0) or p["gpu_mem"],
             think_max_tokens=(getattr(a, "think_max_tokens", 0) or before.get("think_max_tokens")
                               or p["think_max_tokens"]),
             preset_think_max_tokens=p["think_max_tokens"])
    # THINK MORE: --think-more, else the resumed run's own (unless --model names a preset), else the preset's (0 = off)
    tm = getattr(a, "think_more", None)
    if tm is None and before and not a.model:
        tm = (before.get("think_more") or {}).get("min_thinking_tokens", 0)
    if tm is None:
        tm = p.get("think_more") or 0
    m["think_more"] = int(tm)
    if m["think_more"] and not on:
        sys.exit(f"[FATAL] think-more {m['think_more']} makes the model think longer: it needs thinking on "
                 f"(--thinking on; {key or name} has thinking '{p['thinking']}')")
    pens = [k for k in ("presence_penalty", "frequency_penalty") if (m.get("sampling") or {}).get(k)]
    if m["think_more"] and pens:
        print(f"[WARN] think-more with {' and '.join(pens)} ({key or name}): vLLM applies it only to a request's own "
              f"output, and each '{THINK_MORE_NUDGE}' starts a new request, so the thinking before it is no longer "
              f"penalized")
    if m["max_model_len"] <= m["think_max_tokens"] + 4096:
        sys.exit(f"[FATAL] max_model_len {m['max_model_len']:,} leaves no room for a paper after the "
                 f"{m['think_max_tokens']:,} tokens of room for the thinking (--think-max-tokens / --max-model-len)")
    pp = engine.get("pipeline_parallel_size") or 1
    if not isinstance(pp, int) or pp < 1 or m["tp"] % pp:
        sys.exit(f"[FATAL] {m['tp']} GPU(s) cannot be split into pipeline_parallel_size {pp!r} equal parts (--tp)")
    if m["nodes"] < 1 or m["tp"] % m["nodes"]:
        sys.exit(f"[FATAL] {m['tp']} GPU(s) cannot be spread evenly over {m['nodes']} node(s) (--tp / --nodes)")
    return m


def before_model(old):
    """The Hugging Face id a resumed run used ('' if its run_config.json does not say)."""
    return next(iter((old.get("settings") or {}).values()), {}).get("model", "") if old else ""


def planned_max_len(m, native):
    """(the max_model_len the engine gets, why it is lower than the preset's -- '' if it is not). A chat longer than
    the native context needs YaRN: only with --long-context on and a preset with yarn_from."""
    want = m["max_model_len"]
    if not native or want <= native:
        return want, ""
    if m["long_context"] != "on":
        return native, "--long-context off"
    if not m["yarn_from"]:
        return native, f"{m['preset'] or m['hf_id']} reads {native:,} tokens natively and has no YaRN (yarn_from)"
    return want, ""


def check_vllm(m):
    """Stop before the engine loads if this vLLM is older than the model needs (min_vllm in its preset) or does not
    know the model's architecture (arch in its preset: for models that need a vLLM nightly, whose version numbers
    cannot say it)."""
    have, need = installed_vllm(), m.get("min_vllm")
    fix = (f"        Make the conda env of README_relevance.md ('A model that needs a newer vLLM')\n"
           f"        and run with: python3 run_on_quest.py ... --env {m.get('env') or '<that env>'}. Or pick another "
           f"model\n        (python3 relevance_qwen.py --list-models).")
    if have and need and model_presets.version_tuple(have) < model_presets.version_tuple(need):
        sys.exit(f"[FATAL] {m['preset'] or m['hf_id']} needs vLLM >= {need}; this environment has vLLM {have}.\n"
                 + fix)
    if m.get("arch") and vllm_knows(m["arch"]) is False:
        sys.exit(f"[FATAL] this vLLM ({have or '?'}) does not know {m['arch']}, the architecture of "
                 f"{m['preset'] or m['hf_id']}.\n" + fix)


def hub_folder(model_id):
    """The model's folder in the Hugging Face cache, where vLLM downloads it (HF_HUB_CACHE, else HF_HOME/hub)."""
    hub = Path(os.environ.get("HF_HUB_CACHE")
               or Path(os.environ.get("HF_HOME") or "~/.cache/huggingface").expanduser() / "hub")
    return hub / ("models--" + model_id.replace("/", "--"))


def model_revision(model_id, pinned=None):
    """The commit of the model's files, recorded in run_config.json: the one a preset pins (revision), else the
    cache's refs/main; '' if unknown."""
    if pinned:
        return pinned
    try:
        return (hub_folder(model_id) / "refs" / "main").read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return ""


def download_hint(mdl):
    """The command that downloads the model's files: on the login node, or for a big model (200 GB or more) as a CPU
    batch job (hours; run it again to resume). In the env scales whatever the model's env: only the files are
    downloaded, so any env with huggingface_hub works, and scales has it while a new env may not be built yet.
    'hf download' (huggingface_hub 0.34 and newer; from 1.0 on, 'huggingface-cli' only prints a warning)."""
    cmd = (f"source ~/miniconda/etc/profile.d/conda.sh && conda activate scales && "
           f"HF_HOME={os.environ.get('HF_HOME', '~/.cache/huggingface')} hf download {mdl['hf_id']}"
           + (f" --revision {mdl['revision']}" if mdl.get("revision") else ""))
    if (mdl.get("disk_gb") or 0) >= 200:
        return (f"sbatch -A ALLOCATION_ID -p normal -t 24:00:00 -c 8 --mem=16G -J download --output=download_%j.log "
                f"--wrap '{cmd} --max-workers 8'   (then: tail -f download_<job id>.log)")
    return cmd


KERNEL_IMPORTS = r"""
import importlib, sys
for name in sys.argv[1:]:
    try:
        m = importlib.import_module(name)
        print("IMPORT", name, "OK", getattr(m, "__version__", "") or "", flush=True)
    except Exception as e:
        print("IMPORT", name, "FAIL", type(e).__name__ + ": " + ((str(e).splitlines() or [""])[0])[:200],
              flush=True)
"""
# words of an import error that only says this node has no GPU driver (a login node): the GPU job decides
NO_DRIVER_HERE = ("libcuda", "NVIDIA driver", "no CUDA GPUs", "CUDA driver")
DEEP_GEMM_MODULES = ("vllm.third_party.deep_gemm", "deep_gemm")    # where vLLM looks for DeepGEMM, in this order


def import_test(names, timeout=900):
    """{module: (imports?, its version or the error)} for modules imported in a child process of this python (one
    that breaks, or starts CUDA, cannot harm this process); {} if the test did not finish in time. A child that stops
    (a crash) before a module reported: that module's error says so, with the exit code."""
    import subprocess
    try:
        p = subprocess.run([sys.executable, "-c", KERNEL_IMPORTS] + list(names), stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT, universal_newlines=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return {}
    got = {}
    for line in p.stdout.splitlines():
        parts = line.split(" ", 3)
        if len(parts) >= 3 and parts[0] == "IMPORT" and parts[1] in names:
            got[parts[1]] = (parts[2] == "OK", parts[3] if len(parts) > 3 else "")
    if p.returncode:
        for n in names:
            got.setdefault(n, (False, f"the import test stopped (exit code {p.returncode}) before {n} reported"))
    return got


def import_verdict(got, mods):
    """Of import_test's result: (True, 'module version') for the first of mods that imports; else (False, the most
    telling error: one of a module that is there but does not load, else the first); (None, '') if none was tested."""
    tried = [(m,) + got[m] for m in mods if m in got]
    ok = next((t for t in tried if t[1]), None)
    if ok:
        return True, ok[0] + (f" {ok[2]}" if ok[2] else "")
    if not tried:
        return None, ""
    return False, next((t[2] for t in tried if not t[2].startswith("ModuleNotFoundError")), tried[0][2])


def cxx20_check(nvcc):
    """(level, text) for --preflight: can this CUDA compiler build C++20 code with the host C++ compiler it finds on
    PATH? DeepGEMM's kernels are C++20. 2026-12-09: with QUEST's own gcc 8.5 they could not be built, and the DeepSeek
    job stopped after loading for 17 minutes; the env's own gcc 13 (conda-forge gxx=13) builds them."""
    import subprocess
    import tempfile
    src = "#include <concepts>\ntemplate <class T> concept Any = true;\nint main() { return Any<int> ? 0 : 1; }\n"
    host = shutil.which("g++") or shutil.which("c++") or "none found"
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "cxx20_test.cu")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(src)
        try:
            p = subprocess.run([nvcc, "-std=c++20", "-c", f, "-o", os.path.join(d, "cxx20_test.o")],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=300)
        except (OSError, subprocess.TimeoutExpired) as e:
            return "WARN", f"the C++20 test of the CUDA compiler did not run here ({type(e).__name__})"
    if p.returncode == 0:
        return "OK", f"the CUDA compiler builds C++20 (DeepGEMM's kernels) with the host compiler {host}"
    last = " | ".join(x.strip() for x in p.stdout.strip().splitlines()[-2:])[:240]
    return "WARN", (f"the CUDA compiler cannot build C++20 with the host compiler {host} ({last}): DeepGEMM's kernels "
                    f"need it. Add a newer one to the env: conda install -p <the env's folder> -c conda-forge gxx=13 "
                    f"(README_relevance.md, 'Quick start: the new models', step 5)")


def kernel_tools(say, mdl):
    """--preflight in the env vllm-new: the tools of the GPU kernels vLLM builds when a job starts. DeepSeek's DeepGEMM
    and TileLang kernels need a CUDA compiler (nvcc) of the env's CUDA; QUEST's GPU nodes have no CUDA toolkit, so
    run_on_quest.py points the job, and this check, at the env's own (README_relevance.md, 'Quick start: the new
    models', step 5). A model whose preset sets VLLM_USE_DEEP_GEMM 0 (Qwen4) uses vLLM's ready-made kernels and needs
    none. Only WARN, never FAIL: a login node has no GPU driver, so some imports fail here that work in the job (the
    smoke test decides)."""
    import subprocess
    name = mdl["preset"] or mdl["hf_id"]
    needed = (model_presets.job_setting(mdl, "env_vars", {}) or {}).get("VLLM_USE_DEEP_GEMM") != "0"
    nvcc = shutil.which("nvcc")
    if not needed:
        say("INFO", f"CUDA compiler: {nvcc or 'none'}; {name} does not need one (its preset sets VLLM_USE_DEEP_GEMM "
                    f"0: vLLM's ready-made kernels)")
        return
    if not nvcc:
        say("WARN", f"no CUDA compiler (nvcc) in this env: {name}'s DeepGEMM and TileLang kernels are built when the "
                    f"job starts and need one (QUEST's GPU nodes have none): add it to the env, README_relevance.md, "
                    f"'Quick start: the new models', step 5")
    else:
        try:
            p = subprocess.run([nvcc, "--version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               universal_newlines=True, timeout=120)
            release = next((x.strip() for x in p.stdout.splitlines() if "release " in x), "")
        except (OSError, subprocess.TimeoutExpired) as e:
            p, release = None, f"{type(e).__name__}: {str(e)[:100]}"
        torch_mod = sys.modules.get("torch")
        torch_cuda = str(getattr(getattr(torch_mod, "version", None), "cuda", "") or "")
        major = release.split("release ")[-1].split(".")[0] if "release " in release else ""
        home = os.environ.get("CUDA_HOME", "")
        if not major:
            say("WARN", f"the CUDA compiler {nvcc} does not run here ({release or (p.stdout.strip()[-200:] if p else '')})")
        elif torch_cuda and major != torch_cuda.split(".")[0]:
            say("WARN", f"CUDA compiler {nvcc} is CUDA {major} ({release}), torch is built for CUDA {torch_cuda}: "
                        f"the kernels need a compiler of the same CUDA: README_relevance.md, 'Quick start: the new "
                        f"models', step 5")
        else:
            say("OK", f"CUDA compiler: {nvcc} ({release})" + (f"; CUDA_HOME {home}" if home else ""))
            say(*cxx20_check(nvcc))
    got = import_test(DEEP_GEMM_MODULES + ("tilelang",))
    if not got:
        say("WARN", "the DeepGEMM / TileLang import test did not finish here (15 minutes)")
    for label, mods in (("DeepGEMM", DEEP_GEMM_MODULES), ("TileLang", ("tilelang",))):
        ok, why = import_verdict(got, mods)
        if ok:
            say("OK", f"{label} imports ({why})")
        elif ok is False:
            here = any(w.lower() in why.lower() for w in NO_DRIVER_HERE)
            say("INFO" if here else "WARN", f"{label} does not import here: {why}"
                + (" (this node has no GPU driver: the smoke test shows whether the job can)" if here else
                   f" ({name}'s job needs it: README_relevance.md, 'Quick start: the new models', "
                   f"step 5)"))


def preflight(a):
    """--preflight: is this env ready for a job? Checked without a GPU, in the env the job uses (run_on_quest.py
    --check runs it on the login node, with LD_PRELOAD as in the job). Prints OK / INFO / WARN / FAIL lines and
    returns 1 if anything failed."""
    fails = []

    def say(status, text):
        print(f"[PREFLIGHT] {status:4}  {text}")
        if status == "FAIL":
            fails.append(text)

    from importlib.metadata import PackageNotFoundError, version as pkg_version

    def ver(name):
        try:
            return pkg_version(name)
        except PackageNotFoundError:
            return "?"

    if os.path.isdir(HF_CACHE_ON_QUEST):
        os.environ.setdefault("HF_HOME", HF_CACHE_ON_QUEST)
        os.environ.setdefault("TRANSFORMERS_CACHE", HF_CACHE_ON_QUEST)
    say("INFO", f"python {sys.version.split()[0]} ({sys.executable})")
    preload = os.environ.get("LD_PRELOAD", "")
    say("OK" if preload else "WARN",
        f"LD_PRELOAD = {preload or '(not set; run_on_quest.py sets it for the job)'}")
    try:
        import numpy
        say("OK", f"numpy {numpy.__version__}")
    except ImportError as e:
        say("FAIL", f"numpy does not load: {str(e)[:200]}"
            + ("  -> start python with LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6" if "GLIBCXX" in str(e) else ""))
    try:
        say("OK", "metrics packages: " + metric_packages()[-1])
    except SystemExit as e:
        say("FAIL", " ".join(str(e).split()))
    try:
        import torch
        say("OK", f"torch {torch.__version__} (CUDA {torch.version.cuda}); GPUs visible here: "
                  f"{torch.cuda.device_count()} (0 is normal on a login node)")
    except Exception as e:                     # noqa: BLE001
        say("FAIL", f"torch does not load: {type(e).__name__}: {str(e)[:200]}")
    try:
        import transformers
        say("OK", f"transformers {transformers.__version__}, tokenizers {ver('tokenizers')}, "
                  f"huggingface_hub {ver('huggingface_hub')}")
    except Exception as e:                     # noqa: BLE001
        say("FAIL", f"transformers does not load: {type(e).__name__}: {str(e)[:200]}")
    try:
        mdl = resolve_model(a, None)
    except SystemExit as e:
        say("FAIL", " ".join(str(e).split()))
        mdl = None
    have = installed_vllm()
    if not have:
        say("FAIL", "vLLM is not installed in this env")
    elif mdl:
        need = mdl.get("min_vllm")
        if need and model_presets.version_tuple(have) < model_presets.version_tuple(need):
            say("FAIL", f"vLLM {have} is older than {mdl['preset'] or mdl['hf_id']} needs ({need}): "
                        f"README_relevance.md, 'A model that needs a newer vLLM'")
        else:
            say("OK", f"vLLM {have}" + (f" (the model needs >= {need})" if need else ""))
    if have:
        import subprocess
        arch = (mdl or {}).get("arch") or ""
        code = ("import vllm; print(vllm.__version__)" if not arch else
                "import vllm; print(vllm.__version__); from vllm import ModelRegistry; "
                f"print('ARCH', {arch!r} in set(ModelRegistry.get_supported_archs()))")
        try:
            p = subprocess.run([sys.executable, "-c", code], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, universal_newlines=True, timeout=900)
            if p.returncode == 0:
                say("OK", "import vllm works")
                if arch:
                    known = "ARCH True" in p.stdout.splitlines()
                    say("OK" if known else "FAIL",
                        f"this vLLM {'knows' if known else 'does NOT know'} {arch} ({mdl['preset'] or mdl['hf_id']})"
                        + ("" if known else ": README_relevance.md, 'A model that needs a newer vLLM'"))
            else:
                say("WARN", "import vllm failed here (a login node has no GPU; the smoke test shows whether the "
                            "job can): " + " | ".join(p.stdout.strip().splitlines()[-2:])[:300])
        except subprocess.TimeoutExpired:
            say("WARN", "import vllm took more than 15 minutes here")
    if have and mdl and mdl.get("env") == model_presets.NEW_ENV:
        kernel_tools(say, mdl)
    if mdl:
        say("INFO", f"model: {mdl['preset'] or '(no preset)'} = {mdl['hf_id']}, {mdl['tp']} GPU(s)"
                    + (f" on {mdl['nodes']} nodes" if mdl["nodes"] > 1 else "")
                    + f", thinking {'on' if mdl['thinking_on'] else 'off'}, max_model_len {mdl['max_model_len']:,}")
        if mdl["nodes"] > 1:
            say("INFO", f"a job on {mdl['nodes']} nodes: run_on_quest.py starts this script on each; the first decides "
                        f"the papers, the others lend their GPUs (vLLM's multiprocessing backend, no Ray)")
        try:
            native, _ = model_context(mdl["hf_id"], mdl.get("revision"))
            say("OK", f"{mdl['hf_id']}: config.json read (native context {native:,} tokens)"
                + (f"; files pinned to commit {mdl['revision'][:12]}" if mdl.get("revision") else ""))
            if mdl["native_context"] and native and native != mdl["native_context"]:
                say("WARN", f"its config.json says {native:,} tokens; the preset says {mdl['native_context']:,}")
        except Exception as e:                 # noqa: BLE001
            say("FAIL", f"cannot read {mdl['hf_id']}'s config.json (huggingface.co or the cache): "
                        f"{type(e).__name__}: {str(e)[:200]}")
        folder = hub_folder(mdl["hf_id"])
        want = mdl.get("disk_gb") or 0
        pinned = mdl.get("revision")
        rev = model_revision(mdl["hf_id"], pinned)
        from run_on_quest import snapshot_files    # the check run_on_quest.py makes before a big model's job
        got, missing, snap = snapshot_files(folder, pinned)   # a pinned commit: only its own files count
        if not missing:
            say("OK", f"the model's files are downloaded ({got:.0f} GB in {snap}"
                + (f"; commit {(pinned or rev)[:12]}" if pinned or rev else "") + ")"
                + (f"; its preset says ~{want} GB" if want and got < 0.9 * want else ""))
            if not pinned and rev and rev != snap.name:
                say("INFO", f"the repo's main is now commit {rev[:12]}, newer than these files ({snap.name[:12]}): "
                            f"the next GPU run uses {rev[:12]} (it fetches the files that changed)")
        elif mdl["nodes"] > 1 or want >= 200:
            gone = (missing[0] if missing[0].startswith("all of them") else
                    f"{len(missing)} file(s) missing in {snap}: {', '.join(missing[:3])}"
                    + (", ..." if len(missing) > 3 else ""))
            say("WARN", f"the model is {'partly' if got >= 1 else 'not yet'} downloaded ({gone}; {got:.0f} of "
                        f"~{want or '?'} GB; commit {(pinned or '?')[:12]}). Its GPU jobs do not download it "
                        f"(run_on_quest.py does not start them without the files): download it first: "
                        + download_hint(mdl))
        else:
            say("INFO", f"the model is {'partly' if got >= 1 else 'not yet'} downloaded ({got:.0f} of ~{want or '?'} GB in "
                        f"{folder.parent}). The first GPU run downloads it; or download it now on the login node: "
                        + download_hint(mdl))
    print(f"[PREFLIGHT] {'FAILED: ' + str(len(fails)) + ' problem(s)' if fails else 'PASSED'}")
    return 1 if fails else 0


GPU_TEST = r"""
import sys, time
import torch
print("TORCH", torch.__version__, "CUDA", torch.version.cuda, "cuDNN", torch.backends.cudnn.version())
try:
    print("NCCL", ".".join(str(x) for x in torch.cuda.nccl.version()))
except Exception as e:
    print("NCCL ?", type(e).__name__)
if not torch.cuda.is_available():
    print("FAIL torch sees no CUDA GPU")
    sys.exit(1)
bad = 0
for i in range(torch.cuda.device_count()):
    try:
        t0 = time.time()
        x = torch.randn(4096, 4096, device="cuda:%d" % i, dtype=torch.bfloat16)
        y = x @ x
        torch.cuda.synchronize(i)
        ok = bool(torch.isfinite(y).all())
        free, total = torch.cuda.mem_get_info(i)
        cc = ".".join(str(v) for v in torch.cuda.get_device_capability(i))
        print("GPU cuda:%d %s (compute capability %s): bf16 matmul %s in %.2fs; %.0f of %.0f GB free"
              % (i, torch.cuda.get_device_name(i), cc, "OK" if ok else "NOT FINITE", time.time() - t0,
                 free / 1e9, total / 1e9))
        bad += 0 if ok else 1
    except Exception as e:
        print("FAIL cuda:%d %s: %s" % (i, type(e).__name__, str(e)[:300]))
        bad += 1
sys.exit(1 if bad else 0)
"""


def gpu_report(tp, where=""):
    """--smoke, before the model loads: nvidia-smi, torch on every GPU of this node (a bf16 matrix product each, in a
    separate python that exits, so it holds no GPU memory vLLM needs) and the versions of the packages that must
    work together. tp = the GPUs this node must have; where = which node of a job on several nodes. Stops with FATAL
    if a GPU does not work."""
    import subprocess
    from importlib.metadata import PackageNotFoundError, version as pkg_version
    print("=" * 78 + "\nSMOKE TEST, part 1: the GPUs and the packages of this "
          + (f"job's {where}" if where else "job") + "\n" + "=" * 78)
    try:
        p = subprocess.run(["nvidia-smi", "--query-gpu=index,name,driver_version,memory.total",
                            "--format=csv,noheader"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        for line in p.stdout.strip().splitlines():
            print(f"[GPU] nvidia-smi: {line.strip()}")
        if tp > 1:                             # how the GPUs of this node are linked (NV# = NVLink)
            p = subprocess.run(["nvidia-smi", "topo", "-m"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               universal_newlines=True, timeout=120)
            for line in p.stdout.rstrip().splitlines()[:12]:
                print(f"[GPU] topo: {line.rstrip()}")
    except Exception as e:                     # noqa: BLE001
        print(f"[WARN] nvidia-smi did not run ({type(e).__name__}: {str(e)[:200]})")
    p = subprocess.run([sys.executable, "-c", GPU_TEST], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       universal_newlines=True, timeout=900)
    lines = p.stdout.strip().splitlines()
    for line in lines:
        print(f"[GPU] {line}")
    names = []
    for name in ("vllm", "torch", "transformers", "tokenizers", "huggingface_hub", "flashinfer-python", "triton",
                 "xgrammar", "tiktoken", "numpy", "scikit-learn", "statsmodels"):
        try:
            names.append(f"{name} {pkg_version(name)}")
        except PackageNotFoundError:
            pass
    print("[GPU] packages: " + ", ".join(names))
    n = sum(1 for line in lines if line.startswith("GPU cuda:"))
    if p.returncode or n < tp:
        sys.exit(f"[FATAL] SMOKE TEST FAILED before the model{' (' + where + ')' if where else ''}: "
                 + (f"{n} working GPU(s), the run needs {tp}" + (" here" if where else "")
                    if n < tp and not p.returncode else
                    "a GPU or torch does not work in this job (the [GPU] lines above)")
                 + ". Nothing was decided.")
    print(f"[GPU] {n} GPU(s) work with this env's torch" + (f" ({where})" if where else "")
          + ". Part 2: the model (vLLM) on a few papers")


def smoke_pick(targets, phase):
    """--smoke: a few papers that take every path of a real run. Phase 1: the first paper (in the run's shuffled
    order) of each folder -- relevant, not relevant, seed_special; Phase 5 the same, of its two folders; Phase 6 the
    same, of its three (relevant, not relevant, data_phase_two). Phases 3 and 4: the first two. In all, also the
    paper with the longest text (the longest prompt)."""
    picked, folders = [], set()
    if phase in (1, 5, 6):
        for t in targets:
            if t["pdf"].parent not in folders:
                folders.add(t["pdf"].parent)
                picked.append(t)
    else:
        picked = list(targets[:2])
    if targets:
        longest = max(targets, key=lambda t: len(t["text"]))
        if all(t is not longest for t in picked):
            picked.append(longest)
    return picked


def _median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else 0


def smoke_report(details, tests, test_seconds, engine_seconds, concurrency, phase, mdl, run_dir, choice_mode="",
                 smoke_for="", deep_gemm=None):
    """The end of a smoke run: what worked, how long it took, a rough time for the real runs. True if it passed.
    FAILED: a paper without a valid answer, the constrained two-phrase step not giving one of the two phrases, or
    (thinking on) no paper of a test answered in its thinking. PASSED WITH WARNINGS: some papers needed the fallback
    or used all the room for thinking, or one test thinks far less than the other, or DeepGEMM did not load
    (deep_gemm: Engine.deep_gemm)."""
    print("=" * 78 + "\nSMOKE TEST\n" + "=" * 78)
    nodes = int(mdl.get("nodes") or 1)
    pp = int(mdl["engine"].get("pipeline_parallel_size") or 1)
    layout = (f"tensor parallel {mdl['tp'] // pp}" + (f" x pipeline parallel {pp}" if pp > 1 else "")
              if mdl["tp"] > 1 else "one GPU")
    print(f"model {mdl['hf_id']} on {mdl['tp']} GPU(s)" + (f" on {nodes} nodes" if nodes > 1 else "")
          + f" ({layout}): the engine started in {engine_seconds / 60:.1f} min (the first time: with the download)")
    thinking, room = mdl["thinking_on"], mdl["think_max_tokens"]
    # the quick GPU check (run_on_quest.py --smoke) gives the thinking little room: papers decided by the fallback are
    # expected then, and its times say nothing about the real runs
    limited = room < (mdl.get("preset_think_max_tokens") or room)
    if limited:
        print(f"quick GPU check: the thinking had {room:,} tokens of room (real runs: "
              f"{mdl['preset_think_max_tokens']:,}), so papers decided by the fallback are expected here")
    problems, warns, median_out = [], [], {}
    for test in tests:                    # tests: the run's arm_labels (a test, or a test with a prompt version)
        dt = [d for d in details if arm_of(d) == test]
        hows = {}
        for d in dt:
            hows[d["how"]] = hows.get(d["how"], 0) + 1
        bad = [d["paper number"] for d in dt if d["machine-output"] not in ANSWERS]
        if bad:
            problems.append(f"{test}: no valid answer for {', '.join(bad)}")
        out = [int(d["out_tokens_1"] or 0) for d in dt]
        chars = [int(d["thinking_chars"] or 0) for d in dt]
        full = [d["paper number"] for d in dt if d.get("finish_1") == "length"]
        fallback = [d["paper number"] for d in dt if d["how"] != "thinking"]
        median_out[test] = _median(out)
        secs = test_seconds.get(test, 0.0)
        print(f"{test:9}: {len(dt)} papers, {len(dt) - len(bad)} valid answers ("
              + ", ".join(f"{k}: {v}" for k, v in sorted(hows.items(), key=lambda kv: str(kv[0])))
              + f"); prompts up to {max(int(d['prompt_tokens'] or 0) for d in dt):,} tokens; {secs / 60:.1f} min "
              f"for the {len(dt)} chats at once")
        if thinking:
            print(f"           thinking + answer: median {_median(out):,} tokens, up to {max(out) if out else 0:,} "
                  f"(room {room:,}); thinking: median {_median(chars):,} characters")
            if mdl.get("think_more"):
                forced = [int(d.get("think_forced") or 0) for d in dt]
                print(f"           think-more {mdl['think_more']:,}: '{THINK_MORE_NUDGE}' added median "
                      f"{_median(forced)} time(s) per paper, up to {max(forced) if forced else 0} (at most "
                      f"{THINK_MORE_MAX_FORCED})")
            if limited:
                if fallback:
                    print(f"           {len(fallback)} of {len(dt)} papers were decided by the fallback after their "
                          f"thinking ran out of the {room:,} tokens (expected in the quick GPU check)")
            elif dt and len(fallback) == len(dt):
                problems.append(f"{test}: no paper was answered in its thinking (all {len(dt)} needed the fallback: "
                                f"{', '.join(fallback)})")
            elif fallback:
                warns.append(f"{test}: {len(fallback)} of {len(dt)} papers needed the fallback answer after their "
                             f"thinking ({', '.join(fallback)})")
            if full and not limited:
                warns.append(f"{test}: {len(full)} of {len(dt)} papers used all {room:,} tokens of room for thinking "
                             f"({', '.join(full)}); real runs would decide such papers by the fallback")
        checks = [d for d in dt if d.get("check_answer")]
        bad_checks = [d["paper number"] for d in checks if d["check_answer"] not in ANSWERS]
        if bad_checks:
            problems.append(f"{test}: the constrained two-phrase step gave no valid phrase for {', '.join(bad_checks)}")
        elif checks:
            same = sum(1 for d in checks if d["check_answer"] == d["machine-output"])
            print(f"           constrained two-phrase step ({choice_mode or 'as detected'}), run as a check after the "
                  f"thinking: {len(checks)} of {len(checks)} valid; it agrees with the thinking's answer for "
                  f"{same} of {len(checks)}")
        if secs and not limited:
            rounds = {"Phase 1 (42 papers)": math.ceil(42 / concurrency),
                      "a Phase 3 batch (1,090 papers)": math.ceil(1090 / concurrency),
                      "Phase 4 (5,450 papers)": math.ceil(5450 / concurrency)}
            print("           rough time for this test with " + str(concurrency) + " chats at once: "
                  + "; ".join(f"{k} ~{r * secs / 60:.0f} min" if r * secs < 5400 else f"{k} ~{r * secs / 3600:.1f} h"
                              for k, r in rounds.items())
                  + " (rough: can be off by 2x either way; the Phase 1 log's ~s/paper, at full concurrency, is the "
                    "better guide)")
    if thinking and len(median_out) == 2 and not limited:
        (ta, oa), (tb, ob) = median_out.items()
        if min(oa, ob) * 4 < max(oa, ob):
            warns.append(f"{ta} and {tb} think very differently (median {oa:,} vs {ob:,} tokens of thinking + "
                         f"answer): compare their thinking in raw_outputs.jsonl before the real runs")
    cut = [d["paper number"] for d in details if str(d.get("paper_text_cut", "0")) not in ("0", "", "None")]
    if cut:
        print(f"papers whose text was cut to fit: {', '.join(sorted(set(cut)))}")
    if deep_gemm and not deep_gemm[0]:
        warns.append(f"DeepGEMM does not load on this GPU node ({deep_gemm[1]}): vLLM ran without it here, but "
                     f"{smoke_for or mdl['preset'] or mdl['hf_id']}'s kernels need it (README_relevance.md, "
                     f"'Quick start: the new models', step 5; send this log)")
    print(f"outputs: {run_dir}")
    for w in warns:
        print(f"[WARN] {w}")
    if problems:
        print("SMOKE TEST FAILED: " + "; ".join(problems) + "\n(read raw_outputs.jsonl in the run folder)")
        return False
    target = smoke_for or mdl["preset"] or mdl["hf_id"]
    stand_in = bool(smoke_for and smoke_for != mdl["preset"])
    # a model on several nodes waits long for them: its next jobs go to the queue (--sbatch)
    queue = " --sbatch" if int((model_presets.find(target)[1] or mdl).get("nodes") or 1) > 1 else ""
    if stand_in:
        print(f"this checked the GPUs, CUDA and the packages of the env of {smoke_for} with "
              f"{mdl['preset'] or mdl['hf_id']} (a smaller model in the same env, {layout})"
              + (f", and a job on {nodes} nodes: both start, find each other and run one model together"
                 if nodes > 1 else "")
              + f". {smoke_for} itself is not loaded here: python3 run_on_quest.py --smoke --full --model {smoke_for}"
                f"{queue} loads it on its own GPUs and decides the same few papers")
    print(("SMOKE TEST PASSED WITH WARNINGS (see [WARN] above)" if warns else "SMOKE TEST PASSED")
          + (f". Next: python3 run_on_quest.py --smoke --full --model {smoke_for}{queue}" if stand_in else
             ". Next: python3 run_on_quest.py --phase " + str(phase)
             + (f" --model {target}" if target else "") + queue + " --note \"...\""))
    return True


def _run_files(path):
    """(results.csv, its rows, details rows or None, run_config or {}) for a results.csv or a run folder."""
    path = Path(path).resolve()
    if path.is_dir():
        path = path / "results.csv"
    if not path.exists():
        sys.exit(f"[FATAL] --evaluate: {path} does not exist")
    run_dir = path.parent
    details, cfg = None, {}
    if (run_dir / "details.csv").exists():
        with open(run_dir / "details.csv", newline="", encoding="utf-8") as f:
            details = list(csv.DictReader(f))
    if (run_dir / "run_config.json").exists():
        cfg = json.loads((run_dir / "run_config.json").read_text(encoding="utf-8"))
    return path, read_results(path), details, cfg


def evaluate_only(paths, runs_dir):
    """Metrics again for a results.csv or run folder (e.g. after you corrected a ground-truth value). Writes a NEW
    file next to it, metrics_reevaluated_<time>.txt; the run's own metrics.txt is kept as it was.
    Several runs (e.g. Phase 3 batch 1 and batch 2): their papers together, as one result, in a new folder
    relevance_runs/combined/<...>/ (results.csv, details.csv, metrics.txt, sources.txt). The runs must have the
    same phase, version, model, tests and settings, and no paper may be in two of them."""
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if len(paths) == 1:
        path, rows, details, cfg = _run_files(paths[0])
        note, title = cfg.get("note", ""), f"METRICS for {path}"
        if cfg:
            title = (f"PHASE {cfg.get('phase', '?')} -- run {cfg.get('run_id', path.parent.name)} -- metrics "
                     f"recomputed from {path.name}")
        sets = list(dict.fromkeys(r.get("set") or "" for r in rows))
        if sets == [""]:
            txt = metrics_text(rows, title, details)[0]
        else:                                    # Phase 6: each set on its own
            txt = "\n\n".join(metrics_text([r for r in rows if (r.get("set") or "") == s], f"{title} -- the {s} set",
                                            [d for d in details if (d.get("set") or "") == s] if details else None)[0]
                               for s in sets)
        txt += f"\nnote: {note}\n" if note else ""
        print(txt)
        out = path.parent / f"metrics_reevaluated_{stamp}.txt"
        out.write_text(txt + "\n", encoding="utf-8")
        print(f"[SAVED] {out}  (metrics.txt of the run is unchanged)")
        return
    runs = [_run_files(p) for p in paths]
    if any(str(r[3].get("phase")) == "6" or "set" in (r[1][0] if r[1] else {}) for r in runs):
        sys.exit("[FATAL] --evaluate: Phase 6 runs are not put together here; calibration_report.py lists them all")
    problems = []
    for what, get in (("version and model", lambda r: sorted({(x["version-model-build-number"], x["ML-model-used"])
                                                                for x in r[1]})),
                      ("tests", lambda r: sorted({arm_of(x) for x in r[1]})),
                      ("phase", lambda r: r[3].get("phase", "?")),
                      ("settings (fingerprints)", lambda r: r[3].get("test_fingerprints", "?"))):
        seen = [get(r) for r in runs]
        if any(s != seen[0] for s in seen):
            problems.append(f"they differ in {what}: " + "; ".join(f"{r[0].parent.name}: {s}"
                                                                    for r, s in zip(runs, seen)))
    where = {}
    for r in runs:
        for x in r[1]:
            where.setdefault((arm_of(x), x["paper number"]), []).append(r[0].parent.name)
    twice = sorted({k[1] for k, v in where.items() if len(v) > 1}, key=_num_key)
    if twice:
        problems.append(f"{len(twice)} paper(s) are in more than one of these runs: {', '.join(twice[:20])}")
    if problems:
        sys.exit("[FATAL] --evaluate: these runs cannot be put together: " + " | ".join(problems))
    rows = [x for r in runs for x in r[1]]
    details = [x for r in runs for x in r[2]] if all(r[2] for r in runs) else None
    ids = [r[3].get("run_id", r[0].parent.name) for r in runs]
    batches = sorted({b for r in runs for b in (r[3].get("batches") or [])}, key=_num_key)
    phase = runs[0][3].get("phase", "?")
    version = rows[0]["version-model-build-number"] if rows else "?"
    out_dir = runs_dir / "combined" / f"p{phase}_{safe_name(version)}_{len(runs)}runs_{stamp}"
    out_dir.mkdir(parents=True)
    _write_csv(out_dir / "results.csv", rows, RESULT_COLUMNS)
    if details:
        cols = list(dict.fromkeys(k for d in details for k in d))
        _write_csv(out_dir / "details.csv", details, cols)
    title = (f"PHASE {phase} -- {len(runs)} runs together" + (f" (Phase 2 batches {', '.join(batches)})" if batches
                                                               else "") + f": {', '.join(ids)}")
    txt = metrics_text(rows, title, details)[0]
    print(txt)
    (out_dir / "metrics.txt").write_text(txt + "\n", encoding="utf-8")
    (out_dir / "sources.txt").write_text("\n".join(str(r[0]) for r in runs) + "\n", encoding="utf-8")
    print(f"[SAVED] {out_dir}/: results.csv ({len(rows)} rows), metrics.txt, sources.txt (the runs are unchanged)")


def main():
    a = parse_args()
    if a.list_models:
        print(model_presets.table())
        return
    if a.evaluate:
        metric_packages()
        return evaluate_only(a.evaluate, Path(a.runs_dir).resolve())
    if a.preflight:
        sys.exit(preflight(a))
    if not a.dry_run:
        print(f"[METRICS] {metric_packages()[-1]}")          # stops here if scikit-learn / statsmodels are missing

    recall_dir = Path(a.recall_dir).resolve()
    runs_dir = Path(a.runs_dir).resolve()
    old = None                                           # the run to resume (checked below, before anything runs)
    if a.resume:
        run_dir = Path(a.resume).resolve()
        if not (run_dir / "run_config.json").exists():
            sys.exit(f"[FATAL] --resume: no run_config.json in {run_dir}")
        old = json.loads((run_dir / "run_config.json").read_text(encoding="utf-8"))
    mdl = resolve_model(a, old)
    rank = node_rank()
    if rank > 0:                               # node 1, 2, ... of a job on several nodes: GPU workers only
        return run_worker(a, rank, mdl, runs_dir)
    nodes = mdl["nodes"]
    handoff = None
    if nodes > 1 and not (a.mock or a.dry_run):
        try:
            tasks = int(os.environ.get("SLURM_STEP_NUM_TASKS") or os.environ.get("SLURM_NTASKS") or 0)
        except ValueError:
            tasks = 0
        if tasks < nodes:
            sys.exit(f"[FATAL] {mdl['preset'] or mdl['hf_id']} runs on {nodes} nodes, and this job step has "
                     f"{tasks or 'no SLURM'} task(s): start it with run_on_quest.py (one task per node)")
        handoff = multinode_handoff(runs_dir, a.smoke)   # also tells the other nodes when this one stops
    thinking = mdl["thinking_on"]
    if a.test:
        tests = TESTS if a.test == "both" else [a.test]
    else:
        tests = list(old.get("tests") or TESTS) if old else TESTS          # a resumed run: its own tests
    # the prompt versions (PROMPTS): --prompt, else the resumed run's own, else v1. One test with one version is an
    # "arm" (arm_label): "zero-shot", "few-shot" for v1 (as in every run before), "zero-shot (v2)", ... for the others
    if a.prompt:
        prompt_versions = parse_prompts(a.prompt)
    else:
        prompt_versions = list(old.get("prompts") or [PROMPT_DEFAULT]) if old else [PROMPT_DEFAULT]
    arms = [arm_label(pv, t) for pv in prompt_versions for t in tests]
    think_more = mdl["think_more"]                       # THINK MORE (0 = off): a model of its own
    model_label = ("MOCK-random (pipeline test only, not a model)" if a.mock else
                   mdl["hf_id"] + (f" [think-more {think_more}]" if think_more else ""))
    print(f"[MODEL] {mdl['preset'] or '(no preset)'} = {mdl['hf_id']}: thinking {'on' if thinking else 'off'}, "
          f"max_model_len {mdl['max_model_len']:,}, room for the thinking + answer {mdl['think_max_tokens']:,}, "
          f"{mdl['tp']} GPU(s)" + (f" on {nodes} nodes ({mdl['tp'] // nodes} each)" if nodes > 1 else "")
          + (f"; THINK MORE: at least {think_more:,} tokens of thinking ('{THINK_MORE_NUDGE}' at most "
             f"{THINK_MORE_MAX_FORCED} times), so this is the model '{model_label}'" if think_more else "")
          + ("   [MOCK: the model is not loaded]" if a.mock else ""))
    stamp = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if os.path.isdir(HF_CACHE_ON_QUEST):                 # the model cache your mtd7.py uses (same two settings)
        os.environ.setdefault("HF_HOME", HF_CACHE_ON_QUEST)
        os.environ.setdefault("TRANSFORMERS_CACHE", HF_CACHE_ON_QUEST)

    # ---- papers and text -----------------------------------------------------------------------
    examples = collect_examples(recall_dir)
    targets = collect_targets(a.phase, recall_dir, a.papers_dir or None)
    wanted = a.batch.strip().lower()
    if not wanted and old:                                                            # the resumed run's own batches
        wanted = ",".join(old.get("batches") or []) or "all"
    batch_of, batches = {}, []
    p6 = a.phase == 6 and not a.papers_dir             # Phase 6: the calibration set, then the 1,090
    if p6:
        if a.batch.strip():
            sys.exit("[FATAL] --batch: Phase 6 always decides the 1,090 (Phase 2 batch 1); leave --batch out")
        cal = [t for t in targets if t["set"] == PHASE6_SETS[0]]
        p2 = [t for t in targets if t["set"] == PHASE6_SETS[1]]
        check_phase3_folder(p2)
        batch_of = phase2_batch_of()
        p2, batches = select_batches(p2, PHASE6_BATCH, batch_of)
        both = sorted({t["paper"] for t in cal} & {t["paper"] for t in p2}, key=_num_key)
        if both:
            sys.exit(f"[FATAL] paper number(s) in both sets (the calibration set and the 1,090): {both}")
        targets = cal + p2
    elif a.phase in PHASE_BATCHES and not a.papers_dir:
        check_phase3_folder(targets)
        batch_of = phase2_batch_of()
        if not old:                                    # a resumed run keeps its own batches (checked below)
            wanted = phase_batches(a.phase, wanted)
        targets, batches = select_batches(targets, wanted or "all", batch_of)
    elif wanted and wanted != "all":
        sys.exit("[FATAL] --batch picks Phase 2 papers: use it with --phase 3 or 4 (not with --phase 1, 5 or "
                 "--papers-dir)")
    if a.limit:
        targets = ([t for s in PHASE6_SETS for t in [x for x in targets if x["set"] == s][:a.limit]] if p6
                   else targets[:a.limit])
    print(f"[PAPERS] {len(examples)} few-shot examples; {len(targets)} papers to decide (phase {a.phase}"
          + (": " + " + ".join(f"{sum(1 for t in targets if t['set'] == s)} {s}" for s in PHASE6_SETS)
             + ", in this order" if p6 else "") + "); "
          f"tests: {', '.join(tests)}" + ("" if prompt_versions == [PROMPT_DEFAULT] else
                                          f"; prompt versions: {', '.join(prompt_versions)} (each paper with each)"))
    t0 = time.time()
    load_texts(examples + targets, Path(a.text_cache))
    print(f"[TEXT] {len(examples) + len(targets)} texts from {a.text_cache} in {time.time() - t0:.0f}s")
    ex_ids = {e["paper"] for e in examples}
    ex_sha = {e["sha256"] for e in examples}
    if a.phase in (1, 5) and not a.papers_dir:   # seed numbering (Phase 5: the same), so by number and by content
        overlap = [t["paper"] for t in targets if t["paper"] in ex_ids or t["sha256"] in ex_sha]
    elif p6:          # the calibration set as Phase 5, the 1,090 as Phase 3; a few-shot example may be in the
        # calibration set for the zero-shot test only (calibration_test.csv, column tests)
        overlap = [t["paper"] for t in targets if (t["sha256"] in ex_sha or (t["set"] == PHASE6_SETS[0]
                                                                            and t["paper"] in ex_ids))
                   and t.get("only") != "zero-shot"]
    else:                                      # Phases 3, 4: culling ids; examples 2, 3, 10 are seed-list numbers
        overlap = [t["paper"] for t in targets if t["sha256"] in ex_sha]
    if overlap:
        sys.exit(f"[FATAL] these papers are also few-shot examples: {overlap}")
    for e in examples:
        if not e["readability"]["readable"]:
            print(f"[WARN] few-shot example {e['paper']}: {e['readability']['reasons']}")
    unread = [t for t in targets if not t["readability"]["readable"]]
    if unread:
        print(f"[WARN] {len(unread)} PDF(s) fail the strict readability check (still decided): "
              + ", ".join(f"{t['paper']} ({t['readability']['reasons'][:80]})" for t in unread[:20]))

    if a.smoke:
        targets = smoke_pick(targets, a.phase)
        print(f"[SMOKE] {len(targets)} papers: "
              + ", ".join(f"{t['paper']} ({t['pdf'].parent.name}, {len(t['text']):,} characters)" for t in targets))

    only_of = {t["paper"]: t.get("only", "") for t in targets}     # Phase 6: "zero-shot" = that test only, else ""

    def wanted_pair(arm, n):                 # does this arm decide paper n? (always, except for one-test papers)
        return not only_of.get(n) or only_of[n] == arm_parts(arm)[1]

    ex_msgs = example_messages(examples)
    common = {"model": mdl["hf_id"], "thinking": thinking, "think_max_tokens": mdl["think_max_tokens"],
              "sampling": mdl["sampling"], "seed": SEED, "max_model_len": mdl["max_model_len"],
              "long_context": mdl["long_context"], "user_template": USER_TEMPLATE, "cut_mark": CUT_MARK,
              "extractor": pdf_text.EXTRACTOR_VERSION}
    # model settings that came with model_presets.py. Each is recorded only when it differs from what every run before
    # it used, so the fingerprints of those runs stay the same (--resume still accepts them).
    for k, now, v1 in (("chat_template_kwargs", mdl["chat_kwargs"], {"enable_thinking": thinking}),
                       ("output_format", mdl["output"], "think_tags"),
                       ("yarn_from", mdl["yarn_from"], 32768),
                       ("engine_extra", mdl["engine"], {}),
                       # added with the Qwen4 / DeepSeek presets (none of them is set for the older presets)
                       ("model_files_commit", mdl.get("revision"), None),
                       ("prompt_as_token_ids", bool(mdl.get("prompt_ids")), False)):
        if now != v1:
            common[k] = now
    if think_more:            # THINK MORE (2026-12-10): recorded only when on, so the fingerprints of the others stay
        common["think_more"] = {"min_thinking_tokens": think_more, "max_forced": THINK_MORE_MAX_FORCED,
                                "nudge": THINK_MORE_NUDGE}
    base_cfg = {"zero-shot": dict(common, test="zero-shot", system_prompt=SYSTEM_PROMPTS["zero-shot"]),
                "few-shot": dict(common, test="few-shot", system_prompt=SYSTEM_PROMPTS["few-shot"],
                                 example_notes=EXAMPLE_NOTES, example_chars=EXAMPLE_CHARS,
                                 example_first_page=EXAMPLE_FIRST_PAGE, example_order_seed=EXAMPLE_ORDER_SEED,
                                 examples=[(e["paper"], e["label"], e["sha256"]) for e in examples],
                                 # the few-shot text exactly as the model reads it
                                 examples_text_sha256=hashlib.sha256(json.dumps(ex_msgs, ensure_ascii=False)
                                                                     .encode()).hexdigest()[:16])}
    # per arm: v1 = the test's settings as they always were (the same fingerprints); another prompt version = the
    # same + its version and its system prompt
    test_cfg = {arm_label(pv, t): base_cfg[t] if pv == PROMPT_DEFAULT else
                dict(base_cfg[t], prompt_version=pv, system_prompt=PROMPTS[pv][t])
                for pv in prompt_versions for t in tests}
    test_fp = {t: fingerprint(test_cfg[t]) for t in arms}
    fp = fingerprint({t: test_cfg[t] for t in arms})
    texts_sha = hashlib.sha256("".join(t["sha256"] for t in sorted(targets, key=lambda t: _num_key(t["paper"])))
                               .encode()).hexdigest()[:16]
    code = code_sha256()

    if a.dry_run:
        out = runs_dir / "dry_run"
        out.mkdir(parents=True, exist_ok=True)
        # with the model's own tokenizer and chat template (a few MB from huggingface.co, no GPU) the prompt sizes are
        # exact and the prompt files show the chat exactly as the model reads it; without it, ~characters / 4
        tok, from_vllm = template_tokenizer(mdl)
        strict = [] if tok else ["the model's own tokenizer and chat template could not be loaded here"]
        mode = mdl["engine"].get("tokenizer_mode")
        if tok and mode and not from_vllm and installed_vllm():
            # this env has vLLM, but its tokenizer for this model (the one the job builds the prompts with) could not
            # be built: the job would meet the same error, after waiting for its GPUs
            strict.append(f"vLLM's {mode} tokenizer (the job's) could not be built here, so its chat encoder was not "
                          f"checked")
        if tok:
            probe = build_messages(tests[0], ex_msgs, "(the paper)")

            def show(kw):
                return tok.apply_chat_template(probe, tokenize=False, add_generation_prompt=True, **kw)
            print(f"[DRY RUN] the chat template ends the prompt with {show(mdl['chat_kwargs'])[-48:]!r}")
            if mdl["thinking"] == "switch" and show(mdl["chat_on"]) == show(mdl["chat_off"]):
                print("[WARN] the chat template gives the same prompt with thinking on and off: chat_on / chat_off "
                      "of this preset do not switch this model's thinking")
                strict.append("thinking on and off give the same prompt")
        if tok and from_vllm:
            # the job builds the prompts with vLLM's encoder (a port of the model's own encoding code); the model's
            # Jinja template is a second implementation of the same format: they must agree on these chats
            diffs = encoder_vs_template(tok, mdl, [(arm, build_messages(arm_parts(arm)[1], ex_msgs,
                                                                        targets[0]["text"], arm_parts(arm)[0]))
                                                   for arm in arms])
            if diffs:
                print("[DRY RUN] PROBLEM: vLLM's encoder and the model's Jinja chat template write different prompts: "
                      + "; ".join(diffs[:4]))
                strict.append("vLLM's encoder and the model's chat template disagree")
            elif diffs is not None:
                print(f"[DRY RUN] vLLM's encoder and the model's Jinja chat template write the same prompt text "
                      f"({', '.join(arms)}; thinking on and off; paper {targets[0]['paper']})")
        if think_more:
            ends = tok("</think>", add_special_tokens=False)["input_ids"] if tok else None
            if ends is None:
                print(f"[DRY RUN] think-more {think_more:,}: the end of the thinking ('</think>') is not checked here "
                      f"(no tokenizer)")
            elif len(ends) == 1:
                print(f"[DRY RUN] think-more {think_more:,}: '</think>' is one token ({ends[0]}), so the end of the "
                      f"thinking can be found and taken away; '{THINK_MORE_NUDGE}' is "
                      f"{len(tok(nudge_text('x'), add_special_tokens=False)['input_ids'])} token(s) with its line break")
            else:
                print(f"[DRY RUN] PROBLEM: think-more needs '</think>' to be one token; this tokenizer writes it with "
                      f"{len(ends)} ({list(ends)}): the job would stop")
                strict.append("think-more: '</think>' is not one token")
        room = mdl["think_max_tokens"] if thinking else 64
        native = mdl["native_context"]
        if not native:                         # a model without a preset: its config.json, if it can be read here
            try:
                native = model_context(mdl["hf_id"], mdl.get("revision"))[0] or None
            except Exception as e:             # noqa: BLE001
                print(f"[DRY RUN] cannot read {mdl['hf_id']}'s config.json here ({type(e).__name__}); the sizes "
                      f"below take all of max_model_len {mdl['max_model_len']:,} as usable")
        max_len, why = planned_max_len(mdl, native)
        if why:
            print(f"[DRY RUN] {why}: max_model_len {mdl['max_model_len']:,} -> {max_len:,}")
        limit = max_len - room - 16
        rows = []
        ids_bad = []                           # prompt_ids presets: prompts whose ids differ from the model's encoder
        for arm in arms:
            pv, test = arm_parts(arm)
            msgs = build_messages(test, ex_msgs, targets[0]["text"], pv)
            (out / f"prompt_example_{arm_file(arm)}.txt").write_text(
                tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **mdl["chat_kwargs"])
                if tok else plain_render(msgs), encoding="utf-8")
            fixed = sum(len(m["content"]) for m in build_messages(test, ex_msgs, "", pv))
            fixed_tokens = (len(tok(tok.apply_chat_template(build_messages(test, ex_msgs, "", pv), tokenize=False,
                                                           add_generation_prompt=True, **mdl["chat_kwargs"]),
                                    add_special_tokens=False)["input_ids"]) if tok else fixed // 4)
            if fixed_tokens >= limit:
                print(f"[DRY RUN] PROBLEM: the {arm} prompt without any paper is already {fixed_tokens:,} tokens, "
                      f"more than the {limit:,} there is room for: the real run would stop (FATAL). Shorten the "
                      f"examples (EXAMPLE_CHARS) or raise --max-model-len.")
                strict.append(f"the {arm} prompt does not fit even without a paper")
            for t in targets:
                n = fixed + len(t["text"])
                r = t["readability"]
                row = {"test": arm, "paper number": t["paper"], "text_chars": len(t["text"]), "prompt_chars": n,
                       "prompt_tokens": n // 4, "exact": False}
                if tok:
                    msgs = build_messages(test, ex_msgs, t["text"], pv)
                    prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True,
                                                     **mdl["chat_kwargs"])
                    ids = tok(prompt, add_special_tokens=False)["input_ids"]
                    row.update(prompt_tokens=len(ids), exact=True)
                    if mdl.get("prompt_ids"):
                        # what vLLM gets: the token ids of the model's own chat encoder
                        own = token_id_list(tok.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                                                    **mdl["chat_kwargs"]))
                        diff = ids_difference(own, list(ids))
                        row.update(prompt_tokens=len(own), ids_match=not diff)
                        if diff:
                            ids_bad.append(f"{arm} {t['paper']}: {diff}")
                row.update({"fits_whole": row["prompt_tokens"] <= limit, "pages": r["pages"], "words": r["words"],
                            "readable": r["readable"], "reasons": r["reasons"],
                            "hidden_text_pages": " ".join(str(p) for p in t["hidden_text_pages"])})
                rows.append(row)
            sizes = [r["prompt_tokens"] for r in rows if r["test"] == arm]
            cut = sum(1 for r in rows if r["test"] == arm and not r["fits_whole"])
            print(f"[DRY RUN] {arm}: prompts {'' if tok else '~'}{min(sizes):,}-{max(sizes):,} tokens (median "
                  f"{'' if tok else '~'}{sorted(sizes)[len(sizes) // 2]:,}; + up to {room:,} for the "
                  f"{'thinking + ' if thinking else ''}answer; max_model_len {max_len:,}): "
                  f"{cut} paper(s) would lose the end of their text")
        if tok and mdl.get("prompt_ids"):
            # vLLM gets the encoder's ids either way; a difference only means the text holds something that looks like
            # a chat token (e.g. '<think>'), which the encoder gives the model as plain text
            if ids_bad:
                print(f"[DRY RUN] {len(ids_bad)} prompt(s) hold text that looks like a chat token: the model's own "
                      f"chat encoder writes it as plain text, and those ids are what vLLM gets: " + "; ".join(ids_bad[:5]))
            elif from_vllm or not mode:
                print(f"[DRY RUN] all {len(rows)} prompts: their text gives exactly the token ids of the model's own "
                      f"chat encoder (what vLLM gets)")
            else:
                print(f"[DRY RUN] all {len(rows)} prompts: the token ids of the model's Jinja chat template (vLLM's "
                      f"{mode} encoder, which the job uses, could not be checked here)")
        _write_csv(out / "text_check.csv", rows, list(rows[0].keys()))
        print(f"[DRY RUN] fingerprints {test_fp}. Wrote {out}/prompt_example_*.txt and {out / 'text_check.csv'}")
        if a.strict and strict:
            sys.exit("[DRY RUN] FAILED (--strict): " + "; ".join(strict))
        return

    # ---- which run: a new one, or the one to resume (checked before anything is loaded or written) ---------
    if old:
        had = list(old.get("prompts") or [PROMPT_DEFAULT])
        if had != prompt_versions:
            sys.exit(f"[FATAL] --resume: that run has prompt version(s) {', '.join(had)}; this call has "
                     f"{', '.join(prompt_versions)} (leave out --prompt to keep the run's own).")
        had_tm = (next(iter((old.get("settings") or {}).values()), {}).get("think_more") or {}).get(
            "min_thinking_tokens", 0)
        if had_tm != think_more and before_model(old) in ("", mdl["hf_id"]):
            sys.exit(f"[FATAL] --resume: that run has think-more {had_tm or 'off'}; this call has "
                     f"{think_more or 'off'} (leave out --think-more and --model to keep the run's own).")
        if old.get("fingerprint") != fp:
            sys.exit("[FATAL] --resume: prompt/settings/tests changed since that run started (fingerprint differs)."
                     + (f"\n        That run used {before_model(old)}; leave out --model to keep it."
                        if a.model and before_model(old) not in ("", mdl["hf_id"]) else ""))
        if a.version and a.version != old.get("version"):
            sys.exit(f"[FATAL] --resume: that run is version '{old.get('version')}', not '{a.version}'.")
        for key, now in (("phase", a.phase), ("mock", a.mock), ("papers_dir", a.papers_dir or ""),
                         ("tests", tests)):
            if old.get(key, "" if key == "papers_dir" else None) != now:
                sys.exit(f"[FATAL] --resume: that run has {key} = {old.get(key)!r}; this call has {now!r}.")
        if bool(old.get("smoke")) != a.smoke:
            sys.exit(f"[FATAL] --resume: that run is {'a smoke test' if old.get('smoke') else 'not a smoke test'}; "
                     f"{'add' if old.get('smoke') else 'leave out'} --smoke.")
        if "batches" in old and old["batches"] != batches:
            sys.exit(f"[FATAL] --resume: that run decides Phase 2 batch(es) {', '.join(old['batches']) or '-'}; this "
                     f"call has {', '.join(batches) or '-'} (leave out --batch to keep the run's own).")
        run_id = old["run_id"]
    version = a.version or (old["version"] if old else ("smoke" if a.smoke else BUILD_VERSION))
    concurrency = max(1, a.concurrency or (old.get("concurrency") if old else 0) or CONCURRENCY)
    note = a.note or (old.get("note", "") if old else "")
    batch_tag = (f"_batch{'-'.join(batches)}" if a.phase in PHASE_BATCHES and batches
                 and batches != PHASE_BATCHES[a.phase] else "")      # a part of the phase's batches
    if not old:
        # the model's name (+ -thinkmore<N>) and, for other prompt versions than v1 alone, the versions
        model_tag = (safe_name(mdl["hf_id"].split("/")[-1]) + f"-thinkmore{think_more}" if think_more and not a.mock
                     else safe_name(model_label.split("/")[-1]))
        prompt_tag = ("" if prompt_versions == [PROMPT_DEFAULT] else
                      ("_prompt-" if len(prompt_versions) == 1 else "_prompts-") + "-".join(prompt_versions))
        run_id = (f"p{a.phase}_{version}_{model_tag}{prompt_tag}{batch_tag}_{stamp}"
                  + ("_MOCK" if a.mock else "") + ("_SMOKE" if a.smoke else ""))
        run_dir = runs_dir / (PHASE6_FOLDER if p6 else f"phase{a.phase}") / run_id
    history = runs_dir / "run_history.csv"
    if history.exists() and not a.mock:
        with open(history, newline="", encoding="utf-8") as f:
            for h in csv.DictReader(f):
                t = arm_label((h.get("prompt-version") or "").strip() or PROMPT_DEFAULT, h.get("test", ""))
                # the same version AND model with other settings (another model under the same version is fine:
                # that is how two models are compared)
                if (h.get("version-model-build-number") == version and h.get("ML-model-used") == model_label
                        and t in test_fp and h.get("settings_fingerprint") not in ("", test_fp[t])):
                    print(f"[WARN] version '{version}' with {model_label} ({t}) was used before with DIFFERENT "
                          f"settings ({h.get('settings_fingerprint')} vs {test_fp[t]}). Bump BUILD_VERSION / "
                          f"--version.")
                    break

    # ---- a resumed run: what it has decided already (before the model is loaded) -------------------------
    done = read_done(run_dir / "raw_outputs.jsonl", tests) if old else {}
    left = sum(1 for arm in arms for t in targets if wanted_pair(arm, t["paper"]) and (arm, t["paper"]) not in done)

    # ---- the engine (GPU check) before the run folder is touched ----------------------------------------
    engine, max_len, overrides, engine_seconds, test_seconds = None, mdl["max_model_len"], None, 0.0, {}
    if old and not left:
        max_len = old.get("engine_max_model_len") or max_len
        overrides = old.get("hf_overrides")
    if a.mock:
        rng = random.Random(SEED)
    elif old and not left:
        print("[RUN] every paper of this run is decided already: its results, metrics and logs are written again "
              "(the model is not loaded)")
    else:
        if a.smoke:
            gpu_report(mdl["tp"] // nodes, f"node 0 of {nodes}" if nodes > 1 else "")
        check_vllm(mdl)
        native, theta = model_context(mdl["hf_id"], mdl.get("revision"))
        if native and mdl["native_context"] and native != mdl["native_context"]:
            print(f"[WARN] {mdl['hf_id']}'s config.json says {native:,} tokens (max_position_embeddings); its preset "
                  f"says {mdl['native_context']:,}. The config.json value is used.")
        eff = native or mdl["native_context"]             # config.json; the preset's value if it says nothing
        max_len, why = planned_max_len(mdl, eff)
        if why:
            print(f"[ENGINE] {why}: max_model_len {mdl['max_model_len']:,} -> {max_len:,}")
        elif eff and max_len > eff:
            overrides = yarn_overrides(max_len, theta, vllm_version(), mdl["yarn_from"])
        t_engine = time.time()
        engine = Engine(mdl, mdl["tp"], max_len, mdl["gpu_mem"], concurrency, overrides, handoff)
        engine_seconds = time.time() - t_engine
        if mdl.get("prompt_ids"):
            # the prompts go to vLLM as the token ids of the model's own chat encoder; the prompt files show their
            # text. Do text and ids agree? (They differ only where a paper's text looks like a chat token, e.g.
            # '<think>': the encoder writes it as plain text.) Shown for the first paper of each test.
            for arm in arms:
                pv, test = arm_parts(arm)
                first = next((t for t in targets if (arm, t["paper"]) not in done), None)
                if first is None:
                    continue
                prompt, _, _, _, msgs = fit_prompt(engine, test, ex_msgs, first["text"], thinking, with_messages=True,
                                                   prompt_version=pv)
                engine.forget()
                problem = engine.ids_problem(msgs, prompt)
                print(f"[ENGINE] {arm}: the prompts go to vLLM as the token ids of the model's own chat encoder; "
                      + (f"for paper {first['paper']} they differ from its prompt's text ({problem}): text in it looks "
                         f"like a chat token and is given to the model as plain text" if problem else
                         f"for paper {first['paper']} they are exactly the ids of its prompt's text"))

    # ---- run folder ----------------------------------------------------------------------------
    if not old:
        k = 1
        while run_dir.exists():                 # two runs started in the same second
            k += 1
            run_dir = run_dir.with_name(f"{run_id}-{k}")
        run_id = run_dir.name
        run_dir.mkdir(parents=True)
        snap = run_dir / "code_snapshot"
    elif old.get("code_sha256") != code:
        snap = run_dir / f"code_snapshot_resume_{stamp}"
        print(f"[WARN] the code changed since this run started; papers decided from now on use the code copied "
              f"to {snap.name}/ (code_snapshot/ keeps the code of the first part)")
    else:
        snap = None
    if snap is not None:
        snap.mkdir(exist_ok=True)
        for f in CODE_FILES:
            (snap / f.name).write_bytes(CODE_AT_START[f])      # the code this run started with (CODE_AT_START)
    run_cfg = {"run_id": run_id, "phase": a.phase, "version": version, "tests": tests, "prompts": prompt_versions,
               "think_more": think_more, "model_label": model_label, "fingerprint": fp,
               "test_fingerprints": test_fp, "settings": {t: test_cfg[t] for t in arms}, "mock": a.mock,
               "concurrency": concurrency, "tp": mdl["tp"], "gpu_mem": mdl["gpu_mem"], "engine_max_model_len": max_len,
               "nodes": nodes,
               "model_preset": mdl["preset"], "model_settings": {k: mdl[k] for k in model_presets.KEYS},
               "vllm": "" if a.mock else installed_vllm(),
               "model_revision": "" if a.mock else model_revision(mdl["hf_id"], mdl.get("revision")),
               "hf_overrides": overrides, "n_papers": len(targets), "batches": batches, "texts_sha256": texts_sha,
               "note": note,
               "started": old["started"] if old else stamp, "resumed": (old.get("resumed", []) + [stamp]) if old else [],
               "changelog": old.get("changelog", CHANGELOG) if old else CHANGELOG, "recall_dir": str(recall_dir),
               "papers_dir": a.papers_dir or "", "code_sha256": code, "smoke": a.smoke,
               "smoke_for": a.smoke_for if a.smoke else "",
               "repeatable_vllm": os.environ.get("VLLM_ENABLE_V1_MULTIPROCESSING") == "0"}
    (run_dir / "run_config.json").write_text(json.dumps(run_cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[RUN] {run_id}\n[RUN] folder: {run_dir}\n[RUN] settings fingerprints {test_fp}"
          + (f"\n[RUN] model files: commit {run_cfg['model_revision'][:12]} of {mdl['hf_id']}"
             if run_cfg["model_revision"] else ""))

    # ---- decide, one paper per chat, test by test ------------------------------------------------
    partial = run_dir / "raw_outputs.jsonl"          # read above (read_done) when the run is resumed
    chunk_size = max(8, concurrency * 4)
    # Phase 6: every arm decides the calibration set before any arm starts the 1,090; the other phases: one part
    parts = ([(s, [t for t in targets if t["set"] == s]) for s in PHASE6_SETS] if p6 else [("", targets)])
    for part, part_targets in parts:
        for arm in arms:                 # each test with each prompt version (v1 alone: the tests, as always)
            pv, test = arm_parts(arm)
            mine = [t for t in part_targets if wanted_pair(arm, t["paper"])]     # Phase 6: some, one test only
            todo = [t for t in mine if (arm, t["paper"]) not in done]
            where = f" [the {part} set]" if part else ""
            print(f"[RUN] {arm}{where}: {len(mine) - len(todo)} already decided, {len(todo)} to go; "
                  f"{concurrency} chats at once (each holds exactly one paper)")
            first_prompt = run_dir / f"prompt_example_{arm_file(arm)}.txt"
            t_start, n_new = time.time(), 0
            for k in range(0, len(todo), chunk_size):
                chunk = todo[k:k + chunk_size]
                tc = time.time()
                if a.mock:
                    res = [{"test": test, "prompt": pv, "paper": t["paper"], "answer": rng.choice(ANSWERS),
                            "how": "mock", "raw_1": "", "prompt_tokens": 0, "paper_text_cut": 0} for t in chunk]
                    prompts = [plain_render(build_messages(test, ex_msgs, chunk[0]["text"], pv))]
                else:
                    res, prompts = decide_chunk(engine, test, chunk, ex_msgs, thinking, check_all=a.smoke,
                                                prompt_version=pv, think_more=think_more)
                if not first_prompt.exists():
                    first_prompt.write_text(prompts[0], encoding="utf-8")
                secs = (time.time() - tc) / len(chunk)
                with open(partial, "a", encoding="utf-8") as f:
                    for r in res:
                        r["seconds"] = round(secs, 1)
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                        done[(arm, r["paper"])] = r
                n_new += len(chunk)
                rate = (time.time() - t_start) / n_new
                print(f"[{arm}{where} {len(mine) - len(todo) + n_new}/{len(mine)}] "
                      + "  ".join(f"{r['paper']}="
                                  f"{'YES' if r['answer'] == YES else 'no' if r['answer'] == NO else r['answer']}"
                                  for r in res)
                      + f"   (~{rate:.0f}s/paper, ~{(len(todo) - n_new) * rate / 60:.0f} min left in this test)")
            test_seconds[arm] = test_seconds.get(arm, 0.0) + time.time() - t_start

    # ---- ground truth (only now), results.csv ---------------------------------------------------
    set_of = {t["paper"]: t.get("set", "") for t in targets}
    if p6:    # the calibration set as Phase 5 (its folder), the 1,090 as Phase 3 (phase2_manifest.csv), set by set
        numbers = sorted((t["paper"] for t in targets), key=lambda n: (PHASE6_SETS.index(set_of[n]), _num_key(n)))
        folder_label = {(HERE / s).resolve(): label for s, label in PHASE6_DIRS.items()}
        gt = {t["paper"]: folder_label.get(t["pdf"].parent.resolve(), "unknown") for t in targets
              if t["set"] == PHASE6_SETS[0]}
        gt.update(ground_truth(3, recall_dir, [n for n in numbers if set_of[n] == PHASE6_SETS[1]]))
    else:
        numbers = sorted((t["paper"] for t in targets), key=_num_key)
        gt = ground_truth(a.phase, recall_dir, numbers, a.papers_dir or None)
    res_cols = RESULT_COLUMNS + (["set"] if p6 else [])
    rows = [dict({"version-model-build-number": version, "ML-model-used": model_label, "test": arm_parts(arm)[1],
                  "paper number": n, "machine-output": done[(arm, n)]["answer"], "ground-truth": gt[n],
                  "prompt-version": arm_parts(arm)[0]}, **({"set": set_of[n]} if p6 else {}))
            for arm in arms for n in numbers if wanted_pair(arm, n)]
    results_csv = run_dir / "results.csv"
    _write_csv(results_csv, rows, res_cols)

    by_paper = {t["paper"]: t for t in targets}
    details = []
    for arm in arms:
        pv, test = arm_parts(arm)
        for n in numbers:
            if not wanted_pair(arm, n):          # Phase 6: a paper of the other test only
                continue
            d, t = done[(arm, n)], by_paper[n]
            r = t["readability"]
            details.append({"test": test, "prompt-version": pv, "paper number": n, "machine-output": d["answer"],
                            "ground-truth": gt[n],
                            "correct": (d["answer"] == gt[n]) if gt[n] in ANSWERS else "",   # seed_special: unscored
                            "how": d.get("how"), "seconds": d.get("seconds"),
                            "prompt_tokens": d.get("prompt_tokens"), "paper_text_cut": d.get("paper_text_cut", 0),
                            "thinking_chars": d.get("thinking_chars", 0), "out_tokens_1": d.get("out_tokens_1", ""),
                            "finish_1": d.get("finish_1", ""),
                            "final_text": (d.get("raw_2") or split_thinking(d.get("raw_1", ""),
                                                                            d.get("finish_1", ""))[1]).strip()[:200],
                            "text_chars": len(t["text"]), "pdf_readable": r["readable"], "pdf_problems": r["reasons"],
                            "pdf_pages": r["pages"], "pdf_words": r["words"],
                            "hidden_text_pages": " ".join(str(p) for p in t["hidden_text_pages"]),
                            "pdf_sha256": t["sha256"]})
            if think_more:                     # THINK MORE: how often 'Wait' was added, and the rounds it took
                details[-1].update(think_forced=d.get("think_forced", ""), think_rounds=d.get("think_rounds", ""))
            if a.smoke:                        # the constrained step run as a check (decide_chunk check_all)
                details[-1]["check_answer"] = d.get("check_answer", "")
            if p6:
                details[-1]["set"] = set_of[n]
    _write_csv(run_dir / "details.csv", details, list(details[0].keys()))

    # ---- load results.csv back and score it -----------------------------------------------------
    rows = read_results(results_csv)
    what = ("the calibration set, then the 1,090" if p6 else
            "20 + 20 seed test papers + the seed_special papers" if a.phase == 1 and not a.papers_dir else
            "the final-decision test: %d relevant + %d not relevant papers (the coders' final decisions)" % (
                sum(1 for n in numbers if gt[n] == YES), sum(1 for n in numbers if gt[n] == NO))
            if a.phase == 5 and not a.papers_dir else
            f"Phase 2 papers, batch{'es' if len(batches) > 1 else ''} {', '.join(batches)} (coders: all not relevant)"
            if batches else
            "Phase 2 papers (coders: all not relevant)" if a.phase in PHASE_BATCHES and not a.papers_dir else
            f"the PDFs of {a.papers_dir}")
    tags = ("   [MOCK: random answers]" if a.mock else "") + ("   [SMOKE TEST: a few papers only]" if a.smoke else "")
    title = f"PHASE {a.phase} -- {what} -- run {run_id}" + tags
    if p6:
        per_set, blocks = {}, []
        for s in PHASE6_SETS:
            rs = [r for r in rows if r.get("set") == s]
            if not rs:
                continue
            what_s = ("THE CALIBRATION SET: %d relevant + %d not relevant papers (the coders' final decisions; "
                      "%d of them decided in one test only)" % (
                          sum(1 for n in numbers if set_of[n] == s and gt[n] == YES),
                          sum(1 for n in numbers if set_of[n] == s and gt[n] == NO),
                          sum(1 for n in numbers if set_of[n] == s and only_of.get(n))) if s == PHASE6_SETS[0] else
                f"THE 1,090 (Phase 2 batch {PHASE6_BATCH}; coders: all not relevant)")
            t_s, per_set[s] = metrics_text(rs, f"PHASE 6 -- {what_s} -- run {run_id}" + tags,
                                           [d for d in details if d.get("set") == s])
            blocks.append(t_s)
        txt = phase6_summary(run_id, version, model_label, arms, rows, details, per_set, tags) + "\n\n" + \
            "\n\n".join(blocks)
        per_test = {}
    else:
        txt, per_test = metrics_text(rows, title, details)
    if note:
        txt += f"\nnote: {note}\n"
    print(txt)
    (run_dir / "metrics.txt").write_text(txt + "\n", encoding="utf-8")
    def batch_for(r):                   # Phase 6: only the 1,090 has a Phase 2 batch (seed numbers can repeat one)
        return batch_of.get(r["paper number"], "") if not p6 or r.get("set") == PHASE6_SETS[1] else ""
    if a.phase in PHASE_BATCHES or a.papers_dir or p6:
        yes = [dict(r, batch=batch_for(r)) for r in rows
               if r["machine-output"] == YES and (not p6 or r.get("set") == PHASE6_SETS[1])]
        _write_csv(run_dir / "model_said_yes_for_human_review.csv", yes,
                   res_cols + (["batch"] if batch_of else []))
        print(f"[PHASE {a.phase if p6 else 4 if a.phase == 4 else 3}] {len(yes)} (test, paper) pair(s) the model "
              f"called relevant" + (" in the 1,090" if p6 else "") + " -> model_said_yes_for_human_review.csv")

    # ---- cumulative logs: one line per test ----------------------------------------------------------
    hist_rows = []
    for part, arm in ([(s, arm) for s in PHASE6_SETS if s in per_set for arm in arms] if p6
                      else [("", arm) for arm in arms]):
        pv, test = arm_parts(arm)
        m = per_set[part][arm] if p6 else per_test[arm]
        dt = [d for d in details if arm_of(d) == arm and (not p6 or d.get("set") == part)]
        hist_rows.append({
            "run_id": run_id, "finished": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"), "phase": a.phase,
            "test": test, "prompt-version": pv, "version-model-build-number": version, "ML-model-used": model_label,
            "model_preset": "mock" if a.mock else mdl["preset"], "thinking": thinking,
            "settings_fingerprint": test_fp[arm], "papers": m["n"], "batch": ",".join(batches),
            "raw_correct": f"{m['correct']}/{m['scored']}",
            "sensitivity": _f(m["sensitivity"]), "specificity": _f(m["specificity"]),
            "precision": _f(m["precision"]), "accuracy": _f(m["accuracy"]), "F1": _f(m["f1"], False),
            "balanced_accuracy": _f(m["balanced_accuracy"]), "MCC": _f(m["mcc"], False),
            "kappa": _f(m["kappa"], False), "TP": m["tp"], "FP": m["fp"], "TN": m["tn"], "FN": m["fn"],
            "invalid": m["invalid_outputs"],
            "constrained_after_thinking": sum(1 for d in dt if d["how"] == "constrained after thinking"),
            "papers_cut": sum(1 for d in dt if d["paper_text_cut"]),
            "run_folder": str(run_dir.relative_to(runs_dir)) if run_dir.is_relative_to(runs_dir) else str(run_dir),
            "code": code, "note": note})
        if p6:
            hist_rows[-1].update(set=part, batch=PHASE6_BATCH if part == PHASE6_SETS[1] else "",
                                 said_yes=" ".join(sorted((r["paper number"] for r in rows
                                                           if arm_of(r) == arm and r.get("set") == part
                                                           and r["machine-output"] == YES), key=_num_key)),
                                 started=run_cfg["started"])
    if a.mock or a.smoke:
        print(f"[SAVED] {results_csv}\n[SAVED] {run_dir / 'metrics.txt'}  ({'mock' if a.mock else 'smoke'} run: "
              f"not added to run_history.csv or all_results.csv)")
        if a.smoke:
            ok = smoke_report(details, arms, test_seconds, engine_seconds, concurrency, a.phase, mdl, run_dir,
                              engine.choice_mode if engine else "", a.smoke_for,
                              getattr(engine, "deep_gemm", None) if engine else None)
            if not ok:
                sys.exit(1)
        return
    if p6:          # not run_history.csv / all_results.csv: the reports of Phases 1-5 stay as they are
        history = runs_dir / PHASE6_HISTORY
        all_rows = runs_dir / PHASE6_RESULTS
    else:
        all_rows = runs_dir / "all_results.csv"
    _put_run_rows(history, hist_rows, list(hist_rows[0].keys()), run_id)
    _put_run_rows(all_rows, [dict(r, run_id=run_id, phase=a.phase, batch=batch_for(r)) for r in rows],
                  res_cols + ["run_id", "phase", "batch"], run_id)
    print(f"[SAVED] {results_csv}\n[SAVED] {run_dir / 'metrics.txt'}\n[SAVED] {history}\n[SAVED] {all_rows}"
          + ("\n[NEXT] python3 calibration_report.py   (every Phase 6 run ranked; the top 3 and their papers)"
             if p6 else ""))


if __name__ == "__main__":
    main()
