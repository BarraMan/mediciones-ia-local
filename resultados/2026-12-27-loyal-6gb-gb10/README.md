# Loyal 6GB (27B ternary TQ1_0) on a DGX Spark (GB10) — measurement report

**Date:** 2026-12-27 · **Model:** Loyal 6GB (27B, ternary TQ1_0, 1.69 bpw, 5.73 GiB weights) · **Platform:** NVIDIA DGX Spark (GB10, aarch64, compute capability 12.1, 128 GB unified memory)

> Fully anonymized measurement report: no internal hostnames, IPs, paths or credentials. All raw data is included under `data/`.

## Executive summary

- The model loads **100% on GPU** with a patched llama.cpp build that adds the TQ1_0 (ternary 1.0-bit) CUDA kernel required by the quantization; the official model card ships no prebuilt binary for this GPU generation.
- Quality on an in-house eval suite (reasoning, code generation **executed**, instruction following, extraction, function calling, needle-in-haystack 8K/32K/100K): **100% on instructions, function calling and long context; 88–96% reasoning; 50–58% code execution (weakest area); 83% extraction**. Zero infrastructure errors across 140 completed tasks.
- Speed: **22.6 tok/s** single-stream generation, **42–44 tok/s aggregated at 4 concurrent requests**, 0.5–2.0 s TTFT, 492 tok/s prompt processing.
- Verdict by platform: the DGX Spark is the optimal platform (full context, usable speed); a 32 GB Xavier-class board would fit the context but needs a separate compile check for its older GPU architecture; an 8 GB Orin-class board is too tight for the context that makes the model useful.

## Results (eval suite v1 / v2, 2 reps, thinking ON)

| Category | Suite v1 (68 tasks) | Suite v2 (72 tasks) |
|---|---|---|
| Reasoning (math + logic) | 23/24 (96%) | 21/24 (88%) |
| Code (generated **and executed** locally) | 7/12 (58%) | 6/12 (50%) |
| Instruction following (formats, constraints, exact JSON) | 12/12 (100%) | 12/12 (100%) |
| Extraction (JSON from text) | 5/6 (83%) | 5/6 (83%) |
| Function calling (single + multi-turn) | 10/10 (100%) | 14/14 (100%) |
| Needle-in-haystack 8K / 32K / 100K | 3/3 (100%) | 3/3 (100%) |
| Infrastructure errors | 0 | 0 |

Suite v2 is a strict superset of v1 (adds two multi-turn function-calling tasks: tool result → final answer, and tool failure → error reporting). The reasoning/code deltas between runs are sampling variance (thinking ON, ~12 samples per category), not regression: identical binary and server.

## Speed

| Metric | Value |
|---|---|
| Prompt processing (llama-bench pp512) | 491.97 ± 10.18 tok/s |
| Generation (llama-bench tg512) | 20.23 ± 0.39 tok/s |
| Time to first token (eval suite) | 0.505–2.048 s |
| Single-stream generation (eval suite) | 22.6 tok/s |
| 4 concurrent requests (eval suite) | 42.4–43.7 tok/s aggregated |

The GB10's memory bandwidth (~273 GB/s, shared CPU+GPU) caps generation at roughly 273 / 5.73 ≈ 48 tok/s theoretical; 20–23 tok/s measured is ~45% of the ceiling, typical for a young ternary kernel with 24% linear-attention layers. The same model measures 39–50 tok/s on an RTX 5070 (GDDR7, ~500 GB/s+).

## Configuration

- llama.cpp build `1f1e6cb26` + the model card's official patch (TQ1_0 CUDA kernel), built from source with CMake
- `llama-server`: model 100% on GPU (`-ngl 99`), `--ctx-size 196608`, `--flash-attn on`, OpenAI-compatible endpoint
- Model: 5,734,997,800 bytes on disk (SHA-256 `fd6c4ab8…` per the publisher's digest); internal arch string reported by llama.cpp: `qwen35 27B TQ1_0 - 1.69 bpw ternary`
- Thinking mode: **ON** (the model's default; the `reasoning: false` payload parameter is ignored by this llama.cpp build — results reflect out-of-the-box behaviour, same as the publisher's benchmarks)

## Notes and limitations

- **Context:** the 100K needle test generates ~140K tokens in total (haystack + prompt + answer), so the server needs ≥ 192K context, not 128K.
- **Code execution** is the model's weak spot: the suite actually runs the generated code; a model can write plausible-looking code that fails its tests.
- The model card describes the training base as "Qwen3.8-27B"; llama.cpp detects the GGUF architecture as `qwen35 27B`. Worth a note to the publisher.
- Single-node measurement; no multi-request soak test beyond the 4-way concurrent speed probe.
- KV cache is 16-bit: 192K context ≈ 12 GiB; 262K (the model's full advertised context) ≈ 16 GiB + 5.73 GiB weights ≈ 22 GiB — fits in 64 GB free, so the full context is reachable on this platform.

## Files

- `methodology.md` — build details, server config, eval-suite categories, reproducibility
- `results.md` — full per-task breakdown and limitations
- `data/v1/`, `data/v2/` — raw.jsonl (one line per task), summary.csv, report.md
- `data/llama-bench.txt` — raw llama-bench output
