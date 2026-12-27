# Methodology

## Model

- **Loyal 6GB** by Loyal AI — 27B-parameter ternary quantization (TQ1_0, 1.69 bits/weight), 5.73 GiB (5,734,997,800 bytes) GGUF.
- Publisher's SHA-256 digest matched the downloaded file exactly.
- llama.cpp reports the architecture as `qwen35 27B TQ1_0 - 1.69 bpw ternary` (the model card says "Qwen3.8-27B" — naming discrepancy noted, not resolved).
- 24% of the layers are linear attention (Gated DeltaNet).
- Thinking mode is **on by default**; it was left on for the whole measurement (see Configuration).

## Build

- Base: llama.cpp at the exact commit pinned by the model card (`1f1e6cb26`), plus the official patch that adds the TQ1_0 CUDA kernel (the stock build cannot decode this quantization).
- Toolchain: CMake + nvcc, CUDA build for aarch64 / compute capability 12.1 (Blackwell). No prebuilt binary from the publisher exists for this GPU generation.
- The patched build compiles and runs the ternary kernels on sm_121 without modification.

## Inference server

- `llama-server` (same build), OpenAI-compatible `/v1` endpoint on localhost.
- Flags: `-ngl 99` (all layers on GPU), `--ctx-size 196608`, `--flash-attn on`.
- 128 GB unified memory: 5.73 GiB weights + ~12 GiB KV (192K, 16-bit) + compute buffers ≈ 19 GiB peak — no CPU spillover.
- No other workload shared the GPU during measurement.

## Eval suite

In-house Python suite (stdlib only, no third-party deps), run twice: **v1** (baseline) and **v2** (v1 + 2 multi-turn function-calling tasks). Categories:

| Category | What it measures | Grading |
|---|---|---|
| Reasoning | multi-step math and logic prompts | exact answer |
| Code | the model writes a Python solution; the solution is **executed locally** against hidden test cases | tests pass |
| Instructions | strict format constraints (length, structure, exact JSON, no extra words) | all constraints hold |
| Extraction | structured JSON extraction from prose | parsed + field-exact |
| Tools / function calling | correct tool selection, arguments, and (v2) multi-turn: acting on a tool result, reporting a tool failure | exact call + correct final answer |
| Context (needle) | a hidden token buried in an 8K / 32K / 100K-token filler document; the model must report it | exact token |
| Speed | TTFT, single-stream tok/s, and 4 concurrent requests | timing |

Defaults: 2 reps per task, `max_tokens 8192`, 900 s per-request timeout.

## Thinking mode (important caveat)

The `reasoning: false` parameter in the chat payload is **ignored** by this llama.cpp build, so every call includes the model's thinking (100–500+ extra tokens in a separate `reasoning_content` field before the visible answer). This matches the model's default behaviour and, by extension, the publisher's own benchmark conditions. Consequences: latencies below include thinking time, and streaming speed includes thinking tokens.

## Reproducibility

- All per-task outputs are in `data/v1/raw.jsonl` and `data/v2/raw.jsonl` (task id, pass/fail, latency, completion tokens, finish reason).
- To reproduce: rebuild llama.cpp at the pinned commit + patch, serve the GGUF with the flags above, point the suite at the endpoint.
- The suite's prompts are intentionally not published in this report (internal evaluation material); the categories and grading rules above describe what was measured.

## Anonymization

This report was scrubbed before publication: no internal hostnames, IP addresses, file paths, usernames, credentials or fleet aliases. The only identifying facts are public: the model (public release), the platform (DGX Spark / GB10), and the public llama.cpp commit.
