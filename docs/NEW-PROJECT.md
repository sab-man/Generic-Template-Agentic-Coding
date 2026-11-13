# Starting a project — new or existing, any stack

The template is technology-agnostic. It never imposes a stack: it **discovers** what is there
(repository, git, other folders, tracker, docs), **shows** you each finding with its source,
**asks** you to validate and to fill the gaps — the stack first, then the functional scope — and,
when there is no stack yet, **proposes** two or three options for you to choose from.

## 0. Prerequisites (once per machine)

```bash
pip install pyyaml                       # the tools
uv tool install "graphifyy[mcp]"         # optional: local code graph (or pipx)
# at least one agentic tool: Claude Code, OpenCode, Codex or Copilot
```

Which tool? Any of them works. `.ai/llm.yaml` → `use` says which providers each tool may use:
Claude Code runs on Claude models only (`claude_code: [anthropic]`, log in with your Claude account),
OpenCode on `opencode-go` by default. `doctor.py` labels OpenCode "default agentic tool": that is a
label, not a requirement — working only with Claude Code needs no change. To put Claude first in
OpenCode too, set `opencode: [anthropic, opencode-go]` and run `python3 tools/agents_sync.py`.

## 1. Install the template

Run `init.py` **from this template's folder** (the clone of the template, not the new project): it
copies the template to the destination, which it creates.

| Situation | Command |
|---|---|
| New project, from scratch | `python3 tools/init.py ../my-app --name "My App" --purpose "<one sentence>" --owner "<who approves>" --owners @org/leads` |
| Existing repository | `cd <repo> && git switch -c chore/agentic-template` then, from the template: `python3 tools/init.py <repo> --adopt` |

Options for both: `--forge github|gitlab`, `--isolation none|per-user|per-tenant`, `--reference
<sibling repo to imitate>`, `--context NAME=GIT_URL` (shared organisation rules), `--design design-<name>` (design-system skill,
`.ai/design/`). `--stack …` only if
you already know it and want to skip the question: `/flow-start` would otherwise detect it.

`--adopt` never loses a file of the repository: missing template files are added, `.gitignore` and
`CODEOWNERS` are completed, an existing `AGENTS.md` / `CLAUDE.md` / Copilot instructions / MCP and
tool settings are moved to `docs/discovery/existing-*` (their rules are merged during `/flow-start`),
any other existing file is kept and listed. Nothing is committed. If the repository already has ADRs
in `docs/adr/`, renumber the template's `0001-agentic-development.md` after them.

Then, in the new project: `cd ../my-app && python3 tools/doctor.py`.

Before `/flow-start`, these `warn` lines are **expected** — `/flow-start` or a later step clears them:

| Warning | Why | Cleared by |
|---|---|---|
| `project charter: to fill in .ai/project.md (…)` | the placeholders `{{…}}` are filled from discovery | `/flow-start` |
| `stack: not decided` | no `--stack` given | `/flow-start` (`tools/stack.py apply`) |
| `provider opencode-go: connect it in OpenCode` | not checkable from a script | `/connect` in OpenCode — ignore if you only use Claude Code |
| `mcp graphify: graph missing` | no graph built yet | `graphify update . && graphify hook install` (optional) |
| `branch protection on main: not readable` | no remote or no protection yet | protecting `main` (checklist below) |

Any `FAIL` must be fixed before going on.

## 2. `/flow-start` — discover, validate, decide (about one hour)

Run it in your agentic tool (`$flow-start` in Codex). One question at a time, each with a
recommendation, "ok" is a valid answer.

1. **First look** — `tools/discover.py` and `tools/stack.py detect`: empty, docs only or code;
   languages, frameworks, data stores, messaging, infra, CI, docs, ADRs, existing agent rules, git
   remotes, issue keys in commits (a hint of Jira or another tracker).
2. **Sources** — you choose what else to read, read-only:

   | Source | How it is connected |
   |---|---|
   | Other folders (specs, exports, legacy code) | MCP `filesystem` on the folders you name |
   | Sibling repositories | cloned next to this one, `tools/discover.py ../<repo>` |
   | Jira / Confluence | MCP `atlassian` (OAuth) |
   | GitHub / GitLab issues and projects | MCP `github` / `gitlab` (OAuth or read-only token) |

   Enabling one = `enabled: true` in `.ai/mcp.yaml` (the lead does it with your ok), `python3
   tools/agents_sync.py`, restart the tool, sign in. Only connect what you accept to send to the LLM
   provider; no ticket or page is ever written.
3. **Discovery report** — `docs/discovery/README.md`: every finding with its source and a status
   (`detected`, `inferred`, `unknown`).
4. **You validate** each group — stack, architecture, delivery, conventions, functional, data —
   confirm or correct.
5. **Stack questions** — versions, legacy, what must not change, hosting, constraints.
6. **Functional questions** — users, features, business rules, out of scope, first items (from the
   tracker when connected); `/flow-retro` proposed for the modules you will build on.
7. **No stack yet** — after the functional brief, two or three stack options with trade-offs and a
   recommendation; you choose.
8. **Apply** — `tools/stack.py apply` (commands + CI toolchain), stack pack (from
   `.ai/stacks/generic.md` for any stack without one), charter, guardrails, rules kept from the old
   agent instructions, first ADRs (`proposed`, **you** accept them), references:
   - existing code → `.ai/references/README.md` lists the files that show "the way";
   - greenfield → the walking-skeleton plan is prepared.

Checklist before going on:

- [ ] `docs/discovery/README.md` validated; no `{{…}}` left in `.ai/project.md`; `doctor.py` has no `FAIL`.
- [ ] Every row of the Commands table runs locally (at least `unit tests`).
- [ ] Stack ADR(s) accepted; `guardrails.md` describes this project, not the example.
- [ ] Branch protection: required check `flow-agents` + code-owner review (GitHub), or protected
      branch + pipelines must succeed + code-owner approval (GitLab).

## 3. Greenfield: the walking skeleton

```bash
python3 tools/gate.py approve docs/plans/<date>-walking-skeleton plan   # you, in a terminal
/flow-run
```

The thinnest end-to-end slice of the first use case — scaffold and toolchain, then domain +
persistence + entry point, then integration test, README and references — green in CI. Its files
become the references every later task imitates. It is the only plan whose tasks may have no reference.

## 4. The pilot — the next 3 to 5 work items

Real, varied items: a fix (`short`), a feature (`normal`), something touching permissions or data
(`sensitive`). For each: `/flow-spec` → `/flow-plan` → approve → `/flow-run` → `/flow-review` →
merge → `/flow-close`. Each carries `metrics.yaml`; at close you give minutes, cost and outcome.
Then `python3 tools/metrics.py` and a REX on the pilot (`docs/METRICS.md`): keep the ceremony where
it paid off, lighten it where it did not.
