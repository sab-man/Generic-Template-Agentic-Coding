# AGENTS.md — agentic project

This repository is built **agent-first**: the developer writes the spec and validates; agents plan,
implement, test and review. Every AI tool used here (OpenCode, Claude Code, Codex, Copilot) reads this
file first and follows the same method, the same roles and the same gates.

## Read order

1. This file.
2. `.ai/project.md` — what this project is, its users, its stack, where it sits in the layers.
3. `.ai/architecture/guardrails.md` — the layers and the platform ADRs, as code rules.
4. `docs/adr/README.md` — the project's own decisions.
5. `.ai/stacks/<stack>.md` for the stack you touch (named in `.ai/project.md`).
6. Shared contexts, when installed (`tools/init.py --context`): `.ai/contexts/<name>/AGENTS.md`,
   the organisation-wide one first, then the stack ones.
   References to imitate inside this repository: `.ai/references/README.md`.
7. The active plan, if any: `docs/plans/.active` names it.

Precedence when instructions conflict: accepted ADRs > this file and `.ai/` > stack context > global context.

## The method (non-negotiable)

```
criteria (dev) ─► plan (flow-planner) [─► plan review (flow-plan-critic)] ─► dev approves
   ─► waves of tasks (flow-implementer / flow-ui / flow-qa, each with evidence)
   ─► final review (flow-reviewer) ─► CI on the merge commit ─► dev reviews the PR ─► close
```

- Work lives in `docs/plans/<YYYY-MM-DD>-<slug>/` and is committed with the code. See
  `.ai/workflow/lifecycle.md` for the files and `.ai/workflow/gates.md` for the gates.
- **The process follows the risk** — track `short`, `normal` or `sensitive`, chosen by impact and
  uncertainty, not by size (`.ai/workflow/lifecycle.md#tracks`). Permissions, data isolation,
  personal data, migrations, public contracts and changes to an ADR are always `sensitive`.
- **No implementation without approved criteria and an approved plan.** The developer approves with
  `python3 tools/gate.py approve`; an agent never runs it and never writes `status: approved`.
- **No task is done without evidence** in `evidence/`. "It should work" is not evidence; a verdict
  you wrote is not evidence either. The proof of record is CI on the merge commit.
- **Durable rules** live in `docs/specs/<scope>/rules.md` and are cited by the tests that prove them.
  Propose a rule change in the plan; never change a rule or weaken a test to make code pass.
- **Parallel only when independent by contract**, not just by file: shared APIs, types, utilities,
  events, migrations and lockfiles change first, alone, in an earlier wave.
- **An ADR conflict stops the work.** Either the plan changes, or `flow-architect` drafts an ADR that
  the developer accepts. Never route around an accepted ADR.
- Decisions that are expensive to reverse become an ADR in `docs/adr/` (MADR). Small ones go in the
  plan's `decisions.md`.
- Stay in scope. Out-of-scope findings go to `learnings.md`, not into the diff (subagents report them
  in their evidence; only `flow-lead` writes `learnings.md`).

## Roles

| Agent | Job | Writes code? |
|---|---|---|
| `flow-lead` | Drives the lifecycle, delegates, enforces gates | no (delegates) |
| `flow-planner` | Interviews the dev, writes spec and plan | plans only |
| `flow-plan-critic` | Finds gaps, ADR conflicts, untestable criteria; OKAY / REJECT | no |
| `flow-explorer` | Fast read-only search: this repo and the reference repos | no |
| `flow-architect` | Hard design questions, ADR drafting | ADRs only |
| `flow-implementer` | Executes one task of the plan | yes |
| `flow-ui` | Screens with the design system and the UI references under `.ai/references/` | yes |
| `flow-qa` | Tests, QA scenarios, evidence; can block | tests only |
| `flow-reviewer` | Final review on four axes (one pass, or F1–F4 when sensitive); APPROVE / REJECT | no |

Prompts live in `.ai/agents/`. Every task of a plan carries a **category** (quick, standard,
reasoning, visual, architecture, writing). `.ai/llm.yaml` gives each category an ordered chain of
models and says which providers each tool may use; the generator builds one agent variant per role
and category (e.g. `flow-implementer-reasoning`) plus fallback variants, and `flow-lead` routes each
task accordingly. **Never pick a model by hand in a tool's config**; change `llm.yaml` and run
`python3 tools/agents_sync.py`.

## Hard rules

- Secrets come from the environment, never from the repo.
- Public API and event schemas are contracts: one naming convention, backward compatible by default.
- Never bypass a permission check; authorization is enforced server-side.
- Reuse before you create: existing code, the design system, and the scoped UI references under
  `.ai/references/`.
- Do not edit generated files (`.opencode/`, `.claude/agents`, `.claude/commands`, `.claude/skills`, `.agents/skills`,
  `.codex/agents/flow-*`, `.claude/settings.json`, `.claude/claude-security-guidance.md`, `.mcp.json`, `.vscode/mcp.json`, `.github/agents`, `opencode.json`): edit `.ai/` and regenerate.
- Never commit with failing build, lint or tests in the changed area.
- One responsibility per file. size heuristics: file ~300 lines, alert at 500, function ≤ 50
  lines — a signal that asks "should this be split?", not a blocker; generated code, migrations
  and large configs are exempt, other exceptions are listed with a reason in `.ai/project.md`.
  Never split a file only to create parallel tasks.
- Do not change what checks you: `tools/`, `.github/`, `.ai/workflow/`, test deletions or skips need
  the developer's explicit request (code owners review them).

## Commands

`/flow-start` once per project (explore, decide the stack with the developer, charter, guardrails,
first ADRs, walking skeleton — `docs/NEW-PROJECT.md`), then per work item `/flow-spec`, `/flow-plan`,
`/flow-run`, `/flow-review`, `/flow-close`, `/flow-retro` to document existing behaviour before
building on it, and `/flow-upgrade <template clone>` to bring template changes into an existing project. In Codex, project-defined slash commands are not supported: use the generated skills
`$flow-start`, `$flow-spec`, `$flow-plan`, `$flow-run`, `$flow-review`, `$flow-close`, `$flow-retro` and `$flow-upgrade`.
Measures: `python3 tools/metrics.py` (`docs/METRICS.md`).
Disk: `python3 tools/clean.py [--docker]` shows the finished worktrees and Docker leftovers; `--apply` removes them.
Project commands (build, test, lint, run) are in `.ai/project.md`.

## Tools (MCP, declared in `.ai/mcp.yaml`)

- `graphify` / `graphify-reference` — knowledge graph of this repo / of the reference implementation.
  Query it before reading files for structure questions (skill `flow-codegraph`).
- `playwright` — browser for QA scenarios and evidence screenshots (`flow-ui`, `flow-qa`).
- `context7` — current documentation of public libraries; never send project code or data to it.
- `storybook` — design-system components, once the design system serves its MCP addon.
