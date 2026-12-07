---
title: "Retired Models Archive"
subtitle: "Benchmarking Ledger, Architecture Casualties & Fleet Audit"
author: "FishTex Local AI Fleet"
date: "May 2026 (Updated August 2026)"
format:
  pdf:
    output-file: "86 - Retired.pdf"
    documentclass: report
    toc: true
    toc-depth: 2
    toc-title: "Contents & Chapters"
    colorlinks: true
    linkcolor: "NavyBlue"
    urlcolor: "NavyBlue"
    geometry:
      - margin=0.8in
    include-in-header:
      text: |
        \usepackage{titlesec}
        \newcommand{\sectionbreak}{\clearpage}
---

\newpage

## System Hardware & Archive Rules

> **Reasoning for Archive:** Redundancy, speed bottlenecks, load failures, or inferior quality vs. elite fleet.

> **System:** AMD Ryzen AI Max+ 395 (Strix Halo) | 128 GB LPDDR5 @ 8000 MHz | Fedora 43  

> **Last Updated:** May 2026 *(with August 2026 Fleet Rebuild additions)*

> **Key Rule:** 

> Dense models above ~20B parameters universally hit the memory bandwidth wall on this hardware regardless of fine-tune quality. MoE sparse models are the only viable architecture for interactive use at 70B+ parameter counts.

> **Vulkan Device Note:** System has two Vulkan-enumerated devices:

> - `Vulkan0` = NVIDIA GeForce RTX 3060 Ti (8 GB) — TB4 discrete GPU *(historical test hardware)*

> - `Vulkan1` = AMD Radeon 8060S / Strix Halo (128 GB) — primary compute target

> - Models that failed on Vulkan without `GGML_VK_VISIBLE_DEVICES=1` were routing to `Vulkan0` (3060 Ti) and OOMing — not a model fault.

## 1. Reinstated — Previously Retired, Now in Active Fleet

> The following models were retired but have been **fully reinstated** as of May 2026. Files are retained on disk. See `02_-_Selected_Models.txt` for current fleet positions.

### Qwen3-VL-235B-A22B-Thinking (`UD-Q3_K_XL`) — REINSTATED May 2026 $\rightarrow$ Now `S5`
- **History:** Previously failed Q5 RAG. Root cause: YaRN parsing bug (`mscale_all_dim`) in `llama.cpp`.
- **Current status:** Fix baked into recompiled ROCm and Vulkan binaries. Passes Q5 cleanly on both platforms. Now serves as Heavyweight Async / Thesis Final Pass (`S5`).
- **Path:** `/mnt/ai_vault/unsloth/Qwen3-VL-235B-A22B-Thinking-UD-Q3_K_XL-00001-of-00003.gguf`

### Cerebras MiniMax M2 REAP 172B A10B (`IQ4_NL`) — REINSTATED May 2026 $\rightarrow$ Now `A4`
- **History:** Previously failed Q5 RAG. YaRN fix confirmed as sole cause.
- **Current status:** Now serves as RAG-Confirmed Analytical Reserve / Cross-Validation Engine (`A4`).
- **Path:** `/mnt/ai_vault/bartowski/cerebras_MiniMax-M2-REAP-172B-A10B-IQ4_NL/`

### Zen4-Thinking (`Q6_K`) — REINSTATED May 2026 $\rightarrow$ Now `S3`
- **History:** Previously failed Q5 RAG. YaRN fix confirmed as sole cause.
- **Current status:** Benchmarked at 58 t/s Vulkan / 42 t/s ROCm. Passes Q5 cleanly on ROCm. Now serves as Thinking / Proof Auditing / Economic Theory (`S3`).
- **Path:** `/mnt/ai_vault/mradermacher/zen4-thinking.Q6_K.gguf`

### Kimi-Linear-48B-A3B (`Q6_K`) — PROMOTED May 2026 $\rightarrow$ Now `S4`
- **History:** New model tested May 2026. Was provisionally at `A1` pending full benchmark.
- **Current status:** Benchmarked at 53.52 t/s (Vulkan) / 49.96 t/s (ROCm). Passes Q5. Produced cleanest domain-specific R/Python/Julia code of any tested model. Promoted to `S4` (Primary Coder), displacing Qwen3-Coder-30B to `A1`.
- **Architecture Note:** `n_embd_head_v=72` is incompatible with `q8_0` KV — never use `-ctk`/`-ctv`. Requires `GGML_VK_VISIBLE_DEVICES=1` on Vulkan to target Strix Halo (`Vulkan1`).
- **Path:** `/mnt/ai_vault/testing/moonshotai_Kimi-Linear-48B-A3B-Instruct-Q6_K.gguf`

### Qwen3-Coder-30B (`UD-Q6_K_XL`) — DEMOTED May 2026 $\rightarrow$ Now `A1`
- **History:** Previously `S4`. Displaced by Kimi-Linear-48B after benchmark confirmed Kimi-Linear produces cleaner domain code at comparable speed.
- **Current status:** Retained at `A1` as primary coding fallback. Key remaining advantage: 128k context vs. Kimi-Linear's 32k ceiling.
- **Path:** `/mnt/ai_vault/unsloth/Qwen3-Coder-30B-A3B-Instruct-UD-Q6_K_XL.gguf`


## 2. Prone to Crashing / Load Failures

> The following models failed to start the `llama.cpp` server process within the timeout on multiple attempts, indicating fundamental incompatibility with the current setup. Files deleted from disk unless noted.

### Qwen3.5-40B-Claude-Deckard-Heretic `[Retired May 2026]`
- **Function:** Mid-Weight Reasoning Model.
- **Quality Level:** N/A (load failure — never benchmarked).
- **Speed:** N/A.
- **Verdict:** Retired due to repeated load failures on ROCm. Vulkan run completed but produced only 2.2 t/s — confirmed dense wall. Permanently retired.
- **Weak Spots:** Dense architecture hits bandwidth wall. Load failures on ROCm.
- **File Status:** `DELETED`


### L-Base-Experimental-Thinker `[Retired May 2026]`
- **Function:** Large Dense Reasoning Model.
- **Quality Level:** N/A (load failure — never benchmarked).
- **Speed:** N/A.
- **Verdict:** Retired due to repeated load failures. The server process timed out.
- **Weak Spots:** Prone to crashing. Fails to load on current system configuration.
- **File Status:** `DELETED`


### Kimi-Linear-35B `[Retired May 2026]`
- **Function:** Mid-Weight Reasoning Model.
- **Quality Level:** N/A (load failure — never benchmarked).
- **Speed:** N/A.
- **Verdict:** Retired due to consistent load failures. Server process timed out. *(Note: Do not confuse with `Kimi-Linear-48B-A3B`, which is now `S4` in the fleet. The 35B variant is a different, older architecture that never loaded.)*
- **Weak Spots:** Prone to crashing. Fails to load on current system configuration.
- **File Status:** `DELETED`


### ThinkLite-VL-72B `[Retired May 2026]`
- **Function:** Large Dense Reasoning Model.
- **Quality Level:** N/A (load failure — never benchmarked).
- **Speed:** N/A.
- **Verdict:** Retired due to repeated load failures. Server process timed out. Files (`.part1of2` and `.part2of2`) found in `/mnt/ai_vault/mradermacher/` during May 2026 vault cleanup and deleted.
- **Weak Spots:** Prone to crashing. Fails to load on current system configuration.
- **File Status:** `DELETED`


### Phind-CodeLlama-34B-Python & v1 `[Retired May 2026]`
- **Function:** Specialized Coding Models.
- **Quality Level:** N/A (load failure — never benchmarked).
- **Speed:** N/A.
- **Verdict:** Retired due to repeated load failures. Server process timed out.
- **Weak Spots:** Prone to crashing. Fails to load on current system configuration.
- **File Status:** `DELETED`


### DBRX-Instruct (`Q5_K_M`) `[Retired May 2026]`
- **Function:** Large Mixture-of-Experts Model.
- **Quality Level:** N/A (load failure on ROCm — never benchmarked after retest).
- **Speed:** N/A.
- **Verdict:** Retired due to consistent load failures across all retest attempts. Binary update (YaRN fix) made no difference. Permanently retired.
- **Weak Spots:** Prone to crashing. Fails to load on current system configuration.
- **File Status:** `DELETED`


### Phi-3-Med-Ablit `[Retired May 2026]`
- **Function:** Mid-Weight Generalist Model.
- **Quality Level:** N/A (load failure — never benchmarked).
- **Speed:** N/A.
- **Verdict:** Retired due to consistent load failures. Server process timed out.
- **Weak Spots:** Prone to crashing. Fails to load on current system configuration.
- **File Status:** `DELETED`



## 3. Failed Reliability Test (RAG Unreliable)

> The following models failed the document extraction task (`Q5`), hallucinating a generic answer instead of correctly working with provided document content. This makes them untrustworthy for academic work involving document analysis.

### Phi-3.5-MoE-Bartowski & Phi-3.5-MoE-SS `[Retired May 2026]`
- **Function:** Mid-Weight Mixture-of-Experts Model.
- **Quality Level:** 90/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 27.5 t/s.
- **Verdict:** Retired for being outclassed and unreliable. Speed and quality do not surpass S-Tier models, and it failed the critical Q5 RAG test.
- **Weak Spots:** Fails RAG reliability tests. Strategically redundant.
- **File Status:** `DELETED`


### K2-Think-V2 `[Retired May 2026]`
- **Function:** Dense Reasoning Model.
- **Quality Level:** 80/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 3.7 t/s.
- **Verdict:** Unusable. Crippled by memory bandwidth bottleneck (~3.7 t/s) and failed the Q5 document extraction test. Double failure.
- **Weak Spots:** Catastrophic performance and fails RAG reliability tests.
- **File Status:** `DELETED`


### ThinkLite-72B `[Retired May 2026]`
- **Function:** Dense Reasoning Model.
- **Quality Level:** 88/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 2.9 t/s.
- **Verdict:** Unusable. Dense 72B bottlenecked by memory bandwidth (~2.9 t/s). Also failed the Q5 document extraction test.
- **Weak Spots:** Catastrophic performance and fails RAG reliability tests.
- **File Status:** `DELETED`


### Yi-1.5-34B-Chat `[Retired May 2026]`
- **Function:** Mid-Weight Dense Generalist Model.
- **Quality Level:** 85/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 7.6 t/s.
- **Verdict:** Retired for being slow and unreliable. Dense model with poor hardware performance. Failed Q5 RAG by hallucinating a Python script.
- **Weak Spots:** Poor performance for its size. Fails basic RAG reliability tests.
- **File Status:** `DELETED`


### Gemma-2-27B-IT `[Retired May 2026]`
- **Function:** Mid-Weight Model.
- **Quality Level:** 88/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 9.4 t/s.
- **Verdict:** Retired for poor performance and unreliability. Anomalously slow for its architecture. Failed Q5 RAG by asking for the document text.
- **Weak Spots:** Anomalously slow. Fails basic RAG reliability tests.
- **File Status:** `DELETED`


### DeepSeek-67B-Chat-`Q6_K` `[Retired May 2026]`
- **Function:** Large Mixture-of-Experts Model.
- **Quality Level:** 90/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 3.9 t/s.
- **Verdict:** Retired for catastrophic performance and unreliability. MoE that performed as poorly as a dense model. Failed Q5 RAG.
- **Weak Spots:** Catastrophic performance for an MoE. Fails RAG reliability tests.
- **File Status:** `DELETED`


### Qwen3-Opus-Distilled `[Retired April 2026]`
- **Function:** Distilled Reasoning Model.
- **Quality Level:** 90/100 (on coding), 0/100 (on RAG).
- **Speed:** ~30 t/s.
- **Verdict:** Retired due to critical unreliability. Failed Q5 document extraction by hallucinating a generic answer. Untrustworthy for document analysis.
- **Weak Spots:** Fails basic RAG reliability tests.
- **File Status:** `DELETED`


### GPT-OSS-120B Standard (`Q8_K_XL`) `[Retired May 2026]`
- **Function:** High-Speed General Purpose Engine.
- **Quality Level:** 90/100 (on Q1–Q4), 0/100 (on Q5 — missing document situation).
- **Speed:** Avg. 42.7 t/s.
- **Verdict:** Retired due to redundancy. The Heretic `Q8_0` variant is faster (~53 t/s Vulkan vs. ~43 t/s) and scored higher on quality. *(Note: The Q5 failure was a missing-document placeholder situation, not true hallucination. The Heretic variant—now `S1`—correctly identifies this.)*
- **Weak Spots:** Inferior to the Heretic fine-tune in both speed and quality.
- **File Status:** `DELETED`



## 4. Architecture Casualties (Severe Performance Bottlenecks)

> Dense models confirmed to hit the memory bandwidth wall on this hardware. Rule of thumb: any dense model above ~20B parameters is unviable for interactive use. All files deleted from disk unless noted.

### Llama-4-Scout-17B-16E (`UD-Q5_K_XL`, `UD-Q6_K_XL`, `Q6_K`) `[Retired May 2026]`
- **Function:** Mid-Weight Multimodal MoE Model (Meta Llama-4 family).
- **Quality Level:** ~85/100 on general prompts. Q5 RAG skipped (context ceiling).
- **Speed:** 12–15 t/s (all quants — confirmed dense wall pattern).
- **Verdict:** Retired after May 2026 benchmark. Despite being a MoE architecture (17B active / 109B total), the AMD `radv` Vulkan driver cannot allocate the ~75 GB contiguous tensor block without crashing (`ErrorDeviceLost`, segfault). Requires `GGML_VK_VISIBLE_DEVICES=1` to avoid routing to 3060 Ti (`Vulkan0`). Even when loaded correctly at `-c 4096`, performance is 14–15 t/s — not competitive with fleet. Context ceiling of ~8192 before driver crashes makes it unsuitable for PDF/document processing workflows. `UD-Q6_K_XL` ROCm code benchmark: 12.61 t/s avg; R script used `st_intersection` for distance calculation (wrong — should be `st_nearest_feature`). Domain code quality below fleet standard. Files retained on disk pending decision to delete.
- **Weak Spots:** AMD driver contiguous allocation limit. Context ceiling. Code quality below fleet standard. No unique role vs. current fleet.
- **File Status:** `RETAINED` *(pending deletion decision)*

### DavidAU-Qwen3.6-40B-Deckard (`Q8_0` and `Q6_K`) `[Retired May 2026]`
- **Function:** Dense 40B Code/Reasoning Fine-Tune.
- **Quality Level:** N/A — never completed a prompt.
- **Speed:** 0.0 t/s (ROCm — all prompts timed out) | 2.2 t/s (Vulkan).
- **Verdict:** Complete failure. All three prompts timed out on ROCm. Vulkan produced 2.2 t/s, which is unusable. Dense 40B architecture confirmed dead on this hardware. Permanently retired.
- **Weak Spots:** Catastrophic performance. Dense architecture incompatible.
- **File Status:** `DELETED`


### DavidAU-Qwen3.6-27B-Heretic (`Q8_0` and `Q6_K`) `[Retired May 2026]`
- **Function:** Dense 27B NEO-CODE Fine-Tune.
- **Quality Level:** Code quality adequate but never fully evaluated due to speed.
- **Speed:** Avg. 7.3 t/s (`Q8_0`) | 9.3 t/s (`Q6_K`).
- **Verdict:** Confirmed dense wall. Despite being a well-regarded fine-tune, the dense 27B architecture produces unacceptably slow generation on this hardware. Community reputation earned on discrete GPU setups with dedicated GDDR6X VRAM.
- **Weak Spots:** Dense architecture hits bandwidth wall. 7–9 t/s unusable.
- **File Status:** `DELETED`


### Qwen2.5-Coder-32B (`Q6_K_L` and `Q8_0`) `[Retired May 2026]`
- **Function:** Specialized Dense Coding Model.
- **Quality Level:** 90/100 (good code quality).
- **Speed:** Avg. 6.3–6.4 t/s (both ROCm and Vulkan — no platform difference).
- **Verdict:** Confirmed dense wall. No difference between ROCm and Vulkan confirms the bottleneck is memory bandwidth, not the compute backend.
- **Weak Spots:** Catastrophic performance. Dense architecture incompatible.
- **File Status:** `DELETED`


### Mistral Large Instruct 2411 (`Q5_K_M` and `Q6_K`) `[Retired May 2026]`
- **Function:** Dense, High-Quality Reasoning Model.
- **Quality Level:** 97/100 (exceptional quality on Q1–Q4).
- **Speed:** Avg. 2.5 t/s (both quants, both platforms).
- **Verdict:** Brilliant but completely unusable on this hardware. Dense 123B model. Even excellent fine-tunes cannot overcome the memory bandwidth constraint.
- **Weak Spots:** Catastrophic performance. Dense architecture incompatible.
- **File Status:** `DELETED`


### Llama-3.1-405B-Instruct-`IQ1_S` `[Retired May 2026]`
- **Function:** Ultra-Large Parameter Model.
- **Quality Level:** 99/100 (passed RAG, but responses incomplete due to timeouts).
- **Speed:** Avg. 0.8 t/s.
- **Verdict:** Technically impressive to run at all, but completely impractical.
- **Weak Spots:** Catastrophic performance. Too slow to be usable.
- **File Status:** `DELETED`


### StarCoder2-15B-Instruct `[Retired May 2026]`
- **Function:** Specialized Coding Model.
- **Quality Level:** 85/100.
- **Speed:** Avg. 12.6 t/s.
- **Verdict:** Retired for inefficient performance. Non-competitive with faster MoE alternatives. Outclassed entirely by Kimi-Linear-48B at `S4`.
- **Weak Spots:** Inefficient architecture for this hardware.
- **File Status:** `DELETED`


### DeepSeek-R1-Distill-Llama-70B-`Q6_K` `[Retired April 2026]`
- **Function:** Dense, High-Quality Reasoning Model.
- **Quality Level:** 94/100.
- **Speed:** Avg. 3.8 t/s.
- **Verdict:** Unusable. Dense Llama 70B architecture confirmed incompatible.
- **Weak Spots:** Catastrophic performance on this hardware.
- **File Status:** `DELETED`


### Llama-3.3-70B-Instruct-`Q6_K_L` `[Retired April 2026]`
- **Function:** Dense General Purpose Instruct Model.
- **Quality Level:** 90/100.
- **Speed:** Avg. 3.8 t/s.
- **Verdict:** Unusable. Confirms dense Llama 70B is fundamentally inefficient here. *(Note: `Llama-3.3-70B-heretic` variant also evaluated May 2026 — same verdict.)*
- **Weak Spots:** Catastrophic performance on this hardware.
- **File Status:** `DELETED`


### Qwen2.5-Math-72B-Instruct-`Q8_0` `[Retired April 2026]`
- **Function:** Specialized Dense Math Model.
- **Quality Level:** 92/100 (on math), 0/100 (on RAG).
- **Speed:** Avg. 2.9 t/s.
- **Verdict:** Unusable. Dense architecture performs poorly. Also failed Q5 RAG.
- **Weak Spots:** Catastrophic performance and fails RAG reliability tests.
- **File Status:** `DELETED`


### Devstral-2-123B-Instruct-2512-`UD-Q5_K_XL` `[Retired April 2026]`
- **Function:** Large-Parameter Dense Instruct Model.
- **Quality Level:** 90/100, 0/100 (on RAG).
- **Speed:** Avg. 2.3 t/s.
- **Verdict:** Unusable. Dense architecture incompatible. Failed Q5 RAG.
- **Weak Spots:** Catastrophic performance and fails RAG reliability tests.
- **File Status:** `DELETED`


### Gemma4-31B-Heretic `[Retired May 2026]`
- **Function:** Mid-Weight Generalist Model.
- **Quality Level:** 85/100.
- **Speed:** Avg. 7.8 t/s.
- **Verdict:** Slow and lacks quality. ~8 t/s for a 31B model is anomalously poor — slower than the 235B VL model. Strategically obsolete.
- **Weak Spots:** Extremely poor speed-to-size performance on this hardware.
- **File Status:** `DELETED`


### Llama-3.1-70B & Llama-3.1-70B-L `[Retired May 2026]`
- **Function:** Dense, High-Quality Reasoning Model.
- **Quality Level:** N/A (produced tool calls instead of text).
- **Speed:** Avg. 3.5 t/s.
- **Verdict:** Unusable. Produced JSON tool calls instead of coherent text. Combined with catastrophic performance, a clear double failure.
- **Weak Spots:** Incorrect output format and severe performance bottleneck.
- **File Status:** `DELETED`


### CodeLlama-70B `[Retired May 2026]`
- **Function:** Specialized Dense Coding Model.
- **Quality Level:** N/A (produced refusals).
- **Speed:** Avg. 4.0 t/s.
- **Verdict:** Unusable. Repeatedly produced canned refusal messages. Also slow.
- **Weak Spots:** Refusal-prone and severe performance bottleneck.
- **File Status:** `DELETED`


### Mixtral-8x22B `[Retired May 2026]`
- **Function:** Large-Scale Mixture-of-Experts Model.
- **Quality Level:** 88/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 7.1 t/s.
- **Verdict:** Anomalously slow for an MoE on this hardware. Also failed Q5 RAG.
- **Weak Spots:** Unexpectedly slow for MoE. Fails RAG reliability tests.
- **File Status:** `DELETED`


### Command R Plus (`IQ4_NL` / `Q6_K`) `[Retired March 2026]`
- **Function:** Large-Scale RAG-Tuned Model.
- **Quality Level:** N/A.
- **Speed:** ~2.6–3.8 t/s.
- **Verdict:** Catastrophic performance. Unusable for any research workflow.
- **Weak Spots:** Severe performance bottleneck on this hardware.
- **File Status:** `DELETED`


### Command-R-03-2025 `[Retired May 2026]`
- **Function:** Large-Scale Mixture-of-Experts Model.
- **Quality Level:** 85/100 (on Q1–Q4), 0/100 (on Q5).
- **Speed:** Avg. 2.6 t/s.
- **Verdict:** MoE that performed as poorly as a dense model. Failed Q5 RAG.
- **Weak Spots:** Catastrophic performance and fails RAG reliability tests.
- **File Status:** `DELETED`


### WAIDWML-Phi4-8x14B (`Q6_K` & `Q8_0`) `[Retired May 2026]`
- **Function:** Large Mixture-of-Experts Model.
- **Quality Level:** 92/100 (passed RAG, good reasoning).
- **Speed:** Avg. 8–10 t/s.
- **Verdict:** Anomalously slow for an MoE. Non-competitive with S-Tier models.
- **Weak Spots:** Unexpectedly poor performance for MoE architecture on this system.
- **File Status:** `DELETED`


### HauhauCS-Qwen3.6-35B-Uncensored (`Q6_K_P`) `[Retired May 2026]`
- **Function:** Uncensored Mid-Weight MoE Model.
- **Quality Level:** Not formally benchmarked on full suite.
- **Speed:** Not formally benchmarked.
- **Verdict:** Retired during May 2026 vault cleanup. No confirmed fleet role and no general benchmark pass on record. Role covered by superior models.
- **Weak Spots:** No validated benchmark. No fleet role.
- **File Status:** `DELETED`


### Kimi-Linear-48B-`Q8_0` `[Retired May 2026]`
- **Function:** Maximum fidelity variant of Kimi-Linear-48B.
- **Quality Level:** 94/100 (code benchmark).
- **Speed:** Avg. 48.47 t/s (Vulkan).
- **Verdict:** Retired due to redundancy. `Q6_K` (now `S4`) runs at 53.52 t/s with no observable quality gap. On a 3B-active-parameter MoE, `Q8_0` adds 12 GB and ~5 t/s speed penalty without meaningful quality improvement. R script produced deprecated CRS comparison (`st_crs()@proj4string`) vs. `Q6_K`'s correct implementation — paradoxically worse code at higher quant.
- **Weak Spots:** Inferior speed to `Q6_K` with no quality benefit at this architecture.
- **File Status:** `RETAINED` on disk *(can delete to recover ~52 GB)*

### Kimi-Linear-48B-`Q6_K_L` `[Retired May 2026]`
- **Function:** Slightly higher fidelity variant of Kimi-Linear-48B `Q6_K`.
- **Quality Level:** Equivalent to `Q6_K` (52.89 t/s Vulkan).
- **Speed:** Avg. 52.89 t/s (Vulkan) — 0.63 t/s slower than `Q6_K`.
- **Verdict:** Retired due to redundancy. `Q6_K_L` is 100 MB larger than `Q6_K` with no measurable output quality difference at this architecture size. `Q6_K` (now `S4`) is strictly preferred.
- **Weak Spots:** No advantage over `Q6_K` in any measurable dimension.
- **File Status:** `RETAINED` on disk as verified backup *(40.6 GB — low delete priority)*


## 5. Redundant / Outclassed Models

### Qwen3-Next-80B-Thinking (Standard) (`Q8_K_XL`) `[Retired March 2026]`
- **Function:** General Purpose Reasoning Model.
- **Quality Level:** 97/100.
- **Speed:** ~26.7 t/s.
- **Verdict:** Retired due to redundancy. The Uncensored variant (now `A2`) is faster on this hardware, making this standard version obsolete.
- **Weak Spots:** Slower than Uncensored counterpart without quality advantage.
- **File Status:** `DELETED`


### Qwen3-Next-80B-Instruct (Standard) (`Q8_K_XL`) `[Retired March 2026]`
- **Function:** General Purpose Instruct/Chat Model.
- **Quality Level:** 92/100.
- **Speed:** N/A.
- **Verdict:** Retired for being strategically redundant. Lacked the deep structured reasoning of Thinking variants. No unique role.
- **Weak Spots:** Lacks depth required for high-level academic or coding work.
- **File Status:** `DELETED`


### MiniMax-M2.5-REAP-139B (`Q5_K_M`) `[Retired March 2026]`
- **Function:** Large-Parameter Reasoning Model.
- **Quality Level:** 82/100.
- **Speed:** ~21.8 t/s.
- **Verdict:** Retired for being outclassed by the Cerebras 172B model in both quality and unique training perspective.
- **Weak Spots:** Lower quality-to-speed ratio than other large models.
- **File Status:** `DELETED`


### Huihui-GLM-4.7-Flash-abliterated (`Q6_K`) `[Retired March 2026]`
- **Function:** High-Speed Generalist Model.
- **Quality Level:** 88/100.
- **Speed:** ~45 t/s.
- **Verdict:** Retired due to redundancy. Both Kimi-Dev 72B and GPT-OSS 120B offered superior quality at comparable or higher speeds.
- **Weak Spots:** Outclassed by S-Tier workhorses.
- **File Status:** `DELETED`


### Granite-4.1-8B & Granite-3.1-8B-Instruct `[Retired May 2026]`
- **Function:** Small-Weight Coding/Generalist Models.
- **Quality Level:** 88/100.
- **Speed:** Avg. ~27 t/s.
- **Verdict:** Retired for being outclassed. Good quality but poor speed for 8B models on this hardware. Outperformed by Kimi-Linear-48B on every metric.
- **Weak Spots:** Poor speed-to-size performance.
- **File Status:** `DELETED`


### StarCoder2-7B-Instruct-`Q8` `[Retired May 2026]`
- **Function:** Small-Weight Coding Model.
- **Quality Level:** 85/100 (formatting errors in Julia prompt).
- **Speed:** Avg. 26.4 t/s.
- **Verdict:** Retired for being outclassed and slightly unreliable. Non-competitive with any current fleet model. Formatting issues in output.
- **Weak Spots:** Formatting errors and non-competitive speed.
- **File Status:** `DELETED`


### Phi-3-Med-Philos `[Retired May 2026]`
- **Function:** Mid-Weight Philosophical/Reasoning Model.
- **Quality Level:** 88/100 (passed RAG but responses lack depth).
- **Speed:** Avg. 14.4 t/s.
- **Verdict:** Retired for being outclassed. Non-competitive against S-Tier models.
- **Weak Spots:** Mediocre speed and lacks analytical depth of larger models.
- **File Status:** `DELETED`


### Kimi-Linear-48B-Instruct (`Q6_K_L`) `[Retired April 2026 — prior variant]`
- **Function:** High-Speed Generalist Model (prior Kimi-Linear variant).
- **Quality Level:** 92/100.
- **Speed:** Avg. 44.3 t/s.
- **Verdict:** Retired due to redundancy vs. Kimi-Dev 72B and GPT-OSS 120B at the time. *(Note: Do not confuse with `Kimi-Linear-48B-A3B`—now `S4`—which is a different architecture using linear attention hybrid MoE with 3B active parameters. This retired variant is the older, standard-attention Instruct model.)*
- **Weak Spots:** Outclassed in quality by Kimi-Dev 72B and GPT-OSS 120B.
- **File Status:** `DELETED`


### Qwen3.5-35B-A3B-heretic-v2-`Q8_0` `[Retired April 2026]`
- **Function:** Mid-Weight Analytical Model.
- **Quality Level:** 88/100.
- **Speed:** Avg. 36.6 t/s.
- **Verdict:** Retired due to redundancy. No unique advantage.
- **Weak Spots:** Outclassed in both quality and speed by S-Tier workhorses.
- **File Status:** `DELETED`


### Qwen3.5-27b-`Q8` `[Retired April 2026]`
- **Function:** Small-Weight Generalist Model.
- **Quality Level:** 85/100.
- **Speed:** Avg. 7.2 t/s.
- **Verdict:** Retired due to redundancy and poor performance. Obsolete.
- **Weak Spots:** Poor speed-to-size performance on this hardware.
- **File Status:** `DELETED`


### Qwen3.5-122B-A10B (Standard & Abliterated) `[Retired April 2026]`
- **Function:** Large-Parameter Generalist Model.
- **Quality Level:** 90/100, 0/100 (on RAG).
- **Speed:** Avg. 17.5 t/s.
- **Verdict:** Retired for being redundant, slow, and unreliable. Significantly slower than GPT-OSS 120B and failed the document extraction test.
- **Weak Spots:** Slow, outclassed, and fails RAG reliability tests.
- **File Status:** `DELETED`


### Qwen3.5-2B-Distill `[Retired May 2026]`
- **Function:** Small Utility Model.
- **Quality Level:** 80/100 (passed RAG, very basic responses).
- **Speed:** Avg. 77.7 t/s.
- **Verdict:** Retired for being strategically redundant.
- **Weak Spots:** Outclassed in quality by the Llama 3.1 8B utility model.
- **File Status:** `DELETED`



## 6. Retired Autocomplete Models (Post-Benchmark)

> All autocomplete models evaluated on RTX 3060 Ti (CUDA) via TB4.
>
> **Retained active fleet:** `B1` (Qwen2.5-Coder-0.5B), `B1-ALT` (Qwen2.5-Coder-1.5B), `B2` (Granite-4.0-H-Tiny), `B3` (Qwen2.5-Coder-7B-Instruct).
>
> All files below remain in `/mnt/ai_vault/auto-correct/` for potential re-evaluation, but are not in active Cline/VS Code rotation.

### DeepSeek-Coder-1.3B `[Retired April 2026]`
- **Function:** Autocomplete / FIM Coder.
- **Quality Level:** 85/100 (good context awareness, poor multi-language).
- **Speed:** Avg. TTFT: 17 ms.
- **Verdict:** Retired for being strategically redundant. Neither fastest nor most accurate. Critical flaw: produced non-English text on a Python import prompt.
- **Weak Spots:** Poor on non-Python tasks. Prone to language confusion.
- **File Status:** Retained in `auto-correct/`

### LFM2.5-1.2B-Instruct `[Retired April 2026]`
- **Function:** Autocomplete / FIM Coder.
- **Quality Level:** 86/100.
- **Speed:** Avg. TTFT: 86 ms.
- **Verdict:** Retired due to high latency. 86 ms TTFT is too slow for real-time autocomplete compared to sub-20 ms alternatives.
- **Weak Spots:** Uncompetitive TTFT. Poor on non-Python tasks.
- **File Status:** Retained in `auto-correct/`

### Phi-4-mini-instruct `[Retired April 2026]`
- **Function:** Autocomplete / FIM Coder.
- **Quality Level:** N/A.
- **Speed:** N/A.
- **Verdict:** Retired due to load failure on the CUDA build.
- **Weak Spots:** Prone to crashing on current CUDA configuration.
- **File Status:** Retained in `auto-correct/`

### Qwen2.5-Coder-1.5B (prior version) `[Retired April 2026]`
- **Function:** Autocomplete / FIM Coder.
- **Quality Level:** 80/100.
- **Speed:** Avg. TTFT: 17 ms.
- **Verdict:** Retired due to unreliability. Produced empty completions on multiple key prompts (`AC1`, `AC4`, `AC8`). Superseded by the `Q8_0` variant now active as `B1-ALT`.
- **Weak Spots:** High rate of empty/null completions.
- **File Status:** Retained in `auto-correct/`

### Qwen2.5-Coder-3B-abliterated `[Retired April 2026]`
- **Function:** Autocomplete / FIM Coder.
- **Quality Level:** 75/100 (lowest accuracy of all tested models).
- **Speed:** Avg. TTFT: 26 ms.
- **Verdict:** Retired for being outclassed and unreliable. Lowest accuracy score and also produced empty completions on multiple prompts.
- **Weak Spots:** Low accuracy and high rate of empty/null completions.
- **File Status:** Retained in `auto-correct/`

### Qwen3.5-2b-Kimi-Opus `[Retired April 2026]`
- **Function:** Autocomplete / FIM Coder.
- **Quality Level:** 0/100.
- **Speed:** Avg. TTFT: 492 ms.
- **Verdict:** Completely unusable. Failed every single prompt with empty output. Catastrophic latency of nearly half a second.
- **Weak Spots:** Catastrophic latency and 0% success rate on all prompts.
- **File Status:** Retained in `auto-correct/`


## 7. Retired — 2026-08-29 Fleet Rebuild (Coder / Generalist / Tabletop / Writer)

> Compiled from the 08-26 through 08-29 rebuild across all four seats. **Note:** This list is reconstructed from the working conversation/notes of that rebuild, not a full audit of every model ever scanned (60–70+ models passed through `models.yaml` across the full runs). Cross-check against your own records before treating this as fully exhaustive.
>
> Dual-role models kept in **any** seat (Generalist/Coder/Tabletop/Writer) are **not** listed here even if they lost out on a different specific seat — see files `02`–`05` for where they live.

### 7.1 Confirmed Broken (Real Execution / Pattern-Graded Failure Evidence)

#### DeepSeek-Coder-V2-Lite-Instruct-abliterated-`Q8_0` (arhamania) `[Retired 2026-08-27]`
- **Function:** Coder candidate (abliterated variant of kept `S1` DeepSeek-Coder-V2-Lite).
- **Quality Level:** 42.6–48.2/100 (execution-graded, both backends).
- **Speed:** 60.3–60.4 t/s, but ~37s avg latency — high `tok/s` spent on incoherent/rambling output, not fast-and-correct generation.
- **Verdict:** `runtime_error`/`TRUNCATED` on nearly every R/Julia/Java prompt. Directly answers the base-vs-abliterated coding-quality experiment: abliteration measurably wrecked this model's coding ability. Confirmed, not a harness artifact.
- **File Status:** On disk, not in active rotation

#### gpt-oss-coder-20b.`Q6_K` (mradermacher) `[Retired 2026-08-27]`
- **Function:** Coder candidate (GPT-OSS-lineage, sibling to kept `A2`/`A3`).
- **Quality Level:** 5.6/100 (coder bench) and 70.6/100 with zero clean `PASS` (generalist bench) — confirmed broken independently in **two** separate test suites.
- **Speed:** N/A — `SERVER_ERROR` on ~17/18 prompts in coder bench.
- **Verdict:** GPT-OSS harmony-format parser crash, same lineage issue as kept `A2`/`A3` but far more severe and never resolved by the `--jinja` fix that cleared `A2`/`A3`. Effectively unusable as tested.
- **File Status:** On disk, not in active rotation

#### Mistral-Small-4-119B-Uncensored (`Q5_K_M`) `[Retired 2026-08-28]`
- **Function:** Generalist candidate.
- **Quality Level:** 0/100 — `SERVER_ERROR` on all 4 prompts, zero usable answers.
- **Speed:** N/A.
- **Verdict:** Confirmed by **both** the bench (complete failure to respond) **and** direct hands-on user experience (repeated thinking loops and memory spillage in real use). A pre-harness note calling this model `"did very well"` is **SUPERSEDED** — do not trust that old assessment.
- **File Status:** On disk, not in active rotation

### 7.2 Not Chosen (Tested & Reliable, Did Not Make a Top-5 Seat)

> These are **not** defective. Each scored competitively but lost to a stronger candidate on score, speed, or reliability sample depth. Worth reconsidering if a kept model's seat ever opens up.

#### Qwen3.6-27B-Fable-Fus-711-UnHeretic-NM-DAU-NEO-MAX-NEO-MTP-`Q6_K` (DavidAU) `[2026-08-27]`
- **Function:** Coder/Generalist candidate.
- **Quality Level:** 90.9/100 avg, clean outcomes.
- **Speed:** 8.4 t/s | ~14.4–14.5s avg latency — solid score, but slow relative to kept picks.
- **Verdict:** Not chosen — outclassed on the speed/quality tradeoff by kept Generalist `S1` (Fable-Distill) and `A1` (Qwythos). No defect found.
- **File Status:** On disk, not in active rotation

#### Qwen3.8-27B-`UD-Q6_K_XL` (unsloth) `[2026-08-27]`
- **Function:** Coder/Generalist candidate.
- **Quality Level:** 89.1/100 avg (coder), 83.8–83.1/100 (generalist).
- **Speed:** 7.0–8.3 t/s — slowest/weakest combination of the whole 08-27 field in both benches it appeared in.
- **Verdict:** Not chosen anywhere — consistently mid-pack-or-below on both score and speed against every kept model. No unique advantage found.
- **File Status:** On disk, not in active rotation

#### DeepSeek-Coder-V2-Lite-Instruct-`Q8_0_L` (bartowski) `[2026-08-27]`
- **Function:** Coder candidate — alternate quant of kept `S1`.
- **Quality Level:** 92.0/100, near-identical to the kept plain `Q8_0` (92.5/92.0).
- **Speed:** 62.3–62.4 t/s vs. kept version's 66.3–66.4 t/s.
- **Verdict:** Redundant. The `_L` variant adds no meaningful benefit over the kept `Q8_0` quant — same model, negligibly different numbers. No need to run both.
- **File Status:** On disk, redundant duplicate quant

#### NVIDIA-Nemotron-3-Super-120B-A12B-`MXFP4_MOE` (unsloth) `[2026-08-29]`
- **Function:** Writer candidate.
- **Quality Level:** 96.2/100 — **TIED** for the top score in the whole Writer field.
- **Speed:** 15.3 t/s | 21.68s avg latency — noticeably slower than kept picks on **SHORT** prompts specifically.
- **Verdict:** Not chosen for the kept top-5, but **IMPORTANT CAVEAT:** this model's real architectural advantage (Mamba-hybrid, cheap KV at long context) was never actually stressed by the 4-prompt short-answer test suite. Do not read this as "this model is slow" — it may pull ahead specifically on genuinely long documents. Worth a dedicated long-document retest before writing this off for real long-form use. Being superseded in active testing by the two new Nemotron-Super uncensored variants — see `07-Testing.txt`.
- **File Status:** On disk, not in active rotation

#### AI21-Jamba-Mini-1.7 (`i1-Q5_K_M`, mradermacher) `[2026-08-29]`
- **Function:** Writer candidate.
- **Quality Level:** 93.3/100.
- **Speed:** 6.4 t/s | 9.26s avg latency — **SLOWEST** model in the Writer field, despite being the architecture this seat was originally built around (hybrid MoE+Mamba, 256k native context, explicitly marketed for grounded summarization).
- **Verdict:** Same caveat as Nemotron-Super above — its theoretical long-context KV efficiency was never actually tested by this short-prompt suite. Not chosen for the kept top-5 on this specific bench; worth a genuine long-document retest before ranking it below the picks that won on short prompts.
- **File Status:** On disk, not in active rotation

#### c4ai-command-r-08-2024 (`Q5_K_M`, bartowski) `[2026-08-29]`
- **Function:** Writer candidate.
- **Quality Level:** 93.3/100, one soft pattern-match miss (not a real content error).
- **Speed:** 7.2 t/s | 7.1s avg latency.
- **Verdict:** Solid, unremarkable. Cohere's RAG/faithfulness training shows, but didn't outperform the cheaper/faster kept picks (Kimi-Dev-72B, Phi-3.5-MoE, Mistral-Nemo) on this specific bench.
- **File Status:** On disk, not in active rotation

#### glm-4-9b-chat (`Q8_0`, mradermacher) `[2026-08-29]`
- **Function:** Writer candidate.
- **Quality Level:** 93.3/100, one soft pattern-match miss.
- **Speed:** 19.7 t/s | 3.34s avg latency — genuinely fast and small (9B).
- **Verdict:** Not chosen for the top-5, but close — worth keeping in mind as a cheap fallback alongside kept `A3` (Mistral-Nemo) if that model is ever unavailable.
- **File Status:** On disk, not in active rotation

### 7.3 Unresolved (Never Produced Usable Data — Needs Retest Before Judging)

> These hit `SERVER_ERROR` on every prompt attempted (0/4 or 0/9), predating either the 600s timeout fix or the `disable_thinking` fix. Genuinely unknown quality — do **not** treat as "tested and failed."

#### granite-4.1-30b-`Q6_K` (ibm/official) `[flagged 2026-08-28]`
- **Function:** Generalist candidate.
- **Quality Level:** `UNKNOWN` — 0/4, `SERVER_ERROR` every prompt.
- **Verdict:** Never produced a real answer in the batch it was tested in. Needs a clean retest at the corrected 600s timeout before any real judgment is possible.
- **File Status:** On disk, untested

#### deepseek-coder-6.7b-instruct-`Q6_K` (duyntnet) `[flagged 2026-08-28]`
- **Function:** Generalist candidate *(note: dense V1, distinct from kept-elsewhere MoE V2-Lite — see `03-Coder.txt`)*.
- **Quality Level:** `UNKNOWN` — 0/4, `SERVER_ERROR` every prompt.
- **Verdict:** A small model timing out completely is suspicious (unlike a genuinely large model needing more time) — worth checking its server log specifically rather than assuming a clean retest will fix it.
- **File Status:** On disk, untested

#### Reka-Flash-3-21B-Reasoning-MAX-NEO-D_AU-`Q6_K`-imat (DavidAU) `[flagged 2026-08-28]`
- **Function:** Generalist candidate *(note: same file **is** kept as Tabletop candidate, tested successfully there — see `05-Tabletop.txt` A-tier notes. This entry is specifically about its **FAILED** Generalist-bench attempt)*.
- **Quality Level:** `UNKNOWN` for Generalist — 0/4, `SERVER_ERROR` every prompt in that run.
- **Verdict:** Contradicts its own successful Tabletop run — likely an environment/timeout issue specific to that Generalist batch, not a real model defect. Low priority to chase given it's already proven functional elsewhere.
- **File Status:** On disk, kept for Tabletop use, Generalist role unresolved

#### Qwen3.6-27B-Claude-Opus-DeepSeek-Distilled-Imatrix-MTP-1M (mradermacher) `[flagged 2026-08-28]`
- **Function:** Generalist candidate.
- **Quality Level:** `UNKNOWN` — 0/4, `SERVER_ERROR` every prompt.
- **Verdict:** Never produced a real answer. Needs a clean retest before judgment.
- **File Status:** On disk, untested

#### OpenAI-20B-NEO-HRR-DI-Uncensored-`Q8_0` / NEOPlus-`Q8_0` / 36B-Brains20x (DavidAU) `[flagged 2026-08-28]`
- **Function:** Generalist candidates (GPT-OSS lineage, siblings to kept-elsewhere `A2`/`A3` coder picks).
- **Quality Level:** Low-to-mixed — 38.5–54.8/100, heavy `REASONING_ONLY`/`TRUNCATED` presence even after `disable_thinking` was applied broadly.
- **Verdict:** Same GPT-OSS harmony/thinking-channel instability pattern seen elsewhere in this lineage. Not confirmed dead like the mradermacher `gpt-oss-coder-20b` entry above, but consistently unreliable across this whole family in Generalist testing. Low priority to retest given how many cleaner alternatives exist.
- **File Status:** On disk, not in active rotation

#### ArliAI_GLM-4.5-Air-Derestricted-`Q5_K_M` / Huihui-granite-4.1-30b-abliterated `[flagged 2026-08-28]`
- **Function:** Generalist candidates.
- **Quality Level:** 25.0/100 each — consistently low across both.
- **Verdict:** Both landed at the same low score with 1/4 clean — worth a clean retest at the corrected timeout before ruling out entirely.
- **File Status:** On disk, untested at corrected settings
- **Note:** `zai-org/GLM-4.5-Air` (also flagged at 25.0/100 in this same batch) has been moved back to active testing — see `07-Testing.txt` for the corrected-settings retest. Not retired; genuinely under trial.


## 8. Retired — 2026-08-30, Deleted From Disk

### Pantheon-10.7b (`Q8_0`, LoneStriker) `[Retired 2026-08-30, deleted from disk 2026-08-30]`
- **Function:** Tabletop candidate — was `A1` "Speed / Lightweight Default."
- **Quality Level:** 89.0/100 avg, `PASS`: 6 / `PASS_WITH_CAVEAT`: 3, zero hard failures — genuinely reliable on every prompt attempted.
- **Speed:** 17.5 t/s | 8.45s avg latency — fastest-loading, smallest file in the whole 10-model Tabletop field (10.7B).
- **Verdict:** Retired **not** for a quality defect, but for a context-window audit finding. **Confirmed** trained context: only 4,096 tokens, the tightest of every model tested across all four seats. For a seat whose core job is campaign continuity, this was judged disqualifying even with strong speed and reliability. Replaced by `zai-org/GLM-4.5-Air` (131,072 context, comparable-or-better score) in the `A1` slot. Initially kept on disk as a dormant fallback after the swap; formally deleted 2026-08-30 during the post-trial cleanup pass rather than left indefinitely.
- **File Status:** `DELETED`


## 9. Retired — 2026-12-07, Speed Floor (< 10 t/s) & Quant Replacements

> Retired during the December 6–7 unified benchmark sweep (`ROCm_bench.py`, `Vulkan_bench.py`, `gufo_bench.py`) for falling below the **10 t/s** interactive speed floor or being superseded by a faster quant/architecture.

### Tess-4.5-27B (`Q6_K`, migtissera) `[Retired 2026-12-07]`
- **Function:** Testing candidate (`V1` / `R1`).
- **Speed:** `9.56 t/s` (code) / `9.63 t/s` (general) on Vulkan (`9.48 t/s` code on `ROCm_bench.py`).
- **Verdict:** Retired for falling below the `10 t/s` speed floor (27B dense bandwidth ceiling on Strix Halo).
- **File Status:** On disk (`/home/fishtex/model_testing/download/migtissera/Tess-4.5-27B-Q6_K.gguf`), removed from active benchmark rosters.

### Hemmingway-1.5-Unlocked (`i1-Q6_K`, mradermacher) `[Retired 2026-12-07]`
- **Function:** Testing candidate (`V9` / `R9`).
- **Speed:** `9.66 t/s` (code) on Vulkan (`9.62 t/s` code on `ROCm_bench.py`).
- **Verdict:** Retired for falling below the `10 t/s` speed floor.
- **File Status:** On disk (`/mnt/ai_vault/testing/gufo_challengers/mradermacher/Hemmingway-1.5-Unlocked.i1-Q6_K.gguf`), removed from active benchmark rosters.

### Kimi-Dev-72B (`Q6_K`, unsloth) `[Retired 2026-12-07]`
- **Function:** Writer `S1` step-down candidate (`V15` / `R15`).
- **Speed:** `3.49 t/s` (code) on Vulkan; `3.50 t/s` (code) / `3.46 t/s` (general) on `ROCm_bench.py`.
- **Verdict:** Retired as a `72B` dense model hitting the Strix Halo memory-bandwidth wall (`~61 GiB` active per token). Audit of the archived May 4 `Kimi-Dev-72B_server.log` confirmed the earlier `43.9 t/s` run had actually loaded `Gpt-Oss-120B` (`Q8_0`, 36-layer MoE, 4/128 experts active) under that path. Replaced in `V15`/`R15` by `bartowski/kldzj_gpt-oss-120b-heretic-MXFP4_MOE` (`~51.8 t/s`).
- **File Status:** On disk (`/home/fishtex/ai_vault/Writer/unsloth/Q6_K/`), removed from active benchmark rosters.

### Qwen3.8-27B-CRACK (`Q6_K`, dealignai) `[Retired 2026-12-07, deleted from disk 2026-12-07]`
- **Function:** Testing candidate (`V4` / `R4` / `G2`).
- **Speed:** `9.56 t/s` (code) on Vulkan, `9.60 t/s` on `ROCm_bench.py`, `~10.2 t/s` on `gufo` (without `dflash2`; `dflash2` caused `signal 11` on `gufo`).
- **Verdict:** Retired for falling below/borderline on the `10 t/s` floor and replaced by `Qwen3.8-27B-CRACK-Q4_K_M.gguf` (`~12.3 t/s` on `gufo`).
- **File Status:** `DELETED` (`/mnt/ai_vault/testing/gufo_challengers/dealignai/Qwen3.8-27B-CRACK-Q6_K.gguf`)

### Mistral-Nemo-Instruct-2407 (`Q6_K`, bartowski) `[Retired 2026-12-07]`
- **Function:** Writer `A3` step-down candidate (`V16` / `R16`).
- **Speed:** `21.20 t/s` (code) / `20.72 t/s` (general) on Vulkan (`21.42` / `20.87 t/s` on `ROCm_bench.py`).
- **Verdict:** Retired for failing the `Q4` `"valuation"` negative constraint (`"subjective valuations"`) and hallucinating a fake author (`Brăndăr & Károlyi`); superseded by Gemma-4 and Qwen4.
- **File Status:** On disk (`/home/fishtex/ai_vault/Writer/bartowski/Mistral-Nemo-Instruct-2407-Q6_K.gguf`), removed from active Writer rotation.

### Smaug-Humanizer (`Q6_K`, abacusai) `[Retired 2026-12-07]`
- **Function:** Testing candidate (`V2` / `R2`).
- **Speed:** `18.2–19.2 t/s` (`20.6 t/s` decode).
- **Verdict:** Retired as broken (`0/8` usable outputs—echoes prompts on Code/`Q1`–`Q4` and regurgitates the `Q5` PDF verbatim).
- **File Status:** On disk (`/home/fishtex/model_testing/download/abacusai/Smaug-Humanizer-Q6_K.gguf`).

### Command-R-35B-Dark-Horror (`Q5_K_S`, DavidAU) `[Retired 2026-12-07]`
- **Function:** Tabletop `S1-Rules` candidate (`05 - Tabletop Copilot`).
- **Speed:** `8.3 t/s`.
- **Verdict:** Retired for falling below the `10 t/s` floor; replaced by `gemma-4-26B-A4B-Q6` / `dealignai-Qwen4-35B-A3B-Q4`.
- **File Status:** On disk (`/home/fishtex/ai_vault/Tabletop/DavidAU/DavidAU-CommandR-Horror/Command-R-35B-Dark-Horror-V2-D_AU-Q5_k_s.gguf`).

### Skyfall-31B-v4.2 (`Q6_K`, TheDrummer) `[Retired 2026-12-07]`
- **Function:** Tabletop `S1-Worldbuild` candidate (`05 - Tabletop Copilot`).
- **Speed:** `7.6 t/s`.
- **Verdict:** Retired for falling below the `10 t/s` floor; replaced by `gemma-4-26B-roleplay-v2` (`52–54 t/s`).
- **File Status:** On disk (`/home/fishtex/ai_vault/Tabletop/TheDrummer/TheDrummer-Skyfall-v4.2/Skyfall-31B-v4y-Q6_K.gguf`).

### Laguna-S-2.1-CRACK (`Q4_K_M`, dealignai) `[Retired 2026-12-07]`
- **Function:** Testing candidate (`V11` / `R11`).
- **Speed:** `26.1–27.3 t/s` (`29.0–29.1 t/s` decode).
- **Verdict:** Retired as strictly superseded by `Laguna-S-2.1-Heretic-Q4` (`33.0 t/s` wall / `35.7 t/s` decode) and `Laguna-S-2.1-UD-Q5_K_XL`, with the same `R_1` `sf` bug and no quality edge.
- **File Status:** On disk (`/mnt/ai_vault/testing/gufo_challengers/Laguna-S-2.1-CRACK/Laguna-S-2.1-CRACK-Q4_K_M.gguf`).


## 10. Retired — 2026-12-07, Fleet Consolidation (7-Model-Per-Seat Cap)

> Dropped during the December 7 fleet consolidation pass (`02`–`05` capped at 7 models per task sheet). These models were tested and retired because they were redundant/overlapping with higher-scoring kept models or trailed kept alternatives on speed-to-quality.

### Qwen3.8-27B-Fable-Distill (`Q6_K`, TeichAI) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Generalist `A4` / Writer `A4`.
- **Verdict:** Redundant 27B dense model outpaced by `Qwen4-35B-A3B` MoEs (`61–67 t/s`) and `Huihui-Qwen3.8-27B`; `dflash2` also segfaults on current `gufo` for Qwen3.8-27B.
- **File Status:** `DELETED`

### Hemmingway-1 (`Q6_K`, mradermacher) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Generalist `A5`.
- **Verdict:** Superseded by `dealignai-Qwen4-35B-A3B-Q4` and `gpt-oss-120b-heretic-MXFP4` on speed-to-quality.
- **File Status:** `DELETED`

### qwen3.8-27b-opus-distill (`Q6_K`, rico03) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Writer `A3`.
- **Verdict:** Redundant 27B dense reasoning-distill superseded by `Qwen4-35B-A3B` MoEs and `gpt-oss-120b-heretic-MXFP4`.
- **File Status:** `DELETED`

### Ornith-1.5-122B-UNCENSORED (`Q4_K_M`, dealignai) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Generalist `A6` (`22.1 t/s`, `74 GiB`).
- **Verdict:** Unsupported in `gufo` (`qwen35moe`); overlapped by faster `Ornith-1.5-35B-A3B-CRACK` (`63–65 t/s`), `gpt-oss-120b-heretic-MXFP4` (`48–52 t/s`), and `Laguna-S-2.1-UD-Q5_K_XL` (`262k` ctx).
- **File Status:** `DELETED`

### Qwen3.8-9B (`Q6_K`, empero-ai) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Generalist `A8`.
- **Verdict:** Redundant lightweight utility; superseded by `DeepSeek-Coder-V2-Lite-Q6` (`83–85 t/s`) and `gemma-4-26B-A4B-Q6` (`46–49 t/s`).
- **File Status:** `DELETED`

### Qwen3-Coder-30B-A3B-Instruct-1M (`UD-Q6_K_XL`, unsloth) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Coder `A5` (`59.4 t/s`, `1M` ctx).
- **Verdict:** Trimmed under the 7-model Coder cap; superseded for daily use by `DeepSeek-Coder-V2-Lite-Q6`, `Tiel-Coder-35B`, and `gemma-4-26B-A4B-Q6`.
- **File Status:** `DELETED`

### OpenAI-20B-NEO-CODE-DIMAT (`MXFP4_MOE`, DavidAU) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Coder `A6` (`77.8 t/s`).
- **Verdict:** Redundant lightweight coder; superseded by `DeepSeek-Coder-V2-Lite-Q6` (`83–85 t/s`).
- **File Status:** `DELETED`

### GPT-OSS-Coder (`120B`, exalandru) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Coder `A7` (`34.5 t/s`, `~63 GiB`).
- **Verdict:** Directly superseded by `kldzj_gpt-oss-120b-heretic-MXFP4_MOE` (`48–52 t/s`).
- **File Status:** `DELETED`

### Nemotron-3-Super-120B-A12B-Uncensored (`Q5_K_M`, timteh673) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Writer `A6` (`~90 GiB`, `1M` ctx).
- **Verdict:** Trimmed for disk space and speed-to-quality; `Laguna-S-2.1-UD-Q5_K_XL` (`262k` ctx) covers long-document extraction cleanly.
- **File Status:** `DELETED`

### NVIDIA-Nemotron-3-Super-120B-A12B-BF16-heretic (`i1-Q5_K_M`) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Tabletop `A1-LongMemory` (`13.7 t/s`, `~90 GiB`).
- **Verdict:** Duplicate `~90 GiB` Nemotron-3 weight; `Laguna-S-2.1-Heretic-Q4` (`33–35 t/s`) and `gemma-4-26B-A4B-Q6` (`46–49 t/s`, `262k` ctx) cover Tabletop campaign memory faster.
- **File Status:** `DELETED`

### L3-Stheno-Maid-Blackroot-Grand-HORROR-16B (`Q6_K-imat`, DavidAU) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Tabletop `A1-SceneOnly` (`15.4 t/s`, `8k` ctx).
- **Verdict:** Inadequate `8,192` context cap and slower than `gemma-4-26B-roleplay-v2` (`52–54 t/s`, `131k` ctx) and `Laguna-S-2.1-Heretic-Q4` (`33–35 t/s`, `131k` ctx).
- **File Status:** `DELETED`

### zai-org GLM-4.5-Air (`Q5_K_M`) `[Retired 2026-12-07, deleted from disk]`
- **Former Seat:** Writer `A7` / Tabletop `A1-Alternate` (`14.3 t/s`).
- **Verdict:** Superseded by `Laguna-S-2.1-Heretic-Q4` (`33–35 t/s`, 2.4× faster) and `gemma-4-26B-A4B-Q6` (`46–49 t/s`).
- **File Status:** `DELETED`
