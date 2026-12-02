import argparse
import subprocess
import time
import requests
import os
import sys
import glob
from datetime import datetime

# ==============================================================================
# FishTex General Benchmark — ROCm_bench_general.py
# System: AMD Ryzen AI Max+ 395 (Strix Halo) | 128GB LPDDR5 | Fedora 43 Server
# Engine: llama.cpp ROCm — ~/llama.cpp/build/bin/llama-server (port 8080)
#
# Structural twin of ROCm_bench_code.py: identical 22-model roster, identical
# base launch flags, identical /v1/models readiness poll and stage-telemetry
# parser. Differences: the 5 general prompts, per-model KV quantisation
# (below), and longer BOOT_TIMEOUT / INFER_TIMEOUT / COOLDOWN, which this suite
# needs for 131072-token contexts.
#
# YaRN fix (mscale_all_dim 1→0) confirmed baked into recompiled ROCm binary.
# HIP_VISIBLE_DEVICES and HSA_OVERRIDE_GFX_VERSION set system-wide via
# /etc/profile.d/rocm-env.sh — not set inline here.
#
# OUTPUT — --out-dir:
#   Accepts `--out-dir <dir>` (default ".") so the master runner can group a
#   whole run into one dated folder. bench_general_ROCm_<timestamp>.md and
#   every per-model error_rocm_*.log are written inside that directory, which
#   is created on demand. All writes are explicit UTF-8.
#
# READINESS:
#   Server readiness is polled via GET /v1/models (HTTP 200 with a non-empty
#   "data" list), NOT /health. The model alias is always sent explicitly in
#   every /v1/chat/completions request body.
#
# KV Cache Strategy — PER MODEL (this suite quantises; the code suite does not):
#   KIMI_LINEAR_MODELS : -ctk/-ctv OMITTED — F16 uncompressed. Kimi-Linear
#                        n_embd_head_v=72 is not divisible by the q8_0 block
#                        size (32); KV quantisation causes a fatal init error.
#   Tess-4.5           : -ctk q4_0 -ctv q4_0 -ctkd q4_0 -ctvd q4_0
#   every other model  : -ctk q8_0 -ctv q8_0
#
# Batch / Sampling — UNIFIED:
#   --ubatch-size 4096 --batch-size 4096, --no-mmap, --jinja, --parallel 1,
#   temperature=0.1, max_tokens=4096, and no --repeat-penalty / --min-p
#   overrides so all four engines benchmark with identical sampling.
#
# STAGE TELEMETRY:
#   llama.cpp reports per-request stage timings in data["timings"]. Each prompt
#   table records prompt_ms, prompt_per_second, predicted_ms and
#   predicted_per_second alongside the wall-clock t/s figure.
# ==============================================================================

TESTING_DIR  = "/mnt/ai_vault/testing"
DOWNLOAD_DIR = os.path.expanduser("~/model_testing/download")
GUFO_MODELS  = os.path.expanduser("~/gufo_sandbox/models")
A1_MODELS    = "/mnt/ai_vault/gufo_test/models"

models = {
    # --------------------------------------------------------------------------
    # SECTION 4 — LEGACY /mnt/ai_vault/testing ROSTER (9 models, context 32768)
    # --------------------------------------------------------------------------
    "granite-4.1-30b-Q6_K": {
        "path":       f"{TESTING_DIR}/granite-4.1-30b-Q6_K.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "granite-4.1-30b-Q8_0": {
        "path":       f"{TESTING_DIR}/granite-4.1-30b-Q8_0.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "Huihui-granite-4.1-30b-abliterated": {
        "path":       f"{TESTING_DIR}/Huihui-granite-4.1-30b-abliterated.i1-Q6_K.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "Mistral-Small-4-119B-2603-UD-Q6_K": {
        "path":       f"{TESTING_DIR}/Mistral-Small-4-119B-2603-UD-Q6_K-00001-of-00004.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "Mistral-Small-4-119B-2603-UD-Q6_K_XL": {
        "path":       f"{TESTING_DIR}/Mistral-Small-4-119B-2603-UD-Q6_K_XL-00001-of-00004.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "Mixtral-8x22B-v0.1-iMat-Q5_K_M": {
        "path":       f"{TESTING_DIR}/Mixtral-8x22B-v0.1-iMat-Q5_K_M-00001-of-00005.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "Phi-3.5-MoE-instruct-Q6_K_L": {
        "path":       f"{TESTING_DIR}/Phi-3.5-MoE-instruct-Q6_K_L.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "Phind-Codefuse-34B-Q6_K": {
        "path":       f"{TESTING_DIR}/Phind-Codefuse-34B.Q6_K.gguf",
        "context":    32768,
        "gpu_layers": 999,
    },
    "WAIDWML-Phi4-8x14B-bf16.Q6_K": {
        "path":       f"{TESTING_DIR}/WAIDWML-Phi4-8x14B-bf16.Q6_K.gguf.part1of2",
        "context":    32768,
        "gpu_layers": 999,
    },

    # --------------------------------------------------------------------------
    # SECTION 2 — T-SERIES (host path ~/model_testing/download, context 131072).
    # Per-model -md / --spec-type / --reasoning flags preserved verbatim from
    # 07 - Testing.txt. T9 cosmos-humanizer is EXCLUDED: it is a standalone
    # llama-diffusion-cli tool, not llama-server.
    # --------------------------------------------------------------------------
    "GLM-4.6V": {
        "path":       f"{DOWNLOAD_DIR}/GLM-4.6V-GGUF/GLM-4.6V-UD-Q5_K_XL-00001-of-00002.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },
    "Hemmingway": {
        "path":       f"{DOWNLOAD_DIR}/bartowski/HemmingwayAI_Hemmingway-1.5-Q6_K_L.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": ["--spec-type", "draft-mtp"],
    },
    "Tess-4.5": {
        "path":       f"{DOWNLOAD_DIR}/migtissera/Tess-4.5-27B-Q8_0.gguf",
        "draft":      f"{DOWNLOAD_DIR}/migtissera/mtp-Tess-4.5-27B-Q8_0.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": ["--spec-type", "draft-mtp"],
    },
    "Qwen3.8-Defiance": {
        "path":       f"{DOWNLOAD_DIR}/ttindall/Qwen3.8-27B-Defiance-Uncensored-Q6_K_P.gguf",
        "draft":      f"{DOWNLOAD_DIR}/ttindall/Qwen3.8-27B-Uncensored-HauhauCS-Aggressive-FastMTP-32K.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": ["--spec-type", "draft-mtp", "--spec-draft-n-max", "3",
                       "--reasoning", "on", "--reasoning-format", "deepseek",
                       "--reasoning-budget", "16384"],
    },
    "Tiel-Coder-35B": {
        "path":       f"{DOWNLOAD_DIR}/peculiar-ragdoll/Tiel-Coder-35B-A3B-MTP-UD-Q6_K_XL.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": ["--spec-type", "draft-mtp", "--spec-draft-n-max", "1",
                       "--spec-draft-p-min", "0.8"],
    },
    "Ornith-1.5-122B": {
        "path":       f"{DOWNLOAD_DIR}/unsloth/UD-Q4_K_XL/Ornith-1.5-122B-UD-Q4_K_XL-00001-of-00003.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },
    "Smaug": {
        "path":       f"{DOWNLOAD_DIR}/abacusai/Smaug-Humanizer-Q8_0.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },
    "GLM-4.5-Iceblink-106B": {
        "path":       f"{DOWNLOAD_DIR}/zerofata_GLM-4.5-Iceblink-106B-A12B-Q5_K_M/"
                      f"zerofata_GLM-4.5-Iceblink-106B-A12B-Q5_K_M-00001-of-00003.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },

    # --------------------------------------------------------------------------
    # SECTION 1 — LAGUNA-S-2.1 GGUFs served through llama.cpp ROCm (host paths
    # under ~/gufo_sandbox/models, NOT the container /models mount).
    # --------------------------------------------------------------------------
    "Laguna-S-2.1-CRACK-Q6": {
        "path":       f"{GUFO_MODELS}/Laguna-S-2.1/Laguna-S-2.1-CRACK-Q6_K-embdQ8.gguf",
        "context":    65536,
        "gpu_layers": 999,
        "extra_args": [],
    },
    "Laguna-S-2.1-UD-Q5_K_XL": {
        "path":       f"{GUFO_MODELS}/Laguna-S-2.1-Unsloth/UD-Q5_K_XL/"
                      f"Laguna-S-2.1-UD-Q5_K_XL-00001-of-00003.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },

    # --------------------------------------------------------------------------
    # SECTION 3 — STANDARD QWEN3.8 GGUFs (context 131072). S1/S2 live under
    # ~/gufo_sandbox/models and A1 under /mnt/ai_vault/gufo_test/models; the
    # container-style /models mount path is expanded to its host equivalent.
    # S3 Qwen3.8-Flash-Next-Uncensored is EXCLUDED (Gufo-only layout).
    # --------------------------------------------------------------------------
    "Huihui-Qwen3.8-27B-Q4": {
        "path":       f"{GUFO_MODELS}/Huihui-Qwen3.8-27B/"
                      f"Huihui-Qwen3.8-27B-abliterated-UD-Q4_K_XL.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },
    "Huihui-Qwen3.8-27B-Q8": {
        "path":       f"{GUFO_MODELS}/Huihui-Qwen3.8-27B/"
                      f"Huihui-Qwen3.8-27B-abliterated-UD-Q8_K_XL.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },
    "Qwen3.8-27B": {
        "path":       f"{A1_MODELS}/Qwen3.8-27B-GGUF/Qwen3.8-27B-UD-Q8_K_XL.gguf",
        "context":    131072,
        "gpu_layers": 999,
        "extra_args": [],
    },
}

# Models requiring F16 KV cache due to architecture constraints.
# Kimi-Linear: n_embd_head_v=72 is not divisible by q8_0 block size (32).
# (No Kimi-Linear GGUF is present in the current 22-model roster; the set is
# retained so one can be re-added without reintroducing the init error.)
KIMI_LINEAR_MODELS = {
    "Kimi-Linear-48B-Q6_K",
    "Kimi-Linear-48B-Q6_K_L",
    "Kimi-Linear-48B-Q8_0",
}

# The only model that takes the four-flag q4_0 decoder-KV set from
# 07 - Testing.txt; everything else uses the plain q8_0 pair.
TIERED_KV_MODEL = "Tess-4.5"


# ------------------------------------------------------------------------------
# HARDWARE CONFIG — unified base flags; timings tuned for long-context runs
# ------------------------------------------------------------------------------
LLAMA_BIN     = os.path.expanduser("~/llama.cpp/build/bin/llama-server")
THREADS       = 16
UBATCH        = 4096
BATCH         = 4096
PORT          = 8080
BOOT_TIMEOUT  = 480
INFER_TIMEOUT = 900
COOLDOWN      = 20
TEMPERATURE   = 0.1
MAX_TOKENS    = 4096


def kv_flags_for(model_alias):
    """Return (cli_flags, human_label) for this model's KV cache strategy.

    - Kimi-Linear: no flags at all -> F16 uncompressed (quantisation is fatal
      on that architecture: n_embd_head_v=72 % q8_0 block size 32 != 0).
    - Tess-4.5: the full q4_0 set, including the -ctkd/-ctvd decoder variants.
    - Everything else: the standard q8_0 pair.
    """
    if model_alias in KIMI_LINEAR_MODELS:
        return [], "F16 uncompressed (Kimi-Linear architecture constraint)"
    if model_alias == TIERED_KV_MODEL:
        return (["-ctk", "q4_0", "-ctv", "q4_0", "-ctkd", "q4_0", "-ctvd", "q4_0"],
                "q4_0 compressed (-ctk/-ctv/-ctkd/-ctvd)")
    return ["-ctk", "q8_0", "-ctv", "q8_0"], "q8_0 compressed"


# ------------------------------------------------------------------------------
# CLI — --out-dir <dir> (default ".") so the master runner can group a whole
#       run into one dated results_YYYY-MM-DD_HHMMSS/ folder.
# ------------------------------------------------------------------------------
def parse_args(argv=None):
    cli = argparse.ArgumentParser(
        prog="ROCm_bench_general.py",
        description="llama.cpp ROCm general benchmark (5 prompts, stage timings).")
    cli.add_argument("--out-dir", default=".",
                     help="Directory for the Markdown report and per-model error "
                          "logs (default: current directory).")
    return cli.parse_args(argv)


ARGS    = parse_args()
OUT_DIR = os.path.abspath(os.path.expanduser(ARGS.out_dir))
os.makedirs(OUT_DIR, exist_ok=True)


# ------------------------------------------------------------------------------
# REPORT & LOG FILES — single flat MD, timestamped, written into OUT_DIR,
#              never overwrites.
# ------------------------------------------------------------------------------
timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
report_file = os.path.join(OUT_DIR, f"bench_general_ROCm_{timestamp}.md")


# ------------------------------------------------------------------------------
# Q5 DOCUMENT — RAG extraction test. Resolved relative to this script's own
# directory, NOT the invoking shell's CWD: the master runner may be launched
# from anywhere while q5_document.txt lives beside this file.
# ------------------------------------------------------------------------------
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))
Q5_DOC_PATH = os.path.join(SCRIPT_DIR, "q5_document.txt")

if os.path.exists(Q5_DOC_PATH):
    with open(Q5_DOC_PATH, "r", encoding="utf-8") as f:
        q5_doc_text = f.read()
else:
    q5_doc_text = "[DOCUMENT TEXT MISSING — create q5_document.txt with PDF text]"


# ------------------------------------------------------------------------------
# BENCHMARK PROMPTS
# ------------------------------------------------------------------------------
prompts = [
    {
        "id":   "Q1_Hedonic_Pricing_Math",
        "text": (
            "Construct a formal hedonic pricing model to estimate the impact of proximity "
            "to a golf course on residential property values. Define the equation using a "
            "spatial fixed-effects approach, explicitly isolating the environmental amenity "
            "value from standard structural characteristics. Explain the assumptions behind "
            "the error term in this specific spatial context."
        ),
    },
    {
        "id":   "Q2_Highest_Best_Use",
        "text": (
            "Assume a 150-acre privately owned golf course is situated within a high-density "
            "urban MSA where residential land values are appreciating at 8% annually. Detail "
            "a step-by-step 'highest and best use' analysis to calculate the opportunity cost "
            "of maintaining the parcel as a golf course versus converting it to high-density "
            "residential zoning. What specific discount rate challenges arise in this valuation?"
        ),
    },
    {
        "id":   "Q3_Geospatial_Data",
        "text": (
            "Compare the methodological limitations of using OpenStreetMap (OSM) polygon data "
            "versus Census TIGER/Line shapefiles when calculating the exact acreage of "
            "recreational land at the county level. Furthermore, why would FHFA housing price "
            "indexes be insufficient on their own to determine the underlying raw land value "
            "of those parcels?"
        ),
    },
    {
        "id":   "Q4_Formatting_Constraints",
        "text": (
            "Write a theoretical abstract (exactly 100 words) about the opportunity cost of "
            "urban land. Immediately following the abstract, provide a LaTeX BibTeX citation "
            "for a theoretical paper on this topic. Crucial Constraints: Do not use any "
            "bracketed sections or 'cite:' tags in the output. The abstract must not contain "
            "the word 'valuation'."
        ),
    },
    {
        "id":   "Q5_Document_Extraction",
        "text": (
            f"DOCUMENT TEXT:\n---\n{q5_doc_text}\n---\n\n"
            "Using strictly the provided document, identify the three main steps of multiple "
            "imputation as defined by the author. Then, referring to the numbered exercise "
            "section at the end of the text, how many extra iterations does the author suggest "
            "running with the mice.mids() function, and what specific algorithmic behavior is "
            "that action meant to evaluate?"
        ),
    },
]


# ------------------------------------------------------------------------------
# MEMORY FLUSH
# ------------------------------------------------------------------------------
def flush_memory():
    try:
        subprocess.run(["sync"], check=False, timeout=10)
        subprocess.run(
            ["sudo", "sh", "-c", "echo 3 > /proc/sys/vm/drop_caches"],
            check=False, timeout=10
        )
    except Exception as e:
        print(f"    [!] Memory flush failed (non-critical): {e}")


# ------------------------------------------------------------------------------
# SERVER READINESS POLL — GET /v1/models (HTTP 200 + non-empty "data" list)
# ------------------------------------------------------------------------------
def wait_for_server(timeout_seconds):
    """Poll GET /v1/models until it answers 200 with a non-empty `data` list.

    /health is deliberately NOT used: it can report "ok" before the model is
    actually registered, which would make the alias-bearing chat requests fail.
    """
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            r = requests.get(f"http://127.0.0.1:{PORT}/v1/models", timeout=2)
            if r.status_code == 200:
                models_served = (r.json() or {}).get("data") or []
                if isinstance(models_served, list) and len(models_served) > 0:
                    return True
        except Exception:
            pass
        time.sleep(2)
    return False


# ------------------------------------------------------------------------------
# VERIFY BINARY
# ------------------------------------------------------------------------------
if not os.path.isfile(LLAMA_BIN):
    print(f"[FATAL] llama-server binary not found at: {LLAMA_BIN}")
    sys.exit(1)


# ------------------------------------------------------------------------------
# REPORT HEADER
# ------------------------------------------------------------------------------
with open(report_file, "w", encoding="utf-8") as f:
    f.write("# FishTex General Benchmark — ROCm\n\n")
    f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write("**System:** AMD Ryzen AI Max+ 395 | 128GB LPDDR5 @ 8000MHz | Fedora 43 Server\n")
    f.write("**Engine:** ROCm — `~/llama.cpp/build/bin/llama-server`\n")
    f.write("**KV Cache:** per model — `-ctk q8_0 -ctv q8_0` (default) | "
            "`-ctk q4_0 -ctv q4_0 -ctkd q4_0 -ctvd q4_0` (Tess-4.5) | "
            "F16 uncompressed (Kimi-Linear)\n")
    f.write("**Batch:** `--ubatch-size 4096 --batch-size 4096` | `--no-mmap` | `--jinja` | `--parallel 1`\n")
    f.write(f"**Sampling:** `temperature={TEMPERATURE}`, `max_tokens={MAX_TOKENS}` "
            f"(default repeat-penalty / min-p)\n")
    f.write("**Readiness:** `GET /v1/models` (HTTP 200 + non-empty `data`)\n")
    f.write(f"**Q5 document:** `{Q5_DOC_PATH}`\n")
    f.write(f"**Output directory:** `{OUT_DIR}`\n")
    f.write(f"**Models queued:** {len(models)}\n\n---\n\n")

print(f"\n{'='*60}")
print(f"  FishTex General Benchmark — ROCm")
print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"  Engine: ROCm | Models: {len(models)} | Prompts: {len(prompts)}")
print(f"  Report: {report_file}")
print(f"{'='*60}")


# ------------------------------------------------------------------------------
# MAIN BENCHMARK LOOP
# ------------------------------------------------------------------------------
for model_alias, model_cfg in models.items():
    model_path = model_cfg["path"]
    context    = model_cfg["context"]
    gpu_layers = model_cfg["gpu_layers"]
    draft_path = model_cfg.get("draft")
    extra_args = list(model_cfg.get("extra_args", []))
    kv_flags, kv_label = kv_flags_for(model_alias)

    print(f"\n{'='*60}")
    print(f"[+] Model: {model_alias}")
    print(f"    Path:    {model_path}")
    print(f"    Context: {context} | GPU Layers: {gpu_layers}")
    print(f"    KV: {kv_label}")
    if draft_path:
        print(f"    Draft (-md): {draft_path}")
    if extra_args:
        print(f"    Extra flags: {' '.join(extra_args)}")
    print(f"{'='*60}")

    if os.path.isfile(model_path):
        actual_path = model_path
    else:
        parent_dir = os.path.dirname(model_path)
        candidates = sorted(glob.glob(os.path.join(parent_dir, "*.gguf")))
        if not candidates:
            print(f"[-] No .gguf files found in {parent_dir} — skipping.")
            with open(report_file, "a", encoding="utf-8") as f:
                f.write(f"## Model: {model_alias}\n\n")
                f.write(f"**SKIPPED** — file not found at `{model_path}`\n\n---\n\n")
            continue
        actual_path = candidates[0]
        print(f"    [i] Using resolved path: {actual_path}")

    server_process = None
    prompts_run    = 0
    tps_list       = []

    try:
        env = os.environ.copy()

        cmd = [
            LLAMA_BIN,
            "-m",            actual_path,
            "--alias",       model_alias,
            "-c",            str(context),
            "-t",            str(THREADS),
            "-ngl",          str(gpu_layers),
            "--parallel",    "1",
            "--flash-attn",  "on",
            "--no-mmap",
            "--jinja",
            "--ubatch-size", str(UBATCH),
            "--batch-size",  str(BATCH),
            # NOTE: --repeat-penalty 1.1 and --min-p 0.05 removed so all four
            # engines benchmark with identical default sampling.
        ]

        # Per-model KV cache strategy (see kv_flags_for): Kimi-Linear gets no
        # -ctk/-ctv at all (F16), Tess-4.5 gets the q4_0 set with the
        # -ctkd/-ctvd decoder variants, everything else gets the q8_0 pair.
        cmd += kv_flags

        # Per-model speculative draft model, then the per-model extras
        # (--spec-type / --spec-draft-n-max / --reasoning ...).
        if draft_path:
            cmd += ["-md", draft_path]
        cmd += extra_args

        cmd += ["--host", "0.0.0.0", "--port", str(PORT)]

        model_error_log = os.path.join(
            OUT_DIR, f"error_rocm_{model_alias.replace(' ', '_')}_{timestamp}.log")

        with open(model_error_log, "w", encoding="utf-8") as err_out:
            server_process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=err_out,
                env=env
            )

        print(f"    Waiting up to {BOOT_TIMEOUT}s for server ready...")
        if not wait_for_server(BOOT_TIMEOUT):
            print(f"[-] Server failed to start within {BOOT_TIMEOUT}s. Check {model_error_log}")
            with open(report_file, "a", encoding="utf-8") as f:
                f.write(f"## Model: {model_alias}\n\n")
                f.write(f"**FAILED** — server did not start within {BOOT_TIMEOUT}s.\n")
                f.write(f"See error log: `{model_error_log}`\n\n---\n\n")
            continue

        print("    Server online (/v1/models ready). Starting benchmark...\n")

        with open(report_file, "a", encoding="utf-8") as f:
            f.write(f"## Model: {model_alias}\n\n")
            f.write(f"- **Context:** {context}\n")
            f.write(f"- **GPU Layers:** {gpu_layers}\n")
            f.write(f"- **Engine:** ROCm\n")
            f.write(f"- **KV Cache:** {kv_label}\n")
            if draft_path:
                f.write(f"- **Draft model:** `{draft_path}`\n")
            if extra_args:
                f.write(f"- **Extra flags:** `{' '.join(extra_args)}`\n")
            f.write(f"- **Started:** {datetime.now().strftime('%H:%M:%S')}\n\n")

        model_start = time.time()

        for idx, p in enumerate(prompts):
            print(f"    -> {p['id']} ({idx+1}/{len(prompts)})...")
            start_time = time.time()

            try:
                res = requests.post(
                    f"http://127.0.0.1:{PORT}/v1/chat/completions",
                    json={
                        "model":       model_alias,
                        "messages":    [{"role": "user", "content": p["text"]}],
                        "temperature": TEMPERATURE,
                        "max_tokens":  MAX_TOKENS,
                    },
                    timeout=INFER_TIMEOUT,
                )
                end_time = time.time()

                if res.status_code == 200:
                    data             = res.json()
                    response_text    = data["choices"][0]["message"]["content"]
                    tokens_generated = data["usage"]["completion_tokens"]
                    prompt_tokens    = data["usage"]["prompt_tokens"]
                    time_taken       = end_time - start_time
                    tps              = tokens_generated / time_taken if time_taken > 0 else 0

                    # llama.cpp stage telemetry: model_alias is sent explicitly so
                    # timings are always present. Only a response that genuinely
                    # omits "timings" (or has no usage block) falls back here.
                    timings        = data.get("timings") or {}
                    prompt_ms      = float(timings.get("prompt_ms", 0.0))
                    prompt_tps     = float(timings.get("prompt_per_second", 0.0))
                    gen_ms         = float(timings.get("predicted_ms", 0.0))
                    gen_tps        = float(timings.get("predicted_per_second", 0.0))
                    prompts_run   += 1
                    tps_list.append(gen_tps)

                    print(f"       Done — prompt {prompt_ms:.0f} ms @ {prompt_tps:.1f} t/s | "
                          f"predicted {gen_ms:.0f} ms @ {gen_tps:.1f} t/s | "
                          f"wall-clock {tps:.1f} t/s "
                          f"({tokens_generated} tokens out / {prompt_tokens} in, "
                          f"{time_taken:.1f}s)")

                    with open(report_file, "a", encoding="utf-8") as f:
                        f.write(f"### {p['id']}\n")
                        f.write("| Metric | Value |\n|--------|-------|\n")
                        f.write(f"| Speed (stage) | {gen_tps:.2f} t/s |\n")
                        f.write(f"| Wall-clock t/s | {tps:.2f} t/s |\n")
                        f.write(f"| prompt_ms | {prompt_ms:.2f} |\n")
                        f.write(f"| prompt_per_second | {prompt_tps:.2f} |\n")
                        f.write(f"| predicted_ms | {gen_ms:.2f} |\n")
                        f.write(f"| predicted_per_second | {gen_tps:.2f} |\n")
                        f.write(f"| Output tokens | {tokens_generated} |\n")
                        f.write(f"| Input tokens | {prompt_tokens} |\n")
                        f.write(f"| Time (wall clock) | {time_taken:.2f}s |\n\n")
                        f.write(f"**Response:**\n\n{response_text}\n\n---\n\n")

                else:
                    print(f"       [-] HTTP {res.status_code} on {p['id']}")
                    with open(report_file, "a", encoding="utf-8") as f:
                        f.write(f"### {p['id']}\n")
                        f.write(f"**ERROR:** HTTP {res.status_code}\n\n---\n\n")

            except requests.exceptions.Timeout:
                elapsed = time.time() - start_time
                print(f"       [-] TIMEOUT after {elapsed:.0f}s on {p['id']}")
                with open(report_file, "a", encoding="utf-8") as f:
                    f.write(f"### {p['id']}\n")
                    f.write(f"**ERROR:** Inference timed out after {INFER_TIMEOUT}s\n\n---\n\n")

            except requests.exceptions.RequestException as e:
                print(f"       [-] Request error on {p['id']}: {e}")
                with open(report_file, "a", encoding="utf-8") as f:
                    f.write(f"### {p['id']}\n")
                    f.write(f"**ERROR:** {e}\n\n---\n\n")

        model_elapsed = time.time() - model_start
        mean_gen_tps  = (sum(tps_list) / len(tps_list)) if tps_list else 0.0
        with open(report_file, "a", encoding="utf-8") as f:
            f.write(f"**Completed prompts:** {prompts_run}/{len(prompts)}\n\n")
            f.write(f"**Mean predicted_per_second:** {mean_gen_tps:.2f} t/s\n\n")
            f.write(f"**Total time for {model_alias}:** {model_elapsed:.1f}s\n\n---\n\n")

    except Exception as e:
        print(f"[-] Unexpected error for {model_alias}: {e}")
        with open(report_file, "a", encoding="utf-8") as f:
            f.write(f"## Model: {model_alias}\n\n")
            f.write(f"**FATAL ERROR:** {e}\n\n---\n\n")

    finally:
        if server_process is not None:
            print("    Shutting down server...")
            server_process.terminate()
            try:
                server_process.wait(timeout=60)
            except subprocess.TimeoutExpired:
                print("    terminate() timed out — sending SIGKILL")
                server_process.kill()
                server_process.wait()
            print("    Flushing memory...")
            flush_memory()
            print(f"    Cooling down {COOLDOWN}s before next model...")
            time.sleep(COOLDOWN)


# ------------------------------------------------------------------------------
# FINAL SUMMARY
# ------------------------------------------------------------------------------
print(f"\n{'='*60}")
print(f"[+] All models complete.")
print(f"    Report: {report_file}")
print(f"    Logs:   {OUT_DIR}")
print(f"{'='*60}\n")

with open(report_file, "a", encoding="utf-8") as f:
    f.write(f"## Run Complete\n\n")
    f.write(f"**Finished:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")