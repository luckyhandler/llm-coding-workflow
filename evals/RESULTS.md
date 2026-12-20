# Evaluation results

How each local model did on the tasks described in [`README.md`](README.md). Speed was measured as described in [`docs/local-inference.md`](../docs/local-inference.md#benchmark-method). All runs used an M5 Max with 64 GB.

## December 2026: Flint 1.1 is the new default

Five models released in November and December 2026 ran the full suite on 2026-12-19 and 2026-12-20. Flint 1.1 had the best score and is now the recommended model for Macs with 64 GB or more.

| Model | Passed | `05-glob` | `06-money` | `07-ledger` | `08-notes` | Total time | Prefill | Decode |
|---|---|---|---|---|---|---|---|---|
| **Flint 1.1** UD-Q4_K_XL | **7/8** | PASS 747s | FAIL 394s | PASS 67s | PASS 122s | 1423s | 2549 tok/s | 97.5 tok/s |
| Qwen4-35B-A3B UD-Q4_K_XL | 6/8 | FAIL 360s | FAIL 137s | PASS 117s | PASS 246s | 1059s | 1192 tok/s | 77.0 tok/s |
| Muse Glimmer 1.5 30B Q4_K | 6/8 | FAIL 184s | FAIL 128s | PASS 81s | PASS 147s | 744s | 362 tok/s | 20.6 tok/s |
| Inkling 2 Mini UD-Q4_K_XL | 6/8 | FAIL, out of time | FAIL, out of time | PASS 227s | PASS 721s | 3809s | 68 tok/s | 22.0 tok/s |
| Nemotron Cascade 3 30B-A3B Q4_K_M | 5/8 | PASS 592s | FAIL 551s | PASS 199s | FAIL 50s | 1705s | 2260 tok/s | 115.1 tok/s |

All five passed `01` to `04`, except that Cascade 3 failed `04-pipeline`. "Out of time" means the 20-minute limit passed and no file had been changed.

### What went wrong

- Flint 1.1 failed only `06-money`, on the two hidden checks described below. It is the first model tested here to pass `05-glob`.
- Qwen4 raised an error on a valid `05-glob` pattern with a character class and got a dotfile rule wrong.
- Muse Glimmer 1.5 also raised an error on a valid `05-glob` pattern with a character class. It had the shortest total time despite slow decoding.
- Inkling 2 Mini's prefill of 68 tok/s is far below the others and may be a llama.cpp problem on Metal. Its two timeouts say little about what the model can do.
- Cascade 3 repeated the same tool calls until the harness stopped it on six tasks. The eval runs at temperature 0 and NVIDIA recommends 1.0, which may be part of the cause.

### Two hidden checks in `06-money` go beyond the spec

- `parse_amount("١٢")` must raise `ValueError`. The task asks for "a decimal string" and never mentions non-ASCII digits. Flint 1.1, Qwen4 and Muse Glimmer 1.5 all failed this.
- `parse_coupon("100%")` must equal `parse_coupon("100.00%")`. The task never mentions `parse_coupon`. Only Flint 1.1 failed this.

Without these two checks, Flint 1.1 scores 8/8, Qwen4 and Muse Glimmer 1.5 score 7/8, and the other two stay the same. The table counts them, so the scores match the raw reports.

### How far to trust this

Each model ran once, so a one-task difference could be chance. The previous Flint also scored 7/8: it passed `06-money` and failed `05-glob`. Flint 1.1 replaces it because it solved the harder task and was about twice as fast on `07` and `08`.

The models also ran with different settings:

- Flint 1.1 and Cascade 3 ran without speculative decoding. The other three used the draft model or MTP head published for them.
- The harness asks every model to turn thinking off. Qwen4 and Cascade 3 support that. Flint 1.1 ignores it and always reasons first. Muse Glimmer 1.5 and Inkling 2 Mini can only reduce it, so they ran at low reasoning effort.
- Cascade 3 was quantized from NVIDIA's weights without an importance matrix, because no established GGUF existed yet.
- Other models were downloading during the Flint 1.1, Qwen4 and Muse Glimmer 1.5 runs, so their times may be slightly high.

All runs used llama.cpp 1.2.0 (build 13368), a 128K context and an f16 KV cache. Raw reports: `evals/results/{flint11,qwen4,muse15-low,inkling2-low,cascade3}-*`.

## Earlier results

### Full suite

All tasks `01` to `08` with hidden tests, on an M5 Max 64GB, 2026-11-18. Flint ran with the repository's `.env` defaults. Qwen3.8-27B Q6 ran with `ngram-mod,draft-mtp` and a q8_0 KV cache:

| Model | Passed | `05-glob` | `06-money` | `07-ledger` | `08-notes` | Total time |
|---|---|---|---|---|---|---|
| Flint Q4_1 | 7/8 | FAIL (hidden: escapes, nested braces), 423s | PASS 355s | PASS 26s | PASS 43s | 899s |
| Qwen3.8-27B Q6 | 7/8 | FAIL (20-min budget, no code written) | PASS 244s | PASS 100s | PASS 90s | 1891s |

Neither model got `05-glob` fully right, and both passed every other task, including the hidden tests. Their quality is about equal, and Flint finished in roughly half the time. Raw reports: `evals/results/{flint,qwen38}-hard-eval.*`.

### Harder versions of tasks 06 to 08

Because both models passed 06 to 08, those tasks were made harder and rerun the same day. Tasks 01 to 05 are unchanged.

| Model | `06-money` | `07-ledger` | `08-notes` |
|---|---|---|---|
| Flint Q4_1 | PASS 449s | PASS 154s | PASS 245s |
| Qwen3.8-27B Q6 | FAIL (20-min budget, no files changed) | PASS 228s* | PASS 750s |

\* Qwen's first `07` run failed only a hidden check: a row with too few fields raised `IndexError`. The spec had not said such a row must raise `ValueError`. After the spec was clarified, Qwen passed on rerun.

Full suite with the hardened tasks: **Flint 7/8, Qwen3.8 6/8**. Flint also ran 3 to 5x faster on the hard tasks. Raw reports: `evals/results/{flint,qwen38}-hard2-*`.

### Warm-up tasks and speed

These older results cover tasks `01` to `04` only.

Measured on an M5 Max 64GB (Qwen3.8-27B Q6_K vs Qwen3.6-35B-A3B UD-Q4_K_XL, both llama.cpp with `draft-mtp,ngram-mod`):

| Model | Prefill | Decode | Eval |
|---|---|---|---|
| Qwen3.8-27B Q6_K (dense, 25.3 GB) | 360 tok/s | 41.4 tok/s | 4/4, 82s |
| Qwen3.6-35B-A3B UD-Q4_K_XL (MoE, 22.9 GB) | 1218 tok/s | 106 tok/s | 4/4, 57s |
| Flint Q4_1 (MoE 40B-A2.5B, 26.0 GB, llama.cpp 0.8.0) | 3025 tok/s | 122 tok/s | 4/4, 64s |

On the same 0.8.0 build, Qwen3.8-27B Q6 measured 439 / 46 tok/s and 4/4 in 249s. Both models pass all four of these tasks, so they do not separate the two on quality.

Qwen3.6-35B-A3B's ~3B active parameters make it 2.6 to 3.4x faster than the dense Qwen3.8-27B. Both passed every task, so these results show a speed advantage and no capability difference.
