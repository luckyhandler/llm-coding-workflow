# Local inference: setup, runtime, and model selection

This page covers how to set up the local model server for your hardware, and why the worker runs on llama.cpp and not on Apple's MLX. You can re-run the measurements with the scripts named at the end.

## Hardware profiling and setup (Mac)

On a new laptop, run the hardware profiler first:

```bash
# Detect hardware and view recommended model and flags
./scripts/benchmark-and-configure.sh --dry-run

# Automatically apply optimal settings to .env
./scripts/benchmark-and-configure.sh --apply

# Optionally download missing recommended model
./scripts/download-model.sh <model-key>
```

### Supported hardware tiers

- Entry (≤8GB unified RAM): Gemma 2B / 4B Q4_K_M (16K context, 4 threads)
- Mid-range (16GB to 24GB unified RAM): Gemma 4 12B Q4_0 / 9B Q4_K_M (32K context)
- High performance (32GB to 48GB unified RAM): Gemma 4 12B Q4_0 (64K context, 8 Performance cores)
- Workstation (≥64GB unified RAM): Flint Q4_1 (128K context, unquantized KV cache). It needs llama.cpp >= 0.8.0 and reaches ~122 tok/s decode and ~3025 tok/s prefill on an M5 Max. Qwen3.8-27B UD-Q6_K_XL with `ngram-mod,draft-mtp` speculative decoding is the tested alternative (~41 tok/s decode, ~360 tok/s prefill).

The profiler keeps a model that is already set in `.env` and present on disk, so these recommendations apply to fresh setups.

After changing `.env`, run `./scripts/ensure-llama-server.sh --restart` so a running server picks up the new settings.

## Runtime backends (llama.cpp vs MLX)

Either runtime can serve the worker model. The harness above it stays the same.

| | `llama` (default) | `mlx` |
|---|---|---|
| Engine | `llama-server` (GGUF) | `mlx_lm.server` (MLX safetensors) |
| Port | 8090 | 8091 |
| M5 Neural Accelerators | not used | **used** (~1.4x prefill) |
| Cross-request prompt cache | slot prompt reuse | `--prompt-cache-size` |
| Setup | `llama.cpp` | `uv venv --python 3.12 ~/.local/venvs/mlx-lm && uv pip install --python ~/.local/venvs/mlx-lm/bin/python mlx-lm` |

MLX cannot load GGUF. It needs MLX-format weights (a local directory or a Hugging Face repo id):

```bash
~/.local/venvs/mlx-lm/bin/hf download mlx-community/Qwen3.8-27B-oQ6 \
  --local-dir models/mlx/Qwen3.8-27B-oQ6
```

Switch backends in `.env` (`LOCAL_MLX_*` keys hold the MLX model, port, and sampling):

```bash
LOCAL_BACKEND=mlx
```

Then restart the server so the change applies:

```bash
./scripts/ensure-mlx-server.sh --restart     # or ensure-llama-server.sh --restart
```

Decode speed on a dense model is bounded by memory bandwidth (`614 GB/s ÷ model size` on an M5 Max), so at equal quantization MLX mainly speeds up prefill and prompt caching. For faster decode, lower the bit width (e.g. `Qwen3.8-27B-oQ4`) or use a sparse MoE model, which activates only a fraction of its parameters per token.

Keep `LOCAL_BACKEND=mlx` only as an experiment. The MTP drafter is an `mlx-vlm` feature (`--draft-model … --draft-kind mtp`), not `mlx-lm`. `mlx-vlm` resolves the request `model` field to a repo id, so send the exact `--model` string the server was started with.

## Measurement hardware

| | |
|---|---|
| Chip | Apple M5 Max, 18 cores |
| Unified memory | 64 GB |
| Memory bandwidth | ~614 GB/s |

Memory bandwidth limits decode (token generation), because generating one token means reading every weight that participates in it. The highest possible decode rate is `bandwidth ÷ bytes-read-per-token`.

For the dense 27B model at Q6 (~25.3 GB read per token):

```
614 GB/s ÷ 25.3 GB ≈ 24 tok/s
```

A runtime can only beat that limit by emitting more than one token per pass. Speculative decoding does this: it drafts several tokens cheaply, then verifies them in a single batched forward pass. For a given model it is the only way past the limit, so the runtime comparison below mostly compares speculative decoding implementations.

## Benchmark method

`scripts/benchmark-local-models.sh` measures through the HTTP API, so llama.cpp and MLX are compared on identical work:

- Prefill: a long, unique (random-number) prompt with a 1-token answer. Because the prompt is unique, prompt caching cannot help, so the full prompt is processed.
- Decode: a novel prose prompt generating 256 tokens.

The script guards against two things that distort these numbers:

- Prompt caching inflates prefill by up to two orders of magnitude, because a repeated prompt returns almost instantly. Each run gets a fresh nonce so the cache never hits.
- Speculative decoding exploits repetition. With a "count upward" prompt, llama.cpp accepted 99.6% of drafts and reported 148 tok/s, which no real workload sees. The decode prompt is deliberately varied prose, where llama.cpp's draft acceptance is ~0.49. Decode rate still depends on the workload, so treat these numbers as orders of magnitude.

## Runtime comparison

Identical 48k-token prefill prompt and identical novel-prose decode, M5 Max 64GB, dense Qwen3.8-27B:

| Runtime | Prefill | Decode |
|---|---|---|
| llama.cpp, Q6_K GGUF, `draft-mtp,ngram-mod` | 360 tok/s | **41.4 tok/s** |
| MLX (`mlx_lm.server`), oQ6, no speculation | 519 tok/s | 19.7 tok/s |
| MLX (`mlx_vlm.server`), oQ6 + MTP drafter | 456 tok/s | 17.4 tok/s |

The MTP drafter was working in the third row (`draft_kind: mtp`, 71% of drafts accepted, block size 3) and still lost.

## Why MLX lost

1. llama.cpp had speculative decoding and `mlx-lm` did not. The GGUF embeds an MTP head and `ngram-mod` adds prompt-lookup drafting, which together lift decode from the ~24 tok/s limit to 41.4. `mlx-lm` has no MTP support, so it stayed below that limit (19.7).

2. `mlx-vlm`'s MTP costs too much per round. Each draft round needs a separate drafter forward pass plus a verification pass on the target model. When a round costs roughly two ordinary steps, speculation gains nothing even at 71% acceptance. It reached 17.4 tok/s, slower than no speculation.

3. MLX is faster at prefill, which matters less here. The M5 Neural Accelerators, which only MLX uses, gave 519 vs 360 tok/s on prompt processing. In an agent loop, prompt caching covers the repeated prefixes, so prefill takes a smaller share of the total time than decode.

4. MLX left too little free memory. `mlx-vlm` peaked at 47 GB on a trivial request, so long overnight contexts could run out of memory on a 64 GB machine.

The gap comes from the software, so it may close. MLX already wins prefill. If `mlx-lm` gets an efficient native MTP, it could win decode too, and the default should be measured again.

Only one backend can be loaded at a time. Loading llama (~30 GB with KV) and MLX (~23 GB) together exceeded 64 GB and killed a request with a Metal out-of-memory error, so `LOCAL_BACKEND` selects exactly one.

## Model selection: dense vs sparse MoE

Bandwidth limits the dense model's decode because all ~25 GB of weights are read per token. A sparse Mixture-of-Experts model routes each token to a small subset of experts, so only a fraction of parameters participates:

- `Qwen3.8-27B` (dense): ~27B parameters, all active per token.
- `Qwen3.6-35B-A3B` (MoE): 35B total, ~3B active per token.

| Model | Prefill | Decode | Eval (4 tasks) |
|---|---|---|---|
| Qwen3.8-27B Q6_K (dense, 25.3 GB) | 360 tok/s | 41.4 tok/s | 4/4 pass, 82s |
| Qwen3.6-35B-A3B UD-Q4_K_XL (MoE, 22.9 GB) | **1218 tok/s** | **106 tok/s** | 4/4 pass, 57s |

The MoE reads far fewer weights per token, so its decode limit is much higher even without speculation. That gain is bigger and more reliable than any runtime swap. The profiler now recommends another sparse MoE, Flint, for the ≥64 GB tier. Its numbers are in [`evals/README.md`](../evals/README.md).

Two caveats:

- The table shows a speed advantage only. Both models passed all four eval tasks, so it says nothing about which one is more capable. Tasks `05` to `08`, which have hidden tests, were added to find that out. On 2026-11-18 Flint and Qwen3.8-27B both scored 7/8 on the full suite. Both failed `05-glob`: Flint's code failed hidden tests on escapes and nested braces, and Qwen ran out its 20-minute budget. Both passed the other three hard tasks, Flint in about half the total time (899s vs 1891s). Tasks 06 to 08 were then made harder and rerun. Flint passed all three. Qwen passed 07 and 08 but ran out its budget on 06. The final score was Flint 7/8, Qwen 6/8. Details are in [`evals/README.md`](../evals/README.md).
- `Qwen3-Coder-Next` does not fit. It is ~50 GB even at Q4, leaving no room for usable context on 64 GB.

## How to reproduce

```bash
# Compare runtimes on identical work
scripts/benchmark-local-models.sh --url http://127.0.0.1:8090/v1   # llama.cpp
scripts/benchmark-local-models.sh --url http://127.0.0.1:8091/v1   # MLX

# Compare models on real tasks through the delegate harness
node mcp-server/eval.js --base-url http://127.0.0.1:8090/v1 --label my-model

# Switch runtime (.env), then restart the matching server
LOCAL_BACKEND=mlx ./scripts/ensure-mlx-server.sh --restart
LOCAL_BACKEND=llama ./scripts/ensure-llama-server.sh --restart
```

MLX needs MLX-format weights (a local directory or a Hugging Face repo id). llama.cpp cannot load them, and MLX cannot load GGUF.

```bash
uv venv --python 3.12 ~/.local/venvs/mlx-lm
uv pip install --python ~/.local/venvs/mlx-lm/bin/python mlx-lm
~/.local/venvs/mlx-lm/bin/hf download mlx-community/Qwen3.8-27B-oQ6 \
  --local-dir models/mlx/Qwen3.8-27B-oQ6
```
