#!/usr/bin/env python3
# =============================================================================
# FishTex Benchmark Merger -- merge_results.py
#
# N-way, model-first merge of the Markdown reports written by fish_bench.py and
# of the archived reports written by the four legacy *_bench_*.py scripts.
#
# Usage:
#   python merge_results.py bench_general_*.md
#   python merge_results.py bench_code_llama-rocm_x.md bench_code_gufo_x.md -o code.md
#   python merge_results.py --dry-run "Old Data/May 9/rocm.md" "Old Data/May 9/vulkan.md"
#
# Engine and suite are auto-detected per file: first from the
# bench_<suite>_<engine>_<timestamp>.md / fishtex_<suite>_<engine>_<timestamp>
# name, then from the in-file header (`# FishTex <suite> Benchmark - <engine>`
# plus the **Engine:** line).  Archived names that carry a quant tier instead of
# an engine (bench_general_Q8_20260504_222501.md) resolve through the header;
# whatever stays unresolved is reported as "unknown" instead of being guessed.
#
# Two report layouts are understood:
#   A  ## Model: <alias>  +  ### <prompt_id>  +  | Metric | Value | table   (new + May-9)
#   B  #  <alias>         +  ##  <prompt_id>  +  **Speed:** x t/s | **Tokens:** n | **Time:** ys
#
# Output structure per model (the model-first layout is unchanged on purpose):
#   ## <model>
#   ### <engine>            that engine's prompts, metric tables and responses
#   ### Speed Comparison    multi-column decode t/s, one column per engine
#   ### Prefill Comparison  multi-column prefill t/s
#   ### TTFT Comparison     gufo `ttft_ms` vs llama.cpp value derived from `prompt_ms`
#
# Unlike the two-file original there is no ROCm/Vulkan hard-coding and no zip()
# roster truncation: models present in only a subset of the inputs are kept and
# reported with MISSING_METRIC_MESSAGE in the empty cells.
# =============================================================================

import argparse
import glob
import os
import re
import sys
from collections import OrderedDict
from datetime import datetime

ENCODING = "utf-8"
MISSING_METRIC_MESSAGE = "Not Recorded in Original File"
NA = "n/a"
EMPTY = "---"
MAX_META_LINES = 14          # per-model / per-prompt metadata sits at the top
SKIP_SECTIONS = ("run complete",)
CANONICAL_ENGINES = ("llama-rocm", "llama-vulkan", "gufo", "gufo-laguna")

# Detection walks this tuple in order, so the most specific engine always wins:
# a laguna report also contains the word "gufo", and a llama-vulkan report also
# contains "llama.cpp", so the laguna/vulkan markers are tested first.
ENGINE_TOKENS = (
    ("gufo-laguna", ("laguna",)),
    ("llama-vulkan", ("llama-vulkan", "build-vulkan", "vulkan")),
    ("llama-rocm", ("llama-rocm", "build/bin/llama-server", "rocm")),
    ("gufo", ("gufo-runtime", "serve llm", "gufo")),
)
SUITE_WORDS = {"code": "code", "coding": "code", "general": "general"}

# Metric keys, matched against the first column of a `| Metric | Value |` table
# or against a `**Label:** value` line.  Labels match exactly or by prefix, so
# "barrier_ms (excluded from predicted_ms)" still lands on barrier_ms.
METRIC_LABELS = OrderedDict((
    ("decode_tps", ("speed", "decode t/s", "decode", "predicted t/s", "generation t/s")),
    ("prefill_tps", ("prefill t/s", "prefill", "prompt t/s")),
    ("ttft_ms", ("ttft_ms", "ttft")),
    ("prompt_ms", ("prompt_ms",)),
    ("predicted_ms", ("predicted_ms",)),
    ("barrier_ms", ("barrier_ms",)),
    ("acceptance_pct", ("acceptance_pct", "acceptance %")),
    ("out_tokens", ("output tokens", "completion tokens", "tokens")),
    ("in_tokens", ("input tokens", "prompt tokens")),
    ("wall_s", ("time",)),
))

MODEL_META_LABELS = {
    "path": "path", "model path": "path",
    "context": "context", "gpu layers": "gpu_layers", "gpu layer": "gpu_layers",
    "kv cache": "kv_cache", "engine": "engine", "log file": "log",
    "started": "started", "prompts completed": "prompts_completed",
    "prompts run": "prompts_completed", "average speed": "avg_tps",
    "avg t/s": "avg_tps", "total time": "total_time",
}

# Per-model comparison tables: metric key, title, column label, format, direction
COMPARISONS = (
    ("decode_tps", "Speed Comparison", "Decode t/s", "%.2f", "max"),
    ("prefill_tps", "Prefill Comparison", "Prefill t/s", "%.2f", "max"),
    ("ttft_ms", "TTFT Comparison", "TTFT (ms)", "%.1f", "min"),
)

TABLE_ROW = re.compile(r"^\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*$", re.MULTILINE)
INLINE_LABEL = re.compile(r"\*\*\s*([^:*]+?)\s*:?\s*\*\*\s*:?\s*([^|\n]*)")
NUMERIC = re.compile(r"[-+]?\d[\d,]*\.?\d*(?:[eE][-+]?\d+)?")
RESPONSE_HEADING = re.compile(r"\*\*\s*Response:?\s*\*\*", re.IGNORECASE)
MODEL_HEADING = re.compile(r"^##\s+Model:", re.IGNORECASE | re.MULTILINE)
TITLE_RE = re.compile(r"^#\s+fishtex\s+(?P<suite>code|coding|general)\s+benchmark",
                      re.IGNORECASE | re.MULTILINE)
FILENAME_RE = re.compile(r"(?:bench|fishtex)[_-](?P<suite>code|coding|general)[_-]"
                        r"(?P<engine>[a-z0-9][a-z0-9._-]*?)[_-]?\d{8}[_-]?\d{6}",
                        re.IGNORECASE)
PROMPT_ID_RE = re.compile(r"^(?P<kind>Q\d|R_\d|Py_\d|Ju_\d)", re.IGNORECASE)


# =============================================================================
# 1. PARSING HELPERS
# =============================================================================
def read_text(path):
    """fish_bench.py writes utf-8; errors="replace" keeps one mojibake archive
    file from aborting a whole merge."""
    with open(path, "r", encoding=ENCODING, errors="replace") as handle:
        return handle.read()


def norm_label(label):
    return re.sub(r"\s+", " ", str(label or "").strip().lower())


def to_number(text):
    """'47.76 t/s' -> 47.76;  'n/a' / '—' / None -> None."""
    if text is None:
        return None
    clean = str(text).replace("**", "").replace("`", "").replace(",", "").strip()
    if not clean or norm_label(clean) in ("n/a", "na", "-", EMPTY,
                                          norm_label(MISSING_METRIC_MESSAGE)):
        return None
    found = NUMERIC.search(clean)
    try:
        return float(found.group(0)) if found else None
    except ValueError:
        return None


def metadata_lines(lines, limit=MAX_META_LINES):
    """Leading metadata lines of a section: stop at the first code fence, the
    first **Response:** marker or `limit` lines, whichever comes first."""
    kept = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or RESPONSE_HEADING.match(stripped):
            break
        kept.append(line)
        if len(kept) >= limit:
            break
    return kept


def metadata_region(text, limit=MAX_META_LINES):
    """Metadata part of a heading block, i.e. everything after its own heading."""
    return "\n".join(metadata_lines(text.split("\n")[1:], limit))


def split_sections(text, level):
    """Split a document into its `#`*level sections, heading line included."""
    positions = [m.start() for m in re.finditer(r"^#{%d} " % level, text, re.MULTILINE)]
    return [text[pos:positions[i + 1]] if i + 1 < len(positions) else text[pos:]
            for i, pos in enumerate(positions)]


def heading_name(section):
    """'## Model: Foo', '# Foo' and '### Q1_...' all yield the bare name."""
    name = section.strip().split("\n")[0].lstrip("#").strip()
    for prefix in ("Model:", "Model :"):
        if name.lower().startswith(prefix.lower()):
            name = name[len(prefix):].strip()
    return re.sub(r"\s+", " ", name)


def parse_labeled_metrics(region, labels):
    """Pull numbers out of `| Metric | Value |` rows and/or `**Label:** value`
    lines.  Metrics that are absent stay absent from the returned dict."""
    pairs = [(norm_label(a), b) for a, b in TABLE_ROW.findall(region or "")]
    pairs += [(norm_label(a), b) for a, b in INLINE_LABEL.findall(region or "")]
    found = {}
    for key, aliases in labels.items():
        for label, raw in pairs:
            if any(label == alias or label.startswith(alias) for alias in aliases):
                value = to_number(raw)
                if value is not None:
                    found[key] = value
                    break
    return found


def extract_response(block):
    """Prompt body: the text after **Response:** (layout A) or, when that marker
    is absent, everything after the leading metadata lines (layout B)."""
    marker = RESPONSE_HEADING.search(block)
    if marker:
        return block[marker.end():].strip()
    lines = block.split("\n")
    return "\n".join(lines[1 + len(metadata_lines(lines[1:])):]).strip()


# =============================================================================
# 2. REPORT PARSING
# =============================================================================
def extract_model_data(section, prompt_level):
    """Parse one model section.

    Returns (meta, prompts) where `meta` is a dict of per-model metadata (path,
    context, gpu_layers, kv_cache, engine, log, started, prompts_completed,
    avg_tps, total_time) and `prompts` is an OrderedDict of
    prompt_id -> {decode_tps, prefill_tps, ttft_ms, prompt_ms, predicted_ms,
    barrier_ms, acceptance_pct, out_tokens, in_tokens, wall_s, response}.
    """
    cut = re.search(r"^#{%d} " % prompt_level, section, re.MULTILINE)
    meta = parse_labeled_metrics(section[:cut.start()] if cut else section,
                                 MODEL_META_LABELS)
    prompts = OrderedDict()
    for block in split_sections(section, prompt_level):
        prompt_id = heading_name(block)
        if not prompt_id:
            continue
        metrics = parse_labeled_metrics(metadata_region(block), METRIC_LABELS)
        metrics["response"] = extract_response(block)
        prompts[prompt_id] = metrics
    return meta, prompts


def mean(values):
    values = [v for v in values if isinstance(v, (int, float))]
    return sum(values) / len(values) if values else None


def parse_md_into_models(filepath):
    """Parse one benchmark report into (header_text, models_dict, run_complete).

    models_dict maps model alias -> {"meta": {...}, "prompts": OrderedDict}.
    Layout A (`## Model: <alias>` + `### <prompt_id>`) is detected by the presence
    of a `## Model:` heading; layout B (`# <alias>` + `## <prompt_id>`, one model
    per file) is the fallback.  Returns None when the file holds no usable model
    or prompt sections at all (e.g. a bare `00_summary.md`).
    """
    content = read_text(filepath)
    if not content.strip():
        return None
    level_two = split_sections(content, 2)
    promptish_two = any(PROMPT_ID_RE.match(heading_name(s)) for s in level_two)
    if MODEL_HEADING.search(content) or (not promptish_two
                                          and any(split_sections(s, 3) for s in level_two)):
        model_level, prompt_level = 2, 3
        sections = list(level_two)
    else:
        model_level, prompt_level = 1, 2
        sections = split_sections(content, 1)
    models, extras, run_complete = OrderedDict(), [], ""
    for section in sections:
        name = heading_name(section)
        if not name:
            extras.append(section.strip())
            continue
        if norm_label(name) in SKIP_SECTIONS:
            run_complete = section.strip()
            continue
        meta, prompts = extract_model_data(section, prompt_level)
        if not prompts and not meta:
            extras.append(section.strip())
            continue
        models[name] = {"meta": meta, "prompts": prompts, "section": section.strip()}
    if not models:
        return None
    header = content[:content.find("#" * model_level + " ")].strip()
    return {"path": filepath, "name": os.path.basename(filepath), "header": header,
            "models": models, "extras": extras, "run_complete": run_complete}


# =============================================================================
# 3. ENGINE / SUITE DETECTION
# =============================================================================
def match_engine(text):
    """Canonical engine name whose markers appear in `text`, else None."""
    haystack = (text or "").lower()
    for name, tokens in ENGINE_TOKENS:
        if any(token in haystack for token in tokens):
            return name
    return None


def suite_from_prompt_ids(prompt_ids):
    kinds = {m.group("kind").lower()[0] for pid in prompt_ids
             for m in [PROMPT_ID_RE.match(pid)] if m}
    if "q" in kinds:
        return "general"
    if kinds & {"r", "p", "j"}:
        return "code"
    return None


def detect_metadata(report):
    """Fill in engine / suite for a parsed report, preferring the filename.

    Sets report["engine"], report["suite"] and report["detected"] (where the value
    came from).  Unknown engines stay "unknown" -- nothing is guessed silently.
    """
    models = report["models"]
    prompt_ids = [pid for data in models.values() for pid in data["prompts"]]
    engine = suite = None
    origins = []

    hit = FILENAME_RE.search(report["name"])
    if hit:
        suite = SUITE_WORDS.get(hit.group("suite").lower())
        if suite:
            origins.append("filename:suite")
        engine = match_engine(hit.group("engine"))
        if engine:
            origins.append("filename:engine")

    head = "\n".join((report["header"] or "").split("\n")[:40])
    if suite is None:
        title = TITLE_RE.search(head) or TITLE_RE.search(
            "\n".join(read_text(report["path"]).split("\n")[:5]))
        if title:
            suite = SUITE_WORDS[title.group("suite").lower()]
            origins.append("title")
    if engine is None:
        engine = match_engine(head) or match_engine(
            "\n".join(read_text(report["path"]).split("\n")[:40]))
        if engine:
            origins.append("header")
    if suite is None:
        suite = suite_from_prompt_ids(prompt_ids)
        if suite:
            origins.append("prompt-ids")

    report["engine"] = engine or "unknown"
    report["suite"] = suite or "unknown"
    report["detected"] = "+".join(origins) or "none"
    report["engine_raw"] = hit.group("engine") if hit else ""
    return report


def ttft_provenance(report):
    """How this engine's TTFT column was produced (gufo reports it, llama.cpp
    engines only expose prompt_ms, so their number is derived)."""
    metrics = [m for data in report["models"].values() for m in data["prompts"].values()]
    if any(isinstance(m.get("ttft_ms"), (int, float)) for m in metrics):
        return "reported `ttft_ms`"
    if any(isinstance(m.get("prompt_ms"), (int, float)) for m in metrics):
        return "derived from `prompt_ms`"
    return MISSING_METRIC_MESSAGE


def model_averages(data):
    """Per-model averages: the report's own **Average speed** when present,
    otherwise the mean of its per-prompt values.  TTFT falls back to prompt_ms."""
    prompts = list(data["prompts"].values())
    decode = data["meta"].get("avg_tps")
    if not isinstance(decode, (int, float)):
        decode = mean([m.get("decode_tps") for m in prompts])
    ttft = mean([m.get("ttft_ms") if isinstance(m.get("ttft_ms"), (int, float))
                 else m.get("prompt_ms") for m in prompts])
    return {"decode_tps": decode,
            "prefill_tps": mean([m.get("prefill_tps") for m in prompts]),
            "ttft_ms": ttft,
            "prompts": len(prompts)}


# =============================================================================
# 4. SECTION RENDERING
# =============================================================================
def strip_model_heading(section_text, demote=True):
    """Drop a model section's own heading so it can be embedded under a
    `### <engine>` sub-heading; `###` prompt headings become `####`."""
    lines = section_text.split("\n")
    start = 1
    while start < len(lines) and lines[start].strip() == "":
        start += 1
    body = "\n".join(lines[start:]).strip()
    return re.sub(r"^###( +)", r"####\1", body, flags=re.MULTILINE) if demote else body


def drop_responses(text):
    """Remove every **Response:** body, keeping metrics only (--no-responses)."""
    kept, skipping = [], False
    for line in text.split("\n"):
        stripped = line.strip()
        if RESPONSE_HEADING.match(stripped):
            skipping = True
            continue
        if skipping and (line.startswith("#") or stripped == EMPTY):
            skipping = False
        if not skipping:
            kept.append(line)
    return "\n".join(kept).strip()


def build_comparison_table(title, unit, row_label, rows, engines, pattern="%.2f",
                          direction=None, missing=NA, note=None, bold_rows=False,
                          level=3):
    """Render one multi-engine comparison table.

    `rows` maps row key -> {engine column: number or None}.  `direction` "max"
    (fastest wins) or "min" (lowest wins) appends a Best column whenever more
    than one engine supplied data.  Numeric columns stay right-aligned.
    """
    columns = list(engines)
    show_best = bool(direction) and len(columns) > 1
    head = [row_label] + columns + (["Best"] if show_best else [])
    lines = ["%s %s — %s\n" % ("#" * level, title, unit)]
    if note:
        lines.append("_%s_\n" % note)
    lines.append("| " + " | ".join(head) + " |")
    lines.append("|" + "|".join(["---"] + ["---:"] * (len(head) - 1)) + "|")
    for key, values in rows.items():
        cells, present = ["**%s**" % key if bold_rows else key], []
        for column in columns:
            value = values.get(column)
            if isinstance(value, (int, float)):
                cells.append(pattern % value)
                present.append((column, value))
            else:
                cells.append(missing)
        if show_best:
            if len(present) < 2:
                cells.append(NA)
            else:
                pick = (max if direction == "max" else min)(present, key=lambda kv: kv[1])
                cells.append("**%s**" % pick[0])
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def engine_label(rep, data):
    """`llama-rocm (context 65536, ngl 999, KV q8_0 compressed)` for one model."""
    meta = data.get("meta", {})
    bits = []
    if meta.get("context") is not None:
        bits.append("context %d" % meta["context"])
    if meta.get("gpu_layers") is not None:
        bits.append("ngl %d" % meta["gpu_layers"])
    if meta.get("kv_cache"):
        bits.append("KV %s" % meta["kv_cache"])
    return "%s (%s)" % (rep["engine_column"], ", ".join(bits)) if bits else rep["engine_column"]


def load_reports(paths):
    """Parse + detect every input file, skipping (with a warning) unusable ones."""
    reports = []
    for path in paths:
        parsed = parse_md_into_models(path)
        if parsed is None:
            print("[!] skipped (no model sections found): %s" % path)
            continue
        report = detect_metadata(parsed)
        for data in report["models"].values():
            data["avg"] = model_averages(data)
        reports.append(report)
    columns, seen = [], {}
    for report in reports:
        name = report["engine"]
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:
            name = "%s#%d" % (name, seen[name])
            print("[!] duplicate engine %s in %s — column renamed %s"
                  % (report["engine"], report["name"], name))
        report["engine_column"] = name
        columns.append(name)
    return reports, columns


# =============================================================================
# 5. MERGE
# =============================================================================
def expand_paths(arguments):
    """Expand globs (PowerShell does not expand them for us) and de-duplicate."""
    paths, unmatched = [], []
    for argument in arguments:
        hits = sorted(glob.glob(argument)) if glob.has_magic(argument) else [argument]
        if not hits:
            unmatched.append(argument)
        paths.extend(hits)
    if unmatched:
        print("[!] no file matched: %s" % ", ".join(unmatched))
    return list(OrderedDict.fromkeys(os.path.abspath(p) for p in paths))


def first_seen(reports, key):
    """Union of model aliases (key="models") or prompt ids (key="prompts") in
    input order; the first appearance decides the position in the output."""
    keys = []
    for rep in reports:
        items = rep["models"] if key == "models" else \
            OrderedDict((pid, None) for data in rep["models"].values() for pid in data["prompts"])
        for item in items:
            if item not in keys:
                keys.append(item)
    return keys


def value_grid(reports, outer, metric, model=None):
    """{row key: {engine column: number or None}} for one metric.

    `outer` is "models" (per-model averages) or "prompts" (per-prompt metrics,
    with `model` naming the model whose prompts to read).  An engine that never
    ran the model yields None -> MISSING_METRIC_MESSAGE downstream.
    """
    grid = OrderedDict()
    for key in first_seen(reports, outer):
        row = OrderedDict()
        for rep in reports:
            data = rep["models"].get(key) if outer == "models" else rep["models"].get(model)
            if data is None:
                row[rep["engine_column"]] = None
            elif outer == "models":
                row[rep["engine_column"]] = data["avg"].get(metric)
            else:
                row[rep["engine_column"]] = data["prompts"].get(key, {}).get(metric)
        grid[key] = row
    return grid


def default_output(reports, out_dir=None):
    """One naming scheme only: bench_<suite>_combined_<timestamp>.md."""
    suites = list(OrderedDict.fromkeys(r["suite"] for r in reports))
    base = out_dir or os.path.dirname(reports[0]["path"]) or "."
    return os.path.join(base, "bench_%s_combined_%s.md"
                        % (suites[0] if len(suites) == 1 else "mixed",
                           datetime.now().strftime("%Y%m%d_%H%M%S")))


def print_sanity(reports, columns):
    """Per-engine prompt-count sanity check, printed before anything is merged."""
    print("\n[+] %d report(s), %d model(s) in the union roster, %d engine column(s)"
          % (len(reports), len(first_seen(reports, "models")), len(columns)))
    for rep in reports:
        counts = sorted({len(data["prompts"]) for data in rep["models"].values()})
        print("    %-16s %-52s suite=%-8s models=%-3d prompts/model=%-5s via %s"
              % (rep["engine_column"], rep["name"], rep["suite"], len(rep["models"]),
                 "/".join(str(n) for n in counts) or "0", rep["detected"]))
    ids = first_seen(reports, "prompts")
    print("    prompt ids: %s" % (", ".join(ids) if ids else "(none)"))


def merge_files(paths, output_path=None, out_dir=None, include_responses=True,
                dry_run=False):
    """Merge 2+ benchmark reports into one model-first document; returns the path.

    The engine count is arbitrary: every input becomes one column in the Speed /
    Prefill / TTFT comparison tables, and a model only some engines ran is kept
    (empty cells get MISSING_METRIC_MESSAGE) instead of being dropped.
    """
    reports, columns = load_reports(expand_paths(paths))
    if not reports:
        print("[FATAL] no usable benchmark report found")
        return None
    if len(reports) == 1:
        print("[!] only one usable report — writing a single-engine document")
    print_sanity(reports, columns)
    if dry_run:
        print("[+] --dry-run: nothing written")
        return None

    output_path = output_path or default_output(reports, out_dir)
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    models = first_seen(reports, "models")
    provenance = "; ".join("%s = %s" % (r["engine_column"], ttft_provenance(r))
                           for r in reports)

    with open(output_path, "w", encoding=ENCODING) as out:
        out.write("# FishTex Benchmark — Combined Results (%d engines: %s)\n\n"
                  % (len(reports), ", ".join(columns)))
        out.write("**Generated:** %s\n" % stamp)
        out.write("**Suite:** %s\n"
                  % ", ".join(OrderedDict.fromkeys(r["suite"] for r in reports)))
        out.write("**TTFT provenance:** %s\n" % provenance)
        if not include_responses:
            out.write("**Note:** raw responses omitted (`--no-responses`)\n")
        out.write("**Total models:** %d (union across engines)\n\n" % len(models))
        out.write("| Source | Engine | Suite | Models | Prompts/model | Detected via |\n")
        out.write("|---|---|---|---:|---|---|\n")
        for rep in reports:
            counts = sorted({len(data["prompts"]) for data in rep["models"].values()})
            out.write("| `%s` | %s | %s | %d | %s | %s |\n"
                      % (rep["name"], rep["engine_column"], rep["suite"],
                         len(rep["models"]), "/".join(str(n) for n in counts) or "0",
                         rep["detected"]))
        out.write("\n---\n\n")
        for metric, title, unit, pattern, direction in COMPARISONS:
            out.write(build_comparison_table(
                "Global %s" % title, unit, "Model",
                value_grid(reports, "models", metric), columns,
                pattern=pattern, direction=direction, missing=MISSING_METRIC_MESSAGE,
                bold_rows=True, level=2) + "\n")
        out.write("---\n\n")

        for model in models:
            out.write("## %s\n\n" % model)
            present = [r for r in reports if model in r["models"]]
            absent = [r["engine_column"] for r in reports if model not in r["models"]]
            out.write("- **Engines:** %s\n" % " · ".join(
                engine_label(r, r["models"][model]) for r in present))
            if absent:
                out.write("- **No data from:** %s\n" % ", ".join(absent))
            out.write("\n")
            for rep in reports:
                out.write("### %s\n\n" % rep["engine_column"])
                data = rep["models"].get(model)
                if data is None:
                    out.write("_No %s data for this model._\n\n" % rep["engine_column"])
                    continue
                body = strip_model_heading(data["section"])
                out.write((body if include_responses else drop_responses(body)) + "\n\n")
            for metric, title, unit, pattern, direction in COMPARISONS:
                note = ("TTFT provenance — %s" % provenance) if metric == "ttft_ms" else None
                out.write(build_comparison_table(
                    title, unit, "Prompt",
                    value_grid(reports, "prompts", metric, model), columns,
                    pattern=pattern, direction=direction, note=note) + "\n")
            out.write("---\n\n")

        out.write("## Merge Complete\n\n**Merged at:** %s\n\n" % stamp)
        for rep in reports:
            out.write("- `%s` — engine `%s`, suite `%s`, %d model(s)\n"
                      % (rep["path"], rep["engine_column"], rep["suite"],
                         len(rep["models"])))

    print("\n[+] Combined report written to: %s" % output_path)
    print("    Engines merged: %s" % ", ".join(columns))
    print("    Models merged:  %d" % len(models))
    print("    File size:      %.1f KB\n" % (os.path.getsize(output_path) / 1024))
    return output_path


# =============================================================================
# 6. CLI
# =============================================================================
EXAMPLES = """examples:
  python merge_results.py bench_general_*.md
  python merge_results.py bench_code_llama-rocm_x.md bench_code_gufo_x.md -o code_combined.md
  python merge_results.py --dry-run "Old Data/May 9/rocm.md" "Old Data/May 9/vulkan.md"
"""


def parse_args(argv=None):
    cli = argparse.ArgumentParser(
        prog="merge_results.py",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="N-way merge of FishTex benchmark reports into one model-first "
                    "document (engines are auto-detected per file).",
        epilog=EXAMPLES)
    cli.add_argument("files", nargs="+",
                     help="two or more benchmark report files; globs are expanded "
                          "here, so `bench_general_*.md` works from PowerShell too")
    cli.add_argument("-o", "--output",
                     help="output file name (default: bench_<suite>_combined_<timestamp>.md)")
    cli.add_argument("--out-dir",
                     help="directory for the generated report (default: the first input's directory)")
    cli.add_argument("--no-responses", action="store_true",
                     help="drop the raw response text and keep only the metrics")
    cli.add_argument("--dry-run", action="store_true",
                     help="print detected engine/suite/model/prompt counts; write nothing")
    return cli.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    merged = merge_files(args.files, output_path=args.output, out_dir=args.out_dir,
                         include_responses=not args.no_responses, dry_run=args.dry_run)
    return 0 if (merged or args.dry_run) else 1


if __name__ == "__main__":
    sys.exit(main())



