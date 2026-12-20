# LLM Coding Workflow

Plan and review with a frontier coding agent, hand the implementation to a model running on your own Mac, and keep every agent on the same engineering habits.

The repository has two parts:

| Part | What it does | Where |
|---|---|---|
| **Shared skills** | Portable `SKILL.md` workflows for commits, planning, QA, conventions, and architecture review. They work in Claude Code, Codex, Cursor, Hermes, and Gemini CLI. | [`agent-skills/`](agent-skills/README.md) |
| **Local worker** | An MCP server that runs a local coding agent in your repository and returns a short summary instead of code, which saves the frontier agent's tokens. | [`mcp-server/`](mcp-server/README.md) |

You can use the skills without the local worker. Only `local-model-implementation` connects the two: it teaches an agent how to delegate.

## How it fits together

```
Frontier agent (Claude Code, Codex, Hermes, …) + shared skills
  → plans, decides architecture, reviews
        ↓  /offload → delegate_task (local-gemma MCP server)
Local worker: OpenCode + the model set in .env, on llama.cpp
  → navigates with LSP / grep, edits, runs the check
  → returns a short summary instead of code
```

Delegation is always explicit. Without `/offload`, your agent works as usual.

## Quick start: skills

```bash
./scripts/install-agent-skills.sh --dry-run   # show the target locations
./scripts/install-agent-skills.sh             # symlink the skills into each client
```

Projects can replace or extend any skill. [`agent-skills/README.md`](agent-skills/README.md) explains how.

## Quick start: local worker

Requires an Apple Silicon Mac, Node.js, and `brew install llama.cpp opencode`.

1. Pick a model for your hardware and write the settings to `.env`:

   ```bash
   ./scripts/benchmark-and-configure.sh --dry-run   # show the recommendation
   ./scripts/benchmark-and-configure.sh --apply
   ./scripts/download-model.sh <model-key>          # if the model is missing
   ```

2. Install the MCP server's dependencies:

   ```bash
   npm install --prefix mcp-server
   ```

3. Register the server with your client, including the longer tool timeout: [`mcp-server/README.md`](mcp-server/README.md).

4. In Claude Code, delegate a task with `/offload` or `/local-implement` (defined in this repository's `.claude/commands/`). To use the commands in every project, copy them to `~/.claude/commands/`. In other clients, ask the agent to delegate to the local agent.

   ```text
   /offload <task description>
   ```

The model server starts on the first delegation. After changing `.env`, run `./scripts/ensure-llama-server.sh --restart`.

## Documentation

| Topic | Document |
|---|---|
| Skill list, categories, project overrides | [`agent-skills/README.md`](agent-skills/README.md) |
| MCP tools, client registration, configuration | [`mcp-server/README.md`](mcp-server/README.md) |
| Delegation flow and design decisions | [`FLOW_SUMMARY.md`](FLOW_SUMMARY.md) |
| Running a whole plan unattended | [`docs/overnight.md`](docs/overnight.md) |
| Hardware tiers, llama.cpp vs MLX, speed measurements | [`docs/local-inference.md`](docs/local-inference.md) |
| How local models are evaluated | [`evals/README.md`](evals/README.md) |
| Model scores and the current recommendation | [`evals/RESULTS.md`](evals/RESULTS.md) |
