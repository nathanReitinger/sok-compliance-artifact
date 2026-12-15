#!/usr/bin/env python3
"""
model_presets.py -- the models relevance_qwen.py can run, with every setting that differs between models.

  python3 run_on_quest.py --list-models                    # the table of models (no GPU needed)
  python3 run_on_quest.py --phase 1                        # the default model (DEFAULT_MODEL below)
  python3 run_on_quest.py --phase 1 --model qwen3-235b-awq # another model, by its preset name
  python3 relevance_qwen.py --list-models                  # the same table

DEFAULT_MODEL is the model used when you give no --model (a resumed run keeps its own model).
--model also takes a Hugging Face id: the id of a preset picks that preset; any other id runs with the GENERIC
settings below (a warning says so). Better: add a preset for it. Copy one, give it a new name, and check every value
against the model's page on huggingface.co (its README, config.json, generation_config.json and chat template).

Read by relevance_qwen.py (on the GPU node) and by run_on_quest.py (on the login node, whose python3 may be old):
keep this file plain Python 3.6 with no imports.

THE SETTINGS OF A PRESET
  hf_id             the model on huggingface.co (downloaded to /path/to/project/hf_cache the first time)
  about             one line: what it is and why it is here
  disk_gb           size of the weights in GB (the download, and most of the GPU memory)
  gpus              H100s (80 GB each) it runs on, all nodes together; run_on_quest.py asks SLURM for this many. vLLM
                    tensor parallel size = gpus / pipeline_parallel_size (engine; 1 if not given)
  gpu_mem           share of each GPU's memory vLLM may use (weights + the KV cache that holds the chats)
  native_context    max_position_embeddings in the model's config.json (checked when the run starts)
  max_model_len     tokens per chat: the prompt (instructions + examples + the whole paper) + the thinking + the answer
  yarn_from         YaRN rope scaling base, for a model whose makers document YaRN: if max_model_len is more than
                    native_context, the factor is max_model_len / yarn_from. None = no YaRN: max_model_len is then
                    lowered to native_context
  thinking          "switch" = thinks or not (--thinking on|off), "always" = cannot be switched off,
                    "never" = never thinks (an "Instruct" model)
  chat_on           extra arguments for the model's chat template with thinking on  (None: not possible)
  chat_off          extra arguments for the model's chat template with thinking off (None: not possible)
  output            "think_tags" = <think> ... </think> then the answer (Qwen, GLM, DeepSeek, ...). The only format
                    relevance_qwen.py reads (a model that answers in another format, e.g. gpt-oss, needs new code)
  sampling          vLLM sampling for the thinking (the model makers' recommended values). The answer itself is
                    always one of the two phrases; the constrained FALLBACK answers at temperature 0
  think_max_tokens  room for the thinking + the answer; if the thinking runs out of room, the FALLBACK answers
  min_vllm          the oldest vLLM that runs this model (relevance_qwen.py stops early, with the fix, if yours is older)
  engine            extra vLLM LLM(...) arguments for this model, e.g. {"language_model_only": True}
  notes             what to know before you use it
  (added with the Qwen4 and DeepSeek models; the older presets have None / False / {} here, which changes nothing)
  revision          the commit of the model's files on huggingface.co that every run uses (None: the newest). Part of
                    the settings fingerprint, so runs of one version always read the same weights
  env               the conda env the model needs (None: scales). run_on_quest.py uses it unless you give --env
  arch              the model's architecture, which the env's vLLM must know (checked before the model loads; for
                    vLLM nightlies, whose version numbers cannot say it). None: not checked
  prompt_ids        True: the job hands vLLM the token ids of the model's own chat encoder (its tokenizer's
                    apply_chat_template with tokenize=True: Qwen4's encoding code, vLLM's DeepSeek-V4.1 encoder)
                    instead of the prompt's text, which vLLM would tokenize again
  smoke_with        the preset the quick GPU smoke test (run_on_quest.py --smoke: at most 2 GPUs per node, 45 minutes)
                    runs in this model's env, for a model too big for that (None: this model itself)
  nodes             QUEST nodes the model runs on (1, or 2 for 8 GPUs: a QUEST H100 node has 4). With 2, the job runs
                    relevance_qwen.py on both nodes: the first decides the papers, the second only lends its GPUs
  job               SLURM and environment settings of this model's jobs, all optional: {"mem": "700G" (per node),
                    "cpus": 32 (per node), "env_vars": {"NAME": "value"}, "hours": {1: 6, 3: 48} (default time limit
                    of a job, per phase: keys 1, 3, 4 and 5)}. {}: run_on_quest.py's defaults (180G, 8 cores; 3 / 24
                    / 24 / 6 hours in Phases 1 / 3 / 4 / 5; with no key 5, Phase 5 takes at least the key 1 hours)
  (added 2026-12-10)
  think_more        THINK MORE in relevance_qwen.py (budget forcing): a model that ends its thinking before this many
                    tokens is told "Wait" and thinks on (at most 6 times per paper). None = off. The presets
                    "<name>-thinkmore" (THINK_MORE_PRESETS below) are their base preset with THINK_MORE_TOKENS here:
                    the same model, files and settings, thinking longer. Their runs are models of their own
                    (ML-model-used "<model> [think-more N]"); --think-more N sets another amount for any preset
"""

NEW_ENV = "vllm-new"   # the conda env of README_relevance.md ("A model that needs a newer vLLM") for Qwen4 and DeepSeek

DEFAULT_MODEL = "qwen3.8-27b"

PRESETS = {
    "qwen3.8-27b": {
        "hf_id": "Qwen/Qwen3.8-27B",
        "about": "Qwen3.8-27B (Qwen, 2026): dense 27B, BF16, Apache-2.0, reads 262,144 tokens natively (whole papers, "
                 "no YaRN); the newer, stronger model",
        "disk_gb": 56,
        "gpus": 4,
        "gpu_mem": 0.90,
        "native_context": 262144,
        "max_model_len": 262144,
        "yarn_from": None,
        "thinking": "switch",
        # reasoning_effort: xhigh (Qwen's default; the deepest thinking), medium or low (any other value is an error).
        # preserve_thinking False: the 10 few-shot example answers are shown as plain answers. Qwen's default (True)
        # would show each one after an empty <think></think> block, i.e. 10 examples of answering without thinking.
        "chat_on": {"enable_thinking": True, "reasoning_effort": "xhigh", "preserve_thinking": False},
        "chat_off": {"enable_thinking": False, "preserve_thinking": False},
        "output": "think_tags",
        # Qwen's thinking-mode values from the model card
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 0.0,
                     "repetition_penalty": 1.0},
        "think_max_tokens": 32768,
        "min_vllm": "0.17.0",
        # text only: the vision part of the model is not loaded. The CUDA-graph cap avoids a known start-up error of
        # models with linear-attention layers (relevance_qwen.py lowers it to --concurrency if that is smaller).
        # Prefix caching off: vLLM's own default for models with linear-attention layers (for them it is experimental)
        "engine": {"language_model_only": True, "compilation_config": {"max_cudagraph_capture_size": 16},
                   "enable_prefix_caching": False},
        "notes": "vLLM 0.23 (your scales env) has its own config for this model, so transformers 4.57 is enough; "
                 "thinking on: the prompt ends with <think> and the model thinks first",
        "revision": None,
        "env": None,
        "arch": None,
        "prompt_ids": False,
        "smoke_with": None,
        "nodes": 1,
        "job": {},
    },
    "qwen4-35b-a3b-fp8": {
        "hf_id": "Qwen/Qwen4-35B-A3B-FP8",
        "about": "Qwen4-35B-A3B (Qwen, 2026-12-03), Qwen's own FP8 weights (block FP8 experts and n-gram table, the "
                 "rest BF16): MoE 35B, 3B active, + a 20B n-gram table in the job's RAM; Apache-2.0; 1,048,576 tokens "
                 "natively; fits ONE H100 (vLLM's H100 recipe)",
        "disk_gb": 60,
        "gpus": 1,
        "gpu_mem": 0.90,
        "native_context": 1048576,
        "max_model_len": 262144,
        "yarn_from": None,
        "thinking": "switch",
        # Qwen4's efforts: xhigh, high (its default), low, off (no 'medium'). The effort arrives as a first system
        # line, 'Reasoning effort is set to xhigh.'; the prompt ends with a bare '<think>' (no newline).
        # preserve_thinking changes nothing here (the examples carry no reasoning): Qwen4 always shows an earlier
        # answer as '<think></think>answer'.
        "chat_on": {"enable_thinking": True, "reasoning_effort": "xhigh", "preserve_thinking": False},
        "chat_off": {"enable_thinking": False, "preserve_thinking": False},
        "output": "think_tags",
        # the model card's thinking-mode values ("Best Practices")
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 0.0,
                     "repetition_penalty": 1.0},
        "think_max_tokens": 32768,
        "min_vllm": None,                      # needs a vLLM nightly of 2026-12-04 or later: checked by arch below
        # text only; prefix caching off (open vLLM issues for this hybrid model); BF16 KV cache (vLLM's default; the
        # recipe's nvfp4 only saves memory); no MTP draft head, no expert parallelism
        "engine": {"language_model_only": True, "compilation_config": {"max_cudagraph_capture_size": 16},
                   "enable_prefix_caching": False},
        "notes": "env vllm-new (a vLLM nightly, torch 2.14, transformers 5.25.1, tiktoken; README_relevance.md); its "
                 "tokenizer is Qwen's chat encoder (trust_remote_code), so the prompts go to vLLM as token ids, "
                 "checked against that encoder; 1 GPU",
        "revision": "96ea0a8503cae69ab63ba4710bce595e50d2998e",     # main on 2026-12-08 (after the 12-07 MTP update)
        "env": NEW_ENV,
        "arch": "Qwen4MoeForConditionalGeneration",
        "prompt_ids": True,
        "smoke_with": None,
        "nodes": 1,
        # VLLM_USE_DEEP_GEMM 0: vLLM's ready-made FP8 kernels instead of DeepGEMM's, which are built when the job
        # starts and need a CUDA compiler (QUEST's GPU nodes have none). The answers do not depend on it
        "job": {"env_vars": {"VLLM_ENGINE_READY_TIMEOUT_S": "3600", "VLLM_USE_DEEP_GEMM": "0"}},
    },
    "qwen4-35b-a3b": {
        "hf_id": "Qwen/Qwen4-35B-A3B",
        "about": "Qwen4-35B-A3B, Qwen's BF16 weights (the same model as qwen4-35b-a3b-fp8, unquantized): 72.7 GB of "
                 "weights on the GPUs, so 2 H100s, + a 41 GB n-gram table in the job's RAM",
        "disk_gb": 114,
        "gpus": 2,
        "gpu_mem": 0.90,
        "native_context": 1048576,
        "max_model_len": 262144,
        "yarn_from": None,
        "thinking": "switch",
        "chat_on": {"enable_thinking": True, "reasoning_effort": "xhigh", "preserve_thinking": False},
        "chat_off": {"enable_thinking": False, "preserve_thinking": False},
        "output": "think_tags",
        "sampling": {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 0.0,
                     "repetition_penalty": 1.0},
        "think_max_tokens": 32768,
        "min_vllm": None,
        "engine": {"language_model_only": True, "compilation_config": {"max_cudagraph_capture_size": 16},
                   "enable_prefix_caching": False},
        "notes": "as qwen4-35b-a3b-fp8, on 2 GPUs (tensor parallel 2: no H100 report for this model yet; an NCCL "
                 "start-up error was reported at TP 4 on A100s). The FP8 preset is the one vLLM's H100 recipe runs",
        "revision": "c93e56b88723044caa5fb44d752795e41f7a0cc8",     # main on 2026-12-08
        "env": NEW_ENV,
        "arch": "Qwen4MoeForConditionalGeneration",
        "prompt_ids": True,
        "smoke_with": "qwen4-35b-a3b-fp8",
        "nodes": 1,
        "job": {"env_vars": {"VLLM_ENGINE_READY_TIMEOUT_S": "3600", "VLLM_USE_DEEP_GEMM": "0"}},
    },
    "deepseek-v4.1-flash-1017": {
        "hf_id": "deepseek-ai/DeepSeek-V4.1-Flash-1017",
        "about": "DeepSeek-V4.1-Flash, checkpoint 1017 (DeepSeek, 2026-10-17; MIT): MoE, 552B + 196B of n-gram "
                 "(Engram) tables, 16B active; MXFP4 experts, FP8 rest; 1,048,576 tokens natively. Needs 8 H100s, "
                 "i.e. 2 QUEST nodes of 4 (EXPERIMENTAL: no one has run it on 2 nodes of H100s yet)",
        "disk_gb": 511,
        "gpus": 8,
        "gpu_mem": 0.90,
        "native_context": 1048576,
        "max_model_len": 262144,
        "yarn_from": None,                     # its config.json has its own YaRN (factor 16 over 65,536): nothing to add
        "thinking": "switch",
        # thinking: the prompt starts '<｜System｜>Reasoning Effort: 100 (range 1-100, ...)' and ends
        # '<｜Assistant｜><think>'. 100 = DeepSeek's 'max' (the setting of the published comparisons with GPT-6 Luna);
        # a number, because the vLLM releases and the model's template map 'high' / 'xhigh' differently. Thinking off
        # ('chat' mode) ends the prompt '<｜Assistant｜></think>'. The 10 few-shot answers are shown as
        # '<｜Assistant｜></think>answer' (DeepSeek's own format for earlier answers)
        "chat_on": {"enable_thinking": True, "reasoning_effort": 100},
        "chat_off": {"enable_thinking": False},
        "output": "think_tags",
        # the 1017 model card: temperature 1.0, top_p 1.0 (no top_k, min_p or penalties)
        "sampling": {"temperature": 1.0, "top_p": 1.0},
        # more room than the Qwen models (32,768): DeepSeek advises 256K+ tokens of output at max effort; 65,536 keeps
        # whole papers (up to ~62K tokens) + the thinking within 262,144 and a chunk of papers within ~45 minutes
        "think_max_tokens": 65536,
        "min_vllm": "0.35.0rc1",               # 0.35.0 or a nightly after it (the H100 kernels); also checked by arch
        # vLLM's H100 recipe (tokenizer mode, Engram tables in the job's RAM, 4,096 batched tokens, text only), on 2
        # nodes: tensor parallel 4 on each node x pipeline parallel 2 (vLLM's advice for 2 nodes; layers 0-19 on the
        # first node, 20-39 on the second: no layer of the second needs the first's caches). No 'SWA bounded replay':
        # with it the second pipeline stage stops at start-up (vLLM issues #72508, #68906; fix PR #72986 not merged).
        # The stock FlashMLA decode (FLASHMLA_SPARSE_DSV41): vLLM's newer H100 decode (#66497, the default without
        # this setting) is faster but was checked only on one 8-GPU node, and on the main branch (the nightly of env
        # vllm-new) it is still changing for pipeline stages (#71695). To try it: --engine-json
        # '{"attention_config": {}}' (a change of settings: its own fingerprint)
        "engine": {"tokenizer_mode": "deepseek_v41", "language_model_only": True, "max_num_batched_tokens": 4096,
                   "engram_config": {"cpu_offload": True}, "pipeline_parallel_size": 2,
                   "attention_config": {"backend": "FLASHMLA_SPARSE_DSV41"}, "swa_bounded_replay": False},
        "notes": "env vllm-new with the CUDA compiler (README_relevance.md; DeepSeek's kernels are built when the job "
                 "starts); 511 GB to download BEFORE the first job (run_on_quest.py does not start it while a file of "
                 "the commit is missing; check the space first: checkstorage ALLOCATION_ID); the prompts go to vLLM as the "
                 "token ids of vLLM's DeepSeek-V4.1 encoder (it gives text that looks like a chat token to the model "
                 "as plain text). Start with run_on_quest.py --smoke (2 nodes x 2 GPUs, a smaller model in the same "
                 "layout: does a 2-node job work?), then --smoke --full (the model itself on 2 x 4 GPUs)",
        "revision": "08c8657f02291e11b6f6b63e0e16014f8e748518",     # main on 2026-11-10 (weights of 2026-10-17 + template)
        "env": NEW_ENV,
        "arch": "DeepseekV41ForCausalLM",
        "prompt_ids": True,
        "smoke_with": "qwen4-35b-a3b-fp8",
        "nodes": 2,
        # mem and cpus per node: the first node keeps the Engram tables in its RAM (~189 GiB, pinned; their layers 1
        # and 14 are in the first pipeline stage) next to its 4 GPU workers. HF_HUB_OFFLINE: the job never downloads
        # (511 GB while 8 GPUs wait); VLLM_PP_LAYER_PARTITION: the 20 + 20 split above, written out
        "job": {"mem": "700G", "cpus": 32, "hours": {1: 6, 3: 48, 4: 48},
                "env_vars": {"VLLM_ENGINE_READY_TIMEOUT_S": "3600", "HF_HUB_OFFLINE": "1",
                             "VLLM_PP_LAYER_PARTITION": "20,20"}},
    },
    "qwen3-235b-awq": {
        "hf_id": "QuixiAI/Qwen3-235B-A22B-AWQ",
        "about": "Qwen3-235B-A22B (April 2025), 4-bit AWQ: the model of your mtd7.py and of the first v1 runs",
        "disk_gb": 124,
        "gpus": 4,
        "gpu_mem": 0.90,
        "native_context": 40960,
        "max_model_len": 131072,
        "yarn_from": 32768,
        "thinking": "switch",
        "chat_on": {"enable_thinking": True},
        "chat_off": {"enable_thinking": False},
        "output": "think_tags",
        # Qwen's thinking-mode values; presence_penalty 1.5 is Qwen's advice for quantized models (AWQ, FP8)
        "sampling": {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 1.5},
        "think_max_tokens": 8192,
        "min_vllm": "0.8.5",
        "engine": {},
        "notes": "Qwen documents 32,768 tokens natively (config.json: 40,960); YaRN factor 4 (Qwen's documented "
                 "setting) stretches it to 131,072",
        "revision": None,
        "env": None,
        "arch": None,
        "prompt_ids": False,
        "smoke_with": "qwen3.8-27b",
        "nodes": 1,
        "job": {},
    },
}

# A Hugging Face id that is not a preset runs with these (Qwen3-style) settings; native_context then comes from the
# model's config.json, and a paper longer than that is cut (no YaRN for a model without a preset).
GENERIC = {
    "hf_id": None,
    "about": "a model without a preset (generic Qwen3-style settings)",
    "disk_gb": None,
    "gpus": 4,
    "gpu_mem": 0.90,
    "native_context": None,
    "max_model_len": 131072,
    "yarn_from": None,
    "thinking": "switch",
    "chat_on": {"enable_thinking": True},
    "chat_off": {"enable_thinking": False},
    "output": "think_tags",
    "sampling": {"temperature": 0.6, "top_p": 0.95, "top_k": 20, "min_p": 0.0, "presence_penalty": 1.5},
    "think_max_tokens": 8192,
    "min_vllm": None,
    "engine": {},
    "notes": "check its chat template, context and recommended sampling, then add a preset",
    "revision": None,
    "env": None,
    "arch": None,
    "prompt_ids": False,
    "smoke_with": None,
    "nodes": 1,
    "job": {},
    "think_more": None,
}

# THINK MORE presets: "<base>-thinkmore" = the base preset with think_more THINK_MORE_TOKENS. For scale (median tokens
# of thinking + answer, v1 runs of 2026-12-09/10): Qwen3.8 ~300 on Phase 1 and ~110-140 on Phase 2 papers; Qwen4
# ~90-145 and ~30; DeepSeek-V4.1 ~50 on Phase 2 papers. A smoke_with of the base becomes that preset's -thinkmore
# twin, so the quick smoke test thinks longer too.
THINK_MORE_TOKENS = 1000
THINK_MORE_PRESETS = ("qwen3.8-27b", "qwen4-35b-a3b-fp8", "deepseek-v4.1-flash-1017")
for _key in list(PRESETS):
    PRESETS[_key].setdefault("think_more", None)
for _key in THINK_MORE_PRESETS:
    _p = dict(PRESETS[_key])
    _p["think_more"] = THINK_MORE_TOKENS
    _p["about"] = "%s, THINKING LONGER (think-more %d: told 'Wait' when it ends its thinking sooner)" % (
        _key, THINK_MORE_TOKENS)
    _p["notes"] = "as %s (the same model, files, env and settings) + think-more %d%s" % (
        _key, THINK_MORE_TOKENS, ": " + PRESETS[_key]["notes"] if PRESETS[_key].get("notes") else "")
    if _p.get("smoke_with"):
        _p["smoke_with"] = _p["smoke_with"] + "-thinkmore"
    PRESETS[_key + "-thinkmore"] = _p
del _key, _p

KEYS = list(GENERIC.keys())
JOB_KEYS = ("mem", "cpus", "env_vars", "hours")
GPUS_PER_NODE = 4      # a QUEST H100 node (gengpu): 4 x H100 80 GB; you may hold 8 GPUs at a time (2 nodes)
# vLLM engine settings that relevance_qwen.py sets itself (from gpus, nodes, revision, max_model_len, --concurrency):
# neither a preset's engine nor --engine-json may set them
ENGINE_FIXED = ("tensor_parallel_size", "nnodes", "node_rank", "master_addr", "master_port",
                "distributed_executor_backend", "model", "tokenizer", "revision", "tokenizer_revision",
                "max_model_len", "max_num_seqs")


def find(name):
    """(preset name, settings) for a preset name or the hf_id of a preset (case ignored); (None, None) if none."""
    want = (name or "").strip().lower()
    for key, p in PRESETS.items():
        if want == key.lower() or want == str(p.get("hf_id") or "").lower():
            return key, p
    return None, None


def version_tuple(v):
    """A version as numbers that compare correctly: '0.11.2' -> (0, 11, 2, 0); '0.8.4+cu118' -> (0, 8, 4, 0);
    '0.12.0rc1' and '0.12.0.dev3' -> (0, 12, 0, -1) (older than 0.12.0); '0.8.5.post1' -> (0, 8, 5, 1);
    '' or None -> ()."""
    text = str(v or "").strip().split("+")[0]           # '+cu118' and the like: the build, not the version
    nums, rank = [], 0
    for part in text.split("."):
        digits = ""
        for ch in part:
            if not ch.isdigit():
                break
            digits += ch
        rest = part[len(digits):]
        if digits:
            nums.append(int(digits))
        if rest or not digits:                          # 'rc1', 'dev3', 'post1', 'a2', ...: the version ends here
            rank = 1 if rest.startswith("post") else -1 if rest else 0
            break
    if not nums:
        return ()
    nums = (nums + [0, 0, 0])[:3]
    return tuple(nums) + (rank,)


def _whole(x, low=1):
    return isinstance(x, int) and not isinstance(x, bool) and x >= low


def problems():
    """Mistakes in PRESETS (missing settings, wrong types, impossible values) as a list of sentences; [] if none."""
    out = []
    if DEFAULT_MODEL not in PRESETS:
        out.append("DEFAULT_MODEL %r is not a preset" % DEFAULT_MODEL)
    for key, p in PRESETS.items():
        if not isinstance(p, dict):
            out.append("%s: is not a {...} of settings" % key)
            continue
        missing = [k for k in KEYS if k not in p]
        extra = [k for k in p if k not in KEYS]
        if missing:
            out.append("%s: missing %s" % (key, ", ".join(missing)))
        if extra:
            out.append("%s: unknown setting(s) %s" % (key, ", ".join(extra)))
        if missing:
            continue
        bad = len(out)
        if not isinstance(p["hf_id"], str) or "/" not in p["hf_id"]:
            out.append("%s: hf_id must be a Hugging Face id like 'Org/Name'" % key)
        for k in ("gpus", "max_model_len", "think_max_tokens"):
            if not _whole(p[k]):
                out.append("%s: %s must be a whole number >= 1" % (key, k))
        for k in ("native_context", "yarn_from"):
            if p[k] is not None and not _whole(p[k]):
                out.append("%s: %s must be a whole number >= 1 or None" % (key, k))
        if isinstance(p["gpu_mem"], bool) or not isinstance(p["gpu_mem"], (int, float)) or not 0 < p["gpu_mem"] <= 1:
            out.append("%s: gpu_mem must be a share between 0 and 1, e.g. 0.90" % key)
        for k in ("sampling", "engine"):
            if not isinstance(p[k], dict):
                out.append("%s: %s must be a {...} (may be {})" % (key, k))
        for k in ("chat_on", "chat_off"):
            if p[k] is not None and not isinstance(p[k], dict):
                out.append("%s: %s must be a {...} or None" % (key, k))
        if p["thinking"] not in ("switch", "always", "never"):
            out.append("%s: thinking must be switch, always or never" % key)
        if p["output"] != "think_tags":
            out.append("%s: output must be think_tags (the only answer format relevance_qwen.py reads)" % key)
        if len(out) > bad:
            continue                                    # the checks below need the values above to be right
        if p["thinking"] == "switch" and (p["chat_on"] is None or p["chat_off"] is None):
            out.append("%s: thinking 'switch' needs both chat_on and chat_off" % key)
        if p["thinking"] == "always" and p["chat_on"] is None:
            out.append("%s: thinking 'always' needs chat_on (may be {})" % key)
        if p["thinking"] == "never" and p["chat_off"] is None:
            out.append("%s: thinking 'never' needs chat_off (may be {})" % key)
        if p["max_model_len"] <= p["think_max_tokens"] + 4096:
            out.append("%s: max_model_len leaves no room for a paper after think_max_tokens" % key)
        if p["native_context"] and p["max_model_len"] > p["native_context"] and not p["yarn_from"]:
            out.append("%s: max_model_len is more than native_context but yarn_from is None" % key)
        out += _newer_problems(key, p)
    return out


def _is_hex40(x):
    return isinstance(x, str) and len(x) == 40 and all(c in "0123456789abcdef" for c in x)


def _newer_problems(key, p):
    """The checks of the settings added with the Qwen4 and DeepSeek presets (revision ... job)."""
    out = []
    if p["revision"] is not None and not _is_hex40(p["revision"]):
        out.append("%s: revision must be None or a full 40-character commit id" % key)
    for k in ("env", "arch"):
        if p[k] is not None and (not isinstance(p[k], str) or not p[k] or " " in p[k]):
            out.append("%s: %s must be None or a name without spaces" % (key, k))
    if not isinstance(p["prompt_ids"], bool):
        out.append("%s: prompt_ids must be True or False" % key)
    if not _whole(p["nodes"]):
        out.append("%s: nodes must be a whole number >= 1" % key)
    elif _whole(p["gpus"]) and p["gpus"] % p["nodes"]:
        out.append("%s: gpus (%s) must be a multiple of nodes (%s)" % (key, p["gpus"], p["nodes"]))
    elif _whole(p["gpus"]) and p["gpus"] // p["nodes"] > GPUS_PER_NODE:
        out.append("%s: %s GPUs on %s node(s) is more than the %s GPUs of a QUEST H100 node (raise nodes)"
                   % (key, p["gpus"], p["nodes"], GPUS_PER_NODE))
    pp = p["engine"].get("pipeline_parallel_size", 1) if isinstance(p["engine"], dict) else 1
    if not _whole(pp):
        out.append("%s: engine pipeline_parallel_size must be a whole number >= 1" % key)
    elif _whole(p["gpus"]) and p["gpus"] % pp:
        out.append("%s: gpus (%s) must be a multiple of pipeline_parallel_size (%s)" % (key, p["gpus"], pp))
    for k in ENGINE_FIXED:
        if isinstance(p["engine"], dict) and k in p["engine"]:
            out.append("%s: engine must not set %s (relevance_qwen.py sets it)" % (key, k))
    sw = p["smoke_with"]
    if sw is None and _whole(p["nodes"]) and p["nodes"] > 1:
        out.append("%s: a model on %s nodes needs smoke_with (the quick smoke test runs at most 2 GPUs per node)"
                   % (key, p["nodes"]))
    if sw is not None:
        other = PRESETS.get(sw)
        if sw == key or other is None:
            out.append("%s: smoke_with must be the name of another preset" % key)
        elif other.get("smoke_with") is not None:
            out.append("%s: smoke_with %s has a smoke_with of its own (one step only)" % (key, sw))
        elif other.get("env") != p["env"]:
            out.append("%s: smoke_with %s must use the same env (%s, not %s): the smoke test checks this model's env"
                       % (key, sw, p["env"] or "scales", other.get("env") or "scales"))
        elif other.get("nodes") != 1:
            out.append("%s: smoke_with %s must be a model of one node" % (key, sw))
    tm = p.get("think_more")
    if tm is not None and not _whole(tm):
        out.append("%s: think_more must be None or a whole number of tokens >= 1" % key)
    elif tm and _whole(p["think_max_tokens"]) and tm >= p["think_max_tokens"]:
        out.append("%s: think_more (%s) must be less than think_max_tokens (%s), the room for the thinking + answer"
                   % (key, tm, p["think_max_tokens"]))
    job = p["job"]
    if not isinstance(job, dict):
        out.append("%s: job must be a {...} (may be {})" % key)
        return out
    extra = [k for k in job if k not in JOB_KEYS]
    if extra:
        out.append("%s: job has unknown setting(s) %s (known: %s)" % (key, ", ".join(extra), ", ".join(JOB_KEYS)))
    if "mem" in job and not (isinstance(job["mem"], str) and job["mem"][:-1].isdigit() and job["mem"][-1] in "MGT"):
        out.append("%s: job mem must be like '700G'" % key)
    if "cpus" in job and not _whole(job["cpus"]):
        out.append("%s: job cpus must be a whole number >= 1" % key)
    if "env_vars" in job and not (isinstance(job["env_vars"], dict) and all(
            isinstance(k, str) and k.replace("_", "").isalnum() and isinstance(v, str)
            for k, v in job["env_vars"].items())):
        out.append("%s: job env_vars must be {\"NAME\": \"value\", ...} (both text)" % key)
    if "hours" in job and not (isinstance(job["hours"], dict) and all(
            k in (1, 3, 4, 5) and _whole(v) and v <= 48 for k, v in job["hours"].items())):
        out.append("%s: job hours must be {1: <hours>, 3: <hours>, 4: <hours>, 5: <hours>} (at most 48, gengpu's "
                   "limit)" % key)
    return out


def job_setting(p, name, default=None):
    """One of a preset's job settings (mem, cpus, env_vars, hours), or default."""
    job = p.get("job") if isinstance(p, dict) else None
    return job.get(name, default) if isinstance(job, dict) else default


def table():
    """The presets as text, for --list-models (a preset with mistakes is named, and the mistakes listed at the end)."""
    lines = ["MODELS (model_presets.py)   default: %s   pick one with --model <name>" % DEFAULT_MODEL, ""]
    for key, p in PRESETS.items():
        try:
            ctx = "%s tokens" % format(p["max_model_len"], ",")
            if p["native_context"] and p["max_model_len"] > p["native_context"] and p["yarn_from"]:
                ctx += " (YaRN, factor %g)" % (float(p["max_model_len"]) / p["yarn_from"])
            think = {"switch": "on/off", "always": "always", "never": "never"}.get(p["thinking"], p["thinking"])
            where = "%s GPU(s)" % p["gpus"] if p["nodes"] == 1 else "%s GPUs on %s nodes" % (p["gpus"], p["nodes"])
            vllm = (">= %s" % p["min_vllm"] if p["min_vllm"] else
                    "that knows %s (a nightly)" % p["arch"] if p["arch"] else ">= ?")
            block = ["%s %s" % ("*" if key == DEFAULT_MODEL else " ", key),
                     "      %s" % p["hf_id"],
                     "      %s" % p["about"],
                     "      %s, ~%s GB, context %s, thinking %s, vLLM %s"
                     % (where, p["disk_gb"] or "?", ctx, think, vllm),
                     "      env %s%s%s" % (p["env"] or "scales",
                                           ", files of commit %s" % p["revision"][:12] if p["revision"] else "",
                                           ", quick smoke test with %s" % p["smoke_with"] if p["smoke_with"] else "")]
            if p.get("think_more"):
                block.append("      THINK MORE: at least %s tokens of thinking (relevance_qwen.py, THINK MORE)"
                             % format(p["think_more"], ","))
            if p.get("notes"):
                block.append("      note: %s" % p["notes"])
        except (KeyError, TypeError, ValueError, AttributeError):
            block = ["  %s   (this preset has mistakes: see PROBLEMS below)" % key]
        lines += block + [""]
    bad = problems()
    if bad:
        lines.append("PROBLEMS IN model_presets.py: " + "; ".join(bad))
    return "\n".join(lines)


if __name__ == "__main__":
    print(table())
