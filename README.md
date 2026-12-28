# Generic Agentic Coding Template

> Technology-agnostic: for a new project or an existing repository. At start it **discovers** the
> stack and the context (repository, git, other folders, Jira / GitHub / GitLab, docs), has you
> **validate** each finding, **asks** what is missing — stack first, then functional — and
> **proposes** stack options when there is none.

A project template for **agent-driven development**. The developer writes the criteria and
validates; agents plan, implement, test and review. The process follows the risk (`short`, `normal`,
`sensitive` tracks) and the guarantees are enforced by CI, not declared by the agents. The template
ships its own agents, skills, method, gates and ADR workflow, and works with OpenCode, Claude Code,
Codex and Copilot from a single source: `.ai/`.

## At a glance

```
 Developer                           Agents
 ─────────                           ──────
 /flow-start  ── once per project ──► sources · discover · you validate · stack & functional
                                      questions · stack options if none · charter · ADRs
                                      · references / walking skeleton    → docs/discovery/
 /flow-spec   ── specifies ────────► flow-planner (+ flow-explorer)      → spec.md
              ◄─ approves ──────────
 /flow-plan   ──────────────────────► flow-planner → flow-plan-critic    → plan.md, OKAY
              ◄─ approves ──────────
 /flow-run    ──────────────────────► flow-lead orchestrates by waves:
                                        flow-implementer · flow-ui · flow-qa → evidence/
                                        flow-architect on ADR conflict or blocker
                                      flow-reviewer F1 F2 F3 F4           → reviews/
 /flow-review ◄─ reviews the PR (diff + plan + evidence) ─ merge
 /flow-close  ──────────────────────► metrics.yaml · REX → improvements to the template
```

## What it contains

| Item | Where | Role |
|---|---|---|
| 9 agents | `.ai/agents/` | lead, planner, plan-critic, explorer, architect, implementer, ui, qa, reviewer |
| LLM configuration | `.ai/llm.yaml` | the only place models are chosen: providers per tool, task categories, model chains with fallbacks |
| 10 skills | `.ai/skills/` | workflow, discovery, spec, retro-spec, ADR, evidence, code graph, front-end, API contracts, security |
| MCP servers | `.ai/mcp.yaml` | graphify (project + reference), Playwright, Context7; ready to enable: Storybook, and discovery sources Jira/Confluence, GitHub, GitLab, local folders |
| 7 commands | `.ai/commands/` | `/flow-start` once per project, then `/flow-spec` … `/flow-close`; `$flow-*` in Codex |
| Method | `.ai/workflow/` | tracks, lifecycle, parallelism, gates G1–G8, templates (spec, plan, walking skeleton, rules, evidence, metrics, REX) |
| Starter kit | `docs/NEW-PROJECT.md`, `tools/discover.py`, `tools/stack.py`, skill `flow-discovery`, `.ai/references/` | new or existing project (`init.py --adopt`): discovery of any stack with sources, validation by the developer, stack and functional questions, stack options for a greenfield, first ADRs, walking skeleton |
| Measures | `docs/METRICS.md`, `tools/metrics.py` | per-plan `metrics.yaml` + derived data → accepted rate, rework, human time and cost per accepted task, lead time, escaped defects |
| Durable rules | `docs/specs/<scope>/rules.md` | the spec that outlives delivery: `R-…` rules cited by tests, checked in CI |
| Architecture guardrails | `.ai/architecture/guardrails.md` | your layers and ADRs as checkable rules (fill at project start) |
| Project ADRs | `docs/adr/` | MADR; 0001 records the adoption of agent-first development |
| Stack packs | `.ai/stacks/` | `react-ts`, `springboot`, `python`, `generic.md` (model for any other stack) — baselines and gotchas |
| Tools | `tools/` | generator (`agents_sync.py`), gates and approval (`gate.py`), CI checks (`ci.py`), discovery (`discover.py`), stack commands (`stack.py`), measures (`metrics.py`), continuation hook, diagnostics (`doctor.py`), disk cleanup (`clean.py`), project bootstrap (`init.py`) |
| CI | `.github/workflows/agents.yml` (GitLab: `tools/templates/gitlab-ci.yml`) | check `flow-agents`: generated files in sync, plan gates, rules ↔ tests, weakened tests, install + lint + type-check + build + tests on the merge commit |
| Code owners | `.github/CODEOWNERS` | mandatory human review of whatever steers or checks the agents |

## Models

Everything is in `.ai/llm.yaml`. Each plan task carries a **category** (quick, standard, reasoning,
visual, architecture, writing) and each category has an **ordered chain of models**, e.g.
"reasoning: Opus, else GLM via OpenCode Go". `use` says which providers each tool may use. The
generator builds one agent variant per category (plus a fallback variant) and the orchestrator routes
each task by category. Each category also sets the `effort` of its agents in Claude Code, OpenCode and
Codex, so they neither inherit the effort of your session nor run at the maximum by default. To change
models or effort: edit `llm.yaml`, run `python3 tools/agents_sync.py`, commit. To add an OpenAI-compatible gateway, uncomment the `gateway` provider in `llm.yaml`.

## Start a project

```bash
pip install pyyaml
uv tool install "graphifyy[mcp]"        # optional: code graph (or pipx)
python3 tools/init.py ../my-app --name "My App" --purpose "Self-service portal for customers" \
  --owner "<owner>" --owners @my-org/tech-leads [--isolation per-tenant] [--forge gitlab]
#   existing repository instead:  python3 tools/init.py ../existing-repo --adopt
cd ../my-app
python3 tools/doctor.py                 # tools, providers, charter, stack, generated files, branch protection
/flow-start                             # sources, discovery, your validation, questions, ADRs, skeleton
```

The stack is **not** imposed: without `--stack`, `/flow-start` runs `tools/stack.py detect` and asks
you. Known up front: `--stack react-ts|springboot|python` (repeat for a monorepo), or
`--stack generic --cmd test="go test ./..." …` for any other stack. `--reference <repo>` names a
codebase to imitate; without it, the first plan is a walking skeleton that creates the references.
`--github-packages @scope` configures a private npm registry in CI (secret `PACKAGES_TOKEN`).
`--context NAME=GIT_URL` adds a shared-context submodule under `.ai/contexts/`.
`--design design-<name>` selects a design-system skill of `.ai/design/`; later: `python3 tools/design.py list|use|new`.
Tool tests: `python3 -m unittest discover -s tools/tests`.

Then: protect `main` (required check `flow-agents` + code-owner review on GitHub; protected branch,
pipelines must succeed and code-owner approval on GitLab — otherwise CI only informs), run the
walking skeleton, then a pilot of 3–5 measured work items. Full guide: `docs/NEW-PROJECT.md` (français : `docs/NEW-PROJECT.fr.md`);
method: `docs/HOW-IT-WORKS.md`; measures: `docs/METRICS.md`.

## Changing the agents

1. Edit `.ai/` (prompt, skill, command, model).
2. `python3 tools/agents_sync.py` regenerates `opencode.json`, `.opencode/`, `.claude/`, `.codex/agents/`, `.agents/skills/`, `.github/agents/`, `.mcp.json`, `.vscode/mcp.json`.
3. CI rejects a PR whose generated files do not match `.ai/`.

## Keeping the template alive (REX)

Each project ends its work items with `/flow-close`: `rex.md` lists what worked, what did not, and
the changes proposed to the template. Apply them here with a line in `TEMPLATE-CHANGELOG.md`.

## To check on the first project

- A pilot on a few real tasks (fix, feature, integration, sensitive change), measured with
  `metrics.yaml` and `tools/metrics.py`: accepted rate, rework, human time, lead time, cost per
  accepted task. Keep the heavier orchestration where it shows a measured benefit.
- OpenCode: check that the `deny` permission on `gate.py approve` wins over the `allow` on
  `gate.py*` in your installed version.
- Codex: the workflows are generated in `.agents/skills/` (`$flow-spec`, `$flow-plan`, `$flow-run`…) and
  the roles in `.codex/agents/`. Codex reads the roles only in a project you trust (it asks when you open
  it). They inherit your sandbox: "read-only" roles are told not to edit, nothing enforces it. To use a
  gateway, configure it in `~/.codex/config.toml`.
