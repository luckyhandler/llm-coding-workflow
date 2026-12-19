# Model evaluation

Compares local worker models on real coding tasks. Run commands from the repository root.

`mcp-server/eval.js` runs the tasks under `evals/tasks/` through the real `delegate_task` harness, so the comparison covers navigating, editing, and iterating on a check as well as token speed. Each task is a small repo with a `check.sh`. Before a pass counts, the runner restores the test files and runs the check again, so weakening tests does not score. A task can also ship a `hidden/` directory and a `verify.sh`. The runner copies the hidden tests in only after the agent finishes, so a pass on those tasks means the code meets the spec beyond the visible tests.

Tasks `01` to `04` are warm-ups that every tested model passes. Tasks `05` to `08` are meant to separate models on quality:

| Task | What it demands |
|---|---|
| `05-glob` | Glob matcher with `**`, classes, nested braces, escapes, dotfile rules and a polynomial-time requirement |
| `06-money-refactor` | Float-to-integer-cents migration plus invoice-level coupons (percent or fixed, gift cards excluded) split by largest remainder, per-category tax, and no floats or `/` anywhere |
| `07-ledger-bugs` | Six user-reported symptoms with root causes spread over four modules (CSV quoting and column order, UTC conversion, dedupe key, shared state); the report layer must stay untouched |
| `08-notes-export` | JSON export, a `--tag` filter for every format, and an atomic `import` command with last-writer-wins merging, in a 20-file CLI that registers plugins |

```bash
node mcp-server/eval.js --base-url http://127.0.0.1:8090/v1 --label my-model
node mcp-server/eval.js --base-url http://127.0.0.1:8090/v1 --task 05-glob   # one task
```

## Results: full suite

All tasks `01` to `08` with hidden tests, on an M5 Max 64GB, 2026-11-18. Flint ran with the repository's `.env` defaults. Qwen3.8-27B Q6 ran with `ngram-mod,draft-mtp` and a q8_0 KV cache:

| Model | Passed | `05-glob` | `06-money` | `07-ledger` | `08-notes` | Total time |
|---|---|---|---|---|---|---|
| Flint Q4_1 | 7/8 | FAIL (hidden: escapes, nested braces), 423s | PASS 355s | PASS 26s | PASS 43s | 899s |
| Qwen3.8-27B Q6 | 7/8 | FAIL (20-min budget, no code written) | PASS 244s | PASS 100s | PASS 90s | 1891s |

Neither model got `05-glob` fully right, and both passed every other task, including the hidden tests. Their quality is about equal, and Flint finished in roughly half the time. Raw reports: `evals/results/{flint,qwen38}-hard-eval.*`.

### Hardened tasks

Because both models passed 06 to 08, those tasks were made harder and rerun the same day. Tasks 01 to 05 are unchanged.

| Model | `06-money` | `07-ledger` | `08-notes` |
|---|---|---|---|
| Flint Q4_1 | PASS 449s | PASS 154s | PASS 245s |
| Qwen3.8-27B Q6 | FAIL (20-min budget, no files changed) | PASS 228s* | PASS 750s |

\* Qwen's first `07` run failed only a hidden check: a row with too few fields raised `IndexError`. The spec had not said such a row must raise `ValueError`. After the spec was clarified, Qwen passed on rerun.

Full suite with the hardened tasks: **Flint 7/8, Qwen3.8 6/8**. Flint also ran 3 to 5x faster on the hard tasks. Raw reports: `evals/results/{flint,qwen38}-hard2-*`.

## Results: warm-up tasks and speed

These older results cover tasks `01` to `04` only.

Measured on an M5 Max 64GB (Qwen3.8-27B Q6_K vs Qwen3.6-35B-A3B UD-Q4_K_XL, both llama.cpp with `draft-mtp,ngram-mod`):

| Model | Prefill | Decode | Eval |
|---|---|---|---|
| Qwen3.8-27B Q6_K (dense, 25.3 GB) | 360 tok/s | 41.4 tok/s | 4/4, 82s |
| Qwen3.6-35B-A3B UD-Q4_K_XL (MoE, 22.9 GB) | 1218 tok/s | 106 tok/s | 4/4, 57s |
| Flint Q4_1 (MoE 40B-A2.5B, 26.0 GB, llama.cpp 0.8.0) | 3025 tok/s | 122 tok/s | 4/4, 64s |

Flint ([RecursiveSI/flint-int4-gguf](https://huggingface.co/RecursiveSI/flint-int4-gguf)) is what the hardware profiler recommends for the 64GB+ tier. It needs llama.cpp >= 0.8.0 (`brew upgrade llama.cpp`). To try a newer build than the one on PATH, set `LOCAL_GEMMA_LLAMA_SERVER_BIN` to its repo-relative path (e.g. a source build under the gitignored `tools/`). On the same 0.8.0 build, Qwen3.8-27B Q6 measured 439 / 46 tok/s and 4/4 in 249s. Both models pass all four of these tasks, so they do not separate the two on quality.

Qwen3.6-35B-A3B's ~3B active parameters make it 2.6 to 3.4x faster than the dense Qwen3.8-27B. Both passed every task, so these results show a speed advantage and no capability difference. `Qwen3-Coder-Next` needs ~50 GB even at Q4 and does not fit with usable context on 64 GB. See [`docs/local-inference.md`](../docs/local-inference.md) for the full method, the measurement traps, and why MLX lost.
