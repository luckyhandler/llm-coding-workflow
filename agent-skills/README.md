# Shared agent skills

Portable `SKILL.md` skills that give every Agent Skills-compatible client the same engineering workflow.

- `commit`: inspect, validate, stage, and create focused commits without pushing.
- `feature-plan`: produce repository-grounded implementation plans without coding.
- `qa-check`: discover and run the current repository's actual quality gates.
- `code-conventions`: apply a shared engineering baseline. Repository rules override it.
- `architecture-review`: review a design or change against the repository's own architecture decisions.
- `local-model-implementation`: hand an already-planned implementation to the local coding agent when you ask for it, which saves the primary agent's tokens.

The skills don't depend on a particular frontier agent. Keep architecture, commands, scopes, and exceptions that belong to one repository in that repository's `AGENTS.md` and the docs it links to.

## Install

Install or refresh all skills through symlinks, from the repository root:

```bash
./scripts/install-agent-skills.sh
./scripts/validate-agent-skills.sh
```

Use `./scripts/install-agent-skills.sh --dry-run` to see the target locations first. The installer links the same directories into the shared Agent Skills location and into each supported client's own location. It refuses to replace an existing file, directory, or unrelated symlink.

## Categories and project overrides

Every canonical skill declares three portable metadata values:

```yaml
metadata:
  category: quality-assurance
  scope: global
  resolution: fallback
```

`agent-skills/categories.txt` lists the allowed categories. Each one has a global fallback skill:

| Category | Global fallback |
|---|---|
| `architecture` | `architecture-review` |
| `code-conventions` | `code-conventions` |
| `commit` | `commit` |
| `feature-planning` | `feature-plan` |
| `implementation` | `local-model-implementation` |
| `quality-assurance` | `qa-check` |

A project can override a category with any skill name by placing a tagged `SKILL.md` in one of its project skill directories, preferably `.agents/skills/<name>/SKILL.md`:

```yaml
---
name: example-qa-check
description: Run the example project's quality gates.
metadata:
  category: quality-assurance
  scope: project
  resolution: replace
---
```

Use `resolution: replace` when the project skill is complete, or `resolution: extend` when it adds project-specific requirements after the global baseline. The global skills search for these category tags themselves, so the fallback works the same in clients that rank skill names differently. Define at most one applicable skill per category and scope in a project. If two apply equally, the agent asks you to choose.
