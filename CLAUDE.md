@AGENTS.md

## Claude Code specifics

- In Claude Code the **main session plays `flow-lead`** (subagents cannot spawn subagents). When you
  run `/flow-run`, follow `.ai/agents/flow-lead.md` and delegate to the subagents in `.claude/agents/`.
- Claude Code is used with your Claude account for the tasks where Opus or Fable are better:
  architecture and ADR work, hard debugging, final review of risky changes. The models per role come
  from `.ai/llm.yaml`: task categories resolved for the provider in `use.claude_code` (Claude models only).
- A `Stop` hook (`tools/hooks/plan_guard.py`) refuses to end a `/flow-run` session while the active
  plan still has open tasks or missing evidence.
- Tasks of a parallel wave run in their own worktree (`isolation: worktree` on the delegation); you
  integrate them in task order. Permissions refuse `git push`, `gh pr merge` and
  `gate.py approve` (the developer approves in a terminal), and ask before editing `tools/` or `.github/`.
