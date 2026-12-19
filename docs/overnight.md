# Overnight runs

`delegate_task` runs one brief for up to 30 minutes and, kills the agent if it detects a loop. To work through a whole plan unattended, use the overnight runner, which runs many briefs one after another:

```bash
node mcp-server/overnight.js evals/plans/example.md --commit --max-hours 8
```

Write the plan as markdown with one `## Task:` block per task, as in `evals/plans/example.md`. Each task has its own `check`, `max_minutes`, `retries`, and `protect` globs. What the runner adds over `delegate_task`:

- Retries: a failing check or a detected loop ends the attempt, and the run continues. The next attempt's brief starts with the previous failure and the check output, and tells the agent to change approach.
- Resume: the runner writes its state after every attempt. After a reboot, a crash, or Ctrl-C it picks up where it stopped and skips tasks that already passed.
- Protected files: if the agent edits `protect:` files (tests, fixtures) or creates new files matching the glob, the runner restores them and re-runs the check before it accepts the pass. Without this, an agent can pass by weakening or fabricating a test.
- Checkpoints: `--commit` commits each verified task, so in the morning you have a stack of commits you can revert one by one.
- Morning report: `<plan>.report.md` summarises pass/fail, attempts, changed files, and the last check output per failed task.

Run with `--dry-run` first to confirm that the tasks and their checks were parsed correctly.
