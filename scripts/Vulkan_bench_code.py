import argparse
import subprocess
import time
import requests
import os
import sys
import glob
from datetime import datetime

# ==============================================================================
# FishTex Code Benchmark — Vulkan_bench_code.py
# System: AMD Ryzen AI Max+ 395 (Strix Halo) | 128GB LPDDR5 | Fedora 43 Server
# Engine: llama.cpp Vulkan — ~/llama.cpp/build-vulkan/bin/llama-server (port 8080)
#
# Run this AFTER ROCm_bench_code.py has fully completed and cooled down.
# Do not run both simultaneously — port 8080 is shared.
#
# YaRN fix (mscale_all_dim 1→0) confirmed baked into recompiled Vulkan binary.
#
# DEVICE ROUTING:
#   vulkan0 = NVIDIA GeForce RTX 3060 Ti (8GB) — discrete GPU on Thunderbolt
#   vulkan1 = AMD Radeon 8060S / Strix Halo (128GB) — the target device
#   Every model is launched with "--device vulkan1" so nothing lands on the
#   Thunderbolt RTX 3060 Ti.
#
# OUTPUT — --out-dir:
#   Accepts `--out-dir <dir>` (default ".") so the master runner can group a
#   whole run into one dated folder. Both bench_code_Vulkan_<timestamp>.md and
#   every per-model error_vulkan_*.log are written inside that directory, which
#   is created on demand.
#
# READINESS:
#   Server readiness is polled via GET /v1/models (HTTP 200 with a non-empty
#   "data" list), NOT /health. The model alias is always sent explicitly in
#   every /v1/chat/completions request body.
#
# KV Cache Strategy — LIGHTWEIGHT / F16 UNCOMPRESSED:
#   -ctk and -ctv flags REMOVED ENTIRELY from this script, including the
#   per-model -ctk/-ctv (-ctkd/-ctvd) sets listed in 07 - Testing.txt for
#   Tess-4.5, Qwen3.8-Defiance and Tiel-Coder-35B. Uncompressed F16 KV
#   eliminates compute overhead and minimises Time-To-First-Token (TTFT);
#   128GB RAM — no need to compress. It also happens to satisfy the
#   Kimi-Linear architecture constraint (n_embd_head_v=72 is incompatible with
#   the q8_0 block size). Per-model -md / --spec-type / --reasoning flags ARE
#   preserved (see "extra_args" per model).
#
# Batch Strategy — UNIFIED:
#   --ubatch-size 4096 --batch-size 4096 (matched to the ROCm and general
#   suites). --no-mmap and --jinja are always applied.
#
# SAMPLING — IDENTICAL ACROSS ALL 4 ENGINES:
#   temperature=0.1, max_tokens=4096. --repeat-penalty 1.1 and --min-p 0.05
#   are REMOVED so llama-rocm/llama-vulkan/gufo/gufo-laguna all run defaults.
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
    # SECTION 1 — LAGUNA-S-2.1 GGUFs served through llama.cpp Vulkan (host paths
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


# ------------------------------------------------------------------------------
# HARDWARE CONFIG — unified strategy (identical base flags across llama engines)
# ------------------------------------------------------------------------------
LLAMA_BIN     = os.path.expanduser("~/llama.cpp/build-vulkan/bin/llama-server")
DEVICE        = "vulkan1"   # Strix Halo Radeon 8060S — never the TB4 RTX 3060 Ti
THREADS       = 16
UBATCH        = 4096
BATCH         = 4096
PORT          = 8080
BOOT_TIMEOUT  = 420
INFER_TIMEOUT = 300
COOLDOWN      = 15
TEMPERATURE   = 0.1
MAX_TOKENS    = 4096


# ------------------------------------------------------------------------------
# CLI — --out-dir <dir> (default ".") so the master runner can group a whole
#       run into one dated results_YYYY-MM-DD_HHMMSS/ folder.
# ------------------------------------------------------------------------------
def parse_args(argv=None):
    cli = argparse.ArgumentParser(
        prog="Vulkan_bench_code.py",
        description="llama.cpp Vulkan code benchmark (3 prompts, stage timings).")
    cli.add_argument("--out-dir", default=".",
                     help="Directory for the Markdown report and per-model error "
                          "logs (default: current directory).")
    return cli.parse_args(argv)


ARGS    = parse_args()
OUT_DIR = os.path.abspath(os.path.expanduser(ARGS.out_dir))
os.makedirs(OUT_DIR, exist_ok=True)


# ------------------------------------------------------------------------------
# REPORT FILE — single flat MD, timestamped, written into OUT_DIR, never overwrites
# ------------------------------------------------------------------------------
timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
report_file = os.path.join(OUT_DIR, f"bench_code_Vulkan_{timestamp}.md")


# ------------------------------------------------------------------------------
# CODING PROMPTS — identical to ROCm script for clean comparison
# ------------------------------------------------------------------------------
prompts = [
    {
        "id":   "R_1_Spatial_Join",
        "text": (
            "Write an R script using the 'sf' and 'dplyr' packages to load two shapefiles: "
            "'properties.shp' and 'golf_courses.shp'. Perform a spatial join to calculate "
            "the exact distance from every property to the nearest golf course boundary. "
            "Add this distance as a new column called 'dist_to_golf_m' and return the "
            "updated dataframe."
        ),
    },
    {
        "id":   "Py_2_Hedonic_Regression",
        "text": (
            "Write a Python script using 'statsmodels' to perform a hedonic pricing "
            "regression. Load 'data.csv', define 'log_price' as the dependent variable, "
            "and use 'bedrooms', 'bathrooms', 'sqft', and 'dist_to_golf' as independent "
            "variables. Include a constant term and print the summary statistics."
        ),
    },
    {
        "id":   "Ju_3_Optimization",
        "text": (
            "Write a Julia script using the 'JuMP.jl' and 'Ipopt.jl' packages to solve "
            "a simple optimization problem. Maximize the objective function f(x, y) = 3x + 4y "
            "subject to the constraints: x + 2y <= 14, 3x - y >= 0, and x, y >= 0."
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
    print(f"[FATAL] Vulkan llama-server binary not found at: {LLAMA_BIN}")
    print("        Ensure build-vulkan has been compiled: ~/llama.cpp/build-vulkan/")
    sys.exit(1)


# ------------------------------------------------------------------------------
# REPORT HEADER
# ------------------------------------------------------------------------------
with open(report_file, "w", encoding="utf-8") as f:
    f.write("# FishTex Code Benchmark — Vulkan\n\n")
    f.write(f"**Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write("**System:** AMD Ryzen AI Max+ 395 | 128GB LPDDR5 @ 8000MHz | Fedora 43 Server\n")
    f.write("**Engine:** Vulkan — `~/llama.cpp/build-vulkan/bin/llama-server`\n")
    f.write(f"**Device:** `{DEVICE}` (AMD Radeon 8060S / Strix Halo 128GB)\n")
    f.write("**KV Cache:** F16 uncompressed (all `-ctk`/`-ctv`/`-ctkd`/`-ctvd` omitted)\n")
    f.write("**Batch:** `--ubatch-size 4096 --batch-size 4096` | `--no-mmap` | "
            "`--jinja` | `--parallel 1`\n")
    f.write(f"**Sampling:** `temperature={TEMPERATURE}`, `max_tokens={MAX_TOKENS}` "
            f"(default repeat-penalty / min-p)\n")
    f.write("**Readiness:** `GET /v1/models` (HTTP 200 + non-empty `data`)\n")
    f.write(f"**Output directory:** `{OUT_DIR}`\n")
    f.write(f"**Models queued:** {len(models)}\n\n---\n\n")

print(f"\n{'='*60}")
print("  FishTex Code Benchmark — Vulkan")
print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M')}")
print(f"  Engine: Vulkan1 (Strix Halo) | KV: F16 uncompressed | Models: {len(models)}")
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

    print(f"\n{'='*60}")
    print(f"[+] Model: {model_alias}")
    print(f"    Path:    {model_path}")
    print(f"    Context: {context} | GPU Layers: {gpu_layers}")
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
            "--device",      DEVICE,          # Force Strix Halo — never the TB4 3060 Ti
            "--parallel",    "1",
            "--flash-attn",  "on",
            "--no-mmap",
            "--jinja",
            "--ubatch-size", str(UBATCH),
            "--batch-size",  str(BATCH),
            # NOTE: -ctk / -ctv (-ctkd/-ctvd) intentionally omitted for every
            # model — F16 uncompressed KV. Also required for Kimi-Linear
            # (n_embd_head_v=72 is incompatible with q8_0).
            # NOTE: --repeat-penalty 1.1 and --min-p 0.05 removed so all four
            # engines benchmark with identical default sampling.
        ]

        # Per-model speculative draft model, then the per-model extras
        # (--spec-type / --spec-draft-n-max / --reasoning ...).
        if draft_path:
            cmd += ["-md", draft_path]
        cmd += extra_args

        cmd += ["--host", "0.0.0.0", "--port", str(PORT)]

        model_error_log = os.path.join(
            OUT_DIR, f"error_vulkan_{model_alias.replace(' ', '_')}_{timestamp}.log")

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

        print("    Server online. Starting benchmark...\n")

        with open(report_file, "a", encoding="utf-8") as f:
            f.write(f"## Model: {model_alias}\n\n")
            f.write(f"- **Context:** {context}\n")
            f.write(f"- **GPU Layers:** {gpu_layers}\n")
            f.write(f"- **Engine:** Vulkan (`{DEVICE}`, Strix Halo)\n")
            f.write(f"- **Started:** {datetime.now().strftime('%H:%M:%S')}\n\n")

        model_start = time.time()

        for idx, p in enumerate(prompts):
            print(f"    -> {p['id']} ({idx + 1}/{len(prompts)})...")
            start_time = time.time()

            try:
                res = requests.post(
                    f"http://127.0.0.1:{PORT}/v1/chat/completions",
                    json={
                        "model":         model_alias,
                        "messages":      [{"role": "user", "content": p["text"]}],
                        "temperature":   TEMPERATURE,
                        "max_tokens":    MAX_TOKENS,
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

                    # llama.cpp stage telemetry — prefill + decode breakdown.
                    timings                = data.get("timings", {})
                    prompt_ms              = timings.get("prompt_ms", 0.0)
                    prompt_per_second      = timings.get("prompt_per_second", 0.0)
                    predicted_ms           = timings.get("predicted_ms", 0.0)
                    predicted_per_second   = timings.get("predicted_per_second", 0.0)

                    tps_list.append(tps)
                    prompts_run += 1
                    print(f"       Done — {tps:.2f} t/s  "
                          f"({tokens_generated} tokens out / {prompt_tokens} in, "
                          f"{time_taken:.1f}s) | "
                          f"prefill {prompt_per_second:.1f} t/s in {prompt_ms:.0f}ms | "
                          f"decode {predicted_per_second:.1f} t/s in {predicted_ms:.0f}ms")

                    with open(report_file, "a", encoding="utf-8") as f:
                        f.write(f"### {p['id']}\n")
                        f.write(f"| Metric | Value |\n|--------|-------|\n")
                        f.write(f"| Speed (wall-clock) | {tps:.2f} t/s |\n")
                        f.write(f"| prompt_ms | {prompt_ms:.2f} |\n")
                        f.write(f"| prompt_per_second | {prompt_per_second:.2f} tokens/s |\n")
                        f.write(f"| predicted_ms | {predicted_ms:.2f} |\n")
                        f.write(f"| predicted_per_second | {predicted_per_second:.2f} tokens/s |\n")
                        f.write(f"| Output tokens | {tokens_generated} |\n")
                        f.write(f"| Input tokens | {prompt_tokens} |\n")
                        f.write(f"| Time | {time_taken:.2f}s |\n\n")
                        f.write(f"**Response:**\n\n{response_text}\n\n---\n\n")

                else:
                    print(f"       [-] HTTP {res.status_code}")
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
        avg_tps       = sum(tps_list) / len(tps_list) if tps_list else 0

        with open(report_file, "a", encoding="utf-8") as f:
            f.write(f"**Total time for {model_alias}:** {model_elapsed:.1f}s\n")
            f.write(f"**Average speed:** {avg_tps:.2f} t/s\n\n---\n\n")

        print(f"\n    Model done in {model_elapsed:.1f}s — avg {avg_tps:.2f} t/s")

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
print("[+] Benchmark complete.")
print(f"    Report: {report_file}")
print(f"{'='*60}\n")

with open(report_file, "a", encoding="utf-8") as f:
    f.write("## Run Complete\n\n")
    f.write(f"**Finished:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    f.write(f"**Output directory:** `{OUT_DIR}`\n")
