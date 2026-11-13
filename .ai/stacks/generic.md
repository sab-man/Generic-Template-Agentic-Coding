# Stack pack — <stack> (model for a stack without a pack)

> Copy this file to `.ai/stacks/<stack>.md` when the project's stack has no pack (`/flow-start` does
> it after the stack decision). Keep it short: it is what an agent must know before touching code of
> this stack. Fill it from the stack ADR, the walking skeleton and, later, the REX.

Reference implementation: named in `.ai/project.md`. References inside the repository:
`.ai/references/README.md`.

## Baseline (record changes as ADRs)

| Concern | Choice |
|---|---|
| Language / runtime | <version, LTS policy> |
| Build / package manager | <tool, lockfile> |
| Framework | <web / CLI / service framework, if any> |
| Persistence | <database, migrations tool, who owns the schema> |
| Tests | <unit runner, integration (containers?), e2e> |
| Quality | <linter, formatter, type checker — all run by `tools/ci.py verify`> |

## Reminders

- Where the entry points, the domain and the infrastructure live (layout of `src/`).
- How errors are reported, how configuration and secrets are read (environment only).
- Naming convention of public contracts (API fields, events) — set once, see `flow-api-contract`.

## Gotchas

<!-- Added by /flow-close when a learning is about the stack: symptom → cause → fix. -->

## Commands (in `.ai/project.md`, applied by `tools/stack.py apply`)

install · run · lint · type-check · unit tests · build · e2e
