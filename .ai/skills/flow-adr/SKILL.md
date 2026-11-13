---
name: flow-adr
description: Check work against the project ADRs and architecture guardrails, and draft new ADRs in MADR format. Use when planning, reviewing (F3) or when a change touches data ownership, dependencies, events, third parties, security or a framework choice.
---

# ADRs

## Where they are

- Project decisions: `docs/adr/NNNN-title.md`, index `docs/adr/README.md`, template `docs/adr/0000-template.md`.
- Operational digest with code checks: `.ai/architecture/guardrails.md`.

## Checking a change (plan "ADR impact", review F3)

1. Draw the call graph of the change: caller → callee, sync or async.
2. For each edge: does it respect the dependency direction in `guardrails.md`?
3. For each write: does this component own the data?
4. For each public contract (API, event): is the change backward compatible and documented?
5. For each external call: does it go through the project's third-party boundary?
6. For each ADR with `status: accepted`: still true after the change?

## When to write an ADR

Expensive to reverse: data ownership, dependency direction, a contract or a public API style, a
framework, a library that shapes the code (state management, test runner, form library), a security
model, a deployment model. Everything else goes in the plan's `decisions.md`.

## Writing one (MADR)

Sections: Context · Options considered · Decision · Consequences (including what gets harder) ·
Confirmation (how we check it holds — a test, a lint rule, a review item). `status: proposed`;
only the developer accepts. Accepted ADRs are immutable: supersede, do not edit.
