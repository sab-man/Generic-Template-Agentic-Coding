# `.ai/` — single source of truth for agents

Edit here, then run `python3 tools/agents_sync.py`. Generated files are listed in `AGENTS.md`.

| Path | Content |
|---|---|
| `project.md` | project charter (filled at init) |
| `llm.yaml` | providers, providers allowed per tool, task categories with model chains and effort, per-agent overrides, role defaults |
| `mcp.yaml` | MCP servers (graphify, playwright, context7, storybook) and the roles that use them |
| `plugins.yaml` | Claude Code plugins enabled project-wide (security-guidance) |
| `agents/` | the 9 role prompts (front-matter: name, description, mode, access, skills) |
| `skills/` | skills (Agent Skills format), all generated |
| `design/` | catalogue of design-system skills (`design-example` is the model); only those selected in `design.yaml` are generated — `tools/design.py list\|use\|new` |
| `commands/` | workflows `/flow-*` (OpenCode/Claude Code) also generated as skills `$flow-*` (Codex) |
| `workflow/` | lifecycle, gates, templates (plan, walking-skeleton plan, spec, metrics, REX…) |
| `architecture/guardrails.md` | architecture rules agents check code against |
| `stacks/` | stack packs: `react-ts`, `springboot`, `python`, and `generic.md` (model for any other stack) |
| `references/` | the files of this repository agents imitate, by concern (filled by the walking skeleton) |
| `contexts/` | optional shared-context git submodules (added by `tools/init.py --context`) |

`access` values: `orchestrate` (lead), `plan` (writes `docs/plans/`), `read` (no edit),
`review` (no edit, runs builds/tests), `adr` (writes `docs/adr/` and plan decisions),
`write` (code), `tests` (test code and evidence).
