#!/usr/bin/env python3
"""
run_on_quest.py -- start relevance_qwen.py on QUEST GPU node(s) (same srun line as your mtd_wrapper.py).

  python3 run_on_quest.py --list-models                      # the models you can pick (model_presets.py)
  python3 run_on_quest.py --check --model <name>             # no GPU, a few minutes: is everything ready?
  python3 run_on_quest.py --smoke --model <name>             # --check, then the QUICK GPU smoke test: 2 GPUs per node
                                                             # (1 for a model of 1 GPU) for 45 minutes (quick to get):
                                                             # do the GPUs, CUDA, the env's packages and vLLM's talk
                                                             # between GPUs work together? (the model itself if it
                                                             # fits, else a smaller one in the same env and layout;
                                                             # short prompts, little room for thinking)
  python3 run_on_quest.py --smoke --full --model <name>      # the model itself on all its GPUs, 4 papers
  python3 run_on_quest.py --phase 1                          # the default model, both tests, 3 hours
  python3 run_on_quest.py --phase 1 --model qwen4-35b-a3b-fp8        # another model: its preset gives GPUs, env, ...
  python3 run_on_quest.py --phase 1 --model deepseek-v4.1-flash-1017 # 8 GPUs = 2 nodes x 4: one job on both nodes
  python3 run_on_quest.py --phase 1 --test few-shot          # one test only (zero-shot | few-shot | both)
  python3 run_on_quest.py --phase 1 --note "v2: longer examples"
  python3 run_on_quest.py --phase 3                          # Phase 2 batch 1, the original 1,090 papers x 2 tests:
                                                             # 24 hours
  python3 run_on_quest.py --phase 4                          # Phase 2 batches 2-6: 5,450 papers x 2 tests (half of
                                                             # the records, without batch 1): 24 hours
  python3 run_on_quest.py --phase 4 --batch 2,3              # a part of Phase 4 (two of its five batches)
  python3 run_on_quest.py --phase 4 --batch 2,3,4,5          # while batch 6 is open (its download not finished)
  python3 run_on_quest.py --phase 5 --prompt v8,v9           # the final-decision test: 80 relevant + 60 not relevant
                                                             # papers (the coders' final decisions) x 2 tests: 6 hours
                                                             # x 2 prompt versions
  python3 run_on_quest.py --phase 6 --model qwen4-35b-a3b-fp8 --prompt v8,v9 --hours 4 --sbatch
                                                             # ONE RUN: the calibration set (80 relevant + the 45
                                                             # rejected after a full read; the few-shot test skips
                                                             # its own 3 examples), then the 1,090, x 2 tests
                                                             # x 2 prompt versions (default limit: 6 hours x 2)
  python3 run_on_quest.py --phase 3 --prompt v2              # another prompt version (v1 = the default; v2 to v9)
  python3 run_on_quest.py --phase 3 --prompt all             # all 9 on each paper (or a list: --prompt v8,v9): 9x the
                                                             # default time limit, at most 48 hours (gengpu's limit)
  python3 run_on_quest.py --phase 3 --think-more 1000        # think at least 1,000 tokens (0 = off): Phases 3 and 4
                                                             # get 2x the default time limit (at most 48 hours)
  python3 run_on_quest.py --phase 1 --model qwen4-35b-a3b-fp8-thinkmore   # the same as a model of its own: the
                                                             # presets <model>-thinkmore (--list-models)
  python3 run_on_quest.py --phase 3 -- --concurrency 24
  python3 run_on_quest.py --phase 1 --sbatch                 # queue it as a batch job (survives logging out)
  python3 run_on_quest.py --phase 1 --print                  # only print the command
  python3 run_on_quest.py --phase 3 -- --resume relevance_runs/phase3/<run id>    # continue a stopped run
  python3 run_on_quest.py --phase 6 -- --resume relevance_runs/calibration/<run id>   # the same for Phase 6
  python3 run_on_quest.py --phase 1 --repeatable             # vLLM's setting for repeatable offline runs
  python3 run_on_quest.py --compare                          # every model's results in one table (no GPU)

The job runs python with LD_PRELOAD=$CONDA_PREFIX/lib/libstdc++.so.6 (the env's own C++ library: numpy needs a
newer one than QUEST's /lib64 has).

Everything after "--" goes straight to relevance_qwen.py. The model's preset (model_presets.py) gives the GPUs, the
nodes, the conda env, and the job's memory, cores, time limit and environment variables (a resumed run: its own GPUs
and nodes); --gpus, --nodes, --env, --mem, --cpus and --hours change them (--env: a name or the env's folder, e.g.
/path/to/project/conda_envs/vllm-new). Without --hours, --prompt multiplies the default time limit by its number
of prompt versions (all: every version) and --think-more doubles it in Phases 3 and 4, up to gengpu's 48 hours
(the [TIME] line says so; a run stopped by the limit continues with -- --resume). A model on 2 nodes (8 GPUs: a
QUEST H100 node has 4) runs relevance_qwen.py on both nodes in one job: node 0 decides the papers, node 1 lends its
GPUs; each line of its output starts with the node (0: or 1:).
With srun, keep the terminal open (or run this inside tmux). The log is written to
recall/claude-misc/relevance_runs/logs/. Works with any python3 on the login node (3.6 or newer).
"""

import argparse
import ast
import csv
import datetime as dt
import json
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model_presets  # noqa: E402  (next to this script: the models and their settings)

ACCOUNT = "ALLOCATION_ID"
PARTITION = "gengpu"
MAX_HOURS = 48                                           # gengpu's time limit per job
GPU_TYPE = "h100"
CONDA_SH = "~/miniconda/etc/profile.d/conda.sh"
CONDA_ENV = "scales"
HF_CACHE_ON_QUEST = "/path/to/project/hf_cache"     # where the jobs keep the models (relevance_qwen.py)
ENV_EXPORTS = ("export VLLM_USE_FLASHINFER_SAMPLER=0; export VLLM_CACHE_ROOT=/path/to/project/vllm_cache; "
               "unset PYTORCH_CUDA_ALLOC_CONF PYTORCH_ALLOC_CONF; ")
# (2026-12-09 fix: no expandable_segments. With PyTorch 2.11 it puts the CUDA-graph memory where vLLM's custom
# all-reduce cannot share it between GPUs: "custom_all_reduce.cuh:455 'invalid argument'" and every worker died.)
# right before python: the conda env's libstdc++ (QUEST's /lib64/libstdc++.so.6 lacks GLIBCXX_3.4.29, which numpy needs)
PRELOAD = ('if [ -f "$CONDA_PREFIX/lib/libstdc++.so.6" ]; then export LD_PRELOAD="$CONDA_PREFIX/lib/libstdc++.so.6"; '
           'fi; ')
# the quick GPU smoke test (--smoke without --full): small and short, so that SLURM starts it soon. A model of several
# GPUs is tested on 2 per node: that tests vLLM's talk between the GPUs of a node too (custom all-reduce with CUDA
# graphs), which 1 GPU cannot (the crash of 2026-12-08 was there and only the 4-GPU run met it)
QUICK_MINUTES = 45
QUICK_ARGS = (("--max-model-len", "32768"), ("--think-max-tokens", "8192"))
QUICK_GPUS_PER_NODE = 2
# the env vllm-new (Qwen4, DeepSeek), before python: the CUDA compiler and NVRTC library of the env's own CUDA packages
# (README_relevance.md, 'Quick start: the new models', step 5), for the kernels vLLM builds when the job starts
# (DeepSeek's DeepGEMM and TileLang kernels). QUEST's GPU nodes have no CUDA toolkit. Nothing is set if the env has
# none; the env scales is not touched. Also the caches of the kernels built then (Triton, TileLang, FlashInfer), in
# project space as VLLM_CACHE_ROOT is (DeepGEMM's goes there): by default they go to the home folder, whose quota is
# small (2026-12-09: full).
NEW_ENV_TOOLS = ('export TRITON_CACHE_DIR=/path/to/project/kernel_cache/triton '
                 'TILELANG_CACHE_DIR=/path/to/project/kernel_cache/tilelang '
                 'FLASHINFER_WORKSPACE_BASE=/path/to/project/kernel_cache/flashinfer; '
                 'SP=$(python3 -c "import sysconfig; print(sysconfig.get_paths()[\'purelib\'])" 2>/dev/null); '
                 'if [ -n "$SP" ]; then for f in "$SP"/nvidia/*/lib/libnvrtc.so.13; do if [ -e "$f" ]; then '
                 'export LD_LIBRARY_PATH="${f%/*}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"; break; fi; done; '
                 'if ! command -v nvcc >/dev/null 2>&1; then for n in "$SP"/nvidia/*/bin/nvcc "$CONDA_PREFIX/bin/nvcc"; '
                 'do if [ -x "$n" ]; then d="${n%/bin/nvcc}"; export CUDA_HOME="$d" PATH="$d/bin:$PATH"; break; fi; '
                 'done; fi; fi; ')
# a job on several nodes: if one node's task fails, stop the other; when the first ends, the others get 10 minutes
MULTI_NODE_SRUN = "--kill-on-bad-exit=1 --wait=600 --label"
# relevance_qwen.py --prompt: v1 (its default), v2 to v9, all (= every version), or a comma list such as v8,v9
def prompt_versions():
    """The prompt versions of relevance_qwen.py: the keys of its 'PROMPTS = {...}' line, read as text (this script runs
    on the login node's python3, which may be too old to import it); v1 to v4 if that line is not found."""
    try:
        with open(str(HERE / "relevance_qwen.py"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("PROMPTS = {"):
                    keys = [x for x in line.split('"')[1::2] if x[:1] == "v" and x[1:].isdigit()]
                    if keys:
                        return tuple(keys)
    except OSError:
        pass
    return ("v1", "v2", "v3", "v4")


PROMPTS = prompt_versions()           # a new version added to relevance_qwen.py's PROMPTS is known here too


def phase_batches():
    """Phases 3 and 4 as Phase 2 batches: relevance_qwen.py's 'PHASE_BATCHES = {...}' line, read as text like PROMPTS
    (the login node's python3 may be too old to import it); {3: batch 1, 4: batches 2-6} if that line is not found."""
    try:
        with open(str(HERE / "relevance_qwen.py"), encoding="utf-8") as f:
            for line in f:
                if line.startswith("PHASE_BATCHES = {"):
                    found = ast.literal_eval(line.split("=", 1)[1].strip())
                    return dict((int(k), [str(b) for b in v]) for k, v in found.items())
    except (OSError, ValueError, SyntaxError):
        pass
    return {3: ["1"], 4: ["2", "3", "4", "5", "6"]}


PHASE_BATCHES = phase_batches()       # --batch is checked against these before a job is queued


def batch_status():
    """phase2_batches.csv (written by phase2_download.py on the laptop): batch -> its status ('complete', 'open');
    {} if it cannot be read (then relevance_qwen.py alone judges the batches, at the start of the job)."""
    try:
        with open(str(HERE / "phase2_batches.csv"), newline="", encoding="utf-8") as f:
            return dict((r["batch"].strip(), (r.get("status") or "").strip()) for r in csv.DictReader(f))
    except (OSError, KeyError, AttributeError, csv.Error):
        return {}


def value_of(args, flag):
    """The value given to flag in a list of arguments ('--flag value' or '--flag=value'), or ''. If the flag is
    given twice, the last one counts (as for argparse in relevance_qwen.py)."""
    found = ""
    for i, x in enumerate(args):
        if x == flag and i + 1 < len(args):
            found = args[i + 1]
        elif x.startswith(flag + "="):
            found = x[len(flag) + 1:]
    return found


def has_flag(args, flag):
    return any(x == flag or x.startswith(flag + "=") for x in args)


def drop_flag(args, flag):
    """args without '--flag value' and '--flag=value'."""
    out, skip = [], False
    for x in args:
        if skip:
            skip = False
        elif x == flag:
            skip = True
        elif not x.startswith(flag + "="):
            out.append(x)
    return out


def prompt_count(value):
    """How many prompt versions a --prompt value names (all: every version in PROMPTS), or 0 if it is not a version,
    all or a comma list of versions such as v3,v4 (each version once)."""
    parts = PROMPTS if value == "all" else value.split(",")
    return len(parts) if all(x in PROMPTS for x in parts) and len(set(parts)) == len(parts) else 0


CHECKS_DIR = HERE / "relevance_runs" / "checks"          # where --check writes its log and its test runs


def env_path(env):
    """--env as the job activates and checks it. A name (vllm-new) stays the name. A path (it has a /, as for conda)
    gets ~ expanded and is made absolute (a relative one from the folder this is started in, which is the job's too)
    and normal: no trailing slash, '..' or '//'. That is the form conda gives CONDA_PREFIX (abspath), so
    /path/to/project/conda_envs/vllm-new/ is no false FATAL in activate()."""
    env = os.path.expanduser(env)
    if "/" not in env:
        return env
    return "/" + os.path.abspath(env).lstrip("/")     # abspath keeps a leading '//' (POSIX); on Linux it is '/'


def activate(env):
    """bash: source conda.sh, conda activate <env>, and stop if the env is not active afterwards. (The result is
    checked, not conda's exit code: an env's activate.d scripts can make that non-zero when activation worked.)
    Active means: CONDA_DEFAULT_ENV or CONDA_PREFIX is <env>, or CONDA_PREFIX's last folder is. Conda sets
    CONDA_DEFAULT_ENV to the env's name only for an env in a folder named envs; vllm-new is in
    /path/to/project/conda_envs (README_relevance.md, 'Quick start: the new models', step 5), so there it
    is the env's whole path.
    <env> is env_path(env) in both the activation and the check (a path: absolute, no trailing slash, ~, .. or //)."""
    q = shlex.quote(env_path(env))
    return ('source %s; conda activate %s; if [ "$CONDA_DEFAULT_ENV" != %s ] && [ "$CONDA_PREFIX" != %s ] && '
            '[ "${CONDA_PREFIX##*/}" != %s ]; then '
            'echo "[FATAL] conda activate did not work (CONDA_DEFAULT_ENV=$CONDA_DEFAULT_ENV). Wanted env:" %s >&2; '
            'exit 1; fi; ' % (CONDA_SH, q, q, q, q, q))


def tools(env):
    """NEW_ENV_TOOLS for the env vllm-new, by its name or its folder (/path/to/project/conda_envs/vllm-new, also
    with a trailing slash, ~, .. or //); '' for any other env."""
    last = os.path.basename(os.path.normpath(os.path.expanduser(env)))
    return NEW_ENV_TOOLS if last == model_presets.NEW_ENV else ""


def env_line(env, args):
    """The bash line that runs 'python3 <args>' in the conda env exactly as the job does (exports and LD_PRELOAD)."""
    py = " ".join(shlex.quote(x) for x in ["python3"] + args)
    return "%s%s%scd %s; %s%s" % (activate(env), ENV_EXPORTS, tools(env), shlex.quote(str(HERE)), PRELOAD, py)


def echo(text):
    """Write text to the terminal as UTF-8 whatever the login node's locale (job output holds progress bars)."""
    sys.stdout.flush()
    sys.stdout.buffer.write(text.encode("utf-8", "replace"))
    sys.stdout.buffer.flush()


SHOW = ("[SYNC]", "[PREFLIGHT]", "[DRY RUN]", "[PAPERS]", "[TEXT]", "[FATAL]", "[WARN]", "[PHASE 3]", "[PHASE 4]",
        "[PHASE 6]", "the calibration set:", "the 1,090:",
        "papers decided", "seed_special papers", "Traceback", "Error", "error:")
DEFAULT_HOURS = {1: 3, 3: 24, 4: 24, 5: 6, 6: 6}  # a job's time limit without --hours or the preset's: Phase 1 = 42
# papers, Phase 3 = one batch of 1,090 papers, Phase 4 = five batches (5,450 papers), Phase 5 = the final-decision
# test (140 papers), each x 2 tests. A v1 run of Phase 3 took 0.5-1 hour on 2026-12-09, so a v1 run of Phase 4 should
# take 3-5 hours: 24 hours leave room for longer thinking, and a shorter limit starts sooner in gengpu's queue
# (--prompt and --think-more raise it, at most 48 hours). Phase 6 = the calibration set (125 papers) + the 1,090, x 2
# tests: on 2026-12-12/13 that much took model B ~40 minutes and model A ~70 (per prompt version); a preset's Phase 3
# limit counts as its Phase 6 limit when longer


def check(env, model_args, batch_args, quick_sync, phase=3):
    """--check: everything a GPU job needs, tested on this (login) node without a GPU: the files against the
    laptop's sync_manifest.csv, the conda env, the model's tokenizer and chat template, the Phase 1 folders and
    those of Phase 3 (or, with --phase 4, Phase 4: batches 2-6; with --phase 5, the final-decision test), their
    texts, and the outputs and metrics (random answers). True if every step passed."""
    ph = str(phase if phase in (3, 4, 5, 6) else 3)
    what = ("the final-decision test's two folders, texts, prompts (--dry-run)" if ph == "5" else
            "the calibration set (calibration_test.csv, every PDF's sha256) and the 1,090 (folder vs "
            "phase2_manifest.csv), texts, prompts (--dry-run)" if ph == "6" else
            "folder vs phase2_manifest.csv, texts, prompts (--dry-run)")
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = CHECKS_DIR / stamp
    out.mkdir(parents=True, exist_ok=True)
    rq = ["relevance_qwen.py"]
    steps = [
        ("the files match the laptop's (sync_check.py)", None,
         [sys.executable, str(HERE / "sync_check.py")] + (["--quick"] if quick_sync else [])),
        ("the conda env %s (relevance_qwen.py --preflight)" % env, env, rq + ["--preflight"] + model_args),
        ("Phase 1: papers, texts, prompts with the model's own tokenizer (--dry-run)", env,
         rq + ["--phase", "1", "--dry-run", "--strict", "--runs-dir", str(out / "dry_phase1")] + model_args),
        ("Phase %s: %s" % (ph, what), env,
         rq + ["--phase", ph, "--dry-run", "--strict", "--runs-dir", str(out / ("dry_phase" + ph))] + batch_args
         + model_args),
        ("Phase 1: results.csv, metrics.txt, seed_special (--mock: random answers)", env,
         rq + ["--phase", "1", "--mock", "--runs-dir", str(out / "mock")] + model_args),
        ("Phase %s: results.csv, metrics.txt%s (--mock, 30 papers%s)" % (
            ph, "" if ph == "5" else " per set, review file" if ph == "6" else ", review file",
            " of each set" if ph == "6" else ""), env,
         rq + ["--phase", ph, "--mock", "--limit", "30", "--runs-dir", str(out / "mock")] + batch_args + model_args),
    ]
    log = out / "check.log"
    results = []
    print("CHECK (no GPU; a few minutes). Full output: %s" % log, flush=True)
    with open(str(log), "w", encoding="utf-8") as lf:
        for k, (name, env_name, args) in enumerate(steps, 1):
            print("\n[%d/%d] %s" % (k, len(steps), name), flush=True)
            t0 = time.time()
            cmd = ["bash", "-lc", env_line(env_name, args)] if env_name else args
            p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                               errors="replace")
            lf.write("=" * 78 + "\n[%d] %s\n$ %s\n%s\n" % (k, name, " ".join(cmd), p.stdout))
            lf.flush()
            lines = [x for x in p.stdout.splitlines() if x.lstrip().startswith(SHOW) or "FAILED" in x
                     or "PASSED" in x]
            ok = p.returncode == 0
            if k == 5 and ok and not any("seed_special papers" in x for x in lines):
                ok = False
                lines.append("(the seed_special papers are not in metrics.txt)")
            if k == 1:
                show = p.stdout.splitlines()           # sync_check: all of it (at most 15 file names per kind)
            elif ok:
                show = lines[-14:]
            else:                                      # the tagged lines, then the end of the output (the error)
                show = lines[-25:]
                tail = p.stdout.splitlines()[-15:]
                if any(x not in set(show) for x in tail):    # not when the tagged lines are all there is
                    show += ["--- the last lines of its output:"] + tail
            for x in show:
                echo("      " + x[:220] + "\n")
            print("    -> %s (%.0f s)" % ("PASS" if ok else "FAIL (exit code %d)" % p.returncode, time.time() - t0),
                  flush=True)
            results.append((name, ok))
    print("\n" + "=" * 78)
    for name, ok in results:
        print("  %s  %s" % ("PASS" if ok else "FAIL", name))
    passed = all(ok for _, ok in results)
    print("CHECK %s. Full output: %s" % ("PASSED" if passed else "FAILED", log))
    return passed


def resumed_model(extra):
    """(Hugging Face id or preset, GPUs, nodes, prompt versions, think-more) of the run that '-- --resume <run folder>'
    continues, from its run_config.json ('', 0, 0, [], 0 without --resume). relevance_qwen.py resumes the run's own
    prompt versions and think-more; here they set the job's time limit, as when the run was started."""
    folder = value_of(extra, "--resume")
    if not folder:
        return "", 0, 0, [], 0
    path = Path(folder)
    if not path.is_absolute():
        path = HERE / path
    try:
        cfg = json.loads((path / "run_config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        sys.exit("[FATAL] --resume %s: no readable run_config.json there (a relative path is taken from %s)"
                 % (folder, HERE))
    settings = next(iter((cfg.get("settings") or {}).values()), {})
    preset = cfg.get("model_preset") or ""
    name = preset if preset and model_presets.find(preset)[1] else settings.get("model", "")   # a renamed preset: its id
    think = cfg.get("think_more")
    if think is None:                      # a run_config.json from before think-more: its settings' (none = off)
        think = (settings.get("think_more") or {}).get("min_thinking_tokens", 0)
    return (name, int(cfg.get("tp") or 0), int(cfg.get("nodes") or 0), list(cfg.get("prompts") or []),
            int(think or 0))


def snapshot_state(snap):
    """(GB of the finished files in one snapshot folder, the needed files it lacks): see snapshot_files."""
    gb = 0.0
    for x in snap.rglob("*"):
        try:
            if x.is_file():                    # follows the link to its finished blob
                gb += x.stat().st_size / 1e9
        except OSError:
            pass
    need = ["config.json", "tokenizer_config.json"]
    index = snap / "model.safetensors.index.json"
    if index.is_file():
        try:
            need += sorted(set((json.loads(index.read_text(encoding="utf-8")).get("weight_map") or {}).values()))
        except (OSError, ValueError):
            need.append("model.safetensors.index.json (unreadable)")
    elif not (snap / "model.safetensors").is_file():
        need.append("model.safetensors.index.json")
    return gb, [f for f in need if not (snap / f).is_file()]


def snapshot_files(folder, pinned):
    """What a job finds of a model in a Hugging Face cache folder (.../hub/models--Org--Name): (GB of its finished
    files, the files still missing, the snapshot folder looked at). Only files linked into snapshots/<commit>/ count:
    the downloader links a file there once it is complete, while a download that is running (or was stopped) keeps
    blobs/*.incomplete, which do not count. The snapshot: the pinned commit's; else the newest that has every needed
    file, else the newest (an online look at config.json after the repo moved on links that one file into a new
    snapshot, which alone is not the model). Needed in it: config.json, tokenizer_config.json and every weight file
    that model.safetensors.index.json names (also used by relevance_qwen.py --preflight)."""
    folder = Path(folder)
    snaps = folder / "snapshots"
    if pinned:
        found = [snaps / pinned] if (snaps / pinned).is_dir() else []
        none = snaps / pinned
    else:
        try:
            found = sorted((x for x in snaps.iterdir() if x.is_dir()), key=lambda x: x.stat().st_mtime, reverse=True)
        except OSError:
            found = []
        none = snaps / "(none)"
    if not found:
        return 0.0, ["all of them (no folder %s)" % none], none
    states = [(x,) + snapshot_state(x) for x in found]
    snap, gb, missing = next((t for t in states if not t[2]), states[0])
    return gb, missing, snap


def model_files(preset):
    """snapshot_files of a preset's model in the jobs' Hugging Face cache (as relevance_qwen.py --preflight sees it)."""
    home = os.environ.get("HF_HOME") or (HF_CACHE_ON_QUEST if os.path.isdir(HF_CACHE_ON_QUEST) else
                                         os.path.expanduser("~/.cache/huggingface"))
    hub = Path(os.environ.get("HF_HUB_CACHE") or os.path.join(home, "hub"))
    return snapshot_files(hub / ("models--" + str(preset["hf_id"]).replace("/", "--")), preset.get("revision"))


def hhmm(minutes):
    return "%d:%02d:00" % (minutes // 60, minutes % 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phase", type=int, choices=[1, 3, 4, 5, 6],
                    help="1 = the 20-20-2 seed test; 3 = Phase 2 batch 1 (the original 1,090 papers); 4 = Phase 2 "
                         "batches 2-6 (5,450 papers, half of the records, without batch 1); 5 = the final-decision "
                         "test (80 relevant + 60 not relevant papers, the coders' final decisions); 6 = ONE RUN of "
                         "the calibration set (80 relevant + the 45 rejected after a full read; few-shot: 42) and then the 1,090. "
                         "README_relevance.md: 'The phases at a glance'")
    ap.add_argument("--model", default="",
                    help="a preset name from model_presets.py (default %s) or a Hugging Face id; see --list-models"
                         % model_presets.DEFAULT_MODEL)
    ap.add_argument("--list-models", action="store_true", help="print the models and stop")
    ap.add_argument("--compare", action="store_true",
                    help="no GPU: one table of every model's Phase 1, 3 and 4 results (compare_models.py; its "
                         "options go after --; --prompt v2 also before it)")
    ap.add_argument("--check", action="store_true",
                    help="no GPU: check the files, the env, the texts, the prompts and the outputs, then stop (with "
                         "--model, --prompt and --think-more as given; --phase 4: Phase 4's batches instead of "
                         "Phase 3's; --phase 5: the final-decision test; --phase 6: the calibration set and the "
                         "1,090)")
    ap.add_argument("--smoke", action="store_true",
                    help="run --check, then the QUICK GPU smoke test: %d GPUs per node (1 for a model of 1 GPU), %d "
                         "minutes, the model itself, or the smaller model of its preset's smoke_with in the same env "
                         "and layout, on 4 papers (Phase 1 unless --phase 3, 4, 5 or 6) with short prompts"
                         % (QUICK_GPUS_PER_NODE, QUICK_MINUTES))
    ap.add_argument("--full", action="store_true",
                    help="with --smoke: the model itself on all its GPUs (and nodes), 4 papers, full settings")
    ap.add_argument("--no-check", action="store_true", help="with --smoke: skip the --check part")
    ap.add_argument("--quick-sync", action="store_true",
                    help="with --check: compare the files by name and size only (faster than sha256)")
    ap.add_argument("--gpus", type=int, default=0, help="H100s to ask for, all nodes together (default: the preset)")
    ap.add_argument("--nodes", type=int, default=0,
                    help="nodes to spread them over (default: the preset; a QUEST H100 node has %d GPUs)"
                         % model_presets.GPUS_PER_NODE)
    ap.add_argument("--hours", type=int, default=0,
                    help="time limit (default: the preset's, else 3 for phase 1, 24 for phase 3 = one batch of "
                         "1,090 papers x 2 tests, 24 for phase 4 = five batches (5,450 papers x 2 tests; a preset "
                         "with no phase 4 limit: at least its phase 3 one), 6 for phase 5 = 140 papers x 2 tests (a "
                         "preset with no phase 5 limit: at least its phase 1 one), 6 for phase 6 = 125 + 1,090 "
                         "papers x 2 tests (at least the preset's phase 3 limit); that x the number of --prompt "
                         "versions, x 2 for --think-more in phases 3 and 4, at most %d; --smoke: %d minutes, --smoke "
                         "--full: 2 hours, 4 on 2 nodes)"
                         % (MAX_HOURS, QUICK_MINUTES))
    ap.add_argument("--batch", default="",
                    help="phase 3 or 4: a part of the phase's Phase 2 batches (phase 3 = batch 1; phase 4 = "
                         "batches 2-6, e.g. --batch 2,3; default: all of them). Each must be complete in "
                         "phase2_batches.csv (while batch 6 is open: --phase 4 --batch 2,3,4,5)")
    ap.add_argument("--test", choices=["both", "zero-shot", "few-shot"], default=None,
                    help="zero-shot = instructions + definition; few-shot = + the 10 examples; both (default; a "
                         "resumed run: its own)")
    ap.add_argument("--prompt", default=None,
                    help="relevance_qwen.py's prompt version(s): %s (v1 is its default), all (= %s) or a comma "
                         "list such as v3,v4. Each version is one more pass over the papers: without --hours the "
                         "default time limit is multiplied by their number (at most %d hours)"
                         % (", ".join(PROMPTS), ",".join(PROMPTS), MAX_HOURS))
    ap.add_argument("--think-more", type=int, default=None, metavar="N",
                    help="relevance_qwen.py: think at least N tokens (a whole number; 0 = off; default: the "
                         "preset's, as in the <model>-thinkmore presets). Phases 3 and 4 without --hours: 2x the "
                         "default time limit (at most %d hours)" % MAX_HOURS)
    ap.add_argument("--mem", default="", help="memory per node (default: the preset's, else 180G)")
    ap.add_argument("--cpus", type=int, default=0,
                    help="CPU cores per node (default: the preset's, else 8; the PDF text comes from text_cache/)")
    ap.add_argument("--env", default="",
                    help="conda env with vLLM: its name or its folder (default: the preset's, else %s)" % CONDA_ENV)
    ap.add_argument("--note", default="")
    ap.add_argument("--repeatable", action="store_true",
                    help="export VLLM_ENABLE_V1_MULTIPROCESSING=0 (vLLM's documented setting for repeatable offline "
                         "runs; may be a little slower; one node only)")
    ap.add_argument("--no-download-check", action="store_true",
                    help="start a job of a big model even if its files are not found in %s" % HF_CACHE_ON_QUEST)
    ap.add_argument("--sbatch", action="store_true", help="submit with sbatch instead of running srun now")
    ap.add_argument("--print", action="store_true", help="print the command and stop")
    a, extra = ap.parse_known_args()
    if a.list_models:
        print(model_presets.table())
        return
    if "--" in extra:
        extra.remove("--")
    if a.compare:
        # compare_models.py --prompt (one version; without it: every version), also when it is given before --
        if a.prompt is not None and a.prompt != "all" and not has_flag(extra, "--prompt"):
            if a.prompt not in PROMPTS:
                ap.error("--compare --prompt %s: give one version (%s), or leave it out for all of them"
                         % (a.prompt, ", ".join(PROMPTS)))
            extra += ["--prompt", a.prompt]
        sys.exit(subprocess.call([sys.executable, str(HERE / "compare_models.py")] + extra))
    if a.full and not a.smoke:
        ap.error("--full goes with --smoke (the model itself on all its GPUs)")
    bad = model_presets.problems()
    if bad:
        sys.exit("[FATAL] model_presets.py: " + "; ".join(bad))

    # ---- the model: --model, or '-- --model', or the resumed run's own, or the default ---------------------------
    after = value_of(extra, "--model")
    if a.model and after and ((model_presets.find(a.model)[0] or a.model.strip().lower())
                              != (model_presets.find(after)[0] or after.strip().lower())):
        sys.exit("[FATAL] two models: --model %s and, after --, --model %s. Give one." % (a.model, after))
    given = a.model or after
    run_model, run_gpus, run_nodes, run_prompts, run_think = resumed_model(extra)
    name = given or run_model or model_presets.DEFAULT_MODEL
    key, preset = model_presets.find(name)
    if preset is None and "/" not in name:
        sys.exit("[FATAL] --model %r is neither a preset in model_presets.py nor a Hugging Face id (Org/Name).\n"
                 "        The presets: %s" % (name, ", ".join(model_presets.PRESETS)))
    if preset is None:
        sys.stderr.write("[MODEL] %s has no preset in model_presets.py: it runs with the GENERIC settings there\n"
                         % name)
        preset = dict(model_presets.GENERIC, hf_id=name)
    env = env_path(a.env or preset.get("env") or CONDA_ENV)

    # ---- relevance_qwen.py's --prompt and --think-more (here or after --): checked now, not on the GPU node -------
    for flag, mine in (("--prompt", a.prompt), ("--think-more", a.think_more)):
        if mine is not None and has_flag(extra, flag) and str(mine) != value_of(extra, flag):
            sys.exit("[FATAL] two values: %s %s and, after --, %s %s. Give one."
                     % (flag, mine, flag, value_of(extra, flag)))
    prompt = value_of(extra, "--prompt") if has_flag(extra, "--prompt") else a.prompt
    n_prompts = prompt_count(prompt) if prompt is not None else max(1, len(run_prompts))   # a resumed run: its own
    if not n_prompts:
        ap.error("--prompt %r: give %s, all, or a comma list such as v3,v4 (each version once)"
                 % (prompt, ", ".join(PROMPTS)))
    think = value_of(extra, "--think-more") if has_flag(extra, "--think-more") else a.think_more
    if think is not None and not str(think).isdigit():
        ap.error("--think-more %s: a whole number of tokens (0 = off)" % think)
    # without --think-more: a resumed run's own (unless --model is given, as in relevance_qwen.py), else the preset's
    # (the <model>-thinkmore presets; the others have none)
    think_more = (int(think) if think is not None else run_think if run_model and not given
                  else int(preset.get("think_more") or 0))

    # ---- --batch: only batches of --phase 3 or 4 (relevance_qwen.py's PHASE_BATCHES), checked before any job ------
    if a.batch:
        if a.phase not in (3, 4):
            ap.error("--batch picks Phase 2 papers: use it with --phase 3 or 4")
        own = PHASE_BATCHES.get(a.phase, [])
        chosen = [x.strip() for x in a.batch.split(",") if x.strip()]
        other = [x for x in chosen if x not in own]
        if a.batch.strip().lower() != "all" and (other or not chosen):
            ap.error("--phase %d --batch %s: Phase %d is Phase 2 batch(es) %s (%s); relevance_qwen.py would stop at "
                     "the start of the job" % (a.phase, a.batch, a.phase, ", ".join(own),
                                               "not a batch of it: " + ", ".join(other) if other else "no batch named"))

    # ---- Phases 3 and 4 decide complete batches only (relevance_qwen.py stops at the start of the job otherwise),
    # checked here so that no job waits in the queue for nothing. A resumed run decides its own batches, and the last
    # batch of phase2_batches.csv counts as complete when the random order ran out under it: both are left to
    # relevance_qwen.py.
    if a.phase in (3, 4) and not value_of(extra, "--resume"):
        status = batch_status()
        own = PHASE_BATCHES.get(a.phase, [])
        chosen = (own if not a.batch or a.batch.strip().lower() == "all"
                  else [x.strip() for x in a.batch.split(",") if x.strip()])
        last = max(status, key=lambda b: int(b) if b.isdigit() else -1) if status else ""
        not_done = [b for b in chosen if status and b != last and status.get(b) != "complete"]
        if not_done:
            done = [b for b in own if status.get(b) == "complete"]
            ap.error("--phase %d: Phase 2 batch %s not complete in phase2_batches.csv (status: %s), so the job would "
                     "stop at its start. %s" % (a.phase, ", ".join(not_done), ", ".join(
                         status.get(b) or "not listed" for b in not_done),
                         "Decide the complete ones: --phase %d --batch %s" % (a.phase, ",".join(done)) if done else
                         "Finish the download on the laptop first (phase2_download.py), then upload the patch"))

    if a.check or a.smoke:
        model_args = ["--model", given] if given else []
        model_args += ["--prompt", prompt] if prompt is not None else []        # their prompts and '</think>' check
        model_args += ["--think-more", str(think)] if think is not None else []
        batch_args = ["--batch", a.batch] if a.batch else []
        if a.check:
            sys.exit(0 if check(env, model_args, batch_args, a.quick_sync, a.phase) else 1)
        a.phase = a.phase or 1
        if not a.no_check and not a.print and not check(env, model_args, batch_args, a.quick_sync, a.phase):
            sys.exit("\n[SMOKE] not started: fix what --check found first (or add --no-check).")
    if not a.phase:
        ap.error("--phase 1, 3, 4, 5 or 6 is required (or --check, --smoke, --list-models, --compare)")

    # ---- what this job runs: the model (or, for the quick smoke test, its smaller stand-in) and on what ---------
    time_note = ""                                          # the [TIME] line: --prompt / --think-more and the limit
    quick = a.smoke and not a.full
    if quick:
        stand_in = preset.get("smoke_with") or ""
        job_preset = model_presets.PRESETS[stand_in] if stand_in else preset
        nodes = a.nodes or preset.get("nodes") or 1             # the model's nodes: this tests a job on that many
        own = max(1, (preset.get("gpus") or 1) // (preset.get("nodes") or 1))     # the model's GPUs per node
        gpus = a.gpus or nodes * min(QUICK_GPUS_PER_NODE, own)
        minutes = a.hours * 60 if a.hours else QUICK_MINUTES
        extra = drop_flag(extra, "--model") + ["--model", stand_in or key or name]
        if stand_in:                            # relevance_qwen.py reports what this did and did not test
            extra += ["--smoke-for", key]
        pp = (preset.get("engine") or {}).get("pipeline_parallel_size") or 1
        pp_note = ""
        if stand_in and pp > 1:
            # the model's layout: pipeline stages over the nodes (DeepSeek: one per node), tensor parallel inside.
            # Your own -- --engine-json keeps it (pp is added to it); JSON that does not parse is left to
            # relevance_qwen.py, which says what is wrong with it.
            try:
                mine = json.loads(value_of(extra, "--engine-json") or "{}")
            except ValueError:
                mine = None
            if gpus % pp:
                pp_note = "; without %s's %d pipeline stages: %d GPU(s) cannot be split into %d" % (key, pp, gpus, pp)
            elif isinstance(mine, dict) and "pipeline_parallel_size" not in mine:
                mine["pipeline_parallel_size"] = pp
                extra = drop_flag(extra, "--engine-json") + ["--engine-json", json.dumps(mine)]
        for flag, value in QUICK_ARGS:
            if not has_flag(extra, flag):
                extra += [flag, value]
    else:
        stand_in = ""
        job_preset = preset
        gpus = a.gpus or (run_gpus if not given and run_gpus else 0) or preset["gpus"]
        nodes = a.nodes or (run_nodes if not given and run_nodes else 0) or preset.get("nodes") or 1
        hours = model_presets.job_setting(preset, "hours", {}) or {}
        # a preset without a Phase 4 limit: at least its Phase 3 one (Phase 4 has five times the papers of Phase 3);
        # without a Phase 5 limit: at least its Phase 1 one (Phase 5 has more than three times the papers of Phase 1)
        base = hours.get(a.phase) or (max(DEFAULT_HOURS[4], hours.get(3) or 0) if a.phase == 4 else
                                      max(DEFAULT_HOURS[5], hours.get(1) or 0) if a.phase == 5 else
                                      max(DEFAULT_HOURS[6], hours.get(3) or 0) if a.phase == 6
                                      else DEFAULT_HOURS[a.phase])
        # without --hours: each prompt version is one more pass over the papers; --think-more: longer chats (Phases 3
        # and 4: 2x); at most gengpu's 48 hours
        why = (["%d (--prompt %s)" % (n_prompts, prompt if prompt is not None else ",".join(run_prompts))]
               if n_prompts > 1 else []) + (
            ["2 (think-more %d)" % think_more] if think_more and a.phase in (3, 4) else [])
        times = n_prompts * (2 if think_more and a.phase in (3, 4) else 1)
        minutes = 60 * (a.hours or ((4 if nodes > 1 else 2) if a.smoke else min(MAX_HOURS, base * times)))
        if why and not a.hours and not a.smoke:
            time_note = "%s: the default %d hours x %s%s" % (
                hhmm(minutes), base, " x ".join(why), "" if base * times <= MAX_HOURS else
                " = %d hours, more than gengpu's %d: if the job stops at its time limit, continue the run with "
                "-- --resume <run folder>" % (base * times, MAX_HOURS))
        if a.model and not value_of(extra, "--model"):
            extra += ["--model", a.model]
    mem = a.mem or model_presets.job_setting(job_preset, "mem") or "180G"
    cpus = a.cpus or model_presets.job_setting(job_preset, "cpus") or 8
    env_vars = dict(model_presets.job_setting(job_preset, "env_vars", {}) or {})
    if stand_in:
        # DeepGEMM as for the model this stands in for: DeepSeek uses it, so a GPU node that cannot build its kernels
        # shows up in this quick test, not after the wait for 8 GPUs
        own_dg = (model_presets.job_setting(preset, "env_vars", {}) or {}).get("VLLM_USE_DEEP_GEMM")
        if own_dg is None:
            env_vars.pop("VLLM_USE_DEEP_GEMM", None)
        else:
            env_vars["VLLM_USE_DEEP_GEMM"] = own_dg
    if nodes < 1 or gpus < nodes or gpus % nodes:
        ap.error("%d GPU(s) cannot be spread evenly over %d node(s) (--gpus / --nodes)" % (gpus, nodes))
    per_node = gpus // nodes
    if per_node > model_presets.GPUS_PER_NODE:
        ap.error("%d GPUs on %d node(s) is %d per node; a QUEST H100 node has %d (raise --nodes)"
                 % (gpus, nodes, per_node, model_presets.GPUS_PER_NODE))
    if PARTITION == "gengpu" and minutes > MAX_HOURS * 60:
        ap.error("gengpu allows at most %d hours per job: decide fewer batches per job, or continue a stopped run "
                 "with -- --resume <run folder>" % MAX_HOURS)
    if a.repeatable and nodes > 1:
        ap.error("--repeatable (VLLM_ENABLE_V1_MULTIPROCESSING=0) is for jobs on one node")
    # on stderr, so that --print / --sbatch --print show only the command or the job script
    sys.stderr.write("[MODEL] %s = %s on %d GPU(s)%s%s\n" % (
        key or "(no preset)", preset["hf_id"] or name, preset["gpus"],
        " on %d nodes" % preset["nodes"] if preset.get("nodes", 1) > 1 else "",
        "; needs vLLM >= %s" % preset["min_vllm"] if preset["min_vllm"] else ""))
    if quick:
        sys.stderr.write("[SMOKE] the quick GPU smoke test: %s on %d GPU(s)%s, %s, env %s, %d papers with short "
                         "prompts%s%s\n" % (stand_in or key or name, gpus,
                                            " (%d on each of %d nodes)" % (gpus // nodes, nodes) if nodes > 1 else "",
                                            hhmm(minutes), env, 4 if a.phase in (1, 6) else 3,
                                            " (%s itself is not loaded here: --smoke --full runs it)" % (key or name)
                                            if stand_in else "", pp_note))
    elif gpus != preset["gpus"] or nodes != preset.get("nodes", 1):
        sys.stderr.write("[JOB] %d GPU(s) on %d node(s)\n" % (gpus, nodes))
        if gpus < preset["gpus"]:
            sys.stderr.write("[WARN] fewer GPUs than the preset's %d: the model may not fit (out of memory)\n"
                             % preset["gpus"])
    if nodes > 1:
        sys.stderr.write("[NODES] %d nodes x %d GPU(s): node 0 decides the papers, the other(s) lend their GPUs; each "
                         "output line starts with its node (0: or 1:)\n" % (nodes, per_node))
    if gpus > 8:
        sys.stderr.write("[WARN] %d GPUs: one user may hold 8 at a time on gengpu (this job waits for that)\n" % gpus)
    if time_note:
        sys.stderr.write("[TIME] %s\n" % time_note)

    # ---- a big model's files must be downloaded before its GPUs are held (its jobs do not download) -------------
    if (not quick and not a.print and not a.no_download_check
            and (preset.get("nodes", 1) > 1 or (preset.get("disk_gb") or 0) >= 200)):
        got, missing, snap = model_files(preset)
        if missing:
            sys.exit("[FATAL] %s's files are not all downloaded: %d file(s) missing in %s (%s%s); %.0f of ~%d GB are "
                     "there. Start (or restart) the download and wait until its log ends with that snapshots/ folder, "
                     "then start this again; see README_relevance.md. (--no-download-check: start anyway)"
                     % (preset["hf_id"], len(missing), snap, ", ".join(missing[:4]),
                        ", ..." if len(missing) > 4 else "", got, preset.get("disk_gb") or 0))

    if a.smoke and "--smoke" not in extra:
        extra += ["--smoke"]
    if a.test and not has_flag(extra, "--test"):
        extra += ["--test", a.test]
    if a.prompt is not None and not has_flag(extra, "--prompt"):
        extra += ["--prompt", a.prompt]
    if a.think_more is not None and not has_flag(extra, "--think-more"):
        extra += ["--think-more", str(a.think_more)]
    if not has_flag(extra, "--tp"):
        extra += ["--tp", str(gpus)]
    # relevance_qwen.py takes the nodes from the preset unless told: tell it when they are not 1 or not the preset's
    if (nodes != 1 or (job_preset.get("nodes") or 1) != 1) and not has_flag(extra, "--nodes"):
        extra += ["--nodes", str(nodes)]
    if a.note:
        extra += ["--note", a.note]
    if a.batch:
        if a.phase not in (3, 4):
            ap.error("--batch picks Phase 2 papers: use it with --phase 3 or 4")
        extra += ["--batch", a.batch]

    py = " ".join(shlex.quote(x) for x in ["python3", str(HERE / "relevance_qwen.py"), "--phase", str(a.phase)] + extra)
    exports = (ENV_EXPORTS + "".join("export %s=%s; " % (k, shlex.quote(v)) for k, v in sorted(env_vars.items()))
               + ("export VLLM_ENABLE_V1_MULTIPROCESSING=0; " if a.repeatable else ""))
    inner = "%s%s%scd %s; %s%s" % (activate(env), exports, tools(env), shlex.quote(str(HERE)), PRELOAD, py)
    logs = HERE / "relevance_runs" / "logs"
    if not a.print:
        logs.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = "_batch" + a.batch.replace(",", "-").replace(" ", "") if a.batch else ""
    mtag = "_" + "".join(ch if ch.isalnum() or ch in ".-" else "-" for ch in (key or name.split("/")[-1]))
    if a.smoke:
        tag += "_smoke-full" if a.full else "_smoke"
    log = logs / ("phase%d%s%s_%s.log" % (a.phase, mtag, tag, stamp))
    common = ("--account=%s --partition=%s --gres=gpu:%s:%d --cpus-per-task=%d --mem=%s --time=%s"
              % (ACCOUNT, PARTITION, GPU_TYPE, per_node, cpus, mem, hhmm(minutes)))
    res = ("-N 1 -n 1 " if nodes == 1 else "-N %d --ntasks-per-node=1 " % nodes) + common

    if a.sbatch:
        job = logs / ("phase%d%s%s_%s.sbatch" % (a.phase, mtag, tag, stamp))
        if nodes == 1:
            head = "#SBATCH --nodes=1\n#SBATCH --ntasks=1\n"
            body = inner
        else:                                   # the batch script runs on the first node: srun starts both tasks
            head = "#SBATCH --nodes=%d\n#SBATCH --ntasks-per-node=1\n" % nodes
            body = "srun --ntasks-per-node=1 --gres=gpu:%s:%d --cpus-per-task=%d %s bash -lc %s" % (
                GPU_TYPE, per_node, cpus, MULTI_NODE_SRUN, shlex.quote(inner))
        script = ("#!/bin/bash\n" + "".join("#SBATCH %s\n" % x for x in shlex.split(common))
                  + head + "#SBATCH --job-name=relevance-p%d\n" % a.phase
                  + "\n%s\n" % body)            # the log path may contain spaces: it is given to sbatch below
        if a.print:
            print(script)
            return
        job.write_text(script, encoding="utf-8")
        cmd = "sbatch --output=%s %s" % (shlex.quote(str(log)), shlex.quote(str(job)))
    else:
        cmd = "srun %s%s bash -lc %s" % (res, " " + MULTI_NODE_SRUN if nodes > 1 else "", shlex.quote(inner))
    print(cmd)
    if a.print:
        return
    if a.sbatch:
        r = subprocess.run(cmd, shell=True, check=False)
        if r.returncode:
            sys.exit("[FATAL] sbatch refused the job (its message is above); nothing was queued.")
        print("\nqueued. Watch it with:  squeue -u $USER   and   tail -f %s" % log)
        return
    print("\nlog: %s\n(watch it from another terminal with: tail -f %s)\n" % (log, log), flush=True)
    with open(str(log), "w", encoding="utf-8") as lf:
        p = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                             errors="replace")
        for line in p.stdout:
            echo(line)
            lf.write(line)
            lf.flush()
        p.wait()
    print("\nfinished with return code %d. Log: %s" % (p.returncode, log))
    sys.exit(p.returncode)


if __name__ == "__main__":
    main()
