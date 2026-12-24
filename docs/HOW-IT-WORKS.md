# How it works

## The method

```
criteria (dev) ─► plan (planner) [─► plan review (plan-critic)] ─► dev approves
   ─► waves of tasks (implementer / ui / qa, each with evidence)
   ─► final review (reviewer) ─► CI on the merge commit ─► dev reviews the PR ─► close
```

Work lives in `docs/plans/<YYYY-MM-DD>-<slug>/`, committed with the code. Files and gates:
`.ai/workflow/lifecycle.md` and `.ai/workflow/gates.md`.

## Roles

| Agent | Job | Writes code? |
|---|---|---|
| `flow-lead` | Drives the lifecycle, delegates, enforces gates | no |
| `flow-planner` | Interviews the developer, writes spec and plan | plans only |
| `flow-plan-critic` | Finds gaps, ADR conflicts, untestable criteria; OKAY / REJECT | no |
| `flow-explorer` | Fast read-only search | no |
| `flow-architect` | Hard design questions, ADR drafting | ADRs only |
| `flow-implementer` | Executes one task of the plan | yes |
| `flow-ui` | Screens, with the design system | yes |
| `flow-qa` | Tests, QA scenarios, evidence; can block | tests only |
| `flow-reviewer` | Final review on four axes (F1–F4); APPROVE / REJECT | no |

In Claude Code the main session plays `flow-lead` (subagents cannot spawn subagents).

## Three tracks, by risk

| Track | When | What you get |
|---|---|---|
| `short` | Small, well-understood, low risk | criteria inside `plan.md`, one-pass review |
| `normal` | Ordinary feature | criteria + plan, plan critique on doubt, one-pass review |
| `sensitive` | Permissions, personal data, migrations, public contracts, changing an ADR | full `spec.md`, plan critique, review per axis F1–F4 |

The track is chosen by impact and uncertainty, not by size.

## Starting a project

Once, on a new or an existing repository (`tools/init.py --adopt`): `/flow-start` asks which sources
to read (other folders, sibling repositories, Jira / Confluence, GitHub / GitLab — read-only),
discovers the stack and the context with their sources (`docs/discovery/README.md`), has you validate
them, asks what is missing (stack, then functional), proposes stack options if there is none, then
fills the charter and the guardrails, drafts the first ADRs and — greenfield — prepares the walking
skeleton, which creates the references every later task imitates. Guide: `docs/NEW-PROJECT.md`.

## A work item, step by step

1. **`/flow-retro`** (optional) — document existing behaviour you will build on, with `path:line` evidence.
2. **`/flow-spec <subject>`** — the planner explores first, then interviews you (few questions per
   round, each with a recommended answer). You approve with `python3 tools/gate.py approve`.
   Agents never run it.
3. **`/flow-plan`** — tasks with category, `Files`, `Shared`, `Uses`, verification and evidence path;
   independent tasks grouped in waves; a "Must NOT" list; an "ADR impact" section. The plan-critic
   answers OKAY or REJECT. You approve the plan.
4. **`/flow-run`** — the lead delegates wave by wave. Each task ends with a file in `evidence/`.
   Shared APIs, types, migrations and lockfiles change first, alone, in an earlier wave.
5. **Final review** — the reviewer checks plan compliance (F1), code quality (F2), architecture and
   ADR conformance (F3), scope fidelity and security (F4).
6. **`/flow-review`** — prepares your review: gate status, PR description, what to look at first.
   CI runs on the merge commit; that is the proof of record.
7. **`/flow-close`** — durable rules to `docs/specs/`, learnings, measures (`metrics.yaml`), optional REX.

## Measures

Each plan carries `metrics.yaml` (rejects, retries, fallbacks, human interventions, minutes, cost,
outcome); `python3 tools/metrics.py` adds what the plan and git say and gives the indicators:
accepted rate, first-pass review, rework per task, human time and cost per accepted task, lead time,
escaped defects. See `docs/METRICS.md`.

## Evidence

No task is done without evidence in `evidence/`: command output, test results, screenshots. "It
should work" is not evidence, and a verdict an agent wrote is not evidence either.

## Durable rules

`docs/specs/<scope>/rules.md` holds rules `R-<SCOPE>-<nnn>` that outlive the work item. Tests cite
the rule they prove; `python3 tools/ci.py rules` checks that every active rule is cited. A rule
change is proposed in the plan and reviewed by the code owners — never changed to make code pass.

## Parallelism

Parallel only when independent **by contract**, not just by file. Each task declares the files it
writes (`Files`), the shared elements it changes (`Shared`) and what it reads (`Uses`); gate G3
refuses waves that overlap. In Claude Code, tasks of a wave run in their own worktree and are
integrated in task order.

## Interruption and resume

State lives in files (`plan.md` checkboxes, `evidence/`, `docs/plans/.active`). A `Stop` hook in
Claude Code (`tools/hooks/plan_guard.py`) refuses to end a `/flow-run` session while the active plan
has open tasks or missing evidence; any tool can resume by re-running `/flow-run`.

## Gates

G1 criteria approved · G2 plan reviewed · G3 plan approved, waves independent · G4–G8 execution,
evidence, review, CI and close. Details and what each track skips: `.ai/workflow/gates.md`. Check a
plan with `python3 tools/gate.py docs/plans/<plan> --stage final` (or `spec`, `plan`, `run`, `close`).

## What each tool guarantees

All tools read `AGENTS.md` and get the same roles and workflows generated from `.ai/`. Claude Code
adds permissions (refusing `git push` and `gate.py approve`) and the `Stop` hook; OpenCode enforces
the models of `llm.yaml`; Codex gets the workflows as `$flow-*` skills and the roles as custom
agents, in a trusted project only and with the sandbox of your session; Copilot gets agents and
instructions. CI is the common backstop.

## LLM configuration

`.ai/llm.yaml`: `providers`, `use` (providers each tool may use), `categories` (each with an ordered
chain of models; first available wins, the next are fallbacks), `overrides`, `roles` (default
category per agent, categories it accepts). The planner tags each task with a category; the
generator produces one agent variant per role × category plus fallbacks; `flow-lead` routes with the
generated table. Never pick a model by hand in a tool's config.

| Category | For | Effort |
|---|---|---|
| quick | trivial mechanical change | medium |
| standard | ordinary feature following a reference | medium |
| reasoning | hard logic, concurrency, security, subtle bugs, migrations | medium |
| visual | screens and components | medium |
| architecture | design decisions, ADRs, contracts | high |
| writing | specs, docs, PR descriptions | medium |

`effort` is written into every generated agent. A model that lacks the level gets the next one up, from the
`efforts` of its provider in `llm.yaml`; a model whose levels are not declared gets none.

| Tool | Written as | Without it | The lead |
|---|---|---|---|
| Claude Code | `effort` in subagents and `/flow-*` commands | the effort of your session | the command's level for its own turn, then your session's (`/effort`) |
| OpenCode | `variant` in agents | the model's default: `max` for GLM and Kimi | the level of `flow-lead` |
| Codex | `model_reasoning_effort` in `.codex/agents/` | the effort of your session | your session's model and effort |

GLM and Kimi K3 accept `low`, `high` and `max` only, so `medium` runs as `high` there. In Claude Code,
`CLAUDE_CODE_EFFORT_LEVEL` overrides everything. Copilot has no such setting: you pick the model by hand.

Try a provider set locally without committing: `AGENTIC_LLM_OPENCODE=anthropic,opencode-go python3 tools/agents_sync.py`
(CI refuses generated files that differ from the committed `llm.yaml`).

## MCP tools

Declared in `.ai/mcp.yaml`: **graphify** (code graph of this repo and of a reference repo; build with
`graphify update`, never `graphify extract`), **playwright** (browser QA and screenshots),
**context7** (public library docs — never send project code or data), **storybook** (design-system
components, disabled until available).

## Security and data

Agents see code and synthetic data only. Secrets come from the environment, never from the repo.
Authorization is enforced server-side. See `.ai/skills/flow-security/SKILL.md`.

## Keeping the method alive

Each work item can end with a REX. Improvements go to this template with a line in
`TEMPLATE-CHANGELOG.md`.
