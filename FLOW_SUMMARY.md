# Delegation flow and design

This setup saves a frontier agent's tokens. Claude Code or Codex plans and reviews, and a local coding agent (OpenCode driving Qwen3.8-27B on llama.cpp) does the implementation inside the repository. Both CLIs use it through one MCP server.

## Architecture

```
┌─────────────────┐  delegate_task   ┌──────────────────────┐   runs    ┌──────────────────────┐
│  Claude Code    │─────────────────▶│  local-gemma-mcp     │──────────▶│  OpenCode agent      │
│  / Codex CLI    │◀─────────────────│  (MCP server)        │           │  LSP · grep · edit · │
│  plan + review  │  ~300-token      │  snapshot, check,    │           │  bash (in the repo)  │
└─────────────────┘  summary         │  summary             │           └──────────┬───────────┘
                                     └──────────┬───────────┘                      │
                                                │ auto-starts                      │ OpenAI-compatible
                                                ▼                                  ▼
                                     ┌─────────────────────────────────────────────────────────┐
                                     │  llama-server + Metal: Qwen3.8-27B UD-Q6_K_XL,          │
                                     │  ngram-mod + MTP speculative decoding, 128K context     │
                                     └─────────────────────────────────────────────────────────┘
```

## Components

| Piece | What | Where |
|---|---|---|
| **llama.cpp** | Inference engine with Metal GPU offload | `brew install llama.cpp`; flags in `scripts/ensure-llama-server.sh` |
| **Qwen3.8-27B GGUF** | Local model (25 GB, embedded MTP head) | `models/Qwen3.8-27B-UD-Q6_K_XL.gguf` (`scripts/download-model.sh qwen3.8-27b-q6_k_xl`) |
| **OpenCode** | Agent harness for the local model | `brew install opencode`; isolated config in `agent-worker/opencode.json` |
| **local-gemma-mcp** | MCP server: `delegate_task`, `implement_with_local_model`, `local_model_status` | `mcp-server/`; Claude Code `~/.claude.json`, Codex `~/.codex/config.toml` |

## How it works

1. Plan (Claude/Codex): decide the approach with as little reading as possible and split the work into units a command can verify.
2. Delegate: call `delegate_task` with a short brief, the repository root (`cwd`), and a `check` command.
3. Run the local agent: the MCP server snapshots git state (`git stash create`, working tree untouched), then runs OpenCode in the repository. The agent navigates with LSP (workspace symbols, find references, go to definition) and grep, edits files, and iterates on the check. A time budget, OpenCode's step limit, and loop detection stop runaway sessions. Git commands that change history are denied.
4. Summarize: the server runs the check again and returns the outcome, check result, changed files with line counts, the agent's notes, an undo command, and a `session_id` for follow-ups. That is typically about 300 tokens.
5. Review: the primary agent spot-checks `git diff` where the risk warrants it, follows up in the same agent session if needed, and runs the broader checks.

## Design decisions

1. The server returns summaries, not code. If it returned code, the caller would pay for that code as input and again as output when writing it. The agent writes the files itself.
2. OpenCode is the agent harness. It supplies file tools, edit application, LSP integration, and command execution, so the MCP server only has to start it, verify the result, and summarize.
3. Thinking is off by default, because iterating on a failing check is usually cheaper than long reasoning. Use `thinking: true` for tricky units.
4. Delegations run one at a time against one llama-server slot. Prompt caching keeps multi-step agent runs fast.
