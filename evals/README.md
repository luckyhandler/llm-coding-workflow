# Model evaluation

Compares local worker models on real coding tasks. Run commands from the repository root.

`mcp-server/eval.js` runs the tasks under `evals/tasks/` through the real `delegate_task` harness, so the comparison covers navigating, editing, and iterating on a check as well as token speed. Each task is a small repo with a `check.sh`. Before a pass counts, the runner restores the test files and runs the check again, so weakening tests does not score. A task can also ship a `hidden/` directory and a `verify.sh`. The runner copies the hidden tests in only after the agent finishes, so a pass on those tasks means the code meets the spec beyond the visible tests.

Tasks `01` to `04` are warm-ups that nearly every tested model passes. Tasks `05` to `08` are meant to separate models on quality:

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

Scores for every tested model are in [`RESULTS.md`](RESULTS.md).
