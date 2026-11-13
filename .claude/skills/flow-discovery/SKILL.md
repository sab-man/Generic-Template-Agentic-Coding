---
name: flow-discovery
description: Discover what a project already is — any stack, any tool — from the repository, other folders, git, the tracker (Jira, GitHub, GitLab) and the docs, then have the developer validate every finding before it becomes a decision. Use in /flow-start, when adopting the template on an existing repository, or when the project context is unclear.
---

# Discovery — find, show, validate, then ask

Output: `docs/discovery/README.md` from `.ai/workflow/templates/discovery.md`. It is the record of
what was found, where, and what the developer confirmed. Nothing in it is a decision until the
developer validated it; decisions go to `.ai/project.md`, `guardrails.md` and ADRs afterwards.

## 1. Sources — ask before you look outside the repository

| Source | How | Ask first? |
|---|---|---|
| This repository | `python3 tools/discover.py`, `python3 tools/stack.py detect`, `rg`, graph | no |
| Git history | `git log`, `git remote -v` (discover.py does the basics) | no |
| Other folders on this machine | MCP `filesystem` on the folders the developer names, or paths they give | yes — which folders |
| Other repositories (front, back, libraries, infra) | cloned next to this one; `tools/discover.py ../<repo>` | yes — which ones |
| Tracker: Jira / Confluence | MCP `atlassian` (read-only) | yes — and which project / space |
| GitHub / GitLab issues and other projects | MCP `github` / `gitlab` (read-only) | yes |
| Documents (specs, exports, PDFs, diagrams) | paths the developer gives | yes |

Enabling a source = `enabled: true` in `.ai/mcp.yaml` + `python3 tools/agents_sync.py` + restart of
the tool + sign-in. Say so plainly; do not pretend a source is connected. A source that fails or is
refused is written in the report as "not consulted — why".

## 2. What to look for

- **Stack** — languages, runtimes and versions (lockfiles, `.tool-versions`, `.nvmrc`, Dockerfile
  `FROM`), frameworks, test tools, linters, build and package managers, monorepo layout.
- **Architecture** — entry points, modules and their dependencies, data stores and who owns them,
  messaging, external services, auth, API specs, ADRs and architecture docs.
- **Delivery** — CI, environments, deployment targets, IaC, branch strategy, release cadence.
- **Conventions** — existing agent instructions (`AGENTS.md`, `CLAUDE.md`, `.cursorrules`…: keep
  their rules), contribution guide, naming, folder structure, the files that best show "the way".
- **Functional** — README, docs, Confluence pages, Jira epics and components, open bugs, the main
  screens and endpoints (`flow-retro-spec` for the modules that matter), domain vocabulary.
- **Data** — personal or regulated data, multi-tenancy, environment variable NAMES (never values,
  never open `.env`), fixtures. Never copy real data into the report.

## 3. Write each finding with its source and status

`| finding | source (path:line, URL, ticket key) | status |` — status `detected` (seen in a source),
`inferred` (deduced, say from what), `unknown` (looked, not found). Group by: stack, architecture,
delivery, conventions, functional, data. Keep it short: what a planner needs, not an inventory.

## 4. Validate with the developer

Show the findings group by group and ask them to confirm or correct — one group per question,
numbered x/N, "ok" valid. Mark each finding `confirmed` or `corrected → <answer>`. Then ask what
the sources could not tell, in this order:

1. **Stack refinement** — versions to keep, what is legacy, what must not change, target runtime
   and hosting, constraints (company standards, licences, on-premise, team skills).
2. **Functional** — users and their goals, main features and flows, business rules that matter,
   what is out of scope, the first things to build or fix (from the tracker when connected).

## 5. No stack yet (greenfield)

Do not ask "which stack?" cold. Ask the functional brief first (what, for whom, scale, data,
integrations, hosting constraints, team skills, budget), then have `flow-architect` propose **two or
three options** — each: components, why it fits, trade-offs, cost of change later, and which option
it recommends. The developer chooses; the choice becomes an ADR (`proposed`, accepted by them).

## Rules

- Facts with sources only; mark inference as inference. "I did not find X" is a finding.
- Read-only on every external source. No ticket, issue, page or comment is created or changed.
- No secret, token, personal data or customer data in the report, the plan or a prompt.
